"""Review a fixed batch, then supervise private local workers independently of the IDE."""

from __future__ import annotations

import json
import os
import platform
import signal
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal
from importlib.metadata import version
from importlib.resources import files
from pathlib import Path
from typing import Any
from uuid import uuid4

from jsonschema import Draft202012Validator

from . import _container, resources
from .experiment import _count, _paired, _rows, evaluate
from .recipes import _unique_keys
from .storage import Storage, _check_writable_root

Record = dict[str, Any]


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _read(path: Path) -> Record:
    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_keys)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def _save(path: Path, data: Record) -> None:
    pending = path.with_suffix(".tmp")
    pending.write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    pending.replace(path)


def schema() -> Record:
    path = files("effode").joinpath("schemas", "batch.schema.json")
    return dict(json.loads(path.read_text(encoding="utf-8")))


def _validate(batch: Record) -> None:
    error = next(Draft202012Validator(schema()).iter_errors(batch), None)
    if error:
        raise ValueError(f"Invalid batch at {error.json_path}: {error.message}")
    json.dumps(batch, allow_nan=False)
    labels = set()
    for trial in batch["trials"]:
        if trial["label"] in labels:
            raise ValueError(
                "Give each trial a distinct label, including its seed or repeat"
            )
        labels.add(trial["label"])
        if "target" in trial and (
            trial["protocol"] != "original" or trial["metric"] == "external"
        ):
            raise ValueError(
                "A numerical paper target requires an original trial with a built-in metric"
            )
        if not trial["command"][0].strip():
            raise ValueError("Supply the executable as the first command argument")
    if batch["job"].get("gpus") and not batch.get("gpu_ids"):
        raise ValueError(
            "List the allocated GPU UUIDs in gpu_ids before planning GPU trials"
        )


def _measure(root: Path, batch: Record) -> tuple[resources.Capacity, resources.Plan]:
    cpus, memory = _container.daemon_limits()
    capacity = resources.discover(
        root,
        daemon_cpus=cpus,
        daemon_memory_mib=memory,
        gpu_ids=tuple(batch.get("gpu_ids", ())),
    )
    job = resources.Requirements(**batch["job"])
    reserve = resources.Requirements(**batch["reserve"])
    count = len(batch["trials"])
    plan = resources.plan(capacity, job, reserve, min(count, batch["max_parallel"]))
    if not plan.parallel:
        raise ValueError(f"No trial fits. Limits in slots: {plan.limits}")
    # Completed logs and predictions stay on disk when their slots are reused.
    required = reserve.disk_mib + count * job.disk_mib
    if capacity.disk_mib < required:
        raise ValueError(
            f"Retaining all trial outputs plus reserve needs {required} MiB"
        )
    return capacity, plan


def _selection(trial: Record) -> Record:
    root = Path(trial["tasks"])
    _count(root)
    if not (root / "inputs.jsonl").is_file() or (
        trial["metric"] != "external" and not (root / "references.jsonl").is_file()
    ):
        raise ValueError(f"Missing prepared task files in {root}")
    selection = _read(root / "tasks.json")
    names = ["inputs.jsonl"]
    if trial["metric"] != "external":
        names.append("references.jsonl")
    stamps = {}
    for name in names:
        path = root / name
        info = path.stat()
        stamps[name] = [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns]
    return {**selection, "files": stamps}


def prepare_plan(path: Path, *, results: Path | None = None) -> Record:
    batch = _read(path)
    _validate(batch)
    store = Storage.from_config()
    destination = store.results if results is None else results
    _check_writable_root(destination, store)
    socket = _container.local_socket()
    capacity, plan = _measure(destination, batch)
    images = {}
    selections = []
    for trial in batch["trials"]:
        trial["tasks"] = str(
            (path.parent / Path(trial["tasks"]).expanduser()).resolve()
        )
        selections.append(_selection(trial))
        image = trial["image"]
        if image not in images:
            images[image] = _container.resolve_image(image)
        trial["image"] = images[image]
    batch["max_parallel"] = plan.parallel
    destination.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="baseline-", dir=destination))
    review = dict(
        schema_version=1,
        directory=str(root),
        host=platform.node(),
        socket=socket,
        images=images,
        effode=version("effode"),
        created=_now(),
        batch=batch,
        selections=selections,
        capacity=asdict(capacity),
        plan=asdict(plan),
    )
    _save(root / "plan.json", review)
    (root / "plan.json").chmod(0o400)
    return review


def _review(root: Path) -> Record:
    review = _read(root / "plan.json")
    if review.get("schema_version") != 1 or review.get("directory") != str(root):
        raise ValueError("Use the original effode baseline plan directory")
    return review


def _lock(fd: int) -> bool:
    import fcntl

    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


def start(root: Path) -> None:
    """Snapshot the approved instructions. Inherited locks survive CLI exit."""
    review = _review(root)
    batch = review["batch"]
    _validate(batch)
    if review["host"] != platform.node() or review["effode"] != version("effode"):
        raise ValueError("Machine or effode version changed. Prepare a new plan.")
    if review["socket"] != _container.local_socket():
        raise ValueError("Docker endpoint changed. Review a new plan.")
    store = Storage.from_config()
    for path in (root, store.cache, store.tmp):
        _check_writable_root(path, store)
    store.cache.mkdir(parents=True, exist_ok=True)
    store.tmp.mkdir(parents=True, exist_ok=True)
    with (store.cache / "baseline.lock").open("a") as lease:
        if not _lock(lease.fileno()):
            raise ValueError(
                "Another batch is using this cache. Wait or plan the trials together."
            )
        capacity, plan = _measure(root, batch)
        if [list(group) for group in plan.devices] != review["plan"]["devices"][
            : plan.parallel
        ]:
            raise ValueError("GPU assignments changed. Review a new plan.")
        for image in {trial["image"] for trial in batch["trials"]}:
            if _container.resolve_image(image) != image:
                raise ValueError("Image changed. Review a new plan.")
        for trial, selection in zip(batch["trials"], review["selections"], strict=True):
            if _selection(trial) != selection:
                raise ValueError("Inputs or image changed. Review a new plan.")
        with (root / "supervisor.log").open("xb") as log:
            if not _lock(log.fileno()):
                raise ValueError("This batch is already active")
            _save(
                root / "approved.json",
                dict(
                    review=review,
                    approved=_now(),
                    capacity=asdict(capacity),
                    plan=asdict(plan),
                ),
            )
            env = dict(os.environ, TMPDIR=str(store.tmp), DOCKER_HOST=review["socket"])
            env.pop("DOCKER_CONTEXT", None)
            subprocess.Popen(
                [sys.executable, "-B", "-P", "-m", "effode._batch", str(root)],
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                pass_fds=(lease.fileno(), log.fileno()),
                start_new_session=True,
                env=env,
            )


def status(root: Path) -> Record:
    if not (root / "approved.json").exists():
        return {
            "directory": str(root),
            "state": "awaiting_approval",
            "review": _review(root),
        }
    launch = _read(root / "approved.json")
    with (root / "supervisor.log").open("rb") as log:
        active = not _lock(log.fileno())
    state = (
        _read(root / "finished.json")
        if (root / "finished.json").exists()
        else {
            "state": ("canceling" if (root / "cancel").exists() else "running")
            if active
            else "interrupted"
        }
    )
    rows = []
    for index, trial in enumerate(launch["review"]["batch"]["trials"]):
        folder = root / str(index)
        path = folder / "status.json"
        row = _read(path) if path.exists() else {"state": "queued"}
        if state["state"] not in ("running", "canceling") and row["state"] in (
            "queued",
            "running",
        ):
            row["state"] = "interrupted" if row["state"] == "running" else "not_started"
        rows.append(
            dict(
                directory=str(folder),
                label=trial["label"],
                protocol=trial["protocol"],
                metric=trial["metric"],
                **row,
            )
        )
    return {"directory": str(root), "plan": launch["plan"], "trials": rows, **state}


def cancel(root: Path) -> None:
    if status(root)["state"] in ("running", "canceling"):
        (root / "cancel").touch()


def _score(trial: Record, predictions: Path) -> Record:
    from .experiment import _scorer

    if trial["metric"] == "external":
        return {"scoring": "pending_external"}
    measurement = evaluate(
        trial["tasks"],
        _scorer(trial["metric"]),
        label=trial["label"],
        predictions=predictions,
    )
    result: Record = {"value": measurement.value}
    if target := trial.get("target"):
        delta = Decimal(str(measurement.value)) - Decimal(str(target["value"]))
        result.update(
            published=target,
            difference=float(delta),
            within_tolerance=abs(delta) <= Decimal(str(target["tolerance"])),
        )
    return result


def _trial(
    folder: Path,
    batch: Record,
    selection: Record,
    devices: list[str],
    stop: threading.Event,
) -> bool:
    trial = batch["trials"][int(folder.name)]
    folder.mkdir(mode=0o700)
    name = "effode-" + uuid4().hex
    record: Record = dict(
        state="running", started=_now(), container=name, gpu_ids=devices
    )
    _save(folder / "status.json", record)
    try:
        if _selection(trial) != selection:
            raise ValueError("The prepared selection changed after approval")
        inputs = Path(trial["tasks"]) / "inputs.jsonl"
        partial = folder / "predictions.partial.jsonl"
        predictions = folder / "predictions.jsonl"
        job = resources.Requirements(**batch["job"])
        _container.run_container(
            image=trial["image"],
            command=trial["command"],
            inputs=inputs,
            partial=partial,
            log=folder / "stderr.log",
            cpus=job.cpus,
            memory_mib=job.memory_mib,
            disk_mib=job.disk_mib,
            gpu_ids=devices,
            timeout=batch["timeout_seconds"],
            cancel=stop,
            name=name,
        )
        for _ in _paired(_rows(inputs, "input"), partial, selection["count"]):
            pass
        if _selection(trial) != selection:
            raise ValueError("Prepared data changed during prediction")
        partial.rename(predictions)
        result = _score(trial, predictions)
        if _selection(trial) != selection:
            raise ValueError("Prepared data changed during scoring")
        record.update(state="completed", count=selection["count"], **result)
    except _container.CleanupError as exc:
        stop.set()
        record.update(state="cleanup_required", error=str(exc))
        _save(folder / "status.json", dict(record, finished=_now()))
        raise
    except Exception as exc:
        # A failed method or scorer must leave all other trials and denominators intact.
        record.update(state="canceled" if stop.is_set() else "failed", error=str(exc))
    _save(folder / "status.json", dict(record, finished=_now()))
    return bool(record["state"] == "completed")


def _available(root: Path, batch: Record, free: list[list[str]]) -> list[str] | None:
    """Recheck headroom before reusing slots. Never assign a different GPU."""
    job = resources.Requirements(**batch["job"])
    reserve = resources.Requirements(**batch["reserve"])
    capacity = resources.discover(root, gpu_ids=tuple(batch.get("gpu_ids", ())))
    if not resources.plan(capacity, job, reserve, 1).parallel:
        return None
    return next((group for group in free if set(group) <= set(capacity.gpu_ids)), None)


def _supervise(root: Path) -> None:
    launch = _read(root / "approved.json")
    batch = launch["review"]["batch"]
    selections = launch["review"]["selections"]
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    free = list(launch["plan"]["devices"])
    running: dict[Future[bool], list[str]] = {}
    next_trial = 0
    failed = False
    blocked = False
    cleanup_error = None
    with ThreadPoolExecutor(max_workers=len(free)) as pool:
        try:
            while running or next_trial < len(selections):
                if (root / "cancel").exists():
                    stop.set()
                if free and not stop.is_set() and next_trial < len(selections):
                    devices = _available(root, batch, free)
                    if devices is not None:
                        free.remove(devices)
                        future = pool.submit(
                            _trial,
                            root / str(next_trial),
                            batch,
                            selections[next_trial],
                            devices,
                            stop,
                        )
                        running[future] = devices
                        next_trial += 1
                        continue
                    if not running:
                        blocked = True
                        break
                if not running:
                    break
                done, _ = wait(running, timeout=0.2, return_when=FIRST_COMPLETED)
                for future in done:
                    free.append(running.pop(future))
                    if not future.result():
                        failed = True
        except _container.CleanupError as exc:
            stop.set()
            cleanup_error = str(exc)
        except BaseException:
            stop.set()
            raise
    outcome: Record = {"state": "failed" if failed else "completed"}
    if blocked:
        outcome.update(
            state="blocked",
            error="Insufficient remaining capacity for an approved slot",
        )
    if stop.is_set():
        outcome.update(state="canceled")
    if cleanup_error is not None:
        outcome.update(state="cleanup_required", error=cleanup_error)
    _save(root / "finished.json", dict(outcome, finished=_now()))


if __name__ == "__main__":
    _supervise(Path(sys.argv[1]))

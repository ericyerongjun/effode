"""One local Docker worker per trial. Only the public input stream crosses in."""

from __future__ import annotations

import json
import math
import os
import re
import selectors
import subprocess
import tempfile
import threading
import time
from collections.abc import Sequence
from pathlib import Path

_MIB = 1024 * 1024


class CleanupError(RuntimeError):
    """A container may remain. Stop dispatch until its state is known."""


def _pinned_env() -> dict[str, str]:
    env = os.environ.copy()
    env.pop("DOCKER_CONTEXT", None)
    env.pop("DOCKER_HOST", None)
    return env


def _call(*args: str) -> tuple[str, str]:
    try:
        result = subprocess.run(
            ["docker", *args],
            env=_pinned_env() if args[0] == "--host" else None,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("Install Docker and start a local Linux engine") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Local Docker did not respond within 30 seconds") from exc
    if result.returncode:
        raise RuntimeError(f"Docker failed: {result.stderr.strip()}")
    return result.stdout.strip(), result.stderr.strip()


def local_socket() -> str:
    """Return the local Docker Unix socket URI for the selected context."""
    host = os.environ.get("DOCKER_HOST")
    if not host or os.environ.get("DOCKER_CONTEXT"):
        host, _ = _call(
            "context", "inspect", "--format", '{{(index .Endpoints "docker").Host}}'
        )
    if not host.startswith("unix:///"):
        raise RuntimeError("Select a local Docker Unix socket on the measured machine")
    return host


def daemon_limits() -> tuple[int, int]:
    """Local Linux engine capacity in logical CPUs and MiB, including VM limits."""
    info, _ = _call(
        "--host",
        local_socket(),
        "info",
        "--format",
        "{{.OSType}} {{.NCPU}} {{.MemTotal}}",
    )
    system, cpus, memory = info.split()
    if system != "linux":
        raise RuntimeError("Baseline runs require Linux containers")
    return int(cpus), int(memory) // _MIB


def _image(engine: Sequence[str], image: str) -> str:
    raw, _ = _call(*engine, "image", "inspect", "--format", "{{json .}}", "--", image)
    details = json.loads(raw)
    if details["Config"].get("Volumes"):
        raise RuntimeError("Use an image without VOLUME declarations")
    identity = str(details["Id"])
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", identity):
        raise RuntimeError("Docker did not return an immutable image ID")
    return identity


def resolve_image(image: str) -> str:
    """Resolve an already installed image. Never pull or build implicitly."""
    return _image(["--host", local_socket()], image)


def _create(name: str, *args: str) -> tuple[str, str]:
    # A lost response can follow successful creation. Never delete by name since
    # a conflicting container can belong to a different trial.
    try:
        identity, warnings = _call(*args)
    except (OSError, RuntimeError, ValueError) as exc:
        raise CleanupError(
            f"Cannot confirm container creation. Inspect {name} before resuming. {exc}"
        ) from exc
    if not re.fullmatch(r"[0-9a-f]{64}", identity):
        raise CleanupError(f"Missing or invalid Docker container ID. Inspect {name}")
    return identity, warnings


def _stream(
    process: subprocess.Popen[bytes],
    partial: Path,
    log: Path,
    disk_mib: int,
    timeout: float,
    cancel: threading.Event,
) -> None:
    # Drain both pipes fairly, enforcing the combined limit before each write.
    deadline = time.monotonic() + timeout
    remaining = disk_mib * _MIB
    assert process.stdout is not None and process.stderr is not None
    with (
        partial.open("xb") as output,
        log.open("xb") as errors,
        selectors.DefaultSelector() as streams,
    ):
        streams.register(process.stdout, selectors.EVENT_READ, output)
        streams.register(process.stderr, selectors.EVENT_READ, errors)
        while streams.get_map() or process.poll() is None:
            if cancel.is_set():
                raise RuntimeError("Baseline canceled")
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Baseline exceeded {timeout:g} seconds")
            for key, _ in streams.select(0.2):
                chunk = os.read(key.fd, 65536)
                if not chunk:
                    streams.unregister(key.fd)
                    continue
                key.data.write(chunk[:remaining])
                remaining -= len(chunk)
                if remaining < 0:
                    raise RuntimeError(f"Combined output exceeded {disk_mib} MiB")
    if process.returncode:
        raise RuntimeError(
            f"Baseline exited with status {process.returncode}. See {log}"
        )


def run_container(
    *,
    image: str,
    command: Sequence[str],
    inputs: Path,
    partial: Path,
    log: Path,
    cpus: float,
    memory_mib: int,
    disk_mib: int,
    gpu_ids: Sequence[str],
    timeout: float,
    cancel: threading.Event,
    name: str,
) -> None:
    """Run an explicit argv. The caller validates and publishes partial predictions."""
    engine = ["--host", local_socket()]
    if _image(engine, image) != image:
        raise ValueError("Resolve the installed Docker image ID before running")
    if not command or not command[0] or isinstance(command, str):
        raise ValueError("Supply a nonempty command argument list")
    if any(not re.fullmatch(r"[0-9]+|GPU-[0-9a-fA-F-]+", gpu) for gpu in gpu_ids):
        raise ValueError("Expected NVIDIA device indices or UUIDs")
    if (
        not math.isfinite(cpus)
        or cpus <= 0
        or memory_mib <= 0
        or disk_mib <= 0
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError(
            "Baseline resource and time limits must be positive and finite"
        )
    devices = ",".join(gpu_ids)
    gpu_args = (
        [
            "--gpus",
            f'"device={devices}"',
            f"--env=NVIDIA_VISIBLE_DEVICES={devices}",
            "--env=NVIDIA_DRIVER_CAPABILITIES=compute,utility",
        ]
        if devices
        else ["--runtime=runc", "--env=NVIDIA_VISIBLE_DEVICES=void"]
    )
    if cancel.is_set():
        raise RuntimeError("Baseline canceled")
    # An empty Docker CLI configuration prevents automatic proxy credential injection.
    with tempfile.TemporaryDirectory(prefix="effode-docker-") as config:
        engine.extend(["--config", config])
        identity, warnings = _create(
            name,
            *engine,
            "create",
            "--interactive",
            f"--name={name}",
            "--pull=never",
            "--network=none",
            "--read-only",
            "--user=65534:65534",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--no-healthcheck",
            "--log-driver=none",
            "--pids-limit=256",
            f"--cpus={cpus}",
            f"--memory={memory_mib}m",
            f"--memory-swap={memory_mib}m",
            f"--tmpfs=/tmp:rw,noexec,nosuid,nodev,mode=1777,size={memory_mib}m",
            "--env=HOME=/tmp",
            "--env=TMPDIR=/tmp",
            *gpu_args,
            f"--entrypoint={command[0]}",
            image,
            *command[1:],
        )
        try:
            # Docker can silently discard unsupported limits with a warning.
            if warnings:
                raise RuntimeError(f"Docker creation warning: {warnings}")
            with (
                inputs.open("rb") as source,
                subprocess.Popen(
                    ["docker", *engine, "start", "--attach", "--interactive", identity],
                    env=_pinned_env(),
                    stdin=source,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                ) as process,
            ):
                try:
                    _stream(process, partial, log, disk_mib, timeout, cancel)
                finally:
                    if process.poll() is None:
                        process.kill()
        finally:
            try:
                _call(*engine, "rm", "--force", "--volumes", identity)
            except (OSError, RuntimeError, ValueError) as exc:
                raise CleanupError(
                    f"Cleanup failed. Check docker rm --force {identity}: {exc}"
                ) from exc

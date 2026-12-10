"""Read-only host inventory and admission limits for equal-sized jobs.

A snapshot neither locks devices nor predicts the memory or disk a job will use.
"""

from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

_MIB = 1024**2


@dataclass(frozen=True, slots=True)
class Capacity:
    cpus: float
    memory_mib: int
    disk_mib: int
    gpu_ids: tuple[str, ...]
    notes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Requirements:
    cpus: float
    memory_mib: int
    disk_mib: int
    gpus: int = 0

    def __post_init__(self) -> None:
        if (
            type(self.cpus) not in (float, int)
            or not math.isfinite(self.cpus)
            or self.cpus < 0
        ):
            raise ValueError("cpus must be finite and nonnegative")
        for name in ("memory_mib", "disk_mib", "gpus"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")


@dataclass(frozen=True, slots=True)
class Plan:
    parallel: int
    limits: dict[str, int]
    bottlenecks: tuple[str, ...]
    devices: tuple[tuple[str, ...], ...]


def plan(
    capacity: Capacity, job: Requirements, reserve: Requirements, max_parallel: int
) -> Plan:
    """Fit the most jobs within every budget, assigning disjoint whole GPUs."""
    if type(max_parallel) is not int or max_parallel < 1:
        raise ValueError("max_parallel must be a positive integer")
    if not job.cpus or not job.memory_mib or not job.disk_mib:
        raise ValueError("Each job needs positive cpus, memory_mib and disk_mib")
    if len(set(capacity.gpu_ids)) != len(capacity.gpu_ids):
        raise ValueError("GPU IDs must be distinct")

    # Avoid losing a slot to binary rounding, for instance with 0.3 / 0.1.
    cpu = Fraction(str(capacity.cpus)) - Fraction(str(reserve.cpus))
    limits = {
        "max_parallel": max_parallel,
        "cpus": max(0, cpu // Fraction(str(job.cpus))),
        "memory_mib": max(0, capacity.memory_mib - reserve.memory_mib)
        // job.memory_mib,
        "disk_mib": max(0, capacity.disk_mib - reserve.disk_mib) // job.disk_mib,
    }
    if job.gpus:
        limits["gpus"] = max(0, len(capacity.gpu_ids) - reserve.gpus) // job.gpus
    parallel = min(limits.values())
    return Plan(
        parallel,
        limits,
        tuple(key for key, value in limits.items() if value == parallel),
        tuple(
            capacity.gpu_ids[i * job.gpus : (i + 1) * job.gpus] for i in range(parallel)
        ),
    )


def _cgroup_dirs(proc: Path, notes: list[str]) -> set[Path]:
    # A container can mount a subtree of the host hierarchy. Check every
    # visible ancestor because a parent may impose a tighter shared limit.
    memberships: dict[str, Path] = {}
    for line in (proc / "self/cgroup").read_text().splitlines():
        _, names, path = line.split(":", 2)
        for controller in names.split(","):
            memberships[controller] = Path(path)
    dirs: set[Path] = set()
    for line in (proc / "self/mountinfo").read_text().splitlines():
        left, right = line.split(" - ", 1)
        kind, _, options = right.split()[:3]
        if kind not in ("cgroup", "cgroup2"):
            continue
        controllers = (
            {""}
            if kind == "cgroup2"
            else {"cpu", "memory"}.intersection(options.split(","))
        )
        root, mount = (
            Path(re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), field))
            for field in left.split()[3:5]
        )
        for controller in controllers.intersection(memberships):
            member = memberships[controller]
            relative = member.relative_to(root if member.is_relative_to(root) else "/")
            current = mount / relative
            if ".." in relative.parts or not current.is_dir():
                notes.append(f"Only the mounted cgroup root at {mount} is visible")
                current = mount
            while current != mount:
                dirs.add(current)
                current = current.parent
            dirs.add(mount)
    return dirs


def _linux_limits(proc: Path, cpus: float, notes: list[str]) -> tuple[float, int]:
    match = re.search(
        r"^MemAvailable:\s+(\d+) kB", (proc / "meminfo").read_text(), re.M
    )
    if not match:
        raise ValueError("Cannot determine available Linux memory")
    memory = int(match[1]) * 1024
    for directory in _cgroup_dirs(proc, notes):
        if (directory / "cpu.max").exists():
            quota, period = (directory / "cpu.max").read_text().split()
            if quota != "max":
                cpus = min(cpus, int(quota) / int(period))
        elif (directory / "cpu.cfs_quota_us").exists():
            amount = int((directory / "cpu.cfs_quota_us").read_text())
            if amount >= 0:
                cpus = min(
                    cpus, amount / int((directory / "cpu.cfs_period_us").read_text())
                )
        for limit, usage in (
            ("memory.max", "memory.current"),
            ("memory.limit_in_bytes", "memory.usage_in_bytes"),
        ):
            if (directory / limit).exists():
                ceiling = (directory / limit).read_text().strip()
                if ceiling != "max":
                    remaining = int(ceiling) - int((directory / usage).read_text())
                    memory = min(memory, max(0, remaining))
    return cpus, memory // _MIB


def _mac_memory() -> int:
    try:
        stats = subprocess.check_output(["/usr/bin/vm_stat"], text=True, timeout=5)
    except subprocess.SubprocessError as exc:
        raise ValueError("Cannot read macOS memory statistics") from exc
    size = re.search(r"page size of (\d+) bytes", stats)
    pages = dict(re.findall(r"Pages (free|inactive):\s+(\d+)", stats))
    if not size or len(pages) != 2:
        raise ValueError("Cannot determine available macOS memory")
    return int(size[1]) * sum(map(int, pages.values())) // _MIB


def _idle_gpus(allowed: tuple[str, ...] | None, notes: list[str]) -> tuple[str, ...]:
    try:
        report = ET.fromstring(
            subprocess.check_output(
                ["nvidia-smi", "-q", "-x"], stderr=subprocess.DEVNULL, timeout=5
            )
        )
    except (OSError, subprocess.SubprocessError, ET.ParseError):
        notes.append("No usable nvidia-smi inventory. GPU slots disabled.")
        return ()

    # CUDA ordinals can use a different order from nvidia-smi. Never infer
    # permission for a physical device from a matching numeric index.
    masks = []
    for key in ("CUDA_VISIBLE_DEVICES", "NVIDIA_VISIBLE_DEVICES"):
        value = os.environ.get(key)
        if value is None or (key == "NVIDIA_VISIBLE_DEVICES" and value == "all"):
            continue
        masks.append(value.split(","))
        notes.append(f"Only full GPU UUIDs listed in {key} are eligible")
    ids = []
    for gpu in report.findall("gpu"):
        uid = gpu.findtext("uuid", "")
        processes = gpu.find("processes")
        if (
            uid.startswith("GPU-")
            and (allowed is None or uid in allowed)
            and all(uid in mask for mask in masks)
            and gpu.findtext("mig_mode/current_mig") in (None, "Disabled", "N/A")
            and gpu.findtext("compute_mode") != "Prohibited"
            and gpu.findtext("utilization/gpu_util", "").replace(" ", "") == "0%"
            and processes is not None
            and len(processes) == 0
            and not (processes.text or "").strip()
        ):
            ids.append(uid)
    notes.append(
        "Idle whole NVIDIA GPUs are a snapshot. Confirm allocation before use."
    )
    return tuple(ids)


def discover(
    output: Path,
    *,
    daemon_cpus: float | None = None,
    daemon_memory_mib: int | None = None,
    gpu_ids: tuple[str, ...] | None = None,
) -> Capacity:
    """Measure the local execution host without creating the output directory.

    Optional daemon values cap host estimates. Pass an explicit GPU UUID list
    on shared hosts. An empty list disables GPU allocation.
    """
    notes: list[str] = []
    cpus = float(os.cpu_count() or 1)
    devices: tuple[str, ...] = ()
    if sys.platform == "linux":
        cpus = min(cpus, len(os.sched_getaffinity(0)))
        cpus, memory = _linux_limits(Path("/proc"), cpus, notes)
        devices = _idle_gpus(gpu_ids, notes) if gpu_ids != () else ()
    elif sys.platform == "darwin":
        memory = _mac_memory()
        notes.append("macOS memory estimates free plus inactive pages. CPU jobs only.")
    else:
        raise ValueError("Local resource discovery supports Linux and macOS")
    if daemon_cpus is not None:
        if not math.isfinite(daemon_cpus) or daemon_cpus <= 0:
            raise ValueError("Invalid daemon CPU limit")
        cpus = min(cpus, daemon_cpus)
    if daemon_memory_mib is not None:
        if daemon_memory_mib <= 0:
            raise ValueError("Invalid daemon memory limit")
        memory = min(memory, daemon_memory_mib)

    directory = output.expanduser().resolve()
    while not directory.exists() and directory != directory.parent:
        directory = directory.parent
    if not directory.is_dir():
        raise ValueError(f"Expected output directory at {directory}")
    disk = shutil.disk_usage(directory).free // _MIB
    return Capacity(cpus, memory, disk, devices, tuple(notes))

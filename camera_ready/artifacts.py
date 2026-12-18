"""Immutable, hash-verifiable artifact publishing for canonical experiments."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import platform
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


RUN_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def canonical_json_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def resolved_environment() -> dict:
    packages = {}
    for package in ("networkx", "numpy", "openai", "pandas"):
        try:
            packages[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            packages[package] = None
    return {
        "python": sys.version,
        "platform": platform.platform(),
        "packages": packages,
        "PYTHONHASHSEED": os.getenv("PYTHONHASHSEED"),
    }


def file_record(path: Path, *, base: Path | None = None) -> dict:
    resolved = path.resolve()
    label = str(resolved.relative_to(base.resolve())) if base else str(resolved)
    return {
        "path": label.replace("\\", "/"),
        "bytes": resolved.stat().st_size,
        "sha256": sha256_file(resolved),
    }


def file_records(paths: Iterable[Path], *, base: Path | None = None) -> list[dict]:
    return [file_record(path, base=base) for path in sorted(paths, key=lambda p: str(p))]


class ImmutableRun:
    """Write a run in ``.partial`` and publish it exactly once."""

    def __init__(
        self,
        root: Path,
        run_id: str,
        *,
        secret_values: Sequence[str] = (),
    ) -> None:
        if not RUN_ID_PATTERN.fullmatch(run_id):
            raise ValueError(f"invalid run_id: {run_id!r}")
        self.root = root.resolve()
        self.run_id = run_id
        self.partial_dir = self.root / f"{run_id}.partial"
        self.final_dir = self.root / run_id
        self.failed_dir = self.root / f"{run_id}.failed"
        self.started_utc = utc_now()
        self._finalized = False
        self._secrets = tuple(value for value in secret_values if value)

    def __enter__(self) -> "ImmutableRun":
        self.root.mkdir(parents=True, exist_ok=True)
        conflicts = [
            path
            for path in (self.partial_dir, self.final_dir, self.failed_dir)
            if path.exists()
        ]
        if conflicts:
            raise FileExistsError(
                "run_id is immutable and already exists: "
                + ", ".join(str(path) for path in conflicts)
            )
        self.partial_dir.mkdir()
        return self

    def _safe_output_path(self, relative_path: str) -> Path:
        destination = (self.partial_dir / relative_path).resolve()
        if destination == self.partial_dir or self.partial_dir not in destination.parents:
            raise ValueError(f"output path escapes run directory: {relative_path!r}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        return destination

    def write_bytes(self, relative_path: str, data: bytes) -> Path:
        destination = self._safe_output_path(relative_path)
        temporary = destination.with_name(destination.name + ".tmp")
        with temporary.open("xb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(destination)
        return destination

    def write_json(self, relative_path: str, value: Any) -> Path:
        return self.write_bytes(relative_path, canonical_json_bytes(value))

    def write_text(self, relative_path: str, value: str) -> Path:
        return self.write_bytes(relative_path, value.encode("utf-8"))

    def _payload_records(self) -> list[dict]:
        return [
            file_record(path, base=self.partial_dir)
            for path in sorted(self.partial_dir.rglob("*"))
            if path.is_file() and path.name not in {"manifest.json", "manifest.sha256"}
        ]

    def _assert_no_secret_leak(self) -> None:
        secret_bytes = [secret.encode("utf-8") for secret in self._secrets]
        for path in self.partial_dir.rglob("*"):
            if not path.is_file():
                continue
            content = path.read_bytes()
            for secret in secret_bytes:
                if secret in content:
                    raise ValueError(f"secret value detected in artifact {path.name!r}")

    def _scrub_secret_files(self) -> None:
        """Redact secret values before preserving a failed run directory."""
        replacements = [(secret.encode("utf-8"), b"[REDACTED]") for secret in self._secrets]
        for path in self.partial_dir.rglob("*"):
            if not path.is_file():
                continue
            content = path.read_bytes()
            redacted = content
            for secret, replacement in replacements:
                redacted = redacted.replace(secret, replacement)
            if redacted != content:
                path.write_bytes(redacted)

    def finalize(
        self,
        *,
        mode: str,
        configuration: Mapping[str, Any],
        source_files: Iterable[Path],
        input_files: Iterable[Path] = (),
        metadata: Mapping[str, Any] | None = None,
    ) -> Path:
        if self._finalized:
            raise RuntimeError("run already finalized")
        self._assert_no_secret_leak()
        config_dict = dict(configuration)
        manifest = {
            "schema_version": 1,
            "revision_id": "20260908T083917_P0",
            "run_id": self.run_id,
            "status": "complete",
            "mode": mode,
            "started_utc": self.started_utc,
            "completed_utc": utc_now(),
            "vcs": {"type": "none"},
            "environment": resolved_environment(),
            "configuration": config_dict,
            "configuration_sha256": sha256_bytes(canonical_json_bytes(config_dict)),
            "source_files": file_records(source_files),
            "input_files": file_records(input_files),
            "output_files": self._payload_records(),
            "metadata": dict(metadata or {}),
        }
        self.write_json("manifest.json", manifest)
        manifest_hash = sha256_file(self.partial_dir / "manifest.json")
        self.write_bytes("manifest.sha256", (manifest_hash + "  manifest.json\n").encode("ascii"))
        self._assert_no_secret_leak()
        verify_run_directory(self.partial_dir)
        self.partial_dir.replace(self.final_dir)
        self._finalized = True
        return self.final_dir

    def _mark_failed(self, error: BaseException) -> None:
        if not self.partial_dir.exists():
            return
        message = f"{type(error).__name__}: {error}"
        for secret in self._secrets:
            message = message.replace(secret, "[REDACTED]")
        self._scrub_secret_files()
        failure = {
            "schema_version": 1,
            "revision_id": "20260908T083917_P0",
            "run_id": self.run_id,
            "status": "failed",
            "started_utc": self.started_utc,
            "failed_utc": utc_now(),
            "error": message,
        }
        path = self.partial_dir / "failure_manifest.json"
        path.write_bytes(canonical_json_bytes(failure))
        self.partial_dir.replace(self.failed_dir)

    def __exit__(self, exc_type, exc, traceback) -> bool:
        if exc is not None and not self._finalized:
            self._mark_failed(exc)
        elif exc is None and not self._finalized:
            self._mark_failed(RuntimeError("run context exited without finalize()"))
        return False


def verify_run_directory(run_dir: Path) -> None:
    """Raise if the manifest or any declared output does not verify."""
    manifest_path = run_dir / "manifest.json"
    digest_path = run_dir / "manifest.sha256"
    if not manifest_path.is_file() or not digest_path.is_file():
        raise ValueError("complete run is missing manifest files")
    expected_manifest_hash = digest_path.read_text(encoding="ascii").split()[0]
    if sha256_file(manifest_path) != expected_manifest_hash:
        raise ValueError("manifest SHA-256 mismatch")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "complete":
        raise ValueError("run manifest is not complete")
    for record in manifest.get("output_files", []):
        path = (run_dir / record["path"]).resolve()
        if run_dir.resolve() not in path.parents:
            raise ValueError("manifest output escapes run directory")
        if not path.is_file() or sha256_file(path) != record["sha256"]:
            raise ValueError(f"output SHA-256 mismatch: {record['path']}")

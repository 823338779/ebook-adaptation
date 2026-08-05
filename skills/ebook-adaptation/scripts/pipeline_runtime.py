"""Disk-backed layout-v4 run state, handoff, publication, and routing."""

from __future__ import annotations

import json
import re
from pathlib import Path

from layout_version import assert_v4_writable
from validation import sha256_file, within_root
from v4_layout import internal_root


RUN_ID_PATTERN = re.compile(r"^RUN-[A-Za-z0-9-]+$")
REVIEW_STEPS = {2, 4, 5, 6}
PUBLIC_ROOTS = {
    0: (Path("project-brief.md"),),
    1: (Path("01-source"),),
    2: (Path("02-story"), Path("reviews")),
    3: (Path("03-foundation"),),
    4: (Path("04-screenplay"), Path("reviews")),
    5: (Path("05-entity-bible"),),
    6: (Path("06-video-package"), Path("reviews")),
}


def _load_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"machine record must be an object: {path.name}")
    return value


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _assert_step(step: int) -> None:
    if not isinstance(step, int) or isinstance(step, bool) or step not in range(7):
        raise ValueError(f"invalid step: {step}")


def _manifest_path(root: Path) -> Path:
    return internal_root(root) / "package-manifest.json"


def _registered_step_outputs(root: Path, producer_step: int) -> list[dict]:
    """Load and verify one producer Step's registered outputs."""
    manifest = _load_json(_manifest_path(root))
    outputs = manifest.get("step_outputs", {}).get(f"step_{producer_step:02d}")
    if not isinstance(outputs, list) or not outputs:
        raise ValueError(f"registered step {producer_step} outputs required")

    inputs: list[dict] = []
    for item in outputs:
        if not isinstance(item, dict) or item.get("step") != producer_step:
            raise ValueError(f"invalid step {producer_step} output record")
        relative = item.get("path")
        if not isinstance(relative, str) or not relative:
            raise ValueError(f"step {producer_step} output path missing")
        path = root / relative
        if not path.is_file() or not within_root(root, path):
            raise ValueError(f"step {producer_step} output missing: {relative}")
        expected_hash = item.get("sha256")
        if not isinstance(expected_hash, str) or sha256_file(path) != expected_hash:
            raise ValueError(f"step {producer_step} output hash mismatch: {relative}")
        inputs.append(dict(item))
    return inputs


def build_step_inputs(root: Path, step: int) -> list[dict]:
    """Load and verify only the immediately preceding Step outputs."""
    _assert_step(step)
    return [] if step == 0 else _registered_step_outputs(root, step - 1)


def build_source_evidence(root: Path, step: int) -> list[dict]:
    """Load immutable chapter source evidence for downstream cold starts."""
    _assert_step(step)
    if step < 2:
        return []
    source_outputs = _registered_step_outputs(root, 1)
    evidence = [
        item
        for item in source_outputs
        if re.fullmatch(r"01-source/chapters/CH-[^/]+/chapter-source\.md", item["path"])
    ]
    if not evidence:
        raise ValueError(f"step {step} requires chapter source evidence")
    return evidence


def begin_step(root: Path, step: int, run_id: str) -> Path:
    """Create a stable package-local disk workspace for one Step."""
    assert_v4_writable(root)
    _assert_step(step)
    if not RUN_ID_PATTERN.fullmatch(run_id):
        raise ValueError(f"invalid run ID: {run_id}")

    run_dir = internal_root(root) / "workspace" / run_id / f"STEP-{step:02d}"
    for name in ("drafts", "intermediate"):
        (run_dir / name).mkdir(parents=True, exist_ok=True)
    _write_json(
        run_dir / "input-manifest.json",
        {
            "step": step,
            "inputs": build_step_inputs(root, step),
            "source_evidence": build_source_evidence(root, step),
        },
    )
    _write_json(
        internal_root(root) / "active-run.json",
        {
            "run_id": run_id,
            "step": step,
            "run_dir": run_dir.relative_to(root).as_posix(),
        },
    )
    return run_dir


def load_active_run(root: Path) -> dict | None:
    """Return the persisted active run, or None when no run exists."""
    path = internal_root(root) / "active-run.json"
    if not path.is_file():
        return None
    value = _load_json(path)
    run_dir = value.get("run_dir")
    if not isinstance(run_dir, str):
        raise ValueError("active run directory missing")
    resolved = root / run_dir
    workspace = internal_root(root) / "workspace"
    if not within_root(workspace, resolved):
        raise ValueError("active run directory escapes workspace")
    return value


def _public_target_allowed(step: int, relative: Path) -> bool:
    for allowed in PUBLIC_ROOTS[step]:
        if allowed.suffix:
            if relative == allowed:
                return True
        elif relative == allowed or allowed in relative.parents:
            return True
    return False


def _public_suffix_allowed(step: int, relative: Path) -> bool:
    suffix = relative.suffix.lower()
    if suffix in {".md", ".txt"}:
        return True
    reference_root = Path("05-entity-bible/reference-images")
    return (
        step == 5
        and suffix == ".png"
        and reference_root in relative.parents
    )


def publish_markdown_outputs(
    root: Path,
    step: int,
    run_dir: Path,
    outputs: dict[str, Path],
) -> list[dict]:
    """Publish validated text, plus Step 5 reference PNGs, and register identities."""
    assert_v4_writable(root)
    _assert_step(step)
    if not within_root(internal_root(root) / "workspace", run_dir):
        raise ValueError("run directory escapes internal workspace")

    prepared: list[tuple[Path, Path, str]] = []
    for target_text, candidate in outputs.items():
        target_relative = Path(target_text)
        if not _public_suffix_allowed(step, target_relative):
            raise ValueError("public outputs must be Markdown or TXT, except Step 5 reference PNG")
        if not within_root(run_dir, candidate):
            raise ValueError("candidate outside active run")
        if not candidate.is_file():
            raise ValueError(f"candidate missing: {candidate.name}")
        if target_relative.is_absolute() or not _public_target_allowed(step, target_relative):
            raise ValueError(f"public target outside Step {step}: {target_text}")
        destination = root / target_relative
        if destination.exists():
            raise ValueError(f"refusing to overwrite published artifact: {target_text}")
        prepared.append((candidate, destination, target_relative.as_posix()))

    staged: list[tuple[Path, Path, str]] = []
    try:
        for candidate, destination, relative in prepared:
            destination.parent.mkdir(parents=True, exist_ok=True)
            temporary = destination.with_name(
                f".{destination.name}.{run_dir.parent.name}.publishing"
            )
            if temporary.exists():
                raise ValueError(f"stale publication file exists: {temporary.name}")
            temporary.write_bytes(candidate.read_bytes())
            staged.append((temporary, destination, relative))

        published: list[dict] = []
        for temporary, destination, relative in staged:
            temporary.replace(destination)
            published.append(
                {
                    "step": step,
                    "path": relative,
                    "sha256": sha256_file(destination),
                }
            )
    finally:
        for temporary, _destination, _relative in staged:
            if temporary.exists():
                temporary.unlink()

    manifest = _load_json(_manifest_path(root))
    step_outputs = manifest.setdefault("step_outputs", {})
    if not isinstance(step_outputs, dict):
        raise ValueError("package manifest step_outputs must be an object")
    step_outputs[f"step_{step:02d}"] = published
    _write_json(_manifest_path(root), manifest)
    _write_json(run_dir / "output-manifest.json", {"step": step, "outputs": published})
    return published


def next_action(state: dict) -> dict:
    """Return the only permitted controller action for the current Step."""
    step = state.get("current_step")
    _assert_step(step)
    record = state.get("steps", {}).get(f"step_{step:02d}")
    if not isinstance(record, dict):
        raise ValueError(f"missing state for step {step}")
    status = record.get("status")

    if status == "blocked":
        return {"action": "blocked", "step": step}
    if status == "needs_review":
        return {"action": "await_review", "step": step}
    if step == 6 and status in {"approved", "completed"}:
        return {"action": "complete"}
    if status in {"pending", "in_progress", "revision_required"}:
        return {"action": "run_step", "step": step}
    if step in REVIEW_STEPS and status == "approved":
        return {"action": "run_step", "step": step + 1}
    if step not in REVIEW_STEPS and status in {"completed", "approved"}:
        return {"action": "run_step", "step": step + 1}
    raise ValueError(f"unsupported step {step} status: {status}")

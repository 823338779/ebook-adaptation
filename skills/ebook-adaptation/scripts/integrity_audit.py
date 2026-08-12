"""Machine-enforced independent shard audits for layout v4 Steps 2-6."""

from __future__ import annotations

import re
from pathlib import Path

from markdown_contract import parse_stable_blocks
from validation import ValidationReport, load_json, sha256_file, within_root
from v4_layout import internal_root


AUDITED_STEPS = {1, 2, 3, 4, 5, 6}
AUDIT_KEYS = {
    "schema_version",
    "step",
    "scope_id",
    "author",
    "auditor",
    "inputs",
    "candidate_outputs",
    "checks",
    "findings",
    "verdict",
}
IDENTITY_KEYS = {"agent_id", "run_id"}
FILE_KEYS = {"path", "sha256"}
CHECK_KEYS = {
    "reverse_trace",
    "omission_audit",
    "source_question_regression",
    "state_matrix",
    "scope_coverage",
}
FINDING_KEYS = {"finding_id", "category", "status", "evidence", "resolution"}
FINDING_CATEGORIES = {"missing", "weakened", "distorted", "safely_omitted"}
FINDING_STATUSES = {"open", "resolved", "accepted"}
BLOCKING_CATEGORIES = {"missing", "weakened", "distorted"}
INDEX_KEYS = {"schema_version", "step", "step_index", "scopes", "aggregate"}
INDEX_SCOPE_KEYS = {"scope_id", "path", "sha256"}
SHA256 = re.compile(r"^[0-9a-f]{64}$")
SETTINGS_FIELDS = {
    1: (
        "source_scope.selected_source",
        "source_scope.adaptation_scope",
        "source_scope.adaptation_mode",
    ),
    4: (
        "creative_brief.language",
        "creative_brief.narration_mode",
        "creative_brief.dialogue_policy",
    ),
    5: (
        "creative_brief.language",
        "creative_brief.narration_mode",
        "creative_brief.dialogue_policy",
        "visual_brief.visual_medium",
        "visual_brief.art_style",
        "visual_brief.realism_level",
        "visual_brief.visual_style",
    ),
    6: (
        "release_brief.platforms",
        "visual_brief.aspect_ratio",
        "visual_brief.resolution",
        "visual_brief.visual_style",
        "production_brief.generation_method",
        "episode_brief.duration_preference",
    ),
}


def _record(path: object, digest: object) -> dict[str, str] | None:
    if isinstance(path, str) and isinstance(digest, str):
        return {"path": path, "sha256": digest}
    return None


def _chapter_outputs(step: int, index: dict) -> dict[str, list[dict[str, str]]]:
    outputs: dict[str, list[dict[str, str]]] = {}
    nodes = {
        row.get("id"): row
        for row in index.get("nodes", [])
        if isinstance(row, dict) and isinstance(row.get("id"), str)
    }
    for chapter in index.get("chapters", []):
        if not isinstance(chapter, dict) or not isinstance(chapter.get("chapter_id"), str):
            continue
        chapter_id = chapter["chapter_id"]
        records: list[dict[str, str]] = []
        if step in {2, 3, 4}:
            item = _record(chapter.get("path"), chapter.get("sha256"))
            if item:
                records.append(item)
        elif step == 6:
            item = _record(chapter.get("storyboard_path"), chapter.get("storyboard_sha256"))
            if item:
                records.append(item)
            for node_id in chapter.get("node_ids", []):
                node = nodes.get(node_id)
                if isinstance(node, dict):
                    item = _record(node.get("path"), node.get("sha256"))
                    if item:
                        records.append(item)
        outputs[chapter_id] = records
    return outputs


ENTITY_SCOPE = re.compile(r"^(?:PROV-(?:CHAR|LOC|PROP|COSTUME)-\d+|CHAR-\d{3}|LOC-\d{3}|PROP-\d{3}|COSTUME-\d{3})$")


def _entity_outputs(root: Path | None, index: dict) -> dict[str, list[dict[str, str]]]:
    bible = index.get("entity_bible")
    bible_record = (
        _record(bible.get("path"), bible.get("sha256"))
        if isinstance(bible, dict)
        else None
    )
    outputs: dict[str, list[dict[str, str]]] = {}
    for image in index.get("reference_images", []):
        if not isinstance(image, dict) or not isinstance(image.get("entity_ref"), str):
            continue
        entity_ref = image["entity_ref"]
        records = outputs.setdefault(entity_ref, [])
        if bible_record and bible_record not in records:
            records.append(bible_record)
        item = _record(image.get("path"), image.get("sha256"))
        if item:
            records.append(item)
    if not outputs and bible_record and root is not None:
        bible_path = root / bible_record["path"]
        if bible_path.is_file():
            blocks = parse_stable_blocks(bible_path.read_text(encoding="utf-8"))
            for entity_ref in blocks:
                if ENTITY_SCOPE.fullmatch(entity_ref):
                    outputs[entity_ref] = [bible_record]
        if not outputs:
            outputs["ENTITY-BIBLE"] = [bible_record]
    return outputs


def expected_scope_outputs(
    step: int,
    index: dict,
    root: Path | None = None,
) -> dict[str, list[dict[str, str]]]:
    """Derive shard scopes from the authoritative step index, never from audit claims."""
    if step == 1:
        return {
            row["chapter_id"]: [
                {"path": row["chapter_path"], "sha256": row["chapter_sha256"]}
            ]
            for row in index.get("coverage", [])
            if isinstance(row, dict)
            and isinstance(row.get("chapter_id"), str)
            and isinstance(row.get("chapter_path"), str)
            and isinstance(row.get("chapter_sha256"), str)
        }
    if step in {2, 3, 4, 6}:
        return _chapter_outputs(step, index)
    if step == 5:
        return _entity_outputs(root, index)
    return {}


def _file_binding(root: Path, relative: object) -> dict[str, str] | None:
    if not isinstance(relative, str):
        return None
    path = root / relative
    if not within_root(root, path) or not path.is_file():
        return None
    return {"path": relative, "sha256": sha256_file(path)}


def _indexed_binding(relative: object, digest: object) -> dict[str, str] | None:
    """Return the authority-declared file identity; later validation resolves it to disk."""
    if not isinstance(relative, str) or not isinstance(digest, str):
        return None
    return {"path": relative, "sha256": digest}


def _chapter_source_bindings(source_index: object) -> dict[str, dict[str, str]]:
    if not isinstance(source_index, dict):
        return {}
    bindings: dict[str, dict[str, str]] = {}
    for row in source_index.get("coverage", []):
        if not isinstance(row, dict) or not isinstance(row.get("chapter_id"), str):
            continue
        binding = _indexed_binding(row.get("chapter_path"), row.get("chapter_sha256"))
        if binding:
            bindings[row["chapter_id"]] = binding
    return bindings


def _adjacent_bindings(
    ordered_chapter_ids: object,
    scope_id: str,
    bindings_by_chapter: dict[str, dict[str, str]],
) -> list[dict[str, str]]:
    """Bind previous/current/next chapters that actually exist in authority order."""
    if not isinstance(ordered_chapter_ids, list) or scope_id not in ordered_chapter_ids:
        return [bindings_by_chapter[scope_id]] if scope_id in bindings_by_chapter else []
    position = ordered_chapter_ids.index(scope_id)
    chapter_ids = ordered_chapter_ids[max(0, position - 1) : position + 2]
    return [bindings_by_chapter[item] for item in chapter_ids if item in bindings_by_chapter]


def _lookup(data: object, dotted: str) -> object:
    value = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def settings_projection(root: Path, step: int) -> dict | None:
    """Return the deterministic, step-relevant projection of project settings."""
    fields = SETTINGS_FIELDS.get(step)
    if fields is None:
        return None
    config = load_json(internal_root(root) / "project-config.json", ValidationReport())
    if not isinstance(config, dict):
        return None
    return {
        "schema_version": 1,
        "step": step,
        "fields": {field: _lookup(config, field) for field in fields},
    }


def _settings_binding(root: Path, step: int) -> dict[str, str] | None:
    return _file_binding(
        root,
        f"00-control/internal/integrity-audits/STEP-{step:02d}/settings-input.json",
    )


def expected_scope_inputs(root: Path, step: int, index: dict) -> dict[str, list[dict[str, str]]]:
    """Derive mandatory source and adjacent-upstream bindings for each audit scope."""
    internal = internal_root(root)
    source_index = load_json(internal / "indices/step-01.json", ValidationReport())
    source_cache = (
        _indexed_binding(
            source_index.get("source_cache_path"),
            source_index.get("source_cache_sha256"),
        )
        if isinstance(source_index, dict)
        else None
    )
    chapter_sources = _chapter_source_bindings(source_index)
    if step == 1:
        selected = _indexed_binding(
            index.get("selected_source_path"),
            index.get("selected_source_sha256"),
        )
        step_index_binding = _file_binding(
            root, "00-control/internal/indices/step-01.json"
        )
        required = [
            item
            for item in (
                selected,
                source_cache,
                step_index_binding,
                _settings_binding(root, step),
            )
            if item
        ]
        return {scope_id: required for scope_id in expected_scope_outputs(step, index, root)}

    upstream_step = {2: 1, 3: 2, 4: 3, 5: 4, 6: 4}[step]
    upstream = load_json(internal / f"indices/step-{upstream_step:02d}.json", ValidationReport())
    upstream_by_chapter: dict[str, dict[str, str]] = {}
    if upstream_step == 1 and isinstance(upstream, dict):
        for row in upstream.get("coverage", []):
            if isinstance(row, dict) and isinstance(row.get("chapter_id"), str):
                binding = _indexed_binding(
                    row.get("chapter_path"), row.get("chapter_sha256")
                )
                if binding:
                    upstream_by_chapter[row["chapter_id"]] = binding
    elif isinstance(upstream, dict):
        for row in upstream.get("chapters", []):
            if isinstance(row, dict) and isinstance(row.get("chapter_id"), str):
                binding = _indexed_binding(row.get("path"), row.get("sha256"))
                if binding:
                    upstream_by_chapter[row["chapter_id"]] = binding

    scopes = expected_scope_outputs(step, index, root)
    upstream_chapter_ids = upstream.get("chapter_ids", []) if isinstance(upstream, dict) else []
    if step == 3:
        canon = upstream.get("global_canon") if isinstance(upstream, dict) else None
        canon_binding = (
            _indexed_binding(canon.get("path"), canon.get("sha256"))
            if isinstance(canon, dict)
            else None
        )
        step_upstream = index.get("upstream")
        freeze = step_upstream.get("story_freeze") if isinstance(step_upstream, dict) else None
        freeze_binding = (
            _indexed_binding(freeze.get("path"), freeze.get("sha256"))
            if isinstance(freeze, dict)
            else None
        )
        return {
            scope_id: [
                item
                for item in (
                    source_cache,
                    chapter_sources.get(scope_id),
                    *_adjacent_bindings(
                        upstream_chapter_ids, scope_id, upstream_by_chapter
                    ),
                    canon_binding,
                    freeze_binding,
                )
                if item
            ]
            for scope_id in scopes
        }
    if step == 5:
        all_sources = [
            chapter_sources[key]
            for key in source_index.get("chapter_ids", [])
            if isinstance(source_index, dict) and key in chapter_sources
        ] if isinstance(source_index, dict) else []
        all_upstream = [upstream_by_chapter[key] for key in sorted(upstream_by_chapter)]
        required = [
            item for item in (
                source_cache,
                *all_sources,
                _settings_binding(root, step),
                *all_upstream,
            )
            if item
        ]
        return {scope_id: required for scope_id in scopes}
    if step == 6:
        bible_index = load_json(internal / "indices/step-05.json", ValidationReport())
        bible = bible_index.get("entity_bible") if isinstance(bible_index, dict) else None
        bible_binding = (
            _indexed_binding(bible.get("path"), bible.get("sha256"))
            if isinstance(bible, dict)
            else None
        )
        registry_binding = _file_binding(
            root, "00-control/internal/entity-registry/entities.json"
        )
        config_binding = _settings_binding(root, step)
        reference_bindings = [
            binding
            for row in bible_index.get("reference_images", [])
            if isinstance(bible_index, dict) and isinstance(row, dict)
            for binding in [_indexed_binding(row.get("path"), row.get("sha256"))]
            if binding
        ] if isinstance(bible_index, dict) else []
        return {
            scope_id: [
                item
                for item in (
                    source_cache,
                    chapter_sources.get(scope_id),
                    *_adjacent_bindings(
                        upstream_chapter_ids, scope_id, upstream_by_chapter
                    ),
                    bible_binding,
                    registry_binding,
                    config_binding,
                    *reference_bindings,
                )
                if item
            ]
            for scope_id in scopes
        }
    if step == 4:
        settings_binding = _settings_binding(root, step)
        return {
            scope_id: [
                item
                for item in (
                    source_cache,
                    chapter_sources.get(scope_id),
                    *_adjacent_bindings(
                        upstream_chapter_ids, scope_id, upstream_by_chapter
                    ),
                    settings_binding,
                )
                if item
            ]
            for scope_id in scopes
        }
    return {
        scope_id: [
            item
            for item in (
                source_cache,
                chapter_sources.get(scope_id),
            )
            if item
        ]
        for scope_id in scopes
    }


def _normalize_files(records: object) -> list[dict[str, str]] | None:
    if not isinstance(records, list):
        return None
    normalized: list[dict[str, str]] = []
    for record in records:
        if not isinstance(record, dict) or set(record) != FILE_KEYS:
            return None
        path = record.get("path")
        digest = record.get("sha256")
        if not isinstance(path, str) or not isinstance(digest, str):
            return None
        normalized.append({"path": path, "sha256": digest})
    return sorted(normalized, key=lambda item: (item["path"], item["sha256"]))


def _validate_bound_files(
    root: Path,
    records: object,
    owner: str,
    report: ValidationReport,
    *,
    require_nonempty: bool,
) -> list[dict[str, str]] | None:
    normalized = _normalize_files(records)
    if normalized is None or (require_nonempty and not normalized):
        report.errors.append(f"integrity audit file bindings invalid {owner}")
        return None
    paths: set[str] = set()
    for record in normalized:
        relative = record["path"]
        path = root / relative
        if (
            relative in paths
            or not within_root(root, path)
            or not path.is_file()
            or not SHA256.fullmatch(record["sha256"])
            or record["sha256"] != sha256_file(path)
        ):
            report.errors.append(f"integrity audit stale file binding {owner}: {relative}")
        paths.add(relative)
    return normalized


def _validate_audit(
    root: Path,
    path: Path,
    step: int,
    scope_id: str,
    expected_outputs: list[dict[str, str]],
    report: ValidationReport,
    expected_inputs: list[dict[str, str]] | None = None,
) -> None:
    audit = load_json(path, report)
    if not isinstance(audit, dict) or set(audit) != AUDIT_KEYS:
        report.errors.append(f"invalid integrity audit record STEP-{step:02d}/{scope_id}")
        return
    if audit.get("schema_version") != 1 or audit.get("step") != step or audit.get("scope_id") != scope_id:
        report.errors.append(f"integrity audit identity mismatch STEP-{step:02d}/{scope_id}")

    author = audit.get("author")
    auditor = audit.get("auditor")
    if (
        not isinstance(author, dict)
        or not isinstance(auditor, dict)
        or set(author) != IDENTITY_KEYS
        or set(auditor) != IDENTITY_KEYS
        or any(not isinstance(item.get(key), str) or not item.get(key) for item in (author, auditor) for key in IDENTITY_KEYS)
    ):
        report.errors.append(f"integrity audit actor identity invalid STEP-{step:02d}/{scope_id}")
    elif author["agent_id"] == auditor["agent_id"] or author["run_id"] == auditor["run_id"]:
        report.errors.append(f"integrity audit requires independent auditor STEP-{step:02d}/{scope_id}")

    actual_inputs = _validate_bound_files(
        root,
        audit.get("inputs"),
        f"STEP-{step:02d}/{scope_id} inputs",
        report,
        require_nonempty=True,
    )
    normalized_expected_inputs = sorted(
        expected_inputs or [], key=lambda item: (item["path"], item["sha256"])
    )
    if actual_inputs is not None and any(item not in actual_inputs for item in normalized_expected_inputs):
        report.errors.append(f"integrity audit required input missing STEP-{step:02d}/{scope_id}")
    actual_outputs = _validate_bound_files(
        root,
        audit.get("candidate_outputs"),
        f"STEP-{step:02d}/{scope_id} outputs",
        report,
        require_nonempty=True,
    )
    normalized_expected = sorted(expected_outputs, key=lambda item: (item["path"], item["sha256"]))
    if actual_outputs != normalized_expected:
        report.errors.append(f"integrity audit candidate coverage mismatch STEP-{step:02d}/{scope_id}")

    checks = audit.get("checks")
    if not isinstance(checks, dict) or set(checks) != CHECK_KEYS or any(value != "passed" for value in checks.values()):
        report.errors.append(f"integrity audit checks not passed STEP-{step:02d}/{scope_id}")

    findings = audit.get("findings")
    unresolved = False
    seen_findings: set[str] = set()
    if not isinstance(findings, list):
        report.errors.append(f"integrity audit findings invalid STEP-{step:02d}/{scope_id}")
        unresolved = True
    else:
        for finding in findings:
            if not isinstance(finding, dict) or set(finding) != FINDING_KEYS:
                report.errors.append(f"integrity audit finding invalid STEP-{step:02d}/{scope_id}")
                unresolved = True
                continue
            finding_id = finding.get("finding_id")
            category = finding.get("category")
            status = finding.get("status")
            if (
                not isinstance(finding_id, str)
                or not finding_id
                or finding_id in seen_findings
                or category not in FINDING_CATEGORIES
                or status not in FINDING_STATUSES
                or not isinstance(finding.get("evidence"), str)
                or not finding.get("evidence")
                or not isinstance(finding.get("resolution"), str)
                or not finding.get("resolution")
            ):
                report.errors.append(f"integrity audit finding invalid STEP-{step:02d}/{scope_id}")
                unresolved = True
            if category in BLOCKING_CATEGORIES and status != "resolved":
                unresolved = True
            if category == "safely_omitted" and status not in {"accepted", "resolved"}:
                unresolved = True
            seen_findings.add(str(finding_id))
    if unresolved:
        report.errors.append(f"integrity audit has unresolved findings STEP-{step:02d}/{scope_id}")
    if audit.get("verdict") != "passed" or unresolved:
        report.errors.append(f"integrity audit verdict blocks publication STEP-{step:02d}/{scope_id}")


def valid_migration_audit_exemption(
    root: Path,
    step: int,
    index: dict | None = None,
) -> bool:
    """Return true only while a migration-bound Step index and outputs are unchanged."""
    config_path = internal_root(root) / "project-config.json"
    exemption_path = internal_root(root) / f"migration/audit-exemptions/step-{step:02d}.json"
    if not config_path.is_file() or not exemption_path.is_file():
        return False
    config = load_json(config_path, ValidationReport())
    exemption = load_json(exemption_path, ValidationReport())
    if not isinstance(config, dict) or not isinstance(config.get("migrated_from"), dict) or not isinstance(exemption, dict):
        return False
    step_index_path = internal_root(root) / f"indices/step-{step:02d}.json"
    disk_index = load_json(step_index_path, ValidationReport())
    if index is not None and index != disk_index:
        return False
    manifest_path = internal_root(root) / "package-manifest.json"
    manifest = load_json(manifest_path, ValidationReport())
    current_outputs = (
        manifest.get("step_outputs", {}).get(f"step_{step:02d}", [])
        if isinstance(manifest, dict)
        else []
    )
    return exemption == {
        "schema_version": 1,
        "step": step,
        "reason": "lossless_v3_migration",
        "step_index": {
            "path": step_index_path.relative_to(root).as_posix(),
            "sha256": sha256_file(step_index_path),
        },
        "step_outputs": current_outputs,
    }


def validate_integrity_audits(root: Path, step: int) -> ValidationReport:
    """Validate per-shard and aggregate audits, including hashes and independence."""
    report = ValidationReport()
    if step not in AUDITED_STEPS:
        return report
    internal = internal_root(root)
    step_index_path = internal / f"indices/step-{step:02d}.json"
    if not step_index_path.is_file():
        return report
    step_index = load_json(step_index_path, report)
    if not isinstance(step_index, dict) or valid_migration_audit_exemption(root, step, step_index):
        return report

    audit_root = internal / f"integrity-audits/STEP-{step:02d}"
    expected_settings = settings_projection(root, step)
    if expected_settings is not None:
        settings_path = audit_root / "settings-input.json"
        settings_record = load_json(settings_path, report) if settings_path.is_file() else None
        if settings_record != expected_settings:
            report.errors.append(f"missing or stale integrity audit settings projection STEP-{step:02d}")
    audit_index_path = audit_root / "index.json"
    if not audit_index_path.is_file():
        report.errors.append(f"missing integrity audit index STEP-{step:02d}")
        return report
    audit_index = load_json(audit_index_path, report)
    if not isinstance(audit_index, dict) or set(audit_index) != INDEX_KEYS:
        report.errors.append(f"invalid integrity audit index STEP-{step:02d}")
        return report
    expected_step_ref = {
        "path": step_index_path.relative_to(root).as_posix(),
        "sha256": sha256_file(step_index_path),
    }
    if (
        audit_index.get("schema_version") != 1
        or audit_index.get("step") != step
        or audit_index.get("step_index") != expected_step_ref
    ):
        report.errors.append(f"stale integrity audit index STEP-{step:02d}")

    expected_scopes = expected_scope_outputs(step, step_index, root)
    expected_inputs = expected_scope_inputs(root, step, step_index)
    scope_rows = audit_index.get("scopes")
    if not isinstance(scope_rows, list):
        report.errors.append(f"integrity audit scope registry invalid STEP-{step:02d}")
        scope_rows = []
    registered: dict[str, dict] = {}
    shard_agent_ids: set[str] = set()
    shard_run_ids: set[str] = set()
    for row in scope_rows:
        if not isinstance(row, dict) or set(row) != INDEX_SCOPE_KEYS or not isinstance(row.get("scope_id"), str):
            report.errors.append(f"integrity audit scope registry invalid STEP-{step:02d}")
            continue
        scope_id = row["scope_id"]
        if scope_id in registered:
            report.errors.append(f"duplicate integrity audit scope STEP-{step:02d}/{scope_id}")
        registered[scope_id] = row
    if set(registered) != set(expected_scopes):
        report.errors.append(f"integrity audit shard coverage mismatch STEP-{step:02d}")

    for scope_id, expected_outputs in expected_scopes.items():
        row = registered.get(scope_id)
        if not isinstance(row, dict):
            continue
        expected_path = f"00-control/internal/integrity-audits/STEP-{step:02d}/{scope_id}/audit.json"
        path = root / str(row.get("path", ""))
        if row.get("path") != expected_path or not path.is_file():
            report.errors.append(f"missing integrity audit STEP-{step:02d}/{scope_id}")
            continue
        if row.get("sha256") != sha256_file(path):
            report.errors.append(f"integrity audit registry hash mismatch STEP-{step:02d}/{scope_id}")
            continue
        _validate_audit(
            root,
            path,
            step,
            scope_id,
            expected_outputs,
            report,
            expected_inputs.get(scope_id, []),
        )
        audit = load_json(path, ValidationReport())
        if isinstance(audit, dict):
            for actor_key in ("author", "auditor"):
                actor = audit.get(actor_key)
                if isinstance(actor, dict):
                    if isinstance(actor.get("agent_id"), str):
                        shard_agent_ids.add(actor["agent_id"])
                    if isinstance(actor.get("run_id"), str):
                        shard_run_ids.add(actor["run_id"])

    aggregate = audit_index.get("aggregate")
    expected_aggregate_path = f"00-control/internal/integrity-audits/STEP-{step:02d}/AGGREGATE/audit.json"
    aggregate_path = root / str(aggregate.get("path", "")) if isinstance(aggregate, dict) else root
    if (
        not isinstance(aggregate, dict)
        or set(aggregate) != INDEX_SCOPE_KEYS
        or aggregate.get("scope_id") != "AGGREGATE"
        or aggregate.get("path") != expected_aggregate_path
        or not aggregate_path.is_file()
        or aggregate.get("sha256") != sha256_file(aggregate_path)
    ):
        report.errors.append(f"missing or stale aggregate integrity audit STEP-{step:02d}")
    else:
        manifest_path = internal / "package-manifest.json"
        manifest = load_json(manifest_path, report)
        rows = manifest.get("step_outputs", {}).get(f"step_{step:02d}", []) if isinstance(manifest, dict) else []
        expected_aggregate = [
            {"path": row.get("path"), "sha256": row.get("sha256")}
            for row in rows
            if isinstance(row, dict) and row.get("step") == step
        ]
        aggregate_inputs = [expected_step_ref]
        aggregate_inputs.extend(
            {"path": row["path"], "sha256": row["sha256"]}
            for row in registered.values()
            if isinstance(row.get("path"), str) and isinstance(row.get("sha256"), str)
        )
        aggregate_record = load_json(aggregate_path, ValidationReport())
        if isinstance(aggregate_record, dict):
            aggregate_actors = [aggregate_record.get("author"), aggregate_record.get("auditor")]
            if any(
                isinstance(actor, dict)
                and (
                    actor.get("agent_id") in shard_agent_ids
                    or actor.get("run_id") in shard_run_ids
                )
                for actor in aggregate_actors
            ):
                report.errors.append(f"aggregate integrity audit requires independent actors STEP-{step:02d}")
        _validate_audit(
            root,
            aggregate_path,
            step,
            "AGGREGATE",
            expected_aggregate,
            report,
            aggregate_inputs,
        )
    return report

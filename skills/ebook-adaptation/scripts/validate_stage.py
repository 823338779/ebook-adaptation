"""Stage-aware structural validation for an ebook-adaptation package.

This validator deliberately has no third-party dependencies.  It is a package
health check: it validates only the stage requested and earlier stages, while
also reporting malformed future artifacts that happen to be present.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from validate_release import validate_release, validate_release_package


VALID_STATUSES = {"pending", "in_progress", "needs_review", "approved", "revision_required", "blocked", "completed"}
REVIEW_GATES = {3, 5, 6, 7, 8, 9, 10}
ID_PATTERNS = {
    "source": re.compile(r"^SRC-\d{3}$"), "segment": re.compile(r"^SEG-\d{5}$"),
    "source_atom": re.compile(r"^ATOM-SRC-\d{4}$"), "adaptation_atom": re.compile(r"^ATOM-ADP-\d{4}$"),
    "arc": re.compile(r"^ARC-\d{3}$"), "beat": re.compile(r"^BEAT-\d{4}$"),
    "scene": re.compile(r"^SCENE-\d{4}$"), "claim": re.compile(r"^(?:ACTION-)?CLAIM-\d{4,6}$"),
    "shot": re.compile(r"^SHOT-\d{6}$"), "entity": re.compile(r"^(?:CHAR|LOC|PROP|COSTUME|STYLE)-\d{3}$"),
    "decision": re.compile(r"^DEC-\d{3}[A-Z]?(?:-[A-Z0-9]+)*$"),
}

REQUIRED = {
    1: ("project-config.json", "source-inventory.json", "workflow-state.json", "package-manifest.json"),
    2: ("source-index.json", "source-structure.json", "source-segments.jsonl"),
    3: ("02-story-analysis/analysis-manifest.json", "02-story-analysis/story-model.json"),
    4: ("03-story-atoms/story-atoms.jsonl",),
    5: ("04-story-graph/story-arcs.json", "04-story-graph/atom-graph.json"),
    6: ("05-story-foundation/adaptation-atoms.jsonl", "05-story-foundation/adaptation-beats.jsonl", "05-story-foundation/foundation-qc.json"),
    7: ("06-screenplay/scenes.jsonl", "06-screenplay/approved-action-claims.jsonl", "06-screenplay/scene-continuity.json", "06-screenplay/screenplay-qc.json"),
    8: ("07-entity-assets/entity-shortlist.json", "07-entity-assets/entity-qc.json"),
    9: (),
    10: ("09-release/master-shot-index.json", "09-release/release-slices.json", "09-release/release-profiles.json", "09-release/natural-cut-candidates.json", "09-release/final-qc.json"),
}

PATH_ALIASES = {
    "source-index.json": "01-source-ingestion/index/source-index.json",
    "source-structure.json": "01-source-ingestion/structure/source-structure.json",
    "source-segments.jsonl": "01-source-ingestion/segments/source-segments.jsonl",
    "01-extraction-report.md": "01-source-ingestion/reports/extraction-report.md",
}


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class PackageValidator:
    def __init__(self, root: Path, stage: int) -> None:
        self.root, self.stage, self.report = root, stage, Report()
        self.json_cache: dict[str, Any] = {}
        self.jsonl_cache: dict[str, list[Any]] = {}
        self.decisions: dict[str, dict[str, Any]] = {}
        self.decision_ids: set[str] = set()

    def error(self, message: str) -> None:
        if message not in self.report.errors:
            self.report.errors.append(message)

    def warning(self, message: str) -> None:
        if message not in self.report.warnings:
            self.report.warnings.append(message)

    def path(self, relative: str) -> Path:
        legacy = self.root / relative
        if legacy.exists():
            return legacy
        alias = PATH_ALIASES.get(relative)
        if alias is not None:
            candidate = self.root / alias
            if candidate.exists():
                return candidate
        cache_prefix = "working/source-cache/"
        normalized = relative.replace("\\", "/")
        if normalized.startswith(cache_prefix):
            candidate = self.root / "01-source-ingestion" / "cache" / normalized[len(cache_prefix):]
            if candidate.exists():
                return candidate
        return legacy

    def list_field(self, record: dict[str, Any], field: str, context: str, *, required: bool = False) -> list[Any]:
        """Return a list field or report its stable schema error without throwing."""
        if field not in record:
            if required:
                self.error(f"{context} missing {field}")
            return []
        value = record[field]
        if not isinstance(value, list):
            self.error(f"{context} {field} must be a list")
            return []
        return value

    def json(self, relative: str, required: bool = False) -> Any:
        if relative in self.json_cache:
            return self.json_cache[relative]
        path = self.path(relative)
        if not path.exists():
            if required:
                self.error(f"missing required {relative}")
            return None
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.error(f"{relative} invalid JSON: {exc}")
            return None
        self.json_cache[relative] = value
        return value

    def json_object(self, relative: str, required: bool = False) -> dict[str, Any] | None:
        value = self.json(relative, required)
        if value is not None and not isinstance(value, dict):
            self.error(f"{relative} must be a JSON object")
            return None
        return value

    def jsonl(self, relative: str, required: bool = False) -> list[Any]:
        if relative in self.jsonl_cache:
            return self.jsonl_cache[relative]
        path = self.path(relative)
        if not path.exists():
            if required:
                self.error(f"missing required {relative}")
            return []
        rows: list[Any] = []
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as exc:
            self.error(f"{relative} unreadable: {exc}")
            return rows
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                self.error(f"{relative}:{number} invalid JSON: {exc.msg}")
                continue
            if not isinstance(row, dict):
                self.error(f"{relative}:{number} record must be a JSON object")
                continue
            rows.append(row)
        self.jsonl_cache[relative] = rows
        return rows

    def require_files(self) -> None:
        for number in range(1, self.stage + 1):
            for relative in REQUIRED[number]:
                if not self.path(relative).exists():
                    self.error(f"missing required {relative}")
        if self.stage >= 9 and not list(self.path("08-storyboard/shards").glob("*/manifest.json")):
            self.error("missing required 08-storyboard/shards/*/manifest.json")

    def unique_ids(self, rows: list[dict[str, Any]], field_name: str, kind: str, location: str) -> set[str]:
        values: set[str] = set()
        pattern = ID_PATTERNS[kind]
        for row in rows:
            value = row.get(field_name)
            if not isinstance(value, str) or not pattern.fullmatch(value):
                self.error(f"malformed {field_name} in {location}")
                continue
            if value in values:
                self.error(f"duplicate {field_name} {value}")
            values.add(value)
        return values

    def decision_index(self, state: dict[str, Any] | None) -> None:
        if state is None:
            return
        records = state.get("pending_decisions", [])
        if not isinstance(records, list):
            self.error("workflow pending_decisions must be a list")
            return
        for record in records:
            if not isinstance(record, dict):
                self.error("malformed decision record")
                continue
            decision_id = record.get("decision_id")
            if not isinstance(decision_id, str):
                self.error("malformed decision_id guard")
                continue
            if not decision_id.strip():
                self.error("missing decision_id")
                continue
            if not ID_PATTERNS["decision"].fullmatch(decision_id):
                self.error(f"malformed decision_id {decision_id}")
                continue
            if decision_id in self.decision_ids:
                self.error(f"duplicate decision_id {decision_id}")
                continue
            self.decision_ids.add(decision_id)
            stage = record.get("stage")
            if not isinstance(stage, int) or isinstance(stage, bool) or not 1 <= stage <= 10:
                self.error(f"decision {decision_id} invalid stage")
                continue
            if stage > self.stage:
                self.warning(f"future decision ignored {decision_id}")
                continue
            valid = True
            status = record.get("status")
            if status not in VALID_STATUSES:
                self.error(f"decision {decision_id} invalid status")
                valid = False
            for field in ("decision_type", "scope"):
                if field in record and not isinstance(record[field], (str, dict)):
                    self.error(f"decision {decision_id} invalid {field}")
                    valid = False
            resolution = record.get("resolution")
            if status == "approved" and resolution is None:
                self.error(f"decision {decision_id} approved without resolution")
                valid = False
            if isinstance(resolution, dict):
                if status == "approved" and resolution.get("outcome") != "approved":
                    self.error(f"decision {decision_id} approved resolution invalid")
                    valid = False
                artifacts = resolution.get("approved_artifacts")
                if artifacts is not None:
                    if not isinstance(artifacts, list):
                        self.error(f"decision {decision_id} approved_artifacts must be a list")
                        valid = False
                    else:
                        valid = self._validate_artifact_evidence(artifacts, f"decision {decision_id}") and valid
            elif status == "approved" and not isinstance(resolution, str):
                self.error(f"decision {decision_id} approved resolution invalid")
                valid = False
            if valid:
                self.decisions[decision_id] = record

    def _owner_stage(self, path: str) -> int | None:
        name = path.replace("\\", "/")
        if name.startswith(("02-story-analysis/",)):
            return 3
        if name.startswith(("03-story-atoms/",)):
            return 4
        if name.startswith(("04-story-graph/",)):
            return 5
        if name.startswith(("05-story-foundation/",)):
            return 6
        if name.startswith(("06-screenplay/",)):
            return 7
        if name.startswith(("07-entity-assets/",)):
            return 8
        if name.startswith(("08-storyboard/",)):
            return 9
        if name.startswith(("09-release/",)):
            return 10
        if name.startswith(("working/source-cache/", "01-source-ingestion/", "source-", "01-extraction")):
            return 2
        if name in {"project-config.json", "source-inventory.json", "workflow-state.json", "package-manifest.json"}:
            return 1
        return None

    def _validate_artifact_evidence(self, artifacts: list[Any], context: str) -> bool:
        valid = True
        for artifact in artifacts:
            if isinstance(artifact, str):
                if self._owner_stage(artifact) is not None:
                    self.warning(f"{context} legacy artifact path lacks hash {artifact}")
                    continue
                self.error(f"{context} artifact evidence must be an object")
                valid = False
                continue
            if not isinstance(artifact, dict):
                self.error(f"{context} artifact evidence must be an object")
                valid = False
                continue
            path, digest = artifact.get("path"), artifact.get("sha256")
            if not isinstance(path, str) or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                self.error(f"{context} artifact evidence malformed")
                valid = False
                continue
            file_path = self.path(path)
            if not file_path.is_file():
                self.error(f"{context} artifact evidence missing {path}")
                valid = False
                continue
            try:
                actual = hashlib.sha256(file_path.read_bytes()).hexdigest()
            except OSError as exc:
                self.error(f"{context} artifact evidence unreadable {path}: {exc.__class__.__name__}")
                valid = False
                continue
            if actual != digest:
                self.error(f"{context} artifact evidence hash mismatch {path}")
                valid = False
        return valid

    def approved_decision(self, stage: int, required_suffix: str | None = None) -> bool:
        """Only a unique, stage-matched decision can authorize its review gate."""
        prefix = f"DEC-{stage:03d}"
        for decision_id, record in self.decisions.items():
            if not decision_id.startswith(prefix) or record.get("stage") != stage:
                continue
            if required_suffix and not decision_id.startswith(f"{prefix}{required_suffix}"):
                continue
            resolution = record.get("resolution")
            # Legacy, human-recorded resolutions retain authority only because
            # they are bound to a unique record and exact stage; a bare status
            # never does. New artifact-bearing approvals must be structured.
            outcome_ok = isinstance(resolution, str) and bool(resolution.strip())
            outcome_ok = outcome_ok or (isinstance(resolution, dict) and resolution.get("outcome") == "approved")
            if record.get("status") == "approved" and outcome_ok:
                return True
        return False

    def workflow(self) -> dict[str, Any] | None:
        state = self.json_object("workflow-state.json", required=self.stage >= 1)
        if state is None:
            return None
        current = state.get("current_stage")
        if not isinstance(current, int) or isinstance(current, bool) or not 1 <= current <= 10:
            self.error("workflow current_stage must be an integer from 1 through 10")
        stages = state.get("stages")
        global_artifacts = state.get("approved_artifacts", [])
        if not isinstance(global_artifacts, list):
            self.error("workflow approved_artifacts must be a list")
        else:
            current: list[Any] = []
            for item in global_artifacts:
                if isinstance(item, dict) and isinstance(item.get("path"), str) and (owner := self._owner_stage(item["path"])) is not None and owner > self.stage:
                    self.warning(f"future artifact ignored {item['path']}")
                elif isinstance(item, str) and (owner := self._owner_stage(item)) is not None and owner > self.stage:
                    self.warning(f"future legacy artifact ignored {item}")
                else:
                    current.append(item)
            self._validate_artifact_evidence(current, "workflow approved_artifacts")
        if not isinstance(stages, dict):
            self.error("workflow stages must be an object")
        else:
            for key, value in stages.items():
                if not re.fullmatch(r"stage_(?:0[1-9]|10)", key):
                    self.error(f"workflow malformed stage record {key}")
                    continue
                if int(key[-2:]) > self.stage:
                    self.warning(f"future workflow stage ignored {key}")
                    continue
                if not isinstance(value, dict):
                    self.error(f"workflow malformed stage record {key}")
                    continue
                if value.get("status") not in VALID_STATUSES:
                    self.error(f"workflow invalid stage status {key}")
            for number in range(1, min(self.stage, 10) + 1):
                key = f"stage_{number:02d}"
                record = stages.get(key)
                if record is None:
                    self.warning(f"workflow missing {key}")
                elif number in REVIEW_GATES and record.get("status") == "approved" and not self.approved_decision(number, "B" if number == 8 else None):
                    self.error(f"workflow {key} approval lacks decision evidence")
                if isinstance(record, dict) and isinstance(record.get("approved_artifacts"), list):
                    self._validate_artifact_evidence(record["approved_artifacts"], f"workflow {key}")
        return state

    def manifest(self) -> None:
        manifest = self.json_object("package-manifest.json", required=self.stage >= 1)
        if manifest is None:
            return
        artifacts = manifest.get("artifacts", [])
        if not isinstance(artifacts, list):
            self.error("package manifest artifacts must be a list")
            return
        seen: set[str] = set()
        for artifact in artifacts:
            if not isinstance(artifact, dict):
                self.error("package manifest artifact must be an object")
                continue
            declared_stage = artifact.get("stage")
            if isinstance(declared_stage, int) and not isinstance(declared_stage, bool) and declared_stage > self.stage:
                self.warning(f"future manifest artifact ignored stage {declared_stage}")
                continue
            path = artifact.get("path")
            if path is None and "paths" in artifact:
                paths = artifact.get("paths")
                if not isinstance(paths, list):
                    self.error("package manifest artifact paths must be a list")
                    continue
                for listed_path in paths:
                    if isinstance(listed_path, str) and (owner := self._owner_stage(listed_path)) is not None and owner > self.stage:
                        self.warning(f"future manifest artifact ignored {listed_path}")
                        continue
                    if not isinstance(listed_path, str) or not self.path(listed_path).is_file():
                        self.error(f"package manifest missing artifact {listed_path}")
                continue
            if not isinstance(path, str) or not path:
                self.error("package manifest artifact missing path")
                continue
            if (owner := self._owner_stage(path)) is not None and owner > self.stage:
                self.warning(f"future manifest artifact ignored {path}")
                continue
            if path in seen:
                self.error(f"package manifest duplicate path {path}")
            seen.add(path)
            artifact_path = self.path(path)
            if not artifact_path.is_file():
                self.error(f"package manifest missing artifact {path}")
            digest = artifact.get("sha256")
            if digest is not None:
                if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                    self.error(f"package manifest invalid sha256 {path}")
                elif artifact_path.is_file():
                    try:
                        actual = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
                    except OSError as exc:
                        self.error(f"package manifest unreadable artifact {path}: {exc.__class__.__name__}")
                    else:
                        if actual != digest:
                            self.error(f"package manifest hash mismatch {path}")

    def source(self) -> tuple[set[str], set[str], dict[str, str], set[str]]:
        index = self.json_object("source-index.json", required=self.stage >= 2)
        segments = self.jsonl("source-segments.jsonl", required=self.stage >= 2)
        anchors: set[str] = set()
        source_ids: set[str] = set()
        if index is not None:
            sources = index.get("sources")
            if sources is None and isinstance(index.get("source_id"), str):
                sources = [index]
            if sources is None:
                sources = []
            if not isinstance(sources, list):
                self.error("source-index sources must be a list")
            else:
                for source in sources:
                    if not isinstance(source, dict):
                        self.error("source-index source must be an object")
                        continue
                    source_id = source.get("source_id")
                    if not isinstance(source_id, str) or not ID_PATTERNS["source"].fullmatch(source_id):
                        self.error("malformed source_id in source-index")
                        continue
                    if source_id in source_ids:
                        self.error(f"duplicate source_id {source_id}")
                    source_ids.add(source_id)
                    listed = source.get("anchors", [])
                    if not isinstance(listed, list):
                        self.error(f"source-index anchors must be a list for {source_id}")
                    else:
                        anchors.update(value for value in listed if isinstance(value, str))
        segment_ids = self.unique_ids(segments, "segment_id", "segment", "source-segments.jsonl")
        segment_caches: dict[str, str] = {}
        for segment in segments:
            source = segment.get("source")
            source_id = segment.get("source_id") if isinstance(segment.get("source_id"), str) else source.get("source_id") if isinstance(source, dict) else None
            if source_ids and source_id not in source_ids:
                self.error(f"segment {segment.get('segment_id')} unknown source {source_id}")
            anchors_to_check = [(key, segment[key]) for key in ("start_anchor", "end_anchor") if key in segment]
            if isinstance(segment.get("start"), dict):
                anchors_to_check.append(("start_anchor", segment["start"].get("anchor")))
            for key, anchor in anchors_to_check:
                if isinstance(anchor, dict):
                    continue
                if not isinstance(anchor, str) or (anchors and anchor not in anchors):
                    self.error(f"segment {segment.get('segment_id')} unknown source anchor {anchor}")
                elif isinstance(anchor, str):
                    anchors.add(anchor)
            cache = segment.get("cache_path") if isinstance(segment.get("cache_path"), str) else segment.get("cache", {}).get("path") if isinstance(segment.get("cache"), dict) else None
            if not isinstance(cache, str) or not cache:
                self.error(f"segment {segment.get('segment_id')} missing cache_path")
            elif self.path(cache).exists() is False:
                self.error(f"segment {segment.get('segment_id')} missing cache {cache}")
            else:
                segment_caches[segment.get("segment_id", "")] = cache
        return anchors, segment_ids, segment_caches, source_ids

    def atoms_and_graph(self, anchors: set[str], segment_ids: set[str], segment_caches: dict[str, str], source_ids: set[str]) -> tuple[set[str], set[str], set[str]]:
        source_rows = self.jsonl("03-story-atoms/story-atoms.jsonl", required=self.stage >= 4)
        source_atoms = self.unique_ids(source_rows, "atom_id", "source_atom", "story-atoms.jsonl")
        for atom in source_rows:
            refs = atom.get("source_anchor_ids")
            if refs is None:
                raw_anchors = self.list_field(atom, "raw_anchors", f"source atom {atom.get('atom_id')}", required=True)
                refs = raw_anchors
            elif not isinstance(refs, list):
                self.error(f"source atom {atom.get('atom_id')} source_anchor_ids must be a list")
                refs = []
            if not isinstance(refs, list) or not refs:
                self.error(f"source atom {atom.get('atom_id')} missing source anchors")
                continue
            for ref in refs:
                if isinstance(ref, str) and ref in anchors:
                    continue
                if isinstance(ref, dict):
                    self._validate_raw_anchor(atom.get("atom_id"), ref, segment_ids, segment_caches, source_ids)
                    continue
                self.error(f"source atom {atom.get('atom_id')} unknown source anchor {ref}")
        arcs: set[str] = set()
        if self.stage >= 5 or self.path("04-story-graph/story-arcs.json").exists():
            arcs_doc = self.json_object("04-story-graph/story-arcs.json", required=self.stage >= 5)
            arc_rows = arcs_doc.get("arcs", []) if isinstance(arcs_doc, dict) else []
            if arcs_doc is not None and not isinstance(arc_rows, list):
                self.error("story-arcs arcs must be a list")
            arcs = self.unique_ids([row for row in arc_rows if isinstance(row, dict)], "arc_id", "arc", "story-arcs.json")
            for arc in arc_rows if isinstance(arc_rows, list) else []:
                if not isinstance(arc, dict):
                    self.error("story-arcs entry must be an object")
                    continue
                for atom_id in self.list_field(arc, "primary_atom_ids", f"arc {arc.get('arc_id')}", required=True):
                    if atom_id not in source_atoms:
                        self.error(f"arc {arc.get('arc_id')} unknown source atom {atom_id}")
            graph = self.json_object("04-story-graph/atom-graph.json", required=self.stage >= 5)
            if isinstance(graph, dict):
                for atom_id in self.list_field(graph, "source_atom_ids", "atom graph", required=True):
                    if atom_id not in source_atoms:
                        self.error(f"atom graph unknown source atom {atom_id}")
                nodes = graph.get("nodes", [])
                if not isinstance(nodes, list):
                    self.error("atom graph nodes must be a list")
                else:
                    seen_nodes: set[str] = set()
                    for node in nodes:
                        if not isinstance(node, dict):
                            self.error("atom graph node must be an object")
                            continue
                        atom_id = node.get("atom_id")
                        if atom_id not in source_atoms:
                            self.error(f"atom graph unknown source atom {atom_id}")
                        if atom_id in seen_nodes:
                            self.error(f"atom graph duplicate node {atom_id}")
                        seen_nodes.add(atom_id)
                        if node.get("primary_arc_id") not in arcs:
                            self.error(f"atom graph unknown arc {node.get('primary_arc_id')}")
        return source_atoms, set(), arcs

    def _validate_raw_anchor(self, atom_id: Any, anchor: dict[str, Any], segment_ids: set[str], segment_caches: dict[str, str], source_ids: set[str]) -> None:
        source_id = anchor.get("source_id")
        segment_id = anchor.get("segment_id")
        cache_path = anchor.get("cache_path")
        if source_ids and source_id not in source_ids:
            self.error(f"source atom {atom_id} unknown source {source_id}")
        if not isinstance(segment_id, str) or segment_id not in segment_ids:
            self.error(f"source atom {atom_id} unknown source anchor segment {segment_id}")
            return
        if cache_path != segment_caches.get(segment_id):
            self.error(f"source atom {atom_id} source anchor cache mismatch {segment_id}")
            return
        locator = anchor.get("text_locator")
        exact_text = locator.get("exact_text") if isinstance(locator, dict) else anchor.get("exact_text")
        if not isinstance(exact_text, str) or not exact_text:
            self.error(f"source atom {atom_id} source anchor missing exact text {segment_id}")
            return
        try:
            raw = self.path(cache_path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return
        if exact_text not in raw:
            self.error(f"source atom {atom_id} source anchor text mismatch {segment_id}")

    def foundation(self, source_atoms: set[str], arcs: set[str]) -> tuple[set[str], set[str]]:
        adaptation_rows = self.jsonl("05-story-foundation/adaptation-atoms.jsonl", required=self.stage >= 6)
        adaptation_atoms = self.unique_ids(adaptation_rows, "atom_id", "adaptation_atom", "adaptation-atoms.jsonl")
        for atom in adaptation_rows:
            served = self.list_field(atom, "served_source_atom_ids", f"adaptation atom {atom.get('atom_id')}", required=True)
            if not served:
                self.error(f"adaptation atom {atom.get('atom_id')} served_source_atom_ids must be non-empty")
            else:
                for item in served:
                    if item not in source_atoms:
                        self.error(f"adaptation atom {atom.get('atom_id')} unknown served source atom {item}")
        beats = self.jsonl("05-story-foundation/adaptation-beats.jsonl", required=self.stage >= 6)
        beat_ids = self.unique_ids(beats, "beat_id", "beat", "adaptation-beats.jsonl")
        for beat in beats:
            arc_id = beat.get("arc_id")
            if arcs and arc_id not in arcs:
                self.error(f"beat {beat.get('beat_id')} unknown arc {arc_id}")
            for item in self.list_field(beat, "source_atom_ids", f"beat {beat.get('beat_id')}", required=True):
                if item not in source_atoms:
                    self.error(f"beat {beat.get('beat_id')} unknown source atom {item}")
            for item in self.list_field(beat, "adaptation_atom_ids", f"beat {beat.get('beat_id')}", required=True):
                if item not in adaptation_atoms:
                    self.error(f"beat {beat.get('beat_id')} unknown adaptation atom {item}")
        return adaptation_atoms, beat_ids

    def screenplay(self, source_atoms: set[str], adaptation_atoms: set[str], beats: set[str], arcs: set[str]) -> tuple[set[str], set[str]]:
        claims = self.jsonl("06-screenplay/approved-action-claims.jsonl", required=self.stage >= 7)
        claim_ids = self.unique_ids(claims, "claim_id", "claim", "approved-action-claims.jsonl")
        scenes = self.jsonl("06-screenplay/scenes.jsonl", required=self.stage >= 7)
        scene_ids = self.unique_ids(scenes, "scene_id", "scene", "scenes.jsonl")
        for scene in scenes:
            scene_id = scene.get("scene_id")
            if arcs and scene.get("arc_id") not in arcs:
                self.error(f"scene {scene_id} unknown arc {scene.get('arc_id')}")
            for beat_id in self.list_field(scene, "beat_ids", f"scene {scene_id}", required=True):
                if beat_id not in beats:
                    self.error(f"scene {scene_id} unknown beat {beat_id}")
            for atom_id in self.list_field(scene, "source_atom_ids", f"scene {scene_id}", required=True):
                if atom_id not in source_atoms:
                    self.error(f"scene {scene_id} unknown source atom {atom_id}")
            for atom_id in self.list_field(scene, "adaptation_atom_ids", f"scene {scene_id}", required=True):
                if atom_id not in adaptation_atoms:
                    self.error(f"scene {scene_id} unknown adaptation atom {atom_id}")
            for claim_id in self.list_field(scene, "action_claim_ids", f"scene {scene_id}", required=False):
                if claim_id not in claim_ids:
                    self.error(f"scene {scene_id} unknown action claim {claim_id}")
        for claim in claims:
            if claim.get("scene_id") not in scene_ids:
                self.error(f"action claim {claim.get('claim_id')} unknown scene {claim.get('scene_id')}")
        return scene_ids, claim_ids

    def entities(self, scenes: set[str]) -> set[str]:
        state = self.json_object("workflow-state.json")
        stage_record = state.get("stages", {}).get("stage_08", {}) if isinstance(state, dict) and isinstance(state.get("stages"), dict) else {}
        first_gate = self.approved_decision(8, "A")
        final_lock = self.stage >= 9 or stage_record.get("status") == "approved" or self.path("07-entity-assets/entity-registry.json").exists()
        if first_gate or final_lock:
            self.jsonl("07-entity-assets/entity-cards.jsonl", required=True)
        if final_lock:
            for relative in ("07-entity-assets/entity-registry.json", "07-entity-assets/scene-entity-backfill.json", "07-entity-assets/resource-requirements.json"):
                if not self.path(relative).exists():
                    self.error(f"missing required {relative}")
        registry = self.json_object("07-entity-assets/entity-registry.json", required=final_lock)
        if registry is None:
            return set()
        entities = registry.get("entities") if isinstance(registry, dict) else None
        if not isinstance(entities, list):
            self.error("entity registry entities must be a list")
            return set()
        if not self.approved_decision(8, "B"):
            self.error("entity registry requires approved DEC-008B")
        ids = self.unique_ids([item for item in entities if isinstance(item, dict)], "entity_id", "entity", "entity-registry.json")
        declared: dict[str, set[str]] = {}
        for entity in entities:
            if not isinstance(entity, dict):
                self.error("entity registry entry must be an object")
                continue
            entity_id = entity.get("entity_id")
            appearances = entity.get("scene_ids", entity.get("appears_in_scenes", []))
            if not isinstance(appearances, list):
                self.error(f"entity {entity_id} scene appearances must be a list")
                continue
            declared[entity_id] = set(item for item in appearances if isinstance(item, str))
            for scene_id in declared[entity_id]:
                if scenes and scene_id not in scenes:
                    self.error(f"entity {entity_id} unknown scene {scene_id}")
        backfill = self.json_object("07-entity-assets/scene-entity-backfill.json", required=False)
        reverse: dict[str, set[str]] = {}
        if isinstance(backfill, dict):
            mapping = backfill.get("entities_by_scene")
            if not isinstance(mapping, dict):
                self.error("scene entity backfill must contain entities_by_scene")
            else:
                for scene_id, entity_ids in mapping.items():
                    if scenes and scene_id not in scenes:
                        self.error(f"entity backfill unknown scene {scene_id}")
                    if not isinstance(entity_ids, list):
                        self.error(f"entity backfill {scene_id} must be a list")
                        continue
                    for entity_id in entity_ids:
                        reverse.setdefault(entity_id, set()).add(scene_id)
        for entity_id, scene_ids in declared.items():
            expected = reverse.get(entity_id, set())
            if expected and expected != scene_ids:
                for scene_id in sorted(expected ^ scene_ids):
                    self.error(f"appearance map mismatch {entity_id} {scene_id}")
            # Minimal packages can put entity IDs directly on scenes instead of a backfill file.
            for scene in self.jsonl("06-screenplay/scenes.jsonl"):
                if entity_id in scene.get("entity_ids", [] if isinstance(scene.get("entity_ids", []), list) else []):
                    if scene.get("scene_id") not in scene_ids:
                        self.error(f"appearance map mismatch {entity_id} {scene.get('scene_id')}")
        return ids

    def storyboard(self, scene_ids: set[str], claim_ids: set[str], entity_ids: set[str]) -> None:
        manifests = sorted(self.path("08-storyboard/shards").glob("*/manifest.json"))
        for manifest_path in manifests:
            relative = manifest_path.relative_to(self.root).as_posix()
            manifest = self.json_object(relative)
            if not isinstance(manifest, dict):
                continue
            board = manifest_path.parent
            required_files = {"shots.jsonl", "shot-derived.jsonl", "shot-prompts.jsonl", "shot-continuity.json", "entity-shot-appearance.json", "storyboard-qc.json", "arc-master-digest.json"}
            listed_files = self.list_field(manifest, "files", f"storyboard manifest {manifest.get('shard_id')}", required=True)
            if not all(isinstance(name, str) for name in listed_files):
                self.error(f"storyboard manifest {manifest.get('shard_id')} files must contain strings")
            for filename in sorted(required_files):
                if filename not in listed_files:
                    self.error(f"storyboard manifest {manifest.get('shard_id')} missing declared {filename}")
                if not (board / filename).is_file():
                    self.error(f"missing required {(board / filename).relative_to(self.root).as_posix()}")
            shots_path = board / "shots.jsonl"
            rows = self.jsonl(shots_path.relative_to(self.root).as_posix())
            shot_ids = self.unique_ids(rows, "shot_id", "shot", str(shots_path.name))
            for row in rows:
                shot_id = row.get("shot_id")
                if row.get("scene_id") not in scene_ids:
                    self.error(f"shot {shot_id} unknown scene {row.get('scene_id')}")
                duration = row.get("duration_seconds")
                if not isinstance(duration, (int, float)) or isinstance(duration, bool) or duration <= 0:
                    self.error(f"shot {shot_id} invalid duration_seconds")
                refs = row.get("entity_ids")
                if not isinstance(refs, list):
                    self.error(f"shot {shot_id} entity_ids must be a list")
                else:
                    for entity_id in refs:
                        if entity_id not in entity_ids:
                            self.error(f"shot {shot_id} unknown entity {entity_id}")
            digest_path = board / "arc-master-digest.json"
            if not digest_path.exists():
                self.error(f"missing required {digest_path.relative_to(self.root).as_posix()}")
                continue
            digest = self.json_object(digest_path.relative_to(self.root).as_posix())
            if not isinstance(digest, dict):
                continue
            listed = digest.get("ordered_shot_ids")
            if listed != [row.get("shot_id") for row in rows]:
                self.error(f"storyboard digest shot order mismatch {manifest.get('arc_id')}")
            digest_rows = digest.get("shots")
            if isinstance(digest_rows, list) and len(digest_rows) == len(rows):
                for declared, row in zip(digest_rows, rows):
                    if not isinstance(declared, dict) or declared.get("authored_row_sha256") != _sha256_json(row):
                        self.error(f"storyboard digest row hash mismatch {row.get('shot_id')}")
            else:
                self.error(f"storyboard digest rows mismatch {manifest.get('arc_id')}")
            derived_path = board / "shot-derived.jsonl"
            derived: list[dict[str, Any]] = []
            if derived_path.is_file():
                derived = self.jsonl(derived_path.relative_to(self.root).as_posix())
                if [row.get("shot_id") for row in derived] != [row.get("shot_id") for row in rows]:
                    self.error(f"storyboard derived shot order mismatch {manifest.get('arc_id')}")
                for expected_order, row in enumerate(derived, 1):
                    if row.get("shot_order") != expected_order:
                        self.error(f"storyboard derived order mismatch {row.get('shot_id')}")
                    for claim_id in self.list_field(row, "claim_ids", f"shot {row.get('shot_id')}", required=True):
                        if claim_id not in claim_ids:
                            self.error(f"shot {row.get('shot_id')} unknown action claim {claim_id}")
                    style_ids = self.list_field(row, "style_entity_ids", f"shot {row.get('shot_id')}")
                    costume_ids = self.list_field(row, "costume_entity_ids", f"shot {row.get('shot_id')}")
                    for entity_id in style_ids + costume_ids:
                        if entity_id not in entity_ids:
                            self.error(f"shot {row.get('shot_id')} unknown entity {entity_id}")
            continuity_path = board / "shot-continuity.json"
            if continuity_path.is_file():
                continuity = self.json_object(continuity_path.relative_to(self.root).as_posix())
                if isinstance(continuity, dict):
                    handoffs = continuity.get("handoffs", [])
                    if not isinstance(handoffs, list):
                        self.error(f"storyboard continuity handoffs malformed {manifest.get('arc_id')}")
                    elif len(handoffs) != max(0, len(rows) - 1):
                        self.error(f"storyboard continuity handoff coverage mismatch {manifest.get('arc_id')}")
                    else:
                        derived_by_id = {row.get("shot_id"): row for row in derived}
                        for previous, following, handoff in zip(rows, rows[1:], handoffs):
                            prior_derived, following_derived = derived_by_id.get(previous.get("shot_id")), derived_by_id.get(following.get("shot_id"))
                            if not isinstance(handoff, dict) or handoff.get("from_shot") != previous.get("shot_id") or handoff.get("to_shot") != following.get("shot_id") or not isinstance(prior_derived, dict) or not isinstance(following_derived, dict) or handoff.get("end_state") != prior_derived.get("end_state") or handoff.get("start_state") != following_derived.get("start_state"):
                                self.error(f"storyboard continuity mismatch {previous.get('shot_id')}")
                    timecodes = continuity.get("timecodes", [])
                    expected_start = 0
                    if not isinstance(timecodes, list) or len(timecodes) != len(rows):
                        self.error(f"storyboard timecode coverage mismatch {manifest.get('arc_id')}")
                    else:
                        for shot, timecode in zip(rows, timecodes):
                            expected_end = expected_start + shot.get("duration_seconds", 0)
                            if not isinstance(timecode, dict) or timecode.get("shot_id") != shot.get("shot_id") or timecode.get("start_seconds") != expected_start or timecode.get("end_seconds") != expected_end:
                                self.error(f"storyboard timecode mismatch {shot.get('shot_id')}")
                            expected_start = expected_end
            prompts_path = board / "shot-prompts.jsonl"
            if prompts_path.is_file():
                prompts = self.jsonl(prompts_path.relative_to(self.root).as_posix())
                if [row.get("shot_id") for row in prompts] != [row.get("shot_id") for row in rows]:
                    self.error(f"storyboard prompt shot order mismatch {manifest.get('arc_id')}")
                for prompt in prompts:
                    for field in ("global_context", "shot_context", "static", "dynamic", "first_frame", "motion", "negative"):
                        if not isinstance(prompt.get(field), str):
                            self.error(f"shot prompt {prompt.get('shot_id')} invalid {field}")
                    if not isinstance(prompt.get("entity_context"), list):
                        self.error(f"shot prompt {prompt.get('shot_id')} entity_context must be a list")
            appearances_path = board / "entity-shot-appearance.json"
            if appearances_path.exists():
                appearances = self.json_object(appearances_path.relative_to(self.root).as_posix())
                if isinstance(appearances, dict):
                    by_shot, by_entity = appearances.get("by_shot"), appearances.get("by_entity")
                    if not isinstance(by_shot, dict) or not isinstance(by_entity, dict):
                        self.error(f"storyboard entity appearance schema mismatch {manifest.get('arc_id')}")
                    else:
                        canonical_by_shot = {row.get("shot_id"): row.get("entity_ids") for row in rows}
                        expected_by_entity: dict[str, list[str]] = {}
                        for shot_id, ids in by_shot.items():
                            if shot_id not in shot_ids or not isinstance(ids, list):
                                self.error(f"storyboard entity appearance invalid shot {shot_id}")
                                continue
                            if ids != canonical_by_shot.get(shot_id):
                                self.error(f"storyboard entity appearance mismatch shot {shot_id}")
                            for entity_id in ids:
                                expected_by_entity.setdefault(entity_id, []).append(shot_id)
                                if entity_id not in entity_ids:
                                    self.error(f"storyboard entity appearance mismatch {entity_id} {shot_id}")
                        if set(by_shot) != set(canonical_by_shot):
                            self.error(f"storyboard entity appearance shot coverage mismatch {manifest.get('arc_id')}")
                        if by_entity != expected_by_entity:
                            self.error(f"storyboard entity appearance reverse mismatch {manifest.get('arc_id')}")

    def release(self) -> None:
        master = self.json_object("09-release/master-shot-index.json", required=True)
        slices = self.json_object("09-release/release-slices.json", required=True)
        profiles = self.json_object("09-release/release-profiles.json", required=True)
        if isinstance(master, dict) and isinstance(slices, dict):
            master_ids = master.get("shot_ids")
            if not isinstance(master_ids, list):
                master_ids = [item.get("shot_id") for item in master.get("shots", []) if isinstance(item, dict)]
            slice_rows = slices.get("slices", [])
            if isinstance(master_ids, list) and isinstance(slice_rows, list):
                profile_rows = profiles.get("profiles", []) if isinstance(profiles, dict) else []
                profile_ids = [item.get("profile_id") for item in profile_rows if isinstance(item, dict) and isinstance(item.get("profile_id"), str)]
                if profile_ids:
                    for profile_id in profile_ids:
                        scoped = [item for item in slice_rows if isinstance(item, dict) and item.get("profile_id") == profile_id]
                        self.report.errors.extend(message for message in validate_release(master_ids, scoped) if message not in self.report.errors)
                else:
                    self.report.errors.extend(message for message in validate_release(master_ids, slice_rows) if message not in self.report.errors)
            if not isinstance(master.get("source_shot_hash"), str) or not re.fullmatch(r"[0-9a-f]{64}", master.get("source_shot_hash", "")):
                self.error("release master frozen identity missing")
        release_paths = ["09-release/master-shot-index.json", "09-release/release-profiles.json", "09-release/release-slices.json", "09-release/natural-cut-candidates.json", "09-release/final-qc.json"]
        if all(self.path(item).exists() for item in release_paths) and list(self.path("08-storyboard/shards").glob("*/manifest.json")):
            for message in validate_release_package(self.root):
                self.error(f"release: {message}")

    def validate(self) -> Report:
        self.require_files()
        state = self.json_object("workflow-state.json", required=self.stage >= 1)
        self.decision_index(state)
        self.workflow()
        self.manifest()
        anchors: set[str] = set()
        segment_ids: set[str] = set()
        segment_caches: dict[str, str] = {}
        source_ids: set[str] = set()
        source_atoms: set[str] = set()
        adaptation_atoms: set[str] = set()
        beats: set[str] = set()
        arcs: set[str] = set()
        scenes: set[str] = set()
        claims: set[str] = set()
        if self.stage >= 2:
            anchors, segment_ids, segment_caches, source_ids = self.source()
        if self.stage >= 4:
            source_atoms, _, arcs = self.atoms_and_graph(anchors, segment_ids, segment_caches, source_ids)
        if self.stage >= 6:
            adaptation_atoms, beats = self.foundation(source_atoms, arcs)
        if self.stage >= 7:
            scenes, claims = self.screenplay(source_atoms, adaptation_atoms, beats, arcs)
        entity_ids: set[str] = set()
        if self.stage >= 8:
            entity_ids = self.entities(scenes)
        if self.stage >= 9:
            self.storyboard(scenes, claims, entity_ids)
        if self.stage >= 10:
            self.release()
        return self.report


def _sha256_json(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def validate_stage(root: Path, stage: int) -> Report:
    """Validate only required artifacts through ``stage`` and report every safe defect."""
    if not isinstance(stage, int) or isinstance(stage, bool) or not 1 <= stage <= 10:
        return Report(errors=[f"invalid stage {stage}"])
    if not isinstance(root, Path):
        root = Path(root)
    if not root.is_dir():
        return Report(errors=[f"root is not a directory: {root}"])
    try:
        return PackageValidator(root, stage).validate()
    except (OSError, TypeError, ValueError, KeyError, AttributeError) as exc:
        # The public API must turn hostile/malformed package values into a
        # diagnostic instead of leaking a validator implementation exception.
        return Report(errors=[f"malformed package validation error: {exc.__class__.__name__}"])


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an ebook-adaptation package through one stage.")
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--stage", type=int, required=True, choices=range(1, 11))
    args = parser.parse_args()
    report = validate_stage(args.root, args.stage)
    if report.errors:
        print("FAIL: " + "; ".join(report.errors))
        return 1
    print("PASS: stage-aware package validation succeeded")
    for warning in report.warnings:
        print("WARN: " + warning)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

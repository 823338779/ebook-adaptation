"""Focused, dependency-free validation for the synthetic Stage-5 graph fixture."""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).parent / "stage-05-green-fixture"
PKG = ROOT / "adaptation-package"
SOURCE = ROOT / "sources" / "synthetic-beacon-ledger.md"
ALLOWED_RELATIONS = {
    "causal", "enabling", "blocking", "revealing", "goal", "relationship",
    "setup/payoff", "parallel", "temporal",
}
STATUSES = {
    "pending", "in_progress", "needs_review", "approved", "revision_required",
    "blocked", "completed",
}


def fail(message: str) -> None:
    raise AssertionError(message)


def load_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # pragma: no cover - error context is the contract
        fail(f"invalid JSON {path}: {exc}")


def load_jsonl(path: Path) -> list[dict]:
    records = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            fail(f"invalid JSONL {path}:{number}: {exc}")
    return records


def assert_dag(edges: list[tuple[str, str]], label: str) -> None:
    adjacency: dict[str, list[str]] = defaultdict(list)
    for left, right in edges:
        adjacency[left].append(right)
    visited: set[str] = set()
    active: set[str] = set()

    def visit(node: str) -> None:
        if node in active:
            fail(f"{label} cycle at {node}")
        if node in visited:
            return
        active.add(node)
        for next_node in adjacency[node]:
            visit(next_node)
        active.remove(node)
        visited.add(node)

    for node in list(adjacency):
        visit(node)


def strongly_connected_components(nodes: list[str], relations: list[dict]) -> list[set[str]]:
    """Return SCCs for the complete directed relation graph."""
    adjacency: dict[str, list[str]] = {node: [] for node in nodes}
    for relation in relations:
        adjacency[relation["from_atom_id"]].append(relation["to_atom_id"])
    index = 0
    indexes: dict[str, int] = {}
    lowlinks: dict[str, int] = {}
    stack: list[str] = []
    active: set[str] = set()
    components: list[set[str]] = []

    def visit(node: str) -> None:
        nonlocal index
        indexes[node] = index
        lowlinks[node] = index
        index += 1
        stack.append(node)
        active.add(node)
        for next_node in adjacency[node]:
            if next_node not in indexes:
                visit(next_node)
                lowlinks[node] = min(lowlinks[node], lowlinks[next_node])
            elif next_node in active:
                lowlinks[node] = min(lowlinks[node], indexes[next_node])
        if lowlinks[node] == indexes[node]:
            component: set[str] = set()
            while True:
                member = stack.pop()
                active.remove(member)
                component.add(member)
                if member == node:
                    break
            components.append(component)

    for node in nodes:
        if node not in indexes:
            visit(node)
    return components


def assert_only_reciprocal_setup_payoff_cycles(nodes: list[str], relations: list[dict]) -> None:
    """Reject every cycle except one exact two-edge reciprocal setup/payoff SCC."""
    for component in strongly_connected_components(nodes, relations):
        internal = [
            relation for relation in relations
            if relation["from_atom_id"] in component and relation["to_atom_id"] in component
        ]
        cyclic = len(component) > 1 or any(
            relation["from_atom_id"] == relation["to_atom_id"] for relation in internal
        )
        if not cyclic:
            continue
        if len(component) != 2 or len(internal) != 2:
            fail("full relation graph has a non-permitted directed cycle")
        if any(relation["relation_type"] != "setup/payoff" for relation in internal):
            fail("cycle contains a non-setup/payoff relation")
        pair_ids = {relation.get("pair_id") for relation in internal}
        directions = {relation.get("direction") for relation in internal}
        first, second = internal
        if (
            len(pair_ids) != 1
            or None in pair_ids
            or directions != {"setup_to_payoff", "payoff_to_setup"}
            or first["from_atom_id"] != second["to_atom_id"]
            or first["to_atom_id"] != second["from_atom_id"]
        ):
            fail("setup/payoff cycle is not an exact reciprocal pair")


def assert_node_arc_ownership(nodes: list[dict], arcs: list[dict], atom_ids: list[str]) -> None:
    """Require each graph node's declared primary arc to match arc membership exactly."""
    membership: dict[str, str] = {}
    for arc in arcs:
        for atom_id in arc["primary_atom_ids"]:
            if atom_id in membership:
                fail("atom belongs to more than one primary arc")
            membership[atom_id] = arc["arc_id"]
    if set(membership) != set(atom_ids):
        fail("arc membership does not cover every source atom")
    for node in nodes:
        if node.get("primary_arc_id") != membership.get(node["atom_id"]):
            fail("graph node primary_arc_id disagrees with story-arc membership")


def run_negative_self_tests() -> None:
    """Prove the two targeted gates reject isolated in-memory bad inputs."""
    # The former validator would accept this: its pair gate sees a valid reciprocal
    # PAIR-X; its causal-only DAG sees only B -> A; then it dropped all setup/payoff
    # edges before its second DAG pass. The full-SCC gate must reject the third edge.
    mixed_cycle = [
        {"relation_type": "setup/payoff", "pair_id": "PAIR-X", "direction": "setup_to_payoff", "from_atom_id": "A", "to_atom_id": "B"},
        {"relation_type": "setup/payoff", "pair_id": "PAIR-X", "direction": "payoff_to_setup", "from_atom_id": "B", "to_atom_id": "A"},
        {"relation_type": "causal", "from_atom_id": "B", "to_atom_id": "A"},
    ]
    try:
        assert_only_reciprocal_setup_payoff_cycles(["A", "B"], mixed_cycle)
    except AssertionError:
        print("PASS: negative self-test rejected valid reciprocal setup/payoff pair plus extra causal B->A edge.")
    else:
        fail("negative self-test accepted a mixed setup/payoff + causal cycle")

    nodes = [{"atom_id": "A", "primary_arc_id": "ARC-002"}]
    arcs = [{"arc_id": "ARC-001", "primary_atom_ids": ["A"]}]
    try:
        assert_node_arc_ownership(nodes, arcs, ["A"])
    except AssertionError:
        print("PASS: negative self-test rejected graph-node/arc ownership mismatch.")
    else:
        fail("negative self-test accepted a graph-node/arc ownership mismatch")


def source_line_offsets(text: str) -> list[int]:
    offsets = []
    offset = 0
    for line in text.splitlines(keepends=True):
        offsets.append(offset)
        offset += len(line)
    return offsets


def main() -> None:
    required_json = [
        PKG / "project-config.json", PKG / "workflow-state.json", PKG / "package-manifest.json",
        PKG / "source-inventory.json", PKG / "source-index.json",
        PKG / "02-story-analysis" / "analysis-manifest.json",
        PKG / "03-story-atoms" / "atom-source-coverage.json",
        PKG / "03-story-atoms" / "atom-ambiguities.json",
        PKG / "04-story-graph" / "atom-graph.json",
        PKG / "04-story-graph" / "story-arcs.json",
        PKG / "working" / "source-cache" / "SHARD-001" / "manifest.json",
    ]
    for path in required_json:
        load_json(path)
    atoms = load_jsonl(PKG / "03-story-atoms" / "story-atoms.jsonl")
    segments = load_jsonl(PKG / "source-segments.jsonl")
    relations = load_jsonl(PKG / "04-story-graph" / "atom-relations.jsonl")
    state = load_json(PKG / "workflow-state.json")
    manifest = load_json(PKG / "package-manifest.json")
    inventory = load_json(PKG / "source-inventory.json")
    index = load_json(PKG / "source-index.json")
    coverage = load_json(PKG / "03-story-atoms" / "atom-source-coverage.json")
    ambiguities = load_json(PKG / "03-story-atoms" / "atom-ambiguities.json")
    graph = load_json(PKG / "04-story-graph" / "atom-graph.json")
    arcs_doc = load_json(PKG / "04-story-graph" / "story-arcs.json")
    cache_manifest = load_json(PKG / "working" / "source-cache" / "SHARD-001" / "manifest.json")

    required_root = {"project_id", "execution_mode", "current_stage", "current_arc_id", "stages", "approved_artifacts", "pending_decisions", "revision_history"}
    if not required_root <= set(state):
        fail("workflow state misses required schema roots")
    if state["execution_mode"] != "key-gates" or state["current_stage"] != 5:
        fail("workflow state has invalid execution mode/current stage")
    for stage_key, stage in state["stages"].items():
        if stage_key not in {f"stage_{n:02d}" for n in range(1, 11)} or stage["status"] not in STATUSES:
            fail("workflow state has invalid stage key or status")
    if (state["stages"]["stage_03"]["status"], state["stages"]["stage_04"]["status"], state["stages"]["stage_05"]["status"], state["stages"]["stage_06"]["status"]) != ("approved", "completed", "needs_review", "pending"):
        fail("Stage-5 review gate is invalid")
    if len(state["pending_decisions"]) != 1 or state["pending_decisions"][0]["status"] != "pending":
        fail("missing explicit Stage-5 approval decision")

    source_bytes = SOURCE.read_bytes()
    source_text = source_bytes.decode("utf-8")
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    source_info = inventory["sources"]
    if len(source_info) != 1 or source_info[0]["source_id"] != "SRC-001" or source_info[0]["sha256"] != source_hash:
        fail("source inventory hash/provenance mismatch")
    if index["source_id"] != "SRC-001" or index["source_sha256"] != source_hash or not index["coverage_complete"]:
        fail("source index hash/provenance mismatch")
    if len(segments) != 11 or index["segments"] != [segment["segment_id"] for segment in segments]:
        fail("source segment inventory mismatch")
    segment_by_id = {segment["segment_id"]: segment for segment in segments}
    if len(segment_by_id) != 11:
        fail("source segment IDs are not unique")
    expected_segment_ids = [f"SEG-{number:05d}" for number in range(1, 12)]
    if cache_manifest["source_id"] != "SRC-001" or cache_manifest["source_sha256"] != source_hash or cache_manifest["segment_ids"] != expected_segment_ids:
        fail("cache shard manifest provenance mismatch")
    cache_files = sorted(path.name for path in (PKG / "working" / "source-cache" / "SHARD-001").glob("SEG-*.txt"))
    if cache_files != [f"SEG-{number:05d}.txt" for number in range(1, 12)]:
        fail("cache shard file inventory mismatch")
    offsets = source_line_offsets(source_text)

    atom_ids = [atom["atom_id"] for atom in atoms]
    if len(atoms) != 11 or len(set(atom_ids)) != 11 or any(not atom_id.startswith("ATOM-SRC-") for atom_id in atom_ids):
        fail("source atom IDs are invalid")
    anchor_count = 0
    for atom in atoms:
        anchors = atom.get("raw_anchors", [])
        if len(anchors) != 1:
            fail(f"{atom['atom_id']} does not have exactly one direct anchor")
        anchor = anchors[0]
        segment = segment_by_id.get(anchor["segment_id"])
        if not segment or anchor["source_id"] != "SRC-001" or anchor["source_sha256"] != source_hash:
            fail(f"{atom['atom_id']} has unresolved source provenance")
        if segment["source"]["sha256"] != source_hash or segment["source"]["source_id"] != "SRC-001":
            fail(f"{atom['atom_id']} segment source provenance mismatch")
        if anchor["source_anchor"] != segment["start"]["anchor"]:
            fail(f"{atom['atom_id']} anchor does not match its segment")
        exact = anchor["text_locator"]["exact_text"]
        line = anchor["source_anchor"]["line"]
        character = anchor["source_anchor"]["character"]
        start = segment["start"]["offset"]
        end = segment["end"]["offset"]
        if offsets[line - 1] + character != start or source_text[start:end] != exact:
            fail(f"{atom['atom_id']} exact source offset/text mismatch")
        cache = PKG / anchor["cache_path"]
        if not cache.is_file() or cache.read_text(encoding="utf-8").rstrip("\r\n") != exact:
            fail(f"{atom['atom_id']} cache text mismatch")
        anchor_count += 1
    if anchor_count != 11:
        fail("incorrect direct-anchor count")
    if len(coverage["coverage"]) != 11 or sorted(record["atom_id"] for record in coverage["coverage"]) != sorted(atom_ids):
        fail("Stage-4 coverage does not resolve every atom")
    if ambiguities != [] or not (PKG / "03-story-atoms" / "atomization-report.md").is_file():
        fail("Stage-4 ambiguity/report artifacts are invalid")

    if graph["source_atom_ids"] != atom_ids or [node["atom_id"] for node in graph["nodes"]] != atom_ids:
        fail("graph changes source atom order")
    if [node["source_order"] for node in graph["nodes"]] != list(range(1, 12)):
        fail("graph node order values invalid")
    relation_ids = [relation["relation_id"] for relation in relations]
    if len(relation_ids) != len(set(relation_ids)) or len(relations) != 12:
        fail("relation count or IDs invalid")
    connected = set()
    for relation in relations:
        if relation["relation_type"] not in ALLOWED_RELATIONS:
            fail("relation type outside vocabulary")
        for atom_id in [relation["from_atom_id"], relation["to_atom_id"], *relation["evidence_atom_ids"]]:
            if atom_id not in atom_ids:
                fail("unresolved relation endpoint/evidence")
        connected.update((relation["from_atom_id"], relation["to_atom_id"]))
    if connected != set(atom_ids) or graph["validation"]["orphan_atom_ids"]:
        fail("orphan detection is invalid")
    causal_edges = [(r["from_atom_id"], r["to_atom_id"]) for r in relations if r["relation_type"] == "causal"]
    assert_dag(causal_edges, "causal graph")
    assert_only_reciprocal_setup_payoff_cycles(atom_ids, relations)
    pairs = defaultdict(list)
    for relation in relations:
        if relation["relation_type"] == "setup/payoff":
            pairs[relation.get("pair_id")].append(relation)
    if len(pairs) != 1:
        fail("incorrect setup/payoff pair count")
    pair = next(iter(pairs.values()))
    if len(pair) != 2 or {r["direction"] for r in pair} != {"setup_to_payoff", "payoff_to_setup"} or pair[0]["from_atom_id"] != pair[1]["to_atom_id"] or pair[0]["to_atom_id"] != pair[1]["from_atom_id"]:
        fail("setup/payoff records are not bidirectional")

    arcs = arcs_doc["arcs"]
    members = [atom_id for arc in arcs for atom_id in arc["primary_atom_ids"]]
    if Counter(members) != Counter(atom_ids) or len(arcs) != 2 or len(arcs[0]["primary_atom_ids"]) == len(arcs[1]["primary_atom_ids"]):
        fail("arc primary ownership or unequal-arc validation failed")
    for arc in arcs:
        order = [atom_ids.index(atom_id) for atom_id in arc["primary_atom_ids"]]
        if order != sorted(order):
            fail("arc reorders source atoms")
    assert_node_arc_ownership(graph["nodes"], arcs, atom_ids)
    if arcs[0]["exit_state"] != arcs[1]["entry_state"] or arcs[0]["handoff_to_next"] != arcs[1]["entry_state"]:
        fail("adjacent arc handoff mismatch")
    if arcs[1]["climax_atom_id"] != "ATOM-SRC-0010" or arcs_doc["validation"]["equalization_basis_used"]:
        fail("climax/order or release-balancing rule failed")

    alternatives = (PKG / "04-story-graph" / "arc-boundary-options.md").read_text(encoding="utf-8")
    expected_alternatives = {
        "Alternative A": ("0001–0007", "0008–0011", "Tradeoff"),
        "Alternative B": ("0001–0009", "0010–0011", "Tradeoff"),
        "Alternative C": ("0001–0003", "0004–0006", "0007–0011", "Tradeoff"),
        "Alternative D": ("0001–0006", "0007–0011", "Tradeoff"),
    }
    for heading, required_terms in expected_alternatives.items():
        start = alternatives.find(heading)
        if start < 0:
            fail("missing documented genuine alternative")
        section = alternatives[start: alternatives.find("###", start + 3) if alternatives.find("###", start + 3) >= 0 else len(alternatives)]
        if not all(term in section for term in required_terms) or "0010 climax are unchanged" not in section:
            fail("alternative lacks membership, tradeoff, or unchanged climax/order")
    paths = {entry["path"] for entry in manifest["artifacts"]}
    required_artifacts = {
        "source-inventory.json", "source-index.json", "source-segments.jsonl",
        "working/source-cache/SHARD-001/manifest.json", "03-story-atoms/story-atoms.jsonl",
        "03-story-atoms/atom-ambiguities.json", "03-story-atoms/atomization-report.md",
        "04-story-graph/atom-relations.jsonl", "04-story-graph/atom-graph.json",
        "04-story-graph/story-arcs.json", "04-story-graph/arc-boundary-options.md",
        "04-story-graph/story-graph-qc.md",
    }
    if not required_artifacts <= paths or len([entry for entry in manifest["artifacts"] if entry["stage"] == 5]) != 5:
        fail("package manifest is incomplete")
    run_negative_self_tests()
    print("PASS: parsed JSON/JSONL; resolved 11/11 direct anchors against source hash, offsets, segments, and caches; 11 ordered nodes; 12 allowed relations; no orphans; causal DAG and only exact reciprocal setup/payoff SCC; exact-one unequal arcs with matching graph-node ownership; matching handoff; four documented alternatives; Stage-5 needs_review schema gate; package manifest/cache provenance valid.")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)

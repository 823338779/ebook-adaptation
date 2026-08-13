from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"E:\IdeaProjects\XunBao-Pictures\心理学自助\自动版本1\adaptation-package")
INTERNAL = ROOT / "00-control/internal"

for node_md in sorted((ROOT / "06-video-package/nodes").rglob("video-node-task.md")):
    match = re.search(r"^## 负面约束\s*\n+(.+?)(?=\n+## )", node_md.read_text(encoding="utf-8"), re.M | re.S)
    if not match:
        raise ValueError(node_md)
    node_id = node_md.parent.name
    compiled_path = INTERNAL / f"compiled-tasks/{node_id}.json"
    data = json.loads(compiled_path.read_text(encoding="utf-8"))
    data["negative_prompt"] = match.group(1).strip()
    compiled_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Refresh compiled hashes after exact negative-prompt synchronization.
import hashlib
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
index_path = INTERNAL / "indices/step-06.json"
index = json.loads(index_path.read_text(encoding="utf-8"))
for node in index["nodes"]:
    node["compiled_sha256"] = sha(ROOT / node["compiled_path"])
index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(len(index["nodes"]))

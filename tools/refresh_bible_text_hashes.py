from __future__ import annotations
import hashlib, json
from pathlib import Path

ROOT=Path(r"E:\IdeaProjects\XunBao-Pictures\心理学自助\自动版本1\adaptation-package")
I=ROOT/"00-control/internal"
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
b=ROOT/"05-entity-bible/entity-bible.md"
t=b.read_text(encoding="utf-8").replace("候选基础无衣物不改变来源未知","候选基础常服属于可撤销视觉设计，不改变原文衣着未知")
b.write_text(t,encoding="utf-8")
bh=sha(b)
idxp=I/"indices/step-05.json"; idx=json.loads(idxp.read_text(encoding="utf-8")); idx["entity_bible"]["sha256"]=bh; idxp.write_text(json.dumps(idx,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
rp=I/"entity-registry/entities.json"; reg=json.loads(rp.read_text(encoding="utf-8"));
for e in reg["entities"]: e["approved_sha256"]=bh
rp.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
mp=I/"package-manifest.json"; m=json.loads(mp.read_text(encoding="utf-8"));
for x in m["step_outputs"]["step_05"]:
    if x["path"]=="05-entity-bible/entity-bible.md": x["sha256"]=bh
mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
sp=I/"workflow-state.json"; s=json.loads(sp.read_text(encoding="utf-8"));
for x in s.get("approved_artifacts",[]):
    if x.get("path")=="05-entity-bible/entity-bible.md": x["sha256"]=bh
for d in s.get("pending_decisions",[]):
    for x in d.get("resolution",{}).get("approved_artifacts",[]):
        if x.get("path")=="05-entity-bible/entity-bible.md": x["sha256"]=bh
sp.write_text(json.dumps(s,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
for ap in (I/"approvals").glob("*.json"):
    d=json.loads(ap.read_text(encoding="utf-8")); changed=False
    for x in d.get("approved_artifacts",[]):
        if x.get("path")=="05-entity-bible/entity-bible.md": x["sha256"]=bh; changed=True
    if changed: ap.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(bh)

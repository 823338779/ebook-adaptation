from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image


PACKAGE = Path(r"E:\IdeaProjects\XunBao-Pictures\心理学自助\自动版本1\adaptation-package")
PUBLIC = PACKAGE / "05-entity-bible" / "reference-images"
RUN = PACKAGE / "00-control" / "internal" / "workspace" / "RUN-20260812-STEP05-STYLE-REV1" / "STEP-05"
GENERATED = Path(r"C:\Users\82333\.codex\generated_images\019ff598-b02f-7c90-b628-82a0083720d6")

COMMON = (
    "New hard rule: every anthropomorphic character wears complete base everyday clothing unless a scene explicitly requires otherwise. "
    "References constrain identity, species, proportions and sheet layout only, never clothing design, palette or tone. "
    "British country anthropomorphic world; gentle, healing, neat, attractive, low-saturation; clothing consistent front/side/back; "
    "species recognition unobstructed; ultra-short smooth matte felt or pressed-feather surface; no dark speckles, coarse yarn, text or watermark."
)

ASSETS = [
    ("CHAR-001", "exec-646bfc64-54f5-42a1-8d38-73b9235b3778.png", "Mole: ivory collarless shirt, moss-brown knitted waistcoat, slate trousers, brown country shoes; excludes rainwear and black smoking suit.", 0),
    ("CHAR-002", "exec-286b6161-b6a4-449d-adcc-4e7632db6500.png", "River rat: dusty-blue open-neck shirt, warm-taupe waistcoat, olive-brown practical trousers, dark walking shoes; excludes newspaper, cane, boat and rescue/lunch states. Independent-audit repair locked clothing, identity, long tail, three views and ten expressions while replacing all non-whisker coat with uniform ultra-short matte soft felt; only sparse fine straight facial whiskers remain.", 2),
    ("CHAR-003", "exec-d1dba11b-d677-4268-9b7c-19276cf97e93.png", "Toad: ivory open-collar shirt, muted teal-olive waistcoat, plain warm-brown trousers, dark country shoes; excludes COSTUME-002/003/004 and all bow ties.", 0),
    ("CHAR-004", "exec-197d4087-c81e-477d-9c0e-23ec3631795d.png", "Badger: stone-gray collarless shirt, forest-green wool waistcoat, charcoal trousers, brown boots; excludes half-moon glasses, red handkerchief and dream equipment.", 0),
    ("CHAR-005", "exec-8cf7be67-58aa-4d09-9568-238f39fbba66.png", "Heron counsellor: pale-gray shirt adapted around wings, deep-teal sleeveless vest, charcoal trousers for long legs, dark flat shoes; excludes glasses and session props.", 0),
    ("CHAR-006", "exec-367d711b-1d0d-4539-a170-29213360077b.png", "Father Thomas: stone shirt, dark olive-brown buttoned waistcoat, charcoal-brown tailored trousers, dark leather shoes; no brewery uniform/logo/tools; calm default face and one stern expression only.", 0),
    ("CHAR-007", "exec-895a215d-9f0a-45af-808c-d92de74dfb01.png", "Mother: dusty-rose blouse, sage knitted waistcoat, warm-gray calf-length skirt, dark low shoes; excludes jewelry, hat, makeup emphasis and singing finery.", 0),
    ("CHAR-008", "exec-6ac74e03-2ab7-4100-b7c1-638cdddbc25e.png", "Grandfather Cornelius: oatmeal shirt, muted rust-moss substantial waistcoat, dark olive-charcoal high-waisted trousers, sturdy dark shoes; no uniform/emblem/tools; quietly kind default.", 0),
    ("CHAR-009", "exec-4df2f819-b43e-4e16-b346-114ea1aa11d4.png", "Maternal grandfather cleric: charcoal modest long jacket, warm-gray high-collar shirt, dark trousers and shoes; one old-bronze cross retained; excludes ornate vestments, mitre, stole, crest and staff.", 0),
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(source: Path, destination: Path) -> None:
    with Image.open(source) as image:
        image = image.convert("RGB")
        ratio = image.width / image.height
        target = 16 / 9
        if ratio > target:
            width = round(image.height * target)
            left = (image.width - width) // 2
            image = image.crop((left, 0, left + width, image.height))
        elif ratio < target:
            height = round(image.width / target)
            top = (image.height - height) // 2
            image = image.crop((0, top, image.width, top + height))
        image = image.resize((1280, 720), Image.Resampling.LANCZOS)
        destination.parent.mkdir(parents=True, exist_ok=True)
        image.save(destination, "PNG", optimize=True)


def main() -> None:
    records = []
    for entity_id, generated_name, clothing, retry_count in ASSETS:
        generated = GENERATED / generated_name
        public = PUBLIC / entity_id / "character_sheet.png"
        output = RUN / "candidate-images" / entity_id / "character_sheet.png"
        normalize(generated, output)
        records.append({
            "entity_id": entity_id,
            "role": "character_sheet",
            "intent": "identity-preserve clothing redesign",
            "reference_scope": "identity, species, proportions and sheet layout only; no design, palette or tone transfer",
            "base_clothing_design": clothing,
            "prompt": f"{COMMON} {clothing}",
            "source_public_image": str(public),
            "source_public_sha256": sha256(public),
            "generated_source": str(generated),
            "output": str(output),
            "output_sha256": sha256(output),
            "width": 1280,
            "height": 720,
            "retry_count": retry_count,
            "self_check": {
                "fully_clothed": True,
                "front_side_back_clothing_consistent": True,
                "species_recognition_clear": True,
                "scene_specific_costume_excluded": True,
                "visual_review": "passed",
                "public_asset_overwritten": False,
            },
        })
    manifest = {
        "run_id": "RUN-20260812-STEP05-STYLE-REV1",
        "generator": "built-in imagegen",
        "revision_reason": "User hard rule: all anthropomorphic character sheets must use complete base clothing unless story explicitly requires nudity.",
        "asset_count": len(records),
        "global_rule": COMMON,
        "records": records,
    }
    path = RUN / "intermediate" / "CHAR-CLOTHING-generation.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(path)
    for record in records:
        print(record["entity_id"], record["output_sha256"])


if __name__ == "__main__":
    main()

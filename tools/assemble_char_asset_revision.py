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
    "Reference constrains identity, structure and layout only; it does not constrain design, "
    "color treatment, lighting or coarse texture. Use gentle healing lightly cartooned styling, "
    "very-short dense matte velour/felt, low contrast and soft edges. Avoid coarse curly yarn, "
    "loose strands, dense black speckles, dirty debris, sharp claws or teeth, text, labels, "
    "watermarks and toy/miniature appearance."
)

ASSETS = [
    {
        "entity_id": "CHAR-001",
        "role": "character_sheet",
        "source": PUBLIC / "CHAR-001" / "character_sheet.png",
        "generated": GENERATED / "exec-de48c490-6638-42f7-9574-b481be7ba4a7.png",
        "prompt": "Preserve one mole, three full-body front/side/back views and exactly ten expressions. Beautify into a warm friendly lightly cartooned mole with rounded paws and short rounded claws; no clothes, props, accessories, scars. " + COMMON,
        "retry_count": 0,
    },
    {
        "entity_id": "CHAR-003",
        "role": "character_sheet",
        "source": PUBLIC / "CHAR-003" / "character_sheet.png",
        "generated": GENERATED / "exec-aeb39f87-28e3-4ac4-a076-196cbd9cd8c2.png",
        "prompt": "Preserve one toad, three full-body front/side/back views and exactly ten expressions. Use calm low-saturation sage-olive and warm cream, only a few subtle low-contrast color variations; remove raised spots, warts and granular bumps. Keep base unclothed. " + COMMON,
        "retry_count": 0,
    },
    {
        "entity_id": "CHAR-004",
        "role": "character_sheet",
        "source": PUBLIC / "CHAR-004" / "character_sheet.png",
        "generated": GENERATED / "exec-131bf717-e331-416d-995e-f2d6a61992d9.png",
        "prompt": "Preserve one tall strong badger, three full-body front/side/back views and exactly ten expressions from stern authority to kindness. Use short dense matte charcoal and warm-ivory velour markings with softened boundaries and rounded paws. Targeted retry compressed all long hair into an even short nap. " + COMMON,
        "retry_count": 1,
    },
    {
        "entity_id": "CHAR-006",
        "role": "character_sheet",
        "source": PUBLIC / "CHAR-006" / "character_sheet.png",
        "generated": GENERATED / "exec-c160a0b1-3f9f-4c74-aef5-c41316bba2a7.png",
        "prompt": "Preserve father-toad species, adult identity, proportions and palette, but explicitly do not inherit the previous angry brow as identity. Three turnaround defaults use round friendly eyes, relaxed upper eyelids, an unpinched brow and horizontal or barely softened mouth corners; authority comes from posture only. Exactly eight portraits: neutral, gentle, thoughtful, concerned, listening, restrained, relieved and exactly one stern state. Further suppress dark mottling and curly noise. " + COMMON,
        "retry_count": 2,
    },
    {
        "entity_id": "CHAR-008",
        "role": "character_sheet",
        "source": PUBLIC / "CHAR-008" / "character_sheet.png",
        "generated": GENERATED / "exec-4e2fdc13-4e4b-4d51-a369-0ba6dfd8e084.png",
        "prompt": "Preserve broad tall elderly grandfather-toad identity, proportions and palette, but explicitly do not inherit the previous angry brow or hard eye contrast as identity. Three turnaround defaults are quietly kind and slightly tired, with round soft eyes, relaxed lids, reduced eye white, smooth brow and horizontal mouth corners; authority comes from breadth, age and posture only. Exactly eight portraits: neutral, warm, thoughtful, concerned, listening, patient restraint, relieved and exactly one stern state. " + COMMON,
        "retry_count": 2,
    },
    {
        "entity_id": "PROP-001",
        "role": "turnaround",
        "source": PUBLIC / "PROP-001" / "turnaround.png",
        "generated": GENERATED / "exec-88677f19-7524-412d-a9f9-a32c9fd15a7e.png",
        "prompt": "Preserve one journal and all cover, spine, back, closed, older-nearly-blank and recent-circled states. Replace hairy cover with flat pressed felt, fine velour or soft matte leather; handwriting remains illegible and no title is added. " + COMMON,
        "retry_count": 0,
    },
    {
        "entity_id": "PROP-003",
        "role": "turnaround",
        "source": PUBLIC / "PROP-003" / "turnaround.png",
        "generated": GENERATED / "exec-4f5861d4-b944-4e73-8cab-51fc01e4aa79.png",
        "prompt": "Preserve one mechanically consistent bicycle and all side/front/back/three-quarter and lean-support views. Use clean matte wine-red spray paint, even charcoal rubber and low-reflection gray connectors; retain credible geometry. " + COMMON,
        "retry_count": 0,
    },
    {
        "entity_id": "COSTUME-003",
        "role": "turnaround",
        "source": PUBLIC / "COSTUME-003" / "turnaround.png",
        "generated": GENERATED / "exec-17217a7a-44f7-4aee-883d-a337f2802971.png",
        "prompt": "Preserve the same softened toad, upper base front/side/back and four lower states in order: disguise, first wet shabby state, changed dry clothes, same dry outfit wet again. Wetness uses large soft darker zones, believable sag and very few mud specks. " + COMMON,
        "retry_count": 0,
    },
    {
        "entity_id": "COSTUME-004",
        "role": "turnaround",
        "source": PUBLIC / "COSTUME-004" / "turnaround.png",
        "generated": GENERATED / "exec-f5d24626-efe4-43d5-a929-d94d48f4e427.png",
        "prompt": "Preserve the same softened toad and exact suit/coat/pin-first/cap-second/ride-ready continuity. Keep one lemon-green, pale-magenta and chocolate bow tie. Use fine matte flannel with enlarged low-contrast checks and smooth cloth surfaces. " + COMMON,
        "retry_count": 0,
    },
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize(source: Path, destination: Path) -> None:
    with Image.open(source) as image:
        image = image.convert("RGB")
        target_ratio = 16 / 9
        ratio = image.width / image.height
        if ratio > target_ratio:
            new_width = round(image.height * target_ratio)
            left = (image.width - new_width) // 2
            image = image.crop((left, 0, left + new_width, image.height))
        elif ratio < target_ratio:
            new_height = round(image.width / target_ratio)
            top = (image.height - new_height) // 2
            image = image.crop((0, top, image.width, top + new_height))
        image = image.resize((1280, 720), Image.Resampling.LANCZOS)
        destination.parent.mkdir(parents=True, exist_ok=True)
        image.save(destination, format="PNG", optimize=True)


def main() -> None:
    records = []
    for asset in ASSETS:
        destination = RUN / "candidate-images" / asset["entity_id"] / f'{asset["role"]}.png'
        normalize(asset["generated"], destination)
        with Image.open(destination) as image:
            size = list(image.size)
            mode = image.mode
        records.append({
            "entity_id": asset["entity_id"],
            "role": asset["role"],
            "intent": "identity-preserve edit",
            "reference_scope": "identity, structure, continuity state, and sheet layout only; no design/color transfer",
            "prompt": asset["prompt"],
            "source_public_image": str(asset["source"]),
            "source_public_sha256": sha256(asset["source"]),
            "generated_source": str(asset["generated"]),
            "output": str(destination),
            "output_sha256": sha256(destination),
            "width": size[0],
            "height": size[1],
            "mode": mode,
            "retry_count": asset["retry_count"],
            "self_check": {
                "resolution_1280x720": size == [1280, 720],
                "visual_review": "passed",
                "public_asset_overwritten": False,
            },
        })
    manifest = {
        "run_id": "RUN-20260812-STEP05-STYLE-REV1",
        "generator": "built-in imagegen",
        "scope": [asset["entity_id"] for asset in ASSETS],
        "asset_count": len(records),
        "global_style": COMMON,
        "records": records,
    }
    manifest_path = RUN / "intermediate" / "CHAR-ASSET-generation.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(manifest_path)
    for record in records:
        print(record["entity_id"], record["output_sha256"], f'{record["width"]}x{record["height"]}')


if __name__ == "__main__":
    main()

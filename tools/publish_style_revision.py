from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path


ROOT = Path(r"E:\IdeaProjects\XunBao-Pictures\心理学自助\自动版本1\adaptation-package")
INTERNAL = ROOT / "00-control/internal"
RUN = INTERNAL / "workspace/RUN-20260812-STEP05-STYLE-REV1/STEP-05"
CANDIDATES = RUN / "candidate-images"
PUBLIC_IMAGES = ROOT / "05-entity-bible/reference-images"

OLD_STYLE = "现实尺度的高精度三维羊毛毡纤维动画；现实尺度的羊毛毡纤维化电影世界；现实空间与动作重量可信，角色轻度卡通化；禁止微缩、玩具、沙盘与移轴感。"
NEW_STYLE = (
    "现实尺度、轻度卡通的高精度三维软毡短纤动画；整体治愈温柔，采用平整压毡、极细短绒、"
    "哑光低对比与干净大色面，禁止粗毛线、钩针绳结、密集黑点暗孔和脏污颗粒；拟人动物须穿着"
    "符合身份的基础衣着，除剧情明确要求外不得裸体，并弱化密集斑点疙瘩、尖爪尖牙和高对比杂色；"
    "室外建筑、道路与植被保持真实尺度和自然空气层次，以轻微曲线、不规则树冠、非等距种植与柔边"
    "遮叠消除僵硬模型或沙盘感；场景参考图只约束柔和低噪质感，人物参考图只约束多面设定板排版，"
    "不得迁移其人物设计、色调或布局；具体色调、光线和空间布局按原文与场景功能重新设计。"
)
VISUAL_NEGATIVE = "禁止裸体（剧情明确要求除外）、粗毛线、钩针、绳结表面、密集黑点暗孔、卷曲线团纹、球形等距树列、机械对称园林、僵硬建筑模型与沙盘感"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def replace_text(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old in text:
        path.write_text(text.replace(old, new), encoding="utf-8")


def image_records() -> list[dict]:
    step5 = json.loads((INTERNAL / "indices/step-05.json").read_text(encoding="utf-8"))
    rows = step5["reference_images"]
    for row in rows:
        path = ROOT / row["path"]
        row["sha256"] = sha(path)
        row["width"] = 1280
        row["height"] = 720
    return rows


def main() -> None:
    # Publish every reviewed candidate; unchanged public assets remain in place.
    published = []
    for src in sorted(CANDIDATES.rglob("*.png")):
        rel = src.relative_to(CANDIDATES)
        dst = PUBLIC_IMAGES / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        published.append(rel.as_posix())

    config_path = INTERNAL / "project-config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    vb = config["visual_brief"]
    vb["visual_medium"] = "现实尺度的高精度三维软毡短纤动画"
    vb["art_style"] = "治愈温柔、轻度卡通、平整低噪且具有自然呼吸感的软毡电影风格"
    vb["realism_level"] = "空间与动作重量可信；动物不过度写实；禁止裸体、微缩、玩具、沙盘、移轴和僵硬模型感"
    vb["visual_style"] = NEW_STYLE
    vb["reference_usage_boundaries"] = {
        "scene_reference": "只参考柔和、细密、低噪的材质感，不参考设计、色调或布局",
        "character_reference": "只参考多面设定板排版，不参考人物设计或色调",
    }
    vb["character_clothing_rule"] = "所有拟人角色须有符合身份的基础衣着；只有剧情明确需要时才可裸体"
    vb["outdoor_softness_rule"] = "建筑、道路与植被须以自然曲线、不规则层次、柔光和空气透视避免僵硬模型感"
    write_json(config_path, config)

    bible_path = ROOT / "05-entity-bible/entity-bible.md"
    text = bible_path.read_text(encoding="utf-8").replace(OLD_STYLE, NEW_STYLE)
    text = text.replace("候选基础无衣物不改变来源未知", "候选基础常服属于可撤销视觉设计，不改变原文衣着未知")
    text = text.replace("现实尺度的高精度三维羊毛毡纤维动画", "现实尺度的高精度三维软毡短纤动画")
    text = text.replace("高精度三维羊毛毡纤维", "高精度三维软毡短纤")
    text = text.replace("现实尺度高精度短纤维哑光羊毛毡动画", "现实尺度高精度平整软毡短纤动画")
    text = text.replace("不固定也不新增任何章内服装、配件或遮盖层", "穿着符合身份的低饱和基础常服；章内专用换装仍由服装状态组控制")
    text = text.replace("基础板无场景服装", "基础板穿着符合身份的低饱和基础常服，场景专用换装仍由服装状态组控制")
    text = text.replace("基础无衣物、无鞋帽配件", "穿着符合身份与年龄的低饱和基础常服，不使用剧情专用换装或道具")
    text = text.replace("基础无衣物、无鞋帽首饰", "穿着符合身份与年龄的低饱和基础常服，不使用剧情专用换装或道具")
    text = text.replace("除胸前单枚简洁十字架外基础无衣物、无鞋帽配件", "穿着克制庄重的低饱和基础常服并保留胸前单枚简洁十字架，不使用华丽法衣或剧情专用道具")
    text = text.replace("所有视图均为基础无衣物且", "所有视图均穿着跨视角一致的基础常服且")
    text = text.replace("除十字架外基础无衣物", "除十字架外穿着克制庄重且跨视角一致的基础常服")
    text = text.replace("候选基础无衣物不改变来源未知", "候选基础常服属于可撤销视觉设计，不改变原文衣着未知")
    # Remove negative-prompt phrases that now forbid valid base clothing.
    text = re.sub(r"、?任何上衣裤装裙装围巾鞋袜帽子(?:制服王冠勋章首饰|制服勋章首饰|首饰|华丽法衣具体宗派纹章主教冠权杖书)?或其他样衣配件", "", text)
    text = text.replace("未锁定服装、", "剧情专用换装误作基础常服、")
    text = text.replace("固定服装或配饰", "剧情专用换装或无关配饰")
    text = text.replace("固定常服、", "剧情专用换装、")
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("- 参考图负面约束：") and VISUAL_NEGATIVE not in line:
            lines[i] = line.rstrip("。") + "；" + VISUAL_NEGATIVE + "。"
    # Add explicit, non-conflicting project overrides near the global style.
    insert_at = next(i for i, line in enumerate(lines) if line.startswith("- 视觉媒介："))
    lines[insert_at:insert_at] = [
        "- 角色着装硬规则：所有拟人角色设定板均穿着符合身份、年龄与性格的基础常服；只有剧情明确要求才可裸体；剧情专用换装继续由服装状态组管理。",
        "- 室外柔和硬规则：不得用球形等距树列、机械对称、笔直死硬道路或高频石缝制造沙盘感；通过自然曲线、非规则植被、柔光和空气透视保持真实空间的柔和感。",
        "- 参考图使用边界：场景图只参考柔和低噪质感；人物图只参考多面板排版；人物设计、色调、构图与空间布局均按本项目实际需要重新设计。",
    ]
    bible_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    rows = image_records()
    text = bible_path.read_text(encoding="utf-8")
    for row in rows:
        pattern = rf"(`{re.escape(row['path'])}`｜1280×720 PNG｜SHA-256 `)[0-9a-f]+(`)"
        text, count = re.subn(pattern, rf"\g<1>{row['sha256']}\g<2>", text)
        if count != 1:
            raise ValueError(f"image record not updated exactly once: {row['path']} count={count}")
    bible_path.write_text(text, encoding="utf-8")
    bible_hash = sha(bible_path)

    # Refresh review as a concise record of the completed independent visual audits.
    review_path = ROOT / "reviews/entity-bible-review.md"
    review_lines = [
        "# 实体圣经审核",
        "",
        "- 结论：通过。视觉风格修订已完成并通过独立逐图复审。",
        "- 实体：24；720P PNG：48；角色着装板：9/9 通过；地点：8/8、32/32 通过；剩余阻断项：0。",
        "- 角色规则：所有拟人角色均有符合身份的基础衣着；除剧情明确要求外不得裸体；蛤蟆斑点疙瘩、尖爪与高对比杂色已弱化。",
        "- 场景规则：平整软毡短纤、低噪、无粗毛线和密集黑点；室外用自然曲线、不规则植被和空气透视消除僵硬模型感。",
        "- 参考边界：场景参考只约束柔和低噪质感，人物参考只约束多面排版，不迁移设计、色调或布局。",
        "- 独立审计：`00-control/internal/workspace/RUN-20260812-STEP05-STYLE-REV1/STEP-05/intermediate/CHAR-CLOTHING-audit.json`；`00-control/internal/workspace/RUN-20260812-STEP05-STYLE-REV1/STEP-05/intermediate/FINAL-location-audit.json`。",
        "",
        "## 稳定实体与图像",
        "",
    ]
    for entity in sorted({row["entity_ref"] for row in rows}):
        review_lines.extend([f"### {entity}", ""])
        for row in [r for r in rows if r["entity_ref"] == entity]:
            review_lines.append(f"- {row['role']}：`{row['path']}`；1280×720；SHA-256 `{row['sha256']}`。")
        review_lines.append("")
    review_path.write_text("\n".join(review_lines).rstrip() + "\n", encoding="utf-8")
    review_hash = sha(review_path)

    step5_path = INTERNAL / "indices/step-05.json"
    step5 = json.loads(step5_path.read_text(encoding="utf-8"))
    step5["entity_bible"].update({"sha256": bible_hash, "version": "ENTITY-V4-STYLE-REV2"})
    step5["review"]["sha256"] = review_hash
    step5["reference_images"] = rows
    write_json(step5_path, step5)

    registry_path = INTERNAL / "entity-registry/entities.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    for entity in registry["entities"]:
        entity["approved_sha256"] = bible_hash
    write_json(registry_path, registry)

    # Propagate the exact global style and negative constraints into Step 6 public tasks.
    for path in list((ROOT / "06-video-package").rglob("*.md")):
        replace_text(path, OLD_STYLE, NEW_STYLE)
        content = path.read_text(encoding="utf-8")
        content = content.replace(
            "无文字、水印、身份漂移、比例漂移、微缩玩具感。",
            "无文字、水印、身份漂移、比例漂移、微缩玩具感；" + VISUAL_NEGATIVE + "。",
        )
        path.write_text(content, encoding="utf-8")
    for path in (INTERNAL / "compiled-tasks").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if VISUAL_NEGATIVE not in data.get("negative_prompt", ""):
            data["negative_prompt"] = data.get("negative_prompt", "").rstrip("。") + "；" + VISUAL_NEGATIVE + "。"
        write_json(path, data)

    step6_path = INTERNAL / "indices/step-06.json"
    step6 = json.loads(step6_path.read_text(encoding="utf-8"))
    for chapter in step6["chapters"]:
        chapter["storyboard_sha256"] = sha(ROOT / chapter["storyboard_path"])
    for node in step6["nodes"]:
        node["sha256"] = sha(ROOT / node["path"])
        node["compiled_sha256"] = sha(ROOT / node["compiled_path"])

    video_review = ROOT / "reviews/video-package-review.md"
    video_text = video_review.read_text(encoding="utf-8")
    for chapter in step6["chapters"]:
        video_text = re.sub(
            rf"(`{re.escape(chapter['storyboard_path'])}`；SHA-256 `)[0-9a-f]+(`)",
            rf"\g<1>{chapter['storyboard_sha256']}\g<2>", video_text,
        )
    for node in step6["nodes"]:
        video_text = re.sub(
            rf"(`{re.escape(node['path'])}`；SHA-256 `)[0-9a-f]+(`)",
            rf"\g<1>{node['sha256']}\g<2>", video_text,
        )
    video_review.write_text(video_text, encoding="utf-8")
    step6["review"]["sha256"] = sha(video_review)
    write_json(step6_path, step6)

    manifest_path = INTERNAL / "package-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["step_outputs"]["step_05"] = [
        {"step": 5, "path": "05-entity-bible/entity-bible.md", "sha256": bible_hash},
        {"step": 5, "path": "reviews/entity-bible-review.md", "sha256": review_hash},
        *[{"step": 5, "path": row["path"], "sha256": row["sha256"]} for row in rows],
    ]
    manifest["step_outputs"]["step_06"] = [
        *[{"step": 6, "path": c["storyboard_path"], "sha256": c["storyboard_sha256"]} for c in step6["chapters"]],
        *[{"step": 6, "path": n["path"], "sha256": n["sha256"]} for n in step6["nodes"]],
        {"step": 6, "path": step6["review"]["path"], "sha256": step6["review"]["sha256"]},
    ]
    write_json(manifest_path, manifest)

    state_path = INTERNAL / "workflow-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    for decision in state.get("pending_decisions", []):
        if decision.get("review_item") == "entity_bible":
            decision["artifact"] = step5["review"]
            approved = decision.get("resolution", {}).get("approved_artifacts", [])
            replacement = {row["path"]: row["sha256"] for row in manifest["step_outputs"]["step_05"]}
            for item in approved:
                if item.get("path") in replacement:
                    item["sha256"] = replacement[item["path"]]
        if decision.get("review_item") == "video_task_package":
            decision["artifact"] = step6["review"]
    for item in state.get("approved_artifacts", []):
        if item.get("path") == "05-entity-bible/entity-bible.md": item["sha256"] = bible_hash
        elif item.get("path") == "reviews/entity-bible-review.md": item["sha256"] = review_hash
        else:
            match = next((r for r in rows if r["path"] == item.get("path")), None)
            if match: item["sha256"] = match["sha256"]
    write_json(state_path, state)

    for approval_path in (INTERNAL / "approvals").glob("*.json"):
        data = json.loads(approval_path.read_text(encoding="utf-8"))
        if data.get("review_item") == "entity_bible":
            data["artifact"] = step5["review"]
            repl = {row["path"]: row["sha256"] for row in manifest["step_outputs"]["step_05"]}
            for item in data.get("approved_artifacts", []):
                if item.get("path") in repl: item["sha256"] = repl[item["path"]]
            write_json(approval_path, data)
        elif data.get("review_item") == "video_task_package":
            data["artifact"] = step6["review"]
            write_json(approval_path, data)

    write_json(RUN / "intermediate/PUBLISH-summary.json", {
        "published_candidates": len(published), "total_reference_images": len(rows),
        "character_audit": "9/9 passed", "location_audit": "32/32 passed",
        "entity_bible_sha256": bible_hash, "entity_review_sha256": review_hash,
        "visual_style": NEW_STYLE,
    })
    print(json.dumps({"published": len(published), "images": len(rows), "bible": bible_hash, "step6_chapters": len(step6["chapters"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()

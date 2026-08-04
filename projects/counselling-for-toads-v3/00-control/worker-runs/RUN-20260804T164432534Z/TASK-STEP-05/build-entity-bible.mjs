import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const root = 'E:/IdeaProjects/XunBao-Pictures/ebook-adaptation/projects/counselling-for-toads-v3';
const outRoot = path.join(root, '05-entity-bible');
const dataRoot = path.join(outRoot, 'data');
fs.mkdirSync(dataRoot, { recursive: true });

const readJson = relative => JSON.parse(fs.readFileSync(path.join(root, relative), 'utf8'));
const shaFile = relative => crypto.createHash('sha256').update(fs.readFileSync(path.join(root, relative))).digest('hex');
const orderedSceneIds = readJson('04-screenplay/data/scene-index.json').ordered_scene_ids;
const sceneIndex = readJson('04-screenplay/data/scene-index.json');
const sceneById = new Map(sceneIndex.scenes.map(scene => [scene.scene_id, scene]));

const atomById = new Map();
const chapterRoot = path.join(root, '02-story-understanding/chapters');
for (const entry of fs.readdirSync(chapterRoot, { withFileTypes: true })) {
  if (!entry.isDirectory()) continue;
  const atomPath = path.join(chapterRoot, entry.name, 'story-atoms.jsonl');
  if (!fs.existsSync(atomPath)) continue;
  for (const line of fs.readFileSync(atomPath, 'utf8').split(/\r?\n/).filter(Boolean)) {
    const atom = JSON.parse(line);
    atomById.set(atom.atom_id, atom);
  }
}

const anchorKey = anchor => `${anchor.path}:${anchor.start_offset}:${anchor.end_offset}`;
const anchorsForScenes = sceneIds => {
  const seen = new Set();
  const anchors = [];
  for (const sceneId of sceneIds) {
    const scene = sceneById.get(sceneId);
    for (const atomId of scene?.source_atom_ids ?? []) {
      for (const anchor of atomById.get(atomId)?.raw_anchors ?? []) {
        const key = anchorKey(anchor);
        if (!seen.has(key)) {
          seen.add(key);
          anchors.push(anchor);
        }
      }
    }
  }
  return anchors;
};

const exactAnchor = (chapterId, excerpt) => {
  const relative = `01-source-preparation/chapters/${chapterId}/source.txt`;
  const absolute = path.join(root, relative);
  const text = fs.readFileSync(absolute, 'utf8');
  const start = text.indexOf(excerpt);
  if (start < 0) throw new Error(`Excerpt not found in ${chapterId}: ${excerpt}`);
  return {
    chapter_id: chapterId,
    path: relative,
    sha256: shaFile(relative),
    start_offset: start,
    end_offset: start + excerpt.length,
    excerpt,
  };
};

const S = (...ids) => orderedSceneIds.filter(id => ids.includes(id));
const allExcept = (...excluded) => orderedSceneIds.filter(id => !excluded.includes(id));
const consultScenes = S('SCENE-0001', 'SCENE-0010', 'SCENE-0012', 'SCENE-0015', 'SCENE-0019', 'SCENE-0021', 'SCENE-0027', 'SCENE-0033', 'SCENE-0036', 'SCENE-0040', 'SCENE-0043', 'SCENE-0044', 'SCENE-0047');
const toadRegularScenes = allExcept('SCENE-0003', 'SCENE-0006', 'SCENE-0008');

const defs = [
  { label: '蛤蟆', kind: 'character', scenes: allExcept('SCENE-0006'), selected: true, reason: 'recurring_story_bearing_character' },
  { label: '苍鹭', kind: 'character', scenes: consultScenes, selected: true, reason: 'recurring_story_bearing_character' },
  { label: '鼹鼠', kind: 'character', scenes: S('SCENE-0003', 'SCENE-0006', 'SCENE-0008', 'SCENE-0032', 'SCENE-0054'), selected: true, reason: 'recurring_story_bearing_character' },
  { label: '河鼠', kind: 'character', scenes: S('SCENE-0006', 'SCENE-0008', 'SCENE-0032', 'SCENE-0054'), selected: true, reason: 'recurring_story_bearing_character' },
  { label: '獾', kind: 'character', scenes: S('SCENE-0008', 'SCENE-0024', 'SCENE-0032', 'SCENE-0054'), selected: true, reason: 'recurring_story_bearing_character' },
  { label: '蛤蟆父亲（记忆形象）', kind: 'character', scenes: S('SCENE-0019', 'SCENE-0036'), selected: true, reason: 'recurring_story_bearing_character' },
  { label: '两位过去相识的熟人', kind: 'character', scenes: S('SCENE-0046'), selected: false, reason: 'one_off_non_reusable' },
  { label: '家族资产银行家', kind: 'character', scenes: S('SCENE-0046'), selected: false, reason: 'one_off_non_reusable' },

  { label: '苍鹭小筑咨询室', kind: 'location', scenes: consultScenes, selected: true, reason: 'recurring_story_bearing_location' },
  { label: '蛤蟆庄园', kind: 'location', scenes: S('SCENE-0003', 'SCENE-0008', 'SCENE-0018', 'SCENE-0024'), selected: true, reason: 'recurring_story_bearing_location' },
  { label: '河鼠河岸居所', kind: 'location', scenes: S('SCENE-0006', 'SCENE-0032'), selected: true, reason: 'recurring_story_bearing_location' },
  { label: '船坞与河面', kind: 'location', scenes: S('SCENE-0030'), selected: false, reason: 'one_off_non_reusable' },
  { label: '熟人及银行会晤空间', kind: 'location', scenes: S('SCENE-0046'), selected: false, reason: 'unsupported' },
  { label: '康复午宴包厢', kind: 'location', scenes: S('SCENE-0054'), selected: false, reason: 'one_off_non_reusable' },

  { label: '刊有咨询广告的本地周报', kind: 'prop', scenes: S('SCENE-0006'), selected: true, reason: 'story_bearing_prop' },
  { label: '咨询挂纸板与蜡笔（含情绪温度计/顺从列表）', kind: 'prop', scenes: S('SCENE-0012', 'SCENE-0019', 'SCENE-0021', 'SCENE-0040', 'SCENE-0047'), selected: true, reason: 'story_bearing_prop' },
  { label: '泛黄家庭相册', kind: 'prop', scenes: S('SCENE-0018'), selected: true, reason: 'story_bearing_prop' },
  { label: '旧单人赛艇与船桨', kind: 'prop', scenes: S('SCENE-0030'), selected: true, reason: 'story_bearing_prop' },
  { label: '写给獾的拒绝辞职便条', kind: 'prop', scenes: S('SCENE-0031'), selected: true, reason: 'story_bearing_prop' },
  { label: '庄园与附带地产账目', kind: 'prop', scenes: S('SCENE-0046'), selected: true, reason: 'story_bearing_prop' },
  { label: '炉火与壁炉', kind: 'ordinary_background', scenes: S('SCENE-0003', 'SCENE-0006', 'SCENE-0032'), selected: false, reason: 'ordinary_background' },
  { label: '咨询室书架、椅子与书桌', kind: 'ordinary_background', scenes: consultScenes, selected: false, reason: 'ordinary_background' },
  { label: '午宴餐具与食物', kind: 'ordinary_background', scenes: S('SCENE-0054'), selected: false, reason: 'ordinary_background' },
  { label: '雨、阴霾天空与庄园花木', kind: 'ordinary_background', scenes: S('SCENE-0003'), selected: false, reason: 'ordinary_background' },

  { label: '蛤蟆低谷旧毛衣', kind: 'costume', scenes: S('SCENE-0003', 'SCENE-0008'), selected: true, reason: 'continuity_critical_costume' },
  { label: '蛤蟆恢复期花呢常服', kind: 'costume', scenes: toadRegularScenes, selected: true, reason: 'continuity_critical_costume' },
  { label: '苍鹭咨询师常服', kind: 'costume', scenes: consultScenes, selected: true, reason: 'continuity_critical_costume' },
  { label: '鼹鼠黑色吸烟服', kind: 'costume', scenes: S('SCENE-0003', 'SCENE-0006', 'SCENE-0008', 'SCENE-0032', 'SCENE-0054'), selected: true, reason: 'continuity_critical_costume' },
  { label: '河鼠河岸常服', kind: 'costume', scenes: S('SCENE-0006', 'SCENE-0008', 'SCENE-0032', 'SCENE-0054'), selected: true, reason: 'continuity_critical_costume' },
  { label: '獾乡绅常服', kind: 'costume', scenes: S('SCENE-0008', 'SCENE-0024', 'SCENE-0032', 'SCENE-0054'), selected: true, reason: 'continuity_critical_costume' },
  { label: '蛤蟆父亲正式服装', kind: 'costume', scenes: S('SCENE-0019', 'SCENE-0036'), selected: true, reason: 'continuity_critical_costume' },
];

const candidates = defs.map((def, index) => ({
  candidate_id: `CAND-${String(index + 1).padStart(4, '0')}`,
  label: def.label,
  kind: def.kind,
  scene_ids: def.scenes,
  raw_anchors: anchorsForScenes(def.scenes),
  selected: def.selected,
  selection_reason: def.reason,
}));

const source = (detail, refs) => ({ provenance: 'source_locked', detail, raw_anchors: refs.map(([chapter, excerpt]) => exactAnchor(chapter, excerpt)) });
const inference = (detail, basis) => ({ provenance: 'visualization_inference', detail, basis, reversible: true });

const detailsByLabel = new Map([
  ['蛤蟆', [
    source('低谷前的蛤蟆穿着时髦，神采奕奕、充满活力和生趣。', [['CH-0006', '以前的他穿着时髦、偶尔打扮夸张，看上去神采奕奕，充满活力和生趣，活脱脱是一只非凡的蛤蟆。']]),
    inference('中度风格化的蛤蟆头部、横向宽嘴与可读眼睑，躯干和手部维持拟人表演比例；低谷期收肩、垂眼，恢复期逐渐挺直但不过度英雄化。', '已确认“可辨识的动物头部与体态、拟人站姿/手部动作、克制细腻表演”；具体头身比例和表演姿态原文未规定。'),
  ]],
  ['苍鹭', [
    source('个子很高，看上去富有智慧。', [['CH-0007', '苍鹭走进了房间，他个子很高，看上去富有智慧。']]),
    inference('细长苍鹭头颈与稳定直立轮廓；动作节制，倾听时保持安静视线与很小幅度的头部反应。', '角色物种、身高与咨询中的持续倾听由原文支持；具体羽色、喙色和动作设计为二维绘本动画的一致性需要。'),
  ]],
  ['鼹鼠', [
    inference('小于獾与苍鹭的紧凑鼹鼠体态，圆钝吻部、短小前爪；神情敏感、动作略急。', '原文明确其为鼹鼠并反复表现敏感和匆忙，但未给出毛色、精确体型与五官设计。'),
  ]],
  ['河鼠', [
    inference('中等体型河鼠轮廓，较长口鼻与灵活手部；姿态务实稳当，读报与交谈动作清楚。', '原文明确其为河鼠并承担读报、照顾朋友等行为；毛色与比例未说明。'),
  ]],
  ['獾', [
    source('带条纹的脑袋；又高又壮，具有压迫性的体量。', [['CH-0006', '一个带条纹的脑袋露了出来，紧接着整只獾的身体出现了。'], ['CH-0011', '又高又壮的獾']]),
    inference('宽肩、厚重躯干和缓慢坚定步幅；严厉时只强化眉眼与站姿，不夸张成反派。', '高壮和严厉目光由原文支持；具体比例与表演处理遵循中度风格化/表演写实配置。'),
  ]],
  ['蛤蟆父亲（记忆形象）', [
    source('在蛤蟆记忆中高大威严、令人生畏，常以严厉不满的神情出现。', [['CH-0010', '蛤蟆思考着这个问题，脑海中出现了他的父亲，高大威严，令人生畏。'], ['CH-0013', '我想到了父亲，他看上去很严厉，常常很不高兴的样子。']]),
    inference('与成年蛤蟆保留同物种家族轮廓，但肩线更硬、站姿更垂直；仅作为记忆/心理投射，不新增现实行动。', '父子关系与威严印象受原文锁定；具体家族相似度和轮廓设计未说明，且必须避免把记忆形象当成新增事件。'),
  ]],
  ['苍鹭小筑咨询室', [
    source('苍鹭小筑是四方形三层老建筑，柔和陶瓦赤土色红砖夹杂黄色；咨询房间书盈四壁，有椅子和大书桌。', [['CH-0007', '这是一栋四四方方的三层建筑，红砖是柔和的陶瓦赤土色，夹杂着几抹斑驳的黄色。'], ['CH-0007', '蛤蟆被带入了一间书盈四壁的房间，房间里有几把椅子，还有一张大书桌']]),
    inference('咨询室固定为对坐轴线、侧面柔光与可见挂纸板；水彩纸纹和克制彩铅轮廓，整体低饱和暖褐，不随场次改动空间拓扑。', '对坐、挂纸板与反复面谈由原文支持；窗向、具体平面和灯光为长线镜头一致性所需且可撤销。'),
  ]],
  ['蛤蟆庄园', [
    source('大型历史庄园；危机期白漆斑驳、花木失管、窗面映出阴霾天色。', [['CH-0005', '连蛤蟆庄园的建筑也显得阴森可怖起来，原本在阳光下熠熠生辉的白漆，现在却斑驳脱落，黯然失色。'], ['CH-0016', '蛤蟆庄园很大，有可以摆宴席的大厅，还有一大片地。'], ['CH-0020', '它可是法定的历史保护建筑呢。']]),
    inference('以英伦乡野庄园的宽阔白色主楼、缓坡车道和可辨识中央入口作为跨场景轮廓；具体建筑年代、窗数与翼楼对称关系不作事实声明。', '庄园规模、白漆和历史保护属性由原文支持；精确建筑制式未说明，必须用可撤销的生产设计补足。'),
  ]],
  ['河鼠河岸居所', [
    source('室内有明亮火炉，河鼠与鼹鼠可在炉前坐下交谈。', [['CH-0006', '河鼠和鼹鼠坐在明亮的火炉前，烘着脚趾，小口抿着热甜酒。']]),
    inference('紧凑河岸居所内固定壁炉、两把主座椅和靠河窗；低饱和木褐与苔绿，午餐场景沿用同一空间骨架。', '火炉与河岸生活受原文支持；房间尺寸、窗向、色彩和家具排布原文未说明。'),
  ]],
  ['刊有咨询广告的本地周报', [
    source('本地周报《河岸号角》上刊有苍鹭咨询广告，并给出苍鹭小筑联系方式。', [['CH-0006', '接着他开始朗读刊登在《河岸号角》上的如下广告：'], ['CH-0006', '资质合格的咨询师，诚接新来访者。凡有个人问题且致不快或忧虑者，皆可预约。']]),
    inference('折叠报纸以单栏小广告框形成清晰视觉焦点；正文只显示获批信息，不增添诊断或营销文案。', '报纸与广告内容受原文锁定；版式、字号和纸张磨损为可撤销制作设计。'),
  ]],
  ['咨询挂纸板与蜡笔（含情绪温度计/顺从列表）', [
    source('白纸板上画有情绪温度计，蛤蟆用蜡笔标记；同一挂纸板还保存“顺从行为”等咨询记录。', [['CH-0008', '咨询师身边有一块白纸板，上面画有他说的“情绪温度计”。他递给蛤蟆一支蜡笔'], ['CH-0011', '他翻到了写着标题 “顺从行为”的那一页，标题下面写着“同意” “取悦” “道歉”和“依赖”。']]),
    inference('使用同一木质挂纸架与粗蜡笔，页面按会谈内容更换；温度计为清楚的纵向0—10刻度，镜头只在剧情要求时读到文字。', '器材与核心文字由原文支持；支架材质、刻度图形和页面管理是生产连续性设计。'),
  ]],
  ['泛黄家庭相册', [
    source('阁楼里的老相册，装有泛黄家庭老照片，蛤蟆极少成为照片主角。', [['CH-0010', '他在阁楼找到了一本老相册，里面全是泛黄的家庭老照片。'], ['CH-0010', '不是因为照片里的人都已去世，而是因为他极少是照片里的主角。']]),
    inference('深色布面厚册、磨圆书角与不规则相片角贴；照片内容保持蛤蟆边缘化构图，不擅自新增具体家庭事件。', '老相册、泛黄照片和主角缺席受原文锁定；封面材质、装订和照片排版未说明。'),
  ]],
  ['旧单人赛艇与船桨', [
    source('无水船坞内有数条单人赛艇，其中一条状况尚可；蛤蟆将它拖到河边并取来船桨。', [['CH-0014', '那里面存放着几条单人赛艇。他一一査看，有一条小船状况还不错。他把船拖到河边，取来船桨']]),
    inference('选中艇保持窄长木壳与轻度失养痕迹，双桨成对；木色低饱和，不添加徽标或比赛编号。', '单人赛艇、船桨和保存状态受原文支持；木种、颜色及标识未说明。'),
  ]],
  ['写给獾的拒绝辞职便条', [
    source('便条说明蛤蟆经再三思考不会辞职，并把是否接替留到九月董事会重选。', [['CH-0014', '所以我给他留了张便条，告诉他经过再三思考，我不会辞职，因为我身体好多了。']]),
    inference('单张简洁信纸与手写短句，文字只保留剧本获批信息；折叠方式和墨色可按镜头可读性调整。', '便条存在及核心内容受原文锁定；纸张规格、笔迹与墨色未说明。'),
  ]],
  ['庄园与附带地产账目', [
    source('银行家陪同蛤蟆首次细查家族账目，账目揭示庄园与附带地产经济状况严峻。', [['CH-0019', '他还和负责打理家族资产的银行家会晤，也是头一次细细査看账目，才了解到蛤蟆庄园和附带地产的经济状况非常严峻。']]),
    inference('一组旧式分类账、对账页与文件夹，以蛤蟆翻阅和指认数字为重点；不虚构具体金额、债权人或交易。', '账目及其叙事结果由原文锁定；册数、表格版式和纸张颜色为制作设计。'),
  ]],
  ['蛤蟆低谷旧毛衣', [
    source('危机期蛤蟆不洗澡、不梳洗，毛衣上粘着食物残渣。', [['CH-0006', '现在这只不洗澡、不梳洗、毛衣上还粘着食物残渣的蛤蟆']]),
    inference('松垮旧毛衣采用冷灰褐低饱和色，领口轻微变形、残渣少量可见；不把污损夸张成喜剧。', '毛衣、失于梳洗和食物残渣受原文支持；颜色、织法与破损程度未说明，依低落期偏冷灰的已确认色彩弧设计。'),
  ]],
  ['蛤蟆恢复期花呢常服', [
    source('花呢夹克、宽松灯笼裤和粉色利安德划船俱乐部蝶形领结构成蛤蟆标志性衣着。', [['CH-0006', '扎眼的花呢夹克衫、宽松的灯笼裤，还有粉色的利安德划船俱乐部蝶形领结']]),
    inference('花呢夹克采用低饱和苔绿/棕褐细格，灯笼裤为暖灰；恢复过程中同套服装从压暗冷调逐步回到自然暖色，不改变服装结构。', '服装品类与粉色领结受原文锁定；夹克及裤装颜色未说明，配色依据已确认低饱和自然色和逐步回暖的情绪色彩弧。'),
  ]],
  ['苍鹭咨询师常服', [
    inference('剪裁克制的深灰蓝马甲、浅色衬衫与无强烈图案的长裤，轮廓保持纵向简洁，不遮挡长颈动作。', '已确认角色采用拟人服装，但原文没有给出苍鹭服装品类和颜色；设计用于十三场咨询的一致性，可整体撤销替换。'),
  ]],
  ['鼹鼠黑色吸烟服', [
    source('鼹鼠长期穿一成不变、沉闷的黑色吸烟服。', [['CH-0006', '自己身上一成不变、沉闷的黑色吸烟服']]),
    inference('黑色采用水彩炭灰而非纯黑，短夹克配柔软翻领，保持小体型轮廓和纸张纹理。', '服装类型、颜色和长期不变受原文锁定；剪裁与材质未说明。'),
  ]],
  ['河鼠河岸常服', [
    inference('耐用的棕褐马甲、浅灰衬衫与卷边长裤，便于读报、走路和午宴坐姿；不添加航海制服符号。', '已确认拟人服装且河鼠有河岸生活背景，但原文未规定服装；配色和剪裁仅为跨场连续性生产设计。'),
  ]],
  ['獾乡绅常服', [
    inference('厚实深苔绿外套、暖灰马甲与高腰长裤，结构端正、肩部宽阔；正式但不使用军装化元素。', '獾高壮、担任地方公共职务且项目要求拟人服装；具体衣着与颜色原文未说明。'),
  ]],
  ['蛤蟆父亲正式服装', [
    inference('硬挺深褐三件套、窄领结和整洁袖口，保持家族旧照片/记忆中的同一轮廓；不指定现实历史年份。', '父亲严厉、勤奋、经营家族企业的形象受原文支持，但服装、颜色和时代剪裁均未说明；设计只服务两场记忆连续性。'),
  ]],
]);

let provisionalCounter = 1;
const cards = candidates.filter(candidate => candidate.selected).map(candidate => {
  const visualDetails = detailsByLabel.get(candidate.label);
  if (!visualDetails) throw new Error(`Missing visual details: ${candidate.label}`);
  return {
    provisional_id: `PROV-${String(provisionalCounter++).padStart(4, '0')}`,
    candidate_id: candidate.candidate_id,
    kind: candidate.kind,
    label: candidate.label,
    scene_ids: candidate.scene_ids,
    visual_details: visualDetails,
  };
});

const jsonl = rows => rows.map(row => JSON.stringify(row)).join('\n') + '\n';
fs.writeFileSync(path.join(dataRoot, 'scene-noun-inventory.jsonl'), jsonl(candidates.map(({ selected, selection_reason, ...row }) => row)), 'utf8');
fs.writeFileSync(path.join(dataRoot, 'entity-candidates.jsonl'), jsonl(candidates), 'utf8');
fs.writeFileSync(path.join(dataRoot, 'provisional-entity-cards.jsonl'), jsonl(cards), 'utf8');

const anchorList = anchors => anchors.map(anchor => `${anchor.chapter_id}@${anchor.start_offset}:${anchor.end_offset}`).join('<br>');
const sceneList = sceneIds => sceneIds.join(', ');
const decisionZh = candidate => candidate.selected ? '选择' : '拒绝';
const reasonZh = {
  recurring_story_bearing_character: '跨场复用且承担故事语义的角色',
  recurring_story_bearing_location: '跨场复用且承担故事语义的地点',
  story_bearing_prop: '承担故事语义的道具',
  continuity_critical_costume: '必须保持连续性的服装',
  ordinary_background: '普通背景，不升级为实体',
  one_off_non_reusable: '一次性且不可复用',
  unsupported: '剧本/原文不足以支持稳定设计',
};
const kindZh = { character: '角色', location: '地点', prop: '道具', costume: '服装', ordinary_background: '普通背景' };
const detailMd = detail => {
  if (detail.provenance === 'source_locked') return `- \`source_locked\`：${detail.detail}\n  - 锚点：${anchorList(detail.raw_anchors)}`;
  return `- \`visualization_inference\`（可撤销）：${detail.detail}\n  - 依据：${detail.basis}`;
};

const config = readJson('project-config.json').visual_brief;
const cardsMd = cards.map(card => `### ${card.provisional_id}｜${card.label}\n\n- 类型：${kindZh[card.kind]}\n- 候选：${card.candidate_id}\n- 场景：${sceneList(card.scene_ids)}\n\n${card.visual_details.map(detailMd).join('\n\n')}`).join('\n\n');
const bibleMd = `# 实体圣经候选（批准前）\n\n状态：\`needs_review_candidate\`。本文件只包含临时卡，不包含稳定实体 ID、注册表或场景回填。\n\n## 已确认视觉总则\n\n- 媒介：二维绘本动画；分层插画、有限角色动画、镜头内动作。\n- 画风：英伦乡野水彩 + 彩铅；柔和纸张纹理、克制轮廓、低饱和自然色。\n- 情绪色彩弧：低落期偏冷灰，恢复逐步回暖；不用夸张特效代替心理表演。\n- 写实程度：中度风格化表演写实；动物头部与体态可辨，拟人服装/站姿/手部动作，不过度 Q 版。\n\n## 临时视觉卡\n\n${cardsMd}\n`;
fs.writeFileSync(path.join(outRoot, 'entity-bible.md'), bibleMd, 'utf8');

const byKind = kind => candidates.filter(candidate => candidate.kind === kind);
const selectedByKind = kind => byKind(kind).filter(candidate => candidate.selected).length;
const sourceDetails = cards.flatMap(card => card.visual_details).filter(detail => detail.provenance === 'source_locked').length;
const inferenceDetails = cards.flatMap(card => card.visual_details).filter(detail => detail.provenance === 'visualization_inference').length;
const candidateRows = candidates.map(candidate => `| ${candidate.candidate_id} | ${candidate.label} | ${kindZh[candidate.kind]} | ${decisionZh(candidate)} | \`${candidate.selection_reason}\`（${reasonZh[candidate.selection_reason]}） | ${sceneList(candidate.scene_ids)} | ${anchorList(candidate.raw_anchors)} |`).join('\n');
const reviewMd = `# 实体圣经审核包\n\n审核项：\`entity_bible\`\n\n上游批准：\`DEC-V3-012\`，绑定 \`04-screenplay/screenplay-review.md\`（SHA-256：\`a18d8be25ce5ca9cf662d1b7e0f5f39c5155824d74696b95aadaa063c4eb7f70\`）。\n\n## 审核结论建议\n\n候选覆盖全部 23 个获批场景。普通背景和一次性非复用对象明确拒绝；所有已选对象均有且仅有一张 \`PROV-*\` 临时卡。当前未创建稳定实体 ID、稳定注册表或场景回填。\n\n请重点审查：\n\n1. 蛤蟆低谷旧毛衣与恢复期花呢常服是否正确表达“偏冷灰 → 逐步回暖”，且没有把推断颜色伪装为原文；\n2. 苍鹭、河鼠、獾及蛤蟆父亲的服装均为可撤销生产推断，是否接受这一长线一致性方案；\n3. 蛤蟆父亲只作为 SCENE-0019 / SCENE-0036 的记忆形象，不得被扩写为新增现实事件；\n4. 河面、会晤空间、午宴包厢及普通家具餐具不升级为稳定实体。\n\n## 统计\n\n- 候选总数：${candidates.length}\n- 已选：${cards.length}\n- 角色：${byKind('character').length} 候选 / ${selectedByKind('character')} 已选\n- 地点：${byKind('location').length} 候选 / ${selectedByKind('location')} 已选\n- 道具：${byKind('prop').length} 候选 / ${selectedByKind('prop')} 已选\n- 服装：${byKind('costume').length} 候选 / ${selectedByKind('costume')} 已选\n- 普通背景：${byKind('ordinary_background').length} 候选 / 0 已选\n- \`source_locked\` 视觉细节：${sourceDetails}\n- \`visualization_inference\` 视觉细节：${inferenceDetails}（全部声明可撤销并附依据）\n\n## 候选选择台账\n\n| 候选 | 名称 | 类型 | 决定 | 受控理由 | 全部场景 | 原文锚点 |\n| --- | --- | --- | --- | --- | --- | --- |\n${candidateRows}\n\n## 最小临时视觉卡\n\n${cardsMd}\n\n## 审核边界\n\n批准必须同时绑定本审核 Markdown、\`entity-bible.md\` 与 \`provisional-entity-cards.jsonl\` 的当前哈希。批准前禁止建立稳定注册表和场景回填；如任一内容或哈希变化，批准必须失效并重新审核。\n`;
fs.writeFileSync(path.join(outRoot, 'entity-bible-review.md'), reviewMd, 'utf8');

const reviewJson = {
  review_item: 'entity_bible',
  screenplay_approval: {
    step: 4,
    review_item: 'screenplay',
    path: '04-screenplay/screenplay-review.md',
    sha256: 'a18d8be25ce5ca9cf662d1b7e0f5f39c5155824d74696b95aadaa063c4eb7f70',
    decision_id: 'DEC-V3-012',
  },
  scene_noun_inventory_sha256: shaFile('05-entity-bible/data/scene-noun-inventory.jsonl'),
  entity_candidates_sha256: shaFile('05-entity-bible/data/entity-candidates.jsonl'),
  provisional_cards_sha256: shaFile('05-entity-bible/data/provisional-entity-cards.jsonl'),
  entity_bible: { path: '05-entity-bible/entity-bible.md', sha256: shaFile('05-entity-bible/entity-bible.md') },
  review_markdown: { path: '05-entity-bible/entity-bible-review.md', sha256: shaFile('05-entity-bible/entity-bible-review.md') },
};
fs.writeFileSync(path.join(dataRoot, 'entity-bible-review.json'), JSON.stringify(reviewJson, null, 2) + '\n', 'utf8');

const summary = {
  candidate_count: candidates.length,
  selected_count: cards.length,
  counts_by_kind: Object.fromEntries(['character', 'location', 'prop', 'costume', 'ordinary_background'].map(kind => [kind, { candidates: byKind(kind).length, selected: selectedByKind(kind) }])),
  source_locked_detail_count: sourceDetails,
  visualization_inference_detail_count: inferenceDetails,
  hashes: {
    review_markdown: reviewJson.review_markdown.sha256,
    entity_bible: reviewJson.entity_bible.sha256,
    provisional_cards: reviewJson.provisional_cards_sha256,
    noun_inventory: reviewJson.scene_noun_inventory_sha256,
    candidates: reviewJson.entity_candidates_sha256,
    review_json: shaFile('05-entity-bible/data/entity-bible-review.json'),
  },
};
console.log(JSON.stringify(summary, null, 2));

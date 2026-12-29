# MGR:R 汉化 · 译员须知（每个子代理必读）

## 任务
把 `TRANS/chunks/chunk_XXX.jsonl` 里的英文逐条译成**简体中文**，写到 `TRANS/out/chunk_XXX.jsonl`。

- 输入每行：`{"i": 段落编号, "lines": ["行1", "行2", ...]}`
- 输出每行：`{"i": 同一个段落编号, "zh": ["译行1", "译行2", ...]}`
- **`zh` 的数组长度必须与 `lines` 完全一致**（一行英文对应一行中文，不得合并、拆分、增删行）。画面逐行渲染，行数错一条整段就错位。
- 每段字数尽量不超过英文原文字符数（中文一个字约等于 2 个英文字符的宽度；上限约为英文长度，宁短勿长），不能溢出屏幕。

## 风格：现代小岛秀夫（MGS5 / 死亡搁浅 2 时代）
- 口语台词：短促、冷峻、克制、有军人味；少用书面语、少用"哩/呢/哟/哦"等二次元语气词，也别端着。
- Codec 通讯：专业、简洁，像真实的无线电通话（"收到""明白""这里是……"）。
- 设定/UI/教程文本：准确、干净、直白，不玩梗，不加戏；UI 用语统一（如"按 [b/...] 键""进入……模式"）。
- 台词里的粗口照译但不夸张（damn→该死/见鬼，shit→该死/妈的，son of a bitch→狗娘养的），保持角色身份（山姆带点南美味、洒脱；日落风粗暴张狂；季风冷静文艺；阿姆斯特朗政客腔）。
- 不要文言，不要翻译腔（"让我做这个"→自然中文），不要解释性扩写。

## 硬性规则
1. **方括号标记原样保留、位置合理**：`[b/B-Use-Subweapon]`、`[c/0x8003:127]`、`[s/xxx/f:9]` 这类是游戏内图标/按键/字体指令，**一个字符都不能改**（不改大小写、不翻译、不删空格），只可随语序移动。
2. **专有名词严格按《译名表》**（见 `译名表_定稿.md`，以文件为准；速查见下）。
3. 人名/地名以外的冷门设定词（某个兵器型号、论文名、梗）拿不准时：**保留英文原名不动**，不要瞎编；无需向用户求证，直接保留原文即可。
4. 数字、单位、型号（如 Cyborg、LQ-84i、BP、FC）按译名表；单位如 m/km/h 保留。
5. 原文是全大写或带 `...`、`--`、`!?` 的，保留语气与标点风格（中文可用"……""——"）。
6. 原文为空串就给空串。原文只有符号/数字就照搬。
7. 不要在译文中出现英文半角逗号接中文的混乱；中文用全角标点（句号。逗号，问号？感叹号！引号""），但**标记内**保持半角。
8. 每行输出必须是合法 JSON（用 Python `json.dumps` 写，`ensure_ascii=False`）。

## 译名速查（完整表见 `译名表_定稿.md`）
Raiden=雷电 / Jack the Ripper=开膛手杰克 / Jetstream Sam=急流风山姆 / Samuel Rodrigues=塞缪尔·罗德里格斯 / Sundowner=日落风 / Monsoon=季风 / Mistral=米斯特拉尔风 / Steven Armstrong=史蒂文·阿姆斯特朗 / Blade Wolf=刃狼 / LQ-84i=LQ-84i / Boris=鲍里斯 / Kevin=凯文 / Courtney=考特妮 / Doktor=博士 / Wilhelm Voigt=威廉·福格特 / Sunny=桑妮 / George=乔治 / Desperado Enforcement LLC=保留英文 / World Marshal Inc.=保留英文 / Maverick Security Consulting=Maverick安全咨询 / Peace Sentinel=和平哨兵 / PMC=私人军事公司 / Abkhazia=阿布哈兹 / Guadalajara=瓜达拉哈拉 / Denver=丹佛 / Colorado=科罗拉多 / Pakistan=巴基斯坦 / Metal Gear=合金装备 / Zandatsu=「斩夺」 / Blade Mode=剑刃模式 / Ripper Mode=撕裂模式 / HF Blade=高频振动刀 / Murasama=「村正」 / Cyborg=赛博格 / Codec=Codec / Nanopaste=纳米修复膏 / BP=战斗点数(BP) / FC=燃料电池(FC) / Gekko=月光 / Dwarf Gekko=矮月光 / Metal Gear RAY=合金装备 RAY / Metal Gear EXCELSUS=合金装备 EXCELSUS / UG=无人兵器 / VR Mission=VR训练 / Slider=滑翔者 / Mastiff=獒犬

## 自检（写完必须做）
用 python 读回自己写的文件：条数、序号与输入一一对应、`len(zh)==len(lines)`、方括号标记逐条与原文一致（可排序比较）。通过后回复只写 `DONE chunk_XXX`。

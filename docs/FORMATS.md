# MGR:R PC 版格式逆向笔记

研究对象是 Steam 版《METAL GEAR RISING: REVENGEANCE》（appid 235460）的 `GameData/data000.cpk`。下面只记录已经用原始文件、脚本往返或实机验证过的结论；推测会单独标明。所有脚本里的常量都可以和本文互相印证。

> 小端 / 大端均指多字节整数在文件里的字节序。偏移默认是文件内绝对偏移，除非特别注明。

## 1. CPK 外层归档（大端）

`data000.cpk` 是 CRIWARE 的 CPK 容器。原版文件大小 778,408,832 字节，`TocOffset = 0x800`，TOC 中一共有 5,507 项。

- CpkHeader 是一张 UTF 表（以 `@UTF` 开头），位于 `0x10`，表头含 35 列定义。关键字段：`TocOffset = 0x800`、`TocSize = 245208`、`ContentOffset = 0x3c800`、`ContentSize = 778094592`、`EtocOffset = 0x2e649000`、`EtocSize = 66432`。
- 读 UTF 的整数时要按 UTF 自己的列类型与大端序解码，不能按普通 C 结构体硬套。
- TOC 也是一张 UTF 表，在 `TocOffset + 0x10`。`rows_start = 0x85c`，行宽 32 字节。列包括 `DirName`、`FileName`、`FileSize`、`ExtractSize`、`FileOffset`、`ID`、`UserString`、`RC` 等。
- **偏移基准**：TOC 中的 `FileOffset` 不是相对文件开头，而是相对 `TocOffset (0x800)`。文件数据真实位置 = `FileOffset + 0x800`，长度 = `FileSize`。
- ETOC 在文件尾，魔数 `ETOC\xff\x00\x00\x00`，里面还有一张 `CpkEtocInfo` UTF 表，主要记录本地目录名。只改已有文件内容、不增删条目时不用动它。
- 取出的每个文件都是 CRILAYLA 压缩流；`ExtractSize` 是解压后大小。

`research/tools/cpk.py`、`dump_files.py`、`cpk_scan.py`、`utf_dump.py` 是读取/探查用的版本；`tools/cpk.py` 是构建脚本使用的精简版。

## 2. CRILAYLA 压缩（解压已完全打通）

文件布局：

```text
0x00  "CRILAYLA"                       8 字节魔数
0x08  u32 LE  uncompressed_size - 0x100
0x0c  u32 LE  header_offset = FileSize - 0x110
0x10  LZ 位流（压缩数据）
...   256 字节明文前缀（解压输出的前 256 字节）
```

解压的关键，每一条都是踩过的坑：

1. **位流是倒着读的**：从位流末尾往前取字节，`offset_p--`；每个字节内部按 MSB → LSB 读位。按正向读会一直得到 offset≈1 的垃圾。
2. 每读一位 flag：`1` = 回引匹配，`0` = 字面量（与某些资料写的相反）。
3. 匹配时 offset = `get_bits(13) + 3`。因为输出是反向构建的，这是正向引用，不是普通 LZ 的向窗口后方回看。
4. 长度用 `{2, 3, 5, 8}` 位分档的变长编码。某档读到全 1 后，继续读 8 位块并累加，直到块值不等于 255。
5. 输出先反向写，再翻转；最后的 256 字节前缀直接是明文。

验证基准：`ba0013.txt` 的 `ExtractSize=691, FileSize=520`，解压字节数精确匹配；`ckmsg_codec_1st_us.dat` 解压后 1,163,264 字节，同样精确。移植自 CriPakTools 的 `DecompressCRILAYLA`，见 `tools/crilayla_final.py` 的 `decompress_crilayla(data)`。

压缩方向：仓库的 `tools/cpktool` 去掉了对原生 `LibCRIComp` 的 P/Invoke，`CompressCRILAYLA` 直接抛 `NotSupportedException("store-only build")`；`PatchCPK.Patch` 对替换项走未压缩存储（`FileSize == ExtractSize`）。游戏能正确加载，代价是产物体积更大（本机成品 CPK 约 873 MiB）。

历史弯路：`research/tools/brute*.py`、`xor_test.py`、`enc_test.py` 等都在试正向位流、各种变长码族或猜测加密，全部无效。后来移植 CriPakTools 才定位到根因只是读取方向。

## 3. `.dat` 容器（小端）

`.dtt` 和文本 `.dat` 用的都是这套容器，只是内嵌对象不同。

```text
0x00  "DAT\0"
0x04  u32 FileCount
0x08  u32 FileTableOffset
0x0c  u32 ExtensionTableOffset
0x10  u32 NameTableOffset
0x14  u32 SizeTableOffset
0x18  u32 HashMapOffset
```

其后是偏移表、扩展名表、名字表、大小表、哈希表和真正文件数据。`tools/zh_build.py` 里 `parse_dat()` / `pack_dat()` 是可用的拆包/回封实现；打包时 `dat` / `wtb` 成员按 0x1000 对齐，其余按 0x10，整个容器对齐到 0x1000。哈希表部分的 `pre`、桶数、排序与校验细节直接看源码，别凭印象改。

常见成员：

| 外层文件 | 内嵌内容 | 作用 |
| --- | --- | --- |
| `ckmsg_*_us.dat` | `.mcd` + `.bxm` + `.rad` | 对白/字幕/任务目标等文本。真正要替换的是 `.mcd`；`.bxm` 是消息骨架（如 `Ccom1000_101010`），`.rad` 是消息图。当前流水线保留原 `.bxm` / `.rad`，只重建 `.mcd` 后原位封回 |
| `ckmsg_*_us.dtt` | 一个 `.wtb` | 对应文本文件使用的字形图集 |

`dat_dump.py`、`datpack.py`、`test_datpack.py` 是容器层的探针/测试。注意一些语言变体：`*_de/es/fr/it/pt/us.dat` 是分开的文件；base 无语言后缀的通常是日文，图集也大得多。本次只处理 `_us`，没有碰其它语言。

## 4. `.mcd` 文本/消息库（小端）

这是汉化最核心的结构。`tools/mcd.py` 的 `Mcd` 类负责解析/解码，`tools/mcd_encode.py` 的 `Encoder` 是最早的编码原型，实际生产用 `tools/zh_build.py` 的 `build_mcd()`。

### 4.1 总体布局

文件开头是一个 40 字节头（10 个小端 u32），成对给出各区的偏移与数量：

```text
messagesOffset,  messagesCount
symbolsOffset,   symbolsCount
glyphsOffset,    glyphsCount
fontsOffset,     fontsCount
eventsOffset,    eventsCount
```

以英文样本 `ckmsg_codec_1st_us.mcd`（933,496 字节）为例：文件句柄区从 `0x28` 开始到 `messagesOffset = 0xAB9B4`，Messages 有 2,631 条，Symbols 96 条，Glyphs 96 条，Fonts 若干，Events 若干。各区之间具体的交错排列用解析器读指针，不要假设固定顺序。

### 4.2 Letters（文本本体）

每个字符是 4 字节：`glyphId: u16` + `kerning: i16`，全部小端。

- `glyphId` 不是 ASCII/Unicode，是 **Glyphs 表的下标**，也就是字形在纹理图集里的编号。英文原文件里它基本等于字符第一次出现的顺序（所以文件开头 "Control, it's Raiden." 对应的字形号从 0 一路排下去）。
- `kerning` 是字距微调，英文原版常见 -1、-2；空格等特殊码用 kerning 存附加参数。
- 普通字形之外的特殊 raw code：
  - `0x8000`：分隔/终止哨兵（编码器在每行字序列后放它）。
  - `0x8001`：空格，kerning 存空格宽度性质的参数，编码器写 3。
  - `0x8003`：图标/按键等非文字 glyph。kerning 位置存具体参数：例如 `[b/B-Use-Subweapon]`、`[b/C-A]` 这类按钮重映射到 100–110 / 2–24 等按钮 ID；`[c/0x8003:100]` 直接写参数 100。`zh_build.py` 顶部 `BTN` 表列了见过的映射。译文里这些方括号标记必须原样保留，不能翻译或改大小写。

把英文原文对照 JSON 和解析结果逐字符对，就能还原 `glyphId → Unicode`。`mcd_dump.py` 是最初的转储工具。

### 4.3 Messages / Paragraphs / Lines

逻辑上是三层：

- **Message**（16 字节）：`[paragraphsOffset u32][paragraphsCount u32][seqNumber u32][eventId u32]`。`eventId` 就是 F-SERVO JSON 里的哈希键（例如 `0x765bd9d3`）。
- **Paragraph**（20 字节）：`[linesOffset u32][linesCount u32][vpos i32?][hpos u32][fontId u32]`。`fontId` 对应 JSON 的 `fontId`。英文对白通常 `fontId = 3`，每个段落 1 行或多行。`hpos` 是段落字符数/行宽相关字段，**改译文长度后必须按新文本重算**，编码器已经这样做；照抄原值在长短变化后会导致排版/裁剪错误。推测 `vpos` 是垂直偏移，本次对白均为 0，没改。
- **Line**（24 字节）：`[lettersOffset u32][padding u32][lettersCount u32][length2 u32][below][horiz]`。`lettersOffset` 指向 Letters 区中该行的 4 字节字序列；`padding` 是累计字符数一类的簿记，`lettersCount` 是字符数（含特殊码），`length2` 常见等于 `lettersCount + 1`。`below` 是下沉/基线预留，`horiz` 是水平微调，样本里常见 below=39、horiz=0。

编码时保留原始事件顺序、段落数、每段行数；只替换每行的字符码和必要度量。译文 `zh` 数组长度必须和原文 `lines` 一致，否则整段错位。

### 4.4 Symbols / Glyphs / Fonts / Events

- **Symbols**（每条 8 字节）：`[fontId u16][unicode u16][glyphId u32]`，按 code 排序。它把真实字符映射到 Glyphs 下标。英文原版含大小写、数字、标点，部分槽位是带重音的拉丁扩展字符。
- **Glyphs**（每条 40 字节）：`[textureId u32][u1,v1,u2,v2,width,height,above,below,horiz 各 f32]`。前两个是图集矩形，后面是绘制所需的尺寸/基线度量。texId 在英文样本里是 `0x672f8679`；新加的汉字字形需要真实度量，不能一直复制占位值。`tools/zh_build.py` 用 Pillow 的 `font.getlength()` / `getbbox()` 计算步进和包围盒，再写入新 Glyphs 记录。
- **Fonts**（每条 20 字节）：`[id][width][height][below][horiz]`，样本里有 id=3 与 id=9 等条目；`fontId=3` 的对白正文用同一套字形表。
- **Events**：样本每条 40 字节，含消息 ID 和 32 字节名称，属于原始消息系统簿记，重建时保留。

实测往返：`mcd_encode.py` 英→英 2,631/2,631 条解码一致，文件大小仍为 933,496。中文测试消息 "控制，这里是雷电。" 能正常分配新 glyphId、扩 Symbols 并正确解码。

### 4.5 18 个没有现成 JSON 的文本

F-SERVO 导出的 JSON 不覆盖全部 `_us`。`tools/extract_missing.py` 额外从原版 MCD 读出了 18 个漏网文件的结构与正文，清单见 `translation/source/missing18_source.json`，追加语料在 `para_corpus_missing18.jsonl`，译文在 `translation/output/out_missing18.jsonl`（编号 7513–7740）。

其中 `ckmsg_p460_us.dat` 在原版 CPK 里只有 `.dat`，没有配对的 `_us.dtt`，内文是两行日文/特殊字体。强行重建没有可用的原图集模板，暂不处理，构建器会打印 `SKIP` 并保留原样。另有重复 `eventId` 的条目（如 pd30/pd40/pd50），经逐字核对文本相同，共用同一译文。

## 5. `.dtt` / WTB / DDS 字形图集

### 5.1 容器

- `.dtt` 本身仍是 `DAT\0` 容器，里面只有一个成员，比如 `ckmsg_codec_1st_us.wtb`。
- `.wtb` 以 `WTB\0` 开头，头部标记纹理数量 `numTex=1` 及若干偏移表；内嵌一张 DDS 纹理。英文样本的 `.wtb` 很小（约 143 KiB 量级），纹理是 **512×256、DXT5 (BC3)**；base 日文字体图集则大得多，因为要容纳 CJK 字形。`research/tools/font_compare.py`、`dtt_probe.py` 是早期探针。
- DDS 在 `.wtb` 内是标准 DDS 头 + BC3 数据块。英文原图集可以理解为白色 RGB + Alpha 覆盖度的字形蒙版。

### 5.2 中文图集生成

`tools/zh_build.py` 的流程：

1. 扫描该文件所有译文里实际用到的字（加 ASCII 与全角标点），用 `MiSans-Regular.ttf`、`FONT_SIZE=30` 排版。行高 `H=39`，`PAD=2`，总回退基线 30 px。
2. `plan_atlas()` 从 256/512/1024/2048/4096 里选长宽较小、面积合适的方形尺寸，按字宽贪心排布每个字的包围盒；小文件可能是 512×512，整段 Codec 大文件到 2048×2048，个别 DLC 文件会到 1024×2048 等非方图。
3. `render_atlas()` 用 Pillow 在灰度画布上把每个字画成 alpha 覆盖度，同时给出真实 `above/below/horiz` 与字形框。
4. `encode_dxt5_alpha()` 把 alpha 按 4×4 块编码成 BC3 alpha 端点/索引，颜色块固定写成白色。这一步是纯 Python/NumPy；早期实验 `research/tools/enc_test.py` 是编码验证，`zh_font.py` 保留了另一版 DDS 封装工具。不是 GPU 显卡压缩，速度较慢但结果被游戏接受。
5. `make_wtb()` 修改原 WTB 的尺寸字段并放入新的 DDS 块；`pack_dat()` 把它封回 `.dtt`。

实机截图 `docs/images/preview.png` 里就是这套图集的渲染结果。字体文件本身没有随仓库分发；脚本默认读取 `%LOCALAPPDATA%\Microsoft\Windows\Fonts\MiSans-Regular.ttf`，也可用 `MGRR_FONT` 指向任意本地路径。最初也评估过直接套 3DM 的字库/字体，后来确认自己按需从 MiSans 生成更可控，3DM 的成品只作为对照备份。

## 6. 界面文本（未完成，只记录线索）

`ui_*.dat` 里的 MCD 和 `ckmsg` 是同一套格式，但字体使用更复杂，目前没有接入构建流水线。已经确认的点：

- 对白用的小字库是各文件自己的局部图集；界面还引用全局图集（如 `MessCommon.mcd` 里的 font 0/6/8）。一个 `ui_option` 文件的本地 Symbol 表只列了 `(`, `)`, `a`, `e`, `i`, `l`, `n`, `o`, `t`, `v`, `y`, `®` 等少数几个局部字形。
- 正文里的 raw code 高位 `0x4000` 像是“引用全局字形”的标志：例如 `0x407c` 去掉 `0x4000` 得 124，对应全局 MessCommon font 8 的第 124 号字形 `S`；同理 0x406e → 全局 `E`，拼出菜单里的 `SYSTEM` 一类大写标题。`0x406a` 等值也符合这个解释。
- 小于 `0x100` 的值是本地 Symbol 的 glyphId，例如同一文件里的局部符号。
- 2/3/7/9/10/11 等其他 fontId 有自己的局部表，存在日文假名、图标字体等混合情况。

因此 UI 汉化不是把对白流水线原样跑一遍：要么往全局字体图集补字并重排 UI MCD 的编码，要么改写为本地字体引用；还要处理固定宽度的菜单/按钮和按键图标。这部分留待后续，当前游戏里的 `OBJECTIVE`、`VR MISSIONS`、HUD、菜单都是原版英文。

## 7. 已排除的方向

| 尝试 | 结果 / 原因 |
| --- | --- |
| F-SERVO GUI 逐个导入 JSON 再导出 | 只能导文本，不能回写二进制，300+ 个文件也不可批处理；放弃作为生产工具，只拿它做文本导出/格式参考 |
| F-SERVO 的 Rust DLL 找编解码入口 | `rpu_*` 导出全是 3D 渲染/相机；MCD/DTT 解析在编译后的 Dart 里，不能直接复用 |
| 正向读 CRILAYLA 位流并暴力枚举变长码 | 全部失败；真正原因是反向读位流 |
| 从 `.wtb` 纹理反推 glyphId→字符 | WTB 只是图片，映射在 MCD 的 Symbols/Glyphs 表里；早期方向错，后来改从 MCD 头解析 |
| 改 `data002.cpk` 的 `.txt` | 那是 Debug/sound 下 Wwise 事件表，不是对白；正文在 `data000.cpk` 的 `ckmsg` / `ui` |
| 直接分发原版 CPK 或提取物 | 版权与体积都不合适；仓库只存自己的脚本、译文和生成产物，游戏文件用户自备 |

## 8. 最小复现顺序

1. `crilayla_final.decompress_crilayla(raw)` 解出 `ckmsg_*_us.dat`。
2. `zh_build.parse_dat()` 取内嵌 `.mcd`。
3. `mcd.Mcd` 读结构，按 eventId 对照 `translation/source` 的英文与 `translation/output` 的译文。
4. `zh_build.build_mcd()` 写带新中文字形的 MCD；`pack_dat()` 回封 `.dat`。
5. 同名字体的 `.dtt` 解出 WTB，渲染 DXT5 中文图集并回封 `.dtt`。
6. `tools/cpktool` 用替换表读出原版 CPK、写 store-only 新 CPK。
7. 备份原版后替换 `GameData/data000.cpk`，启动验证。

构建完成后的 276 个文件一一对应，可直接用 `build/report_all.json` 检查每个文件用了多少字形、图集多大、MCD/DAT/DTT 各膨胀多少字节。

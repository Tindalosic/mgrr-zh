# METAL GEAR RISING: REVENGEANCE — 中文本地化与 PC 适配

[English introduction](README.en.md)

这是一个围绕 METAL GEAR RISING: REVENGEANCE（Steam appid 235460）PC 版的长期项目。起点是把被做坏的中文汉化重做一遍，之后再做分辨率、帧率等现代化适配，以及后续的维护工作。仓库同时充当我的工作底稿和备份：译文、构建产物、格式逆向笔记，还有一路试出来的脚本，都放在这里。

![游戏内任务目标字幕：前往指定的航点。](docs/images/preview.png)

*实机截图（VR 训练）。任务目标正文已经是中文；上方的 `OBJECTIVE` 标签、HUD 和菜单仍是原版英文，界面文本还没有做。*

## AI 参与说明

**这个项目有大量 AI 深度参与，不是挂个名。** 从 CPK / CRILAYLA / DAT / MCD / DTT 的格式分析、脚本编写、字体图集生成，到全部对白的初译和这份文档的初稿，主要由 AI（DeepSeek Harness 会话及并行子代理）完成；维护者负责确定译名、拍板技术路线、实机试玩、纠错和最终发布。

译文经过自动校验（条目数、行数、字形边界、二进制往返）和实机抽检，但不代表每个字都可靠。发现错译、漏字或显示问题，直接开 issue 就行。

## 现在的进度

| 部分 | 状态 |
| --- | --- |
| 对白、Codec、无线电、任务目标等 `ckmsg` 文本 | 已翻译并写回：**138 / 139** 个 `_us.dat`，7,741 段、12,682 行译文 |
| 中文字形图集 | 已实现：MiSans Regular 30 px → DXT5 图集 → WTB → DTT |
| 实机运行 | 已通过：游戏能进入标题、读取存档并进入 VR 训练，任务目标中文正常显示 |
| 菜单、设置、HUD、系统提示等界面文本 | **未完成**，目前仍为原版英文 |
| `ckmsg_p460_us` | 原版缺配套 `.dtt`，暂时保留原文，构建时跳过 |
| 分辨率 / 高帧率等现代化适配 | 决定直接采用开源项目 HF Blade，本仓库不重复造轮子，也不打包它的文件 |
| 发布包、回滚脚本、后续维护 | 规划中，见 [docs/ROADMAP.md](docs/ROADMAP.md) |

这不是一个“完整汉化已经发布”的状态。对白字幕能玩，另一半界面文本还没动。已经完成的 276 个 `.dat` / `.dtt` 文件在 [`build/`](build)，完整 CPK 太大且含游戏原始数据，只保留在本地。

## 仓库里有什么

| 路径 | 内容 |
| --- | --- |
| [`translation/`](translation) | 译文、分段原文语料、待译术语表和定稿译名 |
| [`tools/`](tools) | 现在实际使用的一整套脚本：CPK 读取、CRILAYLA 解压、MCD 编解码、中文图集生成、`.dat` / `.dtt` 打包，以及 CPK 重打包器源码 |
| [`research/tools/`](research/tools) | 逆向时写过的全部原始小脚本。包含失败的尝试、一次性探针和硬编码路径，作存档用，不要指望直接运行 |
| [`docs/FORMATS.md`](docs/FORMATS.md) | 二进制格式笔记：字段、字节序、偏移基准、已经踩过的坑 |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | 已完成事项、已知缺口和后续计划 |
| [`build/`](build) | 当前构建出的对白 `.dat` / `.dtt`、构建日志和逐文件报告 |

## 是怎么做的

1. 从原版 `data000.cpk` 取出 `ckmsg/*_us.dat`，解 CRILAYLA，拆 DAT 容器，拿到内嵌的 `.mcd`。
2. 解析 MCD：消息 → 段落 → 行，正文不是普通文本，是 `[glyphId, kerning]` 序列；Symbols 表把字符映射到字形编号，Glyphs 表再记录每个字形在图集里的位置和度量。
3. 按 [译名表_定稿.md](translation/glossary/译名表_定稿.md) 翻译。英文原文对照在 `translation/source`，分段译文在 `translation/output`。
4. 用 MiSans 重新渲染每个文件需要的中文字形，生成 BC3/DXT5 图集，重写 WTB 贴图数据并封回 DTT。
5. 重新编码 MCD，封回 DAT；最后把替换文件映射交给 LibCPK 重打包成新的 CPK。游戏原版文件先备份，再安装。

更细的字段说明、数值和失败记录都在 [`docs/FORMATS.md`](docs/FORMATS.md)。

## 想自己跑一遍

仓库不含游戏本体、原版 CPK、F-SERVO 导出的英文 JSON，也不含 MiSans 字体文件。需要自备一份正版游戏和对应文件。

```powershell
pip install -r tools/requirements.txt

# 指向未修改的原版 CPK；游戏目录被覆盖安装后不要拿中文版当输入
$env:MGRR_CPK = "D:\path\to\backup\data000.cpk"
# F-SERVO 导出的 ckmsg_*.mcd.json 所在目录，默认是仓库上一级 \MODDING
$env:MGRR_EXTRACT_DIR = "D:\path\to\MODDING"
# 可选：不设则用 %LOCALAPPDATA%\Microsoft\Windows\Fonts\MiSans-Regular.ttf
$env:MGRR_FONT = "D:\path\to\MiSans-Regular.ttf"
# 可选：不设则写到仓库 build\
$env:MGRR_OUT_DIR = "$env:TEMP\mgrr-build-test"

python tools\zh_build.py ckmsg_p118_us
```

不写文件名会构建全部 `_us.dat`。单个文件几秒钟以内，138 个文件主要是 CPU 渲染字形的时间。工具只读原版 CPK，不会碰 `GameData`。

CPK 重打包器在 [`tools/cpktool`](tools/cpktool)，需要 .NET 8 SDK：

```powershell
dotnet build tools\cpktool\cpktool.csproj -c Release
tools\cpktool\bin\Release\net8.0\cpktool.exe 原版.cpk 输出.cpk build\patch_map.tsv
```

`build/patch_map.tsv` 已列出本版 276 个替换项到 `build/` 的相对路径，在仓库根目录执行即可。清单每行是 `CPK 内路径<TAB>替换文件路径`。当前构建方式是 store-only（替换项不压缩），原版可读、游戏能加载，体积会比压缩版大。

## 现代化适配

分辨率、宽屏 FOV、高帧率计时修复这些，不再自己重写。直接使用 [Tunakal/hf-blade](https://github.com/Tunakal/hf-blade)（v0.4.3，MIT，独立的 `dinput8.dll` 内存补丁，不改磁盘文件）。本仓库与下游只记录搭配经验和注意事项，不分发、不内置它的代码或二进制。它目前仍由原作者标注为开发中版本，稳定性以那边为准。

## 译名与分工

- 译名以 [译名表_定稿.md](translation/glossary/译名表_定稿.md) 为准。雷电、急流风山姆、日落风、季风、米斯特拉尔风、刃狼、赛博格、「斩夺」、高频振动刀这些定稿不再更动；新出现的专名先查表，查不到且不确定的留给维护者裁定。
- 中文不是英文的字幕逐字对译，目标是现代小岛秀夫作品那种克制、口语、专业的语气；有争议的术语和译法欢迎带上下文指出。

## 致谢

- F-SERVO（v1.4.19-mgrr）及其作者：文本导出与 MCD/DTT 结构参考。
- CriPakTools 及 Xzonn 的 LibCPK：CRILAYLA 解压算法与 CPK 重打包基础；本仓库的 `cpktool` 是在其基础上改成不依赖原生压缩库的版本。
- [Tunakal/hf-blade](https://github.com/Tunakal/hf-blade)：现代化适配采用的上游项目。
- MiSans：本方案使用的界面字体，字体本身未随仓库分发。

本项目是非官方爱好者项目，与 Konami、PlatinumGames 无关。游戏及角色相关权利归各自权利人所有。

## 许可

本仓库中自行编写的脚本、译文整理与文档以 MIT 许可提供，见 [LICENSE](LICENSE)。游戏原始文本、字体、商标及其他第三方内容不在许可范围内。

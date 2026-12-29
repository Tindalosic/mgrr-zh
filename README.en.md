# METAL GEAR RISING: REVENGEANCE — Chinese Localization & PC Modernization

[中文简介](README.md)

This is a long-term project for the PC release of METAL GEAR RISING: REVENGEANCE (Steam appid 235460). It started with rebuilding the Chinese localization from scratch, and later grew to include modern display and performance adaptations and ongoing maintenance. The repository doubles as my working archive: translations, build outputs, reverse-engineering notes and scripts — including the ones that did not work — are kept here together.

![In-game objective subtitle in Chinese](docs/images/preview.png)

*Actual gameplay capture from the VR tutorial. The objective text is Chinese. The `OBJECTIVE` label above it, the HUD and all menus are still original English and have not been localized yet.*

## How AI was involved

**AI played a major role in this project; this is not a token credit.** Format analysis of the CPK / CRILAYLA / DAT / MCD / DTT containers, the tooling, font-atlas generation, the first pass of every dialogue translation and the first draft of these documents were largely produced by AI (DeepSeek Harness sessions and parallel sub-agents). The maintainer set the terminology, chose the technical direction, tested in-game, made corrections and approves what is published.

Translations are checked automatically (entry and line counts, glyph bounds, binary round-trips) and sampled in the running game. That does not make every line perfect. If you find a mistranslation, a missing character or a visual glitch, feel free to open an issue.

## Where things stand

| Part | Status |
| --- | --- |
| Dialogue, Codec, radio and objective text in `ckmsg` | Translated and rebuilt: **138 / 139** `_us.dat` files, 7,741 paragraphs / 12,682 lines |
| Chinese glyph atlases | Working: MiSans Regular 30 px → DXT5 atlas → WTB → DTT |
| In-game smoke test | Passed: title screen, save load and the VR tutorial run; Chinese objective text renders correctly |
| Menus, settings, HUD, system and tutorial labels | **Not done** — currently still English |
| `ckmsg_p460_us` | The original archive has no matching `.dtt`; left untouched and skipped by the builder |
| Resolution, widescreen, high-framerate fixes | We decided to use the upstream HF Blade project rather than reimplement it; nothing from it is bundled here |
| Release packaging, rollback scripts, future maintenance | Planned — see [docs/ROADMAP.md](docs/ROADMAP.md) (Chinese) |

This is not a finished localization release yet. Dialogue and subtitles are playable; the UI half has not been started. The 276 generated `.dat` / `.dtt` files are in [`build/`](build). The full CPK is kept locally only: it is large and contains original game data.

## What is in the repository

| Path | Contents |
| --- | --- |
| [`translation/`](translation) | Translations, segmented source corpus and the approved glossary |
| [`tools/`](tools) | The pipeline in use: CPK reader, CRILAYLA decompressor, MCD codec, Chinese atlas generator, `.dat` / `.dtt` packer and CPK repacker sources |
| [`research/tools/`](research/tools) | Every original reverse-engineering probe, including failed experiments and hard-coded paths. Kept for the record, not guaranteed to run as-is |
| [`docs/FORMATS.md`](docs/FORMATS.md) | Binary format notes: fields, endianness, offset bases and dead ends (Chinese) |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Done, open items and what comes next (Chinese) |
| [`build/`](build) | Current dialogue `.dat` / `.dtt` outputs, build log and per-file report |

## Pipeline in short

1. Pull `ckmsg/*_us.dat` from the original `data000.cpk`, decompress CRILAYLA, unpack the DAT container and get the embedded `.mcd`.
2. Parse MCD as messages → paragraphs → lines. Text is stored as `[glyphId, kerning]` pairs; the Symbols table maps characters to glyph indices, and Glyphs describes each glyph's atlas rectangle and metrics.
3. Translate against the approved [glossary](translation/glossary/译名表_定稿.md). Source paragraphs are under `translation/source`; translated paragraphs are under `translation/output`.
4. Render the needed Chinese glyphs with MiSans into a BC3/DXT5 atlas, rewrite the WTB texture and wrap it back into a DTT.
5. Encode the new MCD, wrap it into DAT, then hand a replacement map to LibCPK to repack the CPK. The original game files are backed up before installation.

Details, numbers and the approaches that failed are documented in [`docs/FORMATS.md`](docs/FORMATS.md).

## Building it yourself

The repository does not contain the game, the original CPK, the English JSON exports from F-SERVO, or the MiSans font file. You need your own legitimate copy and matching inputs.

```powershell
pip install -r tools/requirements.txt

# An untouched original CPK. Do not use an already-modded copy as input.
$env:MGRR_CPK = "D:\path\to\backup\data000.cpk"
# Directory holding F-SERVO's ckmsg_*.mcd.json exports (default: ..\MODDING)
$env:MGRR_EXTRACT_DIR = "D:\path\to\MODDING"
# Optional; defaults to %LOCALAPPDATA%\Microsoft\Windows\Fonts\MiSans-Regular.ttf
$env:MGRR_FONT = "D:\path\to\MiSans-Regular.ttf"
# Optional; defaults to the repository's build\ directory
$env:MGRR_OUT_DIR = "$env:TEMP\mgrr-build-test"

python tools\zh_build.py ckmsg_p118_us
```

Omit the file name to build every `_us.dat`. A single file takes a few seconds; most of the cost for all 138 is CPU glyph rasterization. The builder only reads the original CPK and never writes into `GameData`.

The CPK repacker lives in [`tools/cpktool`](tools/cpktool) and needs the .NET 8 SDK:

```powershell
dotnet build tools\cpktool\cpktool.csproj -c Release
tools\cpktool\bin\Release\net8.0\cpktool.exe original.cpk output.cpk build\patch_map.tsv
```

`build/patch_map.tsv` already maps all 276 replacements to their relative paths under `build/`; run the command from the repository root. Each line of the list is `path-inside-CPK<TAB>replacement-file-path`. This build is store-only (replaced entries are uncompressed). The game loads the result; it is larger than the original compressed archive.

## Modernization

Resolution, widescreen FOV and high-framerate timing fixes are not being reimplemented here. The project uses [Tunakal/hf-blade](https://github.com/Tunakal/hf-blade) directly (v0.4.3 at the time of writing, MIT, an independent `dinput8.dll` memory-patch mod that leaves files on disk untouched). This repository only keeps integration notes and does not distribute or embed its code or binaries. Upstream marks it as work in progress; its stability is tracked there.

## Credits and licensing

- F-SERVO (v1.4.19-mgrr) and its authors for text export and the MCD/DTT structural reference.
- CriPakTools and Xzonn's LibCPK for the CRILAYLA decompression algorithm and the basis of the repacker. The `cpktool` here is adapted to build without the native compression library.
- [Tunakal/hf-blade](https://github.com/Tunakal/hf-blade) for the modernization work.
- MiSans for the UI font used in the generated atlases. The font itself is not redistributed.

This is an unofficial fan project, not affiliated with Konami or PlatinumGames. Code, translation compilation and documents authored here are MIT licensed (see [LICENSE](LICENSE)). Original game text, fonts, trademarks and other third-party content are outside that license. The full rundown of the localization implementation is in Chinese in [`docs/FORMATS.md`](docs/FORMATS.md).

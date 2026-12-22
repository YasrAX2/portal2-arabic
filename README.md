# Portal 2 Arabic Localization (تعريب بورتال 2)

Full Arabic localization for **Portal 2** (`Steam AppID 620`, `PatchVersion 2.0.0.1`, Windows x86) with a standalone **Rust `.exe` installer** (zero Python/PowerShell dependencies for players).

## Highlights
- **10,257 / 10,257 strings (100.0%)** translated across 16 `.txt` files & 5 compiled `VCCD` v1 `.dat` caption binaries (`UI: 6,871` | `Closed Captions: 267` | `Subtitles: 3,119` — Main + DLC1 Peer Review + DLC2 PTI).
- **Custom Valve `VFONT1` Fonts:** SIL OFL 1.1 **Tajawal** (Regular & Bold) merged into **Liberation Sans** with full isolated Presentation Forms-B (`U+FE80..U+FEF1`) mapping — **`0` missing FreeType glyphs**, `2,803` glyphs per font.
- **Polish & Bug Fixes:**
  - FreeType pixel-aware **`<cr>`** pre-wrapping so multi-line Arabic subtitles read **top-to-bottom** (no upside-down Source LTR wrapping).
  - Combining harakat/tashkeel stripped from display output (`vguimatsurface.dll` lacks OpenType GPOS mark positioning).
  - Fixed `%server%` / `%framerate%` placeholder protection and Valve's malformed unescaped-quote line (`PORTAL2_PuzzleEditor_Hint_Puzzlecraft_31`).
  - Removed 27 Latin-only `"range"` restrictions in `basemodui_scheme.res` & `clientscheme.res` (keeping `Marlett*` icon fonts untouched).
  - Added `"dropshadow" "1"` to `CloseCaption_*` fonts for bright Aperture walls.
- **Standalone Rust Installer (`Portal2-Arabic-Installer.exe`):**
  - Embeds the entire `4.31 MB` localized payload inside one portable `.exe` with pure-Rust SHA-256 verification.
  - Auto-detects Steam libraries (`libraryfolders.vdf`), backs up originals cleanly, supports install/update/verify/uninstall, and never touches `portal2\SAVE\`.

## Quick Install
1. Close Portal 2.
2. Run **`Portal2-Arabic-Installer.exe`** and choose `[1] Install / Update Arabic Localization`.
3. Launch Portal 2 normally from Steam (the English slot is replaced with Arabic; enable **Subtitles** in Audio settings).
4. To revert anytime, run the `.exe` and choose `[3] Uninstall & Restore Original English Files`.

### Build Installer from Source
```powershell
cd rust_installer
cargo build --release
# Output: target\release\Portal2-Arabic-Installer.exe
```

## Screenshots
See [`docs/index.html`](docs/index.html) for side-by-side **Before (in-game bug captures)** and **After (compiled `.dat` visual proof)** comparisons.

## Credits & License
- Built using the **Smart Arabic Game Localization Framework V5** by **`V7dt1` / `axxx503`** (`https://bio.site/V7dt1` | `v7dtads@gmail.com`).
  - Non-commercial public release requires keeping credit to **`V7dt1` / `axxx503`**.
  - Commercial use is strictly prohibited without prior agreement with `V7dt1` / `axxx503`.
- Bundled font outlines (**Tajawal** & **Liberation Sans**) are licensed under **SIL Open Font License 1.1** (`OFL.txt`).
- Does not redistribute proprietary Portal 2 game archives, executables, or saves.

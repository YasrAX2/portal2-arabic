# تعريب بورتال 2 الكامل | Portal 2 Arabic Localization

**العربية** | [English](#english)

<p align="center">
  <img src="docs/screenshots/ingame_main_menu.jpg" alt="Portal 2 Arabic Main Menu" width="49%" />
  <img src="docs/screenshots/ingame_subtitles.jpg" alt="Portal 2 Arabic Subtitles In-Game" width="49%" />
</p>

> **وجدت مشكلة أو خطأً؟ / Found a bug?**
> يُرجى الإبلاغ عنه عبر صفحة **[GitHub Issues](https://github.com/YasrAX2/portal2-arabic/issues/new)** مع لقطة شاشة ووصف قصير للمكان أو السطر.
> *If you spot any bug, typo, or glitch, please open an issue on **[GitHub Issues](https://github.com/YasrAX2/portal2-arabic/issues/new)** with a screenshot and short description.*

---

## العربية

تعريب عربي كامل للعبة **Portal 2** (`Steam AppID 620` — `PatchVersion 2.0.0.1` — Windows) مع **مثبّت Rust مستقل (`Portal2-Arabic-Installer.exe`)** بحجم `3.84 MB` فقط، لا يحتاج إلى بايثون أو PowerShell أو صلاحيات مدير.

### أبرز المزايا
- **ترجمة كاملة 100% (`10,257 / 10,257` سلسلة نصية):**
  - القوائم والواجهات والإعدادات (`UI`): `6,871`
  - الأوصاف الصوتية (`Closed Captions`): `267`
  - الترجمة النصية للحوارات (`Subtitles`): `3,119` *(القصة الرئيسية + DLC1 Co-op + DLC2 صانع الألغاز)*
- **خطوط Valve `VFONT1` مدمجة (`OFL 1.1`):** دمج خط **Tajawal** العربي (عادي وعريض) مع **Liberation Sans** بتغطية كاملة لأشكال الحروف المتصلة والمنفصلة (`Presentation Forms-B` — **`0` حروف ناقصة** عبر FreeType، `2,803` محرف لكل خط).
- **إصلاحات هندسية لمحرك Source:**
  - تقسيم الأسطر مسبقاً بالعرض الفعلي بالبكسل عبر FreeType مع وسم `<cr>` حتى تُقرأ الترجمة **من الأعلى إلى الأسفل** بشكل صحيح.
  - إزالة التشكيل المتداخل من نص العرض (لأن `vguimatsurface.dll` لا يدعم تموضع علامات OpenType GPOS) مع إبقاء الهمزات وملفات النص المنطقي سليمة.
  - حماية المتغيرات (`%server%`, `%framerate%`, `%s1`) والوسوم (`<clr:...>`, `<sfx>`)، وإصلاح سطر Valve المكسور `PORTAL2_PuzzleEditor_Hint_Puzzlecraft_31`.
  - إزالة 27 قيد `"range"` لاتيني في `basemodui_scheme.res` و`clientscheme.res` (مع إبقاء خطوط أيقونات `Marlett*` كما هي).
  - إضافة `"dropshadow" "1"` لأنماط `CloseCaption_*` لوضوح أفضل فوق الخلفيات الساطعة.
- **مثبّت Rust آمن وقابل للإزالة (`Portal2-Arabic-Installer.exe`):**
  - يضم جميع الملفات الـ **28** مدمجة داخله مع فحص **SHA-256** نقي بلغة Rust.
  - يكتشف مجلد Steam تلقائياً (`libraryfolders.vdf`)، يأخذ نسخة احتياطية كاملة، ويدعم التثبيت/التحديث/التحقق/الإزالة دون المساس بملفات الحفظ (`portal2\SAVE\`).

### طريقة التثبيت
1. أغلق لعبة **Portal 2** تماماً.
2. حمّل **`Portal2-Arabic-Installer.exe`** من قسم **[Releases](https://github.com/YasrAX2/portal2-arabic/releases/latest)**.
3. شغّل المثبّت واختر **`[1] Install / Update Arabic Localization`**.
4. شغّل اللعبة بشكل طبيعي من Steam (يحل التعريب محل خانة اللغة الإنجليزية تلقائياً)، وفعّل **Subtitles** من إعدادات الصوت.
5. **للإزالة واسترجاع الأصل:** شغّل المثبّت واختر **`[3] Uninstall & Restore Original English Files`**.

### أوامر سطر الأوامر (اختياري)
```powershell
Portal2-Arabic-Installer.exe --install
Portal2-Arabic-Installer.exe --verify
Portal2-Arabic-Installer.exe --uninstall
Portal2-Arabic-Installer.exe --install --game-dir "E:\SteamLibrary\steamapps\common\Portal 2"
```

### اللقطات (قبل وبعد)
راجع [`docs/index.html`](docs/index.html) لمقارنة لقطات **قبل الإصلاح** (من داخل اللعبة) مع **بعد الإصلاح** (معاينة من ملف `subtitles_english.dat` المجمّع فعلياً).

---

<a name="english"></a>

## English

Complete Arabic localization for **Portal 2** (`Steam AppID 620` — `PatchVersion 2.0.0.1` — Windows) packaged with a standalone **`3.84 MB` Rust installer (`Portal2-Arabic-Installer.exe`)** — zero Python, PowerShell, or admin rights required for players.

### Highlights
- **100% Coverage (`10,257 / 10,257` strings):**
  - UI, menus & settings: `6,871`
  - Sound Closed Captions: `267`
  - Dialogue Subtitles: `3,119` *(Main campaign + DLC1 Peer Review + DLC2 Perpetual Testing Initiative)*
- **Custom Valve `VFONT1` Fonts (`SIL OFL 1.1`):** **Tajawal** (Regular & Bold) merged into **Liberation Sans** with full isolated Presentation Forms-B (`U+FE80..U+FEF1`) coverage — **`0` missing FreeType glyphs**, `2,803` glyphs per font.
- **Source Engine Fixes:**
  - FreeType pixel-aware **`<cr>`** pre-wrapping so multi-line Arabic captions read **top-to-bottom** instead of wrapping upside-down inside Source's LTR box.
  - Combining harakat/tashkeel stripped from display text (`vguimatsurface.dll` lacks OpenType GPOS mark positioning) while preserving hamzas and `logical_ar`.
  - Fixed `%server%` / `%framerate%` placeholder protection and Valve's malformed unescaped-quote line (`PORTAL2_PuzzleEditor_Hint_Puzzlecraft_31`).
  - Removed 27 Latin-only `"range"` restrictions in `basemodui_scheme.res` & `clientscheme.res` (leaving `Marlett*` icon fonts untouched).
  - Added `"dropshadow" "1"` to all `CloseCaption_*` font definitions for readability on bright Aperture surfaces.
- **Standalone Rust Installer (`Portal2-Arabic-Installer.exe`):**
  - Embeds all **28** localized files inside one portable `.exe` with pure-Rust SHA-256 verification.
  - Auto-detects Steam libraries (`libraryfolders.vdf`), creates clean backups, supports install/update/verify/uninstall, and never touches `portal2\SAVE\`.

### Quick Install
1. Close **Portal 2**.
2. Download **`Portal2-Arabic-Installer.exe`** from **[Releases](https://github.com/YasrAX2/portal2-arabic/releases/latest)**.
3. Run the installer and pick **`[1] Install / Update Arabic Localization`**.
4. Launch Portal 2 normally from Steam (English slot replaced with Arabic) and enable **Subtitles** in Audio settings.
5. **To uninstall & restore originals:** Run the `.exe` and pick **`[3] Uninstall & Restore Original English Files`**.

### Build Installer from Source
```powershell
cd rust_installer
cargo build --release
# Output: target\release\Portal2-Arabic-Installer.exe
```

---

## الحقوق والرخصة | Credits & License
- **إطار وأدوات التعريب / Framework:** **Smart Arabic Game Localization Framework V5** by **`V7dt1` / `axxx503`** (`https://bio.site/V7dt1` | `v7dtads@gmail.com`).
  - يُسمح بالنشر العام المجاني مع ذكر **`V7dt1` / `axxx503`** في الحقوق.
  - يُمنع الاستخدام التجاري دون اتفاق مسبق مع صاحب المشروع (`V7dt1` / `axxx503`).
  - Free non-commercial sharing requires crediting **`V7dt1` / `axxx503`**. Commercial use is strictly prohibited without prior permission.
- **الخطوط / Fonts:** **Tajawal** & **Liberation Sans** — **SIL Open Font License 1.1** ([`OFL.txt`](OFL.txt)).
- **إخلاء مسؤولية / Disclaimer:** هذا المشروع تعريب هاوٍ مجاني غير رسمي وغير تابع لشركة **Valve Corporation**. جميع حقوق **Portal 2** والعلامات التجارية محفوظة لشركة **Valve Corporation**. لا يحتوي المستودع على ملفات تنفيذية أو أرشيفات لعبة أو ملفات حفظ.
- *Unofficial free non-commercial fan translation — not affiliated with or endorsed by Valve Corporation. Portal 2 is a trademark of Valve Corporation. Does not redistribute proprietary game binaries, archives, audio, maps, or user saves.*

import os, re, shutil, sys

WS = os.environ.get("PORTAL2_AR_WS", ".")
GAME = os.environ.get("PORTAL2_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\Portal 2")
sys.path.insert(0, os.path.join(WS, "scripts"))
from source_arabic_shaper import shape_source_ui, shape_source_caption
from vccd_codec import compile_vccd, parse_source_kv_tokens, unescape_source

def install_fonts_and_schemes():
    upd_res = os.path.join(GAME, "update", "resource")
    os.makedirs(upd_res, exist_ok=True)
    for fn in ["P2Arabic-Regular.ttf", "P2Arabic-Bold.ttf"]:
        shutil.copy2(os.path.join(WS, "fonts", fn), os.path.join(upd_res, fn))
    for fn in ["basemodui_scheme.res", "clientscheme.res", "sourcescheme.res"]:
        shutil.copy2(os.path.join(WS, "generated_schemes", fn), os.path.join(upd_res, fn))
    # Also copy fonts into portal2/resource just in case any scheme resolves relative to portal2/
    p2_res = os.path.join(GAME, "portal2", "resource")
    for fn in ["P2Arabic-Regular.ttf", "P2Arabic-Bold.ttf"]:
        shutil.copy2(os.path.join(WS, "fonts", fn), os.path.join(p2_res, fn))
    print("Installed fonts & schemes into update/resource/ (and font copies in portal2/resource/)")

def replace_kv_in_file(src_path, dst_path, replacements: dict):
    raw = open(src_path, 'rb').read()
    has_bom = raw.startswith(b'\xff\xfe')
    txt = (raw[2:] if has_bom else raw).decode('utf-16-le')
    changed = 0
    for k, new_val in replacements.items():
        # escape backslashes and quotes for Valve KV
        esc_val = new_val.replace('\\', '\\\\').replace('"', '\\"')
        pat = re.compile(rf'(^\s*"{re.escape(k)}"\s+")((?:\\.|[^"\\])*)(")', re.M)
        def _r(m):
            nonlocal changed
            changed += 1
            return m.group(1) + esc_val + m.group(3)
        txt = pat.sub(_r, txt)
    out_bytes = (b'\xff\xfe' if has_bom else b'') + txt.encode('utf-16-le')
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, 'wb') as f:
        f.write(out_bytes)
    print(f"Wrote {dst_path} ({changed} tokens replaced)")

def build_proof():
    install_fonts_and_schemes()

    # Main menu proof: test SHAPED vs LOGICAL side by side so we prove beyond any doubt!
    menu_logical = {
        "PORTAL2_MainMenu_Solo": "لعب طور القصة",
        "PORTAL2_MainMenu_Coop": "لعب تعاوني",
        "PORTAL2_MainMenu_Community": "غرف اختبار المجتمع",
        "PORTAL2_MainMenu_Options": "الخيارات والإعدادات",
        "PORTAL2_MainMenu_Quit": "خروج",
        "PORTAL2_MainMenu_Extras": "إضافات",
        "L4D360UI_MainMenu_Extras": "إضافات (منطقي)",
        "L4D360UI_MainMenu_PlayCoop": "لعب تعاوني",
        "L4D360UI_Options": "الخيارات",
        "L4D360UI_Resume": "متابعة اللعب",
        "L4D360UI_AudioVideo": "الصوت والفيديو",
        "L4D360UI_Audio": "الصوت",
        "L4D360UI_Video": "الفيديو",
        "L4D360UI_KeyboardMouse": "لوحة المفاتيح والفأرة",
        "L4D360UI_Controller": "يد التحكم",
        "L4D360UI_Cancel": "إلغاء",
        "L4D360UI_OK": "موافق",
        "L4D360UI_Yes": "نعم",
        "L4D360UI_No": "لا",
        "L4D360UI_Back": "رجوع",
        "L4D360UI_Done": "تم",
        "L4D360UI_Apply": "تطبيق",
        "L4D360UI_Default": "افتراضي",
    }
    shaped_map = {k: (v if k == "L4D360UI_MainMenu_Extras" else shape_source_ui(v)) for k, v in menu_logical.items()}

    # Apply to portal2_dlc2/resource/basemodui_english.txt (highest priority) and portal2/resource/basemodui_english.txt
    for rel in [r"portal2_dlc2\resource\basemodui_english.txt", r"portal2\resource\basemodui_english.txt"]:
        replace_kv_in_file(
            os.path.join(WS, "backups", "originals", rel),
            os.path.join(GAME, rel),
            shaped_map
        )

    # Also test TU strings (used for "Robot Enrichment", "CO-OP MODE", etc.)
    tu_map = {k: shape_source_ui(v) for k, v in {
        "PORTAL2_MainMenu_Econ": "متجر وتخصيص الروبوتات",
        "PORTAL2_CoopMode_Header": "الطور التعاوني",
        "PORTAL2_StandardCoopMode": "تعاوني قياسي",
        "PORTAL2_ChallengeCoopMode": "تعاوني التحديات",
    }.items()}
    replace_kv_in_file(
        os.path.join(WS, "backups", "originals", r"update\resource\basemodui_tu_english.txt"),
        os.path.join(GAME, r"update\resource\basemodui_tu_english.txt"),
        tu_map
    )

    # Quick subtitle proof for opening scene
    sub_rel = r"portal2\resource\subtitles_english.txt"
    toks = parse_source_kv_tokens(os.path.join(WS, "backups", "originals", sub_rel))
    test_subs = {
        "announcer.openingsafeguards01": "<clr:250,231,181>المُذيع: أهلاً بك مجدداً في مركز التطوير بمساعدة الحاسوب في أبرشر ساينس.",
        "sphere03.openingcloseenough01": "<clr:29,172,214>ويتلي: أوه، حسناً، رائع. أنتي هنا! مرحباً!",
        "sphere03.openingoutside01": "<clr:29,172,214>ويتلي: حسناً، استمعي جيداً: نحن في ورطة كبيرة. 100% ورطة!",
    }
    compiled_entries = []
    for k, v, cond in toks:
        if k in test_subs:
            compiled_entries.append((k, shape_source_caption(test_subs[k])))
        else:
            compiled_entries.append((k, unescape_source(v)))
    compile_vccd(compiled_entries, os.path.join(GAME, r"portal2\resource\subtitles_english.dat"))
    print("Compiled proof subtitles_english.dat")

if __name__ == '__main__':
    build_proof()

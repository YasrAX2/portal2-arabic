import os, re, shutil

WS = os.environ.get("PORTAL2_AR_WS", ".")
OUT_DIR = os.path.join(WS, "generated_schemes")
GAME = os.environ.get("PORTAL2_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\Portal 2")
os.makedirs(OUT_DIR, exist_ok=True)

FONT_MAP = {
    'UniversLTStd-BoldCn': 'P2 Arabic Bold',
    'UniversLTStd-Cn': 'P2 Arabic',
    'UniversLTStd-LightCn': 'P2 Arabic',
    'Trade Gothic Bold': 'P2 Arabic Bold',
    'Impact': 'P2 Arabic Bold',
    'Trebuchet MS': 'P2 Arabic',
    'Verdana': 'P2 Arabic',
    'Arial': 'P2 Arabic',
    'Helvetica': 'P2 Arabic',
    'Tahoma': 'P2 Arabic',
    'Lucida Grande': 'P2 Arabic',
}

CUSTOM_FONT_LINES = '''\t\t"14"\t\t"resource/P2Arabic-Regular.vfont"
\t\t"15"\t\t"resource/P2Arabic-Bold.vfont"
'''

CLOSECAPTION_BLOCKS = {
    '"CloseCaption_Normal"',
    '"CloseCaption_Italic"',
    '"CloseCaption_Bold"',
    '"CloseCaption_BoldItalic"',
}

def strip_arabic_blocking_ranges(txt: str):
    """
    Comments out `"range"` lines inside any font sub-block whose `"name"` is
    `"P2 Arabic"` or `"P2 Arabic Bold"`, leaving icon fonts (e.g. Marlett) untouched.
    """
    lines = txt.splitlines(keepends=True)
    out = []
    # Track brace depth and whether the current sub-block belongs to P2 Arabic*
    block_stack = []  # list of dicts: {"has_p2_name": bool, "range_indices": list[int]}
    removed_ranges = 0
    for line in lines:
        stripped = line.strip()
        is_comment = stripped.startswith('//')
        code = stripped if not is_comment else ''
        # Strip inline comments for brace / token checks
        code_no_cmt = code.split('//', 1)[0]

        if not is_comment:
            m_name = re.match(r'"name"\s+"([^"]+)"', code_no_cmt, re.I)
            if m_name and m_name.group(1) in ('P2 Arabic', 'P2 Arabic Bold') and block_stack:
                block_stack[-1]["has_p2_name"] = True

            # Record any active "range" line inside the current sub-block
            if re.match(r'"range"\s+"', code_no_cmt, re.I) and block_stack:
                block_stack[-1]["range_indices"].append(len(out))

        out.append(line)

        if not is_comment:
            for ch in code_no_cmt:
                if ch == '{':
                    block_stack.append({"has_p2_name": False, "range_indices": []})
                elif ch == '}':
                    if block_stack:
                        blk = block_stack.pop()
                        if blk["has_p2_name"] and blk["range_indices"]:
                            for ri in blk["range_indices"]:
                                orig = out[ri]
                                lead = orig[:len(orig) - len(orig.lstrip())]
                                rest = orig.lstrip()
                                if not rest.startswith('//'):
                                    out[ri] = f'{lead}//{rest}'
                                    removed_ranges += 1
    return ''.join(out), removed_ranges

def add_dropshadow_to_closecaption(txt: str):
    """Add "dropshadow" "1" under sub-block "1" of CloseCaption_Normal/Italic/Bold/BoldItalic."""
    lines = txt.splitlines(keepends=True)
    out = []
    in_cc = False
    cc_depth = 0
    in_sub1 = False
    sub1_has_dropshadow = False
    added = 0

    for line in lines:
        stripped = line.strip()
        code_no_cmt = stripped.split('//', 1)[0].strip()

        if not in_cc:
            if any(code_no_cmt.startswith(b) for b in CLOSECAPTION_BLOCKS):
                in_cc = True
                cc_depth = 0
                in_sub1 = False
                sub1_has_dropshadow = False
            out.append(line)
            continue

        if in_sub1 and re.match(r'"dropshadow"\s+"', code_no_cmt, re.I):
            sub1_has_dropshadow = True

        # Check if closing sub-block "1"
        if in_sub1 and code_no_cmt == '}':
            if not sub1_has_dropshadow:
                out.append('\t\t\t\t"dropshadow"\t"1"\r\n')
                added += 1
            in_sub1 = False

        out.append(line)

        if code_no_cmt == '"1"' and cc_depth == 1:
            in_sub1 = True
            sub1_has_dropshadow = False
        cc_depth += code_no_cmt.count('{') - code_no_cmt.count('}')
        if cc_depth <= 0 and ('{' in code_no_cmt or '}' in code_no_cmt):
            in_cc = False
            in_sub1 = False

    return ''.join(out), added

def patch_scheme(in_name: str, out_name: str):
    p = os.path.join(WS, "extracted", in_name)
    txt = open(p, "r", encoding="utf-8", errors="replace").read()

    def repl_name(m):
        prefix, fname, suffix = m.group(1), m.group(2), m.group(3)
        if fname in FONT_MAP:
            return f'{prefix}{FONT_MAP[fname]}{suffix}'
        return m.group(0)

    txt = re.sub(r'("name"\s+")([^"]+)(")', repl_name, txt, flags=re.I)

    # Remove Latin-only "range" restrictions on P2 Arabic / P2 Arabic Bold blocks
    txt, removed_ranges = strip_arabic_blocking_ranges(txt)

    # Add dropshadow to CloseCaption_* in basemodui_scheme.res
    dropshadows_added = 0
    if out_name == "basemodui_scheme.res":
        txt, dropshadows_added = add_dropshadow_to_closecaption(txt)

    # Match CustomFontFiles with optional condition like [!$GAMECONSOLE]
    cf_pat = re.compile(r'(CustomFontFiles(?:\s+\[[^\]]+\])?\s*\{[^}]*)(\})', re.S)
    if cf_pat.search(txt):
        txt = cf_pat.sub(lambda m: m.group(1) + "\n" + CUSTOM_FONT_LINES + m.group(2), txt, count=1)
    else:
        idx = txt.rfind('}')
        if idx != -1:
            txt = txt[:idx] + '\n\tCustomFontFiles [!$GAMECONSOLE]\n\t{\n' + CUSTOM_FONT_LINES + '\t}\n' + txt[idx:]

    out_path = os.path.join(OUT_DIR, out_name)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        f.write(txt)
    print(f"Patched {out_name} | vfont={'P2Arabic-Regular.vfont' in txt} | commented_ranges={removed_ranges} | cc_dropshadows_added={dropshadows_added}")

if __name__ == '__main__':
    patch_scheme("update_basemodui_scheme.res", "basemodui_scheme.res")
    patch_scheme("update_clientscheme.res", "clientscheme.res")
    patch_scheme("portal2_sourcescheme.res", "sourcescheme.res")

    # Verify 0 active "range" lines remain on P2 Arabic* blocks
    for fn in ["basemodui_scheme.res", "clientscheme.res", "sourcescheme.res"]:
        txt = open(os.path.join(OUT_DIR, fn), encoding="utf-8").read()
        stack = []
        active_p2_ranges = 0
        for line in txt.splitlines():
            s = line.strip()
            if s.startswith('//'):
                continue
            code = s.split('//', 1)[0]
            mn = re.match(r'"name"\s+"([^"]+)"', code, re.I)
            if mn and mn.group(1) in ('P2 Arabic', 'P2 Arabic Bold') and stack:
                stack[-1]["p2"] = True
            if re.match(r'"range"\s+"', code, re.I) and stack:
                stack[-1]["has_range"] = True
            for ch in code:
                if ch == '{':
                    stack.append({"p2": False, "has_range": False})
                elif ch == '}' and stack:
                    b = stack.pop()
                    if b["p2"] and b["has_range"]:
                        active_p2_ranges += 1
        print(f"  VERIFY {fn}: active_p2_ranges={active_p2_ranges}")
        assert active_p2_ranges == 0, f"Found {active_p2_ranges} active P2 Arabic range restrictions in {fn}!"

    # Deploy .vfont + schemes cleanly into update/resource/ (and font copies in portal2/resource/)
    for d in [os.path.join(GAME, "update", "resource"), os.path.join(GAME, "portal2", "resource")]:
        os.makedirs(d, exist_ok=True)
        for fn in ["P2Arabic-Regular.vfont", "P2Arabic-Bold.vfont"]:
            shutil.copy2(os.path.join(WS, "fonts", fn), os.path.join(d, fn))
    for fn in ["basemodui_scheme.res", "clientscheme.res", "sourcescheme.res"]:
        shutil.copy2(os.path.join(OUT_DIR, fn), os.path.join(GAME, "update", "resource", fn))
    print("Deployed patched schemes and VFONT1 fonts!")

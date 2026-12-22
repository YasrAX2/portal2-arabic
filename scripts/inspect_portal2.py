import os
import re
import json
from collections import OrderedDict

GAME_ROOT = os.environ.get("PORTAL2_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\Portal 2")
WS = os.environ.get("PORTAL2_AR_WS", ".")

def analyze_schemes():
    for fn in ['update_clientscheme.res', 'update_basemodui_scheme.res', 'portal2_sourcescheme.res']:
        p = os.path.join(WS, 'extracted', fn)
        with open(p, 'r', encoding='utf-8', errors='replace') as f:
            txt = f.read()
        names = sorted(set(re.findall(r'"name"\s+"([^"]+)"', txt, re.I)))
        print(f"=== {fn} ({len(txt)} chars) ===")
        print("  Unique font names:", names)
        m = re.search(r'CustomFontFiles\s*\{([^}]+)\}', txt, re.I)
        if m:
            print("  CustomFontFiles:\n   ", m.group(1).strip().replace("\n", "\n    "))
        else:
            print("  CustomFontFiles: NONE")
        for key in ['CloseCaption', 'Default', 'GameUI', 'MainMenu', 'Subtitle', 'Heading', 'MenuItem', 'Label', 'Dialog']:
            hits = re.findall(rf'"([^"]*{key}[^"]*)"\s*\{{', txt, re.I)
            if hits:
                print(f"  [{key}] ({len(hits)}): {hits[:10]}")

def read_text_auto(path):
    raw = open(path, 'rb').read()
    if raw.startswith(b'\xff\xfe'):
        return raw.decode('utf-16-le'), 'utf-16-le-bom'
    elif raw.startswith(b'\xfe\xff'):
        return raw.decode('utf-16-be'), 'utf-16-be-bom'
    elif raw.startswith(b'\xef\xbb\xbf'):
        return raw.decode('utf-8-sig'), 'utf-8-bom'
    else:
        return raw.decode('utf-8', errors='replace'), 'utf-8'

KV_PAIR_RE = re.compile(r'^\s*"((?:\\.|[^"\\])*)"\s+"((?:\\.|[^"\\])*)"(?:\s*(\[\$[^\]]+\]))?', re.M)

def parse_lang_tokens(path):
    txt, enc = read_text_auto(path)
    # Find "Tokens" { ... }
    m = re.search(r'"Tokens"\s*\{', txt, re.I)
    if not m:
        return {}, enc, 0
    body = txt[m.end():]
    tokens = OrderedDict()
    for km in KV_PAIR_RE.finditer(body):
        k, v, cond = km.group(1), km.group(2), km.group(3) or ""
        if k.startswith("[english]"):
            continue
        key_id = f"{k}||{cond}" if cond else k
        tokens[key_id] = (k, v, cond)
    return tokens, enc, len(tokens)

def analyze_texts():
    print("\n=== LOCALIZATION TEXT FILES ===")
    bak_root = os.path.join(WS, 'backups', 'originals')
    total = 0
    summary = []
    for root, _, files in os.walk(bak_root):
        for fn in sorted(files):
            if not fn.endswith('.txt'):
                continue
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, bak_root)
            toks, enc, cnt = parse_lang_tokens(p)
            total += cnt
            summary.append((rel, enc, cnt, os.path.getsize(p)))
            print(f"  {rel:58s} | {enc:14s} | {cnt:6d} tokens | {os.path.getsize(p):8d} B")
    print(f"TOTAL RAW TOKENS ACROSS ALL FILES: {total}")

if __name__ == '__main__':
    analyze_schemes()
    analyze_texts()

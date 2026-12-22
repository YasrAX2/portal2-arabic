import os
import re
import sys
import arabic_reshaper
import freetype
from bidi.algorithm import get_display

REPO_TOOLKIT = r"C:\Users\YasrAX2\.gemini\antigravity\scratch\Arabic-localization-game\toolkit"
sys.path.insert(0, REPO_TOOLKIT)
from safe_arabic_shaper import ARABIC_RE

WS = r"C:\Users\YasrAX2\.gemini\antigravity\scratch\portal2_arabic"
DEFAULT_FONT_PATH = os.path.join(WS, "fonts", "P2Arabic-Regular.ttf")

# Dedicated reshaper that strips combining harakat/tashkeel because Source vguimatsurface.dll
# renders char-by-char via GDI ExtTextOutW with NO OpenType GPOS mark positioning.
RESHAPER_NO_HARAKAT = arabic_reshaper.ArabicReshaper(configuration={
    "delete_harakat": True,
    "support_ligatures": True,
})

HARAKAT_RE = re.compile(r'[\u064B-\u065F\u0670]')
TAG_STRIP_RE = re.compile(r'<[^>]+>')

# Leading Source caption control tags that MUST remain verbatim at the very start of the string
LEADING_TAG_RE = re.compile(
    r'^(?:<(?:clr:\d+,\d+,\d+|norepeat:[^>]+|len:[^>]+|delay:[^>]+|sfx|B|I)>)+',
    re.I
)

# Tokens to protect inside each line.
# %[A-Za-z0-9_]+% MUST come before %[disfuxX] so %server% / %framerate% are never mangled!
SOURCE_TOKEN_RE = re.compile(
    r'('
    r'%[A-Za-z0-9_]+%'
    r'|\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
    r'|<[^>]+>'
    r'|%s\d+%?'
    r'|%[0-9]*\.?[0-9]*[disfuxX]%?(?![A-Za-z0-9_])'
    r'|%%'
    r'|\\[ntr"\\]'
    r'|&[A-Za-z]+'
    r')'
)

_CACHED_FACE = None
_CACHED_FACE_SIZE = None

def _get_face(px_size: int = 20):
    global _CACHED_FACE, _CACHED_FACE_SIZE
    if _CACHED_FACE is None or _CACHED_FACE_SIZE != px_size:
        face = freetype.Face(DEFAULT_FONT_PATH)
        face.set_pixel_sizes(0, px_size)
        _CACHED_FACE = face
        _CACHED_FACE_SIZE = px_size
    return _CACHED_FACE

def strip_harakat(text: str) -> str:
    if not text:
        return text
    return HARAKAT_RE.sub('', text)

def _shape_single_line(line: str) -> str:
    if not line:
        return line
    clean = strip_harakat(line)
    if not ARABIC_RE.search(clean):
        return clean

    tokens = []
    sentinels = []

    def repl(m):
        idx = len(tokens)
        tok = m.group(0)
        tokens.append(tok)
        if idx < 27:
            s = chr(0x05D0 + idx)
        else:
            # Rare >26 tokens fallback
            s = f'\u200F\uE000{idx}\uE001\u200F'
        sentinels.append(s)
        return s

    protected = SOURCE_TOKEN_RE.sub(repl, clean)
    reshaped = RESHAPER_NO_HARAKAT.reshape(protected)
    vis = get_display(reshaped, base_dir='R')
    for s, tok in zip(sentinels, tokens):
        vis = vis.replace(s, tok)
    return vis

def measure_display_px(display_line: str, px_size: int = 20) -> float:
    """Measure pixel width of a shaped line using P2Arabic-Regular.ttf via FreeType, ignoring <tags>."""
    visible = TAG_STRIP_RE.sub('', display_line)
    face = _get_face(px_size)
    w = 0.0
    for ch in visible:
        if ch == '\n' or ch == '\r':
            continue
        face.load_char(ch, freetype.FT_LOAD_DEFAULT)
        w += face.glyph.advance.x / 64.0
    return w

def wrap_logical_by_px(logical_line: str, max_px: float, px_size: int = 20) -> list:
    """
    Wrap a logical Arabic line into word-boundary chunks whose SHAPED pixel width fits within max_px.
    Protects Source tokens/tags so a token containing spaces is never split across lines.
    Returns a list of logical lines (top-to-bottom order).
    """
    cleaned = strip_harakat(logical_line).strip()
    if not cleaned:
        return ['']
    if max_px <= 0:
        return [cleaned]

    # Quick check: does the whole line already fit?
    if measure_display_px(_shape_single_line(cleaned), px_size) <= max_px:
        return [cleaned]

    # Protect tokens so whitespace inside <...> or {...} is never split
    tokens = []
    def _tok_protect(m):
        idx = len(tokens)
        tokens.append(m.group(0))
        return f'\uE010{idx}\uE011'

    temp = SOURCE_TOKEN_RE.sub(_tok_protect, cleaned)
    raw_words = temp.split()
    words = []
    for w in raw_words:
        for idx, tok in enumerate(tokens):
            w = w.replace(f'\uE010{idx}\uE011', tok)
        words.append(w)

    if len(words) <= 1:
        return [cleaned]

    lines = []
    cur = words[0]
    for w in words[1:]:
        candidate = f'{cur} {w}'
        if measure_display_px(_shape_single_line(candidate), px_size) <= max_px:
            cur = candidate
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def shape_source_caption(logical_text: str, max_px: float = 540.0, px_size: int = 20) -> str:
    """
    Shapes a Source Engine closed caption / subtitle string.
    - Strips combining harakat (no GPOS mark positioning in vguimatsurface.dll).
    - Keeps leading <clr:...><sfx><norepeat:...><len:...><delay:...><B><I> tags verbatim at index 0.
    - Pre-wraps long segments to max_px using FreeType pixel measurements of the SHAPED text.
    - Joins wrapped lines with <cr> (verified CHudCloseCaption line-break tag in client.dll)
      and shapes each line independently so multi-line captions read top-to-bottom.
    """
    if not logical_text:
        return logical_text
    m = LEADING_TAG_RE.match(logical_text)
    prefix = m.group(0) if m else ''
    body = strip_harakat(logical_text[len(prefix):])

    if not ARABIC_RE.search(body):
        return prefix + body

    parts = re.split(r'(<cr>|\r?\n|\\n)', body, flags=re.I)
    out = []
    for part in parts:
        if not part:
            continue
        if re.fullmatch(r'<cr>|\r?\n|\\n', part, flags=re.I):
            out.append('<cr>')
        else:
            if max_px > 0:
                wlines = wrap_logical_by_px(part, max_px=max_px, px_size=px_size)
                shaped = [_shape_single_line(wl) for wl in wlines]
                out.append('<cr>'.join(shaped))
            else:
                out.append(_shape_single_line(part))
    return prefix + ''.join(out)

def shape_source_ui(logical_text: str, max_px: float = 0.0, px_size: int = 20) -> str:
    """
    Shapes a Source Engine UI string (basemodui, portal2, gameui, valve, etc.).
    - Strips combining harakat.
    - Protects %var%, %sN, %d, {vars}, <tags>, \\n, \\t, &shortcuts.
    - When max_px > 0, pre-wraps by FreeType pixel width and joins with literal \\n.
    """
    if not logical_text:
        return logical_text
    cleaned = strip_harakat(logical_text)
    if not ARABIC_RE.search(cleaned):
        return cleaned

    parts = re.split(r'(\r?\n|\\n)', cleaned)
    out = []
    for part in parts:
        if not part:
            continue
        if re.fullmatch(r'\r?\n|\\n', part):
            out.append(part)
        else:
            if max_px > 0:
                wlines = wrap_logical_by_px(part, max_px=max_px, px_size=px_size)
                shaped = [_shape_single_line(wl) for wl in wlines]
                out.append('\\n'.join(shaped))
            else:
                out.append(_shape_single_line(part))
    return ''.join(out)

if __name__ == '__main__':
    print("=== SELF-TEST 1: Image 1 GLaDOS line ===")
    t1 = "<clr:220,220,220>جلادوس: همم. لا بد أن هذه المنصة لم تُعاير لشخصٍ بـ... سخاءٍ... حجمكِ. سأضيف بضعة أصفار إلى الحد الأقصى للوزن."
    s1 = shape_source_caption(t1)
    assert not HARAKAT_RE.search(s1), "Harakat leaked in t1!"
    assert s1.startswith("<clr:220,220,220>"), "Leading clr tag lost!"
    l1_lines = s1[len("<clr:220,220,220>"):].split("<cr>")
    print(f"  lines={len(l1_lines)} | widths={[round(measure_display_px(x),1) for x in l1_lines]}")
    for i, ln in enumerate(l1_lines, 1):
        print(f"  L{i}: {ln}")
    assert len(l1_lines) >= 2
    assert all(measure_display_px(x) <= 540.0 for x in l1_lines), "Line exceeded 540px!"
    # Check GLaDOS label is on Line 1 (TOP)
    assert _shape_single_line("جلادوس:") in l1_lines[0], "GLaDOS label not on Line 1!"
    assert _shape_single_line("للوزن.") in l1_lines[-1], "End word not on last line!"

    print("\n=== SELF-TEST 2: Image 4 Wheatley line ===")
    t2 = "<clr:29,172,214>ويتلي: لن تصدّقي أبدًا ما حدث! كنتُ هناك، مستلقيًا فحسب، وظننتُ أنني هلكتُ، لكن --"
    s2 = shape_source_caption(t2)
    assert not HARAKAT_RE.search(s2), "Harakat leaked in t2!"
    l2_lines = s2[len("<clr:29,172,214>"):].split("<cr>")
    print(f"  lines={len(l2_lines)} | widths={[round(measure_display_px(x),1) for x in l2_lines]}")
    for i, ln in enumerate(l2_lines, 1):
        print(f"  L{i}: {ln}")
    assert len(l2_lines) >= 2
    assert _shape_single_line("ويتلي:") in l2_lines[0], "Wheatley label not on Line 1!"

    print("\n=== SELF-TEST 3: %var% token preservation ===")
    u1 = "اللاعبون الحاليون - %server%"
    su1 = shape_source_ui(u1)
    assert "%server%" in su1, f"%server% mangled: {su1}"
    u2 = "بلغ متوسط معدل الإطارات لديك أثناء اختبار الإجهاد %framerate% إطار/ث."
    su2 = shape_source_ui(u2, max_px=420.0)
    assert "%framerate%" in su2, f"%framerate% mangled: {su2}"
    print(f"  UI1: {su1}")
    print(f"  UI2: {su2}")

    print("\n=== SELF-TEST 4: Leading SFX tag ===")
    t3 = "<sfx><norepeat:4>[انفجار]"
    s3 = shape_source_caption(t3)
    assert s3.startswith("<sfx><norepeat:4>")
    print(f"  SFX: {s3}")

    print("\nALL SELF-TESTS PASSED!")

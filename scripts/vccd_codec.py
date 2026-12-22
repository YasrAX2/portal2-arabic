import os, struct, zlib, re

def decode_vccd_crc(token_name: str) -> int:
    return zlib.crc32(token_name.lower().encode('ascii')) & 0xFFFFFFFF

def parse_source_kv_tokens(path: str):
    raw = open(path, 'rb').read()
    if raw.startswith(b'\xff\xfe'):
        txt = raw[2:].decode('utf-16-le')
    elif raw.startswith(b'\xfe\xff'):
        txt = raw[2:].decode('utf-16-be')
    elif raw.startswith(b'\xef\xbb\xbf'):
        txt = raw[3:].decode('utf-8')
    else:
        txt = raw.decode('utf-8', errors='replace')
    m = re.search(r'"Tokens"\s*\{', txt, re.I)
    if not m:
        return []
    body = txt[m.end():]
    pat = re.compile(r'^\s*"((?:\\.|[^"\\])*)"\s+"((?:\\.|[^"\\])*)"(?:\s*(\[\$[^\]]+\]))?', re.M)
    out = []
    for km in pat.finditer(body):
        k, v, cond = km.group(1), km.group(2), km.group(3) or ""
        if k.startswith('[english]'):
            continue
        out.append((k, v, cond))
    return out

def unescape_source(s: str) -> str:
    # Valve keyvalues escapes: \\ -> \, \" -> ", \n -> newline, \t -> tab
    out = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == '\\' and i + 1 < n:
            nxt = s[i + 1]
            if nxt == 'n': out.append('\n'); i += 2; continue
            if nxt == 't': out.append('\t'); i += 2; continue
            if nxt == 'r': out.append('\r'); i += 2; continue
            if nxt == '"': out.append('"'); i += 2; continue
            if nxt == '\\': out.append('\\'); i += 2; continue
        out.append(ch)
        i += 1
    return ''.join(out)

def compile_vccd(entries: list, out_path: str, block_size: int = 8192):
    """
    entries: list of (token_key, caption_value_unescaped)
    Compiles Valve Source Engine VCCD v1 binary closed-caption file.
    Note: VCCD sorts directory by CRC32 ascending for binary search!
    """
    # Deduplicate by lowercase token CRC (last wins, matching Valve)
    by_crc = {}
    for k, v in entries:
        crc = decode_vccd_crc(k)
        by_crc[crc] = (k, v)
    sorted_items = sorted(by_crc.items(), key=lambda x: x[0])

    blocks = []
    cur_block = bytearray()
    directory = []

    for crc, (k, v) in sorted_items:
        encoded = (v + '\x00').encode('utf-16-le')
        if len(encoded) > block_size:
            raise ValueError(f"Caption too large ({len(encoded)} bytes > {block_size}): {k}")
        if len(cur_block) + len(encoded) > block_size:
            # pad block to block_size
            cur_block.extend(b'\x00' * (block_size - len(cur_block)))
            blocks.append(bytes(cur_block))
            cur_block = bytearray()
        boff = len(cur_block)
        blk_idx = len(blocks)
        cur_block.extend(encoded)
        directory.append((crc, blk_idx, boff, len(encoded)))

    if cur_block or not blocks:
        cur_block.extend(b'\x00' * (block_size - len(cur_block)))
        blocks.append(bytes(cur_block))

    header_size = 24
    dir_bytes_len = len(directory) * 12
    raw_data_off = header_size + dir_bytes_len
    # Align dataOffset to 512 bytes
    data_offset = ((raw_data_off + 511) // 512) * 512

    out = bytearray()
    out.extend(struct.pack('<4sIIIII', b'VCCD', 1, len(blocks), block_size, len(directory), data_offset))
    for crc, blk_idx, boff, ln in directory:
        out.extend(struct.pack('<IIHH', crc, blk_idx, boff, ln))
    out.extend(b'\x00' * (data_offset - len(out)))
    for b in blocks:
        out.extend(b)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'wb') as f:
        f.write(out)
    return len(directory), len(blocks), len(out)

if __name__ == '__main__':
    # Self-test CRC match against all 4 original .dat files
    GAME = os.environ.get("PORTAL2_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\Portal 2")
    tests = [
        (r"portal2\resource\closecaption_english.txt", r"portal2\resource\closecaption_english.dat"),
        (r"portal2\resource\subtitles_english.txt", r"portal2\resource\subtitles_english.dat"),
        (r"portal2_dlc1\resource\subtitles_english.txt", r"portal2_dlc1\resource\subtitles_english.dat"),
        (r"portal2_dlc2\resource\subtitles_english.txt", r"portal2_dlc2\resource\subtitles_english.dat"),
    ]
    for txt_rel, dat_rel in tests:
        toks = parse_source_kv_tokens(os.path.join(GAME, txt_rel))
        crc_set = {decode_vccd_crc(k) for k, v, c in toks}
        d = open(os.path.join(GAME, dat_rel), 'rb').read()
        magic, ver, nb, bs, ds, doff = struct.unpack('<4sIIIII', d[:24])
        matched = sum(1 for i in range(ds) if struct.unpack('<I', d[24+i*12:28+i*12])[0] in crc_set)
        print(f"{dat_rel}: magic={magic} ver={ver} entries={ds} txt_tokens={len(toks)} crc_matched={matched}/{ds}")

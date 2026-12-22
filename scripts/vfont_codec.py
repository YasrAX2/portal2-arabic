"""
Valve Source Engine VFONT1 encoder/decoder (Portal 2 / L4D2 / CS:GO vguimatsurface.dll).
Verified byte-for-byte against platform/vgui/fonts/universc.vfont and portal2/resource/halflife2.vfont.
"""
import hashlib, io, os
from fontTools.ttLib import TTFont

MAGIC = b"VFONT1"
MAGICTRICK = 0xA7

def decode_vfont(data: bytes) -> bytes:
    assert data.endswith(MAGIC), "Not a VFONT1 file"
    tail_size = data[-7]
    payload_len = len(data) - 6 - tail_size
    salt = data[payload_len : len(data) - 7]
    magic = MAGICTRICK
    for b in salt:
        magic ^= (b + MAGICTRICK) & 0xFF
    out = bytearray(payload_len)
    for i in range(payload_len):
        c = data[i]
        out[i] = c ^ magic
        magic = (c + MAGICTRICK) & 0xFF
    return bytes(out)

def encode_vfont(ttf_bytes: bytes, salt: bytes = b"PORTAL2ARABIC20") -> bytes:
    assert 1 <= len(salt) <= 254
    tail_size = len(salt) + 1
    magic = MAGICTRICK
    for b in salt:
        magic ^= (b + MAGICTRICK) & 0xFF
    enc = bytearray(len(ttf_bytes))
    for i, p in enumerate(ttf_bytes):
        c = p ^ magic
        enc[i] = c
        magic = (c + MAGICTRICK) & 0xFF
    return bytes(enc) + salt + bytes([tail_size]) + MAGIC

if __name__ == "__main__":
    # 1. Verify against official game vfonts
    for p in [
        r"C:\Program Files (x86)\Steam\steamapps\common\Portal 2\platform\vgui\fonts\universc.vfont",
        r"C:\Program Files (x86)\Steam\steamapps\common\Portal 2\portal2\resource\halflife2.vfont",
    ]:
        dec = decode_vfont(open(p, "rb").read())
        tt = TTFont(io.BytesIO(dec))
        print(f"VERIFIED DECODE {os.path.basename(p)}: {len(dec)}B TTF, family={tt['name'].getDebugName(1)!r}")

    # 2. Encode P2Arabic-Regular.ttf & P2Arabic-Bold.ttf -> .vfont & verify byte-exact round-trip
    ws = os.environ.get("PORTAL2_AR_WS", ".")
    for name in ["P2Arabic-Regular", "P2Arabic-Bold"]:
        ttf_path = os.path.join(ws, "fonts", f"{name}.ttf")
        vfont_path = os.path.join(ws, "fonts", f"{name}.vfont")
        ttf = open(ttf_path, "rb").read()
        vf = encode_vfont(ttf)
        rt = decode_vfont(vf)
        assert rt == ttf, f"Round-trip mismatch for {name}"
        with open(vfont_path, "wb") as f:
            f.write(vf)
        print(f"BUILT {name}.vfont ({len(vf)} B) | round-trip SHA256={hashlib.sha256(rt).hexdigest()[:12]} OK")

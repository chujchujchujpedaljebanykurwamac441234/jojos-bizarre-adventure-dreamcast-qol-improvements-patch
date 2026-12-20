"""
JoJo HFTF v25 = v24 + pause item 'CHARACTER SELECT' readable again.

v15 put the text CS_TXT at the end of its DASH cave (0x8C147400..0x8C147413), v16 placed its COL code at 0x8C147400 and
overwrote it (found by audit_overlap.py: the only real overlap between versions) -> the pause menu item showed garbage
since v16. The text goes to the free cave tail 0x8C1474A0 (v17 ends at 0x8C147494, cave to 0x8C147500) and both
pause item tables (normal 0x8C3D36EC, training 0x8C3D3710) point there.
"""
import jpatch as J
import make_v24 as V24

VERSION = 25
D = '97_DASH.BIN'
TXT = 0x8C1474A0

def build(files):
    files, L = V24.build(files)
    s = b'CHARACTER SELECT\0\0\0\0'
    o = TXT - J.BASES[D]
    assert files[D][o:o + len(s)] == J.orig_files()[D][o:o + len(s)], 'cave tail not free'
    files[D][o:o + len(s)] = s
    for a in (0x8C3D36EC, 0x8C3D3710):
        J.put32(files, D, a, 0x8C147400, TXT)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

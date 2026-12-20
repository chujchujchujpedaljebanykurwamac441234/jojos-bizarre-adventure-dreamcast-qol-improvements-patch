"""
JoJo's Bizarre Adventure (DC, T1206N) - common patch framework (HFTF hack).

Files on the disc are patched in place (same LBA, same size) except 1ST_READ.BIN, which is the LAST file of track03 and may
grow into the 150 empty sectors after it (ISO directory record size updated). New code ("payload") is appended to
1ST_READ.BIN (loaded by the BIOS at 0x8C010000 + old size, inside the BSS that crt0 clears later); BOOTCP (= new entry,
pool 0x8C01002C) copies it to PDST through the uncached P2 alias before anything else runs and jumps to the original start 0x8C017BA0.

    J.SRC.append(asm)                       # each version adds its source; labels of older versions are visible
    files, L = J.build_payload(files)       # assemble + append + hook boot
    put32(files, name, addr, old, new) / put16(...)   checked patches

Disc: main(VERSION, build) writes folder "JoJo HFTF (remap vN)".
"""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
from cdsector import fix_mode1

SRC_DIR = os.path.join(HERE, '..', 'jojo')
TRACK_BASE = 45000
TRACK_END = 549150                      # first LBA after track03
ROOT_LBA, REC_OFF = 45020, 68           # root directory sector, offset of the 1ST_READ.BIN record
BASES = {'1ST_READ.BIN': 0x8C010000, '91_MENU.BIN': 0x8C140000, '97_DASH.BIN': 0x8C140000, '90_CAPLOGO.BIN': 0x8C140000}
LBAS = {'1ST_READ.BIN': (548885, 234752), '91_MENU.BIN': (546150, 48344), '97_DASH.BIN': (547249, 2781196),
        '90_CAPLOGO.BIN': (546005, 295232)}
ENTRYP, ENTRY = 0x8C01002C, 0x8C017BA0  # crt0 jump literal
PDST, PEND = 0x8CEC0000, 0x8CED0000     # payload in RAM (zero in all dumps: 0x8CE01000..0x8CED3D04 unused)
VAR = 0x8CECC000                        # zero-initialised variables (BOOTCP clears VAR..PEND)
SRC = []

MODULES = ('1ST_READ.BIN', '90_CAPLOGO.BIN', '91_MENU.BIN', '95_JOJO.BIN', '97_DASH.BIN')

def extract_files():
    """src/files/ = the original executables, read from the original track03.bin (needed by the builders and re/jrefs.py)"""
    fdir = os.path.join(HERE, 'files'); os.makedirs(fdir, exist_ok=True)
    if all(os.path.exists(os.path.join(fdir, n)) for n in MODULES): return
    import gdls
    gdls.T = os.path.join(SRC_DIR, 'track03.bin')
    for n in MODULES:
        d = gdls.getfile('/' + n)
        assert d, 'not found on the disc: ' + n
        open(os.path.join(fdir, n), 'wb').write(d)

def orig_files():
    extract_files()
    return {n: bytearray(open(os.path.join(HERE, 'files', n), 'rb').read()) for n in LBAS}

def _chk(files, name, addr, n, old):
    o = addr - BASES[name]; cur = int.from_bytes(files[name][o:o + n], 'little')
    assert cur == old, '%s %08X: %X != expected %X' % (name, addr, cur, old)
    return o
def put32(files, name, addr, old, new):
    o = _chk(files, name, addr, 4, old); struct.pack_into('<I', files[name], o, new)
def put16(files, name, addr, old, new):
    o = _chk(files, name, addr, 2, old); struct.pack_into('<H', files[name], o, new)
def r16(files, name, addr): return struct.unpack_from("<H", files[name], addr - BASES[name])[0]
def r32(files, name, addr): return struct.unpack_from('<I', files[name], addr - BASES[name])[0]

BOOT = '''
BOOTCP:
    mov.l X_S,r4
    mov.l X_D,r5
    mov.l X_N,r6            ; 32-byte lines
x_l:
    mov #8,r7
x_w:
    mov.l @r4+,r0
    mov.l r0,@r5
    dt r7
    bf/s x_w
    add #4,r5
    dt r6
    bf x_l
    mov.l X_E,r6            ; clear VAR..PEND
    mov #0,r0
x_z:
    mov.l r0,@r5
    add #4,r5
    cmp/hs r6,r5
    bf x_z
    mov.l X_M,r0
    jmp @r0
    nop
    .align 4
X_S:    .long 0x%08X
X_D:    .long 0x%08X
X_N:    .long %d
X_E:    .long 0x%08X
X_M:    .long 0x%08X
'''

def build_payload(files):
    """assemble all SRC at PDST, append BOOTCP + payload to 1ST_READ.BIN, hook the crt0 jump"""
    f = files['1ST_READ.BIN']; size0 = LBAS['1ST_READ.BIN'][1]
    del f[size0:]
    blobs, L = assemble({PDST: '\n'.join(s if s.endswith('\n') else s + '\n' for s in SRC)})
    p = blobs[PDST]; p = p + b'\x00' * (-len(p) % 32)
    assert PDST + len(p) <= VAR, 'payload too big'
    boot_at = BASES['1ST_READ.BIN'] + size0          # 0x8C049500
    src_at = boot_at + 0x80
    boot, _ = assemble({boot_at: BOOT % (src_at, PDST | 0x20000000, len(p) // 32, PEND | 0x20000000, ENTRY)})   # uncached P2 writes
    boot = boot[boot_at]; assert len(boot) <= 0x80
    f += boot + b'\x00' * (0x80 - len(boot)) + p
    put32(files, '1ST_READ.BIN', ENTRYP, ENTRY, boot_at)
    print('payload %08X..%08X (%d bytes), 1ST_READ.BIN %d -> %d bytes' % (PDST, PDST + len(p), len(p), size0, len(f)))
    return files, L


# ---------------- code caves: whole library functions that nothing calls (same functions were already used in SF3 v51 / v62)
CAVES = [(0x8C02FF80, 0x8C030160),     # = SF3 0x8CD73AE0 (region D)
         (0x8C041840, 0x8C041920),     # = SF3 0x8CD90020 (region H)
         (0x8C034B60, 0x8C034DD4),     # C: Kamui fn, no refs from any file (re/deadscan.py + re/jrefs.py, 2026-12-18)
         (0x8C033E60, 0x8C034092),     # D: Kamui fn, no refs from any file
         (0x8C03F9C0, 0x8C03FA72),     # E: unreferenced fn (deadscan + jrefs, 2026-12-18)
         (0x8C041920, 0x8C04199E)]     # F: unreferenced chunk right after cave B
def place(files, srcs, cave, labels=None):
    """assemble srcs (list of asm) at cave start inside 1ST_READ.BIN; returns labels"""
    lo, hi = cave
    blobs, L = assemble({lo: '\n'.join(s if s.endswith('\n') else s + '\n' for s in srcs)}, extra_labels=dict(labels or {}))
    b = blobs[lo]; assert lo + len(b) <= hi, 'cave %08X: %d bytes > %d' % (lo, len(b), hi - lo)
    o = lo - BASES['1ST_READ.BIN']; f = files['1ST_READ.BIN']
    f[o:hi - BASES['1ST_READ.BIN']] = b + b'\x09\x00' * ((hi - lo - len(b)) // 2)     # rest: nop
    print('cave %08X: %d of %d bytes' % (lo, len(b), hi - lo))
    return L

# ---------------- disc
def _rw_sector(fh, lba, fn):
    pos = (lba - TRACK_BASE) * 2352
    fh.seek(pos); s = bytearray(fh.read(2352)); fn(s); fix_mode1(s); fh.seek(pos); fh.write(s)

def ip_vga(s):                        # IP.BIN peripherals: + VGA box support (0x10)
    o = 16 + 0x38; v = int(s[o:o + 7], 16) | 0x10; s[o:o + 7] = b'%07X' % v

def main(version, build):
    # usage: python make_vN.py <folder with the original disc.gdi + tracks> <output folder>
    # (without arguments: the development layout, game folders next to this repository)
    global SRC_DIR
    if len(sys.argv) == 3:
        SRC_DIR, out = sys.argv[1], sys.argv[2]
    else:
        out = os.path.join(HERE, '..', 'JoJo HFTF (remap v%s)' % version)
    files, L = build(orig_files())
    os.makedirs(out, exist_ok=True)
    for n in ('disc.gdi', 'track01.bin', 'track02.raw'):
        shutil.copyfile(os.path.join(SRC_DIR, n), os.path.join(out, n))
    dst = os.path.join(out, 'track03.bin'); shutil.copyfile(os.path.join(SRC_DIR, 'track03.bin'), dst)
    orig = orig_files(); changed = 0
    os.makedirs(os.path.join(HERE, 'files', 'v%s' % version), exist_ok=True)
    with open(dst, 'r+b') as fh:
        for n, (lba, size) in LBAS.items():
            nb = bytes(files[n]); ob = bytes(orig[n])
            open(os.path.join(HERE, 'files', 'v%s' % version, n), 'wb').write(nb)
            if n != '1ST_READ.BIN': assert len(nb) == size, n
            nsec = (len(nb) + 2047) // 2048
            assert lba + nsec <= TRACK_END, 'no room for %s' % n
            for i in range(nsec):
                a, b = i * 2048, min(i * 2048 + 2048, len(nb))
                if ob[a:b] == nb[a:b]: continue
                def w(s, a=a, b=b): s[16:16 + 2048] = nb[a:b] + bytes(2048 - (b - a))
                _rw_sector(fh, lba + i, w); changed += 1
        n1 = len(files['1ST_READ.BIN'])
        def rec(s):
            o = 16 + REC_OFF
            assert s[o + 33:o + 33 + 12] == b'1ST_READ.BIN'
            struct.pack_into('<I', s, o + 10, n1); struct.pack_into('>I', s, o + 14, n1)
        _rw_sector(fh, ROOT_LBA, rec)
        _rw_sector(fh, TRACK_BASE, ip_vga)
    with open(os.path.join(out, 'track01.bin'), 'r+b') as fh:     # low-density area IP.BIN too (no ECC change: MODE1)
        fh.seek(0); s = bytearray(fh.read(2352)); ip_vga(s); fix_mode1(s); fh.seek(0); fh.write(s)
    print('v%s: %d file sectors rewritten -> %s' % (version, changed, out))
    return files, L

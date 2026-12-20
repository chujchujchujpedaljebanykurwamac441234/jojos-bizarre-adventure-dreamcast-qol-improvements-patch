"""sim_v9: keyboard on port B (6) / A (0) through ANAW9 and the game's whole pad read 0x8C0133FC, on a v9 RAM dump."""
import sys, struct
sys.path.insert(0, '../tools')
from sh4sim import CPU
import make_v9 as M, jpatch as J, io, contextlib
with contextlib.redirect_stdout(io.StringIO()): files, L = M.build(J.orig_files())
ram = open('dumps/kb2.bin', 'rb').read()
fails = []
def note(ok, msg): print('  %s %s' % ('ok  ' if ok else 'FAIL', msg)); ok or fails.append(msg)
HID = {'up': 0x52, 'down': 0x51, 'left': 0x50, 'right': 0x4F, 'w': 0x1A, 'a': 0x04, 's': 0x16, 'd': 0x07, 'space': 0x2C,
       'u': 0x18, 'i': 0x0C, 'o': 0x12, 'j': 0x0D, 'k': 0x0E, 'l': 0x0F, 'm': 0x10, ',': 0x36, '.': 0x37,
       'enter': 0x28, 'kpenter': 0x58, 'esc': 0x29, 'q': 0x14}
def cpu_for(port, keys, kb=True):
    c = CPU(); c.load(0x8C000000, ram)
    for n, b in files.items(): c.load(J.BASES[n], b) if n == '1ST_READ.BIN' else None
    c.images.insert(0, (0x8C010000, bytearray(files['1ST_READ.BIN'])))
    st = 0x8C09CB8C + 24 * port; fr = 0x8C7F0000
    if kb:
        rec = 0x8C08FC40 + 52 * port                       # library left it '(no device)'
        for o in range(0, 52, 4): c.w32(rec + o, 0)
        c.wb(st + 2, 0); c.wb(st + 4, 8); c.w32(st + 8, fr)
        c.w32(fr, 0x03604008); c.w32(fr + 4, 0x40000000)
        ks = [HID[k] for k in keys] + [0] * (6 - len(keys))
        c.wb(fr + 8, 0); c.wb(fr + 9, 0)
        for i, k in enumerate(ks): c.wb(fr + 10 + i, k)
    return c
def anaw(port, keys):
    c = cpu_for(port, keys); r0 = c.call(L['ANAW9'], r4=port)
    rec = 0x8C08FC40 + 52 * port
    return c, c.R[0], c.r32(rec), c.r32(rec + 4), c.r32(rec + 8)
BIT = dict(C=1, B=2, A=4, START=8, UP=0x10, DOWN=0x20, LEFT=0x40, RIGHT=0x80, Z=0x100, Y=0x200, X=0x400, D=0x800, R=0x10000, L=0x20000)
cases = [([], 0), (['up'], BIT['UP']), (['a'], BIT['LEFT']), (['d', 's'], BIT['RIGHT'] | BIT['DOWN']),
         (['left', 'right'], 0), (['a', 'd', 'w'], BIT['UP']), (['w', 's'], BIT['UP']), (['space', 'down'], BIT['UP']),
         (['u', 'i', 'o', 'j', 'k', 'l'], BIT['X'] | BIT['Y'] | BIT['B'] | BIT['A'] | BIT['L'] | BIT['R']),
         (['m', ',', '.'], BIT['C'] | BIT['Z'] | BIT['D']), (['enter'], BIT['START']), (['kpenter'], BIT['START']),
         (['esc'], BIT['B']), (['q'], 0)]
for port in (6, 0):
    for keys, want in cases:
        c, r0, i0, i4, on = anaw(port, keys)
        note(r0 == 0x8C08FC40 + 52 * port and i0 == i4 == 0x000F06FE and on == want,
             'port %d keys %-28s on %05X (want %05X)' % (port, ','.join(keys), on, want))
# real pad untouched (port 0 record from the dump), analog still works
c = cpu_for(0, [], kb=False); rec = 0x8C08FC40
c.w32(rec + 8, 0); c.w16(rec + 28, 0x10000 - 100); c.w16(rec + 30, 0)
c.call(L['ANAW9'], r4=0); note(c.r32(rec + 8) == 0x40, 'pad: stick left -> LEFT (%X)' % c.r32(rec + 8))
c = cpu_for(0, [], kb=False); c.w32(rec + 8, 0x80); c.w16(rec + 28, 0x10000 - 100)
c.call(L['ANAW9'], r4=0); note(c.r32(rec + 8) == 0x80, 'pad: d-pad RIGHT wins over stick (%X)' % c.r32(rec + 8))
# no keyboard (status code not 8): record stays empty
c = cpu_for(6, ['u']); c.wb(0x8C09CB8C + 144 + 4, 0); c.w32(0x8C08FC40 + 52 * 6 + 4, 0)
c.call(L['ANAW9'], r4=6); note(c.r32(0x8C08FC40 + 52 * 6 + 4) == 0, 'no data reply: record left empty')
# whole game pad read with a keyboard on port B: P2 action word (0x8C017ADE + 40)
c = cpu_for(6, ['j', 'right']); c.w32(0x8C017B84, 0)
for a in (0x8C01B910,): c.stubs[a] = lambda c: c.R.__setitem__(0, 0)
c.call(0x8C0133FC, r4=0)
note(c.r16(0x8C017ADE + 40) == 0x88, 'game: P2 keyboard J + Right -> actions %X (want STAND 80 | RIGHT 8)' % c.r16(0x8C017ADE + 40))
print('ALL OK' if not fails else '%d FAILED' % len(fails))

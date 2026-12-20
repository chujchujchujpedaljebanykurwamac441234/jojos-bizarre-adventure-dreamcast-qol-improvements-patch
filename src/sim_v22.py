"""sim_v22: keyboard remap tests on RAM dumps (patch bytes = diff patched vs original files, applied on the dump).
Devices per library port (0 = P1, 6 = P2): pad / keyboard / none, through the game's whole pad read 0x8C0133FC."""
import sys, io, contextlib
sys.path.insert(0, '../tools')
from sh4sim import CPU
import jpatch as J, make_v21 as V21, make_v22 as V22
import os
SIMV = os.environ.get('SIMV', '22')
with contextlib.redirect_stdout(io.StringIO()):
    if SIMV == '26':
        import make_v26 as V26
        F22, L = V26.build(J.orig_files())
    else:
        F22, L = V22.build(J.orig_files())
    F21, L21 = V21.build(J.orig_files())
ORIG = J.orig_files()
KEEP1 = {0x8C03998C, 0x8C03998D, 0x8C03BA87}
fails = []
def note(ok, msg):
    print('  %s %s' % ('ok  ' if ok else 'FAIL', msg)); ok or fails.append(msg)

HID = dict(u=0x18, i=0x0C, o=0x12, j=0x0D, k=0x0E, l=0x0F, w=0x1A, s=0x16, a=0x04, d=0x07, q=0x14, z=0x1D, x=0x1B,
           up=0x52, down=0x51, left=0x50, right=0x4F, enter=0x28, kpenter=0x58, esc=0x29, bksp=0x2A, f1=0x3A, f12=0x45,
           kp1=0x59, kp0=0x62, n1=0x1E, n0=0x27, space=0x2C, dot=0x37, ins=0x49, lctrl=0xE0)
B = dict(C=1, B=2, A=4, START=8, UP=0x10, DOWN=0x20, LEFT=0x40, RIGHT=0x80, Z=0x100, Y=0x200, X=0x400, D=0x800, R=0x10000, L=0x20000)
KV = L['KV']

def mkcpu(dump, files):
    ram = bytearray(open('dumps/%s.bin' % dump, 'rb').read())
    for n in files:
        base = J.BASES[n]; o, p = ORIG[n], files[n]; off = base - 0x8C000000
        if n != '1ST_READ.BIN' and ram[0x146480 if n == '97_DASH.BIN' else 0x143F60:][:64] != o[(0x6480 if n == '97_DASH.BIN' else 0x3F60):][:64]:
            continue                                     # overlay not loaded in this dump
        for i in range(len(p)):
            a = base + i
            if p[i] != o[i]: ram[off + i] = p[i]
            elif n == '1ST_READ.BIN' and not (0x8C0178A0 <= a < 0x8C017B90 or a >= 0x8C048B00 or a in KEEP1):
                ram[off + i] = p[i]                      # also undo patches of older versions left in the dump
            elif n == '97_DASH.BIN' and 0x8C147300 <= a < 0x8C147860:
                ram[off + i] = p[i]
    c = CPU(); c.load(0x8C000000, ram); c.dev = {0: None, 6: None}; c.snd = []; c.txt = []
    c.stubs[0x8C01B910] = lambda c: c.R.__setitem__(0, 0)
    c.stubs[0x8C01B8A4] = get
    c.w32(KV + 16, 1000)                                 # frame counter as after boot
    return c

def get(c):
    lp = c.R[4]; rec = 0x8C08FC40 + 52 * lp; st = 0x8C09CB8C + 24 * lp; fr = 0x8C7F0000 + 0x100 * lp
    d = c.dev.get(lp)
    for o in range(0, 52, 4): c.w32(rec + o, 0)
    c.wb(st + 2, 0); c.wb(st + 4, 0)
    if d and d[0] == 'pad':
        c.w32(rec, 0x000F06FE); c.w32(rec + 4, 0x000F06FE); c.w32(rec + 8, d[1]); c.w32(rec + 12, ~d[1] & 0xFFFFFFFF)
    elif d and d[0] == 'kb':
        c.wb(st + 4, 8); c.w32(st + 8, fr); c.w32(fr, 0x03604008); c.w32(fr + 4, 0x40000000); c.w16(fr + 8, 0)
        ks = [HID[k] for k in d[1]][:6]; ks += [0] * (6 - len(ks))
        for i, k in enumerate(ks): c.wb(fr + 10 + i, k)
    c.R[0] = rec

def nested(c, entry, **regs):
    saved = (c.R[:], c.T, c.PR, c.MACL)
    sp = (c.R[15] - 0x1000) & ~3 if 0x8C001000 < c.R[15] < 0x8D000000 else 0x8C00F000
    r0 = c.call(entry, sp=sp, **regs)
    c.R[:] = saved[0]; c.T, c.PR, c.MACL = saved[1:]
    return r0

def frame(c, p1=None, p2=None):
    c.dev[0], c.dev[6] = p1, p2
    c.call(0x8C0133FC, r4=0)
def raw(c, p, off=8): return c.r32(0x8C08F750 + 56 * p + off)
def act(c, p): return c.r16(0x8C017ADE + 40 * p)
def kmap(c, p): return [c.rb(KV + 84 + 10 * p + i) for i in range(10)]
def kb(*k): return ('kb', list(k))
def pad(*b): return ('pad', sum(B[x] for x in b))

ENT = B['START'] | (B['A'] if SIMV == '26' else 0)
print('== 1. raw bits + action word, every pad / keyboard / none combination')
DEFMAP = list(V22.DEFAULT)
padcases = [(), ('X',), ('A', 'RIGHT'), ('START',), ('L', 'R', 'UP')]
kbcases = [([], 0, 0), (['u'], B['X'], 0x10), (['i'], B['Y'], 0x20), (['o'], B['B'], 0x40), (['j'], B['A'], 0x80),
           (['k'], B['L'], 0x100), (['l'], B['R'], 0x270), (['w'], B['UP'], 1), (['s'], B['DOWN'], 2), (['a'], B['LEFT'], 4),
           (['d'], B['RIGHT'], 8), (['up'], B['UP'], 1), (['down', 'left'], B['DOWN'] | B['LEFT'], 6),
           (['a', 'd'], 0, 0), (['left', 'd'], 0, 0), (['w', 's'], B['UP'], 1), (['enter'], ENT, 0x1000),
           (['kpenter'], ENT, 0x1000), (['esc'], B['B'], 0), (['q'], 0, 0), (['u', 'i', 'o', 'j', 'k', 'l'],
           B['X'] | B['Y'] | B['B'] | B['A'] | B['L'] | B['R'], 0x3F0), (['j', 'right'], B['A'] | B['RIGHT'], 0x88)]
def padref(dump, p1, p2):
    c = mkcpu(dump, F21); frame(c, p1, p2); frame(c, p1, p2); return [(raw(c, p), act(c, p)) for p in (0, 1)]
for dump in ('trn_fight', 'csel'):
    entw = B['START'] | (B['A'] if SIMV == '26' and dump == 'trn_fight' else 0)
    for kside in (0, 1):
        for keys, wr, wa in kbcases:
            if keys and keys[0] in ('enter', 'kpenter'): wr = entw
            for other in (None, pad('X'), kb('j')):
                c = mkcpu(dump, F22); devs = [None, None]; devs[kside] = kb(*keys); devs[1 - kside] = other
                frame(c, *devs); frame(c, *devs)
                okk = raw(c, kside) == wr and act(c, kside) == wa and c.rb(KV + kside) == 1
                if other and other[0] == 'kb':
                    okk &= act(c, 1 - kside) == 0x80 and c.rb(KV + 1 - kside) == 1
                elif other:
                    ref = padref(dump, *devs)[1 - kside]
                    okk &= (raw(c, 1 - kside), act(c, 1 - kside)) == ref and c.rb(KV + 1 - kside) == 0
                if not okk or other is None:
                    note(okk, '%s P%d kb %-18s other %-10s raw %05X act %04X (want %05X %04X)' % (
                        dump, kside + 1, ','.join(keys), other and other[0], raw(c, kside), act(c, kside), wr, wa))
    # pads only: identical to v21
    for a in padcases:
        for b in padcases[:3]:
            c = mkcpu(dump, F22); frame(c, pad(*a), pad(*b)); frame(c, pad(*a), pad(*b))
            got = [(raw(c, p), act(c, p)) for p in (0, 1)]
            note(got == padref(dump, pad(*a), pad(*b)) and c.rb(KV) == 0 and c.rb(KV + 1) == 0,
                 '%s pads %s / %s same as v21 %s' % (dump, a, b, got))

print('== 2. hot swap: pad -> keyboard -> nothing -> pad on the same port')
c = mkcpu('trn_fight', F22)
seq = [(pad('X'), None), (kb('u'), None), (None, None), (pad('X'), None), (kb('k'), kb('l'))]
for d in seq:
    frame(c, *d); frame(c, *d)
    kf = [c.rb(KV), c.rb(KV + 1)]
    want = [1 if (x and x[0] == 'kb') else 0 for x in d]
    note(kf == want, 'devices %s -> KF %s' % ([x and x[0] for x in d], kf))
note(act(c, 0) == 0x100 and act(c, 1) == 0x270, 'two keyboards: P1 K = TAUNT %X, P2 L = L+M+H %X' % (act(c, 0), act(c, 1)))

print('== 2b. analog stick on a pad still works through ANAWK (v8 ANA9), both ports, next to a keyboard')
for p in (0, 1):
    c = mkcpu('trn_fight', F22)
    orig_get = c.stubs[0x8C01B8A4]
    def get2(c, p=p):
        orig_get(c)
        if c.R[4] == 6 * p:
            c.w16(0x8C08FC40 + 52 * 6 * p + 28, 0x10000 - 100); c.w16(0x8C08FC40 + 52 * 6 * p + 30, 90)
    c.stubs[0x8C01B8A4] = get2
    devs = [kb('u'), kb('u')]; devs[p] = pad()
    frame(c, *devs); frame(c, *devs)
    note(raw(c, p) == B['LEFT'] | B['DOWN'] and c.rb(KV + p) == 0 and c.rb(KV + 1 - p) == 1,
         'P%d pad stick left-down -> raw %X, other port keyboard KF %d' % (p + 1, raw(c, p), c.rb(KV + 1 - p)))

print('== 2c. v16 colour by ACTION (char select hook 0x8C152C5A) with pads and keyboards, default and changed maps')
COLA = J.r32(F22, '97_DASH.BIN', 0x8C152C60)
def colour(c, p):
    out = {}
    c.stubs[0x8C152D26] = lambda c: out.update(r4=c.R[4], r5=c.R[5], r6=c.R[6])
    c.w32(0x8C4172D4, 0x8C08F750 + 56 * p)
    nested(c, COLA); return out
want = dict(u=0, i=1, o=2, j=3, k=4, l=0)
for p in (0, 1):
    for key, w in want.items():
        for other in (None, pad('A'), kb('o')):
            c = mkcpu('csel', F22); devs = [None, None]; devs[p] = kb(key); devs[1 - p] = other
            frame(c, *devs); frame(c, *devs); o = colour(c, p)
            note(o.get('r4') == w and o.get('r5') == 0 and o.get('r6') == 4, 'P%d key %s (other %s) -> colour %s (want %d)' % (p + 1, key, other and other[0], o.get('r4'), w))
    # keyboard map changed: L row = 'k', TAUNT row = 'u' (swap) -> colours follow the action, not the key
    c = mkcpu('csel', F22)
    c.wb(KV + 84 + 10 * p + 0, HID['k']); c.wb(KV + 84 + 10 * p + 4, HID['u'])
    for key, w in (('k', 0), ('u', 4)):
        devs = [None, None]; devs[p] = kb(key); c.w32(0x8C017B80 + 4 * p, 0)
        frame(c, *devs); frame(c, *devs); o = colour(c, p)
        note(o.get('r4') == w, 'P%d changed map: key %s -> colour %s (want %d)' % (p + 1, key, o.get('r4'), w))
        frame(c, None, None) if p == 0 else frame(c, None, None)
    # pad: physical buttons with default config (X=L Y=M B=H A=STAND L=TAUNT R=LMH), START alone -> 0
    for btn, w in (('X', 0), ('Y', 1), ('B', 2), ('A', 3), ('L', 4), ('R', 0), ('START', 0)):
        c = mkcpu('csel', F22); devs = [None, None]; devs[p] = pad(btn)
        frame(c, *devs); frame(c, *devs); o = colour(c, p)
        note(o.get('r4') == w, 'P%d pad %s -> colour %s (want %d)' % (p + 1, btn, o.get('r4'), w))

print('== 3. game mask: a key held over a transition is ignored until released (like a pad button)')
c = mkcpu('trn_fight', F22)
frame(c, kb('u'), None); c.w32(0x8C017B80, 0x400); frame(c, kb('u'), None)
note(act(c, 0) == 0, 'masked X: U gives %X' % act(c, 0))
frame(c, kb(), None); frame(c, kb('u'), None)
note(act(c, 0) == 0x10, 'after release U gives %X' % act(c, 0))
c.w32(0x8C017B80, 8); frame(c, kb('enter'), None); note(act(c, 0) == 0, 'masked START: Enter gives %X' % act(c, 0))

print('== 4. KIN: keyboard BUTTON CONFIG logic (both players)')
CUR = 0x8C7E0000
def kin(c, p, d):
    devs = [None, None]; devs[p] = d; frame(c, *devs)
    return nested(c, L['KIN'], r4=p, r5=CUR + 4 * p)
for p in (0, 1):
    c = mkcpu('trn_fight', F22); c.w32(CUR + 4 * p, 0)
    frame(c, *([kb(), None] if p == 0 else [None, kb()]))
    kin(c, p, kb('enter'))                               # held from before: new session, nothing happens
    note(c.rb(KV + 4 + p) == 0, 'P%d session start with Enter held: no wait' % (p + 1))
    kin(c, p, kb())
    r = kin(c, p, kb('down')); note(c.r32(CUR + 4 * p) == 1 and r == 1, 'DOWN arrow -> row 1, sound %d' % r)
    kin(c, p, kb())
    r = kin(c, p, kb('s')); note(c.r32(CUR + 4 * p) == 2, 'S (mapped DOWN) -> row 2')
    kin(c, p, kb()); kin(c, p, kb('up')); kin(c, p, kb())
    note(c.r32(CUR + 4 * p) == 1, 'UP -> row 1')
    r = kin(c, p, kb('enter')); note(c.rb(KV + 4 + p) == 1 and r == 1, 'Enter -> waiting for a key')
    note(raw(c, p) & 8 == 0, 'Enter in config gives no START (raw %X)' % raw(c, p))
    kin(c, p, kb('enter')); kin(c, p, kb())
    note(c.rb(KV + 4 + p) == 1, 'still waiting after Enter release')
    kin(c, p, kb('kpenter')); kin(c, p, kb())
    note(c.rb(KV + 4 + p) == 1 and kmap(c, p) == DEFMAP, 'keypad Enter is not assignable')
    kin(c, p, kb('q'))
    m = kmap(c, p); note(m[1] == HID['q'] and HID['i'] not in m and c.rb(KV + 4 + p) == 0, 'Q assigned to M.ATTACK %s' % m)
    kin(c, p, kb())
    frame(c, *([kb('q'), None] if p == 0 else [None, kb('q')])); frame(c, *([kb('q'), None] if p == 0 else [None, kb('q')]))
    note(act(c, p) == 0x20 and raw(c, p) == B['Y'], 'fight: Q -> M %X raw %X' % (act(c, p), raw(c, p)))
    kin(c, p, kb()); kin(c, p, kb('enter')); kin(c, p, kb()); kin(c, p, kb('u'))
    m = kmap(c, p); note(m[0] == HID['q'] and m[1] == HID['u'], 'U on M.ATTACK swaps with L.ATTACK %s' % m)
    kin(c, p, kb()); kin(c, p, kb('enter')); kin(c, p, kb()); r = kin(c, p, kb('esc'))
    m = kmap(c, p); note(m[1] == HID['u'] and c.rb(KV + 4 + p) == 0, 'Esc cancels the wait')
    note(raw(c, p) & 8 == 0, 'Esc while waiting is not START (raw %X)' % raw(c, p))
    kin(c, p, kb()); kin(c, p, kb('enter')); kin(c, p, kb()); kin(c, p, kb('bksp'))
    note(kmap(c, p)[1] == HID['u'] and c.rb(KV + 4 + p) == 0, 'Backspace cancels the wait')
    kin(c, p, kb()); r = kin(c, p, kb('bksp'))
    note(kmap(c, p)[1] == 0, 'Backspace on a row clears it %s' % kmap(c, p))
    kin(c, p, kb()); kin(c, p, kb('esc'))
    note(raw(c, p) & 8, 'Esc (not waiting) = START -> exit (raw %X)' % raw(c, p))
    for i in range(12): kin(c, p, kb()); kin(c, p, kb('down'))
    note(c.r32(CUR + 4 * p) == 9, 'cursor stops at row 9 (%d)' % c.r32(CUR + 4 * p))
    for i in range(12): kin(c, p, kb()); kin(c, p, kb('up'))
    note(c.r32(CUR + 4 * p) == 0, 'cursor stops at row 0')
    kin(c, p, kb()); kin(c, p, kb('enter')); kin(c, p, kb()); kin(c, p, kb('f12'))
    note(kmap(c, p)[0] == HID['f12'], 'F12 assignable')
    # leave the config: Enter is START again
    for i in range(4): frame(c, *([kb(), None] if p == 0 else [None, kb()]))
    frame(c, *([kb('enter'), None] if p == 0 else [None, kb('enter')]))
    note(raw(c, p) & 8 and raw(c, 1 - p) == 0 or p == 1 and raw(c, p) & 8, 'after the config: Enter = START (raw %X)' % raw(c, p))
    # session re-open while waiting: wait is dropped
    kin(c, p, kb()); kin(c, p, kb('enter'))
    for i in range(5): frame(c, *([kb(), None] if p == 0 else [None, kb()]))
    kin(c, p, kb()); note(c.rb(KV + 4 + p) == 0, 'reopened config: no stale wait')
    other = 1 - p
    note(kmap(c, other) == DEFMAP, 'other player map untouched')


print('== 4b. Esc held: cancel-wait does not also exit; exit does not also go back in the menu below')
for p in (0, 1):
    c = mkcpu('trn_fight', F22); c.w32(CUR + 4 * p, 0)
    kin(c, p, kb()); kin(c, p, kb()); kin(c, p, kb('enter')); kin(c, p, kb())
    seen = 0
    for i in range(8):
        kin(c, p, kb('esc')); seen |= raw(c, p)
    note(c.rb(KV + 4 + p) == 0 and seen == 0, 'P%d Esc held 8 frames to cancel the wait: no START/B (raw %X)' % (p + 1, seen))
    kin(c, p, kb()); kin(c, p, kb())
    kin(c, p, kb('esc')); first = raw(c, p, 16)
    seen = 0
    devs = [None, None]
    for i in range(10):
        devs[p] = kb('esc'); frame(c, *devs); seen |= raw(c, p, 16)
    note(first & 8 and seen == 0, 'P%d Esc exits (new START %X) and held 10 more frames gives nothing new (%X)' % (p + 1, first, seen))
    devs[p] = kb(); frame(c, *devs); devs[p] = kb('esc'); frame(c, *devs)
    note(raw(c, p, 16) == B['B'], 'P%d released, Esc again outside the config = B (%X)' % (p + 1, raw(c, p, 16)))

print('== 5. key names')
names = {}
for k, want in [(0x04, 'A'), (0x1D, 'Z'), (0x1E, '1'), (0x27, '0'), (0x3A, 'F1'), (0x42, 'F9'), (0x43, 'F10'), (0x45, 'F12'),
                (0x59, 'KP1'), (0x62, 'KP0'), (0x2C, 'SPACE'), (0x37, 'DOT'), (0x4F, 'RIGHT'), (0x52, 'UP'), (0x49, 'INS'),
                (0x89, 'YEN'), (0xE0, 'KEY'), (0x65, 'KEY'), (0x63, 'KPDOT')]:
    c = mkcpu('trn_fight', F22); r = nested(c, L['KNAME'], r4=k); s = c.cstr(r, 0)
    note(s == want, 'key %02X -> %s' % (k, s))
c = mkcpu('trn_fight', F22); note(nested(c, L['KNAME'], r4=0) == 0, 'empty row -> no name')

print('== 6. pause / char-select config page (97_DASH 0x8C146480) with keyboard and pad')
TASK = 0x8C7D0000
def dpage(c, p1, p2):
    frame(c, p1, p2)
    c.snd = []
    c.stubs[0x8C1448CE] = lambda c: c.snd.append(c.R[5])
    nested(c, 0x8C146480, r4=TASK)
for combo in [(kb(), pad()), (pad(), kb()), (kb(), kb())]:
    c = mkcpu('pbcfg', F22)
    for o, v in ((0, 1), (4, 0), (8, 0), (12, 0)): c.w32(TASK + o, v)
    c.w32(TASK, c.r32(TASK)); dpage(c, *combo)
    def press(d, k):
        return ('kb', [k]) if d[0] == 'kb' else ('pad', B[{'down': 'DOWN', 'up': 'UP'}[k]])
    a, b = combo
    dpage(c, press(a, 'down'), press(b, 'down'))
    note(c.r32(TASK + 4) == 1 and c.r32(TASK + 8) == 1, '%s/%s DOWN: rows %d %d snd %s' % (a[0], b[0], c.r32(TASK + 4), c.r32(TASK + 8), c.snd))
    for i in range(8): dpage(c, a[:1] + ([],) if a[0] == 'kb' else ('pad', 0), b[:1] + ([],) if b[0] == 'kb' else ('pad', 0)); dpage(c, press(a, 'down'), press(b, 'down'))
    note(c.r32(TASK + 4) == (9 if a[0] == 'kb' else 5) and c.r32(TASK + 8) == (9 if b[0] == 'kb' else 5),
         'rows after 9 more: %d %d' % (c.r32(TASK + 4), c.r32(TASK + 8)))
# keyboard row 9 then pad on that port: clamped to 5
c = mkcpu('pbcfg', F22)
for o, v in ((0, 1), (4, 9), (8, 0), (12, 0)): c.w32(TASK + o, v)
dpage(c, pad(), pad()); note(c.r32(TASK + 4) == 5, 'kb row 9 -> pad: row clamped to %d' % c.r32(TASK + 4))
c = mkcpu('pbcfg', F22)
for o, v in ((0, 1), (4, 0), (8, 9), (12, 0)): c.w32(TASK + o, v)
dpage(c, pad(), pad()); note(c.r32(TASK + 8) == 5, 'P2 kb row 9 -> pad: row clamped to %d' % c.r32(TASK + 8))
# Esc on the opener keyboard leaves the page
c = mkcpu('pbcfg', F22)
for o, v in ((0, 1), (4, 0), (8, 0), (12, 0)): c.w32(TASK + o, v)
dpage(c, kb(), pad()); dpage(c, kb(), pad()); dpage(c, kb('esc'), pad())
note(c.r32(TASK) == 0, 'Esc on keyboard P1 (opener) closes the page (@0 = %d)' % c.r32(TASK))
c = mkcpu('pbcfg', F22)
for o, v in ((0, 1), (4, 0), (8, 0), (12, 0)): c.w32(TASK + o, v)
dpage(c, kb(), pad()); dpage(c, kb(), pad()); dpage(c, kb('enter'), pad())
note(c.r32(TASK) == 1 and c.rb(KV + 4) == 1, 'Enter on keyboard: page stays, waiting for a key')

print('== 7. draw: keyboard column (97_DASH 0x8C1458EC)')
def draw(c, p1, p2, r1, r2):
    frame(c, p1, p2); c.txt = []
    c.stubs[0x8C012260] = lambda c: c.txt.append((c.R[4], c.R[5], c.cstr(c.R[6], 0)))
    c.stubs[0x8C0120AE] = lambda c: c.txt.append(('pal', c.R[4]))
    nested(c, 0x8C1458EC, r4=r1, r5=r2)
    return [t for t in c.txt if t[0] != 'pal']
c = mkcpu('pbcfg', F22)
t = draw(c, kb(), pad(), 3, 0)
kbt = [x for x in t if x[0] in (80, 160)]
want = [(80, 80 + 12 * i, V22.LABELS[i]) for i in range(10)]
note([x for x in kbt if x[0] == 80] == want, 'P1 labels x80 y80+12r: %s' % [x[2] for x in kbt if x[0] == 80])
note([x[2] for x in kbt if x[0] == 160] == ['U', 'I', 'O', 'J', 'K', 'L', 'W', 'S', 'A', 'D'], 'P1 keys %s' % [x[2] for x in kbt if x[0] == 160])
pt = [x for x in t if x[0] not in (80, 160)]
c2 = mkcpu('pbcfg', F21); frame(c2, pad(), pad()); c2.txt = []
c2.stubs[0x8C012260] = lambda c: c.txt.append((c.R[4], c.R[5], c.cstr(c.R[6], 0)))
c2.stubs[0x8C0120AE] = lambda c: None
nested(c2, 0x8C1458EC, r4=3, r5=0)
p2ref = [x for x in c2.txt if x[0] >= 200]
note([x for x in pt if x[0] >= 200] == p2ref, 'P2 pad column identical to v21 (%d texts)' % len(p2ref))
c = mkcpu('pbcfg', F22); t = draw(c, pad(), kb(), 0, 4)
note([x[2] for x in t if x[0] == 208] == V22.LABELS and [x[2] for x in t if x[0] == 288][:3] == ['U', 'I', 'O'], 'P2 keyboard column at x208/288')
# waiting: KEY? blinks on the cursor row
c = mkcpu('pbcfg', F22); frame(c, kb(), pad()); c.wb(KV + 4, 1)
for fr_, want in ((0x10, True), (0x20, False)):
    c.w32(KV + 16, fr_); c.w32(KV + 20, fr_)
    c.txt = []; c.stubs[0x8C012260] = lambda c: c.txt.append((c.R[4], c.R[5], c.cstr(c.R[6], 0)))
    c.stubs[0x8C0120AE] = lambda c: None
    c.dev[0] = kb(); nested(c, 0x8C1458EC, r4=2, r5=0)
    row2 = [x for x in c.txt if x[0] == 160 and x[1] == 104]
    note((row2 == [(160, 104, 'KEY?')]) if want else (row2 == []), 'waiting frame %X: row 2 shows %s' % (fr_, row2))
c = mkcpu('pbcfg', F22); frame(c, kb(), pad()); c.wb(KV + 84 + 5, 0)
c.txt = []; c.stubs[0x8C012260] = lambda c: c.txt.append((c.R[4], c.R[5], c.cstr(c.R[6], 0))); c.stubs[0x8C0120AE] = lambda c: None
nested(c, 0x8C1458EC, r4=0, r5=0)
note(not [x for x in c.txt if x[0] == 160 and x[1] == 140], 'cleared row: no key name')

print('== 8. OPTION BUTTON CONFIG (91_MENU 0x8C143F60), whole loop, keyboard P1 + pad P2 / pad P1 + keyboard P2')
def option(script, files=F22):
    c = mkcpu('bcfg', files); c.k = 0; c.txt = []; c.snd = []; c.frames = []
    def fwait(c):
        d = script[min(c.k, len(script) - 1)]; c.k += 1
        c.dev[0], c.dev[6] = d
        nested(c, 0x8C140112)
        c.frames.append(list(c.txt)); c.txt.clear()
    for a in (0x8C012A60, 0x8C012C20, 0x8C140540, 0x8C143C2A, 0x8C0120AE): c.stubs[a] = lambda c: None
    c.stubs[0x8C140546] = lambda c: None
    c.stubs[0x8C140400] = lambda c: None                 # frame start (draw lists)
    c.stubs[0x8C14031E] = fwait                          # frame end: flush, vsync, read pads (0x8C140112)
    c.stubs[0x8C012260] = lambda c: c.txt.append((c.R[4], c.R[5], c.cstr(c.R[6], 0)))
    c.stubs[0x8C143A64] = lambda c: c.snd.append(c.R[4])
    c.call(0x8C143F60, maxsteps=5000000)
    return c
E = kb()
s1 = [(E, pad())] * 3 + [(kb('down'), pad()), (E, pad()), (kb('enter'), pad()), (E, pad()), (kb('x'), pad()), (E, pad()),
     (E, pad('DOWN')), (E, pad()), (kb('esc'), pad()), (E, pad())]
c = option(s1)
m = kmap(c, 0)
note(m[1] == HID['x'] and HID['i'] not in m, 'OPTION: P1 keyboard row 1 = X %s' % m)
note(c.k <= 13, 'OPTION: Esc left the screen after %d frames' % c.k)
last = c.frames[-2]
note([x[2] for x in last if x[0] == 80] == V22.LABELS, 'OPTION: P1 keyboard labels drawn')
note(any(x[0] == 160 and x[2] == 'X' for x in last), 'OPTION: X shown in P1 key column')
note(0x16B in c.snd and c.snd[-1] == 0x16C, 'OPTION sounds %s' % c.snd)
s2 = [(pad(), E)] * 3 + [(pad('DOWN'), kb('down')), (pad(), E), (pad(), kb('down')), (pad(), E), (pad(), kb('bksp')), (pad(), E),
     (pad('START'), E), (pad(), E)]
c = option(s2)
note(kmap(c, 1)[2] == 0 and kmap(c, 0) == DEFMAP, 'OPTION: P2 keyboard row 2 cleared %s' % kmap(c, 1))
note(c.k <= 11, 'OPTION: pad START left the screen (%d frames)' % c.k)
note([x[2] for x in c.frames[-2] if x[0] == 208] == V22.LABELS, 'OPTION: P2 keyboard labels at x208')

print('== 9. no PC-relative load in a delay slot (new code)')
d = F22['1ST_READ.BIN']; bad = []
for lo, hi in V22.CHUNKS:
    for a in range(lo & ~1, hi - 2, 2):
        op = d[a - 0x8C010000] | d[a - 0x8C010000 + 1] << 8
        delayed = (op >> 12) in (0xA, 0xB) or (op & 0xFF00) in (0x8D00, 0x8F00) or op in (0x000B, 0x002B) or \
                  (op & 0xF0FF) in (0x402B, 0x400B, 0x0003, 0x0023)
        if delayed:
            n = d[a + 2 - 0x8C010000] | d[a + 3 - 0x8C010000] << 8
            if n >> 12 in (0xD, 0x9) or n >> 8 == 0xC7: bad.append('%08X' % a)
note(not bad, 'delay slots clean %s' % bad[:5])


if SIMV == '26':
    print('== 10. v26: MENU module (OPTION / MEMORY CARD): Enter = A, Esc = START; game: Enter = START + A')
    for st_, ent, esc in ((8, B['A'], B['START']), (9, B['A'], B['START']), (5, B['START'] | B['A'], B['B']), (10, B['START'] | B['A'], B['B'])):
        for p in (0, 1):
            c = mkcpu('trn_fight', F22); c.w32(0x8C08E188, st_)
            devs = [None, None]
            devs[p] = kb(); frame(c, *devs); devs[p] = kb('enter'); frame(c, *devs); e1 = raw(c, p, 16); a1 = act(c, p)
            devs[p] = kb(); frame(c, *devs); devs[p] = kb('esc'); frame(c, *devs); e2 = raw(c, p, 16)
            for i in range(5): frame(c, *devs)
            e3 = raw(c, p, 16)
            note(e1 == ent and e2 == esc and a1 == (0x1000 if st_ in (5, 10) else 0) and e3 == 0, 'module %d P%d: Enter new %X (want %X) act %X, Esc new %X (want %X), held: %X' % (st_, p + 1, e1, ent, a1, e2, esc, e3))
    for flw, ent in ((12, B['A']), (3, B['START'] | B['A']), (1, B['START']), (9, B['START']), (11, B['START'])):
        c = mkcpu('trn_fight', F22); c.w32(0x8C08E188, 5); c.wb(0x8C41566E, flw)
        frame(c, kb(), None); frame(c, kb('enter'), None); e1 = raw(c, 0, 16)
        frame(c, kb(), None); frame(c, kb('esc'), None); e2 = raw(c, 0, 16)
        note(e1 == ent and e2 == (B['START'] if flw == 12 else B['B']), 'game flow state %d: Enter %X Esc %X' % (flw, e1, e2))
    # MENU module: Esc exits a keyboard config column once, then the menu below gets nothing (latched)
    c = mkcpu('trn_fight', F22); c.w32(0x8C08E188, 8); c.w32(CUR, 0)
    kin(c, 0, kb()); kin(c, 0, kb()); kin(c, 0, kb('esc')); first = raw(c, 0, 16); seen = 0
    for i in range(8): frame(c, kb('esc'), None); seen |= raw(c, 0, 16)
    note(first == B['START'] and seen == 0, 'OPTION config: Esc exit START once (%X), held 8 frames nothing more (%X)' % (first, seen))
    # Enter inside the config column: no A / START (would select / exit in OPTION)
    c = mkcpu('trn_fight', F22); c.w32(0x8C08E188, 8); c.w32(CUR, 0)
    kin(c, 0, kb()); kin(c, 0, kb()); kin(c, 0, kb('enter'))
    note(raw(c, 0) == 0 and c.rb(KV + 4) == 1, 'OPTION config: Enter only starts the wait (raw %X)' % raw(c, 0))

print('ALL OK' if not fails else '%d FAILED' % len(fails))

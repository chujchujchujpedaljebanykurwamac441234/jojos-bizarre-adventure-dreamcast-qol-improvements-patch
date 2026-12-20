"""
JoJo HFTF v4 = v3 + OPTION values in red when they differ from the default (game settings only).

OPTION screen = disc menu 91_MENU, draw fn 0x8C1444C0: per row 0x8C140546(cursor row?) sets the text colour
(lib 0x8C0120AE: font texture 0x8C08F6E8 = 37 cursor / 39 other, vertex colour 0x8C08F6EC = FFFFFFFF / FF7F7F7F), then
label (x 64) and value (x 0xD0) via lib text 0x8C012260 (r4 x, r5 y, r6 string), r14 from pool 0x8C1445D4 (only user).
TXTW on that pool: x == 0xD0 and y in the table -> compare the save byte with the default (init 0x8C011638) and draw the
value with font 39 in red (brighter on the cursor row); colour restored after, except DIFFICULTY (y 56), whose stars
(0x8C14421E -> 0x8C0126C8) follow and use the current colour; the next row resets it anyway.
Rows: DIFFICULTY +0x10=3, ROUNDS +0x11=1 ("3"), DAMAGE +0x12=1 ("2"), TIME LIMIT +0x13=1 (ON), SC GAUGE +0x19=1,
EASY MODE +0x14=1 (ON), FLASH +0x17=0, VIBRATION +0x18=0.
Not marked: SCREEN ADJUST, BUTTON CONFIG., SOUND TEST, AUDIO (console setting; user's wish).
"""
import struct
import jpatch as J
import make_v3 as V3

VERSION = 4
POOL, TXT = 0x8C1445D4, 0x8C012260
S = 0x8C08E190
ROWS = [(56, 0x10, 3), (64, 0x11, 1), (72, 0x12, 1), (80, 0x13, 1), (88, 0x19, 1), (128, 0x14, 1),
        (168, 0x17, 0), (176, 0x18, 0)]      # 0xFF = default 'not 0' (AUDIO row 144 / 0x8C08E2D0 dropped: user 2026-12-18)

SRC = r'''
; ======== v4: non-default OPTION values in red
TXTW:
%(HIDE)s    mov.w t4_D0,r1
    cmp/eq r1,r4
    bf t4_orig
    mova t4_TAB,r0
t4_loop:
    mov.b @r0,r1
    extu.b r1,r1
    tst r1,r1
    bt t4_orig
    cmp/eq r5,r1
    bt t4_hit
    bra t4_loop
    add #8,r0
t4_hit:
    mov.l @(4,r0),r2
    mov.b @r2,r2
    extu.b r2,r2
    mov.b @(1,r0),r0
    extu.b r0,r0
    mov.w t4_FF,r3
    cmp/eq r3,r0
    bf t4_cmp
    tst r2,r2
    bt t4_red
    bra t4_orig
    nop
t4_cmp:
    cmp/eq r2,r0
    bt t4_orig
t4_red:
    sts.l pr,@-r15
    mov.l t4_PAL,r1
    mov.l @r1,r2
    mov.l r2,@-r15
    mov.l @(4,r1),r2
    mov.l r2,@-r15
    mov #39,r0
    mov.l r0,@r1
    mov.l t4_RED,r0
    mov #-1,r3
    cmp/eq r3,r2
    bt t4_sel
    mov.l t4_RED2,r0
t4_sel:
    mov.l r0,@(4,r1)
    mov.l r5,@-r15
    mov.l t4_ORIG,r1
    jsr @r1
    nop
    mov.l @r15+,r5
    mov.l @r15+,r2
    mov.l @r15+,r3
    mov #56,r1
    cmp/eq r1,r5
    bt t4_keep
    mov.l t4_PAL,r1
    mov.l r3,@r1
    mov.l r2,@(4,r1)
t4_keep:
    lds.l @r15+,pr
    rts
    nop
t4_orig:
    mov.l t4_ORIG,r1
    jmp @r1
    nop
t4_D0: .word 0xD0
t4_FF: .word 0xFF
    .align 4
t4_PAL:  .long 0x8C08F6E8
t4_RED:  .long 0xFFFF3030
t4_RED2: .long 0xFFC02424
t4_ORIG: .long 0x%(ORIG)08X
t4_TAB:
%(TAB)s    .long 0
'''
def src(rows=ROWS, hide=None):
    assert hide is None or (hide % 2 == 0 and hide // 2 < 128)
    h = '' if hide is None else '    mov #%d,r1\n    shll r1\n    cmp/eq r1,r5\n    bf t4_show\n    rts\n    nop\nt4_show:\n' % (hide // 2)
    return SRC % dict(HIDE=h, ORIG=TXT, TAB=''.join('    .byte %d, %d, 0, 0\n    .long 0x%08X\n' % (y, d, S + o) for y, o, d in rows))

def build(files):
    files, L = V3.build(files)
    L4 = J.place(files, [V3.SRC, src()], J.CAVES[3])     # cave D: v3 UNLK + TXTW
    for p in V3.LPOOLS: assert J.r32(files, '1ST_READ.BIN', p) == L4['UNLK']
    J.put32(files, '91_MENU.BIN', POOL, TXT, L4['TXTW'])
    L.update(L4)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

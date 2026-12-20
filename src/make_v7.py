"""
JoJo HFTF v7 = v6 + extra buttons: every button (A B C D X Y Z L R) assignable in BUTTON CONFIG, as in SF3 v69.

Game input (1ST_READ): per player G = 0x8C08F750 + 56p (+0 support, +4 isStick = (support & 0x7FF) == 0x7FF, +8 on,
+16 new presses). Mapper 0x8C013360 (r4 on, r5 p): for native slot i 0..10 with on & PHYS[stick][i] (0x8C0173B0,
44 B per type: pad X Y B A L R, stick X Y Z A B C, then START, dirs): action |= ACT[cfg[p][i]] (ACT 0x8C017384:
L 0x10 M 0x20 H 0x40 S 0x80 taunt 0x100 LMH 0x270 START 0x1000 dirs 1 2 4 8). cfg = save +0x24 + 11p (0x8C08E1B4).
Extra slots (3 per player, save +0x3A + 3p, zero padding before the +0x40 long, saved with the 0x140 block):
pad C Z D, stick L R D; value row + 1, 0 = none. A native slot with no row holds 33: ACT[33] = port table 0x8C017408[0]
= 0, so the original native loop needs no change. MX (mapper tail 0x8C0133B8) adds the extra slots.
Assignment (swap rule): the button pressed on a row takes the row; the button that had it gets the pressed button's old
row (none if it was a free extra). SWX/FIND serve both screens:
- OPTION BUTTON CONFIG (91_MENU): draw 0x8C144024 -> MDR (exit 0x8C1440A2), input 0x8C144140 -> MSW (exit 0x8C1441E6);
  menu presses 0x8C14BCEC + 4p, stick flag byte 0x8C14BD03 + 4p bit 64 (set = stick).
- pause BUTTON CONFIG (97_DASH): draw 0x8C1459A2 -> DDR (exit 0x8C1459DC), input P1 0x8C146500 -> DSW1 (exit
  0x8C14656C), P2 0x8C1465D8 -> DSW2 (exit 0x8C146666).
"""
import re
import jpatch as J
import make_v2 as V2, make_v3 as V3, make_v4 as V4, make_v5 as V5, make_v6 as V6

VERSION = 7
F1, FM, FD = '1ST_READ.BIN', '91_MENU.BIN', '97_DASH.BIN'

def letters(s): return ''.join('    .byte 0x%02X, 0\n' % ord(c) for c in s)

SRC_B = r'''
; ======== v7: mapper tail: + extra buttons (r4 on, r5 p, r10 ACT, r14 actions, @r15 isStick)
MX:
    mov.l @r15,r6
    mov #12,r1
    mul.l r1,r6
    sts macl,r6
    mov.l x7_XPH,r1
    add r1,r6
    mov r5,r7
    add r7,r7
    add r5,r7
    mov.l x7_EX,r1
    add r1,r7
    mov #3,r2
x7_l:
    mov.l @r6+,r1
    tst r4,r1
    bt x7_n
    mov.b @r7,r0
    add #-1,r0
    mov #11,r1
    cmp/hs r1,r0
    bt x7_n
    shll2 r0
    mov.l @(r0,r10),r1
    or r1,r14
x7_n:
    add #1,r7
    dt r2
    bf x7_l
    mov r14,r0
    add #4,r15
    mov.l @r15+,r10
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
    .align 4
x7_XPH: .long XPH
x7_EX:  .long 0x8C08E1CA
XPH:    .long 0x1, 0x100, 0x800, 0x20000, 0x10000, 0x800
LET:
''' + letters('XYBALRCZD') + letters('XYZABCLRD') + '    .align 4\n'

SRC_C = r'''
; ======== v7: BUTTON CONFIG over 9 slots (6 native cfg +0x24, 3 extra +0x3A); none: native 33, extra 0
SWX:            ; r4 presses, r5 p, r6 isStick, r7 row -> r0 = 1 if a config button was pressed
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l r10,@-r15
    mov.l r11,@-r15
    mov.l r12,@-r15
    mov.l r13,@-r15
    sts.l pr,@-r15
    bsr s7_set
    mov r7,r13
    mov #0,r12
s7_f:
    mov r12,r0
    mov #6,r1
    cmp/hs r1,r0
    bt s7_fx
    shll2 r0
    bra s7_ft
    mov.l @(r0,r10),r0
s7_fx:
    add #-6,r0
    shll2 r0
    mov.l @(r0,r11),r0
s7_ft:
    tst r4,r0
    bf s7_got
    add #1,r12
    mov #9,r0
    cmp/hs r0,r12
    bf s7_f
    bra s7_ret
    mov #0,r0
s7_got:
    bsr s7_get
    mov r12,r3
    mov r0,r7
    cmp/eq r13,r7
    bt s7_ok
    mov #0,r3
s7_h:
    cmp/eq r12,r3
    bt s7_hn
    bsr s7_get
    nop
    cmp/eq r13,r0
    bf s7_hn
    bsr s7_put
    mov r7,r0
    bra s7_hd
    nop
s7_hn:
    add #1,r3
    mov #9,r0
    cmp/hs r0,r3
    bf s7_h
s7_hd:
    mov r12,r3
    bsr s7_put
    mov r13,r0
s7_ok:
    mov #1,r0
s7_ret:
    lds.l @r15+,pr
    mov.l @r15+,r13
    mov.l @r15+,r12
    mov.l @r15+,r11
    mov.l @r15+,r10
    mov.l @r15+,r9
    rts
    mov.l @r15+,r8

FIND:           ; r5 p, r6 isStick, r7 row -> r0 = letter string of the row's button, 0 = none
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l r10,@-r15
    mov.l r11,@-r15
    mov.l r12,@-r15
    mov.l r13,@-r15
    sts.l pr,@-r15
    bsr s7_set
    mov r7,r13
    mov #0,r3
f7_l:
    bsr s7_get
    nop
    cmp/eq r13,r0
    bt f7_got
    add #1,r3
    mov #9,r0
    cmp/hs r0,r3
    bf f7_l
    bra s7_ret
    mov #0,r0
f7_got:
    mov #18,r0
    mul.l r0,r6
    sts macl,r0
    add r3,r0
    add r3,r0
    mov.l s7_LET,r1
    bra s7_ret
    add r1,r0

s7_set:         ; r8 cfg[p], r9 extra[p], r10 native PHYS[stick], r11 XPH[stick]
    mov #11,r0
    mul.l r0,r5
    sts macl,r8
    mov.l s7_CFG,r0
    add r0,r8
    mov r5,r9
    add r9,r9
    add r5,r9
    mov.l s7_EX,r0
    add r0,r9
    mov #44,r0
    mul.l r0,r6
    sts macl,r10
    mov.l s7_PH,r0
    add r0,r10
    mov #12,r0
    mul.l r0,r6
    sts macl,r11
    mov.l s7_XPH,r0
    rts
    add r0,r11

s7_get:         ; r3 slot -> r0 row or -1
    mov #6,r2
    cmp/hs r2,r3
    bt s7_gx
    mov r8,r1
    add r3,r1
    mov.b @r1,r0
    cmp/eq #33,r0
    bf s7_gr
    mov #-1,r0
s7_gr:
    rts
    nop
s7_gx:
    mov r9,r1
    add r3,r1
    add #-6,r1
    mov.b @r1,r0
    rts
    add #-1,r0

s7_put:         ; r3 slot, r0 row or -1
    mov #6,r2
    cmp/hs r2,r3
    bt s7_px
    cmp/eq #-1,r0
    bf s7_pn
    mov #33,r0
s7_pn:
    mov r8,r1
    add r3,r1
    rts
    mov.b r0,@r1
s7_px:
    mov r9,r1
    add r3,r1
    add #-6,r1
    add #1,r0
    rts
    mov.b r0,@r1
    .align 4
s7_CFG: .long 0x8C08E1B4
s7_EX:  .long 0x8C08E1CA
s7_PH:  .long 0x8C0173B0
s7_XPH: .long XPH
s7_LET: .long LET
'''

SRC_D = r'''
; ======== v7: BUTTON CONFIG hooks (OPTION in 91_MENU, pause in 97_DASH)
MDR:            ; OPTION draw: r9 p, r14 row, @(4,r15) 0x8C14BD00 + 4p, @r15 y, @(8,r15) x, r8 text
    mov r9,r5
    mov.l @(4,r15),r0
    mov.b @(3,r0),r0
    tst #64,r0
    movt r6
    mov #1,r0
    xor r0,r6
    mov.l k7_FIND,r0
    jsr @r0
    mov r14,r7
    tst r0,r0
    bt k7_mdx
    mov r0,r6
    mov.l @r15,r5
    jsr @r8
    mov.l @(8,r15),r4
k7_mdx:
    mov.l k7_MDRET,r0
    jmp @r0
    nop
MSW:            ; OPTION input: r14 4p, r11 cursors
    mov.l k7_MPR,r0
    mov.l @(r0,r14),r4
    mov.l k7_MSUP,r0
    mov.b @(r0,r14),r0
    tst #64,r0
    movt r6
    mov #1,r0
    xor r0,r6
    mov r14,r5
    shlr2 r5
    mov r14,r0
    mov.l @(r0,r11),r7
    mov.l k7_SWX,r0
    jsr @r0
    nop
    tst r0,r0
    bt k7_msx
    mov.l k7_MSND,r1
    mov.w k7_16B,r4
    jsr @r1
    nop
k7_msx:
    mov.l k7_MSRET,r0
    jmp @r0
    nop
DDR:            ; pause draw: r12 p, r14 row, @(4,r15) G + 56p, r11 y, @r15 x, r8 text
    mov r12,r5
    mov.l @(4,r15),r0
    mov.l @(4,r0),r6
    mov.l k7_FIND,r0
    jsr @r0
    mov r14,r7
    tst r0,r0
    bt k7_ddx
    mov r0,r6
    mov r11,r5
    jsr @r8
    mov.l @r15,r4
k7_ddx:
    mov.l k7_DDRET,r0
    jmp @r0
    nop
DSW1:           ; pause input P1: r8 G, r14 state (+4 cursor P1, +8 P2), r10 sound(r4 0, r5 id), r13 id
    mov.l @(16,r8),r4
    mov.l @(4,r8),r6
    mov #0,r5
    bra k7_dsw
    mov.l @(4,r14),r7
DSW2:
    mov r8,r1
    add #56,r1
    mov.l @(16,r1),r4
    mov.l @(4,r1),r6
    mov #1,r5
    mov.l @(8,r14),r7
k7_dsw:
    sts.l pr,@-r15
    mov.l r5,@-r15
    mov.l k7_SWX,r0
    jsr @r0
    nop
    tst r0,r0
    bt k7_dsx
    mov r13,r5
    jsr @r10
    mov #0,r4
k7_dsx:
    mov.l @r15+,r5
    lds.l @r15+,pr
    tst r5,r5
    bf k7_ds2
    mov.l k7_D1RET,r0
    jmp @r0
    nop
k7_ds2:
    mov.l k7_D2RET,r0
    jmp @r0
    nop
k7_16B: .word 0x16B
    .align 4
k7_FIND:  .long FIND
k7_SWX:   .long SWX
k7_MDRET: .long 0x8C1440A2
k7_MPR:   .long 0x8C14BCEC
k7_MSUP:  .long 0x8C14BD03
k7_MSND:  .long 0x8C143A64
k7_MSRET: .long 0x8C1441E6
k7_DDRET: .long 0x8C1459DC
k7_D1RET: .long 0x8C14656C
k7_D2RET: .long 0x8C146666
'''

def jump(files, name, addr, target):
    """mov.l @(pool),r0 / jmp @r0 / nop (+ nop) / .long target, written over dead code at addr"""
    seq = [0xD001, 0x402B, 0x0009] + ([0x0009] if addr % 4 == 0 else [])
    for i, w in enumerate(seq):
        J.put16(files, name, addr + 2 * i, J.r16(files, name, addr + 2 * i), w)
    p = addr + 2 * len(seq); assert p % 4 == 0
    J.put32(files, name, p, J.r32(files, name, p), target)

def build(files):
    files, L = V6.build(files)
    LB = J.place(files, [SRC_B], J.CAVES[1])
    own = set(re.findall(r'^(\w+):', V2.SRC_B, re.M))
    ext = {k: v for k, v in L.items() if k not in own}
    ext.update(LB)
    LC = J.place(files, [V2.SRC_B, SRC_C], J.CAVES[2], ext)
    assert LC['TAW'] == L['TAW']
    LBC = dict(LB); LBC.update({k: LC[k] for k in ('SWX', 'FIND')})
    LD = J.place(files, [V3.SRC, V4.src(V6.ROWS6, hide=128), V5.SRC, V6.SRC, SRC_D], J.CAVES[3], LBC)
    for k in ('UNLK', 'TXTW', 'HCW', 'CURW'): assert LD[k] == L[k], k
    # same native PHYS tables in all three files (first 6 slots), letters as in the original screens
    for t in (0, 1):
        n1 = [J.r32(files, F1, 0x8C0173B0 + 44 * t + 4 * i) for i in range(6)]
        assert n1 == [J.r32(files, FM, 0x8C14AFB8 + 44 * t + 4 * i) for i in range(6)]
        assert n1 == [J.r32(files, FD, 0x8C327AF0 + 24 * t + 4 * i) for i in range(6)]
    assert J.r32(files, F1, 0x8C017384 + 4 * 33) == 0          # ACT[33] = 0: 'no action' native slot
    jump(files, F1, 0x8C0133B8, LB['MX'])
    jump(files, FM, 0x8C144024, LD['MDR'])
    jump(files, FM, 0x8C144140, LD['MSW'])
    jump(files, FD, 0x8C1459A2, LD['DDR'])
    jump(files, FD, 0x8C146500, LD['DSW1'])
    jump(files, FD, 0x8C1465D8, LD['DSW2'])
    for d in (LB, LC, LD): L.update(d)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

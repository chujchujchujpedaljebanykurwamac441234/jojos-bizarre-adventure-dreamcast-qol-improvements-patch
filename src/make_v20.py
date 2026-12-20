"""
JoJo HFTF v20 = v19 + BUTTON CONFIG: hold RIGHT 1 s (60 frames) on a row clears that row's button (like SF3).

All config screens (OPTION in 91_MENU, pause + char select page in 97_DASH) call v7 SWX through the pool k7_SWX
(1ST_READ cave D) with r4 new presses, r5 player/port, r6 isStick, r7 row. The pool now points to SWXC (new cave G,
0x8C0329C0..0x8C032A72, unreferenced library chunk: re/deadscan.py + re/jrefs.py 0 refs): RIGHT held on the raw pad
(0x8C08F750 + 56p, +8; the v8 analog stick and the keyboard arrows feed it too) counts CNT[p]; not held -> 0; at
exactly 60 every slot (6 native + 3 extra) holding this row is set to 'none' (s7_put -1) and r0 = 1 (move sound);
otherwise SWX runs as before. A cleared row shows no letter (v7 FIND returns 0) and the action has no button.
"""
import jpatch as J
import make_v19 as V19

VERSION = 20
F1 = '1ST_READ.BIN'
CAVE_G = (0x8C0329C0, 0x8C032A72)

SRC = r'''
SWXC:
    mov #56,r0
    mul.l r0,r5
    sts macl,r1
    mov.l c_G,r0
    add r0,r1
    mov.l @(8,r1),r0
    mov.l c_CNT,r2
    add r5,r2
    tst #0x80,r0
    bt c_zero
    mov.b @r2,r0
    add #1,r0
    mov.b r0,@r2
    cmp/eq #60,r0
    bt c_clr
c_sw:
    mov.l c_SWX,r0
    jmp @r0
    nop
c_zero:
    mov #0,r0
    bra c_sw
    mov.b r0,@r2
c_clr:
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l r10,@-r15
    mov.l r11,@-r15
    mov.l r12,@-r15
    sts.l pr,@-r15
    mov r7,r12
    mov.l c_SET,r0
    jsr @r0
    nop
    mov #0,r3
c_l:
    mov.l c_GET,r0
    jsr @r0
    nop
    cmp/eq r12,r0
    bf c_n
    mov.l c_PUT,r1
    jsr @r1
    mov #-1,r0
c_n:
    add #1,r3
    mov #9,r0
    cmp/hs r0,r3
    bf c_l
    lds.l @r15+,pr
    mov.l @r15+,r12
    mov.l @r15+,r11
    mov.l @r15+,r10
    mov.l @r15+,r9
    mov.l @r15+,r8
    rts
    mov #1,r0
    .align 4
c_G:   .long 0x8C08F750
c_CNT: .long CNT
c_SWX: .long SWX
c_SET: .long s7_set
c_GET: .long s7_get
c_PUT: .long s7_put
CNT:   .long 0
'''

def build(files):
    files, L = V19.build(files)
    for k in ('SWX', 's7_set', 's7_get', 's7_put', 'k7_SWX'): assert k in L, k
    LG = J.place(files, [SRC], CAVE_G, {k: L[k] for k in ('SWX', 's7_set', 's7_get', 's7_put')})
    J.put32(files, F1, L['k7_SWX'], L['SWX'], LG['SWXC'])
    L.update(LG)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

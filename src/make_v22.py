"""
JoJo HFTF v22 = v21 + keyboard: own key map + keyboard BUTTON CONFIG like SF3 (RAM only; VMU save = next version).

KMAP[p][10] (p = game port 0/1): HID key for rows L.ATTACK M.ATTACK H.ATTACK STAND TAUNT L+M+H UP DOWN LEFT RIGHT
(default U I O J K L / W S A D). Enter / keypad Enter / Esc / Backspace are never assignable.

- ANAWK (replaces v9 ANAW9 on the 'get record' pool 0x8C013550): a keyboard port gets a pad record (id 0x000F06FE)
  whose bits behave like the DEFAULT pad, for menus: row keys -> X Y B A L R / dirs, arrows always dirs, Enter =
  START, Esc = B (back). While a keyboard BUTTON CONFIG column of that player is active (KCS[p] within 2 frames):
  Enter gives nothing (it starts an assignment), Esc = START (exit), and nothing while waiting for a key.
  KF[p] = keyboard flag (re-evaluated every frame: hot-swap), KK[p] = held keys. Pads: v8 analog step (ANA9).
- MAPK (mapper entry 0x8C013360, only caller 0x8C013506): keyboard player -> action word straight from KMAP
  (L 10 M 20 H 40 S 80 T 100 LMH 270, UP 1 DOWN 2 LEFT 4 RIGHT 8; arrows not in the map = dirs, Enter = START 1000;
  SOCD: left+right neutral, up+down up). Pad players: original mapper.
- Keyboard column in BUTTON CONFIG (OPTION 91_MENU, pause/char-select 97_DASH): 10 rows at y 80+12r (labels x
  80/208, keys x +80); input KIN: UP/DOWN move, Enter = wait ('KEY?' blinks), next key assigned (swap with the row
  that had it), Esc/Backspace cancel the wait; Backspace on a row clears it; Esc = exit (via START above).
  Hooks: DASH draw 0x8C14590A (per-player loop), DASH input P1 0x8C146494 / P2 0x8C14656C, MENU draw 0x8C143FCC,
  MENU input 0x8C1440B8.
Code is split over unreferenced 1ST_READ chunks (re/deadscan.py + re/jrefs.py: 0 refs, checked at build).
"""
import os, re, sys
import jpatch as J
import make_v8 as V8, make_v21 as V21
from make_v7 import jump
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 're'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from sh4asm import assemble

VERSION = 22
F1, FM, FD = '1ST_READ.BIN', '91_MENU.BIN', '97_DASH.BIN'
DEBUG_P2KB = os.environ.get('JDBG') == '1'
MENU_KEYS = False                               # v26: Enter/Esc by module (set by make_v26)      # Deecy draw test: a pad on port 1 is shown as a keyboard column

CHUNKS = [(0x8C03F9C0, 0x8C03FA72),   # v9 ANAW9 (freed here)
          (0x8C01AD80, 0x8C01AE2C), (0x8C01B480, 0x8C01B526), (0x8C02E5E0, 0x8C02E67C), (0x8C032720, 0x8C0327B6),
          (0x8C02B764, 0x8C02B7F8), (0x8C01AE48, 0x8C01AED8), (0x8C02B474, 0x8C02B500), (0x8C02B858, 0x8C02B8E0),
          (0x8C046CD8, 0x8C046D5E), (0x8C02B564, 0x8C02B5EA), (0x8C036C84, 0x8C036D6A), (0x8C02B648, 0x8C02B6C6),
          (0x8C014128, 0x8C0141A6), (0x8C035800, 0x8C03587C), (0x8C02B404, 0x8C02B472), (0x8C03F8F4, 0x8C03F960),
          (0x8C01DB7A, 0x8C01DC2E), (0x8C033058, 0x8C0330C2), (0x8C02A728, 0x8C02A792), (0x8C0248D6, 0x8C024942),
          (0x8C030490, 0x8C0304F8)]

if DEBUG_P2KB: CHUNKS.append((0x8C02BAB8, 0x8C02BB22))

DEFAULT = [0x18, 0x0C, 0x12, 0x0D, 0x0E, 0x0F, 0x1A, 0x16, 0x04, 0x07]     # U I O J K L W S A D

# KV: +0 KF[4] +4 KW[4] +8 KEL[4] (Esc latch) +16 KFR +20 KCS[4] +36 KK[4][8] +68 KPV[2][8] +84 KMAP[2][10] +104 KNB[8]
P_DATA = r'''
KV:
    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .long 0, 0, 0, 0, 0
    .long 0, 0, 0, 0, 0, 0, 0, 0
    .long 0, 0, 0, 0
''' + '    .byte ' + ', '.join('0x%02X' % k for k in DEFAULT * 2) + r'''
KNB:
    .long 0, 0
ARB:  .long 0x80, 0x40, 0x20, 0x10
ARD:  .long 8, 4, 2, 1
'''

P_TAB = r'''
RAWB: .long 0x400, 0x200, 0x2, 0x4, 0x20000, 0x10000, 0x10, 0x20, 0x40, 0x80
ACTK: .long 0x10, 0x20, 0x40, 0x80, 0x100, 0x270, 1, 2, 4, 8
'''

P_ANA1 = r'''
ANAWK:
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    sts.l pr,@-r15
    mov r4,r14
    mov.l a_GET,r0
    jsr @r0
    nop
    mov r0,r13
    mov #0,r12
    mov r14,r2
a_p:
    mov #6,r3
    cmp/hs r3,r2
    bf a_pd
    sub r3,r2
    bra a_p
    add #1,r12
a_pd:
    mov.l a_KV,r11
    tst r12,r12
    bf a_nf
    mov.l @(16,r11),r0
    add #1,r0
    mov.l r0,@(16,r11)
a_nf:
    mov #2,r0
    cmp/hs r0,r12
    bt a_ret
    mov r11,r0
    add r12,r0
    mov #0,r1
    mov.b r1,@r0
    mov.l @(4,r13),r0
    tst r0,r0
    bf a_ana
    mov r14,r2
    add r2,r2
    add r14,r2
    shll2 r2
    shll r2
    mov.l a_ST,r0
    add r0,r2
    mov.b @(2,r2),r0
    tst r0,r0
    bf a_ret
    mov.b @(4,r2),r0
    cmp/eq #8,r0
    bf a_ret
    mov.l @(8,r2),r2
    mov.l @(4,r2),r0
    mov.l a_F40,r1
    cmp/eq r1,r0
    bf a_ret
    add #10,r2
    mov.l a_A2,r0
    jmp @r0
    nop
a_ana:
%(DBG)s
    mov r13,r7
    lds.l @r15+,pr
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    mov.l a_ANA,r0
    jmp @r0
    mov.l @r15+,r14
a_ret:
    mov r13,r0
KRET:
    lds.l @r15+,pr
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
    .align 4
a_GET: .long 0x8C01B8A4
a_KV:  .long KV
a_ST:  .long 0x8C09CB8C
a_F40: .long 0x40000000
a_A2:  .long ANA2
a_ANA: .long ANA9
'''
DBG_SRC = r'''
    mov #1,r0
    cmp/eq r0,r12
    bf a_dbg
    mov r11,r1
    add r12,r1
    mov.b r0,@r1
    mov.b r0,@(4,r1)
a_dbg:
'''

P_ANA2 = r'''
ANA2:               ; r2 key list, r11 KV, r12 p, r13 record
    mov r11,r0
    add r12,r0
    mov #1,r1
    mov.b r1,@r0
    mov r12,r3
    shll2 r3
    shll r3
    add r11,r3
    add #36,r3
    mov #6,r1
b_c:
    mov.b @r2+,r0
    mov.b r0,@r3
    dt r1
    bf/s b_c
    add #1,r3
    add #-6,r3
    mov.l @(16,r11),r1
    mov r12,r0
    shll2 r0
    add #20,r0
    mov.l @(r0,r11),r0
    sub r0,r1
    mov #3,r0
    cmp/hs r0,r1
    movt r14
    mov r11,r0
    add #4,r0
    add r12,r0
    mov.b @r0,r2
%(MOD)s    mov #0,r5
    mov #6,r6
    mov.l b_ANA3,r0
    jmp @r0
    nop
    .align 4
b_ANA3: .long ANA3
%(MODP)s'''

P_ANA3 = r'''
ANA3:               ; r3 KK[p], r5 bits, r6 count, r14 1 = no config, r2 KW[p], r11 KV, r12 p, r13 record
    mov.b @r3+,r4
    extu.b r4,r4
    tst r4,r4
    bt c_n
    mov r4,r0
    cmp/eq #0x28,r0
    bt c_ent
    cmp/eq #0x58,r0
    bt c_ent
    cmp/eq #0x29,r0
    bt c_esc
    mov r12,r7
    shll2 r7
    add r12,r7
    add r7,r7
    add r11,r7
    add #84,r7
    mov #0,r1
c_k:
    mov.b @r7+,r0
    extu.b r0,r0
    cmp/eq r4,r0
    bt c_row
    add #1,r1
    mov #10,r0
    cmp/hs r0,r1
    bf c_k
    mov r4,r0
    add #-0x4F,r0
    mov #4,r1
    cmp/hs r1,r0
    bt c_n
    mov.l c_ARB,r1
    shll2 r0
    mov.l @(r0,r1),r0
    bra c_n
    or r0,r5
c_row:
    mov r1,r0
    shll2 r0
    mov.l c_RAWB,r1
    mov.l @(r0,r1),r0
    bra c_n
    or r0,r5
c_ent:
    tst r14,r14
    bt c_n
%(ENT)s
c_esc:               ; latch KEL[p] (KV+8+p): 0 free, 1 held = nothing, 2 held = START (config exit)
    mov #1,r0
    rotr r0
    or r0,r5
    mov r11,r7
    add r12,r7
    mov.b @(8,r7),r0
    tst r14,r14
    bf c_nc
    tst r0,r0
    bf c_lt
    mov #1,r0
    tst r2,r2
    bf c_set
    mov #2,r0
c_set:
    mov.b r0,@(8,r7)
c_lt:
    cmp/eq #2,r0
    bf c_n
    mov #8,r0
    bra c_n
    or r0,r5
c_nc:
    tst r0,r0
    bf c_n
%(ESC)s
c_n:
    dt r6
    bf ANA3
    mov.l c_ANA4,r0
    jmp @r0
    nop
    .align 4
c_ARB:  .long ARB
c_RAWB: .long RAWB
c_ANA4: .long ANA4
'''

P_ANA4 = r'''
ANA4:               ; Esc latch release, SOCD, write the record (r5 bits, bit 31 = Esc held; r11 KV, r12 p, r13 record)
    cmp/pz r5
    bf e_0
    mov r11,r1
    add r12,r1
    mov #0,r0
    mov.b r0,@(8,r1)
e_0:
    shll r5
    shlr r5
    mov #-64,r1
    extu.b r1,r1
    mov r5,r0
    and r1,r0
    cmp/eq r1,r0
    bf e_2
    not r1,r1
    and r1,r5
e_2:
    mov r5,r0
    and #0x30,r0
    cmp/eq #0x30,r0
    bf e_3
    mov #-33,r1
    and r1,r5
e_3:
    mov.l e_ID,r1
    mov.l r1,@r13
    mov.l r1,@(4,r13)
    mov.l r5,@(8,r13)
    not r5,r5
    mov.l r5,@(12,r13)
    mov r13,r0
    mov.l e_RET,r1
    jmp @r1
    nop
    .align 4
e_ID:  .long 0x000F06FE
e_RET: .long KRET
'''

P_MAP = r'''
MAPK:               ; mapper entry: r4 raw held (masked), r5 p -> r0 action word
    mov #2,r0
    cmp/hs r0,r5
    bt m_orig
    mov.l m_KV,r1
    mov r1,r0
    add r5,r0
    mov.b @r0,r0
    tst r0,r0
    bt m_orig
    mov r5,r3
    shll2 r3
    shll r3
    add r1,r3
    add #36,r3
    mov r5,r7
    shll2 r7
    add r5,r7
    add r7,r7
    add r1,r7
    add #84,r7
    mov #0,r5
    mov #6,r6
    mov.l m_MAP2,r0
    jmp @r0
    nop
m_orig:
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r10,@-r15
    add #-4,r15
    mov #56,r2
    mov.l m_BACK,r0
    jmp @r0
    nop
    .align 4
m_KV:   .long KV
m_MAP2: .long MAP2
m_BACK: .long 0x8C01336C
'''

P_MAP2 = r'''
MAP2:               ; r3 KK[p], r7 KMAP[p], r4 raw held (game mask applied), r5 result, r6 count
    mov.b @r3+,r2
    extu.b r2,r2
    tst r2,r2
    bt n_n
    mov r2,r0
    cmp/eq #0x28,r0
    bt n_st
    cmp/eq #0x58,r0
    bt n_st
    mov #0,r1
n_k:
    mov r1,r0
    mov.b @(r0,r7),r0
    extu.b r0,r0
    cmp/eq r2,r0
    bt n_row
    add #1,r1
    mov #10,r0
    cmp/hs r0,r1
    bf n_k
    mov r2,r0
    add #-0x4F,r0
    mov #4,r1
    cmp/hs r1,r0
    bt n_n
    shll2 r0
    mov.l n_ARB,r2
    mov.l @(r0,r2),r2
    tst r4,r2
    bt n_n
    mov.l n_ARD,r2
    mov.l @(r0,r2),r2
    bra n_n
    or r2,r5
n_row:
    mov r1,r0
    shll2 r0
    mov.l n_RAWB,r2
    mov.l @(r0,r2),r2
    tst r4,r2
    bt n_n
    mov.l n_ACTK,r2
    mov.l @(r0,r2),r2
    bra n_n
    or r2,r5
n_st:
    mov r4,r0
    tst #8,r0
    bt n_n
    mov.w n_1000,r0
    or r0,r5
n_n:
    dt r6
    bf MAP2
    mov r5,r0
    and #12,r0
    cmp/eq #12,r0
    bf n_2
    mov #-13,r1
    and r1,r5
n_2:
    mov r5,r0
    and #3,r0
    cmp/eq #3,r0
    bf n_3
    mov #-3,r1
    and r1,r5
n_3:
    rts
    mov r5,r0
n_1000: .word 0x1000
    .align 4
n_ARB:  .long ARB
n_ARD:  .long ARD
n_RAWB: .long RAWB
n_ACTK: .long ACTK
'''

P_KIN = r'''
KIN:                ; r4 p, r5 cursor ptr (long) -> r0 1 = play the move sound
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    sts.l pr,@-r15
    mov.l i_KV,r14
    mov r4,r12
    mov r5,r13
    mov r14,r11
    add #4,r11
    add r12,r11
    mov.l @(16,r14),r1
    mov r12,r0
    shll2 r0
    add #20,r0
    mov.l @(r0,r14),r2
    mov.l r1,@(r0,r14)
    sub r2,r1
    mov #3,r2
    cmp/hs r2,r1
    mov.l i_NEW,r0
    jsr @r0
    movt r6
    tst r6,r6
    bt i_cont
    mov #0,r0
    bra i_r0
    mov.b r0,@r11
i_cont:
    mov r0,r6
    mov.b @r11,r0
    tst r0,r0
    bt i_norm
    mov.l i_WAIT,r0
    jmp @r0
    nop
i_norm:
    mov.l i_NORM,r0
    jmp @r0
    nop
KIN_R1:
i_r1:
    bra i_out
    mov #1,r0
KIN_R0:
i_r0:
    mov #0,r0
i_out:
    lds.l @r15+,pr
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
    .align 4
i_KV:   .long KV
i_NEW:  .long KNEW
i_WAIT: .long KWAIT
i_NORM: .long KNORM
'''

P_KNORM = r'''
KNORM:              ; KIN, not waiting: r6 new key, r11 &KW[p], r12 p, r13 cursor ptr, r14 KV
    mov #56,r0
    mul.l r0,r12
    sts macl,r1
    mov.l o_G,r0
    add r0,r1
    mov.l @(16,r1),r0
    mov.l @r13,r1
    tst #16,r0
    bf o_up
    tst #32,r0
    bf o_dn
    mov r6,r0
    cmp/eq #0x28,r0
    bt o_wt
    cmp/eq #0x58,r0
    bt o_wt
    cmp/eq #0x2A,r0
    bf o_r0
    mov.l o_MAP,r0
    jsr @r0
    nop
    add r1,r7
    mov #0,r0
    bra o_r1
    mov.b r0,@r7
o_wt:
    mov #1,r0
    bra o_r1
    mov.b r0,@r11
o_up:
    tst r1,r1
    bt o_r0
    bra o_set
    add #-1,r1
o_dn:
    mov #9,r0
    cmp/hs r0,r1
    bt o_r0
    add #1,r1
o_set:
    mov.l r1,@r13
o_r1:
    mov.l o_R1,r0
    jmp @r0
    nop
o_r0:
    mov.l o_R0,r0
    jmp @r0
    nop
    .align 4
o_G:   .long 0x8C08F750
o_MAP: .long KMAPP
o_R1:  .long KIN_R1
o_R0:  .long KIN_R0
'''

P_KWAIT = r'''
KWAIT:              ; waiting for a key: r6 new key, r11 &KW[p], r12 p, r13 cursor ptr, r14 KV
    tst r6,r6
    bt w_r0
    mov r6,r0
    cmp/eq #0x29,r0
    bt w_cancel
    cmp/eq #0x2A,r0
    bt w_cancel
    cmp/eq #0x28,r0
    bt w_r0
    cmp/eq #0x58,r0
    bt w_r0
    mov.l w_MAP,r0
    jsr @r0
    nop
    mov.l @r13,r1
    mov r7,r2
    add r1,r2
    mov.b @r2,r3
    mov #10,r4
w_sw:
    mov.b @r7,r0
    extu.b r0,r0
    cmp/eq r6,r0
    bf w_sw2
    mov.b r3,@r7
w_sw2:
    dt r4
    bf/s w_sw
    add #1,r7
    mov.b r6,@r2
w_cancel:
    mov #0,r0
    mov.b r0,@r11
    mov.l w_R1,r0
    jmp @r0
    nop
w_r0:
    mov.l w_R0,r0
    jmp @r0
    nop
    .align 4
w_MAP: .long KMAPP
w_R1:  .long KIN_R1
w_R0:  .long KIN_R0
'''

P_KHLP = r'''
KMAPP:              ; r12 p, r14 KV -> r7 KMAP[p]
    mov r12,r7
    shll2 r7
    add r12,r7
    add r7,r7
    add r14,r7
    rts
    add #84,r7
KNEW:               ; r12 p, r14 KV -> r0 first key of KK[p] not in KPV[p] (0 none); then KPV[p] = KK[p]
    mov r12,r2
    shll2 r2
    shll r2
    add r14,r2
    mov r2,r3
    add #36,r2
    add #68,r3
    mov #0,r7
    mov #6,r4
h_l:
    mov.b @r2+,r1
    extu.b r1,r1
    tst r1,r1
    bt h_n
    tst r7,r7
    bf h_n
    mov #0,r0
h_s:
    mov.b @(r0,r3),r5
    extu.b r5,r5
    cmp/eq r1,r5
    bt h_n
    add #1,r0
    cmp/eq #6,r0
    bf h_s
    mov r1,r7
h_n:
    dt r4
    bf h_l
    add #-6,r2
    mov #6,r4
h_c:
    mov.b @r2+,r0
    mov.b r0,@r3
    dt r4
    bf/s h_c
    add #1,r3
    rts
    mov r7,r0
'''

P_KDR = r'''
KDR:                ; r4 p, r5 cursor: draws the keyboard column (10 rows)
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    mov.l r10,@-r15
    mov.l r9,@-r15
    mov.l r8,@-r15
    sts.l pr,@-r15
    mov r4,r14
    mov r5,r13
    mov #0,r12
    mov.l d_KV,r11
    mov r14,r10
    shll8 r10
    shlr r10
    add #80,r10
    mov r10,r9
    add #80,r9
    mov.l d_TXT,r8
d_l:
    cmp/eq r12,r13
    bf d_dim
    mov #37,r4
    bra d_pal
    mov #-1,r5
d_dim:
    mov #39,r4
    mov.l d_DIM,r5
d_pal:
    mov.l d_PAL,r0
    jsr @r0
    nop
    mov.l d_Y,r0
    jsr @r0
    nop
    mov r12,r0
    shll2 r0
    mov.l d_LBL,r1
    mov.l @(r0,r1),r6
    jsr @r8
    mov r10,r4
    mov.l d_VAL,r0
    jsr @r0
    nop
    add #1,r12
    mov #10,r0
    cmp/hs r0,r12
    bf d_l
    lds.l @r15+,pr
    mov.l @r15+,r8
    mov.l @r15+,r9
    mov.l @r15+,r10
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
    .align 4
d_KV:  .long KV
d_TXT: .long 0x8C012260
d_PAL: .long 0x8C0120AE
d_DIM: .long 0xFF7F7F7F
d_Y:   .long KDY
d_LBL: .long KLBL
d_VAL: .long KDV
'''

P_KDV = r'''
KDY:                ; r12 row -> r5 y = 80 + 12 row
    mov r12,r5
    shll2 r5
    mov r5,r0
    add r5,r5
    add r0,r5
    rts
    add #80,r5
KDV:                ; value of row r12 (r13 cursor, r14 p, r11 KV, r9 x, r8 text fn)
    sts.l pr,@-r15
    cmp/eq r12,r13
    bf v_name
    mov r11,r0
    add #4,r0
    add r14,r0
    mov.b @r0,r0
    tst r0,r0
    bt v_name
    mov.l @(16,r11),r0
    tst #16,r0
    bt v_x
    mov.l v_WAIT,r6
    bra v_draw
    nop
v_name:
    mov r14,r0
    shll2 r0
    add r14,r0
    add r0,r0
    add r12,r0
    add #84,r0
    mov.b @(r0,r11),r4
    mov.l v_NAME,r0
    jsr @r0
    extu.b r4,r4
    tst r0,r0
    bt v_x
    mov r0,r6
v_draw:
    bsr KDY
    nop
    jsr @r8
    mov r9,r4
v_x:
    lds.l @r15+,pr
    rts
    nop
    .align 4
v_WAIT: .long S_WAIT
v_NAME: .long KNAME
'''

def _fix_kname():
    return r'''
KNAME:              ; r4 HID code -> r0 name string (0 = none)
    tst r4,r4
    bt q_zero
    mov.l q_KNB,r1
    mov r4,r0
    add #-4,r0
    mov #26,r2
    cmp/hs r2,r0
    bt q_1
    bra q_one
    add #65,r0
q_1:
    add #-26,r0
    mov #10,r2
    cmp/hs r2,r0
    bf q_dig
    mov r4,r0
    add #-0x59,r0
    cmp/hs r2,r0
    bt q_3
    mov #75,r2
    mov.b r2,@r1
    add #1,r1
    mov #80,r2
    mov.b r2,@r1
    bra q_dig
    add #1,r1
q_dig:
    add #1,r0
    cmp/eq #10,r0
    bf q_d9
    mov #0,r0
q_d9:
    add #48,r0
q_one:
    mov.b r0,@r1
    mov #0,r0
    mov.b r0,@(1,r1)
    mov.l q_KNB,r0
    rts
    nop
q_3:
    mov r4,r0
    add #-0x3A,r0
    mov #12,r2
    cmp/hs r2,r0
    bt q_4
    mov #70,r2
    mov.b r2,@r1
    add #1,r1
    mov #9,r2
    cmp/hs r2,r0
    bf q_d0
    mov #49,r2
    mov.b r2,@r1
    add #1,r1
    add #-10,r0
q_d0:
    bra q_d9
    add #1,r0
q_4:
    mov.l q_SCAN,r0
    jmp @r0
    nop
q_zero:
    rts
    mov #0,r0
    .align 4
q_KNB:  .long KNB
q_SCAN: .long KSCAN
'''

P_KSCAN = r'''
KSCAN:              ; r4 code: name tables T1 then T2 (code, text, 0 ... ; 0 end) -> r0 text (unknown: "KEY")
    sts.l pr,@-r15
    mov.l s_T1,r1
    bsr s_t
    nop
    tst r0,r0
    bf s_r
    mov.l s_T2,r1
    bsr s_t
    nop
    tst r0,r0
    bf s_r
    mov.l s_UNK,r0
s_r:
    lds.l @r15+,pr
    rts
    nop
s_t:
    mov.b @r1+,r0
    extu.b r0,r0
    tst r0,r0
    bt s_tz
    cmp/eq r4,r0
    bt s_tf
s_sk:
    mov.b @r1+,r0
    tst r0,r0
    bf s_sk
    bra s_t
    nop
s_tf:
    rts
    mov r1,r0
s_tz:
    rts
    mov #0,r0
    .align 4
s_T1:  .long KT1
s_T2:  .long KT2
s_UNK: .long S_UNK
'''

def table(entries):
    s = ''
    for code, name in entries:
        s += '    .byte 0x%02X\n    .ascii "%s"\n    .byte 0\n' % (code, name)
    return s + '    .byte 0\n'

T1 = [(0x2B, 'TAB'), (0x2C, 'SPACE'), (0x2D, 'MINUS'), (0x2E, 'EQUAL'), (0x2F, 'LBRKT'), (0x30, 'RBRKT'),
      (0x31, 'BSLSH'), (0x32, 'HASH'), (0x33, 'SEMI'), (0x34, 'QUOTE'), (0x35, 'GRAVE'), (0x36, 'COMMA'),
      (0x37, 'DOT'), (0x38, 'SLASH'), (0x39, 'CAPS'), (0x46, 'PRTSC'), (0x47, 'SCRLK'), (0x48, 'PAUSE')]
T2 = [(0x49, 'INS'), (0x4A, 'HOME'), (0x4B, 'PGUP'), (0x4C, 'DEL'), (0x4D, 'END'), (0x4E, 'PGDN'), (0x4F, 'RIGHT'),
      (0x50, 'LEFT'), (0x51, 'DOWN'), (0x52, 'UP'), (0x53, 'NUMLK'), (0x54, 'KPDIV'), (0x55, 'KPMUL'),
      (0x56, 'KPSUB'), (0x57, 'KPADD'), (0x63, 'KPDOT'), (0x64, 'BSLSH'), (0x87, 'RO'), (0x88, 'KANA'),
      (0x89, 'YEN'), (0x8A, 'XFER'), (0x8B, 'NFER')]
P_T1 = 'KT1:\n' + table(T1)
P_T2 = 'KT2:\n' + table(T2)

LABELS = ['L.ATTACK', 'M.ATTACK', 'H.ATTACK', 'STAND', 'TAUNT', 'L+M+H', 'UP', 'DOWN', 'LEFT', 'RIGHT']
P_LBL = ('KLBL:\n' + ''.join('    .long KL%d\n' % i for i in range(10)) +
         ''.join('KL%d: .ascii "%s"\n    .byte 0\n' % (i, s) for i, s in enumerate(LABELS)) +
         'S_WAIT: .ascii "KEY?"\n    .byte 0\nS_UNK: .ascii "KEY"\n    .byte 0\n    .align 4\n')

# ---- screen hooks
P_HDD = r'''
HDD:                ; DASH config draw, per-player loop top 0x8C14590A (r12 p, @(12,r15) P1 row, @(16,r15) P2 row)
    mov.l g_KV,r0
    add r12,r0
    mov.b @r0,r0
    tst r0,r0
    bf g_kb
    mov #11,r3
    mov r12,r4
    mul.l r3,r12
    mov #56,r2
    mov.l g_G,r1
    mov.l g_BACK,r0
    jmp @r0
    nop
g_kb:
    mov r12,r4
    tst r12,r12
    bt g_p1
    bra g_go
    mov.l @(16,r15),r5
g_p1:
    mov.l @(12,r15),r5
g_go:
    mov.l g_KDR,r0
    jsr @r0
    nop
    mov.l g_NEXT,r0
    jmp @r0
    nop
    .align 4
g_KV:   .long KV
g_G:    .long 0x8C08F750
g_BACK: .long 0x8C145914
g_KDR:  .long KDR
g_NEXT: .long 0x8C1459E2
'''

P_HMD = r'''
HMD:                ; MENU (OPTION) config draw, per-player loop top 0x8C143FCC (r9 p, r11 cursors, r13 0)
    mov.l j_KV,r0
    add r9,r0
    mov.b @r0,r0
    tst r0,r0
    bf j_kb
    mov.l j_BD00,r2
    mov r9,r4
    shll2 r4
    mov r9,r1
    add r4,r2
    mov r13,r14
    mov.l j_BACK,r0
    jmp @r0
    nop
j_kb:
    mov r9,r4
    mov r9,r0
    shll2 r0
    mov.l @(r0,r11),r5
    mov.l j_KDR,r0
    jsr @r0
    nop
    mov.l j_NEXT,r0
    jmp @r0
    nop
    .align 4
j_KV:   .long KV
j_BD00: .long 0x8C14BD00
j_BACK: .long 0x8C143FD8
j_KDR:  .long KDR
j_NEXT: .long 0x8C1440A8
'''

P_HDI = r'''
HDI1:               ; DASH config input, P1 block 0x8C146494 (r8 G, r14 state)
    mov r8,r4
    mov.l @(16,r4),r0
    mov.w t_16B,r13
    mov.l t_TAB,r9
    mov.l t_SND,r10
    mov #6,r12
    mov.l t_KV,r1
    mov.b @r1,r1
    tst r1,r1
    bf t_kb1
    mov.l @(4,r14),r1
    mov #5,r2
    cmp/gt r2,r1
    bf t_ok1
    mov.l r2,@(4,r14)
t_ok1:
    tst #32,r0
    mov.l t_B1,r1
    jmp @r1
    nop
t_kb1:
    mov #0,r4
    mov r14,r5
    mov.l t_KIN,r0
    jsr @r0
    add #4,r5
    tst r0,r0
    bt t_x1
    mov r13,r5
    jsr @r10
    mov #0,r4
t_x1:
    mov.l t_N1,r0
    jmp @r0
    nop
t_16B: .word 0x16B
    .align 4
t_TAB: .long 0x8C327AF0
t_SND: .long 0x8C1448CE
t_KV:  .long KV
t_B1:  .long 0x8C1464A0
t_KIN: .long KIN
t_N1:  .long 0x8C14656C
'''

def _hdi2():
    return r'''
HDI2:               ; DASH config input, P2 block 0x8C14656C
    mov.l u_KV,r1
    add #1,r1
    mov.b @r1,r1
    mov r8,r4
    add #56,r4
    mov.l @(16,r4),r0
    mov.w u_66B,r13
    tst r1,r1
    bf u_kb
    mov.l @(8,r14),r1
    mov #5,r2
    cmp/gt r2,r1
    bf u_ok
    mov.l r2,@(8,r14)
u_ok:
    tst #32,r0
    bt u_c0
    mov.l u_578,r1
    jmp @r1
    nop
u_c0:
    mov.l u_5C0,r1
    jmp @r1
    nop
u_kb:
    mov #1,r4
    mov r14,r5
    mov.l u_KIN,r0
    jsr @r0
    add #8,r5
    tst r0,r0
    bt u_x
    mov r13,r5
    jsr @r10
    mov #0,r4
u_x:
    mov.l u_N,r0
    jmp @r0
    nop
u_66B: .word 0x66B
    .align 4
u_KV:  .long KV
u_578: .long 0x8C146578
u_5C0: .long 0x8C1465C0
u_KIN: .long KIN
u_N:   .long 0x8C146666
'''

P_HMI = r'''
HMI:                ; MENU (OPTION) config input, per-player 0x8C1440B8 (@r15 p, r11 cursors)
    mov.l @r15,r14
    mov #32,r2
    mov.l k_BCEC,r0
    shll2 r14
    mov.l @r15,r1
    mov.l k_KV,r3
    add r1,r3
    mov.b @r3,r3
    tst r3,r3
    bf k_kb
    mov r11,r1
    add r14,r1
    mov.l @r1,r3
    mov #5,r4
    cmp/gt r4,r3
    bf k_ok
    mov.l r4,@r1
k_ok:
    mov.l @(r0,r14),r3
    tst r2,r3
    mov.l k_BACK,r1
    jmp @r1
    nop
k_kb:
    mov.l @r15,r4
    mov r11,r5
    mov.l k_KIN,r0
    jsr @r0
    add r14,r5
    tst r0,r0
    bt k_x
    mov.w k_16B,r4
    mov.l k_SND,r1
    jsr @r1
    nop
k_x:
    mov.l k_N,r0
    jmp @r0
    nop
k_16B: .word 0x16B
    .align 4
k_BCEC: .long 0x8C14BCEC
k_KV:   .long KV
k_BACK: .long 0x8C1440C4
k_KIN:  .long KIN
k_SND:  .long 0x8C143A64
k_N:    .long 0x8C1441E6
'''

MOD_SRC = r'''    mov.l b_MST,r0
    mov.l @r0,r0
    mov #1,r1
    cmp/eq #5,r0
    bf b_m1
    mov #0,r1
b_m1:
    cmp/eq #10,r0
    bf b_m2
    mov #0,r1
b_m2:
    tst r1,r1
    bf b_m3
    mov.l b_FLW,r0
    mov.b @r0,r0
    cmp/eq #12,r0
    bf b_m4
    mov #1,r1
b_m4:
    cmp/eq #3,r0
    bf b_m3
    mov #2,r1
b_m3:
    mov r1,r0
    mov.b r0,@(12,r11)
'''
# v26: 1ST_READ module state 0x8C08E188 5 / 10 = game (97_DASH), else the MENU module (OPTION, MEMORY CARD), and the
# TRAINING MENU (DASH flow state 0x8C41566E = 12): there Enter = A (confirm) and Esc = START (exit / continue);
# fight (flow 3, holds the pause menu): Enter = START + A; elsewhere in the game Enter = START; Esc = B there.
# KV+12: 0 game, 1 menu, 2 fight
ENT26 = r'''    mov.b @(12,r11),r0
    cmp/eq #1,r0
    bt c_em
    cmp/eq #2,r0
    mov #8,r0
    bf c_eo
    mov #12,r0
c_eo:
    bra c_n
    or r0,r5
c_em:
    mov #4,r0
    bra c_n
    or r0,r5'''
ESC26 = r'''    mov.b @(12,r11),r0
    cmp/eq #1,r0
    mov #2,r0
    bf c_eb
    mov #8,r0
c_eb:
    or r0,r5'''

def pieces():
    ana1 = P_ANA1 % {'DBG': DBG_SRC if DEBUG_P2KB else ''}
    if MENU_KEYS:
        ana2 = P_ANA2 % {'MOD': MOD_SRC, 'MODP': 'b_MST: .long 0x8C08E188\nb_FLW: .long 0x8C41566E\n'}
        ana3 = P_ANA3 % {'ENT': ENT26, 'ESC': ESC26}
    else:
        ana2 = P_ANA2 % {'MOD': '', 'MODP': ''}
        ana3 = P_ANA3 % {'ENT': '    mov #8,r0\n    bra c_n\n    or r0,r5', 'ESC': '    mov #2,r0\n    or r0,r5'}
    return [('DATA', P_DATA), ('TAB', P_TAB), ('ANA1', ana1), ('ANA2', ana2), ('ANA3', ana3), ('ANA4', P_ANA4),
            ('MAP', P_MAP), ('MAP2', P_MAP2), ('KIN', P_KIN), ('KNORM', P_KNORM), ('KWAIT', P_KWAIT), ('KHLP', P_KHLP),
            ('KDR', P_KDR), ('KDV', P_KDV), ('KNAME', _fix_kname()), ('KSCAN', P_KSCAN), ('T1', P_T1), ('T2', P_T2),
            ('LBL', P_LBL), ('HDD', P_HDD), ('HMD', P_HMD), ('HDI', P_HDI), ('HDI2', _hdi2()), ('HMI', P_HMI)]

def deflabels(src):
    return set(re.findall(r'^\s*([A-Za-z_]\w*):', src, re.M))

MORE26 = [(0x8C02AE76, 0x8C02AED4), (0x8C02B27C, 0x8C02B2D8)]   # extra dead chunks for the v26 code growth

def layout(ext):
    """first-fit-decreasing placement of the pieces into CHUNKS; returns {piece: addr} and labels"""
    ps = pieces()
    allnames = set().union(*(deflabels(s) for _, s in ps))
    sizes = {}
    for n, s in ps:
        ph = {k: 0x8C010000 for k in allnames - deflabels(s)}; ph.update(ext)
        b, _ = assemble({0x8C010000: s}, extra_labels=ph)
        sizes[n] = len(b[0x8C010000])
    free = [list(c) for c in CHUNKS + (MORE26 if MENU_KEYS else [])]
    where = {}
    for n in sorted(sizes, key=lambda k: -sizes[k]):
        for c in free:
            lo = (c[0] + 3) & ~3
            if lo + sizes[n] <= c[1]:
                where[n] = lo; c[0] = lo + sizes[n]; break
        else:
            raise AssertionError('no chunk for %s (%d bytes)' % (n, sizes[n]))
    return ps, where, sizes

def build(files):
    files, L = V21.build(files)
    from jrefs import refs
    cwd = os.getcwd(); os.chdir(os.path.dirname(os.path.abspath(__file__)))
    try:
        for lo, hi in CHUNKS[1:] + (MORE26 if MENU_KEYS else []):
            assert not refs(lo, hi), 'chunk %08X has refs' % lo
    finally:
        os.chdir(cwd)
    ext = {'ANA9': L['ANA9']}
    ps, where, sizes = layout(ext)
    # pass 1: all labels
    labels = dict(ext)
    for n, s in ps:
        ph = {k: 0x8C010000 for k in set().union(*(deflabels(t) for _, t in ps)) - deflabels(s)}; ph.update(ext)
        _, lab = assemble({where[n]: s}, extra_labels=ph)
        for k in deflabels(s): labels[k] = lab[k]
    # pass 2: real bytes; untouched chunk tails stay as they are (dead code)
    f = files[F1]; B = J.BASES[F1]
    for n, s in ps:
        ext2 = {k: v for k, v in labels.items() if k not in deflabels(s)}
        blobs, lab = assemble({where[n]: s}, extra_labels=ext2)
        b = blobs[where[n]]; assert len(b) == sizes[n]
        f[where[n] - B:where[n] - B + len(b)] = b
    used = {}
    allc = CHUNKS + (MORE26 if MENU_KEYS else [])
    for n in where: used.setdefault([c for c in allc if c[0] <= where[n] < c[1]][0], []).append((n, sizes[n]))
    for c in allc:
        u = used.get(c, [])
        print('chunk %08X..%08X: %s' % (c[0], c[1], ', '.join('%s %d' % x for x in u) or '-'))
    J.put32(files, F1, V8.POOL, L['ANAW9'], labels['ANAWK'])
    jump(files, F1, 0x8C013360, labels['MAPK'])
    jump(files, FD, 0x8C14590A, labels['HDD'])
    jump(files, FD, 0x8C146494, labels['HDI1'])
    jump(files, FD, 0x8C14656C, labels['HDI2'])
    jump(files, FM, 0x8C143FCC, labels['HMD'])
    jump(files, FM, 0x8C1440B8, labels['HMI'])
    L.update(labels)
    return files, L

if __name__ == '__main__':
    J.main(VERSION if not DEBUG_P2KB else '22dbg', build)

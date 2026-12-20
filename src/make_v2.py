"""
JoJo HFTF v2 = v1 + early render start (port of SF3 v24 TAW/W_RS + v153 FIT2): -1 frame of display lag.

Lag analysis (2026-12-18, static):
- HFTF frame loop (97_DASH 0x8C145098..0x8C1452E4): pad read 0x8C0133FC (pdGetPeripheral 0x8C01B8A4 -> 0x8C08F750+56p)
  at the loop top, game tick, scene build, frame end 0x8C01EEDE = Kamui 0x8C0317E0 + 0x8C0312A0 (TA lists closed, waits
  TA done, next slot) + pdExec 0x8C01B79E. So the pad state the tick reads is the one pdExec fetched right before it:
  the wasted frame of SF3 (vblank-built pad words, fixed in SF3 v6) does NOT exist in JoJo.
- Render: same Kamui as SF3 -> the scene is rendered only at the NEXT vblank (STARTRENDER in the vblank handler) and
  shown one vblank later = the second frame SF3 v11/v24 removed. Ported here:
  - TAW on the TA-end handler 0x8C04283E (jmp via the free word 0x8C0428D0): after the original handler, if nothing is
    rendering / pending, this scene is TA-done (3) and its framebuffer is not on screen, and FIT says the render ends
    before vblank-in -> start the render now (0x8C04226A); the vblank then flips it -> shown 1 frame earlier.
  - Old phase (previous scene still 'rendered, not flipped') can't change by itself: after 120 light frames in a row
    TAW sets RESYNC; W_RS (in Kamui 0x8C0312A0 at 0x8C0314B2, jsr via the free words 0x8C0315D8) waits once until
    the scene is on screen (max 4 vblank-ins, counted on SPG_STATUS bit 13; SF3 used a game frame counter).
  - FIT2 (SF3 v153): line + render ticks (Kamui 0x8C0D34F0+0x44) * 5/256 + 12 < vblank-in line, estimate doubled
    when the frame has > 300 lines (VGA, v1) -> heavy frames (supers) keep the normal pipeline (no slowdown).
Kamui variables: JoJo = SF3 - 0xE81ECC (all 8 checked: same reference counts).
"""
import struct
import jpatch as J
import make_v1 as V1

VERSION = 2
TAE, TAE_W = 0x8C04283E, 0x8C0428D0          # TA-end handler, free word after it
RSP, RSP_W = 0x8C0314B2, 0x8C0315D8          # slot advance in Kamui 0x8C0312A0, free words after it

SRC = r'''
; ======== v2: early render start (port of SF3 v24 + v153)
W_RS:
    mov.l S_RS,r1
    mov.l @r1,r0
    tst r0,r0
    bt rs_done
    mov #0,r0
    mov.l r0,@r1
    mov.l S_7C,r4           ; &state[cur]: the scene whose TA just ended
    mov.l @r4,r4
    shll2 r4
    mov.l S_6C,r5
    add r5,r4
    mov.l S_SPGS,r1
    mov #0,r6               ; vblank bit seen last time
    mov #4,r7               ; vblank-ins left
rs_wait:                    ; wait until it is on screen (7), at most 4 vblanks
    mov.l @r4,r0
    cmp/eq #7,r0
    bt rs_done
    mov.l @r1,r0
    mov.w S_2000,r2
    and r2,r0
    tst r0,r0
    bt rs_set
    tst r6,r6
    bf rs_set
    dt r7
    bt rs_done
rs_set:
    bra rs_wait
    mov r0,r6
rs_done:                    ; original 0x8C0314B2..0x8C0314B8
    mov.l S_7C,r3
    mov.l @r3,r2
    add #1,r2
    rts
    mov.l r2,@r3
S_2000: .word 0x2000
    .align 4
S_RS:   .long RESYNC
S_7C:   .long 0x8C0A6BB0
S_6C:   .long 0x8C0A6BA0
S_SPGS: .long 0xA05F810C
RESYNC: .long 0
BLOCKS: .long 0
EARLY:  .long 0             ; early starts (diagnostic counter)
'''

SRC_B = r'''
TAW:
    sts.l pr,@-r15
    mov.l A_84,r3           ; original first three instructions of 0x8C04283E
    mov.l A_6C,r1
    mov.l @r3,r0
    mov.l A_CONT,r2
    jsr @r2
    nop
    mov.l A_84,r1
    mov.l @r1,r5
    mov.l A_928,r1
    mov.l @r1,r0
    tst r0,r0
    bf ta_no
    mov.l A_A98,r1
    mov.l @r1,r0
    tst r0,r0
    bf ta_no
    mov.l A_A9C,r1
    mov.l @r1,r0
    tst r0,r0
    bf ta_no
    mov.l A_6C,r4
    mov #0,r7
ta_loop:
    mov r7,r0
    shll2 r0
    mov.l @(r0,r4),r1
    mov #4,r2
    cmp/eq r2,r1
    bt ta_busy
    mov #5,r2
    cmp/eq r2,r1
    bt ta_old
    add #1,r7
    mov #4,r2
    cmp/ge r2,r7
    bf ta_loop
    mov r5,r0
    and #3,r0
    shll2 r0
    mov.l @(r0,r4),r1
    mov #3,r2
    cmp/eq r2,r1
    bf ta_no
    mov r5,r0
    and #1,r0
    shll2 r0
    mov.l A_A54,r1
    mov.l @(r0,r1),r1
    mov.l A_938,r2
    mov.l @r2,r2
    add r2,r1
    mov.l A_SOF1,r2
    mov.l @r2,r2
    cmp/eq r1,r2
    bt ta_no
    mov.l A_FIT,r0          ; start early only if the render will finish before vblank-in
    jsr @r0
    nop
    bf ta_no
    mov.l A_BL,r1           ; starting early: reset the old-phase counter
    mov #0,r0
    mov.l r0,@r1
    mov.l @(4,r1),r0        ; EARLY++
    add #1,r0
    mov.l r0,@(4,r1)
    mov.l A_STR,r0
    jsr @r0
    nop
    bra ta_no
    nop
ta_old:                     ; old phase, previous scene already rendered (5)
    mov.l A_FIT,r0          ; a light frame = one whose early render would fit
    jsr @r0
    nop
    mov.l A_BL,r1
    bf ta_bad
    mov.l @r1,r0
    add #1,r0
    mov.w A_GOOD,r3
    cmp/hs r3,r0
    bf ta_cnt
    mov.l A_RS,r2           ; enough light frames in a row: go back to the early phase
    mov #1,r3
    mov.l r3,@r2
ta_bad:
    mov #0,r0
ta_cnt:
    mov.l r0,@r1
    bra ta_no
    nop
ta_busy:                    ; previous render still running: heavy frames
    mov.l A_BL,r1
    mov #0,r0
    mov.l r0,@r1
ta_no:
    lds.l @r15+,pr
    rts
    nop
A_GOOD: .word 120
    .align 4
A_84:   .long 0x8C0A6BB8
A_6C:   .long 0x8C0A6BA0
A_CONT: .long 0x8C042844
A_928:  .long 0x8C0A6A5C
A_A98:  .long 0x8C0A6BCC
A_A9C:  .long 0x8C0A6BD0
A_STR:  .long 0x8C04226A
A_A54:  .long 0x8C0A6B88
A_938:  .long 0x8C0A6A6C
A_SOF1: .long 0xA05F8050
A_BL:   .long BLOCKS
A_RS:   .long RESYNC
A_FIT:  .long FIT2
'''

SRC_A2 = r'''
; FIT2: T = 1 if a render started now would finish before vblank-in (SF3 v153)
FIT2:
    mov.l F_SPG,r2
    mov.l @r2,r2
    mov.w F_3FF,r3
    and r3,r2               ; current line
    mov.l F_RT,r0
    mov.l @r0,r0
    mov r0,r1
    shll2 r0
    add r1,r0
    shlr8 r0                ; render time in 240p lines
    add #12,r0
    mov.l F_LOAD,r1
    mov.l @r1,r1
    shlr16 r1
    and r3,r1               ; lines per frame - 1
    mov.w F_300,r3
    cmp/hi r3,r1
    bf f_n
    shll r0                 ; VGA: lines are half as long
f_n:
    add r0,r2
    mov.l F_VBL,r0
    mov.l @r0,r0
    mov.w F_3FF,r3
    and r3,r0
    rts
    cmp/hi r2,r0
F_3FF:  .word 0x3FF
F_300:  .word 300
    .align 4
F_SPG:  .long 0xA05F810C
F_RT:   .long 0x8C0D3534
F_LOAD: .long 0xA05F80D8
F_VBL:  .long 0xA05F80DC
'''

V1_SRC0 = V1.SRC

def build(files):
    V1.SRC = V1_SRC0 + SRC + SRC_A2           # cave A: v1 code + W_RS + FIT2 (no growth on repeated builds)
    files, L = V1.build(files)
    f = files['1ST_READ.BIN']; B = J.BASES['1ST_READ.BIN']
    L2 = J.place(files, [SRC_B], J.CAVES[2], L)
    exp = lambda a, h: f[a - B:a - B + len(h) // 2] == bytes.fromhex(h) or J.sys.exit('unexpected bytes at %08X' % a)
    exp(TAE, '1ed30fd132601bd7'); exp(TAE_W, '09000900')
    exp(RSP, '38d3326201722223'); exp(RSP_W, '0900090009000900')
    struct.pack_into('<I', f, TAE_W - B, L2['TAW'])
    disp = (TAE_W - ((TAE & ~3) + 4)) // 4
    struct.pack_into('<HHH', f, TAE - B, 0xD000 | disp, 0x402B, 0x0009)          # mov.l TAW,r0 ; jmp @r0 ; nop
    struct.pack_into('<I', f, RSP_W - B, L['W_RS'])
    d3 = (RSP_W - ((RSP & ~3) + 4)) // 4
    struct.pack_into('<HHHH', f, RSP - B, 0xD200 | d3, 0x420B, 0x0009, 0x0009)   # mov.l W_RS,r2 ; jsr @r2
    L.update(L2)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

"""
JoJo HFTF v15 = v14 + pause item SCREEN ADJUST -> CHARACTER SELECT (ARCADE, VERSUS, TRAINING).

Pause internal index 1 (A handler 0x8C146198, was: sound, 0x8C0133C6, sub-mode 1 = screen adjust) -> CSEL: what
TRAINING MENU's CHARACTER CHANGE ends with (0x8C1484D8): P1/P2 struct (0x8C4183B4, stride 0x41C) +0x156 = 0,
0x8C4156CE = 1; then the pause closes as after the training menu (task @0 = @4 = 0, 0x8C144766, 0x8C1455F2, r0 = 0
via 0x8C146276), plus own flag CS_FLAG. Fight state 3 (0x8C149DE0) tears the fight down and goes to char select
(0x8C41566E = 1) only in TRAINING with 0x8C4156CE set; FCHK (stub at 0x8C149E14) also does it when CS_FLAG is set.
With CS_FLAG the sides bytes 0x8C4156C2/C3/C4 are not reset to one side (C3 = C4 = C2), so VERSUS keeps both.
Game flow state 0x8C41566E (table 0x8C3D3970): 0 mode init, 1 char select, 2 load, 3 fight, 11 mode menu, 12 training menu.
Text "CHARACTER SELECT" in the DASH cave.
"""
import jpatch as J
import make_v11 as V11, make_v14 as V14
from make_v7 import jump

VERSION = 15
D = '97_DASH.BIN'
CAVE15 = (0x8C147360, 0x8C147500)

SRC = r'''
; ======== v15: pause CHARACTER SELECT (r12 sound id, r13 sound fn, r14 pause task, r8 = 0)
CSEL:
    mov r12,r5
    jsr @r13
    mov #0,r4
    mov.l cs_P1,r1
    mov.w cs_156,r0
    mov.b r8,@(r0,r1)
    mov.w cs_572,r0
    mov.b r8,@(r0,r1)
    mov.l cs_CE,r1
    mov #1,r2
    mov.b r2,@r1
    mov.l cs_FLG,r1
    mov.b r2,@r1
    mov.l r8,@(4,r14)
    mov.l r8,@r14
    mov.l cs_BACK,r0
    jmp @r0
    nop
cs_156: .word 0x156
cs_572: .word 0x572
    .align 4
cs_P1:   .long 0x8C4183B4
cs_CE:   .long 0x8C4156CE
cs_BACK: .long 0x8C146276
cs_FLG:  .long CS_FLAG
; ======== v15: fight state 3 (0x8C149DE0): back to character select also outside TRAINING when CS_FLAG is set
FCHK:
    mov.l f_FLG,r1
    mov.b @r1,r0
    tst r0,r0
    bf f_flag
    mov.l f_600,r3
    mov.l @r3,r0
    cmp/eq #2,r0
    bf f_no
    mov.l f_CE,r5
    mov.b @r5,r1
    tst r1,r1
    bt f_no
    bra f_go
    nop
f_flag:
    mov #0,r0
    mov.b r0,@r1
    mov.l f_CE,r5
    mov.b r14,@r5              ; CE = 0
    mov.l f_D2,r1
    mov.b r14,@r1              ; D2 = 0
    mov.l f_C2,r1
    mov.b @r1,r0               ; sides in play stay (VERSUS: both); C3 = C4 = C2
    mov.b r0,@(1,r1)
    mov.b r0,@(2,r1)
    mov.l f_GO2,r0
    jmp @r0
    nop
f_go:
    mov.l f_GO,r0
    jmp @r0
    nop
f_no:
    mov.l f_NO,r0
    jmp @r0
    nop
    .align 4
f_600: .long 0x8C415600
f_GO:  .long 0x8C149E24
f_NO:  .long 0x8C149E76
f_FLG: .long CS_FLAG
f_CE:  .long 0x8C4156CE
f_D2:  .long 0x8C4156D2
f_C2:  .long 0x8C4156C2
f_GO2: .long 0x8C149E40
CS_FLAG: .long 0
CS_TXT: .ascii "CHARACTER SELECT"
    .byte 0, 0, 0, 0
'''

def build(files):
    files, L = V14.build(files)
    L15 = V11.place_dash(files, SRC, CAVE15)
    jump(files, D, 0x8C146198, L15['CSEL'])
    jump(files, D, 0x8C149E14, L15['FCHK'])
    for a in (0x8C3D36EC, 0x8C3D3710):               # normal item 1, training item 2: SCREEN ADJUST
        J.put32(files, D, a, 0x8C327B38, L15['CS_TXT'])
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

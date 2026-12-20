"""
JoJo HFTF v5 = v4 + no VERSUS HANDICAP screen (both players always at the neutral handicap).

HFTF scene table 0x8C3D41B4 (scene index 0x8C41566E): ... 0x8C147B02 (MODE SELECT normal/auto), 0x8C1527FC (HANDICAP,
entry 0x8C3D41C8), ... HANDICAP fn: sub-state 0x8C415671 0 init (player +0xDC 'decided' = 0), 1 input (handicap
0x8C41703C[p] 0..7, A -> +0xDC = 1, both done -> 50 f -> 0x8C1527C0 = scene end: index +1 (12 in mode 2), sub-states 0).
Handicap is used only in VERSUS (mode 0x8C415600 == 1): damage scale 0x8C333EF4[h] etc. (0x8C27D1C6); neutral 3 (set
at VS start 0x8C146E82; the screen shows 3 + 1 stars).
HCW replaces the table entry: handicap 3/3, both +0xDC = 1 (as after pressing A), then the original scene end.
"""
import jpatch as J
import make_v3 as V3, make_v4 as V4

VERSION = 5
ENT, HCAP, HEND = 0x8C3D41C8, 0x8C1527FC, 0x8C1527C0

SRC = r'''
; ======== v5: no VERSUS handicap screen
HCW:
    mov.l h5_HC,r1
    mov #3,r0
    mov.b r0,@r1
    mov.b r0,@(1,r1)
    mov.l h5_P1,r1
    mov #1,r0
    mov.b r0,@r1
    mov.w h5_41C,r2
    add r2,r1
    mov.b r0,@r1
    mov.l h5_END,r1
    jmp @r1
    nop
h5_41C: .word 0x41C
    .align 4
h5_HC:  .long 0x8C41703C
h5_P1:  .long 0x8C418490
h5_END: .long 0x%08X
''' % HEND

def build(files):
    files, L = V4.build(files)
    L5 = J.place(files, [V3.SRC, V4.src(), SRC], J.CAVES[3])
    assert L5['UNLK'] == L['UNLK'] and L5['TXTW'] == L['TXTW']
    J.put32(files, '97_DASH.BIN', ENT, HCAP, L5['HCW'])
    L.update(L5)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

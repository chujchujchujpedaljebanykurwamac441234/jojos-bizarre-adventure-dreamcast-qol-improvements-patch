"""
JoJo HFTF v19 = v18 + char select hint line "HOLD START: BUTTON CONFIG" (like SF3).

Drawn by CSW (v18) right after the original select fn, only while the config page is closed, on the text layer
(outlined font like the select's own PRESS START BUTTON): 0x8C011F18(col, row, attr 1, str); the layer keeps
its cells, so while the config page is open the line is overwritten with spaces (HBLK). Fight start clears the layer.
"""
import jpatch as J
import make_v18 as V18

VERSION = 19
X, Y = 12, 2

HINT = r'''
HBLK:
    mov.l h_BLK,r7
    bra h_go
    nop
HINT:
    mov.l h_STR,r7
h_go:
    sts.l pr,@-r15
    mov.l h_TL,r1
    mov #1,r6
    mov #%d,r4
    jsr @r1
    mov #%d,r5
    lds.l @r15+,pr
    rts
    nop
    .align 4
h_TL:   .long 0x8C011F18
h_STR:  .long H_STR
h_BLK:  .long H_BLK
H_STR:  .ascii "HOLD START: BUTTON CONFIG"
    .byte 0, 0, 0
H_BLK:  .ascii "                         "
    .byte 0, 0, 0
''' % (X, Y)

OLD = """    jsr @r13
    nop
    bra w_ret
    nop
"""
NEW = """    jsr @r13
    nop
    mov.l r0,@-r15
    bsr HINT
    nop
    bra w_ret
    mov.l @r15+,r0
"""

OLD2 = """    mov.l w_CFG,r1
    jsr @r1
    mov r14,r4
"""
NEW2 = OLD2 + """    bsr HBLK
    nop
"""

def build(files):
    src = V18.SRC
    assert src.count(OLD) == 1 and src.count(OLD2) == 1
    src = src.replace(OLD, NEW).replace(OLD2, NEW2) + HINT
    return V18.build(files, src)

if __name__ == '__main__':
    J.main(VERSION, build)

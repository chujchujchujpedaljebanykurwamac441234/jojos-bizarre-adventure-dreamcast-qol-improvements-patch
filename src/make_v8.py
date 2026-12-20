"""
JoJo HFTF v8 = v7 + analog stick duplicates the d-pad (as SF3 does natively).

Pad read 0x8C013482: jsr @(pool 0x8C013550 = 0x8C01B8A4, get PDS of port r4) -> r0 PDS (+4 support, +8 on, +28 x,
+30 y: signed -128..127, up / left negative). The pool word now points to ANAW: original call, then if the device is
present and no d-pad bit (0xF0: UP 10 DOWN 20 LEFT 40 RIGHT 80) is held, stick directions past half deflection (64)
are ORed into PDS on. Everything downstream (new presses, menus, mapper, both players) sees them as d-pad.
"""
import jpatch as J
import make_v7 as V7

VERSION = 8
POOL, GET = 0x8C013550, 0x8C01B8A4

SRC = r'''
; ======== v8: analog stick -> d-pad when no d-pad bit is held
ANAW:
    sts.l pr,@-r15
    mov.l a8_GET,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    mov.l @(4,r0),r1
    tst r1,r1
    bt a8_r
    mov.l @(8,r0),r1
    mov #-16,r2
    extu.b r2,r2
    tst r2,r1
    bf a8_r
    mov r0,r3
    add #28,r3
    mov.w @r3+,r4
    mov.w @r3,r5
    mov #64,r2
    cmp/ge r2,r4
    bf a8_1
    mov #-128,r6
    extu.b r6,r6
    or r6,r1
a8_1:
    cmp/ge r2,r5
    bf a8_2
    mov #32,r6
    or r6,r1
a8_2:
    mov #-64,r2
    cmp/gt r4,r2
    bf a8_3
    mov #64,r6
    or r6,r1
a8_3:
    cmp/gt r5,r2
    bf a8_4
    mov #16,r6
    or r6,r1
a8_4:
    mov.l r1,@(8,r0)
a8_r:
    rts
    nop
    .align 4
a8_GET: .long 0x%08X
''' % GET

def build(files):
    files, L = V7.build(files)
    LB = J.place(files, [V7.SRC_B, SRC], J.CAVES[1])
    assert LB['MX'] == L['MX']
    J.put32(files, '1ST_READ.BIN', POOL, GET, LB['ANAW'])
    L.update(LB)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

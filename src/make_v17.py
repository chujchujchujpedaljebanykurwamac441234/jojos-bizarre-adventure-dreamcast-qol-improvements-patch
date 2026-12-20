"""
JoJo HFTF v17 = v16 + char select: START does not confirm, TAUNT does.

0x8C152BF8 (per-player char select fn 0x8C152BA0): confirm was "new RAW presses @(20, *0x8C4172D4) & 0x070F"
(X Y Z C B A START). CONF (hook there) confirms on a NEW press of a mapped action L/M/H/STAND/TAUNT (incl. L+M+H):
(act & ~prev) & 0x1F0 on 0x8C017ADE + 40*port (+0 now, +2 previous frame). START and directions do not confirm.
Timer-expiry auto-pick (0x8C4172DF == 0) unchanged.
"""
import jpatch as J
import make_v11 as V11, make_v16 as V16
from make_v7 import jump

VERSION = 17
D = '97_DASH.BIN'
CAVE17 = (0x8C147450, 0x8C147500)

SRC = r'''
CONF:
    mov.l k_PTR,r1
    mov.l @r1,r1
    mov.l k_RAW,r2
    mov.l k_ACT,r3
    cmp/eq r2,r1
    bt k_p0
    add #40,r3
k_p0:
    mov.w @r3,r0
    mov.w @(2,r3),r0
    mov r0,r2
    mov.w @r3,r0
    not r2,r2
    and r2,r0
    mov.w k_1F0,r2
    tst r2,r0
    bt k_no
    mov.l k_YES,r0
    jmp @r0
    nop
k_no:
    mov.l k_NO,r0
    jmp @r0
    nop
k_1F0: .word 0x1F0
    .align 4
k_PTR: .long 0x8C4172D4
k_RAW: .long 0x8C08F750
k_ACT: .long 0x8C017ADE
k_YES: .long 0x8C152C08
k_NO:  .long 0x8C152DA0
'''

def build(files):
    files, L = V16.build(files)
    L17 = V11.place_dash(files, SRC, CAVE17)
    jump(files, D, 0x8C152BF8, L17['CONF'])
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

"""
JoJo HFTF v16 = v15 + character colour by ACTION (not by physical button).

Char select per-player fn 0x8C152BA0: colour (+0x156 of player struct r14) was taken from the RAW pad bits held at
confirm (@(8, *0x8C4172D4): X->0, Y->1, Z|B->2, C|A->3, START->4, else 0). COL (hook at 0x8C152C5A) reads the
mapped action word instead (0x8C017ADE + 40*port, port from the raw struct pointer 0x8C08F750 + 56*port; v7 mapper:
L 0x10, M 0x20, H 0x40, STAND 0x80, TAUNT 0x100, L+M+H 0x270, START 0x1000):
L (and L+M+H) -> 0, M -> 1, H -> 2, STAND -> 3, TAUNT -> 4 (the old START colour), anything else -> 0.
Continues at 0x8C152D26 (same-colour bump in VERSUS) with r5 = 0, r6 = 4 as the original.
"""
import jpatch as J
import make_v11 as V11, make_v15 as V15
from make_v7 import jump

VERSION = 16
D = '97_DASH.BIN'
CAVE16 = (0x8C147400, 0x8C147500)

SRC = r'''
COL:
    mov.l c_PTR,r1
    mov.l @r1,r1
    mov.l c_RAW,r2
    mov.l c_ACT,r3
    cmp/eq r2,r1
    bt c_p0
    add #40,r3
c_p0:
    mov.w @r3,r0
    extu.w r0,r1
    mov #0,r5
    mov #4,r6
    mov #0,r4
    tst #0x10,r0
    bf c_out
    mov #1,r4
    tst #0x20,r0
    bf c_out
    mov #2,r4
    tst #0x40,r0
    bf c_out
    mov #3,r4
    tst #0x80,r0
    bf c_out
    mov.w c_100,r2
    mov #4,r4
    tst r2,r1
    bf c_out
    mov #0,r4
c_out:
    mov.l c_RET,r0
    jmp @r0
    nop
c_100: .word 0x100
    .align 4
c_PTR: .long 0x8C4172D4
c_RAW: .long 0x8C08F750
c_ACT: .long 0x8C017ADE
c_RET: .long 0x8C152D26
'''

def build(files):
    files, L = V15.build(files)
    L16 = V11.place_dash(files, SRC, CAVE16)
    jump(files, D, 0x8C152C5A, L16['COL'])
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

"""
JoJo HFTF v18 = v17 + char select: hold START 1 s (60 frames) -> BUTTON CONFIG (the pause-menu config page).

Char select runs from game flow state 1 (0x8C1499C0 -> 0x8C1521C0, pool 0x8C149A64) and state 10 (arcade 1P,
0x8C14998A -> 0x8C1531C0, pool 0x8C149A60). Both pools -> wrappers CSA/CSB -> CSW:
 - config closed: per port 0/1 (raw 0x8C08F750 + 56p, +8 held, +16 new): new START press -> count 1, held -> +1,
   released -> 0; at 60 -> open (CT = {sub 2, row P1 0, row P2 0, port p}), char select skipped that frame;
   otherwise the original select fn runs.
 - config open: pause config page fn 0x8C146480(CT) runs instead of the select (select frozen, incl. arcade timer);
   it handles both columns, draws the panel, and on a new START of port CT+12 sets CT+0 = 0 -> closed.
Panel colour constant 0x8C14576C (ARGB of the config panel, 0x7F000000) -> 0xD8000000 while drawing (darker over the bright select), restored after.
Text Z (0x8C08F6F0, setter 0x8C012108(fr4)) = 2.0 around the config call (select uses 0.005, pause 0.01).
ALESSY sub-state fn 0x8C147628 is dead since v11 (sub-state 4 never set): bsr at 0x8C1478A0 -> nop, its body
0x8C1476C4..0x8C147860 is cave CAVE2 (0x8C1476A0..C3 pools are shared with the function before -> kept).
"""
import jpatch as J
import make_v11 as V11, make_v17 as V17

VERSION = 18
D = '97_DASH.BIN'
CAVE2 = (0x8C1476C4, 0x8C147860)

SRC = r'''
CSA:
    mov.l w_ORA,r1
    bra CSW
    nop
CSB:
    mov.l w_ORB,r1
CSW:
    sts.l pr,@-r15
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov r1,r13
    mov.l w_CT,r14
    mov.l @(16,r14),r0
    tst r0,r0
    bt w_closed
    mov.l w_PZ,r1
    mov.l w_PZN,r2
    mov.l r2,@r1
    mov.l w_ZV,r1
    fmov @r1,fr4
    mov.l w_ZSET,r1
    jsr @r1
    nop
    mov.l w_CFG,r1
    jsr @r1
    mov r14,r4
    mov.l w_PZ,r1
    mov.l w_PZO,r2
    mov.l r2,@r1
    mov.l w_Z0,r1
    fmov @r1,fr4
    mov.l w_ZSET,r1
    jsr @r1
    nop
    mov.l @r14,r0
    tst r0,r0
    bf w_ret0
    mov #0,r0
    mov.l r0,@(16,r14)
    mov.l r0,@(20,r14)
    bra w_ret0
    mov.l r0,@(24,r14)
w_closed:
    mov.l w_RAW,r4
    mov #0,r5
w_loop:
    mov r5,r2
    shll2 r2
    add r14,r2
    mov.l @(20,r2),r3
    mov.l @(8,r4),r0
    tst #8,r0
    bt w_rel
    mov.l @(16,r4),r0
    tst #8,r0
    bf w_new
    tst r3,r3
    bt w_next
    bra w_store
    add #1,r3
w_new:
    mov #1,r3
w_store:
    mov.l r3,@(20,r2)
    mov #60,r0
    cmp/ge r0,r3
    bf w_next
    mov #2,r0
    mov.l r0,@r14
    mov #0,r0
    mov.l r0,@(4,r14)
    mov.l r0,@(8,r14)
    mov.l r5,@(12,r14)
    mov.l r0,@(20,r14)
    mov.l r0,@(24,r14)
    mov #1,r0
    bra w_ret0
    mov.l r0,@(16,r14)
w_rel:
    mov #0,r3
    mov.l r3,@(20,r2)
w_next:
    add #56,r4
    add #1,r5
    mov #2,r0
    cmp/ge r0,r5
    bf w_loop
    jsr @r13
    nop
    bra w_ret
    nop
w_ret0:
    mov #0,r0
w_ret:
    mov.l @r15+,r13
    mov.l @r15+,r14
    lds.l @r15+,pr
    rts
    nop
    .align 4
w_ORA: .long 0x8C1531C0
w_ORB: .long 0x8C1521C0
w_CT:  .long CT
w_CFG: .long 0x8C146480
w_RAW: .long 0x8C08F750
w_ZSET: .long 0x8C012108
w_PZ:  .long 0x8C14576C
w_PZN: .long 0xD8000000
w_PZO: .long 0x7F000000
w_ZV:  .long ZV
w_Z0:  .long Z0
ZV:    .long 0x40000000
Z0:    .long 0x3BA3D70A
; CT: +0 sub (0 = closed by START), +4 row P1, +8 row P2, +12 opener port, +16 open, +20/+24 START hold count p0/p1
CT: .long 0, 0, 0, 0, 0, 0, 0
'''

def build(files, src=None):
    files, L = V17.build(files)
    J.put16(files, D, 0x8C1478A0, 0xBEC2, 0x0009)          # ALESSY sub-state fn never called
    L18 = V11.place_dash(files, src or SRC, CAVE2)
    J.put32(files, D, 0x8C149A60, 0x8C1531C0, L18['CSA'])
    J.put32(files, D, 0x8C149A64, 0x8C1521C0, L18['CSB'])
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

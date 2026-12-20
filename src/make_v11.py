"""
JoJo HFTF v11 = v10 + boot straight into HFTF, OPTION and MEMORY CARD inside HFTF's menu.

1ST_READ module state machine (state @0x8C08E188, game @0x8C08E184: 1 = HFTF, return code @0x8C08E18C):
  state 0 loads 90_caplogo -> 0x8C010A50 bsr nop'd (no CAPCOM logo); then state 2 = MENU auto-load (kept).
  state 3 (after auto-load, normally -> 4 = game select): game = 1, state = 10 (HFTF).
  HFTF return code 4 -> state 8 (MENU OPTION), 5 -> state 9 (MENU MEMORY CARD)   [was 4 -> 7 main menu, 5 -> relaunch]
MENU: after OPTION / MEMORY CARD state 3 instead of 7 (main menu) -> module exits -> 1ST_READ state 3 -> HFTF.
DASH mode menu (0x8C146F02, ARCADE VERSUS TRAINING ALESSY EXIT) -> ARCADE VERSUS TRAINING OPTION MEMORY CARD:
  item 3 always enabled, texts via pools; selection hook sets the return code directly (cursor 3 -> 4, 4 -> 5).
  The EXIT dialog ('MAIN MENU' / Venture, sub-state 3, 0x8C1472C8) is no longer reachable: rts + its space = cave.
"""
import jpatch as J
from sh4asm import assemble
import make_v10 as V10
from make_v7 import jump

VERSION = 11
F, M, D = '1ST_READ.BIN', '91_MENU.BIN', '97_DASH.BIN'
CAVE = (0x8C147320, 0x8C147500)
S_OPT, S_MC = 0x8C327D5C, 0x8C327D64      # 'EXIT\0\0\0\0' -> 'OPTION\0\0', 'MAIN MENU\0\0\0' -> 'MEMORY CARD\0'

SRC = r'''
; ======== v11: mode menu selection (r14 cursor, r11 counter, r13 = 0)
SEL:
    mov.b @r14,r0
    extu.b r0,r0
    mov.l d_566F,r5
    mov #3,r1
    cmp/ge r1,r0
    bf s_mode
    add #1,r0              ; OPTION (3) -> return 4, MEMORY CARD (4) -> 5
    mov.l d_RET,r2
    mov.l r0,@r2
s_out:
    mov.l d_226,r0
    jmp @r0
    nop
s_mode:
    mov r0,r6
    mov #3,r4
    mov.l d_260,r1
    jmp @r1
    nop
    .align 4
d_566F: .long 0x8C41566F
d_RET:  .long 0x8C08E18C
d_226:  .long 0x8C147226
d_260:  .long 0x8C147260
'''

def place_dash(files, src, cave):
    lo, hi = cave
    blobs, L = assemble({lo: src})
    b = blobs[lo]; assert lo + len(b) <= hi, 'dash cave %d bytes' % len(b)
    o = lo - J.BASES[D]; files[D][o:o + len(b)] = b
    print('dash cave %08X: %d of %d bytes' % (lo, len(b), hi - lo))
    return L

def build(files):
    files, L = V10.build(files)
    # ---- 1ST_READ
    J.put16(files, F, 0x8C010A50, 0xBD5A, 0x0009)          # no 90_caplogo
    J.put16(files, F, 0x8C010A92, 0xAFC4, 0xE301)          # state 3: mov #1,r3
    J.put16(files, F, 0x8C010A94, 0x2EC2, 0x2D32)          #          mov.l r3,@r13 (game = HFTF)
    J.put16(files, F, 0x8C010A96, 0x0009, 0xAFC2)          #          bra 0x8C010A1E
    J.put16(files, F, 0x8C010A98, 0x0009, 0x2EA2)          #          mov.l r10,@r14 (state 10)
    J.put16(files, F, 0x8C010B04, 0x8906, 0x8903)          # ret 5 -> same path as 4
    J.put16(files, F, 0x8C010B0E, 0xE207, 0x7004)          # add #4,r0: ret 4 -> state 8, 5 -> 9
    J.put16(files, F, 0x8C010B12, 0x2E22, 0x2E02)          # mov.l r0,@r14
    # ---- MENU: OPTION / MEMORY CARD end -> state 3 (module exits, 1ST_READ starts HFTF)
    J.put16(files, M, 0x8C141024, 0xE407, 0xE403)
    # ---- DASH mode menu: ARCADE VERSUS TRAINING OPTION MEMORY CARD (ALESSY slot = OPTION, EXIT slot = MEMORY CARD)
    J.put16(files, D, 0x8C146F36, 0x80C3, 0x0009)          # item 3 always enabled (was: ALESSY unlocked)
    J.put32(files, D, 0x8C14712C, 0x8C327D54, S_OPT)       # item 3 text
    J.put32(files, D, 0x8C147130, 0x8C327D5C, S_MC)        # item 4 text
    J.put16(files, D, 0x8C1472C8, 0x2FE6, 0x000B)          # EXIT dialog (sub-state 3) unreachable: rts
    J.put16(files, D, 0x8C1472CA, 0x2FD6, 0x0009)
    o = S_OPT - J.BASES[D]
    assert bytes(files[D][o:o + 20]) == b'EXIT\0\0\0\0MAIN MENU\0\0\0'
    files[D][o:o + 20] = b'OPTION\0\0MEMORY CARD\0'
    L11 = place_dash(files, SRC, CAVE)
    jump(files, D, 0x8C14720C, L11['SEL'])
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

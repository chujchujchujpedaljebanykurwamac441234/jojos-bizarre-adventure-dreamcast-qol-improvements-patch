"""
JoJo HFTF v14 = v13 + no ATTACK LIST in the pause menu.

Internal pause indices (see make_v13): 3 = ATTACK LIST (L/R toggles flag 0x8C41560D, cleared on mode menu entry).
QUIT -> index 3 (A handler cmp #4 -> #3), L/R on index 3 does nothing (0x8C146070 cmp #3 -> #99), items 5/6 -> 4/5,
cursor max 4/5 -> 3/4, ATTACK LIST value draw 0x8C145C08 -> nop, panel 80/96 -> 64/80 px, texts shifted.
"""
import jpatch as J
import make_v13 as V13

VERSION = 14
D = V13.D

def build(files):
    files, L = V13.build(files)
    J.put16(files, D, 0x8C146170, 0x8804, 0x8803)
    J.put16(files, D, 0x8C146070, 0x8803, 0x8863)
    J.put16(files, D, 0x8C145B96, 0xE206, 0xE205)
    J.put16(files, D, 0x8C145B98, 0xE205, 0xE204)
    J.put16(files, D, 0x8C14602E, 0xE105, 0xE104)
    J.put16(files, D, 0x8C14603A, 0xE004, 0xE003)
    J.put16(files, D, 0x8C145C08, 0x4B0B, 0x0009)
    J.put16(files, D, 0x8C145A56, 0xE260, 0xE250)
    J.put16(files, D, 0x8C145A58, 0xE250, 0xE240)
    for a, n in ((V13.NORM, 6), (V13.TRN, 7)):
        s = V13.strs(files, a, n - 1); assert s[-2] == 0x8C327C5C; del s[-2]     # drop ATTACK LIST
        for i, v in enumerate(s + [0, 0]): J.put32(files, D, a + 4 * i, J.r32(files, D, a + 4 * i), v)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

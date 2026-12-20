"""
JoJo HFTF v13 = v12 + no VIBRATION: OPTION row and pause item removed, rumble never fires.

OPTION (91_MENU 0x8C1443DA): cursor rows 0..11 (11 = VIBRATION, save +0x18): max 11 -> 10 (0x8C144ACA), label/value
draw calls 0x8C1447B6 / 0x8C1447CC -> nop.
Pause (97_DASH, task fns table 0x8C3D3740: main 0x8C145E10, draw 0x8C145A78; cursor 0x8C415504, mode 0x8C415600
(2 = training: cursor 0 CONTINUE, else index = cursor-1, 0 = TRAINING MENU)). Internal index: 0 CONTINUE, 1 SCREEN
ADJUST, 2 BUTTON CONFIG, 3 ATTACK LIST (L/R), 4 VIBRATION (L/R), 5 QUIT. Item texts 0x8C3D36E8 (6) / 0x8C3D3708 (7).
Now: QUIT is index 4 (A handler cmp #5 -> #4), L/R on index 4 does nothing (cmp #4 -> #99), item count 6/7 -> 5/6,
cursor max 5/6 -> 4/5, texts shifted, VIBRATION value draw 0x8C145C88 -> nop, panel 96/112 -> 80/96 px.
Rumble 0x8C146B44 bf -> nop (always skips, whatever save +0x18 holds).
"""
import struct
import jpatch as J
import make_v12 as V12

VERSION = 13
D, M = '97_DASH.BIN', '91_MENU.BIN'
NORM, TRN = 0x8C3D36E8, 0x8C3D3708

def strs(files, a, n): return [J.r32(files, D, a + 4 * i) for i in range(n)]

def build(files):
    files, L = V12.build(files)
    J.put16(files, M, 0x8C144ACA, 0xE10B, 0xE10A)
    J.put16(files, M, 0x8C1447B6, 0x4E0B, 0x0009)
    J.put16(files, M, 0x8C1447CC, 0x4E0B, 0x0009)
    J.put16(files, D, 0x8C146B44, 0x8B01, 0x0009)
    J.put16(files, D, 0x8C146170, 0x8805, 0x8804)
    J.put16(files, D, 0x8C146076, 0x8804, 0x8863)
    J.put16(files, D, 0x8C145B96, 0xE207, 0xE206)
    J.put16(files, D, 0x8C145B98, 0xE206, 0xE205)
    J.put16(files, D, 0x8C14602E, 0xE106, 0xE105)
    J.put16(files, D, 0x8C14603A, 0xE005, 0xE004)
    J.put16(files, D, 0x8C145C88, 0x4B0B, 0x0009)
    J.put16(files, D, 0x8C145A56, 0xE270, 0xE260)
    J.put16(files, D, 0x8C145A58, 0xE260, 0xE250)
    for a, n in ((NORM, 6), (TRN, 7)):
        s = strs(files, a, n); del s[n - 2]            # drop VIBRATION (second to last)
        for i, v in enumerate(s + [0]): J.put32(files, D, a + 4 * i, J.r32(files, D, a + 4 * i), v)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

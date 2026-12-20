"""
JoJo HFTF v10 = v9 + no texture filtering on the text-layer font ('PRESS START BUTTON', 'CHALLENGE MODE', title texts).

Text layer: 64x32 cell map 0x8C08E2DA (writer 0x8C011EA4, strings 0x8C011F18); renderer ~0x8C011960 switches the
texture filter with 0x8C01F2EC(mode) (strip context @0x8C0A61C8 +84; 0 = point, 1 = filtered): ASCII cells
(code < 0x80) and graphic codes 0x9E0..0x9FF / 0xA60..0xA7F filtered, other graphics point-sampled.
Letters map (table 0x8C08F2DA) to tiles 0x9E0.. = the filtered range. Fix: the filtered path's call 0x8C0119C4
'mov #1,r4' -> 'mov #0,r4': the whole text layer is point-sampled (it is drawn 1:1).
"""
import jpatch as J
import make_v9 as V9

VERSION = 10

def build(files):
    files, L = V9.build(files)
    J.put16(files, '1ST_READ.BIN', 0x8C0119C4, 0xE401, 0xE400)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

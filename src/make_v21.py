"""
JoJo HFTF v21 = v20 + sharp MENU font (proportional font 0x8C012260: OPTION, pause, BUTTON CONFIG, TRAINING MENU).
v10 made only the text layer point-sampled. 0x8C012260 switches the filter on with 0x8C01F2EC(1) at 0x8C0122F0
(and off with (0) at its end): mov #1,r4 -> mov #0,r4 (delay slot, not PC-relative).
"""
import jpatch as J
import make_v20 as V20

VERSION = 21

def build(files):
    files, L = V20.build(files)
    J.put16(files, '1ST_READ.BIN', 0x8C0122F2, 0xE401, 0xE400)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

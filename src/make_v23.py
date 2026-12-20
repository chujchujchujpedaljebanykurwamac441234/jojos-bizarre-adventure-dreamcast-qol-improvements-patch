"""
JoJo HFTF v23 = v22 + no 'HOLD START: BUTTON CONFIG' (and no hold-START config) on the arcade MODE SELECT screen.

Flow state 10 (fn 0x8C1531C0, called through pool 0x8C149A60) is only MODE SELECT (CHALLENGE / STORY); the arcade
character select is state 1 like VERSUS / TRAINING (pool 0x8C149A64, v18 CSB wrapper stays). v18 had wrapped state 10
as well (CSA), so the v19 hint was drawn over the MODE SELECT title. The pool gets its original value back.
"""
import jpatch as J
import make_v22 as V22

VERSION = 23
FD = '97_DASH.BIN'

def build(files):
    files, L = V22.build(files)
    J.put32(files, FD, 0x8C149A60, J.r32(files, FD, 0x8C149A60), 0x8C1531C0)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

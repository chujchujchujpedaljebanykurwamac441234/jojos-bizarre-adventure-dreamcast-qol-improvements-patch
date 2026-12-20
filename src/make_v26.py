"""
JoJo HFTF v26 = v25 + keyboard Enter / Esc act by screen (SF3 lesson: 'Enter/Esc did nothing useful in menus').

HFTF menus: B is unused everywhere; START exits OPTION / MEMORY CARD and toggles the fight pause; A confirms.
v22 had Enter = START, Esc = B -> on a keyboard Enter could not confirm in OPTION / MEMORY CARD / pause menu, Esc did
nothing at all. Now (ANAWK, raw bits for menus; the fight action word is unchanged: Enter = START only):
- MENU module (1ST_READ module state 0x8C08E188 not 5/10: OPTION, its pages, MEMORY CARD, YES/NO) and the
  TRAINING MENU (DASH flow state 0x8C41566E = 12, 'PRESS START BUTTON TO CONTINUE', START would win over A there):
  Enter = A (confirm), Esc = START (exit / continue).
- fight (DASH flow state 3, which holds the pause menu): Enter = START + A (tested on a pad: START+A in the fight
  only pauses, on '1P PAUSE' resumes, in the pause menu selects); rest of the game (mode menu, select, continue /
  game over...): Enter = START as before (A could e.g. speed up a CONTINUE countdown); Esc = B (unused).
- inside a keyboard BUTTON CONFIG column unchanged: Enter = wait for a key, Esc = exit (latched).
"""
import jpatch as J
import make_v22 as V22
V22.MENU_KEYS = True
import make_v25 as V25

VERSION = 26

def build(files):
    return V25.build(files)

if __name__ == '__main__':
    J.main(VERSION, build)

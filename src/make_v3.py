"""
JoJo HFTF v3 = v2 + everything unlocked from the start (as with a 100% save).

Save block 0x8C08E190 (0x140 B, saved as JOJO_ADV_SYS by 91_MENU 0x8C141BC0): bytes +0x09..+0x0E = the 6 hidden HFTF
characters (DASH 0x8C152FF0 / 0x8C1530DC select-cursor tables, chars 14/25/18/23/24/15; count fn 0x8C148EF0), +0x0F = the
extra main-menu item (menu enable array, 0x8C146F2C). All tests are 'byte != 0' (debug byte 0x8C01792C overrides them all;
left alone: dev-mode flag, used for other things too).
UNLK on the module-start pools 0x8C010604 (overlay loader 0x8C010508, jsr 0x8C01054A) and 0x8C0109E0 (dev path): if the module at 0x8C140000 is
'Dash' (HFTF) set the 7 bytes to 1, then jump to the module entry 0x8C140004. Venture ('JoJo') is not touched. A later
MEMORY CARD save stores the unlocked state (= a 100% save); a VMU load can't happen while HFTF runs (menu module only).
"""
import jpatch as J
import make_v2 as V2

VERSION = 3
LPOOLS, ENTRY = (0x8C010604, 0x8C0109E0), 0x8C140004   # 'run overlay' jsr 0x8C01054A (normal) + dev-host path 0x8C010962

SRC = r'''
; ======== v3: all HFTF hidden characters + extra mode unlocked
UNLK:
    mov.l u3_MOD,r1
    mov.l @r1,r0
    mov.l u3_DASH,r2
    cmp/eq r2,r0
    bf u3_go
    mov.l u3_FLG,r1
    mov #1,r0
    mov #7,r2
u3_set:
    mov.b r0,@r1
    dt r2
    bf/s u3_set
    add #1,r1
u3_go:
    mov.l u3_ENT,r0
    jmp @r0
    nop
    .align 4
u3_MOD:  .long 0x8C140000
u3_DASH: .long 0x68736144
u3_FLG:  .long 0x8C08E199
u3_ENT:  .long 0x8C140004
'''

def build(files):
    files, L = V2.build(files)
    L3 = J.place(files, [SRC], J.CAVES[3], L)
    for p in LPOOLS: J.put32(files, '1ST_READ.BIN', p, ENTRY, L3['UNLK'])
    L.update(L3)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

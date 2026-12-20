"""
JoJo HFTF v6 = v5 + no MODE SELECT (NORMAL / AUTO) after character select: always NORMAL; EASY MODE hidden in OPTION.

EASY MODE (save +0x14) only gates that box (HFTF state machine 0x8C147B02, test at 0x8C147B68; OFF -> state 2 =
straight on, as the original does with EASY MODE OFF). User 2026-12-18: skip it always and hide the option.
- 0x8C147B6C 'bf 0x8C147B72' -> nop: always the OFF path (any mode: ARCADE, VERSUS, ...).
- OPTION (91_MENU): TXTW also drops every text at y 128 (EASY MODE label + value; row removed from the red table);
  CURW at 0x8C144AD2 (where up/down movement meets, before the move sound jsr @r8): cursor 7 -> 6 (UP held) / 8,
  pool word in the dead padding 0x8C144ADC. The empty line stays (layout unchanged).
"""
import jpatch as J
import make_v3 as V3, make_v4 as V4, make_v5 as V5

VERSION = 6
ROWS6 = [r for r in V4.ROWS if r[0] != 128]

SRC = r'''
; ======== v6: OPTION cursor skips the hidden EASY MODE row (7)
CURW:
    mov r13,r0
    cmp/eq #7,r0
    bf c6_go
    mov.l @r9,r0
    tst #16,r0
    bt c6_dn
    bra c6_go
    mov #6,r13
c6_dn:
    mov #8,r13
c6_go:
    jsr @r8
    nop
    mov.l c6_RET,r0
    jmp @r0
    nop
    .align 4
c6_RET: .long 0x8C1444DE
'''

def build(files):
    files, L = V5.build(files)
    L6 = J.place(files, [V3.SRC, V4.src(ROWS6, hide=128), V5.SRC, SRC], J.CAVES[3])
    assert L6['UNLK'] == L['UNLK'] and L6['TXTW'] == L['TXTW']
    assert J.r32(files, '97_DASH.BIN', V5.ENT) == L['HCW']
    J.put32(files, '97_DASH.BIN', V5.ENT, L['HCW'], L6['HCW'])
    J.put16(files, '97_DASH.BIN', 0x8C147B6C, 0x8B01, 0x0009)
    M = '91_MENU.BIN'
    # 0x8C144AD2 mov.w (sound 0x16B),r4 stays; no pc-relative load in a delay slot (HW crash in the first v6-v10:
    # Deecy computed it from the slot address, real SH-4 does not)
    J.put16(files, M, 0x8C144AD4, 0x480B, 0xD101)     # mov.l @(0x8C144ADC),r1
    J.put16(files, M, 0x8C144AD6, 0x0009, 0x412B)     # jmp @r1 (CURW plays the sound and goes on to 0x8C1444DE)
    J.put16(files, M, 0x8C144AD8, 0xAD01, 0x0009)     # bra 0x8C1444DE -> nop (done by CURW)
    J.put32(files, M, 0x8C144ADC, 0x00090009, L6['CURW'])
    L.update(L6)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

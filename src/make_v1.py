"""
JoJo HFTF v1 - VGA: the game renders 640x240 as on a TV (240p) and the video chip doubles every line (480p signal).

Original: IP.BIN has no VGA flag (the BIOS refuses a VGA cable); forced VGA -> the game picks mode 0x31 (640x480) but draws
only 240 lines -> squashed picture. Same Kamui/Ninja library as SF3 3rd Strike -> port of SF3 v152:
- IP.BIN peripherals 01BBA00 -> 01BBA10 (VGA box supported) in track03 and track01.
- CBLW on pool 0x8C0101B0 (boot: cable check 0x8C01D0B2; 1 = VGA): VGA is remembered in VGAF, the game gets 0 (NTSC TV)
  -> mode table 0x8C016E10 entry 1 (0x10 = 640x240 progressive), mode index 0x8C049508 = 1 like an RGB / S-video console.
- LDW1 / LDW2 on the pools of the library mode setters (0x8C010194 -> 0x8C01E67C, 0x8C0111A4 -> 0x8C01E2D2): with VGAF a
  240-line mode -> 0x10 + line double (LD = 1), a 480 mode -> native VGA 0x31. After a 240-line call: FB_R_CTRL shadow
  0x8C0A6B1C |= 0x00800002 (VGA pixel clock + line double), video DAC 0x8C01E17C(0) = VGA.
- FILT replaces the library register writer 0x8C043284 (every pool): while LD, FB_R_CTRL gets 0x00800002 and the sync
  registers get the library's VGA values, so the monitor always sees 31 kHz.
"""
import struct, sys
import jpatch as J

VERSION = 1
CBLP, CBL = 0x8C0101B0, 0x8C01D0B2
WR = 0x8C043284
LIB1, LIB1P = 0x8C01E67C, 0x8C010194
LIB2, LIB2P = 0x8C01E2D2, 0x8C0111A4
SHADOW, DAC = 0x8C0A6B1C, 0x8C01E17C
VGA = [(0xCC, 0x00150208), (0xD0, 0x00000100), (0xD8, 0x020C0359), (0xDC, 0x00280208), (0xEC, 0x000000A8), (0xF0, 0x00280028)]   # JoJo lib native VGA (0x31) values, measured in Deecy (SF3: B5 / 38)

asm = open(J.os.path.join(J.HERE, 're', 'v152asm.txt')).read()
asm = asm.replace('0x8CF289E8', '0x%08X' % SHADOW).replace('0x8CD597AC', '0x%08X' % DAC)
asm = asm.replace('v152', 'v1 (port of SF3 v152)')
asm = asm.replace('0x%(LD)08X', 'V1_LD').replace('0x%(VGAF)08X', 'V1_VGAF')
SRC = asm % dict(LIB1=LIB1, LIB2=LIB2, CBL=CBL,
                 TAB=''.join('    .long 0x%X\n    .long 0x%08X\n' % kv for kv in VGA))
SRC += '    .align 4\nV1_LD:   .byte 0\nV1_VGAF: .byte 0\n    .align 2\n'

def wr_pools(f):
    return [J.BASES['1ST_READ.BIN'] + i for i in range(0, J.LBAS['1ST_READ.BIN'][1] - 3, 4) if struct.unpack_from('<I', f, i)[0] == WR]

def build(files):
    L = J.place(files, [SRC], J.CAVES[0])
    pools = wr_pools(files['1ST_READ.BIN'])
    assert len(pools) == 31, len(pools)   # 32 in the original, 0x8C030130 lies in the cave
    for p in pools: J.put32(files, '1ST_READ.BIN', p, WR, L['FILT'])
    J.put32(files, '1ST_READ.BIN', LIB1P, LIB1, L['LDW1'])
    J.put32(files, '1ST_READ.BIN', LIB2P, LIB2, L['LDW2'])
    J.put32(files, '1ST_READ.BIN', CBLP, CBL, L['CBLW'])
    for n in ('97_DASH.BIN', '91_MENU.BIN', '90_CAPLOGO.BIN'):     # no direct use of the patched functions elsewhere
        for v in (WR, LIB1, LIB2, CBL): assert struct.pack('<I', v) not in files[n], (n, hex(v))
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

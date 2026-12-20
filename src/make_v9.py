"""
JoJo HFTF v9 = v8 + USB/DC keyboard as a controller (fixed layout), either port.

The pad library parses only function 0x21 devices; a keyboard port gets a '(no device)' record (0x8C01B526).
Status record 0x8C09CB8C + 24*port (byte 2 = 0, byte 4 = 8: data), frame @(8,rec): +4 function 0x40000000 = keyboard,
+8 modifiers, LED, then 6 HID key codes at +10. ANAW9 (pool 0x8C013550, the game's 'get record' call) fills an
empty record of a keyboard port like a standard pad (id/support 0x000F06FE, on bits), so menus, BUTTON CONFIG (pad
letters X Y B A L R C Z D) and the fight treat it as a 9-button pad. Otherwise the v8 analog -> d-pad step.
Layout: arrows / W A S D / Space(up) = directions (left+right = neutral, up+down = up), U I O = X Y B (L M H),
J = A (STAND), K = L (taunt), L = R (L+M+H), M , . = C Z D (free by default), Enter / keypad Enter = START, Esc = B.
"""
import jpatch as J
import make_v7 as V7, make_v8 as V8

VERSION = 9
# HID code -> pad bit: C0 B1 A2 START3 UP4 DOWN5 LEFT6 RIGHT7 Z8 Y9 X10 D11 R16 L17
KEYS = [(0x52, 4), (0x51, 5), (0x50, 6), (0x4F, 7), (0x1A, 4), (0x16, 5), (0x04, 6), (0x07, 7), (0x2C, 4),
        (0x18, 10), (0x0C, 9), (0x12, 1), (0x0D, 2), (0x0E, 17), (0x0F, 16), (0x10, 0), (0x36, 8), (0x37, 11),
        (0x28, 3), (0x58, 3), (0x29, 1)]

SRC_E = r'''
; ======== v9: keyboard port -> pad record; else v8 analog step
ANAW9:
    sts.l pr,@-r15
    mov.l k9_GET,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    mov r0,r7
    mov.l @(4,r7),r1
    tst r1,r1
    bf k9_ana
    mov r4,r1
    add r1,r1
    add r4,r1
    shll2 r1
    shll r1
    mov.l k9_ST,r2
    add r2,r1
    mov.b @(2,r1),r0
    tst r0,r0
    bf k9_ret
    mov.b @(4,r1),r0
    cmp/eq #8,r0
    bf k9_ret
    mov.l @(8,r1),r1
    mov.l @(4,r1),r0
    mov.l k9_F40,r2
    cmp/eq r2,r0
    bf k9_ret
    add #10,r1
    mov #0,r5
    mov #6,r6
k9_k:
    mov.b @r1+,r2
    extu.b r2,r2
    tst r2,r2
    bt k9_n
    mov.l k9_TAB,r3
k9_t:
    mov.b @r3+,r0
    extu.b r0,r0
    tst r0,r0
    bt k9_n
    cmp/eq r2,r0
    mov.b @r3+,r0
    bf k9_t
    mov #1,r4
    .word 0x440D
    or r4,r5
k9_n:
    dt r6
    bf k9_k
    mov r5,r0
    and #192,r0
    mov #-64,r2
    extu.b r2,r2
    cmp/eq r2,r0
    bf k9_s2
    not r2,r2
    and r2,r5
k9_s2:
    mov r5,r0
    and #48,r0
    cmp/eq #48,r0
    bf k9_s3
    mov #-33,r2
    and r2,r5
k9_s3:
    mov.l k9_ID,r2
    mov.l r2,@r7
    mov.l r2,@(4,r7)
    mov.l r5,@(8,r7)
    not r5,r5
    mov.l r5,@(12,r7)
k9_ret:
    rts
    mov r7,r0
k9_ana:
    mov.l k9_ANA,r0
    jmp @r0
    nop
    .align 4
k9_GET: .long 0x8C01B8A4
k9_ST:  .long 0x8C09CB8C
k9_F40: .long 0x40000000
k9_ID:  .long 0x000F06FE
k9_TAB: .long KTAB
k9_ANA: .long ANA9
'''

SRC_F = r'''
; ======== v9: analog stick -> d-pad (v8 logic), r7 = record
ANA9:
    mov.l @(8,r7),r1
    mov #-16,r2
    extu.b r2,r2
    tst r2,r1
    bf a9_r
    mov r7,r3
    add #28,r3
    mov.w @r3+,r4
    mov.w @r3,r5
    mov #64,r2
    cmp/ge r2,r4
    bf a9_1
    mov #-128,r6
    extu.b r6,r6
    or r6,r1
a9_1:
    cmp/ge r2,r5
    bf a9_2
    mov #32,r6
    or r6,r1
a9_2:
    mov #-64,r2
    cmp/gt r4,r2
    bf a9_3
    mov #64,r6
    or r6,r1
a9_3:
    cmp/gt r5,r2
    bf a9_4
    mov #16,r6
    or r6,r1
a9_4:
    mov.l r1,@(8,r7)
a9_r:
    rts
    mov r7,r0
KTAB:
''' + ''.join('    .byte 0x%02X, %d\n' % k for k in KEYS) + '    .byte 0, 0\n    .align 4\n'

def build(files):
    files, L = V8.build(files)
    LF = J.place(files, [SRC_F], J.CAVES[5])
    LE = J.place(files, [SRC_E], J.CAVES[4], LF)
    J.put32(files, '1ST_READ.BIN', V8.POOL, L['ANAW'], LE['ANAW9'])
    L.update(LE); L.update(LF)
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

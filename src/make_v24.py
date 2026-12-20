"""
JoJo HFTF v24 = v23 + keyboard key map saved on the VMU (MEMORY CARD > SAVE / LOAD and the boot auto-load).

The save file JOJO_ADV_SYS is 4 blocks (0x800 B): header + 3 icons 0x680 B, then the 0x140 B system block (0x8C08E190)
-> 0x40 B are left at file offset 0x7C0 (always zero in original saves). 91_MENU builds the file in the buffer
0x8C1E4700 and reads it back there:
- save: 0x8C141C5E (copy 0x140 into buffer +0x680) -> KSAV: same copy, then 'KMP1' + KMAP[2][10] at buffer +0x7C0.
- load: 0x8C141D9E (MEMORY CARD LOAD) and 0x8C142260 (auto-load) -> KLD1 / KLD2: same copy back, then KLDX:
  with 'KMP1' the 20 keys are taken (Enter / Esc / Backspace / keypad Enter never; such a byte -> row empty),
  without it (old save) the default map U I O J K L W S A D is set.
Code in three unreferenced 1ST_READ chunks (checked at build with re/jrefs.py).
"""
import os, sys
import jpatch as J
import make_v23 as V23
from make_v7 import jump
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 're'))
from sh4asm import assemble

VERSION = 24
F1, FM = '1ST_READ.BIN', '91_MENU.BIN'
CH_A, CH_B, CH_C = (0x8C02BB22, 0x8C02BB8C), (0x8C02BA16, 0x8C02BA7E), (0x8C02BAB8, 0x8C02BB22)
MAGIC = 0x31504D4B          # 'KMP1'

SRC_A = r'''
KSAV:               ; MENU 0x8C141C5E: system block -> save buffer, then key map
    mov.w s_140,r0
    mov.l s_BUF,r1
    mov.l s_SYS,r2
    mov.l s_CPY,r3
    jsr @r3
    nop
    mov.l s_EXT,r1
    mov.l s_MAG,r0
    mov.l r0,@r1
    add #4,r1
    mov.l s_KM,r2
    mov #20,r3
s_l:
    mov.b @r2+,r0
    mov.b r0,@r1
    dt r3
    bf/s s_l
    add #1,r1
    mov.l s_BACK,r0
    jmp @r0
    nop
s_140: .word 0x140
    .align 4
s_BUF:  .long 0x8C1E4D80
s_SYS:  .long 0x8C08E190
s_CPY:  .long 0x8C01431C
s_EXT:  .long 0x8C1E4EC0
s_MAG:  .long %(MAGIC)d
s_KM:   .long KMAP
s_BACK: .long 0x8C141C6A
''' % {'MAGIC': MAGIC}

SRC_C = r'''
KLD1:               ; MENU 0x8C141D9E (MEMORY CARD LOAD)
    mov.l l_B1,r0
    bra KLD
    nop
KLD2:               ; MENU 0x8C142260 (auto-load)
    mov.l l_B2,r0
KLD:
    mov.l r0,@-r15
    mov.w l_140,r0
    mov.l l_SYS,r1
    mov.l l_BUF,r2
    mov.l l_CPY,r3
    jsr @r3
    nop
    mov.l l_X,r0
    jsr @r0
    nop
    mov.l @r15+,r0
    jmp @r0
    nop
l_140: .word 0x140
    .align 4
l_B1:  .long 0x8C141DAA
l_B2:  .long 0x8C14226C
l_SYS: .long 0x8C08E190
l_BUF: .long 0x8C1E4D80
l_CPY: .long 0x8C01431C
l_X:   .long KLDX
'''

SRC_B = r'''
KLDX:               ; key map from the read buffer (or defaults)
    mov.l x_EXT,r1
    mov.l x_KM,r2
    mov.l @r1+,r0
    mov.l x_MAG,r3
    cmp/eq r3,r0
    bt x_ok
    mov.l x_DEF,r1
x_ok:
    mov #20,r3
x_l:
    mov.b @r1+,r0
    extu.b r0,r0
    cmp/eq #0x28,r0
    bt x_bad
    cmp/eq #0x29,r0
    bt x_bad
    cmp/eq #0x2A,r0
    bt x_bad
    cmp/eq #0x58,r0
    bf x_put
x_bad:
    mov #0,r0
x_put:
    mov.b r0,@r2
    dt r3
    bf/s x_l
    add #1,r2
    rts
    nop
    .align 4
x_EXT: .long 0x8C1E4EC0
x_KM:  .long KMAP
x_MAG: .long %(MAGIC)d
x_DEF: .long KDEF
KDEF:
''' % {'MAGIC': MAGIC}

def put_chunk(files, lo, hi, src, labels):
    blobs, lab = assemble({lo: src}, extra_labels=labels)
    b = blobs[lo]; assert lo + len(b) <= hi, 'chunk %08X: %d bytes' % (lo, len(b))
    o = lo - J.BASES[F1]; files[F1][o:o + len(b)] = b
    print('chunk %08X..%08X: %d bytes' % (lo, hi, len(b)))
    return lab

def build(files):
    files, L = V23.build(files)
    from jrefs import refs
    cwd = os.getcwd(); os.chdir(os.path.dirname(os.path.abspath(__file__)))
    try:
        for lo, hi in (CH_A, CH_B, CH_C): assert not refs(lo, hi), 'chunk %08X has refs' % lo
    finally:
        os.chdir(cwd)
    import make_v22 as V22
    srcb = SRC_B + '    .byte ' + ', '.join('0x%02X' % k for k in V22.DEFAULT * 2) + '\n    .align 4\n'
    lb = put_chunk(files, CH_B[0], CH_B[1], srcb, {'KMAP': L['KV'] + 84})
    la = put_chunk(files, CH_A[0], CH_A[1], SRC_A, {'KMAP': L['KV'] + 84})
    lc = put_chunk(files, CH_C[0], CH_C[1], SRC_C, {'KLDX': lb['KLDX']})
    jump(files, FM, 0x8C141C5E, la['KSAV'])
    jump(files, FM, 0x8C141D9E, lc['KLD1'])
    jump(files, FM, 0x8C142260, lc['KLD2'])
    L.update({k: v for k, v in la.items() if k.isupper()}); L.update({k: v for k, v in lb.items() if k.isupper()}); L.update({k: v for k, v in lc.items() if k.isupper()})
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

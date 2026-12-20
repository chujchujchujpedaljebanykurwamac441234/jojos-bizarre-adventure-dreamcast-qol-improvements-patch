"""
JoJo HFTF v12 = v11 + BUTTON CONFIG row name CHOUHATSU -> TAUNT (OPTION 91_MENU 0x8C14B260, pause 97_DASH 0x8C327C18).
"""
import jpatch as J
import make_v11 as V11

VERSION = 12
STR = (('91_MENU.BIN', 0x8C14B260), ('97_DASH.BIN', 0x8C327C18))

def build(files):
    files, L = V11.build(files)
    for n, a in STR:
        o = a - J.BASES[n]
        assert bytes(files[n][o:o + 12]) == b'CHOUHATSU\0\0\0'
        files[n][o:o + 12] = b'TAUNT'.ljust(12, b'\0')
    return files, L

if __name__ == '__main__':
    J.main(VERSION, build)

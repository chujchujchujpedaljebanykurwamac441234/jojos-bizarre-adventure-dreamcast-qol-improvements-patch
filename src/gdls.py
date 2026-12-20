import sys, struct
import os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'jojo', 'track03.bin')   # original track03.bin
BASE = 45000
f = None
def sec(n):
    global f
    if f is None: f = open(T, 'rb')
    f.seek((n-BASE)*2352+16); return f.read(2048)
def listing():
    pvd = sec(BASE+16)
    root = pvd[156:156+34]
    lba = struct.unpack('<I', root[2:6])[0]; size = struct.unpack('<I', root[10:14])[0]
    out = []
    def walk(lba, size, path):
        data = b''.join(sec(lba+i) for i in range((size+2047)//2048))
        i = 0
        while i < len(data):
            l = data[i]
            if l == 0:
                i = (i//2048+1)*2048; continue
            rec = data[i:i+l]
            elba = struct.unpack('<I', rec[2:6])[0]; esz = struct.unpack('<I', rec[10:14])[0]
            flags = rec[25]; nl = rec[32]; name = rec[33:33+nl]
            if name not in (b'\x00', b'\x01'):
                n = name.decode('ascii','replace')
                if flags & 2: walk(elba, esz, path+n+'/')
                else: out.append((path+n, elba, esz))
            i += l
    walk(lba, size, '/')
    return out
def getfile(name):
    for n,l,s in listing():
        if n.split(';')[0].upper() == name.upper():
            return b''.join(sec(l+i) for i in range((s+2047)//2048))[:s]
if __name__ == '__main__':
    for n,l,s in listing(): print(f"{n:34s} lba={l:7d} size={s}")

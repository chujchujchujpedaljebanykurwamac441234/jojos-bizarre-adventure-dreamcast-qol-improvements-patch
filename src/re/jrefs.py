"""jrefs.py LO-HI ... : every reference into [lo,hi) from outside it: branches / pc-rel loads (1ST_READ) and 32-bit values
(any alignment 2) in 1ST_READ and all modules"""
import struct, sys
FILES=[('1ST_READ.BIN',0x8C010000),('90_CAPLOGO.BIN',0x8C140000),('91_MENU.BIN',0x8C140000),('95_JOJO.BIN',0x8C140000),('97_DASH.BIN',0x8C140000)]
def refs(lo,hi):
    out=[]
    for n,B in FILES:
        d=open('files/'+n,'rb').read()
        if n=='1ST_READ.BIN':
            for i in range(0,len(d)-1,2):
                a=B+i
                if lo<=a<hi: continue
                op=struct.unpack_from('<H',d,i)[0]; t=None
                if op>>12==0xD or op>>8==0xC7: t=(a&~3)+4+(op&0xFF)*4
                elif op>>12==0x9: t=a+4+(op&0xFF)*2
                elif op>>12 in (0xA,0xB):
                    dd=op&0xFFF; dd-=0x1000 if dd&0x800 else 0; t=a+4+dd*2
                elif op&0xFF00 in (0x8900,0x8B00,0x8D00,0x8F00):
                    dd=op&0xFF; dd-=0x100 if dd&0x80 else 0; t=a+4+dd*2
                if t is not None and lo<=t<hi: out.append((n,'%08X'%a,'%08X'%t))
        for i in range(0,len(d)-3,2):
            v=struct.unpack_from('<I',d,i)[0]&0xDFFFFFFF
            if lo<=v<hi and not (n=='1ST_READ.BIN' and lo<=B+i<hi): out.append((n,'ptr %08X'%(B+i),'%08X'%v))
    return out
if __name__=='__main__':
    for a in sys.argv[1:]:
        lo,hi=[int(x,16) for x in a.split('-')]
        r=refs(lo,hi); print(a, len(r), r[:12])

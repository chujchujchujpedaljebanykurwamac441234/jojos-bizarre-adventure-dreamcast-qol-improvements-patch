"""deadscan.py [minbytes] : chunks of 1ST_READ code (from after an rts+delay slot to the next rts+delay) that nothing
references: no branch / pc-rel load from outside the chunk, no 32-bit value (any 2-alignment, masked 0xDFFFFFFF) in any
file pointing into it. Conservative candidates, still to be checked by eye."""
import struct, sys
FILES=[('1ST_READ.BIN',0x8C010000),('90_CAPLOGO.BIN',0x8C140000),('91_MENU.BIN',0x8C140000),('95_JOJO.BIN',0x8C140000),('97_DASH.BIN',0x8C140000)]
B=0x8C010000; d=open('files/1ST_READ.BIN','rb').read()
CODE_END=0x8C049500 - B
MIN=int(sys.argv[1]) if len(sys.argv)>1 else 200
ops=[struct.unpack_from('<H',d,i)[0] for i in range(0,len(d)-1,2)]
# chunk boundaries: after rts (000B) + delay slot
bounds=[0]
for k in range(0,min(len(ops),CODE_END//2)-1):
    if ops[k]==0x000B: bounds.append((k+2)*2)
bounds.append(CODE_END)
tg=[]  # (target addr, source addr)
pl=[]  # pc-rel loads (target, source, size)
for k,op in enumerate(ops[:CODE_END//2]):
    a=B+2*k; t=None
    if op>>12==0xD: pl.append(((a&~3)+4+(op&0xFF)*4,a,4)); continue
    if op>>12==0x9: pl.append((a+4+(op&0xFF)*2,a,2)); continue
    if op>>8==0xC7: t=(a&~3)+4+(op&0xFF)*4
    elif op>>12 in (0xA,0xB):
        dd=op&0xFFF; dd-=0x1000 if dd&0x800 else 0; t=a+4+dd*2
    elif op&0xFF00 in (0x8900,0x8B00,0x8D00,0x8F00):
        dd=op&0xFF; dd-=0x100 if dd&0x80 else 0; t=a+4+dd*2
    if t is not None: tg.append((t,a))
import bisect
vals=[]
for n,BB in FILES:
    dd=open('files/'+n,'rb').read()
    for i in range(0,len(dd)-3,2):
        v=struct.unpack_from('<I',dd,i)[0]&0xDFFFFFFF
        if B<=v<B+CODE_END: vals.append((v, BB+i if n=='1ST_READ.BIN' else -1))
tg.sort(); vals.sort()
res=[]
for lo,hi in zip(bounds,bounds[1:]):
    lo+=B; hi+=B; lo0=lo
    # skip leading nops (padding)
    while lo<hi and ops[(lo-B)//2]==0x0009: lo+=2
    for t,src,sz in pl:
        if lo<=t<hi and not (lo<=src<hi): lo=max(lo,t+sz)
    lo=(lo+3)&~3
    while lo<hi and ops[(lo-B)//2]==0x0009: lo+=2
    if hi-lo<MIN: continue
    bad=0
    for arr in (tg,vals):
        i=bisect.bisect_left(arr,(lo0,-10))
        while i<len(arr) and arr[i][0]<hi:
            src=arr[i][1]
            if not (lo<=src<hi): bad+=1; break
            i+=1
        if bad: break
    if not bad: res.append((hi-lo,lo,hi))
for n,lo,hi in sorted(res,reverse=True)[:40]: print('%08X..%08X %5d'%(lo,hi,n))
print(len(res),'chunks, total',sum(r[0] for r in res))

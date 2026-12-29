import struct,sys,os,io
def parse_dat_names(b):
    cnt,ft,et,nt,st,hm=struct.unpack_from('<6I',b,4)
    offs=struct.unpack_from('<%dI'%cnt,b,ft)
    sizes=struct.unpack_from('<%dI'%cnt,b,st)
    p=nt; n=struct.unpack_from('<I',b,p)[0]; p+=4
    names=[]
    for i in range(n):
        e=b.index(b'\0',p); names.append(b[p:e].decode('latin1')); p=e+1
    return list(zip(names,offs,sizes))
p=sys.argv[1]
b=open(p,'rb').read()
print(p,len(b))
for n,o,s in parse_dat_names(b):
    print(' ',n,hex(o),s,b[o:o+16])
    if n.endswith('.wtb'):
        w=b[o:o+s]
        print('   WTB magic',w[:8])
        hdr=struct.unpack_from('<8I',w,0)
        print('   hdr',hdr)
        # try parse: id,unknown,numTex, then offsets
        # find WTB\0

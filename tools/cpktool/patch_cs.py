import re
p = 'CPK.cs'
s = open(p, encoding='utf-8-sig').read()
s = s.replace('using LibCRIComp;', '')
a = s.index('        unsafe static public byte[] CompressCRILAYLA')
b = s.index('        public static byte[] DecompressCRILAYLA', a)
stub = '        public static byte[] CompressCRILAYLA(byte[] input)\n        {\n            throw new NotSupportedException("store-only build");\n        }\n\n'
s = s[:a] + stub + s[b:]
open(p, 'w', encoding='utf-8').write(s)
print('patched')

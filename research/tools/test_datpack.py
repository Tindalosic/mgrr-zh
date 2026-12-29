# -*- coding: utf-8 -*-
import sys, os, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cpk import Cpk
from crilayla_final import decompress_crilayla
import datpack

CPK = 'GameData/data000.cpk'
cpk = Cpk(CPK)
files = cpk.list_files()
idx = {}
for f in files:
    key = (f.get('DirName') or '') + '/' + (f.get('FileName') or '')
    idx[key] = f
row = idx['ckmsg/ckmsg_codec_1st_us.dat']
off = row['FileOffset'] + 0x800
sz = row['FileSize']
raw = bytes(cpk.buf[off:off + sz])
print('row', row['FileOffset'], sz, row['ExtractSize'], raw[:8])
dec = decompress_crilayla(raw)
print('dec len', len(dec), 'sha', hashlib.sha256(dec).hexdigest()[:16])
base = 'MODDING/data000.cpk/ckmsg/nier2blender_extracted/ckmsg_codec_1st_us.dat'
import json
info = json.load(open(base + '/dat_info.json'))
ents = [(nm, open(base + '/' + nm, 'rb').read()) for nm in info['files']]
built = datpack.build_dat(ents)
print('built len', len(built), 'sha', hashlib.sha256(built).hexdigest()[:16])
print('EQUAL' if built == dec else 'DIFF')
if built != dec:
    n = min(len(built), len(dec))
    for i in range(n):
        if built[i] != dec[i]:
            print('first diff @0x%x built=%r dec=%r' % (i, built[i:i+16].hex(), dec[i:i+16].hex()))
            break

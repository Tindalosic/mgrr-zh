# -*- coding: utf-8 -*-
"""Dump ba0013.txt compressed bitstream + prefix for CRILAYLA analysis."""
import sys
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk

cpk = Cpk(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\GameData\data002.cpk')
for f in cpk.list_files():
    if f.get('FileName') == 'ba0013.txt':
        fs = f['FileSize']; es = f['ExtractSize']
        raw = cpk.buf[cpk.toc_offset + f['FileOffset']:cpk.toc_offset + f['FileOffset'] + fs]
        print(f"FileName=ba0013.txt FileSize={fs} ExtractSize={es}")
        print("header(16):", ' '.join('%02X' % x for x in raw[:16]))
        lz_decomp = int.from_bytes(raw[8:12], 'little')
        lz_comp = int.from_bytes(raw[12:16], 'little')
        print(f"lz_decomp_field={lz_decomp} (es-0x100={es-0x100})  lz_comp_field={lz_comp} (fs-0x110={fs-0x110})")
        bs = raw[16:16+lz_comp]
        prefix = raw[16+lz_comp:16+lz_comp+256]
        print(f"bitstream_len={len(bs)}  prefix_len={len(prefix)}")
        print("\n--- bitstream first 16 bytes hex ---")
        for i in range(0, min(32, len(bs)), 8):
            c = bs[i:i+8]
            print(f"{i:04X}:", ' '.join('%02X' % x for x in c))
        print("\n--- bitstream as MSB-first bits (first 160 bits) ---")
        bits = ''.join(f"{b:08b}" for b in bs[:20])
        for i in range(0, 160, 8):
            print(f"bit{i:03d}: {bits[i:i+8]}")
        print("\n--- 256-byte prefix (hex + ascii) ---")
        for i in range(0, 256, 16):
            c = prefix[i:i+16]
            h = ' '.join('%02X' % x for x in c)
            a = ''.join(chr(x) if 32 <= x < 127 else '.' for x in c)
            print(f"{i:04X}: {h:<47}  {a}")
        print("\n--- prefix last 48 bytes ascii ---")
        print(''.join(chr(x) if 32 <= x < 127 else '.' for x in prefix[-48:]))
        break

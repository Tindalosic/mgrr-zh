# -*- coding: utf-8 -*-
"""查看 ckmsg/*.dat 文本文件的 256 字节明文前缀,摸清 .dat 文本格式。"""
import sys
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk

def main(path):
    cpk = Cpk(path)
    files = cpk.list_files()
    # 找 ckmsg 目录下第一个压缩的 .dat 文件
    for f in files:
        fn = f.get('FileName','')
        d = f.get('DirName','')
        if d == 'ckmsg' and fn.endswith('.dat') and f.get('FileSize',0) != f.get('ExtractSize',0):
            abs_off = cpk.toc_offset + f['FileOffset']
            raw = cpk.buf[abs_off:abs_off+f['FileSize']]
            lz_comp = int.from_bytes(raw[12:16], 'little')
            prefix = raw[16+lz_comp:16+lz_comp+256]
            print(f"=== {fn}  FS={f['FileSize']} ES={f['ExtractSize']} ===")
            print("header:", ' '.join('%02X' % x for x in raw[:16]))
            print("--- 256 字节前缀 ---")
            for i in range(0, 256, 16):
                c = prefix[i:i+16]
                h = ' '.join('%02X' % x for x in c)
                a = ''.join(chr(x) if 32 <= x < 127 else '.' for x in c)
                print(f"{i:04X}: {h:<47}  {a}")
            break

if __name__ == '__main__':
    main(sys.argv[1])

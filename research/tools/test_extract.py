# -*- coding: utf-8 -*-
"""解压 data000.cpk 里的 ckmsg 对话 .dat,检查英文/中文、dump 内容。"""
import sys
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk
from crilayla_final import decompress_crilayla

def main(cpk_path, filename):
    cpk = Cpk(cpk_path)
    for f in cpk.list_files():
        if f.get('FileName') == filename:
            raw = cpk.buf[cpk.toc_offset + f['FileOffset']:cpk.toc_offset + f['FileOffset'] + f['FileSize']]
            out = decompress_crilayla(raw)
            print(f"{filename}: 解压 {len(out)} 字节 (期望 {f['ExtractSize']})  {'OK' if len(out)==f['ExtractSize'] else 'MISMATCH'}")
            # 输出前 600 字节,ASCII 可见
            seg = out[:600]
            print("--- 前600字节(ASCII视图) ---")
            print(''.join(chr(x) if 32 <= x < 127 else '.' for x in seg))
            # 检查是否有中文(GBK/UTF8 高字节)
            cjk = sum(1 for x in out if x >= 0x80)
            print(f"--- 高字节(可能中文)数量: {cjk} / {len(out)} ---")
            break

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

# -*- coding: utf-8 -*-
"""一次性:对 .dat 各段做 XOR 单字节密钥 + 常见编码探测,找正文。"""
import sys
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk
from crilayla_final import decompress_crilayla

def printable_ratio(b):
    if not b: return 0
    return sum(1 for x in b if 32 <= x < 127) / len(b)

def try_xor(data, label):
    best = []
    for k in range(256):
        r = printable_ratio(bytes(x ^ k for x in data[:8192]))
        best.append((r, k))
    best.sort(reverse=True)
    print(f"--- {label} XOR 前5密钥(可打印率) ---")
    for r, k in best[:5]:
        print(f"  key=0x{k:02X} 率={r:.3f}")
        # 打印前64字节的解密样例
        sample = bytes(x ^ k for x in data[:64])
        print('    ', ''.join(chr(x) if 32<=x<127 else '.' for x in sample))

def main():
    cpk = Cpk(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\GameData\data000.cpk')
    for f in cpk.list_files():
        if f.get('FileName')=='ckmsg_codec_1st_us.dat':
            raw = cpk.buf[cpk.toc_offset+f['FileOffset']:cpk.toc_offset+f['FileOffset']+f['FileSize']]
            out = decompress_crilayla(raw)
            # .mcd(0xB0起) / .bxm(0xE3F30) / .rad(0xE7990) 三段
            mcd = out[0xB0:0xE3F30]
            bxm = out[0xE3F30:0xE7990]
            rad = out[0xE7990:]
            try_xor(mcd, '.mcd段')
            try_xor(rad, '.rad段')
            break

if __name__ == '__main__':
    main()

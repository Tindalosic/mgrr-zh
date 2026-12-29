# -*- coding: utf-8 -*-
"""解析 .mcd 结构,找正文。"""
import sys, re
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk
from crilayla_final import decompress_crilayla

def main():
    cpk = Cpk(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\GameData\data000.cpk')
    for f in cpk.list_files():
        if f.get('FileName')=='ckmsg_codec_1st_us.dat':
            raw = cpk.buf[cpk.toc_offset+f['FileOffset']:cpk.toc_offset+f['FileOffset']+f['FileSize']]
            out = decompress_crilayla(raw)
            mcd_base = 0xB0
            mcd = out[mcd_base:0xE3F30]
            L = len(mcd)
            # 头部前若干 u32
            hdr = [int.from_bytes(mcd[i:i+4],'little') for i in range(0,64,4)]
            print('mcd 头部u32:', [hex(v) for v in hdr])
            # 假设 (offset,size) 对从第3个u32开始
            print('--- 各区段(假设偏移相对mcd起点) ---')
            for off, sz in [(hdr[2],hdr[3]), (hdr[4],hdr[5]), (hdr[6],hdr[7]), (hdr[8],hdr[9])]:
                if off < L and sz < L:
                    seg = mcd[off:off+min(sz,64)]
                    print(f'0x{off:X}({sz}B):', ''.join(chr(x) if 32<=x<127 else '.' for x in seg[:48]))
            # 找 mcd 里 0xFF 结尾的短串(可能是UTF16)
            # 直接扫 ASCII 串 >=4
            s = re.findall(rb'[\x20-\x7e]{4,}', mcd)
            print('mcd 全段可读ASCII串数:', len(s))
            for x in s[:20]: print('  ', x.decode('ascii','replace'))
            break

if __name__ == '__main__':
    main()

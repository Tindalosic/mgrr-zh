# -*- coding: utf-8 -*-
"""系统解析 .dat 消息文件结构,定位文本段与编码。"""
import sys, re
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk
from crilayla_final import decompress_crilayla

def dump(out, off, n=64, label=''):
    print(f'--- {label} @ 0x{off:X} ---')
    seg = out[off:off+n]
    print(' '.join('%02X'%x for x in seg[:48]))
    print(''.join(chr(x) if 32<=x<127 else '.' for x in seg[:48]))

def main():
    cpk = Cpk(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\GameData\data000.cpk')
    for f in cpk.list_files():
        if f.get('FileName')=='ckmsg_codec_1st_us.dat':
            raw = cpk.buf[cpk.toc_offset+f['FileOffset']:cpk.toc_offset+f['FileOffset']+f['FileSize']]
            out = decompress_crilayla(raw)
            L = len(out)
            print('文件长度', L)
            # 头部 0x2C 字节
            hdr = out[:0x2C]
            print('头部:', ' '.join('%02X'%x for x in hdr))
            # 头部各 u32 (小端)
            vals = [int.from_bytes(out[i:i+4],'little') for i in range(0, 0x2C, 4)]
            print('头部u32:', [hex(v) for v in vals])
            # 尾部 128 字节
            print('末尾128字节:', ' '.join('%02X'%x for x in out[L-128:]))
            # 找非零数据分布(按 0x1000 块统计非零率)
            print('非零数据块分布(每0x4000字节的非零字节数):')
            for base in range(0, L, 0x4000):
                blk = out[base:base+0x4000]
                nz = sum(1 for b in blk if b != 0)
                print(f'  0x{base:X}-0x{base+0x4000:X}: 非零 {nz}/{len(blk)}')
            break

if __name__ == '__main__':
    main()

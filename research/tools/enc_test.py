# -*- coding: utf-8 -*-
"""一次性: 多编码搜正文。"""
import sys, re
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk
from crilayla_final import decompress_crilayla

def find_utf16le(data, start, end):
    # UTF-16LE: ASCII+0x00 连续
    hits = []
    i = start
    while i < end - 1:
        j = i; chars = []
        while j < end - 1 and 32 <= data[j] < 127 and data[j+1] == 0:
            chars.append(chr(data[j])); j += 2
            if len(chars) > 60: break
        if len(chars) >= 6:
            hits.append((i - start, ''.join(chars))); i = j
        else: i += 1
    return hits

def find_shiftjis(data, start, end):
    hits = []
    i = start
    while i < end:
        j = i; buf = []
        while j < end:
            b = data[j]
            if 32 <= b < 127 or (0xA1 <= b <= 0xDF):
                buf.append(b); j += 1
            elif 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF:
                if j+1 < end:
                    buf.append(b); buf.append(data[j+1]); j += 2
                else: break
            else:
                break
        if len(buf) >= 6:
            try:
                s = bytes(buf).decode('shift_jis')
                hits.append((i - start, s))
            except: pass
            i = j
        else: i += 1
    return hits

def main():
    cpk = Cpk(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\GameData\data000.cpk')
    for f in cpk.list_files():
        if f.get('FileName')=='ckmsg_codec_1st_us.dat':
            raw = cpk.buf[cpk.toc_offset+f['FileOffset']:cpk.toc_offset+f['FileOffset']+f['FileSize']]
            out = decompress_crilayla(raw)
            mcd = out[0xB0:0xE3F30]
            rad = out[0xE7990:]
            for label, seg in (('.mcd', mcd), ('.rad', rad)):
                # 奇偶对齐各扫一次
                for align in (0, 1):
                    h = find_utf16le(seg, align, len(seg))
                    if h:
                        print(f"{label} UTF16LE(align={align}) 命中 {len(h)}:")
                        for off, s in h[:15]: print(f"   0x{off:X}: {s}")
                s = find_shiftjis(seg, 0, len(seg))
                if s:
                    print(f"{label} ShiftJIS 命中 {len(s)}:")
                    for off, t in s[:15]: print(f"   0x{off:X}: {t}")
            break

if __name__ == '__main__':
    main()

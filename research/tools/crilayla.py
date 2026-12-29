# -*- coding: utf-8 -*-
"""CRILAYLA 解压器 - 结构已破解: 16字节头 + LZ位流 + 256字节明文前缀。"""
import sys
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk


def crilayla_extract(file_bytes, extract_size):
    """file_bytes: 完整文件字节(含CRILAYLA头)。返回解压后字节。"""
    assert file_bytes[:8] == b'CRILAYLA', 'not CRILAYLA'
    lz_decomp = int.from_bytes(file_bytes[8:12], 'little')   # = extract_size - 0x100
    lz_comp = int.from_bytes(file_bytes[12:16], 'little')    # = file_size - 0x110
    header = 16
    bitstream = file_bytes[header:header + lz_comp]
    prefix = file_bytes[header + lz_comp:header + lz_comp + 0x100]
    assert lz_decomp + 0x100 == extract_size, f"size mismatch {lz_decomp}+256 != {extract_size}"
    return prefix + lz_decompress(bitstream, lz_decomp)


def lz_decompress(data, size, msb=False):
    out = bytearray()
    pos = 0

    def rb(n):
        nonlocal pos
        v = 0
        for _ in range(n):
            b = (data[pos >> 3] >> (7 - (pos & 7))) & 1 if msb else (data[pos >> 3] >> (pos & 7)) & 1
            v = (v << 1) | b
            pos += 1
        return v

    while len(out) < size:
        if rb(1) == 0:
            out.append(rb(8))
        else:
            # offset: 值位+停位交替
            offset = 0
            n = 0
            while True:
                n += 1
                offset = (offset << 1) | rb(1)
                if rb(1) == 0:
                    break
            offset += (1 << n) - 1
            # length
            length = 0
            n = 0
            while True:
                n += 1
                length = (length << 1) | rb(1)
                if rb(1) == 0:
                    break
            length += (1 << n) - 1
            length += 3
            start = len(out) - offset
            if start < 0 or offset == 0:
                return bytes(out), f"bad offset={offset} len_out={len(out)}"
            for _ in range(length):
                if len(out) >= size:
                    break
                out.append(out[start])
                start += 1
    return bytes(out[:size]), ''


def test():
    cpk = Cpk(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\GameData\data002.cpk')
    for f in cpk.list_files():
        if f.get('FileName') == 'ba0013.txt':
            fs = f['FileSize']; es = f['ExtractSize']
            raw = cpk.buf[cpk.toc_offset + f['FileOffset']:cpk.toc_offset + f['FileOffset'] + fs]
            for msb in (False, True):
                try:
                    out = crilayla_extract(raw, es)
                    # 但 lz_decompress 里 msb 未传入;这里直接测试结构
                except Exception as e:
                    out, _ = b'', str(e)
            # 直接测: 前缀 + lz
            lz_comp = int.from_bytes(raw[12:16], 'little')
            bs = raw[16:16+lz_comp]
            prefix = raw[16+lz_comp:16+lz_comp+256]
            for msb in (False, True):
                tail, err = lz_decompress(bs, es - 256, msb)
                full = prefix + tail
                print(f"msb={msb} prefix_len={len(prefix)} tail_len={len(tail)} err={err!r}")
                print("  head:", full[:120])
                print("  ascii:", ''.join(chr(x) if 32 <= x < 127 else '.' for x in full[:120]))
            break


if __name__ == '__main__':
    test()

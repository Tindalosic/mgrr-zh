# -*- coding: utf-8 -*-
"""CRILAYLA 暴力搜索 v5: 4种位序 × accumulate+base 编码。"""
import sys, itertools
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk


def make_rb(data, mode):
    pos = [0]
    # mode: 0=LSB流+LSB值, 1=MSB流+MSB值, 2=LSB流+MSB值(字节反转), 3=MSB流+LSB值(字节反转)
    def rb(n):
        v = 0
        for i in range(n):
            if mode in (0, 2):
                b = (data[pos[0] >> 3] >> (pos[0] & 7)) & 1  # LSB流
            else:
                b = (data[pos[0] >> 3] >> (7 - (pos[0] & 7))) & 1  # MSB流
            if mode in (1, 2):
                v = (v << 1) | b  # MSB值
            else:
                v |= b << i  # LSB值
            pos[0] += 1
        return v
    return rb


def try_decode(data, size, mode, lit_flag, order, minlen, base_mode):
    out = bytearray()
    rb = make_rb(data, mode)
    def varlen(start_n):
        val = 0
        n = start_n
        while n <= 32:
            val += rb(n)
            if rb(1) == 0:
                return val
            val += (1 << n) if base_mode == '2n' else ((1 << n) - 1)
            n += 1
        return None
    while len(out) < size:
        if rb(1) == lit_flag:
            out.append(rb(8))
        else:
            if order == 'off_len':
                off = varlen(1); ln = varlen(2)
            else:
                ln = varlen(2); off = varlen(1)
            if off is None or ln is None:
                return None
            ln += minlen
            start = len(out) - off
            if start < 0 or off <= 0:
                return None
            for _ in range(ln):
                if len(out) >= size:
                    break
                out.append(out[start])
                start += 1
    return bytes(out)


def main():
    cpk = Cpk(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\GameData\data002.cpk')
    for f in cpk.list_files():
        if f.get('FileName') == 'ba0013.txt':
            raw = cpk.buf[cpk.toc_offset+f['FileOffset']:cpk.toc_offset+f['FileOffset']+f['FileSize']]
            es = f['ExtractSize']
            lz_comp = int.from_bytes(raw[12:16], 'little')
            bs = raw[16:16+lz_comp]
            prefix = raw[16+lz_comp:16+lz_comp+256]
            best = []
            for mode, lit_flag, order, minlen, bm in itertools.product(range(4), [0, 1], ['off_len','len_off'], [2,3], ['2n','2n_1']):
                tail = try_decode(bs, es-256, mode, lit_flag, order, minlen, bm)
                if tail is None:
                    continue
                full = prefix + tail
                pr = sum(1 for x in full[256:] if 32 <= x < 127 or x in (9,10,13)) / max(1, len(full[256:]))
                best.append((pr, mode, lit_flag, order, minlen, bm, full[256:262]))
            best.sort(reverse=True)
            for pr, mode, lit_flag, order, minlen, bm, head in best[:8]:
                print(f"pr={pr:.3f} mode={mode} lit_flag={lit_flag} order={order} minlen={minlen} base={bm} head={head!r}")
            break

if __name__ == '__main__':
    main()

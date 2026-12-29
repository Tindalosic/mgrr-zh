# -*- coding: utf-8 -*-
"""CRILAYLA 暴力搜索 v4: 测试一元码(unary)变长编码。"""
import sys, itertools
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk


def make_rb(data, msb):
    pos = [0]
    def rb(n):
        v = 0
        for i in range(n):
            if msb:
                b = (data[pos[0] >> 3] >> (7 - (pos[0] & 7))) & 1
                v = (v << 1) | b
            else:
                b = (data[pos[0] >> 3] >> (pos[0] & 7)) & 1
                v |= b << i
            pos[0] += 1
        return v
    return rb


def try_decode(data, size, msb, lit_flag, order, enc, minlen):
    out = bytearray()
    rb = make_rb(data, msb)

    def unary():
        n = 0
        while rb(1) == 0:
            n += 1
            if n > 64:
                return None
        return n

    def read_val(enc):
        if enc == 'unary':
            return unary()
        elif enc == 'gamma':
            n = unary()
            if n is None:
                return None
            if n == 0:
                return 0
            return (1 << n) | rb(n) - 1  # 近似 gamma
        return None

    while len(out) < size:
        if rb(1) == lit_flag:
            out.append(rb(8))
        else:
            a = read_val(enc) if order == 'off_len' else None
            b = read_val(enc)
            a = a if a is not None else read_val(enc)
            if a is None or b is None:
                return None
            if order == 'off_len':
                off, ln = a, b + minlen
            else:
                ln, off = b + minlen, a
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
            for msb, lit_flag, order, enc, minlen in itertools.product([False, True], [0, 1], ['off_len','len_off'], ['unary'], [0,2,3]):
                tail = try_decode(bs, es-256, msb, lit_flag, order, enc, minlen)
                if tail is None:
                    continue
                full = prefix + tail
                pr = sum(1 for x in full[256:] if 32 <= x < 127 or x in (9,10,13)) / max(1, len(full[256:]))
                best.append((pr, msb, lit_flag, order, minlen, full[256:264]))
            best.sort(reverse=True)
            for pr, msb, lit_flag, order, minlen, head in best[:6]:
                print(f"pr={pr:.3f} msb={msb} lit_flag={lit_flag} order={order} minlen={minlen} head={head!r}")
            break

if __name__ == '__main__':
    main()

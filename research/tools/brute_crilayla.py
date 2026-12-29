# -*- coding: utf-8 -*-
"""CRILAYLA LZ 算法暴力搜索: 反推 offset/length 编码。"""
import sys, itertools
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk


def try_decode(data, size, msb, lit_flag, enc, minlen):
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
    def varlen(min_bits, base_mode):
        # 返回 (value) 或 None
        val = 0
        n = 0
        while True:
            n += 1
            if enc == 'v_stop':   # value bit then stop bit
                val = (val << 1) | rb(1)
                if rb(1) == 0:
                    break
            elif enc == 'stop_v':  # stop bit then value bit
                if rb(1) == 0:
                    break
                val = (val << 1) | rb(1)
            elif enc == 'gamma':   # unary zeros + value
                z = 0
                while rb(1) == 0:
                    z += 1
                    if z > 40:
                        return None
                val = rb(z + 1) - 1  # 近似
                n = z
                break
        if base_mode == '2n_1':
            return val + (1 << n) - 1
        elif base_mode == '2n':
            return val + (1 << n)
        elif base_mode == '0':
            return val
    while len(out) < size:
        f = rb(1)
        is_lit = (f == lit_flag)
        if is_lit:
            out.append(rb(8))
        else:
            off = varlen(1, '2n_1')
            ln = varlen(2, '2n_1')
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
            target = prefix + b'se'  # 期望 tail 以 'se' 开头
            for msb, lit_flag, enc, minlen in itertools.product([False, True], [0, 1], ['v_stop','stop_v'], [2,3,4]):
                tail = try_decode(bs, es-256, msb, lit_flag, enc, minlen)
                if tail is None:
                    continue
                full = prefix + tail
                ok = full[256:258] == b'se'
                pr = sum(1 for x in full[256:] if 32 <= x < 127 or x in (9,10,13)) / max(1,len(full[256:]))
                if ok or pr > 0.9:
                    print(f"msb={msb} lit_flag={lit_flag} enc={enc} minlen={minlen} -> start='{full[256:262]!r}' pr={pr:.3f}")
            break

if __name__ == '__main__':
    main()

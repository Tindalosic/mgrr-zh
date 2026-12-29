# -*- coding: utf-8 -*-
"""CRILAYLA 反推 v7: 加入 skip(前导跳过位) + 更多编码方案, 用 'se' 硬约束验证。"""
import sys, itertools
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk

def make_rb(data, msb, skip):
    pos = [skip]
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

def decode(bs, size, prefix, msb, skip, lit_flag, order, off_enc, len_enc, minlen):
    rb = make_rb(bs, msb, skip)
    out = bytearray(prefix)
    target = len(prefix) + size

    def varlen(enc, param):
        val = 0; n = 0
        if enc == 'fixed':
            return rb(param)
        if enc == 'vstop':
            while n < 40:
                n += 1
                val = (val << 1) | rb(1)
                if rb(1) == 0: break
            return val + (1 << n) - 1
        if enc == 'stopv':
            while n < 40:
                n += 1
                if rb(1) == 0: break
                val = (val << 1) | rb(1)
            return val + (1 << n) - 1
        if enc == 'gamma':
            z = 0
            while rb(1) == 0:
                z += 1
                if z > 40: return None
            return (1 << z) | rb(z) - 1
        if enc == 'expgolomb':
            z = 0
            while rb(1) == 0:
                z += 1
                if z > 40: return None
            return (1 << z) - 1 + rb(z)
        if enc == 'rice':
            q = 0
            while rb(1) == 1:
                q += 1
                if q > 40: return None
            return (q << param) | rb(param)
        if enc == 'escape':
            v = 0; k = param
            while True:
                b = rb(k)
                v += b
                if b != (1 << k) - 1: return v
                v += 1
        return None

    try:
        while len(out) < target:
            f = rb(1)
            if f == lit_flag:
                out.append(rb(8))
            else:
                if order == 'off_len':
                    off = varlen(off_enc, off_param); ln = varlen(len_enc, len_param)
                else:
                    ln = varlen(len_enc, len_param); off = varlen(off_enc, off_param)
                if off is None or ln is None or off <= 0:
                    return None
                ln += minlen
                start = len(out) - off
                if start < 0: return None
                for _ in range(ln):
                    if len(out) >= target: break
                    out.append(out[start]); start += 1
    except Exception:
        return None
    return bytes(out[len(prefix):])

off_param = 8; len_param = 4

def main():
    cpk = Cpk(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\GameData\data002.cpk')
    for f in cpk.list_files():
        if f.get('FileName') != 'ba0013.txt': continue
        raw = cpk.buf[cpk.toc_offset+f['FileOffset']:cpk.toc_offset+f['FileOffset']+f['FileSize']]
        es = f['ExtractSize']
        lz_comp = int.from_bytes(raw[12:16], 'little')
        bs = raw[16:16+lz_comp]
        prefix = raw[16+lz_comp:16+lz_comp+256]
        size = es - 256
        hits = []
        encs = ['vstop','stopv','gamma','expgolomb','rice','escape','fixed']
        for msb in (False, True):
            for skip in (0, 8, 16, 24, 32, 40, 48, 56):
                for lit_flag in (0, 1):
                    for order in ('off_len','len_off'):
                        for off_enc in encs:
                            for len_enc in encs:
                                for minlen in (2, 3):
                                    tail = decode(bs, size, prefix, msb, skip, lit_flag, order, off_enc, len_enc, minlen)
                                    if tail is None: continue
                                    se = tail[:2] == b'se'
                                    pr = sum(1 for x in tail if 32 <= x < 127 or x in (9,10,13)) / max(1, len(tail))
                                    if se or pr > 0.95:
                                        hits.append((pr, se, msb, skip, lit_flag, order, off_enc, len_enc, minlen, tail[:10]))
        hits.sort(key=lambda x: (x[1], x[0]), reverse=True)
        print(f"=== ba0013.txt size={size} hits={len(hits)} ===")
        for h in hits[:30]:
            print(f"se={h[1]} pr={h[0]:.3f} msb={h[2]} skip={h[3]} lit={h[4]} order={h[5]} off={h[6]} len={h[7]} minlen={h[8]} tail={h[9]!r}")
        break

if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
"""CRILAYLA LZ 编码反推: 全面搜索 offset/length 编码, 用 'se' 硬约束 + 文本率验证。"""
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

def make_reader(data, msb):
    rb = make_rb(data, msb)
    def read_fixed(n):
        return rb(n)
    def read_vstop(base_mode):
        val = 0; n = 0
        while n < 40:
            n += 1
            val = (val << 1) | rb(1)     # value bit
            if rb(1) == 0:               # stop bit 0 = stop
                break
        if base_mode == '2n_1': return val + (1 << n) - 1
        if base_mode == '2n': return val + (1 << n)
        return val
    def read_stopv(base_mode):
        val = 0; n = 0
        while n < 40:
            n += 1
            if rb(1) == 0: break         # stop bit first
            val = (val << 1) | rb(1)
        if base_mode == '2n_1': return val + (1 << n) - 1
        if base_mode == '2n': return val + (1 << n)
        return val
    def read_gamma():
        z = 0
        while rb(1) == 0:
            z += 1
            if z > 40: return None
        return (1 << z) | rb(z) - 1  # approx gamma: 2^z + value - 1
    def read_expand(start_n, base_mode, cont):
        # read n bits, then stop bit; cont bit value means continue
        val = 0; n = start_n
        while n <= 32:
            val += rb(n)
            if rb(1) != cont:
                return val
            val += (1 << n) if base_mode == '2n' else (1 << n) - 1
            n += 1
        return None
    return read_fixed, read_vstop, read_stopv, read_gamma, read_expand

def run_decode(bs, size, prefix, msb, lit_flag, order, off_enc, len_enc, minlen):
    read_fixed, read_vstop, read_stopv, read_gamma, read_expand = make_reader(bs, msb)
    out = bytearray(prefix)   # window includes prefix
    encs = {'fixed': read_fixed, 'vstop': read_vstop, 'stopv': read_stopv,
            'gamma': read_gamma}
    def rd(enc, *a):
        if enc == 'fixed': return read_fixed(a[0])
        if enc == 'vstop': return read_vstop(a[0])
        if enc == 'stopv': return read_stopv(a[0])
        if enc == 'gamma': return read_gamma()
        if enc.startswith('expand'): return read_expand(a[0], a[1], a[2])
        return None
    target = len(prefix) + size
    try:
        while len(out) < target:
            f = read_fixed(1)
            is_lit = (f == lit_flag)
            if is_lit:
                out.append(read_fixed(8))
            else:
                if order == 'off_len':
                    off = rd(off_enc, *off_args(off_enc))
                    ln = rd(len_enc, *len_args(len_enc))
                else:
                    ln = rd(len_enc, *len_args(len_enc))
                    off = rd(off_enc, *off_args(off_enc))
                if off is None or ln is None or off <= 0 or ln is None:
                    return None
                ln += minlen
                start = len(out) - off
                if start < 0:
                    return None
                for _ in range(ln):
                    if len(out) >= target: break
                    out.append(out[start]); start += 1
    except Exception:
        return None
    return bytes(out[len(prefix):len(prefix)+size])

def off_args(enc):
    if enc == 'fixed': return (8,)
    if enc == 'vstop': return ('2n_1',)
    if enc == 'stopv': return ('2n_1',)
    if enc == 'gamma': return ()
    if enc.startswith('expand'): return (1, '2n', 1)
    return ()

def len_args(enc):
    if enc == 'fixed': return (4,)
    if enc == 'vstop': return ('2n_1',)
    if enc == 'stopv': return ('2n_1',)
    if enc == 'gamma': return ()
    if enc.startswith('expand'): return (1, '2n', 1)
    return ()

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
        # first-pass: try encodings, validate tail starts with 'se'
        hits = []
        for msb in (False, True):
            for lit_flag in (0, 1):
                for order in ('off_len', 'len_off'):
                    for off_enc in ('fixed', 'vstop', 'stopv', 'gamma'):
                        for len_enc in ('fixed', 'vstop', 'stopv', 'gamma'):
                            for minlen in (2, 3):
                                tail = run_decode(bs, size, prefix, msb, lit_flag, order, off_enc, len_enc, minlen)
                                if tail is None: continue
                                ok = tail[:2] == b'se'
                                pr = sum(1 for x in tail if 32 <= x < 127 or x in (9,10,13)) / max(1, len(tail))
                                if ok or pr > 0.9:
                                    hits.append((pr, ok, msb, lit_flag, order, off_enc, len_enc, minlen, tail[:12]))
        hits.sort(reverse=True)
        print(f"=== ba0013.txt size={size} ===")
        for h in hits[:20]:
            print(f"pr={h[0]:.3f} se={h[1]} msb={h[2]} lit_flag={h[3]} order={h[4]} off={h[5]} len={h[6]} minlen={h[7]} tail={h[8]!r}")
        print(f"total hits: {len(hits)}")
        break

if __name__ == '__main__':
    main()

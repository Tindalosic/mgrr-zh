# -*- coding: utf-8 -*-
"""DAT container packer (port of MGRR2Blender2MGRR dat_dtt/exporter/export_dat.py).
build_dat(entries) -> bytes. entries: list of (basename, bytes) in original order.
"""
import struct, zlib, math


def _crc32(s):
    return zlib.crc32(s.encode('ascii')) & 0xFFFFFFFF


def _np2bits(x):
    return 1 if x == 0 else (x - 1).bit_length()


def _hash_data(names):
    n = len(names)
    pre = min(31, 32 - _np2bits(n))
    nbuck = 1 << (31 - pre)
    buckets = [-1] * nbuck
    hashes = []
    idx = list(range(n))
    for i, nm in enumerate(names):
        h = _crc32(nm.lower()) & 0x7FFFFFFF
        hashes.append(h)
    # original game tables: stable sort by bucket index (hash >> pre) only
    order = sorted(range(n), key=lambda i: hashes[i] >> pre)
    hashes2 = [hashes[i] for i in order]
    idx2 = [idx[i] for i in order]
    for i in range(n):
        b = hashes2[i] >> pre
        if buckets[b] == -1:
            buckets[b] = i
    out = bytearray()
    buckets_off = 16
    hashes_off = buckets_off + len(buckets) * 2
    idx_off = hashes_off + len(hashes2) * 4
    out += struct.pack('<IIII', pre, buckets_off, hashes_off, idx_off)
    for b in buckets:
        out += struct.pack('<h', b)
    for h in hashes2:
        out += struct.pack('<I', h)
    for i in idx2:
        out += struct.pack('<H', i)
    return bytes(out)


def build_dat(entries):
    names = [n for n, _ in entries]
    files = [d for _, d in entries]
    n = len(files)
    hash_data = _hash_data(names)
    exts = []
    for nm in names:
        e = nm.split('.')[-1]
        e = (e + '\x00\x00')[:3]
        exts.append(e + '\x00')
    ext_size = sum(len(e) for e in exts)
    name_len = max(len(nm) + 1 for nm in names)
    foff_tab = 32
    fext_off = foff_tab + n * 4
    fname_off = fext_off + ext_size
    fsize_off = fname_off + n * name_len + 4
    hmap_off = fsize_off + n * 4
    cur = ((hmap_off + len(hash_data) + 15) // 16) * 16
    offsets = []
    for d in files:
        offsets.append(cur)
        cur += len(d)
        cur = ((cur + 15) // 16) * 16
    out = bytearray(cur)
    out[0:4] = b'DAT\x00'
    struct.pack_into('<iiiiii', out, 4, n, foff_tab, fext_off, fname_off, fsize_off, hmap_off)
    p = foff_tab
    for o in offsets:
        struct.pack_into('<i', out, p, o); p += 4
    p = fext_off
    for e in exts:
        out[p:p + 4] = e.encode('ascii'); p += 4
    p = fname_off
    struct.pack_into('<i', out, p, name_len); p += 4
    for nm in names:
        b = nm.encode('ascii') + b'\x00'
        out[p:p + len(b)] = b
        p += name_len
    p = fsize_off
    for d in files:
        struct.pack_into('<I', out, p, len(d)); p += 4
    out[hmap_off:hmap_off + len(hash_data)] = hash_data
    for o, d in zip(offsets, files):
        out[o:o + len(d)] = d
    return bytes(out)

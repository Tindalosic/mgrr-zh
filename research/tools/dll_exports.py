# -*- coding: utf-8 -*-
"""解析 rusty_platinum_utils.dll 的 PE 导出表,列出导出函数名。"""
import struct

def parse_exports(path):
    b = open(path, 'rb').read()
    # DOS header
    e_lfanew = struct.unpack_from('<I', b, 0x3C)[0]
    # PE header
    (sig, machine, nsect, timedate, symptr, nsym, optsize, chars) = struct.unpack_from('<IHHIIIHH', b, e_lfanew)
    opt = e_lfanew + 24
    magic = struct.unpack_from('<H', b, opt)[0]
    # data directory (export = index 0)
    if magic == 0x20b:  # PE32+
        dd = opt + 112
    else:
        dd = opt + 96
    export_rva, export_size = struct.unpack_from('<II', b, dd)
    # map RVA to file offset (use first section)
    sec = e_lfanew + 24 + optsize
    sections = []
    for i in range(nsect):
        name = b[sec:sec+8].rstrip(b'\x00').decode('ascii','replace')
        vsize, vaddr, rsize, raddr = struct.unpack_from('<IIII', b, sec+8)
        sections.append((name, vaddr, vsize, raddr, rsize))
        sec += 40
    def rva_to_off(rva):
        for name, vaddr, vsize, raddr, rsize in sections:
            if vaddr <= rva < vaddr + max(vsize, rsize):
                return raddr + (rva - vaddr)
        return None
    exp_off = rva_to_off(export_rva)
    if exp_off is None:
        return []
    (_, _, _, name_rva, ordinal_base, nfuncs, nnames, addr_rva, nameptr_rva, ord_rva) = struct.unpack_from('<IIIIIIIIII', b, exp_off)
    names = []
    for i in range(nnames):
        np = rva_to_off(nameptr_rva + i*4)
        nr = struct.unpack_from('<I', b, np)[0]
        no = rva_to_off(nr)
        end = b.index(b'\x00', no)
        names.append(b[no:end].decode('ascii','replace'))
    return names

names = parse_exports(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\F-SERVO-v1.4.19-mgrr\data\flutter_assets\assets\rusty_platinum_utils\target\release\rusty_platinum_utils.dll')
print(f"导出函数数: {len(names)}")
for n in names:
    print(' ', n)

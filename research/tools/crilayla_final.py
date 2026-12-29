# -*- coding: utf-8 -*-
"""CRILAYLA 解压器 - 从 CriPakTools(esperknight/Xzonn) 源码移植。
位流从尾向头读,字节内从高位(bit7)往下读。"""
import sys
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk


def decompress_crilayla(data):
    """data: 完整文件字节(以 "CRILAYLA" 开头)。返回解压后字节。"""
    uncompressed_size = int.from_bytes(data[8:12], 'little')
    header_offset = int.from_bytes(data[12:16], 'little')

    result = bytearray(uncompressed_size + 0x100)
    result[0:0x100] = data[header_offset + 0x10: header_offset + 0x110]

    input_end = len(data) - 0x100 - 1
    input_offset = input_end
    output_end = 0x100 + uncompressed_size - 1
    bit_pool = 0
    bits_left = 0
    bytes_output = 0
    vle_lens = [2, 3, 5, 8]

    def get_bits(bit_count):
        nonlocal input_offset, bit_pool, bits_left
        out_bits = 0
        num_bits = 0
        while num_bits < bit_count:
            if bits_left == 0:
                bit_pool = data[input_offset]
                bits_left = 8
                input_offset -= 1
            bits_this = min(bits_left, bit_count - num_bits)
            out_bits = (out_bits << bits_this) | ((bit_pool >> (bits_left - bits_this)) & ((1 << bits_this) - 1))
            bits_left -= bits_this
            num_bits += bits_this
        return out_bits

    while bytes_output < uncompressed_size:
        if get_bits(1) > 0:
            backref = output_end - bytes_output + get_bits(13) + 3
            length = 3
            vle_level = 0
            while vle_level < len(vle_lens):
                this_level = get_bits(vle_lens[vle_level])
                length += this_level
                if this_level != ((1 << vle_lens[vle_level]) - 1):
                    break
                vle_level += 1
            if vle_level == len(vle_lens):
                while True:
                    this_level = get_bits(8)
                    length += this_level
                    if this_level != 255:
                        break
            for _ in range(length):
                result[output_end - bytes_output] = result[backref]
                backref -= 1
                bytes_output += 1
        else:
            result[output_end - bytes_output] = get_bits(8)
            bytes_output += 1

    return bytes(result)


def test():
    cpk = Cpk(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\GameData\data002.cpk')
    for f in cpk.list_files():
        if f.get('FileName') == 'ba0013.txt':
            raw = cpk.buf[cpk.toc_offset + f['FileOffset']:cpk.toc_offset + f['FileOffset'] + f['FileSize']]
            out = decompress_crilayla(raw)
            print(f"ba0013.txt: 解压后 {len(out)} 字节 (期望 {f['ExtractSize']})")
            seg = out[:200]
            print(''.join(chr(x) if 32 <= x < 127 else '.' for x in seg))
            # 校验尾部(前缀后)是否以 se 开头
            print("前缀末尾:", out[240:260])
            break


if __name__ == '__main__':
    test()

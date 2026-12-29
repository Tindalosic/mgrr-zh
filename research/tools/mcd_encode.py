# -*- coding: utf-8 -*-
"""MGR:R .mcd 编码器: 把解码后的文本(可替换为中文)重建为 .mcd 字节。

text_map: {event_id(int): [{'fontId':int, 'lines':[str,...]}, ...]}
保持原结构(段落数/行数), 只替换文本; 新字符(中文)自动分配新 glyphId。
布局与原文件一致: header + letters + messages + [段落+行 交错] + symbols + glyphs + fonts + events(无额外分隔)。
"""
import struct
from mcd import Mcd, SPACE, TERMINATOR

u32p = struct.Struct('<I')
u16p = struct.Struct('<H')
i16p = struct.Struct('<h')


class Encoder:
    def __init__(self, mcd: Mcd):
        self.m = mcd
        self.code2gid = dict(mcd.code2gid)
        self.gid2code = dict(mcd.gid2code)
        self.code2font = dict(mcd.code2font)
        self.max_gid = max(mcd.gid2code.keys()) if mcd.gid2code else -1

    def alloc_glyph(self, ch):
        code = ord(ch)
        if code in self.code2gid:
            return self.code2gid[code]
        self.max_gid += 1
        gid = self.max_gid
        self.code2gid[code] = gid
        self.gid2code[gid] = code
        return gid

    def encode(self, text_map):
        m = self.m
        struct_data = m.structure()

        # 1) 生成 letters blob + 每行 (letters_offset, count)
        letters_blob = bytearray()
        new_lines = []  # (letters_offset, count) 与结构遍历顺序一致
        for msg in struct_data:
            eid = msg['event_id']
            paras = text_map.get(eid)
            for pi, para in enumerate(msg['paragraphs']):
                if paras is not None and pi < len(paras):
                    lines_text = paras[pi].get('lines', [])
                else:
                    lines_text = [''.join(
                        chr(self.m.gid2code[c]) if c in self.m.gid2code
                        else (' ' if c == SPACE else '?')
                        for c, _ in ln['letters']) for ln in para['lines']]
                for li, text in enumerate(lines_text):
                    lo = len(letters_blob)
                    cnt = 0
                    for ch in text:
                        gid = SPACE if ch == ' ' else self.alloc_glyph(ch)
                        letters_blob += u16p.pack(gid)
                        letters_blob += i16p.pack(0)
                        cnt += 1
                    letters_blob += u16p.pack(TERMINATOR)
                    new_lines.append((lo, cnt))
        letters_blob += u16p.pack(0)  # 整个 letters 区末尾的 0x0000 终止

        # 2) 计算各区偏移(无额外分隔符, 段落+行交错)
        letters_start = 0x28
        messages_start = letters_start + len(letters_blob)
        messages_size = m.messages_count * 16
        pl_start = messages_start + messages_size  # 段落+行交错区起点
        # 交错区大小 = 每段20 + 每行24
        pl_size = sum(20 + len(p['lines']) * 24 for msg in struct_data for p in msg['paragraphs'])
        symbols_start = pl_start + pl_size
        symbols_size = len(self.gid2code) * 8
        glyphs_start = symbols_start + symbols_size
        glyphs_size = len(self.gid2code) * 40
        fonts_start = glyphs_start + glyphs_size
        fonts_size = m.fonts_count * 20
        events_start = fonts_start + fonts_size
        events_size = m.events_count * 40

        # 3) 组装
        out = bytearray()
        out += b'\x00' * 40  # header 占位
        out += letters_blob
        # 先算每个消息的段落起点
        msg_para_off = []
        cur = pl_start
        for msg in struct_data:
            msg_para_off.append(cur)
            for p in msg['paragraphs']:
                cur += 20 + len(p['lines']) * 24
        for mi, msg in enumerate(struct_data):
            out += u32p.pack(msg_para_off[mi])
            out += u32p.pack(len(msg['paragraphs']))
            out += u32p.pack(msg['seq'])
            out += u32p.pack(msg['event_id'])
        # 段落+行交错区
        line_iter = 0
        for mi, msg in enumerate(struct_data):
            para_off = msg_para_off[mi]
            for pi, para in enumerate(msg['paragraphs']):
                nlines = len(para['lines'])
                lines_off = para_off + 20  # 该段落首行紧跟段落
                out += u32p.pack(lines_off)
                out += u32p.pack(nlines)
                out += u32p.pack(para['vpos'])
                out += u32p.pack(para['hpos'])
                out += u32p.pack(para['font'])
                # 该段落的行
                pad_cum = 0
                for li in range(nlines):
                    lo, cnt = new_lines[line_iter]
                    line_iter += 1
                    out += u32p.pack(letters_start + lo)
                    out += u32p.pack(pad_cum)
                    out += u32p.pack(cnt)
                    out += u32p.pack(cnt + 1)
                    out += u32p.pack(para['lines'][li]['below'])
                    out += u32p.pack(para['lines'][li]['horiz'])
                    pad_cum += cnt
                para_off += 20 + nlines * 24
        # symbols
        for gid, code in sorted(self.gid2code.items(), key=lambda kv: kv[1]):
            out += u16p.pack(self.code2font.get(code, 3))
            out += u16p.pack(code)
            out += u32p.pack(gid)
        # glyphs
        g0 = m.glyphs_offset + 0 * 40 if 0 in m.gid2code else None
        for gid in sorted(self.gid2code.keys()):
            if gid in m.gid2code:
                out += m.data[m.glyphs_offset + gid * 40:m.glyphs_offset + gid * 40 + 40]
            elif g0 is not None:
                out += m.data[g0:g0 + 40]
            else:
                out += b'\x00' * 40
        # fonts, events
        out += m.data[m.fonts_offset:m.fonts_offset + fonts_size]
        out += m.data[m.events_offset:m.events_offset + events_size]

        # 回填 header
        header = struct.pack('<10I',
                             messages_start, m.messages_count,
                             symbols_start, len(self.gid2code),
                             glyphs_start, len(self.gid2code),
                             fonts_start, m.fonts_count,
                             events_start, m.events_count)
        out[:40] = header
        return bytes(out)


def encode_file(mcd_path, text_map):
    with open(mcd_path, 'rb') as f:
        m = Mcd(f.read())
    return Encoder(m).encode(text_map)

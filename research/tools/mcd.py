# -*- coding: utf-8 -*-
"""MGR:R .mcd 文件解析/解码/编码(格式来源 NierDocs/NierA_MCD.bt, 已验证)。

.mcd 结构(小端, 所有 offset 为文件内绝对偏移):
  Header(40字节, 10个u32): messages/symbols/glyphs/fonts/events 各 (offset, count)
  Letters区(0x28 到 messagesOffset): 文本按 [glyphId(u16)+kerning(i16)] 存, 每字符4字节
      特殊码: 0x8001=空格, 0x8000=终止/分隔, 0x8020=特殊(手柄按钮等)
  Messages(16B/条): [paragraphsOffset][paragraphsCount][seqNumber][eventId]
  Paragraphs(20B/条): [linesOffset][linesCount][vpos][hpos][font]
  Lines(24B/条): [lettersOffset][padding][lettersCount][length2][below][horiz]
  Symbols(8B/条): [fontId u16][code u16(unicode)][glyphId u32]
  Glyphs(40B/条): [textureId u32][u1 v1 u2 v2 width height above below horiz 各float]
  Fonts(20B/条): [id][width][height][below][horiz]
  Events(40B/条): [id][msgId][name[32]]
"""
import struct

SPACE = 0x8001
TERMINATOR = 0x8000

u32 = struct.Struct('<I')
u16 = struct.Struct('<H')
i16 = struct.Struct('<h')


class Mcd:
    def __init__(self, data):
        self.data = data
        self._parse_header()
        self._parse_symbols()
        self._parse_messages()

    def _parse_header(self):
        d = self.data
        self.messages_offset = u32.unpack_from(d, 0)[0]
        self.messages_count = u32.unpack_from(d, 4)[0]
        self.symbols_offset = u32.unpack_from(d, 8)[0]
        self.symbols_count = u32.unpack_from(d, 12)[0]
        self.glyphs_offset = u32.unpack_from(d, 16)[0]
        self.glyphs_count = u32.unpack_from(d, 20)[0]
        self.fonts_offset = u32.unpack_from(d, 24)[0]
        self.fonts_count = u32.unpack_from(d, 28)[0]
        self.events_offset = u32.unpack_from(d, 32)[0]
        self.events_count = u32.unpack_from(d, 36)[0]

    def _parse_symbols(self):
        d = self.data
        self.gid2code = {}   # glyphId -> unicode code point
        self.code2gid = {}   # code point -> glyphId
        self.code2font = {}  # code point -> fontId
        for i in range(self.symbols_count):
            o = self.symbols_offset + i * 8
            font_id = u16.unpack_from(d, o)[0]
            code = u16.unpack_from(d, o + 2)[0]
            gid = u32.unpack_from(d, o + 4)[0]
            self.gid2code[gid] = code
            self.code2gid[code] = gid
            self.code2font[code] = font_id

    def _parse_messages(self):
        d = self.data
        self.messages = []
        for i in range(self.messages_count):
            o = self.messages_offset + i * 16
            paragraphs_offset = u32.unpack_from(d, o)[0]
            paragraphs_count = u32.unpack_from(d, o + 4)[0]
            seq = u32.unpack_from(d, o + 8)[0]
            event_id = u32.unpack_from(d, o + 12)[0]
            self.messages.append({
                'paragraphs_offset': paragraphs_offset,
                'paragraphs_count': paragraphs_count,
                'seq': seq,
                'event_id': event_id,
            })

    def _read_letters(self, offset, count):
        d = self.data
        out = []
        for i in range(count):
            code = u16.unpack_from(d, offset + i * 4)[0]
            kern = i16.unpack_from(d, offset + i * 4 + 2)[0]
            if code == SPACE:
                out.append((' ', kern))
            elif code in self.gid2code:
                out.append((chr(self.gid2code[code]), kern))
            else:
                out.append(('<0x%x>' % code, kern))
        return out

    def _decode_paragraph(self, paragraphs_offset):
        d = self.data
        lines_offset = u32.unpack_from(d, paragraphs_offset)[0]
        lines_count = u32.unpack_from(d, paragraphs_offset + 4)[0]
        vpos = u32.unpack_from(d, paragraphs_offset + 8)[0]
        hpos = u32.unpack_from(d, paragraphs_offset + 12)[0]
        font = u32.unpack_from(d, paragraphs_offset + 16)[0]
        lines = []
        for li in range(lines_count):
            lo = lines_offset + li * 24
            letters_offset = u32.unpack_from(d, lo)[0]
            letters_count = u32.unpack_from(d, lo + 8)[0]
            letters = self._read_letters(letters_offset, letters_count)
            lines.append(''.join(ch for ch, _ in letters))
        return {'fontId': font, 'lines': lines}

    def decode(self):
        """返回 {eventId(hex字符串): [{'fontId':int, 'lines':[str,...]}, ...]}"""
        result = {}
        for m in self.messages:
            paras = []
            po = m['paragraphs_offset']
            for pi in range(m['paragraphs_count']):
                paras.append(self._decode_paragraph(po + pi * 20))
            key = '0x%x' % m['event_id']
            result.setdefault(key, []).extend(paras)
        return result

    def text(self, event_id):
        """按 event_id(int) 取解码文本段落列表。"""
        for m in self.messages:
            if m['event_id'] == event_id:
                return [self._decode_paragraph(m['paragraphs_offset'] + pi * 20)
                        for pi in range(m['paragraphs_count'])]
        return None

    def structure(self):
        """完整结构: 消息→段落→行, 保留全部布局参数与 kerning。
        返回 list of {
            'event_id': int, 'seq': int,
            'paragraphs': [{
                'font': int, 'vpos': int, 'hpos': int,
                'lines': [{
                    'letters': [(glyphId_or_special, kerning), ...],
                    'below': u32, 'horiz': u32, 'padding': u32,
                }]
            }]
        }
        """
        d = self.data
        result = []
        for m in self.messages:
            paras = []
            po = m['paragraphs_offset']
            for pi in range(m['paragraphs_count']):
                poff = po + pi * 20
                lines_offset = u32.unpack_from(d, poff)[0]
                lines_count = u32.unpack_from(d, poff + 4)[0]
                vpos = u32.unpack_from(d, poff + 8)[0]
                hpos = u32.unpack_from(d, poff + 12)[0]
                font = u32.unpack_from(d, poff + 16)[0]
                lines = []
                for li in range(lines_count):
                    lo = lines_offset + li * 24
                    letters_offset = u32.unpack_from(d, lo)[0]
                    padding = u32.unpack_from(d, lo + 4)[0]
                    letters_count = u32.unpack_from(d, lo + 8)[0]
                    below = u32.unpack_from(d, lo + 16)[0]
                    horiz = u32.unpack_from(d, lo + 20)[0]
                    letters = []
                    for i in range(letters_count):
                        code = u16.unpack_from(d, letters_offset + i * 4)[0]
                        kern = i16.unpack_from(d, letters_offset + i * 4 + 2)[0]
                        letters.append((code, kern))
                    lines.append({'letters': letters, 'below': below,
                                  'horiz': horiz, 'padding': padding})
                paras.append({'font': font, 'vpos': vpos, 'hpos': hpos, 'lines': lines})
            result.append({'event_id': m['event_id'], 'seq': m['seq'], 'paragraphs': paras})
        return result


def decode_file(path):
    with open(path, 'rb') as f:
        return Mcd(f.read()).decode()

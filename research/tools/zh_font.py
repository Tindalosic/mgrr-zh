# -*- coding: utf-8 -*-
"""MGR:R 中文字体图集生成 + DXT5(DDS) 编码 + WTB/DAT 打包 + mcd glyph 度量回填。

用法: python zh_font.py <mcd_path> <dtt_path> <out_mcd> <out_dtt> <chars_file|-> [font_path] [font_size]
  chars_file: 每行一个需要渲染的字符(UTF-8)。'-' 表示从 mcd 内所有 mcd 文本中提取(此处不实现)。
"""
import struct, io, sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------- DXT5 (BC3) encoder ----------------
def _rgb565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)

def _unpack565(c):
    r = ((c >> 11) & 31) * 255 // 31
    g = ((c >> 5) & 63) * 255 // 63
    b = (c & 31) * 255 // 31
    return r, g, b

def _block_bc3(block):  # block: (4,4,4) uint8 RGBA
    a = block[:, :, 3].astype(np.int32)
    a0, a1 = int(a.max()), int(a.min())
    if a0 == a1:
        alpha_idx = 0
        alpha_bits = 0
    else:
        # 8-alpha interpolated mode (a0 > a1)
        alpha_bits = 0
        for i in range(16):
            v = int(a[i // 4, i % 4])
            if v == a0: idx = 0
            elif v == a1: idx = 1
            else:
                # 找最近
                best = 0; bd = 1e9
                for k in range(2, 8):
                    val = ((8 - k) * a0 + (k - 1) * a1) / 7.0
                    d = abs(val - v)
                    if d < bd: bd = d; best = k
                idx = best
            alpha_bits |= (idx << (3 * i))
    # color block: use average of non-transparent pixels
    rgb = block[:, :, :3].reshape(16, 3).astype(np.int32)
    c0 = rgb.max(axis=0); c1 = rgb.min(axis=0)
    # 用最亮/最暗两个像素近似: 取平均与极值
    r0 = int(rgb[:, 0].mean()); g0 = int(rgb[:, 1].mean()); b0 = int(rgb[:, 2].mean())
    c0v = _rgb565(r0, g0, b0)
    # 第二端点: 略暗
    c1v = _rgb565(max(0, r0 - 8), max(0, g0 - 8), max(0, b0 - 8))
    if c0v <= c1v:
        c0v, c1v = c1v, c0v
    r0, g0, b0 = _unpack565(c0v); r1, g1, b1 = _unpack565(c1v)
    pal = [(r0, g0, b0), (r1, g1, b1),
           ((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3),
           ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3)]
    cbits = 0
    for i in range(16):
        px = rgb[i]
        best = 0; bd = 1e9
        for k in range(4):
            d = (px[0] - pal[k][0]) ** 2 + (px[1] - pal[k][1]) ** 2 + (px[2] - pal[k][2]) ** 2
            if d < bd: bd = d; best = k
        cbits |= (best << (2 * i))
    out = struct.pack('<BB', a0, a1) + alpha_bits.to_bytes(6, 'little') + struct.pack('<HH', c0v, c1v) + cbits.to_bytes(4, 'little')
    return out

def encode_dxt5(img):
    """img: RGBA PIL image, 宽高为4的倍数。返回 DXT5 数据(bytes)。"""
    w, h = img.size
    arr = np.array(img.convert('RGBA'), dtype=np.uint8)
    out = bytearray()
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            out += _block_bc3(arr[by:by + 4, bx:bx + 4, :])
    return bytes(out)

def make_dds(w, h, dxt5):
    hdr = bytearray()
    hdr += b'DDS '
    hdr += struct.pack('<I', 124)
    hdr += struct.pack('<I', 0x81007)
    hdr += struct.pack('<II', h, w)
    hdr += struct.pack('<I', w * h)  # pitchOrLinearSize
    hdr += struct.pack('<I', 0)      # depth
    hdr += struct.pack('<I', 0)      # mipMapCount
    hdr += b'\x00' * 44              # reserved1[11]
    hdr += struct.pack('<II', 32, 0x4) + b'DXT5' + struct.pack('<IIIII', 0, 0, 0, 0, 0)
    hdr += struct.pack('<I', 0x1000) + struct.pack('<I', 0) * 4
    assert len(hdr) == 128, len(hdr)
    return bytes(hdr) + dxt5

# ---------------- atlas ----------------
def render_atlas(glyphs, font_path, font_size, cell_h=39, pad=2, max_size=4096):
    """glyphs: list of (char, width). 返回 (PIL RGBA image, {char: (x,y,w,h)})"""
    font = ImageFont.truetype(font_path, font_size)
    ascent, descent = font.getmetrics()
    items = []
    for ch, w in glyphs:
        bbox = font.getbbox(ch)
        gw = max(1, bbox[2] - bbox[0])
        gh = max(1, bbox[3] - bbox[1])
        items.append((ch, w, gw, gh, bbox[0], bbox[1]))
    size = 256
    while True:
        pos = {}
        x = pad; y = pad; rowh = 0
        ok = True
        for ch, w, gw, gh, bx, by in items:
            if x + w + pad > size:
                x = pad; y += rowh + pad; rowh = 0
            if y + cell_h + pad > size:
                ok = False; break
            pos[ch] = (x, y)
            x += w + pad
            rowh = max(rowh, cell_h)
        if ok or size >= max_size:
            break
        size *= 2
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    for ch, w, gw, gh, bx, by in items:
        x, y = pos[ch]
        # 水平居中, 垂直居中于 cell_h
        dx = x + (w - gw) // 2 - bx
        dy = y + (cell_h - gh) // 2 - by
        dr.text((dx, dy), ch, font=font, fill=(255, 255, 255, 255))
    return img, pos, size

def wrap_lines(text, width_limit, adv):
    """按像素宽度折行(中文逐字, 英文按词)。"""
    lines = []
    cur = ''
    curw = 0
    i = 0
    while i < len(text):
        ch = text[i]
        # 英文单词整体
        if ch.isascii() and (ch.isalnum() or ch in "'-_"):
            j = i
            while j < len(text) and text[j].isascii() and (text[j].isalnum() or text[j] in "'-_"):
                j += 1
            word = text[i:j]
            ww = sum(adv(c) for c in word)
            if cur and curw + ww > width_limit:
                lines.append(cur); cur = ''; curw = 0
            cur += word; curw += ww
            i = j
            continue
        ww = adv(ch)
        if cur and curw + ww > width_limit:
            lines.append(cur); cur = ''; curw = 0
        cur += ch; curw += ww
        i += 1
    if cur or not lines:
        lines.append(cur)
    return lines

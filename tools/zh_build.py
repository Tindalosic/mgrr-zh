# -*- coding: utf-8 -*-
"""MGR:R 中文 ckmsg 构建器: 译文 -> .mcd + DXT5 atlas -> .wtb -> .dtt / .dat
用法: python zh_build.py [name ...]   (name 如 ckmsg_p118_us; 缺省全部)
输出: MODDING/build/<name>.dat, <name>.dtt, report.jsonl
原版 English CPK 只读; 不触碰游戏目录内文件。
"""
import os, sys, re, io, json, struct, time, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from mcd import Mcd
from zh_font import make_dds
import cpk as cpkmod
import crilayla_final

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
GAME_ROOT = os.environ.get('MGRR_GAME_DIR', os.path.abspath(os.path.join(REPO_ROOT, '..')))
TRANSLATION = os.path.join(REPO_ROOT, 'translation')
# Optional F-SERVO JSON exports and the untouched game archive.
MODDING = os.environ.get('MGRR_EXTRACT_DIR', os.path.join(GAME_ROOT, 'MODDING'))
OUTDIR = os.environ.get('MGRR_OUT_DIR', os.path.join(REPO_ROOT, 'build'))
CPKPATH = os.environ.get('MGRR_CPK', os.path.join(GAME_ROOT, 'GameData', 'data000.cpk'))
# MiSans is not redistributed here. Set MGRR_FONT, or install it for this user.
FONT_PATH = os.environ.get('MGRR_FONT', os.path.join(
    os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts', 'MiSans-Regular.ttf'))
FONT_SIZE = 30
H = 39
PAD = 2

BTN = {'B-Blade-Mode':100,'B-Ninja-Run':101,'B-Use-Subweapon':102,'B-Change-Focus':103,'B-Move':104,
       'B-Rotate-Camera':105,'B-Light-Attack':106,'B-Heavy-Attack':107,'B-Jump':108,'B-Interact':109,
       'B-Defensive-Offense':110,'C-B':2,'C-A':3,'C-Y':4,'C-X':5,'C-RB':6,'C-RT':7,'C-LB':8,'C-LT':9,
       'C-DPad-LR':12,'C-DPad-Up':13,'C-RStick-Press':18,'C-LStick':19,'C-LStick-Press':20,'C-Back':22,
       'C-Arrow-Up':23,'C-Arrow-Down':24}
RE_C = re.compile(r'\[c/0x8003:(\d+)\]')
RE_B = re.compile(r'\[b/([A-Za-z0-9\-]+)\]')
RE_S = re.compile(r'\[s/(.*?)/f:(\d+)\]')
SPECIAL = 0x8003
SPACE = 0x8001

def parse_line(text, gids, chars, errs):
    """返回 [(rawcode,kern)]; 普通字符分配 gid (font3)."""
    out = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == '[':
            m = RE_C.match(text, i)
            if m:
                out.append((SPECIAL, int(m.group(1)))); i = m.end(); continue
            m = RE_B.match(text, i)
            if m:
                nm = m.group(1)
                if nm not in BTN:
                    errs.append('unknown button [b/%s]' % nm); i = m.end(); continue
                out.append((SPECIAL, BTN[nm])); i = m.end(); continue
            m = RE_S.match(text, i)
            if m:
                for c in m.group(1):
                    if c == ' ':
                        out.append((SPACE, 3))
                    else:
                        g = gids.get(c)
                        if g is None:
                            g = len(chars); gids[c] = g; chars.append(c)
                        out.append((g, 0))
                i = m.end(); continue
        if ch == ' ':
            out.append((SPACE, 3))
        elif ch in '\r\n\t':
            errs.append('control char %r' % ch)
        else:
            g = gids.get(ch)
            if g is None:
                g = len(chars); gids[ch] = g; chars.append(ch)
            out.append((g, 0))
        i += 1
    return out

# ---------------- DXT5 (alpha only, RGB=white) ----------------
def encode_dxt5_alpha(arr):
    """arr: uint8 HxW alpha. 返回 BC3/DXT5 字节 (H,W 为4倍数)."""
    h, w = arr.shape
    assert h % 4 == 0 and w % 4 == 0
    blocks = arr.reshape(h // 4, 4, w // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16).astype(np.int16)
    n = blocks.shape[0]
    a0 = blocks.max(axis=1)
    a1 = blocks.min(axis=1)
    pal = np.empty((n, 8), dtype=np.int16)
    pal[:, 0] = a0; pal[:, 1] = a1
    for k in range(2, 8):
        pal[:, k] = ((8 - k) * a0 + (k - 1) * a1 + 3) // 7
    bits = np.zeros(n, dtype=np.uint64)
    for p in range(16):
        v = blocks[:, p]
        idx = np.abs(pal - v[:, None]).argmin(axis=1).astype(np.uint64)
        bits |= idx << np.uint64(3 * p)
    out = np.zeros((n, 16), dtype=np.uint8)
    out[:, 0] = a0.astype(np.uint8)
    out[:, 1] = a1.astype(np.uint8)
    for i in range(6):
        out[:, 2 + i] = ((bits >> np.uint64(8 * i)) & np.uint64(0xff)).astype(np.uint8)
    out[:, 8] = 0xff; out[:, 9] = 0xff   # color0=0xffff white, color1=0, all indices 0
    return out.tobytes()

# ---------------- glyph outline metrics ----------------
def glyph_metrics(chars, font, baseline_h=H):
    info = []
    for ch in chars:
        adv = int(font.getlength(ch) + 0.5)
        bb = font.getbbox(ch, anchor='ls')
        dx = max(0, -bb[0])
        w = max(adv + dx, bb[2] + dx, 1)
        info.append({'ch': ch, 'adv': max(adv, 1), 'dx': dx, 'W': w, 'bb': bb})
    return info

def plan_atlas(info, cell_h=H, pad=PAD, sizes=(256, 512, 1024, 2048, 4096)):
    order = sorted(range(len(info)), key=lambda i: (-info[i]['W'], i))
    best = None
    for tw in sizes:
        for th in sizes:
            area = tw * th
            key = (max(tw, th), area)
            if best is not None and key >= best[0]:
                continue
            x = pad; y = pad; rowh = 0
            pos = [None] * len(info)
            ok = True
            for i in order:
                w = info[i]['W']
                if x + w + pad > tw:
                    x = pad; y += rowh + pad; rowh = 0
                if x + w + pad > tw or y + cell_h + pad > th:
                    ok = False; break
                pos[i] = (x, y)
                x += w + pad
                rowh = max(rowh, cell_h)
            if ok:
                best = (key, max(tw, th), tw, th, pos)
    if best is None:
        raise RuntimeError('atlas does not fit up to 4096')
    return best[2], best[3], best[4]

def render_atlas(info, tw, th, pos, font, baseline=30):
    img = Image.new('L', (tw, th), 0)
    dr = ImageDraw.Draw(img)
    miny = 99; maxy = -99
    for it, (x, y) in zip(info, pos):
        dr.text((x + it['dx'], y + baseline), it['ch'], font=font, fill=255, anchor='ls')
        miny = min(miny, it['bb'][1]); maxy = max(maxy, it['bb'][3])
    return img, miny, maxy

# ---------------- MCD ----------------
def build_mcd(orig_mcd, jp, pt, font, font_size):
    m = Mcd(orig_mcd)
    st = m.structure()
    gids = {}; chars = []; errs = []
    msgs = []
    for msg in st:
        paras_out = []
        jps = jp['0x%x' % msg['event_id']]
        if len(jps) != len(msg['paragraphs']):
            raise ValueError('json paras mismatch event %x' % msg['event_id'])
        for pa, pj in zip(msg['paragraphs'], jps):
            zl = pt.get(tuple(pj['lines']))
            if zl is None:
                raise KeyError('untranslated %r' % (pj['lines'][:1],))
            if len(zl) != len(pa['lines']):
                raise ValueError('line count mismatch %r' % (pj['lines'][:1],))
            lines_out = []
            for z in zl:
                raw = parse_line(z, gids, chars, errs)
                lines_out.append(raw)
            paras_out.append({'vpos': pa['vpos'], 'lines': lines_out})
        msgs.append({'seq': msg['seq'], 'event_id': msg['event_id'], 'paras': paras_out})
    if errs:
        raise ValueError('parse errors: %r' % errs[:8])
    # letters blob
    blob = bytearray()
    entries = []
    for msg in msgs:
        for pa in msg['paras']:
            for raw in pa['lines']:
                rel = len(blob)
                for code, kern in raw:
                    blob += struct.pack('<Hh', code, kern)
                blob += struct.pack('<H', 0x8000)
                entries.append((rel, len(raw)))
    blob += struct.pack('<H', 0)
    LET = 40
    messages_start = LET + len(blob)
    pl_start = messages_start + 16 * len(msgs)
    # paragraphs + lines region
    pl = bytearray(); msg_table = bytearray(); ei = 0; cur = pl_start
    for msg in msgs:
        msg_table += struct.pack('<4I', cur, len(msg['paras']), msg['seq'], msg['event_id'])
        for pa in msg['paras']:
            n = len(pa['lines'])
            lines_off = cur + 20
            total = sum(len(r) for r in pa['lines'])
            pl += struct.pack('<5I', lines_off, n, pa['vpos'], total, 3)
            pad_cum = 0
            for li in range(n):
                rel, cnt = entries[ei]; ei += 1
                pl += struct.pack('<6I', LET + rel, pad_cum, cnt, cnt + 1, 39, 0)
                pad_cum += cnt
            cur += 20 + 24 * n
    assert ei == len(entries)
    symbols_start = pl_start + len(pl)
    n = len(chars)
    glyphs_start = symbols_start + n * 8
    fonts_start = glyphs_start + n * 40
    events_start = fonts_start + m.fonts_count * 20
    total_len = events_start + m.events_count * 8
    out = bytearray(total_len)
    struct.pack_into('<10I', out, 0, messages_start, len(msgs), symbols_start, n, glyphs_start, n,
                     fonts_start, m.fonts_count, events_start, m.events_count)
    out[LET:LET + len(blob)] = blob
    out[messages_start:messages_start + len(msg_table)] = msg_table
    out[pl_start:pl_start + len(pl)] = pl
    # symbols
    for gid, ch in enumerate(chars):
        struct.pack_into('<HHI', out, symbols_start + gid * 8, 3, ord(ch), gid)
    # glyphs
    infos = glyph_metrics(chars, font)
    tw, th, pos = plan_atlas(infos)
    texid = struct.unpack_from('<I', orig_mcd, m.glyphs_offset)[0]
    for gid, (ch, it, (x, y)) in enumerate(zip(chars, infos, pos)):
        W = it['W']
        struct.pack_into('<I9f', out, glyphs_start + gid * 40, texid,
                         x / tw, y / th, (x + W) / tw, (y + H) / th,
                         float(it['adv']), float(H), 0.0, 0.0, 0.0)
    out[fonts_start:fonts_start + m.fonts_count * 20] = orig_mcd[m.fonts_offset:m.fonts_offset + m.fonts_count * 20]
    out[events_start:events_start + m.events_count * 8] = orig_mcd[m.events_offset:m.events_offset + m.events_count * 8]
    return bytes(out), chars, infos, (tw, th, pos), texid

def make_wtb(orig_wtb, tw, th, dxt5, baseline_h=H):
    assert orig_wtb[:4] == b'WTB\0'
    hdr = bytearray(orig_wtb[:0x1000])
    struct.pack_into('<I', hdr, 0x40, 128 + len(dxt5))
    return bytes(hdr) + make_dds(tw, th, dxt5)

# ---------------- DAT (custom, mirrors original layout) ----------------
def parse_dat(d):
    assert d[:4] == b'DAT\0'
    n, fo, ex, no, so, ho = struct.unpack_from('<6i', d, 4)
    offs = struct.unpack_from('<%di' % n, d, fo)
    sizes = struct.unpack_from('<%dI' % n, d, so)
    nl = struct.unpack_from('<i', d, no)[0]
    names = []; datas = []
    for i in range(n):
        raw = d[no + 4 + i * nl:no + 4 + (i + 1) * nl]
        names.append(raw.split(b'\0')[0].decode('ascii'))
        datas.append(d[offs[i]:offs[i] + sizes[i]])
    return names, datas

def _align(x, a):
    return (x + a - 1) // a * a

def pack_dat(names, datas):
    from datpack import _crc32
    n = len(names)
    foff_tab = 32
    fext_off = foff_tab + n * 4
    exts = []
    for nm in names:
        e = nm.split('.')[-1][:3].ljust(3, '\0') + '\0'
        exts.append(e.encode('ascii'))
    ext_size = 4 * n
    name_len = max(len(nm) + 1 for nm in names)
    fname_off = fext_off + ext_size
    fsize_off = _align(fname_off + 4 + n * name_len, 4)
    hmap_off = fsize_off + n * 4
    pre = 31 - max(1, n.bit_length() - 1)
    nb = 1 << (31 - pre)
    buckets = [-1] * nb
    hs = [_crc32(nm.lower()) & 0x7fffffff for nm in names]
    order = sorted(range(n), key=lambda i: hs[i] >> pre)
    hs2 = [hs[i] for i in order]
    for pos, orig in enumerate(order):
        b = hs2[pos] >> pre
        if buckets[b] == -1:
            buckets[b] = pos
    hlen = 16 + 2 * nb + 4 * n + 2 * n
    cur = hmap_off + hlen
    offsets = []
    for nm, d in zip(names, datas):
        ext = nm.split('.')[-1].lower()
        if ext in ('dat', 'wtb'):
            cur = _align(cur, 4096)
        else:
            cur = _align(cur, 16)
        offsets.append(cur)
        cur += len(d)
        if ext in ('dat', 'wtb'):
            cur = _align(cur, 4096)
        else:
            cur = _align(cur, 16)
    total = _align(cur, 4096)
    out = bytearray(total)
    out[0:4] = b'DAT\0'
    struct.pack_into('<6i', out, 4, n, foff_tab, fext_off, fname_off, fsize_off, hmap_off)
    for i, o in enumerate(offsets):
        struct.pack_into('<i', out, foff_tab + i * 4, o)
    for i, e in enumerate(exts):
        out[fext_off + i * 4:fext_off + i * 4 + 4] = e
    p = fname_off
    struct.pack_into('<i', out, p, name_len); p += 4
    for nm in names:
        b = nm.encode('ascii') + b'\0'
        out[p:p + len(b)] = b; p += name_len
    for i, d in enumerate(datas):
        struct.pack_into('<I', out, fsize_off + i * 4, len(d))
    # hash map
    p = hmap_off
    struct.pack_into('<4I', out, p, pre, 16, 16 + 2 * nb, 16 + 2 * nb + 4 * n); p += 16
    for b in buckets:
        struct.pack_into('<h', out, p, b); p += 2
    for h in hs2:
        struct.pack_into('<I', out, p, h); p += 4
    for i in order:
        struct.pack_into('<H', out, p, i); p += 2
    assert p == hmap_off + hlen
    for o, d in zip(offsets, datas):
        out[o:o + len(d)] = d
    return bytes(out)

# ---------------- driver ----------------
class Builder:
    def __init__(self):
        t0 = time.time()
        self.cpk = cpkmod.Cpk(CPKPATH)
        self.rows = [r for r in self.cpk.list_files() if r['DirName'] == 'ckmsg']
        self.by = {r['FileName']: r for r in self.rows}
        corpus = {}
        for cf in ('para_corpus.jsonl', 'para_corpus_missing18.jsonl'):
            for l in open(os.path.join(TRANSLATION, 'source', cf), encoding='utf-8'):
                o = json.loads(l); corpus[o['i']] = o['lines']
        idx2zh = {}
        outs = [os.path.join(TRANSLATION, 'output', 'out', f) for f in sorted(os.listdir(os.path.join(TRANSLATION, 'output', 'out')))] + [os.path.join(TRANSLATION, 'output', 'out_missing18.jsonl')]
        for fp in outs:
            if fp.endswith('.jsonl'):
                for l in open(fp, encoding='utf-8'):
                    if l.strip():
                        o = json.loads(l); idx2zh[o['i']] = o['zh']
        self.pt = {tuple(v): idx2zh[k] for k, v in corpus.items() if k in idx2zh}
        self.missing = sum(1 for k in corpus if k not in idx2zh)
        self.src18 = {x['name']: x for x in json.load(open(os.path.join(TRANSLATION, 'source', 'missing18_source.json'), encoding='utf-8'))}
        self.font = ImageFont.truetype(FONT_PATH, FONT_SIZE)
        print('init %.1fs corpus=%d' % (time.time() - t0, len(self.pt)), flush=True)

    def original(self, fn):
        r = self.by[fn]
        raw = self.cpk.buf[r['FileOffset'] + 0x800:r['FileOffset'] + 0x800 + r['FileSize']]
        return crilayla_final.decompress_crilayla(raw)

    def build(self, base):
        """base 如 ckmsg_p118_us (无扩展)."""
        datname = base + '.dat'; dttname = base + '.dtt'
        # ---- DAT ----
        orig_dat = self.original(datname)
        names, datas = parse_dat(orig_dat)
        mi = [i for i, nm in enumerate(names) if nm.lower().endswith('.mcd')][0]
        orig_mcd = datas[mi]
        stem = os.path.splitext(names[mi])[0]
        jpath = os.path.join(MODDING, stem + '.mcd.json')
        if os.path.exists(jpath):
            jp = json.load(open(jpath, encoding='utf-8'))
        else:
            nm = base[len('ckmsg_'):-len('_us')]
            msgs = self.src18[nm]['msgs']
            jp = {}
            for msg in msgs:
                key = '0x%x' % msg['event_id']
                if key in jp:
                    # pd30/pd40/pd50 有重复 event_id 的事件，经核对文本逐字相同，共用同一译文
                    continue
                jp[key] = [{'fontId': pa.get('font', 3), 'lines': pa['lines']} for pa in msg['paras']]
        new_mcd, chars, infos, layout, texid = build_mcd(orig_mcd, jp, self.pt, self.font, FONT_SIZE)
        datas2 = list(datas); datas2[mi] = new_mcd
        new_dat = pack_dat(names, datas2)
        # ---- DTT ----
        orig_dtt = self.original(dttname)
        wnames, wdatas = parse_dat(orig_dtt)
        assert len(wdatas) == 1 and wdatas[0][:4] == b'WTB\0'
        tw, th, pos = layout
        img, miny, maxy = render_atlas(infos, tw, th, pos, self.font)
        arr = np.array(img, dtype=np.uint8)
        dxt5 = encode_dxt5_alpha(arr)
        new_wtb = make_wtb(wdatas[0], tw, th, dxt5)
        new_dtt = pack_dat(wnames, [new_wtb])
        open(os.path.join(OUTDIR, base + '.dat'), 'wb').write(new_dat)
        open(os.path.join(OUTDIR, base + '.dtt'), 'wb').write(new_dtt)
        return {'name': base, 'glyphs': len(chars), 'atlas': [tw, th], 'dds': len(dxt5),
                'orig_mcd': len(orig_mcd), 'new_mcd': len(new_mcd), 'orig_wtb': len(wdatas[0]), 'new_wtb': len(new_wtb),
                'orig_dat': len(orig_dat), 'new_dat': len(new_dat), 'orig_dtt': len(orig_dtt), 'new_dtt': len(new_dtt),
                'bbox_y': [miny, maxy], 'texid': texid, 'chars': ''.join(chars)}

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    args = sys.argv[1:]
    b = Builder()
    if args:
        bases = args
    else:
        bases = []
        for r in sorted(b.rows, key=lambda r: r['FileName']):
            if r['FileName'].endswith('_us.dat'):
                bases.append(r['FileName'][:-4])
    rep = []
    for base in bases:
        t0 = time.time()
        if (base + '.dtt') not in b.by:
            print('SKIP %-32s 原版缺 %s.dtt，保留原文件' % (base, base), flush=True)
            continue
        info = b.build(base)
        info['sec'] = round(time.time() - t0, 2)
        rep.append(info)
        print('OK %-32s glyphs=%4d atlas=%dx%d mcd %d->%d dat %d->%d dtt %d->%d %.1fs' % (
            base, info['glyphs'], info['atlas'][0], info['atlas'][1], info['orig_mcd'], info['new_mcd'],
            info['orig_dat'], info['new_dat'], info['orig_dtt'], info['new_dtt'], info['sec']), flush=True)
    with open(os.path.join(OUTDIR, 'report_%s.json' % ('sample' if args else 'all')), 'w', encoding='utf-8') as f:
        json.dump([{k: v for k, v in r.items() if k != 'chars'} for r in rep], f, ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()

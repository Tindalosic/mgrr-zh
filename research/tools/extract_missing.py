# -*- coding: utf-8 -*-
"""提取 F-SERVO 未导出的 18 个 ckmsg 的英文/日文原文 -> TRANS/missing18_source.json
解码规则: <0x8000 普通 glyph; 0x8001 空格; 0x8003 图标参数 -> [c/0x8003:N]。
已有 corpus 的整段 lines 元组直接复用, 不重复进入翻译队列。
"""
import os, sys, json, struct, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zh_build as Z
from mcd import Mcd
ROOT = Z.ROOT
NAMES = 'p091 p092 p110 p440 p460 pc20 pc30 pc40 pc50 pc60 pc75 pd20 pd30 pd40 pd50 pd60 pe28 pf11'.split()

def decode_letters(m, mcd, st):
    syms = {}
    for i in range(m.symbols_count):
        f, u, g = struct.unpack_from('<HHI', mcd, m.symbols_offset + i * 8)
        syms[g] = chr(u)
    out = []
    for msg in st:
        paras = []
        for pa in msg['paragraphs']:
            zl = []
            for ln in pa['lines']:
                s = ''
                for c, k in ln['letters']:
                    if c == 0x8001: s += ' '
                    elif c == 0x8003: s += '[c/0x8003:%d]' % k
                    else: s += syms.get(c, '\ufffd')
                zl.append(s)
            paras.append({'font': pa['font'], 'vpos': pa['vpos'], 'lines': zl})
        out.append({'event_id': msg['event_id'], 'seq': msg['seq'], 'paras': paras})
    return out

def main():
    b = Z.Builder()
    existing = {}
    for l in open(os.path.join(ROOT, 'TRANS', 'para_corpus.jsonl'), encoding='utf-8'):
        o = json.loads(l); existing[tuple(o['lines'])] = o['i']
    newq = []; by = {}; nxt = len(existing)
    # renumber cleanly from max existing id + 1
    maxid = max(existing.values())
    nxt = maxid + 1
    allmsgs = []
    stats = []
    for nm in NAMES:
        r = b.original('ckmsg_%s_us.dat' % nm); ns, ds = Z.parse_dat(r); mcd = ds[0]; m = Mcd(mcd); st = m.structure()
        msgs = decode_letters(m, mcd, st)
        allmsgs.append({'name': nm, 'stem': ns[0][:-4], 'msgs': msgs})
        tot = 0; reused = 0; chars = 0
        for msg in msgs:
            for pa in msg['paras']:
                tot += 1
                t = tuple(pa['lines'])
                if t in existing:
                    reused += 1
                else:
                    i = existing.get(t)
                    if i is None:
                        i = nxt; existing[t] = i; nxt += 1
                        newq.append({'i': i, 'lines': pa['lines'], 'src': 'ckmsg_' + nm})
                    chars += sum(len(x) for x in pa['lines'])
        stats.append((nm, len(msgs), tot, reused, chars))
    json.dump(allmsgs, open(os.path.join(ROOT, 'TRANS', 'missing18_source.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    with open(os.path.join(ROOT, 'TRANS', 'para_corpus_missing18.jsonl'), 'w', encoding='utf-8') as f:
        for o in newq:
            f.write(json.dumps(o, ensure_ascii=False) + '\n')
    for s in stats: print('%s msgs=%d paras=%d reused=%d newchars=%d' % s)
    print('new unique paragraphs', len(newq), 'chars', sum(sum(len(x) for x in o['lines']) for o in newq))

if __name__ == '__main__':
    main()

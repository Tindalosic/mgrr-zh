# -*- coding: utf-8 -*-
"""用标准 XML 解析器正确读取 xlsx 的译名决定。"""
import zipfile, sys
import xml.etree.ElementTree as ET

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'

def read_xlsx(path):
    with zipfile.ZipFile(path) as z:
        ss = []
        if 'xl/sharedStrings.xml' in z.namelist():
            root = ET.fromstring(z.read('xl/sharedStrings.xml'))
            for si in root.iter(NS + 'si'):
                # 拼接 si 内所有 <t>
                text = ''.join(t.text or '' for t in si.iter(NS + 't'))
                ss.append(text)
        sroot = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    rows = []
    for row in sroot.iter(NS + 'row'):
        vals = {}
        for c in row.iter(NS + 'c'):
            ref = c.get('r') or ''
            col = ''.join(ch for ch in ref if ch.isalpha())
            t = c.get('t')
            if t == 's':
                v = c.find(NS + 'v')
                idx = int(v.text) if v is not None and v.text else 0
                val = ss[idx] if idx < len(ss) else ''
            elif t == 'inlineStr':
                val = ''.join(tt.text or '' for tt in c.iter(NS + 't'))
            else:
                v = c.find(NS + 'v')
                val = v.text if v is not None else ''
            vals[col] = val
        if vals:
            rows.append(vals)
    return rows

def main(path):
    rows = read_xlsx(path)
    out = []
    out.append(f"共 {len(rows)} 行\n")
    for r in rows[1:]:
        src = r.get('B','')
        dec = r.get('F','')
        rec = r.get('C','')
        if not src or not src.strip():
            continue
        out.append(f"{src}  =>  {dec if dec and dec.strip() else '(未填)'}")
    text = '\n'.join(out)
    with open(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools\译名决定.txt', 'w', encoding='utf-8') as f:
        f.write(text)
    print(f"OK {len(rows)} 行")

if __name__ == '__main__':
    main(sys.argv[1])

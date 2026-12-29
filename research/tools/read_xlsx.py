# -*- coding: utf-8 -*-
"""读取译名表 xlsx(支持 sharedStrings)。"""
import zipfile, re, sys

def read_xlsx(path):
    with zipfile.ZipFile(path) as z:
        # shared strings
        ss = []
        if 'xl/sharedStrings.xml' in z.namelist():
            sxml = z.read('xl/sharedStrings.xml').decode('utf-8')
            ss = re.findall(r'<t[^>]*>(.*?)</t>', sxml, re.S)
            ss = [s.replace('&amp;','&').replace('&lt;','<').replace('&gt;','>').replace('&quot;','"') for s in ss]
        xml = z.read('xl/worksheets/sheet1.xml').decode('utf-8')
    def unescape(s):
        return s.replace('&amp;','&').replace('&lt;','<').replace('&gt;','>').replace('&quot;','"')
    rows = []
    for row in re.findall(r'<row\b[^>]*>(.*?)</row>', xml, re.S):
        cells = re.findall(r'<c\b[^>]*>.*?</c>', row, re.S)
        vals = {}
        for c in cells:
            m = re.search(r'r="([A-Z]+)\d*"', c)
            if not m:
                continue
            col = m.group(1)
            if 't="s"' in c:
                vm = re.search(r'<v>(.*?)</v>', c, re.S)
                idx = int(vm.group(1)) if vm else 0
                val = ss[idx] if idx < len(ss) else ''
            elif 't="inlineStr"' in c:
                tm = re.search(r'<t[^>]*>(.*?)</t>', c, re.S)
                val = unescape(tm.group(1)) if tm else ''
            else:
                vm = re.search(r'<v>(.*?)</v>', c, re.S)
                val = unescape(vm.group(1)) if vm else ''
            vals[col] = val
        if vals:
            rows.append(vals)
    return rows

def col_index(col):
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - 64)
    return n - 1

def main(path):
    rows = read_xlsx(path)
    lines = []
    lines.append(f"共 {len(rows)} 行")
    for r in rows:
        cat = r.get('A','')
        src = r.get('B','')
        rec = r.get('C','')
        alt = r.get('D','')
        dec = r.get('F','')
        if not src:
            continue
        lines.append(f"[{cat}] {src}")
        lines.append(f"    建议={rec}  备选={alt}")
        if dec:
            lines.append(f"    [你的决定] = {dec}")
        else:
            lines.append(f"    (未填决定)")
    out = '\n'.join(lines)
    with open(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools\译名决定.txt', 'w', encoding='utf-8') as f:
        f.write(out)
    print(f"OK, {len(rows)} 行, 已写入 译名决定.txt")

if __name__ == '__main__':
    main(sys.argv[1])

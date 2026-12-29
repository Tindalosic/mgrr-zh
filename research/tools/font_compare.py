# -*- coding: utf-8 -*-
"""对比英文版 vs 3DM版的字体文件(.wtb/.dtt),提取3DM改过的字体。"""
import sys, os
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk

def list_fonts(cpk_path, label):
    cpk = Cpk(cpk_path)
    files = cpk.list_files()
    fonts = {}
    for f in files:
        fn = f.get('FileName','')
        d = f.get('DirName','')
        if fn.lower().endswith(('.wtb','.dtt')) and ('font' in fn.lower() or 'mess' in fn.lower() or 'title' in fn.lower() or 'custom' in fn.lower() or 'hud' in fn.lower() or 'core' in d.lower() or 'ui' in d.lower()):
            key = (d, fn)
            fonts[key] = (f.get('FileSize'), f.get('ExtractSize'))
    print(f"--- {label}: {len(fonts)} 个字体文件 ---")
    return fonts

def main():
    en = list_fonts(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\GameData\data000.cpk', '英文版')
    cn = list_fonts(r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\MGR汉化备份_3DM\GameData\data000.cpk', '3DM版')
    # 对比差异
    print("--- 尺寸有差异的字体文件 ---")
    allkeys = set(en) | set(cn)
    for k in sorted(allkeys):
        e = en.get(k); c = cn.get(k)
        if e and c and e[0] != c[0]:
            print(f"  {k[0]}/{k[1]}: 英文 FS={e[0]} ES={e[1]} | 3DM FS={c[0]} ES={c[1]}")
        elif e and not c:
            print(f"  {k[0]}/{k[1]}: 仅英文有 (FS={e[0]})")
        elif c and not e:
            print(f"  {k[0]}/{k[1]}: 仅3DM有 (FS={c[0]})")

if __name__ == '__main__':
    main()

import sys, collections
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk

def main(path):
    cpk = Cpk(path)
    files = cpk.list_files()
    bydir = collections.defaultdict(list)
    for f in files:
        d = f.get('DirName','')
        bydir[d].append(f)
    print(f"== {path} ==  {len(files)} files, {len(bydir)} dirs")
    # print directory summary sorted by file count
    for d, fl in sorted(bydir.items(), key=lambda kv: -len(kv[1])):
        # count text-like
        textlike = [f for f in fl if any(k in f.get('FileName','').lower() for k in ('.txt','.dat','.msg','.stm','.e2','.bin','.xml','.csv','.lua','.fnt','.wtb','.tp','.bmd'))]
        comp = sum(1 for f in fl if f.get('FileSize',0) != f.get('ExtractSize',0))
        print(f"  {d:40s} files={len(fl):5d}  textlike={len(textlike):4d}  compressed={comp}")
    # full list of text-like files
    print("\n=== text-like files ===")
    for d, fl in sorted(bydir.items()):
        for f in fl:
            fn = f.get('FileName','')
            if any(k in fn.lower() for k in ('.txt','.msg','.stm','.e2','.bin','.xml','.csv','.lua')):
                comp = 'C' if f.get('FileSize',0) != f.get('ExtractSize',0) else '-'
                print(f"  [{comp}] {d}/{fn}  (FS={f.get('FileSize')} ES={f.get('ExtractSize')})")

if __name__ == '__main__':
    main(sys.argv[1])

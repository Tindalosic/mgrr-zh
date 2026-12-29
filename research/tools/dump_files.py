import sys, struct
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk

def main(path):
    cpk = Cpk(path)
    files = cpk.list_files()
    print(f"== {path} ==  {len(files)} files")
    n = 0
    for f in files:
        name = f.get('FileName','')
        fs = f.get('FileSize',0)
        es = f.get('ExtractSize',0)
        fo = f.get('FileOffset',0)
        comp = (fs != es)
        if comp and n < 12:
            abs_off = cpk.toc_offset + fo
            data = cpk.buf[abs_off:abs_off+32]
            print(f"\n[{name}] FO=0x{fo:X} FS={fs} ES={es} abs=0x{abs_off:X}")
            print("  ", ' '.join('%02X'%x for x in data))
            print("  ", ''.join(chr(x) if 32<=x<127 else '.' for x in data))
            n += 1
    # summary: how many compressed vs not
    comp_cnt = sum(1 for f in files if f.get('FileSize',0) != f.get('ExtractSize',0))
    print(f"\ncompressed: {comp_cnt}/{len(files)}")

if __name__ == '__main__':
    main(sys.argv[1])

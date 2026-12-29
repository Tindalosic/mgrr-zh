import sys
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\.dsh-memory\tools')
from cpk import Cpk

def main(path):
    cpk = Cpk(path)
    files = cpk.list_files()
    n = 0
    for f in files:
        fs = f.get('FileSize', 0); es = f.get('ExtractSize', 0)
        if fs != es and fs > 0 and n < 10:
            abs_off = cpk.toc_offset + f.get('FileOffset', 0)
            d = cpk.buf[abs_off:abs_off+24]
            print(f"{f.get('DirName')}/{f.get('FileName')}  FS={fs} (0x{fs:X})  ES={es} (0x{es:X})")
            print('    ', ' '.join('%02X' % x for x in d))
            n += 1

if __name__ == '__main__':
    main(sys.argv[1])

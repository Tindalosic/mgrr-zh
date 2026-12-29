"""
cpk.py - CRIWARE CPK extractor for MGR:R (big-endian).
Read-only: parses CPK + UTF tables, lists files, extracts bytes.
"""
import struct, os, sys

UTF_MAGIC = b"@UTF"
CPK_MAGIC = b"CPK "

# type nibble -> (row width, kind)
TYPE_INFO = {
    0x0: (1, 'u8'),
    0x2: (2, 'u16'),
    0x4: (4, 'u32'),
    0x6: (8, 'u64'),
    0x8: (4, 'f32'),
    0xA: (4, 'str'),
    0xC: (8, 'data'),
}

STORAGE_ZERO = 0x00
STORAGE_CONSTANT = 0x10
STORAGE_PERROW = 0x50


class UtfColumn:
    def __init__(self, type_byte, name):
        self.type_byte = type_byte
        self.storage = type_byte & 0xF0
        self.type = type_byte & 0x0F
        self.name = name
        w, k = TYPE_INFO.get(self.type, (1, '?'))
        self.kind = k
        if self.storage == STORAGE_PERROW:
            self.row_width = w
        else:
            self.row_width = 0  # zero or constant: not in row


class UtfTable:
    def __init__(self, buf, offset):
        self.offset = offset
        self.buf = buf
        assert buf[offset:offset+4] == UTF_MAGIC, f"bad UTF magic @0x{offset:X}"
        (self.table_size, self.rows_off, self.strs_off, self.bin_off,
         self.name_off) = struct.unpack_from('>IIIII', buf, offset+4)
        self.col_count, self.row_width, self.row_count = struct.unpack_from('>HHI', buf, offset+24)
        # NOTE: MGR:R CPK offsets are relative to (table start + 8)
        self.base = offset + 8
        self.strs_base = self.base + self.strs_off
        # columns
        self.columns = []
        p = offset + 0x20
        for i in range(self.col_count):
            tb = buf[p]
            no = struct.unpack_from('>I', buf, p+1)[0]
            p += 5
            name = ''
            if no:
                s = self.strs_base + no
                e = buf.index(b'\x00', s)
                name = buf[s:e].decode('ascii', 'replace')
            self.columns.append(UtfColumn(tb, name))
            # data-type columns have an extra 4-byte dataType field
            if (tb & 0x0F) == 0xC:
                p += 4
        self.rows_start = self.base + self.rows_off

    def read_string(self, str_off):
        s = self.strs_base + str_off
        e = self.buf.index(b'\x00', s)
        return self.buf[s:e].decode('utf-8', 'replace')

    def row(self, r):
        vals = {}
        pos = self.rows_start + r * self.row_width
        for c in self.columns:
            if c.storage == STORAGE_PERROW:
                if c.kind in ('u8',):
                    vals[c.name] = self.buf[pos]
                elif c.kind == 'u16':
                    vals[c.name] = struct.unpack_from('>H', self.buf, pos)[0]
                elif c.kind == 'u32':
                    vals[c.name] = struct.unpack_from('>I', self.buf, pos)[0]
                elif c.kind == 'u64':
                    vals[c.name] = struct.unpack_from('>Q', self.buf, pos)[0]
                elif c.kind == 'f32':
                    vals[c.name] = struct.unpack_from('>f', self.buf, pos)[0]
                elif c.kind == 'str':
                    so = struct.unpack_from('>I', self.buf, pos)[0]
                    vals[c.name] = self.read_string(so) if so else ''
                elif c.kind == 'data':
                    do = struct.unpack_from('>I', self.buf, pos)[0]
                    ds = struct.unpack_from('>I', self.buf, pos+4)[0]
                    vals[c.name] = (do, ds)
                pos += c.row_width
            elif c.storage == STORAGE_CONSTANT:
                vals[c.name] = None  # TODO constant area
            else:
                vals[c.name] = 0
        return vals


class Cpk:
    def __init__(self, path):
        self.path = path
        with open(path, 'rb') as f:
            self.buf = f.read()
        assert self.buf[:4] == CPK_MAGIC, "not a CPK"
        self.header = UtfTable(self.buf, 0x10)
        hrow = self.header.row(0)
        self.hrow = hrow
        self.toc_offset = hrow.get('TocOffset')
        self.toc_size = hrow.get('TocSize')
        self.content_offset = hrow.get('ContentOffset')
        self.content_size = hrow.get('ContentSize')
        self.files_count = hrow.get('Files')
        self.codec = hrow.get('Codec')

    def toc(self):
        return UtfTable(self.buf, self.toc_offset + 0x10)

    def list_files(self):
        t = self.toc()
        out = []
        for r in range(t.row_count):
            row = t.row(r)
            out.append(row)
        return out


def main(path):
    cpk = Cpk(path)
    print(f"== {path} ==")
    print(f"  TocOffset=0x{cpk.toc_offset:X} TocSize={cpk.toc_size}")
    print(f"  ContentOffset=0x{cpk.content_offset:X} ContentSize={cpk.content_size}")
    print(f"  Files={cpk.files_count} Codec={cpk.codec}")
    t = cpk.toc()
    print(f"  TOC: col_count={t.col_count} row_count={t.row_count} row_width={t.row_width}")
    print(f"  TOC columns: {[(c.name, c.type_byte, c.kind, c.row_width) for c in t.columns]}")
    files = cpk.list_files()
    for f in files[:50]:
        print("   ", {k: v for k, v in f.items() if k in ('DirName','FileName','FileSize','ExtractSize','FileOffset','ID')})


if __name__ == '__main__':
    main(sys.argv[1])

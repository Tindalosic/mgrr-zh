import sys, struct

def read_utf(buf, base):
    magic = buf[base:base+4]
    if magic != b"@UTF":
        print(f"not @UTF at 0x{base:X}: {magic!r}")
        return
    (table_size, rows_off, strs_off, bin_off, name_off) = struct.unpack_from('>IIIII', buf, base+4)
    (col_count, row_width, row_count) = struct.unpack_from('>HHI', buf, base+24)
    print(f"--- UTF @ 0x{base:X} ---")
    print(f"  table_size={table_size} rows_off={rows_off} strs_off={strs_off} bin_off={bin_off} name_off={name_off}")
    print(f"  col_count={col_count} row_width={row_width} row_count={row_count}")
    if name_off:
        s = buf[base+name_off:].split(b'\x00',1)[0]
        print(f"  table_name = {s!r}")
    cols = []
    p = base + 0x20
    for i in range(col_count):
        type_b = buf[p]
        name_o = struct.unpack_from('>I', buf, p+1)[0]
        p += 5
        colname = ''
        if name_o:
            colname = buf[base+name_o:].split(b'\x00',1)[0].decode('ascii','replace')
        cols.append((type_b, colname))
        print(f"  col[{i}] type=0x{type_b:02X} ({type_b&0x0F:X}/{type_b&0xF0:X}) name={colname!r}")
    # row offsets: compute per-column width and cumulative
    widths = []
    for type_b, colname in cols:
        t = type_b & 0x0F
        storage = type_b & 0xF0
        if storage == 0x20:
            w = {0:1,1:2,2:4,3:8,4:4,5:8,6:4,7:8}.get(t, 1)
        else:
            w = 0
        widths.append(w)
    row_start = base + rows_off
    for r in range(row_count):
        vals = []
        coloff = 0
        for i,(type_b, colname) in enumerate(cols):
            t = type_b & 0x0F
            storage = type_b & 0xF0
            if storage == 0x20:
                ro = row_start + r*row_width + coloff
                if t == 0:
                    v = buf[ro]; 
                elif t == 1:
                    v = struct.unpack_from('>H', buf, ro)[0]
                elif t == 2:
                    v = struct.unpack_from('>I', buf, ro)[0]
                elif t == 3:
                    v = struct.unpack_from('>Q', buf, ro)[0]
                elif t == 4:
                    v = struct.unpack_from('>f', buf, ro)[0]
                elif t == 5:
                    v = struct.unpack_from('>d', buf, ro)[0]
                elif t == 6:
                    o = struct.unpack_from('>I', buf, ro)[0]
                    v = buf[base+o:].split(b'\x00',1)[0].decode('utf-8','replace') if o else ''
                elif t == 7:
                    off = struct.unpack_from('>I', buf, ro)[0]
                    size = struct.unpack_from('>I', buf, ro+4)[0]
                    v = f"data@0x{base+off:X}:{size}"
                else:
                    v = f"?t{t}"
                coloff += widths[i]
            elif storage == 0x10:
                v = "[const]"
            else:
                v = "[none]"
            vals.append(f"{colname}={v}")
        print(f"  row[{r}]: " + " | ".join(vals))

def main(path, base):
    with open(path,'rb') as f:
        buf = f.read()
    read_utf(buf, base)

if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2], 16))

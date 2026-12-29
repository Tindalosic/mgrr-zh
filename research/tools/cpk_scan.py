import sys, struct, re

def find_utf(buf):
    hits = []
    i = 0
    magic = b"@UTF"
    while True:
        j = buf.find(magic, i)
        if j < 0:
            break
        hits.append(j)
        i = j + 4
    return hits

def ascii_strings(buf, minlen=4):
    out = []
    pat = re.compile(rb'[\x20-\x7e]{%d,}' % minlen)
    for m in pat.finditer(buf):
        s = m.group().decode('ascii', 'replace')
        out.append((m.start(), s))
    return out

def main(path):
    with open(path, 'rb') as f:
        buf = f.read()
    print(f"== {path}  size={len(buf)} ==")
    hits = find_utf(buf)
    print(f"@UTF magic count: {len(hits)}  at offsets: {[hex(h) for h in hits[:30]]}")
    # Interesting filename-like strings
    interesting = []
    for off, s in ascii_strings(buf, 4):
        if any(k in s.lower() for k in ('.msg', '.txt', '.stm', '.dat', '.bin', '.fnt', 'text', '.wmb', '.tp', '.wtb', '.e2', 'subtitle', 'codec', 'menu')):
            interesting.append((off, s))
    print(f"interesting strings ({len(interesting)}):")
    for off, s in interesting[:200]:
        print(f"  0x{off:08X}  {s}")

if __name__ == '__main__':
    for p in sys.argv[1:]:
        main(p)

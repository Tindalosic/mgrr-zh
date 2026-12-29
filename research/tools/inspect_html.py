import os, re, html, sys
p = sys.argv[1]
s = open(p, encoding='utf-8', errors='ignore').read()
print('len', len(s))
print('TITLE', re.findall(r'<title[^>]*>(.*?)</title>', s, re.S)[:1])
links = []
for h in re.findall(r'href="([^"]+)"', s):
    h = html.unescape(h)
    if h.startswith('/url?q='):
        h = h[7:].split('&')[0]
    if h.startswith('http') and h not in links and 'google' not in h and 'gstatic' not in h:
        links.append(h)
for h in links[:int(sys.argv[2]) if len(sys.argv) > 2 else 30]:
    print(' ', h)
text = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', s, flags=re.S)
text = html.unescape(re.sub(r'<[^>]+>', ' ', text))
text = re.sub(r'\s+', ' ', text)
print(text[:int(sys.argv[3]) if len(sys.argv) > 3 else 1500])

import os, re, html, sys
path = sys.argv[1]
s = open(path, encoding='utf-8', errors='ignore').read()
n = 0
for m in re.finditer(r'<li class="b_algo".*?</li>', s, re.S):
    b = m.group(0)
    a = re.search(r'<h2[^>]*><a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', b, re.S)
    p = re.search(r'<p[^>]*>(.*?)</p>', b, re.S)
    if not a:
        continue
    title = html.unescape(re.sub('<[^>]+>', '', a.group(2)))
    desc = html.unescape(re.sub('<[^>]+>', '', p.group(1))) if p else ''
    print(f'{n}. {title}\n   {a.group(1)}\n   {desc[:360]}\n')
    n += 1
print('results', n)

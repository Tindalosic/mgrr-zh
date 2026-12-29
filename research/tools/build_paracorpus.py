# -*- coding: utf-8 -*-
import json,glob,os
files=sorted(glob.glob('MODDING/*.mcd.json'))
seen={}; order=[]
for fp in files:
    j=json.load(open(fp,encoding='utf-8'))
    for eid,ps in j.items():
        for p in ps:
            key=tuple(p.get('lines',[]))
            if key not in seen:
                seen[key]=len(order); order.append(list(key))
os.makedirs('TRANS',exist_ok=True)
with open('TRANS/para_corpus.jsonl','w',encoding='utf-8') as f:
    for i,lines in enumerate(order):
        f.write(json.dumps({'i':i,'lines':lines},ensure_ascii=False)+'\n')
print(len(order))

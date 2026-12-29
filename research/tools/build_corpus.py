# -*- coding: utf-8 -*-
import json,glob,os,collections
root='MODDING'
files=sorted(glob.glob(os.path.join(root,'*.mcd.json')))
uniq={}
order=[]
stat=collections.Counter()
tot_lines=0
for fp in files:
    with open(fp,'r',encoding='utf-8') as f:
        j=json.load(f)
    for eid,paras in j.items():
        for p in paras:
            for ln in p.get('lines',[]):
                tot_lines+=1
                stat[len(ln)]+=1
                if ln not in uniq:
                    uniq[ln]=len(order); order.append(ln)
with open('TRANS/corpus.jsonl','w',encoding='utf-8') as f:
    for i,s in enumerate(order):
        f.write(json.dumps({'i':i,'en':s},ensure_ascii=False)+'\n')
print('files',len(files),'tot_lines',tot_lines,'uniq',len(order))
ls=sorted(len(s) for s in order)
print('len max',ls[-1],'p95',ls[int(len(ls)*0.95)],'p99',ls[int(len(ls)*0.99)])
print('lines>100',sum(1 for s in order if len(s)>100),'lines>60',sum(1 for s in order if len(s)>60))
print('chars',sum(len(s) for s in order))
# sample of longest
for s in sorted(order,key=len)[-3:]: print(repr(s[:200]))

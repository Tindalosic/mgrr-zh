# -*- coding: utf-8 -*-
import json,glob,os,re,sys
def load(p):
    return [json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
bad=0; ok=0
for fp in sorted(glob.glob('TRANS/out/chunk_*.jsonl')):
    k=os.path.basename(fp)[6:9]
    src='TRANS/chunks/chunk_%s.jsonl'%k
    try:
        a=load(src); b=load(fp)
    except Exception as e:
        print(k,'JSON ERR',e); bad+=1; continue
    if len(a)!=len(b): print(k,'count',len(a),len(b)); bad+=1; continue
    prob=[]
    for x,y in zip(a,b):
        if x['i']!=y['i']: prob.append('idx %s'%x['i']); continue
        z=y.get('zh')
        if not isinstance(z,list) or len(z)!=len(x['lines']): prob.append('lines %s'%x['i']); continue
        for s,t in zip(x['lines'],z):
            ta=sorted(re.findall(r'\[[a-zA-Z]/[^\]]*\]',s)); tb=sorted(re.findall(r'\[[a-zA-Z]/[^\]]*\]',t))
            if ta!=tb: prob.append('tag %s %s!=%s'%(x['i'],ta,tb))
    if prob: print(k,'PROB',prob[:3],len(prob)); bad+=1
    else: ok+=1
print('ok',ok,'bad',bad)

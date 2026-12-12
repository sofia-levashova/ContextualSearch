"""Run from Evaluation with the project's existing Python environment.
No changes to search_api.py or saved representations.
"""
import csv, json, sys, time, random, platform, statistics, importlib.metadata as md
from pathlib import Path
from urllib.request import Request, urlopen
import argparse
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
OUT=ROOT/'Evaluation'/'benchmark_results'
METHODS=['TF-IDF','MiniLM','E5-small','E5-base','BGE-M3']
QUERIES=json.loads((ROOT/'Evaluation'/'queries.json').read_text(encoding='utf-8-sig'))
def save(name, rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def http():
    rows=[]
    def call(q,m):
        req=Request('http://127.0.0.1:8000/search',data=json.dumps(dict(query=q,method=m,top_k=10,evaluation_mode=True)).encode(),headers={'Content-Type':'application/json'})
        t=time.perf_counter()
        with urlopen(req,timeout=300) as r: data=json.load(r)
        return data,(time.perf_counter()-t)*1000
    for m in METHODS:
        call(QUERIES[0]['query'],m)
        for q in QUERIES:
            for rep in range(1,6):
                d,ms=call(q['query'],m)
                rows.append(dict(method=m,query_id=q['id'],repeat=rep,server_ms=d['search_time_ms'],http_ms=ms))
        save('http_raw.csv',rows); print(m,'HTTP done',flush=True)
    summarize(rows,'http_summary.csv',['server_ms','http_ms'],False)
def summarize(rows,name,fields,sized=True):
    import numpy as np
    out=[]
    for m in METHODS:
        for n in ([500,1000,2000,3000] if sized else [None]):
            subset=[r for r in rows if r['method']==m and (not sized or r['size']==n)]
            if not subset: continue
            row=dict(method=m,**({'size':n} if sized else {}),measurements=len(subset))
            for f in fields:
                a=[r[f] for r in subset]; row.update({f+'_median':statistics.median(a),f+'_iqr':float(np.percentile(a,75)-np.percentile(a,25)),f+'_p95':float(np.percentile(a,95))})
            out.append(row)
    save(name,out)
def local():
    import numpy as np
    import torch
    import search_api as api
    assert len(api.dataset_ids)==3000 and len(QUERIES)==15
    order=np.random.default_rng(42).permutation(3000)
    sizes=[500,1000,2000,3000]
    env=dict(platform=platform.platform(),processor=platform.processor(),python=sys.version,cuda=torch.cuda.is_available(),gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,torch_threads=torch.get_num_threads(),packages={p:md.version(p) for p in ['numpy','torch','sentence-transformers','scikit-learn','transformers','fastapi']},models={})
    rows=[]
    for m in METHODS:
        if m=='TF-IDF': full=api.tfidf_matrix; model=None
        else:
            cfg=api.MODEL_CONFIGS[m]; full=api.loaded_models[m]['embeddings']; model=api.SentenceTransformer(cfg['model_name']); model.eval()
            env['models'][m]=dict(name=cfg['model_name'],device=str(model.device),max_seq_length=model.max_seq_length,revision=getattr(model[0].auto_model.config,'_commit_hash',None))
        matrices={n:full[np.sort(order[:n])] for n in sizes}; ids={n:api.dataset_ids[np.sort(order[:n])] for n in sizes}
        def run(q,n):
            t=time.perf_counter()
            if model is None: v=api.tfidf_vectorizer.transform([q])
            else: v=model.encode([cfg['query_prefix']+q],normalize_embeddings=True,convert_to_numpy=True)[0]
            a=time.perf_counter()
            s=(matrices[n]@v.T).toarray().ravel() if model is None else matrices[n]@v
            b=time.perf_counter(); idx=np.argsort(s)[::-1][:10]; c=time.perf_counter()
            result=[dict(id=int(ids[n][i]),similarity=round(float(s[i]),4)) for i in idx]; d=time.perf_counter()
            return dict(encode_ms=(a-t)*1000,similarity_ms=(b-a)*1000,rank_ms=(c-b)*1000,result_ms=(d-c)*1000,total_ms=(d-t)*1000)
        for n in sizes: run(QUERIES[0]['query'],n)
        jobs=[(q,n,r) for q in QUERIES for n in sizes for r in range(1,6)]; random.Random(42).shuffle(jobs)
        for i,(q,n,r) in enumerate(jobs,1):
            rows.append(dict(method=m,query_id=q['id'],size=n,repeat=r,**run(q['query'],n)))
            if i%50==0: print(m,i,'/ 300',flush=True)
        save('local_raw.csv',rows); (OUT/'environment.json').write_text(json.dumps(env,indent=2),encoding='utf-8')
        summarize(rows,'local_summary.csv',['encode_ms','similarity_ms','rank_ms','result_ms','total_ms'])
        del model,matrices
    storage=[dict(file=p.name,bytes=p.stat().st_size) for p in sorted((ROOT/'Embeddings').iterdir()) if p.is_file()]; save('storage.csv',storage)
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--http',action='store_true'); args=p.parse_args(); OUT.mkdir(exist_ok=True); http() if args.http else local()

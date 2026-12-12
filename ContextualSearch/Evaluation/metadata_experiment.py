import csv, json, time, statistics
from pathlib import Path
from urllib.request import Request, urlopen
from collections import Counter
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
E = ROOT / "Evaluation"
OUT = E / "metadata_results"
OUT.mkdir(exist_ok=True)
docs = json.loads((ROOT/"Dataset"/"news_dataset.json").read_text(encoding="utf-8-sig"))
queries = json.loads((E/"queries.json").read_text(encoding="utf-8-sig"))
assert len(docs)==3000 and len(queries)==15
sources = {s for s,n in Counter(d["Source"] for d in docs).most_common(3)}
all_ids = {d["Id"] for d in docs}
s1 = {d["Id"] for d in docs if d["Source"] in sources}
s2 = {d["Id"] for d in docs if "2025-08-20" <= d["PublishedAt"][:10] <= "2025-08-22"}
scenarios = {"S0":all_ids,"S1":s1,"S2":s2,"S3":s1&s2}
assert [len(v) for v in scenarios.values()]==[3000,1198,1591,612]
labels = pd.read_excel(E/"annotation_working.xlsx")
def call(q,m,s):
    payload = dict(query=q,method=m,top_k=10,evaluation_mode=True)
    if s!="S0": payload["allowed_ids"]=sorted(scenarios[s])
    req=Request("http://127.0.0.1:8000/search",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    start=time.perf_counter()
    with urlopen(req,timeout=300) as r: data=json.load(r)
    return data,(time.perf_counter()-start)*1000
rows=[]; rankings=[]; comparisons=[]
for m in ["TF-IDF","E5-base","BGE-M3"]:
    call(queries[0]["query"],m,"S0")
    for q in queries:
        base=None
        known=set(labels.loc[(labels.query_id==q["id"]) & (labels.relevance==2),"document_id"])
        for s,allowed in scenarios.items():
            for rep in range(1,6):
                data,ms=call(q["query"],m,s)
                ids=[r["id"] for r in data["results"]]
                assert set(ids)<=allowed and len(ids)==len(set(ids))
                rows.append(dict(method=m,query_id=q["id"],scenario=s,repeat=rep,server_ms=data["search_time_ms"],http_ms=ms))
                if rep==1:
                    if s=="S0": base=set(ids)
                    current=set(ids)
                    comparisons.append(dict(method=m,query_id=q["id"],scenario=s,allowed_count=len(allowed),reduction=1-len(allowed)/len(all_ids),result_count=len(ids),overlap=len(base&current),jaccard=len(base&current)/len(base|current) if base|current else 1,known_relevant=len(known),known_relevant_retained=len(known&allowed),retention=len(known&allowed)/len(known) if known else None))
                    for rank,r in enumerate(data["results"],1):
                        rankings.append(dict(method=m,query_id=q["id"],scenario=s,rank=rank,document_id=r["id"],similarity=r["similarity"]))
        print(m,q["id"],"done",flush=True)
    for name,records in [("metadata_raw",rows),("metadata_rankings",rankings),("metadata_comparisons",comparisons)]:
        pd.DataFrame(records).to_csv(OUT/(name+".csv"),index=False,encoding="utf-8-sig")
summary=pd.DataFrame(comparisons).groupby(["method","scenario"]).agg(allowed_count=("allowed_count","first"),mean_overlap=("overlap","mean"),mean_jaccard=("jaccard","mean"),mean_retention=("retention","mean"),mean_result_count=("result_count","mean")).reset_index()
timing=pd.DataFrame(rows).groupby(["method","scenario"])[["server_ms","http_ms"]].median().reset_index()
summary.merge(timing,on=["method","scenario"]).to_csv(OUT/"metadata_summary.csv",index=False,encoding="utf-8-sig")
print("Finished:",OUT)

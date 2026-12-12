import csv,json,math,statistics as st,random
from pathlib import Path
from collections import defaultdict,Counter
from calculate_metrics import read_annotation_xlsx,METHODS
BASE=Path(__file__).resolve().parent
OUT=BASE/'extended_results'; OUT.mkdir(exist_ok=True)
def read(name):
 with (BASE/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(name,rows):
 with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
groups=json.loads((BASE/'duplicate_groups.json').read_text(encoding='utf-8')); ids={int(d):i for i,ds in enumerate(groups.values()) for d in ds}
labels={(q,ids[d]):g for q,d,g in read_annotation_xlsx(BASE/'annotation_working.xlsx')}
pool=defaultdict(list)
for (q,d),g in labels.items():pool[q].append(g)
rankings=defaultdict(list)
for r in read('evaluation_rankings.csv'):rankings[r['query_id'],r['method']].append(r)
qs=sorted(pool); assert len(qs)==15 and len(rankings)==75
print('Labels:',Counter(labels.values()))
def dcg(gs):return sum((2**g-1)/math.log2(i+2) for i,g in enumerate(gs))
rows=[]
for q in qs:
 for m in METHODS:
  rr=sorted(rankings[q,m],key=lambda r:int(r['rank'])); gg=[ids[int(r['document_id'])] for r in rr];assert len(set(gg))==10
  grades=[labels[q,d] for d in gg]
  for k in [1,3,5,10]:
   g=grades[:k]; ideal=dcg(sorted(pool[q],reverse=True)[:k]); row=dict(query_id=q,method=m,k=k)
   for t,n in [(2,'strict'),(1,'soft')]:
    row['precision_'+n]=sum(x>=t for x in g)/k;row['mrr_'+n]=next((1/i for i,x in enumerate(g,1) if x>=t),0)
   row['ndcg']=dcg(g)/ideal if ideal else 0;rows.append(row)
save('metrics_by_query.csv',rows)
metrics=['precision_strict','mrr_strict','precision_soft','mrr_soft','ndcg']; summary=[]
for m in METHODS:
 for k in [1,3,5,10]:
  rr=[r for r in rows if r['method']==m and r['k']==k];summary.append(dict(method=m,k=k,**{c:st.mean(r[c] for r in rr) for c in metrics}))
save('metrics_summary.csv',summary)
lookup={(r['query_id'],r['method']):r for r in rows if r['k']==10}
loo=[]
for q in qs:
 for m in METHODS:loo.append(dict(excluded_query=q,method=m,**{c:st.mean(lookup[x,m][c] for x in qs if x!=q) for c in metrics}))
save('leave_one_out.csv',loo)
rng=random.Random(42); samples=[rng.choices(qs,k=len(qs)) for _ in range(5000)]
def quantile(a,p):
 a=sorted(a);i=(len(a)-1)*p;j=int(i);return a[j]+(i-j)*(a[min(j+1,len(a)-1)]-a[j])
boot=[]
for a,b in [(m,'TF-IDF') for m in METHODS[1:]]+[('BGE-M3','E5-base')]:
 for c in ['precision_strict','mrr_strict','ndcg']:
  d={q:lookup[q,a][c]-lookup[q,b][c] for q in qs};v=[st.mean(d[q] for q in s) for s in samples];boot.append(dict(method=a,baseline=b,metric=c,difference=st.mean(d.values()),ci_low=quantile(v,.025),ci_high=quantile(v,.975)))
save('bootstrap_differences.csv',boot)
for r in summary:
 if r['k']==10:print(r)
for r in boot:
 if r['metric']=='ndcg':print(r)

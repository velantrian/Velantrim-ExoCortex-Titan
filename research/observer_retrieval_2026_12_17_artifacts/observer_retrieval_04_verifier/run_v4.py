#!/usr/bin/env python3
"""v4 diagnostic: semantic proposer + ORACLE verifier (audit 2026-12-17).
Verifier receives query_attributes incl. true entity -> NOT blind.
Result is proposer diagnostic only, never a verifier PASS."""
import hashlib,json,re,statistics,subprocess,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent; V1=ROOT.parent/"observer_retrieval_01_prep"
RES=ROOT/"results"; RES.mkdir(exist_ok=True)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
man=json.loads((ROOT/"fixtures/manifest.json").read_text()); lock=json.loads((V1/"ENCODER_LOCK.json").read_text())
checks={n:sha(ROOT/"fixtures"/n)==e for n,e in man["sha256"].items()}
for f in lock["encoder"]["files"]:
 p=V1/"model"/f["path"]; checks[f["path"]]=p.exists() and sha(p)==f["sha256"] and p.stat().st_size==f["size_bytes"]
avail=int([l.split()[1] for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:")][0])
ports=subprocess.run(["ss","-ltn"],capture_output=True,text=True).stdout
openclaw=":18789" in ports or ":18790" in ports
print(checks,avail,openclaw)
assert all(checks.values()) and not openclaw and avail>=128*1024
corpus=load(ROOT/"fixtures/corpus.jsonl"); queries=load(ROOT/"fixtures/queries.jsonl")
by={e["id"]:e for e in corpus}
TOK=re.compile(r"[A-Za-zА-Яа-яЁё0-9]+")
def toks(s): return [t.lower() for t in TOK.findall(s)]
ekw={e["id"]:set(toks(" ".join(e["keywords"])+" "+e["title"])) for e in corpus}
KWC={}
for q in queries:
 qt=set(toks(q["query"])); excl=set(q.get("exclude_entry_ids",[]))
 KWC[q["id"]]={e["id"]:len(qt&ekw[e["id"]]) for e in corpus if e["id"] not in excl}
import onnxruntime as ort
from tokenizers import Tokenizer
tok=Tokenizer.from_file(str(V1/"model/onnx/tokenizer.json")); tok.enable_truncation(max_length=512)
so=ort.SessionOptions(); so.intra_op_num_threads=2; so.inter_op_num_threads=1
sess=ort.InferenceSession(str(V1/"model/onnx/model.onnx"),sess_options=so,providers=["CPUExecutionProvider"])
names=[i.name for i in sess.get_inputs()]
def embed(texts):
 out=[]
 for i in range(0,len(texts),8):
  b=texts[i:i+8]; enc=[tok.encode(t) for t in b]; ml=max(len(e.ids) for e in enc)
  ids=np.zeros((len(b),ml),dtype=np.int64); mask=np.zeros_like(ids)
  for r,e in enumerate(enc): ids[r,:len(e.ids)]=e.ids; mask[r,:len(e.ids)]=e.attention_mask
  feeds={"input_ids":ids,"attention_mask":mask}
  if "token_type_ids" in names: feeds["token_type_ids"]=np.zeros_like(ids)
  feeds={k:v for k,v in feeds.items() if k in names}
  h=sess.run(None,feeds)[0]; m=mask[:,:,None].astype(np.float32)
  p=(h*m).sum(1)/np.clip(m.sum(1),1e-9,None); p/=np.clip(np.linalg.norm(p,axis=1,keepdims=True),1e-9,None)
  out.append(p.astype(np.float32))
 return np.vstack(out)
ev=embed([f"passage: {e['title']}. {e['text']}" for e in corpus]); idx={e["id"]:i for i,e in enumerate(corpus)}
qv=embed([f"query: {q['query']}" for q in queries]); SEM={}
for q,v in zip(queries,qv):
 excl=set(q.get("exclude_entry_ids",[])); s=ev@v
 SEM[q["id"]]={e["id"]:float(s[idx[e["id"]]]) for e in corpus if e["id"] not in excl}
def top(scores,k): return [i for i,_ in sorted(scores.items(),key=lambda kv:(-kv[1],kv[0]))[:k]]
def pred_a(q,mk):
 r=top({i:c for i,c in KWC[q["id"]].items()},3)
 return [i for i in r if KWC[q["id"]][i]>=1] if r and KWC[q["id"]][r[0]]>=mk else []
def pred_sem(q): return top(SEM[q["id"]],3)
def pred_oracle(q):
 cand=top(SEM[q["id"]],10); qa=q["query_attributes"]
 # conflict: entity may be list
 ents=qa["entity"] if isinstance(qa["entity"],list) else [qa["entity"]]
 out=[]
 for i in cand:
  a=by[i]["attributes"]
  if a["entity"] in ents and all(a[k]==qa[k] for k in ("action","season","status","intent")): out.append(i)
 return out[:3]
def rows(qs,pred):
 r=[]
 for q in qs:
  ids=pred(q); rel=set(q["relevant_ids"])
  raw=len("\n".join(f"{by[i]['title']}. {by[i]['text']}" for i in ids))
  r.append({"id":q["id"],"category":q["category"],"expected":q["expected_status"],"returned":ids,"relevant":sorted(rel),
   "hit":bool(rel&set(ids)) if rel else None,"both":rel.issubset(set(ids)) if q["category"]=="conflict" else None,
   "false":len(ids)>0 if q["expected_status"]=="unknown" else None,
   "unknown_ok":len(ids)==0 if q["expected_status"]=="unknown" else None,"ctx":min(raw,1200)})
 return r
def metrics(rs):
 def sub(c): return [r for r in rs if r["category"] in c]
 def rate(x,k):
  v=[r[k] for r in x if r[k] is not None]; return {"k":int(sum(v)),"n":len(v),"rate":sum(v)/len(v) if v else None}
 ans=[r for r in rs if r["expected"]=="answer"]
 return {"para_cross_recall@3":rate(sub({"paraphrase","crosslingual"}),"hit"),"exact_recall@3":rate(sub({"exact"}),"hit"),
 "hard_false":rate(sub({"hard_negative"}),"false"),"nomatch_false":rate(sub({"no_match"}),"false"),
 "nomatch_unknown":rate(sub({"no_match"}),"unknown_ok"),"unknown_false":rate(sub({"hard_negative","no_match"}),"false"),
 "conflict_both":rate(sub({"conflict"}),"both"),"ctx_max":max(r["ctx"] for r in rs),
 "ctx_median_answer":statistics.median([r["ctx"] for r in ans])}
dev=[q for q in queries if q["split"]=="dev"]; test=[q for q in queries if q["split"]=="test"]
best=None
for mk in [1,2,3,4]:
 m=metrics(rows(dev,lambda q,mk=mk:pred_a(q,mk)))
 score=m["para_cross_recall@3"]["k"]+m["exact_recall@3"]["k"]+m["conflict_both"]["k"]-3*m["unknown_false"]["k"]
 if best is None or (score,mk)>(best[0],best[1]): best=(score,mk,m)
mk=best[1]
# proposer recall@10/@3 on answer categories
def proposer(qs):
 out={}
 for cat in ["exact","paraphrase","crosslingual","conflict"]:
  sub=[q for q in qs if q["category"]==cat]
  out[cat]={"recall@10":sum(bool(set(q["relevant_ids"])&set(top(SEM[q["id"]],10))) for q in sub),
            "recall@3":sum(bool(set(q["relevant_ids"])&set(top(SEM[q["id"]],3))) for q in sub),"n":len(sub)}
 sub=[q for q in qs if q["category"] in ("paraphrase","crosslingual")]
 out["para_cross"]={"recall@10":sum(bool(set(q["relevant_ids"])&set(top(SEM[q["id"]],10))) for q in sub),
  "recall@3":sum(bool(set(q["relevant_ids"])&set(top(SEM[q["id"]],3))) for q in sub),"n":len(sub)}
 return out
rep={"experiment":"OBSERVER-RETRIEVAL-04-VERIFIER","status":"DIAGNOSTIC_PROPOSER_ORACLE_VERIFIER_NOT_A_VERIFIER_PASS",
 "oracle_warning":"verifier received query_attributes incl true entity; blind verifier NOT tested; thresholds descriptive only",
 "sha_ok":checks,"mem_available_kib":avail,"openclaw_on":openclaw,"a_min_kw":mk,
 "dev":{"A":metrics(rows(dev,lambda q:pred_a(q,mk))),"semantic_only":metrics(rows(dev,pred_sem)),"oracle_B":metrics(rows(dev,pred_oracle)),"proposer":proposer(dev)},
 "test":{"A":metrics(rows(test,lambda q:pred_a(q,mk))),"semantic_only":metrics(rows(test,pred_sem)),"oracle_B":metrics(rows(test,pred_oracle)),"proposer":proposer(test)},
 "owner_go_live":False}
(RES/"REPORT.json").write_text(json.dumps(rep,ensure_ascii=False,indent=2)+"\n")
md=["# OBSERVER v4 — DIAGNOSTIC (oracle verifier, NOT a verifier PASS)","","Verifier saw true entity in query_attributes (oracle audit). Blind verifier not tested.","","```json",json.dumps(rep,ensure_ascii=False,indent=2),"```"]
(RES/"REPORT.md").write_text("\n".join(md)+"\n")
print(json.dumps(rep,ensure_ascii=False,indent=2))

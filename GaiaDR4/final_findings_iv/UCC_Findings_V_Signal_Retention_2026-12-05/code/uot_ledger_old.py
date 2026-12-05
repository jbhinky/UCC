"""Serialize verified model commits in UOT order; never synthesize orbital rotation."""
from pathlib import Path
import hashlib,json,sys
R=Path(sys.argv[1]); source=Path(sys.argv[2]); out=Path(sys.argv[3]); summary=Path(sys.argv[4])
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def seal(x):return sha(canon({k:v for k,v in x.items() if k!='seal'}))
records=[]
for line in source.read_text().splitlines():records.append(json.loads(line))
run_id=sha(canon({'raw_sha256':'516737b1bd4d255af64388c03880a806a745d2c989c996aa87e715c6c328ff02','scenario_batch_roots':[(b['scenario'],b['start'],b['records'][-1]['seal']) for b in records]}))
universal='UCC-Gaia-IV-run:'+run_id
previous='GENESIS:'+universal
rows=[];batch_heads={}
for b in records:
 sc=b['scenario'];start=b['start'];global_id=f'{universal}:scenario:{sc}:batch:{start}'
 owner_ids=[f'{global_id}:projection:{i}' for i in (0,1)]
 assert len(b['records'])==82
 for rec in b['records']:
  row={'sequence':len(rows),'universal_anchor_id':universal,'global_anchor_id':global_id,'parent_anchor_id':universal,'scope':'computational batch projection; not a physical selfhood assignment','scenario':sc,'batch_start':start,'uot_local_order_index':rec['index'],'shared_run_order_index':len(rows),'physical_tau_seconds':None,'source_shepherd_seal':rec['seal'],'source_state_digest':rec['state'],'owner_projection_ids':owner_ids,'owner_projection_digests':rec['roots'],'stage':rec['stage'],'transition':{'prior_uot_head':previous,'incoming_source_head':rec['previous'],'source_origin':rec['origin']},'rotation':{'status':'not_assessed','phase_rad':None,'angular_momentum_vector':None,'orbital_period':None,'reason':'No vector trajectories or orbital angular-momentum measurements are present in this two-owner continuation; no rotation value is inferred.'}}
  row['previous_uot_seal']=previous;row['seal']=seal(row);previous=row['seal'];rows.append(row)
 batch_heads[global_id]=previous
out.write_text(''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in rows))
# Independent verification of append order, parent links, seals, and non-fabricated rotation fields.
last='GENESIS:'+universal
for i,r in enumerate(rows):
 assert r['sequence']==i and r['shared_run_order_index']==i and r['previous_uot_seal']==last
 assert r['parent_anchor_id']==universal and r['universal_anchor_id']==universal
 assert r['rotation']['status']=='not_assessed' and r['rotation']['phase_rad'] is None
 assert r['seal']==seal(r);last=r['seal']
# Negative controls: altered predecessor, reorder and invented rotation fail verification.
def valid(seq):
 prev='GENESIS:'+universal
 for i,r in enumerate(seq):
  if r['sequence']!=i or r['previous_uot_seal']!=prev or r['seal']!=seal(r):return False
  prev=r['seal']
 return True
import copy
alter=copy.deepcopy(rows);alter[1]['previous_uot_seal']='tampered'
rot=copy.deepcopy(rows);rot[1]['rotation']['phase_rad']=1.2
checks={'valid_chain':valid(rows),'altered_predecessor_rejected':not valid(alter),'reordered_records_rejected':not valid([rows[1],rows[0],*rows[2:]]),'posthoc_rotation_insertion_rejected':not valid(rot),'rotation_absence_explicit':all(r['rotation']['status']=='not_assessed' for r in rows)}
assert all(checks.values())
summary.write_text(json.dumps({'scope':'UOT-ordered audit projection of the verified run; ticks are execution order, not physical cosmic time','run_id':run_id,'rows':len(rows),'batches':len(records),'universal_anchor_id':universal,'global_anchor_count':len(batch_heads),'parent_link':'each scenario batch is a child of the run-level Universal audit anchor','UOT_source_order':'τ → Σ → μ → ⊙ / ⊙ʳ → ⊕; each row commits the current/next state in verified order; detailed operator-level causal attribution is not inferred from batch hash records','rotation':'not assessed; rotation fields explicitly null because vector trajectories/angular momentum are unavailable','held_substrate_qualification':'not assessed; no star-rebirth or black-hole transition, no total held-information accuracy-through-time measure','anchor_relative_finite_window_clearance':'not assessed; batch anchor IDs are audit scopes, not astrophysical Global/Universal anchors','negative_controls':checks,'final_uot_head':last},indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'rows':len(rows),'batches':len(records),'negative_controls':checks,'rotation':'not_assessed','final_head':last}))

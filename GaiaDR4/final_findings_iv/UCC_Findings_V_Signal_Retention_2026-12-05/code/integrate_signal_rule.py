"""Fresh Findings V continuation using the author-specified signal-retention rule.

Canonical research rule supplied 2026-12-05:
  raw light τ -> IF(mu_sigma > lambda_delta, union, recollapse^r)
  lambda_delta is measured by (raw-light-gradient / held-substrate-delta).

This executable contains NO fixed numeric qualification threshold.  The mapping from
symbols to normalized run quantities is declared below and is an operationalization
for this test, not a claim that the notation has been empirically calibrated.
"""
import ast,sys,pathlib,json,csv,hashlib
import numpy as np
from scipy.fft import dct,idct
from shepherd import Shepherd,digest,encode,decode,sha,canonical
R=pathlib.Path(sys.argv[1]); O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
NAMES=('q','v','A','mu','S','E','H','transit','first','morphic_event','geometry_exponent','local_elapsed','safe_elapsed','peak_drive','event_elapsed')
# Recover the exact Findings III state constructor; use its endpoint as incoming substrate.
source=(R/'code/spatial_continuation.py').read_text();tree=ast.parse(source);fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='run')
exec(compile(ast.Module(body=[fn],type_ignores=[]),str(R/'code/spatial_continuation.py'),'exec'))
f=ast.get_source_segment(source,fn);f=f.replace('enable=True):','enable=True,gate=None):');f=f.replace('peak=np.full(owner,-np.inf)','peak=np.full(owner,-np.finfo(float).max)')
f=f.replace(' for k in range(round(horizon/dt)):', ''' def state():\n  return dict(zip(NAMES+(\'flow\',),(q,v,A,mu,S,E,H,tr,first,event,eta,elapsed,safe,peak,event_elapsed,F)))\n if gate is not None: gate(state(), \'genesis\')\n for k in range(round(horizon/dt)):\n  if gate is not None: gate(state(), \'begin\')''')
f=f.replace('  if restart and k+1==','  if gate is not None: gate(state(), "III spatial reconstruction")\n  if restart and k+1==')
exec(f)
# Spectral weights are catalogue-conditioned fractions already produced by Findings III.
spec={}
with (R/'results/gaia_spectral_results.csv').open() as fp:
 for r in csv.DictReader(fp): spec[int(r['source_id'])]=np.array([float(r[b+'_fraction']) for b in ('radio','microwave','infrared','visible','UV','X-ray','gamma')]+[0.])
def weights(ids):
 w=np.stack([spec.get(int(i),np.array([0.]*7+[1.])) for i in ids]);return w/w.sum(1,keepdims=True)
def safe_rel_change(now,old):
 scale=np.maximum(np.abs(now),np.abs(old));out=np.zeros_like(scale);m=scale>0;out[m]=np.abs(now[m]-old[m])/scale[m];return out

def travel(st,ratio,frac,gate,dt=.05,horizon=2.,light=True,dual=True,feedback=True):
 q,v,A,mu,S,E,H,tr,first,event,eta,elapsed,safe,peak,event_elapsed,F=[a.copy() for a in st]
 n=q.shape[-1];x=(np.arange(n)+.5)/n;dx=1/n;ex=np.exp(-x);wshape=x/(1+x);steps=round(horizon/dt)
 lag=[round(.10/dt),round(.20/dt)];queue=np.zeros((max(lag)+1,2,len(ratio),8));retained=np.zeros((2,len(ratio),8));received_cum=np.zeros((2,len(ratio)))
 rate=np.stack([np.ones(len(ratio)),1/ratio])[...,None];h=rate*dt
 a=np.exp(-.5*h);w0=np.sqrt(.75);cs=np.cos(w0*h);sn=np.sin(w0*h)/w0;a11=a*(cs+.5*sn);a12=a*sn;a22=a*(cs-.5*sn)
 eig=-4*np.sin(np.pi*np.arange(n)/(2*n))**2/dx**2;diff=np.exp(.03*h*eig);diff_m=np.exp(.06*h*eig);stage=first>=0
 def state():return dict(zip(NAMES+('flow','packet_queue','spectral_retention','received_cumulative'),(q,v,A,mu,S,E,H,tr,first,event,eta,elapsed,safe,peak,event_elapsed,F,queue,retained,received_cum)))
 def held_scalar():
  # Normalized held substrate available in this model: conserved physical compartments + retained signal memory.
  return (E+H+tr+.5*(q*q+v*v)).mean(-1)+retained.sum(-1)
 gate.begin(dict(zip(NAMES+('flow',),st)));gate.end(state(),'V packet interface')
 def total():return (E+H+tr+.5*(q*q+v*v)).mean(-1).sum(0)+queue.sum(axis=(0,1,3))
 initial=total();drift=comp=0.;min_tau=merge_min=1e99;arrived=sent_total=0.;first_arrival=None
 prev_raw=np.zeros((2,len(ratio)));prev_held=held_scalar()
 decisions=unions=recollapses=undefined=0;mu_sig_min=1.;mu_sig_max=0.;ld_min=np.inf;ld_max=0.;measure_rows=[]
 for k in range(steps):
  # Historical collapse ledger is verified before every candidate delta.
  gate.begin(state())
  V=.5*(q*q+v*v);qn=a11*q+a12*v;vn=-a12*q+a22*v;H+=V-.5*(qn*qn+vn*vn);clock=h/(1+.5*(q+qn));q,v=qn,vn;owner_clock=clock.mean(-1,keepdims=True);elapsed+=owner_clock
  ch=-np.expm1(-.5*clock)*(1-S);S+=ch;mu+=ch/.5
  b=np.where(stage,.5,.7);growth=np.exp(2*b*h);A=A*np.sqrt(growth/(1+A*A/b*(growth-1)))
  active=event>=0;A=idct(dct(A,type=2,axis=-1,norm='ortho')*np.where(active,diff_m,diff),type=2,axis=-1,norm='ortho')
  eta+=np.where(active,-np.expm1(-.5*owner_clock)*(2-eta),0.);new=(~stage)&(A>=.65);first[new]=102+(k+1)*dt;stage|=new
  t=1+q*ex;acc=-(q+v)*rate**2*ex;merge=.5*(t[0]+t[1])+(acc[0]-acc[1]);merge_min=min(merge_min,float(merge.min()))
  if np.any(merge<=0):raise ValueError('dual delay candidate inadmissible')
  gate_factor=np.clip(merge,.5,1.5) if dual else np.ones_like(merge)
  delivered=queue[k%len(queue)].copy();queue[k%len(queue)]=0;rec=delivered[::-1];amount=rec.sum(-1);H+=amount[...,None];received_cum+=amount
  retained=retained*np.exp(-owner_clock/0.5)+rec
  if feedback:mu+=.1*amount[...,None]
  if amount.sum()>0 and first_arrival is None:first_arrival=k
  arrived+=float(amount.sum())
  f=np.where(stage,.8,.7);tot=E+H;up=f+.1*mu;down=1-f;target=tot*up/(up+down);E=target+(E-target)*np.exp(-(up+down)*clock);H=tot-E
  def field():
   s=A*np.exp(-eta*x*x);w=1+H*wshape;tt=1+q*ex;I=np.gradient(s-(mu-.3)*ex+w*tt,dx,axis=-1,edge_order=2);D=.2*q*ex;B=D-I;return I,D,w*(s-B)/2,w*B*tt/2,tt,s,w
  I,D,K,DD,t,s,w=field();comp=max(comp,float(np.max(abs(K+DD/t-w*s/2))))
  before=tr.copy();sent=H*(-np.expm1(-np.maximum(DD,0)*clock));H-=sent;tr+=sent;received=tr*(-np.expm1(-2*dt/(1+ratio[None,:,None])));tr-=received;H+=received[::-1];F=(tr-before)/clock
  if light:
   emit=H*(-np.expm1(-.15*clock*gate_factor));H-=emit;weighted=emit.mean(-1)[...,None]*frac[None,:,:];sent_total+=float(weighted.sum())
   for i,d in enumerate(lag):queue[(k+d)%len(queue),i]+=weighted[i]
  # Fresh signal rule. No fixed threshold is used.
  raw=amount
  raw_grad=safe_rel_change(raw,prev_raw)                 # operational ✧∇, dimensionless finite change
  held_now=held_scalar();held_delta=safe_rel_change(held_now,prev_held) # operational ✦Δ, dimensionless finite change
  lambda_delta=np.full_like(raw_grad,np.nan)
  nz=held_delta>0;lambda_delta[nz]=raw_grad[nz]/held_delta[nz]
  lambda_delta[(held_delta==0)&(raw_grad>0)]=np.inf
  # mu_sigma = fraction of all signal received so far that remains in the verified signal-retention store.
  mu_sigma=np.full_like(raw_grad,np.nan);seen=received_cum>0;mu_sigma[seen]=retained.sum(-1)[seen]/received_cum[seen]
  valid=seen & np.isfinite(lambda_delta);qual=valid & (mu_sigma>lambda_delta)
  decisions+=int(valid.sum());unions+=int(qual.sum());recollapses+=int((valid&~qual).sum());undefined+=int((seen&~np.isfinite(lambda_delta)).sum())
  if valid.any():
   mu_sig_min=min(mu_sig_min,float(mu_sigma[valid].min()));mu_sig_max=max(mu_sig_max,float(mu_sigma[valid].max()));ld_min=min(ld_min,float(lambda_delta[valid].min()));ld_max=max(ld_max,float(lambda_delta[valid].max()))
  if amount.sum()>0:measure_rows.append({'step':k+1,'verified_incoming_head':gate.trusted_head,'signal_owners':int(seen.sum()),'measured_owners':int(valid.sum()),'union':int(qual.sum()),'recollapse_r':int((valid&~qual).sum()),'undefined_measurement':int((seen&~np.isfinite(lambda_delta)).sum())})
  drift=max(drift,float(np.max(abs(total()/initial-1))));min_tau=min(min_tau,float(t.min()))
  if drift>1e-10 or min_tau<=0 or min(E.min(),H.min(),tr.min(),queue.min()) < -1e-12:raise ValueError('physical domain/ledger')
  # The committed delta records both the retained signal and cumulative received signal.
  gate.end(state(),'V verified signal-retention delta')
  prev_raw=raw.copy();prev_held=held_now.copy()
 gate.verify(state())
 stats=dict(cases=len(ratio),owners=2*len(ratio),steps=steps,relative_energy_drift=drift,complement_residual=comp,min_positive_delay=min_tau,min_dual_delay=merge_min,emitted_packet_energy_norm=sent_total,received_packet_energy_norm=arrived,pending_packet_energy_norm=float(queue.sum()),packet_balance_abs=abs(sent_total-arrived-float(queue.sum())),first_arrival_step_zero_based=first_arrival,signal_decisions=decisions,signal_union=unions,signal_recollapse_r=recollapses,signal_measurement_undefined=undefined,mu_sigma_min=None if decisions==0 else mu_sig_min,mu_sigma_max=None if decisions==0 else mu_sig_max,lambda_delta_min=None if decisions==0 else ld_min,lambda_delta_max=None if decisions==0 else ld_max,mean_final_signal_retention=float(retained.sum(-1).mean()))
 stats['measurement_steps']=measure_rows
 return stats,state()
def origin_for(label,ids,inp):return sha(canonical({'scenario':label,'ids_sha':sha(ids.tobytes()),'historical_input':inp,'raw_catalogue':'516737b1bd4d255af64388c03880a806a745d2c989c996aa87e715c6c328ff02'}))
reports=[];controls=[];all_roots=[];sample_saved=False
SCENARIOS=tuple(sys.argv[3:]) or ('A','B')
with (O/'signal_measurement_ledger.jsonl').open('w') as mfile,(O/'collapse_ledger.jsonl').open('w') as ledger,(O/'source_continuation.csv').open('w',newline='') as fcsv:
 wr=csv.writer(fcsv);wr.writerow(['scenario','source_id','local_mu','parent_mu','local_signal_retention','parent_signal_retention','local_mean_tau','parent_mean_tau','spectrally_qualified'])
 for label in SCENARIOS:
  path=R/'results/population'/f'substrate_{label}.npz';inp=sha(path.read_bytes())
  with np.load(path,allow_pickle=False) as z:data={k:z[k] for k in z.files}
  reports0=[]
  for start in range(0,len(data['source_id']),8192):
   sel=np.arange(start,min(start+8192,len(data['source_id'])));ids=data['source_id'][sel];frac=weights(ids);origin=origin_for(label,ids,inp);g=None
   def hook(fields,stage):
    global g
    if stage=='genesis':g=Shepherd(origin,fields)
    elif stage=='begin':g.begin(fields)
    else:g.end(fields,stage)
   prior,st,*_=run(data,sel,16,.05,gate=hook);stats,end=travel(st,data['parent_ratio'][sel],frac,g)
   mfile.write(json.dumps({'scenario':label,'start':start,'steps':stats.pop('measurement_steps')},separators=(',',':'))+'\n');reports0.append(stats);all_roots.append(g.records[-1]['seal']);ledger.write(json.dumps({'scenario':label,'start':start,'source_ids_sha256':sha(ids.tobytes()),'records':g.records},separators=(',',':'))+'\n')
   wr.writerows(zip([label]*len(ids),ids,end['mu'][0].mean(-1),end['mu'][1].mean(-1),end['spectral_retention'][0].sum(-1),end['spectral_retention'][1].sum(-1),1+end['q'][0].mean(-1),1+end['q'][1].mean(-1),frac[:,-1]==0))
   if not sample_saved:
    sample={k:v.copy() for k,v in end.items()};meta,blob=encode(sample);rest=decode(meta,blob);assert digest(rest)==digest(sample);g.verify(rest);(O/'ld1_string_sample.bin').write_bytes(blob);(O/'ld1_string_sample.json').write_text(json.dumps({'layout':meta,'sha256':sha(blob),'state_digest':digest(sample),'scenario':label,'start':start},indent=2));sample_saved=True
  reports.append({'scenario':label,'batches':len(reports0),'cases':sum(x['cases'] for x in reports0),'owners':sum(x['owners'] for x in reports0),'verified_delta_transactions':len(reports0)*81,'max_relative_energy_drift':max(x['relative_energy_drift'] for x in reports0),'max_complement_residual':max(x['complement_residual'] for x in reports0),'min_positive_delay':min(x['min_positive_delay'] for x in reports0),'min_dual_delay':min(x['min_dual_delay'] for x in reports0),'emitted_norm':sum(x['emitted_packet_energy_norm'] for x in reports0),'arrived_norm':sum(x['received_packet_energy_norm'] for x in reports0),'pending_norm':sum(x['pending_packet_energy_norm'] for x in reports0),'max_batch_packet_balance_abs':max(x['packet_balance_abs'] for x in reports0),'first_arrival_step':min(x['first_arrival_step_zero_based'] for x in reports0),'signal_decisions':sum(x['signal_decisions'] for x in reports0),'signal_union':sum(x['signal_union'] for x in reports0),'signal_recollapse_r':sum(x['signal_recollapse_r'] for x in reports0),'signal_measurement_undefined':sum(x['signal_measurement_undefined'] for x in reports0),'mu_sigma_min':min(x['mu_sigma_min'] for x in reports0 if x['mu_sigma_min'] is not None),'mu_sigma_max':max(x['mu_sigma_max'] for x in reports0 if x['mu_sigma_max'] is not None),'lambda_delta_min':min(x['lambda_delta_min'] for x in reports0 if x['lambda_delta_min'] is not None),'lambda_delta_max':max(x['lambda_delta_max'] for x in reports0 if x['lambda_delta_max'] is not None)})
  print('finished',label,reports[-1],flush=True)
# Adversarial ledger tests.
meta=json.loads((O/'ld1_string_sample.json').read_text());blob=(O/'ld1_string_sample.bin').read_bytes();sample=decode(meta['layout'],blob);tests={}
def reject(name,modify):
 g=Shepherd('test-origin',sample);g.begin(sample);g.end(sample,'test delta');state={k:v.copy() for k,v in sample.items()};modify(g,state)
 try:g.verify(state)
 except ValueError:tests[name]=True
 else:tests[name]=False
reject('altered_payload',lambda g,s:s['q'].__setitem__((0,0,0),s['q'][0,0,0]+1));reject('tampered_history',lambda g,s:g.records[0].__setitem__('stage','rewritten'));reject('wrong_parent',lambda g,s:g.records[1].__setitem__('previous','bad'));reject('wrong_origin',lambda g,s:g.records[0].__setitem__('origin','bad'));reject('reordered_history',lambda g,s:g.records.reverse());reject('missing_history',lambda g,s:g.records.pop(0));reject('truncated_valid_prefix_with_expected_head',lambda g,s:g.records.pop());assert all(tests.values())
result={'scope':'fresh normalized signal-retention continuation; no fixed qualification threshold and no inherited clearance verdict','canonical_rule':'raw light τ → IF(μ_σ > λ_Δ, ⊕, ⊙^r)','measurement':'λ_Δ := (✧∇ / ✦Δ), operationalized here as dimensionless finite incoming-signal change divided by dimensionless finite modeled-held-substrate change','mu_sigma':'fraction of cumulative received spectral packet energy remaining in the verified spectral-retention store','author_sequence':'✧ → τ → σ → Σ → μ[π† | Ω† | Յ†] → ✦ → [π† | Ω† | Յ†]△ → ⊙ → ⊕','reports':reports,'negative_controls':tests,'universal_audit_root':sha(canonical(all_roots)),'batch_roots':all_roots,'spectral_catalogue_rows':len(spec),'not_carried_forward':['fixed numeric qualification threshold','exploratory Ω qualification table','legacy local finite-window clearance verdict'],'scientific_boundary':'The symbolic-to-numerical mapping of μ_σ and λ_Δ is a declared operational test mapping, not an empirically calibrated physical law. A signal decision is made only when incoming signal exists and the measurement denominator is defined. No decision is a failure merely because no signal or no defined measurement exists.'}
(O/'summary_V.json').write_text(json.dumps(result,indent=2,allow_nan=False,ensure_ascii=False)+'\n')

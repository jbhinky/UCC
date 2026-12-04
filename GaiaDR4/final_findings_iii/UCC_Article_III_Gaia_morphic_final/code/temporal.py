"""UCC III Stage 02: conditional numerical controls, no astrophysical fit.
Usage python stage02.py /mnt/data > stage02_results.json
Public source registry; no private UTL source paths or hashes exported.
"""
import csv, copy, hashlib, io, json, math, pathlib, sys, zipfile
from fractions import Fraction as F
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
root=pathlib.Path(sys.argv[1]); sha=lambda b:hashlib.sha256(b).hexdigest()
# Reopen exact sources, register only public source lineage.
sources=[('∞_ucc(20261201-202621).zip','d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316',['PROTO-LD_GEOMETRY','ld_dynamic_emergence_thresholds','ld4_solar_systems','Continuity_Invariants','Temporal_Continuum_Scaling','Scaling_Equations','integrity_curvature_definition_equation','dark_delay_acceleration_equation']),('Universal_Order_of_Time-1.zip','bc887da5f5b9abe60f4f548a4c9fff4deeca1cee45255a02b6ca42020c789757',['Foundations/τ/equations','Bridge/Equations','Bridge/RC']),('Recursive-Collapse-Theory-1.zip','0386a65b4a2f148c068f702d2f356b737a9d75ee0c597f5c0d5f38238dd27f90',['recursion_path/recursive_parenthood'])]
reg=[]
for archive,digest,keys in sources:
 p=root/'source_alignment'/archive; assert sha(p.read_bytes())==digest
 with zipfile.ZipFile(p) as z:
  for k in keys:
   matches=[n for n in z.namelist() if n.lower().endswith(k.lower()+'.md') and 'NO-PATH' not in n and 'conical' not in n.lower()]; assert len(matches)==1,(k,matches)
   n=matches[0]; b=z.read(n); b.decode(); reg.append(dict(archive=archive,archive_sha256=digest,path=n,sha256=sha(b)))
p=root/'results/qualification.json'
predecessor=json.loads(p.read_text());assert predecessor['finite_admission']['admitted']==6
predecessor_sha=sha(p.read_bytes())
# 03-A-C: manufactured variable characteristic durations in a common coordinate time.
# tau(t)=a+b*t, q=log1p(b*t/a)/b, constant case q=t/a.
# dt/dq=tau, second derivative transformation checked with X=sin(t).
clock=[]
for a in [.25,1.,4.,16.]:
 for b in [-.02,0.,.03,.2]:
  T=10.; assert a+b*T>0
  exact=lambda t: t/a if b==0 else np.log1p(b*t/a)/b
  t=np.linspace(0,T,201); q=exact(t)
  sol=solve_ivp(lambda t,y:[1/(a+b*t)],(0,T),[0.],t_eval=t,rtol=2e-12,atol=2e-14,max_step=.05)
  assert sol.success; err=float(np.max(np.abs(sol.y[0]-q)))
  # Independent second difference in q using inverse t(q); exclude outside domain.
  mid=float(q[-1]/2); tinv=lambda u: a*u if b==0 else a*np.expm1(b*u)/b
  tm=tinv(mid); tau=a+b*tm; target=-tau*tau*np.sin(tm)+tau*b*np.cos(tm)
  errs=[]
  for h in [.002,.001,.0005]:
   approx=(np.sin(tinv(mid+h))-2*np.sin(tm)+np.sin(tinv(mid-h)))/h**2
   errs.append(float(abs(approx-target)))
  clock.append(dict(a=a,b=b,q_end=float(q[-1]),numerical_end=float(sol.y[0,-1]),max_abs_error=err,derivative_errors=errs,omitted_chain_term=float(abs(tau*b*np.cos(tm)))))
assert max(c['max_abs_error'] for c in clock)<1e-8
assert max(c['derivative_errors'][-1] for c in clock)<.003
# independent pairwise differential integrator, not subtraction of identical computed outputs
pairs=[]
for a,b,d,e in [(1,.03,4,.1),(.25,-.02,16,.2),(4,0,4,0),(1,.2,1,-.02)]:
 q=lambda a,b,t:t/a if b==0 else np.log1p(b*t/a)/b
 t=np.linspace(0,10,201); target=q(a,b,t)-q(d,e,t)
 sol=solve_ivp(lambda t,y:[1/(a+b*t)-1/(d+e*t)],(0,10),[0.],t_eval=t,rtol=2e-12,atol=2e-14,max_step=.05)
 pairs.append(float(np.max(abs(sol.y[0]-target))))
assert max(pairs)<1e-8
# 03-D/E + 05 A-G: independent event ledger. Integer rational fixture times (seconds in illustrative system).
# Source substrate is an immutable label; no claim that numerical C is a conserved physical scalar.
# A parent already committed at time 0 may send while its next interval is unfolding.
# Each node receives, qualifies, completes its own first positive duration; do not copy histories.
# Nested graph edges distinct from explicit propagation edges; this fixture chooses both for each connection.
# Energy transfer is assigned, not derived from a physical dark-delay constitutive rate.
ops=['✧','τ','σ','Σ','μ','✦','△','⊙','⊕']
def build(depth,branch=False):
 parent={i:(i-1)//2 if branch else i-1 for i in range(1,depth)}
 local={0:dict(admit=F(0),commit=F(0),tau=F(4),energy=F(1),hist=[(1,F(0))],substrate='root-C')}
 packets=[];events=[];energy={0:F(1)};inflight=F(0); maxerr=F(0)
 # Construct event times in topological order, then replay transport/admission in chronological order.
 for i,p in parent.items():
  src=local[p]; emit=src['commit']+src['tau']/8
  prop=F(1,8); qual=F(1,16); dur=src['tau']/2 if src['tau']>F(1,8) else F(1,16)
  receive=emit+prop;admit=receive+qual;commit=admit+dur
  local[i]=dict(admit=admit,commit=commit,tau=dur,hist=[(1,commit)],substrate='root-C')
  # conserve exact donor amounts (each parent can send at most two packets)
  amount=F(1,4)**(int(math.floor(math.log2(i+1))) if branch else i)
  packets.append(dict(i=i,p=p,emit=emit,receive=receive,admit=admit,commit=commit,amount=amount,tau=dur,ops=ops[:],sigma_route='σ✧ → Σ✦' if i%2 else 'Σ✧ → Σ✦'))
  for t,k in [(emit,0),(receive,1),(admit,2),(commit,3)]:events.append((t,k,i))
 # Final history grows at each local rate after first commit; parent remains in its own history.
 records={r['i']:r for r in packets}; pending={}; history={0:[(1,F(0))]}; admission=set([0]); final=max((x['commit'] for x in local.values()))+1
 for t,k,i in sorted(events):
  r=records[i];p=r['p'];amount=r['amount']
  if k==0:
   assert p in history and local[p]['commit']<=t and t<local[p]['commit']+local[p]['tau']; assert energy[p]>=amount
   energy[p]-=amount;inflight+=amount
  elif k==1:
   inflight-=amount;pending[i]=amount;assert i not in history
  elif k==2:
   assert i in pending and i not in history;admission.add(i);assert r['tau']>0
  else:
   assert i in admission and i not in history and t>r['admit'] and r['ops']==ops
   energy[i]=pending.pop(i);history[i]=[(1,t)]
  maxerr=max(maxerr,abs(sum(energy.values())+inflight+sum(pending.values())-1));assert inflight>=0 and all(v>=0 for v in energy.values())
 # Calculate analytic local completion counts; don't copy parent index into a child.
 counts={i:1+int((final-v['commit'])//v['tau']) for i,v in local.items()}
 assert len(history)==depth and all(v[0][0]==1 for v in history.values()) and maxerr==0 and not pending and inflight==0
 assert all(v['substrate']=='root-C' for v in local.values())
 return dict(loci=depth,branch=branch,handoffs=len(packets),events=len(events),max_ledger_residual=float(maxerr),parent_count=counts[0],min_local_count=min(counts.values()),max_local_count=max(counts.values()),first_durations_positive=all(x['tau']>0 for x in local.values()),max_depth_final_time=float(final),sample=[{k:(str(v) if isinstance(v,F) else v) for k,v in r.items()} for r in packets[:3]])
graphs=[build(n,b) for n in [2,3,4,8,16,32,64] for b in [False,True]]
# Adversarial validation independent of generated graph: mutate valid record then check reason.
base=dict(source_committed=F(0),emit=F(1),receive=F(2),admit=F(3),commit=F(4),tau=F(1),first_index=1,prehistory=[],ops=ops[:],donor=F(1),amount=F(1,4),substrate='root-C',coupling=True)
def valid(r):
 return r['source_committed']<=r['emit']<r['receive']<=r['admit']<r['commit'] and r['tau']>0 and r['commit']-r['admit']==r['tau'] and r['first_index']==1 and not r['prehistory'] and r['ops']==ops and 0<=r['amount']<=r['donor'] and r['substrate']=='root-C' and r['coupling']
assert valid(base)
mutations={'before_source':('emit',F(-1)),'receive_before_emit':('receive',F(0)),'pre_receive_admission':('admit',F(1)),'zero_duration':('tau',F(0)),'wrong_first_index':('first_index',2),'pre_memory':('prehistory',[0]),'skip_gate':('ops',[x for x in ops if x!='△']),'overdraw':('amount',F(2)),'reset_substrate':('substrate','new-C'),'no_coupling':('coupling',False)}
rejected=[]
for name,(k,v) in mutations.items():
 r=copy.deepcopy(base);r[k]=v;assert not valid(r);rejected.append(name)
# 04: exact rational attosecond timing; concurrent branches critical path vs serial count.
delta=F(14,10**19);c=299792458;candidate=[]
for n in [1,2,3,4,8,16,32,64]:
 candidate.append(dict(n=n,serial_as=float(n*delta*10**18),parallel_as=float(delta*10**18),length_nm=float(c*n*delta*10**9)))
phase={str(w):2*math.pi*c*float(delta)/(w*1e-9) for w in [400,532,1064]}
# Precision limit: compare exact elapsed increment against binary64 absolute timestamps.
precision=[dict(epoch_s=t,ulp_s=math.ulp(t),increment_retained=(t+float(delta)!=t)) for t in [0.,.001,.01,1.,47.619587,3567.588486,2110422.9091947]]
# 04-E independent moving-endpoint light travel controls in a declared inertial frame.
# Source at origin at emission; receiver initial separation L and receding/approaching v.
# Solve c*t = L+v*t on positive first interception interval (collinear case).
propagation=[]
for L in [1.,299792458.,149597870700.]:
 for frac in [-.1,0.,.1,.9]:
  v=c*frac; exact=L/(c-v)
  numeric=brentq(lambda t:c*t-L-v*t,0,2*exact,xtol=1e-15,rtol=1e-14)
  residual=abs(c*numeric-L-v*numeric)/L
  assert residual<1e-12 and numeric>0
  propagation.append(dict(initial_separation_m=L,v_over_c=frac,receive_s=numeric,relative_null_residual=residual))
# Distinct candidate latency sweep; no fitted curvature function or measured constraint.
sensitivity=[dict(delta_as=d,phase_1064_rad=2*math.pi*c*d*1e-18/1064e-9,serial_64_as=d*64) for d in [0.,.014,.14,1.4,14.,140.]]
proportional=[dict(r=r,depth=8,final_over_initial=r**8,signed_increment_over_initial=r**8-1) for r in [.5,1.,2.]]
# Conventional proper-time control (SR inertial clock, stable factor).
rel=[]
for frac in [0.,1e-4,.01,.1,.5,.9]:
 factor=math.sqrt((1-frac)*(1+frac)); numerical=solve_ivp(lambda t,y:[factor],(0,100),[0.],rtol=1e-12,atol=1e-12).y[0,-1]
 rel.append(dict(v_over_c=frac,proper_s=float(numerical),error_s=float(abs(numerical-100*factor))))
assert max(r['error_s'] for r in rel)<1e-10
# Original Temporal Continuum Scaling: d_t(tau*mu)=alpha Laplacian(tau*mu)+beta*d_t Sigma.
# Manufactured periodic scalar closure with prescribed Sigma=s*t*sin(x), w=2+A(t)*sin(x).
# Actual explicit finite-difference evolution; alpha,beta,s are normalized, not measured coefficients.
alpha=.2;beta=.3;s=.4;A0=.25;T=2.;tcs=[]
for N in [32,64,128,256]:
 dx=2*math.pi/N;x=np.arange(N)*dx;steps=math.ceil(T/(.2*dx*dx/alpha));dt=T/steps;w=2+A0*np.sin(x);initial_mean=w.mean()
 for j in range(steps):w+=dt*(alpha*(np.roll(w,1)-2*w+np.roll(w,-1))/dx**2+beta*s*np.sin(x))
 exact=2+(A0*math.exp(-alpha*T)+beta*s/alpha*(1-math.exp(-alpha*T)))*np.sin(x)
 tcs.append(dict(N=N,steps=steps,max_error=float(max(abs(w-exact))),mean_drift=float(abs(w.mean()-initial_mean)),min_product=float(w.min())))
orders=[math.log2(a['max_error']/b['max_error']) for a,b in zip(tcs,tcs[1:])];assert min(orders)>1.8 and min(x['min_product'] for x in tcs)>0
# Catalogue-conditioned control: use authenticated previous source-level stellar dynamical periods.
# No claim that q is directly observed; no per-star fitted parameter, hypothetical same parent horizon.
p=root/'results/population/source_level_results.csv'
rows=list(csv.DictReader(p.open()));tau=np.array([float(r['tau_dyn_s']) for r in rows]);assert len(set(r['source_id'] for r in rows))==len(tau)==33748 and np.all(tau>0)
median=float(np.median(tau));pop=[]
for mult in [100,1000]:
 horizon=mult*median;q=tau**-1*horizon;num=np.zeros_like(q)
 for j in range(128):num+=(horizon/128)/tau
 relerr=float(max(abs(num-q)/q));assert relerr<1e-12
 pop.append(dict(parent_multiplier=mult,horizon_s=horizon,count=len(tau),parent_q=1.,min_q=float(q.min()),median_q=float(np.median(q)),max_q=float(q.max()),faster_than_parent=int(sum(q>1)),max_relative_integration_error=relerr,candidate_as_absorbed_count=int(sum(tau+float(delta)==tau))))
output=dict(scope='Stage 02 conditional mathematical and catalogue-conditioned clock controls; no independent observational prediction.',source_register=reg,qualification_output_sha256=predecessor_sha,local_clocks=clock,differential_pair_errors=pairs,graphs=graphs,negative_controls_rejected=rejected,candidate_delay=dict(delta_as=1.4,propagation_length_nm=float(c*delta*10**9),serial_parallel=candidate,phase_rad=phase,precision=precision),propagation_controls=propagation,candidate_sensitivity=sensitivity,proportional_controls=proportional,proper_time_control=rel,temporal_continuum=dict(refinement=tcs,orders=orders),catalogue=dict(count=len(tau),min_tau_s=float(tau.min()),median_tau_s=median,max_tau_s=float(tau.max()),scenarios=pop),limitations=['Manufactured linear tau and TCS coefficients; no derived physical tau law.','Graph labels and rational energy transfers verify accounting and ordering, not physical generation; root-C preservation is a label, not conservation of physical C.','Candidate 1.4 as is unauthenticated; no empirical bounds or physical curvature-delay closure obtained.','Catalogue q uses freshly derived stellar dynamical durations and prescribed parent horizons, not observed nested clocks.','No black-hole metric, singularity resolution, actual PROTO-LD elapsed duration, or physical dark-delay measurement.'])
print(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False))

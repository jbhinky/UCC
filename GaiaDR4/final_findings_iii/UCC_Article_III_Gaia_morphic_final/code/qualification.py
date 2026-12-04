"""Article III stage 01: source identity and normalized admission/gradient controls.
Run: python qualification.py ROOT > qualification.json
Not a cosmological simulation or observational validation. No private UTL source exported.
"""
import hashlib, itertools, json, pathlib, sys, zipfile
import numpy as np
from scipy.integrate import solve_ivp
root=pathlib.Path(sys.argv[1]); p=root/'source_alignment/∞_ucc(20261201-202621).zip'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())=='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
keys=['PROTO-LD_GEOMETRY','ld_dynamic_emergence_thresholds','Toroidal_Collapse_and_Hypersphere_Subnested','integrity_curvature_definition_equation','integrity_curvature_stabilization_equation','dark_delay_acceleration_equation','galactic_delay-flux_equation','Heliospheric_Continuity_and_Stellar_Field_Embedding','Toroidal_Halo_Foundations','delay_curvature_cosmic_feedback','Continuity_Invariants','ld4_solar_systems']
reg=[]
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None
 for k in keys:
  matches=[n for n in z.namelist() if n.lower().endswith(k.lower()+'.md') and 'NO-PATH' not in n and 'conical' not in n.lower()];assert len(matches)==1,(k,matches)
  n=matches[0];b=z.read(n);b.decode();reg.append(dict(path=n,sha256=sha(b)))
# Source PROTO-LD predicate: declarations only; no executable pre-admission local history.
# Exhaustive truth-table control, not a physical qualification threshold.
rows=[]
for coherent,axis,scale_claim,scale_decl,coupling_claim,coupling_decl,forbidden in itertools.product([False,True],repeat=7):
 actual=coherent and axis and (not scale_claim or scale_decl) and (not coupling_claim or coupling_decl) and not forbidden
 violations=sum([not coherent,not axis,scale_claim and not scale_decl,coupling_claim and not coupling_decl,forbidden])
 assert actual==(violations==0)
 rows.append(actual)
# Source envelope homogeneous unforced restriction in an ALREADY qualified parent.
# A threshold for new locus admission is a proposed fixture, not a source-derived physical threshold.
# A(t)^2 = b/[beta+(b/A0^2-beta) exp(-2bt)] for b>0.
A0=.3;beta=1.;cases=[]
for b,threshold in itertools.product([.3,.5,.7],[.4,.6,.8,.9]):
 def event(t,y):return y[0]-threshold
 event.terminal=True;event.direction=1
 ae=np.sqrt(b/beta);reachable=bool(A0<threshold<ae)
 exact=float(np.log((b/A0**2-beta)/(b/threshold**2-beta))/(2*b)) if reachable else None
 sol=solve_ivp(lambda t,y:b*y-beta*y**3,(0,100),[A0],events=event,rtol=1e-11,atol=1e-13,max_step=.05)
 assert sol.success
 observed=float(sol.t_events[0][0]) if len(sol.t_events[0]) else None
 assert reachable==(observed is not None)
 # Parent energy donor is a separate finite normalized ledger, with prescribed transfer amount.
 # No resolved child ledger before admission. Admission != first completed resolution.
 donor=1.;transfer=.125;first_duration=.25
 local=None; parent_history=['parent_initial','parent_continuing']; residual=0.
 if reachable:
  donor-=transfer;local={'first_resolution_time':observed+first_duration,'tau_1':first_duration,'mu_history_indices':[1],'held_energy':transfer};residual=abs(donor+local['held_energy']-1)
  assert local['first_resolution_time']>observed>0 and local['tau_1']>0 and parent_history==['parent_initial','parent_continuing']
 cases.append(dict(b=b,threshold=threshold,equilibrium=float(ae),admitted=reachable,analytic_admission=exact,numeric_admission=observed,absolute_event_error=abs(observed-exact) if reachable else None,ledger_residual=residual,child=local))
# Independent normalized manufactured C=omega*tau representative, up to constant;
# compare full derivative with numerical derivative and deliberately omitted tau*domega.
def profiles(x):return 1+x/(1+x),1+.2*np.exp(-x)
def C(x):w,T=profiles(x);return w*T
x=np.linspace(.1,4,1001);w,T=profiles(x);dw=1/(1+x)**2;dT=-.2*np.exp(-x);full=w*dT+T*dw;omitted=w*dT
ref=[]
for h in [.04,.02,.01,.005]:
 numerical=(C(x+h)-C(x-h))/(2*h)
 ref.append(dict(h=h,max_error=float(np.max(abs(numerical-full)))))
orders=[float(np.log2(a['max_error']/b['max_error'])) for a,b in zip(ref,ref[1:])];assert min(orders)>1.9
# Independent scalar realization of historical complement (Paper II); synthetic structural/imbalance profiles.
S=.7*np.exp(-x*x);D=.04*np.exp(-x);I=-2*x*S+full;B=D-I;K=w*(S-B)/2;DD=w*B*T/2
comp=float(np.max(abs(K+DD/T-w*S/2)));assert comp<1e-14
out=dict(scope='Source-derived normalized mathematical controls; no measured cosmological duration or new observational prediction.',source_register=reg,admission_predicate={'combinations':len(rows),'admitted':sum(rows),'rejected':len(rows)-sum(rows)},finite_admission={'cases':cases,'admitted':sum(c['admitted'] for c in cases),'blocked':sum(not c['admitted'] for c in cases),'max_event_error':max(c['absolute_event_error'] for c in cases if c['admitted']),'max_ledger_residual':max(c['ledger_residual'] for c in cases)},continuity_gradient={'refinement':ref,'orders':orders,'omitted_term_max_absolute_error':float(np.max(abs(full-omitted))),'complement_max_absolute_error':comp},limitations=['Admission thresholds, energy allocations and first local duration are declared numerical assumptions.','Pre-admission evolution belongs to already qualified parent; no executable PROTO-LD clock or memory.','A literal physical early-universe formation time is not derived.','The source C gradient does not fix absolute C.','The normalized gradient and complement are not acceleration in SI units.'])
print(json.dumps(out,indent=2,allow_nan=False))

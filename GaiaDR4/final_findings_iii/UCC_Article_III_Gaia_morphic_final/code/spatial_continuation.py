"""LD morphic continuation of Gaia-conditioned resolved ✧ packets, in normalized units.
Source threshold is exercised with explicitly declared reduced constitutive proxies.
Neither the transition map nor its coefficients are inferred from astronomical observations.
"""
from pathlib import Path
import sys,json,csv,hashlib,zipfile,io
import numpy as np
from scipy.fft import dct,idct
R=Path(sys.argv[1]);O=R/'results';sha=lambda b:hashlib.sha256(b).hexdigest();U=R/'source_alignment/∞_ucc(20261201-202621).zip'
assert sha(U.read_bytes())=='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
keys=['Toroidal_Collapse_and_Hypersphere_Subnested.md','integrity_curvature_definition_equation.md','integrity_curvature_stabilization_equation.md','integrity_curvature_threshold_equation.md','dark_delay_acceleration_equation.md','galactic_delay-flux_equation.md','Rotation_Curves_and_RAR_Framework.md','Temporal_Continuum_Scaling.md','distorted_curvature_collapse_threshold.md','LD-LDF-LDSF_pattern.md','ld_dynamic_emergence_thresholds.md','ld3_to_ld4_planetary_metamorphics.md','ld4_solar.md','ld4_union_solar.md','ld4_union_galactic.md','Morphic_Resonance_and_Structural_Continuity.md','ld4_nested_systems_galactic.md','ld4_planetary_spacetime_recursion.md']
with zipfile.ZipFile(U) as z:
 sources={}
 for k in keys:
  hits=[n for n in z.namelist() if n.endswith(k)];assert len(hits)==1,k
  p=hits[0];sources[k]={'path':p,'sha256':sha(z.read(p))}
NAMES=('q','v','A','mu','S','E','H','transit','first','morphic_event','geometry_exponent','local_elapsed','safe_elapsed','peak_drive','event_elapsed')
# Positive local duration and ordered LD4 continuation; no new owner is created by a threshold crossing.
# ⋑ is not measured. Zero-support primary control, with predeclared sensitivity checks.
# F=(tr_next-tr_prev)/delta_u is a signed normalized transit-energy proxy, NOT an independently measured d⇴/dτ.
# The proposed post-event map retains the state and relaxes the shape exponent 1→2 while changing D=.03→.06.
# This is a declared illustrative closure, not a derivation of an astrophysical morphic geometry from the corpus.
def run(data,sel,N,dt,horizon=2.,restart=False,floor=0.,enable=True):
 x=(np.arange(N)+.5)/N;dx=1/N;ex=np.exp(-x);wshape=x/(1+x)
 init=[np.stack([data['✧_local_'+k][sel],data['✧_ω_P_'+k][sel]])[...,None] for k in NAMES[:9]]
 q,v,A,mu,S,E,H,tr,first=[np.broadcast_to(a,(*a.shape[:-1],N)).copy() for a in init];A*=1+.02*np.cos(np.pi*x);initial_A=A.copy()
 owner=A.shape[:-1]+(1,);event=np.full(owner,-1,dtype=np.int32);eta=np.ones(owner);elapsed=np.zeros(owner);safe=np.zeros(owner);peak=np.full(owner,-np.inf);event_elapsed=np.full(owner,-1.)
 stage=first>=0;ratio=data['parent_ratio'][sel];h=np.stack([np.ones(len(sel)),1/ratio])[...,None]*dt
 w0=np.sqrt(.75);a=np.exp(-.5*h);cs=np.cos(w0*h);sn=np.sin(w0*h)/w0;a11=a*(cs+.5*sn);a12=a*sn;a22=a*(cs-.5*sn)
 eig=-4*np.sin(np.pi*np.arange(N)/(2*N))**2/dx**2;diff=np.exp(.03*h*eig);diff_m=np.exp(.06*h*eig)
 total0=(E+H+tr+.5*(q*q+v*v)).mean(-1).sum(0);drift=comp=max_A=0.;min_tau=min_E=1e9;F=np.zeros_like(A)
 def field():
  s=A*np.exp(-eta*x*x);md=(mu-.3)*ex;w=1+H*wshape;t=1+q*ex
  I=np.gradient(s-md+w*t,dx,axis=-1,edge_order=2);D=.2*q*ex;B=D-I;K=w*(s-B)/2;DD=w*B*t/2
  return I,D,K,DD,t,s,w
 for k in range(round(horizon/dt)):
  V=.5*(q*q+v*v);qn=a11*q+a12*v;vn=-a12*q+a22*v;H+=V-.5*(qn*qn+vn*vn);clock=h/(1+.5*(q+qn));q,v=qn,vn;owner_clock=clock.mean(-1,keepdims=True);elapsed+=owner_clock
  ch=-np.expm1(-.5*clock)*(1-S);S+=ch;mu+=ch/.5
  b=np.where(stage,.5,.7);growth=np.exp(2*b*h);A=A*np.sqrt(growth/(1+A*A/b*(growth-1)))
  active=event>=0;A=idct(dct(A,type=2,axis=-1,norm='ortho')*np.where(active,diff_m,diff),type=2,axis=-1,norm='ortho')
  eta+=np.where(active,-np.expm1(-.5*owner_clock)*(2-eta),0.)
  new=(~stage)&(A>=.65);first[new]=100+(k+1)*dt;stage|=new
  f=np.where(stage,.8,.7);tot=E+H;up=f+.1*mu;down=1-f;target=tot*up/(up+down);E=target+(E-target)*np.exp(-(up+down)*clock);H=tot-E
  I,D,K,DD,t,s,w=field();comp=max(comp,float(np.max(abs(K+DD/t-w*s/2))))
  before=tr.copy();sent=H*(-np.expm1(-np.maximum(DD,0)*clock));H-=sent;tr+=sent;received=tr*(-np.expm1(-2*dt/(1+ratio[None,:,None])));tr-=received;H+=received[::-1];F=(tr-before)/clock
  I,D,K,DD,t,s,w=field();drive=(D-I-F-floor)/2.;worst=drive.max(-1,keepdims=True);peak=np.maximum(peak,worst)
  # Event changes only the regime flag. Physical state, τ lineage and owner are retained byte-for-byte at the event.
  onset=(event<0)&(worst>0)&enable
  if onset.any():
   event[onset]=k+1;event_elapsed[onset]=elapsed[onset]
  safe=np.where(worst<=0,safe+owner_clock,0.)
  total=(E+H+tr+.5*(q*q+v*v)).mean(-1).sum(0);drift=max(drift,float(np.max(abs(total/total0-1))));min_tau=min(min_tau,float(t.min()));min_E=min(min_E,float(min(E.min(),H.min(),tr.min())));max_A=max(max_A,float(A.max()))
  if restart and k+1==round(horizon/dt)//2:
   buf=io.BytesIO();vals=(q,v,A,mu,S,E,H,tr,first,event,eta,elapsed,safe,peak,event_elapsed);np.savez(buf,**{'✧_local_'+n:a[0] for n,a in zip(NAMES,vals)},**{'✧_ω_P_'+n:a[1] for n,a in zip(NAMES,vals)},flow=F);buf.seek(0)
   with np.load(buf,allow_pickle=False) as z:
    q,v,A,mu,S,E,H,tr,first,event,eta,elapsed,safe,peak,event_elapsed=[np.stack([z['✧_local_'+n],z['✧_ω_P_'+n]]) for n in NAMES];F=z['flow'].copy()
   stage=first>=0
 I,D,K,DD,t,s,w=field();theta=I-abs(D);drive=(D-I-F-floor)/2.;worst=drive.max(-1,keepdims=True);candidate=299792458.**2*(-q*ex/t)[0]/data['radius_m'][sel,None]
 # Resolved is deliberately stringent: positive shape change and >=0.1 *owner-local* duration without a supercritical cell.
 # This is finite-window clearance of this reduced criterion, not an attractor proof.
 switched=event>=0;changed=eta>1+1e-6;cleared=switched&changed&(safe>=.1)&(worst<=0);pending=switched&~cleared;never=~switched;never_supercritical=never&(peak<=0);never_unresolved=never&~never_supercritical
 assert drift<1e-10 and comp<1e-12 and min_tau>0 and min_E>=-1e-12 and max_A<1.0 and np.isfinite(candidate).all();assert np.all(eta>=1)&np.all(eta<=2);assert np.all(mu>=init[3]-1e-14);assert int(cleared.sum()+pending.sum()+never_supercritical.sum()+never_unresolved.sum())==event.size
 geom=np.mean(np.gradient(t,dx,axis=-1,edge_order=2)**2,axis=-1)
 stats=dict(energy_relative_drift=drift,complement_residual=comp,min_positive_delay=min_tau,min_energy_compartment=min_E,max_amplitude=max_A,initial_perturbation=float(np.ptp(initial_A,axis=-1).max()),final_perturbation=float(np.ptp(A,axis=-1).max()),threshold_positive_cells=int((theta>0).sum()),threshold_neutral_cells=int((theta==0).sum()),threshold_negative_cells=int((theta<0).sum()),threshold_min=float(theta.min()),threshold_max=float(theta.max()),threshold_cells=int(theta.size),candidate_min=float(candidate.min()),candidate_max=float(candidate.max()),morphic_supercritical_cells=int((drive>0).sum()),morphic_nonpositive_cells=int((drive<=0).sum()),owner_count=int(event.size),owner_event_count=int(switched.sum()),owner_geometry_changed_count=int((switched&changed).sum()),owner_cleared_count=int(cleared.sum()),owner_pending_count=int(pending.sum()),owner_never_supercritical_count=int(never_supercritical.sum()),owner_untriggered_supercritical_count=int(never_unresolved.sum()),max_geometry_exponent=float(eta.max()),max_morphic_drive=float(drive.max()),min_morphic_drive=float(drive.min()),max_geometric_retention_integral=float(geom.max()),min_geometric_retention_integral=float(geom.min()),min_postevent_elapsed=float((elapsed-event_elapsed)[switched].min()) if switched.any() else None)
 return stats,(q,v,A,mu,S,E,H,tr,first,event,eta,elapsed,safe,peak,event_elapsed,F),theta,candidate,drive,geom,cleared
# Separate source Helmholtz and geometric-memory controls. Neumann eigenmodes on [0,1].
# Delay perturbation is mean-free; positive characteristic duration is a separate quantity.
resonance=[]
for mode in (1,2,3):
 for N in (32,64,128,256):
  dx=1/N;x=(np.arange(N)+.5)*dx;k=mode*np.pi;y=np.cos(k*x);pad=np.pad(y,1,mode='edge');lap=(pad[2:]-2*y+pad[:-2])/dx**2
  grad=np.diff(np.r_[y[0],y,y[-1]])/dx;mu=float(dx*np.sum(grad**2));exact=k*k/2
  resonance.append(dict(mode=mode,cells=N,normalized_helmholtz_residual=float(np.max(abs(lap+k*k*y))/k**2),geometric_retention_relative_error=abs(mu/exact-1)))
for mode in (1,2,3):
 a=[r for r in resonance if r['mode']==mode];assert all(a[i+1]['normalized_helmholtz_residual']<a[i]['normalized_helmholtz_residual']/3.8 for i in range(3))
# ODE echo independently integrated, not equated with a separately prescribed spatial gradient integral.
from scipy.integrate import solve_ivp
memory=[]
for gamma in (.1,.5,1.):
 for m0,mref in ((.2,1.),(1.,.2)):
  t=np.linspace(0,5,101);sol=solve_ivp(lambda t,y:-gamma*(y-mref),(0,5),[m0],t_eval=t,rtol=1e-11,atol=1e-13,method='DOP853');err=float(np.max(abs(sol.y[0]-(mref+(m0-mref)*np.exp(-gamma*t)))));assert sol.success and err<1e-9;memory.append(dict(gamma=gamma,initial=m0,reference=mref,max_error=err))
reports=[];counts=('threshold_positive_cells','threshold_negative_cells','threshold_neutral_cells','threshold_cells','morphic_supercritical_cells','morphic_nonpositive_cells','owner_count','owner_event_count','owner_geometry_changed_count','owner_cleared_count','owner_pending_count','owner_never_supercritical_count','owner_untriggered_supercritical_count');maxes=('energy_relative_drift','complement_residual','max_amplitude','initial_perturbation','final_perturbation','threshold_max','candidate_max','max_geometry_exponent','max_morphic_drive','max_geometric_retention_integral');mins=('min_positive_delay','min_energy_compartment','threshold_min','candidate_min','min_morphic_drive','min_geometric_retention_integral')
with (O/'spatial_continuation.csv').open('w',newline='') as f:
 writer=csv.writer(f);writer.writerow(['scenario','source_id','local_tau_ref_s','parent_to_local_tau_ratio','radius_m','local_theta_min','local_theta_max','parent_theta_min','parent_theta_max','local_candidate_log_delay_gradient_acceleration_min_m_s2','local_candidate_log_delay_gradient_acceleration_max_m_s2','local_event_step','parent_event_step','local_event_elapsed','parent_event_elapsed','local_geometry_exponent','parent_geometry_exponent','local_final_max_morphic_drive','parent_final_max_morphic_drive','local_geometric_retention_integral','parent_geometric_retention_integral','local_finite_window_clearance','parent_finite_window_clearance'])
 for label in ('A','B'):
  with np.load(O/'population'/f'substrate_{label}.npz',allow_pickle=False) as z:data={k:z[k] for k in z.files}
  assert len(data['source_id'])==33748;batch=[];count=0
  for start in range(0,len(data['source_id']),1024):
   sel=np.arange(start,min(start+1024,len(data['source_id'])));stats,st,th,cand,drive,geom,clear=run(data,sel,16,.05);batch.append(stats);count+=len(sel)
   ev,eta,elapsed=st[9],st[10],st[14];writer.writerows(zip([label]*len(sel),data['source_id'][sel],data['tau_ref_s'][sel],data['parent_ratio'][sel],data['radius_m'][sel],th[0].min(-1),th[0].max(-1),th[1].min(-1),th[1].max(-1),cand.min(-1),cand.max(-1),ev[0,:,0],ev[1,:,0],elapsed[0,:,0],elapsed[1,:,0],eta[0,:,0],eta[1,:,0],drive[0].max(-1),drive[1].max(-1),geom[0],geom[1],clear[0,:,0],clear[1,:,0]))
  order=np.argsort(data['tau_ref_s'],kind='stable');sel=order[np.round(np.linspace(0,len(order)-1,16)).astype(int)]
  ref,st,*_=run(data,sel,16,.05);rr,st2,*_=run(data,sel,16,.05,restart=True);assert ref==rr and all(np.array_equal(a,b) for a,b in zip(st,st2))
  r3,st3,*_=run(data,sel,32,.025);r4,st4,*_=run(data,sel,64,.0125);dif=lambda a,b:max(float(np.max(abs(x.mean(-1)-y.mean(-1)))) for x,y in zip(a[:8],b[:8]));sens=[]
  for floor in (.1,.2):
   rs,*_=run(data,sel,16,.05,floor=floor);sens.append({'dimensional_support_proxy':floor,**rs})
  control,*_=run(data,sel,16,.05,enable=False)
  long,*_=run(data,sel,16,.05,horizon=20.)
  reports.append(dict(scenario=label,cases=count,**{k:max(r[k] for r in batch) for k in maxes},**{k:min(r[k] for r in batch) for k in mins},**{k:sum(r[k] for r in batch) for k in counts},subset_restart_cases=len(sel),subset_restart_exact=True,cell_mean_refinement_16_to_32=dif(st,st3),cell_mean_refinement_32_to_64=dif(st3,st4),subset_event_counts_by_resolution=[ref['owner_event_count'],r3['owner_event_count'],r4['owner_event_count']],subset_support_sensitivity=sens,subset_disabled_morphic_control=control,subset_extended_horizon_20=long))
  print('completed scenario '+label,file=sys.stderr,flush=True)
with np.load(O/'population/substrate_A.npz',allow_pickle=False) as data:
 r=data['radius_m'];GM=1.3271244e20*data['mass_solar'];c=299792458.;u=GM/(r*c*c);assert np.all(1-2*u>0);base=GM/r**2;loggrad=base/(1-2*u)
 conventional={'cases':len(r),'maximum_relative_log_lapse_gradient_vs_Newtonian':float(np.max(abs(loggrad/base-1))),'scope':'Conventional weak-field log-lapse gradient, not additional UCC force.'}
print(json.dumps({'scope':'Catalogue-conditioned LD4 same-owner morphic continuation of Article II states. Conditional normalized transition model, no empirical rotation prediction.','sources':sources,'parameters':{'coordinate':'normalized 1D minor-radius envelope, reflecting boundaries','gain_before':.7,'gain_after':.5,'saturation':1.,'diffusion_before':.03,'diffusion_after_morphic_event':.06,'geometry_exponent_target_before':1.,'geometry_exponent_target_after':2.,'geometry_relaxation_rate':.5,'perturbation':.02,'base_cells':16,'dt':.05,'horizon':2.,'Y':2.,'D_c':'.2*q*exp(-x) as Article II','restorative_diagnostic':'I-abs(D)','morphic_drive':'(D-I-F-floor)/Y, signed scalar source reduction; F=change in normalized transit energy/local elapsed time; floor=0 primary, 0.1/0.2 sensitivity only','clearance':'event, shape change >1e-6, max drive nonpositive continuously for >=0.1 owner-local normalized time; not proof of dynamical attractor','transport':'Article II donor-limited exchange; distinct parent rates','owner':'same LD4 owner after event; no new independent locus inferred','geometry':'proposed exponential shape relaxation and diffusion map; not source-derived physical closure'},'reports':reports,'morphic_resonance_controls':resonance,'geometric_memory_echo_controls':memory,'conventional_gravitational_delay_projection':conventional},ensure_ascii=False,indent=2,allow_nan=False))

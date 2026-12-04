"""Conditional source-informed hybrid fixture. Usage: python integrated.py ROOT OUTPUT_DIR.
Not a calibrated stellar evolution or UCC gravitational solver. No private UTL content exported."""
import numpy as np, pathlib, sys, json, hashlib, zipfile, re, runpy, tempfile, contextlib, io, csv
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
p=root/'files/ApRvs_000_001_001.parquet'; assert sha(p.read_bytes())=='516737b1bd4d255af64388c03880a806a745d2c989c996aa87e715c6c328ff02'
zp=root/'source_alignment/∞_ucc(20261201-202621).zip';assert sha(zp.read_bytes())=='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
keys=['subnested_delay_equations','toroidal_collapse_and_hypersphere_subnested','causal_field_stability','recursive_entropy-memory_equation','integrity_curvature_definition_equation','integrity_curvature_stabilization_equation','dark_delay_acceleration_equation','galactic_delay-flux_equation','ld4_solar','integrity_recursion_loop_equation','ld3_to_ld4_planetary_metamorphics','continuity_invariants','thermodynamic_closure_and_coherence_entropy']
register=[]
with zipfile.ZipFile(zp) as z:
 assert z.testzip() is None
 for n in z.namelist():
  if any(n.lower().endswith(k+'.md') for k in keys):
   b=z.read(n);s=b.decode();date=re.search(r'(?im)^date(?:[ _]updated)?:\s*[\"\']?(\d{4}-\d{2}-\d{2})',s);register.append(dict(path=n,sha256=sha(b),date=date.group(1) if date else None))
 assert len(register)==14
# Re-decode raw catalogue using previously checked decoder, not an independent reader.
dec=pathlib.Path(__file__).resolve().parent/'gaia_checkpoint/gaia_aprvs_mapping.py';sys.path.insert(0,str(dec.parent))
with tempfile.TemporaryDirectory() as tmp:
 old=sys.argv;sys.argv=[str(dec),str(p),tmp]
 with contextlib.redirect_stdout(io.StringIO()):d=runpy.run_path(str(dec),run_name='__main__')
 sys.argv=old; a=d['cols'];assert sha((pathlib.Path(tmp)/'stellar_mapping.csv').read_bytes())=='dfbcf7f55d2a71234a90193ac3fe3ad75c39bd878e5dd6264c3a287272e9ff39'
GM=1.3271244e20;G=6.67430e-11;R0=6.957e8;L0=3.828e26;c=299792458.
m=a['mass_flame_spec'];r=a['radius_flame_spec'];L=a['lum_flame_spec'];T=a['teff_gspspec_calib'];g=a['logg_gspspec_calib'];z=a['gravredshift_flame_spec'];Z=a['mh_gspspec_calib'];ids=a['source_id'];valid=np.isfinite(m)&np.isfinite(r)&(m>0)&(r>0);idx=np.where(valid)[0];assert len(idx)==33748 and len(ids)==46123
M=m[idx].astype(float);R=r[idx].astype(float)*R0;lum=L[idx].astype(float)*L0;temp=T[idx].astype(float);tau=np.sqrt(R**3/(GM*M));assert np.all(np.isfinite(lum)&(lum>0));energy=lum*tau;binding=(GM*M)**2/(G*R);kh=binding/lum
# Prior conservative HQ mask, not full official selection (S/N absent).
def chars(v,k):return np.array([int(x[k:k+1]) if isinstance(x,bytes) and len(x)>k and x[k:k+1].isdigit() else -1 for x in v])
F=np.stack([chars(a['flags_gspspec'],k) for k in range(16)],1)
def err(k):return (a[k+'_upper_calib']-a[k+'_lower_calib'])/2
GS=((g>=3.6)|(T>=4150)|((g<=2.4)&(T>=3800)))&(Z<=.75)&np.isfinite(g)&np.isfinite(T)&np.isfinite(Z)
base=GS&(T>3500)&(g>0)&(g<5)&(err('teff_gspspec')>=0)&(err('teff_gspspec')<375)&(err('logg_gspspec')>=0)&(err('logg_gspspec')<.5)&(err('mh_gspspec')>=0)&(err('mh_gspspec')<.25)&((T>=3800)|(g<=3.5))&((T>=4150)|(g<=2.4)|(g>=3.6))&(F[:,3:6]>=0).all(1)&(F[:,3:6]<2).all(1)&(F[:,6]>=0)&(F[:,6]<4)&(F[:,7]>=0)&(F[:,7]<3)&(F[:,14]>=0)&(F[:,14]<3)
MQ=base&(F[:,:3]>=0).all(1)&(F[:,:3]<2).all(1);HQ=MQ&(F[:,:6]==0).all(1)&(F[:,6]==0)&(F[:,8:12]==0).all(1)
# Manufactured scalar profile: new shapes, not measured fields. x=r/R for each owner.
def field(A,mu,H,q,x=1.):
 s=A*np.exp(-x*x);md=(mu-.3)*np.exp(-x);w=1+H*x/(1+x);t=1+q*np.exp(-x);U=s-md+w*t;I=-2*x*s+md+w*(-q*np.exp(-x))+t*H/(1+x)**2;D=.2*q*np.exp(-x);B=D-I;K=w*(s-B)/2;DD=w*B*t/2
 return U,I,B,K,DD,t,s,w
# Two distinct owners, each with own held E, halo H, q/v perturbation and outward transit.
# Exact oscillator, entropy step, cubic envelope step, conservative transfers; new stage and conductance closure.
def simulate(ratios,amp=.1,zeta=.5,strength=1.,horizon=100.,dt=.25,ep=.5,saturation=True,checkpoint=False):
 ratios=np.asarray(ratios,float);N=len(ratios);rate=np.stack([np.ones(N),1/ratios]);q=np.full((2,N),amp);v=np.zeros_like(q);A=np.full_like(q,.3);mu=np.full_like(q,.3);S=np.full_like(q,.8);E=np.full_like(q,.8);H=np.full_like(q,.2);tr=np.zeros_like(q);stage=np.zeros_like(q,dtype=bool);first=np.full_like(q,-1.);initial=2+amp**2
 mins=[1+amp,.3,.8,.2,0.];mxA=.3;drift=comp=0.;fail=None;completed_steps=0
 h=rate*dt;w0=np.sqrt(1-zeta*zeta);ex=np.exp(-zeta*h);cs=np.cos(w0*h);sn=np.sin(w0*h)/w0;a11=ex*(cs+zeta*sn);a12=ex*sn;a22=ex*(cs-zeta*sn)
 for k in range(round(horizon/dt)):
  V=.5*(q*q+v*v);qn=a11*q+a12*v;vn=-a12*q+a22*v
  if np.any(1+qn<=0):fail='duration domain';break
  H+=V-.5*(qn*qn+vn*vn);clock=h/(1+.5*(q+qn));q,v=qn,vn
  c0=1-ep;delta=1-S
  if c0==0:mu+=delta*clock
  else:
   ch=-np.expm1(-c0*clock)*delta;S+=ch;mu+=ch/c0
  gain=np.where(stage,.5,.7);growth=np.exp(2*gain*h);A=A*np.sqrt(growth/(1+A*A/gain*(growth-1))) if saturation else A*np.exp(gain*h)
  new=(~stage)&(A>=.65);first[new]=(k+1)*dt;stage|=new
  f=np.where(stage,.8,.7);tot=E+H;up=f+.1*mu;down=1-f;target=tot*up/(up+down);E=target+(E-target)*np.exp(-(up+down)*clock);H=tot-E
  U,I,B,K,DD,t,s,w=field(A,mu,H,q);comp=max(comp,float(np.max(abs(K+DD/t-w*s/2))))
  sent=H*(-np.expm1(-strength*np.maximum(DD,0)*clock));H-=sent;tr+=sent;received=tr*(-np.expm1(-2*dt/(1+ratios)));tr-=received;H+=received[::-1]
  tot=(E+H+tr+.5*(q*q+v*v)).sum(axis=0);drift=max(drift,float(np.max(abs(tot/initial-1))));mins=[min(a,float(b.min())) for a,b in zip(mins,[1+q,mu,E,H,tr])];mxA=max(mxA,float(A.max()));completed_steps=k+1
  if not np.isfinite(tot).all() or min(mins[2:])<-1e-10:fail='accounting domain';break
  if checkpoint and k+1==round(horizon/dt)//2:
   buf=io.BytesIO();names=('q','v','A','mu','S','E','H','tr','stage','first');vals=(q,v,A,mu,S,E,H,tr,stage,first)
   np.savez(buf,**{'✧_local_'+key:val[0] for key,val in zip(names,vals)},**{'✧_ω_P_'+key:val[1] for key,val in zip(names,vals)});buf.seek(0)
   with np.load(buf,allow_pickle=False) as st:q,v,A,mu,S,E,H,tr,stage,first=tuple(np.stack([st['✧_local_'+key],st['✧_ω_P_'+key]]) for key in names)

 U,I,B,K,DD,t,s,w=field(A,mu,H,q);fd=(field(A,mu,H,q,1+1e-5)[0]-field(A,mu,H,q,1-1e-5)[0])/2e-5
 stats=dict(rows=N,dt=dt,horizon=horizon,completed=fail is None,elapsed=completed_steps*dt,reason=fail,min_duration=mins[0],min_retention=mins[1],min_held=mins[2],min_halo=mins[3],min_transit=mins[4],max_amplitude=mxA,max_energy_relative_drift=drift,max_complement_error=comp,final_gradient_error=float(np.max(abs(fd-I))),owner_transition_count=int(stage[0].sum()),parent_transition_count=int(stage[1].sum()),max_final_mu=float(mu.max()),max_final_abs_q=float(abs(q).max()),max_final_combined_product_change=float(np.max(abs(E*(1+q)*mu/(.8*(1+amp)*.3)-1))))
 return stats,dict(q=q,v=v,A=A,mu=mu,S=S,E=E,H=H,transit=tr,I=I,DD=DD,potential_difference=1+H-U,first=first)
order=np.argsort(tau,kind='stable');chosen=order[np.round(np.linspace(0,len(tau)-1,16)).astype(int)];med=float(np.median(tau));controls=[]
for ratio in (2.4,10,100):
 for strength in (.1,1,10):
  for amp in (.1,1.2):
   x,_=simulate(np.full(16,ratio),amp=amp,strength=strength,dt=.125);controls.append(dict(parent_ratio=ratio,strength=strength,amplitude=amp,**x))
negative=[]
for name,kw in [('undamped_large',dict(amp=1.2,zeta=0.)),('critical_entropy',dict(ep=1.)),('amplifying_entropy',dict(ep=1.5)),('no_saturation',dict(saturation=False))]:
 x,_=simulate(np.full(16,10.),horizon=20,dt=.125,**kw);negative.append(dict(control=name,**x))
# One separate hypothetical parent per source, parent duration 100*catalogue median. No actual network.
ratios=100*med/tau;coarse,xc=simulate(ratios,dt=.25);fine,xf=simulate(ratios,dt=.125)
restart_a,xa=simulate(ratios,dt=.125,checkpoint=True);assert restart_a==fine and all(np.array_equal(xa[k],xf[k]) for k in xf)
refine={k:float(np.max(abs(xf[k]-xc[k]))) for k in xf if k!='first'};third,x3=simulate(ratios[chosen],dt=.0625);sub,xs=simulate(ratios[chosen],dt=.125);refine_subset={k:float(np.max(abs(x3[k]-xs[k]))) for k in xs if k!='first'}
def stats(v,mask=None):
 v=np.asarray(v);v=v[np.isfinite(v)&(True if mask is None else mask)];return dict(n=len(v),min=float(v.min()),p16=float(np.quantile(v,.16)),median=float(np.median(v)),p84=float(np.quantile(v,.84)),max=float(v.max()),median_abs=float(np.median(abs(v))),rms=float(np.sqrt(np.mean(v*v)))) if len(v) else {'n':0}
# Additional population scenario: parent duration strictly longer than every stellar input.
long_ratios=1000*med/tau;assert np.all(long_ratios>1)
long_stats,xlong=simulate(long_ratios,dt=.125);long_coarse,xlongc=simulate(long_ratios,dt=.25)
restart_b,xb=simulate(long_ratios,dt=.125,checkpoint=True);assert restart_b==long_stats and all(np.array_equal(xb[k],xlong[k]) for k in xlong)
long_refine={k:float(np.max(abs(xlong[k]-xlongc[k]))) for k in xlong if k!='first'}
# At the initial oscillator turning point d(tau)/dt=0 but d(mu)/dt is nonzero.
# Thus substituting a ratio of time derivatives for the historical delay-coordinate partial is invalid there.
flux_coordinate_control={'initial_duration_derivative_normalized':0.,'initial_retention_derivative_normalized':.2/1.1,'time_derivative_ratio_defined':False,'interpretation':'The original delay-coordinate derivative needs independent specification; no division by zero, no identification of flux with a physical energy rate.'}
# Conditional potential conversion: Phi=-GM/r + eta*(GM/R)*(U(x)-U(infinity)). Same potential for g and redshift. No fit.
baseg=GM*M/R**2;basez=GM*M/(R*c)/1000
def compare(states):
 comparisons=[]
 for eta in (-1.,-.1,0.,.1,1.):
  pg=baseg*(1+eta*states['I'][0]);pz=basez*(1+eta*states['potential_difference'][0]);lg=np.full_like(pg,np.nan);pos=pg>0;lg[pos]=np.log10(pg[pos]*100)
  comparisons.append(dict(eta=eta,nonpositive_gravity=int((~pos).sum()),all_gravity_dex=stats(lg-g[idx]),HQ_gravity_dex=stats(lg-g[idx],HQ[idx]),all_redshift_km_s=stats(pz-z[idx]),HQ_redshift_km_s=stats(pz-z[idx],HQ[idx])))
 return comparisons
comparisons=compare(xf);long_comparisons=compare(xlong)
# Source thermal relaxation homogeneous limit, conditional assignment alpha=1/t_KH versus 1/t_dyn.
# Compare fraction of an initial perturbation removed after 100 dynamical durations. Not a stellar thermal evolution prediction.
thermal_fraction=-np.expm1(-100*tau/kh)
thermal_control={'candidate_KH_relaxation_fraction':stats(thermal_fraction),'candidate_dyn_relaxation_fraction':float(-np.expm1(-100.)),'interpretation':'alpha=1/t_KH and alpha=1/t_dyn are distinct conditional assignments; no measured relaxation coefficient.'}
def export_population(filename,ratios,xf):
 with (out/filename).open('w',newline='') as f:
  wr=csv.writer(f);wr.writerow(['source_id','tau_dyn_s','mass_solar','radius_solar','lum_solar','teff_K','radiated_energy_per_dyn_J','binding_scale_J','kelvin_helmholtz_s','hypothetical_parent_ratio','conservative_HQ','held_final_norm','halo_final_norm','outbound_transit_final_norm','tau_factor_final','retention_final_norm','structure_amplitude_final','integrity_projection_final','dark_delay_final_norm','potential_difference_norm','illustrative_stage_event_local_time'])
  for j,i in enumerate(idx):wr.writerow([int(ids[i]),tau[j],M[j],R[j]/R0,lum[j]/L0,temp[j],energy[j],binding[j],kh[j],ratios[j],int(HQ[i]),xf['E'][0,j],xf['H'][0,j],xf['transit'][0,j],1+xf['q'][0,j],xf['mu'][0,j],xf['A'][0,j],xf['I'][0,j],xf['DD'][0,j],xf['potential_difference'][0,j],xf['first'][0,j]])
export_population('source_level_results.csv',ratios,xf)
export_population('source_level_longer_parent.csv',long_ratios,xlong)
# Persist the complete evolved local and parent state for the spatial continuation.
for label, rr, state in [('A',ratios,xf),('B',long_ratios,xlong)]:
 names=('q','v','A','mu','S','E','H','transit','first')
 np.savez(out/f'substrate_{label}.npz',source_id=ids[idx],tau_ref_s=tau,radius_m=R,mass_solar=M,parent_ratio=rr,**{'✧_local_'+k:state[k][0] for k in names},**{'✧_ω_P_'+k:state[k][1] for k in names})

result=dict(substrate_restart={'cases':2*len(idx),'endpoint_identical':True,'checkpoint_step':400,'owner_local_packets':['✧_local','✧_ω_P'],'scope':'serialization and restoration of evolving arrays; numerical index not true_n'},scope='Source-informed conditional hybrid scenario, not calibrated stellar evolution or empirical UCC prediction.',input_sha256=sha(p.read_bytes()),archive_sha256=sha(zp.read_bytes()),sources=register,rows=len(ids),eligible=len(idx),HQ_eligible=int(HQ[idx].sum()),controls=controls,negative_controls=negative,population_coarse=coarse,population_fine=fine,endpoint_refinement=refine,subset_refinement=refine_subset,physical_scales={'tau_s':stats(tau),'radiated_energy_per_dyn_J':stats(energy),'binding_scale_J':stats(binding),'kelvin_helmholtz_s':stats(kh),'thermal_to_dynamic_ratio':stats(kh/tau),'parent_ratio':stats(ratios),'parent_ratio_below_one':int((ratios<1).sum()),'positive_temperature_count':int(np.sum(np.isfinite(temp)&(temp>0)))},longer_parent_population=long_stats,longer_parent_coarse=long_coarse,longer_parent_ratio=stats(long_ratios),longer_parent_refinement=long_refine,delay_flux_coordinate_control=flux_coordinate_control,conditional_gravity_redshift=comparisons,longer_parent_conditional_gravity_redshift=long_comparisons,thermal_relaxation_control=thermal_control,limitations=['Parent duration fixed at 100 times catalogue median; separate hypothetical two-owner scenarios, no real Galactic geometry.','L*tau is conventional radiated energy scale, not observed exchangeable reservoir; normalized ledger is not stellar rest mass.','Spatial profiles, coefficients, stage threshold .65 and gain change, transport conductance, potential conversion eta are new assumptions. Source equations used in reduced regimes, not full PDE or calibrated metamorphosis.','Entropy S normalized structural state, not thermodynamic entropy.','No simultaneous E*tau*mu constraint; product change diagnostic retained.','Catalogue reference is model-derived, not independent physical measurement.','No actual GaiaSource kinematics, independent lensing, merger or cosmological observations.'],source_level_csv_sha256=sha((out/'source_level_results.csv').read_bytes()),longer_parent_csv_sha256=sha((out/'source_level_longer_parent.csv').read_bytes()))
(out/'results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print('done',fine,flush=True)

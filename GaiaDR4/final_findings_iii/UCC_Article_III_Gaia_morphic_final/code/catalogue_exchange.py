"""Fresh Gaia-conditioned controls, source equations and separate historical rotation comparison.
Not a calibrated UCC astrophysical model. No private UTL sources exported."""
import sys,pathlib,hashlib,json,zipfile,re,runpy,contextlib,io,tempfile,csv
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.integrate import solve_ivp
R=pathlib.Path(sys.argv[1]); O=pathlib.Path(sys.argv[2]); O.mkdir(exist_ok=True,parents=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=R/'files/ApRvs_000_001_001.parquet'; assert sha(p)=='516737b1bd4d255af64388c03880a806a745d2c989c996aa87e715c6c328ff02'
U=R/'source_alignment/∞_ucc(20261201-202621).zip';assert sha(U)=='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
dec=pathlib.Path(__file__).resolve().parent/'gaia_checkpoint/gaia_aprvs_mapping.py';sys.path.insert(0,str(dec.parent))
with tempfile.TemporaryDirectory() as tmp:
 old=sys.argv;sys.argv=[str(dec),str(p),tmp]
 with contextlib.redirect_stdout(io.StringIO()): d=runpy.run_path(str(dec),run_name='__main__')
 sys.argv=old; a=d['cols']
# Anchor-relative geometry: periodic finite volume surface measure r*H dtheta.
# Conservative face flux; prescribed exchange with parent reservoir, not inferred astrophysical coupling.
controls=[]
for R0,r in [(2.,.5),(3.,1.),(1.1,1.)]:
 for N in [32,64,128,256]:
  h=2*np.pi/N;t=(np.arange(N)+.5)*h;H=R0+r*np.cos(t);V=r*H*h;Hf=R0+r*np.cos(np.arange(N)*h)
  mu=R0/H; u=.6; Jf=Hf*(R0/Hf)*u; div=(np.roll(Jf,-1)-Jf)/V
  # Uniform density is admissible with a geometry-dependent physical speed.
  uniform_flux=Hf*(R0*u/Hf); uniform_div=(np.roll(uniform_flux,-1)-uniform_flux)/V
  assert max(abs(uniform_div))<1e-12
  assert max(abs(div))<1e-12
  # exact manufactured solution for advective density when constant v_theta: m=H*mu advects
  # conservative centered derivative integrated via DOP853; separate local parent exchange.
  init=1+.2*np.sin(t); parent=5.; rate=.1
  def rhs(time,y):
   m=y[:-1];f=u*(m+np.roll(m,1))/2;ex=rate*(y[-1]/5-m);return np.r_[-(np.roll(f,-1)-f)/(r*h)+ex,-r*h*sum(ex)]
  y0=np.r_[init,parent]; sol=solve_ivp(rhs,[0,1],y0,rtol=2e-11,atol=2e-13,method='DOP853'); assert sol.success
  total=r*h*sol.y[:-1].sum(axis=0)+sol.y[-1]; drift=max(abs(total/total[0]-1));assert drift<1e-10 and sol.y.min()>0
  exact=1+.2*np.exp(-rate)*np.sin(t-u/r)
  err=float(np.max(np.abs(sol.y[:-1,-1]-exact)/H))
  controls.append(dict(R=R0,r=r,N=N,stationary_residual=float(max(abs(div))),uniform_density_variable_speed_residual=float(max(abs(uniform_div))),exchange_ledger_relative_drift=float(drift),dynamic_density_error=err,min_density=float((sol.y[:-1]/H[:,None]).min())))
for j in range(0,len(controls),4):
 assert all(controls[k]["dynamic_density_error"]/controls[k+1]["dynamic_density_error"]>3.5 for k in range(j,j+3))
# Actual catalogue parameters; conventional blackbody spectral estimate, not measured spectral bins.
M=a['mass_flame_spec']; rad=a['radius_flame_spec']; L=a['lum_flame_spec']; T=a['teff_gspspec_calib']; ids=a['source_id']; eligible=np.isfinite(M)&np.isfinite(rad)&(M>0)&(rad>0); ok=eligible&np.isfinite(L)&(L>0)&np.isfinite(T)&(T>0)
assert len(ids)==46123 and eligible.sum()==33748
M=M[ok];rad=rad[ok]*6.957e8;L=L[ok]*3.828e26;T=T[ok];ids=ids[ok];GM=1.3271244e20;c=299792458.;hP=6.62607015e-34;k=1.380649e-23;SB=5.670374419e-8
tau=np.sqrt(rad**3/(GM*M));E=L*tau;Lbb=4*np.pi*rad**2*SB*T**4
# Integrate dimensionless Planck x=h c/(lambda k T), normalized to pi^4/15, 0..80 (tail negligible).
# seven wavelength bands: <.01nm, .01..10nm, 10..400nm, 400..700nm, .7um..1mm, 1mm..1m, >1m.
limits=np.array([np.inf,1.,1e-3,700e-9,400e-9,10e-9,.01e-9,0.]);
with np.errstate(divide="ignore"):
 bounds=np.clip(hP*c/(k*T[:,None]*limits[None,:]),0,80)
bands=['radio','microwave','infrared','visible','UV','X-ray','gamma']
def fractions(n):
 x,w=leggauss(n);out=[]
 for j in range(7):
  lo,hi=bounds[:,j],bounds[:,j+1];z=(hi-lo)[:,None]/2*x+(lo+hi)[:,None]/2;f=np.divide(z**3,np.expm1(z),out=np.zeros_like(z),where=z!=0);out.append((hi-lo)/2*(f@w)/(np.pi**4/15))
 return np.stack(out,1)
f=fractions(64);f2=fractions(128);closure=max(abs(f2.sum(1)-1));refine=np.max(abs(f-f2));assert closure<1e-10 and refine<1e-9
# Catalogue-conditioned conventional Planck bands and conservative energy ledger.
# Four directed ring transfers across four relative owners, bounded by donor.
# Separate E*tau*mu ledger is tested in Stage 04, not here.
# Closed chain ledger: split each star's emitted energy across four model owners, arbitrary exchange fractions.
with (R/'results/population/source_level_results.csv').open() as fsrc:state={int(x['source_id']):x for x in csv.DictReader(fsrc)}
w=np.array([[float(state[int(i)][k]) for k in ('held_final_norm','halo_final_norm','outbound_transit_final_norm')] for i in ids]);assert np.all(w>=0) and np.all(w.sum(1)>0);w/=w.sum(1)[:,None]
B=E[:,None]*f2;owners=np.stack([B*w[:,0,None],B*w[:,1,None],B*w[:,2,None]*.5,B*w[:,2,None]*.5]); start=owners.sum(0);transit=np.zeros_like(owners);maxdrift=0
for _ in range(32):
 send=owners*.025;owners-=send;transit+=send;receive=transit*.35;transit-=receive;owners+=np.roll(receive,1,axis=0)
 delta=np.abs((owners+transit).sum(0)-start);maxdrift=max(maxdrift,float(np.max(delta.sum(1)/E)))
assert maxdrift<1e-12 and owners.min()>=0
# Stellar L-R-T closure, correlated catalogue-derived quantities (not independent observations).
rel=Lbb/L-1
stats=lambda q:dict(min=float(np.min(q)),median=float(np.median(q)),max=float(np.max(q)),rms=float(np.sqrt(np.mean(q*q))))
with (O/'gaia_spectral_results.csv').open('w') as fo:
 wr=csv.writer(fo);wr.writerow(['source_id','tau_dyn_s','L_W','T_K','R_m','E_per_tau_J','blackbody_L_relative_difference']+[f'{b}_fraction' for b in bands]);wr.writerows(zip(ids,tau,L,T,rad,E,rel,*f2.T))
# Original historical rotation source and distinct empirical comparator. No fit; a0 is used only for conventional empirical comparators.
with zipfile.ZipFile(U) as z:
 n=next(n for n in z.namelist() if n.endswith('GALACTIC_GEOMETRY_AND_ROTATION_CURVATURE.md'));s=z.read(n).decode();name=next(n for n in z.namelist() if n.endswith('Rotation_Curves_and_RAR_Framework.md'));source=z.read(name).decode();assert 'a_N/a_τ' in source
 data=[]
 for section in re.split(r'(?m)^## 2\.[1-5] ',s)[1:]:
  title=section.splitlines()[0]
  for line in section.split('## 2.6')[0].splitlines():
   m=re.match(r'^\|\s*(\d+)\s*(?:kpc)?\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|',line)
   if m:data.append((title,*map(float,m.groups())))
r,obs,bar=np.array([x[1:] for x in data]).T; rr=r*3.085677581491367e19;g=(bar*1e3)**2/rr;a0=1.2e-10
pred={'Newtonian':bar,'empirical_RAR':np.sqrt(g/(-np.expm1(-np.sqrt(g/a0)))*rr)/1e3,'MOND_simple':np.sqrt((g+np.sqrt(g*g+4*g*a0))/2*rr)/1e3,'MOND_standard':np.sqrt(np.sqrt((g*g+np.sqrt(g**4+4*g*g*a0*a0))/2)*rr)/1e3}
rot={k:stats(100*(v/obs-1)) for k,v in pred.items()}
with (O/'archival_rotation.csv').open('w') as f: w=csv.writer(f);w.writerow(['galaxy','r_kpc','observed_km_s','baryonic_km_s',*pred]);w.writerows(zip([x[0] for x in data],r,obs,bar,*pred.values()))
out=dict(raw_sha256=sha(p),source_sha256=sha(U),rows=len(a['source_id']),eligible=int(eligible.sum()),spectral_eligible=len(T),spectral_fraction_closure=float(closure),spectral_quadrature_refinement=float(refine),spectral_median_fractions=dict(zip(bands,np.median(f2,axis=0).tolist())),spectral_transfer_max_relative_drift=maxdrift,spectral_transfer_steps=32,spectral_transfer_channels_per_band=4,spectral_transfer_topology="prescribed four-owner ring; fresh population state weights; energy only",luminosity_catalogue_closure=stats(rel),tau=stats(tau),circulation=controls,rotation=dict(n=len(obs),conventional_comparator_a0_m_s2=a0,stats=rot,source_path=n,scope='archival values from UCC source, not independent SPARC; conventional comparison only; no UCC prediction assigned'),limitations=['Blackbody proxy, not actual measured spectra','Prescribed transfer coefficients, no independently inferred spectral feedback or UDS-to-gravity mapping','No independent galaxy, lensing, merger or expansion dataset in input'])
(O/'final_test.json').write_text(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False));print(json.dumps({k:v for k,v in out.items() if k!='circulation'},indent=2))

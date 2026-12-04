"""Manufactured-field controls for UCC integrity, not a calibrated physical solver."""
import json, hashlib, zipfile, pathlib, re, numpy as np
from fractions import Fraction as F
from scipy.integrate import quad
from scipy.integrate import solve_ivp
root=pathlib.Path(__file__).resolve().parent.parent
zpath=next((root/'source_alignment').glob('*ucc*.zip'))
sha=lambda b:hashlib.sha256(b).hexdigest()
keys=['integrity_curvature_definition_equation','integrity_curvature_stabilization_equation','integrity_curvature_threshold_equation','integrity_collapse-prevention_limit_equation','distorted_curvature_dissipation_equation','distorted_curvature_drift_equation','dark_delay_acceleration_equation','galactic_delay-flux_equation','dynamic_gravity_and_temporal_delay','cosmo_memory_and_delay_curvature_continuum','gravitational_lensing_from_tau','empirical_forecast_of_delay-curvature_dynamics']
with zipfile.ZipFile(zpath) as z:
 assert z.testzip() is None
 sources=[]
 for k in keys:
  paths=[p for p in z.namelist() if p.lower().endswith(k+'.md')];assert len(paths)==1,(k,paths)
  p=paths[0];b=z.read(p);s=b.decode();sources.append({'path':p,'sha256':sha(b),'internal_date':(re.search(r'(?im)^date(?:[ _]updated)?:\s*[\"\']?([0-9]{4}-[0-9]{2}-[0-9]{2})',s).group(1) if re.search(r'(?im)^date(?:[ _]updated)?:\s*[\"\']?([0-9]{4}-[0-9]{2}-[0-9]{2})',s) else None),'equations':re.findall(r'\$\$(.*?)\$\$',s.split('## References')[0],re.S)})
# Manufactured normalized radial profiles. Sigma, retention deviation, omega, tau are dimensionless.
def fields(x):
 S=.7+.2*np.exp(-x*x); dS=-.4*x*np.exp(-x*x)
 M=.1*np.exp(-x); dM=-M
 w=1+.3*x/(1+x); dw=.3/(1+x)**2
 t=1+.4/(1+x); dt=-.4/(1+x)**2
 return S,M,w,t,dS,dM,dw,dt
ref=[]
for n in (257,513,1025,2049):
 x=np.linspace(.1,4,n);S,M,w,t,dS,dM,dw,dt=fields(x)
 U=S-M+w*t; I=dS-dM+w*dt+t*dw
 fd=np.gradient(U,x,edge_order=2)
 ref.append({'n':n,'max_error_interior':float(max(abs(fd[1:-1]-I[1:-1]))),'max_error_omitting_omega_gradient':float(max(abs(t*dw)))})
# normalized scalar source threshold; no Selfhood term imported.
checks=[]
for I in (.4,.8,1.2):
 for D in (.4,.8,1.2):
  for w in (.25,1.,4.):
   Y=2.;t=3.;S=1.2;flow=.1;G=.2;dmu=.05
   B=D-I;A=B*w*t/Y;drift=w*G/Y;diss=I*flow/(Y*w)
   assert np.isclose(A,0) if I==D else np.sign(A)==np.sign(B)
   checks.append({'I':I,'D':D,'omega':w,'imbalance':B,'threshold':I-D,'A_DD':A,'flux':B*S*w+dmu,'drift':drift,'dissipation':diss,'drift_times_dissipation':drift*diss})
# Exact complement between the source stabilization and Dark Delay expressions under a common scalar normalization.
complement=[]
for I in map(F,['0.4','0.8','1.2']):
 for D in map(F,['0.4','0.8','1.2']):
  for w in map(F,['0.25','1','4']):
   for Y in map(F,['0.5','1','2','4']):
    for T in map(F,['0.1','1','10','100']):
     S=F('1.2');B=D-I;K=w*(S-B)/Y;A=B*w*T/Y
     assert K+A/T==w*S/Y
     complement.append({'I':str(I),'D':str(D),'omega':str(w),'Y':str(Y),'curved_delay_factor':str(T),'K':str(K),'A':str(A),'sum':str(K+A/T)})
# Threshold formula consistency: printed required I=D/Y-flow vs printed full criterion (I+flow)/Y >=D, with selfhood absent.
threshold=[]
for Y in (.5,1.,2.,4.):
 D=1.;flow=.1;Iprinted=D/Y-flow;Iderived=Y*D-flow
 threshold.append({'Y':Y,'printed_required_I':Iprinted,'derived_required_I':Iderived,'criterion_at_printed_I':(Iprinted+flow)/Y,'target_D':D,'agrees':bool(np.isclose(Iprinted,Iderived))})
# Conditional field bridge: normalized U chosen to equal a potential-like field. Not inferred from Gaia.
# two positive Plummer density components; common potential yields acceleration and projected mass.
r=np.geomspace(.1,32,513); model=[]
for lam in (0.,.5,1.,2.):
 masses=np.array([1.,lam]);b=np.array([1.,4.]);
 phi=lambda x: -sum(masses/np.sqrt(x*x+b*b))
 g=lambda x: sum(masses*x/(x*x+b*b)**1.5)
 rho=lambda x: sum(3*masses*b*b/(4*np.pi*(x*x+b*b)**2.5))
 projection=[]; mass_errors=[];acc_errors=[]
 for x in r[::32]:
  M=4*np.pi*quad(lambda y:rho(y)*y*y,0,x,epsabs=1e-12)[0]
  mass_errors.append(abs(M-x*x*g(x)))
  h=x*1e-5;acc_errors.append(abs((phi(x+h)-phi(x-h))/(2*h)-g(x)))
  Snum=2*quad(lambda zz:rho(np.hypot(x,zz)),0,np.inf,epsabs=1e-12)[0]
  San=sum(masses*b*b/(np.pi*(x*x+b*b)**2));projection.append(abs(Snum-San))
 model.append({'environment_weight':lam,'v_inner':float(np.sqrt(.25*g(.25))),'v_outer':float(np.sqrt(32*g(32))),'max_enclosed_mass_error':max(mass_errors),'max_acceleration_error':max(acc_errors),'max_surface_density_error':max(projection)})
# new conditional joint recovery/transport control. Damped oscillator and its dissipation feed halo and transit; receiver keeps separate ledger.
# dimensionless perturbation V, not rest energy or full UCC E*tau*mu law.
runs=[]
for zeta in (0.,.25,1.):
 for residence in (1.,10.,100.):
  for amplitude in (.1,1.2):
   def rhs(t,y):
    q,v,H,B,R=y;loss=2*zeta*v*v;out=H/residence;arrive=B/residence
    return [v,-2*zeta*v-q,loss-out,out-arrive,arrive]
   initial=[amplitude,0.,0.,0.,0.];t=np.linspace(0,100,4001)
   sol=solve_ivp(rhs,(0,100),initial,t_eval=t,rtol=2e-10,atol=1e-12,method='DOP853');assert sol.success
   q,v,H,B,R=sol.y;total=.5*(q*q+v*v)+H+B+R;V0=.5*amplitude**2
   runs.append({'zeta':zeta,'residence':residence,'amplitude':amplitude,'min_duration':float(min(1+q)),'min_compartment':float(np.min(sol.y[2:])),'max_relative_ledger_drift':float(max(abs(total-V0))/V0),'receiver_fraction':float(R[-1]/V0),'completed':bool(sol.t[-1]==100)})
result={'source_archive_sha256':sha(zpath.read_bytes()),'source_register':sources,'integrity_gradient_refinement':ref,'scalar_controls':checks,'exact_complement_controls':complement,'threshold_consistency':threshold,'conditional_gravity_projection':model,'coupled_recovery_transport':runs,'scope':'Manufactured normalized fields; no new observational fit. The extra potential weight is not fixed by integrity definition. Coupled control is a new implementation of quadratic perturbation-energy accounting, not the complete physical UCC solver.'}
print(json.dumps(result,indent=2,ensure_ascii=False,sort_keys=True,allow_nan=False))

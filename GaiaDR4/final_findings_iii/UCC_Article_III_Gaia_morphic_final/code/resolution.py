"""Formal controls of historical UCC equations; not calibrated stellar dynamics.
Run: python resolution_controls.py /mnt/data
Private UTL is not required or exported. Source identities are from recovered UCC archive.
"""
import sys,pathlib,zipfile,hashlib,json,re
import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm
root=pathlib.Path(sys.argv[1]); p=root/'source_alignment/∞_ucc(20261201-202621).zip'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())=='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
keys=['_Thermodynamic_Closure_and_Coherence_Entropy.md','_recursive_entropy-memory_equation.md','_curvature-entropy_stability_equation.md','_dark_delay_acceleration_equation.md','_galactic_delay-flux_equation.md','_ld3_to_ld4_planetary_metamorphics.md','_ld4_solar.md','_Phase_Transitions_and_Temporal_Recoherence.md','_UCC_Phase_Transitions_and_Frictional_Memory.md','_causal_field_stability.md','_integrity_recursion_loop_equation.md','_ld_dynamic_operator_closure.md','_Entropy_and_Memory_Exchange.md']
register=[]
with zipfile.ZipFile(p) as z:
 for n in z.namelist():
  if any(n.lower().endswith(k.lower()) for k in keys):
   b=z.read(n);s=b.decode(); date=re.search(r'(?m)^date(?: updated)?:\s*["\']?(\d{4}-\d{2}-\d{2})',s)
   register.append(dict(path=n,sha256=sha(b),date=date.group(1) if date else None))
# Standalone source damped oscillator x''+beta*x'+w^2*x=0; actual tau=tau_eq+x.
# Previous undamped fixture x(0)=1.2, x'(0)=0. Positive tau is required, not x>0.
osc=[]
for w in [1.,np.sqrt(.2*.7*9)]:
 for A in [.1,1.2]:
  for ratio in [-.25,0.,.25,.5,1.,2.]:
   beta=2*w*ratio; M=np.array([[0.,1.],[-w*w,-beta]])
   t=np.linspace(0,20*2*np.pi/w,4001)
   sol=solve_ivp(lambda q,y:M@y,(0,t[-1]),[A,0.],rtol=1e-10,atol=1e-12,dense_output=True,max_step=.1/w)
   x,v=sol.sol(t); H=.5*(v*v+w*w*x*x); exact=expm(M*t[-1])@np.array([A,0.])
   osc.append(dict(omega=w,A=A,damping_ratio=ratio,beta=beta,min_tau=float(1+x.min()),max_tau=float(1+x.max()),positive_sampled_tau=bool(np.min(1+x)>0),final_norm=float(np.hypot(x[-1],v[-1]/w)),max_quadratic_energy=float(H.max()),initial_quadratic_energy=float(H[0]),endpoint_error=float(np.max(abs(exact-[x[-1],v[-1]]))),completed=bool(sol.success)))
# Source thermal delay relaxation and diffusion on a positive field, reflecting finite-volume boundaries.
thermal=[]
for N in [32,64,128]:
 for alpha in [0.,.5]:
  D=.03; dx=1/N; r=(np.arange(N)+.5)*dx; initial=1.3+.8*np.cos(2*np.pi*r); eq=1.
  lap=np.diag(np.full(N,-2.))+np.diag(np.ones(N-1),1)+np.diag(np.ones(N-1),-1);lap[0,0]=lap[-1,-1]=-1;lap/=dx**2
  M=D*lap-alpha*np.eye(N); sol=solve_ivp(lambda t,y:M@(y-eq),(0,20),initial,method='BDF',jac=M,rtol=1e-10,atol=1e-12,dense_output=True)
  Y=sol.sol(np.linspace(0,20,401)); exact=eq+expm(M*20)@(initial-eq)
  thermal.append(dict(N=N,alpha=alpha,min_tau=float(Y.min()),max_tau=float(Y.max()),final_spatial_range=float(np.ptp(Y[:,-1])),final_mean=float(Y[:,-1].mean()),endpoint_error=float(np.max(abs(Y[:,-1]-exact))),completed=bool(sol.success)))
# Source entropy-memory law: a=1-kappa*beta; x=S_in-S; at critical product, memory grows if mismatch persists.
entropy=[]
for k in [.5,1.,1.5]:
 for S0 in [.8,1.]:
  Sin=1.; tau=1.; beta=1.; a=(1-k)/tau; T=20.; mu0=.3
  S=Sin+(S0-Sin)*np.exp(-a*T); mu=mu0+beta*(Sin-S0)*(T if a==0 else -np.expm1(-a*T)/a)/tau
  entropy.append(dict(product=k,S0=S0,Sin=Sin,t=T,S_final=float(S),mu_final=float(mu),finite_equilibrium_for_constant_input=bool(a>0 or S0==Sin)))
# Dark delay and structural entropy share imbalance. Signed curvature is not physical entropy.
# Use normalized scalar projections; all other structural/flow terms zero for sign control.
curv=[]
for I,Dc in [(0.7,0.3),(.5,.5),(.3,.7)]:
 for mu in [0.,1.,10.]:
  for omega in [.5,2.]:
   B=Dc-I; Y=2.; tau=3.; sigma=1.2; dmu_dtau=.1
   curv.append(dict(I=I,D=Dc,mu=mu,omega=omega,imbalance=B,S_tau_weighted=B/(1+mu),A_DD=B*omega*tau/Y,galactic_flux=B*sigma*omega+dmu_dtau,retention_derivative=dmu_dtau))
out=dict(scope='Formal normalized source controls; no astrophysical calibration or private UTL equations used.',archive=p.name,archive_sha256=sha(p.read_bytes()),sources=register,damped_oscillator=osc,thermal_relaxation=thermal,entropy_memory=entropy,curvature_balance=curv,limits=['Positive beta is damping, not necessarily overdamping; critical beta=2*omega0.','Oscillator quadratic energy derivative is -beta*v^2; dissipation requires a destination if coupled to a total energy ledger.','Source damping is a standalone candidate; it does not establish the physical mu evolution or combined invariant.','Structural recursion requires a qualified stage map; no numeric stellar threshold or reset derived here.','Dark Delay sign controls assume scalar, normalized positive substrate and constraint; no gravitational source calibration.'])
print(json.dumps(out,indent=2,allow_nan=False))

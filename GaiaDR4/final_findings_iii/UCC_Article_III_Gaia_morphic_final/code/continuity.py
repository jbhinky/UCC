"""Isolated source-equation controls and new synthetic compartment fixture; not an empirical UCC fit. Run with /mnt/data as argument."""
import pathlib,sys,hashlib,zipfile,json,csv
import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1]); sha=lambda b:hashlib.sha256(b).hexdigest()
reg=json.loads((root/'files/continuity_source_register.json').read_text()); verified=[]
for corpus,entries in reg['sources'].items():
 meta=reg['archives'][corpus]; path=root/'source_alignment'/meta['archive']; assert sha(path.read_bytes())==meta['sha256']
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None
  for x in entries:
   assert sha(z.read(x['path']))==x['sha256']; verified.append(x['id'])
cat=root/'results/catalogue/stellar_mapping.csv'; assert sha(cat.read_bytes())=='dfbcf7f55d2a71234a90193ac3fe3ad75c39bd878e5dd6264c3a287272e9ff39'
rows=[]
with cat.open() as f:
 for r in csv.DictReader(f):
  if r['tau_dyn_s'] and r['mass_solar'] and r['radius_solar']:
   a,b,c=map(float,[r['mass_solar'],r['radius_solar'],r['tau_dyn_s']]); assert min(a,b,c)>0 and np.isfinite([a,b,c]).all(); rows.append((int(r['source_id']),a,b,c))
rows.sort(key=lambda r:(r[3],r[0])); assert len(rows)==33748
T=np.array([r[3] for r in rows]); median=np.median(T); tau=T/median
# C01 constant-coefficient energy equilibrium, normalized synthetic energy and retention.
E0=.4; Eeq=1.; mu=.3; kappa=.2; Einf=Eeq+kappa*mu*tau; E10=Einf+(E0-Einf)*np.exp(-10.); boundary=Eeq/tau+kappa*mu
idx=np.unique(np.r_[0,np.round(np.linspace(.05,.95,8)*(len(rows)-1)).astype(int),len(rows)-1]); local=[]
for i in idx:
 t=float(tau[i]); s=solve_ivp(lambda q,y: -(y-Eeq)+t*kappa*mu,(0,10),[E0],rtol=1e-10,atol=1e-12,max_step=.1)
 local.append(dict(source_id=str(rows[i][0]),tau_s=float(T[i]),absolute_error=float(abs(s.y[0,-1]-E10[i])),completed=bool(s.success and s.t[-1]==10)))
# C05 fixed-E reciprocal branch, no simultaneous constraint on C01.
reciprocal=0
for r in rows:
 t=F(str(r[3])); m=F(3,7); e=F(4,5)
 for lam in [F(1,10),F(1,2),F(2),F(10),F(100)]:
  assert e*t*m==e*(t*lam)*(m/lam); reciprocal+=1
# C04 no-advection Fourier mode: neutral oscillator, not an attracting equilibrium.
fourier=[]
for amp in [.1,1.2]:
 for beta,gamma,k in [(1.,1.,1.),(.2,.7,3.)]:
  w=np.sqrt(beta*gamma*k*k); end=20*2*np.pi/w
  sol=solve_ivp(lambda t,y:[gamma*y[1],-beta*k*k*y[0]],(0,end),[amp,0.],rtol=1e-10,atol=1e-12,max_step=.1/w,dense_output=True)
  tt=np.linspace(0,end,2001); x,m=sol.sol(tt); norm=beta*k*k*x*x+gamma*m*m
  fourier.append(dict(amplitude=amp,beta=beta,gamma=gamma,k=k,completed=bool(sol.success),max_analytic_error=float(np.max(abs(x-amp*np.cos(w*tt)))),relative_quadratic_drift=float(np.max(abs(norm/norm[0]-1))),min_tau_about_unit_baseline=float(1+x.min()),min_mu_about_unit_baseline=float(1+m.min()),positive_domain=bool(np.min(1+x)>0 and np.min(1+m)>0)))
# C02 real radial envelope: reflecting boundaries, gain minus damping .7, bounded drive .12.
envelopes=[]
for N in [32,64]:
 for beta in [1.,0.]:
  a=.7; D=.03; force=.12; dx=1/N; r=(np.arange(N)+.5)*dx; initial=.3+.1*np.cos(2*np.pi*r)
  def rhs(t,y):
   pad=np.r_[y[0],y,y[-1]]; lap=(pad[2:]-2*y+pad[:-2])/dx**2
   return a*y-beta*y**3+D*lap+force*np.cos(t)
  sol=solve_ivp(rhs,(0,20),initial,method='BDF',rtol=1e-9,atol=1e-11,dense_output=True)
  Y=sol.sol(np.linspace(0,20,401)); maxa=float(np.max(abs(Y)))
  envelopes.append(dict(grid=N,beta=beta,completed=bool(sol.success and sol.t[-1]==20),max_abs_A=maxa,bound_pass=bool(maxa<=2) if beta else None,final_mean=float(Y[:,-1].mean())))
# C11 additive structural recursion under constant positive increment; counterexample to automatic boundedness.
structural=[dict(steps=n,Sigma=float(F(1)+n*F(1,10))) for n in [10,100,1000,10000]]
# New synthetic owner/halo/transit fixture: Eeq=f(E+H), kappa=0, fixed owner timescale.
# Separate exchangeable energy only; no rest mass transfer, no omega numerical complement, no physical tau_n or gravity.
selected=idx[1:-1]; assert len(selected)==8; network=[]
for parent in [2.4,10.,100.]:
 for strength in [.1,1.,10.]:
  for f in [.5,.9]:
   t=np.r_[tau[selected],parent]; n=len(t); edges=[(i,8) for i in range(8)]+[(8,i) for i in range(8)]; dim=2*n+len(edges); M=np.zeros((dim,dim))
   def transfer(i,j,k): M[i,i]-=k; M[j,i]+=k
   for i in range(n): transfer(i,n+i,(1-f)/t[i]); transfer(n+i,i,f/t[i])
   for k,(i,j) in enumerate(edges):
    transfer(n+i,2*n+k,strength/(8*t[i])); transfer(2*n+k,n+j,2/(t[i]+t[j]))
   initial=np.r_[np.full(n,.8),np.full(n,.2),np.zeros(len(edges))]; end=100.
   assert np.min(M-np.diag(np.diag(M)))>=0
   sol=solve_ivp(lambda q,y:M@y,(0,end),initial,method='BDF',rtol=1e-9,atol=1e-11,dense_output=True,jac=M)
   Y=sol.sol(np.linspace(0,end,501)); exact=expm(M*end)@initial
   network.append(dict(parent_ratio=parent,strength=strength,equilibrium_fraction=f,completed=bool(sol.success and sol.t[-1]==end),max_energy_relative_drift=float(np.max(abs(Y.sum(0)/initial.sum()-1))),min_held=float(Y[:n].min()),min_halo=float(Y[n:2*n].min()),min_transit=float(Y[2*n:].min()),max_column_sum=float(np.max(abs(M.sum(0)))),max_real_eigenvalue=float(np.max(np.linalg.eigvals(M).real)),max_endpoint_error=float(np.max(abs(exact-Y[:,-1]))),transit_fraction_final=float(Y[2*n:,-1].sum()/initial.sum())))
out=dict(scope='Isolated source controls and new synthetic nested compartment fixture, not empirical UCC fit.',source_hashes_verified=verified,source_count=len(verified),population=len(rows),C01=dict(analytical_positive_count=int(sum(E10>0)),positive_boundary_count=int(sum(boundary>0)),numerical_cases=local,warning='constant coefficients; nonzero kappa mu requires independently accounted energy source'),C05_exact_reciprocal_cases=reciprocal,C04_fourier=fourier,C02_envelope=envelopes,C11_structural_counterexample=structural,new_compartment_fixture=network,limitations=['No measured local halo, coupling, retention, parent time or additional gravitational source.','Compartment fixture uses new normalized linear rates, kappa=0, fixed local characteristic durations, no physical tau_n evolution or geometry, no Omega/omega scalar complement.','C04 and C11 originate in self/semantic geometry contexts; tested as formal controls, not direct astrophysical laws.','Independent observations and physical constitutive closure required for original forecasts.'])
print(json.dumps(out,indent=2,allow_nan=False))

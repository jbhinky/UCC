from pathlib import Path
import zipfile,hashlib,json,sys
import numpy as np
from scipy.linalg import expm
from scipy.integrate import solve_ivp
R=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data')
sha=lambda b:hashlib.sha256(b).hexdigest()
U=R/'source_alignment/∞_ucc(20261201-202621).zip'
assert sha(U.read_bytes())=='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
sources={}
with zipfile.ZipFile(U) as z:
 for k in ['Heliospheric_Continuity_and_Stellar_Field_Embedding.md','Spectral_Memory_and_Wavelength_Delay_Equations.md','UDS_Scaling_Field_Equation.md','Recursive_Energy_Transfer_in_Delay.md','Orbital_Motion_and_Curvature_Anchoring.md','solar_system_dynamics_ldsf.md','stellar_systems_ldsf.md']:
  n=[n for n in z.namelist() if n.endswith(k)];assert len(n)==1
  b=z.read(n[0]);sources[k]={'path':n[0],'sha256':sha(b),'bytes':len(b)}
# Four independent anchor-relative fields, dimensionless manufactured coordinates x=s/L_i.
# Positive concave tau: tau=t0+a*x-b*x^2/2. UDS rho is prescribed via exact constant Laplacian.
# lambda_phys/ref ratio and per-owner bounds are prescribed, not measured.
fields=[]
for name,L,t0,a,b,ratio,limit in [('Galactic',8.,4.,.9,.2,4.,.09),('Solar',4.,3.,.8,.25,2.,.13),('Planetary',2.,2.,.6,.2,1.,.14),('Lunar',1.,1.,.4,.15,.5,.13)]:
 kappa=.7;rho=b*ratio**2/(kappa*L**2)
 bound=(a*a-a*b+b*b/3)/L # integral over physical 1D distance s, per unit cross section
 gamma=.25; # F(s) prescribed to satisfy stationary H=gamma*g^2; F0>0
 exact_flux=lambda x: .2+gamma/L*(a*a*x-a*b*x*x+b*b*x**3/3)
 levels=[]
 for N in [32,64,128,256,512]:
  x=np.linspace(0,1,N+1);h=L/N; tau=t0+a*x-b*x*x/2; g=(a-b*x)/L
  # physical s derivative; exact UDS source and independent second differences
  lap=(tau[2:]-2*tau[1:-1]+tau[:-2])/h**2
  # positive Lstar=F/g, raw= Lstar/(tau*mu_star), mu_star=1; not a measured radiance
  F=exact_flux(x); remembered=F/g; raw=remembered/tau
  H=np.diff(F)/h; mid=(x[1:]+x[:-1])/2; gmid=(a-b*mid)/L
  mu=1.2/tau # tau*mu constant, stationary retained product
  numerical_bound=np.sum(gmid**2)*h
  # same boundary is carried in an inertial coordinate X=anchor+s; transport w.r.t. moving faces
  # constant-speed Reynolds control: lab flux = anchor speed*q + relative flux.
  v=.37; q=1.2; labF=F+v*q; relF=labF-v*q
  levels.append(dict(N=N,uds_laplace_max_error=float(max(abs(lap+kappa*rho/ratio**2))),resonance_midpoint_max_error=float(max(abs(H-gamma*gmid**2))),integrated_balance_error=float(abs(F[-1]-F[0]-gamma*bound)),bound_quadrature_error=float(abs(numerical_bound-bound)),moving_flux_max_error=float(max(abs(relF-F))),min_tau=float(min(tau)),min_mu=float(min(mu)),min_raw=float(min(raw))))
 assert bound<=limit and all(z['min_tau']>0 and z['min_mu']>0 for z in levels)
 assert max(z['integrated_balance_error'] for z in levels)<1e-14
 assert all(x['resonance_midpoint_max_error']/y['resonance_midpoint_max_error']>3.9 for x,y in zip(levels,levels[1:]))
 fields.append(dict(owner=name,L=L,ratio=ratio,rho_delay=rho,curvature_bound=bound,declared_limit=limit,bound_utilization=bound/limit,levels=levels))
# Spectral equations: h/E=lambda/c exactly within rounding. Thermal hc/(lambda*kT) is dimensionless.
h=6.62607015e-34;c=299792458.;kb=1.380649e-23;ev=1.602176634e-19
spectra=[]
for label,nm in [('gamma',.001),('X-ray',.4197094412),('UV',200.),('visible',550.),('IR',10000.),('microwave',1e7),('radio',1e9)]:
 lam=nm*1e-9;E=h*c/lam;period=h/E
 # exact normalized convolution for constant intensity I=1 for 3 periods; independent quadrature
 from scipy.integrate import quad
 numerical=quad(lambda u:np.exp(-(3-u)),0,3,epsabs=1e-13)[0]
 spectra.append(dict(band=label,wavelength_nm=nm,photon_energy_eV=E/ev,period_s=period,period_relative_error=abs(period-lam/c)/(lam/c),thermal_ratio_at_5772K=E/(kb*5772),kernel_normalized_error=abs(numerical-(-np.expm1(-3)))))
# Explicit conservative multiband coupled graph: 4 owner reservoirs, 6 directed transit channels,
# two-way neighbor exchange; each band gets own *assumed material* rate, not photon period.
# Physical energy ledger E and UCC product ledger I are separately transported;
# receiver mu=I/(E*tau_owner) with positive owner tau, when E>0. This is a constructed closure.
# Finite-residence coupling model; normalized quantities, no measured field identification.
edges=[(0,1),(1,0),(1,2),(2,1),(2,3),(3,2)];N=4+len(edges);tau=np.array([8.,4.,2.,1.]);
net=[]; total_owner_E=np.zeros((4,201)); total_in=np.zeros((4,201)); total_out=np.zeros((4,201))
for band,scale in zip(spectra,[2.,1.6,1.2,1.,.8,.5,.25]):
 M=np.zeros((N,N))
 for j,(p,r) in enumerate(edges):
  k=scale*(.22 if p<r else .08);l=scale*(.7+.1*j)
  M[p,p]-=k;M[4+j,p]+=k;M[4+j,4+j]-=l;M[r,4+j]+=l
 assert np.max(abs(M.sum(axis=0)))<1e-15
 E0=np.r_[[10.,4.,2.,1.],np.zeros(6)];I0=np.r_[E0[:4]*tau*np.array([.7,.8,.9,1.]),np.zeros(6)]
 init=np.r_[E0,I0]
 def rhs(t,y):return np.r_[M@y[:N],M@y[N:]]
 times=np.linspace(0,20,201);exact=np.array([np.r_[expm(M*t)@E0,expm(M*t)@I0] for t in times]).T
 sol=solve_ivp(rhs,[0,20],init,t_eval=times,method='DOP853',rtol=1e-11,atol=1e-13)
 assert sol.success
 E=sol.y[:N];I=sol.y[N:];mu=I[:4]/(E[:4]*tau[:,None]);
 out=dict(band=band['band'],max_relative_E_ledger_error=float(max(abs(E.sum(axis=0)-E0.sum()))/E0.sum()),max_relative_I_ledger_error=float(max(abs(I.sum(axis=0)-I0.sum()))/I0.sum()),max_relative_state_error=float(np.max(abs(sol.y-exact))/np.max(abs(exact))),minimum_quantity=float(min(E.min(),I.min())),minimum_owner_mu=float(mu.min()),final_E_by_owner=E[:4,-1].tolist(),final_E_in_transit=float(E[4:,-1].sum()))
 assert out['minimum_quantity']>=-1e-12 and out['minimum_owner_mu']>0 and out['max_relative_E_ledger_error']<1e-12 and out['max_relative_I_ledger_error']<1e-12 and out['max_relative_state_error']<1e-9
 net.append(out)
 total_owner_E+=E[:4]
 for j,(p,r) in enumerate(edges):
  total_out[p]+=M[4+j,p]*E[p]
  total_in[r]+=M[r,4+j]*E[4+j]
# Coupled boundary test: spectral graph drives anchor-local resonance balance via a declared
# normalized conversion eta; no claim this conversion is an astronomical constitutive law.
# F_right-F_left=eta*(in-out). For a linear flux interpolation, div F is uniform.
# q=tau*mu evolves by the historical resonance equation, not by assigning photon period to matter.
linked=[];eta=.01;gamma=.25
for i,(f,(a,b)) in enumerate(zip(fields,[(.9,.2),(.8,.25),(.6,.2),(.4,.15)])):
 L=f['L'];levels=[]
 for N in [32,64,128,256,512]:
  x=(np.arange(N)+.5)/N;g=(a-b*x)/L;ds=L/N
  q=2.+eta*(total_owner_E[i]-total_owner_E[i,0])[None,:]/L-gamma*g[:,None]**2*times[None,:]
  # Independent boundary-rate integration (trapezoid), compare against state change.
  from scipy.integrate import cumulative_trapezoid
  transfer=eta*cumulative_trapezoid(total_in[i]-total_out[i],times,initial=0.)
  qint=q.sum(axis=0)*ds
  sink=gamma*sum(g*g)*ds*times
  err=max(abs(qint-qint[0]+sink-transfer))
  # analytic graph state difference is a separate exact boundary accounting reference.
  exacterr=max(abs(qint-qint[0]+sink-eta*(total_owner_E[i]-total_owner_E[i,0])))
  # positive F in declared manufactured field (offset arbitrary; only divergence enters).
  left=.2-eta*total_in[i];right=.2-eta*total_out[i]
  assert min(left.min(),right.min())>0 and q.min()>0 and exacterr<1e-12
  levels.append(dict(N=N,min_q=float(q.min()),boundary_integral_error=float(err),exact_graph_balance_error=float(exacterr)))
 refinement=[]
 for stride in [8,4,2,1]:
  tt=times[::stride];netflux=eta*(total_in[i]-total_out[i])[::stride]
  integ=cumulative_trapezoid(netflux,tt,initial=0.)
  err=float(max(abs(integ-eta*(total_owner_E[i,::stride]-total_owner_E[i,0]))))
  refinement.append(dict(dt=float(tt[1]-tt[0]),max_error=err))
 assert all(a['max_error']/b['max_error']>3.6 for a,b in zip(refinement,refinement[1:]))
 linked.append(dict(owner=f['owner'],levels=levels,temporal_refinement=refinement))
# Historical orbital anchoring caveat: a static scalar gradient around a closed orbit integrates to zero.
# No fitted orbital roots: requires physical coupled field and independently specified eigenvalues.
# Manufactured node location computed for each owner for independently prescribed positive eigenvalue.
# gradient is decreasing with x; choose mode 1, lambda=(a-.4*b)/L, expected x=.4.
for f,(a,b) in zip(fields,[(.9,.2),(.8,.25),(.6,.2),(.4,.15)]):
 lam=(a-.4*b)/f['L'];x=(a-lam*f['L'])/b;f['manufactured_node_x']=x;f['manufactured_node_abs_error']=abs(x-.4)
# preserve old artifact as internal provenance; its proxy is outside the revised model scope.
out={'status':'conditional source-aligned controls; physical heliosphere and orbital prediction unqualified','archive_sha256':sha(U.read_bytes()),'public_UCC_sources':sources,'fields':fields,'spectra':spectra,'spectral_exchange':net,'linked_resonance_boundary':linked,'scope':'anchor-relative 1D manufactured UDS/resonance fields and finite-residence spectral graph with declared normalized boundary coupling; not a self-consistent fitted astrophysical model'}
print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))

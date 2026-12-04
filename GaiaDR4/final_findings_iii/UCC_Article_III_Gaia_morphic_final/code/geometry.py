import numpy as np, json, hashlib, zipfile, sys
from pathlib import Path
from scipy.integrate import solve_ivp
from numpy.polynomial.legendre import leggauss
from scipy.linalg import expm
root=Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data')
def sha(b): return hashlib.sha256(b).hexdigest()
def fsha(p): return sha(p.read_bytes())
ucc= root/'source_alignment/∞_ucc(20261201-202621).zip'
assert fsha(ucc)=='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
with zipfile.ZipFile(ucc) as z:
 names=[n for n in z.namelist() if n.endswith('.md') and any(s in n for s in ['Toroidal_Halo_Foundations.md','Toroidal_Collapse_and_Hypersphere_Subnested.md','Heliospheric_Continuity_and_Stellar_Field_Embedding.md','Causal_Field_Stability.md'])]
 sources=[dict(path=n,sha256=sha(z.read(n))) for n in names]
 assert len(sources)>=4
out={'source_archive_sha256':fsha(ucc),'sources':sources}
# Torus quadrature and surface divergence. R=1/grad tau and a=sqrt(mu/Sigma), normalized inputs.
geometry=[]; circulation=[]
for R,a in [(2.,.5),(3.,1.),(1.1,1.)]:
 for N in [32,64,128,256]:
  th=2*np.pi*np.arange(N)/N; h=2*np.pi/N; H=R+a*np.cos(th)
  area=2*np.pi*h*np.sum(a*H)
  # volume integral over cross section with Gauss radial quadrature
  g,w=leggauss(12); rr=(g+1)*a/2; ww=w*a/2
  vol=2*np.pi*h*np.sum(ww[:,None]*rr[:,None]*(R+rr[:,None]*np.cos(th)))
  deriv=lambda v:(np.roll(v,-1)-np.roll(v,1))/(2*h)
  # local synchronized constant velocity v_phi=R*w0, v_theta=a*w0; constant mu=1
  w0=.7; jtheta=a*w0*np.ones(N); bad=deriv(H*jtheta)/(a*H)
  exact=-w0*a*np.sin(th)/H
  # conservative surface current jtheta=K/H (prescribed), independent toroidal flux
  good=deriv(H*(R*a*w0/H))/(a*H)
  # alternative constant synchronized velocities with density mu=R/H
  dens=R/H; synced=deriv(H*dens*a*w0)/(a*H)
  geometry.append(dict(R=R,a=a,N=N,area_rel=abs(area/(4*np.pi**2*R*a)-1),volume_rel=abs(vol/(2*np.pi**2*R*a*a)-1)))
  circulation.append(dict(R=R,a=a,N=N,constant_density_div_max=float(np.max(abs(bad))),analytic_div_error=float(np.max(abs(bad-exact))),flux_balanced_div_max=float(np.max(abs(good))),density_balanced_div_max=float(np.max(abs(synced))),density_min=float(dens.min()),density_max=float(dens.max())))
assert max(max(x['area_rel'],x['volume_rel']) for x in geometry)<1e-12
assert max(x['flux_balanced_div_max'] for x in circulation)<1e-12
assert max(x['density_balanced_div_max'] for x in circulation)<1e-12
out['geometry']=geometry;out['circulation']=circulation
# Moving anchor: common frame circular/elliptical and inclined local prescribed trajectories.
# Parent circular orbit radius 20, rate .12; child eccentric Kepler trajectory a=2 and rate 1.
# Rotate local orbital plane by angle inc, optionally parent axes rotate with .12 rad/unit.
def rot(t):
 c,s=np.cos(t),np.sin(t);return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
J=np.array([[0.,-1,0],[1,0,0],[0,0,0]])
def states(t,e,inc,rotating):
 w=.12; P=20*np.array([np.cos(w*t),np.sin(w*t),0]); V=w*J@P; acc=w*w*J@J@P
 E=t
 for _ in range(12): E-=(E-e*np.sin(E)-t)/(1-e*np.cos(E))
 r=2*np.array([np.cos(E)-e,np.sqrt(1-e*e)*np.sin(E),0]); dE=1/(1-e*np.cos(E)); v=2*dE*np.array([-np.sin(E),np.sqrt(1-e*e)*np.cos(E),0]); a=-8*r/np.linalg.norm(r)**3
 Qx=np.array([[1.,0,0],[0,np.cos(inc),-np.sin(inc)],[0,np.sin(inc),np.cos(inc)]])
 r,v,a=Qx@r,Qx@v,Qx@a
 Q=rot(w*t) if rotating else np.eye(3); k=w if rotating else 0.
 x=P+Q@r; vel=V+Q@v+k*J@Q@r; accel=acc+Q@a+2*k*J@Q@v+k*k*J@J@Q@r
 return x,vel,accel,P,V,r
motion=[]
for e in [0.,.35]:
 for inc in [0.,.5,1.1]:
  for rotating in [False,True]:
   ts=np.linspace(0,20*np.pi,1001); records=[states(t,e,inc,rotating) for t in ts]; s=np.array([np.dot(x-p,vp/np.linalg.norm(vp)) for x,v,a,p,vp,r in records]); h=1e-4
   ev=[];ea=[]
   for t in ts[::20]:
    x,v,a,*_=states(t,e,inc,rotating); xp,vp,*_=states(t+h,e,inc,rotating); xm,vm,*_=states(t-h,e,inc,rotating)
    ev.append(np.linalg.norm((xp-xm)/(2*h)-v));ea.append(np.linalg.norm((vp-vm)/(2*h)-a))
   motion.append(dict(e=e,inclination_rad=inc,rotating=rotating,max_velocity_fd_error=max(ev),max_acceleration_fd_error=max(ea),leading_fraction=float(np.mean(s>1e-10)),trailing_fraction=float(np.mean(s< -1e-10)),s_min=float(s.min()),s_max=float(s.max())))
assert max(x['max_acceleration_fd_error'] for x in motion)<1e-6
assert all(x['s_min']<0<x['s_max'] for x in motion)
out['motion']=motion
# Offset ring torus: evaluate uniform volume centroid and fraction of volume behind tangent at t=0.
# Parent at (20,0,0), tangent +y; local torus z-axis, shift along -y. No dynamics inferred.
R=2.;a=.5; N=256; th=2*np.pi*np.arange(N)/N; ph=th.copy(); g,w=leggauss(32); rr=(g+1)*a/2; ww=w*a/2
H=R+rr[:,None,None]*np.cos(th)[None,:,None]; y=H*np.sin(ph)[None,None,:]; W=ww[:,None,None]*rr[:,None,None]*H*np.ones((1,1,N)); total=W.sum()
offset=[]
for d in [0.,.5,1.,2.,2.5]:
 yy=y-d; frac=.5+np.arcsin(np.minimum(d/H,1))/np.pi; trailing=float(np.sum(W*frac)/total); offset.append(dict(offset=d,centroid_y=float(np.sum(W*yy)/total),trailing_volume_fraction=trailing,leading_volume_fraction=1-trailing,max_y_exact=R+a-d))
assert max(abs(x['centroid_y']+x['offset']) for x in offset)<1e-12
out['offset']=offset
# Source scalar saturation (closed form), negative control, causal recovery and source resonance.
b=.8; beta=1.; A0=.1; t=20.; exact=lambda t:np.sqrt(b/beta/(1+(b/(beta*A0**2)-1)*np.exp(-2*b*t)))
sol=solve_ivp(lambda t,y:b*y-beta*y**3,[0,t],[A0],rtol=1e-11,atol=1e-13,dense_output=True);tt=np.linspace(0,t,501)
unsat=solve_ivp(lambda t,y:b*y,[0,t],[A0],rtol=1e-11,atol=1e-13)
out['saturation']={'b':b,'beta':beta,'A0':A0,'t_end':t,'equilibrium':np.sqrt(b/beta),'saturated_final':float(sol.y[0,-1]),'unsaturated_final':float(unsat.y[0,-1]),'max_analytic_error':float(np.max(abs(sol.sol(tt)[0]-exact(tt))))}
assert out['saturation']['max_analytic_error']<1e-8
# Proposed directional advection extension on periodic 1D normalized domain, exact manufactured solution.
adv=[]; u=.7; D=.1; T=2.; b=.8; beta=1.
for N in [32,64,128,256]:
 x=np.arange(N)*2*np.pi/N; dx=2*np.pi/N
 target=lambda t:.7+.15*np.exp(-.2*t)*np.sin(x-u*t)
 def rhs(t,A):
  f=target(t); w=x-u*t; amp=.15*np.exp(-.2*t); ft=amp*(-.2*np.sin(w)-u*np.cos(w)); fx=amp*np.cos(w); fxx=-amp*np.sin(w)
  F=ft+u*fx-b*f+beta*f**3-D*fxx
  return -u*(np.roll(A,-1)-np.roll(A,1))/(2*dx)+D*(np.roll(A,-1)-2*A+np.roll(A,1))/dx**2+b*A-beta*A**3+F
 s=solve_ivp(rhs,[0,T],target(0),rtol=1e-10,atol=1e-12)
 assert s.success
 adv.append(dict(N=N,max_error=float(np.max(abs(s.y[:,-1]-target(T)))),minimum=float(s.y.min()),maximum=float(s.y.max())))
assert all(adv[i]['max_error']/adv[i+1]['max_error']>3.8 for i in range(3))
out['advection']=adv
recovery=[]
for beta in [-.4,0.,.4,2.,4.]:
 s=solve_ivp(lambda t,y:[y[1],-beta*y[1]-y[0]],[0,20],[.15,0],rtol=1e-11,atol=1e-13,t_eval=np.linspace(0,20,1001)); V=.5*np.sum(s.y**2,axis=0)
 recovery.append(dict(beta=beta,regime=('negative' if beta<0 else 'undamped' if beta==0 else 'under' if beta<2 else 'critical' if beta==2 else 'over'),energy_final_ratio=float(V[-1]/V[0]),min_duration=float(np.min(1+s.y[0])),max_energy_increase_per_sample=float(np.max(np.diff(V)))))
assert all(x['energy_final_ratio']<1 for x in recovery if x['beta']>0)
out['recovery']=recovery
# Equal mass geometry (G=M=1), conventional Newtonian field. Sphere radius=2.5, uniform thin disk same outer radius, torus R=2,a=.5.
def massnodes(N,kind):
 g,w=leggauss(N); ph=np.arange(2*N)*2*np.pi/(2*N); cp=np.cos(ph);sp=np.sin(ph)
 if kind=='disk':
  r=(g+1)*1.25; wr=w*1.25; X=r[:,None]*cp;Y=r[:,None]*sp;Z=np.zeros_like(X);W=wr[:,None]*r[:,None]*np.ones((1,2*N))
 else:
  rr=(g+1)*.25;wr=w*.25; th=ph; H=2+rr[:,None,None]*np.cos(th)[None,:,None];X=H*cp[None,None,:];Y=H*sp[None,None,:];Z=np.broadcast_to(rr[:,None,None]*np.sin(th)[None,:,None],X.shape);W=wr[:,None,None]*rr[:,None,None]*H*np.ones((1,1,2*N))
 return np.stack([X.ravel(),Y.ravel(),Z.ravel()],axis=1),W.ravel()/W.sum()
grav=[]
for N in [16,32,64]:
 for k in ['disk','torus']:
  X,W=massnodes(N,k)
  for r in [3.,5.,10.,20.]:
   for axis in [0,2]:
    p=np.zeros(3);p[axis]=r; d=p-X; a=np.sum(W[:,None]*d/np.linalg.norm(d,axis=1)[:,None]**3,axis=0)
    grav.append(dict(N=N,geometry=k,r=r,axis='equatorial' if axis==0 else 'polar',inward=float(a[axis]),ratio_to_sphere=float(a[axis]*r*r),transverse=float(np.linalg.norm(np.delete(a,axis)))))
ref={(x['geometry'],x['r'],x['axis']):x['inward'] for x in grav if x['N']==64}; out['gravity_geometry']=grav;out['gravity_max_rel_32_64']=max(abs(x['inward']/ref[(x['geometry'],x['r'],x['axis'])]-1) for x in grav if x['N']==32)
# Source nested mode dynamics: symmetric nearest-neighbour dissipative coupling, independent analytical matrix exponential.
modes=[]
for n in [2,4,8,16,32,64]:
 L=np.diag(np.r_[1,np.full(n-2,2),1])-np.diag(np.ones(n-1),1)-np.diag(np.ones(n-1),-1); gam=np.geomspace(.05,1,n); K=-np.diag(gam)-.2*L; init=np.linspace(.2,1,n); s=solve_ivp(lambda t,y:K@y,[0,10],init,rtol=1e-10,atol=1e-12); actual=s.y[:,-1]; exact=expm(10*K)@init
 modes.append(dict(n=n,max_error=float(np.max(abs(actual-exact))),max_eigenvalue=float(np.linalg.eigvalsh(K)[-1]),min_amplitude=float(s.y.min()),norm_final_ratio=float(np.linalg.norm(actual)/np.linalg.norm(init))))
assert max(x['max_error'] for x in modes)<1e-8
out['nested_modes']=modes
# Fresh envelope controls.
reg=[]
for N in [32,64]:
 for beta in [1.,0.]:
  dx=1/N;r=(np.arange(N)+.5)*dx;initial=.3+.1*np.cos(2*np.pi*r)
  def rhs(t,y):
   pad=np.r_[y[0],y,y[-1]];return .7*y-beta*y**3+.03*(pad[2:]-2*y+pad[:-2])/dx**2+.12*np.cos(t)
  sol=solve_ivp(rhs,(0,20),initial,method='BDF',rtol=1e-9,atol=1e-11,dense_output=True);assert sol.success
  reg.append(dict(N=N,beta=beta,max_amplitude=float(np.max(abs(sol.sol(np.linspace(0,20,401)))))))
assert all(x['max_amplitude']<2 for x in reg if x['beta']==1) and all(x['max_amplitude']>100 for x in reg if x['beta']==0)
out['radial_envelope']=reg
# Conventional isolated three-body dynamics with illustrative Solar/Earth/Moon mass ratios.
# Initial circular osculating relative velocities, barycentric correction, not ephemerides.
m=np.array([1.,3.003e-6,3.694e-8]); x=np.array([[0.,0.,0.],[1.,0.,0.],[1.00257,0.,0.]])
v=np.array([[0.,0.,0.],[0.,np.sqrt(1+m[1]),0.],[0.,np.sqrt(1+m[1])+np.sqrt((m[1]+m[2])/.00257),0.]])
x-=np.sum(m[:,None]*x,axis=0)/m.sum();v-=np.sum(m[:,None]*v,axis=0)/m.sum(); y0=np.r_[x.ravel(),v.ravel()]
def rhs3(t,y):
 x=y[:9].reshape(3,3);v=y[9:].reshape(3,3);a=np.zeros((3,3))
 for i in range(3):
  for j in range(3):
   if i!=j:
    d=x[j]-x[i];a[i]+=m[j]*d/np.linalg.norm(d)**3
 return np.r_[v.ravel(),a.ravel()]
def ledger(y):
 x=y[:9].reshape(3,3);v=y[9:].reshape(3,3);en=.5*np.sum(m[:,None]*v*v)-sum(m[i]*m[j]/np.linalg.norm(x[i]-x[j]) for i in range(3) for j in range(i+1,3));L=np.sum(m[:,None]*np.cross(x,v),axis=0);return en,L
E0,L0=ledger(y0); ts=np.linspace(0,20*np.pi,2001); three=[]; ys=[]
for tol in [1e-9,1e-11,1e-13]:
 sol=solve_ivp(rhs3,[0,ts[-1]],y0,t_eval=ts,method='DOP853',rtol=tol,atol=tol*.01); assert sol.success
 yy=sol.y.T; ys.append(yy); lv=[ledger(y) for y in yy]; ee=np.array([a for a,b in lv]); LL=np.array([b for a,b in lv]);xx=yy[:,:9].reshape(-1,3,3); vv=yy[:,9:].reshape(-1,3,3); rel=xx[:,2]-xx[:,1]; rad=np.linalg.norm(rel,axis=1); er=np.linalg.norm(xx[:,1]-xx[:,0],axis=1); ss=np.sum(rel*(vv[:,1]-vv[:,0]),axis=1)
 three.append(dict(rtol=tol,years=10,energy_rel_max=float(np.max(abs(ee/E0-1))),angular_momentum_rel_max=float(np.max(np.linalg.norm(LL-L0,axis=1))/np.linalg.norm(L0)),moon_radius_min=float(rad.min()),moon_radius_max=float(rad.max()),earth_radius_min=float(er.min()),earth_radius_max=float(er.max()),leading_samples=int(np.sum(ss>0)),trailing_samples=int(np.sum(ss<0))))
assert three[-1]['energy_rel_max']<1e-8 and three[-1]['moon_radius_max']<.01
out['three_body']=three;out['three_body_refinement_differences']=[float(np.max(np.linalg.norm((ys[i][:,6:9]-ys[i][:,3:6])-(ys[i+1][:,6:9]-ys[i+1][:,3:6]),axis=1))) for i in range(2)]
print(json.dumps(out,indent=2,ensure_ascii=False,sort_keys=True))

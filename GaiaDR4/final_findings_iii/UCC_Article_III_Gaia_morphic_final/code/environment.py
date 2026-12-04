#!/usr/bin/env python3
"""UCC Article III Stage 04. Normalized source-derived controls, not physical calibration."""
import hashlib, json, sys, zipfile, math
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data')
sha=lambda b:hashlib.sha256(b).hexdigest()
archive=ROOT/'source_alignment'/'∞_ucc(20261201-202621).zip'
expected='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
assert sha(archive.read_bytes())==expected
names=['Heliospheric_Continuity_and_Stellar_Field_Embedding.md','integrity_curvature_definition_equation.md','dark_delay_acceleration_equation.md','integrity_curvature_stabilization_equation.md']
sources={}
with zipfile.ZipFile(archive) as z:
    for suffix in names:
        hits=[n for n in z.namelist() if n.endswith(suffix)]
        assert len(hits)==1,(suffix,hits)
        n=hits[0]; b=z.read(n); s=b.decode('utf-8'); sources[suffix]={'path':n,'sha256':sha(b),'bytes':len(b)}
        if suffix==names[0]:
            for token in [r'\tau_{\text{helio}}(r)',r'\mathcal{H}(r)',r'\partial_t(\tau μ)',r'γ |\nabla \tau_\star|^2',r'⇴ = ∇(τ μ) - ✧ (∇τ)',r'\nabla \tau(r_n) = n λ_\star']:
                assert token in s,token
# Historical §2–3: L=X*tau_star*mu_star, F=L*grad tau_star,
# H=div(L grad tau)-d_t(tau mu)=gamma|grad tau_star|^2.
# Construct normalized periodic control: tau_helio=tau_star+constant,
# so gradients agree. q=tau*mu evolves as forced balance. No physical mapping.
X,ms,gamma,ampl,base,tmax=1.2,.8,.25,.3,1.7,.5
res=[]
for N in [32,64,128,256,512]:
    h=2*np.pi/N; x=np.arange(N)*h
    ts=base+ampl*np.cos(x); tau=ts+.3
    gp=-ampl*np.sin(x); gpp=-ampl*np.cos(x); L=X*ms*ts
    flux=L*gp
    exact_div=X*ms*(gp**2+ts*gpp)
    exact_rhs=exact_div-gamma*gp**2
    D=lambda y:(np.roll(y,-1)-np.roll(y,1))/(2*h)
    gp_num=D(ts); flux_num=L*gp_num
    rhs=D(flux_num)-gamma*gp_num**2
    q0=2+0.1*np.sin(x); q_exact=q0+tmax*exact_rhs
    # RK integration of a prescribed stationary right-hand side; no fitted coefficients.
    sol=solve_ivp(lambda t,q:rhs,[0,tmax],q0,rtol=1e-11,atol=1e-13)
    q=sol.y[:,-1]; mu=q/tau
    H=D(flux_num)-(q-q0)/tmax
    ledger=float(abs(np.mean(q-q0)+tmax*gamma*np.mean(gp_num**2)))
    res.append(dict(N=N,q_max_error=float(np.max(abs(q-q_exact))),H_residual=float(np.max(abs(H-gamma*gp_num**2))),minimum_mu=float(np.min(mu)),mean_balance_residual=ledger))
assert all(v['minimum_mu']>0 and v['mean_balance_residual']<1e-12 for v in res)
assert all(a['q_max_error']/b['q_max_error']>3.9 for a,b in zip(res,res[1:]))
# Periodic stationary no-boundary-flux negative control: volume mean of divergence is zero.
# Thus mean H_target positive forbids stationary q. Open boundary can balance it.
closed_mean=gamma*ampl**2/2
# open 1D manufactured control with tau_star=tau=1+x, L=gamma*x+1,
# X chosen by source L=X*tau_star*mu_star, mu_star=1. q constant, H=d_x L=gamma.
x=np.linspace(0,1,257); ts=1+x; L=1+gamma*x; X_open=L/ts
F=X_open*ts
open_res=float(np.max(abs(np.gradient(F,x,edge_order=2)-gamma)))
assert open_res<1e-11

# Historical wake §5: W=grad(tau mu)-X grad(tau). This is a normalized vector diagnostic.
# Differentiation identity W=(mu-X)grad tau+tau grad mu. Not an energy flux by identity.
wake=[]
for N in [32,64,128,256,512]:
    h=2*np.pi/N; x=np.arange(N)*h
    tau=2+.3*np.cos(x); mu=1+.2*np.sin(x); raw=.8+.1*np.cos(2*x)
    D=lambda y:(np.roll(y,-1)-np.roll(y,1))/(2*h)
    dt=-.3*np.sin(x); dm=.2*np.cos(x)
    ex=(mu-raw)*dt+tau*dm
    W=D(tau*mu)-raw*D(tau)
    drop=(mu-raw)*dt
    wake.append(dict(N=N,max_error=float(max(abs(W-ex))),max_omitted_gradient_error=float(max(abs(drop-ex)))))
assert all(a['max_error']/b['max_error']>3.8 for a,b in zip(wake,wake[1:]))
# Reversal control with field reflection on periodic lattice (vector should flip).
idx=(-np.arange(N))%N; reflected=D((tau*mu)[idx])-raw[idx]*D(tau[idx]); reverse=float(np.max(abs(reflected+W[idx])))
assert reverse<1e-12

# Historical magnetic relation B=Sigma grad tau. For scalar Sigma constant, div B=Sigma laplacian tau.
# Not generally admissible as physical B, Maxwell requires div B=0.
# Example constant gradient is solenoidal, periodic nonharmonic field isn't.
mag={'constant_gradient_divergence':0.,'periodic_tau_max_divergence':ampl,'periodic_tau_rms_divergence':ampl/np.sqrt(2)}

# Proposed normalized redistribution in anchor comoving coordinate s (positive leading).
# Finite-volume flux J = u q - D grad q, no boundary flux. Input and release explicitly accounted.
# Not equating W to J; u/D/release imposed; source-funded external reservoir.
redis=[]
for u in [-.8,0.,.8]:
    for N in [120,240,480]:
        h=12/N; x=-6+(np.arange(N)+.5)*h; Df=.12; rate=.15; end=3.
        steps=int(np.ceil(end/min(.35*h/max(abs(u),1e-12),.35*h*h/Df))); dt=end/steps
        q=np.zeros(N); donor=4.; released=0.; source=np.exp(-(x-1)**2/.12);source/=sum(source)*h
        maxerr=0.; minq=0.
        for k in range(steps):
            intake=.8*dt; assert donor>=intake;donor-=intake;q+=intake*source
            J=np.zeros(N+1); J[1:-1]=u*(q[:-1] if u>=0 else q[1:])-Df*np.diff(q)/h
            q-=dt*np.diff(J)/h
            loss=q*(-np.expm1(-rate*dt));q-=loss;released+=float(sum(loss)*h)
            maxerr=max(maxerr,abs(donor+released+sum(q)*h-4)/4);minq=min(minq,float(min(q)))
        mass=sum(q)*h; centroid=sum(x*q)*h/mass; trailing=sum(q[x<0])*h/mass
        redis.append(dict(u=u,N=N,steps=steps,held=float(mass),donor=donor,released=released,centroid=float(centroid),trailing_fraction=float(trailing),max_relative_ledger_error=float(maxerr),minimum_density=minq))
assert all(v['minimum_density']>=-1e-13 and v['max_relative_ledger_error']<1e-10 for v in redis)

# Conventional ballistic Newtonian controls: unbound hyperbolic pass with prescribed e and rp=1.
# Start at periapsis, integrate outward to r=50; incoming branch is time/reflection symmetric.
ball=[]
for e in [1.1,1.5,2.,4.]:
    for tol in [1e-9,1e-12]:
        p=1+e; E0=(e-1)/2; h0=np.sqrt(p)
        def rhs(t,y):
            r=y[:2];return np.r_[y[2:],-r/np.linalg.norm(r)**3]
        def event(t,y):return np.linalg.norm(y[:2])-50
        event.terminal=True;event.direction=1
        sol=solve_ivp(rhs,[0,1000],[1,0,0,h0],events=event,rtol=tol,atol=tol*.01,method='DOP853')
        assert len(sol.t_events[0])==1
        r=sol.y[:2];v=sol.y[2:]; E=np.sum(v*v,axis=0)/2-1/np.linalg.norm(r,axis=0);h=r[0]*v[1]-r[1]*v[0]
        nu=np.arccos((p/50-1)/e); v_ex=np.array([-np.sin(nu),e+np.cos(nu)])/np.sqrt(p)
        ball.append(dict(e=e,rtol=tol,relative_energy_error=float(max(abs(E-E0))/E0),relative_angular_momentum_error=float(max(abs(h-h0))/h0),terminal_velocity_error=float(np.linalg.norm(v[:,-1]-v_ex)),positive_energy=bool(np.all(E>0)),asymptotic_deflection_deg=float(np.degrees(2*np.arcsin(1/e)))))
assert all(b['positive_energy'] for b in ball)

# Conventional uniform magnetic field: normalized qB/m, E=0, gravity excluded.
gyro=[]
for w in [-2.,-0.5,0.,.5,2.]:
    v0=np.array([1.,.3,.2]); t=np.linspace(0,12,241)
    def rhs(t,y):return np.r_[y[3:],w*np.array([y[4],-y[3],0])]
    sol=solve_ivp(rhs,[0,12],np.r_[np.zeros(3),v0],t_eval=t,rtol=1e-11,atol=1e-13,method='DOP853')
    v=sol.y[3:]; exact=np.array([v0[0]*np.cos(w*t)+v0[1]*np.sin(w*t),v0[1]*np.cos(w*t)-v0[0]*np.sin(w*t),np.full_like(t,v0[2])]); energy=np.sum(v*v,axis=0)/2; E0=np.dot(v0,v0)/2
    gyro.append(dict(w=w,velocity_max_error=float(np.max(abs(v-exact))),relative_energy_error=float(max(abs(energy-E0))/E0)))
assert max(x['relative_energy_error'] for x in gyro)<1e-9

# Simplified conventional pressure balance: n=5 cm^-3, mp, v=400 km/s at 1 AU.
# Inputs hypothetical, no fitting to Voyager crossings, neglect thermal/magnetic stress.
mp=1.67262192369e-27; P1=5e6*mp*(400e3)**2
pressure=[dict(Pext_pPa=p,standoff_AU=float(np.sqrt(P1/(p*1e-12)))) for p in [.05,.1,.2,.4]]
# Gravity persists at ~120 AU, conventional acceleration comparison with 1 AU.

# Historical node relation grad tau(r_n)=n lambda_star. Manufactured positive increasing profile.
# In normalized radial 1D tau=t0+lambda*r^2/2, grad=tau'=lambda*r. n increasing roots exactly r=n.
lam=.25; roots=[brentq(lambda r:lam*r-n*lam,0,10) for n in range(1,9)]
result={'status':'conditional controls only; no measured UCC field or orbital stabilization zone','source_archive_sha256':expected,'sources':sources,'resonance':res,'stationary_periodic_negative_control_mean_residual':closed_mean,'open_boundary_resonance_residual':open_res,'wake':wake,'wake_reflection_residual':reverse,'magnetic_divergence_negative_control':mag,'redistribution':redis,'ballistic':ball,'gyro':gyro,'pressure':{'solar_wind_1AU_Pa':P1,'cases':pressure,'solar_gravity_at_120AU_relative_1AU':1/120**2},'nodes':{'manufactured_roots':roots,'max_root_error':max(abs(v-n) for n,v in enumerate(roots,1))}}
print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))

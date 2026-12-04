"""Stage 05: source-derived normalized orbital controls; conventional eclipse comparator."""
import hashlib,json,zipfile,sys
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp,quad
import swisseph as swe
R=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data')
sha=lambda b:hashlib.sha256(b).hexdigest()
U=R/'source_alignment/∞_ucc(20261201-202621).zip'
assert sha(U.read_bytes())=='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
Z=R/'results/fields.json'
prior=json.loads(Z.read_text())
src={}
with zipfile.ZipFile(U) as z:
 for k in ['Orbital_Motion_and_Curvature_Anchoring.md','solar_system_dynamics_ldsf.md','stellar_systems_ldsf.md','Heliospheric_Continuity_and_Stellar_Field_Embedding.md','UDS_Scaling_Field_Equation.md','Spectral_Memory_and_Wavelength_Delay_Equations.md','Recursive_Energy_Transfer_in_Delay.md','delay_curvature_cosmic_feedback.md']:
  m=[n for n in z.namelist() if n.lower().endswith(k.lower())];assert len(m)==1,(k,m)
  src[k]={'path':m[0],'sha256':sha(z.read(m[0]))}
# Potential-like tau is dimensionless; use normalized c=1. Each owner has a central
# Plummer potential plus prescribed smooth axisymmetric parent contribution.
# This is NOT the source's UDS negative-Laplacian delay field: a conversion is unresolved.
# phi=-M/sqrt(r^2+s^2)+k*r^2/2; r is anchor-relative in normalized coordinates.
# circular orbit L^2=r^3 phi'; kappa^2=phi''+3 phi'/r.
# fixed L radial perturbation; energy is conserved separately for each trajectory.
rows=[]
for owner,soft,k in [('Galactic',.22,.015),('Solar',.16,.025),('Planetary',.10,.04),('Lunar',.06,.06)]:
 for radius in [.7,1.,1.4]:
  for perturb in [-.03,.03]:
   r0=radius;M=1.
   phi=lambda r:-M/np.sqrt(r*r+soft*soft)+.5*k*r*r
   g=lambda r:M*r/(r*r+soft*soft)**1.5+k*r
   gp=lambda r:M*(soft*soft-2*r*r)/(r*r+soft*soft)**2.5+k
   L=np.sqrt(r0**3*g(r0)); om=L/r0**2; ep=gp(r0)+3*g(r0)/r0
   V=lambda r:phi(r)+L*L/(2*r*r)
   rhs=lambda t,y:[y[1],L*L/y[0]**3-g(y[0]),L/y[0]**2]
   ts=np.linspace(0,20*2*np.pi/om,2001)
   sols=[]
   for tol in [1e-9,1e-11]:
    sol=solve_ivp(rhs,(ts[0],ts[-1]),[r0*(1+perturb),0,0],t_eval=ts,rtol=tol,atol=tol*.01,method='DOP853');assert sol.success
    sols.append(sol.y)
   y=sols[-1];energy=.5*y[1]**2+V(y[0]);err=max(abs(energy-energy[0]))/abs(energy[0]);bound=max(abs(y[0]/r0-1));assert err<1e-8 and bound<.08 and ep>0
   rows.append(dict(owner=owner,radius=r0,perturbation=perturb,kappa_squared=float(ep),energy_relative_error=float(err),max_relative_radial_excursion=float(bound),refinement_max_radial_difference=float(max(abs(y[0]-sols[0][0])))))
# Evaluate original anchoring functional on fixed E and |L| circular Kepler control
# with inclination as free orientation; spherical tau implies no unique orientation.
# Add a prescribed positive retention anisotropy as a separate manufactured test.
# E,L conserved by central force for all orientations, but anisotropy is diagnostic,
# NOT fed back as a force. gamma=0.2, mu=1+eta*z^2, circular r=1, period=2pi.
anchor=[]
for eta in [0.,.1,.5]:
 vals=[]
 for inc in [0.,.01,.1,.3,.6]:
  T=2*np.pi; gamma=.2
  value=quad(lambda t:1+gamma*(1+eta*(np.sin(inc)*np.sin(t))**2),0,T,epsabs=1e-12)[0]
  exact=T*(1+gamma*(1+.5*eta*np.sin(inc)**2))
  vals.append(dict(inclination_rad=inc,functional=value,absolute_error=abs(value-exact)))
 anchor.append(dict(eta=eta,analytic_hessian_at_zero=2*np.pi*.2*eta,values=vals))
# Nonthermal stability diagnostic: same gravitational law, different irradiance.
# Curvature bound from Stage04 is inherited, not derived astrophysically. Map normalized
# radius to each anchor's declared length only for display; do not compare units with HZ.
domains=[]
for f in prior['fields']:
 r=np.linspace(.5,2,301); s=.15; k=.025
 ep=(s*s-2*r*r)/(r*r+s*s)**2.5+k+3/(r*r+s*s)**1.5+3*k
 for luminosity in [.1,1.,10.]:
  thermal=(luminosity/r**2>=.5)&(luminosity/r**2<=2.)
  stable=(ep>0)&(f['curvature_bound']<=f['declared_limit'])
  domains.append(dict(owner=f['owner'],normalized_luminosity=luminosity,grid_points=len(r),stable_points=int(sum(stable)),thermal_proxy_points=int(sum(thermal)),overlap_points=int(sum(thermal&stable))))
# LDSF2 phase-locking: conventional illustrative pendulum reduction, not derived UCC dynamics.
# Laplace angle for 1:2:4 mean motion n1-3n2+2n3=0; solve reduced phase oscillator.
phase=[]
for amp in [.05,.3,1.,2.]:
 y=solve_ivp(lambda t,y:[y[1],-np.sin(y[0])],(0,100),[amp,0],t_eval=np.linspace(0,100,4001),rtol=1e-11,atol=1e-13,method='DOP853').y
 e=.5*y[1]**2+1-np.cos(y[0]);phase.append(dict(initial_angle=amp,max_angle=float(max(abs(y[0]))),energy_absolute_error=float(max(abs(e-e[0])))))
# Exact phase recurrence controls with rounded conventional periods.
P={'synodic':29.53059,'draconic':27.21222,'anomalistic':27.55455,'sidereal':27.32166,'earth_sidereal':365.25636}
cycles={k:P[k]*n for k,n in [('synodic',223),('draconic',242),('anomalistic',239)]}
# NASA GSFC decade tables, TD of greatest eclipse (model catalogue, not raw observations).
# All 2021-2026 rows, 12 solar and 12 lunar, fixed before comparison.
solar='2021-06-10 10:43:06 A;2021-12-04 07:34:38 T;2022-04-30 20:42:36 P;2022-10-25 11:01:19 P;2023-04-20 04:17:55 H;2023-10-14 18:00:40 A;2024-04-08 18:18:29 T;2024-10-02 18:46:13 A;2025-03-29 10:48:36 P;2025-09-21 19:43:04 P;2026-02-17 12:13:05 A;2026-08-12 17:47:05 T'
lunar='2021-05-26 11:19:53 T;2021-11-19 09:04:06 P;2022-05-16 04:12:42 T;2022-11-08 11:00:22 T;2023-05-05 17:24:05 N;2023-10-28 20:15:18 P;2024-03-25 07:13:59 N;2024-09-18 02:45:25 P;2025-03-14 06:59:56 T;2025-09-07 18:12:58 T;2026-03-03 11:34:52 T;2026-08-28 04:14:04 P'
eclipses={}
for kind,data,fn in [('solar',solar,swe.sol_eclipse_when_glob),('lunar',lunar,swe.lun_eclipse_when)]:
 ref=[]
 for row in data.split(';'):
  date,tm,typ=row.split();yr,mo,dy=map(int,date.split('-'));hh,mm,ss=map(int,tm.split(':'));jd=swe.julday(yr,mo,dy,hh+mm/60+ss/3600);ref.append((date,typ,jd))
 pred=[];start=swe.julday(2021,1,1,0);end=swe.julday(2027,1,1,0)
 while True:
  flags,tt=fn(start,swe.FLG_MOSEPH);ut=tt[0];jd=ut+swe.deltat(ut)
  if jd>=end:break
  typ=next(k for k,f in [('H',swe.ECL_ANNULAR_TOTAL),('T',swe.ECL_TOTAL),('A',swe.ECL_ANNULAR),('P',swe.ECL_PARTIAL),('N',swe.ECL_PENUMBRAL)] if flags&f)
  pred.append((typ,jd));start=ut+1
 assert len(ref)==len(pred)
 records=[dict(date=date,reference_type=typ,calculated_type=p[0],reference_TD_JD=jd,calculated_TT_JD=p[1],timing_difference_s=(p[1]-jd)*86400) for (date,typ,jd),p in zip(ref,pred)]
 eclipses[kind]=dict(count=len(records),type_matches=sum(a['reference_type']==a['calculated_type'] for a in records),rms_s=float(np.sqrt(np.mean([a['timing_difference_s']**2 for a in records]))),max_abs_s=max(abs(a['timing_difference_s']) for a in records),records=records)
print(json.dumps(dict(status='conditional orbital controls and conventional catalogue comparison; no independent UCC ephemeris',source_archive_sha256=sha(U.read_bytes()),field_control_output_sha256=sha(Z.read_bytes()),sources=src,orbits=rows,anchoring_functional=anchor,nonthermal_diagnostic=domains,phase_controls=phase,periods_days=P,saros_cycles_days=cycles,eclipse_comparison=eclipses,reference_urls=['https://eclipse.gsfc.nasa.gov/SEdecade/SEdecade2021.html','https://eclipse.gsfc.nasa.gov/LEdecade/LEdecade2021.html'],swisseph_version=swe.version),indent=2,sort_keys=True))

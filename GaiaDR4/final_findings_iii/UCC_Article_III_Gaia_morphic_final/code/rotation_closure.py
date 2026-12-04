"""Separate source-derived rotation formulations: normalized tests and identifiability, no fitted observational threshold."""
from pathlib import Path
import csv,json,sys,zipfile,hashlib
import numpy as np
R=Path(sys.argv[1]);U=R/'source_alignment/∞_ucc(20261201-202621).zip';sha=lambda b:hashlib.sha256(b).hexdigest();assert sha(U.read_bytes())=='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
source={}
with zipfile.ZipFile(U) as z:
 for k in ['Rotation_Curves_and_RAR_Framework.md','Rotation_Curves_and_RAR_from_Tau.md','GALACTIC_GEOMETRY_AND_ROTATION_CURVATURE.md']:
  p=next(n for n in z.namelist() if n.endswith(k));b=z.read(p);source[k]={'path':p,'sha256':sha(b)}
# Manufactured independent local delay profiles; dimensionless x=r/L, tau=tau_ref*exp(b*x).
# a_tau/c^2 = (b/L), magnitude of logarithmic delay gradient. This is dimensional control, not a galaxy prediction.
checks=[]
for L in [1e9,1e12,1e19]:
 for b in [.01,.1,1.]:
  x=np.linspace(.1,2,1001);h=1e-5;fd=(np.log(np.exp(b*(x+h)))-np.log(np.exp(b*(x-h))))/(2*h);error=float(np.max(abs(fd/b-1)));assert error<1e-8
  checks.append({'L_m':L,'log_profile_slope':b,'threshold_m_s2':299792458.**2*b/L,'relative_gradient_error':error})
# Independent derivative of historical retention profile, normalized mu0 and scale.
profiles=[]
for mu0,rs in [(115.,12.),(140.,18.)]:
 for n in [1.,1.5,2.]:
  x=np.geomspace(.1,100,501);h=1e-5;f=lambda r:mu0*(1+r/rs)**(-n);exact=-n*mu0/rs*(1+x/rs)**(-n-1);fd=(f(x+h)-f(x-h))/(2*h);err=float(np.max(abs(fd-exact)));assert err<1e-7
  profiles.append({'mu0_UCC_units':mu0,'scale_kpc':rs,'n_assumed':n,'gradient_max_abs_error':err,'physical_velocity_prediction':None})
# Diagnostic inversion only, NOT a calibration nor prediction. The observed velocities enter this calculation.
rows=list(csv.DictReader((R/'results/archival_rotation.csv').open()));req=[]
for row in rows:
 r=float(row['r_kpc'])*3.085677581491367e19;v=float(row['observed_km_s'])*1000;b=float(row['baryonic_km_s'])*1000;g=b*b/r;obs=v*v/r
 threshold=-g/np.log1p(-g/obs) if obs>g>0 else None
 req.append({'galaxy':row['galaxy'],'r_kpc':float(row['r_kpc']),'observation_implied_threshold_m_s2':threshold,'observation_implied_abs_mu_gradient_m_s2':(v*v-b*b)/r,'used_for_prediction':False})
print(json.dumps({'scope':'Normalized source formula/gradient controls and observation-implied diagnostic only. No independent locus-dependent UCC rotation prediction.','sources':source,'delay_gradient_controls':checks,'retention_profile_controls':profiles,'observation_implied_parameters':req,'unresolved':['The supplied ApRvs partition has no independent galaxy delay field or physical retention gradient; the conversion of historical mu units to velocity squared is unspecified.','Spherical Poisson equation with regular center and constant coefficients gives signed tau gradient proportional to M(r)/r^2; a constant multiplier of Newtonian acceleration does not independently produce the low-acceleration square-root RAR. Source sign and physical constitutive closure must be resolved.','The source acceleration law requires an independently determined local positive threshold. No universal threshold is assigned in this implementation.','Observation-implied thresholds are diagnostic inversions, not predictions. No target fitting performed.']},ensure_ascii=False,indent=2))

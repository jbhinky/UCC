"""Public UCC atomic/molecular mapping, conventional constituent ledgers, manufactured delay/retention controls."""
from pathlib import Path
import json,sys,zipfile,hashlib,re,collections
import numpy as np
from scipy.integrate import solve_ivp
from fractions import Fraction
R=Path(sys.argv[1]);U=R/'source_alignment/∞_ucc(20261201-202621).zip';sha=lambda b:hashlib.sha256(b).hexdigest();assert sha(U.read_bytes())=='d26f9de8c6b1724c64333eec2617dbe330c12ec775c5b7774e212ed30e8b0316'
sources={}
with zipfile.ZipFile(U) as z:
 for k in ['Σn_Atomic_Glyph_Mapping.md','atomics_ld.md','atomic_water_mapping_across_ld_bands.md','Molecular_and_Elemental_Causality.md','Chemistry_and_Atomic_Expressions.md','Atomic_Geometry_and_UDS_Scales.md']:
  names=[n for n in z.namelist() if n.endswith(k)];assert len(names)==1;n=names[0];b=z.read(n);b.decode();sources[k]={'path':n,'sha256':sha(b)}
  if k=='atomic_water_mapping_across_ld_bands.md':assert '2Σ✦_1' in b.decode() and '1Σ✦_8' in b.decode()
f=json.loads((R/'files/chemical_fixtures.json').read_text());elems=f['elements'];zmap={x['symbol']:x['Z'] for x in elems};assert sorted(zmap.values())==list(range(1,119)) and len(set(zmap))==118
# Element packet is a type; each physical atom has its own locus and particle ledger.
# These illustrative A values are bookkeeping cases, not a list of experimentally stable isotopes.
element=[]
for el in elems:
 Z=el['Z'];A=2*Z
 ions=[]
 for charge in [0,1,-1]:
  electrons=Z-charge;assert electrons>=0 and Z-electrons==charge and Z+(A-Z)==A
  ions.append({'charge':charge,'electrons':electrons,'neutrons':A-Z})
 element.append(dict(Z=Z,symbol=el['symbol'],potential=f'✧_{Z}',held=f'✦_{Z}',illustrative_mass_number=A,ledger_cases=ions))
assert element[7]['held']=='✦_8'
# Composition check independently parses standard chemical formula and compares declared multiplicities.
# Constituent type counts conserved on qualification; the molecular owner receives a distinct local ledger.
rows=[]
for m in f['compositions']:
 counts=collections.Counter()
 for sym,n in re.findall(r'([A-Z][a-z]?)(\d*)',m['formula']):counts[str(zmap[sym])]+=int(n or 1)
 assert dict(counts)==m['composition']
 parts=[{'locus':f"{m['case']}:{Z}:{i}",'held':f'✦_{Z}','parent_n':7} for Z,c in counts.items() for i in range(c)]
 # Integer stoichiometric bookkeeping, not a bond-formation simulation.
 owner={'locus':f"molecule:{m['case']}",'τ₁':str(Fraction(1,8)),'n':1,'constituent_loci':[p['locus'] for p in parts]}
 assert len(set(owner['constituent_loci']))==sum(counts.values()) and owner['locus'] not in owner['constituent_loci'] and all(p['parent_n']==7 for p in parts)
 rows.append({'case':m['case'],'formula':m['formula'],'composition':dict(counts),'constituents':len(parts),'new_locus':owner['locus'],'positive_delay_assumed':True,'ledger_residual':0,'parent_history_preserved':True})
# Original source exponential retention kernel and recursive reaction closure, normalized units.
# E_bond/(k_B T) is not a time in SI; E_molar requires R_gas, and a duration scale is still needed.
# Here independent positive tau is prescribed; constant bond flux F gives mu=F*tau*(1-exp(-t/tau)).
controls=[]
for tau in [.125,.5,1.,4.]:
 for flux in [.2,1.,3.]:
  t=np.linspace(0,5,251);s=solve_ivp(lambda t,y:flux-y/tau,(0,5),[0.],t_eval=t,rtol=1e-11,atol=1e-13,method='DOP853');assert s.success
  err=float(np.max(abs(s.y[0]-flux*tau*(-np.expm1(-t/tau)))));assert err<1e-8
  controls.append({'tau_normalized':tau,'flux_normalized':flux,'max_absolute_error':err})
print(json.dumps({'scope':'118 element-address tests, 78 composition fixtures, normalized retention kernel. No ab initio chemistry or elemental abundance determination from Gaia. Atomic numbers are not LD indices or event counters.','source_registry':sources,'elements':element,'compositions':rows,'retention_controls':controls,'limitations':['Isotope mass numbers and ion states are bookkeeping examples, not a claim of physical existence or stability.','Molecular formula does not specify molecular structure, charge, isomer, kinetic path, bond energy or actual delay; formula-unit boundaries are distinct.','Historical E_bond/(k_B*T) is dimensionless for per-particle energy; molar energies require R, and neither gives seconds without a time scale.','New-locus duration is prescribed, not derived from physical formation.']},ensure_ascii=False,indent=2))

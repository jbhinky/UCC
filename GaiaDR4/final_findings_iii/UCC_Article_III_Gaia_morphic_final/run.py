"""Single offline execution from original uploaded input. No development artifacts needed."""
from pathlib import Path
import hashlib
import os,sys,subprocess,concurrent.futures
R=Path(__file__).resolve().parent;O=R/'results';O.mkdir(exist_ok=True)
ENV=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
def run(name,extra=()):
 with (O/(name+'.stdout')).open('w') as f,(O/(name+'.stderr')).open('w') as e:
  p=subprocess.run([sys.executable,str(R/'code'/f'{name}.py'),str(R),*map(str,extra)],stdout=f,stderr=e,env=ENV)
 if p.returncode:raise RuntimeError(f'{name}: exit {p.returncode}; see results/{name}.stderr')
 if name not in ('population','catalogue_exchange'):(O/(name+'.json')).write_bytes((O/(name+'.stdout')).read_bytes())
 print(name,'PASS executable',flush=True);return name
# Raw input identity and full decoder outputs, independent of simulation outputs.
raw=R/'files/ApRvs_000_001_001.parquet';assert hashlib.sha256(raw.read_bytes()).hexdigest()=='516737b1bd4d255af64388c03880a806a745d2c989c996aa87e715c6c328ff02'
subprocess.run([sys.executable,str(R/'code/gaia_checkpoint/gaia_aprvs_mapping.py'),str(raw),str(O/'catalogue')],env=ENV,check=True,stdout=subprocess.DEVNULL)
print('catalogue PASS decoder',flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 futures=[pool.submit(run,n) for n in ('qualification','geometry','fields','environment','chemistry','resolution','integrity','continuity')];pop=pool.submit(run,'population',(O/'population',))
 for f in futures:f.result()
 orbital=pool.submit(run,'orbits');pop.result()
 temporal=pool.submit(run,'temporal');exchange=pool.submit(run,'catalogue_exchange',(O,))
 for f in (orbital,temporal,exchange):f.result()
run('rotation_closure')
run('spatial_continuation')
run('audit')
print('All numerical modules executed; inspect scientific disposition in results/summary.json.',flush=True)

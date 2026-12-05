"""Independent compact-protocol parser; reuses the III restricted ZSTD page decoder.
Run with extracted III root and output path. No thrift required."""
import struct,sys,types,runpy,pathlib,csv,json,hashlib
import numpy as np
def parse(buf):
 p=0
 def byte():
  nonlocal p
  ret=buf[p];p+=1;return ret
 def vint():
  n=shift=0
  while 1:
   b=byte();n|=(b&127)<<shift
   if b<128:return n
   shift+=7
   if shift>70:raise ValueError('varint')
 def zz():
  x=vint();return (x>>1)^-(x&1)
 def val(t,field=False):
  nonlocal p
  if t in (1,2):return t==1 if field else byte()==1
  if t==3:return struct.unpack('b',bytes([byte()]))[0]
  if t in (4,5,6):return zz()
  if t==7:
   a=struct.unpack_from('<d',buf,p)[0];p+=8;return a
  if t==8:
   n=vint();a=buf[p:p+n];p+=n;return a
  if t in (9,10):
   b=byte();n=b>>4;typ=b&15
   if n==15:n=vint()
   return [val(typ) for _ in range(n)]
  if t==11:
   n=vint()
   if not n:return []
   b=byte();return [(val(b>>4),val(b&15)) for _ in range(n)]
  if t==12:
   d={};prev=0
   while 1:
    b=byte()
    if b==0:return d
    delta=b>>4;typ=b&15;fid=prev+delta if delta else zz();prev=fid
    d[fid]=val(typ,True)
  raise ValueError(t)
 obj=val(12);return obj,p
R=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);O.mkdir(exist_ok=True,parents=True)
raw=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else R/'files/ApRvs_000_001_001.parquet'
mod=types.ModuleType('gaia_parquet_metadata');mod.parse=parse;sys.modules[mod.__name__]=mod
script=R/'code/gaia_checkpoint/gaia_aprvs_mapping.py';sys.argv=[str(script),str(raw),str(O)]
d=runpy.run_path(str(script),run_name='__main__');a=d['cols'];ids=a['source_id'];good=lambda x:np.isfinite(x)&(x>0)
mass=good(a['mass_flame_spec']);radius=good(a['radius_flame_spec']);temp=good(a['teff_gspspec_calib']);lum=good(a['lum_flame_spec']);mr=mass&radius;spectral=mr&temp&lum
with (O/'all_source_admission.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['source_id','mass_positive','radius_positive','temperature_positive','luminosity_positive','dynamics_eligible','spectral_eligible','status'])
 for i,j in enumerate(ids):w.writerow([int(j),int(mass[i]),int(radius[i]),int(temp[i]),int(lum[i]),int(mr[i]),int(spectral[i]),'spectral' if spectral[i] else 'dynamics_only' if mr[i] else 'held_missing_mass_radius'])
s={'raw_rows':len(ids),'columns':len(a),'dynamics':int(mr.sum()),'spectral':int(spectral.sum()),'dynamics_only':int((mr&~spectral).sum()),'withheld':int((~mr).sum()),'temperature_only_or_other_partial':int((~mr&temp).sum()),'raw_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'raw_md5':hashlib.md5(raw.read_bytes()).hexdigest(),'mapping_matches_III':(O/'stellar_mapping.csv').read_bytes()==(R/'results/catalogue/stellar_mapping.csv').read_bytes(),'additional_independent_sources':0}
(O/'admission_summary.json').write_text(json.dumps(s,indent=2)+'\n');print(s)

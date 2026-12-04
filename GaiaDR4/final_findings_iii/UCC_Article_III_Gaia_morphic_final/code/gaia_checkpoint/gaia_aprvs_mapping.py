"""Decode this flat Zstandard/Parquet v1 file and compute source-level diagnostics.
Restricted reader, not a general Parquet implementation; fail closed on unsupported encoding.
Usage: python gaia_aprvs_mapping.py INPUT.parquet OUTPUT_DIR
Dependencies: Python, NumPy, Apache Thrift, system libzstd.
"""
import sys, pathlib, struct, ctypes, ctypes.util, hashlib, json, csv, zlib, xml.etree.ElementTree as ET
import numpy as np
from gaia_parquet_metadata import parse
P=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
b=P.read_bytes();assert b[:4]==b[-4:]==b'PAR1'; fsize=struct.unpack('<I',b[-8:-4])[0]; m,used=parse(b[-8-fsize:-8]);assert used==fsize
lib=ctypes.CDLL(ctypes.util.find_library('zstd'));lib.ZSTD_decompress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t];lib.ZSTD_decompress.restype=ctypes.c_size_t
lib.ZSTD_isError.argtypes=[ctypes.c_size_t];lib.ZSTD_isError.restype=ctypes.c_uint

def decompress(raw,n):
 dest=ctypes.create_string_buffer(n); r=lib.ZSTD_decompress(dest,n,raw,len(raw));assert not lib.ZSTD_isError(r) and r==n;return dest.raw

def hybrid(raw,width,n):
 res=[]; p=0
 while len(res)<n:
  header=0; shift=0
  while True:
   u=raw[p];p+=1;header|=(u&127)<<shift;shift+=7
   if u<128:break
  assert header>0
  if header&1:
   count=(header>>1)*8; size=(count*width+7)//8; v=int.from_bytes(raw[p:p+size],'little');p+=size;mask=(1<<width)-1
   res.extend((v>>(i*width))&mask for i in range(count))
  else:
   size=(width+7)//8;v=int.from_bytes(raw[p:p+size],'little');p+=size;res.extend([v]*(header>>1))
 assert p==len(raw),(p,len(raw));return np.asarray(res[:n],dtype=np.int64)

def plain(raw,typ,n):
 if typ in (1,2,4,5):
  dtype={1:'<i4',2:'<i8',4:'<f4',5:'<f8'}[typ];a=np.frombuffer(raw,dtype=dtype);assert len(a)==n;return a
 if typ==6:
  a=[];p=0
  for _ in range(n):
   k=struct.unpack_from('<I',raw,p)[0];p+=4;a.append(raw[p:p+k]);p+=k
  assert p==len(raw);return np.array(a,dtype=object)
 raise ValueError(typ)

schema=m[2][1:]; assert m[2][0][5]==len(schema) and all(s[3] in (0,1) and 5 not in s for s in schema)
cols={};pages=0;crcs=0;stats_checked=0;col_rows=[]
for j,s in enumerate(schema):
 name=s[4].decode(); typ=s[1]; segments=[];null_count=0
 for group in m[4]:
  a=group[1][j][3];assert a[3]==[s[4]] and a[1]==typ and a[4]==6;start=a.get(11,a[9]);off=start;count=0;dictionary=None;all_values=[];valid_count=0
  while count<a[5]:
   h,hlen=parse(b[off:off+65536]);off+=hlen;raw=b[off:off+h[3]];off+=h[3];pages+=1
   if 4 in h:assert zlib.crc32(raw)==(h[4]&0xffffffff);crcs+=1
   d=decompress(raw,h[2]);
   if h[1]==2:
    assert h[7][2] in (0,2);dictionary=plain(d,typ,h[7][1]);continue
   assert h[1]==0;ph=h[5];n=ph[1];count+=n;pos=0
   if s[3]==1:
    assert ph[3]==3;k=struct.unpack_from('<I',d,0)[0];mask=hybrid(d[4:4+k],1,n).astype(bool);pos=4+k
   else:mask=np.ones(n,dtype=bool)
   k=int(mask.sum());valid_count+=k;null_count+=n-k
   if ph[2]==0: vals=plain(d[pos:],typ,k)
   elif ph[2] in (2,8):
    assert dictionary is not None;idx=hybrid(d[pos+1:],d[pos],k) if k else np.array([],dtype=int);vals=dictionary[idx]
   else:raise ValueError((name,ph[2]))
   if typ==6:
    arr=np.full(n,None,dtype=object);arr[mask]=vals
   elif typ in (1,2):
    arr=np.full(n,np.iinfo(np.int64).min,dtype=np.int64);arr[mask]=vals
   else:
    arr=np.full(n,np.nan,dtype=np.float64);arr[mask]=vals
   all_values.append(vals);segments.append(arr)
  assert count==a[5]==group[3] and off-start==a[7],(name,count,off-start,a[7]);st=a.get(12,{})
  assert st.get(3,count-valid_count)==count-valid_count
  if 5 in st and 6 in st and valid_count and typ in (1,2,4,5):
   v=np.concatenate(all_values);lo=plain(st[6],typ,1)[0];hi=plain(st[5],typ,1)[0];assert np.nanmin(v)==lo and np.nanmax(v)==hi,(name,lo,hi,np.nanmin(v),np.nanmax(v));stats_checked+=1
 col=np.concatenate(segments);assert len(col)==m[3];cols[name]=col
 col_rows.append({'column':name,'physical_type':typ,'parquet_null_count':null_count,'non_null_count':m[3]-null_count})
meta={a[1]:a.get(2,b'') for a in m[5]}; root=ET.fromstring(meta[b'IVOA.VOTable-Parquet.content']);fields={e.get('name'):e for e in root.iter() if e.tag.split('}')[-1]=='FIELD'};assert set(fields)==set(cols)
for r in col_rows:
 e=fields[r['column']];r['unit']=e.get('unit','');r['description']=' '.join(''.join(c.itertext()).strip() for c in e if c.tag.split('}')[-1]=='DESCRIPTION')
 a=cols[r['column']];r['finite_count']=int(np.isfinite(a).sum()) if a.dtype.kind=='f' else r['non_null_count']
with (out/'schema_mapping.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=col_rows[0]);w.writeheader();w.writerows(col_rows)
(out/'embedded_votable.xml').write_bytes(meta[b'IVOA.VOTable-Parquet.content'])
N=m[3];sid=cols['source_id'];valid_sid=sid!=np.iinfo(np.int64).min;assert valid_sid.all(); assert np.unique(sid).size==N

def describe(a):
 a=a[np.isfinite(a)];return {'n':len(a),'min':float(a.min()),'p16':float(np.quantile(a,.16)),'median':float(np.median(a)),'p84':float(np.quantile(a,.84)),'max':float(a.max())} if len(a) else {'n':0}
# Nominal solar radius and mass parameter; weak-field derived diagnostic, not fitted UCC observables.
GM=1.3271244e20;Rsun=6.957e8;c=299792458.;mass=cols['mass_flame_spec'];radius=cols['radius_flame_spec'];logg=cols['logg_gspspec_calib'];gr=cols['gravredshift_flame_spec'];T=cols['teff_gspspec_calib'];L=cols['lum_flame_spec'];valid=np.isfinite(mass)&np.isfinite(radius)&(mass>0)&(radius>0)
tau=np.full(N,np.nan);g=np.full(N,np.nan);vr=np.full(N,np.nan);tau[valid]=np.sqrt((radius[valid]*Rsun)**3/(GM*mass[valid]));g[valid]=np.log10(GM*mass[valid]/(radius[valid]*Rsun)**2*100);vr[valid]=GM*mass[valid]/(radius[valid]*Rsun*c)/1000
# Embedded metadata says FLAME redshift uses GSP-Spec logg and radius, not independently measured redshift.
grad=np.full(N,np.nan);valid_gr=np.isfinite(logg)&np.isfinite(radius)&(radius>0);grad[valid_gr]=10**logg[valid_gr]/100*radius[valid_gr]*Rsun/c/1000
summ={'filename':P.name,'bytes':len(b),'md5':hashlib.md5(b).hexdigest(),'sha256':hashlib.sha256(b).hexdigest(),'release':next(e.get('value') for e in root.iter() if e.get('name')=='RELEASE'),'rows':N,'columns':len(cols),'row_groups':len(m[4]),'pages_decoded':pages,'page_crc_pass':crcs,'numeric_chunk_minmax_pass':stats_checked,'unique_source_ids':int(np.unique(sid).size),'source_id_min':int(sid.min()),'source_id_max':int(sid.max()),'solution_ids':[int(x) for x in np.unique(cols['solution_id'])],'catalogue_fields':{k:describe(cols[k]) for k in ['teff_gspspec_calib','logg_gspspec_calib','mh_gspspec_calib','radius_flame_spec','mass_flame_spec','lum_flame_spec','age_flame_spec','gravredshift_flame_spec','rv_gspspec_epoch_mean','rv_gspspec_epoch_std']},'derived':{'tau_dyn_s':describe(tau),'logg_mass_radius_cgs':describe(g),'redshift_mass_radius_km_s':describe(vr),'logg_difference_dex':describe(g-logg),'redshift_mass_radius_minus_catalogue_km_s':describe(vr-gr),'redshift_logg_radius_minus_catalogue_km_s':describe(grad-gr)}}
with (out/'stellar_mapping.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['source_id','mass_solar','radius_solar','teff_K','logg_calib_cgs','lum_solar','catalogue_gravredshift_km_s','epoch_rv_mean_km_s','epoch_rv_std_km_s','tau_dyn_s','logg_mass_radius_cgs','redshift_mass_radius_km_s','redshift_logg_radius_km_s']);
 for values in zip(sid,mass,radius,T,logg,L,gr,cols['rv_gspspec_epoch_mean'],cols['rv_gspspec_epoch_std'],tau,g,vr,grad):w.writerow([int(values[0])]+[float(v) if np.isfinite(v) else '' for v in values[1:]])
(out/'results.json').write_text(json.dumps(summ,indent=2,allow_nan=False)+'\n');print(json.dumps(summ,indent=2))

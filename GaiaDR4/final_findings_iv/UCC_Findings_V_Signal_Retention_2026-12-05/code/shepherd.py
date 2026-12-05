"""UCC IV engineering gate. Hashes verify committed bytes, not truth or physical collapse."""
import hashlib,json
import numpy as np
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b): return hashlib.sha256(b).hexdigest()
def digest(fields):
    h=hashlib.sha256()
    for key,a in fields.items():
        a=np.ascontiguousarray(a)
        h.update(canonical([key,a.dtype.str,list(a.shape)])); h.update(a.tobytes())
    return h.hexdigest()
def encode(fields):
    meta=[]; chunks=[]; offset=0
    for k,a in fields.items():
        a=np.ascontiguousarray(a); b=a.tobytes(); meta.append([k,a.dtype.str,list(a.shape),offset,len(b)]);chunks.append(b);offset+=len(b)
    return meta,b''.join(chunks)
def decode(meta,blob):
    out={}; offset=0
    for k,d,s,o,n in meta:
        if k in out or o!=offset or n!=np.prod(s,dtype=np.int64)*np.dtype(d).itemsize: raise ValueError('layout')
        out[k]=np.frombuffer(blob[o:o+n],dtype=d).reshape(s).copy();offset+=n
    if offset!=len(blob): raise ValueError('length')
    return out
class Shepherd:
    def __init__(self,origin,fields):
        self.origin=origin;self.records=[];self.pending=None;self.trusted_head=None
        self.commit_genesis(fields)
    def record(self,index,previous,state,stage,roots):
        d={'origin':self.origin,'index':index,'previous':previous,'state':state,'stage':stage,'roots':roots}
        return dict(d,seal=sha(canonical(d)))
    def roots(self,fields):
        # Pair is local/parent; outer seal refers to both, not copies of their energy.
        pair={k:v for k,v in fields.items() if np.ndim(v)>=2 and v.shape[0]==2}
        return [digest({k:v[i] for k,v in pair.items()}) for i in (0,1)]
    def commit_genesis(self,fields):
        self.records.append(self.record(0,self.origin,digest(fields),'historical checkpoint admission',self.roots(fields)))
        self.trusted_head=self.records[-1]['seal']
    def verify(self,fields):
        prev=self.origin
        for i,r in enumerate(self.records):
            d={k:v for k,v in r.items() if k!='seal'}
            if r['origin']!=self.origin or r['index']!=i or r['previous']!=prev or sha(canonical(d))!=r['seal']: raise ValueError('historical chain')
            prev=r['seal']
        if not self.records or prev!=self.trusted_head: raise ValueError('trusted head mismatch')
        if digest(fields)!=self.records[-1]['state'] or self.roots(fields)!=self.records[-1]['roots']: raise ValueError('incoming state')
        return prev
    def begin(self,fields):
        if self.pending is not None: raise ValueError('unfinished transaction')
        self.pending=self.verify(fields)
    def end(self,fields,stage):
        if self.pending!=self.records[-1]['seal']: raise ValueError('unverified delta')
        if any(not np.isfinite(a).all() for a in fields.values()): raise ValueError('nonfinite state')
        self.records.append(self.record(len(self.records),self.pending,digest(fields),stage,self.roots(fields)))
        self.pending=None
        self.trusted_head=self.records[-1]['seal']

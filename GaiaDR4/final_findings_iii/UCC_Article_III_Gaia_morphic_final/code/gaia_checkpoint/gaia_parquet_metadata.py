from thrift.protocol.TCompactProtocol import TCompactProtocol
from thrift.transport.TTransport import TMemoryBuffer
from thrift.Thrift import TType as T
from pathlib import Path
import struct,hashlib

def parse(buf):
 b=TMemoryBuffer(buf); p=TCompactProtocol(b)
 def val(t):
  if t==T.STRUCT:
   d={};p.readStructBegin()
   while 1:
    _,typ,i=p.readFieldBegin()
    if typ==T.STOP:break
    d[i]=val(typ);p.readFieldEnd()
   p.readStructEnd();return d
  if t in (T.LIST,T.SET):
   v,n=p.readListBegin(); a=[val(v) for _ in range(n)];p.readListEnd();return a
  if t==T.MAP:
   k,v,n=p.readMapBegin();a=[(val(k),val(v)) for _ in range(n)];p.readMapEnd();return a
  return {T.BOOL:p.readBool,T.BYTE:p.readByte,T.I16:p.readI16,T.I32:p.readI32,T.I64:p.readI64,T.DOUBLE:p.readDouble,T.STRING:p.readBinary}[t]()
 d=val(T.STRUCT);return d,b._buffer.tell()
if __name__=='__main__':
 d=Path('/mnt/data/files/ApRvs_000_001_001.parquet').read_bytes();n=struct.unpack('<I',d[-8:-4])[0];m,used=parse(d[-8-n:-8]);print('version, rows, rowgroups, created by',m[1],m[3],len(m[4]),m.get(6));print('schema:');
 for s in m[2]:print(s)
 print('first group chunks:');
 for c in m[4][0][1]:
  a=c[3];print(a[3], 'type',a[1],'encoding',a[2],'codec',a[4],'num values',a[5],'data',a[9],'dict',a.get(11),'stats',a.get(12))
 print('rowgroups',[(g[3],g.get(5)) for g in m[4]]);print('meta keys',[(x[1],len(x.get(2,b''))) for x in m.get(5,[])])

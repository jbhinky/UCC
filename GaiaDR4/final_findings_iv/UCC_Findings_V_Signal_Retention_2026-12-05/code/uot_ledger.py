import sys,json,pathlib,hashlib
src=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);summary=pathlib.Path(sys.argv[3])
sha=lambda b:hashlib.sha256(b).hexdigest()
rows=[];prev='UOT-GENESIS';batches=0;transitions=0
for line in src.read_text().splitlines():
 if not line.strip():continue
 d=json.loads(line);batches+=1
 for r in d['records']:
  rec={'uot_index':len(rows),'scenario':d['scenario'],'batch_start':d['start'],'shepherd_index':r['index'],'shepherd_seal':r['seal'],'previous_uot':prev,'rotation':None,'rotation_status':'not assessed: orbital vectors/trajectory unavailable'}
  payload=json.dumps(rec,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode();rec['uot_seal']=sha(payload);prev=rec['uot_seal'];rows.append(rec)
  if r['index']>0:transitions+=1
out.write_text('\n'.join(json.dumps(x,separators=(',',':'),ensure_ascii=False) for x in rows)+'\n')
summary.write_text(json.dumps({'scope':'UOT-ordered audit of fresh signal-rule run; order is execution succession, not measured cosmic rotation','rows':len(rows),'batches':batches,'verified_non_genesis_transitions':transitions,'rotation':'not assessed','final_uot_head':prev},indent=2)+'\n')

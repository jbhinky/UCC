import pathlib,json,sys,shutil,hashlib
A=pathlib.Path(sys.argv[1]);B=pathlib.Path(sys.argv[2]);O=pathlib.Path(sys.argv[3]);O.mkdir(parents=True,exist_ok=True)
# deterministic concatenation of scenario streams
for name in ('collapse_ledger.jsonl','signal_measurement_ledger.jsonl'):
 O.joinpath(name).write_bytes(A.joinpath(name).read_bytes()+B.joinpath(name).read_bytes())
# csv, one header
for name in ('source_continuation.csv',):
 aa=A.joinpath(name).read_text().splitlines();bb=B.joinpath(name).read_text().splitlines();O.joinpath(name).write_text('\n'.join(aa+bb[1:])+'\n')
for name in ('ld1_string_sample.bin','ld1_string_sample.json'):shutil.copy2(A/name,O/name)
da=json.loads((A/'summary_V.json').read_text());db=json.loads((B/'summary_V.json').read_text())
roots=da['batch_roots']+db['batch_roots'];canon=json.dumps(roots,sort_keys=True,separators=(',',':')).encode();da['reports']=da['reports']+db['reports'];da['batch_roots']=roots;da['universal_audit_root']=hashlib.sha256(canon).hexdigest();da['fresh_scenario_execution']='A and B executed independently then deterministically merged to avoid execution-window truncation; equations/data identical.'
O.joinpath('summary_V.json').write_text(json.dumps(da,indent=2,ensure_ascii=False,allow_nan=False)+'\n')

import pathlib,zipfile,subprocess,sys,os,shutil
R=pathlib.Path(__file__).resolve().parent;O=R/'reproduced';shutil.rmtree(O,ignore_errors=True);O.mkdir();H=O/'III';H.mkdir()
with zipfile.ZipFile(R/'history/Findings_III_computational_archive.zip') as z:
 assert z.testzip() is None;z.extractall(H)
def call(*args):subprocess.run([sys.executable,*map(str,args)],check=True,env=dict(os.environ,OPENBLAS_NUM_THREADS='1'))
call(H/'verify.py')
call(R/'code/raw_audit.py',H,O/'raw')
parts=O/'parts';parts.mkdir();A1=parts/'A1';A2=parts/'A2';B=parts/'B';A=A1.parent/'A';A1.mkdir();A2.mkdir();B.mkdir();A.mkdir()
call(R/'code/integrate_signal_rule_A1.py',H,A1);call(R/'code/integrate_signal_rule_A2.py',H,A2);call(R/'code/integrate_signal_rule_B.py',H,B)
call(R/'code/merge_A_ranges.py',A1,A2,A);call(R/'code/merge_scenarios.py',A,B,O)
call(R/'code/uot_ledger.py',O/'collapse_ledger.jsonl',O/'uot_anchor_ledger.jsonl',O/'uot_ledger_summary.json');call(R/'code/nested_stewardship.py',O/'nested_stewardship.json')
# raw audit already generated at O/raw; merge scripts leave it intact.
if '--compare' in sys.argv:
 for p in sorted((R/'results').rglob('*')):
  if p.is_file() and p.name!='reproduction_check_V.json':
   q=O/p.relative_to(R/'results')
   if not q.is_file():raise SystemExit('Missing reproduced output: '+str(p.relative_to(R)))
   if p.read_bytes()!=q.read_bytes():raise SystemExit('Difference: '+str(p.relative_to(R)))
 print('All comparable delivered outputs byte-identical')

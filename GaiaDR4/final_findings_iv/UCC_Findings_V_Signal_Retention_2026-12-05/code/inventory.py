"""Inventory printed equation labels (not symbolic equivalence / proofs)."""
import re,sys,subprocess,pathlib,csv,json,unicodedata
R=pathlib.Path(sys.argv[1]); O=pathlib.Path(sys.argv[2]); counts={}
with (O/'article_equation_register.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['article','printed_equation_label','pdf_page','extracted_line','disposition'])
 for article,n in [('I',532),('II',665),('III',302)]:
  s=subprocess.check_output(['pdftotext','-layout',str(R/'history'/f'Findings_{article}.pdf'),'-']).decode()
  found={}
  for page,text in enumerate(s.split('\f'),1):
   for line in text.split('\n'):
    line=''.join(c for c in line if unicodedata.category(c)!='Cf')
    m=re.search(r'\((\d{1,3})\)\s*$',line)
    if m and 1<=int(m[1])<=n:
     i=int(m[1]);found.setdefault(i,[]).append((page,line.strip()))
  for i in range(1,n+1):
   hits=found.get(i,[])
   for page,line in hits or [(None,'')]:w.writerow([article,i,page,line,'retained; see correction register and historical coverage; not individually certified' if len(hits)==1 else 'extraction ambiguity or missing label; consult PDF'])
  counts[article]={'expected_numbered_labels':n,'unique_detected':len(found),'ambiguous':[i for i,v in found.items() if len(v)!=1],'missing':[i for i in range(1,n+1) if i not in found]}
(O/'article_equation_register_summary.json').write_text(json.dumps(counts,indent=2)+'\n')

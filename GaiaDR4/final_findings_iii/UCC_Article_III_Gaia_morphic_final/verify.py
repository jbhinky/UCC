"""Verify exact delivered artifact identities before rerunning."""
from pathlib import Path
import hashlib,sys
R=Path(__file__).resolve().parent;n=0
for line in (R/'SHA256SUMS.txt').read_text().splitlines():
 if not line:continue
 h,p=line.split('  ',1);path=R/p;assert path.is_file(),p;assert hashlib.sha256(path.read_bytes()).hexdigest()==h,p;n+=1
print(f'{n}/{n} delivered file hashes verified')

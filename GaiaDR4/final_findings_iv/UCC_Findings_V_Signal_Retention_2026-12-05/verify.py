from pathlib import Path
import hashlib,zipfile,sys
R=Path(__file__).resolve().parent
lines=[x for x in (R/'SHA256SUMS.txt').read_text().splitlines() if x.strip()]
for line in lines:
 h,rel=line.split('  ',1);p=R/rel
 if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise SystemExit('hash mismatch: '+rel)
print(f'{len(lines)}/{len(lines)} release hashes verified')
with zipfile.ZipFile(R/'history/Findings_III_computational_archive.zip') as z:
 bad=z.testzip()
 if bad:raise SystemExit('historical archive CRC failure: '+bad)
print('historical computational archive CRC verified')

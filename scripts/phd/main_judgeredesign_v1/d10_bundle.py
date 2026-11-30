"""9절 묶음: 보고서·표·그림·설정·SHA256SUMS -> /out/delivery/PHD-MAIN-JUDGEREDESIGN-v1_<묶음>_<월일>-<시분>_light.zip. 사용: run.sh d10_bundle.py <가|나|다>"""
import sys, zipfile, hashlib, datetime as dt
from pathlib import Path
b = sys.argv[1]; D = Path('/docs'); C = Path('/cfg'); O = Path('/out/delivery'); O.mkdir(parents=True, exist_ok=True)
ts = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%m%d-%H%M'); z = O/f'PHD-MAIN-JUDGEREDESIGN-v1_{b}_{ts}_light.zip'
sub = {'가': '가', '나': '나', '다': '다'}[b]; files = [D/f'판단재설계_보고_{b}.md', D/'progress.md', D/'issues.md']
for root in [D/'tables'/sub, D/'figures'/sub] + ([D/'tables'/'가', D/'figures'/'가'] if b != '가' else []) + ([D/'full'/'tables'/'다', D/'full'/'figures'/'다'] if b == '다' else []):
    if root.exists(): files += sorted(p for p in root.rglob('*') if p.is_file())
files += sorted(C.glob('judgeredesign_v1*.json')); files = [f for f in dict.fromkeys(files) if f.exists()]
sums = []
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as Z:
    for f in files:
        arc = ('configs/' + f.name) if f.parent == C else str(f.relative_to(D)); Z.write(f, arc); sums.append(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {arc}')
    Z.writestr('SHA256SUMS', '\n'.join(sums) + '\n')
print(z, len(files))

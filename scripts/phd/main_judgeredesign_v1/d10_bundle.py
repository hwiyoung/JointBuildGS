"""9절 묶음: 보고서·표·그림·설정·SHA256SUMS -> /out/delivery/PHD-MAIN-JUDGEREDESIGN-v1_<묶음>_<월일>-<시분>_light.zip. 사용: run.sh d10_bundle.py <가|나|다|라|마|사|아>"""
import sys, zipfile, hashlib, datetime as dt
from pathlib import Path
b = sys.argv[1]; D = Path('/docs'); C = Path('/cfg'); O = Path('/out/delivery'); O.mkdir(parents=True, exist_ok=True)
ts = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%m%d-%H%M'); z = O/f'PHD-MAIN-JUDGEREDESIGN-v1_{b}_{ts}_light.zip'
sub = {'가': '가', '나': '나', '다': '다', '라': '라', '마': '마', '사': '사', '아': '아'}[b]; files = [D/f'판단재설계_보고_{b}.md', D/'progress.md', D/'issues.md']
for root in ([D/'full'/'tables'/sub, D/'full'/'figures'/sub] if b == '아' else [D/'tables'/sub, D/'figures'/sub]) + ([D/'tables'/'가', D/'figures'/'가'] if b != '가' else []) + ([D/'full'/'tables'/'다', D/'full'/'figures'/'다'] if b == '다' else []):
    if b in ('라', '마', '사', '아') and root in (D/'tables'/'가', D/'figures'/'가'): continue
    if root.exists(): files += sorted(p for p in root.rglob('*') if p.is_file())
files += sorted(C.glob('judgeredesign_v1*.json')); files = [f for f in dict.fromkeys(files) if f.exists()]
EX = []   # 결과 폴더의 추가 파일(묶음 안 경로, 원본): 덧붙임 1 국소 표면 표(100 MB 넘으면 열 줄인 판), CloudCompare 명령줄·매개변수
SO = Path('/out/surfaces')/sub
for pr in ('LoD2', 'ALS'):
    full, light = SO/f'surfaces_{pr}.csv.gz', SO/f'surfaces_{pr}_light.csv.gz'
    if full.exists(): EX.append((f'surfaces/{(full if full.stat().st_size <= 100e6 else light).name}', full if full.stat().st_size <= 100e6 else light))
CCD = {'마': Path('/out/cc'), '사': Path('/out/cc2'), '아': Path('/out/cc2_full')}.get(b)   # 덧붙임 2: 사 = /out/cc2, 아 = /out/cc2_full
if CCD is not None:
    for f in sorted(CCD.rglob('*')):
        if f.is_file() and f.name in ('cmd.txt', 'cc_args.txt', 'params.txt', 'cc.log'): EX.append((f'cloudcompare/{f.relative_to(CCD)}', f))
sums = []
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as Z:
    for f in files:
        arc = ('configs/' + f.name) if f.parent == C else str(f.relative_to(D)); Z.write(f, arc); sums.append(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {arc}')
    for arc, f in EX: Z.write(f, arc); sums.append(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {arc}')
    Z.writestr('SHA256SUMS', '\n'.join(sums) + '\n')
print(z, len(files))

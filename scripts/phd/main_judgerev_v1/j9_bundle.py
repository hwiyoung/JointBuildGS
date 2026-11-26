"""묶음: PHD-MAIN-JUDGEREV-v1_사[-n]_<월일>-<시분>_light.zip (보고서, 표 md·csv, 그림 png·json, SHA256SUMS). 사용: run.sh j9_bundle.py <이름 꼬리, 예: 사-1>"""
from jr_common import *
import zipfile, datetime as dt
tag = sys.argv[1]; t = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%m%d-%H%M'); out = Path('/out/delivery'); out.mkdir(parents=True, exist_ok=True)
z = out/f'PHD-MAIN-JUDGEREV-v1_{tag}_{t}_light.zip'; D = Path('/docs'); files = sorted([p for p in D.rglob('*') if p.is_file() and p.suffix in ('.md', '.csv', '.png', '.json')])
sums = '\n'.join(f'{sha(p)}  {p.relative_to(D)}' for p in files) + '\n'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in files: f.write(p, p.relative_to(D))
    f.writestr('SHA256SUMS', sums)
    f.writestr('LARGE_FILES.txt', 'target_surface_<prior>.npz: /artifacts/JointBuildGS/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1/jr/ (크기가 커서 뺌)\n')
jprogress(f'묶음 {z.name} ({len(files)} 파일, {z.stat().st_size/1e6:.1f} MB)'); print(z, z.stat().st_size)

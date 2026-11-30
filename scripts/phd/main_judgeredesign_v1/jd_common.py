"""PHD-MAIN-JUDGEREDESIGN-v1 공통. 학습·렌더·메시 없음, CPU만. scientific_verdict: null.
앞 작업 공통 코드(PHD-MAIN-JUDGEEVAL-v1 common.py: 입력 경로·건물 목록·구역 칸)는 읽어 와 쓰기만 한다(고치지 않음).
경로: 설정 /cfg, 결과 /out/jd(10동) · /out/jd_full(151동), 표 /docs/tables(/docs/full/tables), 그림 /docs/figures(/docs/full/figures).
앞 작업 결과(읽기만): /jr = PHD-MAIN-JUDGEREV-v1 결과 폴더."""
import sys, os, json, time, subprocess
from pathlib import Path
import numpy as np
sys.path.insert(0, '/repo/scripts/phd/main_judgeeval_v1')
import common as EC
EC.C = Path('/evcfg')
from common import now, sha, jsafe, dump, loadz, savez, Timer, inp, WI, buildings, tile_core, PRIORS, PN, SITES  # noqa
JS = os.environ.get('JD_STAGE') or 'ga3'
CFG = Path('/cfg')/'judgeredesign_v1.json'; LOCK = Path('/cfg')/'judgeredesign_v1.lock.json'
OUT = Path('/out'); JD = OUT/('jd' if JS == 'ga3' else f'jd_{JS}'); PMD = OUT/'precision'
TD = Path('/docs/tables' if JS == 'ga3' else f'/docs/{JS}/tables'); FG = Path('/docs/figures' if JS == 'ga3' else f'/docs/{JS}/figures')
for _d in (JD, PMD, TD, FG, OUT/'tmp'): _d.mkdir(parents=True, exist_ok=True)
JRP = Path('/jr/jr')  # 앞 작업 결과 폴더(읽기만): PHD-MAIN-JUDGEREV-v1/jr
KN = {1: '지붕', 2: '벽'}
VERD = {0: '두 자료', 1: 'MVS 점군', 2: '사전 정보'}
DET = {0: '유의한 변화 없음', 1: '유의한 변화 있음', 2: 'MVS 점이 없음', 3: '사전 정보가 없음'}
COLORS = {'두 자료': '#4C72B0', 'MVS 점군': '#DD8452', '사전 정보': '#55A868', '맞음': '#3FC1D9', '틀림': '#A8202E'}
def cfg():
    lock = json.loads(LOCK.read_text()); assert sha(CFG) == lock['config_sha256'], '설정이 잠금 뒤 바뀜'
    return json.loads(CFG.read_text())
def V(c, *path):
    """설정 값 [값, 종류, 출처] 에서 값만."""
    x = c
    for p in path: x = x[p]
    return x[0] if isinstance(x, list) else x
def progress(s):
    with (Path('/docs')/'progress.md').open('a') as f: f.write(f'- {now()}: {s}\n')
def issue(s):
    with (Path('/docs')/'issues.md').open('a') as f: f.write(f'- {now()}: {s}\n')
def write(name, df, note='', sub=''):
    d = TD/sub if sub else TD; d.mkdir(parents=True, exist_ok=True); df.to_csv(d/f'{name}.csv', index=False)
    def fm(x):
        if isinstance(x, (float, np.floating)): return '' if not np.isfinite(x) else f'{x:,.4f}' if abs(x) < 1 else f'{x:,.2f}'
        if isinstance(x, (int, np.integer)) and not isinstance(x, bool): return f'{x:,}'
        return str(x)
    L = ['| ' + ' | '.join(map(str, df.columns)) + ' |', '|' + '---|'*len(df.columns)] + ['| ' + ' | '.join(fm(x) for x in r) + ' |' for r in df.itertuples(index=False)]
    (d/f'{name}.md').write_text((note + '\n\n' if note else '') + '\n'.join(L) + '\n')
# ---- jdtool (C++)
JBIN = OUT/'bin/jdtool'; HERE = Path(__file__).resolve().parent
def build():
    src = HERE/'jdtool.cpp'; j = JBIN.parent/'jdtool.build.json'; JBIN.parent.mkdir(parents=True, exist_ok=True)
    if JBIN.exists() and j.exists() and json.loads(j.read_text())['source_sha256'] == sha(src): return
    tmp = JBIN.with_name(f'jdtool.new{os.getpid()}'); subprocess.run(['g++', '-O3', '-fopenmp', '-std=c++17', '-Wall', str(src), '-o', str(tmp)], check=True); os.replace(tmp, JBIN)
    dump(j, dict(at=now(), source_sha256=sha(src), binary_sha256=sha(JBIN)))
_N = [0]
def jd(mode, pts, cores, covered=None, cell=0.5):
    """cyl: cores (nc,8) c n r h -> (nc,7) n, mean_t, sd_t, mean_xyz, -1 ; covered (N,) uint8 를 주면 원통 안 점을 1 로 고쳐 돌려줌.
       col: cores (nc,13) -> (nc,4). ids: -> (k,2) 짝(원통, 점)."""
    build(); tmp = OUT/'tmp'; _N[0] += 1; tag = f'jd_{os.uname().nodename}_{os.getpid()}_{_N[0]}'
    pf, cf, of, vf = (tmp/f'{tag}.{x}' for x in 'pcov')
    np.ascontiguousarray(pts, '<f8').tofile(pf); np.ascontiguousarray(cores, '<f8').tofile(cf)
    if covered is not None: np.ascontiguousarray(covered, np.uint8).tofile(vf)
    subprocess.run([str(JBIN), mode, str(pf), str(len(pts)), str(cf), str(len(cores)), str(of), str(vf) if covered is not None else '-', str(cell)], check=True,
                   env=dict(os.environ, OMP_NUM_THREADS=os.environ.get('GT_THREADS', '24')))
    if mode == 'ids': out = np.fromfile(of, '<u4').reshape(-1, 2)
    else: out = np.fromfile(of, '<f8').reshape(len(cores), {'cyl': 7, 'col': 4, 'msf': 4}[mode])
    if covered is not None: covered[:] = np.fromfile(vf, np.uint8)
    for f in (pf, cf, of, vf):
        if f.exists(): f.unlink()
    return out
def perp_t1(n):
    a = np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); u = np.cross(a, n); return u/np.linalg.norm(u, axis=1, keepdims=True)
def scope_buildings():
    """범위: 10동(ga3: 실험 지역 건물) 또는 151동(full). 반환 {건물: 행}, {건물: 지역}"""
    B = buildings(JS)
    site = {b: (SITES.get((r.get('experiment_sites') or ['-'])[0], (r.get('experiment_sites') or ['-'])[0]) if JS == 'ga3' else sorted(r['tiles'])[0]) for b, r in B.items()}
    return B, site

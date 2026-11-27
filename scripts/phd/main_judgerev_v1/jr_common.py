"""PHD-MAIN-JUDGEREV-v1 공통. 앞 작업 PHD-MAIN-JUDGEEVAL-v1 코드(/repo/scripts/phd/main_judgeeval_v1)를 읽어 와 쓴다(고치지 않음).
경로: 앞 작업 설정 /evcfg(읽기만), 앞 작업 작업 파일 /out/work/ga3 -> /ev/work/ga3 (읽기만, 기호 연결), 이 작업 결과 /out/jr, 표 /docs/tables, 설정 /cfg.
학습 없음, CPU만. scientific_verdict: null."""
import sys
from pathlib import Path
sys.path.insert(0, '/repo/scripts/phd/main_judgeeval_v1')
import common as EC
EC.C = Path('/evcfg')            # 앞 작업 설정(잠금 확인 그대로)
from common import *             # noqa
import common as EC2
assert EC2.C == Path('/evcfg')
# JR_STAGE: ga3 = 10동(본래, 경로 그대로), full = 151동(앞 작업 판정은 /out/work/full -> ev151, 결과 /out/jr_full, 표·그림 /docs/full/)
JS = os.environ.get('JR_STAGE') or 'ga3'; assert JS == STAGE, ('JR_STAGE 와 GT_STAGE 가 다름', JS, STAGE)
CJ = Path('/cfg'); JR = Path('/out/jr' if JS == 'ga3' else f'/out/jr_{JS}'); TD = Path('/docs/tables' if JS == 'ga3' else f'/docs/{JS}/tables'); FG = Path('/docs/figures' if JS == 'ga3' else f'/docs/{JS}/figures')
for _d in (JR, TD, FG, TD/'사1', TD/'사2', TD/'사4'): _d.mkdir(parents=True, exist_ok=True)
def jcfg():
    lock = json.loads((CJ/'judgerev_v1.lock.json').read_text()); assert sha(CJ/'judgerev_v1.json') == lock['config_sha256'], 'judgerev config changed after lock'
    return json.loads((CJ/'judgerev_v1.json').read_text())
def jprogress(s):
    with (Path('/docs')/'progress.md').open('a') as f: f.write(f'- {now()}: {s}\n')
def jissue(s):
    with (Path('/docs')/'issues.md').open('a') as f: f.write(f'- {now()}: {s}\n')
def write(sub, name, df, note=''):
    d = TD/sub; d.mkdir(parents=True, exist_ok=True); df.to_csv(d/f'{name}.csv', index=False)
    fm = lambda x: '' if (isinstance(x, float) and not np.isfinite(x)) else (f'{x:,.2f}' if isinstance(x, float) else (f'{x:,}' if isinstance(x, (int, np.integer)) and not isinstance(x, bool) else str(x)))
    L = ['| ' + ' | '.join(map(str, df.columns)) + ' |', '|' + '---|'*len(df.columns)] + ['| ' + ' | '.join(fm(x) for x in r) + ' |' for r in df.itertuples(index=False)]
    (d/f'{name}.md').write_text((note + '\n\n' if note else '') + '\n'.join(L) + '\n')
SURVEY = Path('/art/phase-payloads/phd/main_design_realchange_survey_v1/PHD-MAIN-DESIGN-REALCHANGE-SURVEY-v1')
# ---- jrtool (C++)
JBIN = Path('/out/bin/jrtool'); _HERE = Path(__file__).resolve().parent
def build_jr():
    src = _HERE/'jrtool.cpp'; j = JBIN.parent/'jrtool.build.json'; JBIN.parent.mkdir(parents=True, exist_ok=True)
    if JBIN.exists() and j.exists() and json.loads(j.read_text())['source_sha256'] == sha(src): return
    tmp = JBIN.with_name('jrtool.new'); subprocess.run(['g++', '-O3', '-fopenmp', '-std=c++17', '-Wall', str(src), '-o', str(tmp)], check=True); os.replace(tmp, JBIN)
    dump(j, dict(at=now(), source_sha256=sha(src), binary_sha256=sha(JBIN), compiler=subprocess.check_output(['g++', '--version'], text=True).splitlines()[0]))
_CNT = [0]
def jr(mode, pts, cores, attr=None):
    """pts (N,3), cores (nc, k), attr (N, a) or None -> out array. own: (N, 2); acc (nc, 3); comp (nc, 2); cyl (nc, 5)."""
    build_jr(); tmp = Path(os.environ.get('JR_TMP') or '/out/tmp'); tmp.mkdir(parents=True, exist_ok=True); _CNT[0] += 1; tag = f'jr_{os.uname().nodename}_{os.getpid()}_{_CNT[0]}'
    pf, af, cf, of = (tmp/f'{tag}.{x}' for x in ['p', 'a', 'c', 'o'])
    pts = np.ascontiguousarray(pts, '<f8'); np.ascontiguousarray(cores, '<f8').tofile(cf); pts.tofile(pf)
    if attr is not None: np.ascontiguousarray(attr, '<f8').tofile(af)
    subprocess.run([str(JBIN), mode, str(pf), str(len(pts)), str(af) if attr is not None else '-', str(cf), str(len(cores)), str(of)], check=True,
                   env=dict(os.environ, OMP_NUM_THREADS=os.environ.get('GT_THREADS', '24')))
    ow = {'own': 2, 'acc': 3, 'comp': 2, 'cyl': 5}[mode]; n = len(pts) if mode == 'own' else len(cores)
    out = np.fromfile(of, '<f8').reshape(n, ow)
    for f in (pf, af, cf, of):
        if f.exists(): f.unlink()
    return out
# ---- 학습 카메라 중심(JUDGEEVAL g3_prep_cams 의 images.bin 읽기와 같음)
def train_cameras():
    import g3_prep_cams as G3
    IB = G3.images_bin(inp('cameras_sparse')/'images.bin'); names = json.loads(inp('image_split').read_text())['train']
    return np.array([-rotation(IB[n][0]).T@np.array(IB[n][1]) for n in names if n in IB])
TILES = sorted(p.name for p in (WI/'points').iterdir() if p.is_dir())
def tile_bounds(t):
    x0, x1, y0, y1 = tile_core(t); return x0, x1, y0, y1
def load_tile_pts(t, name, margin=0.0):
    """구역 t 의 점(f8)과, margin > 0 이면 이웃 구역 점 가운데 구역 칸에서 margin 안의 점."""
    X = np.load(WI/'points'/t/name).astype(np.float64)
    if margin <= 0: return X, len(X)
    x0, x1, y0, y1 = tile_core(t); ex = [X]; e, n = map(int, t.split('_'))
    for de in (-1, 0, 1):
        for dn in (-1, 0, 1):
            if de == 0 and dn == 0: continue
            tt = f'{e+de}_{n+dn}'
            if tt not in TILES: continue
            Y = np.load(WI/'points'/tt/name, mmap_mode='r'); m = (Y[:, 0] >= x0 - margin) & (Y[:, 0] < x1 + margin) & (Y[:, 1] >= y0 - margin) & (Y[:, 1] < y1 + margin)
            if m.any(): ex.append(np.asarray(Y[m], np.float64))
    return np.concatenate(ex), len(X)
def dtm():
    """1 m 지면 모델(지역 좌표 z): 0.5 m 칸 als_zsum_c2·als_n_c2 를 2 x 2 로 모아 평균, 빈 칸 선형 보간·그 밖 가장 가까운 칸. 반환 (Z, e0, n0, res)."""
    f = Path('/out/jr/dtm_1m.npz')
    if f.exists(): z = loadz(f); return z['Z'], float(z['e0']), float(z['n0']), 1.0
    from scipy.interpolate import griddata
    A = np.load(SURVEY/'s1/rasters_als_mvs_uls.npz'); s = A['als_zsum_c2'].astype(np.float64); n = A['als_n_c2'].astype(np.float64)
    ny, nx = s.shape; s = s[:ny//2*2, :nx//2*2].reshape(ny//2, 2, nx//2, 2).sum((1, 3)); n = n[:ny//2*2, :nx//2*2].reshape(ny//2, 2, nx//2, 2).sum((1, 3))
    Z = np.where(n > 0, s/np.maximum(n, 1), np.nan) - 604.0; yy, xx = np.mgrid[0:Z.shape[0], 0:Z.shape[1]]; ok = np.isfinite(Z)
    Zl = griddata((yy[ok], xx[ok]), Z[ok], (yy, xx), method='linear'); m = ~np.isfinite(Zl)
    if m.any(): Zl[m] = griddata((yy[ok], xx[ok]), Z[ok], (yy[m], xx[m]), method='nearest')
    e0, n0 = 690700.0 - 690953.0, 5335820.0 - 5336071.0
    savez(f, Z=Zl, filled=~ok, e0=e0, n0=n0); return Zl, e0, n0, 1.0
def ground_at(xy, D=None):
    Z, e0, n0, r = D or dtm(); ix = np.clip(np.floor((xy[:, 0] - e0)/r).astype(int), 0, Z.shape[1]-1); iy = np.clip(np.floor((xy[:, 1] - n0)/r).astype(int), 0, Z.shape[0]-1); return Z[iy, ix]
def voxel_pick(X, size):
    """size m 3차원 칸마다 칸 점들의 무게중심에 가장 가까운 점의 번호(칸 차례), 칸 점 수."""
    g = np.floor(X/size).astype(np.int64); g -= g.min(0); dims = g.max(0) + 1; key = (g[:, 0]*dims[1] + g[:, 1])*dims[2] + g[:, 2]; del g
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); del key
    mean = np.stack([np.bincount(inv, weights=X[:, k], minlength=len(uk)) for k in range(3)], 1)/cnt[:, None]
    d2 = ((X - mean[inv])**2).sum(1); o = np.lexsort((d2, inv)); first = o[np.r_[0, np.flatnonzero(np.diff(inv[o])) + 1]]
    return first, cnt
def fuse(starts, owner, N, tag):
    """③(JUDGEEVAL g6_step3·g24 fuse_from1 과 같은 규칙): 시작 점 (영상, 화소) 마다 judgevis fuse -> 주인(0..N-1)마다 일관된 점 수, 시작 점 수."""
    if not len(starts): return np.zeros(N), np.zeros(N), 0
    build_vis(); st = np.asarray(starts, np.int32); key = st[:, 0].astype(np.int64)*(1024*741) + st[:, 1]; uk, inv = np.unique(key, return_inverse=True)
    us = np.c_[(uk // (1024*741)).astype(np.int32), (uk % (1024*741)).astype(np.int32)]; sb = Path('/out/tmp')/f'fz_{tag}.bin'; ob = Path('/out/tmp')/f'fz_{tag}.out'; np.ascontiguousarray(us, '<i4').tofile(sb)
    subprocess.run([str(VBIN), 'fuse', str(VIS/'cams.bin'), str(VIS/'maps.txt'), str(VIS/'overlap.bin'), str(sb), str(len(us)), str(ob)], check=True, env=dict(os.environ, OMP_NUM_THREADS='30'), stderr=subprocess.DEVNULL)
    R = np.fromfile(ob, '<i4').reshape(-1, 3); sb.unlink(); ob.unlink(); cons = (R[inv, 0] == 1).astype(float)
    return np.bincount(owner, weights=cons, minlength=N), np.bincount(owner, minlength=N), len(us)
# ---- 덧붙임 1: 한 M3C2 연산 (①·ⓐ 모두 이 함수만 부름)
SAME_, DIFF_, CMP_NONE, REF_NONE, L_NONE = 0, 1, 2, 3, 4
M3C2_NAMES = {0: '같다', 1: '다르다', 2: '비교 자료 값 없음', 3: '기준 자료 값 없음', 4: '한계 없음'}
def m3c2_position_points(cyl_n, cyl_mean, min_points=4):
    """점 자료의 위치: 원통 안 점들의 평균 법선 거리, 점 4개 미만이면 값 없음(NaN)."""
    return np.where(np.asarray(cyl_n) >= min_points, cyl_mean, np.nan)
def m3c2_position_face(axis_hit_s):
    """면 자료(LoD2 면, 항공 LiDAR 면 = 패치 정사각형)의 위치: 원통 축과 면의 교점까지 법선 거리(점 수 조건 없음), 교점 없으면 NaN."""
    return np.asarray(axis_hit_s, float)
def m3c2(pos_ref, pos_cmp, uM, sP, sW, r):
    """d = 비교 − 기준, L = 1.96(√(u_M² + σ_P² + σ_W²) + |r|). 결과: 0 같다, 1 다르다, 2 비교 값 없음, 3 기준 값 없음, 4 한계 없음."""
    pos_ref, pos_cmp = np.asarray(pos_ref, float), np.asarray(pos_cmp, float); d = pos_cmp - pos_ref
    L = 1.96*(np.sqrt(np.asarray(uM, float)**2 + np.asarray(sP, float)**2 + np.asarray(sW, float)**2) + np.abs(np.asarray(r, float)))
    res = np.full(len(d), L_NONE, np.int8); res[~np.isfinite(pos_cmp)] = CMP_NONE; res[~np.isfinite(pos_ref)] = REF_NONE
    ok = np.isfinite(d) & np.isfinite(L); res[ok] = np.where(np.abs(d[ok]) <= L[ok], SAME_, DIFF_); return d, L, res
JVBIN = Path('/out/bin/jrvis')
def build_jrvis():
    src = _HERE/'jrvis.cpp'; j = JVBIN.parent/'jrvis.build.json'
    if JVBIN.exists() and j.exists() and json.loads(j.read_text())['source_sha256'] == sha(src): return
    tmp = JVBIN.with_name('jrvis.new'); subprocess.run(['g++', '-O3', '-fopenmp', '-std=c++17', str(src), '-o', str(tmp)], check=True, stderr=subprocess.DEVNULL); os.replace(tmp, JVBIN)
    dump(j, dict(at=now(), source_sha256=sha(src), binary_sha256=sha(JVBIN)))
def fuse_flags(starts, tag):
    """시작 점마다 judgevis fuse 결과 (COLMAP 일관됨 0/1, 모인 화소 수, A2 영상 수)."""
    if not len(starts): return np.zeros((0, 3), np.int32)
    build_vis(); st = np.asarray(starts, np.int32); key = st[:, 0].astype(np.int64)*(1024*741) + st[:, 1]; uk, inv = np.unique(key, return_inverse=True)
    us = np.c_[(uk // (1024*741)).astype(np.int32), (uk % (1024*741)).astype(np.int32)]; sb = Path('/out/tmp')/f'ff_{tag}.bin'; ob = Path('/out/tmp')/f'ff_{tag}.out'; np.ascontiguousarray(us, '<i4').tofile(sb)
    subprocess.run([str(VBIN), 'fuse', str(VIS/'cams.bin'), str(VIS/'maps.txt'), str(VIS/'overlap.bin'), str(sb), str(len(us)), str(ob)], check=True, env=dict(os.environ, OMP_NUM_THREADS='30'), stderr=subprocess.DEVNULL)
    R = np.fromfile(ob, '<i4').reshape(-1, 3); sb.unlink(); ob.unlink(); return R[inv]
def step3_new(n_win, cons_win, ratio=0.5, min_pts=4):
    """덧붙임 1 2.1: 창(영상 위치 ±0.15 m) 안 영상 점 4개 이상이어야 셈(아니면 -1 셀 수 없음), 일관된 비율 > ratio 이면 1(영상), 아니면 0."""
    n_win = np.asarray(n_win, float); out = np.full(len(n_win), -1, np.int8); ok = n_win >= min_pts
    out[ok] = (np.asarray(cons_win, float)[ok]/n_win[ok] > ratio).astype(np.int8); return out

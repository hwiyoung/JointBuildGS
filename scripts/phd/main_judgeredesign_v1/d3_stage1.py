"""3절 1단계 변화 탐지(M3C2-PM): 국소 표면마다 거리·검출 한계·탐지 결과, 그리고 '사전 정보가 없음' MVS 표본점. 참값 읽지 않음.
묶음(10동 = 실험 지역 셋, 151동 = 건물의 첫 구역)마다:
  W = 묶음 LoD2·사전 정보 패치 중심에서 XY 7.5 m 안 MVS 점(구역 파일, 솎지 않음)
  원통(핵심점·법선·지름 0.36 m·앞뒤 1 m) -> MVS 점 수·평균·표준편차, 무게중심에 가장 가까운 점(σ_MVS 읽는 자리), 덮인 점 표시
  첫 계산 MVS 점 4개 미만 지붕 -> 앞뒤 H_max 로 다시(W + 원통이 지나는 칸의 점)
  덮임은 묶음 둘레 6.5 m 안 모든 패치(파일 전부, 범위 밖 건물 포함)의 두 계산 원통으로 셈
  사전 정보가 없음 = 묶음 범위 건물 LoD2 패치 중심 XY 5 m 안이고 어느 원통에도 들지 않은 MVS 점 -> 구역마다 0.25 m 칸 표본점(앞 작업 방식)
-> /out/jd/stage1/<prior>__<묶음>.npz. 사용: run.sh d3_stage1.py [prior ...]"""
from jd_common import *
from scipy.spatial import cKDTree
import struct
C = cfg(); M = C['m3c2']; R = M['diameter_m'][0]/2; H1 = M['half_length_first_m'][0]; MINP = M['min_points'][0]
SD = JD/'stage1'; SD.mkdir(parents=True, exist_ok=True)
TILES = sorted(p.name for p in (WI/'points').iterdir() if p.is_dir())
def rotation(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])
def train_cameras():
    sys.path.insert(0, '/repo/scripts/phd/main_judgeeval_v1'); import g3_prep_cams as G3
    IB = G3.images_bin(inp('cameras_sparse')/'images.bin'); names = json.loads(inp('image_split').read_text())['train']
    return np.array([-rotation(IB[n][0]).T@np.array(IB[n][1]) for n in names if n in IB])
def voxel_pick(X, size):
    """앞 작업 jr_common.voxel_pick 과 같음: 칸마다 칸 점 무게중심에 가장 가까운 점."""
    g = np.floor(X/size).astype(np.int64); g -= g.min(0); dims = g.max(0) + 1; key = (g[:, 0]*dims[1] + g[:, 1])*dims[2] + g[:, 2]; del g
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); del key
    mean = np.stack([np.bincount(inv, weights=X[:, k], minlength=len(uk)) for k in range(3)], 1)/cnt[:, None]
    d2 = ((X - mean[inv])**2).sum(1); o = np.lexsort((d2, inv)); first = o[np.r_[0, np.flatnonzero(np.diff(inv[o])) + 1]]
    return first, cnt
def tallest():
    f = JD.parent/'hmax.json'
    if f.exists(): return json.loads(f.read_text())
    sys.path.insert(0, '/repo/scripts/phd/main_judgerev_v1')
    Z = loadz(JRP/'dtm_1m.npz'); e0, n0 = float(Z['e0']), float(Z['n0']); D = Z['Z']
    P = loadz(inp('patches', prior='LoD2'), ['centre', 'kind', 'building']); Bf = buildings('full'); m = np.isin(P['building'], list(Bf)) & (P['kind'] == 1); c = P['centre'][m]
    ix = np.clip(np.floor(c[:, 0] - e0).astype(int), 0, D.shape[1]-1); iy = np.clip(np.floor(c[:, 1] - n0).astype(int), 0, D.shape[0]-1); h = c[:, 2] - D[iy, ix]; k = int(np.argmax(h))
    out = dict(hmax_m=float(h[k]), building=str(P['building'][m][k]), centre=c[k].tolist(), ground_m=float(D[iy[k], ix[k]]), rule=M['second']['height_rule'][0], at=now()); dump(f, out); return out
def groups(B, site):
    g = {}
    for b in sorted(B): g.setdefault(site[b], []).append(b)
    return g
def load_region(tiles, keep_fn):
    """구역 파일에서 keep_fn(X)(bool) 인 점: X(f8), 구역 번호, 구역 안 번호"""
    Xs, Ts, Ls = [], [], []
    for t in tiles:
        Xm = np.load(WI/'points'/t/'mvs_a_xyz.npy', mmap_mode='r')
        for s in range(0, len(Xm), 20_000_000):
            q = np.asarray(Xm[s:s+20_000_000], np.float64); k = keep_fn(q)
            if k.any(): ii = np.flatnonzero(k); Xs.append(q[ii]); Ts.append(np.full(len(ii), TILES.index(t), np.int16)); Ls.append((ii + s).astype(np.int64))
    if not Xs: return np.zeros((0, 3)), np.zeros(0, np.int16), np.zeros(0, np.int64)
    return np.concatenate(Xs), np.concatenate(Ts), np.concatenate(Ls)
def als_normals(cores, shift_of, tiles, D):
    """핵심점(패치 자리) 둘레 반지름 D/2 공 안 항공 LiDAR 점(원래 자리 + 정합 이동)의 주성분 법선. 점 수도 돌려줌."""
    A = np.concatenate([np.load(WI/'points'/t/'als_xyz.npy').astype(np.float64) for t in tiles]); tr = cKDTree(A)
    q = cores - shift_of; nb = tr.query_ball_point(q, D/2, workers=24); N = np.full((len(q), 3), np.nan); cnt = np.array([len(x) for x in nb])
    for i, ids in enumerate(nb):
        if len(ids) >= M['normal']['ALS_normal_min_points'][0]:
            P = A[ids]; P = P - P.mean(0); w, v = np.linalg.eigh(P.T@P); N[i] = v[:, 0]
    return N, cnt, A
def main(priors):
    EC.build(); T = Timer(); B, site = scope_buildings(); Bf = buildings('full'); HM = tallest(); HMAX = HM['hmax_m']; cams = train_cameras(); rec = dict(at=now(), hmax=HM)
    PL = loadz(inp('patches', prior='LoD2'), ['centre', 'building', 'kind']); scopeL = np.isin(PL['building'], list(B))
    for prior in priors:
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m', 'kind', 'building', 'area', 'tile', 'tiles'])
        ptiles = [str(x) for x in P['tiles']]; ph = np.nan_to_num(P['prior_height_m']); core_all = P['centre'] + ph[:, None]*np.nan_to_num(P['normal'])
        shift = np.array([Bf[b]['als_shift_m'] if b in Bf else [0., 0., 0.] for b in P['building']], float) if prior == 'ALS' else np.zeros((len(ph), 3))
        for gname, blds in groups(B, site).items():
            f = SD/f'{prior}__{gname}.npz'
            if f.exists(): continue
            t0 = T.s(); r = dict(prior=prior, group=gname, buildings=blds)
            gL = np.flatnonzero(scopeL & np.isin(PL['building'], blds)); gP = np.flatnonzero(np.isin(P['building'], blds)); cen = np.r_[PL['centre'][gL, :2], P['centre'][gP, :2]]
            ctree = cKDTree(cen); ltree = cKDTree(PL['centre'][gL, :2]); lo = cen.min(0) - 8; hi = cen.max(0) + 8
            tiles = [t for t in TILES if (lambda c: c[0] <= hi[0] and c[1] >= lo[0] and c[2] <= hi[1] and c[3] >= lo[1])(tile_core(t))]
            def keep(q):
                m = (q[:, 0] >= lo[0]) & (q[:, 0] <= hi[0]) & (q[:, 1] >= lo[1]) & (q[:, 1] <= hi[1]); out = np.zeros(len(q), bool)
                if m.any(): d, _ = ctree.query(q[m, :2], distance_upper_bound=7.5, workers=24); out[np.flatnonzero(m)] = np.isfinite(d)
                return out
            W, Wt, Wl = load_region(tiles, keep); r['W_points'] = int(len(W)); r['tiles'] = tiles
            d5, _ = ltree.query(W[:, :2], distance_upper_bound=5.0, workers=24); in5 = np.isfinite(d5)
            # 원통 핵심점: 묶음 둘레 6.5 m 안 모든 패치(파일 전부)
            dc, _ = ctree.query(P['centre'][:, :2], distance_upper_bound=6.5, workers=24); cidx = np.flatnonzero(np.isfinite(dc) & np.isfinite(P['normal']).all(1)); r['cores'] = int(len(cidx))
            nrm = P['normal'][cidx].copy(); als_n = np.full(len(cidx), -1)
            if prior == 'ALS':
                An, an_cnt, A = als_normals(core_all[cidx], shift[cidx], tiles, M['normal']['ALS_normal_scale_D_m'][0]); ok = np.isfinite(An).all(1)
                sg = np.sign(np.einsum('ij,ij->i', An, nrm)); sg[sg == 0] = 1; An = An*sg[:, None]; nrm[ok] = An[ok]; als_n = an_cnt; r['als_normal_fallback_patch_normal'] = int((~ok).sum())
            co = core_all[cidx]; cov = np.zeros(len(W), np.uint8)
            o1 = jd('cyl', W, np.c_[co, nrm, np.full(len(co), R), np.full(len(co), H1)], covered=cov)
            # 두 번째 계산: 첫 계산 4개 미만 지붕
            sec = np.flatnonzero((o1[:, 0] < MINP) & (P['kind'][cidx] == 1)); r['second_cores'] = int(len(sec)); o2 = np.full((len(cidx), 7), np.nan); X2 = W; extra_n = 0
            if len(sec):
                tt = np.linspace(-HMAX, HMAX, int(2*HMAX/0.25) + 1); foot = (co[sec, None, :2] + tt[None, :, None]*nrm[sec, None, :2]).reshape(-1, 2); cells = np.unique(np.floor(foot/0.5).astype(np.int64), axis=0)
                cells = np.unique((cells[:, None, :] + np.array([[a, b] for a in (-1, 0, 1) for b in (-1, 0, 1)])[None]).reshape(-1, 2), axis=0); cset = set(map(tuple, cells.tolist()))
                flo = cells.min(0)*0.5 - 1; fhi = cells.max(0)*0.5 + 1; t2 = [t for t in TILES if (lambda c: c[0] <= fhi[0] and c[1] >= flo[0] and c[2] <= fhi[1] and c[3] >= flo[1])(tile_core(t))]
                ck = cells[:, 0]*(1 << 24) + cells[:, 1]
                def keep2(q):
                    m = (q[:, 0] >= flo[0]) & (q[:, 0] <= fhi[0]) & (q[:, 1] >= flo[1]) & (q[:, 1] <= fhi[1]); out = np.zeros(len(q), bool)
                    if m.any():
                        g = np.floor(q[m, :2]/0.5).astype(np.int64); ii = np.flatnonzero(m); inc = np.isin(g[:, 0]*(1 << 24) + g[:, 1], ck); out[ii[inc]] = True; out[ii[inc]] &= ~keep(q[ii[inc]])
                    return out
                E, Et, El = load_region(t2, keep2); extra_n = len(E); X2 = np.r_[W, E]; cov2 = np.r_[cov, np.zeros(len(E), np.uint8)]
                o2s = jd('cyl', X2, np.c_[co[sec], nrm[sec], np.full(len(sec), R), np.full(len(sec), HMAX)], covered=cov2); o2[sec] = o2s; cov = cov2[:len(W)]
            r['second_extra_points'] = int(extra_n)
            use2 = np.isfinite(o2[:, 0]) & (o2[:, 0] >= MINP); o = np.where(use2[:, None], o2, o1); calc = np.where(o1[:, 0] >= MINP, 1, np.where(use2, 2, 0)).astype(np.int8)
            nearest_pt = np.where(o[:, 6] >= 0, o[:, 6], -1).astype(np.int64); npx = np.full((len(cidx), 3), np.nan); g_ = nearest_pt >= 0; npx[g_] = X2[nearest_pt[g_]]
            # 항공 LiDAR m_사전: 원통 안 점(원래 자리) 평균, 4개 미만이면 면(핵심점)
            mprior = np.zeros(len(cidx)); nA = np.full(len(cidx), -1.); mpsrc = np.zeros(len(cidx), np.int8)
            if prior == 'ALS':
                oa = jd('cyl', A, np.c_[co - shift[cidx], nrm, np.full(len(co), R), np.full(len(co), H1)]); nA = oa[:, 0]; okA = nA >= MINP; mprior[okA] = oa[okA, 1]; mpsrc[okA] = 1
            # 사전 정보가 없음: 범위 5 m 안, 덮이지 않음 -> 구역마다 0.25 m 칸 표본점, 법선(앞 작업 evcols pca 반지름 0.5 m, 10개 이상), 부호 = 영상 카메라 쪽
            cand = in5 & (cov == 0); r['range5_points'] = int(in5.sum()); r['uncovered_points'] = int(cand.sum()); S_ = []
            for ti in np.unique(Wt[cand]):
                t = TILES[ti]; mm = np.flatnonzero(cand & (Wt == ti)); x0, x1, y0, y1 = tile_core(t); Q = W[mm]
                first, cnt = voxel_pick(Q, 0.25); Sx = Q[first]; li = Wl[mm][first]
                pc = EC.run('pca', WI/'points'/t/'mvs_a_xyz.npy', Sx, f'jdpca_{prior}_{gname}_{t}'); ok = pc[:, 0] >= 10; nr = pc[:, 1:4]
                sv = np.asarray(np.load(WI/'points'/t/'mvs_a_view.npy', mmap_mode='r')[li]).astype(np.int64); sgn = np.sign(np.einsum('ij,ij->i', cams[sv] - Sx, nr)); sgn[sgn == 0] = 1; nr = nr*sgn[:, None]
                S_.append(dict(xyz=Sx, normal=nr, ok_normal=ok, tile=np.full(len(Sx), ti, np.int16), local=li, view=sv, voxel_count=cnt))
            S = {k: np.concatenate([s[k] for s in S_]) for k in S_[0]} if S_ else None
            if S is not None:
                g = S['ok_normal']; S = {k: v[g] for k, v in S.items()}; r['new_no_normal'] = int((~g).sum())
                kind = np.where(S['normal'][:, 2] > .5, 1, 2).astype(np.int8); rad = np.where(kind == 1, .075, .125)
                ot = jd('cyl', W, np.c_[S['xyz'], S['normal'], rad, np.full(len(kind), .15)]); S['kind'] = kind; S['target_off'] = ot[:, 1]; S['target_n'] = ot[:, 0]
                _, j = cKDTree(PL['centre'][scopeL, :2]).query(S['xyz'][:, :2]); S['building'] = PL['building'][scopeL][j]
            save = dict(patch=cidx, scope=np.isin(P['building'][cidx], blds), core=co, normal=nrm, als_normal_points=als_n, n1=o1[:, 0], mean1=o1[:, 1], sd1=o1[:, 2], n2=o2[:, 0], mean2=o2[:, 1], sd2=o2[:, 2], calc=calc,
                        n=o[:, 0], m_mvs=o[:, 1], sd=o[:, 2], centroid=o[:, 3:6], nearest_xyz=npx, m_prior=mprior, m_prior_src=mpsrc, als_n=nA)
            if S is not None: save.update({f'new_{k}': v for k, v in S.items()})
            savez(f, **save); r['seconds'] = round(T.s() - t0, 1); rec[f'{prior}|{gname}'] = r; print('G', json.dumps(jsafe(r), ensure_ascii=False), flush=True)
            progress(f"3절 1단계 원통 {PN[prior]} {gname}: 핵심점 {r['cores']:,}, MVS 점 {r['W_points']:,}, 두 번째 계산 {r['second_cores']:,}, 덮이지 않은 점 {r['uncovered_points']:,}, {r['seconds']} s")
    old = json.loads((SD/'records.json').read_text()) if (SD/'records.json').exists() else {}; old.update(jsafe(rec)); dump(SD/'records.json', old)
if __name__ == '__main__': main(sys.argv[1:] or PRIORS)

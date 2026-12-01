"""4절 2단계 MVS 점군 신규 건물 탐지: 다중 스케일 차원성(Brodu·Lague 2012) + 선형 SVM. 참값 읽지 않음(표본도).
대상: '사전 정보가 없음' 표본점(detect_<prior>.npz new_*). 표본: 건물 = 1단계 '두 자료' 국소 표면 원통의 무게중심에 가장 가까운 MVS 점,
건물이 아닌 점 = 항공 LiDAR 분류 2·20 점에서 0.25 m 안이고 0.5 m 안에 분류 6 이 없는 MVS 점(0.25 m 칸 솎음).
특징: 크기 D(지름) 20개(0.25~10 m 로그 간격)마다 둘레 점(MVS 를 D/20 칸으로 솎은 점군, 반지름 D/2) 주성분 고윳값 비율 -> (a, b) = (p1−p2, 2(p2−p3)).
-> /out/jd/stage2_<prior>.npz (new 차례: feat, cls(1 건물·0 아님·-1 셈 못함), conf), 학습 기록 stage2_records.json. 사용: run.sh d4_stage2.py"""
from jd_common import *
from scipy.spatial import cKDTree
import laspy
from sklearn.svm import LinearSVC
from sklearn.model_selection import cross_val_score
import d3_stage1 as D3
C = cfg(); S2 = C['stage2']; SC = S2['scales_diameter_m']
SCALES = np.exp(np.linspace(np.log(0.25), np.log(10.0), SC['count'][0])); MINN = S2['min_neighbours'][0]; CAP = S2['samples']['max_per_class'][0]
WC = json.loads(Path('/repo/configs/phd/main_widen0_v2/widen0_v2.json').read_text())['frame']; SH = np.array(WC['world_shift_xyz_m']); ZB = WC['z_bridge_als_lod2_m']
def laz(lo, hi):
    xs, cs = [], []
    for t in ['690_5335', '690_5336', '691_5335', '691_5336']:
        L = laspy.read(f'/art/phase-payloads/p0-audit/data/raw/als/{t}.laz'); x = np.asarray(L.x) - SH[0]; y = np.asarray(L.y) - SH[1]; m = (x >= lo[0]) & (x <= hi[0]) & (y >= lo[1]) & (y <= hi[1])
        xs.append(np.c_[x[m], y[m], np.asarray(L.z)[m] + ZB - SH[2]]); cs.append(np.asarray(L.classification)[m]); del L
    return np.concatenate(xs), np.concatenate(cs)
def vpick(X, size):
    """D3.voxel_pick 과 같은 결과(같은 연산), 메모리만 줄임: 칸 평균과의 거리를 1,000만 점씩 나눠 셈. 2026-12-01 151동 메모리 초과(EXIT 137) 뒤 고침."""
    g = np.floor(X/size).astype(np.int64); g -= g.min(0); dims = g.max(0) + 1; key = (g[:, 0]*dims[1] + g[:, 1])*dims[2] + g[:, 2]; del g
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); del key; nu = len(uk); del uk
    mean = np.stack([np.bincount(inv, weights=X[:, k], minlength=nu) for k in range(3)], 1)/cnt[:, None]; d2 = np.empty(len(X))
    for s in range(0, len(X), 10_000_000): e = s + 10_000_000; d2[s:e] = ((X[s:e] - mean[inv[s:e]])**2).sum(1)
    del mean; o = np.lexsort((d2, inv)); del d2; first = o[np.r_[0, np.flatnonzero(np.diff(inv[o])) + 1]]
    return first, cnt
def features(Wfull, cores, block=25.0):
    """cores (n,3) -> (n, 2*len(SCALES)) 삼각형 좌표 (a, b) = (p1−p2, 2(p2−p3)), 둘레 점 수 (n, len). 크기마다 D/20 칸으로 솎은 점군(jdtool msf, 칸 = 반지름).
    2026-12-01 151동 메모리 초과 뒤: 핵심점을 25 m 블록으로 나눠, 블록마다 핵심점 범위 ± (D/2 + 칸) 을 덮는 칸들(칸 경계 정수 비교)의 점만 솎음.
    칸은 절대 좌표 floor(X/칸)이라 칸마다 고르는 점이 전체 솎음과 같고, 반지름 D/2 안 대표점은 모두 들어감(전체 계산과 같음, features_full 과 대조 시험)."""
    F = np.full((len(cores), 2*len(SCALES)), np.nan); NN = np.zeros((len(cores), len(SCALES)), np.int32)
    bw = np.floor(Wfull[:, :2]/block).astype(np.int64); bk = bw[:, 0]*(1 << 24) + bw[:, 1]; del bw; order = np.argsort(bk, kind='stable'); bks = bk[order]; del bk
    bc = np.floor(cores[:, :2]/block).astype(np.int64); cblocks = np.unique(bc, axis=0)
    for si, D in enumerate(SCALES):
        vs = max(D/20, 0.0125); r = D/2; ncloud = 0
        for bx, by in cblocks:
            ci = np.flatnonzero((bc[:, 0] == bx) & (bc[:, 1] == by)); parts = []
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    k = (bx + dx)*(1 << 24) + (by + dy); a, b = np.searchsorted(bks, [k, k + 1]); parts.append(order[a:b])
            ii = np.sort(np.concatenate(parts)); Wb = Wfull[ii]; cmin = np.floor((cores[ci, :2].min(0) - r)/vs) - 1; cmax = np.floor((cores[ci, :2].max(0) + r)/vs) + 1
            g = np.floor(Wb[:, :2]/vs); Wb = Wb[((g >= cmin) & (g <= cmax)).all(1)]; del g, ii
            if not len(Wb): continue
            first, _ = vpick(Wb, vs); X = Wb[first]; ncloud += len(X); del Wb, first
            o = jd('msf', X, np.c_[cores[ci], np.full(len(ci), r)], cell=max(r, 0.1)); NN[ci, si] = o[:, 0]; ok = o[:, 0] >= MINN; cc = ci[ok]
            F[cc, 2*si] = o[ok, 1] - o[ok, 2]; F[cc, 2*si + 1] = 2*(o[ok, 2] - o[ok, 3])
        print('SCALE', round(D, 3), 'cloud(blocks sum)', ncloud, 'median nb', int(np.median(NN[:, si])), flush=True)
    return F, NN
def features_full(Wfull, cores):
    """옛 계산(전체 한 번에) — 대조 시험용."""
    F = np.full((len(cores), 2*len(SCALES)), np.nan); NN = np.zeros((len(cores), len(SCALES)), np.int32)
    for si, D in enumerate(SCALES):
        vs = max(D/20, 0.0125); first, _ = vpick(Wfull, vs); X = Wfull[first]; del first
        o = jd('msf', X, np.c_[cores, np.full(len(cores), D/2)], cell=max(D/2, 0.1)); NN[:, si] = o[:, 0]; ok = o[:, 0] >= MINN
        F[ok, 2*si] = o[ok, 1] - o[ok, 2]; F[ok, 2*si + 1] = 2*(o[ok, 2] - o[ok, 3])
    return F, NN
def main():
    T = Timer(); B, site = scope_buildings(); rng = np.random.default_rng(V(C, 'precision_map', 'seed')); rec = {}
    DZ = {p: loadz(JD/f'detect_{p}.npz') for p in PRIORS}; groups = sorted(set(DZ['LoD2']['group'].tolist())); per = int(np.ceil(CAP/len(groups)))
    TR = {p: {'X': [], 'y': []} for p in PRIORS}; NF = {p: np.full((len(DZ[p]['new_xyz']), 2*len(SCALES)), np.nan) for p in PRIORS}; NN_ = {p: np.zeros((len(DZ[p]['new_xyz']), len(SCALES)), np.int32) for p in PRIORS}
    PL = loadz(inp('patches', prior='LoD2'), ['centre', 'building']); PA = loadz(inp('patches', prior='ALS'), ['centre', 'building'])
    GD = JD/'stage2_groups'; GD.mkdir(parents=True, exist_ok=True)
    for gname in groups:
        gf = GD/f'{gname}.npz'
        if gf.exists():   # 구역 중간 저장에서 되살림. 무작위 추출은 같은 크기로 다시 불러 rng 차례를 맞춤(결과 같음)
            z = loadz(gf); gr = json.loads(str(z['rec'])); nall = int(z['nall'])
            if nall > per: rng.choice(nall, per, replace=False)
            for p in PRIORS:
                ball = gr[f'{p}|{gname}|samples']['building_all']
                if ball > per: rng.choice(ball, per, replace=False)
            rec.update(gr); F = z['F']; NN = z['NN']; nXn = int(z['nXn'])
            for p in PRIORS:
                o0, nb_ = int(z[f'o0|{p}']), int(z[f'nb|{p}']); mn = z[f'mn|{p}']; TR[p]['X'] += [F[o0:o0 + nb_], F[:nXn]]; TR[p]['y'] += [np.ones(nb_, np.int8), np.zeros(nXn, np.int8)]
                NF[p][mn] = F[o0 + nb_:o0 + nb_ + len(mn)]; NN_[p][mn] = NN[o0 + nb_:o0 + nb_ + len(mn)]
            print('G2 되살림', gname, flush=True); continue
        t0 = T.s(); blds = sorted(set(DZ['LoD2']['building'][DZ['LoD2']['group'] == gname].tolist()))
        cen = np.r_[PL['centre'][np.isin(PL['building'], blds), :2], PA['centre'][np.isin(PA['building'], blds), :2]]; ct = cKDTree(cen); lo = cen.min(0) - 8; hi = cen.max(0) + 8
        tiles = [t for t in D3.TILES if (lambda c: c[0] <= hi[0] and c[1] >= lo[0] and c[2] <= hi[1] and c[3] >= lo[1])(tile_core(t))]
        def keep(q):
            m = (q[:, 0] >= lo[0]) & (q[:, 0] <= hi[0]) & (q[:, 1] >= lo[1]) & (q[:, 1] <= hi[1]); out = np.zeros(len(q), bool)
            if m.any(): d, _ = ct.query(q[m, :2], distance_upper_bound=7.5, workers=24); out[np.flatnonzero(m)] = np.isfinite(d)
            return out
        W, _, _ = D3.load_region(tiles, keep)
        # 건물이 아닌 점(두 사전 정보 같음): 항공 LiDAR 2·20 점 0.25 m 안, 6 은 0.5 m 안에 없음, 0.25 m 칸 솎음
        A, ac = laz(lo, hi); fW, _ = vpick(W, 0.25); Ws = W[fW]; del fW
        d1, _ = cKDTree(A[np.isin(ac, [2, 20])]).query(Ws, distance_upper_bound=.25, workers=24); ok = np.isfinite(d1)
        if (ac == 6).any(): d2, _ = cKDTree(A[ac == 6]).query(Ws, distance_upper_bound=.5, workers=24); ok &= ~np.isfinite(d2)
        Xn = Ws[ok]; nall = len(Xn); del Ws, d1, A
        if len(Xn) > per: Xn = Xn[np.sort(rng.choice(len(Xn), per, replace=False))]
        parts = [Xn]; idx = {}; off = len(Xn)
        for p in PRIORS:
            Dz = DZ[p]; mg = (Dz['group'] == gname) & (Dz['detect'] == 0) & np.isfinite(Dz['nearest_xyz']).all(1); Xb = Dz['nearest_xyz'][mg]; ball = len(Xb)
            if len(Xb) > per: Xb = Xb[np.sort(rng.choice(len(Xb), per, replace=False))]
            mn = np.flatnonzero(Dz['new_group'] == gname); parts += [Xb, Dz['new_xyz'][mn]]; idx[p] = (off, len(Xb), mn); off += len(Xb) + len(mn)
            rec[f'{p}|{gname}|samples'] = dict(building_used=int(len(Xb)), building_all=int(ball), non_building_used=int(len(Xn)), non_building_all=int(nall), new=int(len(mn)))
        rec[f'als_classes|{gname}'] = {int(k): int(v) for k, v in zip(*np.unique(ac, return_counts=True))}
        F, NN = features(W, np.concatenate(parts)); del W
        import resource; print('RSS_GB', round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6, 1), flush=True)
        for p in PRIORS:
            o0, nb_, mn = idx[p]; TR[p]['X'] += [F[o0:o0 + nb_], F[:len(Xn)]]; TR[p]['y'] += [np.ones(nb_, np.int8), np.zeros(len(Xn), np.int8)]
            NF[p][mn] = F[o0 + nb_:o0 + nb_ + len(mn)]; NN_[p][mn] = NN[o0 + nb_:o0 + nb_ + len(mn)]
        gr = {k: v for k, v in rec.items() if gname in k}
        savez(gf, F=F, NN=NN, nXn=len(Xn), nall=nall, rec=json.dumps(jsafe(gr), ensure_ascii=False), **{f'o0|{p}': idx[p][0] for p in PRIORS}, **{f'nb|{p}': idx[p][1] for p in PRIORS}, **{f'mn|{p}': idx[p][2] for p in PRIORS})
        print('G2', gname, gr, round(T.s() - t0), flush=True)
    for p in PRIORS:
        X = np.concatenate(TR[p]['X']); y = np.concatenate(TR[p]['y']); ok = np.isfinite(X).all(1); X = X[ok]; y = y[ok]; newF = NF[p]
        clf = LinearSVC(class_weight='balanced', C=1.0, max_iter=20000, random_state=0); cv = cross_val_score(clf, X, y, cv=5).tolist(); clf.fit(X, y)
        okn = np.isfinite(newF).all(1); conf = np.full(len(newF), np.nan); cls = np.full(len(newF), -1, np.int8)
        if okn.any(): conf[okn] = clf.decision_function(newF[okn]); cls[okn] = (conf[okn] > 0).astype(np.int8)
        savez(JD/f'stage2_{p}.npz', feat=newF.astype(np.float32), nn=NN_[p], cls=cls, conf=conf, scales=SCALES, coef=clf.coef_, intercept=clf.intercept_, train_X=X.astype(np.float32), train_y=y)
        rec[p] = dict(train_building=int((y == 1).sum()), train_non_building=int((y == 0).sum()), train_dropped_nan=int((~ok).sum()), cv_accuracy=cv, new=int(len(newF)), new_building=int((cls == 1).sum()), new_non_building=int((cls == 0).sum()), new_not_computed=int((cls == -1).sum()))
        print('S2', p, rec[p], flush=True)
    dump(JD/'stage2_records.json', dict(at=now(), scales_m=SCALES.tolist(), **jsafe(rec))); progress(f'4절 2단계 끝: {json.dumps({p: jsafe(rec[p]) for p in PRIORS}, ensure_ascii=False)[:500]}, {T.s():.0f} s')
if __name__ == '__main__': main()

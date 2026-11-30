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
def features(Wfull, cores):
    """cores (n,3) -> (n, 2*len(SCALES)), 둘레 점 수 (n, len)"""
    F = np.full((len(cores), 2*len(SCALES)), np.nan); NN = np.zeros((len(cores), len(SCALES)), np.int32)
    for si, D in enumerate(SCALES):
        vs = max(D/20, 0.0125); first, _ = D3.voxel_pick(Wfull, vs); X = Wfull[first]; tr = cKDTree(X)
        for s in range(0, len(cores), 20000):
            q = cores[s:s+20000]; nb = tr.query_ball_point(q, D/2, workers=24); cnt = np.array([len(x) for x in nb]); NN[s:s+len(q), si] = cnt
            ids = np.concatenate([np.asarray(x, np.int64) for x in nb]) if cnt.sum() else np.zeros(0, np.int64); own = np.repeat(np.arange(len(q)), cnt)
            if not len(ids): continue
            Pn = X[ids]; mu = np.stack([np.bincount(own, Pn[:, k], len(q)) for k in range(3)], 1)/np.maximum(cnt, 1)[:, None]; Dv = Pn - mu[own]
            Cv = np.zeros((len(q), 3, 3))
            for a in range(3):
                for b in range(a, 3): Cv[:, a, b] = Cv[:, b, a] = np.bincount(own, Dv[:, a]*Dv[:, b], len(q))
            ok = cnt >= MINN; w = np.linalg.eigvalsh(Cv[ok])[:, ::-1]; w = np.maximum(w, 0); p = w/np.maximum(w.sum(1, keepdims=True), 1e-30)
            F[s:s+len(q), 2*si][ok] = p[:, 0] - p[:, 1]; F[s:s+len(q), 2*si + 1][ok] = 2*(p[:, 1] - p[:, 2])
        print('SCALE', round(D, 3), 'cloud', len(X), 'median nb', int(np.median(NN[:, si])), flush=True)
    return F, NN
def main():
    T = Timer(); B, site = scope_buildings(); rng = np.random.default_rng(V(C, 'precision_map', 'seed')); rec = {}
    for prior in PRIORS:
        Dz = loadz(JD/f'detect_{prior}.npz'); groups = sorted(set(Dz['group'].tolist())); feats = {}; train = {'X': [], 'y': [], 'grp': []}; newF = np.full((len(Dz.get('new_xyz', [])), 2*len(SCALES)), np.nan); newNN = np.zeros((len(newF), len(SCALES)), np.int32)
        for gname in groups:
            t0 = T.s(); blds = sorted(set(Dz['building'][Dz['group'] == gname].tolist()))
            PL = loadz(inp('patches', prior='LoD2'), ['centre', 'building']); gL = np.isin(PL['building'], blds); P2 = loadz(inp('patches', prior=prior), ['centre', 'building']); gP = np.isin(P2['building'], blds)
            cen = np.r_[PL['centre'][gL, :2], P2['centre'][gP, :2]]; ct = cKDTree(cen); lo = cen.min(0) - 8; hi = cen.max(0) + 8
            tiles = [t for t in D3.TILES if (lambda c: c[0] <= hi[0] and c[1] >= lo[0] and c[2] <= hi[1] and c[3] >= lo[1])(tile_core(t))]
            def keep(q):
                m = (q[:, 0] >= lo[0]) & (q[:, 0] <= hi[0]) & (q[:, 1] >= lo[1]) & (q[:, 1] <= hi[1]); out = np.zeros(len(q), bool)
                if m.any(): d, _ = ct.query(q[m, :2], distance_upper_bound=7.5, workers=24); out[np.flatnonzero(m)] = np.isfinite(d)
                return out
            W, _, _ = D3.load_region(tiles, keep)
            # 표본: 건물 = '두 자료' 국소 표면의 무게중심에 가장 가까운 MVS 점
            mg = (Dz['group'] == gname) & (Dz['detect'] == 0) & np.isfinite(Dz['nearest_xyz']).all(1); Xb = Dz['nearest_xyz'][mg]
            # 건물이 아닌 점 = 항공 LiDAR 2·20 근처, 6 없음
            A, ac = laz(lo, hi); fW, _ = D3.voxel_pick(W, 0.25); Ws = W[fW]
            t_ng = cKDTree(A[np.isin(ac, [2, 20])]); t_b = cKDTree(A[ac == 6]) if (ac == 6).any() else None
            d1, _ = t_ng.query(Ws, distance_upper_bound=.25, workers=24); ok = np.isfinite(d1)
            if t_b is not None: d2, _ = t_b.query(Ws, distance_upper_bound=.5, workers=24); ok &= ~np.isfinite(d2)
            Xn = Ws[ok]; per = int(np.ceil(CAP/len(groups)))   # 부류마다 최대 CAP: 묶음마다 CAP/묶음 수까지 무작위로 미리 고름(특징 셈 줄임)
            if len(Xb) > per: Xb = Xb[np.sort(rng.choice(len(Xb), per, replace=False))]
            if len(Xn) > per: Xn = Xn[np.sort(rng.choice(len(Xn), per, replace=False))]
            rec[f'{prior}|{gname}|samples'] = dict(building_used=int(len(Xb)), building_all=int(mg.sum()), non_building_used=int(len(Xn)), non_building_all=int(ok.sum()), als_points=int(len(A)), als_classes={int(k): int(v) for k, v in zip(*np.unique(ac, return_counts=True))})
            mn = Dz['new_group'] == gname if 'new_group' in Dz else np.zeros(0, bool); cores = np.r_[Xb, Xn, Dz['new_xyz'][mn]] if len(newF) else np.r_[Xb, Xn]
            F, NN = features(W, cores); nb_, nn_ = len(Xb), len(Xn)
            train['X'] += [F[:nb_], F[nb_:nb_ + nn_]]; train['y'] += [np.ones(nb_, np.int8), np.zeros(nn_, np.int8)]; train['grp'] += [np.full(nb_ + nn_, gname)]
            if len(newF): newF[mn] = F[nb_ + nn_:]; newNN[mn] = NN[nb_ + nn_:]
            print('G2', prior, gname, rec[f'{prior}|{gname}|samples'], round(T.s() - t0), flush=True); del W
        X = np.concatenate(train['X']); y = np.concatenate(train['y']); ok = np.isfinite(X).all(1); X = X[ok]; y = y[ok]
        for c_ in (0, 1):   # 부류마다 최대 CAP(무작위)
            ii = np.flatnonzero(y == c_)
            if len(ii) > CAP: drop = rng.choice(ii, len(ii) - CAP, replace=False); keepm = np.ones(len(y), bool); keepm[drop] = False; X = X[keepm]; y = y[keepm]
        clf = LinearSVC(class_weight='balanced', C=1.0, max_iter=20000, random_state=0); cv = cross_val_score(clf, X, y, cv=5).tolist(); clf.fit(X, y)
        okn = np.isfinite(newF).all(1); conf = np.full(len(newF), np.nan); cls = np.full(len(newF), -1, np.int8)
        if okn.any(): conf[okn] = clf.decision_function(newF[okn]); cls[okn] = (conf[okn] > 0).astype(np.int8)
        savez(JD/f'stage2_{prior}.npz', feat=newF.astype(np.float32), nn=newNN, cls=cls, conf=conf, scales=SCALES, coef=clf.coef_, intercept=clf.intercept_, train_X=X.astype(np.float32), train_y=y)
        rec[prior] = dict(train_building=int((y == 1).sum()), train_non_building=int((y == 0).sum()), cv_accuracy=cv, new=int(len(newF)), new_building=int((cls == 1).sum()), new_non_building=int((cls == 0).sum()), new_not_computed=int((cls == -1).sum()))
        print('S2', prior, rec[prior], flush=True)
    dump(JD/'stage2_records.json', dict(at=now(), scales_m=SCALES.tolist(), **jsafe(rec))); progress(f'4절 2단계 끝: {json.dumps({p: jsafe(rec[p]) for p in PRIORS}, ensure_ascii=False)[:500]}, {T.s():.0f} s')
if __name__ == '__main__': main()

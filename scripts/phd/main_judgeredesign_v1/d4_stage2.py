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
    """cores (n,3) -> (n, 2*len(SCALES)) 삼각형 좌표 (a, b) = (p1−p2, 2(p2−p3)), 둘레 점 수 (n, len). 크기마다 D/20 칸으로 솎은 점군(jdtool msf, 칸 = 반지름)."""
    F = np.full((len(cores), 2*len(SCALES)), np.nan); NN = np.zeros((len(cores), len(SCALES)), np.int32)
    for si, D in enumerate(SCALES):
        vs = max(D/20, 0.0125); first, _ = D3.voxel_pick(Wfull, vs); X = Wfull[first]
        o = jd('msf', X, np.c_[cores, np.full(len(cores), D/2)], cell=max(D/2, 0.1)); NN[:, si] = o[:, 0]; ok = o[:, 0] >= MINN
        F[ok, 2*si] = o[ok, 1] - o[ok, 2]; F[ok, 2*si + 1] = 2*(o[ok, 2] - o[ok, 3])
        print('SCALE', round(D, 3), 'cloud', len(X), 'median nb', int(np.median(NN[:, si])), flush=True)
    return F, NN
def main():
    T = Timer(); B, site = scope_buildings(); rng = np.random.default_rng(V(C, 'precision_map', 'seed')); rec = {}
    DZ = {p: loadz(JD/f'detect_{p}.npz') for p in PRIORS}; groups = sorted(set(DZ['LoD2']['group'].tolist())); per = int(np.ceil(CAP/len(groups)))
    TR = {p: {'X': [], 'y': []} for p in PRIORS}; NF = {p: np.full((len(DZ[p]['new_xyz']), 2*len(SCALES)), np.nan) for p in PRIORS}; NN_ = {p: np.zeros((len(DZ[p]['new_xyz']), len(SCALES)), np.int32) for p in PRIORS}
    PL = loadz(inp('patches', prior='LoD2'), ['centre', 'building']); PA = loadz(inp('patches', prior='ALS'), ['centre', 'building'])
    for gname in groups:
        t0 = T.s(); blds = sorted(set(DZ['LoD2']['building'][DZ['LoD2']['group'] == gname].tolist()))
        cen = np.r_[PL['centre'][np.isin(PL['building'], blds), :2], PA['centre'][np.isin(PA['building'], blds), :2]]; ct = cKDTree(cen); lo = cen.min(0) - 8; hi = cen.max(0) + 8
        tiles = [t for t in D3.TILES if (lambda c: c[0] <= hi[0] and c[1] >= lo[0] and c[2] <= hi[1] and c[3] >= lo[1])(tile_core(t))]
        def keep(q):
            m = (q[:, 0] >= lo[0]) & (q[:, 0] <= hi[0]) & (q[:, 1] >= lo[1]) & (q[:, 1] <= hi[1]); out = np.zeros(len(q), bool)
            if m.any(): d, _ = ct.query(q[m, :2], distance_upper_bound=7.5, workers=24); out[np.flatnonzero(m)] = np.isfinite(d)
            return out
        W, _, _ = D3.load_region(tiles, keep)
        # 건물이 아닌 점(두 사전 정보 같음): 항공 LiDAR 2·20 점 0.25 m 안, 6 은 0.5 m 안에 없음, 0.25 m 칸 솎음
        A, ac = laz(lo, hi); fW, _ = D3.voxel_pick(W, 0.25); Ws = W[fW]
        d1, _ = cKDTree(A[np.isin(ac, [2, 20])]).query(Ws, distance_upper_bound=.25, workers=24); ok = np.isfinite(d1)
        if (ac == 6).any(): d2, _ = cKDTree(A[ac == 6]).query(Ws, distance_upper_bound=.5, workers=24); ok &= ~np.isfinite(d2)
        Xn = Ws[ok]; nall = len(Xn)
        if len(Xn) > per: Xn = Xn[np.sort(rng.choice(len(Xn), per, replace=False))]
        parts = [Xn]; idx = {}; off = len(Xn)
        for p in PRIORS:
            Dz = DZ[p]; mg = (Dz['group'] == gname) & (Dz['detect'] == 0) & np.isfinite(Dz['nearest_xyz']).all(1); Xb = Dz['nearest_xyz'][mg]; ball = len(Xb)
            if len(Xb) > per: Xb = Xb[np.sort(rng.choice(len(Xb), per, replace=False))]
            mn = np.flatnonzero(Dz['new_group'] == gname); parts += [Xb, Dz['new_xyz'][mn]]; idx[p] = (off, len(Xb), mn); off += len(Xb) + len(mn)
            rec[f'{p}|{gname}|samples'] = dict(building_used=int(len(Xb)), building_all=int(ball), non_building_used=int(len(Xn)), non_building_all=int(nall), new=int(len(mn)))
        rec[f'als_classes|{gname}'] = {int(k): int(v) for k, v in zip(*np.unique(ac, return_counts=True))}
        F, NN = features(W, np.concatenate(parts))
        for p in PRIORS:
            o0, nb_, mn = idx[p]; TR[p]['X'] += [F[o0:o0 + nb_], F[:len(Xn)]]; TR[p]['y'] += [np.ones(nb_, np.int8), np.zeros(len(Xn), np.int8)]
            NF[p][mn] = F[o0 + nb_:o0 + nb_ + len(mn)]; NN_[p][mn] = NN[o0 + nb_:o0 + nb_ + len(mn)]
        print('G2', gname, {k: v for k, v in rec.items() if gname in k}, round(T.s() - t0), flush=True); del W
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

"""1절: 새 면 사례 건물 찾기(참값은 여기와 3절 채점에만). 구역(24)마다
  참값 점(gt_xyz) 법선 = AXES71 규칙(Open3D 공분산, 반지름 0.5 m, 10점 미만은 가까운 10점; 이웃 구역 1 m 덧붙여 셈), 평면 잔차 = √최소 고윳값,
  부호 = |위 성분| > 0.5 이면 위, 아니면 가장 가까운 학습 카메라 쪽; 땅 위 높이(1 m 지면 모델); 건물(151동 LoD2 패치 중심 XY 5 m 안 가장 가까운 것);
  사전 정보마다 그 점이 드는 패치 기둥(0.25 m 칸, 지붕 ±10 / 벽 ±5 m, 기준 = 중심 + 사전 정보 높이 x 법선) 가운데 |t| 가장 작은 패치.
-> /out/jr/gt/<구역>.npz (3절에서도 씀), 표 t1_cases_<prior>, 그림 fig1_cases_<prior>.
사용: run.sh j1_cases.py"""
from jr_common import *
import pandas as pd
from scipy.spatial import cKDTree
J = jcfg(); E = J['evaluation']; GD = JR/'gt'; GD.mkdir(parents=True, exist_ok=True)
def normals(X):
    import open3d as o3d
    pc = o3d.geometry.PointCloud(); pc.points = o3d.utility.Vector3dVector(X)
    Cv = np.asarray(o3d.geometry.PointCloud.estimate_point_covariances(pc, o3d.geometry.KDTreeSearchParamRadius(0.5)))
    cnt = cKDTree(X).query_ball_point(X, 0.5, workers=int(os.environ.get('GT_THREADS', '24')), return_length=True); few = cnt < 10
    if few.any(): Ck = np.asarray(o3d.geometry.PointCloud.estimate_point_covariances(pc, o3d.geometry.KDTreeSearchParamKNN(10))); Cv[few] = Ck[few]; del Ck
    N = np.zeros((len(X), 3)); res = np.zeros(len(X))
    for b in range(0, len(X), 2_000_000):
        w, v = np.linalg.eigh(Cv[b:b+2_000_000]); N[b:b+2_000_000] = v[:, :, 0]; res[b:b+2_000_000] = np.sqrt(np.clip(w[:, 0], 0, None))
    return N, res, cnt
def main():
    T = Timer(); Bf = buildings('full'); B10 = buildings('ga3'); cams = train_cameras(); ct = cKDTree(cams); D_ = dtm()
    P = {p: loadz(inp('patches', prior=p), ['centre', 'normal', 'tangent1', 'prior_height_m', 'kind', 'building', 'place']) for p in PRIORS}
    insc = {p: np.isin(P[p]['building'], list(Bf)) & np.isfinite(P[p]['prior_height_m']) & np.isfinite(P[p]['normal']).all(1) for p in PRIORS}
    bl = sorted(Bf); bpos = {b: i for i, b in enumerate(bl)}; lm = np.flatnonzero(np.isin(P['LoD2']['building'], list(Bf)))
    ltree = cKDTree(P['LoD2']['centre'][lm, :2]); lb = np.array([bpos[b] for b in P['LoD2']['building'][lm]], np.int16)
    base = {p: P[p]['centre'] + np.nan_to_num(P[p]['prior_height_m'])[:, None]*np.nan_to_num(P[p]['normal']) for p in PRIORS}
    rec = []
    for t in TILES:
        f = GD/f'{t}.npz'
        if f.exists(): continue
        t0 = T.s(); X, nC = load_tile_pts(t, 'gt_xyz.npy', 1.0)
        if nC == 0: jissue(f'1절: 구역 {t} 참값 점 0개, 건너뜀'); continue
        keep, _ = voxel_pick(X, 0.05); keep = np.sort(keep); X = X[keep]; core = keep < nC; nraw = nC; del keep
        N, res, cnt = normals(X); X, N, res, cnt = X[core], N[core], res[core], cnt[core]; nC = len(X)
        up = np.abs(N[:, 2]) > 0.5; s = np.where(up, np.sign(N[:, 2]), 0.); _, ci = ct.query(X[~up]); s[~up] = np.sign(np.einsum('ij,ij->i', cams[ci] - X[~up], N[~up])); s[s == 0] = 1; N = N*s[:, None]
        hag = X[:, 2] - ground_at(X[:, :2], D_); d, j = ltree.query(X[:, :2], distance_upper_bound=5.0); bi = np.where(np.isfinite(d), lb[np.minimum(j, len(lb)-1)], -1).astype(np.int16)
        out = dict(xyz=X.astype(np.float32), normal=N.astype(np.float32), resid=res.astype(np.float32), n05=cnt.astype(np.int32), hag=hag.astype(np.float32), bidx=bi)
        x0, x1, y0, y1 = tile_core(t)
        for p in PRIORS:
            c = P[p]['centre']; m = np.flatnonzero(insc[p] & (c[:, 0] >= x0 - 10.5) & (c[:, 0] < x1 + 10.5) & (c[:, 1] >= y0 - 10.5) & (c[:, 1] < y1 + 10.5))
            H = np.where(P[p]['kind'][m] == 2, 5., 10.); cores = np.c_[base[p][m], P[p]['normal'][m], P[p]['tangent1'][m], np.full(len(m), .125), H]
            o = jr('own', X, cores); own = np.where(o[:, 0] >= 0, m[np.maximum(o[:, 0], 0).astype(np.int64)], -1); out[f'own_{p}'] = own.astype(np.int64); out[f't_{p}'] = o[:, 1].astype(np.float32)
        savez(f, **out); rec.append(dict(tile=t, raw_points=int(nraw), points=int(nC), building_v1=int(((hag >= 2.5) & (res <= .10) & (bi >= 0)).sum()), seconds=round(T.s() - t0, 1))); print('GT', rec[-1], flush=True)
    if rec: jprogress(f'1절 참값 점 준비: 구역 {len(rec)}, {T.s():.0f} s')
    # 넓이
    rows = {p: {} for p in PRIORS}; pts = {p: {} for p in PRIORS}; allb = {}
    for t in TILES:
        if not (GD/f'{t}.npz').exists(): continue
        z = loadz(GD/f'{t}.npz'); bpt = (z['hag'] >= 2.5) & (z['resid'] <= .10) & (z['bidx'] >= 0); X = z['xyz'].astype(np.float64); roof = z['normal'][:, 2] > 0.5
        for b in np.unique(z['bidx'][bpt]):
            mb = bpt & (z['bidx'] == b); allb.setdefault(int(b), []).append(X[mb][::4])
            for p in PRIORS:
                u = mb & (z[f'own_{p}'] < 0)
                if u.any(): pts[p].setdefault(int(b), []).append(np.c_[X[u], roof[u]])
    vox = lambda A: len(np.unique(np.floor(A/0.25).astype(np.int64), axis=0))*0.0625 if len(A) else 0.
    out_rows = []
    for p in PRIORS:
        for b, L in pts[p].items():
            A = np.concatenate(L); bn = bl[b]; r = Bf[bn]
            out_rows.append(dict(prior=PN[p], building=bn, site=','.join(SITES.get(s, s) for s in r.get('experiment_sites', [])) or '-', search_region=r.get('search_region', '-'), in_10=bn in B10,
                                 uncovered_m2=vox(A[:, :3]), roof_m2=vox(A[A[:, 3] > 0, :3]), wall_m2=vox(A[A[:, 3] == 0, :3]), building_points_m2=vox(np.concatenate(allb[b])) if b in allb else 0.))
    df = pd.DataFrame(out_rows).sort_values(['prior', 'uncovered_m2'], ascending=[True, False])
    dump(JR/'cases_all.json', df.to_dict('records'))
    tops = {}
    for p in PRIORS:
        g = df[df.prior == PN[p]].head(J['cases_search']['top']).copy(); g.insert(0, 'rank', range(1, len(g)+1)); tops[p] = g
        write('사1', f't1_cases_{p}', g.drop(columns=['prior']), f"1절 {PN[p]}: 건물 점(v1) 가운데 어떤 {PN[p]} 패치 기둥에도 들지 않는 점의 넓이(0.25 m 3차원 칸 x 0.0625 m²) 위 10곳. building_points_m2 = 건물 점 v1 전체(1/4 솎음 점의 칸, 참고). in_10 = 이미 범위인 10동")
    cand = df[~df.in_10].groupby('building').uncovered_m2.sum().sort_values(ascending=False)
    add = list(cand.index[:J['cases_search']['add_max']]) if len(cand) else []
    dump(JR/'cases_added.json', dict(at=now(), added=add, rule=J['cases_search']['add_rule'][0], sums={k: float(v) for k, v in cand.head(10).items()}, scientific_verdict=None))
    # 그림
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
    for ff in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(ff)
    plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 6})
    for p in PRIORS:
        g = tops[p]; fig, axs = plt.subplots(2, 5, figsize=(12, 5.4)); meta = []
        for ax, (_, r) in zip(axs.ravel(), g.iterrows()):
            b = bpos[r.building]; A = np.concatenate(pts[p][b]); Ball_ = np.concatenate(allb[b]); pm = np.flatnonzero(P[p]['building'] == r.building)
            ax.scatter(Ball_[:, 0], Ball_[:, 1], s=.05, c='#B4B2A9', lw=0, rasterized=True)
            if len(pm): ax.scatter(P[p]['centre'][pm[::3], 0], P[p]['centre'][pm[::3], 1], s=.05, c='#378ADD', lw=0, alpha=.5, rasterized=True)
            ax.scatter(A[:, 0], A[:, 1], s=.15, c='#D85A30', lw=0, rasterized=True); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
            ax.set_title(f"{int(r['rank'])}. {r.building.replace('DEBY_LOD2_', '')} {'(10동)' if r.in_10 else ''}\n{r.uncovered_m2:,.0f} m² (지붕 {r.roof_m2:,.0f} · 벽 {r.wall_m2:,.0f})", fontsize=6)
            meta.append(dict(rank=int(r['rank']), building=r.building, uncovered_m2=float(r.uncovered_m2)))
        for ax in axs.ravel()[len(g):]: ax.axis('off')
        fig.suptitle(f'1절 {PN[p]}: 기둥 밖 건물 점(빨강), {PN[p]} 패치 중심(파랑), 건물 점(회색) — 위에서 봄', fontsize=8)
        fig.savefig(FG/f'fig1_cases_{p}.png', dpi=220, bbox_inches='tight'); plt.close(fig); dump(FG/f'fig1_cases_{p}.json', dict(at=now(), table=f'tables/사1/t1_cases_{p}', panels=meta, scientific_verdict=None))
    jprogress(f'1절 끝: 더할 건물 {add}, {T.s():.0f} s'); print('ADD', add, cand.head(5).to_dict())
if __name__ == '__main__': main()

"""3.4 정밀도 지도 모으기: 되풀이 묶음 -> 접합점 σ_X·σ_Y·σ_Z, 수렴 곡선·안정 판정, MVS 점마다 내삽(가장 가까운 접합점), 그림·표.
참값 읽지 않음. -> /out/precision/tie_sigma.npz, convergence.json, /out/precision/points/<구역>.npy (float16 N×3, 구역 MVS 점 차례),
   표 tables/가/pm_*, 그림 figures/가/pm_*. 사용: run.sh d2_precision_maps.py [aggregate|points|figs]"""
from jd_common import *
import pandas as pd
from scipy.spatial import cKDTree
C = cfg(); PM = C['precision_map']; BD = PMD/'blocks'; SUB = '가'
def aggregate():
    z = loadz(PMD/'ref_points.npz'); fs = sorted(BD.glob('b*.npz')); S = np.zeros_like(z['xyz']); S2 = np.zeros_like(z['xyz']); n = 0; curve = []; prev = {}; recs = []
    for f in fs:
        b = loadz(f); S += b['S']; S2 += b['S2']; n += int(b['n']); recs += json.loads(str(b['rec']))
        if n % 50 == 0 or f == fs[-1]:
            sd = np.sqrt(np.maximum(S2/n - (S/n)**2, 0)*n/(n - 1)); curve.append(dict(iterations=n, **{f'median_{a}': float(np.median(sd[:, k])) for k, a in enumerate('XYZ')}, **{f'p95_{a}': float(np.percentile(sd[:, k], 95)) for k, a in enumerate('XYZ')})); prev[n] = sd
    sd = np.sqrt(np.maximum(S2/n - (S/n)**2, 0)*n/(n - 1)); st = PM['iterations']['stable_rule']
    stab = {}
    if n - 100 in prev:
        a = prev[n - 100]; rel_med = [abs(np.median(sd[:, k]) - np.median(a[:, k]))/np.median(a[:, k]) for k in range(3)]; rel = np.abs(sd - a)/np.maximum(a, 1e-12)
        stab = dict(compare=[n - 100, n], median_rel_change=rel_med, point_rel_change_p95=np.percentile(rel, 95, 0).tolist(), stable=bool(max(rel_med) < .01 and np.percentile(rel, 95, 0).max() < .05), rule=st[0])
    T_ = np.array([r['seconds'] for r in recs]); term = pd.Series([r['termination'] for r in recs]).value_counts().to_dict()
    savez(PMD/'tie_sigma.npz', ids=z['ids'], xyz=z['xyz'], sigma=sd, mean_offset=S/n, track_length=z['track_length'], iterations=np.array(n))
    out = dict(at=now(), iterations=n, curve=curve, stability=stab, ba_seconds=dict(median=float(np.median(T_)), p95=float(np.percentile(T_, 95)), total=float(T_.sum())), termination=term,
               sigma_percentiles_m={a: np.percentile(sd[:, k], [5, 25, 50, 75, 95]).tolist() for k, a in enumerate('XYZ')}, scientific_verdict=None)
    dump(PMD/'convergence.json', out); progress(f"3.4 모으기: 되풀이 {n}, 안정 {stab.get('stable')}, σ 중앙값 X·Y·Z {[round(c, 4) for c in [curve[-1]['median_X'], curve[-1]['median_Y'], curve[-1]['median_Z']]]} m, 종료 {term}")
    print(json.dumps(jsafe(out), ensure_ascii=False)[:2500]); return out
def tiles_needed():
    B, _ = scope_buildings(); return sorted({t for b in B for t in B[b]['tiles']})
def points():
    z = loadz(PMD/'tie_sigma.npz'); tr = cKDTree(z['xyz']); OD = PMD/'points'; OD.mkdir(exist_ok=True); rows = []
    for t in tiles_needed():
        f = OD/f'{t}.npy'
        if f.exists(): continue
        X = np.load(WI/'points'/t/'mvs_a_xyz.npy', mmap_mode='r'); out = np.lib.format.open_memmap(OD/f'{t}.tmp.npy', 'w+', np.float16, (len(X), 3)); dd = []
        for s in range(0, len(X), 20_000_000):
            q = np.asarray(X[s:s+20_000_000], np.float64); d, j = tr.query(q, workers=24); out[s:s+len(q)] = z['sigma'][j].astype(np.float16); dd.append(np.percentile(d, [50, 95]))
        out.flush(); del out; os.replace(OD/f'{t}.tmp.npy', f); rows.append(dict(tile=t, points=len(X), nn_dist_median_m=float(np.mean([x[0] for x in dd])), nn_dist_p95_m=float(np.mean([x[1] for x in dd]))))
        print('PT', rows[-1], flush=True)
    if rows: dump(PMD/'points_records.json', rows); progress(f'3.4 MVS 점마다 σ 내삽 끝: 구역 {len(rows)}')
def figs():
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    fm.fontManager.addfont('/fonts/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family'] = fm.FontProperties(fname='/fonts/NotoSansCJK-Regular.ttc').get_name(); (FG/SUB).mkdir(parents=True, exist_ok=True)
    cv = json.loads((PMD/'convergence.json').read_text()); c = pd.DataFrame(cv['curve'])
    fig, ax = plt.subplots(figsize=(6, 3.6))
    for a, col in zip('XYZ', ['#4C72B0', '#DD8452', '#55A868']): ax.plot(c['iterations'], c[f'median_{a}']*1000, color=col, label=f'σ_{a} 중앙값'); ax.plot(c['iterations'], c[f'p95_{a}']*1000, color=col, ls='--', lw=.8, label=f'σ_{a} 95 %')
    ax.set_xlabel('되풀이 횟수'); ax.set_ylabel('접합점 σ (mm)'); ax.set_yscale('log'); ax.legend(fontsize=7, ncol=2); ax.set_title('정밀도 지도 수렴 곡선')
    st = cv.get('stability', {}); fig.text(.01, .01, f"되풀이 {cv['iterations']}회, 마지막 100회 중앙값 상대 변화 {np.round(np.array(st.get('median_rel_change', [np.nan]*3))*100, 2).tolist()} %, 안정 {st.get('stable')}", fontsize=7)
    fig.tight_layout(rect=(0, .04, 1, 1)); fig.savefig(FG/SUB/'pm_convergence.png', dpi=300); plt.close(fig); dump(FG/SUB/'pm_convergence.json', dict(source='/out/precision/convergence.json', curve=cv['curve'], stability=st))
    z = loadz(PMD/'tie_sigma.npz'); X = z['xyz']; sd = z['sigma']; B, site = scope_buildings(); rows = []
    for s in sorted(set(site.values())):
        bl = [b for b in B if site[b] == s]; P = loadz(inp('patches', prior='LoD2'), ['centre', 'building']); m = np.isin(P['building'], bl); c_ = P['centre'][m]; lo = c_.min(0) - 15; hi = c_.max(0) + 15
        k = (X[:, 0] >= lo[0]) & (X[:, 0] <= hi[0]) & (X[:, 1] >= lo[1]) & (X[:, 1] <= hi[1])
        fig, axs = plt.subplots(1, 2, figsize=(9, 4.2)); vals = [sd[k, 2]*1000, np.hypot(sd[k, 0], sd[k, 1])*1000]
        for ax, v, nm in zip(axs, vals, ['σ_Z', '수평 √(σ_X²+σ_Y²)']):
            vmax = np.percentile(v, 95); sc = ax.scatter(X[k, 0], X[k, 1], c=v, s=1.5, cmap='viridis', vmin=0, vmax=vmax, rasterized=True); ax.set_aspect('equal'); ax.set_title(f'{s} {nm} (mm)'); plt.colorbar(sc, ax=ax, shrink=.8)
            ax.plot(c_[::50, 0], c_[::50, 1], ',', color='w', alpha=.3)
        fig.text(.01, .01, f'위에서 본 접합점 {k.sum():,}개, 색 상한 = 95번째 백분위. 흰 점 = 대상 건물 LoD2 국소 표면', fontsize=7); fig.tight_layout(rect=(0, .04, 1, 1))
        fig.savefig(FG/SUB/f'pm_map_{s}.png', dpi=300); plt.close(fig); dump(FG/SUB/f'pm_map_{s}.json', dict(source='/out/precision/tie_sigma.npz', site=s, tie_points=int(k.sum()), bbox=[lo.tolist(), hi.tolist()],
                                                                                                  sigmaZ_mm_p5_50_95=np.percentile(vals[0], [5, 50, 95]).tolist(), sigmaH_mm_p5_50_95=np.percentile(vals[1], [5, 50, 95]).tolist()))
        for a, kk in zip('XYZ', range(3)): q = np.percentile(sd[k, kk], [5, 25, 50, 75, 95]); rows.append(dict(site=s, axis=f'σ_{a}', tie_points=int(k.sum()), p05_m=q[0], p25_m=q[1], median_m=q[2], p75_m=q[3], p95_m=q[4]))
    for a, kk in zip('XYZ', range(3)): q = np.percentile(sd[:, kk], [5, 25, 50, 75, 95]); rows.append(dict(site='모형 전체', axis=f'σ_{a}', tie_points=len(sd), p05_m=q[0], p25_m=q[1], median_m=q[2], p75_m=q[3], p95_m=q[4]))
    write('pm_sigma_distribution', pd.DataFrame(rows), '3.4 접합점 σ 분포(m). 지역 = 대상 건물 LoD2 국소 표면 상자 ±15 m 안 접합점', sub=SUB)
    write('pm_convergence', c, '3.4 수렴 곡선: 되풀이 횟수마다 접합점 σ 중앙값·95번째 백분위(m)', sub=SUB)
if __name__ == '__main__':
    for a in (sys.argv[1:] or ['aggregate', 'points', 'figs']): {'aggregate': aggregate, 'points': points, 'figs': figs}[a]()

"""8절 그림(PNG 300 dpi + 같은 이름 json). 참값은 색칠(맞음·틀림)과 단면의 참값 점에만.
사용: run.sh d8d_figs.py [maps|dist|stage2|stage3|eval|sections]"""
from jd_common import *
import pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import ListedColormap
from scipy.spatial import cKDTree
import d3_stage1 as D3
fm.fontManager.addfont('/fonts/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family'] = fm.FontProperties(fname='/fonts/NotoSansCJK-Regular.ttc').get_name(); plt.rcParams['font.size'] = 7
C = cfg(); SUB = '나' if JS == 'ga3' else '다'; FD = FG/SUB; FD.mkdir(parents=True, exist_ok=True); COL = C['figures']['colors']
DETC = {DET[0]: '#4C72B0', DET[1]: '#DD8452', DET[2]: '#55A868', DET[3]: '#8172B3'}
def save(fig, name, meta, note=''):
    if note: fig.text(.01, .005, note, fontsize=6)
    fig.savefig(FD/f'{name}.png', dpi=300); plt.close(fig); dump(FD/f'{name}.json', dict(at=now(), colors=COL | {'탐지': DETC}, **jsafe(meta)))
def S_(prior): return loadz(JD/f'surfaces_{prior}.npz')
def xy_of(prior):
    Dz = loadz(JD/f'detect_{prior}.npz'); xy = np.r_[Dz['core'][:, :2], Dz['new_xyz'][:, :2] if 'new_xyz' in Dz else np.zeros((0, 2))]; z = np.r_[Dz['core'][:, 2], Dz['new_xyz'][:, 2] if 'new_xyz' in Dz else np.zeros(0)]; return xy, z
def sites():
    B, site = scope_buildings(); return sorted(set(site.values()))
def maps():
    for prior in PRIORS:
        S = S_(prior); xy, z = xy_of(prior); src = S['source'] == '사전 정보 국소 표면'
        for s in sites():
            m = S['site'] == s
            if not m.any(): continue
            o = np.argsort(z[m]); X = xy[m][o]
            def panel(ax, v, title, cmap=None, vmin=None, vmax=None, cats=None):
                if cats:
                    for k, c in cats.items(): mm = v[o] == k; ax.scatter(X[mm, 0], X[mm, 1], s=.3, c=c, label=k, rasterized=True, lw=0)
                    ax.legend(fontsize=5, markerscale=8, loc='lower right')
                else: sc = ax.scatter(X[:, 0], X[:, 1], s=.3, c=v[o], cmap=cmap, vmin=vmin, vmax=vmax, rasterized=True, lw=0); plt.colorbar(sc, ax=ax, shrink=.7)
                ax.set_aspect('equal'); ax.set_title(title); ax.set_xticks([]); ax.set_yticks([])
            fig, axs = plt.subplots(1, 3, figsize=(11, 3.8)); vm = S['mvs_points'][m]
            panel(axs[0], np.where(src[m], S['distance_m'][m], np.nan), '거리 (m)', 'RdBu_r', -1, 1); panel(axs[1], np.log10(np.maximum(vm, 1)), 'log10 원통 안 MVS 점 수', 'viridis', 0, 3)
            panel(axs[2], np.where(src[m], S['L_m'][m], np.nan), '검출 한계 L (m)', 'magma', 0, float(np.nanpercentile(S['L_m'], 99)))
            save(fig, f'f1_distance_count_L_{prior}_{s}', dict(prior=prior, site=s, surfaces=int(m.sum())), f'{PN[prior]} {s}: 위에서 본 국소 표면 {m.sum():,}개(높은 것이 위). 거리 ±1 m 밖은 끝 색')
            fig, axs = plt.subplots(1, 3, figsize=(11, 3.8))
            panel(axs[0], S['detection'][m], '탐지 결과(L)', cats=DETC); panel(axs[1], S['verdict|1~3단계'][m], '판정(1~3단계)', cats={'두 자료': COL['두 자료'], 'MVS 점군': COL['MVS 점군'], '사전 정보': COL['사전 정보']})
            ok = S['target_truth_dist_m|1~3단계'][m] <= .15; v = np.where(np.isfinite(S['target_truth_dist_m|1~3단계'][m]), np.where(ok, '맞음', '틀림'), '잴 수 없음')
            panel(axs[2], v, '1~3단계 목표 0.15 m 안(참값)', cats={'맞음': COL['맞음'], '틀림': COL['틀림'], '잴 수 없음': '#BBBBBB'})
            a = S['area_m2'][m]; save(fig, f'f2_detect_verdict_truth_{prior}_{s}', dict(prior=prior, site=s, area_by_detection={k: float(a[S['detection'][m] == k].sum()) for k in DETC}), f'{PN[prior]} {s}: 넓이(m²) ' + ', '.join(f'{k} {a[S["detection"][m] == k].sum():,.0f}' for k in DETC))
def dist():
    fig, axs = plt.subplots(1, 3, figsize=(10, 3)); meta = {}
    for ax, (prior, kn) in zip(axs, [('LoD2', '지붕'), ('LoD2', '벽'), ('ALS', '지붕')]):
        S = S_(prior); m = (S['surface_kind'] == kn) & np.isfinite(S['L_m']); L = S['L_m'][m]; w = S['area_m2'][m]
        ax.hist(L, bins=np.linspace(0, np.percentile(L, 99.5), 80), weights=w, color='#777777'); [ax.axvline(x, color=c, lw=1, ls=ls) for x, c, ls in [(.15, 'k', '--'), (.30, 'k', ':')]]
        ax.set_title(f'{PN[prior]} {kn} L 분포'); ax.set_xlabel('L (m)'); ax.set_ylabel('넓이 (m²)'); meta[f'{prior}|{kn}'] = dict(p05_50_95=np.percentile(L, [5, 50, 95]).tolist(), area=float(w.sum()))
    save(fig, 'f3_L_distribution', meta, '세로선: 0.15 m(점선), 0.30 m(점). 넓이 가중. 중앙값 ' + ', '.join(f'{k} {v["p05_50_95"][1]:.3f} m' for k, v in meta.items()))
def stage2():
    for prior in PRIORS:
        Dz = loadz(JD/f'detect_{prior}.npz'); S2 = loadz(JD/f'stage2_{prior}.npz')
        if 'new_xyz' not in Dz: continue
        X = Dz['new_xyz']; cls = S2['cls']; cats = {1: ('건물', '#C44E52'), 0: ('건물 아님', '#4C9F70'), -1: ('셈 못함', '#BBBBBB')}
        for s in sites():
            m = Dz['new_site'] == s
            if not m.any(): continue
            fig, ax = plt.subplots(figsize=(5, 4.5)); o = np.argsort(X[m, 2])
            for k, (nm, c) in cats.items(): mm = cls[m][o] == k; ax.scatter(X[m][o][mm, 0], X[m][o][mm, 1], s=.4, c=c, label=f'{nm} {mm.sum():,}', lw=0, rasterized=True)
            ax.set_aspect('equal'); ax.legend(fontsize=6, markerscale=8); ax.set_title(f'2단계 분류 {PN[prior]} {s}')
            save(fig, f'f4_stage2_map_{prior}_{s}', dict(prior=prior, site=s, counts={cats[k][0]: int((cls[m] == k).sum()) for k in cats}), '사전 정보가 없음 표본점(0.25 m 칸) 위에서 본 모습')
        # 확대: 건물·건물 아님이 함께 많은 20 m 칸 둘(옆에서 본 단면 포함)
        g = np.floor(X[:, :2]/20).astype(np.int64); key = g[:, 0]*100000 + g[:, 1]; u, inv = np.unique(key, return_inverse=True); nb = np.bincount(inv, cls == 1); nn = np.bincount(inv, cls == 0); score = np.minimum(nb, nn)
        for r_, ci in enumerate(np.argsort(-score)[:2]):
            m = inv == ci; fig, axs = plt.subplots(1, 2, figsize=(9, 4))
            for k, (nm, c) in cats.items():
                mm = m & (cls == k); axs[0].scatter(X[mm, 0], X[mm, 1], s=3, c=c, label=nm, lw=0); axs[1].scatter(X[mm, 0], X[mm, 2], s=3, c=c, lw=0)
            axs[0].set_aspect('equal'); axs[0].legend(fontsize=6); axs[0].set_title('위에서'); axs[1].set_title('옆에서(x–z)'); axs[1].set_aspect('equal')
            save(fig, f'f5_stage2_zoom{r_ + 1}_{prior}', dict(prior=prior, cell_xy_min=(np.array(divmod(int(u[ci]), 100000))*20).tolist(), building=int(nb[ci]), non_building=int(nn[ci])), f'20 m 칸: 건물 {nb[ci]:,}, 건물 아님 {nn[ci]:,} 표본점(지면이 건물로 분류된 곳은 그대로 보임)')
def section_points(b, axis_pt, d_dir, half=0.25):
    B, _ = scope_buildings(); X, Tt, Ll = D3.load_region(B[b]['tiles'], lambda q: np.abs((q[:, :2] - axis_pt) @ np.array([-d_dir[1], d_dir[0]])) <= half); return X, Tt, Ll
def stage3():
    S = S_('LoD2'); B, _ = scope_buildings(); a = pd.DataFrame(dict(b=S['building'], v=S['verdict|1~3단계'], A=S['area_m2'])).groupby(['b', 'v']).A.sum().unstack(fill_value=0)
    pick = a.get('MVS 점군', pd.Series(0, index=a.index)).sort_values(ascending=False).index[:3].tolist(); Dz = loadz(JD/'detect_LoD2.npz')
    for b in pick:
        z = loadz(JD/'stage3_points'/f'{b}.npz'); rm = set(zip(z['tile'][z['removed']].tolist(), z['local'][z['removed']].tolist())); c = Dz['core'][Dz['building'] == b]; ctr = c[:, :2].mean(0); dd = np.array([1., 0.])
        X, Tt, Ll = section_points(b, ctr, dd); bb = (np.abs(X[:, 0] - ctr[0]) <= np.ptp(c[:, 0])/2 + 5); X, Tt, Ll = X[bb], Tt[bb], Ll[bb]; r = np.array([(t, l) in rm for t, l in zip(Tt.tolist(), Ll.tolist())])
        fig, axs = plt.subplots(2, 1, figsize=(9, 5), sharex=True)
        axs[0].scatter(X[:, 0], X[:, 2], s=.2, c='#555555', lw=0, rasterized=True); axs[0].set_title(f'{b} 단면(y = {ctr[1]:.1f} ± 0.25 m) 제거 전 MVS 점 {len(X):,}')
        axs[1].scatter(X[~r, 0], X[~r, 2], s=.2, c='#555555', lw=0, rasterized=True); axs[1].scatter(X[r, 0], X[r, 2], s=2, c='#A8202E', lw=0, label=f'제거 {r.sum():,}'); axs[1].legend(fontsize=6); axs[1].set_title('제거 뒤(빨강 = 제거한 점)')
        zl = (c[:, 2].min() - 5, c[:, 2].max() + 5)
        for ax in axs: ax.set_aspect('equal'); ax.set_ylim(*zl); ax.set_ylabel('높이 z (m)')
        axs[1].set_xlabel('x (m)')
        save(fig, f'f6_stage3_section_{b}', dict(building=b, section_y=float(ctr[1]), points=int(len(X)), removed=int(r.sum()), rule='1~3단계 MVS 점군 넓이가 큰 건물 셋', z_range=[float(c[:, 2].min() - 5), float(c[:, 2].max() + 5)]), f'세로 범위 = 그 건물 핵심점 높이 ± 5 m(밖의 점은 안 보임). 건물 범위 SOR(k = {C["stage3"]["k"][0]}, α = {C["stage3"]["alpha"][0]}) 결과, 단면 두께 0.5 m')
def ev():
    t1 = pd.read_csv(TD/SUB/'t1_accuracy.csv'); conds = ['MVS 점군 단독', '사전 정보 단독', '1단계', '1~2단계', '1~3단계', '고정 기준 판단', '예전 판단']
    for tau in (0.15, 0.30):
        d_ = t1[(t1.tau_m == tau)]; datas = list(dict.fromkeys(d_['data'])); fig, axs = plt.subplots(1, len(datas), figsize=(3*len(datas), 3), sharey=True)
        for ax, dn in zip(np.atleast_1d(axs), datas):
            x = d_[d_.data == dn].set_index('condition').reindex(conds); w = .27
            for i, (mm, c) in enumerate([('accuracy_pct', '#4C72B0'), ('completeness_pct', '#DD8452'), ('F_pct', '#55A868')]): ax.bar(np.arange(len(conds)) + (i - 1)*w, x[mm], w, color=c, label={'accuracy_pct': '정확성', 'completeness_pct': '완전성', 'F_pct': 'F'}[mm])
            ax.set_xticks(range(len(conds))); ax.set_xticklabels(conds, rotation=60, ha='right', fontsize=6); ax.set_title(dn); ax.set_ylim(0, 100)
        np.atleast_1d(axs)[0].legend(fontsize=5); np.atleast_1d(axs)[0].set_ylabel('%'); fig.subplots_adjust(bottom=.33, left=.05, right=.99)
        save(fig, f'f7_t1_bars_{int(tau*100):03d}', dict(source='tables/t1_accuracy.csv', tau=tau), f'허용 오차 {tau} m. 정확성·완전성·F (%)')
    t6 = pd.read_csv(TD/SUB/'t6_detection_rate.csv'); fig, ax = plt.subplots(figsize=(5.5, 3.5)); meta = {}
    for dn, g in t6.groupby('data'):
        x = (g.prior_truth_dist_from_m + np.minimum(g.to_m, 1.5))/2; ax.plot(x, g.changed_L_pct, '-o', ms=2, label=f'{dn} L'); ax.plot(x, g.changed_fixed_pct, '--', lw=.8, label=f'{dn} 0.30 m')
    for prior in PRIORS:
        S = S_(prior); meta[prior] = float(np.nanmedian(S['L_m']))
    for v, ls in [(.15, ':'), (.30, ':')]: ax.axvline(v, color='k', lw=.6, ls=ls)
    for prior, v in meta.items(): ax.axvline(v, color='#999999', lw=.8)
    ax.set_xlabel('사전 정보와 참값의 거리 (구간 가운데, m)'); ax.set_ylabel('유의한 변화 있음 넓이 (%)'); ax.legend(fontsize=5)
    save(fig, 'f8_t6_detection_curve', dict(source='tables/t6_detection_rate.csv', L_median=meta), '세로선: 0.15·0.30 m(점), L 중앙값(회색) ' + ', '.join(f'{k} {v:.3f} m' for k, v in meta.items()))
def sections():
    S = S_('LoD2'); Dz = loadz(JD/'detect_LoD2.npz'); B, _ = scope_buildings(); src = S['source'] == '사전 정보 국소 표면'
    df = pd.DataFrame(dict(b=S['building'], v=S['verdict|1~3단계'], src=S['source'], A=S['area_m2'])); a = df[df.src == '사전 정보 국소 표면'].groupby(['b', 'v']).A.sum().unstack(fill_value=0); nb = df[df.src != '사전 정보 국소 표면'].groupby('b').A.sum()
    p1 = a[['두 자료', 'MVS 점군', '사전 정보']].min(1).sort_values(ascending=False).index[0]; p2 = (a['MVS 점군']/a.sum(1)).drop(p1).sort_values(ascending=False).index[0]; p3 = nb.drop([p1, p2], errors='ignore').sort_values(ascending=False).index[0]
    why = {p1: '판정 세 종류가 모두 있는 건물(가장 작은 판정 넓이가 가장 큼)', p2: '유의한 변화 있음(MVS 점군 판정) 넓이 비율이 가장 큼', p3: "'사전 정보가 없음' 넓이가 가장 큼"}
    for b, reason in why.items():
        m = np.flatnonzero((Dz['building'] == b)); c = Dz['core'][m]; ctr = c[:, :2].mean(0); dd = np.array([1., 0.]); sel = m[np.abs(c[:, 1] - ctr[1]) <= .125]
        X, _, _ = section_points(b, ctr, dd); bb = np.abs(X[:, 0] - ctr[0]) <= np.ptp(c[:, 0])/2 + 4; X = X[bb]
        tiles = B[b]['tiles']; G = np.concatenate([np.load(WI/'points'/t/'gt_xyz.npy') for t in tiles]).astype(np.float64); G = G[(np.abs(G[:, 1] - ctr[1]) <= .25) & (np.abs(G[:, 0] - ctr[0]) <= np.ptp(c[:, 0])/2 + 4)]
        fig, ax = plt.subplots(figsize=(10, 4.5)); ax.scatter(X[:, 0], X[:, 2], s=.2, c='#999999', lw=0, label='MVS 점', rasterized=True); ax.scatter(G[:, 0], G[:, 2], s=.2, c='k', lw=0, label='참값 점', rasterized=True)
        v = S['verdict|1~3단계'][sel]; core = Dz['core'][sel]; nr = Dz['normal'][sel]; L = Dz['L'][sel]
        for k, cc in [('두 자료', COL['두 자료']), ('MVS 점군', COL['MVS 점군']), ('사전 정보', COL['사전 정보'])]: mm = v == k; ax.scatter(core[mm, 0], core[mm, 2], s=4, c=cc, label=f'사전 정보 면: {k}', zorder=3)
        for i in range(0, len(sel), 3):
            p = core[i]; n_ = nr[i]; ax.plot([p[0] - n_[0]*L[i], p[0] + n_[0]*L[i]], [p[2] - n_[2]*L[i], p[2] + n_[2]*L[i]], color='#DD8452', lw=.6, alpha=.6)
        for i in range(0, len(sel), 12):
            p = core[i]; n_ = nr[i]; t = np.array([-n_[2], n_[0]]); t /= max(np.linalg.norm(t), 1e-9); r_ = .18; hh = 1.
            cx = [p[0] + t[0]*r_ + n_[0]*hh, p[0] - t[0]*r_ + n_[0]*hh, p[0] - t[0]*r_ - n_[0]*hh, p[0] + t[0]*r_ - n_[0]*hh, p[0] + t[0]*r_ + n_[0]*hh]; cz = [p[2] + t[1]*r_ + n_[2]*hh, p[2] - t[1]*r_ + n_[2]*hh, p[2] - t[1]*r_ - n_[2]*hh, p[2] + t[1]*r_ - n_[2]*hh, p[2] + t[1]*r_ + n_[2]*hh]
            ax.plot(cx, cz, color='#4C72B0', lw=.4, alpha=.7)
        ax.set_aspect('equal'); ax.set_ylim(core[:, 2].min() - 5, core[:, 2].max() + 5); ax.set_xlim(core[:, 0].min() - 4, core[:, 0].max() + 4); ax.set_xlabel('x (m)'); ax.set_ylabel('높이 z (m)'); ax.legend(fontsize=5, markerscale=4, loc='upper left', bbox_to_anchor=(1.01, 1)); ax.set_title(f'{b} 단면 y = {ctr[1]:.2f} ± 0.25 m')
        save(fig, f'f9_section_{b}', dict(building=b, reason=reason, section_y=float(ctr[1]), surfaces=int(len(sel)), mvs_points=int(len(X)), truth_points=int(len(G))), f'{reason}. 주황 선 = 핵심점 ± L(법선 방향, 세 개마다 하나), 파랑 상자 = 원통(지름 0.36 m·앞뒤 1 m, 열두 개마다 하나). 범위 = 단면 핵심점 ± 4 m(가로)·± 5 m(세로)')
    dump(FD/'f9_sections_choice.json', dict(at=now(), choice=why))
if __name__ == '__main__':
    for a in (sys.argv[1:] or ['maps', 'dist', 'stage2', 'stage3', 'eval', 'sections']): {'maps': maps, 'dist': dist, 'stage2': stage2, 'stage3': stage3, 'eval': ev, 'sections': sections}[a]()

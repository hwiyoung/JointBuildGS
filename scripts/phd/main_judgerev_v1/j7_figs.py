"""4절 그림(정성, 글자 짧게). 1 곡선, 2 색 지도(3차원, 지역마다 목표 점 정확성·참값 점 완전성), 3 새 면 사례(위에서), 4 가장자리 본보기 단면. 사용: run.sh j7_figs.py [1 2 3 4]"""
from jr_common import *
import pandas as pd
import j4_targets as J4T
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
from matplotlib.colors import LinearSegmentedColormap
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
J = jcfg(); ED = JR/'eval'; CM = LinearSegmentedColormap.from_list('yr', ['#F2D81B', '#EF9F27', '#D85A30', '#A32D2D'])
def save(fig, name, meta):
    fig.savefig(FG/f'{name}.png', dpi=220, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(FG/f'{name}.json', dict(at=now(), figure=name, **meta, scientific_verdict=None)); print('FIG', name, flush=True)
def fig1():
    df = pd.read_csv(TD/'사2'/'t4_curves.csv'); units = [('LoD2', '지붕'), ('LoD2', '벽'), ('항공 LiDAR', '지붕'), ('항공 LiDAR', '벽')]
    fig, axs = plt.subplots(1, 4, figsize=(11, 2.8), sharey=True)
    for ax, (p, s) in zip(axs, units):
        for plan, ls in [('새 판', '-'), ('판 4 v2', ':')]:
            g = df[(df.prior == p) & (df.surface == s) & (df.plan == plan)]
            for k, c in [('P', '#378ADD'), ('R', '#1D9E75'), ('F', '#444441')]: ax.plot(g.tau, g[k], ls, color=c, lw=1, label=f'{k} {plan}')
        for x in [.15, .30]: ax.axvline(x, ls='--', color='#888780', lw=.6)
        ax.set_title(f'{p} {s}'); ax.set_xlabel('τ (m)'); ax.set_xlim(0, 1); ax.grid(alpha=.2)
    axs[0].set_ylabel('%'); axs[-1].legend(fontsize=5.5, loc='lower right'); fig.suptitle('정확성 P·완전성 R·F (실선 새 판, 점선 판 4 v2; 세로 점선 = τ 0.15·0.30)', fontsize=8, y=1.06)
    save(fig, 'fig4_1_curves', dict(source='tables/사2/t4_curves.csv'))
def fig2(prior='LoD2', plan='새 판'):
    z = loadz(ED/f'{prior}__{plan}.npz'); pcs = loadz(JR/'pieces'/f'{prior}__{plan}.npz'); SB, B = None, buildings('ga3')
    import j5_eval as J5
    SB, B = J5.sites_of_scope(); rng = np.random.default_rng(J['seed'])
    for site, blds in SB.items():
        G = J5.gt_site(blds, B); Xb = G['xyz'][G['bpt']]; P_, owner = J5.expand({k: v[np.isin(pcs['building'], blds)] for k, v in pcs.items()})
        mt = z['t_site'] == site; mg = z['g_site'] == site; dt = np.nan_to_num(z['t_dist'][mt], nan=9); tau = z['t_tau'][mt]; dg = np.nan_to_num(z['g_dist'][mg], nan=9); obs = z['t_obs'][mt]
        assert len(P_) == mt.sum() and len(Xb) == mg.sum()
        st = rng.choice(np.flatnonzero(obs), min(250000, obs.sum()), replace=False); sg = rng.choice(len(Xb), min(250000, len(Xb)), replace=False)
        fig = plt.figure(figsize=(11, 5))
        for k, (X, v, ttl) in enumerate([(P_[st], np.where(dt[st] <= tau[st], dt[st]/tau[st], 1.0), '목표 점: 정확성 거리 / 본값 τ'), (Xb[sg], np.clip(dg[sg]/.15, 0, 1), '참값 점: 완전성 거리 / 0.15 m')]):
            ax = fig.add_subplot(1, 2, k+1, projection='3d'); ax.scatter(X[:, 0], X[:, 1], X[:, 2], c=v, cmap=CM, vmin=0, vmax=1, s=.08, lw=0, rasterized=True)
            ax.view_init(elev=35, azim=-60); ax.set_box_aspect(np.ptp(X, 0) + 1e-6); ax.set_axis_off(); ax.set_title(ttl, fontsize=7)
        fig.suptitle(f'{site} · {PN[prior]} · {plan}: 노랑 가까움 → 빨강 멂(τ 밖 = 빨강)', fontsize=8); save(fig, f'fig4_2_colormap_{site}_{prior}', dict(prior=prior, plan=plan, site=site, target_points_drawn=len(st), truth_points_drawn=len(sg)))
def fig3():
    add = json.loads((JR/'cases_added.json').read_text())['added']
    for prior in PRIORS:
        S = loadz(JR/f'branchb_state_{prior}.npz'); P = loadz(inp('patches', prior=prior), ['centre', 'building'])
        for b in (add or []):
            m = S['building'] == b
            if not m.any(): continue
            fig, ax = plt.subplots(figsize=(5, 5)); pm = P['building'] == b; ax.scatter(P['centre'][pm, 0], P['centre'][pm, 1], s=.05, c='#B5D4F4', lw=0, rasterized=True, label='사전 정보 패치')
            Bf = buildings('full'); bl = sorted(Bf); bi = bl.index(b)
            for t_ in Bf[b]['tiles']:
                g = loadz(JR/'gt'/f'{t_}.npz'); q = (g['bidx'] == bi) & (g['hag'] >= 2.5) & (g['resid'] <= .10); ax.scatter(g['xyz'][q, 0][::3], g['xyz'][q, 1][::3], s=.05, c='#444441', lw=0, rasterized=True)
            for st, c, lb in [(1, '#B4B2A9', 'ⓑ 탈락'), (2, '#EF9F27', '③ 탈락'), (4, '#D85A30', '새 면(통과)'), (3, '#7F77DD', '합치기로 버림')]:
                q = m & (S['state'] == st); ax.scatter(S['target'][q, 0], S['target'][q, 1], s=.4, c=c, lw=0, label=f'{lb} {q.sum()*0.0625:,.0f} m²')
            ax.set_aspect('equal'); ax.legend(fontsize=5, markerscale=8); ax.set_title(f"{b.replace('DEBY_LOD2_', '')} · {PN[prior]} · 갈래 나", fontsize=7)
            save(fig, f'fig4_3_newface_{b}_{prior}', dict(building=b, prior=prior))
def fig4(prior='LoD2', plan='새 판'):
    import j5_eval as J5
    z = loadz(ED/f'{prior}__{plan}.npz'); SB, B = J5.sites_of_scope(); pcs = loadz(JR/'pieces'/f'{prior}__{plan}.npz'); best = None
    for site, blds in SB.items():
        mt = z['t_site'] == site; P_, owner = J5.expand({k: v[np.isin(pcs['building'], blds)] for k, v in pcs.items()}); ok_n = np.nan_to_num(z['t_dist'][mt], nan=9) <= z['t_tau'][mt]; ok_3 = z['t_nn'][mt] <= z['t_tau'][mt]
        dif = (ok_n != ok_3) & z['t_obs'][mt]; key = np.floor(P_[dif, :2]).astype(np.int64)
        if not len(key): continue
        u, c = np.unique(key, axis=0, return_counts=True); i = np.argmax(c)
        if best is None or c[i] > best[0]: best = (c[i], site, blds, u[i], P_, ok_n, ok_3, z['t_kind'][mt])
    n, site, blds, cell, P_, ok_n, ok_3, kind = best; G = J5.gt_site(blds, B); X = G['xyz']; ctr = cell + .5
    # 단면: 그 칸 가운데 지나는 x 방향(또는 y) 연직면, 두께 ±0.25 m
    fig, axs = plt.subplots(1, 2, figsize=(6.5, 6), sharey=True)
    for ax, (ok, ttl) in zip(axs, [(ok_n, '법선 방향 거리(법선 30° 짝만)'), (ok_3, '3차원 가장 가까운 점')]):
        mg = (np.abs(X[:, 1] - ctr[1]) <= .25) & (np.abs(X[:, 0] - ctr[0]) <= 6); mp = (np.abs(P_[:, 1] - ctr[1]) <= .25) & (np.abs(P_[:, 0] - ctr[0]) <= 6)
        ax.scatter(X[mg, 0] - ctr[0], X[mg, 2], s=.3, c='#888780', lw=0, label='참값 점')
        for v, c, lb in [(True, '#1D9E75', '맞음'), (False, '#D85A30', '틀림')]: q = mp & (ok == v); ax.scatter(P_[q, 0] - ctr[0], P_[q, 2], s=.5, c=c, lw=0, label=f'목표 점 {lb}')
        ax.set_title(ttl); ax.set_aspect('equal'); ax.set_xlabel('m'); ax.legend(fontsize=5, markerscale=6)
    fig.suptitle(f'가장자리 본보기 · {site} · {PN[prior]} {plan}: 두 거리의 판정이 다른 목표 점 {n}개(1 m 칸) · 단면 y = {ctr[1]:.1f} ±0.25 m', fontsize=8)
    save(fig, 'fig4_4_edge_section', dict(prior=prior, plan=plan, site=site, cell=cell.tolist(), differing_points=int(n)))
if __name__ == '__main__':
    w = sys.argv[1:] or ['1', '2', '3', '4']
    for k in w: {'1': fig1, '2': lambda: [fig2(p) for p in PRIORS], '2a': lambda: fig2('ALS'), '3': fig3, '4': fig4}[k]()

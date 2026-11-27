"""묶음 차 표 짝 그림: fig18(기둥 안 점 수), fig20(길이: 점 법선 거리·다른 면 거리 누적), fig22(밑면 위에서), 표 그림 tfig_t21·t22·t24·t25·t26·t29. 그림 안 글 = 짧은 이름, 숫자는 그림 아래 한 줄. 사용: run.sh j28_figs.py"""
from jc_col import *
import pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
from matplotlib.patches import Polygon as MPoly
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
F5 = FG/'차'; F5.mkdir(parents=True, exist_ok=True); TDc = TD/'차'; CD = JR/'column'
SC_ = {'설정 0': '#888780', '설정 1-원': '#EF9F27', '설정 1': '#378ADD', '설정 2': '#1D9E75', '설정 3': '#7F77DD'}
def save(fig, name, meta):
    fig.savefig(F5/f'{name}.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(F5/f'{name}.json', dict(at=now(), figure=name, **meta, scientific_verdict=None)); print('FIG', name, flush=True)
def fig18():
    fig, axs = plt.subplots(2, 3, figsize=(10, 5)); txt = []
    NF = [loadz(f, ['OUT', 'kind']) for f in sorted((CD/'newface').glob('*.npz'))]
    for col, (prior, kk, lab) in enumerate([('LoD2', 1, 'LoD2 지붕'), ('LoD2', 2, 'LoD2 벽'), ('ALS', 1, '항공 LiDAR 지붕')]):
        G = loadz(CD/f'judge_{prior}.npz', ['OUT', 'patch_index']); kind = loadz(inp('patches', prior=prior), ['kind'])['kind'][G['patch_index']]; m = kind == kk
        for row, (unit, arrs) in enumerate([('사전 정보 패치', {s: stats(G['OUT'][m], s)['n'] for s in ['설정 0', '설정 1-원', '설정 1']}), ('신규 면 표본점', {s: np.concatenate([stats(z['OUT'][z['kind'] == kk], s)['n'] for z in NF]) for s in ['설정 0', '설정 1-원', '설정 1']})]):
            ax = axs[row, col]; bins = np.r_[0, 1, 2, 3, 4, 6, 8, 10, 15, 20, 30, 50, 75, 100, 150, 200, 300, 500, 1e6]
            for s, v in arrs.items():
                h, _ = np.histogram(v, bins=bins); ax.step(np.arange(len(h)), 100*h/max(len(v), 1), where='mid', c=SC_[s], lw=1.1, label=s); txt.append(f'{lab} {unit} {s} 중앙 {np.median(v):.0f}, 4 미만 {100*(v < 4).mean():.1f} %, 20 미만 {100*(v < 20).mean():.1f} %')
            for b_ in (4, 20): ax.axvline(np.searchsorted(bins, b_) - .5, c='#2C2C2A', lw=.6, ls='--')
            ax.set_xticks(range(len(bins) - 1)); ax.set_xticklabels([f'{int(b)}' for b in bins[:-1]], rotation=90, fontsize=5); ax.set_title(f'{lab} · {unit}', fontsize=8); ax.set_ylabel('비율 %' if col == 0 else '', fontsize=6)
    axs[0, 0].legend(fontsize=6); fig.tight_layout(); fig.text(.5, -.06, ' / '.join(txt[:6]) + '\n' + ' / '.join(txt[6:12]) + '\n' + ' / '.join(txt[12:]), ha='center', fontsize=5)
    save(fig, 'fig18_column_counts', dict(table='t23_column_counts', note='가로 = 기둥 안 영상 점 수 구간(왼쪽 끝 값), 세로선 = 4·20개'))
def fig20():
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.4)); txt = []
    for ax, (prior, kk, lab) in zip(axs, [('LoD2', 1, 'LoD2 지붕'), ('LoD2', 2, 'LoD2 벽'), ('ALS', 1, '항공 LiDAR 지붕')]):
        Rr = loadz(CD/f'reach_{prior}.npz'); G = loadz(CD/f'judge_{prior}.npz', ['patch_index']); kind = loadz(inp('patches', prior=prior), ['kind'])['kind'][G['patch_index']]
        ow = Rr['sample_t_owner']; tv = np.abs(Rr['sample_t_patch'][kind[ow] == kk]); xs = np.linspace(0, 20, 401)
        ax.plot(xs, [100*(tv <= x).mean() for x in xs], c='#C9A227', lw=1.3, label='기둥 안 영상 점 |법선 거리|')
        tn = np.abs(Rr['sample_t_new'][Rr['sample_t_new_kind'] == kk])
        if len(tn): ax.plot(xs, [100*(tn <= x).mean() for x in xs], c='#7F77DD', lw=1.1, ls='--', label='신규 조각 기둥 안 점')
        m = kind == kk
        if kk == 2 and 'other_out' in Rr: items = [('다른 면(바깥)', Rr['other_out'][m], '#D85A30'), ('다른 면(안쪽)', Rr['other_in'][m], '#A32D2D')]
        else: items = [('지면(법선 방향)', Rr['ground_along_normal'][m], '#1D9E75')]
        for nm, dv, cc in items: ax.plot(xs, [100*np.nanmean(np.nan_to_num(dv, nan=1e9) <= x) for x in xs], c=cc, lw=1.1, label=nm); txt.append(f'{lab} {nm} 5 % {np.nanpercentile(dv, 5):.2f} m, 중앙 {np.nanmedian(dv):.2f} m')
        H = 10 if kk == 1 else 5; ax.axvline(H, c='#2C2C2A', lw=.6, ls=':'); ax.set_xlim(0, 20); ax.set_ylim(0, 100); ax.set_title(lab, fontsize=8); ax.set_xlabel('법선 방향 거리 m', fontsize=6); ax.set_ylabel('누적 비율 %', fontsize=6)
        for b in (2.5, 5, 10): txt.append(f'{lab} 점 > {b} m {100*(tv > b).mean():.1f} %')
    axs[0].legend(fontsize=5.5, loc='lower right'); axs[1].legend(fontsize=5.5, loc='center right'); fig.tight_layout(); fig.text(.5, -.08, ' / '.join(txt[:7]) + '\n' + ' / '.join(txt[7:]), ha='center', fontsize=5)
    save(fig, 'fig20_length_reach', dict(table='t27_length_reach, t28_length_otherface', note='점 = 설정 3 기둥 안(무작위 패치 2만 개), 세로선 = 지금 길이(지붕 10, 벽 5 m)'))
def fig22():
    B = buildings(JS); fig, axs = plt.subplots(1, 2, figsize=(9, 4.4)); txt = []
    for ax, prior in zip(axs, ['ALS', 'LoD2']):
        G = loadz(CD/f'judge_{prior}.npz', ['patch_index', 'base_hu', 'off_grid']); idx = G['patch_index']; P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'area', 'kind', 'building', 'surf'] if prior == 'LoD2' else ['centre', 'normal', 'tangent1', 'area', 'kind', 'building'])
        n = np.nan_to_num(P['normal'][idx]); k = P['kind'][idx]; slope = np.degrees(np.arccos(np.clip(np.abs(n[:, 2]), 0, 1))); cand = np.flatnonzero((k == 1) & (slope > 25) & (slope < 50))
        i0 = cand[len(cand)//2]; c0 = P['centre'][idx][i0]; near = np.flatnonzero((np.abs(P['centre'][idx][:, 0] - c0[0]) < 1.1) & (np.abs(P['centre'][idx][:, 1] - c0[1]) < 1.1) & (k == 1) & (np.abs(P['centre'][idx][:, 2] - c0[2]) < 1.5))
        for j in near:
            c = P['centre'][idx][j]; nn = n[j]
            if prior == 'ALS':
                h = G['base_hu'][j]; poly = np.array([[c[0]-h, c[1]-h], [c[0]+h, c[1]-h], [c[0]+h, c[1]+h], [c[0]-h, c[1]+h]])
            else:
                u = P['tangent1'][idx][j]; u = u - (u@nn)*nn; u /= np.linalg.norm(u); v = np.cross(nn, u); poly = np.array([(c + .125*(a*u + b*v))[:2] for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]])
            ax.add_patch(MPoly(poly - c0[:2], closed=True, fc='#E6F1FB' if j != i0 else '#B5D4F4', ec='#185FA5', lw=.6)); ax.plot(c[0] - c0[0], c[1] - c0[1], '.', c='#2C2C2A', ms=2)
        # 빈 곳·겹침(위에서 본 넓이, 0.01 m 칸): 이웃 밑면 합집합의 볼록 껍질 안
        g = np.mgrid[-1:1:0.01, -1:1:0.01].reshape(2, -1).T; cov = np.zeros(len(g), int)
        from matplotlib.path import Path as MP
        polys = []
        for j in near:
            c = P['centre'][idx][j]; nn = n[j]
            if prior == 'ALS': h = G['base_hu'][j]; pl = np.array([[c[0]-h, c[1]-h], [c[0]+h, c[1]-h], [c[0]+h, c[1]+h], [c[0]-h, c[1]+h]])
            else: u = P['tangent1'][idx][j]; u = u - (u@nn)*nn; u /= np.linalg.norm(u); v = np.cross(nn, u); pl = np.array([(c + .125*(a*u + b*v))[:2] for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]])
            cov += MP(pl - c0[:2]).contains_points(g); polys.append(pl - c0[:2])
        from scipy.spatial import cKDTree as KT
        dn, _ = KT(P['centre'][idx][near][:, :2] - c0[:2]).query(g); rr = .125 if prior == 'ALS' else .125*abs(n[i0, 2]); inner = (np.abs(g) < .6).all(1) & (dn <= rr)   # 위에서 본 밑면 안에 늘 드는 거리(항공 LiDAR 0.125 m, LoD2 0.125 x |n_z|) 안 자리만 셈: 완전한 이어짐이면 빈 곳 0
        gap = 100*float(((cov == 0) & inner).sum()/max(inner.sum(), 1)); ov = 100*float(((cov >= 2) & inner).sum()/max(inner.sum(), 1))
        ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.set_aspect('equal'); ax.set_title(f'{PN[prior]} 경사 지붕(위에서)', fontsize=8); ax.tick_params(labelsize=6)
        txt.append(f'{PN[prior]}: 기울기 {slope[i0]:.0f}°, 패치 넓이 {P["area"][idx][i0]:.4f} m², 가운데 1.2 m 안·중심 가까운 자리 빈 곳 {gap:.1f} % 겹침 {ov:.1f} %(위에서 본 넓이)')
    fig.text(.5, -.02, ' / '.join(txt), ha='center', fontsize=6); save(fig, 'fig22_column_base', dict(table='t30_column_base', numbers=txt, note='진한 칸 = 가운데 패치, 점 = 패치 중심. 항공 LiDAR 밑면은 수평 칸을 지붕 면으로 올린 것이라 위에서 보면 수평 격자, LoD2 는 면 위 정사각형이 위에서 줄어 보임'))
def tablefigs():
    d = pd.read_csv(TDc/'t21_column_accuracy.csv'); cols = [c for c in d.columns if c.startswith('설정') or c in ('영상 단독', '사전 정보 단독')]
    for tau in (.15, .30):
        fig, axs = plt.subplots(1, 4, figsize=(15, 3.4), sharey=True); txt = []
        for ax, dn in zip(axs, ['LoD2 지붕', 'LoD2 벽', '항공 LiDAR 지붕', '항공 LiDAR 벽']):
            r = d[(d.scope == '10동') & (d.data == dn) & (d.tau == tau) & (d.case == '전체')]
            if not len(r): ax.axis('off'); continue
            v = r[cols].iloc[0].values.astype(float); xs = np.arange(len(cols)); cc = ['#5F5E5A', '#B4B2A9'] + [SC_[c.split('·')[0]] for c in cols[2:]]
            ax.bar(xs, np.nan_to_num(v), color=cc); ax.set_xticks(xs); ax.set_xticklabels([c.replace('설정 ', '').replace('·', ' ') for c in cols], rotation=90, fontsize=5); ax.set_title(dn, fontsize=8)
            txt.append(dn + ' ' + ' '.join(f'{x:.0f}' if np.isfinite(x) else '-' for x in v))
        axs[0].set_ylabel('정확성 %(규칙 B)', fontsize=6); fig.text(.5, -.12, ' / '.join(txt), ha='center', fontsize=5); save(fig, f'tfig_t21_column_accuracy_{int(tau*100):03d}', dict(table='t21_column_accuracy', tau=tau, rows='전체 줄, 10동'))
    d = pd.read_csv(TDc/'t22_column_cf.csv'); fig, axs = plt.subplots(1, 4, figsize=(15, 3.2), sharey=True); txt = []
    for ax, dn in zip(axs, ['LoD2 지붕', 'LoD2 벽', '항공 LiDAR 지붕', '항공 LiDAR 벽']):
        r = d[(d.scope == '10동') & (d.data == dn)]
        if not len(r): ax.axis('off'); continue
        xs = np.arange(len(r))
        for k, (m, cc) in enumerate([('P_015', '#378ADD'), ('R_015', '#1D9E75'), ('F_015', '#2C2C2A')]): ax.plot(xs, r[m].values, marker='o', ms=2, lw=.8, c=cc, label=m[0])
        ax.set_xticks(xs); ax.set_xticklabels([p.replace('설정 ', '').replace('·', ' ') for p in r.plan], rotation=90, fontsize=5); ax.set_title(dn, fontsize=8); txt.append(f"{dn} F {r.F_015.min():.0f}~{r.F_015.max():.0f}")
    axs[0].legend(fontsize=6); fig.text(.5, -.12, ' / '.join(txt), ha='center', fontsize=6); save(fig, 'tfig_t22_column_cf', dict(table='t22_column_cf', tau=.15))
    d = pd.read_csv(TDc/'t24_column_step1.csv'); fig, axs = plt.subplots(1, 3, figsize=(11, 3), sharey=False); keys = [('same_m2', '같다', '#1D9E75'), ('diff_m2', '다르다', '#378ADD'), ('none_lt4_m2', '점 4개 미만', '#EF9F27'), ('none_no_precision_m2', '정밀도 없음', '#D85A30'), ('none_no_prior_height_m2', '사전 정보 높이 없음', '#888780')]; txt = []
    for ax, (pr, sn) in zip(axs, [('LoD2', '지붕'), ('LoD2', '벽'), ('항공 LiDAR', '지붕')]):
        r = d[(d.prior == pr) & (d.surface == sn)]; bot = np.zeros(len(r))
        for k, nm, cc in keys: v = r[k].values; ax.bar(np.arange(len(r)), v, bottom=bot, color=cc, label=nm); bot += v
        ax.set_xticks(np.arange(len(r))); ax.set_xticklabels(r.setting.str.replace('설정 ', ''), fontsize=6); ax.set_title(f'{pr} {sn}', fontsize=8); txt.append(f"{pr} {sn} 다르다 " + ' '.join(f'{x:,.0f}' for x in r.diff_m2) + ' m²')
    axs[0].legend(fontsize=5.5); axs[0].set_ylabel('넓이 m²', fontsize=6); fig.text(.5, -.06, ' / '.join(txt), ha='center', fontsize=6); save(fig, 'tfig_t24_column_step1', dict(table='t24_column_step1'))
    d = pd.read_csv(TDc/'t25_column_move.csv'); JNs = ['두 자료', '영상', '사전 정보(영상 없음)', '사전 정보(영상 틀림)', '목표 없음']
    for pair in d.pair.unique():
        fig, axs = plt.subplots(1, 3, figsize=(11, 3.4)); txt = []
        for ax, (pr, sn) in zip(axs, [('LoD2', '지붕'), ('LoD2', '벽'), ('항공 LiDAR', '지붕')]):
            r = d[(d.prior == pr) & (d.surface == sn) & (d.pair == pair)]; M = np.zeros((5, 5)); Cg = np.full((5, 5), np.nan)
            for _, x in r.iterrows(): M[JNs.index(x.from_), JNs.index(x.to)] = x.area_m2; Cg[JNs.index(x.from_), JNs.index(x.to)] = x.change_pp
            off = M.copy(); np.fill_diagonal(off, 0); ax.imshow(np.log10(off + 1), cmap='Greys'); ax.set_xticks(range(5)); ax.set_yticks(range(5)); ax.set_xticklabels([j[:6] for j in JNs], rotation=90, fontsize=5); ax.set_yticklabels([j[:6] for j in JNs], fontsize=5)
            for a in range(5):
                for b in range(5):
                    if a != b and M[a, b] > 0 and np.isfinite(Cg[a, b]): ax.plot(b, a, marker='^' if Cg[a, b] > 0 else 'v', c='#2E86C1' if Cg[a, b] > 0 else '#C0392B', ms=4)
            ax.set_title(f'{pr} {sn}', fontsize=8); ax.set_xlabel('뒤 설정', fontsize=6); ax.set_ylabel('앞 설정', fontsize=6); txt.append(f"{pr} {sn} 옮긴 넓이 {off.sum():,.0f} m²")
        fig.text(.5, -.04, f'{pair} · 칸 진하기 = 옮긴 넓이(로그), ▲ 정확성 오름 ▼ 내림 · ' + ' / '.join(txt), ha='center', fontsize=6); save(fig, f"tfig_t25_column_move_{pair.replace(' ', '').replace('→', '_')}", dict(table='t25_column_move', pair=pair))
    d = pd.read_csv(TDc/'t26_column_places.csv'); fig, axs = plt.subplots(1, 4, figsize=(13, 3), sharey=True); txt = []
    for ax, dn in zip(axs, ['LoD2 지붕', 'LoD2 벽', '항공 LiDAR 지붕', '항공 LiDAR 벽']):
        r = d[(d.scope == '10동') & (d.data == dn)]
        if not len(r): ax.axis('off'); continue
        pls = [p for p in ['면 안쪽', '면 경계', '건물 가장자리'] if p in set(r.place)]
        for k, s in enumerate(['설정 0', '설정 1-원', '설정 1']):
            v = [r[(r.place == p) & (r.setting == s)].P_015.mean() for p in pls]; ax.bar(np.arange(len(pls)) + (k - 1)*.27, v, width=.27, color=SC_[s], label=s)
        ax.set_xticks(range(len(pls))); ax.set_xticklabels(pls, fontsize=6); ax.set_title(dn, fontsize=8); txt.append(dn + ' ' + ' '.join(f"{x.place[:2]}{x.setting[-3:]} {x.P_015:.0f}" for _, x in r.iterrows()))
    axs[0].legend(fontsize=6); axs[0].set_ylabel('정확성 %(0.15 m)', fontsize=6); fig.text(.5, -.1, ' / '.join(txt), ha='center', fontsize=4.5); save(fig, 'tfig_t26_column_places', dict(table='t26_column_places'))
    d = pd.read_csv(TDc/'t29_column_newface.csv'); fig, axs = plt.subplots(1, 2, figsize=(9, 3)); txt = []
    for ax, pr in zip(axs, ['LoD2', '항공 LiDAR']):
        r = d[(d.scope == '10동') & (d.prior == pr)]; xs = np.arange(len(r)); bot = np.zeros(len(r))
        for nm, cc in [('건물 아님_m2', '#888780'), ('작은 면_m2', '#EF9F27'), ('실제 신축·증축_m2', '#7F77DD')]:
            if nm in r: v = r[nm].fillna(0).values; ax.bar(xs, v, bottom=bot, color=cc, label=nm[:-3]); bot += v
        ax2 = ax.twinx(); ax2.plot(xs, r.P_015.values, 'o-', c='#2C2C2A', ms=3, lw=.8, label='정확성'); ax2.set_ylim(0, 100); ax2.tick_params(labelsize=5)
        ax.set_xticks(xs); ax.set_xticklabels(r.setting.str.replace('설정 ', ''), fontsize=6); ax.set_title(pr, fontsize=8); txt.append(f"{pr} 넓이 " + ' '.join(f'{x:,.0f}' for x in r.new_area_m2) + ' m², 더한 완전성 ' + ' '.join(f'{x:.1f}' for x in r.R_added_015) + ' %p')
    axs[0].legend(fontsize=6); axs[0].set_ylabel('신규 조각 넓이 m²', fontsize=6); fig.text(.5, -.06, ' / '.join(txt), ha='center', fontsize=6); save(fig, 'tfig_t29_column_newface', dict(table='t29_column_newface', note='막대 = 무리 넓이, 선 = 정확성 %(0.15 m)'))
def main(): fig18(); fig20(); fig22(); tablefigs(); jprogress('묶음 차 표 짝 그림 끝')
if __name__ == '__main__': main()

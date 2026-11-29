"""묶음 카 그림: fig23_eval_decomp(t31 전체 줄), fig11_curves_v6(c_curves_v6, 묶음 차 곡선 옅게), fig24_gt_density_*(덧붙임 1 fig12 건물 B0 108580336, 위·옆, 솎기 전·후 1 m²당 밀도),
표 짝 그림 tfig_t21_v6·t22_v6·t25_v6·t26_v6·t29_v6·t32·t33·t34. 그림 안 글 = 짧은 이름, 숫자는 그림 아래 한 줄. 값은 표 CSV 에서(fig24 만 참값 점). 사용: run.sh j34_figs_v6.py"""
from jr_common import *
import pandas as pd
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm; from matplotlib.colors import LogNorm
import j5_eval as J5
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
E6 = json.loads((CJ/'judgerev_v1_eval_v1.json').read_text())
SC0 = '151동' if JS == 'full' else '10동'   # 151동(full): 범위 이름만 바꿈
SUB = '카'; FK = FG/SUB; FK.mkdir(parents=True, exist_ok=True); TK = TD/SUB
DATA = ['LoD2 지붕', 'LoD2 벽', '항공 LiDAR 지붕', '항공 LiDAR 벽']
PL4 = [('설정 0', '판단'), ('설정 1', '판단'), ('—', '영상 단독'), ('—', '사전 정보 단독')]
NOTE = '색은 패치 단위로 칠했고, 수치는 점 단위'
def save(fig, name, meta):
    fig.savefig(FK/f'{name}.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(FK/f'{name}.json', dict(at=now(), figure=name, **meta, scientific_verdict=None)); print('FIG', name, flush=True)
def fig23():
    for tt in ['015', '030']:
        d = pd.read_csv(TK/f't31_eval_decomp_{tt}.csv'); d = d[d.scope == SC0]; fig, axs = plt.subplots(1, 4, figsize=(12, 2.8), sharey=True); txt = []
        for ax, dn in zip(axs, DATA):
            g = d[d.data == dn]; x = np.arange(len(PL4)); w = .15
            for i, (c, lab, col) in enumerate([('P_A', '정확성 A', '#B4B2A9'), ('P_Bpoint', '정확성 B-점', '#185FA5'), ('P_Bpatch', '정확성 B-패치', '#85B7EB'), ('R_before', '완전성 솎기 전', '#F0997B'), ('R_thin', '완전성 솎은 뒤', '#993C1D')]):
                v = [float(g[(g.setting == s) & (g.plan == p)][c].iloc[0]) if len(g[(g.setting == s) & (g.plan == p)]) else np.nan for s, p in PL4]; ax.bar(x + (i - 2)*w, v, w, color=col, label=lab)
            ax.set_xticks(x); ax.set_xticklabels([f'{s} {p}' if s != '—' else p for s, p in PL4], rotation=30, ha='right', fontsize=6); ax.set_title(dn, fontsize=7); ax.set_ylim(0, 100); ax.grid(axis='y', alpha=.2)
            for s, p in PL4:
                r = g[(g.setting == s) & (g.plan == p)]
                if len(r): r = r.iloc[0]; txt.append(f"{dn} {p if s == '—' else s + ' ' + p}: A {r.P_A:.1f} · B-점 {r.P_Bpoint:.1f} · B-패치 {r.P_Bpatch:.1f} · R {r.R_before:.1f}→{r.R_thin:.1f}")
        axs[0].set_ylabel(f'% (τ = 0.{tt[1:]} m)'); h_, l_ = axs[0].get_legend_handles_labels(); fig.legend(h_, l_, loc='upper center', ncol=5, fontsize=6, bbox_to_anchor=(.5, 1.08), frameon=False); fig.text(.5, -.2, '\n'.join([' / '.join(txt[i:i + 4]) for i in range(0, len(txt), 4)]), ha='center', fontsize=4.5)
        save(fig, f'fig23_eval_decomp_{tt}', dict(source=f'tables/카/t31_eval_decomp_{tt}.csv', scope=SC0))
def fig11():
    c = pd.read_csv(TK/'c_curves_v6.csv'); c = c[c.scope == SC0]; plans = (['설정 1·1+2+3단계'] if JS == 'full' else ['설정 0·판단']) + ['설정 1·판단', '영상 단독', '사전 정보 단독'];   # 151동은 설정 1만 셈
    cols = dict(zip(plans, ['#888780', '#378ADD', '#1D9E75', '#D85A30']))
    fig, axs = plt.subplots(3, 4, figsize=(12, 7), sharex=True); txt = []
    for j, dn in enumerate(DATA):
        for i, (new, old, nm) in enumerate([('P', None, '정확성(B-점)'), ('R_thin', 'R_before', '완전성'), ('F_new', 'F_old', 'F')]):
            ax = axs[i, j]
            for pl in plans:
                g = c[(c.data == dn) & (c.plan == pl)]
                if not len(g): continue
                ax.plot(g.tau, g[new], c=cols[pl], lw=1.1, label=pl)
                if old: ax.plot(g.tau, g[old], c=cols[pl], lw=.8, alpha=.3)
            ax.set_ylim(0, 100); ax.grid(alpha=.15); ax.set_title(f'{dn} · {nm}', fontsize=7)
        g = c[(c.data == dn) & (c.plan == '설정 1·판단') & (np.isclose(c.tau, .15))]
        if len(g): r = g.iloc[0]; txt.append(f'{dn} 설정 1 판단 0.15 m: R {r.R_before:.1f}→{r.R_thin:.1f}, F {r.F_old:.1f}→{r.F_new:.1f}')
    axs[0, -1].legend(fontsize=5); [axs[-1, j].set_xlabel('τ (m)') for j in range(4)]; fig.text(.5, -.03, ('옅은 선 = 솎기 전' if JS == 'full' else '옅은 선 = 묶음 차(솎기 전)') + ' · ' + ' / '.join(txt), ha='center', fontsize=5)
    save(fig, 'fig11_curves_v6', dict(source='tables/카/c_curves_v6.csv', scope=SC0))
def fig24():
    bid = 'DEBY_LOD2_108580336'; SB, B = J5.sites_of_scope(); site = next(s for s, bl in SB.items() if bid in bl); G = J5.gt_site(SB[site], B); b = G['bpt']; X = G['xyz'][b].astype(np.float64); nm = G['bname'][b]; del G
    th = np.load(JR/'eval_v6'/'thin_10.npz'); keep = th['keep_0050'][th['site'] == site]; assert len(keep) == len(X); m = nm == bid; R = E6['density_radius_m'][0]
    Xa = X[m]; Xk = X[m & keep]; da = cKDTree(Xa).query_ball_point(Xa, R, return_length=True, workers=24)/(np.pi*R*R); dk = cKDTree(Xk).query_ball_point(Xk, R, return_length=True, workers=24)/(np.pi*R*R)
    lo, hi = np.percentile(np.r_[da, dk], [1, 99]); nrm = LogNorm(max(lo, 1), hi); fig, axs = plt.subplots(2, 2, figsize=(9, 7))
    for j, (P_, d_, t_) in enumerate([(Xa, da, '솎기 전'), (Xk, dk, '5 cm 솎은 뒤')]):
        o = np.argsort(P_[:, 2]); axs[0, j].scatter(P_[o, 0], P_[o, 1], c=d_[o], s=.2, cmap='viridis', norm=nrm, linewidths=0); axs[0, j].set_aspect('equal'); axs[0, j].set_title(f'{t_} · 위', fontsize=7)
        o = np.argsort(P_[:, 1]); sc = axs[1, j].scatter(P_[o, 0], P_[o, 2], c=d_[o], s=.2, cmap='viridis', norm=nrm, linewidths=0); axs[1, j].set_aspect('equal'); axs[1, j].set_title(f'{t_} · 옆(남쪽에서)', fontsize=7)
    for ax in axs.ravel(): ax.tick_params(labelsize=5)
    fig.colorbar(sc, ax=axs, shrink=.6, label='1 m²당 점 수')
    q = lambda v: np.percentile(v, [5, 50, 95]); a_, k_ = q(da), q(dk)
    fig.text(.45, .02, f'B0 108580336 참값 건물 점 {len(Xa):,} → {len(Xk):,} · 밀도 5/50/95 백분위 {a_[0]:.0f}/{a_[1]:.0f}/{a_[2]:.0f} → {k_[0]:.0f}/{k_[1]:.0f}/{k_[2]:.0f} (반지름 {R} m 공)', ha='center', fontsize=6)
    save(fig, 'fig24_gt_density_B0_108580336', dict(building=bid, site=site, points_before=int(len(Xa)), points_after=int(len(Xk)), density_q_before=a_.tolist(), density_q_after=k_.tolist()))
def tfigs():
    d = pd.read_csv(TK/'t21_column_accuracy_v6.csv'); dp = pd.read_csv(TK/'t21_column_accuracy_v6_patch.csv'); d = d[(d.scope == SC0) & (d.tau == .15) & (d.case == '전체')]; dp = dp[(dp.scope == SC0) & (dp.tau == .15) & (dp.case == '전체')]
    cols = [c for c in d.columns if '·' in c or c.endswith('단독')]; fig, axs = plt.subplots(1, 4, figsize=(13, 2.6), sharey=True); txt = []
    for ax, dn in zip(axs, DATA):
        v = d[d.data == dn][cols].iloc[0].to_numpy(float); vp = dp[dp.data == dn][cols].iloc[0].to_numpy(float); x = np.arange(len(cols)); ax.bar(x - .2, v, .4, color='#185FA5', label='B-점(본)'); ax.bar(x + .2, vp, .4, color='#85B7EB', label='B-패치(부록)')
        ax.set_xticks(x); ax.set_xticklabels(cols, rotation=90, fontsize=4); ax.set_title(dn, fontsize=7); ax.set_ylim(0, 100); ax.grid(axis='y', alpha=.2); txt.append(f'{dn} 설정 1 판단 B-점 {v[cols.index("설정 1·판단")]:.1f} B-패치 {vp[cols.index("설정 1·판단")]:.1f}')
    axs[0].legend(fontsize=5); axs[0].set_ylabel('정확성 % (0.15 m)'); fig.text(.5, -.25, ' / '.join(txt), ha='center', fontsize=5); save(fig, 'tfig_t21_column_accuracy_v6', dict(table='t21_column_accuracy_v6, _patch', rows='전체, 10동, 0.15 m'))
    d = pd.read_csv(TK/'t22_column_cf_v6.csv'); d = d[d.scope == SC0]; fig, axs = plt.subplots(1, 4, figsize=(13, 2.6), sharey=True); txt = []
    for ax, dn in zip(axs, DATA):
        g = d[d.data == dn]; x = np.arange(len(g)); ax.plot(x, g.P_015, 'o-', ms=2, lw=.8, c='#185FA5', label='P'); ax.plot(x, g.R_015, 'o-', ms=2, lw=.8, c='#993C1D', label='R 솎은 뒤'); ax.plot(x, g.R_old_015, '.-', ms=2, lw=.6, c='#F0997B', alpha=.6, label='R 솎기 전'); ax.plot(x, g.F_015, 's-', ms=2, lw=.8, c='#2C2C2A', label='F')
        ax.set_xticks(x); ax.set_xticklabels(g.plan, rotation=90, fontsize=4); ax.set_title(dn, fontsize=7); ax.set_ylim(0, 100); ax.grid(alpha=.2)
        r = g[g.plan == '설정 1·판단']
        if len(r): r = r.iloc[0]; txt.append(f'{dn} 설정 1 판단 P {r.P_015:.1f} R {r.R_old_015:.1f}→{r.R_015:.1f} F {r.F_old_015:.1f}→{r.F_015:.1f}')
    axs[0].legend(fontsize=5); fig.text(.5, -.25, ' / '.join(txt), ha='center', fontsize=5); save(fig, 'tfig_t22_column_cf_v6', dict(table='t22_column_cf_v6', tau=.15))
    if (TK/'t25_column_move_v6.csv').exists():   # 151동은 t25 없음
        d = pd.read_csv(TK/'t25_column_move_v6.csv'); d = d[d.moved]; g = d.groupby(['prior', 'surface', 'pair', 'direction'], as_index=False).area_m2.sum(); fig, ax = plt.subplots(figsize=(8, 2.6)); keys = list(dict.fromkeys(zip(g.prior, g.surface, g.pair))); x = np.arange(len(keys)); txt = []
        for i, (dr, col) in enumerate([('오름', '#1D9E75'), ('내림', '#D85A30'), ('같음', '#B4B2A9'), ('잴 수 없음', '#D3D1C7')]):
            v = [g[(g.prior == a) & (g.surface == b) & (g.pair == c) & (g.direction == dr)].area_m2.sum() for a, b, c in keys]; ax.bar(x + (i - 1.5)*.2, v, .2, color=col, label=dr)
        ax.set_xticks(x); ax.set_xticklabels([f'{a} {b} {c}' for a, b, c in keys], rotation=35, ha='right', fontsize=5); ax.set_ylabel('옮긴 넓이 m²'); ax.legend(fontsize=5); ax.grid(axis='y', alpha=.2)
        fig.text(.5, -.25, '값 = 묶음 차 t25(정확성이 이미 점 단위)', ha='center', fontsize=6); save(fig, 'tfig_t25_column_move_v6', dict(table='t25_column_move_v6'))
    d = pd.read_csv(TK/'t26_column_places_v6.csv'); d = d[d.scope == SC0]; fig, ax = plt.subplots(figsize=(8, 2.6)); keys = list(dict.fromkeys(zip(d.data, d.place))); x = np.arange(len(keys)); txt = []
    for i, s in enumerate(['설정 0', '설정 1-원', '설정 1']):
        v = [d[(d.data == a) & (d.place == b) & (d.setting == s)].P_015.sum() if len(d[(d.data == a) & (d.place == b) & (d.setting == s)]) else np.nan for a, b in keys]; ax.bar(x + (i - 1)*.27, v, .27, label=s)
    ax.set_xticks(x); ax.set_xticklabels([f'{a} {b}' for a, b in keys], rotation=35, ha='right', fontsize=5); ax.set_ylim(0, 100); ax.set_ylabel('정확성 % (0.15 m)'); ax.legend(fontsize=5); ax.grid(axis='y', alpha=.2)
    fig.text(.5, -.25, '값 = 묶음 차 t26 과 같음(B-점)', ha='center', fontsize=6); save(fig, 'tfig_t26_column_places_v6', dict(table='t26_column_places_v6'))
    d = pd.read_csv(TK/'t29_column_newface_v6.csv'); d = d[d.scope == SC0]; fig, axs = plt.subplots(1, 2, figsize=(9, 2.6)); txt = []
    for ax, pr in zip(axs, ['LoD2', '항공 LiDAR']):
        g = d[d.prior == pr]; x = np.arange(len(g)); ax.bar(x - .2, g.R_added_old_015, .4, color='#F0997B', label='더한 완전성 솎기 전'); ax.bar(x + .2, g.R_added_015, .4, color='#993C1D', label='솎은 뒤')
        ax.set_xticks(x); ax.set_xticklabels(g.setting, fontsize=6); ax.set_title(pr, fontsize=7); ax.set_ylabel('%p (0.15 m)'); ax.grid(axis='y', alpha=.2); txt += [f'{pr} {r.setting} {r.R_added_old_015:.2f}→{r.R_added_015:.2f}' for r in g.itertuples()]
    axs[0].legend(fontsize=5); fig.text(.5, -.12, ' / '.join(txt), ha='center', fontsize=5); save(fig, 'tfig_t29_column_newface_v6', dict(table='t29_column_newface_v6'))
    if (TK/'t32_eval_sensitivity.csv').exists():
        d = pd.read_csv(TK/'t32_eval_sensitivity.csv'); d = d[d.variant != '본(r_g, 반지름 0.125 m, 5 cm)']; fig, axs = plt.subplots(1, 3, figsize=(13, 3), sharey=True); vs = list(dict.fromkeys(d.variant)); keys = list(dict.fromkeys(zip(d.data, d.plan))); x = np.arange(len(keys)); txt = []
        for ax, c, nm in zip(axs, ['dP_pp', 'dR_pp', 'dF_pp'], ['정확성 차이', '완전성 차이', 'F 차이']):
            for i, v in enumerate(vs):
                y = [d[(d.data == a) & (d.plan == b) & (d.variant == v)][c].sum() for a, b in keys]; ax.bar(x + (i - len(vs)/2 + .5)*.15, y, .15, label=v)
            ax.set_xticks(x); ax.set_xticklabels([f'{a} {b}' for a, b in keys], rotation=90, fontsize=4); ax.set_title(nm + ' (%p, 0.15 m)', fontsize=7); ax.grid(axis='y', alpha=.2); ax.axhline(0, c='k', lw=.4)
        txt = [f'{v}: |dF| 최대 {d[d.variant == v].dF_pp.abs().max():.2f} %p' for v in vs]; axs[0].legend(fontsize=5); fig.text(.5, -.3, ' / '.join(txt), ha='center', fontsize=6); save(fig, 'tfig_t32_eval_sensitivity', dict(table='t32_eval_sensitivity'))
    if (TK/'t33_timing_summary.csv').exists():
        d = pd.read_csv(TK/'t33_timing_summary.csv'); d['lab'] = d.part + ' ' + d.stage + ' ' + d.prior.astype(str); d = d.sort_values('seconds'); fig, ax = plt.subplots(figsize=(8, max(2.5, .16*len(d))))
        ax.barh(np.arange(len(d)), d.seconds, color='#378ADD'); ax.set_yticks(np.arange(len(d))); ax.set_yticklabels(d.lab, fontsize=4.5); ax.set_xlabel('초'); ax.grid(axis='x', alpha=.2)
        fig.text(.5, -.02, f'합 {d.seconds.sum():.0f} s (함께 돌린 몫 포함한 단순 합)', ha='center', fontsize=6); save(fig, 'tfig_t33_timing', dict(table='t33_timing_summary'))
    d = pd.read_csv(TK/'t34_gt_density.csv'); fig, ax = plt.subplots(figsize=(8, 2.6)); keys = list(dict.fromkeys(zip(d.scope, d.site, d.surface))); x = np.arange(len(keys))
    for i, (c, col, lab) in enumerate([('before', '#F0997B', '솎기 전'), ('after', '#993C1D', '솎은 뒤')]):
        g = [d[(d.scope == a) & (d.site == b) & (d.surface == s)].iloc[0] for a, b, s in keys]; med = [r[f'{c}_median'] for r in g]; lo = [r[f'{c}_median'] - r[f'{c}_p05'] for r in g]; hi = [r[f'{c}_p95'] - r[f'{c}_median'] for r in g]
        ax.bar(x + (i - .5)*.38, med, .38, yerr=[lo, hi], color=col, label=lab, error_kw=dict(lw=.5, capsize=1))
    ax.set_yscale('log'); ax.set_xticks(x); ax.set_xticklabels([f'{b} {s}' for a, b, s in keys], rotation=35, ha='right', fontsize=5); ax.set_ylabel('1 m²당 점 수(중앙, 5~95 백분위)'); ax.legend(fontsize=5); ax.grid(axis='y', alpha=.2)
    fig.text(.5, -.3, ' / '.join(f'{r.site} {r.surface} {r.before_median:.0f}→{r.after_median:.0f}' for r in d.itertuples()), ha='center', fontsize=5); save(fig, 'tfig_t34_gt_density', dict(table='t34_gt_density'))
if __name__ == '__main__':
    T = Timer(); which = sys.argv[1:] or ['fig23', 'fig11', 'tfigs', 'fig24']
    for w in which: globals()[w]()
    print('FIGS-DONE', round(T.s()), flush=True)

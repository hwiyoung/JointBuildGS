"""묶음 타-2 그림(덧붙임 5 빠진 것): fig25_sens_lines_v7(t34 + t34_v7, 파라미터 다섯 칸: 높이·흩어짐·비율·최소 표본·고리 점 수), 표 짝 그림 tfig_t35_sens_newface_v7·tfig_t35_sens_stages_v7·tfig_t38_raised_unobserved_더한두동.
그림 안 글 = 짧은 이름, 숫자는 그림 아래 한 줄. -> /docs/figures/타-2/. 사용: run.sh j51_figs_ring.py"""
from jr_common import *
import pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
import j46_figs_sens as F46
FT = FG/'타-2'; FT.mkdir(parents=True, exist_ok=True); TT = TD/'타-2'; T5 = TD/'타'; TF = Path('/docs/full/tables/타-2')
DATA, DC, GC = F46.DATA, F46.DC, F46.GC
RING = ('고리 점 수 배율', [0.67, 1.0, 1.33, 2.0], 1.0); RN = {0.67: '고리 ×0.67', 1.0: '본값', 1.33: '고리 ×1.33', 2.0: '고리 ×2'}
def save(fig, name, meta):
    fig.savefig(FT/f'{name}.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(FT/f'{name}.json', dict(at=now(), figure=name, **meta, scientific_verdict=None)); print('FIG', name, flush=True)
def fig25():
    d5 = pd.read_csv(T5/'t34_sens_overall.csv'); d7 = pd.read_csv(TT/'t34_sens_overall_v7.csv'); d5 = d5[d5.scope == '10동']; d7 = d7[d7.scope == '10동']
    PAR = F46.PAR + [RING]; fig, axs = plt.subplots(3, 5, figsize=(15, 7)); txt = []
    for j, (p, vals, base) in enumerate(PAR):
        for i, (m, nm) in enumerate([('P_015', '정확성'), ('R_015', '완전성'), ('F_015', 'F')]):
            ax = axs[i, j]
            for dn in DATA:
                if p == RING[0]: y = [float(d7[(d7.data == dn) & (d7.variant == RN[v])][m].iloc[0]) for v in vals]
                else: y = [float(d5[(d5.data == dn) & (d5.variant == F46.vname(p, v, base))][m].iloc[0]) if len(d5[(d5.data == dn) & (d5.variant == F46.vname(p, v, base))]) else np.nan for v in vals]
                ax.plot(vals, y, 'o-', ms=2.5, lw=1, c=DC[dn], label=dn)
            ax.axvline(base, c='k', lw=.5, ls=':'); ax.set_title(f'{p} · {nm}', fontsize=7); ax.grid(alpha=.2)
        g = d7[d7.variant.str.startswith('고리')] if p == RING[0] else d5[d5.variant.str.startswith(p)]; txt.append(f'{p}: |dF| 최대 {g.dF_015.abs().max():.2f} %p')
    axs[0, 0].legend(fontsize=5); [axs[-1, j].set_xlabel(p) for j, (p, _, _) in enumerate(PAR)]
    fig.text(.5, -.02, '10동, 0.15 m, 판단 판 · ' + ' / '.join(txt), ha='center', fontsize=6)
    save(fig, 'fig25_sens_lines_v7', dict(source=['tables/타/t34_sens_overall.csv', 'tables/타-2/t34_sens_overall_v7.csv'], scope='10동', tau=.15))
def tfigs():
    d = pd.read_csv(TT/'t35_sens_newface_v7.csv'); d = d[d.scope == '10동']; fig, axs = plt.subplots(1, 2, figsize=(9, 3)); txt = []
    for ax, pr in zip(axs, ['LoD2', '항공 LiDAR']):
        g = d[d.prior == pr]; x = np.arange(len(g)); bot = np.zeros(len(g))
        for gn in ['건물 아님', '작은 면', '실제 신축·증축']:
            v = g[f'{gn}_m2'].fillna(0).to_numpy(); ax.bar(x, v, .6, bottom=bot, color=GC[gn], label=gn); bot += v
        ax2 = ax.twinx(); ax2.plot(x, g.R_added_015, 'ko-', ms=2, lw=.8); ax2.set_ylabel('더한 완전성 %p', fontsize=6)
        ax.set_xticks(x); ax.set_xticklabels(g.variant, rotation=35, ha='right', fontsize=5.5); ax.set_title(pr, fontsize=7); ax.set_ylabel('신규 넓이 m²')
        txt += [f'{pr} {r.variant} {r.new_area_m2:.1f} m²' for r in g.itertuples()]
    axs[0].legend(fontsize=5); fig.text(.5, -.15, ' / '.join(txt), ha='center', fontsize=4.5, wrap=True); save(fig, 'tfig_t35_sens_newface_v7', dict(table='t35_sens_newface_v7', scope='10동'))
    d = pd.read_csv(TT/'t35_sens_stages_v7.csv'); d = d[d.scope == '10동']; g = d.groupby(['prior', 'variant'], sort=False)[['cand_m2', 'b_pass_m2', 'step3_pass_m2', 'final_m2']].sum().reset_index()
    fig, ax = plt.subplots(figsize=(8, 3)); x = np.arange(len(g))
    for i, (c, col) in enumerate([('cand_m2', '#D3D1C7'), ('b_pass_m2', '#85B7EB'), ('step3_pass_m2', '#378ADD'), ('final_m2', '#0C447C')]): ax.bar(x + (i - 1.5)*.2, g[c], .2, color=col, label=c.replace('_m2', ''))
    ax.set_xticks(x); ax.set_xticklabels([f'{a} {b}' for a, b in zip(g.prior, g.variant)], rotation=45, ha='right', fontsize=5); ax.set_ylabel('m²'); ax.legend(fontsize=5); ax.grid(axis='y', alpha=.2)
    fig.text(.5, -.28, '10동, 지붕 + 벽 · ⓑ 통과 ' + ' / '.join(f'{a} {b} {v:,.0f}' for a, b, v in zip(g.prior, g.variant, g.b_pass_m2)) + ' m²', ha='center', fontsize=5, wrap=True)
    save(fig, 'tfig_t35_sens_stages_v7', dict(table='t35_sens_stages_v7', scope='10동'))
    d = pd.read_csv(TF/'t38_raised_unobserved_더한두동_151판정.csv'); fig, ax = plt.subplots(figsize=(8, 2.6)); x = np.arange(len(d)); bot = np.zeros(len(d))
    for c, col, lab in [('raised_m2', '#D85A30', '위(올라감)'), ('lowered_m2', '#378ADD', '아래'), ('not_checkable_m2', '#D3D1C7', '확인 불가')]: ax.bar(x, d[c], .6, bottom=bot, color=col, label=lab); bot += d[c].to_numpy()
    ax.set_xticks(x); ax.set_xticklabels([f'{a} {b} {c}' for a, b, c in zip(d.prior, d.surface, d.judgment)], rotation=40, ha='right', fontsize=5); ax.set_ylabel('변화 패치 넓이 m²'); ax.legend(fontsize=5)
    u = d[d.judgment.str.startswith('미관측')]; fig.text(.5, -.35, '더한 두 동(151동 판정), 설정 1 · 미관측: ' + ' / '.join(f'{r.prior} {r.surface} 위 {r.raised_m2:.1f} 아래 {r.lowered_m2:.1f} m²' for r in u.itertuples()), ha='center', fontsize=6)
    save(fig, 'tfig_t38_raised_unobserved_더한두동', dict(table='full/tables/타-2/t38_raised_unobserved_더한두동_151판정'))
if __name__ == '__main__':
    T = Timer(); fig25(); tfigs(); jprogress(f'묶음 타-2 그림 넷 끝, {T.s():.0f} s')

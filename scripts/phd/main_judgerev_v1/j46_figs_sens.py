"""묶음 타 그림: fig25_sens_lines(t34), fig26_scatter_hist(t37, jr/sens/scatter.npz), fig27_sens_examples(흩어짐 0.10 대 0.30 에서 신규 판정이 가장 많이 달라진 건물 둘, 위에서, 덧붙임 1 무리 색 — 참값은 무리 색에만),
표 짝 그림 tfig_t35_sens_newface·tfig_t35_sens_stages·tfig_t36_sens_categories·tfig_t37_valley·tfig_t38_raised_unobserved. 그림 안 글 = 짧은 이름, 숫자는 그림 아래 한 줄. 사용: run.sh j46_figs_sens.py [이름 ...]"""
from jr_common import *
import pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
import j11_tables as J11
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
SUB = '타'; FT = FG/SUB; FT.mkdir(parents=True, exist_ok=True); TT = TD/SUB
DATA = ['LoD2 지붕', 'LoD2 벽', '항공 LiDAR 지붕', '항공 LiDAR 벽']; DC = dict(zip(DATA, ['#185FA5', '#85B7EB', '#993C1D', '#F0997B']))
PAR = [('높이', [2.0, 2.5, 3.0], 2.5), ('흩어짐', [0.10, 0.15, 0.20, 0.30], 0.15), ('비율', [0.3, 0.5, 0.7], 0.5), ('최소 표본', [2, 4, 8], 4)]
GC = {'건물 아님': '#B4B2A9', '작은 면': '#EF9F27', '실제 신축·증축': '#1D9E75', '-': '#D3D1C7'}
def save(fig, name, meta):
    fig.savefig(FT/f'{name}.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(FT/f'{name}.json', dict(at=now(), figure=name, **meta, scientific_verdict=None)); print('FIG', name, flush=True)
def vname(p, v, base): return '본값' if v == base else (f'{p} {v:.2f}' if p == '흩어짐' else (f'{p} {int(v)}' if p == '최소 표본' else f'{p} {v}'))
def fig25():
    d = pd.read_csv(TT/'t34_sens_overall.csv'); d = d[d.scope == '10동']; fig, axs = plt.subplots(3, 4, figsize=(12, 7)); txt = []
    for j, (p, vals, base) in enumerate(PAR):
        for i, (m, nm) in enumerate([('P_015', '정확성'), ('R_015', '완전성'), ('F_015', 'F')]):
            ax = axs[i, j]
            for dn in DATA:
                y = [float(d[(d.data == dn) & (d.variant == vname(p, v, base))][m].iloc[0]) if len(d[(d.data == dn) & (d.variant == vname(p, v, base))]) else np.nan for v in vals]; ax.plot(vals, y, 'o-', ms=2.5, lw=1, c=DC[dn], label=dn)
            ax.axvline(base, c='k', lw=.5, ls=':'); ax.set_title(f'{p} · {nm}', fontsize=7); ax.grid(alpha=.2)
        g = d[d.variant.str.startswith(p)]; txt.append(f'{p}: |dF| 최대 {g.dF_015.abs().max():.2f} %p')
    axs[0, 0].legend(fontsize=5); [axs[-1, j].set_xlabel(p) for j, (p, _, _) in enumerate(PAR)]; fig.text(.5, -.02, '10동, 0.15 m, 판단 판 · ' + ' / '.join(txt), ha='center', fontsize=6)
    save(fig, 'fig25_sens_lines', dict(source='tables/타/t34_sens_overall.csv', scope='10동', tau=.15))
def fig26():
    z = np.load(JR/'sens'/'scatter.npz'); fig, axs = plt.subplots(2, 4, figsize=(13, 5)); txt = []; b = np.arange(0, .6 + 1e-9, .01); br = np.logspace(-1, 2, 61)
    for j, (p, kk, sn) in enumerate([('LoD2', 1, '지붕'), ('LoD2', 2, '벽'), ('ALS', 1, '지붕'), ('ALS', 2, '벽')]):
        sn_, un_ = z[f'new|{p}|{kk}|10동|s'], z[f'new|{p}|{kk}|10동|u']; sp, up = z[f'prior|{p}|{kk}|s'], z[f'prior|{p}|{kk}|u']; ax = axs[0, j]
        ax.hist(np.clip(sn_, 0, .6), b, density=True, histtype='step', lw=1, color='#993C1D', label='신규 후보'); ax.hist(np.clip(sp, 0, .6), b, density=True, histtype='step', lw=1, color='#185FA5', label='사전 정보 ① 일치')
        [ax.axvline(x, c='k', lw=.4, ls=':') for x in (.10, .15, .20, .30)]; ax.set_title(f'{PN[p]} {sn} · 흩어짐 s (m)', fontsize=7); ax.grid(alpha=.15)
        ax = axs[1, j]; r1 = sn_/un_; r2 = sp/up; ax.hist(r1[np.isfinite(r1)], br, density=True, histtype='step', lw=1, color='#993C1D'); ax.hist(r2[np.isfinite(r2)], br, density=True, histtype='step', lw=1, color='#185FA5'); ax.set_xscale('log'); ax.set_title(f'{PN[p]} {sn} · s ÷ u', fontsize=7); ax.grid(alpha=.15)
        txt.append(f'{PN[p]} {sn} 중앙 s {np.median(sn_):.3f} / {np.median(sp):.3f} m')
    axs[0, 0].legend(fontsize=5); fig.text(.5, -.02, '10동, 참값 없음 · 빨강 신규 후보(ⓐ 통과, 고리 성립), 파랑 사전 정보 패치(① 일치, 표본) · 점선 0.10·0.15·0.20·0.30 m · ' + ' / '.join(txt), ha='center', fontsize=5.5)
    save(fig, 'fig26_scatter_hist', dict(source='jr/sens/scatter.npz, tables/타/t37_scatter_dist.csv', scope='10동'))
def fig27():
    B = dict(buildings(JS)); Bf = buildings('full'); B.update({b: Bf[b] for b in json.loads((JR/'cases_added.json').read_text())['added']}); H0 = J11.R3['new_face_groups']['small_face']['horizontal_m'][0]; meta = {}
    prior = 'LoD2'; z = np.load(JR/'sens'/f'newstate_{prior}.npz'); a = z['state|흩어짐 0.10'] == 4; c = z['state|흩어짐 0.30'] == 4; bn = z['building']; dif = a != c
    top = pd.Series(bn[dif]).value_counts().index[:2].tolist(); fig, axs = plt.subplots(2, 2, figsize=(10, 9)); txt = []
    for i, b_ in enumerate(top):
        mb = bn == b_
        for j, (m, lab) in enumerate([(a, '흩어짐 0.10'), (c, '흩어짐 0.30')]):
            ax = axs[i, j]; sel = mb & m; X = z['target'][sel]; ax.scatter(z['xyz'][mb][:, 0], z['xyz'][mb][:, 1], s=.05, c='#F1EFE8', linewidths=0)
            if sel.any():
                gr, _, _ = J11.groups_of(dict(c=X, building=bn[sel]), prior, B, [H0]); g = gr[H0]
                for gi, gn in {0: '건물 아님', 1: '작은 면', 2: '실제 신축·증축'}.items():
                    mm = g == gi
                    if mm.any(): ax.scatter(X[mm, 0], X[mm, 1], s=1.2, c=GC[gn], linewidths=0, label=f'{gn} {mm.sum()*.0625:.0f} m²')
                txt.append(f"{b_.replace('DEBY_LOD2_', '')} {lab}: " + ', '.join(f'{gn} {(g == gi).sum()*.0625:.0f}' for gi, gn in {0: '건물 아님', 1: '작은 면', 2: '실제 신축·증축'}.items()) + ' m²')
            ax.set_aspect('equal'); ax.set_title(f"{b_.replace('DEBY_LOD2_', '')} · {lab}", fontsize=7); ax.tick_params(labelsize=5); ax.legend(fontsize=5, markerscale=6, loc='upper right')
        meta[b_] = dict(differ_samples=int((dif & mb).sum()))
    fig.text(.5, .04, 'LoD2 갈래, 판단 판 신규 조각(위에서), 회색 = 그 건물 신규 표본점 · ' + ' / '.join(txt), ha='center', fontsize=5.5, wrap=True)
    save(fig, 'fig27_sens_examples', dict(prior=prior, buildings=meta, groups='덧붙임 1 세 무리(참값 = 색에만)'))
def tfigs():
    d = pd.read_csv(TT/'t35_sens_newface.csv'); d = d[d.scope == '10동']; fig, axs = plt.subplots(1, 2, figsize=(11, 3)); txt = []
    for ax, pr in zip(axs, ['LoD2', '항공 LiDAR']):
        g = d[d.prior == pr]; x = np.arange(len(g)); bot = np.zeros(len(g))
        for gn in ['건물 아님', '작은 면', '실제 신축·증축']:
            v = g[f'{gn}_m2'].fillna(0).to_numpy(); ax.bar(x, v, .6, bottom=bot, color=GC[gn], label=gn); bot += v
        ax2 = ax.twinx(); ax2.plot(x, g.R_added_015, 'ko-', ms=2, lw=.8); ax2.set_ylabel('더한 완전성 %p', fontsize=6); ax.set_xticks(x); ax.set_xticklabels(g.variant, rotation=35, ha='right', fontsize=5.5); ax.set_title(pr, fontsize=7); ax.set_ylabel('신규 넓이 m²')
        txt += [f'{pr} {r.variant} {r.new_area_m2:.0f} m²' for r in g.itertuples()]
    axs[0].legend(fontsize=5); fig.text(.5, -.15, ' / '.join(txt), ha='center', fontsize=4.5, wrap=True); save(fig, 'tfig_t35_sens_newface', dict(table='t35_sens_newface', scope='10동'))
    d = pd.read_csv(TT/'t35_sens_stages.csv'); d = d[d.scope == '10동']; g = d.groupby(['prior', 'variant'], sort=False)[['cand_m2', 'b_pass_m2', 'step3_pass_m2', 'final_m2']].sum().reset_index(); fig, ax = plt.subplots(figsize=(10, 3)); x = np.arange(len(g))
    for i, (c, col) in enumerate([('cand_m2', '#D3D1C7'), ('b_pass_m2', '#85B7EB'), ('step3_pass_m2', '#378ADD'), ('final_m2', '#0C447C')]): ax.bar(x + (i - 1.5)*.2, g[c], .2, color=col, label=c.replace('_m2', ''))
    ax.set_xticks(x); ax.set_xticklabels([f'{a} {b}' for a, b in zip(g.prior, g.variant)], rotation=45, ha='right', fontsize=5); ax.set_ylabel('m²'); ax.legend(fontsize=5); ax.grid(axis='y', alpha=.2)
    fig.text(.5, -.25, '10동, 지붕 + 벽 · 후보 → ⓑ 통과 → ③ 통과 → 최종', ha='center', fontsize=6); save(fig, 'tfig_t35_sens_stages', dict(table='t35_sens_stages', scope='10동'))
    d = pd.read_csv(TT/'t36_sens_categories.csv'); d = d[(d.scope == '10동') & (d.plan == '판단')]; vs = ['비율 0.3', '본값', '비율 0.7', '최소 표본 2', '최소 표본 8']; fig, axs = plt.subplots(1, 4, figsize=(13, 2.8), sharey=True); txt = []
    for ax, dn in zip(axs, DATA):
        g = d[d.data == dn].set_index('variant')
        for cn, col in [('일치', '#1D9E75'), ('변화', '#378ADD'), ('미관측', '#EF9F27'), ('오관측', '#D85A30')]:
            y = [g.loc[v, f'P_{cn}_015'] if v in g.index else np.nan for v in vs]; ax.plot(range(len(vs)), y, 'o-', ms=2, lw=.8, c=col, label=cn)
        ax.set_xticks(range(len(vs))); ax.set_xticklabels(vs, rotation=35, ha='right', fontsize=5.5); ax.set_title(dn, fontsize=7); ax.grid(alpha=.2)
        if '본값' in g.index: txt.append(f"{dn} 변화 {g.loc['비율 0.3', 'P_변화_015']:.1f}/{g.loc['본값', 'P_변화_015']:.1f}/{g.loc['비율 0.7', 'P_변화_015']:.1f}" if '비율 0.3' in g.index else dn)
    axs[0].legend(fontsize=5); axs[0].set_ylabel('정확성 % (0.15 m)'); fig.text(.5, -.25, '10동, 판단 판 · ' + ' / '.join(txt), ha='center', fontsize=5.5); save(fig, 'tfig_t36_sens_categories', dict(table='t36_sens_categories', scope='10동'))
    d = pd.read_csv(TT/'t37_valley.csv'); fig, ax = plt.subplots(figsize=(8, 2.6)); x = np.arange(len(d))
    for i, (c, col) in enumerate([('share_le_010', '#D3D1C7'), ('share_le_015', '#85B7EB'), ('share_le_020', '#378ADD'), ('share_le_030', '#0C447C')]): ax.bar(x + (i - 1.5)*.2, d[c], .2, color=col, label=c.replace('share_le_0', '≤ 0.').replace('0.', '0.', 1))
    ax.set_xticks(x); ax.set_xticklabels([f'{a} {b} {c} {s}' for a, b, c, s in zip(d.group, d.prior, d.surface, d.scope)], rotation=40, ha='right', fontsize=4.5); ax.set_ylabel('흩어짐 이하 비율 %'); ax.legend(fontsize=5)
    fig.text(.5, -.35, ' / '.join(f'{r.group} {r.prior} {r.surface} {r.scope} 골짜기 {r.valley_m}' for r in d.itertuples()), ha='center', fontsize=4, wrap=True); save(fig, 'tfig_t37_valley', dict(table='t37_valley'))
    d = pd.read_csv(TT/'t38_raised_unobserved.csv'); fig, ax = plt.subplots(figsize=(8, 2.6)); x = np.arange(len(d)); bot = np.zeros(len(d))
    for c, col, lab in [('raised_m2', '#D85A30', '위(올라감)'), ('lowered_m2', '#378ADD', '아래'), ('not_checkable_m2', '#D3D1C7', '확인 불가')]: ax.bar(x, d[c], .6, bottom=bot, color=col, label=lab); bot += d[c].to_numpy()
    ax.set_xticks(x); ax.set_xticklabels([f'{a} {b} {c}' for a, b, c in zip(d.prior, d.surface, d.judgment)], rotation=40, ha='right', fontsize=5); ax.set_ylabel('변화 패치 넓이 m²'); ax.legend(fontsize=5)
    u = d[d.judgment.str.startswith('미관측')]; fig.text(.5, -.35, '10동, 설정 1 · 미관측: ' + ' / '.join(f'{r.prior} {r.surface} 위 {r.raised_m2:.1f} 아래 {r.lowered_m2:.1f} m²' for r in u.itertuples()), ha='center', fontsize=6); save(fig, 'tfig_t38_raised_unobserved', dict(table='t38_raised_unobserved'))
if __name__ == '__main__':
    T = Timer()
    for w in (sys.argv[1:] or ['fig25', 'fig26', 'fig27', 'tfigs']): globals()[w]()
    print('FIGS-DONE', round(T.s()), flush=True)

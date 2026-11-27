"""묶음 아 그림: fig11_curves_v3(c11 표), fig14_sparsification(c15 표), fig12_pair_*(viewer_v3 갈무리 png 넷을 한 장으로), 표마다 그림(t11·t12·t13·t14·t15 막대). 값은 표 CSV 에서만 읽음. 사용: run.sh j13_figs.py"""
from jr_common import *
import pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
F3 = FG/'아'; F3.mkdir(parents=True, exist_ok=True); T3 = TD/'아'
PC = {'판 4 v2': '#888780', '판 4 + C': '#378ADD', '판 4 + C(③ 새)': '#85B7EB', '새 판': '#D85A30', '새 판(③ 지금)': '#F0997B', '영상 단독': '#1D9E75', '사전 정보 단독': '#7F77DD'}
def save(fig, name, meta):
    fig.savefig(F3/f'{name}.png', dpi=220, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(F3/f'{name}.json', dict(at=now(), figure=name, **meta, scientific_verdict=None)); print('FIG', name, flush=True)
def rd(n): return pd.read_csv(T3/f'{n}.csv')
UNITS = [('LoD2', '지붕'), ('LoD2', '벽'), ('항공 LiDAR', '지붕'), ('항공 LiDAR', '벽')]
def fig11():
    df = rd('c11_curves_v3'); fig, axs = plt.subplots(3, 4, figsize=(11, 7), sharex=True, sharey=True)
    for j, (p, s) in enumerate(UNITS):
        for i, met in enumerate(['P', 'R', 'F']):
            ax = axs[i, j]
            for pl, col in PC.items():
                g = df[(df.prior == p) & (df.surface == s) & (df.plan == pl)]
                if len(g): ax.plot(g.tau, g[met], c=col, lw=1, label=pl)
            for x in (.15, .30): ax.axvline(x, c='#B4B2A9', lw=.5, ls=':')
            ax.set_ylim(0, 100); ax.grid(alpha=.15); ax.set_title(f'{p} {s} · {dict(P="정확성", R="완전성", F="F")[met]}', fontsize=7)
    axs[0, -1].legend(fontsize=5); [axs[-1, j].set_xlabel('τ (m)') for j in range(4)]; [axs[i, 0].set_ylabel('%') for i in range(3)]
    save(fig, 'fig11_curves_v3', dict(source='tables/아/c11_curves_v3.csv', rule='관측 = 0.5 m 안 참값 점, 정답 없음 뺌, 같은 문턱'))
def fig14():
    df = rd('c15_sparsification_curves'); sp = rd('t15_sparsification'); cap = []; fig, axs = plt.subplots(2, 4, figsize=(11, 4.8), sharex=True)
    for i, plan in enumerate(['판 4 + C', '새 판']):
        for j, (p, s) in enumerate(UNITS):
            ax = axs[i, j]; g = df[(df.prior == p) & (df.plan == plan) & (df.surface == s) & (df.case == '모든 분류')]
            for k, col, nm in [('sigma', '#D85A30', 'σ'), ('oracle', '#2C2C2A', '이상'), ('random', '#888780', '무작위')]: ax.plot(g.f, g[k], c=col, lw=1, label=nm, ls='-' if k != 'random' else '--')
            r = sp[(sp.prior == p) & (sp.plan == plan) & (sp.surface == s) & (sp.case == '모든 분류')]
            ax.set_title(f'{plan} · {p} {s}', fontsize=7); ax.grid(alpha=.15)
            if len(r) and np.isfinite(r.AUSE.iloc[0]): cap.append(f'{plan} {p} {s} {r.AUSE.iloc[0]:.3f}/{r.AURG.iloc[0]:.3f}')
    axs[0, 0].legend(fontsize=6); [axs[1, j].set_xlabel('뺀 비율 f') for j in range(4)]; [axs[i, 0].set_ylabel('남은 점 오차율 %') for i in range(2)]
    fig.text(.5, -.02, 'AUSE/AURG: ' + ' · '.join(cap), ha='center', fontsize=6, wrap=True)
    save(fig, 'fig14_sparsification', dict(source='tables/아/c15_sparsification_curves.csv, t15_sparsification.csv'))
    # 분류별(모두)
    cl = sp[sp.surface == '모두']; cap2 = []; fig, axs = plt.subplots(1, 4, figsize=(11, 2.6), sharey=True); cats = ['일치', '변화', '신규', '미관측', '오관측']
    for ax, (p, plan) in zip(axs, [(p, pl) for p in ['LoD2', '항공 LiDAR'] for pl in ['판 4 + C', '새 판']]):
        g = cl[(cl.prior == p) & (cl.plan == plan)].set_index('case').reindex(cats); x = np.arange(len(cats))
        ax.bar(x - .2, g.AUSE, .4, color='#D85A30', label='AUSE'); ax.bar(x + .2, g.AURG, .4, color='#378ADD', label='AURG'); ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=6); ax.axhline(0, c='k', lw=.4); ax.set_title(f'{plan} · {p}', fontsize=7)
        cap2.append(f'{plan} {p} σ 서로 다른 값: ' + ', '.join(f'{c} {int(v)}' for c, v in zip(cats, g.sigma_distinct) if np.isfinite(v)))
    axs[0].legend(fontsize=6); fig.text(.5, -.06, ' / '.join(cap2), ha='center', fontsize=5.5); save(fig, 'fig14_sparsification_classes', dict(source='tables/아/t15_sparsification.csv'))
def bars(ax, cats, series, labels):
    w = .8/len(series); x = np.arange(len(cats))
    for i, (v, l) in enumerate(zip(series, labels)): ax.bar(x + (i - (len(series) - 1)/2)*w, v, w, label=l, color=list(PC.values())[i % 7] if l in PC else None)
    ax.set_xticks(x); ax.set_xticklabels(cats, rotation=35, ha='right', fontsize=6); ax.grid(axis='y', alpha=.2)
def tablefigs():
    t11 = rd('t11_plans_v3'); t11 = t11[t11.scope == '10동']; fig, axs = plt.subplots(2, 3, figsize=(11, 5), sharey=True)
    for i, p in enumerate(['LoD2', '항공 LiDAR']):
        for j, s in enumerate(['지붕', '벽', '모두']):
            g = t11[(t11.prior == p) & (t11.surface == s)].set_index('plan'); cats = ['P_015', 'R_015', 'F_015', 'P_030', 'R_030', 'F_030']
            bars(axs[i, j], ['P 0.15', 'R 0.15', 'F 0.15', 'P 0.30', 'R 0.30', 'F 0.30'], [g.loc[pl, cats].values for pl in g.index], list(g.index)); axs[i, j].set_title(f'{p} {s}', fontsize=7); axs[i, j].set_ylim(0, 100)
    axs[0, -1].legend(fontsize=5); save(fig, 'fig_t11_plans_v3', dict(source='tables/아/t11_plans_v3.csv'))
    fig, axs = plt.subplots(1, 2, figsize=(9, 2.6))
    for ax, p in zip(axs, ['LoD2', '항공 LiDAR']):
        g = t11[(t11.prior == p) & (t11.surface != '모두')]; cats = list(dict.fromkeys(g.plan)); bars(ax, cats, [g[g.surface == s].set_index('plan').reindex(cats).unobserved_pct.values for s in ['지붕', '벽']], ['지붕', '벽']); ax.set_title(f'{p} 관측 안 됨 %', fontsize=7)
    axs[0].legend(fontsize=6); save(fig, 'fig_t11_unobserved', dict(source='tables/아/t11_plans_v3.csv'))
    for name, key, cats in [('t12_cases_v3', 'case', ['일치', '변화', '신규', '미관측', '오관측', '둘 다 틀림', '정답 없음']), ('t13_places_v3', 'place', ['면 안쪽', '면 경계', '건물 가장자리'])]:
        df = rd(name); df = df[(df.scope == '10동') & (df.surface == '모두')]; plans = ['판 4 + C', '새 판', '영상 단독', '사전 정보 단독']; fig, axs = plt.subplots(2, 4, figsize=(11, 5), sharey=True)
        for i, p in enumerate(['LoD2', '항공 LiDAR']):
            for j, met in enumerate(['P_015', 'P_030', 'R_015', 'R_030']):
                g = df[df.prior == p]; bars(axs[i, j], cats, [g[g.plan == pl].set_index(key).reindex(cats)[met].values for pl in plans], plans); axs[i, j].set_title(f'{p} · {met}', fontsize=7); axs[i, j].set_ylim(0, 100)
        axs[0, -1].legend(fontsize=5); save(fig, f'fig_{name}', dict(source=f'tables/아/{name}.csv'))
    df = rd('t14_newface_groups'); g = df[df.group.isin(['건물 아님', '작은 면', '실제 신축·증축'])]; fig, axs = plt.subplots(1, 3, figsize=(10, 2.6)); cats = ['건물 아님', '작은 면', '실제 신축·증축']
    keys = [(sc, p) for sc in ['10동', '더한 두 동'] for p in ['LoD2', '항공 LiDAR']]
    bars(axs[0], cats, [g[(g.scope == sc) & (g.prior == p)].set_index('group').reindex(cats).area_m2.values for sc, p in keys], [f'{sc} {p}' for sc, p in keys]); axs[0].set_title('넓이 m²', fontsize=7); axs[0].legend(fontsize=5)
    bars(axs[1], cats, [g[(g.scope == sc) & (g.prior == p)].set_index('group').reindex(cats).P_015.values for sc, p in keys], [f'{sc} {p}' for sc, p in keys]); axs[1].set_title('정확성 0.15 %', fontsize=7)
    col = [c for c in g.columns if c.startswith('R_gain_015_vs_판4C') and '③' not in c]
    if col: bars(axs[2], cats, [g[(g.scope == '10동') & (g.prior == p)].set_index('group').reindex(cats)[col[0]].values for p in ['LoD2', '항공 LiDAR']], ['10동 LoD2', '10동 항공 LiDAR']); axs[2].set_title('더한 완전성 0.15 %p', fontsize=7)
    save(fig, 'fig_t14_newface_groups', dict(source='tables/아/t14_newface_groups.csv'))
def morefigs():
    """짝 그림이 없던 표: t12_judgments_v3, t14_newface_groups_sens, t17_change_from_사."""
    df = rd('t12_judgments_v3'); df = df[(df.scope == '10동') & (df.surface == '모두')]; cats = ['일치', '변화', '신규', '미관측', '오관측']; plans = ['판 4 + C', '새 판', '영상 단독', '사전 정보 단독']
    fig, axs = plt.subplots(2, 2, figsize=(9, 5), sharey=True)
    for i, p in enumerate(['LoD2', '항공 LiDAR']):
        for j, met in enumerate(['P_015', 'P_030']):
            g = df[df.prior == p]; bars(axs[i, j], cats, [g[g.plan == pl].set_index('judgment').reindex(cats)[met].values for pl in plans], plans); axs[i, j].set_title(f'{p} · 정확성 {met[2:3]}.{met[3:]} m'.replace('0.01', '0.1').replace('0.03', '0.3'), fontsize=7); axs[i, j].set_ylim(0, 100)
    axs[0, -1].legend(fontsize=5); save(fig, 'fig_t12_judgments_v3', dict(source='tables/아/t12_judgments_v3.csv'))
    df = rd('t14_newface_groups_sens'); GN = ['건물 아님', '작은 면', '실제 신축·증축']; GC = ['#888780', '#EF9F27', '#7F77DD']; keys = [(sc, p) for sc in ['10동', '더한 두 동'] for p in ['LoD2', '항공 LiDAR']]
    fig, axs = plt.subplots(1, 4, figsize=(11, 2.6)); cap = []
    for ax, (sc, p) in zip(axs, keys):
        g = df[(df.scope == sc) & (df.prior == p)].sort_values('horizontal_m'); x = np.arange(len(g)); b = np.zeros(len(g))
        for gn, gc in zip(GN, GC): ax.bar(x, g[gn], .6, bottom=b, color=gc, label=gn); b += g[gn].values
        ax.set_xticks(x); ax.set_xticklabels([f'{h:g} m' for h in g.horizontal_m]); ax.set_title(f'{sc} {p}', fontsize=7)
        cap.append(f'{sc} {p} 작은 면 ' + '/'.join(f'{v:,.0f}' for v in g['작은 면']))
    axs[0].set_ylabel('m²'); axs[0].legend(fontsize=5); fig.text(.5, -.04, '수평 거리 0.5/1.0/2.0 m: ' + ' · '.join(cap) + ' m²', ha='center', fontsize=6)
    save(fig, 'fig_t14_newface_groups_sens', dict(source='tables/아/t14_newface_groups_sens.csv'))
    df = rd('t17_change_from_사'); st = ['묶음 사', 'τ 0.15 하나로', '정답 없음 뺌', '0.5 m 관측']; fig, axs = plt.subplots(2, 3, figsize=(11, 5), sharey=True)
    for i, p in enumerate(['LoD2', '항공 LiDAR']):
        for j, s_ in enumerate(['지붕', '벽', '모두']):
            ax = axs[i, j]; g = df[(df.prior == p) & (df.surface == s_)]
            for _, r in g.iterrows(): ax.plot(range(4), [r[f's{k}_P'] for k in range(4)], marker='o', ms=3, lw=1, c=PC.get(r.plan, '#444'), label=r.plan)
            ax.set_xticks(range(4)); ax.set_xticklabels(st, rotation=20, fontsize=6); ax.set_title(f'{p} {s_}', fontsize=7); ax.grid(alpha=.2); ax.set_ylim(0, 100)
    axs[0, 0].set_ylabel('정확성 %'); axs[1, 0].set_ylabel('정확성 %'); axs[0, -1].legend(fontsize=5); fig.subplots_adjust(hspace=.5)
    save(fig, 'fig_t17_change_from_사', dict(source='tables/아/t17_change_from_사.csv'))
def fig12():
    idx = json.loads((F3/'viewer_v3'/'index.json').read_text())['files']; SH = F3/'viewer_v3'/'shots'
    for e in idx:
        nm = e['file'][:-5]; ims = {(v, l): SH/f'{nm}__{l}__{v}.png' for v in (45, 225) for l in ('judg', 'eval')}
        if not all(f.exists() for f in ims.values()): print('SKIP fig12', nm, flush=True); continue
        fig, axs = plt.subplots(2, 2, figsize=(10, 8))
        for i, v in enumerate((45, 225)):
            for j, l in enumerate(('judg', 'eval')): axs[i, j].imshow(plt.imread(ims[(v, l)])); axs[i, j].axis('off'); axs[i, j].set_title(f"{dict(judg='판단 분류', eval='평가')[l]} · 방위 {v}°", fontsize=8)
        meta = json.loads((F3/'viewer_v3'/f'{nm}.json').read_text()); a = meta['areas']
        fig.text(.5, .02, '평가 m²: 맞음 {:.1f} · 틀림 {:.1f} · 잴 수 없음 {:.1f}   판단 m²: '.format(*a['eval']) + ' · '.join(f"{x} {v:.1f}" for x, v in zip(['일치', '변화', '신규', '미관측', '오관측'], a['judg'])), ha='center', fontsize=7)
        save(fig, f'fig12_pair_{nm}', dict(source=f'viewer_v3/{nm}.html 갈무리(헤드리스 크롬, 같은 층·시점)', areas=a, why=meta['why'], marks=meta['marks']))
if __name__ == '__main__':
    a = sys.argv[1:] or ['11', '14', 't', 'm', '12']
    if '11' in a: fig11()
    if '14' in a: fig14()
    if 't' in a: tablefigs()
    if 'm' in a: morefigs()
    if '12' in a: fig12()

"""6절 '표마다 그림': 그림이 없던 표(t2·t3·t5·t6·t7·t8·t9)를 막대·분위 그림으로. 값은 표 CSV 에서만 읽는다. 사용: run.sh j7b_tablefigs.py"""
from j7_figs import *
import pandas as pd
C2 = ['#378ADD', '#1D9E75', '#EF9F27', '#D85A30', '#7F77DD', '#888780']
def rd(sub, n): return pd.read_csv(TD/sub/f'{n}.csv')
def units(df): return [(p, s) for p in df.prior.unique() for s in df[df.prior == p].surface.unique()]
def bars(ax, cats, series, labels, fmt='{:.0f}'):
    w = .8/len(series); x = np.arange(len(cats))
    for i, (v, lb) in enumerate(zip(series, labels)): ax.bar(x + (i - (len(series) - 1)/2)*w, v, w, color=C2[i % len(C2)], label=lb)
    ax.set_xticks(x); ax.set_xticklabels(cats, rotation=35, ha='right', fontsize=6); ax.grid(axis='y', alpha=.2)
def grid(us, w=3.2, h=2.6):
    fig, axs = plt.subplots(1, len(us), figsize=(w*len(us), h), squeeze=False); return fig, axs[0]
def t2_accuracy():
    df = rd('사1', 't2_accuracy'); us = units(df); fig, axs = grid(us)
    for ax, (p, s) in zip(axs, us):
        g = df[(df.prior == p) & (df.surface == s)]; cats = list(dict.fromkeys(g.case)); bars(ax, cats, [[g[(g.plan == pl) & (g.case == c)].target_acc.mean() for c in cats] for pl in g.plan.unique()], list(g.plan.unique())); ax.set_title(f'{p} {s}', fontsize=7); ax.set_ylim(0, 100)
    axs[0].set_ylabel('목표 정확도 % (넓이)'); axs[-1].legend(fontsize=5); fig.suptitle('2.1 패치 목표 정확도: 판 4 v2 대 판 4 + C', fontsize=8, y=1.04); save(fig, 'fig2_1_accuracy', dict(source='tables/사1/t2_accuracy.csv'))
def t2_fill():
    df = rd('사1', 't2_fill_area'); fig, ax = plt.subplots(figsize=(4.5, 2.6)); cats = [f'{r.prior} {r.surface}' for r in df.itertuples()]; b = np.zeros(len(df))
    for i, (k, lb) in enumerate([('uM_ring_area', '고리'), ('uM_C_area', 'C 채움'), ('uM_none_area', '빈칸 남음')]): ax.bar(cats, df[k], bottom=b, color=C2[i], label=lb); b += df[k].values
    ax.set_ylabel('m²'); ax.legend(fontsize=6); ax.set_title('2.1 u_M 출처별 넓이', fontsize=8); save(fig, 'fig2_1_fill_area', dict(source='tables/사1/t2_fill_area.csv'))
def t6():
    df = rd('사1', 't6_m3c2_check'); us = units(df); fig, axs = grid(us, 2.8)
    for ax, (p, s) in zip(axs, us):
        g = df[(df.prior == p) & (df.surface == s)]; bars(ax, list(g.result), [g.area_unfilled.values, g.area_filled_C.values], ['u_M 안 채움', 'C 채움']); ax.set_title(f'{p} {s}', fontsize=7)
    axs[0].set_ylabel('m²'); axs[-1].legend(fontsize=5); fig.suptitle('덧붙임 1 ① m3c2 결과별 넓이', fontsize=8, y=1.04); save(fig, 'fig_a1_m3c2_check', dict(source='tables/사1/t6_m3c2_check.csv'))
def t7():
    df = rd('사1', 't7_visibility'); us = units(df); fig, axs = grid(us, 3.4)
    for ax, (p, s) in zip(axs, us):
        g = df[(df.prior == p) & (df.surface == s)]; bars(ax, list(g.case), [g.area_to_step2.values, g.lt3_images_area.values, g.all_unseen_area.values], ['②에 옴', '못 봄 뺀 영상 < 3', '모든 영상 못 봄']); ax.set_title(f'{p} {s}', fontsize=7); ax.set_yscale('symlog', linthresh=1)
    axs[0].set_ylabel('m² (로그)'); axs[-1].legend(fontsize=5); fig.suptitle('덧붙임 1 ② 가시성: 경우별 넓이', fontsize=8, y=1.04); save(fig, 'fig_a1_visibility', dict(source='tables/사1/t7_visibility.csv'))
def t3():
    df = rd('사2', 't3_branchb_stages'); df = df[(df.scope == '10동') & (df.surface == '모두')]; st = [('samples_m2', '표본'), ('a_pass_m2', 'ⓐ 후보'), ('b_pass_m2', 'ⓑ 통과'), ('step3_pass_m2', '③ 통과'), ('final_m2', '최종')]
    fig, axs = plt.subplots(1, 2, figsize=(8, 2.8))
    g = df[df.plan == '새 판']; bars(axs[0], [lb for _, lb in st], [g[g.prior == p][[k for k, _ in st]].values[0] for p in g.prior], list(g.prior)); axs[0].set_ylabel('m²'); axs[0].legend(fontsize=6); axs[0].set_title('2.3 갈래 나 단계(새 판, 10동)', fontsize=7)
    sv = rd('사2', 't3_branchb_sens'); sv = sv[(sv.scope == '10동') & (sv.surface == '모두')]; sv = pd.concat([g, sv]); cats = list(dict.fromkeys(sv.plan))
    bars(axs[1], cats, [[sv[(sv.prior == p) & (sv.plan == c)].final_m2.sum() for c in cats] for p in sv.prior.unique()], list(sv.prior.unique())); axs[1].set_title('민감도: 최종 넓이', fontsize=7)
    save(fig, 'fig2_3_branchb_stages', dict(source='tables/사2/t3_branchb_stages.csv, t3_branchb_sens.csv'))
def t5(name, key, metrics, plans=('판 4 v2', '새 판')):
    df = rd('사2', name); df = df[df.surface == '모두']; fig, axs = plt.subplots(len(metrics), 2, figsize=(9, 2.6*len(metrics)), squeeze=False)
    for j, p in enumerate(df.prior.unique()):
        g = df[(df.prior == p) & (df.plan.isin(plans))]; cats = list(dict.fromkeys(g[key]))
        for i, m in enumerate(metrics):
            ax = axs[i, j]; bars(ax, cats, [[g[(g.plan == pl) & (g[key] == c)][m].mean() for c in cats] for pl in plans], list(plans)); ax.set_ylim(0, 100); ax.set_title(f'{p} · {m}', fontsize=7)
    axs[0, -1].legend(fontsize=6); fig.suptitle(f"3.4 {dict(case='경우', judgment='판정', place='자리')[key]}별(모두, 관측 불확실 넣음)", fontsize=8, y=1.01); fig.tight_layout(); save(fig, f'fig3_4_{name}', dict(source=f'tables/사2/{name}.csv'))
def t8():
    cp = rd('사2', 't8_step3_compare'); us = units(cp); fig, axs = grid(us, 3.4)
    for ax, (p, s) in zip(axs, us):
        g = cp[(cp.prior == p) & (cp.surface == s)]; bars(ax, list(g.case), [g.old_image_area.values, g.new_image_area.values, g.new_cannot_count_area.values], ['지금: 영상', '새: 영상', '새: 셀 수 없음']); ax.set_title(f'{p} {s}', fontsize=7)
    axs[0].set_ylabel('m²'); axs[-1].legend(fontsize=5); fig.suptitle('덧붙임 1 ③ 두 기준: 경우별 영상 판정 넓이(판 4 + C)', fontsize=8, y=1.04); save(fig, 'fig_a1_step3_compare', dict(source='tables/사2/t8_step3_compare.csv'))
    ac = rd('사2', 't8_step3_accuracy'); ac = ac[ac.case.str.startswith('전체')]; us = units(ac); fig, axs = grid(us, 2.8)
    for ax, (p, s) in zip(axs, us):
        g = ac[(ac.prior == p) & (ac.surface == s)]; bars(ax, list(g.criterion), [g.judgment_acc.values, g.target_acc.values], ['판단 정확도', '목표 정확도']); ax.set_ylim(0, 100); ax.set_title(f'{p} {s}', fontsize=7)
    axs[-1].legend(fontsize=5); fig.suptitle('덧붙임 1 ③ 기준별 정확도(전체)', fontsize=8, y=1.04); save(fig, 'fig_a1_step3_accuracy', dict(source='tables/사2/t8_step3_accuracy.csv'))
    hs = rd('사2', 't8_step3_hist'); bins = [c for c in hs.columns if '-' in c and c[0].isdigit()]; fig, axs = plt.subplots(1, len(hs), figsize=(2.6*len(hs), 2.4), sharey=True)
    for ax, r in zip(np.atleast_1d(axs), hs.itertuples()):
        v = np.array([getattr(r, f'_{4 + i}') if False else hs.loc[r.Index, b] for i, b in enumerate(bins)], float); ax.bar(np.arange(len(bins))*.1 + .05, v/max(v.sum(), 1e-9)*100, .09, color='#378ADD'); ax.axvline(.5, ls='--', color='#D85A30', lw=.8); ax.set_title(f'{r.prior} {r.surface}\n{r.case}', fontsize=6); ax.set_xlabel('일관 비율', fontsize=6)
    np.atleast_1d(axs)[0].set_ylabel('넓이 %'); fig.suptitle('덧붙임 1 ③ 창 안 일관 비율(0.1 칸, 점선 = 본값 0.5)', fontsize=8, y=1.06); save(fig, 'fig_a1_step3_hist', dict(source='tables/사2/t8_step3_hist.csv'))
def t9():
    df = rd('사2', 't9_m3c2_pairs'); us = units(df); Q = [q for q in dict.fromkeys(df.quantity) if df[df.quantity == q].A_p50.notna().any()]; fig, axs = plt.subplots(len(Q), len(us), figsize=(2.8*len(us), 2.2*len(Q)), squeeze=False)
    for j, (p, s) in enumerate(us):
        for i, q in enumerate(Q):
            r = df[(df.prior == p) & (df.surface == s) & (df.quantity == q)]
            if not len(r): axs[i, j].set_axis_off(); continue
            r = r.iloc[0]; ax = axs[i, j]
            for k, (lb, c) in enumerate([('A', '#378ADD'), ('B', '#D85A30')]): ax.errorbar([k], [r[f'{lb}_p50']], yerr=[[r[f'{lb}_p50'] - r[f'{lb}_p10']], [r[f'{lb}_p90'] - r[f'{lb}_p50']]], fmt='o', color=c, capsize=3)
            ax.set_xticks([0, 1]); ax.set_xticklabels(['갈래 가 ①', '갈래 나 ⓐ'], fontsize=6); ax.set_title(f'{p} {s} · {q}', fontsize=7); ax.grid(alpha=.2)
    fig.suptitle('덧붙임 1 두 갈래 분포(10·50·90 %; 짝 KS·차이는 표)', fontsize=8, y=1.02); fig.tight_layout(); save(fig, 'fig_a1_m3c2_pairs', dict(source='tables/사2/t9_m3c2_pairs.csv'))
if __name__ == '__main__':
    for f in [t2_accuracy, t2_fill, t6, t7, t3, lambda: t5('t5_cases', 'case', ['P', 'R_015']), lambda: t5('t5_judgments', 'judgment', ['P']), lambda: t5('t5_places', 'place', ['P', 'R_015']), t8, t9]:
        try: f()
        except Exception as e: print('FIGFAIL', getattr(f, '__name__', 't5'), repr(e), flush=True); jissue(f'표 그림 실패 {getattr(f, "__name__", "t5")}: {e!r}')

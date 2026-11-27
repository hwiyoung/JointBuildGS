"""묶음 자 2·3절 표와 그림: 규칙 B(원통 안 참값 없음 = 잴 수 없음, 본값)와 규칙 A(묶음 아), 단계 표 t18(정확성), t19(완전성), t20(F), t21(규칙 B 로 뺀 비율·A 와 차이·_nn).
거리·관측은 저장값(jr/eval_v2·eval_add_v2, jr/eval_v3). 점검: 목표 점 수 = 묶음 아, 규칙 A 표 = 묶음 아 t12_cases_v3. -> 표 자/, 그림 figures/자/. 사용: run.sh j18_tables_v4.py"""
from jr_common import *
import pandas as pd
import j11_tables as J11
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
A2 = json.loads((CJ/'judgerev_v1_add2_v4.json').read_text()); assert sha(CJ/'judgerev_v1_add2_v4.json') == json.loads((CJ/'judgerev_v1_add2_v4.lock.json').read_text())['config_sha256'], 'add2 config changed after lock'
STP = [tuple(x) for x in A2['stage_table_plans']]; SUB = '자'; F4 = FG/'자'; F4.mkdir(parents=True, exist_ok=True)
CASES = [(0, '일치'), (1, '변화'), (10, '신규'), (3, '미관측'), (2, '오관측'), (4, '둘 다 틀림')]
DATA = [('LoD2', 'LoD2 지붕', 1), ('LoD2', 'LoD2 벽', 2), ('ALS', '항공 LiDAR 지붕', 1), ('ALS', '항공 LiDAR 벽', 2)]
ALLPLANS = ['판 4 v2', '판 4 + C', '판 4 + C(③ 새)', '1단계', '1+2단계', '새 판', '새 판(③ 지금)', '영상 단독', '사전 정보 단독']
pct = J11.pct; F_ = J11.F_
def save(fig, name, meta):
    fig.savefig(F4/f'{name}.png', dpi=220, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(F4/f'{name}.json', dict(at=now(), figure=name, **meta, scientific_verdict=None)); print('FIG', name, flush=True)
def main():
    T = Timer(); cache = {}; r18 = {'B': [], 'A': []}; r19 = []; r20 = []; r21 = []; chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(CJ/'judgerev_v1_add2_v4.json'))
    v3 = json.loads((TD/'아'/'checks_v3_main.json').read_text())['target_points_same_as_사']
    for scope in J11.SC:
        for prior in PRIORS:
            for plan in ALLPLANS:
                L_ = J11.load(scope, prior, plan)
                if L_ is None: continue
                t, g = L_; obs = t['obs05']; na = t['case'] == 5; fin = np.isfinite(t['dist']); mA = obs & ~na; mB = mA & fin
                key = f'{scope}|{prior}|{plan}'
                if key in v3: chk.setdefault('target_points_equal_아', {})[key] = bool(v3[key] == len(t['dist']))
                for sn, k in [('지붕', 1), ('벽', 2), ('모두', None)]:
                    tk = (t['kind'] == k) if k else np.ones(len(obs), bool); gk = (g['kind'] == k) if k else np.ones(len(g['kind']), bool)
                    if not (tk & mA).any(): continue
                    r = dict(scope=J11.SCN[scope], prior=PN[prior], surface=sn, plan=plan, observed_points=int((tk & mA).sum()), ruleB_dropped_pct=100*float((tk & mA & ~fin).sum())/max((tk & mA).sum(), 1))
                    for tau in (.15, .30):
                        tt = f'{int(round(tau*100)):03d}'; pa = pct(t['d'] <= tau, tk & mA); pb = pct(t['d'] <= tau, tk & mB); rc = pct(g['d'] <= tau, gk)
                        r.update({f'P_A_{tt}': pa, f'P_B_{tt}': pb, f'B_minus_A_{tt}': pb - pa, f'P_nn_A_{tt}': pct(t['dn'] <= tau, tk & mA), f'P_nn_B_{tt}': pct(t['dn'] <= tau, tk & mB), f'R_{tt}': rc, f'F_A_{tt}': F_(pa, rc), f'F_B_{tt}': F_(pb, rc)})
                    r21.append(r)
                if plan in [x[1] for x in STP]: cache[(scope, prior, plan)] = ({k: t[k] for k in ['d', 'dist', 'obs05', 'case', 'kind']}, {k: g[k] for k in ['d', 'kind']})
                del t, g, L_
                print('L', key, round(T.s()), flush=True)
            # 단계 표(이 사전 정보의 판을 모두 읽은 뒤)
            for (pr, dn, kk) in [x for x in DATA if x[0] == prior]:
                for rule in ('B', 'A'):
                    for tau in (.15, .30):
                        rows = []
                        tj = cache.get((scope, prior, '새 판'))
                        for c, cn in CASES + [(None, '전체')]:
                            r = dict(scope=J11.SCN[scope], data=dn, case=cn, tau=tau)
                            if tj is not None: tk_ = (tj[0]['kind'] == kk) & ((tj[0]['case'] == c) if c is not None else (tj[0]['case'] != 5)); r['area_m2'] = float(tk_.sum())/400
                            for col, plan in STP:
                                if (scope, prior, plan) not in cache: r[col] = np.nan; continue
                                t, g = cache[(scope, prior, plan)]; m = t['obs05'] & (t['case'] != 5) & (t['kind'] == kk) & ((t['case'] == c) if c is not None else True)
                                if rule == 'B': m &= np.isfinite(t['dist'])
                                r[col] = pct(t['d'] <= tau, m)
                            rows.append(r)
                        if tj is not None: rows.append(dict(scope=J11.SCN[scope], data=dn, case='정답 없음(넓이만)', tau=tau, area_m2=float(((tj[0]['kind'] == kk) & (tj[0]['case'] == 5)).sum())/400))
                        r18[rule] += rows
                for tau in (.15, .30):
                    rr = dict(scope=J11.SCN[scope], data=dn, tau=tau); rf = dict(rr)
                    for col, plan in STP:
                        if (scope, prior, plan) not in cache: rr[col] = rf[col] = np.nan; continue
                        t, g = cache[(scope, prior, plan)]; rc = pct(g['d'] <= tau, g['kind'] == kk); m = t['obs05'] & (t['case'] != 5) & (t['kind'] == kk) & np.isfinite(t['dist'])
                        rr[col] = rc; rf[col] = F_(pct(t['d'] <= tau, m), rc)
                    r19.append(rr); r20.append(rf)
            for k_ in [k_ for k_ in cache if k_[1] == prior]: del cache[k_]
    cols = [c for c, _ in STP]
    note = lambda rule: (f"4.1 단계 표, 정확성 %(규칙 {rule}: " + ('원통 안 참값 없음 = 잴 수 없음, 뺌' if rule == 'B' else '원통 안 참값 없음 = 틀림, 묶음 아') + "). 관측된 목표 점(0.5 m), 정답 없음 뺌. 줄 = 참값 분류 x 자료, 열 = 판(1+2+3단계 = 판 4 + C(③ 새), 판단 = 새 판). area_m2 = 판단 판 목표 넓이(그 줄 전체). 빈 칸 = 그 판 없음(—)")
    write(SUB, 't18_stage_table', pd.DataFrame(r18['B']), note('B')); write(SUB, 't18_stage_table_ruleA', pd.DataFrame(r18['A']), note('A'))
    write(SUB, 't19_stage_completeness', pd.DataFrame(r19), '단계 표 완전성 %(건물 참값 점 전체, 바뀌지 않음), 전체 줄'); write(SUB, 't20_stage_f', pd.DataFrame(r20), '단계 표 F = 2PR/(P+R), P = 규칙 B, 전체 줄')
    write(SUB, 't21_ruleB_dropped', pd.DataFrame(r21), '규칙 B 로 뺀 비율(관측된·정답 없음 아닌 목표 점 가운데 원통 안 참값 없음 %), 규칙 A·B 정확성과 차이, _nn = 3차원 가장 가까운 점(비교), 완전성 R, F_A·F_B')
    # 점검: 규칙 A 표의 1+2+3단계·판단·단독 열 = 묶음 아 t12_cases_v3
    t12 = pd.read_csv(TD/'아'/'t12_cases_v3.csv'); dA = pd.DataFrame(r18['A']); eq = []; col_of = dict(STP)
    for _, r in dA.iterrows():
        if r.case in ('전체', '정답 없음(넓이만)'): continue
        pr, sn = r.data.rsplit(' ', 1)
        for col in ['영상 단독', '사전 정보 단독', '1+2+3단계', '판단']:
            o = t12[(t12.scope == r.scope) & (t12.prior == pr) & (t12.surface == sn) & (t12.plan == col_of[col]) & (t12.case == r.case)]
            col_t = 'P_015' if r.tau == .15 else 'P_030'
            if len(o) and np.isfinite(r[col]): eq.append(bool(np.isclose(r[col], float(o[col_t].iloc[0]))))
    chk['ruleA_equals_t12_cases_v3'] = dict(cells=len(eq), equal=all(eq)); chk['seconds'] = T.s(); dump(TD/SUB/'checks_v4.json', chk); print(json.dumps(jsafe(chk), ensure_ascii=False)[:2500], flush=True)
    figs(); jprogress(f'묶음 자 표 t18~t21·그림 끝: {T.s():.0f} s, 점검 {jsafe({k: v for k, v in chk.items() if k != "target_points_equal_아"})}, 목표 점 수 같음 {all(chk.get("target_points_equal_아", {}).values())}')
def figs():
    cols = [c for c, _ in STP]; d = pd.read_csv(TD/SUB/'t18_stage_table.csv'); da = pd.read_csv(TD/SUB/'t18_stage_table_ruleA.csv'); CC = {'일치': '#1D9E75', '변화': '#378ADD', '신규': '#7F77DD', '미관측': '#EF9F27', '오관측': '#D85A30', '둘 다 틀림': '#A32D2D', '전체': '#2C2C2A'}
    for tau in (.15, .30):
        fig, axs = plt.subplots(2, 4, figsize=(12, 5.4), sharey=True)
        for i, (sc) in enumerate(['10동', '더한 두 동']):
            for j, (_, dn, _) in enumerate(DATA):
                ax = axs[i, j]; g = d[(d.scope == sc) & (d.data == dn) & (d.tau == tau)]; ga = da[(da.scope == sc) & (da.data == dn) & (da.tau == tau) & (da.case == '전체')]
                for _, r in g.iterrows():
                    if r.case == '정답 없음(넓이만)': continue
                    ax.plot(range(6), [r[c] for c in cols], marker='o', ms=2.5, lw=1.6 if r.case == '전체' else .9, c=CC[r.case], label=r.case)
                if len(ga): ax.plot(range(6), [ga.iloc[0][c] for c in cols], ls=':', lw=1, c='#2C2C2A', label='전체(규칙 A)')
                ax.set_xticks(range(6)); ax.set_xticklabels(cols, rotation=35, ha='right', fontsize=6); ax.set_ylim(0, 100); ax.grid(alpha=.2); ax.set_title(f'{sc} · {dn}', fontsize=7)
        axs[0, 0].set_ylabel('정확성 %'); axs[1, 0].set_ylabel('정확성 %'); axs[0, -1].legend(fontsize=5); fig.tight_layout()
        save(fig, f"fig18_stage_table_{int(tau*100):03d}", dict(source='tables/자/t18_stage_table.csv, t18_stage_table_ruleA.csv(점선 = 전체 규칙 A)', tau=tau))
    for name, src, lab in [('fig19_stage_completeness', 't19_stage_completeness', '완전성 %'), ('fig20_stage_f', 't20_stage_f', 'F %')]:
        df = pd.read_csv(TD/SUB/f'{src}.csv'); fig, axs = plt.subplots(1, 2, figsize=(9, 2.8), sharey=True)
        for ax, sc in zip(axs, ['10동', '더한 두 동']):
            for (_, dn, _), col in zip(DATA, ['#378ADD', '#85B7EB', '#D85A30', '#F0997B']):
                for tau, ls in [(.15, '-'), (.30, '--')]:
                    g = df[(df.scope == sc) & (df.data == dn) & (df.tau == tau)]
                    if len(g): ax.plot(range(6), [g.iloc[0][c] for c in cols], marker='o', ms=2.5, lw=1, ls=ls, c=col, label=f'{dn} {tau:g} m')
            ax.set_xticks(range(6)); ax.set_xticklabels(cols, rotation=35, ha='right', fontsize=6); ax.set_ylim(0, 100); ax.grid(alpha=.2); ax.set_title(sc, fontsize=7)
        axs[0].set_ylabel(lab); axs[-1].legend(fontsize=5); save(fig, name, dict(source=f'tables/자/{src}.csv'))
    df = pd.read_csv(TD/SUB/'t21_ruleB_dropped.csv'); df = df[(df.scope == '10동') & (df.surface != '모두')]; plans = list(dict.fromkeys(df.plan)); fig, axs = plt.subplots(1, 2, figsize=(11, 2.8))
    keys = [(p, s) for p in ['LoD2', '항공 LiDAR'] for s in ['지붕', '벽']]; w = .8/len(keys); x = np.arange(len(plans))
    for i, (p, s) in enumerate(keys):
        g = df[(df.prior == p) & (df.surface == s)].set_index('plan').reindex(plans)
        axs[0].bar(x + (i - 1.5)*w, g.ruleB_dropped_pct, w, label=f'{p} {s}'); axs[1].bar(x + (i - 1.5)*w, g.B_minus_A_015, w, label=f'{p} {s}')
    for ax, t_ in zip(axs, ['규칙 B 로 뺀 비율 %', '정확성 B − A (0.15 m, %p)']): ax.set_xticks(x); ax.set_xticklabels(plans, rotation=35, ha='right', fontsize=6); ax.set_title(t_, fontsize=7); ax.grid(axis='y', alpha=.2)
    axs[0].legend(fontsize=5); save(fig, 'fig21_ruleB_dropped', dict(source='tables/자/t21_ruleB_dropped.csv'))
    df = pd.read_csv(TD/SUB/'t22_stage_changes.csv'); fig, ax = plt.subplots(figsize=(6, 2.6)); lab = [f'{r.prior} {r.surface}' for r in df.itertuples()]; x = np.arange(len(df))
    for i, (c, n_) in enumerate([('route1_m2', '① 다르다'), ('route2_m2', '② → ③'), ('changed_1_to_12_m2', '1 → 1+2 바뀜'), ('changed_12_to_123_m2', '1+2 → 1+2+3 바뀜')]): ax.bar(x + (i - 1.5)*.2, df[c], .2, label=n_)
    ax.set_xticks(x); ax.set_xticklabels(lab, fontsize=6); ax.set_yscale('symlog', linthresh=10); ax.set_ylabel('m²'); ax.legend(fontsize=5); save(fig, 'fig22_stage_changes', dict(source='tables/자/t22_stage_changes.csv', note='바깥 바뀜(outside) 열은 모두 0'))
if __name__ == '__main__': main()

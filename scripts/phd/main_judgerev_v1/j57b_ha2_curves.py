"""묶음 하2(덧붙임 7) 1절: 곡선과 분류별 완전성. 셈만(저장 거리 jr_full/eval_v2, 관측 eval_v3, 솎기 eval_v6, 참값 점 분류 ha2/gtcase). 판단 규칙·값 그대로.
 c_curves_v7      판 6 x 자료 4 x 허용 오차 0.05~1.00 m(0.05): 정확성 P(규칙 B-점), 완전성 R(5 cm 솎은 참값 점), F
 c_curves_case_v7 같은 것 x 참값 분류: 정확성 = 목표 점의 참값 분류(조각의 분류), 완전성 = 참값 점의 분류(j57a)
 t50_case_cf      0.15·0.30 m 에서 읽음: 판(영상 단독, 사전 정보 단독, 1+2+3단계, 판단, 상한) x 칸(P, R, F) + 참값 넓이
 fig40_curves_all, fig41_curves_case. 점검 checks_ha2_curves.json.
사용: JR_STAGE=full run.sh j57b_ha2_curves.py [count tables figs]"""
from jr_common import *
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
import j11_tables as J11
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
HA = CJ/'judgerev_v1_ha2_v1.json'; assert json.loads((CJ/'judgerev_v1_ha2_v1.lock.json').read_text())['config_sha256'] == sha(HA), 'ha2 v1 config changed after lock'
H = json.loads(HA.read_text()); PLANS = H['plans'][0]; TAUS = H['taus_m'][0]; AG = H['truth_point_area_m2'][0]; UB = H['upper_bound_plan'][0]
CV = np.round(np.arange(H['curve_m'][0]['from'], H['curve_m'][0]['to'] + 1e-9, H['curve_m'][0]['step']), 2); TL = np.array(sorted(set(CV.tolist()) | set(TAUS))); TL32 = TL.astype(np.float32); TI = {float(t): i for i, t in enumerate(TL)}
SUB = '하2'; HD = JR/'ha2'; TDh = TD/SUB; FGh = FG/SUB
for d_ in (HD, TDh, FGh): d_.mkdir(parents=True, exist_ok=True)
LAB = {pl: pl.replace('설정 1 ', '') for pl in PLANS}; V6L = {pl.replace('설정 1 ', ''): (pl if pl in ('영상 단독', '사전 정보 단독') else pl.replace('설정 1 ', '설정 1·')) for pl in PLANS}; V6 = {pl: (pl if pl in ('영상 단독', '사전 정보 단독') else pl.replace('설정 1 ', '설정 1·')) for pl in PLANS}
DATA = [('LoD2', 'LoD2 지붕', 1), ('LoD2', 'LoD2 벽', 2), ('ALS', '항공 LiDAR 지붕', 1), ('ALS', '항공 LiDAR 벽', 2)]
CASES = [(0, '일치'), (1, '변화'), (10, '신규'), (3, '미관측'), (2, '오관측'), (4, '둘 다 틀림')]
NC = 32; COFF = 16
def cnt(code, b, sel, n_codes):
    c = code[sel].astype(np.int64); bb = b[sel].astype(np.int64); nb = len(TL) + 1
    h = np.bincount(c*nb + bb, minlength=n_codes*nb).reshape(n_codes, nb); return h.sum(1), np.cumsum(h, 1)[:, :len(TL)]
def work(item):
    prior, plan = item; t0 = time.time(); L_ = J11.load('10', prior, plan, gkeys=('dist', 'kind'))
    if L_ is None: return item, None
    t, g = L_; th = np.load(JR/'eval_v6'/'thin_10.npz'); keep = th['keep_0050']; assert np.array_equal(th['kind'], g['kind'])
    gc = np.load(HD/f'gtcase_{prior}.npz')['case']; assert len(gc) == len(keep)
    m = t['obs05'] & (t['case'] != 5) & np.isfinite(t['dist']); bt = np.searchsorted(TL32, t['d'].astype(np.float32), side='left')
    code = t['kind'].astype(np.int64)*NC + (t['case'].astype(np.int64) + COFF); nA, okA = cnt(code, bt, m, 3*NC)
    bg = np.searchsorted(TL32, g['d'].astype(np.float32), side='left'); gcode = g['kind'].astype(np.int64)*NC + (np.clip(gc.astype(np.int64), -COFF, NC - COFF - 1) + COFF); nG, okG = cnt(gcode, bg, keep, 3*NC)
    print('W', prior, plan, round(time.time() - t0, 1), flush=True); return item, dict(nA=nA, okA=okA, nG=nG, okG=okG, nAll=np.bincount(code, minlength=3*NC))
def rows_of(kk, c=None, excl5=True): return [kk*NC + (cc + COFF) for cc in range(-COFF, NC - COFF) if (c is None and not (excl5 and cc == 5)) or cc == c]
def pr(n, ok, rows, j): n_ = n[rows].sum(); return (100*ok[rows, j].sum()/n_ if n_ else np.nan), int(n_)
def count():
    T = Timer(); items = [(p, pl) for p in PRIORS for pl in PLANS]; R = {}
    with ProcessPoolExecutor(3) as ex:
        for item, o in ex.map(work, items): R[item] = o
    with (HD/'counts.pkl').open('wb') as f: import pickle; pickle.dump(dict(R=R, TL=TL), f)
    jprogress(f'묶음 하2 j57b 셈(판 6 x 사전 정보 2, 동시 3) 끝, {T.s():.0f} s'); print('COUNT', round(T.s()), flush=True)
def tables():
    import pickle; T = Timer(); R = pickle.loads((HD/'counts.pkl').read_bytes())['R']; chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(HA)); rc = []; rcc = []
    for prior, dn, kk in DATA:
        for pl in PLANS:
            o = R.get((prior, pl))
            if o is None: continue
            for x in TL:
                j = TI[float(x)]; p_, n_ = pr(o['nA'], o['okA'], rows_of(kk), j); r_, m_ = pr(o['nG'], o['okG'], rows_of(kk, excl5=False), j)
                rc.append(dict(data=dn, plan=LAB[pl], tau=float(x), P=p_, R=r_, F=J11.F_(p_, r_), target_area_m2=n_/400, truth_area_m2=m_*AG))
                for c, cn in CASES + [(5, '정답 없음'), ('etc', '그 밖')]:
                    if c == 'etc':
                        rr = [kk*NC + (cc + COFF) for cc in range(-COFF, NC - COFF) if cc not in (0, 1, 10, 3, 2, 4, 5)]; p2, n2 = (np.nan, 0); r2, m2 = pr(o['nG'], o['okG'], rr, j)
                    else:
                        p2, n2 = pr(o['nA'], o['okA'], rows_of(kk, c), j) if c != 5 else (np.nan, 0); r2, m2 = pr(o['nG'], o['okG'], rows_of(kk, c), j)
                    rcc.append(dict(data=dn, case=cn, plan=LAB[pl], tau=float(x), P=p2, R=r2, F=J11.F_(p2, r2), target_area_m2=n2/400, truth_area_m2=m2*AG))
    dc = pd.DataFrame(rc); dcc = pd.DataFrame(rcc); onc = dc[np.isin(np.round(dc.tau, 2), CV)]; oncc = dcc[np.isin(np.round(dcc.tau, 2), CV)]
    # 점검 1: v6 곡선과 같은 판
    v6 = pd.read_csv(TD/'카'/'c_curves_v6.csv'); v6 = v6[v6.plan.isin(['영상 단독', '사전 정보 단독', '설정 1·판단'])].copy(); v6['plan'] = v6.plan.replace({'설정 1·판단': '판단'}); v6['tau'] = v6.tau.round(2)
    m = onc.assign(tau=onc.tau.round(2)).merge(v6, on=['data', 'plan', 'tau'], suffixes=('', '_v6'))
    chk['c_curves_v7_equals_v6'] = dict(rows=len(m), rows_v6=len(v6), P_diff=int((~np.isclose(m.P, m.P_v6, equal_nan=True)).sum()), R_diff=int((~np.isclose(m.R, m.R_thin, equal_nan=True)).sum()), F_diff=int((~np.isclose(m.F, m.F_new, equal_nan=True)).sum()))
    # 점검 2: 0.15·0.30 이 t22 v6 과 같음
    t22 = pd.read_csv(TD/'카'/'t22_column_cf_v6.csv'); bad = 0; cells = 0
    for pl in PLANS:
        for dn in [d[1] for d in DATA]:
            r6 = t22[(t22.data == dn) & (t22.plan == V6[pl])]
            if not len(r6): continue
            for tau in TAUS:
                tt = f'{int(round(tau*100)):03d}'; r7 = dc[(dc.data == dn) & (dc.plan == LAB[pl]) & np.isclose(dc.tau, tau)].iloc[0]
                for a, b in [('P', 'P_'), ('R', 'R_'), ('F', 'F_')]: cells += 1; bad += int(not np.isclose(r7[a], r6.iloc[0][b + tt], equal_nan=True))
    chk['c_curves_v7_015_030_equal_t22_v6'] = dict(cells=cells, different=bad)
    # 점검 3: 분류별 정확성 = t21 v6
    t21 = pd.read_csv(TD/'카'/'t21_column_accuracy_v6.csv'); bad = 0; cells = 0
    for pl in PLANS:
        for dn in [d[1] for d in DATA]:
            for c, cn in CASES:
                for tau in TAUS:
                    r6 = t21[(t21.data == dn) & (t21.case == cn) & np.isclose(t21.tau, tau)]; r7 = dcc[(dcc.data == dn) & (dcc.case == cn) & (dcc.plan == LAB[pl]) & np.isclose(dcc.tau, tau)]
                    if not len(r6) or not len(r7): continue
                    cells += 1; bad += int(not np.isclose(r7.iloc[0].P, r6.iloc[0][V6[pl]], equal_nan=True))
    chk['case_P_equal_t21_v6'] = dict(cells=cells, different=bad)
    # t50
    r50 = []
    for dn in [d[1] for d in DATA]:
        for c, cn in CASES + [(5, '정답 없음'), ('etc', '그 밖')]:
            for tau in TAUS:
                g = dcc[(dcc.data == dn) & (dcc.case == cn) & np.isclose(dcc.tau, tau)]
                if not len(g): continue
                r = dict(data=dn, case=cn, tau=tau, truth_area_m2=g[g.plan == '판단'].truth_area_m2.iloc[0], target_area_m2_judgment=g[g.plan == '판단'].target_area_m2.iloc[0])
                for pl in ['영상 단독', '사전 정보 단독', '1+2+3단계', '판단']:
                    q = g[g.plan == pl]
                    for k in 'PRF': r[f'{k}_{pl}'] = q[k].iloc[0] if len(q) else np.nan
                ub = UB.get(cn); r['upper_plan'] = ub or ''
                for k in 'PRF': r[f'{k}_상한'] = r[f'{k}_{ub}'] if ub else np.nan
                r50.append(r)
    d50 = pd.DataFrame(r50)
    # 점검 4: 분류별 완전성을 참값 넓이로 가중해 더하면 t22 의 판마다 완전성
    bad = []; mx = 0.
    for dn in [d[1] for d in DATA]:
        for pl in ['영상 단독', '사전 정보 단독', '1+2+3단계', '판단']:
            for tau in TAUS:
                g = d50[(d50.data == dn) & np.isclose(d50.tau, tau)]; w = g.truth_area_m2.to_numpy(); v = g[f'R_{pl}'].to_numpy()
                if not np.nansum(w): continue
                s = np.nansum(np.where(w > 0, w*v, 0))/w.sum(); r6 = t22[(t22.data == dn) & (t22.plan == V6L[pl])]
                if not len(r6): continue
                dlt = abs(s - r6.iloc[0][f'R_{int(round(tau*100)):03d}']); mx = max(mx, dlt)
                if dlt > .1: bad.append((dn, pl, tau, s, r6.iloc[0][f'R_{int(round(tau*100)):03d}']))
    chk['case_R_weighted_equals_t22_R'] = dict(max_diff_pctp=mx, over_0_1=bad)
    # 넓이: 참값 점 분류 넓이 vs t41
    t41 = pd.read_csv(TD/'하'/'t41_case_area.csv'); r41 = []
    for prior, dn, kk in DATA:
        for c, cn in CASES + [(5, '정답 없음')]:
            a7 = dcc[(dcc.data == dn) & (dcc.case == cn) & (dcc.plan == '판단') & np.isclose(dcc.tau, .15)].truth_area_m2
            q = t41[(t41.data == dn) & (t41.plan == '판단') & (t41.case == cn)]
            row = dict(data=dn, case=cn, truth_point_class_m2=float(a7.iloc[0]) if len(a7) else np.nan)
            for cc in ['acc_area_m2', 'acc_measurable_m2', 'comp_area_m2']: row[f't41_{cc}'] = float(q[cc].iloc[0]) if len(q) else np.nan
            row['diff_vs_t41_acc_area_pct'] = 100*(row['truth_point_class_m2'] - row['t41_acc_area_m2'])/row['t41_acc_area_m2'] if row['t41_acc_area_m2'] else np.nan
            r41.append(row)
    d41 = pd.DataFrame(r41); chk['class_area_over_10pct'] = d41[d41.diff_vs_t41_acc_area_pct.abs() > H['class_area_diff_report_pct'][0]][['data', 'case', 'truth_point_class_m2', 't41_acc_area_m2', 'diff_vs_t41_acc_area_pct']].to_dict('records')
    # 면 종류를 가린 효과(비교용): 면 종류 안 가린 j1 own 분류와 다른 솎은 점 넓이
    th = np.load(JR/'eval_v6'/'thin_10.npz'); keep = th['keep_0050']
    for p in PRIORS:
        z = np.load(HD/f'gtcase_{p}.npz'); a = z['case'][keep]; b = np.where(z['any_case'][keep] == -2, 10, z['any_case'][keep]); chk[f'{PN[p]}_same_kind_vs_any_kind_diff_m2'] = float((a != b).sum()*AG)
    write(SUB, 'c_curves_v7', onc, '곡선: 판 6 x 자료 4, 허용 오차 0.05~1.00 m. P = 정확성(규칙 B-점, 묶음 카), R = 완전성(5 cm 솎은 참값 건물 점), F = 2PR/(P+R), %. 넓이 = 잴 수 있는 목표 점 x 1/400·솎은 참값 점 x 0.0025 m²')
    write(SUB, 'c_curves_case_v7', oncc, '분류별 곡선: 정확성 = 목표 점의 참값 분류(조각), 완전성 = 참값 점의 분류(같은 면 종류 사전 정보 패치 기둥 → 그 패치 분류, 기둥 밖 = 신규; issues.md). 정답 없음·그 밖 = 완전성 넓이 맞춤용')
    write(SUB, 't50_case_cf', d50, '분류별 정확성 P·완전성 R·F(%), 0.15·0.30 m. 상한 = 일치·미관측·오관측 사전 정보 단독, 변화·신규 영상 단독, 둘 다 틀림 정의 없음. truth_area_m2 = 그 분류 참값 점 넓이(솎은 점 x 0.0025), target_area_m2_judgment = 판단 판 잴 수 있는 목표 점 넓이')
    write(SUB, 't50_class_area_check', d41, '참값 점 분류 넓이(솎은 점 x 0.0025 m², 같은 면 종류 기둥)와 덧붙임 6 t41 판단 판 넓이(acc_area = 목표 점 전부, acc_measurable = 잴 수 있는 목표 점, comp_area = 면 종류 안 가린 분류의 솎은 참값 점). 차이 % = t41 acc_area 대비')
    dump(TDh/'checks_ha2_curves.json', chk); jprogress(f"묶음 하2 c_curves_v7·c_curves_case_v7·t50 표 끝: {jsafe({k: v for k, v in chk.items() if k.startswith(('c_', 'case_'))})}, {T.s():.0f} s"); print(json.dumps(jsafe(chk), ensure_ascii=False)[:3000])
def figs():
    for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
    plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
    dc = pd.read_csv(TDh/'c_curves_v7.csv'); dcc = pd.read_csv(TDh/'c_curves_case_v7.csv'); d50 = pd.read_csv(TDh/'t50_case_cf.csv')
    grey = {'영상 단독': ('#7A7A7A', '-'), '사전 정보 단독': ('#7A7A7A', '--'), '1단계': ('#B5B5B5', ':'), '1+2단계': ('#B5B5B5', '-.'), '1+2+3단계': ('#B5B5B5', '-'), '판단': ('#1F5FA8', '-')}
    fig, axs = plt.subplots(1, 4, figsize=(13, 3.1), sharey=True); txt = []
    for ax, (_, dn, _) in zip(axs, DATA):
        for pl, (col, ls) in grey.items():
            g = dc[(dc.data == dn) & (dc.plan == pl)]
            if g.F.notna().any(): ax.plot(g.tau, g.F, color=col, ls=ls, lw=2.2 if pl == '판단' else .9, label=pl)
        for x in TAUS: ax.axvline(x, c='k', lw=.4, alpha=.5)
        ax.set_title(dn, fontsize=7); ax.set_xlabel('허용 오차 m'); ax.grid(alpha=.2)
        g = dc[(dc.data == dn) & (dc.plan == '판단')]; txt.append(f"{dn} 판단 F {g[np.isclose(g.tau, .15)].F.iloc[0]:.1f}·{g[np.isclose(g.tau, .30)].F.iloc[0]:.1f}")
    axs[0].set_ylabel('F-score %'); axs[0].legend(fontsize=5, loc='lower right')
    fig.text(.5, -.05, '151동(채점 150동) · 세로선 0.15·0.30 m · F(0.15·0.30 m): ' + ' / '.join(txt), ha='center', fontsize=6); fig.tight_layout()
    fig.savefig(FGh/'fig40_curves_all.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(FGh/'fig40_curves_all.json', dict(at=now(), figure='fig40_curves_all', table='c_curves_v7', scientific_verdict=None))
    cs = [cn for _, cn in CASES]; fig, axs = plt.subplots(len(cs), 4, figsize=(13, 2.0*len(cs)), sharex=True, sharey=True); txt = []
    for i, cn in enumerate(cs):
        ub = UB.get(cn)
        for j, (_, dn, _) in enumerate(DATA):
            ax = axs[i, j]
            for pl, col in [('판단', '#1F5FA8'), (ub, '#7A7A7A')]:
                if pl is None: continue
                g = dcc[(dcc.data == dn) & (dcc.case == cn) & (dcc.plan == pl)]
                if g.P.notna().any(): ax.plot(g.tau, g.P, color=col, ls='-', lw=1.4 if pl == '판단' else .9, label=f'{pl} 정확성')
                if g.R.notna().any(): ax.plot(g.tau, g.R, color=col, ls='--', lw=1.4 if pl == '판단' else .9, label=f'{pl} 완전성')
            for x in TAUS: ax.axvline(x, c='k', lw=.4, alpha=.5)
            ax.grid(alpha=.2)
            if i == 0: ax.set_title(dn, fontsize=7)
            if j == 0: ax.set_ylabel(f'{cn} %' + ('' if ub else ' (상한 없음)'))
            if i == len(cs) - 1: ax.set_xlabel('허용 오차 m')
            r = d50[(d50.data == dn) & (d50.case == cn) & np.isclose(d50.tau, .15)]
            if len(r) and np.isfinite(r.iloc[0]['R_판단']): ax.text(.98, .04, f"{r.iloc[0].truth_area_m2:,.0f} m²", transform=ax.transAxes, ha='right', fontsize=5)
            if i == 0 and j == 0: ax.legend(fontsize=4.5, loc='center right')
    for cn in ['변화', '오관측']:
        for dn in ['LoD2 지붕', 'LoD2 벽']:
            r = d50[(d50.data == dn) & (d50.case == cn)]; txt.append(f"{dn} {cn} 판단 P/R " + '·'.join(f"{q['P_판단']:.1f}/{q['R_판단']:.1f}" for _, q in r.iterrows()))
    fig.text(.5, -.01, '실선 정확성 · 점선 완전성 · 파랑 판단 · 회색 그 분류의 상한(일치·미관측·오관측 사전 정보 단독, 변화·신규 영상 단독) · 칸 안 = 참값 넓이 · (0.15·0.30 m) ' + ' / '.join(txt), ha='center', fontsize=5.5); fig.tight_layout()
    fig.savefig(FGh/'fig41_curves_case.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(FGh/'fig41_curves_case.json', dict(at=now(), figure='fig41_curves_case', table='c_curves_case_v7', scientific_verdict=None))
    print('FIGS', flush=True)
if __name__ == '__main__':
    for n in sys.argv[1:] or ['count', 'tables', 'figs']: globals()[n]()

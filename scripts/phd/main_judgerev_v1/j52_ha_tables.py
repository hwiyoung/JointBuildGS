"""묶음 하(덧붙임 6) 표 가운데 참값을 다시 읽지 않는 것. 151동(JR_STAGE=full), 판단 = 설정 1, 채점 = 묶음 카 정의(정확성 B-점, 완전성 5 cm 솎은 참값 점).
 셈만 바꿈: 저장 거리(jr_full/eval_v2, 관측 eval_v3, 솎기 eval_v6), 조각(pieces), 판정(column/judge 설정 1·judgeC 답). 판단 규칙·값은 그대로.
 t41 판 6개 참값 분류별 넓이(정확성 쪽 = 목표 점 x 1/400 m², 완전성 쪽 = 솎은 참값 점 x 0.0025 m²)
 t42 판단 판 오류의 출처(참값 분류 x 맞음/틀림 x 판단 분류, 참값 분류의 잴 수 있는 넓이 대비 %)
 t43 판단 판 세기 = 조각 파일 sigma 열(m, 학습 목표 파일 target_surface 의 sigma 와 같은 열; 학습은 clip(σ_ref/σ, 0.1, 10) 로 가중치를 만듦 → σ 가 클수록 약함)
 t45 ③으로 간 패치의 '변화'·'오관측'(영상을 쓴 넓이·되돌린 넓이·일관된 점 비율·영상 점 수), 점검 = 1+2단계 → 1+2+3단계 변화 정확성 차이 나누기
 t47 ② 흐름(① 값 없음 → ②, ②→③, ②→사전 정보), 참값 '변화'의 위·아래(j53 의 저장값이 있으면)
-> 표 /docs/full/tables/하/, 중간값 /out/jr_full/ha/. 사용: JR_STAGE=full run.sh j52_ha_tables.py [t41 t42 t43 t45 t47]"""
from jr_common import *
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
import j11_tables as J11
import j5_eval as J5
HA = CJ/'judgerev_v1_ha_v1.json'; LK = CJ/'judgerev_v1_ha_v1.lock.json'
if LK.exists(): assert json.loads(LK.read_text())['config_sha256'] == sha(HA), 'ha v1 config changed after lock'
else:
    dump(LK, dict(at=now(), config='configs/phd/main_judgerev_v1/judgerev_v1_ha_v1.json', config_sha256=sha(HA), scientific_verdict=None)); jprogress(f'묶음 하 설정 잠금 judgerev_v1_ha_v1.json sha256 {sha(HA)}')
H = json.loads(HA.read_text()); TAUS = H['taus_m'][0]; PCT = H['percentiles'][0]; PLANS = H['plans'][0]; AT = H['target_point_area_m2'][0]; AG = H['truth_point_area_m2'][0]; AP = H['patch_area_m2'][0]
SUB = '하'; HD = JR/'ha'; HD.mkdir(parents=True, exist_ok=True); TDh = TD/SUB; TDh.mkdir(parents=True, exist_ok=True); FGh = FG/SUB; FGh.mkdir(parents=True, exist_ok=True)
LAB = {pl: pl.replace('설정 1 ', '') for pl in PLANS}; JUD = '설정 1 판단'; S1 = '설정 1'
CASE = J11.CASE; CORD = [0, 1, 10, 3, 2, 4, 5, -1, -2, -3]; MAIN7 = [0, 1, 10, 3, 2, 4, 5]
DATA = [('LoD2', 'LoD2 지붕', 1), ('LoD2', 'LoD2 벽', 2), ('ALS', '항공 LiDAR 지붕', 1), ('ALS', '항공 LiDAR 벽', 2)]
JN = {0: '일치', 1: '변화', 4: '신규', 2: '미관측', 3: '오관측'}; JORD = [0, 1, 4, 2, 3]
NC = 32; COFF = 16
def tload(prior, plan, tk=(), gk=()):
    z = np.load(JR/'eval_v2'/f'{prior}__{plan}.npz', mmap_mode='r'); t = {k: np.asarray(z['t_' + k]) for k in tk}; g = {k: np.asarray(z['g_' + k]) for k in gk}
    t['obs05'] = np.load(J11.OD/f'10__{prior}__{plan}.npz')['obs05']
    if 'dist' in t: t['d'] = np.nan_to_num(t['dist'], nan=np.inf); t['meas'] = t['obs05'] & (t['case'] != 5) & np.isfinite(t['dist'])
    if 'dist' in g: g['d'] = np.nan_to_num(g['dist'], nan=np.inf)
    return t, g
def thin(): return np.load(JR/'eval_v6'/'thin_10.npz')['keep_0050']
# ---------------- t41
def w41(item):
    prior, plan = item; t0 = time.time(); t, g = tload(prior, plan, ('case', 'kind', 'dist'), ('case', 'kind')); keep = thin(); assert len(keep) == len(g['case'])
    code = t['kind'].astype(np.int64)*NC + t['case'].astype(np.int64) + COFF; gc = g['kind'].astype(np.int64)*NC + g['case'].astype(np.int64) + COFF
    return item, dict(nAll=np.bincount(code, minlength=3*NC), nMeas=np.bincount(code[t['meas']], minlength=3*NC), gAll=np.bincount(gc[keep], minlength=3*NC)), round(time.time() - t0)
def t41(chk):
    with ProcessPoolExecutor(int(os.environ.get('J52_PROCS') or 3)) as ex: R = {it: o for it, o, s in ex.map(w41, [(p, pl) for p in PRIORS for pl in PLANS])}
    rows = []; gsame = {}
    for prior, dn, kk in DATA:
        for pl in PLANS:
            o = R[(prior, pl)]; tot = o['nAll'][kk*NC:(kk+1)*NC].sum(); totm = o['nMeas'][kk*NC:(kk+1)*NC].sum(); gt = o['gAll'][kk*NC:(kk+1)*NC].sum()
            for c in CORD:
                i = kk*NC + c + COFF; a, m, gg = o['nAll'][i], o['nMeas'][i], o['gAll'][i]
                if not (a or gg): continue
                rows.append(dict(data=dn, plan=LAB[pl], case=CASE[c], acc_area_m2=a*AT, acc_pct=100*a/tot if tot else np.nan, acc_measurable_m2=m*AT, acc_measurable_pct=100*m/totm if totm else np.nan, comp_area_m2=gg*AG, comp_pct=100*gg/gt if gt else np.nan, comp_points=int(gg)))
            rows.append(dict(data=dn, plan=LAB[pl], case='합', acc_area_m2=tot*AT, acc_pct=100., acc_measurable_m2=totm*AT, acc_measurable_pct=100., comp_area_m2=gt*AG, comp_pct=100., comp_points=int(gt)))
        gsame[dn] = bool(all(np.array_equal(R[(prior, pl)]['gAll'][kk*NC:(kk+1)*NC], R[(prior, JUD)]['gAll'][kk*NC:(kk+1)*NC]) for pl in PLANS))
    d = pd.DataFrame(rows); chk['t41_truth_case_counts_same_all_plans'] = gsame
    # 점검: 정확성 쪽 합 = 조각 수 x 0.0625(판의 그 면), 완전성 쪽 점 수 = 카 t31 truth_points_thin
    t31 = pd.read_csv(TD/'카'/'t31_eval_decomp_015.csv'); pc = {}; SB, _ = J5.sites_of_scope(); bl = [b for v in SB.values() for b in v]
    for prior, dn, kk in DATA:
        for pl in PLANS:
            z = np.load(JR/'pieces'/f'{prior}__{pl}.npz', mmap_mode='r'); npc = int(((np.asarray(z['kind']) == kk) & np.isin(np.asarray(z['building']), bl)).sum()); s = d[(d.data == dn) & (d.plan == LAB[pl]) & (d.case == '합')].iloc[0]
            r31 = t31[(t31.data == dn) & ((t31.plan == pl) | (t31.plan == LAB[pl]))]
            pc[f'{dn}|{LAB[pl]}'] = dict(acc_sum_m2=float(s.acc_area_m2), pieces_x_0_0625_scored_buildings=npc*.0625, equal=bool(abs(s.acc_area_m2 - npc*.0625) < 1e-6), comp_points=int(s.comp_points), t31_truth_points_thin=int(r31.truth_points_thin.iloc[0]) if len(r31) else None)
    t29 = pd.read_csv(TD/'카'/'t29_column_newface_v6.csv'); nn = {}
    for prior in PRIORS:
        a_ = d[(d.plan == '판단') & (d.case == '신규') & d.data.str.startswith(PN[prior] + ' ')].acc_area_m2.sum(); b_ = float(t29[(t29.prior == PN[prior]) & (t29.setting == S1)].new_area_m2.iloc[0]); nn[PN[prior]] = dict(t41_new_m2=a_, report_pa_t29_new_m2=b_, equal=bool(abs(a_ - b_) < 1e-6))
    chk['t41_new_area_equals_report_pa_t29'] = nn
    chk['t41_sum_check'] = pc; chk['t41_all_equal'] = all(v['equal'] and (v['t31_truth_points_thin'] is None or v['comp_points'] == v['t31_truth_points_thin']) for v in pc.values())
    write(SUB, 't41_case_area', d, '판마다 참값 분류별 넓이. 정확성 쪽 = 신호 면 목표 점(조각마다 25점) x 1/400 m², acc_pct = 그 자료·면 목표 점 전체 대비, acc_measurable = 그 가운데 잴 수 있는 점(관측 칸 안·정답 있음·원통 안 참값 있음; 정확성 분모). '
          '완전성 쪽 = 5 cm 솎은 참값 건물 점 x 0.0025 m²(점 하나 = 5 cm 칸 하나로 친 넓이), comp_pct = 그 면 솎은 참값 점 전체 대비. 참값 점의 분류 = 그 점이 속한 사전 정보 패치의 분류(판과 무관). 151동(150동 채점), 설정 1')
# ---------------- t42 · t43 (판단 판)
def auc(sw, sc):
    """틀린 신호 하나·맞은 신호 하나를 (넓이 같게) 고를 때 틀린 쪽 σ 가 더 큼(= 더 약함) 확률, 같으면 0.5."""
    if not len(sw) or not len(sc): return np.nan
    v, inv = np.unique(np.r_[sw, sc], return_inverse=True); cw = np.bincount(inv[:len(sw)], minlength=len(v)).astype(float); cc = np.bincount(inv[len(sw):], minlength=len(v)).astype(float)
    below = np.cumsum(cc) - cc; return float((cw*(below + .5*cc)).sum()/(len(sw)*len(sc)))
def w42(prior):
    t0 = time.time(); t, _ = tload(prior, JUD, ('case', 'kind', 'dist', 'judg', 'piece', 'branch')); sig = np.load(JR/'pieces'/f'{prior}__{JUD}.npz')['sigma']
    m = t['meas']; out = dict(n42={}, rows43=[]); code = (t['kind'].astype(np.int64)*NC + t['case'].astype(np.int64) + COFF)
    for tau in TAUS:
        ok = (t['d'] <= tau).astype(np.int64); c2 = (code*2 + ok)*5 + t['judg'].astype(np.int64); out['n42'][tau] = np.bincount(c2[m], minlength=3*NC*2*5).reshape(3*NC, 2, 5)
    s = sig[t['piece'][m]]; kind = t['kind'][m]; case = t['case'][m]; d = t['d'][m]
    for prior_, dn, kk in DATA:
        if prior_ != prior: continue
        for c in [None] + MAIN7:
            sel = (kind == kk) & ((case == c) if c is not None else True)
            if not sel.any(): continue
            for tau in TAUS:
                okk = d[sel] <= tau; sc0 = s[sel][okk]; sw0 = s[sel][~okk]; sc = sc0[np.isfinite(sc0)]; sw = sw0[np.isfinite(sw0)]; qc = np.percentile(sc, PCT) if len(sc) else [np.nan]*5; qw = np.percentile(sw, PCT) if len(sw) else [np.nan]*5
                r = dict(data=dn, case='전체' if c is None else CASE[c], tau=tau, right_m2=len(sc)*AT, wrong_m2=len(sw)*AT, right_no_sigma_m2=(len(sc0) - len(sc))*AT, wrong_no_sigma_m2=(len(sw0) - len(sw))*AT, **{f'right_p{p:02d}': q for p, q in zip(PCT, qc)}, **{f'wrong_p{p:02d}': q for p, q in zip(PCT, qw)}, p_wrong_weaker=auc(sw, sc)); tot_ = len(sc0) + len(sw0); r.update(right_pct=100*len(sc)/tot_, wrong_pct=100*len(sw)/tot_, right_no_sigma_pct=100*(len(sc0) - len(sc))/tot_, wrong_no_sigma_pct=100*(len(sw0) - len(sw))/tot_)
                out['rows43'].append(r)
    out['seconds'] = round(time.time() - t0); return prior, out
def t42_43(chk, which):
    with ProcessPoolExecutor(2) as ex: R = dict(ex.map(w42, PRIORS))
    if 't42' in which:
        t21 = pd.read_csv(TD/'카'/'t21_column_accuracy_v6.csv'); rows = []; dif = []
        for prior, dn, kk in DATA:
            for tau in TAUS:
                n = R[prior]['n42'][tau]
                for c in MAIN7[:-1]:
                    i = kk*NC + c + COFF; den = n[i].sum()
                    if not den: continue
                    for okv, okn in [(1, '맞음'), (0, '틀림')]:
                        r = dict(data=dn, tau=tau, case=CASE[c], signal=okn, case_measurable_m2=den*AT)
                        for j in JORD: r[f'{JN[j]}_pct'] = 100*n[i, okv, j]/den
                        r['합_pct'] = 100*n[i, okv].sum()/den
                        for j in JORD: r[f'{JN[j]}_m2'] = n[i, okv, j]*AT
                        rows.append(r)
                    a = 100*n[i, 1].sum()/den; ref = t21[(t21.data == dn) & (t21.case == CASE[c]) & np.isclose(t21.tau, tau)]['설정 1·판단']
                    if len(ref) and np.isfinite(ref.iloc[0]): dif.append(dict(data=dn, tau=tau, case=CASE[c], t42=a, t21=float(ref.iloc[0]), diff=a - float(ref.iloc[0])))
        chk['t42_vs_t21'] = dict(rows=len(dif), max_abs_diff_pctp=float(max(abs(x['diff']) for x in dif)), within_0_1=bool(all(abs(x['diff']) <= .1 for x in dif)))
        write(SUB, 't42_error_source', pd.DataFrame(rows), '판단 판(설정 1) 오류의 출처. 줄 = 참값 분류 x 신호 맞음/틀림(|거리| <= τ), 열 = 판단 분류(조각의 판정: 일치 = 두 자료, 변화 = 영상, 신규 = 새 면, 미관측 = 사전 정보·영상 없음, 오관측 = 사전 정보·영상 틀림). '
              '칸 = 그 참값 분류의 잴 수 있는 넓이 대비 %(목표 점 단위, 묶음 카 B-점). 맞음 줄 합 = 그 분류의 정확성(t21_column_accuracy_v6 설정 1·판단 열)')
    if 't43' in which:
        rows = [r for p in PRIORS for r in R[p]['rows43']]
        write(SUB, 't43_strength', pd.DataFrame(rows), '판단 판(설정 1) 신호 면 목표 점의 세기 = 판단이 넘긴 σ(m): 조각 파일 jr_full/pieces/<사전 정보>__설정 1 판단.npz 의 sigma 열(학습 목표 파일 target_surface_<사전 정보>.npz 의 sigma 와 같은 열·같은 단위, j4_targets). '
              '학습은 깊이 손실 가중치를 clip(σ_ref/σ, 0.1, 10) 로 만든다(main_depthfix_v1 df24) → σ 가 클수록 약한 신호. 잴 수 있는 점만. σ 가 없는(NaN) 조각의 점은 백분위·확률에서 빼고 *_no_sigma_m2 에 넓이만 적음. right/wrong = |거리| <= τ / > τ. 백분위는 넓이 가중(점마다 같은 넓이). *_pct = 그 줄의 잴 수 있는 넓이 대비. '
              'p_wrong_weaker = 틀린 신호 하나·맞은 신호 하나를 넓이 가중으로 골랐을 때 틀린 쪽 σ 가 더 클(약할) 확률, 같으면 0.5')
    chk['t42_43_seconds'] = {p: R[p]['seconds'] for p in PRIORS}
# ---------------- 패치 단위 판정(설정 1)
def patch_state(prior):
    SB, B = J5.sites_of_scope(); bl = [b for v in SB.values() for b in v]
    G = np.load(JR/'column'/f'judge_{prior}.npz'); Z = loadz(JR/f'judgeC_{prior}.npz', ['patch_index', 'answer']); idx = G['patch_index']; assert np.array_equal(Z['patch_index'], idx)
    P = loadz(inp('patches', prior=prior), ['kind', 'building', 'prior_height_m', 'normal']); good = np.isfinite(P['prior_height_m'][idx]) & np.isfinite(P['normal'][idx]).all(1) & np.isin(P['building'][idx], bl)
    S = {k: G[f'{S1}|{k}'] for k in ['r1', 'route1', 'route2', 'n_win', 'cons_win', 'r3', 'J|1+2+3단계']}; S['r2'] = G['r2']
    return dict(idx=idx, case=Z['answer'], kind=P['kind'][idx], building=P['building'][idx], good=good, **S)
def t45(chk):
    rows = []; dist = []; H45 = {}; c45 = {}
    for prior in PRIORS:
        S = patch_state(prior); go3 = S['route1'] | S['route2']; g = S['good']; frac = np.where(S['n_win'] >= 4, S['cons_win']/np.maximum(S['n_win'], 1), np.nan)
        rev = go3 & (S['r3'] != 1); np.savez(HD/f't45_reverted_{prior}.npz', patch=S['idx'][g & rev], route1=S['route1'][g & rev], case=S['case'][g & rev])
        for sn, kk in [('지붕', 1), ('벽', 2)]:
            for c in [1, 2]:
                m = g & go3 & (S['kind'] == kk) & (S['case'] == c)
                if not m.any(): continue
                r = dict(prior=PN[prior], surface=sn, case=CASE[c], step3_m2=m.sum()*AP, image_m2=(m & (S['r3'] == 1)).sum()*AP, reverted_m2=(m & (S['r3'] != 1)).sum()*AP,
                         reverted_min_sample_m2=(m & (S['r3'] == -1)).sum()*AP, reverted_ratio_m2=(m & (S['r3'] == 0)).sum()*AP,
                         reverted_from_step1_m2=(m & (S['r3'] != 1) & S['route1']).sum()*AP, reverted_from_step2_m2=(m & (S['r3'] != 1) & S['route2']).sum()*AP,
                         image_from_step1_m2=(m & (S['r3'] == 1) & S['route1']).sum()*AP, image_from_step2_m2=(m & (S['r3'] == 1) & S['route2']).sum()*AP)
                for k_ in [k for k in list(r) if k.endswith('_m2') and k != 'step3_m2']: r[k_.replace('_m2', '_pct')] = 100*r[k_]/r['step3_m2']
                rows.append(r)
                f_ = frac[m]; f_ = f_[np.isfinite(f_)]; n_ = S['n_win'][m]
                dist.append(dict(prior=PN[prior], surface=sn, case=CASE[c], countable_m2=len(f_)*AP, **{f'ratio_p{p:02d}': q for p, q in zip(PCT, np.percentile(f_, PCT) if len(f_) else [np.nan]*5)},
                                 **{f'n_win_p{p:02d}': q for p, q in zip(PCT, np.percentile(n_, PCT))}, ratio_gt_0_5_m2=(f_ > .5).sum()*AP, ratio_gt_0_5_pct=100*(f_ > .5).sum()/max(len(f_), 1), countable_pct=100*len(f_)/max(m.sum(), 1)))
                H45[f'{PN[prior]}|{sn}|{CASE[c]}'] = np.histogram(f_, bins=np.linspace(0, 1, 21))[0].tolist()
        # 점검: 1+2단계 → 1+2+3단계 '변화' 정확성 차이를 되돌린 패치 / 나머지로 나눔(τ 0.15)
        rv = S['idx'][g & rev]
        for pl in ['설정 1 1+2단계', '설정 1 1+2+3단계']:
            t, _ = tload(prior, pl, ('case', 'kind', 'dist', 'piece')); pp = np.load(JR/'pieces'/f'{prior}__{pl}.npz')['patch']; inrev = np.isin(pp, rv)[t['piece']]
            for sn, kk in [('지붕', 1), ('벽', 2)]:
                m = t['meas'] & (t['case'] == 1) & (t['kind'] == kk)
                for part, pm in [('되돌린 패치', inrev), ('나머지', ~inrev)]:
                    mm = m & pm; c45.setdefault(f'{PN[prior]} {sn}', {}).setdefault(part, {})[LAB[pl]] = dict(measurable_m2=float(mm.sum()*AT), right_m2=float((mm & (t['d'] <= .15)).sum()*AT))
            del t
    for k, v in c45.items():
        tot = {pl: sum(v[p][pl]['right_m2'] for p in v)/max(sum(v[p][pl]['measurable_m2'] for p in v), 1e-12)*100 for pl in ['1+2단계', '1+2+3단계']}
        v['P_change_1+2단계'] = tot['1+2단계']; v['P_change_1+2+3단계'] = tot['1+2+3단계']; v['diff_pctp'] = tot['1+2+3단계'] - tot['1+2단계']
        v['rest_unchanged'] = bool(abs(v['나머지']['1+2단계']['measurable_m2'] - v['나머지']['1+2+3단계']['measurable_m2']) < 1e-6 and abs(v['나머지']['1+2단계']['right_m2'] - v['나머지']['1+2+3단계']['right_m2']) < 1e-6)
    chk['t45_check_change_accuracy'] = c45; dump(HD/'t45_hist.json', dict(bins=np.linspace(0, 1, 21).tolist(), hist=H45))
    write(SUB, 't45_step3_change', pd.DataFrame(rows), "판단 판(설정 1) ③으로 간 사전 정보 패치(① 다르다 = 1단계에서, ② → ③ = 2단계에서) 가운데 참값 분류 '변화'·'오관측'. image = ③이 영상을 씀(일관된 점 비율 > 0.5), reverted = 사전 정보로 되돌림"
          "(min_sample = 창 영상 점 4개 미만으로 셀 수 없음, ratio = 비율 <= 0.5). from_step1/2 = ①·②에서 옴. 넓이 = 패치 x 0.0625 m², *_pct = ③으로 간 넓이 대비")
    write(SUB, 't45_step3_change_dist', pd.DataFrame(dist), "같은 패치의 일관된 점 비율(창 영상 점 4개 이상인 패치만) 과 창 영상 점 수(모든 ③ 패치)의 5·25·50·75·95 백분위. 넓이 가중 = 패치 수 가중(패치 넓이 같음)")
def t47(chk):
    rows = []; SG = {}
    for prior in PRIORS:
        S = patch_state(prior); g = S['good']; f_ = HD/f'sign_change_{prior}.npz'; sign = None
        SBs, _ = J5.sites_of_scope(); pf = [HD/'parts'/f'{prior}__{s_}.npz' for s_ in SBs]
        if not f_.exists() and all(x.exists() for x in pf):
            zz = [np.load(x) for x in pf]; zz = [x for x in zz if 'ch_patch' in x.files]; np.savez(f_, patch=np.concatenate([x['ch_patch'] for x in zz]), sign=np.concatenate([x['ch_sign'] for x in zz]), n=np.concatenate([x['ch_n'] for x in zz]))
        if f_.exists():
            z = np.load(f_); pos = -np.ones(int(S['idx'].max()) + 1, np.int64); pos[S['idx']] = np.arange(len(S['idx'])); sign = np.full(len(S['idx']), np.nan); ok = z['patch'] <= S['idx'].max(); sign[pos[z['patch'][ok]]] = z['sign'][ok]
        r1n = {0: '① 같다', 1: '① 다르다', 2: '① 값 없음(→ ②)'}
        for sn, kk in [('지붕', 1), ('벽', 2)]:
            k_ = g & (S['kind'] == kk); n2 = k_ & (S['r1'] == 2)
            flows = [('패치 전체', k_)] + [(r1n.get(v, f'① 코드 {v}'), k_ & (S['r1'] == v)) for v in np.unique(S['r1'][k_])] + [('② → ③(면이 사라졌을 수 있음)', n2 & (S['r2'] == 1)), ('② → 사전 정보(미관측)', n2 & (S['r2'] != 1)),
                     ('② → ③ → 영상', n2 & (S['r2'] == 1) & (S['r3'] == 1)), ('② → ③ → 사전 정보로 되돌림', n2 & (S['r2'] == 1) & (S['r3'] != 1))]
            for fn, m in flows:
                r = dict(prior=PN[prior], surface=sn, flow=fn, area_m2=m.sum()*AP, pct_of_step2=100*m.sum()/max(n2.sum(), 1) if fn.startswith('②') else np.nan)
                for c in CORD:
                    a = (m & (S['case'] == c)).sum()
                    if a: r[f'{CASE[c]}_m2'] = a*AP; r[f'{CASE[c]}_pct'] = 100*a/max(m.sum(), 1)
                if sign is not None:
                    ch = m & (S['case'] == 1); r['변화_below_m2'] = (ch & (sign < 0)).sum()*AP; r['변화_above_m2'] = (ch & (sign > 0)).sum()*AP; r['변화_not_checkable_m2'] = (ch & ~np.isfinite(sign)).sum()*AP
                    for k_ in ['below', 'above', 'not_checkable']: r[f'변화_{k_}_pct'] = 100*r[f'변화_{k_}_m2']/max(ch.sum()*AP, 1e-12) if ch.any() else np.nan
                rows.append(r)
        SG[prior] = sign is not None
    chk['t47_sign_available'] = SG
    write(SUB, 't47_step2_flow', pd.DataFrame(rows), "판단 판(설정 1) ② 흐름. ① 값 없음(창 영상 점 모자람) → ②: ② 가 '면이 사라졌을 수 있음'(r2 = 1)이면 ③으로, 아니면 사전 정보(미관측). 분류 열 = 참값 분류별 넓이(m², 패치 x 0.0625)와 그 흐름 넓이 대비 %. 변화_*_pct = 그 흐름의 '변화' 넓이 대비. "
          "변화_below/above = 참값 '변화' 가운데 참값 면이 사전 정보 면보다 아래(사라졌거나 내려감)/위 — 사전 정보 면 가운데 법선 원통(반지름 0.125 m, 지붕 ±10·벽 ±5 m) 안 참값 점 법선 거리 평균의 부호(묶음 타 t38 과 같은 셈, j53), 4점 미만 = not_checkable")
def main():
    T = Timer(); which = sys.argv[1:] or ['t41', 't42', 't43', 't45', 't47']; f = TDh/'checks_ha.json'; chk = json.loads(f.read_text()) if f.exists() else dict(at=now(), scientific_verdict=None, config_sha256=sha(HA))
    for w in which:
        t0 = T.s()
        if w == 't41': t41(chk)
        if w in ('t42', 't43') and 't42_43_seconds' not in chk.get('_done', []): t42_43(chk, [x for x in which if x in ('t42', 't43')]); chk.setdefault('_done', []).append('t42_43_seconds')
        if w == 't45': t45(chk)
        if w == 't47': t47(chk)
        chk.setdefault('seconds', {})[w] = round(T.s() - t0); dump(f, chk); jprogress(f'묶음 하 {w} 끝, {T.s() - t0:.0f} s'); print('DONE', w, round(T.s() - t0), flush=True)
    chk.pop('_done', None); dump(f, chk); print(json.dumps(jsafe(chk), ensure_ascii=False)[:4000])
if __name__ == '__main__': main()

"""묶음 아 표: 새 채점 규칙(2.1 관측 나 방식, 2.2 정답 없음 뺌, 2.3 같은 문턱 0.15·0.30 m). 거리는 묶음 사 저장값(jr/eval_v2·eval_add_v2), 관측은 j10_obs(jr/eval_v3).
t11_plans_v3, t12_cases_v3, t13_places_v3, t14_newface_groups(+민감도), t15_sparsification, 곡선 표(그림 fig11·fig14 용), 점검 checks_v3.json. 표 = docs/tables/아/.
사용: run.sh j11_tables.py"""
from jr_common import *
import pandas as pd
from scipy.spatial import cKDTree
import j4_targets as J4T
import j5_eval as J5
R3 = json.loads((CJ/'judgerev_v1_rescore_v3.json').read_text()); assert sha(CJ/'judgerev_v1_rescore_v3.json') == json.loads((CJ/'judgerev_v1_rescore_v3.lock.json').read_text())['config_sha256'], 'rescore v3 config changed after lock'
OD = JR/'eval_v3'; SUB = '아'; SC = {'10': JR/'eval_v2', 'add': JR/'eval_add_v2'}; SCN = {'10': '10동', 'add': '더한 두 동'}
if JS == 'full': SC = {'10': JR/'eval_v2'}; SCN = {'10': '151동'}   # 151동: 범위 하나(더한 두 동도 151동 안), 이름만 바꿈
PLANS = J4T.PLANS; TAUS = R3['tau_m'][0]
CASE = {0: '일치', 1: '변화', 10: '신규', 3: '미관측', 2: '오관측', 4: '둘 다 틀림', 5: '정답 없음', -1: '사전 정보 높이 없음', -2: '사전 정보 없음', -3: '범위 밖 건물 패치'}
CLS5 = [0, 1, 10, 3, 2]
JUDG = {0: '일치', 1: '변화', 4: '신규', 2: '미관측', 3: '오관측'}  # 판정 코드(판단의 분류)
SURF = [('지붕', 1), ('벽', 2), ('모두', None)]
CURVE = np.round(np.arange(R3['curve_m']['from'], R3['curve_m']['to'] + 1e-9, R3['curve_m']['step']), 2)
def pct(ok, m): return 100*float(ok[m].mean()) if m.any() else np.nan
def trapz(y, x): y = np.asarray(y, float); x = np.asarray(x, float); return float(((y[1:] + y[:-1])/2*np.diff(x)).sum())
def F_(p, r): return 2*p*r/(p + r) if (np.isfinite(p) and np.isfinite(r) and p + r > 0) else np.nan
def load(scope, prior, plan, gkeys=('dist', 'nn', 'case', 'place', 'kind')):
    f = SC[scope]/f'{prior}__{plan}.npz'
    if not f.exists(): return None
    z = np.load(f, mmap_mode='r'); t = {k: np.asarray(z['t_' + k]) for k in ['dist', 'nn', 'case', 'place', 'kind', 'judg', 'branch', 'piece', 'obs', 'tau', 'site']}
    g = {k: np.asarray(z['g_' + k]) for k in gkeys}; t['obs05'] = np.load(OD/f'{scope}__{prior}__{plan}.npz')['obs05']; assert len(t['obs05']) == len(t['dist'])
    t['d'] = np.nan_to_num(t['dist'], nan=np.inf); t['dn'] = np.nan_to_num(t['nn'], nan=np.inf); g['d'] = np.nan_to_num(g['dist'], nan=np.inf)
    if 'nn' in g: g['dn'] = np.nan_to_num(g['nn'], nan=np.inf)
    return t, g
def sparsify(err, sig, dist, rng_seed, reps):
    """err 0/1, sig σ, dist 실제 거리(inf 가능). f 마다 남은 점의 오차율: σ 큰 점부터 / 실제 거리 큰 점부터 / 무작위(reps 평균)."""
    fs = np.round(np.arange(R3['sparsification']['f']['from'], R3['sparsification']['f']['to'] + 1e-9, R3['sparsification']['f']['step'][0]), 2); N = len(err); ks = np.floor(fs*N).astype(int)
    def curve(order):
        c = np.r_[0, np.cumsum(err[order])]; tot = c[-1]; return np.array([(tot - c[k])/(N - k) for k in ks])
    s = curve(np.argsort(-sig, kind='stable')); o = curve(np.argsort(-dist, kind='stable')); rng = np.random.default_rng(rng_seed)
    r = np.mean([curve(rng.permutation(N)) for _ in range(reps)], 0); return fs, s, o, r
def main():
    T = Timer()
    if os.environ.get('J11_REST') == '1':  # 앞 부분(t11~t13) 이미 냄: 점검 값만 읽고 3·4절만
        f_ = TD/SUB/'checks_v3_main.json'; chk = json.loads(f_.read_text()) if f_.exists() else dict(at=now(), scientific_verdict=None, config_sha256=sha(CJ/'judgerev_v1_rescore_v3.json'))
        if not f_.exists():
            for prior in PRIORS:
                t, _ = load('10', prior, '판 4 v2'); chk.setdefault('rule_off_plan4v2_P_all', {})[PN[prior]] = dict(v2_cells_judgment_tau_with_no_answer=pct(t['d'] <= t['tau'], t['obs']), no_observation_rule=pct(t['d'] <= t['tau'], np.ones(len(t['d']), bool)))
            for scope in SC:
                for f in sorted(SC[scope].glob('*__*.npz')): chk.setdefault('target_points_same_as_사', {})[f'{scope}|{f.name[:-4].replace("__", "|")}'] = int(np.load(f, mmap_mode='r')['t_dist'].shape[0])
            dump(f_, chk)
        newface(chk); sparsification(chk); chk['seconds_rest'] = T.s(); dump(TD/SUB/'checks_v3.json', chk); jprogress(f'묶음 아 표(3·4절) 끝: {T.s():.0f} s'); print(json.dumps(jsafe(chk), ensure_ascii=False)[:3000]); return
    rows11 = []; rows12 = []; rows12b = []; rows13 = []; curves = []; chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(CJ/'judgerev_v1_rescore_v3.json'))
    for scope in SC:
        for prior in PRIORS:
            for plan in PLANS:
                L_ = load(scope, prior, plan)
                if L_ is None: continue
                t, g = L_; obs = t['obs05']; na = t['case'] == 5; main_ = obs & ~na
                for sn, k in SURF:
                    tk = (t['kind'] == k) if k else np.ones(len(obs), bool); gk = (g['kind'] == k) if k else np.ones(len(g['kind']), bool); m = tk & main_
                    r = dict(scope=SCN[scope], prior=PN[prior], surface=sn, plan=plan, target_points=int(m.sum()), target_m2=m.sum()/400, unobserved_pct=pct(~obs, tk), truth_points=int(gk.sum()))
                    for tau in TAUS:
                        tt = f'{int(round(tau*100)):03d}'; p = pct(t['d'] <= tau, m); rc = pct(g['d'] <= tau, gk); r.update({f'P_{tt}': p, f'R_{tt}': rc, f'F_{tt}': F_(p, rc), f'P_nn_{tt}': pct(t['dn'] <= tau, m), f'R_nn_{tt}': pct(g['dn'] <= tau, gk)})
                    r['no_truth_pct'] = pct(~np.isfinite(t['dist']), m); r['no_answer_m2'] = float((tk & na).sum())/400; r['no_answer_obs_m2'] = float((tk & na & obs).sum())/400
                    for tau in TAUS: r[f'no_answer_P_{int(round(tau*100)):03d}'] = pct(t['d'] <= tau, tk & na & obs)
                    rows11.append(r)
                    for c, cn in CASE.items():
                        mt = tk & obs & (t['case'] == c); mg = gk & (g['case'] == c)
                        if not (mt.any() or mg.any()): continue
                        rows12.append(dict(scope=SCN[scope], prior=PN[prior], surface=sn, plan=plan, case=cn, in_main=c != 5, target_points=int(mt.sum()), target_m2=mt.sum()/400, unobserved_pct=pct(~obs, tk & (t['case'] == c)),
                                           P_015=pct(t['d'] <= .15, mt), P_030=pct(t['d'] <= .30, mt), truth_points=int(mg.sum()), R_015=pct(g['d'] <= .15, mg), R_030=pct(g['d'] <= .30, mg)))
                    for c, cn in JUDG.items():
                        mt = tk & main_ & (t['judg'] == c)
                        if mt.any(): rows12b.append(dict(scope=SCN[scope], prior=PN[prior], surface=sn, plan=plan, judgment=cn, target_points=int(mt.sum()), target_m2=mt.sum()/400, P_015=pct(t['d'] <= .15, mt), P_030=pct(t['d'] <= .30, mt)))
                    for c, cn in PLACE.items():
                        mt = tk & main_ & (t['place'] == c); mg = gk & (g['place'] == c)
                        if not (mt.any() or mg.any()): continue
                        rows13.append(dict(scope=SCN[scope], prior=PN[prior], surface=sn, plan=plan, place=cn, target_points=int(mt.sum()), P_015=pct(t['d'] <= .15, mt), P_030=pct(t['d'] <= .30, mt), truth_points=int(mg.sum()), R_015=pct(g['d'] <= .15, mg), R_030=pct(g['d'] <= .30, mg)))
                    if scope == '10':
                        for x in CURVE: p = pct(t['d'] <= x, m); rc = pct(g['d'] <= x, gk); curves.append(dict(prior=PN[prior], surface=sn, plan=plan, tau=x, P=p, R=rc, F=F_(p, rc)))
                # 점검: 2.1 끈 판(묶음 사 규칙: 관측 = v2 3차원 칸, 정답 없음 넣음, 판정별 τ)
                if scope == '10' and plan == '판 4 v2':
                    chk.setdefault('rule_off_plan4v2_P_all', {})[PN[prior]] = dict(v2_cells_judgment_tau_with_no_answer=pct(t['d'] <= t['tau'], t['obs']), no_observation_rule=pct(t['d'] <= t['tau'], np.ones(len(obs), bool)))
                # 점검: 목표 점 수 = 묶음 사
                chk.setdefault('target_points_same_as_사', {})[f'{scope}|{prior}|{plan}'] = int(len(t['dist']))
                print('T', scope, prior, plan, round(T.s()), flush=True)
    note = '정확성 P(관측된 목표 점, 정답 없음 뺌; 법선 원통 안 참값 없음 = 틀림), 완전성 R(건물 참값 점 전부), F = 2PR/(P+R), 문턱 0.15·0.30 m 같음. _nn = 3차원 가장 가까운 점(비교). unobserved_pct = 반지름 0.5 m 안 참값 점 없는 목표 점 %(모든 경우). no_answer = 정답 없음 넓이(m²)와 관측된 것의 P'
    write(SUB, 't11_plans_v3', pd.DataFrame(rows11), note)
    write(SUB, 't12_cases_v3', pd.DataFrame(rows12), '분류별(관측된 목표 점). in_main = 본 지표에 들어감(정답 없음만 아님). R = 참값 점이 든 사전 정보 패치 기둥의 경우')
    write(SUB, 't12_judgments_v3', pd.DataFrame(rows12b), '판단의 판정별 정확성(본 지표 모집단). 판정 이름: 두 자료 = 일치, 영상 = 변화, 새 면 = 신규, 사전 정보(영상 없음) = 미관측, 사전 정보(영상 틀림) = 오관측')
    write(SUB, 't13_places_v3', pd.DataFrame(rows13), '자리별(본 지표 모집단). 목표 점 = 조각 자리, 참값 점 = 든 기둥 패치의 자리')
    write(SUB, 'c11_curves_v3', pd.DataFrame(curves), '10동 곡선(fig11): 같은 문턱 τ, 본 지표 모집단')
    chk['seconds_t11_13'] = T.s(); dump(TD/SUB/'checks_v3_main.json', chk); newface(chk); sparsification(chk)
    chk['seconds'] = T.s(); dump(TD/SUB/'checks_v3.json', chk); jprogress(f'묶음 아 표 끝: {T.s():.0f} s'); print(json.dumps(jsafe(chk), ensure_ascii=False)[:3000])
def groups_of(pc, prior, B, hmax):
    """3절 무리: 0 건물 아님, 1 작은 면, 2 실제 신축·증축. pc = 갈래 나 조각(c, building)."""
    NF = R3['new_face_groups']; Bf = buildings('full'); out = np.full(len(pc['c']), 2, np.int8); share = np.full(len(pc['c']), np.nan)
    for b in np.unique(pc['building']):
        mb = pc['building'] == b; tiles = Bf[b]['tiles']; G = [np.load(JR/'gt'/f'{t}.npz') for t in tiles]
        X = np.concatenate([z['xyz'] for z in G]).astype(np.float64); bl = sorted(Bf); bn = np.concatenate([z['bidx'] for z in G]); bpt = np.concatenate([(z['hag'] >= 2.5) & (z['resid'] <= .10) for z in G]) & (bn >= 0) & np.isin(np.array(bl)[np.maximum(bn, 0)], list(Bf)) & (bn >= 0)
        rr = NF['not_building']['radius_m'][0]; na_ = cKDTree(X).query_ball_point(pc['c'][mb], rr, workers=24, return_length=True); nbp = cKDTree(X[bpt]).query_ball_point(pc['c'][mb], rr, workers=24, return_length=True) if bpt.any() else np.zeros(mb.sum())
        share[mb] = np.where(na_ > 0, nbp/np.maximum(na_, 1), np.nan); del X
    nb_ = np.nan_to_num(share, nan=0.) < NF['not_building']['building_share_lt'][0]; out[nb_] = 0
    P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'prior_height_m', 'building']); ok = np.isin(P['building'], list(B)) & np.isfinite(P['prior_height_m']) & np.isfinite(P['normal']).all(1)
    base = (P['centre'] + np.nan_to_num(P['prior_height_m'])[:, None]*np.nan_to_num(P['normal']))[ok]; dh, _ = cKDTree(base[:, :2]).query(pc['c'][:, :2], workers=24)
    res = {}
    for h in hmax:
        o = out.copy(); o[(o == 2) & (dh <= h)] = 1; res[h] = o
    return res, share, dh
def newface(chk):
    """t14: 새 판 갈래 나 조각 무리별 넓이·정확성·더한 완전성. 10동·더한 두 동 따로."""
    T = Timer(); NF = R3['new_face_groups']; H0 = NF['small_face']['horizontal_m'][0]; HS = NF['sensitivity_horizontal_m'][0]; GN = {0: '건물 아님', 1: '작은 면', 2: '실제 신축·증축'}; rows = []; srows = []; Bsc = dict(buildings(JS)); Bf = buildings('full')
    add = json.loads((JR/'cases_added.json').read_text())['added']; Bsc.update({b: Bf[b] for b in add}); gsave = {}
    for scope in SC:
        for prior in PRIORS:
            L_ = load(scope, prior, '새 판')
            if L_ is None: continue
            t, g = L_; pcs = loadz(JR/'pieces'/f'{prior}__새 판.npz', ['c', 'n', 't1', 'building', 'branch'])
            up = np.unique(t['piece'][t['branch'] == 1]); pc = {k: pcs[k][up] for k in ['c', 'building']}
            gr, share, dh = groups_of(pc, prior, Bsc, [H0] + HS); gmap = {h: dict(zip(up.tolist(), v.tolist())) for h, v in gr.items()}
            gsave[f'{scope}|{prior}'] = dict(piece=up, group=gr[H0], share=share, dh=dh)
            gpt = -np.ones(len(t['piece']), np.int8); mb1 = t['branch'] == 1; lut = -np.ones(len(pcs['c']), np.int8); lut[up] = gr[H0]; gpt[mb1] = lut[t['piece'][mb1]]
            obs = t['obs05']; area_new = float(mb1.sum())/400
            # 더한 완전성: 새로 맞은 참값 점 -> 새 판 목표 점 가운데 가장 가까운 점의 무리
            base = {bn: load(scope, prior, bn, ('dist',)) for bn in ['판 4 + C', '판 4 + C(③ 새)']}
            gain = {}
            if all(v is not None for v in base.values()):
                Pt = J5.expand({k: pcs[k][t['piece'][::25]] for k in ['c', 'n', 't1']})[0]; st = t['site']; gs = np.asarray(np.load(SC[scope]/f'{prior}__새 판.npz', mmap_mode='r')['g_site']); gx = None
                for bn, (tb, gb) in base.items():
                    for tau in TAUS:
                        newly = (g['d'] <= tau) & ~(gb['d'] <= tau); lab = np.full(len(newly), -9, np.int8)
                        for site in np.unique(gs[newly]):
                            gsi = np.flatnonzero(gs == site); ms = np.flatnonzero(newly & (gs == site)); mt = np.flatnonzero(st == site); Xs = gt_building_points(site, scope); assert len(Xs) == len(gsi)
                            _, j = cKDTree(Pt[mt]).query(Xs[ms - gsi[0]], workers=24); jj = mt[j]; lab[ms] = np.where(t['branch'][jj] == 1, gpt[jj], -1)
                        n_all = len(newly); gain[(bn, tau)] = {gi: 100*float((lab == gi).sum())/n_all for gi in [-1, 0, 1, 2]}
                        gain[(bn, tau)]['total'] = 100*float(newly.sum())/n_all - 100*float(((gb['d'] <= tau) & ~(g['d'] <= tau)).sum())/n_all
            for gi, gn in GN.items():
                m = gpt == gi; mo = m & obs & (t['case'] != 5)
                r = dict(scope=SCN[scope], prior=PN[prior], group=gn, area_m2=float(m.sum())/400, area_pct_of_new=100*float(m.sum())/max(mb1.sum(), 1), unobserved_pct=pct(~obs, m), P_015=pct(t['d'] <= .15, mo), P_030=pct(t['d'] <= .30, mo))
                for (bn, tau), v in gain.items(): r[f'R_gain_{int(round(tau*100)):03d}_vs_{"판4C" if bn == "판 4 + C" else "판4C③새"}'] = v[gi]
                rows.append(r)
            if gain:
                r = dict(scope=SCN[scope], prior=PN[prior], group='갈래 가 몫(가장 가까운 점이 갈래 가)', area_m2=np.nan)
                for (bn, tau), v in gain.items(): r[f'R_gain_{int(round(tau*100)):03d}_vs_{"판4C" if bn == "판 4 + C" else "판4C③새"}'] = v[-1]
                rows.append(r); r = dict(scope=SCN[scope], prior=PN[prior], group='완전성 차이(새 판 − 기준 판)', area_m2=area_new)
                for (bn, tau), v in gain.items(): r[f'R_gain_{int(round(tau*100)):03d}_vs_{"판4C" if bn == "판 4 + C" else "판4C③새"}'] = v['total']
                rows.append(r)
            chk.setdefault('newface_area_sum_eq', {})[f'{scope}|{prior}'] = dict(new_m2=area_new, groups_m2=float((gpt >= 0).sum())/400, equal=bool((gpt >= 0).sum() == mb1.sum()))
            for h in [H0] + HS:
                lut = -np.ones(len(pcs['c']), np.int8); lut[up] = gr[h]; gg = lut[t['piece'][mb1]]
                srows.append(dict(scope=SCN[scope], prior=PN[prior], horizontal_m=h, **{GN[i]: float((gg == i).sum())/400 for i in GN}))
            print('NF', scope, prior, round(T.s()), flush=True)
    write(SUB, 't14_newface_groups', pd.DataFrame(rows), '새 판 신규 조각 무리(차례: 건물 아님 = 1 m 안 참값 점 가운데 건물 점 < 절반 → 작은 면 = 가장 가까운 사전 정보 패치까지 수평 ≤ 1.0 m → 실제 신축·증축). P = 관측된 목표 점, 정답 없음 뺌. R_gain = 새로 맞은 참값 건물 점(%p, 건물 참값 점 전체 기준)을 가장 가까운 새 판 목표 점의 무리로 나눔; 완전성 차이 줄은 새로 맞음 − 새로 놓침')
    write(SUB, 't14_newface_groups_sens', pd.DataFrame(srows), '민감도: 작은 면 수평 거리별 무리 넓이(m²)')
    savez(JR/'eval_v3'/'newface_groups.npz', **{f'{k.replace("|", "__")}__{kk}': vv for k, v in gsave.items() for kk, vv in v.items()}); chk['seconds_newface'] = T.s()
_GTB = {}
def gt_building_points(site, scope):
    """평가 파일 g_ 차례의 참값 건물 점 좌표(j5 gt_site 와 같은 고르기·차례)."""
    if (scope, site) in _GTB: return _GTB[(scope, site)]
    if scope == '10': SB, B = J5.sites_of_scope(); blds = SB[site]
    else: B = {b: buildings('full')[b] for b in json.loads((JR/'cases_added.json').read_text())['added']}; blds = ['DEBY_LOD2_' + site] if ('DEBY_LOD2_' + site) in B else [b for b in B if b.endswith(site)]
    G = J5.gt_site(blds, B); _GTB[(scope, site)] = G['xyz'][G['bpt']].astype(np.float64); return _GTB[(scope, site)]
def sparsification(chk):
    T = Timer(); SP = R3['sparsification']; rows = []; crow = []
    for prior in PRIORS:
        for plan in SP['plans']:
            t, g = load('10', prior, plan); sig = loadz(JR/'pieces'/f'{prior}__{plan}.npz', ['sigma'])['sigma'][t['piece']]; base = t['obs05'] & (t['case'] != 5)
            groups = [('지붕', '모든 분류', base & (t['kind'] == 1)), ('벽', '모든 분류', base & (t['kind'] == 2))] + [('모두', JUDG[c], base & (t['judg'] == c)) for c in JUDG]
            for sn, cn, m in groups:
                fin = m & np.isfinite(sig); nd = len(np.unique(sig[fin])); r = dict(prior=PN[prior], plan=plan, surface=sn, case=cn, points=int(m.sum()), sigma_missing=int((m & ~np.isfinite(sig)).sum()), sigma_distinct=nd, error_rate_pct=100 - pct(t['d'] <= .15, m))
                if nd >= SP['min_distinct_sigma'][0] and fin.sum() > 0:
                    err = (t['d'][fin] > .15).astype(np.float64); fs, s, o, rr = sparsify(err, sig[fin], t['d'][fin], SP['seed'], SP['random_repeats'][0])
                    r.update(error_rate_f0_pct=100*s[0], AUSE=float(trapz(s - o, fs)), AURG=float(trapz(rr - s, fs)))
                    for f_, a, b, c in zip(fs, s, o, rr): crow.append(dict(prior=PN[prior], plan=plan, surface=sn, case=cn, f=f_, sigma=100*a, oracle=100*b, random=100*c))
                    chk.setdefault('sparsification_f0_eq_error_rate', {})[f'{prior}|{plan}|{sn}|{cn}'] = bool(np.isclose(100*s[0], 100 - pct(t['d'] <= .15, fin)))
                rows.append(r)
            print('SP', prior, plan, round(T.s()), flush=True)
    write(SUB, 't15_sparsification', pd.DataFrame(rows), '희소화(분류 = 판단의 판정, τ 0.15 m, 관측된 목표 점, 정답 없음 뺌). AUSE = ∫(σ 곡선 − 이상 곡선) df, AURG = ∫(무작위 − σ 곡선) df, f 0~0.90, 오차율은 비율(0~1)로 적분. σ 서로 다른 값 < 5 이면 곡선 없음')
    write(SUB, 'c15_sparsification_curves', pd.DataFrame(crow), '희소화 곡선(fig14), 오차율 %'); chk['seconds_sparsification'] = T.s()
if __name__ == '__main__': main()

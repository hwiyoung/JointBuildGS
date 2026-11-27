"""3.3·3.4 표: 판마다 P(본값 τ), R(0.15·0.30), F; 경우·판정·자리별; 3차원 가장 가까운 점 비교 줄; 곡선 τ 0.05~1.00. 점검(6절). 사용: run.sh j6_tables.py"""
from jr_common import *
import pandas as pd
import j4_targets as J4T
J = jcfg(); V2 = os.environ.get('EVAL_V') == '2'; ED = JR/('eval_v2' if V2 else 'eval'); SUB = '사4' if V2 else '사2'
CASE = {0: '두 자료', 1: '영상', 3: '사전 정보(영상 없음)', 2: '사전 정보(영상 틀림)', 10: '새 면', 4: '둘 다 틀림', 5: '정답 없음', -1: '사전 정보 높이 없음', -2: '사전 정보 없음', -3: '범위 밖 건물 패치'}
JUDG = {0: '두 자료', 1: '영상', 2: '사전 정보(영상 없음)', 3: '사전 정보(영상 틀림)', 4: '새 면'}
SURF = [('지붕', 1), ('벽', 2), ('모두', None)]
CURVE = np.round(np.arange(J['evaluation']['curve_m']['from'], J['evaluation']['curve_m']['to'] + 1e-9, J['evaluation']['curve_m']['step']), 2)
def P_(d, tau, m): return 100*np.mean(np.nan_to_num(d[m], nan=np.inf) <= tau[m] if np.ndim(tau) else np.nan_to_num(d[m], nan=np.inf) <= tau) if m.any() else np.nan
def F_(p, r): return 2*p*r/(p + r) if (np.isfinite(p) and np.isfinite(r) and p + r > 0) else np.nan
def load(prior, plan): z = loadz(ED/f'{prior}__{plan}.npz'); return {k[2:]: v for k, v in z.items() if k.startswith('t_')}, {k[2:]: v for k, v in z.items() if k.startswith('g_')}
def main():
    T = Timer(); plans = J4T.PLANS + [s[0] for s in J4T.SENS]; main_rows = []; case_rows = []; judg_rows = []; place_rows = []; curve_rows = []; chk = dict(at=now(), scientific_verdict=None)
    for prior in PRIORS:
        for plan in plans:
            if not (ED/f'{prior}__{plan}.npz').exists(): continue
            t, g = load(prior, plan); obs = t['obs']
            for sn, k in SURF:
                tk = obs & ((t['kind'] == k) if k else True); gk = (g['kind'] == k) if k else np.ones(len(g['kind']), bool)
                for vn, vm in [('관측 불확실 넣음', tk), ('관측 불확실 뺌', tk & ~t['front'])]:
                    p = P_(t['dist'], t['tau'], vm); r15 = P_(g['dist'], .15, gk); r30 = P_(g['dist'], .30, gk); pn = P_(t['nn'], t['tau'], vm); rn15 = P_(g['nn'], .15, gk); rn30 = P_(g['nn'], .30, gk)
                    main_rows.append(dict(prior=PN[prior], surface=sn, plan=plan, version=vn, target_points=int(vm.sum()), target_m2=vm.sum()/400, uncertain_points=int((tk & t['front']).sum()), truth_points=int(gk.sum()),
                                          P=p, R_015=r15, R_030=r30, F_015=F_(p, r15), F_030=F_(p, r30), P_nn=pn, R_nn_015=rn15, R_nn_030=rn30, no_truth_pct=100*np.mean(~np.isfinite(t['dist'][vm])) if vm.any() else np.nan, outside_obs_pct=100*np.mean(~obs[(t['kind'] == k) if k else slice(None)])))
                if plan in ('새 판', '새 판(③ 지금)', '판 4 v2', '판 4 + C', '판 4 + C(③ 새)', '영상 단독', '사전 정보 단독'):
                    for c, cn in CASE.items():
                        mt = tk & (t['case'] == c); mg = gk & (g['case'] == c)
                        if mt.any() or mg.any(): case_rows.append(dict(prior=PN[prior], surface=sn, plan=plan, case=cn, target_points=int(mt.sum()), P=P_(t['dist'], t['tau'], mt), P_nn=P_(t['nn'], t['tau'], mt), truth_points=int(mg.sum()), R_015=P_(g['dist'], .15, mg), R_030=P_(g['dist'], .30, mg), R_nn_015=P_(g['nn'], .15, mg)))
                    for c, cn in JUDG.items():
                        mt = tk & (t['judg'] == c)
                        if mt.any(): judg_rows.append(dict(prior=PN[prior], surface=sn, plan=plan, judgment=cn, target_points=int(mt.sum()), P=P_(t['dist'], t['tau'], mt), P_nn=P_(t['nn'], t['tau'], mt)))
                    for c, cn in list(PLACE.items()) + [(99, '두 갈래 경계 0.25 m 안')]:
                        mt = tk & (t['place'] == c) if c != 99 else np.zeros(len(tk), bool); mg = gk & ((g['place'] == c) if c != 99 else g['boundary'])
                        if mt.any() or mg.any(): place_rows.append(dict(prior=PN[prior], surface=sn, plan=plan, place=cn, target_points=int(mt.sum()), P=P_(t['dist'], t['tau'], mt), P_nn=P_(t['nn'], t['tau'], mt), truth_points=int(mg.sum()), R_015=P_(g['dist'], .15, mg), R_030=P_(g['dist'], .30, mg), R_nn_015=P_(g['nn'], .15, mg), R_nn_030=P_(g['nn'], .30, mg)))
                    for x in CURVE:
                        p = P_(t['dist'], x, tk); r = P_(g['dist'], x, gk); curve_rows.append(dict(prior=PN[prior], surface=sn, plan=plan, tau=x, P=p, R=r, F=F_(p, r), P_nn=P_(t['nn'], x, tk), R_nn=P_(g['nn'], x, gk)))
            # 점검: 목표 점 수 = 조각 수 x 25 (겹친 칸 하나로 센 뒤)
            pcs = loadz(JR/'pieces'/f'{prior}__{plan}.npz', ['c', 'building']); B10 = list(buildings(JS))
            chk.setdefault('points_eq_area_x400', {})[f'{prior}|{plan}'] = bool(len(t['dist']) == 25*int(np.isin(pcs['building'], B10).sum()))
    write(SUB, 't4_plans', pd.DataFrame(main_rows), '3.4 비교 판(10동). P = 본값 τ(판정별) 정확성 %, R_015·R_030 = 완전성 %, F = 2PR/(P+R). _nn = 3차원 가장 가까운 점 거리(법선 조건 없음). 관측 범위 밖 뺌. 관측 불확실 = 벽 목표 점 앞 0.30~5 m 에 참값 점')
    write(SUB, 't5_cases', pd.DataFrame(case_rows), '3.4 참조 경우별(관측 불확실 넣음). 목표 점 = 조각의 경우, 참값 점 = 든 사전 정보 패치 기둥의 경우(없으면 사전 정보 없음)')
    write(SUB, 't5_judgments', pd.DataFrame(judg_rows), '3.4 판정별 정확성 P(목표 점)')
    write(SUB, 't5_places', pd.DataFrame(place_rows), '3.4 자리별. 목표 점 = 조각 자리(갈래 나 = 1 m 안 가장 가까운 패치 자리), 참값 점 = 든 기둥 패치의 자리. 두 갈래 경계 = 참값 점 0.25 m 안에 두 갈래 목표 점이 모두 있음')
    write(SUB, 't4_curves', pd.DataFrame(curve_rows), '3.3 곡선: 모든 점에 같은 τ')
    # 이어 보기·점검: 패치 기준 정확도(사1/t2_accuracy) 판 4 v2 = 묶음 마
    acc = pd.read_csv(TD/'사1'/'t2_accuracy.csv'); ma = pd.read_csv('/evdocs/tables/마/t_v1_v2_diff.csv'); ma = ma[(ma.plan == '판 4') & (ma.version == '전체') & (ma.unit == '넓이')]; eq = []
    for _, r in acc[acc.plan == '판 4 v2'].iterrows():
        o = ma[(ma.prior == r.prior) & (ma.surface == r.surface) & (ma.case == r.case)]
        if len(o): eq.append(bool(np.isclose(r.target_acc, float(o.target_acc_v2.iloc[0]))))
    chk['plan4_v2_patch_acc_equals_ma'] = dict(rows=len(eq), equal=all(eq)) if JS == 'ga3' else None  # 151동: 묶음 마는 10동 표
    chk['seconds'] = T.s(); dump(TD/SUB/'checks_eval.json', chk); jprogress(f'3절 표 끝: {jsafe(chk)}'); print(json.dumps(jsafe(chk), ensure_ascii=False))
if __name__ == '__main__': main()

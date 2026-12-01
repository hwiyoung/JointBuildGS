"""7.2절 표 t1~t10 과 점검(채점 대조). 참값은 평가에만. 값은 반올림하지 않고 csv 에, md 는 보기용.
자료 = LoD2 지붕·벽, 항공 LiDAR 지붕·벽(항공 LiDAR 벽 = 사전 정보가 없음 조각만). 넓이 = 조각 넓이(정확성: 잴 수 있는 목표 점 수/400) 또는 국소 표면 넓이.
사용: run.sh d8b_tables.py"""
from jd_common import *
import pandas as pd
from scipy.spatial import cKDTree
import d7_score as D7
C = cfg(); SUB = '나' if JS == 'ga3' else '다'; TAUS = (0.15, 0.30)
CONDS = ['MVS 점군 단독', '사전 정보 단독', '1단계', '1~2단계', '1~3단계', '고정 기준 판단']
PREVN = {'예전 판단': '설정 1 판단', '앞 작업 영상 단독': '영상 단독', '앞 작업 사전 정보 단독': '사전 정보 단독'}
DATA = [('LoD2', 1, 'LoD2 지붕'), ('LoD2', 2, 'LoD2 벽'), ('ALS', 1, '항공 LiDAR 지붕'), ('ALS', 2, '항공 LiDAR 벽')]
CLS = ['둘 다 맞음', 'MVS 점군만 맞음', '사전 정보만 맞음', '분류 밖: 둘 다 틀림']
def prev_eval(prior, plan):
    """앞 작업 저장 채점 파일(다시 계산하지 않음): eval_v2 거리 + eval_v3 관측 0.5 m."""
    z = loadz(D7.PREV/'eval_v2'/f'{prior}__{plan}.npz', ['t_dist', 't_case', 't_kind', 'g_dist', 'g_kind', 'g_site']); z['t_obs05'] = np.load(D7.PREV/'eval_v3'/f'10__{prior}__{plan}.npz')['obs05']; return z
def metrics_z(z, scope_mask_t=None, scope_mask_g=None):
    th = loadz(D7.PREV/'eval_v6'/'thin_10.npz', ['kind', 'site', 'keep_0050']); assert np.array_equal(th['kind'], z['g_kind']), '솎기 차례 다름'
    mA = z['t_obs05'] & (z['t_case'] != 5); d = np.nan_to_num(z['t_dist'].astype(np.float64), nan=np.inf); fin = np.isfinite(d); gd = np.nan_to_num(z['g_dist'].astype(np.float64), nan=np.inf); keep = th['keep_0050'].copy()
    if scope_mask_t is not None: mA &= scope_mask_t; keep &= scope_mask_g
    out = {}
    for k in (1, 2):
        mk = mA & fin & (z['t_kind'] == k); gk = keep & (z['g_kind'] == k)
        for tau in TAUS:
            P = 100*(d[mk] <= tau).mean() if mk.any() else np.nan; R_ = 100*(gd[gk] <= tau).mean() if gk.any() else np.nan; F = 2*P*R_/(P + R_) if np.isfinite(P) and np.isfinite(R_) and (P + R_) > 0 else np.nan
            out[(k, tau)] = dict(accuracy_pct=P, completeness_pct=R_, F_pct=F, scored_target_area_m2=mk.sum()/400, truth_points_thinned=int(gk.sum()), accurate_area_m2=(mk & (d <= tau)).sum()/400, target_area_all_m2=(z['t_kind'] == k).sum()/400,
                               d_median_m=float(np.median(d[mk & np.isfinite(d)])) if (mk & np.isfinite(d)).any() else np.nan, d_p90_m=float(np.percentile(d[mk & np.isfinite(d)], 90)) if (mk & np.isfinite(d)).any() else np.nan)
    return out
def main(split=None):
    T = Timer(); R = {}; chk = dict(at=now(), scientific_verdict=None)
    for prior in PRIORS:
        for c in CONDS: R[(prior, c)] = metrics_z(loadz(D7.ED/f'{prior}__{c}.npz'))
        for nm, pl in PREVN.items():
            f = D7.PREV/'eval_v2'/f'{prior}__{pl}.npz'
            R[(prior, nm)] = metrics_z(prev_eval(prior, pl)) if f.exists() else None
    allc = CONDS + list(PREVN)
    r1 = []; r2 = []
    for prior, k, dn in DATA:
        for tau in TAUS:
            for c in allc:
                o = R[(prior, c)]
                if o is None: r1.append(dict(data=dn, tau_m=tau, condition=c, note='확인 불가: 앞 작업 채점 파일 없음')); continue
                x = o[(k, tau)]; r1.append(dict(data=dn, tau_m=tau, condition=c, **x))
        for c in allc:
            o = R[(prior, c)]
            if o is None: continue
            x = o[(k, .15)]; r2.append(dict(data=dn, condition=c, target_area_m2=x['scored_target_area_m2'], d_median_m=x['d_median_m'], d_p90_m=x['d_p90_m']))
    t1 = pd.DataFrame(r1); write('t1_accuracy', t1, '7.2 t1: 조건 x 자료, 정확성(규칙 B-점)·완전성(5 cm 솎은 참값 건물 점)·F (%). scored_target_area_m2 = 정확성에 쓴 목표 넓이, accurate_area_m2 = 그 가운데 허용 오차 안 넓이. 예전 판단·앞 작업 줄 = 앞 작업 저장 채점 파일을 같은 셈으로 읽음(다시 계산 없음)', sub=SUB)
    write('t2_error_size', pd.DataFrame(r2), '7.2 t2: 깊이 목표 점과 참값의 거리(채점 정확성 거리, 잴 수 있는 점) 중앙값·90번째 백분위(m)', sub=SUB)
    # 점검: MVS 점군 단독·사전 정보 단독 대 앞 작업 영상 단독·사전 정보 단독
    ck = []
    for prior, k, dn in DATA:
        for a, b in [('MVS 점군 단독', '앞 작업 영상 단독'), ('사전 정보 단독', '앞 작업 사전 정보 단독')]:
            if R[(prior, b)] is None: continue
            for tau in TAUS:
                x, y = R[(prior, a)][(k, tau)], R[(prior, b)][(k, tau)]; ck.append(dict(data=dn, tau_m=tau, this=a, previous=b, **{f'{m}_this': x[m] for m in ['accuracy_pct', 'completeness_pct', 'F_pct', 'scored_target_area_m2']}, **{f'{m}_prev': y[m] for m in ['accuracy_pct', 'completeness_pct', 'F_pct', 'scored_target_area_m2']},
                                                    **{f'{m}_diff': x[m] - y[m] for m in ['accuracy_pct', 'completeness_pct', 'F_pct', 'scored_target_area_m2']}))
    write('check_single_source', pd.DataFrame(ck), '10절 점검: 이 작업 MVS 점군 단독·사전 정보 단독 대 앞 작업 영상 단독·사전 정보 단독(같은 채점 셈). 차이(this − prev)', sub=SUB)
    # 국소 표면 표 기반 t3~t7, t10
    r3, r4, r5, r6, r7, r10 = [], [], [], [], [], []
    for prior in PRIORS:
        S = loadz(JD/f'surfaces_{prior}.npz'); A = S['area_m2']; kinds = S['surface_kind']
        for kn in ['지붕', '벽']:
            km = kinds == kn; dn = f"{PN[prior]} {kn}"
            if not km.any(): continue
            for tau, tg in ((0.15, '015'), (0.30, '030')):
                tc = S[f'truth_class_{tg}']
                for cl in CLS:
                    m = km & (tc == cl); r = dict(data=dn, tau_m=tau, truth_class=cl, area_m2=A[m].sum(), area_pct_of_data=100*A[m].sum()/A[km].sum())
                    for c in CONDS: dd = S[f'target_truth_dist_m|{c}']; r[c] = 100*A[m & (dd <= tau)].sum()/A[m].sum() if A[m].sum() else np.nan
                    r3.append(r)
                for c in ['1~3단계', '고정 기준 판단']:
                    v = S[f'verdict|{c}']; dd = S[f'target_truth_dist_m|{c}']
                    for cl in CLS:
                        m = km & (tc == cl); tot = A[m].sum()
                        for ok_n, okm in [('맞음', dd <= tau), ('틀림', ~(dd <= tau))]:
                            r = dict(condition=c, data=dn, tau_m=tau, truth_class=cl, target=ok_n, class_area_m2=tot)
                            for vn in ['두 자료', 'MVS 점군', '사전 정보']: r[f'{vn}_m2'] = A[m & okm & (v == vn)].sum(); r[f'{vn}_pct'] = 100*r[f'{vn}_m2']/tot if tot else np.nan
                            r4.append(r)
            v = S['verdict|1~3단계']; ratio = S['target_truth_dist_m|1~3단계']/S['L_m']
            for vn in ['두 자료', 'MVS 점군', '사전 정보']:
                m = km & (v == vn) & np.isfinite(ratio)
                if m.any(): r5.append(dict(data=dn, verdict=vn, area_m2=A[m].sum(), le1_pct=100*A[m & (ratio <= 1)].sum()/A[m].sum(), median=np.median(ratio[m]), p90=np.percentile(ratio[m], 90)))
            pd_ = S['prior_truth_dist_m']; bins = [0, .05, .10, .15, .20, .30, .45, .60, 1.0, np.inf]; src = S['source'] == '사전 정보 국소 표면'
            for lo_, hi_ in zip(bins[:-1], bins[1:]):
                m = km & src & (pd_ > lo_ if lo_ > 0 else pd_ >= 0) & (pd_ <= hi_)
                r6.append(dict(data=dn, prior_truth_dist_from_m=lo_, to_m=hi_, area_m2=A[m].sum(), changed_L_pct=100*A[m & (S['detection'] == DET[1])].sum()/A[m].sum() if A[m].sum() else np.nan,
                               changed_fixed_pct=100*A[m & (S['detection_fixed'] == DET[1])].sum()/A[m].sum() if A[m].sum() else np.nan, no_mvs_pct=100*A[m & (S['detection'] == DET[2])].sum()/A[m].sum() if A[m].sum() else np.nan))
            for q, arr in [('L_m', S['L_m']), ('sigma_mvs_m', S['sigma_mvs_m'])]:
                x = arr[km & src & np.isfinite(arr)]
                if len(x): p = np.percentile(x, [5, 25, 50, 75, 95]); r7.append(dict(data=dn, quantity=q, p05=p[0], p25=p[1], median=p[2], p75=p[3], p95=p[4], n=len(x)))
            for dt in [DET[0], DET[1], DET[2], DET[3]]:
                for col_, nm in [('detection', 'L'), ('detection_fixed', '고정 0.30 m')]:
                    m = km & (S[col_] == dt); r7.append(dict(data=dn, quantity=f'탐지 넓이({nm})', detection=dt, area_m2=A[m].sum(), area_pct=100*A[m].sum()/A[km & (src | (S[col_] == DET[3]))].sum()))
            n_ = S['mvs_points'][km & src]; p = np.percentile(n_, [5, 25, 50, 75, 95]) if len(n_) else [np.nan]*5; r10.append(dict(data=dn, quantity='원통 안 MVS 점 수', p05=p[0], p25=p[1], median=p[2], p75=p[3], p95=p[4]))
            r10.append(dict(data=dn, quantity='두 번째 계산에서 값이 나온 넓이 m²', value=A[km & src & (S['calculation'] == 2)].sum()))
            r10.append(dict(data=dn, quantity='3단계 뒤 점 4개 미만이 된 넓이 m²(1~3단계 MVS 점군 판정)', value=A[km & src & (S['verdict|1~3단계'] == 'MVS 점군') & (S['stage3_points_after'] < 4)].sum()))
            r10.append(dict(data=dn, quantity='3단계 뒤 점 0개(목표 없음) 넓이 m²', value=A[km & src & (S['verdict|1~3단계'] == 'MVS 점군') & ~(S['stage3_points_after'] >= 1)].sum()))
    write('t3_by_truth', pd.DataFrame(r3), '7.2 t3: 참값 분류(줄) x 조건(칸) = 그 분류 넓이 가운데 깊이 목표가 허용 오차 안(국소 표면 조각 거리 중앙값 ≤ τ)인 넓이 %', sub=SUB)
    write('t4_truth_by_verdict', pd.DataFrame(r4), '7.2 t4: 참값 분류·맞음/틀림(줄) x 판정 셋, 값 = 그 참값 분류 넓이에 대한 %', sub=SUB)
    write('t5_relative_error', pd.DataFrame(r5), '7.2 t5: 1~3단계 판정마다 (깊이 목표와 참값 거리 ÷ L) 분포', sub=SUB)
    write('t6_detection_rate', pd.DataFrame(r6), '7.2 t6: 사전 정보와 참값 거리 구간마다 유의한 변화 있음 넓이 %(L, 고정 0.30 m), MVS 점이 없음 %', sub=SUB)
    write('t7_limit', pd.DataFrame(r7), '7.2 t7: L·σ_MVS 분포(m)와 탐지 결과마다 넓이', sub=SUB)
    write('t10_counts', pd.DataFrame(r10), '7.2 t10: 원통 안 MVS 점 수, 두 번째 계산 넓이, 3단계 뒤 점 4개 미만 넓이', sub=SUB)
    dump(TD/SUB/'checks_tables.json', chk); progress(f'7.2 표(t1~t7, t10) 끝: {T.s():.0f} s')
if __name__ == '__main__': main()

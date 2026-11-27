"""1절에서 더한 두 건물(갈래 가 판정 없음 -> 갈래 나 조각만): 정확성 P(본값 τ)·완전성 R(0.15·0.30)·F, 참값 경우 '사전 정보 없음'(어떤 사전 정보 패치 기둥에도 들지 않는 참값 점) 따로.
갈래 가 쪽 지표는 확인 불가(판정 없음). 사용: run.sh j6b_added.py"""
from jr_common import *
import pandas as pd
import j6_tables as J6
V2 = os.environ.get('EVAL_V') == '2'; ED = JR/('eval_add_v2' if V2 else 'eval_add')
def main():
    rows = []
    for f in sorted(ED.glob('*.npz')):
        prior, plan = f.stem.split('__'); z = loadz(f); t = {k[2:]: v for k, v in z.items() if k.startswith('t_')}; g = {k[2:]: v for k, v in z.items() if k.startswith('g_')}
        for b in np.unique(t['site']):
            for sn, k in J6.SURF:
                tk = t['obs'] & (t['site'] == b) & ((t['kind'] == k) if k else True); gk = (g['site'] == b) & ((g['kind'] == k) if k else True)
                for gn, gm in [('모든 참값 건물 점', gk), ('사전 정보 없음', gk & (g['case'] == -2))]:
                    p = J6.P_(t['dist'], t['tau'], tk); r15 = J6.P_(g['dist'], .15, gm); r30 = J6.P_(g['dist'], .30, gm)
                    rows.append(dict(prior=PN[prior], building=b, surface=sn, plan=plan, truth_set=gn, target_m2=tk.sum()/400, P=p, P_nn=J6.P_(t['nn'], t['tau'], tk), truth_points=int(gm.sum()), R_015=r15, R_030=r30, F_015=J6.F_(p, r15), no_truth_pct=100*np.mean(~np.isfinite(t['dist'][tk])) if tk.any() else np.nan))
    write('사4' if V2 else '사2', 't10_added_buildings', pd.DataFrame(rows), '1절에서 더한 두 건물(갈래 나 조각만; 갈래 가 판정이 없어 판 4 계열·사전 정보 단독은 조각 없음 = 확인 불가). P = 본값 τ, R = 참값 점 -> 조각. 사전 정보 없음 = 어떤 사전 정보 패치 기둥에도 들지 않는 참값 점. ' + ('관측 범위 v2(3차원 1 m 칸)·r_g 면별' if V2 else '관측 범위 v1'))
    jprogress(f'더한 건물 표 t10: {len(rows)} 줄')
if __name__ == '__main__': main()

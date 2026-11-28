"""묶음 카 보고 3절: 묶음 차 정의와 새 정의에서 판·설정 사이 순서(어느 판이 더 높은가)가 같은지. 판 짝마다 앞 정의와 새 정의의 차이 부호가 다르면 '바뀜'.
정확성은 B-점 = 묶음 차라 바뀌지 않음; F(F_old → F_new), 완전성(R_before → R_thin), 참고로 정확성 B-점 → B-패치. 차이가 0.05 %p 안이면 같음으로 봄. -> 표 카/t35_order_check. 사용: run.sh j37_order.py"""
from jr_common import *
import pandas as pd, itertools
SUB = '카'
def main():
    rows = []; flips = []
    for tt in ['015', '030']:
        d = pd.read_csv(TD/SUB/f't31_eval_decomp_{tt}.csv'); d['key'] = d.setting + '·' + d.plan
        for (sc, dn), g in d.groupby(['scope', 'data']):
            for a_, b_, nm in [('F_old', 'F_new', 'F'), ('R_before', 'R_thin', '완전성'), ('P_Bpoint', 'P_Bpatch', '정확성 B-점 → B-패치(참고)')]:
                n = 0; f = 0
                for (i, x), (j, y) in itertools.combinations(g.iterrows(), 2):
                    o = x[a_] - y[a_]; w = x[b_] - y[b_]
                    if not (np.isfinite(o) and np.isfinite(w)): continue
                    n += 1; so = 0 if abs(o) < .05 else np.sign(o); sw = 0 if abs(w) < .05 else np.sign(w)
                    if so != sw and not (so == 0 or sw == 0): f += 1; flips.append(dict(tau=tt, scope=sc, data=dn, measure=nm, a=x.key, b=y.key, old_a=x[a_], old_b=y[a_], new_a=x[b_], new_b=y[b_]))
                rows.append(dict(tau=tt, scope=sc, data=dn, measure=nm, pairs=n, flipped=f))
    write(SUB, 't35_order_check', pd.DataFrame(rows), '보고 3절: 판 짝(설정 x 판, 두 단독)마다 앞 정의와 새 정의에서 높고 낮음이 뒤집힌 짝 수(둘 다 0.05 %p 넘게 차이 날 때만 셈)')
    write(SUB, 't35_order_flips', pd.DataFrame(flips), '뒤집힌 짝 목록')
if __name__ == '__main__': main()

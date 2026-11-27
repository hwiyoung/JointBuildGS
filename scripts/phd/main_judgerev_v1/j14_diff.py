"""묶음 아 보고 3절: 묶음 사 → 아 정확성 차이를 규칙 하나씩 바꿔 나눔(10동, 판 4 + C·새 판·두 단독 판, 지붕·벽·모두). 저장 거리만 읽음. -> 표 아/t17_change_from_사. 사용: run.sh j14_diff.py"""
from jr_common import *
import pandas as pd
import j11_tables as J11
rows = []
for prior in PRIORS:
    for plan in ['판 4 v2', '판 4 + C', '새 판', '영상 단독', '사전 정보 단독']:
        t, g = J11.load('10', prior, plan, ('dist',)); na = t['case'] == 5
        for sn, k in J11.SURF:
            tk = (t['kind'] == k) if k else np.ones(len(na), bool)
            if not tk.any(): continue
            s = [('묶음 사: v2 칸·판정별 τ·정답 없음 넣음', t['d'] <= t['tau'], tk & t['obs']), ('τ 0.15 하나로', t['d'] <= .15, tk & t['obs']), ('정답 없음 뺌', t['d'] <= .15, tk & t['obs'] & ~na), ('관측 = 0.5 m 안 참값 점(묶음 아)', t['d'] <= .15, tk & t['obs05'] & ~na)]
            r = dict(prior=PN[prior], plan=plan, surface=sn)
            for i, (nm, ok, m) in enumerate(s): r[f's{i}_P'] = J11.pct(ok, m); r[f's{i}_points'] = int(m.sum())
            rows.append(r)
        print('D', prior, plan, flush=True)
write('아', 't17_change_from_사', pd.DataFrame(rows), '정확성 % 를 묶음 사 규칙(s0)에서 하나씩 바꿈: s1 τ 0.15 하나로, s2 정답 없음 뺌, s3 관측 = 0.5 m 안 참값 점(= 묶음 아 P_015)')

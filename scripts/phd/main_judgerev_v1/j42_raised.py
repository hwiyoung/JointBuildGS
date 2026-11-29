"""묶음 타 t38(본값 = 설정 1, 참값은 여기서 위/아래 가르기에만): 참값 분류 '변화'이고 판단(1+2+3단계 판정)이 '미관측'(판정 코드 2 = 사전 정보, 영상 없음)인 사전 정보 패치 넓이를
 참값 면이 사전 정보 면보다 위(올라감)/아래로 나눔. 위/아래 = 사전 정보 면 가운데 법선 원통(반지름 0.125 m, 지붕 ±10 / 벽 ±5 m) 안 참값 점(구역 점 전부) 법선 거리 평균의 부호(jrtool cyl; 4점 미만 = 확인 불가).
 비교로 '변화'이고 다른 판정인 패치도 같은 셈. 넓이 = 패치 수 x 0.0625 m². 10동(더한 두 동은 사전 정보 갈래 없음). -> 표 타/t38_raised_unobserved. 사용: run.sh j42_raised.py"""
from jr_common import *
import pandas as pd
import j5_eval as J5
SV = json.loads((CJ/'judgerev_v1_sens_v1.json').read_text()); assert sha(CJ/'judgerev_v1_sens_v1.json') == json.loads((CJ/'judgerev_v1_sens_v1.lock.json').read_text())['config_sha256']
SUB = '타'; JN = {0: '일치(두 자료)', 1: '영상', 2: '미관측(사전 정보, 영상 없음)', 3: '오관측(사전 정보, 영상 틀림)'}
def main():
    T = Timer(); SB, B = J5.sites_of_scope(); rows = []; Bf = buildings('full')
    ADDO = os.environ.get('J42_ADDED') == '1'   # 151동 판정에서 더한 두 동만(묶음 타-2: 10동 판정 파일에 두 동이 없어서)
    if ADDO:
        add = json.loads((JR/'cases_added.json').read_text())['added']; SB = {s_: [b for b in bl if b in add] for s_, bl in SB.items()}; SB = {s_: bl for s_, bl in SB.items() if bl}; global SUB; SUB = '타-2'
    for p in PRIORS:
        G = np.load(JR/'column'/f'judge_{p}.npz'); Z = loadz(JR/f'judgeC_{p}.npz', ['patch_index', 'answer']); idx = G['patch_index']; assert np.array_equal(Z['patch_index'], idx)
        P = loadz(inp('patches', prior=p), ['centre', 'normal', 'prior_height_m', 'kind', 'building']); j = G['설정 1|J|1+2+3단계']; ch = (Z['answer'] == 1) & np.isfinite(P['prior_height_m'][idx]) & np.isfinite(P['normal'][idx]).all(1)
        if ADDO: ch &= np.isin(P['building'][idx], add)
        sign = np.full(len(idx), np.nan); npt = np.zeros(len(idx))
        for site, blds in SB.items():
            m = np.flatnonzero(ch & np.isin(P['building'][idx], blds))
            if not len(m): continue
            g = J5.gt_site(blds, B); X = g['xyz'].astype(np.float64); pi = idx[m]; C = P['centre'][pi] + P['prior_height_m'][pi][:, None]*P['normal'][pi]; kk = P['kind'][pi]
            lo, hi = C.min(0) - 12, C.max(0) + 12; gm = ((X >= lo) & (X <= hi)).all(1)
            o = jr('cyl', X[gm], np.c_[C, P['normal'][pi], np.full(len(m), .125), np.where(kk == 1, 10., 5.), np.full(len(m), .15)]); npt[m] = o[:, 0]; sign[m] = np.where(o[:, 0] >= 4, np.sign(o[:, 1]), np.nan); del g, X
            print('SITE', p, site, len(m), round(T.s()), flush=True)
        kind = P['kind'][idx]
        for sn, sm in [('지붕', kind == 1), ('벽', kind == 2)]:
            for jj, jn in JN.items():
                m = ch & sm & (j == jj)
                if not m.any() and jj != 2: continue
                rows.append(dict(prior=PN[p], surface=sn, judgment=jn, patches=int(m.sum()), area_m2=m.sum()*.0625, raised_m2=(m & (sign > 0)).sum()*.0625, lowered_m2=(m & (sign < 0)).sum()*.0625, not_checkable_m2=(m & ~np.isfinite(sign)).sum()*.0625))
    write(SUB, 't38_raised_unobserved' + ('_더한두동_151판정' if ADDO else ''), pd.DataFrame(rows), ("t38 참값 분류 '변화' 사전 정보 패치(151동 판정의 더한 두 동, " if ADDO else "t38 참값 분류 '변화' 사전 정보 패치(10동, ") + "설정 1 1+2+3단계 판정)의 넓이(m²): 판정별, 참값 면이 사전 정보 면보다 위(raised)/아래(lowered)/확인 불가(원통 안 참값 점 4개 미만). 위·아래 = 법선 거리 평균의 부호. 본 줄 = 판정 '미관측'")
    jprogress(f'묶음 타 t38 끝, {T.s():.0f} s')
if __name__ == '__main__': main()

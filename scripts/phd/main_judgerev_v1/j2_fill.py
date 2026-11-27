"""2.1: u_M 빈칸 채우기(후보 C)와 항공 LiDAR σ_P 빈칸 채우기 -> 갈래 가 '판 4 + C'. 판단은 참값을 읽지 않는다(목표 맞음 셈 = 채점만).
u_M: 고리 상태 ≠ 0 이라 빈 패치(10동) = step1 sd[:, 2](① 본 길이 원통 안 영상 점의 법선 거리 표준편차, 점 4개 이상).
σ_P(항공 LiDAR): 빈 패치 = ① 원통(0.075 m, ±10 m, 원래 자리 = 중심 − 지역 이동) 안 항공 LiDAR 점의 법선 거리 표준편차(4개 이상).
L = 1.96(√(u_M² + σ_P² + σ_W²) + |r|) 을 다시 내어, ① 값 없음이던 패치 가운데 L 이 생긴 패치만 같다·다르다를 새로 정함(나머지는 판 4 v2 그대로).
같다 -> 두 자료 h_T = mvs_mean_m 높이 x σ_P²/(σ_P² + u_M²), 다르다 -> ③(①에서 온 시작 점, 저장값 또는 새로 fuse) 영상 -> mvs_mean_m 높이, 사전 정보 -> 0 (덧붙임 3 g24 와 같은 규칙).
-> /out/jr/judgeC_<prior>.npz, 표 사1/t2_fill_*. 사용: run.sh j2_fill.py"""
from jr_common import *
import pandas as pd
import judge_lib as JL
import g8_score as G8
import target_check as TC
import g24_uM_candidates as G24
from target_check import J4, T4
J = jcfg()
def acc_rows(d, tm, j, ok, label, prior, rows):
    for sn, sm in [('지붕', d.kind == 1), ('벽', d.kind == 2)]:
        if not sm.any(): continue
        for k, cn in list(enumerate(J4)) + [(None, '전체(채점한 넓이)')]:
            m = sm & ((tm == k) if k is not None else (tm >= 0)); w = d.area; tot = w[m].sum()
            if tot: rows.append(dict(plan=label, prior=PN[prior], surface=sn, case=cn, area=tot, judgment_acc=100*w[m & (j == tm)].sum()/tot, target_acc=100*w[m & ok].sum()/tot))
def main():
    c = cfg(); build_vis(); T = Timer(); rows = []; fills = []; chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(CJ/'judgerev_v1.json'))
    t8 = pd.read_csv('/evdocs/tables/바/t8_uM_candidates.csv'); t8 = t8[(t8.version == '전체') & (t8.unit == '넓이')]
    B = buildings(JS); shift = {b: np.array(r['als_shift_m'], float) for b, r in B.items()}
    for prior in PRIORS:
        d = G8.Data(prior, c); N = len(d.idx); S1 = d.S1; S3 = d.S3; F = loadz(O/'work'/STAGE/f'judge4_v2_{prior}.npz'); assert np.array_equal(F['patch_index'], d.idx)
        j4 = F['J4_판 4'].copy(); ok = F['ok_판 4'].copy(); hT = F['hT_판 4'].copy(); tauT = F['tauT_판 4'].copy(); tm = np.array([T4.get(int(x), -1) for x in d.t])
        r1 = d.r1(); n = S1['n'][:, 2]; dd = S1['d_mean'][:, 2]
        # u_M
        uM = S1['u_M'].copy(); src = np.where(np.isfinite(uM), 0, -1).astype(np.int8); sd = S1['sd'][:, 2]; fm = ~np.isfinite(uM) & (n >= 4) & np.isfinite(sd); uM[fm] = sd[fm]; src[fm] = 1
        # σ_P (항공 LiDAR)
        sP = S1['sigma_P'].copy(); ssrc = np.where(np.isfinite(sP), 0, -1).astype(np.int8)
        if prior == 'ALS':
            P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tile', 'tiles']); tiles = list(P['tiles']); miss = np.flatnonzero(~np.isfinite(sP)); gi = d.idx[miss]
            for ti in np.unique(P['tile'][gi]):
                r = miss[P['tile'][gi] == ti]; g = d.idx[r]; raw = P['centre'][g] - np.array([shift[b] for b in d.building[r]])
                X = np.load(WI/'points'/tiles[ti]/'als_xyz.npy').astype(np.float64); o = jr('cyl', X, np.c_[raw, np.nan_to_num(P['normal'][g]), np.full(len(g), .075), np.full(len(g), 10.), np.full(len(g), .15)])
                okk = (o[:, 0] >= 4) & np.isfinite(o[:, 2]); sP[r[okk]] = o[okk, 2]; ssrc[r[okk]] = 1
        L = 1.96*(np.sqrt(uM**2 + sP**2 + S1['sigma_W']**2) + np.abs(S1['r_m']))
        Lold = S1['L_m']; assert np.allclose(L[np.isfinite(Lold)], Lold[np.isfinite(Lold)]), 'L recompute differs where stored'
        g = (r1 == JL.NONE) & (n >= 4) & np.isfinite(dd) & ~np.isfinite(Lold) & np.isfinite(L)
        rn = r1.copy(); rn[g] = np.where(np.abs(dd[g]) <= L[g], JL.SAME, JL.DIFF)
        diff = g & (rn == JL.DIFF); new3 = diff & ~S3['need1']; cons_new, tot_new, nu = G24.fuse_from1(prior, S1, np.flatnonzero(new3)); cons1 = np.where(S3['need1'], S3['from1_cons'], cons_new)
        Hz = loadz(O/'work'/STAGE/f'heights_{prior}.npz'); nm = [str(x) for x in Hz['names']]; cur = Hz['H'][:, nm.index('cur')]; hb = np.where(np.isfinite(cur), cur, Hz['H'][:, nm.index('d_mean_2')])
        okI = np.where(np.isfinite(cur), Hz['ok'][:, nm.index('cur')], Hz['ok'][:, nm.index('d_mean_2')]); ok0 = Hz['ok'][:, nm.index('0')]
        tP = np.array([tauP(prior, k) for k in d.kind])
        s_ = g & (rn == JL.SAME); ii = np.flatnonzero(s_); hm = hb[ii]*sP[ii]**2/(sP[ii]**2 + uM[ii]**2)
        if len(ii): o_, _ = TC.check(prior, d.idx[ii], hm[:, None], np.maximum(tP[ii], tauI())[:, None], 'jrC'); ok[ii] = o_[:, 0]
        j4[ii] = 0; hT[ii] = hm; tauT[ii] = np.maximum(tP[ii], tauI())
        img = diff & (cons1 >= 4); pri = diff & ~(cons1 >= 4); j4[img] = 1; hT[img] = hb[img]; tauT[img] = tauI(); ok[img] = okI[img]; j4[pri] = 3; hT[pri] = 0.; tauT[pri] = tP[pri]; ok[pri] = ok0[pri]
        acc_rows(d, tm, F['J4_판 4'], F['ok_판 4'], '판 4 v2', prior, rows); acc_rows(d, tm, j4, ok, '판 4 + C', prior, rows)
        # 첫 줄 확인: u_M 만 채운 판(σ_P 채움 없음) = 덧붙임 3 후보 C
        if prior == 'ALS':
            jc = F['J4_판 4'].copy(); oc = F['ok_판 4'].copy(); only = g & (ssrc != 1)
            for m_, v_, o2 in [(only & s_, 0, ok), (only & img, 1, okI), (only & pri, 3, ok0)]: jc[m_] = v_; oc[m_] = o2[m_]
            acc_rows(d, tm, jc, oc, '판 4 + C(u_M 만)', prior, rows)
        for sn, sk in [('지붕', 1), ('벽', 2)]:
            for k, cn in list(enumerate(J4)) + [(None, '전체(채점한 넓이)')]:
                lab = '판 4 + C' if prior == 'LoD2' else '판 4 + C(u_M 만)'
                mine = [r for r in rows if r['plan'] == lab and r['prior'] == PN[prior] and r['surface'] == sn and r['case'] == cn]
                ref = t8[(t8.prior == PN[prior]) & (t8.surface == sn) & (t8.case == cn) & (t8.candidate == '후보 C')]
                if JS == 'ga3' and mine and len(ref): chk.setdefault('first_row', []).append(dict(prior=PN[prior], surface=sn, case=cn, mine=mine[0]['target_acc'], t8=float(ref.target_acc.iloc[0]), equal=bool(np.isclose(mine[0]['target_acc'], float(ref.target_acc.iloc[0])))))
        for sn, sm in [('지붕', d.kind == 1), ('벽', d.kind == 2)]:
            if not sm.any(): continue
            w = d.area
            fills.append(dict(prior=PN[prior], surface=sn, patches=int(sm.sum()), area=w[sm].sum(), uM_ring_area=w[sm & (src == 0)].sum(), uM_C_area=w[sm & (src == 1)].sum(), uM_none_area=w[sm & (src == -1)].sum(),
                              sP_stored_area=w[sm & (ssrc == 0)].sum(), sP_filled_area=w[sm & (ssrc == 1)].sum(), sP_none_area=w[sm & (ssrc == -1)].sum(),
                              step1_newly_decided_area=w[sm & g].sum(), new_same_area=w[sm & s_].sum(), new_diff_image_area=w[sm & img].sum(), new_diff_prior_area=w[sm & pri].sum(), still_none_area=w[sm & (rn == JL.NONE)].sum()))
        savez(JR/f'judgeC_{prior}.npz', patch_index=d.idx, J4=j4, hT=hT, tauT=tauT, ok=ok, uM=uM, uM_src=src, sP=sP, sP_src=ssrc, r1=rn, r1_v2=r1, cons1=cons1, hb=hb, okI=okI, ok0=ok0,
              J4_v2=F['J4_판 4'], hT_v2=F['hT_판 4'], tauT_v2=F['tauT_판 4'], ok_v2=F['ok_판 4'], answer=d.t, two=d.two)
        chk.setdefault('step3_new', {})[prior] = dict(patches=int(new3.sum()), unique_pixels=nu); print('FILL', prior, round(T.s()), flush=True)
    write('사1', 't2_fill_area', pd.DataFrame(fills), '2.1 채운 넓이(m², 10동). uM_src: 고리 / C / 없음(원통 점 4개 미만). sP: 저장 / 채움(항공 LiDAR ① 원통 점 표준편차) / 없음. newly_decided = ① 값 없음이던 패치 가운데 L 이 생긴 넓이')
    write('사1', 't2_accuracy', pd.DataFrame(rows), '2.1 판 4 v2 와 판 4 + C 의 판단 정확도·목표 정확도(넓이 %, 전체 판, 패치 기준). 판 4 + C(u_M 만) = 항공 LiDAR 에서 σ_P 채움을 뺀 판 = 덧붙임 3 후보 C')
    # 151동(JS != ga3): 대조할 앞 표가 없어 first_row_all_equal = None
    chk['first_row_all_equal'] = all(r['equal'] for r in chk['first_row']) if JS == 'ga3' else None; chk['seconds'] = T.s(); dump(TD/'사1'/'checks_2_1.json', chk); jprogress(f"2.1 끝: 첫 줄 같음 {chk['first_row_all_equal']}, {T.s():.0f} s")
    print(json.dumps(jsafe(chk), ensure_ascii=False)[:3000])
if __name__ == '__main__': main()

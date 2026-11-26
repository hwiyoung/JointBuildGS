"""덧붙임 1 갈래 가(10동, 참값은 채점·표 나누기에만):
 1절 ① = m3c2(사전 정보 면, 영상 점, 사전 정보 패치). u_M 안 채운 판이 판 4 v2 ①(judge_lib.step1 본 판)과 같은지, C 채운 판이 2.1(judgeC r1)과 같은지.
 3절 ② = jrvis vis2(기하 깊이 지도): 패치마다 영상 안·밖, 표 낸 영상, 깊이 없는 영상, 화소 넷 + 지나감 화소의 3차원 점 법선 거리. 화소 넷이 앞 작업 step2 와 같은지.
 2절 ③ 새 기준: 창(영상 위치 ±0.15 m) 안 영상 점 4개 이상, COLMAP 일관된 비율 > 0.5(0.3·0.7 민감도). 지금 기준(일관된 점 4개 이상)과 나란히.
-> /out/jr/judgeD_<prior>.npz, 표 사1/t6_m3c2_check, t7_visibility; 사2/t8_step3_*. 사용: run.sh j8_branchA_add1.py"""
from jr_common import *
import pandas as pd
import judge_lib as JL
import g8_score as G8
from target_check import J4, T4
J = jcfg(); A1 = J['addendum1']; W_ = A1['step3_window_m'][0]
CASEN = {0: '두 자료', 1: '영상', 2: '사전 정보(영상 틀림)', 3: '사전 정보(영상 없음)', 4: '둘 다 틀림', 5: '정답 없음', -1: '사전 정보 높이 없음'}
def m3c2_step1(d, Z, fill):
    """① 을 m3c2 로: 기준 = 사전 정보 면(패치 핵심점은 면 위, 위치 0), 비교 = 영상 점 원통 평균 − 사전 정보 높이(= step1 d_mean 본 길이)."""
    S1 = d.S1; cmp_ = m3c2_position_points(S1['n'][:, 2], S1['d_mean'][:, 2]); ref = m3c2_position_face(np.where(np.isfinite(S1['prior_height']) | (d.prior == 'LoD2'), 0., np.nan))
    return m3c2(ref, cmp_, Z['uM'] if fill else S1['u_M'], Z['sP'] if fill else S1['sigma_P'], S1['sigma_W'], S1['r_m'])
def to_old(res): return np.where(res == SAME_, JL.SAME, np.where(res == DIFF_, JL.DIFF, JL.NONE)).astype(np.int8)
def main():
    c = cfg(); T = Timer(); build_jrvis(); build(); chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(CJ/'judgerev_v1.json')); rows_m = []; rows_v = []; rows_3 = []; rows_h = []; rows_acc = []
    for prior in PRIORS:
        d = G8.Data(prior, c); Z = loadz(JR/f'judgeC_{prior}.npz'); N = len(d.idx); w = d.area; tm = np.array([T4.get(int(x), -1) for x in d.t]); S1 = d.S1
        # 1절 ①
        _, _, res0 = m3c2_step1(d, Z, False); r_old = d.r1(); diff0 = to_old(res0) != r_old
        dC, LC, resC = m3c2_step1(d, Z, True); diffC = to_old(resC) != Z['r1']
        chk.setdefault('m3c2_step1', {})[prior] = dict(unfilled_equal_plan4_v2=bool(not diff0.any()), unfilled_diff_area=float(w[diff0].sum()), filled_equal_2_1=bool(not diffC.any()), filled_diff_area=float(w[diffC].sum()))
        for sn, sm in [('지붕', d.kind == 1), ('벽', d.kind == 2)]:
            if not sm.any(): continue
            for k, nm in M3C2_NAMES.items(): rows_m.append(dict(prior=PN[prior], surface=sn, result=nm, area_unfilled=w[sm & (res0 == k)].sum(), area_filled_C=w[sm & (resC == k)].sum()))
        # 3절 ②: vis2
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m']); idx = d.idx; n = P['normal'][idx]; ph = P['prior_height_m'][idx]; good = np.isfinite(n).all(1) & np.isfinite(ph); g = np.flatnonzero(good)
        s = P['centre'][idx] + np.nan_to_num(ph)[:, None]*np.nan_to_num(n); u = P['tangent1'][idx] - np.einsum('ij,ij->i', P['tangent1'][idx], np.nan_to_num(n))[:, None]*np.nan_to_num(n); u /= np.maximum(np.linalg.norm(u, axis=1), 1e-9)[:, None]
        pb, ob, pp, pt = (Path('/out/tmp')/f'v2_{prior}.{x}' for x in ['bin', 'out', 'pass', 'passt']); np.ascontiguousarray(np.c_[s, n, u, np.full(N, .125)][g], '<f8').tofile(pb)
        subprocess.run([str(JVBIN), 'vis2', str(VIS/'cams.bin'), str(VIS/'maps.txt'), str(pb), str(len(g)), str(ob), str(pp), str(pt)], check=True, env=dict(os.environ, OMP_NUM_THREADS='30'), stderr=subprocess.DEVNULL)
        V2 = np.full((N, 8), np.nan); V2[g] = np.fromfile(ob, '<f8').reshape(-1, 8); pas = np.fromfile(pp, '<i4').reshape(-1, 3); pas[:, 0] = g[pas[:, 0]]; past = np.fromfile(pt, '<f8'); [f.unlink() for f in (pb, ob, pp, pt)]
        C2 = d.C2; same_pix = bool(np.array_equal(np.nan_to_num(V2[:, 4:8]), np.nan_to_num(C2[:, 0:4]))); chk.setdefault('vis2_pixels_equal_step2', {})[prior] = dict(pixels=same_pix, pass_pixels=int(len(pas)), step2_pass_pixels=int(len(loadz(O/'work'/STAGE/f'step2_{prior}.npz', ['pass_pix'])['pass_pix'])))
        r1 = Z['r1']; r2 = d.r2(); go2 = r1 == JL.NONE
        for sn, sm in [('지붕', d.kind == 1), ('벽', d.kind == 2)]:
            if not sm.any(): continue
            for ci, cn in list(CASEN.items()) + [(None, '모두')]:
                m = sm & go2 & ((d.t == ci) if ci is not None else True)
                if not m.any(): continue
                nin, nout, nvote, nnod = V2[m, 0], V2[m, 1], V2[m, 2], V2[m, 3]
                rows_v.append(dict(prior=PN[prior], surface=sn, case=cn, area_to_step2=w[m].sum(), all_unseen_area=w[m & (np.nan_to_num(V2[:, 2]) == 0)].sum(), lt3_images_area=w[m & (np.nan_to_num(V2[:, 2]) < 3)].sum(),
                                   unseen_out_share=100*np.nansum(nout)/max(np.nansum(nout) + np.nansum(nnod), 1), unseen_nodepth_share=100*np.nansum(nnod)/max(np.nansum(nout) + np.nansum(nnod), 1),
                                   images_in_median=float(np.nanmedian(nin)), images_vote_median=float(np.nanmedian(nvote)), pixel_nodepth_share=100*np.nansum(V2[m, 4])/max(np.nansum(V2[m, 4:8]), 1),
                                   to_step3_area=w[m & (r2 == 1)].sum(), prior_no_image_area=w[m & (r2 == 0)].sum(), prior_saw_nothing_area=w[m & (r2 == 0) & (np.nan_to_num(V2[:, 2]) == 0)].sum()))
        # 2절 ③ 새 기준: 시작 점과 창
        route1 = r1 == JL.DIFF; route2 = go2 & (r2 == 1); Pk = loadz(inp('patches', prior=prior), ['tile', 'tiles', 'kind']); tiles = list(Pk['tiles'])
        rad = np.where((d.kind == 2) & (prior == 'LoD2'), .125, .075); Hm = np.where(d.kind == 2, 5., 10.); mean_t = S1['d_mean'][:, 2] + np.nan_to_num(S1['prior_height'])
        st_all = []; own_all = []; inwin_all = []; nwin = np.zeros(N);
        for ti in np.unique(Pk['tile'][idx[route1]]):
            r = np.flatnonzero(route1 & (Pk['tile'][idx] == ti)); fx = inp('image_points', tile=tiles[ti]); cen = P['centre'][idx[r]]; nn = np.nan_to_num(n[r])
            _, pr = run_ids(fx, np.c_[cen, nn, rad[r], Hm[r]], f'd3_{prior}_{tiles[ti]}')
            if not len(pr): continue
            X = np.load(fx, mmap_mode='r'); xp = np.asarray(X[pr[:, 1]], np.float64); tt = np.einsum('ij,ij->i', xp - cen[pr[:, 0]], nn[pr[:, 0]]); iw = np.abs(tt - mean_t[r[pr[:, 0]]]) <= W_
            vw = np.load(inp('image_point_view', tile=tiles[ti]), mmap_mode='r'); px = np.load(inp('image_point_pixel', tile=tiles[ti]), mmap_mode='r')
            st_all.append(np.c_[np.asarray(vw[pr[:, 1]]).astype(np.int32), np.asarray(px[pr[:, 1]]).astype(np.int32)]); own_all.append(r[pr[:, 0]]); inwin_all.append(iw)
        # ②에서 온 패치: 지나감 화소 점, 위치 = 법선 거리 중앙값
        m2 = route2[pas[:, 0]]; p2 = pas[m2]; t2 = past[m2]
        if len(p2):
            med = pd.Series(t2).groupby(p2[:, 0]).median(); pos2 = np.full(N, np.nan); pos2[med.index.values] = med.values; iw2 = np.abs(t2 - pos2[p2[:, 0]]) <= W_
            st_all.append(p2[:, 1:].astype(np.int32)); own_all.append(p2[:, 0].astype(np.int64)); inwin_all.append(iw2)
        st = np.concatenate(st_all); own = np.concatenate(own_all); iw = np.concatenate(inwin_all); R = fuse_flags(st, f'd3_{prior}'); cons = R[:, 0] == 1
        tot_all = np.bincount(own, minlength=N); cons_all = np.bincount(own, weights=cons, minlength=N); nwin = np.bincount(own, weights=iw, minlength=N); cwin = np.bincount(own, weights=iw & cons, minlength=N)
        old3 = cons_all >= 4; chk.setdefault('old_criterion_reproduced', {})[prior] = dict(route1_equal_stored=bool(np.array_equal(old3[route1], Z['cons1'][route1] >= 4)), starts=int(len(st)))
        hb, okI, ok0 = Z['hb'], Z['okI'], Z['ok0']; tP = np.array([tauP(prior, k) for k in d.kind]); go3 = route1 | route2; out = dict(patch_index=idx, n_win=nwin, cons_win=cwin, n_all=tot_all, cons_all=cons_all, route1=route1, route2=route2, V2=V2)
        def plan(res3):   # res3: 1 영상, 0 사전 정보, -1 셀 수 없음 (go3 패치만)
            j4 = Z['J4'].copy(); hT = Z['hT'].copy(); tau = Z['tauT'].copy(); ok = Z['ok'].copy(); im = go3 & (res3 == 1); pr_ = go3 & (res3 != 1)
            j4[im] = 1; hT[im] = hb[im]; tau[im] = tauI(); ok[im] = okI[im]; j4[pr_] = 3; hT[pr_] = 0.; tau[pr_] = tP[pr_]; ok[pr_] = ok0[pr_]; return j4, hT, tau, ok
        variants = {'지금 기준(일관 4점)': np.where(old3, 1, 0).astype(np.int8)}
        for rt in [A1['step3_ratio'][0]] + A1['step3_ratio_sens']: variants[f'새 기준(비율 > {rt})'] = step3_new(nwin, cwin, rt)
        for vn, r3 in variants.items():
            j4, hT, tau, ok = plan(r3); key = vn.split('(')[0].strip() + ('' if '0.5' in vn or '지금' in vn else vn[vn.index('>')+1:-1].strip())
            out[f'J4|{vn}'] = j4; out[f'hT|{vn}'] = hT; out[f'tau|{vn}'] = tau; out[f'ok|{vn}'] = ok; out[f'r3|{vn}'] = r3
            for sn, sm in [('지붕', d.kind == 1), ('벽', d.kind == 2)]:
                if not sm.any(): continue
                for k, cn in list(enumerate(J4)) + [(None, '전체(채점한 넓이)')]:
                    m = sm & ((tm == k) if k is not None else (tm >= 0)); tot = w[m].sum()
                    if tot: rows_acc.append(dict(prior=PN[prior], surface=sn, criterion=vn, case=cn, area=tot, judgment_acc=100*w[m & (j4 == tm)].sum()/tot, target_acc=100*w[m & ok].sum()/tot,
                                                 to_step3_area=w[m & go3].sum(), step3_image_area=w[m & go3 & (r3 == 1)].sum(), cannot_count_area=w[m & go3 & (r3 == -1)].sum()))
        ref = variants['지금 기준(일관 4점)']; new = variants['새 기준(비율 > 0.5)']
        for sn, sm in [('지붕', d.kind == 1), ('벽', d.kind == 2)]:
            if not sm.any(): continue
            for ci, cn in CASEN.items():
                m = sm & go3 & (d.t == ci)
                if not m.any(): continue
                rows_3.append(dict(prior=PN[prior], surface=sn, case=cn, to_step3_area=w[m].sum(), old_image_area=w[m & (ref == 1)].sum(), new_image_area=w[m & (new == 1)].sum(), new_cannot_count_area=w[m & (new == -1)].sum(),
                                   changed_area=w[m & ((ref == 1) != (new == 1))].sum(), old_image_new_prior=w[m & (ref == 1) & (new != 1)].sum(), old_prior_new_image=w[m & (ref != 1) & (new == 1)].sum()))
            for ci, cn in [(1, '영상'), (2, '사전 정보(영상 틀림)')]:
                m = sm & go3 & (d.t == ci) & (nwin >= 4); fr = cwin[m]/nwin[m]; hh, _ = np.histogram(fr, bins=np.linspace(0, 1, 11), weights=w[m])
                rows_h.append(dict(prior=PN[prior], surface=sn, case=cn, **{f'{b/10:.1f}-{(b+1)/10:.1f}': hh[b] for b in range(10)}, area=w[m].sum()))
        savez(JR/f'judgeD_{prior}.npz', **out); print('D', prior, round(T.s()), flush=True)
    write('사1', 't6_m3c2_check', pd.DataFrame(rows_m), '덧붙임 1 1절: ① = m3c2(사전 정보 면, 영상 점). 결과별 넓이(m²), u_M 안 채운 판 / C 채운 판. 점검 = checks_add1.json')
    write('사1', 't7_visibility', pd.DataFrame(rows_v), '덧붙임 1 3절: ②에 온 패치(① 값 없음, 판 4 + C)의 못 봄 비중. all_unseen = 모든 영상이 못 봄(영상이 아무것도 보지 못함), lt3_images = 못 봄을 뺀 영상 < 3, unseen_out/nodepth_share = 못 봄 영상 가운데 영상 밖·깊이 없음 비율(%), pixel_nodepth_share = 영상 안 화소 가운데 깊이 없음(%), prior_saw_nothing = ② 사전 정보(영상 없음) 가운데 영상이 아무것도 보지 못한 넓이')
    write('사2', 't8_step3_compare', pd.DataFrame(rows_3), '덧붙임 1 2절: ③에 온 패치(판 4 + C)의 두 기준 판정 넓이(m²), 경우별. 지금 = 원통 안 일관된 점 4개 이상, 새 = 창(±0.15 m) 점 4개 이상·일관 비율 > 0.5')
    write('사2', 't8_step3_hist', pd.DataFrame(rows_h), '덧붙임 1 2절: 창 안 일관된 점 비율 분포(넓이 m², 0.1 간격, 창 점 4개 이상)')
    write('사2', 't8_step3_accuracy', pd.DataFrame(rows_acc), '덧붙임 1 2절: 기준마다 판단 정확도·목표 정확도(패치, 넓이 %, 판 4 + C 바탕). 새 기준 0.5 = 본, 0.3·0.7 = 민감도')
    chk['seconds'] = T.s(); dump(TD/'사1'/'checks_add1.json', chk); jprogress(f'덧붙임 1 갈래 가: {jsafe(chk)}'); print(json.dumps(jsafe(chk), ensure_ascii=False))
if __name__ == '__main__': main()

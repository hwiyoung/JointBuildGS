"""묶음 차 3~5단계(사전 정보 패치, 참값 읽지 않음; 경우 열은 표 나누기용 정답 코드): 기둥 다섯 설정으로 ①·③을 다시 하고 네 판(1단계, 1+2단계, 1+2+3단계)의 판정을 낸다.
 ① = m3c2(사전 정보 면 0, 그 설정 기둥 평균(점 4개 이상)), u_M = 고리, 없으면 그 설정 기둥 표준편차(C), σ_P = judgeC(앞 채움 그대로).
 ② = jrvis vis2(j8 과 같음, 기둥과 무관). ③ = 창(±0.15 m) 점 4개 이상·COLMAP 일관 비율 > 0.5: ① 다르다는 그 설정 기둥 평균 둘레 창, ②에서 온 패치는 지나감 화소(j8 과 같음).
 영상 위치 h_b = 저장 값(cur), 없으면 그 설정 기둥 평균. 판정 조립 = j8 plan()·j2 와 같은 규칙.
-> /out/jr/column/judge_<prior>.npz(설정마다 열), 점검 /docs/tables/차/checks_patchcols.json. 사용: run.sh j21_patchcols.py"""
from jc_col import *
import pandas as pd
import judge_lib as JL
import g8_score as G8
J = jcfg(); A1 = J['addendum1']; W_ = A1['step3_window_m'][0]; RT = A1['step3_ratio'][0]; CD = JR/'column'; CD.mkdir(parents=True, exist_ok=True); TDc = TD/'차'; TDc.mkdir(parents=True, exist_ok=True)
VN = f'새 기준(비율 > {RT})'
def main():
    c = cfg(); T = Timer(); build_jrvis(); build(); B = buildings(JS); chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(CJ/'judgerev_v1_column_v1.json'))
    PRI = [p for p in PRIORS if p in (os.environ.get('JR_PRIORS') or ' '.join(PRIORS)).split()]   # 151동 나눠 돌리기(값 같음)
    for prior in PRI:
        d = G8.Data(prior, c); Z = loadz(JR/f'judgeC_{prior}.npz'); D_ = loadz(JR/f'judgeD_{prior}.npz'); idx = d.idx; N = len(idx); assert np.array_equal(Z['patch_index'], idx)
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'area', 'kind', 'tile', 'tiles', 'building', 'prior_height_m']); tiles = list(P['tiles']); S1 = d.S1
        kind = P['kind'][idx]; base = patch_base(prior, P, idx, B); rad0 = np.where((kind == 2) & (prior == 'LoD2'), .125, .075); C_ = cores(P['centre'][idx], P['normal'][idx], base, rad0, kind)
        OUT = np.full((N, 34), np.nan); t_ = P['tile'][idx]
        for ti in np.unique(t_)[:int(os.environ.get('JR_TEST') or 999)]:
            m = np.flatnonzero(t_ == ti); OUT[m], _ = col(inp('image_points', tile=tiles[ti]), C_[m]); print('COL', prior, tiles[ti], len(m), round(T.s()), flush=True)
        ph = np.nan_to_num(P['prior_height_m'][idx]); ref = np.where(np.isfinite(P['prior_height_m'][idx]) | (prior == 'LoD2'), 0., np.nan); sP = Z['sP']; sW = S1['sigma_W']; rr = S1['r_m']
        cur = S1['cur_mean'] - S1['prior_height']; tP = np.array([tauP(prior, k) for k in kind]); tI = tauI()
        R = {}
        for s in SETS:
            q = stats(OUT, s); dm = q['mean'] - ph; uM = S1['u_M'].copy(); src = np.where(np.isfinite(uM), 0, -1).astype(np.int8); fm = ~np.isfinite(uM) & (q['n'] >= 4) & np.isfinite(q['sd']); uM[fm] = q['sd'][fm]; src[fm] = 1
            dd, L, res = m3c2(ref, m3c2_position_points(q['n'], dm), uM, sP, sW, rr); r1 = np.where(res == SAME_, JL.SAME, np.where(res == DIFF_, JL.DIFF, JL.NONE)).astype(np.int8)
            hb = np.where(np.isfinite(cur), cur, dm); R[s] = dict(q=q, uM=uM, src=src, d=dd, L=L, res=res, r1=r1, hb=hb)
        # ③ 시작 점: ① 다르다(어느 설정이든) 패치의 창 점(설정 비트)
        anyd = np.zeros(N, bool)
        for s in SETS: anyd |= R[s]['r1'] == JL.DIFF
        st_l, own_l, mk_l = [], [], []
        for ti in np.unique(t_[anyd]):
            m = np.flatnonzero(anyd & (t_ == ti)); _, pr = col(inp('image_points', tile=tiles[ti]), C_[m], ids=True)
            if not len(pr): continue
            dm_ = np.zeros(len(pr), np.uint32)
            for s in SETS: dm_ |= np.where(R[s]['r1'][m[pr[:, 0]]] == JL.DIFF, 1 << SKEY[s], 0).astype(np.uint32)
            keep = (pr[:, 2] & dm_) > 0; pr = pr[keep]; pr[:, 2] = pr[:, 2] & dm_[keep]
            vw = np.load(inp('image_point_view', tile=tiles[ti]), mmap_mode='r'); px = np.load(inp('image_point_pixel', tile=tiles[ti]), mmap_mode='r')
            st_l.append(np.c_[np.asarray(vw[pr[:, 1]]).astype(np.int32), np.asarray(px[pr[:, 1]]).astype(np.int32)]); own_l.append(m[pr[:, 0]].astype(np.int64)); mk_l.append(pr[:, 2].astype(np.uint32))
            print('IDS', prior, tiles[ti], len(m), len(pr), round(T.s()), flush=True)
        # ②: vis2 (j8 과 같음)
        Pn = P['normal'][idx]; good = np.isfinite(Pn).all(1) & np.isfinite(P['prior_height_m'][idx]); g = np.flatnonzero(good); nn = np.nan_to_num(Pn)
        Pt = loadz(inp('patches', prior=prior), ['tangent1'])['tangent1'][idx]; s0 = P['centre'][idx] + ph[:, None]*nn; u = Pt - np.einsum('ij,ij->i', Pt, nn)[:, None]*nn; u /= np.maximum(np.linalg.norm(u, axis=1), 1e-9)[:, None]
        pb, ob, pp, pt = (Path('/out/tmp')/f'c2_{prior}.{x}' for x in ['bin', 'out', 'pass', 'passt']); np.ascontiguousarray(np.c_[s0, nn, u, np.full(N, .125)][g], '<f8').tofile(pb)
        subprocess.run([str(JVBIN), 'vis2', str(VIS/'cams.bin'), str(VIS/'maps.txt'), str(pb), str(len(g)), str(ob), str(pp), str(pt)], check=True, env=dict(os.environ, OMP_NUM_THREADS='30'), stderr=subprocess.DEVNULL)
        V2 = np.full((N, 8), np.nan); V2[g] = np.fromfile(ob, '<f8').reshape(-1, 8); pas = np.fromfile(pp, '<i4').reshape(-1, 3); pas[:, 0] = g[pas[:, 0]]; past = np.fromfile(pt, '<f8'); [f.unlink() for f in (pb, ob, pp, pt)]
        chk.setdefault('vis2_equal_judgeD', {})[prior] = bool(np.array_equal(np.nan_to_num(V2), np.nan_to_num(D_['V2'])))
        r2 = d.r2(); m2 = r2[pas[:, 0]] == 1; p2 = pas[m2]; t2 = past[m2]
        if len(p2):
            med = pd.Series(t2).groupby(p2[:, 0]).median(); pos2 = np.full(N, np.nan); pos2[med.index.values] = med.values; iw2 = np.abs(t2 - pos2[p2[:, 0]]) <= W_
            st_l.append(p2[iw2][:, 1:].astype(np.int32)); own_l.append(p2[iw2][:, 0].astype(np.int64)); mk_l.append(np.full(int(iw2.sum()), 1 << 7, np.uint32))   # 비트 7 = ②에서 온 창 점(모든 설정 같음)
        st = np.concatenate(st_l); own = np.concatenate(own_l); mk = np.concatenate(mk_l); print('FUSE', prior, len(st), round(T.s()), flush=True)
        F = fuse_flags(st, f'col_{prior}'); cons = F[:, 0] == 1; chk.setdefault('fuse_starts', {})[prior] = int(len(st))
        w2 = (mk & (1 << 7)) > 0; nwin2 = np.bincount(own[w2], minlength=N).astype(float); cwin2 = np.bincount(own[w2], weights=cons[w2], minlength=N)
        out = dict(patch_index=idx, base_shape=base['shape'], base_hu=base['hu'], base_hv=base['hv'], base_area=base['base_area'], off_grid=base['off_grid'], OUT=OUT, r2=r2, V2=V2, nwin2=nwin2, cwin2=cwin2)
        for s in SETS:
            b = (mk & (1 << SKEY[s])) > 0; nwin1 = np.bincount(own[b], minlength=N).astype(float); cwin1 = np.bincount(own[b], weights=cons[b], minlength=N); r1 = R[s]['r1']
            route1 = r1 == JL.DIFF; route2 = (r1 == JL.NONE) & (r2 == 1); go3 = route1 | route2; nwin = np.where(route1, nwin1, np.where(route2, nwin2, 0.)); cwin = np.where(route1, cwin1, np.where(route2, cwin2, 0.))
            r3 = step3_new(nwin, cwin, RT); uM = R[s]['uM']; hb = R[s]['hb']
            j = np.full(N, 2, np.int8); hT = np.zeros(N); tau = tP.copy()
            sm = r1 == JL.SAME; j[sm] = 0; hT[sm] = (hb*sP**2/(sP**2 + uM**2))[sm]; tau[sm] = np.maximum(tP, tI)[sm]
            im = go3 & (r3 == 1); pr_ = go3 & (r3 != 1); j[im] = 1; hT[im] = hb[im]; tau[im] = tI; j[pr_] = 3; hT[pr_] = 0.; tau[pr_] = tP[pr_]
            j12, h12, t12 = j.copy(), hT.copy(), tau.copy(); j12[go3] = 1; h12[go3] = hb[go3]; t12[go3] = tI
            j1, h1, t1 = j12.copy(), h12.copy(), t12.copy(); j1[route2] = 2; h1[route2] = 0.; t1[route2] = tP[route2]
            for k, v in dict(uM=uM, uM_src=R[s]['src'], d=R[s]['d'], L=R[s]['L'], res=R[s]['res'], r1=r1, hb=hb, route1=route1, route2=route2, n_win=nwin, cons_win=cwin, r3=r3,
                             **{'J|1+2+3단계': j, 'hT|1+2+3단계': hT, 'tau|1+2+3단계': tau, 'J|1+2단계': j12, 'hT|1+2단계': h12, 'tau|1+2단계': t12, 'J|1단계': j1, 'hT|1단계': h1, 'tau|1단계': t1}).items(): out[f'{s}|{k}'] = v
        # 설정 0 대조: judgeC(① 결과·u_M), judgeD(③ 창 점·판정·높이·τ)
        s = '설정 0'; e = lambda a, b: bool(np.array_equal(np.nan_to_num(a, nan=-9e9), np.nan_to_num(b, nan=-9e9)))
        go = D_['route1'] | D_['route2']
        chk.setdefault('setting0', {})[prior] = dict(r1_equal_judgeC=e(out[f'{s}|r1'], Z['r1']), uM_equal_judgeC=e(out[f'{s}|uM'], Z['uM']), route1_equal=e(out[f'{s}|route1'], D_['route1']), route2_equal=e(out[f'{s}|route2'], D_['route2']),
            n_win_equal_go3=e(out[f'{s}|n_win'][go], D_['n_win'][go]), cons_win_equal_go3=e(out[f'{s}|cons_win'][go], D_['cons_win'][go]), J_equal=e(out[f'{s}|J|1+2+3단계'], D_[f'J4|{VN}']),
            hT_equal=bool(np.allclose(np.nan_to_num(out[f'{s}|hT|1+2+3단계'], nan=-9e9), np.nan_to_num(D_[f'hT|{VN}'], nan=-9e9), rtol=0, atol=1e-12)), tau_equal=e(out[f'{s}|tau|1+2+3단계'], D_[f'tau|{VN}']),
            n_main_equal_step1=e(OUT[:, 0], S1['n'][:, 2]), J_diff_patches=int((out[f'{s}|J|1+2+3단계'] != D_[f'J4|{VN}']).sum()))
        savez(CD/f'judge_{prior}.npz', **out); print('CHK', prior, json.dumps(jsafe(chk['setting0'][prior]), ensure_ascii=False), round(T.s()), flush=True)
    chk['seconds'] = T.s(); dump(TDc/('checks_patchcols.json' if PRI == list(PRIORS) else f"checks_patchcols_{'_'.join(PRI)}.json"), chk); jprogress(f"묶음 차 사전 정보 패치 기둥 다섯 설정 판정 끝: 설정 0 대조 {jsafe(chk['setting0'])}, {T.s():.0f} s")
if __name__ == '__main__': main()

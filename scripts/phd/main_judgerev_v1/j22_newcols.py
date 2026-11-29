"""묶음 차 신규 면 찾기(참값 읽지 않음): 갈래 나 표본점(branchb2[_add], 고리 그대로)에 기둥 다섯 설정을 써서 ⓐ(m3c2: 그 설정 기둥 평균 대 사전 정보 면 교점, 교점 찾는 길이 = 그 설정 길이),
 C 채움(그 설정 기둥 표준편차), ③(그 설정 기둥 평균 둘레 ±0.15 m 창, COLMAP 일관 비율), 목표 위치(표본점 ±0.15 m 평균)를 다시 낸다. 밑면 = 조각 법선 평면 위 0.25 m 정사각형(축 perp_t1).
 점 모음과 나무는 j3c 와 같게(표본점 XY ±12 m 상자 안 영상 점, 날 f8) -> 설정 0 값이 branchb2 와 같아야 한다.
-> /out/jr/column/newface/<구역>[_add].npz, 점검 /docs/tables/차/checks_newcols.json. 사용: run.sh j22_newcols.py"""
from jc_col import *
J = jcfg(); A1 = J['addendum1']; W_ = A1['step3_window_m'][0]; BF = J['branch_b']['building_face']; ND = JR/'column'/'newface'; ND.mkdir(parents=True, exist_ok=True); TDc = TD/'차'; TDc.mkdir(parents=True, exist_ok=True)
def main():
    T = Timer(); Bf = buildings('full'); chk = dict(at=now(), scientific_verdict=None, tiles={})
    P = {p: loadz(inp('patches', prior=p), ['centre', 'normal', 'tangent1', 'prior_height_m', 'building', 'sigma_P', 'sigma_W', 'r_m']) for p in PRIORS}
    fin = {p: np.isin(P[p]['building'], list(Bf)) & np.isfinite(P[p]['prior_height_m']) & np.isfinite(P[p]['normal']).all(1) for p in PRIORS}
    base = {p: P[p]['centre'] + np.nan_to_num(P[p]['prior_height_m'])[:, None]*np.nan_to_num(P[p]['normal']) for p in PRIORS}
    files = [(f, '') for f in sorted((JR/'branchb2').glob('*.npz'))] + [(f, '_add') for f in sorted((JR/'branchb2_add').glob('*.npz'))]
    TS = os.environ.get('JR_TILES'); files = [(f, x) for f, x in files if not TS or f.stem in TS.split(',')]   # 151동 나눠 돌리기(값 같음)
    for f, sfx in files:
        t = f.stem; z = loadz(f)
        if 'xyz' not in z: continue
        S = z['xyz']; nr = z['normal']; kind = z['kind']; N = len(S); fx = WI/'points'/t/'mvs_a_xyz.npy'; rad0 = np.where(kind == 1, .075, .125)
        lo, hi = S.min(0) - 12, S.max(0) + 12; Xa = np.load(fx, mmap_mode='r'); sel = np.flatnonzero(((np.asarray(Xa[:, 0]) >= lo[0]) & (np.asarray(Xa[:, 0]) <= hi[0]) & (np.asarray(Xa[:, 1]) >= lo[1]) & (np.asarray(Xa[:, 1]) <= hi[1])))
        Xs = np.asarray(Xa[sel], np.float64); u = perp_t1(nr); C_ = np.c_[S, nr, u, np.ones(N), np.full(N, .125), np.full(N, .125), rad0, lengths(kind)]
        OUT, _ = col(Xs, C_); st = z['ring_status']; rs = z['ring_s']; out = dict(xyz=S, normal=nr, kind=kind, bidx=z['bidx'], hag=z['hag'], buildings=z['buildings'], ring_status=st, ring_s=rs, OUT=OUT)
        rec = dict(samples=N); pb_any = np.zeros(N, bool); R = {}
        Hset = {}
        for s in SETS:
            q = stats(OUT, s); ref = m3c2_position_points(q['n'], q['mean']); uC = np.where(q['n'] >= 4, q['sd'], np.nan); uM = np.where(st == 0, z['ring_u'], uC)
            uMs = np.where(st == 0, 0, np.where(np.isfinite(uC), 1, -1)).astype(np.int8); H = set_length(s, kind); hk = tuple(np.unique(H)); r = dict(ref=ref, img_n=q['n'], uM=uM, uM_src=uMs, target=S + np.nan_to_num(q['mean_w0'])[:, None]*nr)
            for p in PRIORS:
                key = (p, hk)
                if key not in Hset:
                    lm = np.flatnonzero(fin[p] & (P[p]['centre'] >= lo).all(1) & (P[p]['centre'] <= hi).all(1))
                    hit = jr('comp', base[p][lm], np.c_[S, nr, np.full(N, 1e-6), H, np.full(N, np.cos(np.deg2rad(45.))), np.full(N, .125)], np.c_[P[p]['normal'][lm], P[p]['tangent1'][lm]])
                    Hset[key] = (hit, np.where(hit[:, 1] >= 0, lm[np.maximum(hit[:, 1], 0).astype(np.int64)], -1))
                hit, pi = Hset[key]; g = pi >= 0; trm = {k: np.where(g, P[p][k][np.maximum(pi, 0)], np.nan) for k in ['sigma_P', 'sigma_W', 'r_m']}
                d, L, res = m3c2(ref, m3c2_position_face(hit[:, 0]), uM, trm['sigma_P'], trm['sigma_W'], trm['r_m']); cand = (res == DIFF_) | (res == CMP_NONE)
                r.update({f'{p}_patch': pi, f'{p}_d': d, f'{p}_L': L, f'{p}_res': res, f'{p}_sigma_P': trm['sigma_P'], f'{p}_cand': cand})
                pb_any |= cand & (z['hag'] >= BF['height_m'][0]) & (st == 0) & (rs <= BF['flat_nmad_m'][0])
            R[s] = r
        i3 = np.flatnonzero(pb_any); nwin = {s: np.full(N, np.nan) for s in SETS}; cwin = {s: np.full(N, np.nan) for s in SETS}
        if len(i3):
            _, pr = col(Xs, C_[i3], ids=True)
            vw = np.load(inp('image_point_view', tile=t), mmap_mode='r'); px = np.load(inp('image_point_pixel', tile=t), mmap_mode='r'); gp = sel[pr[:, 1]]
            F = fuse_flags(np.c_[np.asarray(vw[gp]).astype(np.int32), np.asarray(px[gp]).astype(np.int32)], f'nc_{t}{sfx}'); cons = F[:, 0] == 1; rec['window_starts'] = int(len(pr))
            for s in SETS:
                b = (pr[:, 2] & (1 << SKEY[s])) > 0; nwin[s][i3] = np.bincount(pr[b, 0], minlength=len(i3)); cwin[s][i3] = np.bincount(pr[b, 0], weights=cons[b], minlength=len(i3))
        for s in SETS:
            R[s]['n_win'] = nwin[s]; R[s]['cons_win'] = cwin[s]
            for k, v in R[s].items(): out[f'{s}|{k}'] = v
        # 설정 0 대조(branchb2): 기준 위치·점 수·u_M·목표·ⓐ 결과, 창 점(③ 셈한 표본점 가운데 이번에 셈한 것)
        s = '설정 0'; e = lambda a, b: bool(np.array_equal(np.nan_to_num(np.asarray(a, float), nan=-9e9), np.nan_to_num(np.asarray(b, float), nan=-9e9)))
        both = np.isfinite(z['n_win']) & np.isfinite(nwin[s])
        rec['setting0'] = dict(ref=e(R[s]['ref'], z['ref_pos']), img_n=e(R[s]['img_n'], z['img_n']), uM=e(R[s]['uM'], z['uM']), target=e(R[s]['target'], z['target']),
                               res={p: e(R[s][f'{p}_res'], z[f'{p}_res']) for p in PRIORS}, n_win=e(nwin[s][both], z['n_win'][both]), cons_win=e(cwin[s][both], z['cons_win'][both]), compared_step3=int(both.sum()),
                               new_step3_not_in_b2=int((np.isfinite(nwin[s]) & ~np.isfinite(z['n_win'])).sum()))
        rec['seconds'] = round(T.s()); chk['tiles'][t + sfx] = rec; savez(ND/f'{t}{sfx}.npz', **out); print('NC', t + sfx, json.dumps(jsafe(rec), ensure_ascii=False), flush=True)
    chk['setting0_all_equal'] = all(all(v for k, v in r['setting0'].items() if isinstance(v, bool)) and all(r['setting0']['res'].values()) for r in chk['tiles'].values())
    chk['seconds'] = T.s(); dump(TDc/('checks_newcols.json' if not TS else f"checks_newcols_{TS.split(',')[0]}.json"), chk); jprogress(f"묶음 차 신규 면 기둥 다섯 설정 끝: 설정 0 대조 {chk['setting0_all_equal']}, {T.s():.0f} s")
if __name__ == '__main__': main()

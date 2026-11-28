"""묶음 타: 신규 면 ③ 창 점(설정 1)을 느슨한 ⓑ(높이 2.0 m, 흩어짐 0.30 m)까지 넓힘(참값 읽지 않음). j22 와 같은 코드(기둥 = 설정 1 밑면, 창 = 설정 1 기둥 평균 둘레 ±0.15 m, fuse).
 묶음 차에서 셈하지 않은 표본점(설정 1 n_win 없음)과, 이미 셈한 표본점 가운데 무작위 2,000개(같은 값인지 대조)를 함께 셈.
-> /out/jr/sens/newwin/<구역>[_add].npz(n_win, cons_win: 묶음 차 값 + 새로 셈한 값, 표본점 차례 = newface 파일), 점검 타/checks_newwin.json. 사용: run.sh j43_newwin.py"""
from jc_col import *
SV = json.loads((CJ/'judgerev_v1_sens_v1.json').read_text()); assert sha(CJ/'judgerev_v1_sens_v1.json') == json.loads((CJ/'judgerev_v1_sens_v1.lock.json').read_text())['config_sha256']
ND = JR/'column'/'newface'; OD = JR/'sens'/'newwin'; OD.mkdir(parents=True, exist_ok=True); TDt = TD/'타'; TDt.mkdir(parents=True, exist_ok=True)
HMIN = min(SV['vary']['height_m'][0]); FMAX = max(SV['vary']['flat_nmad_m'][0]); S1 = '설정 1'
def main():
    T = Timer(); chk = dict(at=now(), scientific_verdict=None, loose_height_m=HMIN, loose_flat_m=FMAX, tiles={}); rng = np.random.default_rng(SV['seed'][0])
    for f in sorted(ND.glob('*.npz')):
        t = f.stem.replace('_add', ''); z = np.load(f); o = OD/f.name
        if o.exists(): continue
        S = z['xyz']; nr = z['normal']; kind = z['kind']; N = len(S); nw0 = z[f'{S1}|n_win']; cw0 = z[f'{S1}|cons_win']
        cand = np.zeros(N, bool)
        for p in PRIORS: cand |= z[f'{S1}|{p}_cand']
        loose = cand & (z['hag'] >= HMIN) & (z['ring_status'] == 0) & (z['ring_s'] <= FMAX); new = loose & ~np.isfinite(nw0); old = np.flatnonzero(loose & np.isfinite(nw0))
        ck = rng.choice(old, min(2000, len(old)), replace=False) if len(old) else old; i3 = np.sort(np.r_[np.flatnonzero(new), ck]).astype(np.int64); nw = nw0.copy(); cw = cw0.copy(); rec = dict(samples=N, loose=int(loose.sum()), new=int(new.sum()), check=int(len(ck)))
        if len(i3):
            fx = WI/'points'/t/'mvs_a_xyz.npy'; lo, hi = S.min(0) - 12, S.max(0) + 12; Xa = np.load(fx, mmap_mode='r')
            sel = np.flatnonzero(((np.asarray(Xa[:, 0]) >= lo[0]) & (np.asarray(Xa[:, 0]) <= hi[0]) & (np.asarray(Xa[:, 1]) >= lo[1]) & (np.asarray(Xa[:, 1]) <= hi[1]))); Xs = np.asarray(Xa[sel], np.float64)
            u = perp_t1(nr); rad0 = np.where(kind == 1, .075, .125); C_ = np.c_[S, nr, u, np.ones(N), np.full(N, .125), np.full(N, .125), rad0, lengths(kind)]
            _, pr = col(Xs, C_[i3], ids=True)
            vw = np.load(inp('image_point_view', tile=t), mmap_mode='r'); px = np.load(inp('image_point_pixel', tile=t), mmap_mode='r'); gp = sel[pr[:, 1]]
            F = fuse_flags(np.c_[np.asarray(vw[gp]).astype(np.int32), np.asarray(px[gp]).astype(np.int32)], f'sw_{f.stem}'); cons = F[:, 0] == 1
            b = (pr[:, 2] & (1 << SKEY[S1])) > 0; a_n = np.bincount(pr[b, 0], minlength=len(i3)).astype(float); a_c = np.bincount(pr[b, 0], weights=cons[b], minlength=len(i3))
            isck = np.isin(i3, ck); rec['check_n_win_equal'] = bool(np.array_equal(a_n[isck], nw0[i3[isck]])); rec['check_cons_win_equal'] = bool(np.array_equal(a_c[isck], cw0[i3[isck]]))
            rec['check_cons_win_diff'] = int((a_c[isck] != cw0[i3[isck]]).sum())
            nw[i3[~isck]] = a_n[~isck]; cw[i3[~isck]] = a_c[~isck]
        savez(o, n_win=nw, cons_win=cw); rec['seconds'] = round(T.s()); chk['tiles'][f.stem] = rec; print('NW', f.stem, rec, flush=True)
    chk['all_check_equal'] = all(r.get('check_n_win_equal', True) and r.get('check_cons_win_equal', True) for r in chk['tiles'].values())
    chk['seconds'] = T.s(); dump(TDt/'checks_newwin.json', chk); jprogress(f"묶음 타 신규 면 ③ 창 점 넓힘 끝: 대조 같음 {chk['all_check_equal']}, {T.s():.0f} s")
if __name__ == '__main__': main()

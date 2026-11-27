"""덧붙임 1 갈래 나(참값 읽지 않음): j3 구역 파일(표본점·법선·고리·LoD2 교점)을 받아
 ⓐ = m3c2(영상 점, 사전 정보 면, 영상 표본점): 기준 = 표본점 원통 안 영상 점 평균(4점 미만 값 없음), 비교 = 축과 사전 정보 면(LoD2·항공 LiDAR 패치 정사각형, 법선 45° 안)의 교점,
     항 = 만난 패치 저장값, u_M = 고리(j3 에서 셈하지 않은 표본점은 여기서 셈), 없으면 C.
     같다 -> 버림, 다르다·비교 값 없음 -> 후보, 한계 없음·기준 값 없음 -> 버리고 셈.
 ⓑ 그대로(땅 위 높이, 고리 흩어짐). ③: 원통 안 영상 점 가운데 기준 위치 ±0.15 m 창의 점(4개 이상), COLMAP 일관 비율 > 0.5(본), 0.3·0.7, 지금 기준(원통 일관 4점).
-> /out/jr/branchb2[_add]/<구역>.npz. 사용: run.sh j3c_branchb_add1.py   (JR_PART=add 면 더한 건물; JR_TILES='구역 구역 ...' 면 그 구역만 = 나눠 돌리기; RING_FAST=1 이면 고리 LMedS 고르기만 C++, 같은 답)"""
from jr_common import *
import multiprocessing as mp
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent/'inherited'))
J = jcfg(); A1 = J['addendum1']; W_ = A1['step3_window_m'][0]; ADD = os.environ.get('JR_PART') == 'add'
SRC = JR/('branchb_add' if ADD else 'branchb'); OD = JR/('branchb2_add' if ADD else 'branchb2'); OD.mkdir(parents=True, exist_ok=True)
K = None
def ring_chunk(ids): return [(int(i), K.one_patch(int(i))[1.5]) for i in ids]
def main():
    global K
    T = Timer(); Bf = buildings('full'); import ring_kernel as RK; K = RK; K.U.R_ID.update({1.5: 1})
    if os.environ.get('RING_FAST') == '1': import j3r_fast as RF; RF.patch()
    ONLY = set((os.environ.get('JR_TILES') or '').replace(',', ' ').split())
    P = {p: loadz(inp('patches', prior=p), ['centre', 'normal', 'tangent1', 'prior_height_m', 'building', 'sigma_P', 'sigma_W', 'r_m']) for p in PRIORS}
    fin = {p: np.isin(P[p]['building'], list(Bf)) & np.isfinite(P[p]['prior_height_m']) & np.isfinite(P[p]['normal']).all(1) for p in PRIORS}
    base = {p: P[p]['centre'] + np.nan_to_num(P[p]['prior_height_m'])[:, None]*np.nan_to_num(P[p]['normal']) for p in PRIORS}
    for f in sorted(SRC.glob('*.npz')):
        t = f.stem; o_ = OD/f'{t}.npz'
        if o_.exists() or (ONLY and t not in ONLY): continue
        z = loadz(f)
        if 'xyz' not in z: continue
        t0 = T.s(); S = z['xyz']; nr = z['normal']; kind = z['kind']; N = len(S); rad = np.where(kind == 1, .075, .125); H = np.where(kind == 1, 10., 5.); fx = WI/'points'/t/'mvs_a_xyz.npy'
        out = {k: z[k] for k in ['view', 'xyz', 'normal', 'kind', 'bidx', 'hag', 'buildings', 'img_n', 'uC', 'ring_status', 'ring_u', 'ring_s']}
        # 고리: j3 에서 셈하지 않은 표본점
        st = z['ring_status'].copy(); ru = z['ring_u'].copy(); rs = z['ring_s'].copy(); miss = np.flatnonzero(st == -1); rec = dict(tile=t, samples=N, ring_added=int(len(miss)))
        if len(miss):
            X = np.load(fx).astype(np.float64); V = np.load(WI/'points'/t/'mvs_a_view.npy'); Kk = np.load(WI/'points'/t/'mvs_a_key.npy')
            K.G.clear(); K.G.update(X=X, V=V, data='mvs_a', site=t, gt=None, radii=[1.5], pset='LoD2', c=S, n=nr, roof=kind == 1, original_index=np.arange(N))
            K.G['tree'] = cKDTree(X, leafsize=32, balanced_tree=False, compact_nodes=False); K.G['levels'] = {}
            for k in range(1, 6):
                nk = int(np.searchsorted(Kk, 4.0 ** -k))
                if nk < 1000: break
                K.G['levels'][k] = (nk, cKDTree(X[:nk], leafsize=32, balanced_tree=False, compact_nodes=False))
            with mp.get_context('fork').Pool(int(os.environ.get('JR_WORKERS', '24'))) as pool:
                for res in pool.imap_unordered(ring_chunk, [miss[i:i+200] for i in range(0, len(miss), 200)]):
                    for i, r in res:
                        st[i] = r['status']
                        if r['status'] == 0: ru[i] = r['u']; rs[i] = r['s']
            K.G.clear(); del X, V, Kk
        out.update(ring_status=st, ring_u=ru, ring_s=rs); uM = np.where(st == 0, ru, z['uC']); out['uM'] = uM; out['uM_src'] = np.where(st == 0, 0, np.where(np.isfinite(z['uC']), 1, -1)).astype(np.int8)
        # 기준 위치(영상) : 표본점 원통 안 영상 점 평균, 그리고 창 안 점·시작 점
        lo, hi = S.min(0) - 12, S.max(0) + 12; Xa = np.load(fx, mmap_mode='r'); sel = np.flatnonzero(((np.asarray(Xa[:, 0]) >= lo[0]) & (np.asarray(Xa[:, 0]) <= hi[0]) & (np.asarray(Xa[:, 1]) >= lo[1]) & (np.asarray(Xa[:, 1]) <= hi[1])))
        Xs = np.asarray(Xa[sel], np.float64); oc = jr('cyl', Xs, np.c_[S, nr, rad, H, np.full(N, W_)]); ref = m3c2_position_points(oc[:, 0], oc[:, 1]); out['ref_pos'] = ref; out['img_n'] = oc[:, 0]
        cand_any = np.zeros(N, bool)
        for p in PRIORS:
            lm = np.flatnonzero(fin[p] & (P[p]['centre'] >= lo).all(1) & (P[p]['centre'] <= hi).all(1))
            hit = jr('comp', base[p][lm], np.c_[S, nr, np.full(N, 1e-6), H, np.full(N, np.cos(np.deg2rad(45.))), np.full(N, .125)], np.c_[P[p]['normal'][lm], P[p]['tangent1'][lm]])
            pi = np.where(hit[:, 1] >= 0, lm[np.maximum(hit[:, 1], 0).astype(np.int64)], -1); g = pi >= 0; trm = {k: np.where(g, P[p][k][np.maximum(pi, 0)], np.nan) for k in ['sigma_P', 'sigma_W', 'r_m']}
            d, L, res = m3c2(ref, m3c2_position_face(hit[:, 0]), uM, trm['sigma_P'], trm['sigma_W'], trm['r_m'])
            out.update({f'{p}_patch': pi, f'{p}_d': d, f'{p}_L': L, f'{p}_res': res, f'{p}_sigma_P': trm['sigma_P']}); cand = (res == DIFF_) | (res == CMP_NONE); out[f'{p}_cand'] = cand; cand_any |= cand
            rec[f'{p}_res'] = {M3C2_NAMES[k]: int((res == k).sum()) for k in M3C2_NAMES}
        loose = cand_any & (z['hag'] >= min(J['branch_b']['building_face']['sensitivity']['height_m'])) & (st == 0) & (rs <= max(J['branch_b']['building_face']['sensitivity']['flat_nmad_m']))
        i3 = np.flatnonzero(loose); nwin = np.full(N, np.nan); cwin = np.full(N, np.nan); call = np.full(N, np.nan); tpos = S.copy()
        if len(i3):
            _, pr = run_ids(fx, np.c_[S[i3], nr[i3], rad[i3], H[i3]], f'b3_{t}')
            xp = np.asarray(Xa[pr[:, 1]], np.float64); tt = np.einsum('ij,ij->i', xp - S[i3][pr[:, 0]], nr[i3][pr[:, 0]]); iw = np.abs(tt - ref[i3][pr[:, 0]]) <= W_
            vw = np.load(inp('image_point_view', tile=t), mmap_mode='r'); px = np.load(inp('image_point_pixel', tile=t), mmap_mode='r')
            R = fuse_flags(np.c_[np.asarray(vw[pr[:, 1]]).astype(np.int32), np.asarray(px[pr[:, 1]]).astype(np.int32)], f'b3_{t}'); cons = R[:, 0] == 1
            nwin[i3] = np.bincount(pr[:, 0], weights=iw, minlength=len(i3)); cwin[i3] = np.bincount(pr[:, 0], weights=iw & cons, minlength=len(i3)); call[i3] = np.bincount(pr[:, 0], weights=cons, minlength=len(i3))
            rec['starts'] = int(len(pr))
        out.update(n_win=nwin, cons_win=cwin, cons_all=call)
        # 목표 위치 = 표본점 ±0.15 m 안 영상 점 평균(발주문 2.3-4)
        out['target'] = S + np.nan_to_num(oc[:, 4])[:, None]*nr
        rec['seconds'] = round(T.s() - t0); savez(o_, **out); jprogress(f'덧붙임 1 갈래 나 {t}: {rec}'); print('B2', rec, flush=True)
if __name__ == '__main__': main()

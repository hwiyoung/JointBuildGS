"""묶음 차 길이 표 재료와 점검(참값 읽지 않음; 경우 코드는 표 나누기용):
 t28 다른 면까지 거리: LoD2 패치마다 사전 정보 면 위 자리(중심 + 높이 x 법선)에서 법선 축이 다른 면(같은 건물·이웃 건물 LoD2 패치 사각형, 같은 면 번호 제외)과 만나는 가장 가까운 거리, 벽은 바깥(+)·안쪽(−) 따로.
     지붕 아래 = 1 m 지면 모델까지 높이 / |n_z|(법선 방향 거리). 항공 LiDAR 는 지붕만이라 지면까지만(다른 면 빌림 필요 없음).
 기둥 안 점의 법선 거리 표본: 패치·신규 조각에서 무작위 2만 개씩(설정 3 기둥 안 점의 t) -> fig20 누적 곡선, 설정 2 ⊂ 1 ⊂ 3 점 단위 확인.
 같은 면 겹침: 무작위 영상 점 10만 개(S)가 설정 1 기둥에 몇 개 드는지(같은 면 패치 둘 이상, 패치와 신규 조각, 신규 조각 둘 이상).
-> /out/jr/column/reach_<prior>.npz, 표 차/checks_overlap.json. 사용: run.sh j25_reach.py"""
from jc_col import *
import g8_score as G8
TDc = TD/'차'; CD = JR/'column'
def main():
    T = Timer(); B = buildings(JS); Bf = buildings('full'); rng = np.random.default_rng(CC['seed'][0]); chk = dict(at=now(), scientific_verdict=None); D_ = dtm()
    PL = loadz(inp('patches', prior='LoD2'), ['centre', 'normal', 'tangent1', 'area', 'prior_height_m', 'building', 'surf', 'kind', 'tile', 'tiles'])
    finL = np.isin(PL['building'], list(Bf)) & np.isfinite(PL['prior_height_m']) & np.isfinite(PL['normal']).all(1)
    _, fid = np.unique(np.c_[np.unique(PL['building'], return_inverse=True)[1], PL['surf']], axis=0, return_inverse=True); fid = fid.ravel()
    posL = PL['centre'] + np.nan_to_num(PL['prior_height_m'])[:, None]*np.nan_to_num(PL['normal'])
    for prior in PRIORS:
        G = loadz(CD/f'judge_{prior}.npz'); idx = G['patch_index']; N = len(idx); out = dict(patch_index=idx)
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'area', 'prior_height_m', 'kind', 'building', 'tile', 'tiles']); kind = P['kind'][idx]; n = np.nan_to_num(P['normal'][idx])
        pos = P['centre'][idx] + np.nan_to_num(P['prior_height_m'][idx])[:, None]*n
        hag = pos[:, 2] - ground_at(pos[:, :2], D_); out['ground_along_normal'] = np.where(kind == 1, hag/np.maximum(np.abs(n[:, 2]), 1e-6), np.nan)
        if prior == 'LoD2':
            fm = np.flatnonzero(finL); attr = np.c_[PL['normal'][fm], PL['tangent1'][fm], np.where(np.isclose(PL['area'][fm], .0625), .125, np.sqrt(PL['area'][fm])/2), fid[fm]]
            o, _ = col(posL[fm], np.c_[pos, n, np.full(N, 60.), fid[idx]], mode='hit', attr=attr); out['other_out'] = o[:, 0]; out['other_in'] = -o[:, 1]
            print('HIT', prior, round(T.s()), flush=True)
        # 기둥 안 점 t 표본(설정 3 기둥 = 가장 긴 패치 밑면 기둥)
        base = patch_base(prior, P, idx, B); rad0 = np.where((kind == 2) & (prior == 'LoD2'), .125, .075); C_ = cores(P['centre'][idx], P['normal'][idx], base, rad0, kind)
        pick = np.sort(rng.choice(N, min(20000, N), replace=False)); tiles = list(P['tiles']); tl = P['tile'][idx][pick]; tv = []; sub = {'2⊂1': 0, '1⊂3': 0, 'pairs': 0}
        for ti in np.unique(tl):
            m = pick[tl == ti]; _, pr = col(inp('image_points', tile=tiles[ti]), C_[m], ids=True, member=True); X = np.load(inp('image_points', tile=tiles[ti]), mmap_mode='r')
            mk = pr[:, 2]; b1, b2, b3 = (mk & 4) > 0, (mk & 8) > 0, (mk & 16) > 0; sub['2⊂1'] += int((b2 & ~b1).sum()); sub['1⊂3'] += int((b1 & ~b3).sum()); sub['pairs'] += int(len(pr))
            w = b3; cc = C_[m][pr[w, 0]]; tt = np.einsum('ij,ij->i', np.asarray(X[pr[w, 1]], np.float64) - cc[:, :3], cc[:, 3:6]); tv.append(np.c_[m[pr[w, 0]], tt])
        tv = np.concatenate(tv); out['sample_t_patch'] = tv[:, 1]; out['sample_t_owner'] = tv[:, 0].astype(np.int64); chk.setdefault('subset_points', {})[PN[prior]] = sub
        # 같은 면 겹침: 무작위 영상 점 10만 개(범위 패치가 있는 구역의 점에서 구역 점 수 비례)
        tt_ = np.unique(P['tile'][idx]); cnt = np.array([np.load(inp('image_points', tile=tiles[t]), mmap_mode='r').shape[0] for t in tt_]); k = rng.multinomial(CC['random_image_points'][0], cnt/cnt.sum())
        dup = dict(points=0, same_face_patches=0, patch_and_new=0, new_and_new=0, in_any=0)
        NS = loadz(CD/f'newstate_{prior}.npz'); fin1 = NS['state|설정 1'] == 4; Sn = NS['xyz'][fin1]; nn_ = NS['normal'][fin1]; kn = NS['kind'][fin1]
        Cn = np.c_[Sn, nn_, perp_t1(nn_), np.ones(len(Sn)), np.full(len(Sn), .125), np.full(len(Sn), .125), np.where(kn == 1, .075, .125), lengths(kn)]
        face = fid[idx] if prior == 'LoD2' else np.unique(P['building'][idx], return_inverse=True)[1].ravel()*0 + np.arange(N)   # 항공 LiDAR: 면 번호 없음 -> 패치마다 따로(같은 면 판정은 법선 각 10° 안)
        for t, kk in zip(tt_, k):
            if kk == 0: continue
            X = np.load(inp('image_points', tile=tiles[t]), mmap_mode='r'); r = np.sort(rng.choice(X.shape[0], kk, replace=False)); Xr = np.asarray(X[r], np.float64); lo, hi = Xr.min(0) - 25, Xr.max(0) + 25
            mp = np.flatnonzero(((P['centre'][idx] >= lo) & (P['centre'][idx] <= hi)).all(1)); mn = np.flatnonzero(((Sn >= lo) & (Sn <= hi)).all(1))
            Call = np.r_[C_[mp], Cn[mn]]; _, pr = col(Xr, Call, ids=True, member=True); pr = pr[(pr[:, 2] & 4) > 0].astype(np.int64); isn = pr[:, 0] >= len(mp)
            gid = np.where(isn, -1 - pr[:, 0], face[mp[np.minimum(pr[:, 0], len(mp) - 1)]] if len(mp) else -1)
            nv = np.where(isn[:, None], Cn[mn[np.maximum(pr[:, 0] - len(mp), 0)]][:, 3:6] if len(mn) else 0, C_[mp[np.minimum(pr[:, 0], len(mp) - 1)]][:, 3:6] if len(mp) else 0)
            dup['points'] += int(kk); dup['in_any'] += int(len(np.unique(pr[:, 1])))
            o = np.lexsort((pr[:, 0], pr[:, 1])); pr, isn, gid, nv = pr[o], isn[o], gid[o], nv[o]; st = np.r_[0, np.flatnonzero(np.diff(pr[:, 1])) + 1, len(pr)]
            for a, b in zip(st[:-1], st[1:]):
                if b - a < 2: continue
                ip = ~isn[a:b]; g_ = gid[a:b]; v = nv[a:b]
                if prior == 'LoD2' and ip.sum() >= 2 and len(np.unique(g_[ip])) < ip.sum(): dup['same_face_patches'] += 1
                if prior == 'ALS' and ip.sum() >= 2:
                    vp = v[ip]; cs = vp @ vp.T; dup['same_face_patches'] += int((cs[np.triu_indices(len(vp), 1)] > np.cos(np.deg2rad(10))).any())
                if ip.any() and (~ip).any(): cs = v[ip] @ v[~ip].T; dup['patch_and_new'] += int((cs > np.cos(np.deg2rad(10))).any())
                if (~ip).sum() >= 2: vn = v[~ip]; cs = vn @ vn.T; dup['new_and_new'] += int((cs[np.triu_indices(len(vn), 1)] > np.cos(np.deg2rad(10))).any())
        chk.setdefault('overlap_random_points', {})[PN[prior]] = dup; print('DUP', prior, dup, round(T.s()), flush=True)
        # 신규 조각(설정 3 판단 조각)의 기둥 안 점 t 표본
        f3 = NS['state|설정 3'] == 4; S3 = NS['xyz'][f3]; n3 = NS['normal'][f3]; k3 = NS['kind'][f3]; pk = np.sort(rng.choice(len(S3), min(20000, len(S3)), replace=False)) if len(S3) else np.zeros(0, int)
        tn = []
        if len(pk):
            Cq = np.c_[S3[pk], n3[pk], perp_t1(n3[pk]), np.ones(len(pk)), np.full(len(pk), .125), np.full(len(pk), .125), np.where(k3[pk] == 1, .075, .125), lengths(k3[pk])]
            for t in sorted(set(T_ for T_ in TILES)):
                x0, x1, y0, y1 = tile_core(t); m = np.flatnonzero((Cq[:, 0] >= x0) & (Cq[:, 0] < x1) & (Cq[:, 1] >= y0) & (Cq[:, 1] < y1))
                if not len(m): continue
                X = np.load(WI/'points'/t/'mvs_a_xyz.npy', mmap_mode='r'); _, pr = col(WI/'points'/t/'mvs_a_xyz.npy', Cq[m], ids=True, member=True); w = (pr[:, 2] & 16) > 0; cc = Cq[m][pr[w, 0]]
                tn.append(np.c_[k3[pk][m[pr[w, 0]]], np.einsum('ij,ij->i', np.asarray(X[pr[w, 1]], np.float64) - cc[:, :3], cc[:, 3:6])])
        tn = np.concatenate(tn) if tn else np.zeros((0, 2)); out['sample_t_new'] = tn[:, 1]; out['sample_t_new_kind'] = tn[:, 0].astype(np.int8)
        savez(CD/f'reach_{prior}.npz', **out); print('REACH', prior, round(T.s()), flush=True)
    chk['seconds'] = T.s(); dump(TDc/'checks_overlap.json', chk); jprogress(f"묶음 차 길이 재료·겹침 점검 끝: {jsafe(chk)}")
if __name__ == '__main__':
    if all((CD/f'reach_{p}.npz').exists() for p in PRIORS) and (TDc/'checks_overlap.json').exists() and not os.environ.get('JR_FORCE'): print('REACH 이미 있음(사슬 앞에서 따로 돌림), 건너뜀'); sys.exit(0)
    main()

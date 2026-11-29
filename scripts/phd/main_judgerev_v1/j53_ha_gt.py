"""묶음 하(덧붙임 6) 참값을 다시 읽는 셈(채점·참값 분류·귀속에만; 판단은 다시 돌리지 않음). 151동, 설정 1 판단 판, 지역마다 참값 한 번 읽기(j5f 와 같은 지역·차례).
 (1) t47: 참값 '변화' 사전 정보 패치의 위·아래 = 사전 정보 면 가운데 법선 원통(반지름 0.125 m, 지붕 ±10·벽 ±5 m) 안 참값 점 법선 거리 평균의 부호(묶음 타 j42 와 같은 셈), 4점 미만 = 확인 불가.
 (2) t46: 판단 판 신규 조각의 틀린 목표 점(|거리| > 0.15 m, 잴 수 있음)의 부호 있는 거리 = 평가와 같은 jrtool acc(같은 원통·r_g·법선 조건)의 부호 있는 t(> 0 = 참값이 조각 법선 앞 = 조각이 참값보다 아래·안쪽). |t| = 저장 거리인지 확인.
 (3) t44: 솎은 참값 건물 점 가운데 영상 단독으로 덮이나(|거리| <= τ) 판단으로 덮이지 않는 점(τ 0.15·0.30 가운데 하나라도)마다, 영상 단독 판의 덮은 조각 = 평가와 같은 jrtool comp(같은 원통)의 조각 번호. |s| = 저장 거리인지 확인.
-> /out/jr_full/ha/parts/<사전 정보>__<지역>.npz. 사용: JR_STAGE=full [JR_SITES=i/k] run.sh j53_ha_gt.py"""
from jr_common import *
import j5_eval as J5
import j5f_eval as J5F
import j11_tables as J11
HA = CJ/'judgerev_v1_ha_v1.json'; assert json.loads((CJ/'judgerev_v1_ha_v1.lock.json').read_text())['config_sha256'] == sha(HA), 'ha v1 config changed after lock'
H = json.loads(HA.read_text()); TAUS = H['taus_m'][0]; JUD = '설정 1 판단'; IMG = '영상 단독'; HD = JR/'ha'; PT = HD/'parts'; PT.mkdir(parents=True, exist_ok=True)
SPLIT = os.environ.get('JR_SITES'); EV = J5F.EV; COS = J5.COS
def prep(prior, SB):
    """판마다 한 번: 지역 건물별로 쓸 것만."""
    pj = loadz(JR/'pieces'/f'{prior}__{JUD}.npz', ['c', 'n', 't1', 'kind', 'branch', 'building']); pi = loadz(JR/'pieces'/f'{prior}__{IMG}.npz', ['c', 'n', 't1', 'kind', 'building'])
    z = np.load(JR/'eval_v2'/f'{prior}__{JUD}.npz', mmap_mode='r'); br = np.asarray(z['t_branch']); rows = np.flatnonzero(br == 1); del br
    piece = np.asarray(z['t_piece'])[rows]; dist = np.asarray(z['t_dist'])[rows]; case = np.asarray(z['t_case'])[rows]; obs = np.load(J11.OD/f'10__{prior}__{JUD}.npz')['obs05'][rows]
    st = np.r_[True, piece[1:] != piece[:-1]]; first = np.flatnonzero(st); sub = np.arange(len(rows)) - np.repeat(first, np.diff(np.r_[first, len(rows)])); assert sub.max() == 24 and sub.min() == 0
    meas = obs & (case != 5) & np.isfinite(dist); wr = meas & (np.nan_to_num(dist, nan=np.inf) > TAUS[0])
    W = dict(row=rows[wr], piece=piece[wr], sub=sub[wr], dist=dist[wr])
    gi = np.asarray(np.load(JR/'eval_v2'/f'{prior}__{IMG}.npz', mmap_mode='r')['g_dist']); gj = np.asarray(z['g_dist']); keep = np.load(JR/'eval_v6'/'thin_10.npz')['keep_0050']; assert len(gi) == len(gj) == len(keep)
    di = np.nan_to_num(gi, nan=np.inf); dj = np.nan_to_num(gj, nan=np.inf); lost = keep & np.zeros(len(keep), bool)
    for tau in TAUS: lost |= keep & (di <= tau) & (dj > tau)
    G = loadz(JR/'column'/f'judge_{prior}.npz', ['patch_index']); Z = loadz(JR/f'judgeC_{prior}.npz', ['patch_index', 'answer']); idx = G['patch_index']
    P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'prior_height_m', 'kind', 'building']); ch = (Z['answer'] == 1) & np.isfinite(P['prior_height_m'][idx]) & np.isfinite(P['normal'][idx]).all(1)
    return dict(pj=pj, pi=pi, W=W, lost=lost, di=di, gi_raw=gi, ch=idx[ch], P=P)
def main():
    T = Timer(); SB, B = J5.sites_of_scope(); sites = list(SB); th = np.load(JR/'eval_v6'/'thin_10.npz'); tsite = th['site']; del th
    # 평가 파일의 참값 점 차례 = SB 차례의 지역 덩어리
    bounds = {}; o = 0
    for s_ in sites:
        n_ = int((tsite[o:] == s_).argmin()) if (tsite[o:] != s_).any() else len(tsite) - o; bounds[s_] = (o, o + n_); o += n_
    assert o == len(tsite), ('지역 덩어리 길이 다름', o, len(tsite))
    D = {p: prep(p, SB) for p in PRIORS}; print('PREP', {p: dict(wrong_new=len(D[p]['W']['row']), lost=int(D[p]['lost'].sum()), change=len(D[p]['ch'])) for p in PRIORS}, round(T.s()), flush=True)
    for si, site in enumerate(sites):
        if SPLIT and si % int(SPLIT.split('/')[1]) != int(SPLIT.split('/')[0]): continue
        if all((PT/f'{p}__{site}.npz').exists() for p in PRIORS): continue
        t0 = T.s(); blds = SB[site]; G = J5.gt_site(blds, B); Xg = G['xyz'].astype(np.float64); Ng = G['normal'].astype(np.float64); b = G['bpt']; Xb = Xg[b]; Nb = Ng[b]
        a0, a1 = bounds[site]; assert a1 - a0 == len(Xb), ('참값 점 수 다름', site, a1 - a0, len(Xb)); vv = J5F.v2_site(G)
        for p in PRIORS:
            d = D[p]; out = {}
            # (1) 변화 패치 부호
            P = d['P']; pi_ = d['ch'][np.isin(P['building'][d['ch']], blds)]
            if len(pi_):
                C = P['centre'][pi_] + P['prior_height_m'][pi_][:, None]*P['normal'][pi_]; kk = P['kind'][pi_]; lo, hi = C.min(0) - 12, C.max(0) + 12; gm = ((Xg >= lo) & (Xg <= hi)).all(1)
                oc = jr('cyl', Xg[gm], np.c_[C, P['normal'][pi_], np.full(len(pi_), .125), np.where(kk == 1, 10., 5.), np.full(len(pi_), .15)]); out.update(ch_patch=pi_, ch_n=oc[:, 0], ch_sign=np.where(oc[:, 0] >= 4, np.sign(oc[:, 1]), np.nan))
            # (2) 틀린 신규 목표 점의 부호 있는 거리
            W = d['W']; pj = d['pj']; wm = np.isin(pj['building'][W['piece']], blds)
            if wm.any():
                up, inv = np.unique(W['piece'][wm], return_inverse=True); pc = {k: pj[k][up] for k in ['c', 'n', 't1', 'kind']}; P_, owner = J5.expand(pc); q = inv*25 + W['sub'][wm]; Pq = P_[q]; kq = pc['kind'][inv]
                RG = np.where(kq == 2, vv['rg'][2], vv['rg'][1]); Hq = np.where(kq == 2, 5., 10.); lo, hi = Pq.min(0) - 12, Pq.max(0) + 12; gm = ((Xg >= lo) & (Xg <= hi)).all(1)
                a = jr('acc', Xg[gm], np.c_[Pq, pc['n'][inv], RG, Hq, np.full(len(Pq), -COS), np.full(len(Pq), .30), np.full(len(Pq), 5.), np.full(len(Pq), .125)], Ng[gm])
                out.update(w_row=W['row'][wm], w_t=a[:, 0], w_same=np.isclose(np.abs(a[:, 0]).astype(np.float32), W['dist'][wm], rtol=0, atol=1e-6))
            # (3) 잃은 참값 점의 영상 단독 덮은 조각
            lm = np.flatnonzero(d['lost'][a0:a1])
            if len(lm):
                pim = d['pi']; sel = np.flatnonzero(np.isin(pim['building'], blds)); Hb = np.where(Nb[lm][:, 2] > .5, 10., 5.)
                cp = jr('comp', pim['c'][sel], np.c_[Xb[lm], Nb[lm], np.full(len(lm), EV['completeness']['radius_m'][0]), Hb, np.full(len(lm), -COS), np.full(len(lm), .125)], np.c_[pim['n'][sel], pim['t1'][sel]])
                bi = cp[:, 1].astype(np.int64); gp = np.where(bi >= 0, sel[np.maximum(bi, 0)], -1)
                out.update(l_row=a0 + lm, l_piece=gp, l_s=cp[:, 0], l_same=np.isclose(np.abs(cp[:, 0]).astype(np.float32), d['gi_raw'][a0 + lm], rtol=0, atol=1e-6, equal_nan=True))
            np.savez(PT/f'{p}__{site}.npz', **out)
            print('SITE', p, site, {k: (int(v.sum()) if v.dtype == bool else len(v)) for k, v in out.items() if k.endswith(('_same', '_patch'))}, round(T.s() - t0), flush=True)
        del G, Xg, Ng, Xb, Nb
    jprogress(f"묶음 하 j53 참값 셈 {SPLIT or '전부'} 끝, {T.s():.0f} s"); print('J53-DONE', round(T.s()), flush=True)
if __name__ == '__main__': main()

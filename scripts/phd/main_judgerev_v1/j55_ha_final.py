"""묶음 하(덧붙임 6) t46·t44 표: j53 지역 부분(/out/jr_full/ha/parts)을 모아 셈. 151동, 설정 1 판단 판. 판단 규칙·값은 그대로.
 t46 신규 조각의 틀린 목표 점(τ 0.15 m) 넓이를 (가) 덧붙임 1 세 무리(j11 groups_of, 참값은 무리 가르기에만), (나) 참값 면보다 위/아래(j53 의 부호 있는 t: t < 0 = 위·바깥, t > 0 = 아래·안쪽), (다) 거리 구간으로 나눔.
 t44 솎은 참값 건물 점 가운데 영상 단독으로 덮이나 판단으로 덮이지 않는 점의 넓이를, 덮은 영상 단독 조각이 판단에서 빠진 단계로 나눔(처음 걸린 단계):
   새 면 조각(갈래 나): ⓐ 후보 아님 → ⓑ 높이 → ⓑ 평평함 → ⓑ 고리 점 수(상태 2) → ⓑ 고리 면 못 찾음·평면 맞춤 실패(상태 1·3) → ③ 최소 표본 → ③ 비율 → 그 밖(합치기 / 판단 조각 있음).
   사전 정보 패치의 영상 위치 조각(갈래 가): 판단 판정(설정 1 1+2+3단계)으로 ① 같다 / ② 사전 정보 / ③ 최소 표본 / ③ 비율 / 그 밖. 새 면 단계는 저장된 설정 1 상태(newstate)와 같은지 확인.
-> 표 /docs/full/tables/하/t44_wall_loss·t46_newface_wrong. 사용: JR_STAGE=full run.sh j55_ha_final.py [t46 t44]"""
from jr_common import *
import pandas as pd
from scipy.spatial import cKDTree
import j5_eval as J5
import j11_tables as J11
import j23_pieces as J23
HA = CJ/'judgerev_v1_ha_v1.json'; assert json.loads((CJ/'judgerev_v1_ha_v1.lock.json').read_text())['config_sha256'] == sha(HA), 'ha v1 config changed after lock'
H = json.loads(HA.read_text()); TAUS = H['taus_m'][0]; AT = H['target_point_area_m2'][0]; AG = H['truth_point_area_m2'][0]; BINS = H['t46_distance_bins_m'][0]
J = jcfg(); BF = J['branch_b']['building_face']; RT = J['addendum1']['step3_ratio'][0]
SUB = '하'; HD = JR/'ha'; PT = HD/'parts'; JUD = '설정 1 판단'; IMG = '영상 단독'; S1 = '설정 1'; GN = {0: '건물 아님', 1: '작은 면', 2: '실제 신축·증축'}
def parts(prior, keys):
    SB, _ = J5.sites_of_scope(); miss = [s for s in SB if not (PT/f'{prior}__{s}.npz').exists()]; assert not miss, ('j53 부분 없음', prior, miss[:5])
    out = {k: [] for k in keys}
    for s in SB:
        z = np.load(PT/f'{prior}__{s}.npz')
        for k in keys:
            if k in z.files: out[k].append(z[k])
    return {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in out.items()}
def groups_fast(pc, prior, B, hmax):
    """j11 groups_of 와 같은 정의·같은 값: 건물마다 구역을 이어 붙여 공 안 점 수를 세는 대신, 구역마다 한 번 읽어 그 구역을 쓰는 건물의 조각에 공 안 점 수를 더함(서로 다른 점 모음의 공 안 점 수는 더해짐)."""
    NF = J11.R3['new_face_groups']; Bf = buildings('full'); bl = np.array(sorted(Bf)); rr = NF['not_building']['radius_m'][0]; n = len(pc['c']); na = np.zeros(n); nbp = np.zeros(n); per = {}
    for b in np.unique(pc['building']):
        ids = np.flatnonzero(pc['building'] == b)
        for t in Bf[b]['tiles']: per.setdefault(t, []).append(ids)
    for t, L in per.items():
        if not (JR/'gt'/f'{t}.npz').exists(): continue
        ids = np.concatenate(L); z = np.load(JR/'gt'/f'{t}.npz'); X = z['xyz'].astype(np.float64); bn = z['bidx']; bpt = (z['hag'] >= 2.5) & (z['resid'] <= .10) & (bn >= 0) & np.isin(bl[np.maximum(bn, 0)], list(Bf))
        na[ids] += cKDTree(X).query_ball_point(pc['c'][ids], rr, workers=24, return_length=True)
        if bpt.any(): nbp[ids] += cKDTree(X[bpt]).query_ball_point(pc['c'][ids], rr, workers=24, return_length=True)
        del X, z
    share = np.where(na > 0, nbp/np.maximum(na, 1), np.nan); out = np.full(n, 2, np.int8); out[np.nan_to_num(share, nan=0.) < NF['not_building']['building_share_lt'][0]] = 0
    P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'prior_height_m', 'building']); ok = np.isin(P['building'], list(B)) & np.isfinite(P['prior_height_m']) & np.isfinite(P['normal']).all(1)
    base = (P['centre'] + np.nan_to_num(P['prior_height_m'])[:, None]*np.nan_to_num(P['normal']))[ok]; dh, _ = cKDTree(base[:, :2]).query(pc['c'][:, :2], workers=24); res = {}
    for h in hmax:
        o = out.copy(); o[(o == 2) & (dh <= h)] = 1; res[h] = o
    return res, share, dh
def t46(chk):
    rows = []; Bsc = buildings(JS); H0 = J11.R3['new_face_groups']['small_face']['horizontal_m'][0]
    for prior in PRIORS:
        W = parts(prior, ['w_row', 'w_t', 'w_same']); z = np.load(JR/'eval_v2'/f'{prior}__{JUD}.npz', mmap_mode='r'); r = W['w_row'].astype(np.int64)
        piece = np.asarray(z['t_piece'])[r]; dist = np.asarray(z['t_dist'])[r].astype(np.float64); pj = loadz(JR/'pieces'/f'{prior}__{JUD}.npz', ['c', 'building', 'kind', 'branch']); assert (pj['branch'][piece] == 1).all()
        br = np.asarray(z['t_branch']) == 1; obs = np.load(J11.OD/f'10__{prior}__{JUD}.npz')['obs05']; cs = np.asarray(z['t_case']); dd = np.asarray(z['t_dist']); kn = np.asarray(z['t_kind'])
        meas_new = br & obs & (cs != 5) & np.isfinite(dd); del obs, cs
        up, inv = np.unique(piece, return_inverse=True); pcg = {'c': pj['c'][up], 'building': pj['building'][up]}; g, share, dh = groups_fast(pcg, prior, Bsc, [H0])
        if prior == PRIORS[0]:   # 같은 값 확인: 건물 셋(무작위)의 조각을 j11 groups_of 로도 셈
            b3 = np.random.default_rng(0).choice(np.unique(pcg['building']), 3, replace=False); rs = np.flatnonzero(np.isin(pcg['building'], b3)); g2, s2, _ = J11.groups_of({k: v[rs] for k, v in pcg.items()}, prior, Bsc, [H0]); chk.setdefault('t46', {})['groups_fast_equals_groups_of_sample'] = dict(buildings=b3.tolist(), n=int(len(rs)), group_equal=bool(np.array_equal(g2[H0], g[H0][rs])), share_equal=bool(np.allclose(s2, share[rs], equal_nan=True)))
        grp = g[H0][inv]; kind = pj['kind'][piece]
        chk.setdefault('t46', {})[PN[prior]] = dict(wrong_points=int(len(r)), signed_equals_stored=int(W['w_same'].sum()), new_wrong_pieces=int(len(up)))
        for sn, km in [('지붕', kind == 1), ('벽', kind == 2), ('모두', np.ones(len(kind), bool))]:
            kk = {'지붕': 1, '벽': 2}.get(sn); mn = meas_new & ((kn == kk) if kk else True); new_m = mn.sum()*AT; wr = km.sum()*AT
            base = dict(prior=PN[prior], surface=sn, new_measurable_m2=new_m, wrong_m2=wr, wrong_pct=100*wr/new_m if new_m else np.nan)
            for gi, gn in GN.items(): rows.append(dict(base, axis='(가) 무리', part=gn, area_m2=(km & (grp == gi)).sum()*AT, pct_of_wrong=100*(km & (grp == gi)).sum()*AT/wr if wr else np.nan))
            t = W['w_t']
            for part, m in [('위·바깥(조각이 참값 면 앞)', t < 0), ('아래·안쪽(조각이 참값 면 뒤)', t > 0), ('확인 불가', ~np.isfinite(t))]: rows.append(dict(base, axis='(나) 위·아래', part=part, area_m2=(km & m).sum()*AT, pct_of_wrong=100*(km & m).sum()*AT/wr if wr else np.nan))
            edges = BINS + [np.inf]
            for lo, hi in zip(edges[:-1], edges[1:]):
                m = (dist > lo) & (dist <= hi); nm = f'{lo:.2f}–{hi:.2f} m' if np.isfinite(hi) else f'{lo:.0f} m 넘음'; rows.append(dict(base, axis='(다) 거리', part=nm, area_m2=(km & m).sum()*AT, pct_of_wrong=100*(km & m).sum()*AT/wr if wr else np.nan))
            for gi, gn in GN.items():
                for part, m in [('위·바깥', t < 0), ('아래·안쪽', t > 0)]: rows.append(dict(base, axis='(가)x(나)', part=f'{gn} · {part}', area_m2=(km & (grp == gi) & m).sum()*AT, pct_of_wrong=100*(km & (grp == gi) & m).sum()*AT/wr if wr else np.nan))
        del z
    write(SUB, 't46_newface_wrong', pd.DataFrame(rows), '판단 판(설정 1) 신규 조각의 틀린 목표 점(잴 수 있음, |거리| > 0.15 m) 넓이(점 x 1/400 m²). (가) 덧붙임 1 세 무리(건물 아님 = 1 m 안 참값 점 가운데 건물 점 < 절반 → 작은 면 = 가장 가까운 사전 정보 패치까지 수평 <= 1.0 m → 실제 신축·증축; 조각 단위). '
          '(나) 평가와 같은 원통에서 가장 가까운 참값 점의 부호 있는 법선 거리: 조각이 참값 면보다 법선 앞(지붕 = 위, 벽 = 바깥) / 뒤(아래·안쪽). (다) |거리| 구간. pct_of_wrong = 틀린 넓이 대비, wrong_pct = 잴 수 있는 신규 넓이 대비')
def stages_new(prior):
    """새 면 표본점의 설정 1 단계(처음 걸린 단계) — j23 과 같은 조건·같은 차례."""
    Bsc = dict(buildings(JS)); S = J23.newfaces(prior, Bsc); ns = len(S['xyz']); st = np.load(JR/'column'/f'newstate_{prior}.npz'); assert np.array_equal(st['xyz'], S['xyz'])
    cand = S[f'{S1}|{prior}_cand']; nw = S[f'{S1}|n_win']; frac = np.where(nw >= 4, S[f'{S1}|cons_win']/np.maximum(nw, 1), np.nan); rs = S['ring_status']
    lab = np.full(ns, 'ⓐ 후보 아님', object)
    c1 = cand & (S['hag'] < BF['height_m'][0]); c2 = cand & ~c1 & (rs == 0) & (S['ring_s'] > BF['flat_nmad_m'][0]); c3 = cand & ~c1 & ~c2 & (rs == 2); c4 = cand & ~c1 & ~c2 & ~c3 & (rs != 0)
    pb = cand & ~c1 & ~c2 & ~c3 & ~c4; c5 = pb & ~(nw >= 4); c6 = pb & (nw >= 4) & ~(np.nan_to_num(frac) > RT); p3 = pb & ~c5 & ~c6
    for m, nm in [(c1, 'ⓑ 높이'), (c2, 'ⓑ 평평함'), (c3, 'ⓑ 고리 점 수'), (c4, 'ⓑ 고리 면 못 찾음·평면 맞춤 실패'), (c5, '③ 최소 표본'), (c6, '③ 비율')]: lab[m] = nm
    s1 = st[f'state|{S1}']; lab[p3 & (s1 == 3)] = '그 밖: 합치기'; lab[p3 & (s1 == 4)] = '그 밖: 판단 조각 있음'
    same = dict(state0_eq_not_cand=bool(np.array_equal(s1 == 0, ~cand)), state1_eq_b_fail=bool(np.array_equal(s1 == 1, cand & ~pb)), state2_eq_step3_fail=bool(np.array_equal(s1 == 2, c5 | c6)), state34_eq_step3_pass=bool(np.array_equal(s1 >= 3, p3)))
    return lab, S, same
def t44(chk):
    rows = []; chk44 = {}
    for prior in PRIORS:
        L = parts(prior, ['l_row', 'l_piece', 'l_s', 'l_same']); zi = np.load(JR/'eval_v2'/f'{prior}__{IMG}.npz', mmap_mode='r'); zj = np.load(JR/'eval_v2'/f'{prior}__{JUD}.npz', mmap_mode='r')
        gk = np.asarray(zi['g_kind']); di = np.nan_to_num(np.asarray(zi['g_dist']), nan=np.inf); dj = np.nan_to_num(np.asarray(zj['g_dist']), nan=np.inf); keep = np.load(JR/'eval_v6'/'thin_10.npz')['keep_0050']
        pim = loadz(JR/'pieces'/f'{prior}__{IMG}.npz', ['c', 'branch', 'patch', 'kind']); lab_new, S, same = stages_new(prior)
        # 영상 단독 새 면 조각 -> 새 면 표본점(목표 위치가 같은 점; 설정 0 목표 = 영상 단독 조각 위치)
        nb = np.flatnonzero(pim['branch'] == 1); dq, jq = cKDTree(S[f'설정 0|target']).query(pim['c'][nb], workers=24); smp = np.full(len(pim['c']), -1, np.int64); smp[nb] = jq
        chk44[PN[prior]] = dict(new_piece_match_max_m=float(dq.max()) if len(dq) else None, stage_same_as_newstate=same, lost_points=int(len(L['l_row'])), cover_dist_equals_stored=int(L['l_same'].sum()), cover_piece_found=int((L['l_piece'] >= 0).sum()))
        Gj = np.load(JR/'column'/f'judge_{prior}.npz'); idx = Gj['patch_index']; pos = -np.ones(int(idx.max()) + 1, np.int64); pos[idx] = np.arange(len(idx)); Jj = Gj[f'{S1}|J|1+2+3단계']; r1 = Gj[f'{S1}|r1']; r3 = Gj[f'{S1}|r3']; del Gj
        lp = L['l_piece']; lab = np.full(len(lp), '덮은 조각 못 찾음', object); br = np.where(lp >= 0, pim['branch'][np.maximum(lp, 0)], -1)
        m1 = br == 1; lab[m1] = lab_new[smp[lp[m1]]]
        m0 = np.flatnonzero(br == 0); pq = pim['patch'][lp[m0]]; pp = np.where(pq <= idx.max(), pos[np.minimum(pq, idx.max())], -1); jj = np.where(pp >= 0, Jj[np.maximum(pp, 0)], -9); rr3 = np.where(pp >= 0, r3[np.maximum(pp, 0)], -9)
        l0 = np.full(len(m0), '사전 정보 패치: 그 밖', object); l0[jj == 0] = '사전 정보 패치: ① 같다(두 자료 섞은 높이)'; l0[jj == 2] = '사전 정보 패치: ② 사전 정보(미관측)'; l0[(jj == 3) & (rr3 == -1)] = '사전 정보 패치: ③ 최소 표본'; l0[(jj == 3) & (rr3 == 0)] = '사전 정보 패치: ③ 비율'; l0[jj == 1] = '사전 정보 패치: 그 밖(판단도 영상 위치)'
        lab[m0] = l0; row = L['l_row'].astype(np.int64)
        for tau in TAUS:
            lt = (di[row] <= tau) & (dj[row] > tau)
            for sn, kk in [('벽', 2), ('지붕', 1)]:
                allk = keep & (gk == kk); cov_i = allk & (di <= tau); cov_j = allk & (dj <= tau); m = lt & (gk[row] == kk); tot = m.sum()
                base = dict(prior=PN[prior], surface=sn, tau=tau, truth_m2=allk.sum()*AG, image_cover_pct=100*cov_i.sum()/max(allk.sum(), 1), judgment_cover_pct=100*cov_j.sum()/max(allk.sum(), 1), lost_m2=tot*AG, lost_pct_of_truth=100*tot/max(allk.sum(), 1))
                for nm in pd.unique(lab[m]) if tot else []:
                    a = (m & (lab == nm)).sum(); rows.append(dict(base, stage=nm, area_m2=a*AG, pct_of_lost=100*a/tot))
                if not tot: rows.append(dict(base, stage='-', area_m2=0., pct_of_lost=np.nan))
        del zi, zj
    order = ['ⓐ 후보 아님', 'ⓑ 높이', 'ⓑ 평평함', 'ⓑ 고리 점 수', 'ⓑ 고리 면 못 찾음·평면 맞춤 실패', '③ 최소 표본', '③ 비율', '그 밖: 합치기', '그 밖: 판단 조각 있음']
    d = pd.DataFrame(rows); d['ord'] = d.stage.map(lambda s: order.index(s) if s in order else 20 + int(s.startswith('사전 정보')) + (5 if s.startswith('덮은') else 0)); d = d.sort_values(['prior', 'surface', 'tau', 'ord'], ascending=[True, False, True, True], kind='stable').drop(columns='ord')
    chk['t44'] = chk44
    write(SUB, 't44_wall_loss', d, '판단 판(설정 1). 솎은 참값 건물 점 가운데 영상 단독으로 덮이나(|거리| <= τ) 판단으로 덮이지 않는 점의 넓이(점 x 0.0025 m²)를, 그 자리를 덮은 영상 단독 조각(평가와 같은 완전성 원통에서 |거리| 최소인 조각)이 판단에서 빠진 단계로 나눔. '
          '새 면 조각 = 처음 걸린 단계(ⓐ → ⓑ 높이 → ⓑ 평평함 → ⓑ 고리 점 수 → ⓑ 고리 면 못 찾음·평면 맞춤 실패 → ③ 최소 표본 → ③ 비율 → 그 밖), 사전 정보 패치의 영상 위치 조각 = 그 패치의 판단 판정. 벽이 본, 지붕은 비교용. image/judgment_cover_pct = 영상 단독·판단 완전성(그 면)')
def main():
    T = Timer(); which = sys.argv[1:] or ['t46', 't44']; f = TD/SUB/'checks_ha.json'; chk = json.loads(f.read_text()) if f.exists() else dict(at=now(), scientific_verdict=None)
    for w in which:
        t0 = T.s(); (t46 if w == 't46' else t44)(chk); chk.setdefault('seconds', {})[w] = round(T.s() - t0); dump(f, chk); jprogress(f'묶음 하 {w} 끝, {T.s() - t0:.0f} s'); print('DONE', w, round(T.s() - t0), flush=True)
    print(json.dumps(jsafe({k: chk.get(k) for k in which}), ensure_ascii=False)[:3000])
if __name__ == '__main__': main()

"""묶음 차 조각(참값 읽지 않음): 설정마다 네 판(1단계, 1+2단계, 1+2+3단계, 판단)의 목표 조각. 조각 = j4 ga()·piecesB()·merge()·dedupe() 와 같은 식.
 판단 = 1+2+3단계 + 신규 조각(ⓐ 후보 & 땅 위 2.5 m & 고리 있음 & 흩어짐 ≤ 0.15 & ③ 창 점 4개 이상·비율 > 0.5, 같은 면 사전 정보 조각과 겹치면 뺌).
 설정 0 은 다시 만들어 저장된 묶음 아·자 조각(1단계, 1+2단계, 판 4 + C(③ 새), 새 판)과 같은지 확인만 하고, 채점은 저장 판을 쓴다.
-> /out/jr/pieces/<prior>__<설정> <판>.npz (설정 1-원·1·2·3), /out/jr/column/newstate_<prior>.npz, 점검 /docs/tables/차/checks_pieces.json. 사용: run.sh j23_pieces.py"""
from jc_col import *
from scipy.spatial import cKDTree
import j4_targets as J4T
J = jcfg(); BF = J['branch_b']['building_face']; RT = J['addendum1']['step3_ratio'][0]; PD = JR/'pieces'; CD = JR/'column'; TDc = TD/'차'
STAGES = ['1단계', '1+2단계', '1+2+3단계', '판단']; OLD = {'1단계': '1단계', '1+2단계': '1+2단계', '1+2+3단계': '판 4 + C(③ 새)', '판단': '새 판'}
def plan_name(s, st): return OLD[st] if s == '설정 0' else f'{s} {st}'
def newfaces(prior, Bsc):
    parts = []
    for f in sorted((CD/'newface').glob('*.npz'), key=lambda f: (f.stem.endswith('_add'), f.stem)):   # j4 와 같은 차례(10동 구역, 다음 더한 건물 구역) -> 중복 빼기에서 남는 조각이 같음
        z = loadz(f); bn = np.array([str(x) for x in z['buildings']])[z['bidx']]; keep = np.isin(bn, list(Bsc))
        if not keep.any(): continue
        q = {k: v[keep] for k, v in z.items() if k not in ('buildings',) and (k.split('|')[-1].split('_')[0] not in PRIORS or k.split('|')[-1].startswith(prior + '_'))}; q['building'] = bn[keep]; parts.append(q)
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
def main():
    T = Timer(); B = buildings(JS); Bf = buildings('full'); Bsc = dict(B); Bsc.update({b: Bf[b] for b in json.loads((JR/'cases_added.json').read_text())['added']}); chk = dict(at=now(), scientific_verdict=None)
    for prior in PRIORS:
        Z = loadz(JR/f'judgeC_{prior}.npz'); G = loadz(CD/f'judge_{prior}.npz'); idx = Z['patch_index']; assert np.array_equal(G['patch_index'], idx)
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m', 'kind', 'building', 'place'])
        ph = P['prior_height_m'][idx]; nrm = P['normal'][idx]; good = np.isfinite(ph) & np.isfinite(nrm).all(1); cen = P['centre'][idx]; t1 = P['tangent1'][idx]; kind = P['kind'][idx]; bld = P['building'][idx]; place = P['place'][idx]; sP = Z['sP']
        S = newfaces(prior, Bsc); ns = len(S['xyz']); psel = np.flatnonzero(np.isin(P['building'], list(Bsc))); _, pj = cKDTree(P['centre'][psel]).query(S['xyz'], distance_upper_bound=1.0)
        splace = np.where(pj < len(psel), P['place'][psel[np.minimum(pj, len(psel)-1)]], -1).astype(np.int8); flatok = S['ring_status'] == 0; state = {}
        for s in SETS:
            uM = G[f'{s}|uM']; src = G[f'{s}|uM_src']; sig2 = lambda j4: np.where(j4 == 0, sP*uM/np.sqrt(sP**2 + uM**2), np.where(j4 == 1, uM, sP))
            def ga(hT, j4, tau):
                m = good & np.isfinite(hT); return dict(c=(cen + (ph + np.nan_to_num(hT))[:, None]*nrm)[m], n=nrm[m], t1=t1[m], judg=j4[m].astype(np.int8), tau=tau[m], sigma=sig2(j4)[m], case=Z['answer'][m].astype(np.int16), place=place[m].astype(np.int8),
                                                        building=bld[m], kind=kind[m], branch=np.zeros(m.sum(), np.int8), patch=idx[m], uM_src=src[m])
            GA = {st: ga(G[f'{s}|hT|{st}'], G[f'{s}|J|{st}'], G[f'{s}|tau|{st}']) for st in STAGES[:3]}
            cand = S[f'{s}|{prior}_cand']; nw = S[f'{s}|n_win']; frac = np.where(nw >= 4, S[f'{s}|cons_win']/np.maximum(nw, 1), np.nan)
            pb = cand & (S['hag'] >= BF['height_m'][0]) & flatok & (S['ring_s'] <= BF['flat_nmad_m'][0]); p3 = pb & (nw >= 4) & (np.nan_to_num(frac) > RT)
            tg = S[f'{s}|target']; drop = np.zeros(ns, bool); drop[p3] = J4T.merge(GA['1+2+3단계'], tg[p3]); fin_ = p3 & ~drop
            NB = dict(c=tg[fin_], n=S['normal'][fin_], t1=J4T.perp_t1(S['normal'][fin_]), judg=np.full(fin_.sum(), 4, np.int8), tau=np.full(fin_.sum(), tauI()), sigma=S[f'{s}|uM'][fin_], case=np.full(fin_.sum(), 10, np.int16),
                      place=splace[fin_], building=S['building'][fin_], kind=S['kind'][fin_], branch=np.ones(fin_.sum(), np.int8), patch=np.full(fin_.sum(), -1), uM_src=S[f'{s}|uM_src'][fin_])
            GA['판단'] = {k: np.concatenate([GA['1+2+3단계'][k], NB[k]]) for k in NB}
            stt = np.zeros(ns, np.int8); stt[cand] = 1; stt[pb] = 2; stt[p3] = 3; stt[fin_] = 4; state[s] = stt
            for st in STAGES:
                pcs = GA[st]; k = J4T.dedupe(pcs['c']); pcs = {kk: v[k] for kk, v in pcs.items()}; nm = plan_name(s, st)
                if s == '설정 0':
                    old = loadz(PD/f'{prior}__{nm}.npz'); chk.setdefault('setting0_rebuild_equal', {})[f'{PN[prior]} {st}'] = bool(set(old) == set(pcs) and all(pcs[kk].shape == old[kk].shape and (np.allclose(pcs[kk], old[kk], rtol=0, atol=1e-12, equal_nan=True) if pcs[kk].dtype.kind == 'f' else np.array_equal(pcs[kk], old[kk])) for kk in old))   # 실수 = 1e-12 m 안(반올림)
                else: savez(PD/f'{prior}__{nm}.npz', **pcs)
                chk.setdefault('pieces', {})[f'{PN[prior]} {nm}'] = int(len(pcs['c']))
            print('PCS', prior, s, round(T.s()), flush=True)
        savez(CD/f'newstate_{prior}.npz', xyz=S['xyz'], normal=S['normal'], kind=S['kind'], building=S['building'], hag=S['hag'], **{f'state|{s}': v for s, v in state.items()}, **{f'target|{s}': S[f'{s}|target'] for s in SETS})
    chk['seconds'] = T.s(); dump(TDc/'checks_pieces.json', chk); jprogress(f"묶음 차 조각 끝: 설정 0 다시 만든 조각 = 저장 {jsafe(chk['setting0_rebuild_equal'])}, {T.s():.0f} s"); print(json.dumps(jsafe(chk), ensure_ascii=False))
if __name__ == '__main__': main()

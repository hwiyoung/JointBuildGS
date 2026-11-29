"""묶음 타-2(덧붙임 5 빠진 것): ⓑ (나) 고리 상태의 점 수 문턱(안쪽 5·고리 20)을 2/3, 4/3, 2배로 바꾼 판단 판 목표 조각(참값 읽지 않음). j44 와 같은 조립, 바뀐 것은 ⓑ의 고리 상태뿐.
 고리 상태 = j47(sens/ring2) 의 가장 느슨한 문턱 결과에서 문턱마다 낸 값, 흩어짐 s 도 그 결과(본값 표본점은 저장값과 같음 확인됨). ⓐ(u_M)·높이·흩어짐 문턱·③·사전 정보 갈래는 그대로.
 창 점 = sens/newwin2. 본값(5, 20)으로 다시 만든 판 = 저장된 설정 1 판인지 확인.
-> /out/jr/pieces/<prior>__민감도 고리 <배율> 판단.npz, /out/jr/sens/ring2/newstate_<prior>.npz, 표 타-2/t35_sens_stages_v7, 점검 타-2/checks_sens_pieces_v7.json. 사용: run.sh j49_ring_pieces.py"""
from jc_col import *
import j47_ring_counts as J47
import pandas as pd
from scipy.spatial import cKDTree
import j4_targets as J4T
SV = json.loads((CJ/'judgerev_v1_sens_v1.json').read_text()); assert sha(CJ/'judgerev_v1_sens_v1.json') == json.loads((CJ/'judgerev_v1_sens_v1.lock.json').read_text())['config_sha256']
J = jcfg(); BF = J['branch_b']['building_face']; A1 = J['addendum1']; PD = JR/'pieces'; CD = JR/'column'; SD = JR/'sens'; TDt = TD/'타-2'; S1 = '설정 1'
BASE = dict(h=BF['height_m'][0], f=BF['flat_nmad_m'][0], r=A1['step3_ratio'][0], k=A1['step3_min_points'][0])
LAB = ['×0.67', '×1.33', '×2']; VARS = [('본값', dict(BASE, ring=(5, 20)))] + [(f'고리 {l}', dict(BASE, ring=tuple(v))) for l, v in zip(LAB, J47.VR)]   # 2/3·4/3 배(이름에 '/' 를 쓰면 경로가 됨)
def is3(name): return name.startswith(('비율', '최소'))
def newfaces(prior, Bsc):
    parts = []
    for f in sorted((CD/'newface').glob('*.npz'), key=lambda f: (f.stem.endswith('_add'), f.stem)):
        z = np.load(f); w = np.load(SD/'newwin2'/f.name); r2 = np.load(SD/'ring2'/f.name); sl = r2['sel']; rs2 = z['ring_s'].copy(); rs2[sl] = r2['s']; bn = np.array([str(x) for x in z['buildings']])[z['bidx']]; keep = np.isin(bn, list(Bsc))
        if not keep.any(): continue
        q = dict(xyz=z['xyz'], normal=z['normal'], kind=z['kind'], hag=z['hag'], ring_status=z['ring_status'], ring_s=z['ring_s'], cand=z[f'{S1}|{prior}_cand'], target=z[f'{S1}|target'], uM=z[f'{S1}|uM'], uM_src=z[f'{S1}|uM_src'],
                 nw_old=z[f'{S1}|n_win'], cw_old=z[f'{S1}|cons_win'], nw=w['n_win'], cw=w['cons_win'], rs2=rs2)
        for nm_, v_ in VARS:
            st_ = z['ring_status'].copy(); st_[sl] = J47.derive(r2['raw'], r2['n_inner_all'], r2['ring_level'], r2['ring_found'], *v_['ring']); q[f'rst|{nm_}'] = st_
        q = {k: v[keep] for k, v in q.items()}; q['building'] = bn[keep]; q['added'] = np.full(keep.sum(), f.stem.endswith('_add')); parts.append(q)
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
def main():
    T = Timer(); B = buildings(JS); Bf = buildings('full'); Bsc = dict(B); Bsc.update({b: Bf[b] for b in json.loads((JR/'cases_added.json').read_text())['added']}); chk = dict(at=now(), scientific_verdict=None, variants=[v[0] for v in VARS]); rows = []
    for prior in PRIORS:
        Z = loadz(JR/f'judgeC_{prior}.npz'); G = loadz(CD/f'judge_{prior}.npz'); idx = Z['patch_index']; assert np.array_equal(G['patch_index'], idx)
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m', 'kind', 'building', 'place'])
        ph = P['prior_height_m'][idx]; nrm = P['normal'][idx]; good = np.isfinite(ph) & np.isfinite(nrm).all(1); cen = P['centre'][idx]; t1 = P['tangent1'][idx]; kind = P['kind'][idx]; bld = P['building'][idx]; place = P['place'][idx]; sP = Z['sP']
        uM = G[f'{S1}|uM']; src = G[f'{S1}|uM_src']; hb = G[f'{S1}|hb']; r1 = G[f'{S1}|r1']; route1 = G[f'{S1}|route1']; route2 = G[f'{S1}|route2']; go3 = route1 | route2; nwin = G[f'{S1}|n_win']; cwin = G[f'{S1}|cons_win']
        tP = np.array([tauP(prior, k) for k in kind]); tI = tauI(); sig2 = lambda j4: np.where(j4 == 0, sP*uM/np.sqrt(sP**2 + uM**2), np.where(j4 == 1, uM, sP))
        import judge_lib as JL
        def ga(hT, j4, tau):
            m = good & np.isfinite(hT); return dict(c=(cen + (ph + np.nan_to_num(hT))[:, None]*nrm)[m], n=nrm[m], t1=t1[m], judg=j4[m].astype(np.int8), tau=tau[m], sigma=sig2(j4)[m], case=Z['answer'][m].astype(np.int16), place=place[m].astype(np.int8),
                                                    building=bld[m], kind=kind[m], branch=np.zeros(m.sum(), np.int8), patch=idx[m], uM_src=src[m])
        def plan123(r, k):
            r3 = step3_new(nwin, cwin, r, k); j = np.full(len(idx), 2, np.int8); hT = np.zeros(len(idx)); tau = tP.copy()
            sm = r1 == JL.SAME; j[sm] = 0; hT[sm] = (hb*sP**2/(sP**2 + uM**2))[sm]; tau[sm] = np.maximum(tP, tI)[sm]
            im = go3 & (r3 == 1); pr_ = go3 & (r3 != 1); j[im] = 1; hT[im] = hb[im]; tau[im] = tI; j[pr_] = 3; hT[pr_] = 0.; tau[pr_] = tP[pr_]; return j, hT, tau, r3
        j0, h0, ta0, _ = plan123(BASE['r'], BASE['k'])
        chk.setdefault('prior_branch_base_equals_설정1', {})[PN[prior]] = bool(np.array_equal(j0, G[f'{S1}|J|1+2+3단계']) and np.allclose(h0, G[f'{S1}|hT|1+2+3단계'], rtol=0, atol=1e-12, equal_nan=True) and np.array_equal(ta0, G[f'{S1}|tau|1+2+3단계']))
        S = newfaces(prior, Bsc); ns = len(S['xyz']); psel = np.flatnonzero(np.isin(P['building'], list(Bsc))); _, pj = cKDTree(P['centre'][psel]).query(S['xyz'], distance_upper_bound=1.0)
        splace = np.where(pj < len(psel), P['place'][psel[np.minimum(pj, len(psel)-1)]], -1).astype(np.int8); flatok = S['ring_status'] == 0; ten = ~S['added']
        st_save = {}
        for name, v in VARS:
            j, hT, tau, r3 = plan123(v['r'], v['k']); GA = ga(hT, j, tau)
            pb = S['cand'] & (S['hag'] >= v['h']) & (S[f'rst|{name}'] == 0) & (S['rs2'] <= v['f']); s3 = step3_new(S['nw'], S['cw'], v['r'], v['k']); p3 = pb & (s3 == 1)
            assert not (pb & ~np.isfinite(S['nw'])).any(), ('창 점 없는 ⓑ 통과 표본점', name)
            drop = np.zeros(ns, bool); drop[p3] = J4T.merge(GA, S['target'][p3]); fin_ = p3 & ~drop
            NB = dict(c=S['target'][fin_], n=S['normal'][fin_], t1=J4T.perp_t1(S['normal'][fin_]), judg=np.full(fin_.sum(), 4, np.int8), tau=np.full(fin_.sum(), tI), sigma=S['uM'][fin_], case=np.full(fin_.sum(), 10, np.int16),
                      place=splace[fin_], building=S['building'][fin_], kind=S['kind'][fin_], branch=np.ones(fin_.sum(), np.int8), patch=np.full(fin_.sum(), -1), uM_src=S['uM_src'][fin_])
            plans = {'판단': {k: np.concatenate([GA[k], NB[k]]) for k in NB}}
            if is3(name) or name == '본값': plans['1+2+3단계'] = GA
            for st, pcs in plans.items():
                k = J4T.dedupe(pcs['c']); pcs = {kk: vv[k] for kk, vv in pcs.items()}
                if name == '본값':
                    old = loadz(PD/f'{prior}__{S1} {st}.npz'); chk.setdefault('base_equals_설정1_pieces', {})[f'{PN[prior]} {st}'] = bool(set(old) == set(pcs) and all(pcs[kk].shape == old[kk].shape and (np.allclose(pcs[kk], old[kk], rtol=0, atol=1e-12, equal_nan=True) if pcs[kk].dtype.kind == 'f' else np.array_equal(pcs[kk], old[kk])) for kk in old))
                else: savez(PD/f'{prior}__민감도 {name} {st}.npz', **pcs)
                chk.setdefault('pieces', {})[f'{PN[prior]} {name} {st}'] = int(len(pcs['c']))
            stt = np.zeros(ns, np.int8); stt[S['cand']] = 1; stt[pb] = 2; stt[p3] = 3; stt[fin_] = 4; st_save[name] = stt
            for sn, km in [('지붕', S['kind'] == 1), ('벽', S['kind'] == 2)]:
                for scn, sc in [('10동', ten), ('더한 두 동', ~ten)]:
                    q = km & sc; a = lambda m: float(m.sum())*.0625
                    rows.append(dict(prior=PN[prior], scope=scn, surface=sn, variant=name, cand_m2=a(q & S['cand']), b_pass_m2=a(q & pb), step3_cannot_count_m2=a(q & pb & (s3 == -1)), step3_pass_m2=a(q & p3), merged_drop_m2=a(q & p3 & drop), final_m2=a(q & fin_),
                                     prior_image_patches=int(((j == 1) & (kind == (1 if sn == '지붕' else 2))).sum()) if scn == '10동' else np.nan, prior_r3_fail_patches=int((go3 & (r3 != 1) & (kind == (1 if sn == '지붕' else 2))).sum()) if scn == '10동' else np.nan))
            print('VAR', prior, name, int(fin_.sum()), round(T.s()), flush=True)
        savez(SD/'ring2'/f'newstate_{prior}.npz', xyz=S['xyz'], target=S['target'], normal=S['normal'], kind=S['kind'], building=S['building'], **{f'state|{k}': v for k, v in st_save.items()})
    # ⓑ 값이 엄해질수록 ⓑ 통과 넓이가 줄거나 같은지
    d = pd.DataFrame(rows); mono = {}
    for (pr, sc, sn), g in d.groupby(['prior', 'scope', 'surface']):
        b = g.set_index('variant').b_pass_m2; mono[f'{pr}|{sc}|{sn}|고리'] = bool(b['고리 ×0.67'] >= b['본값'] >= b['고리 ×1.33'] >= b['고리 ×2'])
    chk['b_pass_monotone'] = mono; chk['b_pass_monotone_all'] = all(mono.values())
    write('타-2', 't35_sens_stages_v7', d, '변형마다 신규 면 단계 넓이(m², 표본점 x 0.0625): ⓐ 후보, ⓑ 통과, ③ 셀 수 없음(창 점 < 최소 표본), ③ 통과, 사전 정보 조각과 겹쳐 뺌, 최종. 사전 정보 갈래(10동): 영상 판정 패치 수, ③ 실패(사전 정보로 간) 패치 수')
    chk['seconds'] = T.s(); dump(TDt/'checks_sens_pieces_v7.json', chk); jprogress(f"묶음 타-2 고리 민감도 조각 끝: 본값 = 설정 1 {jsafe(chk['base_equals_설정1_pieces'])}, 사전 정보 갈래 본값 {chk['prior_branch_base_equals_설정1']}, ⓑ 단조 {chk['b_pass_monotone_all']}, {T.s():.0f} s"); print(json.dumps(jsafe(chk), ensure_ascii=False)[:3000])
if __name__ == '__main__': main()

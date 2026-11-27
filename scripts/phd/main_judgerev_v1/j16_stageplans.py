"""묶음 자 1절: 1단계·1+2단계 판의 목표 조각(참값 읽지 않음, 판단 다시 돌리지 않음).
판 4 + C(③ 새) = judgeD 'J4|새 기준(비율 > 0.5)' 에서 ③ 결과만 바꾼다: ③으로 간 패치(route1 = ① 다르다, route2 = ② → ③)를
  1+2단계: 모두 영상 위치(h_b, τ_I) — 앞 작업 판 2,  1단계: route1 은 영상 위치, route2 는 사전 정보 면(판정 2, 높이 0, τ_P) — 앞 작업 판 1.
조각 = j4_targets 의 ga()·finish() 와 같은 식. -> /out/jr/pieces/<prior>__1단계.npz, 1+2단계.npz, 표 자/t22_stage_changes(점검 6절 셋째). 사용: run.sh j16_stageplans.py"""
from jr_common import *
import pandas as pd
import j4_targets as J4T
A2 = json.loads((CJ/'judgerev_v1_add2_v4.json').read_text()); assert sha(CJ/'judgerev_v1_add2_v4.json') == json.loads((CJ/'judgerev_v1_add2_v4.lock.json').read_text())['config_sha256'], 'add2 config changed after lock'
PD = JR/'pieces'; VN = '새 기준(비율 > 0.5)'
def main():
    T = Timer(); rows = []; chk = dict(at=now(), scientific_verdict=None)
    for prior in PRIORS:
        Z = loadz(JR/f'judgeC_{prior}.npz'); D_ = loadz(JR/f'judgeD_{prior}.npz'); idx = Z['patch_index']; assert np.array_equal(D_['patch_index'], idx)
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m', 'kind', 'building', 'place'])
        ph = P['prior_height_m'][idx]; nrm = P['normal'][idx]; good = np.isfinite(ph) & np.isfinite(nrm).all(1); cen = P['centre'][idx]; t1 = P['tangent1'][idx]; kind = P['kind'][idx]; bld = P['building'][idx]; place = P['place'][idx]
        tP = np.array([tauP(prior, k) for k in kind]); sP = Z['sP']; uM = Z['uM']; hb = Z['hb']
        sig2 = lambda j4: np.where(j4 == 0, sP*uM/np.sqrt(sP**2 + uM**2), np.where(j4 == 1, uM, sP))
        def ga(hT, j4, tau, sig):
            m = good & np.isfinite(hT); return dict(c=(cen + (ph + np.nan_to_num(hT))[:, None]*nrm)[m], n=nrm[m], t1=t1[m], judg=j4[m].astype(np.int8), tau=tau[m], sigma=sig[m], case=Z['answer'][m].astype(np.int16), place=place[m].astype(np.int8),
                                                    building=bld[m], kind=kind[m], branch=np.zeros(m.sum(), np.int8), patch=idx[m], uM_src=Z['uM_src'][m])
        j3, h3, t3 = D_[f'J4|{VN}'], D_[f'hT|{VN}'], D_[f'tau|{VN}']; r1 = D_['route1']; r2 = D_['route2']; assert not (r1 & r2).any()
        j12, h12, t12 = j3.copy(), h3.copy(), t3.copy(); g = r1 | r2; j12[g] = 1; h12[g] = hb[g]; t12[g] = tauI()
        j1, h1, t1_ = j12.copy(), h12.copy(), t12.copy(); j1[r2] = 2; h1[r2] = 0.; t1_[r2] = tP[r2]
        plans = {'1단계': (j1, h1, t1_), '1+2단계': (j12, h12, t12), '1+2+3단계': (j3, h3, t3)}
        # 점검: 단계 사이 바뀐 패치가 그 단계가 다루는 패치뿐인지
        def diff(a, b): return (a[0] != b[0]) | ~np.isclose(np.nan_to_num(a[1], nan=-999), np.nan_to_num(b[1], nan=-999)) | ~np.isclose(a[2], b[2])
        d12 = diff(plans['1단계'], plans['1+2단계']); d23 = diff(plans['1+2단계'], plans['1+2+3단계'])
        chk[PN[prior]] = dict(changed_1_to_12_only_route2=bool(not (d12 & ~r2).any()), changed_12_to_123_only_route12=bool(not (d23 & ~g).any()), patches_route1=int(r1.sum()), patches_route2=int(r2.sum()),
                              changed_1_to_12=int(d12.sum()), changed_12_to_123=int(d23.sum()))
        w = np.full(len(idx), .0625)
        for sn, sm in [('지붕', kind == 1), ('벽', kind == 2)]:
            if not sm.any(): continue
            rows.append(dict(prior=PN[prior], surface=sn, route1_m2=w[sm & r1].sum(), route2_m2=w[sm & r2].sum(), changed_1_to_12_m2=w[sm & d12].sum(), changed_1_to_12_outside_route2_m2=w[sm & d12 & ~r2].sum(),
                             changed_12_to_123_m2=w[sm & d23].sum(), changed_12_to_123_outside_route12_m2=w[sm & d23 & ~g].sum(), image_patches_1=int((sm & (j1 == 1)).sum()), image_patches_12=int((sm & (j12 == 1)).sum()), image_patches_123=int((sm & (j3 == 1)).sum())))
        for nm in ['1단계', '1+2단계']:
            j_, h_, tau_ = plans[nm]; pcs = ga(h_, j_, tau_, sig2(j_)); k = J4T.dedupe(pcs['c']); pcs = {kk: v[k] for kk, v in pcs.items()}; savez(PD/f'{prior}__{nm}.npz', **pcs)
            chk[PN[prior]][f'pieces_{nm}'] = int(len(pcs['c'])); chk[PN[prior]][f'dedupe_dropped_{nm}'] = int((~k).sum())
        # 같은 식으로 1+2+3단계를 다시 만들면 저장된 판 4 + C(③ 새) 조각과 같은지
        pcs = ga(h3, j3, t3, sig2(j3)); k = J4T.dedupe(pcs['c']); old = loadz(PD/f'{prior}__판 4 + C(③ 새).npz', ['c', 'judg'])
        chk[PN[prior]]['rebuild_123_equals_stored'] = bool(np.array_equal(pcs['c'][k], old['c']) and np.array_equal(pcs['judg'][k], old['judg']))
        print('STAGE', prior, chk[PN[prior]], round(T.s()), flush=True)
    write('자', 't22_stage_changes', pd.DataFrame(rows), '1절 단계 판: route1 = ① 다르다(C 채움 뒤), route2 = ② → ③. 1단계 → 1+2단계는 route2 만, 1+2단계 → 1+2+3단계는 route1·route2(③ 결과)만 바뀌어야 함(outside 열 = 0). 넓이 = 패치 x 0.0625 m²')
    dump(TD/'자'/'checks_stageplans.json', chk); jprogress(f'묶음 자 1절 단계 판 조각 끝: {jsafe(chk)}, {T.s():.0f} s')
if __name__ == '__main__': main()

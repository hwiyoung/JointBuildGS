"""묶음 하2(덧붙임 7) 1절: 참값 점의 분류(완전성용). 참값은 분류에만(판단에 쓰지 않음).
솎기 전 참값 건물 점(평가 파일 g_* 차례 = thin_10 차례)마다, 같은 면 종류(참값 법선 z > 0.5 = 지붕)의 사전 정보 패치 기둥
(기준 = 중심 + 사전 정보 높이 x 법선, 수평 반변 0.125 m, 지붕 ±10·벽 ±5 m; j1 의 own 과 같은 기둥) 가운데 |법선 거리| 가장 작은 패치의
참값 분류(judgeC answer). 기둥 밖 = 신규(10). 항공 LiDAR 벽은 사전 정보 벽 패치가 없어 모두 신규.
-> /out/jr_full/ha2/gt_building.npz(참값 점의 건물), /out/jr_full/ha2/gtcase_<사전 정보>.npz (case int16, own int64; 비교용 any_case = 면 종류 안 가린 j1 own 의 분류 = 평가 파일 g_case).
사용: JR_STAGE=full run.sh j57a_ha2_gtcase.py"""
from jr_common import *
import j5_eval as J5
HA = CJ/'judgerev_v1_ha2_v1.json'; LK = CJ/'judgerev_v1_ha2_v1.lock.json'
if LK.exists(): assert json.loads(LK.read_text())['config_sha256'] == sha(HA), 'ha2 v1 config changed after lock'
else:
    dump(LK, dict(at=now(), config='configs/phd/main_judgerev_v1/judgerev_v1_ha2_v1.json', config_sha256=sha(HA), scientific_verdict=None)); jprogress(f'묶음 하2 설정 잠금 judgerev_v1_ha2_v1.json sha256 {sha(HA)}')
H = json.loads(HA.read_text()); TP = H['truth_point_class'][0]; HD = JR/'ha2'; HD.mkdir(parents=True, exist_ok=True)
def main():
    T = Timer(); SB, B = J5.sites_of_scope(); sites = list(SB); th = np.load(JR/'eval_v6'/'thin_10.npz'); tsite = th['site']; tkind = th['kind']; del th
    bounds = {}; o = 0
    for s_ in sites:
        n_ = int((tsite[o:] == s_).argmin()) if (tsite[o:] != s_).any() else len(tsite) - o; bounds[s_] = (o, o + n_); o += n_
    assert o == len(tsite)
    P = {}; AM = {}; insc = {}; base = {}
    for p in PRIORS:
        P[p] = loadz(inp('patches', prior=p), ['centre', 'normal', 'tangent1', 'prior_height_m', 'kind', 'building']); Zc = loadz(JR/f'judgeC_{p}.npz')
        am = -3*np.ones(len(P[p]['kind']), np.int16); am[Zc['patch_index']] = Zc['answer']; AM[p] = am
        insc[p] = np.isin(P[p]['building'], list(buildings('full'))) & np.isfinite(P[p]['prior_height_m']) & np.isfinite(P[p]['normal']).all(1)
        base[p] = P[p]['centre'] + np.nan_to_num(P[p]['prior_height_m'])[:, None]*np.nan_to_num(P[p]['normal'])
    bld = np.full(len(tsite), '', dtype='<U24'); out = {p: dict(case=np.full(len(tsite), -9, np.int16), own=np.full(len(tsite), -1, np.int64), any_case=np.full(len(tsite), -9, np.int16)) for p in PRIORS}; rec = []
    for site in sites:
        t0 = T.s(); G = J5.gt_site(SB[site], B); b = G['bpt']; Xb = G['xyz'][b].astype(np.float64); kb = np.where(G['normal'][b][:, 2] > .5, 1, 2); a0, a1 = bounds[site]
        assert a1 - a0 == len(Xb) and np.array_equal(kb, tkind[a0:a1]), ('참값 점 차례 다름', site)
        bld[a0:a1] = G['bname'][b]; lo, hi = Xb.min(0) - 10.5, Xb.max(0) + 10.5
        for p in PRIORS:
            own = np.full(len(Xb), -1, np.int64); c = P[p]['centre']
            for k in (1, 2):
                m = np.flatnonzero(insc[p] & (P[p]['kind'] == k) & (c[:, :2] >= lo[:2]).all(1) & (c[:, :2] <= hi[:2]).all(1)); q = np.flatnonzero(kb == k)
                if not len(m) or not len(q): continue
                Hk = TP['pillar_H_m']['roof' if k == 1 else 'wall']; cores = np.c_[base[p][m], P[p]['normal'][m], P[p]['tangent1'][m], np.full(len(m), TP['pillar_half_m']), np.full(len(m), float(Hk))]
                o_ = jr('own', Xb[q], cores); own[q] = np.where(o_[:, 0] >= 0, m[np.maximum(o_[:, 0], 0).astype(np.int64)], -1)
            out[p]['own'][a0:a1] = own; out[p]['case'][a0:a1] = np.where(own >= 0, AM[p][np.maximum(own, 0)], 10)
            oa = G[f'own_{p}'][b]; out[p]['any_case'][a0:a1] = np.where(oa >= 0, AM[p][np.maximum(oa, 0)], -2)
        rec.append(dict(site=site, points=len(Xb), seconds=round(T.s() - t0, 1))); print('SITE', rec[-1], flush=True); del G
    for p in PRIORS:
        assert (out[p]['case'] != -9).all(); savez(HD/f'gtcase_{p}.npz', **out[p])
    savez(HD/'gt_building.npz', building=bld); dump(HD/'gtcase_timing.json', dict(at=now(), sites=rec, seconds=T.s(), scientific_verdict=None))
    jprogress(f'묶음 하2 j57a 참값 점 분류(같은 면 종류 기둥) 끝, 지역 {len(rec)}, {T.s():.0f} s'); print('J57A-DONE', round(T.s()), flush=True)
if __name__ == '__main__': main()

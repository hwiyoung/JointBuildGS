"""묶음 카 4.5·3절: 시간을 재며 다시 채점(정의는 j5f_eval EVAL_V=2·j10_obs 와 같음) + 민감도 거리(정확성 r_g x 2, 완전성 반지름 0.0625·0.25 m).
참값은 채점에만. 참값·관측 나무는 지역마다 한 번 읽어 모든 판·변형에 함께 씀. 정확성 거리는 모든 판의 고유 조각을 한 번만.
-> /out/jr/eval_v6/sens/<prior>__<판>.npz (t_dist 본, t_dist_rg2, t_obs05, g_dist 본, g_dist_r00625, g_dist_r025 등), 점검 = 저장값(eval_v2·eval_v3)과 같은지,
   시간 = /out/jr/eval_v6/timing_<prior>.json (단계 x 지역 x 판). 사용: JR_PRIORS=LoD2 run.sh j33_score.py"""
from jr_common import *
from scipy.spatial import cKDTree
import j4_targets as J4T
import j5_eval as J5
import j5f_eval as J5F
import j10_obs as J10
E6 = json.loads((CJ/'judgerev_v1_eval_v1.json').read_text()); assert sha(CJ/'judgerev_v1_eval_v1.json') == json.loads((CJ/'judgerev_v1_eval_v1.lock.json').read_text())['config_sha256'], 'eval v1 config changed after lock'
J = jcfg(); EV = J['evaluation']; COS = J5.COS; SE = E6['sensitivity']
OD = JR/'eval_v6'/'sens'; OD.mkdir(parents=True, exist_ok=True)
PLANS = ['새 판', '설정 1 판단', '영상 단독', '사전 정보 단독']
PRI = [p for p in PRIORS if p in (os.environ.get('JR_PRIORS') or ' '.join(PRIORS)).split()]
TF = Path(os.environ.get('JR_TMP') or '/out/tmp')/f'jrtime_{os.uname().nodename}_{os.getpid()}.txt'; os.environ['JR_TIME_FILE'] = str(TF)
TM = []
def tick(stage, site, plan, prior, t0, **kw):
    TM.append(dict(stage=stage, site=site, plan=plan, prior=prior, seconds=round(time.time() - t0, 3), **kw)); print('T', TM[-1], flush=True)
def jrt(stage, site, plan, prior, *a, **k):
    if TF.exists(): TF.unlink()
    t0 = time.time(); out = jr(*a, **k); tot = time.time() - t0
    mode, n, nc, b, q = TF.read_text().split()[:5]
    TM.append(dict(stage=stage + ' 나무', site=site, plan=plan, prior=prior, seconds=round(float(b), 3), n=int(n), cores=int(nc)))
    TM.append(dict(stage=stage + ' 찾기', site=site, plan=plan, prior=prior, seconds=round(float(q), 3), n=int(n), cores=int(nc)))
    TM.append(dict(stage=stage + ' 파일 오감', site=site, plan=plan, prior=prior, seconds=round(tot - float(b) - float(q), 3))); print('T', stage, site, plan, prior, n, nc, round(float(b), 1), round(float(q), 1), round(tot, 1), flush=True)
    return out
def main():
    T = Timer(); SB, B = J5.sites_of_scope(); Bf = buildings('full'); chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(CJ/'judgerev_v1_eval_v1.json'), plans=PLANS, priors=[PN[p] for p in PRI])
    t0 = time.time(); PCS = {p: {pl: loadz(JR/'pieces'/f'{p}__{pl}.npz') for pl in PLANS} for p in PRI}; tick('조각 읽기', '-', '모두', '/'.join(PRI), t0)
    AM = {}; PP = {}
    for p in PRI:
        PP[p] = loadz(inp('patches', prior=p), ['place'])['place']; Zc = loadz(JR/f'judgeC_{p}.npz'); am = -3*np.ones(len(PP[p]), np.int16); am[Zc['patch_index']] = Zc['answer']; AM[p] = am
    res = {p: {pl: dict(t={}, g={}) for pl in PLANS} for p in PRI}
    for site, blds in SB.items():
        t0 = time.time(); G = J5.gt_site(blds, B); tick('참값 읽기(구역 파일·점 간격·관측 칸)', site, '-', '-', t0, points=int(len(G['xyz'])))
        t0 = time.time(); vv = J5F.v2_site(G); tick('면별 점 간격·3차원 관측 칸', site, '-', '-', t0)
        Xg = G['xyz'].astype(np.float64); Ng = G['normal'].astype(np.float64); b = G['bpt']; Xb = Xg[b]; Nb = Ng[b]; Hb = np.where(Nb[:, 2] > .5, 10., 5.)
        tiles = sorted({t for bb in blds for t in Bf[bb]['tiles']}); t0 = time.time(); X05 = J10.gt_xyz(tiles); tr05 = cKDTree(X05); tick('관측 0.5 m 나무(구역 점 전부)', site, '-', '-', t0, points=int(len(X05))); del X05
        for p in PRI:
            sel = {pl: np.flatnonzero(np.isin(PCS[p][pl]['building'], blds)) for pl in PLANS}
            t0 = time.time(); keys = [J5F.rowkey({k: PCS[p][pl][k][sel[pl]] for k in J5F.GEO + ['kind']}) for pl in PLANS]
            U, first, inv = np.unique(np.concatenate(keys), return_index=True, return_inverse=True)
            uc = {k: np.concatenate([PCS[p][pl][k][sel[pl]] for pl in PLANS])[first] for k in J5F.GEO + ['kind']}; P_, owner = J5.expand(uc); H = np.where(uc['kind'][owner] == 2, 5., 10.)
            RG = np.where(uc['kind'][owner] == 2, vv['rg'][2], vv['rg'][1]); lo, hi = P_.min(0) - 12, P_.max(0) + 12; gm = ((Xg >= lo) & (Xg <= hi)).all(1); tick('고유 조각·목표 점 펴기', site, '-', p, t0, pieces=int(len(U)), points=int(len(P_)))
            core = lambda rg: np.c_[P_, uc['n'][owner], rg, H, np.full(len(P_), -COS), np.full(len(P_), .30), np.full(len(P_), 5.), np.full(len(P_), .125)]
            a = jrt('정확성 거리', site, '-', p, 'acc', Xg[gm], core(RG), Ng[gm])
            a2 = jrt('정확성 거리(r_g x 2)', site, '-', p, 'acc', Xg[gm], core(RG*SE['accuracy_rg_factor'][0]), Ng[gm])
            t0 = time.time(); nn, _ = cKDTree(Xg[gm]).query(P_, workers=24); tick('3차원 가장 가까운 점(비교용)', site, '-', p, t0)
            t0 = time.time(); obs = np.isin(J5F.key3(P_), vv['cells']); tick('관측 칸(v2)', site, '-', p, t0)
            t0 = time.time(); d5, _ = tr05.query(P_, k=1, distance_upper_bound=J10.RAD, workers=24); ob5 = np.isfinite(d5); tick('관측 0.5 m', site, '-', p, t0)
            UA = dict(dist=np.abs(a[:, 0]).astype(np.float32), dist_rg2=np.abs(a2[:, 0]).astype(np.float32), nn=nn.astype(np.float32), front=(a[:, 2] > 0) & (uc['kind'][owner] == 2), obs=obs, obs05=ob5)
            own = G[f'own_{p}'][b]; caseb = np.where(own >= 0, AM[p][np.maximum(own, 0)], -2).astype(np.int16)
            off = 0
            for pl in PLANS:
                pc = {k: v[sel[pl]] for k, v in PCS[p][pl].items()}; ui = inv[off:off + len(sel[pl])]; off += len(sel[pl])
                pidx = (ui[:, None]*25 + np.arange(25)[None, :]).ravel(); own_ = np.repeat(np.arange(len(ui)), 25); to = {k: v[pidx] for k, v in UA.items()}; to['piece'] = sel[pl][own_].astype(np.int64); Pp_ = P_[pidx]
                go = {}
                for nm, rr in [('dist', EV['completeness']['radius_m'][0])] + [(f"dist_r{str(r).replace('.', '')}", r) for r in SE['completeness_radius_m'][0]]:
                    cp = jrt(f'완전성 거리(반지름 {rr})', site, pl, p, 'comp', pc['c'], np.c_[Xb, Nb, np.full(len(Xb), rr), Hb, np.full(len(Xb), -COS), np.full(len(Xb), .125)], np.c_[pc['n'], pc['t1']]); go[nm] = np.abs(cp[:, 0]).astype(np.float32)
                t0 = time.time(); nnb, _ = cKDTree(Pp_).query(Xb, workers=24); go['nn'] = nnb.astype(np.float32); bd = np.ones(len(Xb), bool)
                for br in (0, 1):
                    mb = pc['branch'][own_] == br
                    if mb.any(): d_, _ = cKDTree(Pp_[mb]).query(Xb, workers=24, distance_upper_bound=.25); bd &= np.isfinite(d_)
                    else: bd[:] = False
                go['boundary'] = bd; go['case'] = caseb; tick('완전성 비교용(가장 가까운 점·경계)', site, pl, p, t0)
                for k, v in to.items(): res[p][pl]['t'].setdefault(k, []).append(v)
                for k, v in go.items(): res[p][pl]['g'].setdefault(k, []).append(v)
            print('SITE', site, PN[p], round(T.s()), flush=True)
        del G, tr05
    for p in PRI:
        for pl in PLANS:
            t = {k: np.concatenate(v) for k, v in res[p][pl]['t'].items()}; g = {k: np.concatenate(v) for k, v in res[p][pl]['g'].items()}
            t0 = time.time(); savez(OD/f'{p}__{pl}.npz', **{f't_{k}': v for k, v in t.items()}, **{f'g_{k}': v for k, v in g.items()}); tick('저장', '-', pl, p, t0)
            z = np.load(JR/'eval_v2'/f'{p}__{pl}.npz'); o5 = np.load(JR/'eval_v3'/f'10__{p}__{pl}.npz')['obs05']
            eq = lambda a_, b_: bool(np.array_equal(np.nan_to_num(a_, nan=-1), np.nan_to_num(b_, nan=-1)))
            chk[f'{PN[p]}|{pl}'] = dict(points=int(len(t['dist'])), t_dist=eq(t['dist'], z['t_dist']), t_nn=eq(t['nn'], z['t_nn']), t_front=eq(t['front'], z['t_front']), t_obs=eq(t['obs'], z['t_obs']), t_piece=eq(t['piece'], z['t_piece']), obs05=eq(t['obs05'], o5),
                                         g_dist=eq(g['dist'], z['g_dist']), g_nn=eq(g['nn'], z['g_nn']), g_boundary=eq(g['boundary'], z['g_boundary']), g_case=eq(g['case'], z['g_case']))
            print('CHK', PN[p], pl, chk[f'{PN[p]}|{pl}'], flush=True)
    chk['seconds'] = T.s(); dump(JR/'eval_v6'/f'checks_score_{"_".join(PRI)}.json', chk); dump(JR/'eval_v6'/f'timing_{"_".join(PRI)}.json', TM)
    jprogress(f"묶음 카 다시 채점·민감도 거리 {'/'.join(PN[p] for p in PRI)}: 저장값과 같음 {all(all(v for k, v in d.items() if k != 'points') for k, d in chk.items() if isinstance(d, dict))}, {T.s():.0f} s"); print('DONE', round(T.s()), flush=True)
if __name__ == '__main__': main()

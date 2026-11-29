"""묶음 아 2.1 관측 판정(나 방식): 목표 점에서 반지름 0.5 m(S) 안에 참값 점(jr/gt 구역 점 전부, 어느 분류든)이 있으면 관측됨.
거리는 다시 재지 않는다: 묶음 사의 jr/eval_v2(10동), jr/eval_add_v2(더한 두 동) 파일의 점 차례 그대로, 목표 점 좌표만 조각(jr/pieces)에서 다시 편다(j5 expand 와 같은 식).
같은 조각은 한 번만 판정(사전 정보마다 모든 판의 조각을 모아 고유 조각으로). -> /out/jr/eval_v3/<scope>__<prior>__<판>.npz (obs05, 점 차례 = 평가 파일).
사용: run.sh j10_obs.py"""
from jr_common import *
from scipy.spatial import cKDTree
import j5_eval as J5
import j4_targets as J4T
R3 = json.loads((CJ/'judgerev_v1_rescore_v3.json').read_text()); assert sha(CJ/'judgerev_v1_rescore_v3.json') == json.loads((CJ/'judgerev_v1_rescore_v3.lock.json').read_text())['config_sha256'], 'rescore v3 config changed after lock'
RAD = R3['observed']['radius_m'][0]; OD = JR/'eval_v3'; OD.mkdir(parents=True, exist_ok=True)
SCOPES = {'10': JR/'eval_v2', 'add': JR/'eval_add_v2'}
if JS == 'full': SCOPES = {'10': JR/'eval_v2'}   # 151동: 범위 하나
def rowkey(c, n, t1):
    K = np.ascontiguousarray(np.c_[c.astype('<f8'), n.astype('<f8'), t1.astype('<f8')]); return K.view(np.dtype((np.void, K.dtype.itemsize*9))).ravel()
def gt_xyz(tiles):
    return np.concatenate([np.load(JR/'gt'/f'{t}.npz')['xyz'] for t in tiles]).astype(np.float64)
def main():
    T = Timer(); Bf = buildings('full'); rec = {}
    for scope, ED in SCOPES.items():
        files = sorted(ED.glob('*__*.npz'))
        for prior in [p_ for p_ in PRIORS if p_ in (os.environ.get('JR_PRIORS') or ' '.join(PRIORS)).split()]:   # 151동 나눠 돌리기(값 같음)
            fl = [f for f in files if f.name.startswith(prior + '__') and not (OD/f'{scope}__{f.name}').exists()]
            if not fl: continue
            t0 = T.s(); E = {}; PCS = {}
            for f in fl:
                pl = f.name[len(prior) + 2:-4]; z = np.load(f, mmap_mode='r'); pc = np.asarray(z['t_piece']); st = np.asarray(z['t_site'])
                assert len(pc) % 25 == 0 and (pc.reshape(-1, 25) == pc[::25, None]).all(), ('조각마다 25점 연속 아님', f.name)
                E[pl] = (pc[::25], st[::25]); PCS[pl] = loadz(JR/'pieces'/f'{prior}__{pl}.npz', ['c', 'n', 't1', 'building'])
            sites = sorted({s for pc, st in E.values() for s in np.unique(st)})
            out = {pl: np.zeros(25*len(E[pl][0]), bool) for pl in E}
            for site in sites:
                ts = T.s(); blds = sorted({b for pl in E for b in np.unique(PCS[pl]['building'][E[pl][0][E[pl][1] == site]])})
                tiles = sorted({t for b in blds for t in Bf[b]['tiles']}); X = gt_xyz(tiles); tree = cKDTree(X); nx = len(X); del X
                rows = {pl: np.flatnonzero(E[pl][1] == site) for pl in E}
                keys = {pl: rowkey(*(PCS[pl][k][E[pl][0][rows[pl]]] for k in ['c', 'n', 't1'])) for pl in E}
                U, first, inv = np.unique(np.concatenate([keys[pl] for pl in E]), return_index=True, return_inverse=True)
                src = np.concatenate([np.c_[np.full(len(rows[pl]), i), E[pl][0][rows[pl]]] for i, pl in enumerate(E)])[first]; pls = list(E)
                uc = {k: np.concatenate([PCS[pls[i]][k][src[src[:, 0] == i, 1]] for i in range(len(pls))]) for k in ['c', 'n', 't1']}
                order = np.concatenate([np.flatnonzero(src[:, 0] == i) for i in range(len(pls))]); uc = {k: v[np.argsort(order)] for k, v in uc.items()}
                P_, _ = J5.expand(uc); d, _ = tree.query(P_, k=1, distance_upper_bound=RAD, workers=int(os.environ.get('GT_THREADS', '24'))); ob = np.isfinite(d).reshape(-1, 25); del P_, d
                off = 0
                for pl in E:
                    ui = inv[off:off + len(rows[pl])]; off += len(rows[pl]); out[pl].reshape(-1, 25)[rows[pl]] = ob[ui]
                rec[f'{scope}|{prior}|{site}'] = dict(unique_pieces=len(U), sum_pieces=int(sum(len(r) for r in rows.values())), truth_points=nx, tiles=tiles, seconds=round(T.s() - ts, 1))
                print('OBS', scope, prior, site, rec[f'{scope}|{prior}|{site}'], flush=True); del tree
            for pl in E: savez(OD/f'{scope}__{prior}__{pl}.npz', obs05=out[pl])
            jprogress(f'묶음 아 2.1 관측 판정 {scope} {PN[prior]}: 판 {len(E)}, {T.s() - t0:.0f} s')
    RJ = OD/('records.json' if not os.environ.get('JR_PRIORS') else f"records_{os.environ['JR_PRIORS']}.json"); old = json.loads(RJ.read_text()) if RJ.exists() else {}; old.update(rec); dump(RJ, old); print('OBS-DONE', round(T.s()), flush=True)
if __name__ == '__main__': main()

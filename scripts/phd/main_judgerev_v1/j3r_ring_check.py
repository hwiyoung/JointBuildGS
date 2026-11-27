"""갈래 나 고리 계산(JUDGECHECK-v2 ring_kernel.one_patch) 시간 나누기와 빠른 판 대조.
끝난 구역 파일(jr_full/branchb/<구역>.npz 또는 jr/branchb)의 표본점·법선·지붕/벽으로 j3 와 같은 K.G 를 만들고,
고리가 필요했던 점 가운데 앞 N 개를 다시 계산해 저장값(ring_status, ring_u, ring_s)과 비교한다. 참값은 읽지 않는다.
사용: run.sh j3r_ring_check.py <구역> [N] [prof|test|pool]  (pool: JR_WORKERS, OMP_NUM_THREADS 로 작업자·스레드)"""
from jr_common import *
import time, cProfile, pstats, io
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent/'inherited'))
import ring_kernel as K
K.U.R_ID.update({1.5: 1})
def setup(t):
    f = JR/'branchb'/f'{t}.npz'; z = loadz(f, ['xyz', 'normal', 'kind', 'ring_status', 'ring_u', 'ring_s', 'LoD2_explained0', 'ALS_explained0'])
    need = ~(z['LoD2_explained0'] & z['ALS_explained0']); fx = WI/'points'/t/'mvs_a_xyz.npy'
    X = np.load(fx).astype(np.float64); Kk = np.load(WI/'points'/t/'mvs_a_key.npy'); V = np.load(WI/'points'/t/'mvs_a_view.npy')
    S = z['xyz']; nr = z['normal']; N = len(S)
    K.G.clear(); K.G.update(X=X, V=V, data='mvs_a', site=t, gt=None, radii=[1.5], pset='LoD2', c=S, n=nr, roof=z['kind'] == 1, original_index=np.arange(N))
    K.G['tree'] = cKDTree(X, leafsize=32, balanced_tree=False, compact_nodes=False); K.G['levels'] = {}
    for k in range(1, 6):
        nk = int(np.searchsorted(Kk, 4.0 ** -k))
        if nk < 1000: break
        K.G['levels'][k] = (nk, cKDTree(X[:nk], leafsize=32, balanced_tree=False, compact_nodes=False))
    return z, np.flatnonzero(need)
def chunk(ids): return {int(i): K.one_patch(int(i))[1.5] for i in ids}
def cmp(z, ids, res):
    st = np.array([r['status'] for r in res]); u = np.array([r.get('u', np.nan) for r in res]); s = np.array([r.get('s', np.nan) for r in res])
    ok0 = st == 0
    return dict(n=len(ids), status_equal=bool(np.array_equal(st, z['ring_status'][ids])),
                u_equal=bool(np.array_equal(np.where(ok0, u, np.nan), z['ring_u'][ids], equal_nan=True)), s_equal=bool(np.array_equal(np.where(ok0, s, np.nan), z['ring_s'][ids], equal_nan=True)),
                u_maxdiff=float(np.nanmax(np.abs(np.where(ok0, u, np.nan) - z['ring_u'][ids]))) if ok0.any() else 0.0)
def main(t, n=300, mode='prof'):
    T = Timer(); z, ids = setup(t); print('setup', round(T.s()), 's need', len(ids), flush=True); ids = ids[:int(n)]
    if mode == 'prof':
        pr = cProfile.Profile(); t0 = time.time(); pr.enable(); res = [K.one_patch(int(i))[1.5] for i in ids]; pr.disable(); dt = time.time() - t0
        s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats('cumulative').print_stats(25); print(s.getvalue()[:6000])
    elif mode == 'test':  # 행렬 곱 반올림 방식마다 numpy 와 비트 같은지, 답(j, 중앙값)이 같은지
        import j3r_fast as RF, u_core as C; orig = C.lmeds_argmin; rep = {k: dict(r_bits_equal=0, r_rows=0, ans_equal=0) for k in (0, 1, 2)}; cnt = [0]
        def spy(P, m, A):
            r = (m.astype(np.float32) @ P.astype(np.float32).T) - np.einsum("ij,ij->i", A, m).astype(np.float32)[:, None]; ans = orig(P, m, A); cnt[0] += 1
            for k in rep:
                rk = RF.rmat(P, m, A, k); rep[k]['r_rows'] += len(r); rep[k]['r_bits_equal'] += int((rk.view(np.int32) == r.view(np.int32)).all(1).sum()); rep[k]['ans_equal'] += int(RF.lmeds_argmin(P, m, A, k) == ans)
            return ans
        C.lmeds_argmin = spy; t0 = time.time(); res = [K.one_patch(int(i))[1.5] for i in ids]; dt = time.time() - t0; print('TEST calls', cnt[0], json.dumps(rep), flush=True)
    else:  # pool: j3 와 같은 fork 풀(작업자 수 W, 묶음 200). RING_FAST=1 이면 빠른 판
        if os.environ.get('RING_FAST') == '1': import j3r_fast as RF; RF.patch(); print('빠른 판 MODE', RF.MODE, flush=True)
        import multiprocessing as mp; W = int(os.environ.get('JR_WORKERS', '24')); t0 = time.time(); out = {}
        with mp.get_context('fork').Pool(W) as pool:
            for r in pool.imap_unordered(chunk, [ids[i:i+200] for i in range(0, len(ids), 200)]): out.update(r)
        dt = time.time() - t0; res = [out[int(i)] for i in ids]; print('W', W, 'OMP', os.environ.get('OMP_NUM_THREADS'), f'{len(ids)/dt:.0f} 점/s', flush=True)
    print('RING', mode, f'{dt/len(ids)*1000:.1f} ms/점', json.dumps(cmp(z, ids, res), ensure_ascii=False), flush=True)
if __name__ == '__main__': main(*sys.argv[1:])

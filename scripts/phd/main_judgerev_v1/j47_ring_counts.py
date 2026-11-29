"""묶음 타-2(덧붙임 5 빠진 것, ⓑ 나 고리 상태 변형; 참값 읽지 않음): 신규 면 표본점의 고리를 가장 느슨한 점 수 문턱(본값의 2/3)으로 다시 셈하고
 안쪽 점 수(n_inner_all)·고리 수준(ring_level)·찾은 고리 점 수(ring_found)를 남긴다. 점 수 문턱은 성립 판정에만 쓰이므로 세 배율의 상태를 여기서 낸다.
 대상 = 10동·더한 두 동 신규 면(column/newface) 표본점 가운데 설정 1 ⓐ 후보(사전 정보 하나라도) 그리고 땅 위 높이 >= 2.5 m. 고리 준비·난수 = j3_branchb·j3c 와 같음(구역 전체 표본점 차례).
 점검: 본값(5, 20)으로 낸 상태와 s 가 저장값(ring_status, ring_s)과 같은지.
-> /out/jr/sens/ring2/<구역>[_add].npz, 점검 /docs/tables/타-2/checks_ring_counts.json. 사용: RING_FAST=1 run.sh j47_ring_counts.py   (첫 실행 때 sens_v2 잠금)"""
from jr_common import *
import multiprocessing as mp
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent/'inherited'))
P2 = CJ/'judgerev_v1_sens_v2.json'; LK = CJ/'judgerev_v1_sens_v2.lock.json'; SV2 = json.loads(P2.read_text())
if LK.exists(): assert json.loads(LK.read_text())['config_sha256'] == sha(P2), 'sens v2 config changed after lock'
else:
    dump(LK, dict(at=now(), config='configs/phd/main_judgerev_v1/judgerev_v1_sens_v2.json', config_sha256=sha(P2), sens_v1_sha256=sha(CJ/'judgerev_v1_sens_v1.json'), scientific_verdict=None))
    jprogress(f'묶음 타-2 설정 잠금 judgerev_v1_sens_v2.json sha256 {sha(P2)}')
VR = SV2['vary_ring_counts'][0]; LOOSE = min(VR, key=lambda v: v[0]); OD = JR/'sens'/'ring2'; OD.mkdir(parents=True, exist_ok=True); TDr = TD/'타-2'; TDr.mkdir(parents=True, exist_ok=True)
K = None
def ring_chunk(ids): return [(int(i), K.one_patch(int(i))[1.5]) for i in ids]
def derive(raw, nin, lev, found, mi, mr):
    """가장 느슨한 문턱으로 낸 상태 raw 에서 문턱 (mi, mr) 의 상태: 느슨한 문턱을 지난 점(0·3)이 (mi, mr)에 걸리면 2."""
    st = raw.copy(); g = ((raw == 0) | (raw == 3)) & ((nin < mi) | ((lev == 0) & (found < mr))); st[g] = 2; return st
def main():
    global K
    T = Timer(); import ring_kernel as RK; K = RK; K.U.R_ID.update({1.5: 1})
    if os.environ.get('RING_FAST') == '1': import j3r_fast as RF; RF.patch()
    base = (K.D['min_inner'], K.D['min_ring']); assert base == (5, 20), base
    K.D['min_inner'], K.D['min_ring'] = LOOSE; chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(P2), base=base, loose=LOOSE, tiles={})
    for f in sorted((JR/'column'/'newface').glob('*.npz')):
        o_ = OD/f.name
        if o_.exists(): continue
        t0 = T.s(); t = f.stem.replace('_add', ''); z = np.load(f); S = z['xyz'].astype(np.float64); nr = z['normal'].astype(np.float64); kind = z['kind']; N = len(S)
        sel = np.flatnonzero((z['설정 1|LoD2_cand'] | z['설정 1|ALS_cand']) & (z['hag'] >= 2.5))
        X = np.load(WI/'points'/t/'mvs_a_xyz.npy').astype(np.float64); V = np.load(WI/'points'/t/'mvs_a_view.npy'); Kk = np.load(WI/'points'/t/'mvs_a_key.npy')
        K.G.clear(); K.G.update(X=X, V=V, data='mvs_a', site=t, gt=None, radii=[1.5], pset='LoD2', c=S, n=nr, roof=kind == 1, original_index=np.arange(N))
        K.G['tree'] = cKDTree(X, leafsize=32, balanced_tree=False, compact_nodes=False); K.G['levels'] = {}
        for k in range(1, 6):
            nk = int(np.searchsorted(Kk, 4.0 ** -k))
            if nk < 1000: break
            K.G['levels'][k] = (nk, cKDTree(X[:nk], leafsize=32, balanced_tree=False, compact_nodes=False))
        del V, Kk; n_ = len(sel); raw = np.full(n_, -1, np.int8); nin = np.full(n_, -1, np.int64); lev = np.full(n_, -1, np.int64); fnd = np.full(n_, -1, np.int64); s = np.full(n_, np.nan); u = np.full(n_, np.nan); pos = {int(i): j for j, i in enumerate(sel)}
        with mp.get_context('fork').Pool(int(os.environ.get('JR_WORKERS', '24'))) as pool:
            for res in pool.imap_unordered(ring_chunk, [sel[i:i+200] for i in range(0, n_, 200)]):
                for i, r in res:
                    j = pos[i]; raw[j] = r['status']; nin[j] = r.get('n_inner_all', -1); lev[j] = r.get('ring_level', -1); fnd[j] = r.get('ring_found', -1)
                    if r['status'] == 0: s[j] = r['s']; u[j] = r['u']
        K.G.clear(); del X
        sb = derive(raw, nin, lev, fnd, *base); old = z['ring_status'][sel]; olds = z['ring_s'][sel]; okm = sb == 0
        rec = dict(samples=N, selected=n_, base_status_equal=bool(np.array_equal(sb, old)), base_s_equal=bool(np.allclose(s[okm], olds[okm], rtol=0, atol=1e-12) and np.array_equal(okm, old == 0)),
                   status_counts={f'{v[0]:.2f}_{v[1]:.2f}': {int(k): int(c) for k, c in zip(*np.unique(derive(raw, nin, lev, fnd, *v), return_counts=True))} for v in [base] + VR}, seconds=round(T.s() - t0))
        if not rec['base_status_equal']: rec['status_diff'] = int((sb != old).sum())
        savez(o_, sel=sel, raw=raw, n_inner_all=nin, ring_level=lev, ring_found=fnd, s=s, u=u); chk['tiles'][f.stem] = rec; print('RC', f.stem, json.dumps(jsafe(rec), ensure_ascii=False), flush=True)
    chk['all_base_equal'] = all(r['base_status_equal'] and r['base_s_equal'] for r in chk['tiles'].values()) if chk['tiles'] else None; chk['seconds'] = T.s()
    dump(TDr/'checks_ring_counts.json', chk); jprogress(f"묶음 타-2 고리 점 수 다시 셈 끝: 본값 = 저장값 {chk['all_base_equal']}, {T.s():.0f} s")
if __name__ == '__main__': main()

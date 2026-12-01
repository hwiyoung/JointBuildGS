"""덧붙임 1 3.3 뒤: 1~3단계(와 고정 기준 판단)의 MVS 값 = SOR 이 남긴 점으로 CloudCompare M3C2 를 같은 값(같은 구름 1·핵심점·법선·지름·길이)으로 다시 계산한 mean2. 탐지 결과는 첫 계산 그대로.
대상 핵심점 = 탐지 결과(L 또는 고정 0.30 m)가 '유의한 변화 있음'인 것. 구름 2 = 첫 계산 구름 2 에서 그 건물 2단계 제거 점·SOR 제거 점을 뺀 것.
-> /out/cc/m3c2/<prior>/<건물>_<calc>s/, /out/jdcc/aftersor_<prior>.npz(mean2_sor, n2_sor). 사용: run.sh e5_after_sor.py prep|collect"""
from jd_common import *
import e1_cc_m3c2 as E1
from e3_csf import read_ply
CC = E1.CC; JC = E1.JC
def tkey(t, l): return t.astype(np.int64)*(1 << 32) + l.astype(np.int64)
def removed_keys(b):
    z = loadz(JC/'sor'/f'{b}.npz'); return np.sort(tkey(z['tile'][z['stage2_removed'] | z['removed']], z['local'][z['stage2_removed'] | z['removed']]))
def mvs_box_keys(lo, hi, zlim=True):
    import d3_stage1 as D3
    tiles = [t for t in D3.TILES if (lambda c: c[0] <= hi[0] and c[1] >= lo[0] and c[2] <= hi[1] and c[3] >= lo[1])(tile_core(t))]; Xs, Ss, Ks = [], [], []
    for t in tiles:
        X = np.load(WI/'points'/t/'mvs_a_xyz.npy', mmap_mode='r'); S = np.load(PMD/'points'/f'{t}.npy', mmap_mode='r'); ti = D3.TILES.index(t)
        for s in range(0, len(X), 20_000_000):
            q = np.asarray(X[s:s+20_000_000], np.float64); k = ((q[:, :2] >= lo[:2]) & (q[:, :2] <= hi[:2])).all(1)
            if zlim: k &= (q[:, 2] >= lo[2]) & (q[:, 2] <= hi[2])
            if k.any(): ii = np.flatnonzero(k); Xs.append(q[ii]); Ss.append(np.asarray(S[s:s+20_000_000][ii], np.float64)); Ks.append(tkey(np.full(len(ii), ti), ii + s))
    return np.concatenate(Xs), np.concatenate(Ss), np.concatenate(Ks)
def prep():
    rec = {}
    for prior in PRIORS:
        Dc = loadz(JC/f'detect_{prior}.npz'); tgt = (Dc['detect'] == 1) | (Dc['detect_fixed'] == 1)
        for d in sorted((CC/prior).glob('*_1')) + sorted((CC/prior).glob('*_2')):
            pj = json.loads((d/'prep.json').read_text()); b = pj['building']; rows = np.array(pj['rows']); calc = pj['calc']
            sel = rows[tgt[rows] & (Dc['calc'][rows] == calc)]
            if not len(sel): continue
            core = Dc['core'][sel]; nr = Dc['normal'][sel]; sh = np.array(pj['shift'])
            if calc == 1: lo = Dc['core'][rows].min(0) - 2; hi = Dc['core'][rows].max(0) + 2; X2, S2, K2 = mvs_box_keys(lo, hi)
            else: lo = Dc['core'][rows].min(0) - 1; hi = Dc['core'][rows].max(0) + 1; X2, S2, K2 = mvs_box_keys(lo, hi, zlim=False)
            keep = ~np.isin(K2, removed_keys(b)); ds = CC/prior/f'{b}_{calc}s'; ds.mkdir(parents=True, exist_ok=True)
            os.link(d/'cloud1.ply', ds/'cloud1.ply') if not (ds/'cloud1.ply').exists() else None
            E1.ply(ds/'cloud2.ply', X2[keep] - sh, S=S2[keep]); E1.ply(ds/'core.ply', core - sh, N=nr); (ds/'params.txt').write_text((d/'params.txt').read_text())
            (ds/'cc_args.txt').write_text('-SILENT -AUTO_SAVE ON -C_EXPORT_FMT ASC -ADD_HEADER -O cloud1.ply -O cloud2.ply -O core.ply -M3C2 params.txt')
            dump(ds/'prep.json', dict(at=now(), prior=prior, building=b, calc=calc, cores=int(len(sel)), cloud2=int(keep.sum()), cloud2_removed=int((~keep).sum()), shift=sh.tolist(), rows=sel.tolist()))
            rec[f'{prior}|{b}|{calc}'] = dict(cores=int(len(sel)), cloud2=int(keep.sum()), removed=int((~keep).sum())); print('SPREP', prior, b, calc, rec[f'{prior}|{b}|{calc}'], flush=True)
    dump(CC/'aftersor_prep_records.json', dict(at=now(), **rec))
def collect():
    rec = {}
    for prior in PRIORS:
        Dc = loadz(JC/f'detect_{prior}.npz'); N = len(Dc['patch']); m2 = np.full(N, np.nan); n2 = np.full(N, np.nan); s2 = np.full(N, np.nan)
        for ds in sorted((CC/prior).glob('*_[12]s')):
            r = E1.read_out(ds); pj = json.loads((ds/'prep.json').read_text()); rows = np.array(pj['rows']); assert r is not None, ds
            v = r['xyz'] - Dc['core'][rows]; mp = np.einsum('ij,ij->i', v, Dc['normal'][rows])   # 출력 = 구름 2 에 투영(ProjDestIndex 기본 1) → mean2
            m2[rows] = np.where(r['n2'] > 0, mp, np.nan); n2[rows] = r['n2']; s2[rows] = r['s2']
        savez(JC/f'aftersor_{prior}.npz', mean2_sor=m2, n2_sor=n2, s2_sor=s2); tgt = (Dc['detect'] == 1) | (Dc['detect_fixed'] == 1)
        rec[prior] = dict(target_cores=int(tgt.sum()), no_value_after=int((tgt & ~np.isfinite(m2)).sum()), no_value_area_m2=float(Dc['area'][tgt & ~np.isfinite(m2)].sum())); print('SCOL', prior, rec[prior], flush=True)
    dump(JC/'aftersor_records.json', dict(at=now(), **rec)); progress(f'덧붙임 1 3.3 SOR 뒤 M3C2 옮김: {json.dumps(rec, ensure_ascii=False)}')
if __name__ == '__main__': {'prep': prep, 'collect': collect}[sys.argv[1]]()

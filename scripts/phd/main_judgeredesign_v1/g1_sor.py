"""덧붙임 2 1절: 1단계 MVS 점군 이상치 제거 = CloudCompare SOR(-SOR 50 1.0). 건물마다 건물 범위(그 건물 LoD2 패치 중심 XY 5 m 안) MVS 점 전부(솎지 않음, 나누지 않음).
이 스크립트는 입력을 자르고(prep, /shm 에 PLY) 출력을 읽어 옮김(collect). 점 번호를 스칼라 필드(ti, hi, lo)로 실어 보냄. 기준 자료 읽지 않음.
-> /out/jdcc2/sor/<건물>.npz(removed_tile·removed_local·removed_xyz, n_input, n_kept), /out/cc2/sor/<건물>/(cc_args·cmd·cc.log·prep.json). 사용: run2.sh g1_sor.py prep|collect [건물 ...]"""
from g_common import *
import d3_stage1 as D3, hashlib, shutil
from e3_csf import read_ply
from scipy.spatial import cKDTree
C = cfg(); A2 = C['addendum2']['sor']
def blds(a): B, _ = scope_buildings(); return a or sorted(B)
def prep(bl):
    PL = loadz(inp('patches', prior='LoD2'), ['centre', 'building'])
    for b in bl:
        c = PL['centre'][PL['building'] == b]; ct = cKDTree(c[:, :2]); lo = c.min(0) - 5; hi = c.max(0) + 5
        tiles = [t for t in D3.TILES if (lambda q: q[0] <= hi[0] and q[1] >= lo[0] and q[2] <= hi[1] and q[3] >= lo[1])(tile_core(t))]
        def keep(q):
            m = ((q[:, :2] >= lo[:2]) & (q[:, :2] <= hi[:2])).all(1); out = np.zeros(len(q), bool)
            if m.any(): d, _ = ct.query(q[m, :2], distance_upper_bound=5.0, workers=24); out[np.flatnonzero(m)] = np.isfinite(d)
            return out
        X, Tt, Ll = D3.load_region(tiles, keep); sh = np.round(X.mean(0)); d = SHM/'sor'/b; d.mkdir(parents=True, exist_ok=True)
        a = np.empty(len(X), [('x', '<f8'), ('y', '<f8'), ('z', '<f8'), ('scalar_ti', '<f4'), ('scalar_hi', '<f4'), ('scalar_lo', '<f4')])
        a['x'], a['y'], a['z'] = (X - sh).T; a['scalar_ti'] = Tt; a['scalar_hi'] = Ll // 65536; a['scalar_lo'] = Ll % 65536
        hd = 'ply\nformat binary_little_endian 1.0\nelement vertex %d\n' % len(a) + 'property double x\nproperty double y\nproperty double z\nproperty float scalar_ti\nproperty float scalar_hi\nproperty float scalar_lo\nend_header\n'
        by = hd.encode() + a.tobytes(); (d/'bld.ply').write_bytes(by)
        (d/'cc_args.txt').write_text(f"-SILENT -AUTO_SAVE ON -C_EXPORT_FMT PLY -PLY_EXPORT_FMT BINARY_LE -NO_TIMESTAMP -O bld.ply -SOR 50 1.0")
        np.savez(d/'input.npz', tile=Tt, local=Ll)
        dump(d/'prep.json', dict(at=now(), building=b, points=int(len(X)), shift=sh.tolist(), tiles=tiles, bld_ply_sha256=hashlib.sha256(by).hexdigest(), bld_ply_bytes=len(by), rule=A2['unit'][0])); print('SORPREP', b, len(X), flush=True)
def collect(bl):
    rec = {}
    for b in bl:
        d = SHM/'sor'/b; f = sorted(d.glob('*SOR*.ply'))
        if not f: raise SystemExit(f'SOR 출력 없음 {d}')
        K = read_ply(f[-1]); col = lambda a, k: np.asarray(a[[n for n in a.dtype.names if n.endswith(k)][0]], np.float64)
        kept = np.sort(tkey(col(K, 'ti').astype(np.int16), (col(K, 'hi')*65536 + col(K, 'lo')).astype(np.int64)))
        z = np.load(d/'input.npz'); k = tkey(z['tile'], z['local']); rm = ~np.isin(k, kept); pj = json.loads((d/'prep.json').read_text())
        assert len(kept) + rm.sum() == len(k), '남긴 점 + 지운 점 ≠ 넣은 점'
        rt, rl = z['tile'][rm], z['local'][rm]; xyz = np.empty((rm.sum(), 3))
        for ti in np.unique(rt):
            mm = np.flatnonzero(rt == ti); o = np.argsort(rl[mm]); Xm = np.load(WI/'points'/D3.TILES[ti]/'mvs_a_xyz.npy', mmap_mode='r'); xyz[mm[o]] = np.asarray(Xm[rl[mm][o]], np.float64)
        savezc(JC2/'sor'/f'{b}.npz', removed_tile=rt, removed_local=rl, removed_xyz=xyz, n_input=len(k), n_kept=len(kept))
        od = CC2/'sor'/b; od.mkdir(parents=True, exist_ok=True)
        for x in ('cc_args.txt', 'cmd.txt', 'cc.log', 'prep.json'): shutil.copy(d/x, od/x)
        rec[b] = dict(points=int(len(k)), kept=int(len(kept)), removed=int(rm.sum())); print('SOR', b, rec[b], flush=True)
    old = json.loads((JC2/'sor'/'records.json').read_text()) if (JC2/'sor'/'records.json').exists() else {}; old.update(rec); dump(JC2/'sor'/'records.json', old)
    progress(f'덧붙임 2 1단계 SOR 옮김 {len(rec)}동: 넣은 점 {sum(r["points"] for r in rec.values()):,}, 지운 점 {sum(r["removed"] for r in rec.values()):,}')
if __name__ == '__main__': {'prep': prep, 'collect': collect}[sys.argv[1]](blds(sys.argv[2:]))

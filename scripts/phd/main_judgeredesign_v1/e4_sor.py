"""덧붙임 1 3.3: 3단계 MVS 점군 이상치 제거를 CloudCompare SOR 도구(-SOR 50 1.0)로 계산. 이 스크립트는 입력을 자르고(prep) 출력을 읽어 옮김(collect).
입력 = 건물마다 건물 범위(그 건물 LoD2 패치 중심 XY 5 m 안) MVS 점(솎지 않음) 가운데 2단계에서 지운 점(어느 원통에도 들지 않음 ∧ CSF 지면)을 뺀 점.
  원통 덮임은 직접 코드(jdtool cyl, e2_coverage 와 같은 원통: 둘레 모든 핵심점 첫 원통 + 점 0개 지붕의 두 번째 원통).
점 번호를 스칼라 필드(ti, hi, lo)로 실어 보내고 SOR 이 남긴 점의 번호를 되찾아 지운 점을 정함.
-> /out/cc/sor/<건물>/, /out/jdcc/sor/<건물>.npz(tile, local, stage2_removed, removed). 사용: run.sh e4_sor.py prep|collect"""
from jd_common import *
import d3_stage1 as D3
from e3_csf import read_ply
from scipy.spatial import cKDTree
C = cfg(); M = C['m3c2']; R = M['diameter_m'][0]/2; H1 = M['half_length_first_m'][0]
CD = OUT/'cc'/'sor'; CD.mkdir(parents=True, exist_ok=True); JS_ = OUT/'jdcc'/'sor'; JS_.mkdir(parents=True, exist_ok=True)
def tkey(t, l): return t.astype(np.int64)*(1 << 32) + l.astype(np.int64)
def prep():
    B, site = scope_buildings(); HMAX = json.loads((OUT/'hmax.json').read_text())['hmax_m']; PL = loadz(inp('patches', prior='LoD2'), ['centre', 'building']); rec = {}
    G = {g: np.sort(tkey(z['tile'], z['local'])) for g, z in ((p.name.replace('_ground.npz', ''), loadz(p)) for p in (OUT/'jdcc'/'csf').glob('*_ground.npz'))}
    for g, blds in D3.groups(B, site).items():
        cyl = []
        for prior in PRIORS:
            z = loadz(OUT/'jdcc'/'stage1'/f'{prior}__{g}.npz', ['core', 'normal', 'n1']); P = loadz(inp('patches', prior=prior), ['kind']); kk = P['kind'][loadz(OUT/'jdcc'/'stage1'/f'{prior}__{g}.npz', ['patch'])['patch']]
            cyl.append(np.c_[z['core'], z['normal'], np.full(len(z['core']), R), np.full(len(z['core']), H1)])
            s2 = (z['n1'] < 1) & (kk == 1); cyl.append(np.c_[z['core'][s2], z['normal'][s2], np.full(s2.sum(), R), np.full(s2.sum(), HMAX)])
        cyl = np.concatenate(cyl)
        for b in blds:
            c = PL['centre'][PL['building'] == b]; ct = cKDTree(c[:, :2]); lo = c.min(0) - 5; hi = c.max(0) + 5
            tiles = [t for t in D3.TILES if (lambda q: q[0] <= hi[0] and q[1] >= lo[0] and q[2] <= hi[1] and q[3] >= lo[1])(tile_core(t))]
            def keep(q):
                m = ((q[:, :2] >= lo[:2]) & (q[:, :2] <= hi[:2])).all(1); out = np.zeros(len(q), bool)
                if m.any(): d, _ = ct.query(q[m, :2], distance_upper_bound=5.0, workers=24); out[np.flatnonzero(m)] = np.isfinite(d)
                return out
            X, Tt, Ll = D3.load_region(tiles, keep); cov = np.zeros(len(X), np.uint8); near = ((cyl[:, :2] >= lo[:2] - HMAX) & (cyl[:, :2] <= hi[:2] + HMAX)).all(1)
            jd('cyl', X, cyl[near], covered=cov); k = tkey(Tt, Ll); gnd = np.isin(k, G[g]); st2 = (cov == 0) & gnd
            Xi, Ti, Li = X[~st2], Tt[~st2], Ll[~st2]; sh = np.round(Xi.mean(0)); d = CD/b; d.mkdir(parents=True, exist_ok=True)
            a = np.empty(len(Xi), [('x', '<f8'), ('y', '<f8'), ('z', '<f8'), ('scalar_ti', '<f4'), ('scalar_hi', '<f4'), ('scalar_lo', '<f4')])
            a['x'], a['y'], a['z'] = (Xi - sh).T; a['scalar_ti'] = Ti; a['scalar_hi'] = Li // 65536; a['scalar_lo'] = Li % 65536
            hd = 'ply\nformat binary_little_endian 1.0\nelement vertex %d\n' % len(a) + 'property double x\nproperty double y\nproperty double z\nproperty float scalar_ti\nproperty float scalar_hi\nproperty float scalar_lo\nend_header\n'
            with open(d/'bld.ply', 'wb') as f: f.write(hd.encode()); f.write(a.tobytes())
            (d/'cc_args.txt').write_text(f"-SILENT -AUTO_SAVE ON -C_EXPORT_FMT PLY -PLY_EXPORT_FMT BINARY_LE -NO_TIMESTAMP -O bld.ply -SOR {C['stage3']['k'][0]} {C['stage3']['alpha'][0]}")
            savez(JS_/f'{b}_input.npz', tile=Tt, local=Ll, stage2_removed=st2, covered=cov.astype(bool), ground=gnd)
            rec[b] = dict(points=int(len(X)), stage2_removed=int(st2.sum()), uncovered=int((cov == 0).sum()), ground=int(gnd.sum()), sor_input=int(len(Xi))); dump(d/'prep.json', dict(at=now(), building=b, shift=sh.tolist(), **rec[b])); print('SORPREP', b, rec[b], flush=True)
    dump(CD/'prep_records.json', dict(at=now(), **rec))
def collect():
    rec = {}
    for d in sorted(p for p in CD.iterdir() if p.is_dir()):
        b = d.name; f = sorted(x for x in d.glob('*SOR*.ply'))
        if not f: raise SystemExit(f'SOR 출력 없음 {d}')
        K = read_ply(f[-1]); col = lambda a, k: np.asarray(a[[n for n in a.dtype.names if n.endswith(k)][0]], np.float64)
        kept = np.sort(tkey(col(K, 'ti').astype(np.int16), (col(K, 'hi')*65536 + col(K, 'lo')).astype(np.int64)))
        z = loadz(JS_/f'{b}_input.npz'); k = tkey(z['tile'], z['local']); removed = ~z['stage2_removed'] & ~np.isin(k, kept)
        savez(JS_/f'{b}.npz', tile=z['tile'], local=z['local'], stage2_removed=z['stage2_removed'], removed=removed)
        rec[b] = dict(points=int(len(k)), sor_input=int((~z['stage2_removed']).sum()), kept=int(len(kept)), removed=int(removed.sum())); print('SOR', b, rec[b], flush=True)
    dump(JS_/'sor_records.json', dict(at=now(), **rec)); progress(f'덧붙임 1 3.3 SOR 옮김: {json.dumps(rec, ensure_ascii=False)[:500]}')
if __name__ == '__main__': {'prep': prep, 'collect': collect}[sys.argv[1]]()

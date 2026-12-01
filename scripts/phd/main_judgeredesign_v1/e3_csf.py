"""덧붙임 1 3.2: 2단계 MVS 점군 지면 제거를 CloudCompare CSF 플러그인(Zhang 외 2016 천 시뮬레이션 필터)으로 계산. 이 스크립트는 입력을 자르고(prep) 출력을 읽어 옮김(collect).
입력 = 실험 지역(묶음 나의 묶음 B0·B173 주변·R1)마다 건물 LoD2 패치 중심 상자 + 20 m 안 MVS 점군 전체(솎지 않음). 점 번호를 스칼라 필드 셋(ti 구역 번호, hi·lo = 구역 안 번호 / 65536, % 65536)으로 실어 보냄.
CloudCompare: -CSF(플러그인 명령줄 기본값) -EXPORT_GROUND → <지역>_ground_points.ply. 지면 점 번호를 되찾아 /out/jdcc/csf/<지역>_ground.npz(tile, local).
사용: run.sh e3_csf.py prep|collect"""
from jd_common import *
import d3_stage1 as D3
CD = OUT/'cc'/'csf'; CD.mkdir(parents=True, exist_ok=True); JC = OUT/'jdcc'/'csf'; JC.mkdir(parents=True, exist_ok=True)
def read_ply(path):
    with open(path, 'rb') as f:
        hdr = b''
        while not hdr.endswith(b'end_header\n'): hdr += f.readline()
        H = hdr.decode().splitlines(); n = int([l for l in H if l.startswith('element vertex')][0].split()[-1]); fmt = [l for l in H if l.startswith('format')][0]
        assert 'binary_little_endian' in fmt, fmt
        tm = {'float': '<f4', 'float32': '<f4', 'double': '<f8', 'float64': '<f8', 'uchar': 'u1', 'int': '<i4', 'uint': '<u4'}
        dt = [(l.split()[2], tm[l.split()[1]]) for l in H if l.startswith('property')]; a = np.frombuffer(f.read(n*np.dtype(dt).itemsize), dt, n)
    return a
def prep():
    B, site = scope_buildings(); PL = loadz(inp('patches', prior='LoD2'), ['centre', 'building']); rec = {}
    for g, blds in D3.groups(B, site).items():
        c = PL['centre'][np.isin(PL['building'], blds)]; lo = c.min(0) - 20; hi = c.max(0) + 20
        tiles = [t for t in D3.TILES if (lambda q: q[0] <= hi[0] and q[1] >= lo[0] and q[2] <= hi[1] and q[3] >= lo[1])(tile_core(t))]
        X, Tt, Ll = D3.load_region(tiles, lambda q: ((q[:, :2] >= lo[:2]) & (q[:, :2] <= hi[:2])).all(1)); sh = np.round(X.mean(0))
        d = CD/g; d.mkdir(parents=True, exist_ok=True); n = len(X)
        a = np.empty(n, [('x', '<f8'), ('y', '<f8'), ('z', '<f8'), ('scalar_ti', '<f4'), ('scalar_hi', '<f4'), ('scalar_lo', '<f4')])
        a['x'], a['y'], a['z'] = (X - sh).T; a['scalar_ti'] = Tt; a['scalar_hi'] = Ll // 65536; a['scalar_lo'] = Ll % 65536
        hd = 'ply\nformat binary_little_endian 1.0\nelement vertex %d\n' % n + 'property double x\nproperty double y\nproperty double z\nproperty float scalar_ti\nproperty float scalar_hi\nproperty float scalar_lo\nend_header\n'
        with open(d/'site.ply', 'wb') as f: f.write(hd.encode()); f.write(a.tobytes())
        (d/'cc_args.txt').write_text('-SILENT -AUTO_SAVE OFF -C_EXPORT_FMT PLY -PLY_EXPORT_FMT BINARY_LE -O site.ply -CSF -EXPORT_GROUND -EXPORT_OFFGROUND')
        dump(d/'prep.json', dict(at=now(), site=g, buildings=blds, box_lo=lo.tolist(), box_hi=hi.tolist(), points=int(n), shift=sh.tolist(), tiles=tiles)); rec[g] = int(n); print('CSFPREP', g, n, flush=True)
    dump(CD/'prep_records.json', dict(at=now(), **rec))
def collect():
    rec = {}
    for d in sorted(p for p in CD.iterdir() if p.is_dir()):
        pj = json.loads((d/'prep.json').read_text()); fg = sorted(d.glob('*ground_points*.ply')); fg = [f for f in fg if 'offground' not in f.name]; fo = sorted(d.glob('*offground_points*.ply'))
        if not fg or not fo: raise SystemExit(f'CSF 출력 없음 {d}')
        G = read_ply(fg[-1]); O = read_ply(fo[-1]); col = lambda a, k: np.asarray(a[[n for n in a.dtype.names if n.endswith(k)][0]], np.float64)
        ti = col(G, 'ti').astype(np.int16); loc = (col(G, 'hi')*65536 + col(G, 'lo')).astype(np.int64)
        savez(JC/f"{pj['site']}_ground.npz", tile=ti, local=loc)
        rec[pj['site']] = dict(points=pj['points'], ground=int(len(G)), offground=int(len(O)), sum_ok=bool(len(G) + len(O) == pj['points'])); print('CSF', rec[pj['site']], flush=True)
    dump(JC/'csf_records.json', dict(at=now(), **rec)); progress(f'덧붙임 1 3.2 CSF 옮김: {json.dumps(rec, ensure_ascii=False)}')
if __name__ == '__main__': {'prep': prep, 'collect': collect}[sys.argv[1]]()

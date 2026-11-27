"""덧붙임 3 공용: 기둥 다섯 설정(coltool.cpp)과 밑면. 설정 차례 SETS = 설정 0, 설정 1-원, 설정 1, 설정 2, 설정 3 (coltool 의 s = 0..4)."""
from jr_common import *
CC = json.loads((CJ/'judgerev_v1_column_v1.json').read_text())
assert sha(CJ/'judgerev_v1_column_v1.json') == json.loads((CJ/'judgerev_v1_column_v1.lock.json').read_text())['config_sha256'], 'column config changed after lock'
SETS = ['설정 0', '설정 1-원', '설정 1', '설정 2', '설정 3']; SKEY = {s: i for i, s in enumerate(SETS)}
ST = CC['settings']
def lengths(kind):
    """kind (N,) 1 지붕 2 벽 -> (N, 4) L0 Lmain Lshort Llong."""
    r = kind == 1; g = lambda s: np.where(r, ST[s]['half_length_m']['roof'][0], ST[s]['half_length_m']['wall'][0])
    return np.c_[g('설정 0'), g('설정 1'), g('설정 2'), g('설정 3')]
def set_length(s, kind):
    r = kind == 1; return np.where(r, ST[s]['half_length_m']['roof'][0], ST[s]['half_length_m']['wall'][0])
assert ST['설정 1-원']['radius_m']['roof'][0] == ST['설정 1-원']['radius_m']['wall'][0] == 0.125   # coltool 의 s=1 원 반지름 0.125 고정과 같음
CBIN = Path('/out/bin/coltool')
def build_col():
    src = Path(__file__).resolve().parent/'coltool.cpp'; j = CBIN.parent/'coltool.build.json'
    if CBIN.exists() and j.exists() and json.loads(j.read_text())['source_sha256'] == sha(src): return
    tmp = CBIN.with_name('coltool.new'); subprocess.run(['g++', '-O3', '-fopenmp', '-std=c++17', '-Wall', str(src), '-o', str(tmp)], check=True); os.replace(tmp, CBIN)
    dump(j, dict(at=now(), source_sha256=sha(src), binary_sha256=sha(CBIN), compiler=subprocess.check_output(['g++', '--version'], text=True).splitlines()[0]))
_N = [0]
def col(points, cores, ids=False, member=False, mode='col', attr=None):
    """points: .npy 경로(나무 = evcols 와 같음) 또는 (N,3) f8 배열(날 파일로 써서 나무 = jrtool 과 같음). -> out (nc, 34|2), pairs (k,3) u32 또는 None."""
    build_col(); tmp = Path(os.environ.get('JR_TMP') or '/out/tmp'); tmp.mkdir(parents=True, exist_ok=True); _N[0] += 1; tag = f'col_{os.uname().nodename}_{os.getpid()}_{_N[0]}'
    cf, of, idf, af, pf = (tmp/f'{tag}.{x}' for x in ['c', 'o', 'ids', 'a', 'p'])
    np.ascontiguousarray(cores, '<f8').tofile(cf)
    if isinstance(points, (str, Path)):
        with Path(points).open('rb') as f:
            v = np.lib.format.read_magic(f); shape, order, dtype = np.lib.format._read_array_header(f, v); off = f.tell()
        assert not order and shape[1:] == (3,) and dtype in [np.dtype('<f4'), np.dtype('<f8')]; path, n, dt = str(points), shape[0], ('f4' if dtype.itemsize == 4 else 'f8')
    else:
        np.ascontiguousarray(points, '<f8').tofile(pf); path, off, n, dt = str(pf), 0, len(points), 'f8'
    env = dict(os.environ, OMP_NUM_THREADS=os.environ.get('GT_THREADS', '24'))
    if ids: env['COL_IDS'] = str(idf)
    if member: env['COL_MEMBER'] = '1'
    if attr is not None: np.ascontiguousarray(attr, '<f8').tofile(af); env['COL_ATTR'] = str(af)
    subprocess.run([str(CBIN), mode, path, str(off), str(n), dt, str(cf), str(len(cores)), str(of)], check=True, env=env)
    out = np.fromfile(of, '<f8').reshape(len(cores), 34 if mode == 'col' else 2); pr = np.fromfile(idf, '<u4').reshape(-1, 3) if ids else None
    for f in (cf, of, idf, af, pf):
        if f.exists(): f.unlink()
    return out, pr
def stats(out, s):
    """설정 s 의 (n, mean, sd, n_w0, mean_w0, n_wm)."""
    k = SKEY[s] if isinstance(s, str) else s; o = out[:, 6*k:6*k + 6]; return {nm: o[:, i] for i, nm in enumerate(['n', 'mean', 'sd', 'n_w0', 'mean_w0', 'n_wm'])}
def perp_t1(n):
    a = np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); u = np.cross(a, n); return u/np.linalg.norm(u, axis=1, keepdims=True)
def patch_base(prior, P, idx, B):
    """패치 밑면(1.1): shape(1 면 위 사각형 / 2 수평 칸), hu, hv, u, 격자 밖 여부, 밑면 넓이(m², 패치 평면 위)."""
    n = np.nan_to_num(P['normal'][idx]); a = P['area'][idx]; N = len(idx)
    if prior == 'LoD2':
        t1 = P['tangent1'][idx]; bad = ~(np.linalg.norm(t1, axis=1) > 1e-6); t1 = np.where(bad[:, None], perp_t1(np.where(np.linalg.norm(n, axis=1, keepdims=True) > 0, n, [[0, 0, 1.]])), t1)
        off = ~np.isclose(a, 0.0625); h = np.where(off, np.sqrt(a)/2, .125); return dict(shape=np.ones(N), hu=h, hv=h, u=t1, off_grid=off, base_area=(2*h)**2)
    shift = np.array([np.array(B[b].get('als_shift_m', [0, 0, 0]), float) for b in P['building'][idx]]); raw = P['centre'][idx] - shift
    fr = (raw[:, :2]/.25) % 1; on = (np.abs(fr - .5) < 1e-3).all(1); nz = np.maximum(np.abs(n[:, 2]), 1e-6)
    h = np.where(on, .125, np.sqrt(a*nz)/2); return dict(shape=np.full(N, 2.), hu=h, hv=h, u=np.tile([1., 0, 0], (N, 1)), off_grid=~on, base_area=(2*h)**2/nz)
def cores(c, n, base, rad0, kind):
    return np.c_[c, np.nan_to_num(n), base['u'], base['shape'], base['hu'], base['hv'], rad0, lengths(kind)]

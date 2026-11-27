"""갈래 나 고리 계산 빠른 판: u_core.lmeds_argmin 만 C++(ringfast.cpp) 로 바꾼다. 난수(가설 세 점)·후보 거르기·다시 맞춤·통계는 앞 작업 Python 그대로.
patch() 를 부르면 ring_kernel 이 쓰는 u_core.lmeds_argmin 이 바뀐다. 같은 답인지는 j3r_ring_check.py(test·pool) 로 확인한다.
반올림: r = (m32 @ P32.T) - b32 의 행렬 곱 반올림을 numpy(OpenBLAS) 와 맞추는 방식 MODE(0 = fma 차례 x,y,z). test 로 고른다."""
import ctypes, os, subprocess, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; SO = Path('/out/bin/ringfast.so'); MODE = int(os.environ.get('RING_MODE', '0'))
def build():
    src = HERE/'ringfast.cpp'; j = SO.with_suffix('.build.json'); import hashlib; h = hashlib.sha256(src.read_bytes()).hexdigest()
    if SO.exists() and j.exists() and json.loads(j.read_text())['source_sha256'] == h: return
    SO.parent.mkdir(parents=True, exist_ok=True); tmp = SO.with_name('ringfast.new.so')
    subprocess.run(['g++', '-O3', '-std=c++17', '-fPIC', '-shared', '-ffp-contract=off', '-fno-fast-math', '-march=x86-64-v2', str(src), '-o', str(tmp)], check=True); os.replace(tmp, SO)
    j.write_text(json.dumps(dict(source_sha256=h, flags='-O3 -ffp-contract=off -fno-fast-math -march=x86-64-v2')))
_L = None
def lib():
    global _L
    if _L is None:
        build(); _L = ctypes.CDLL(str(SO)); f = ctypes.POINTER(ctypes.c_float)
        _L.argmin.argtypes = [f, ctypes.c_int, f, f, ctypes.c_int, ctypes.c_int, f]; _L.argmin.restype = ctypes.c_int
        _L.rmat.argtypes = [f, ctypes.c_int, f, f, ctypes.c_int, ctypes.c_int, f]
    return _L
def _p(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
def lmeds_argmin(P, m, A, mode=None):
    P32 = np.ascontiguousarray(P, np.float32); m32 = np.ascontiguousarray(m, np.float32); b32 = np.ascontiguousarray(np.einsum('ij,ij->i', A, m).astype(np.float32))
    out = np.zeros(1, np.float32); j = lib().argmin(_p(P32), len(P32), _p(m32), _p(b32), len(m32), MODE if mode is None else mode, _p(out))
    return int(j), float(out[0])
def rmat(P, m, A, mode):
    P32 = np.ascontiguousarray(P, np.float32); m32 = np.ascontiguousarray(m, np.float32); b32 = np.ascontiguousarray(np.einsum('ij,ij->i', A, m).astype(np.float32))
    out = np.zeros((len(m32), len(P32)), np.float32); lib().rmat(_p(P32), len(P32), _p(m32), _p(b32), len(m32), mode, _p(out)); return out
def patch():
    import u_core as C
    C.lmeds_argmin = lmeds_argmin

"""j5f_eval.py 대조: EVAL_OUT 시험 파일과 j5_eval.py 가 낸 파일의 모든 열이 같은지(NaN 같음 포함). 사용: FAST_DIR=.. run.sh j5f_check.py /fast/test 판 ..."""
from jr_common import *
def main(a):
    td = Path(a[0]); out = {}
    for f in sorted(td.glob('*.npz')):
        ref = JR/'eval'/f.name
        if not ref.exists(): continue
        A = loadz(f); R = loadz(ref); r = dict(keys_same=sorted(A) == sorted(R))
        for k in R:
            x, y = A.get(k), R[k]
            r[k] = bool(x is not None and x.shape == y.shape and (np.array_equal(x, y, equal_nan=True) if x.dtype.kind == 'f' else np.array_equal(x, y)))
            if not r[k] and x is not None and x.shape == y.shape and x.dtype.kind == 'f': r[k + '_maxabs'] = float(np.nanmax(np.abs(x.astype(float) - y.astype(float)))); r[k + '_ndiff'] = int((~np.isclose(x, y, equal_nan=True)).sum())
        out[f.stem] = r
    print(json.dumps(out, ensure_ascii=False, indent=1)); dump(TD/'사2'/'checks_j5f_equal.json', dict(at=now(), files=out, scientific_verdict=None))
if __name__ == '__main__': main(sys.argv[1:])

"""j4 다시 돈 뒤(더한 건물 넣음) 10동 조각이 앞 파일과 같은 차례·같은 값인지(평가 파일의 piece 번호가 그대로 맞는지). 사용: FAST_DIR=.. run.sh j4_same10.py"""
from jr_common import *
def main():
    B10 = list(buildings('ga3')); out = {}
    for f in sorted(Path('/fast/pieces_before_j4').glob('*.npz')):
        A = loadz(f); N = loadz(JR/'pieces'/f.name); ma = np.isin(A['building'], B10); mn = np.isin(N['building'], B10)
        same_subset = all(np.array_equal(A[k][ma], N[k][mn], equal_nan=A[k].dtype.kind == 'f') for k in A)
        same_index = bool(np.array_equal(np.flatnonzero(ma), np.flatnonzero(mn)))
        out[f.stem] = dict(same_10_values=bool(same_subset), same_10_index=same_index, before=int(len(A['building'])), after=int(len(N['building'])))
    dump(TD/'사2'/'checks_j4_same10.json', dict(at=now(), files=out, scientific_verdict=None)); print(json.dumps(out, ensure_ascii=False))
    assert all(v['same_10_values'] for v in out.values()), '10동 조각이 바뀜'
if __name__ == '__main__': main()

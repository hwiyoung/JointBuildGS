"""덧붙임 1 4절 채점: 앞 발주문 6.2 채점 코드(d7_score, 묶음 나와 같음)를 그대로, 읽고 쓰는 폴더만 /out/jdcc. 사용: run.sh e7_score.py <조건 ...>"""
import sys
import jd_common as _J
_J.JD = _J.OUT/'jdcc'
import d7_score as D7
assert D7.ED == _J.OUT/'jdcc'/'eval'
if __name__ == '__main__': D7.main(sys.argv[1:])

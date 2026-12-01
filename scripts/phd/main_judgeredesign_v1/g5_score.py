"""덧붙임 2 5절 채점: 앞 발주문 6.2 채점 코드(d7_score, 묶음 나·마와 같음)를 그대로, 읽고 쓰는 폴더만 /out/jdcc2(151동 /out/jdcc2_full), 파일은 압축 npz(셈 같음). 사용: run2.sh g5_score.py <조건 ...>"""
import sys
import jd_common as _J
import g_common as G
_J.JD = G.JC2
import d7_score as D7
D7.ED = G.JC2/'eval'; D7.ED.mkdir(parents=True, exist_ok=True); D7.savez = G.savezc
import d8a_surfaces as D8A; D8A.JD = G.JC2; D8A.D7 = D7
if __name__ == '__main__': D7.main(sys.argv[1:])

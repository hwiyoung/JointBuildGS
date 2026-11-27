// u_core.lmeds_argmin 의 같은 답(빠른 판). 입력: P32 (N,3) float32, m32 (h,3) float32, b32 (h) float32 (= numpy 가 float64 로 einsum 한 뒤 float32 로 바꾼 값).
// r[j,i] = (m32 @ P32.T)[j,i] - b32[j] 를 numpy(OpenBLAS sgemm) 와 같은 반올림으로(mode 로 고름) 만들고, r^2 의 numpy median(짝수 = 가운데 둘 float32 평균)이
// 가장 작은 첫 j 와 그 값. 어떤 가설의 median 이 지금 최소 m* 보다 작으려면 r^2 <= m* 가 N/2 개 이상이어야 하므로 나머지는 median 을 셈하지 않는다(같은 답).
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <vector>
static inline float rr(const float* m, const float* p, float b, int mode) {
    float d;
    if (mode == 0) d = std::fma(m[2], p[2], std::fma(m[1], p[1], m[0] * p[0]));
    else if (mode == 1) { volatile float a = m[0] * p[0]; volatile float c = a + m[1] * p[1]; d = c + m[2] * p[2]; }
    else d = std::fma(m[0], p[0], std::fma(m[1], p[1], m[2] * p[2]));
    volatile float r = d - b; return r * r;
}
static float med_np(std::vector<float>& v) {  // numpy median of float32
    size_t n = v.size(), h = n / 2;
    std::nth_element(v.begin(), v.begin() + h, v.end()); float hi = v[h];
    if (n % 2) return hi;
    float lo = *std::max_element(v.begin(), v.begin() + h); volatile float s = lo + hi; return s / 2.0f;
}
extern "C" {
// r 행렬 하나(대조용): out (h, N)
void rmat(const float* P, int N, const float* m, const float* b, int h, int mode, float* out) {
    for (int j = 0; j < h; ++j) for (int i = 0; i < N; ++i) { float d;
        if (mode == 0) d = std::fma(m[3*j+2], P[3*i+2], std::fma(m[3*j+1], P[3*i+1], m[3*j] * P[3*i]));
        else if (mode == 1) { volatile float a = m[3*j] * P[3*i]; volatile float c = a + m[3*j+1] * P[3*i+1]; d = c + m[3*j+2] * P[3*i+2]; }
        else d = std::fma(m[3*j], P[3*i], std::fma(m[3*j+1], P[3*i+1], m[3*j+2] * P[3*i+2]));
        out[(size_t)j*N + i] = d - b[j]; }
}
int argmin(const float* P, int N, const float* m, const float* b, int h, int mode, float* med_out) {
    std::vector<float> v(N); float best = std::numeric_limits<float>::infinity(); int bj = -1;
    for (int j = 0; j < h; ++j) {
        const float* mj = m + 3*j;
        if (bj >= 0) { int c = 0; for (int i = 0; i < N; ++i) c += rr(mj, P + 3*i, b[j], mode) <= best; if (2*c < N) continue; }
        for (int i = 0; i < N; ++i) v[i] = rr(mj, P + 3*i, b[j], mode);
        float md = med_np(v);
        if (bj < 0 || md < best) { best = md; bj = j; }
    }
    *med_out = best; return bj;
}
}

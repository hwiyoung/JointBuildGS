// PHD-MAIN-JUDGEREDESIGN-v1 원통·기둥 셈 도구 (CPU, OpenMP). 3차원 격자 칸에 점을 나눠 넣고 원통마다 둘레 칸만 본다.
// 사용:
//  jdtool cyl  <pts.f8 N×3> N <cores.f8 nc×8: cx cy cz nx ny nz radius half_len> nc <out.f8 nc×7> [<covered.u8 N>] [cell]
//     out: n, mean_t, sd_t(표본, n-1), mean_x, mean_y, mean_z, 무게중심에 가장 가까운 점 번호(CloudCompare M3C2-PM ComputePMUncertainty 와 같은 고름; 없으면 -1)
//     원통: |t| <= half_len, 축까지 거리 <= radius (t = (p-c)·n). covered 를 주면 원통 안에 든 점에 1 을 쓴다(이미 1 이면 그대로).
//  jdtool col  <pts.f8 N×3> N <cores.f8 nc×13: c(3) n(3) u(3) half H pos1 pos2> nc <out.f8 nc×4> - [cell]
//     정사각 기둥(옆 |s|,|w| <= half, |t| <= H) 안 참값 점 가운데 |t-pos_k| <= τ_j 인 점 수: (pos1,0.15) (pos1,0.30) (pos2,0.15) (pos2,0.30). pos 가 NaN 이면 0.
//  jdtool ids  <pts.f8> N <cores nc×8> nc <out.u4 짝(core,pt)>  — 원통 안 (원통 번호, 점 번호) 짝(점 수가 적을 때만 씀)
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <algorithm>
#include <unordered_map>
#include <omp.h>
#include <atomic>
using namespace std;
static vector<double> readf(const char* f, size_t n) { vector<double> v(n); FILE* fp = fopen(f, "rb"); if (!fp) throw runtime_error(f); if (n && fread(v.data(), 8, n, fp) != n) throw runtime_error("short read"); fclose(fp); return v; }
struct Grid {
  double cell, ox, oy, oz; vector<uint32_t> order; unordered_map<uint64_t, pair<uint32_t, uint32_t>> cells; const double* P; size_t N;
  static uint64_t key(long long i, long long j, long long k) { return ((uint64_t)(i + (1 << 20)) << 42) | ((uint64_t)(j + (1 << 20)) << 21) | (uint64_t)(k + (1 << 20)); }
  Grid(const double* P_, size_t N_, double c) : cell(c), P(P_), N(N_) {
    ox = oy = oz = 0; if (N) { ox = P[0]; oy = P[1]; oz = P[2]; for (size_t i = 0; i < N; i++) { ox = min(ox, P[3*i]); oy = min(oy, P[3*i+1]); oz = min(oz, P[3*i+2]); } }
    vector<uint64_t> k(N);
    #pragma omp parallel for
    for (long long i = 0; i < (long long)N; i++) k[i] = key((long long)floor((P[3*i]-ox)/cell), (long long)floor((P[3*i+1]-oy)/cell), (long long)floor((P[3*i+2]-oz)/cell));
    vector<pair<uint64_t, uint32_t>> kp(N);
    #pragma omp parallel for
    for (long long i = 0; i < (long long)N; i++) kp[i] = {k[i], (uint32_t)i};
    sort(kp.begin(), kp.end()); order.resize(N); for (size_t i = 0; i < N; i++) order[i] = kp[i].second; vector<pair<uint64_t, uint32_t>>().swap(kp);
    cells.reserve(N/64 + 16); size_t s = 0; while (s < N) { size_t e = s; while (e < N && k[order[e]] == k[order[s]]) e++; cells[k[order[s]]] = {(uint32_t)s, (uint32_t)e}; s = e; }
  }
  // 원통(c, n, r, h)이 지나는 칸만: 축을 따라 칸 절반 간격으로 걸으며 둘레 칸(반지름 + 칸 대각선)을 모아 중복 없이 방문
  template <class F> void cyl(const double c[3], const double n[3], double r, double h, F f) const {
    vector<uint64_t> ks; int m = (int)ceil((r + cell*0.8660254)/cell); double step = cell*0.5; long long ns = (long long)ceil(2*h/step);
    for (long long s = 0; s <= ns; s++) { double t = -h + min(2*h, s*step); double p[3] = {c[0]+n[0]*t, c[1]+n[1]*t, c[2]+n[2]*t};
      long long i0 = floor((p[0]-ox)/cell), j0 = floor((p[1]-oy)/cell), k0 = floor((p[2]-oz)/cell);
      for (int a = -m; a <= m; a++) for (int b = -m; b <= m; b++) for (int d = -m; d <= m; d++) ks.push_back(key(i0+a, j0+b, k0+d)); }
    sort(ks.begin(), ks.end()); ks.erase(unique(ks.begin(), ks.end()), ks.end());
    for (uint64_t kk : ks) { auto it = cells.find(kk); if (it == cells.end()) continue; for (uint32_t q = it->second.first; q < it->second.second; q++) f(order[q]); }
  }
  template <class F> void box(const double lo[3], const double hi[3], F f) const {
    long long a0 = floor((lo[0]-ox)/cell), a1 = floor((hi[0]-ox)/cell), b0 = floor((lo[1]-oy)/cell), b1 = floor((hi[1]-oy)/cell), c0 = floor((lo[2]-oz)/cell), c1 = floor((hi[2]-oz)/cell);
    for (long long i = a0; i <= a1; i++) for (long long j = b0; j <= b1; j++) for (long long k = c0; k <= c1; k++) {
      auto it = cells.find(key(i, j, k)); if (it == cells.end()) continue;
      for (uint32_t q = it->second.first; q < it->second.second; q++) f(order[q]);
    }
  }
};
int main(int argc, char** argv) {
  if (argc < 7) { fprintf(stderr, "usage\n"); return 2; }
  string mode = argv[1]; size_t N = atoll(argv[3]), nc = atoll(argv[5]); double cell = argc > 8 ? atof(argv[8]) : 0.5;
  vector<double> P = readf(argv[2], N*3); Grid G(P.data(), N, cell);
  if (mode == "cyl" || mode == "ids") {
    vector<double> C = readf(argv[4], nc*8); vector<double> out(nc*7, NAN); vector<uint8_t> cov; bool wc = (mode == "cyl" && argc > 7 && string(argv[7]) != "-");
    if (wc) { cov.assign(N, 0); FILE* fp = fopen(argv[7], "rb"); if (fp) { size_t r = fread(cov.data(), 1, N, fp); fclose(fp); if (r != N) cov.assign(N, 0); } }
    vector<vector<uint32_t>> pairs(omp_get_max_threads() * (mode == "ids"));
    #pragma omp parallel for schedule(dynamic, 64)
    for (long long i = 0; i < (long long)nc; i++) {
      const double* q = &C[i*8]; double c[3] = {q[0], q[1], q[2]}, n[3] = {q[3], q[4], q[5]}, r = q[6], h = q[7];
      double nn = sqrt(n[0]*n[0]+n[1]*n[1]+n[2]*n[2]); if (!(isfinite(nn) && nn > 0.5) || !isfinite(c[0])) { out[i*7] = 0; continue; }
      for (int k = 0; k < 3; k++) n[k] /= nn;
      double lo[3], hi[3]; for (int k = 0; k < 3; k++) { double e = fabs(n[k])*h + r*sqrt(max(0., 1 - n[k]*n[k])); lo[k] = c[k] - e; hi[k] = c[k] + e; }
      double s = 0, s2 = 0, sx = 0, sy = 0, sz = 0; long long m = 0; int tid = omp_get_thread_num();
      auto visit = [&](auto&& fn) { if (h > 4*cell) G.cyl(c, n, r, h, fn); else G.box(lo, hi, fn); };
      visit([&](uint32_t pi) {
        double d[3] = {P[3*pi]-c[0], P[3*pi+1]-c[1], P[3*pi+2]-c[2]}; double t = d[0]*n[0]+d[1]*n[1]+d[2]*n[2]; if (fabs(t) > h) return;
        double r2 = d[0]*d[0]+d[1]*d[1]+d[2]*d[2] - t*t; if (r2 > r*r) return;
        m++; s += t; s2 += t*t; sx += P[3*pi]; sy += P[3*pi+1]; sz += P[3*pi+2]; if (wc) cov[pi] = 1; if (mode == "ids") { pairs[tid].push_back((uint32_t)i); pairs[tid].push_back(pi); } });
      out[i*7] = m; if (m) { double mu = s/m; out[i*7+1] = mu; out[i*7+2] = m > 1 ? sqrt(max(0., (s2 - m*mu*mu)/(m-1))) : NAN; out[i*7+3] = sx/m; out[i*7+4] = sy/m; out[i*7+5] = sz/m; }
      out[i*7+6] = -1;
      if (m) { double gx = sx/m, gy = sy/m, gz = sz/m, best = -1; long long bi = -1;
        visit([&](uint32_t pi) {
          double d[3] = {P[3*pi]-c[0], P[3*pi+1]-c[1], P[3*pi+2]-c[2]}; double t = d[0]*n[0]+d[1]*n[1]+d[2]*n[2]; if (fabs(t) > h) return;
          double r2 = d[0]*d[0]+d[1]*d[1]+d[2]*d[2] - t*t; if (r2 > r*r) return;
          double e = (P[3*pi]-gx)*(P[3*pi]-gx) + (P[3*pi+1]-gy)*(P[3*pi+1]-gy) + (P[3*pi+2]-gz)*(P[3*pi+2]-gz);
          if (bi < 0 || e < best || (e == best && (long long)pi < bi)) { best = e; bi = pi; } });
        out[i*7+6] = (double)bi; }
    }
    if (mode == "ids") { FILE* fp = fopen(argv[6], "wb"); for (auto& v : pairs) fwrite(v.data(), 4, v.size(), fp); fclose(fp); return 0; }
    FILE* fp = fopen(argv[6], "wb"); fwrite(out.data(), 8, out.size(), fp); fclose(fp);
    if (wc) { FILE* g = fopen(argv[7], "wb"); fwrite(cov.data(), 1, N, g); fclose(g); }
  } else if (mode == "col") {
    vector<double> C = readf(argv[4], nc*13); vector<double> out(nc*4, 0); const double tau[2] = {0.15, 0.30};
    #pragma omp parallel for schedule(dynamic, 64)
    for (long long i = 0; i < (long long)nc; i++) {
      const double* q = &C[i*13]; double c[3] = {q[0], q[1], q[2]}, n[3] = {q[3], q[4], q[5]}, u[3] = {q[6], q[7], q[8]}, half = q[9], H = q[10], pos[2] = {q[11], q[12]};
      double nn = sqrt(n[0]*n[0]+n[1]*n[1]+n[2]*n[2]); if (!(isfinite(nn) && nn > 0.5) || !isfinite(c[0])) continue; for (int k = 0; k < 3; k++) n[k] /= nn;
      double un = u[0]*n[0]+u[1]*n[1]+u[2]*n[2]; for (int k = 0; k < 3; k++) u[k] -= un*n[k]; double ul = sqrt(u[0]*u[0]+u[1]*u[1]+u[2]*u[2]); for (int k = 0; k < 3; k++) u[k] /= ul;
      double v[3] = {n[1]*u[2]-n[2]*u[1], n[2]*u[0]-n[0]*u[2], n[0]*u[1]-n[1]*u[0]};
      double lo[3], hi[3]; for (int k = 0; k < 3; k++) { double e = fabs(n[k])*H + (fabs(u[k]) + fabs(v[k]))*half; lo[k] = c[k] - e; hi[k] = c[k] + e; }
      double cnt[4] = {0, 0, 0, 0};
      G.box(lo, hi, [&](uint32_t pi) {
        double d[3] = {P[3*pi]-c[0], P[3*pi+1]-c[1], P[3*pi+2]-c[2]}; double t = d[0]*n[0]+d[1]*n[1]+d[2]*n[2]; if (fabs(t) > H) return;
        if (fabs(d[0]*u[0]+d[1]*u[1]+d[2]*u[2]) > half || fabs(d[0]*v[0]+d[1]*v[1]+d[2]*v[2]) > half) return;
        for (int a = 0; a < 2; a++) { if (!isfinite(pos[a])) continue; for (int b = 0; b < 2; b++) if (fabs(t - pos[a]) <= tau[b]) cnt[a*2+b] += 1; } });
      for (int k = 0; k < 4; k++) out[i*4+k] = cnt[k];
    }
    FILE* fp = fopen(argv[6], "wb"); fwrite(out.data(), 8, out.size(), fp); fclose(fp);
  } else if (mode == "msf") {
    // 다중 스케일 차원성 한 크기: cores (nc×4: x y z radius) -> out nc×4: 둘레 점 수, p1 p2 p3 (고윳값 비율, 큰 차례, 합 1; 점 3개 미만이면 NaN)
    vector<double> C = readf(argv[4], nc*4); vector<double> out(nc*4, NAN);
    #pragma omp parallel for schedule(dynamic, 256)
    for (long long i = 0; i < (long long)nc; i++) {
      const double* q = &C[i*4]; double c[3] = {q[0], q[1], q[2]}, r = q[3]; double lo[3] = {c[0]-r, c[1]-r, c[2]-r}, hi[3] = {c[0]+r, c[1]+r, c[2]+r};
      double s[3] = {0, 0, 0}, ss[6] = {0, 0, 0, 0, 0, 0}; long long m = 0;
      G.box(lo, hi, [&](uint32_t pi) { double d[3] = {P[3*pi]-c[0], P[3*pi+1]-c[1], P[3*pi+2]-c[2]}; if (d[0]*d[0]+d[1]*d[1]+d[2]*d[2] > r*r) return;
        m++; s[0] += d[0]; s[1] += d[1]; s[2] += d[2]; ss[0] += d[0]*d[0]; ss[1] += d[1]*d[1]; ss[2] += d[2]*d[2]; ss[3] += d[0]*d[1]; ss[4] += d[0]*d[2]; ss[5] += d[1]*d[2]; });
      out[i*4] = m; if (m < 3) continue;
      double mu[3] = {s[0]/m, s[1]/m, s[2]/m}; double a = ss[0]/m - mu[0]*mu[0], b = ss[1]/m - mu[1]*mu[1], cc = ss[2]/m - mu[2]*mu[2], d = ss[3]/m - mu[0]*mu[1], e = ss[4]/m - mu[0]*mu[2], f = ss[5]/m - mu[1]*mu[2];
      // 대칭 3x3 고윳값(삼각 함수 풀이)
      double p1 = d*d + e*e + f*f, l[3];
      if (p1 < 1e-30) { l[0] = a; l[1] = b; l[2] = cc; }
      else { double qq = (a + b + cc)/3; double p2 = (a-qq)*(a-qq) + (b-qq)*(b-qq) + (cc-qq)*(cc-qq) + 2*p1; double p = sqrt(p2/6);
        double B[6] = {(a-qq)/p, (b-qq)/p, (cc-qq)/p, d/p, e/p, f/p}; double detB = B[0]*(B[1]*B[2]-B[5]*B[5]) - B[3]*(B[3]*B[2]-B[5]*B[4]) + B[4]*(B[3]*B[5]-B[1]*B[4]);
        double rr = detB/2; double phi = rr <= -1 ? M_PI/3 : (rr >= 1 ? 0 : acos(rr)/3); l[0] = qq + 2*p*cos(phi); l[2] = qq + 2*p*cos(phi + 2*M_PI/3); l[1] = 3*qq - l[0] - l[2]; }
      sort(l, l+3, greater<double>()); for (int k = 0; k < 3; k++) l[k] = max(0., l[k]); double t = l[0] + l[1] + l[2]; if (t <= 0) continue;
      for (int k = 0; k < 3; k++) out[i*4+1+k] = l[k]/t;
    }
    FILE* fp = fopen(argv[6], "wb"); fwrite(out.data(), 8, out.size(), fp); fclose(fp);
  } else { fprintf(stderr, "mode\n"); return 2; }
  return 0;
}

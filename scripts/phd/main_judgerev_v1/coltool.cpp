// PHD-MAIN-JUDGEREV-v1 덧붙임 3: 기둥 다섯 설정을 한 번에 센다(CPU, KD 나무 = JUDGEEVAL evcols.cpp 와 같은 나무·같은 차례).
// usage: coltool <mode> points offset count f4|f8 cores.bin nc out.bin
//  points: .npy (offset = 머리 길이) 또는 날 f8 파일(offset 0). 같은 점 파일이면 나무와 지나는 차례가 evcols·jrtool 과 같아 평균의 합 차례도 같다.
//  mode col : core = c(3) n(3) u(3) shape hu hv rad0 L0 Lmain Lshort Llong   (17), 창 W = 환경 COL_W (기본 0.15)
//     t = (p − c)·n, 옆 거리² = |p − c − t n|².
//     설정 s: 0 원(rad0, |t|<=L0) · 1 원(0.125, |t|<=Lmain) · 2 밑면(|t|<=Lmain) · 3 밑면(|t|<=Lshort) · 4 밑면(|t|<=Llong)
//     밑면: shape 1 = 면 위 사각형 |(p−c)·u|<=hu, |(p−c)·v|<=hv (u 는 n 에 직교화, v = n x u)
//           shape 2 = 수평 격자 칸을 면으로 올린 것: p' = p − t n 의 |x − c.x|<=hu, |y − c.y|<=hv
//     -> out per core: 설정마다 (n, mean t, sd t (ddof 1), n(|t|<=W), mean(|t|<=W), n(|t − mean|<=W) (n>=4 일 때, 아니면 0))  = 30,
//        설정 4 안 |t| > 2.5, 5, 10, 20 인 점 수 = 4  -> 34 doubles
//     $COL_IDS 가 있으면 (core, point, mask) u32 셋: COL_MEMBER=1 이면 기둥 안 모든 점(mask = 설정 비트),
//        아니면 창 안 점(mask 비트 s = 설정 s 에서 n>=4 이고 |t − mean_s|<=W)
//  mode hit : 다른 면까지 거리(t28). points = 면 조각 중심, attr = $COL_ATTR (조각마다 m(3) t1(3) half surf = 8 f8)
//     core = p(3) n(3) H surf_self  (8) -> out: 가장 작은 s > 0.01, 가장 큰 s < −0.01 (축 p + s n 이 조각 사각형(half) 안에서 만나는 곳,
//        |m.n| >= 0.05, surf != surf_self, |s| <= H), 없으면 NaN  (2 doubles)
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <numeric>
#include <string>
#include <vector>
#include <stdexcept>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <omp.h>
using V = std::array<double,3>;
static double dot(const V&a,const V&b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static V cross(const V&a,const V&b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
struct Node{uint32_t lo,hi;int left=-1,right=-1;V lower,upper;};
struct Tree{
 const void*xyz;bool f64;std::vector<uint32_t> idx;std::vector<Node> nodes;
 double val(size_t i)const{return f64?static_cast<const double*>(xyz)[i]:static_cast<const float*>(xyz)[i];}
 V pt(uint32_t p)const{return {val(3ull*p),val(3ull*p+1),val(3ull*p+2)};}
 Tree(const void*x,size_t N,bool dp):xyz(x),f64(dp),idx(N){
  if(N>UINT32_MAX)throw std::runtime_error("too many points");
  std::iota(idx.begin(),idx.end(),0);V a={1e100,1e100,1e100},b={-1e100,-1e100,-1e100};
  for(size_t i=0;i<N;i++)for(int k=0;k<3;k++){double v=val(3*i+k);if(!std::isfinite(v))throw std::runtime_error("nonfinite");a[k]=std::min(a[k],v);b[k]=std::max(b[k],v);}
  nodes.reserve(N/16+1);if(N)build(0,N,a,b);}
 int build(uint32_t lo,uint32_t hi,V a,V b){
  int id=nodes.size();nodes.push_back({lo,hi,-1,-1,a,b});if(hi-lo<=48)return id;
  int axis=0;for(int k=1;k<3;k++)if(b[k]-a[k]>b[axis]-a[axis])axis=k;
  uint32_t mid=lo+(hi-lo)/2;
  std::nth_element(idx.begin()+lo,idx.begin()+mid,idx.begin()+hi,[&](uint32_t i,uint32_t j){double x=val(3ull*i+axis),y=val(3ull*j+axis);return x<y||(x==y&&i<j);});
  double split=val(3ull*idx[mid]+axis);V al=a,bl=b;bl[axis]=split;al[axis]=split;
  int l=build(lo,mid,a,bl),r=build(mid,hi,al,b);nodes[id].left=l;nodes[id].right=r;return id;}
 template<class F> void box(int id,const V&c,const V axes[3],const double lim[3],F&&f)const{
  const Node&q=nodes[id];V mid,h;for(int k=0;k<3;k++){mid[k]=(q.lower[k]+q.upper[k])*.5-c[k];h[k]=(q.upper[k]-q.lower[k])*.5;}
  for(int j=0;j<3;j++){double span=0;for(int k=0;k<3;k++)span+=std::abs(axes[j][k])*h[k];if(std::abs(dot(mid,axes[j]))>lim[j]+span+1e-8)return;}
  if(q.left>=0){box(q.left,c,axes,lim,f);box(q.right,c,axes,lim,f);return;}
  for(uint32_t j=q.lo;j<q.hi;j++){V p=pt(idx[j]);V d={p[0]-c[0],p[1]-c[1],p[2]-c[2]};f(d,p,idx[j]);}}
};
static void perp(const V&n,V&u,V&v){V axis=std::abs(n[2])<.9?V{0,0,1}:V{1,0,0};u=cross(axis,n);double un=std::sqrt(dot(u,u));for(double&x:u)x/=un;v=cross(n,u);}
std::vector<std::vector<uint32_t>> PAIRS;
int main(int argc,char**argv){try{PAIRS.resize(omp_get_max_threads());
 if(argc!=9){std::cerr<<"mode points offset count f4|f8 cores.bin nc out.bin\n";return 2;}
 std::string mode=argv[1],path=argv[2];size_t off=std::stoull(argv[3]),N=std::stoull(argv[4]),nc=std::stoull(argv[7]);bool f64=std::string(argv[5])=="f8";
 int fd=open(path.c_str(),O_RDONLY);if(fd<0)throw std::runtime_error("open points");struct stat st;fstat(fd,&st);
 if(off+N*3*(f64?8:4)>size_t(st.st_size))throw std::runtime_error("point size");
 void*map=mmap(nullptr,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(map==MAP_FAILED)throw std::runtime_error("mmap");
 Tree tree(static_cast<const char*>(map)+off,N,f64);
 int cw=mode=="col"?17:(mode=="hit"?8:0),ow=mode=="col"?34:2;if(!cw)throw std::runtime_error("mode");
 std::vector<double> cores(nc*cw),out(nc*ow,NAN),A;
 {std::ifstream f(argv[6],std::ios::binary);f.read(reinterpret_cast<char*>(cores.data()),cores.size()*8);if(!f)throw std::runtime_error("short cores");}
 const char*ids=getenv("COL_IDS");bool member=getenv("COL_MEMBER")&&std::string(getenv("COL_MEMBER"))=="1";
 if(mode=="hit"){A.resize(N*8);std::ifstream f(getenv("COL_ATTR"),std::ios::binary);f.read(reinterpret_cast<char*>(A.data()),A.size()*8);if(!f)throw std::runtime_error("short attr");}
 #pragma omp parallel for schedule(dynamic,256)
 for(long long i=0;i<(long long)nc;i++){
  const double*q=&cores[i*cw];double*o=&out[i*ow];V c={q[0],q[1],q[2]},n={q[3],q[4],q[5]};double nn=std::sqrt(dot(n,n));
  if(!(std::isfinite(nn)&&std::abs(nn-1.)<1e-6)||!std::isfinite(c[0])){if(mode=="col")for(int s=0;s<5;s++){o[6*s]=0;o[6*s+3]=0;o[6*s+5]=0;}continue;}
  if(mode=="hit"){double H=q[6];long self=(long)q[7];V u,v;perp(n,u,v);V axes[3]={n,u,v};double lim[3]={H+1.,1.,1.};double sp=NAN,sn=NAN;
   if(N)tree.box(0,c,axes,lim,[&](const V&,const V&pc,uint32_t pi){const double*a=&A[8ull*pi];if((long)a[7]==self)return;V m={a[0],a[1],a[2]},t1={a[3],a[4],a[5]};double half=a[6];double mn=dot(m,n);if(std::abs(mn)<0.05)return;
    double s=(m[0]*(pc[0]-c[0])+m[1]*(pc[1]-c[1])+m[2]*(pc[2]-c[2]))/mn;if(std::abs(s)>H||std::abs(s)<=0.01)return;
    double tm=dot(t1,m);V uu={t1[0]-tm*m[0],t1[1]-tm*m[1],t1[2]-tm*m[2]};double ul=std::sqrt(dot(uu,uu));if(!(ul>1e-9)){V a2,b2;perp(m,a2,b2);uu=a2;}else for(double&x:uu)x/=ul;V vv=cross(m,uu);
    V x={c[0]+s*n[0]-pc[0],c[1]+s*n[1]-pc[1],c[2]+s*n[2]-pc[2]};if(std::abs(dot(x,uu))>half||std::abs(dot(x,vv))>half)return;
    if(s>0){if(!std::isfinite(sp)||s<sp)sp=s;}else{if(!std::isfinite(sn)||s>sn)sn=s;}});
   o[0]=sp;o[1]=sn;continue;}
  V u={q[6],q[7],q[8]};int shape=(int)q[9];double hu=q[10],hv=q[11],rad0=q[12];
  static const double W=getenv("COL_W")?atof(getenv("COL_W")):0.15;
  double L[5]={q[13],q[14],q[14],q[15],q[16]};
  double un_=dot(u,n);for(int k=0;k<3;k++)u[k]-=un_*n[k];double un=std::sqrt(dot(u,u));V v;if(!(un>1e-9)){perp(n,u,v);}else{for(double&x:u)x/=un;v=cross(n,u);}
  double Lm=*std::max_element(L,L+5);V axes[3];double lim[3];
  if(shape==1){axes[0]=n;axes[1]=u;axes[2]=v;lim[0]=Lm;lim[1]=std::max({hu,rad0,.125});lim[2]=std::max({hv,rad0,.125});}
  else{V a,b;perp(n,a,b);axes[0]=n;axes[1]=a;axes[2]=b;double R=std::sqrt(hu*hu+hv*hv)/std::max(std::abs(n[2]),.05)+1e-6;R=std::max({R,rad0,.125});lim[0]=Lm;lim[1]=R;lim[2]=R;}
  std::vector<double> T[5];std::vector<uint32_t> P[5];long reach[4]={0,0,0,0};
  if(N)tree.box(0,c,axes,lim,[&](const V&d,const V&,uint32_t pi){double tt=dot(d,n);if(std::abs(tt)>Lm)return;double r2=0;for(int k=0;k<3;k++){double e=d[k]-tt*n[k];r2+=e*e;}
   bool inb;if(shape==1)inb=std::abs(dot(d,u))<=hu&&std::abs(dot(d,v))<=hv;else{double px=d[0]-tt*n[0],py=d[1]-tt*n[1];inb=std::abs(px)<=hu&&std::abs(py)<=hv;}
   bool in[5]={r2<=rad0*rad0&&std::abs(tt)<=L[0],r2<=.125*.125&&std::abs(tt)<=L[1],inb&&std::abs(tt)<=L[2],inb&&std::abs(tt)<=L[3],inb&&std::abs(tt)<=L[4]};
   for(int s=0;s<5;s++)if(in[s]){T[s].push_back(tt);P[s].push_back(pi);}
   if(in[4]){double a=std::abs(tt);if(a>2.5)reach[0]++;if(a>5)reach[1]++;if(a>10)reach[2]++;if(a>20)reach[3]++;}});
  std::vector<uint32_t> mk;std::vector<uint32_t> pts;
  for(int s=0;s<5;s++){auto&t=T[s];double*oo=o+6*s;oo[0]=t.size();oo[3]=0;oo[5]=0;
   if(!t.empty()){double m=0;for(double x:t)m+=x;m/=t.size();double vv=0;for(double x:t)vv+=(x-m)*(x-m);oo[1]=m;oo[2]=t.size()>1?std::sqrt(vv/(t.size()-1)):NAN;
    double mw=0;long nw=0;for(double x:t)if(std::abs(x)<=W){mw+=x;nw++;}oo[3]=nw;oo[4]=nw?mw/nw:NAN;
    if(t.size()>=4){long nm=0;for(size_t j=0;j<t.size();j++)if(std::abs(t[j]-m)<=W){nm++;if(ids&&!member){pts.push_back(P[s][j]);mk.push_back(1u<<s);}}oo[5]=nm;}}
   if(ids&&member)for(auto pi:P[s]){pts.push_back(pi);mk.push_back(1u<<s);}}
  for(int k=0;k<4;k++)o[30+k]=reach[k];
  if(ids&&!pts.empty()){std::vector<size_t> ord(pts.size());std::iota(ord.begin(),ord.end(),0);std::stable_sort(ord.begin(),ord.end(),[&](size_t a,size_t b){return pts[a]<pts[b];});
   auto&Lp=PAIRS[omp_get_thread_num()];size_t j=0;while(j<ord.size()){uint32_t p=pts[ord[j]];uint32_t m=0;while(j<ord.size()&&pts[ord[j]]==p){m|=mk[ord[j]];j++;}Lp.push_back((uint32_t)i);Lp.push_back(p);Lp.push_back(m);}}
 }
 if(ids){std::ofstream g(ids,std::ios::binary);for(auto&Lp:PAIRS)g.write((char*)Lp.data(),Lp.size()*4);}
 std::ofstream f(argv[8],std::ios::binary);f.write(reinterpret_cast<char*>(out.data()),out.size()*8);return 0;
 }catch(std::exception&e){std::cerr<<"coltool: "<<e.what()<<"\n";return 1;}}

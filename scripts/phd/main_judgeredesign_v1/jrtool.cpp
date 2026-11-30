// PHD-MAIN-JUDGEREV-v1: CPU queries (묶음 카: env JR_TIME_FILE 이 있으면 "mode N nc 나무만들기초 찾기초" 한 줄을 덧붙임, 값은 같음) on a KD tree (Tree = JUDGEEVAL-v1 evcols.cpp, oriented-box pruning). No GPU.
// usage: jrtool <mode> pts.bin N attr.bin|- cores.bin nc out.bin      (all files raw little-endian float64; pts N x 3)
//  own : cores c(3) n(3) t1(3) half H   (square column |t|<=H, |u|,|v|<=half)        -> out PER POINT: core index of the column with min |t| (-1 none), that |t|
//  acc : attr = point normals N x 3; cores p(3) n(3) r H cosmin flo fhi fr
//        -> out per core: signed t of min |t| among points in the cylinder (lateral <= r, |t| <= H) whose normal . n >= cosmin (NaN none),
//           number of such points, number of points (any normal) with flo < t <= fhi and lateral <= fr ("front")
//  comp: attr = piece normal(3) t1(3) N x 6, pts = piece centres; cores p(3) n(3) r H cosmin half
//        -> out per core: signed s of min |s| over pieces with m . n >= cosmin (and |m . n| >= 0.05) whose plane meets the axis at x = p + s n, |s| <= H,
//           with |(x - c) . u_m| <= half + r and |(x - c) . v_m| <= half + r (u_m = t1 made orthogonal to m, v_m = m x u_m); piece index (-1 none)
//  cosmin: >= 0 signed (m.n >= cosmin), in [-1,0) unsigned (|m.n| >= -cosmin), < -1 no condition
//  cyl : cores c(3) n(3) r H w   -> out per core: n, mean t, sd t (ddof 1), n with |t| <= w, mean of those t
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <numeric>
#include <string>
#include <vector>
#include <chrono>
#include <cstdlib>
#include <stdexcept>
#include <omp.h>
using V = std::array<double,3>;
static double dot(const V&a,const V&b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static V cross(const V&a,const V&b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
struct Node{uint32_t lo,hi;int left=-1,right=-1;V lower,upper;};
struct Tree{
 const double*xyz;std::vector<uint32_t> idx;std::vector<Node> nodes;
 V pt(uint32_t p)const{return {xyz[3ull*p],xyz[3ull*p+1],xyz[3ull*p+2]};}
 Tree(const double*x,size_t N):xyz(x),idx(N){
  if(N>UINT32_MAX)throw std::runtime_error("too many points");
  std::iota(idx.begin(),idx.end(),0);V a={1e100,1e100,1e100},b={-1e100,-1e100,-1e100};
  for(size_t i=0;i<N;i++)for(int k=0;k<3;k++){double v=xyz[3*i+k];if(!std::isfinite(v))throw std::runtime_error("nonfinite");a[k]=std::min(a[k],v);b[k]=std::max(b[k],v);}
  nodes.reserve(N/16+1);if(N)build(0,N,a,b);}
 int build(uint32_t lo,uint32_t hi,V a,V b){
  int id=nodes.size();nodes.push_back({lo,hi,-1,-1,a,b});if(hi-lo<=48)return id;
  int axis=0;for(int k=1;k<3;k++)if(b[k]-a[k]>b[axis]-a[axis])axis=k;
  uint32_t mid=lo+(hi-lo)/2;
  std::nth_element(idx.begin()+lo,idx.begin()+mid,idx.begin()+hi,[&](uint32_t i,uint32_t j){double x=xyz[3ull*i+axis],y=xyz[3ull*j+axis];return x<y||(x==y&&i<j);});
  double split=xyz[3ull*idx[mid]+axis];V al=a,bl=b;bl[axis]=split;al[axis]=split;
  int l=build(lo,mid,a,bl),r=build(mid,hi,al,b);nodes[id].left=l;nodes[id].right=r;return id;}
 template<class F> void box(int id,const V&c,const V axes[3],const double lim[3],F&&f)const{
  const Node&q=nodes[id];V mid,h;for(int k=0;k<3;k++){mid[k]=(q.lower[k]+q.upper[k])*.5-c[k];h[k]=(q.upper[k]-q.lower[k])*.5;}
  for(int j=0;j<3;j++){double span=0;for(int k=0;k<3;k++)span+=std::abs(axes[j][k])*h[k];if(std::abs(dot(mid,axes[j]))>lim[j]+span+1e-8)return;}
  if(q.left>=0){box(q.left,c,axes,lim,f);box(q.right,c,axes,lim,f);return;}
  for(uint32_t j=q.lo;j<q.hi;j++){V p=pt(idx[j]);V d={p[0]-c[0],p[1]-c[1],p[2]-c[2]};f(d,idx[j]);}}
};
static void perp(const V&n,V&u,V&v){V axis=std::abs(n[2])<.9?V{0,0,1}:V{1,0,0};u=cross(axis,n);double un=std::sqrt(dot(u,u));for(double&x:u)x/=un;v=cross(n,u);}
static std::vector<double> readf(const char*fn,size_t n){std::vector<double> a(n);std::ifstream f(fn,std::ios::binary);f.read(reinterpret_cast<char*>(a.data()),n*8);if(!f)throw std::runtime_error(std::string("short ")+fn);return a;}
int main(int argc,char**argv){
 try{
  if(argc!=8)throw std::runtime_error("args");
  std::string mode=argv[1];size_t N=std::stoull(argv[3]),nc=std::stoull(argv[6]);
  int cw=mode=="own"?11:(mode=="acc"?12:(mode=="comp"?10:(mode=="cyl"?9:0)));int aw=mode=="acc"?3:(mode=="comp"?6:0);
  if(!cw)throw std::runtime_error("mode");
  std::vector<double> P=readf(argv[2],N*3),A,C=readf(argv[5],nc*cw);if(aw)A=readf(argv[4],N*aw);
  auto T0=std::chrono::steady_clock::now();Tree tree(P.data(),N);auto T1=std::chrono::steady_clock::now();
  auto tlog=[&](){const char*tf=std::getenv("JR_TIME_FILE");if(!tf)return;double b=std::chrono::duration<double>(T1-T0).count(),q=std::chrono::duration<double>(std::chrono::steady_clock::now()-T1).count();std::ofstream g(tf,std::ios::app);g<<mode<<" "<<N<<" "<<nc<<" "<<b<<" "<<q<<"\n";};
  if(mode=="own"){
   std::vector<std::atomic<uint64_t>> best(N);for(auto&b:best)b.store(UINT64_MAX);
   #pragma omp parallel for schedule(dynamic,256)
   for(long long i=0;i<(long long)nc;i++){const double*q=&C[i*cw];V c={q[0],q[1],q[2]},n={q[3],q[4],q[5]},u={q[6],q[7],q[8]};double half=q[9],H=q[10];
    double nn=std::sqrt(dot(n,n));if(!(std::isfinite(nn)&&std::abs(nn-1.)<1e-6)||!std::isfinite(c[0]))continue;
    double un_=dot(u,n);for(int k=0;k<3;k++)u[k]-=un_*n[k];double un=std::sqrt(dot(u,u));if(!(un>1e-9)){V a,b;perp(n,a,b);u=a;}else for(double&x:u)x/=un;
    V v=cross(n,u);V axes[3]={n,u,v};double lim[3]={H,half,half};
    if(N)tree.box(0,c,axes,lim,[&](const V&d,uint32_t pi){double tt=dot(d,n);if(std::abs(tt)>H)return;if(std::abs(dot(d,u))>half||std::abs(dot(d,v))>half)return;
     float ft=(float)std::abs(tt);uint32_t bits;std::memcpy(&bits,&ft,4);uint64_t key=((uint64_t)bits<<32)|(uint64_t)(uint32_t)i;
     uint64_t cur=best[pi].load();while(key<cur&&!best[pi].compare_exchange_weak(cur,key)){}});}
   std::vector<double> out(N*2);for(size_t p=0;p<N;p++){uint64_t k=best[p].load();if(k==UINT64_MAX){out[2*p]=-1;out[2*p+1]=NAN;}else{uint32_t bits=(uint32_t)(k>>32);float ft;std::memcpy(&ft,&bits,4);out[2*p]=(double)(uint32_t)(k&0xffffffffu);out[2*p+1]=ft;}}
   tlog();std::ofstream f(argv[7],std::ios::binary);f.write(reinterpret_cast<char*>(out.data()),out.size()*8);return 0;}
  int ow=mode=="acc"?3:(mode=="comp"?2:5);std::vector<double> out(nc*ow,NAN);
  #pragma omp parallel for schedule(dynamic,256)
  for(long long i=0;i<(long long)nc;i++){const double*q=&C[i*cw];double*o=&out[i*ow];V p={q[0],q[1],q[2]},n={q[3],q[4],q[5]};
   double nn=std::sqrt(dot(n,n));if(!(std::isfinite(nn)&&std::abs(nn-1.)<1e-6)||!std::isfinite(p[0]))continue;
   V u,v;perp(n,u,v);V axes[3]={n,u,v};
   if(mode=="acc"){double r=q[6],H=q[7],cm=q[8],flo=q[9],fhi=q[10],fr=q[11];double rm=std::max(r,fr),Hm=std::max(H,fhi);double lim[3]={Hm,rm,rm};
    double bt=NAN;long cnt=0,fc=0;
    if(N)tree.box(0,p,axes,lim,[&](const V&d,uint32_t pi){double tt=dot(d,n);double r2=0;for(int k=0;k<3;k++){double e=d[k]-tt*n[k];r2+=e*e;}
     if(tt>flo&&tt<=fhi&&r2<=fr*fr)fc++;
     if(std::abs(tt)>H||r2>r*r)return;const double*m=&A[3ull*pi];double cn_=m[0]*n[0]+m[1]*n[1]+m[2]*n[2];if(cm>=0?(cn_<cm):(cm>=-1?(std::abs(cn_)<-cm):false))return;cnt++;if(!std::isfinite(bt)||std::abs(tt)<std::abs(bt))bt=tt;});
    o[0]=bt;o[1]=cnt;o[2]=fc;continue;}
   if(mode=="comp"){double r=q[6],H=q[7],cm=q[8],half=q[9];double w=(half+r)*1.5+1e-6;double lim[3]={H+2.,w,w};double bs=NAN;long bi=-1;
    if(N)tree.box(0,p,axes,lim,[&](const V&,uint32_t pi){const double*a=&A[6ull*pi];V m={a[0],a[1],a[2]},t1={a[3],a[4],a[5]};double mn=dot(m,n);bool rej=cm>=0?(mn<cm):(cm>=-1?(std::abs(mn)<-cm):false);if(rej||std::abs(mn)<0.05)return;
     V c=tree.pt(pi);double s=(m[0]*(c[0]-p[0])+m[1]*(c[1]-p[1])+m[2]*(c[2]-p[2]))/mn;if(std::abs(s)>H)return;
     double tm=dot(t1,m);V uu={t1[0]-tm*m[0],t1[1]-tm*m[1],t1[2]-tm*m[2]};double ul=std::sqrt(dot(uu,uu));if(!(ul>1e-9)){V a2,b2;perp(m,a2,b2);uu=a2;}else for(double&x:uu)x/=ul;V vv=cross(m,uu);
     V x={p[0]+s*n[0]-c[0],p[1]+s*n[1]-c[1],p[2]+s*n[2]-c[2]};if(std::abs(dot(x,uu))>half+r||std::abs(dot(x,vv))>half+r)return;
     if(!std::isfinite(bs)||std::abs(s)<std::abs(bs)||(std::abs(s)==std::abs(bs)&&(long)pi<bi)){bs=s;bi=pi;}});
    o[0]=bs;o[1]=bi;continue;}
   {double r=q[6],H=q[7],w=q[8];double lim[3]={H,r,r};std::vector<double> t;
    if(N)tree.box(0,p,axes,lim,[&](const V&d,uint32_t){double tt=dot(d,n);if(std::abs(tt)>H)return;double r2=0;for(int k=0;k<3;k++){double e=d[k]-tt*n[k];r2+=e*e;}if(r2<=r*r)t.push_back(tt);});
    o[0]=t.size();o[3]=0;if(!t.empty()){double m=0;for(double x:t)m+=x;m/=t.size();double vv=0;for(double x:t)vv+=(x-m)*(x-m);o[1]=m;o[2]=t.size()>1?std::sqrt(vv/(t.size()-1)):NAN;
     double mw=0;long nw=0;for(double x:t)if(std::abs(x)<=w){mw+=x;nw++;}o[3]=nw;o[4]=nw?mw/nw:NAN;}}
  }
  tlog();std::ofstream f(argv[7],std::ios::binary);f.write(reinterpret_cast<char*>(out.data()),out.size()*8);return 0;
 }catch(std::exception&e){std::cerr<<"jrtool: "<<e.what()<<"\n";return 1;}
}

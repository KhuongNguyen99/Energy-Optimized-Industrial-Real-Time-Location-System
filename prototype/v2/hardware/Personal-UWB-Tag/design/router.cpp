// Grid router: conservative rounded segment clearances; SMD via exclusion;
// diagonal corner checks; connected-tree routing; three ordering attempts.
#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <queue>
#include <set>
#include <vector>
using namespace std;
constexpr double STEP=.05, CLEAR=.13, SAFE=.036, TRACE=.15, VIA=.50;
struct Pad {int net; double x,y,w,h; int th;};
struct Track {int net,layer; double width,x1,y1,x2,y2;};
struct Via {int net; double x,y;};
struct Node {int f,g,id; bool operator<(const Node& b)const{return f>b.f || (f==b.f && g<b.g);}};
struct Result {vector<Track> tracks; vector<Via> vias; vector<pair<int,int>> failed;};
vector<Pad> pads; vector<vector<int>> groups;
vector<int> plane,power,sensitive;
int NX,NY,N,NN; double BW,BH;
array<vector<int>,2> block,viaBlock,tree;
vector<unsigned char> noVia;
vector<int> dist,parent,stamp; int epoch=0;
Result result;
int coord(double a){return (int)lround(a/STEP);}
int at(int x,int y){return y*NX+x;}
int cell(double x,double y){return at(coord(x),coord(y));}
int owner(int a,int n){return a==0?n:(a==n?a:-1);}
bool freeCell(int a,int net){return a==0 || a==net;}
bool bounds(int x,int y,double radius=.075){
 double xx=x*STEP,yy=y*STEP;
 bool antenna=xx+radius>=9.8&&xx-radius<=32.2&&yy-radius<=5.25;
 return !antenna && xx>=.45+radius && xx<=BW-.45-radius && yy>=1.0+radius && yy<=BH-.45-radius;
}
void rect(vector<int>& dst,double x,double y,double w,double h,double grow,int net){
 int x0=max(0,(int)floor((x-w/2-grow)/STEP)), x1=min(NX-1,(int)ceil((x+w/2+grow)/STEP));
 int y0=max(0,(int)floor((y-h/2-grow)/STEP)), y1=min(NY-1,(int)ceil((y+h/2+grow)/STEP));
 for(int yy=y0;yy<=y1;++yy)for(int xx=x0;xx<=x1;++xx)dst[at(xx,yy)]=owner(dst[at(xx,yy)],net);
}
double segmentDistance(double px,double py,double x1,double y1,double x2,double y2){
 double dx=x2-x1,dy=y2-y1,den=dx*dx+dy*dy;
 double t=den>0?max(0.,min(1.,((px-x1)*dx+(py-y1)*dy)/den)):0.;
 return hypot(px-x1-t*dx,py-y1-t*dy);
}
void segmentRaster(vector<int>& dst,double x1,double y1,double x2,double y2,double radius,int net){
 int xa=max(0,(int)floor((min(x1,x2)-radius)/STEP)),xb=min(NX-1,(int)ceil((max(x1,x2)+radius)/STEP));
 int ya=max(0,(int)floor((min(y1,y2)-radius)/STEP)),yb=min(NY-1,(int)ceil((max(y1,y2)+radius)/STEP));
 for(int y=ya;y<=yb;++y)for(int x=xa;x<=xb;++x)
  if(segmentDistance(x*STEP,y*STEP,x1,y1,x2,y2)<=radius)dst[at(x,y)]=owner(dst[at(x,y)],net);
}
bool available(int x,int y,int layer,int net){return bounds(x,y)&&freeCell(block[layer][at(x,y)],net);}
bool viaAllowed(int c,int net){
 int x=c%NX,y=c/NX;
 return bounds(x,y,VIA/2)&&!noVia[c]&&freeCell(viaBlock[0][c],net)&&freeCell(viaBlock[1][c],net);
}
void addTrack(int net,int layer,double width,double x1,double y1,double x2,double y2){
 if(hypot(x2-x1,y2-y1)<.00001)return;
 result.tracks.push_back({net,layer,width,x1,y1,x2,y2});
 segmentRaster(block[layer],x1,y1,x2,y2,width/2+TRACE/2+CLEAR+SAFE,net);
 segmentRaster(viaBlock[layer],x1,y1,x2,y2,width/2+VIA/2+CLEAR+SAFE,net);
 segmentRaster(tree[layer],x1,y1,x2,y2,.021,net);
}
void addVia(int net,int c){
 double x=(c%NX)*STEP,y=(c/NX)*STEP;
 for(const auto& v:result.vias)if(v.net==net&&abs(v.x-x)<.001&&abs(v.y-y)<.001)return;
 result.vias.push_back({net,x,y});
 for(int l=0;l<2;++l){
  segmentRaster(block[l],x,y,x,y,VIA/2+TRACE/2+CLEAR+SAFE,net);
  segmentRaster(viaBlock[l],x,y,x,y,VIA+CLEAR+SAFE,net);
  tree[l][c]=net;
 }
}
bool canWide(int net,int layer,double x1,double y1,double x2,double y2){
 int steps=max(1,(int)ceil(hypot(x2-x1,y2-y1)/STEP));
 for(int i=0;i<=steps;++i){int x=coord(x1+(x2-x1)*i/steps),y=coord(y1+(y2-y1)*i/steps);
  for(int dx=-1;dx<=1;++dx)for(int dy=-1;dy<=1;++dy)
   if(!bounds(x+dx,y+dy,.125)||!freeCell(block[layer][at(x+dx,y+dy)],net))return false;
 }
 return true;
}
void initialize(){
 for(int l=0;l<2;++l){block[l].assign(N,0);viaBlock[l].assign(N,0);tree[l].assign(N,0);}
 noVia.assign(N,0);result=Result();
 for(const Pad& p:pads){
  for(int l=0;l<(p.th?2:1);++l){
   rect(block[l],p.x,p.y,p.w,p.h,TRACE/2+CLEAR+SAFE,p.net);
   rect(viaBlock[l],p.x,p.y,p.w,p.h,VIA/2+CLEAR+SAFE,p.net);
  }
  // A full 0.13 mm gap from SMD copper to a via's annulus, even same-net.
  if(!p.th){
   int x0=max(0,(int)floor((p.x-p.w/2-VIA/2-CLEAR-SAFE)/STEP));
   int x1=min(NX-1,(int)ceil((p.x+p.w/2+VIA/2+CLEAR+SAFE)/STEP));
   int y0=max(0,(int)floor((p.y-p.h/2-VIA/2-CLEAR-SAFE)/STEP));
   int y1=min(NY-1,(int)ceil((p.y+p.h/2+VIA/2+CLEAR+SAFE)/STEP));
   for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x)noVia[at(x,y)]=1;
  }
 }
}
vector<int> findPath(int start,int net,const vector<int>& goals,bool toPlane,int maxExpand=500000,bool allowVias=true){
 ++epoch;priority_queue<Node> q;
 int minx=NX,miny=NY,maxx=0,maxy=0;
 for(int c:goals){minx=min(minx,c%NX);maxx=max(maxx,c%NX);miny=min(miny,c/NX);maxy=max(maxy,c/NX);}
 auto heuristic=[&](int id){if(toPlane)return 0;int c=id%N,x=c%NX,y=c/NX;
  int dx=max({minx-x,0,x-maxx}),dy=max({miny-y,0,y-maxy});return 10*max(dx,dy)+4*min(dx,dy);};
 auto push=[&](int id,int g,int prev){if(stamp[id]!=epoch||g<dist[id]){stamp[id]=epoch;dist[id]=g;parent[id]=prev;q.push({g+heuristic(id),g,id});}};
 push(start,0,-1);
 // Through-hole source is available on both signal layers without a new via.
 if(freeCell(block[1][start%N],net)&&!noVia[start%N]){
  for(const Pad& p:pads)if(p.th&&p.net==net&&cell(p.x,p.y)==start%N){push(start%N+N,0,-1);break;}
 }
 static const int dx[8]={1,0,-1,0,1,-1,-1,1},dy[8]={0,1,0,-1,1,1,-1,-1};
 int count=0,end=-1;
 while(!q.empty()&&count++<maxExpand){
  Node n=q.top();q.pop();if(stamp[n.id]!=epoch||n.g!=dist[n.id])continue;
  int layer=n.id/N,c=n.id%N,x=c%NX,y=c/NX;
  bool goal=tree[layer][c]==net;
  if(toPlane&&viaAllowed(c,net))goal=true;
  if(goal){end=n.id;break;}
  if(toPlane&&n.g>1200)continue; // Maximum 6 mm plane escape before explicit failure.
  for(int d=0;d<8;++d){int xx=x+dx[d],yy=y+dy[d];
   if(!available(xx,yy,layer,net))continue;
   if(d>=4&&(!available(x+dx[d],y,layer,net)||!available(x,y+dy[d],layer,net)))continue;
   push(layer*N+at(xx,yy),n.g+(d<4?10:14),n.id);
  }
  if(!toPlane&&allowVias&&viaAllowed(c,net))push((1-layer)*N+c,n.g+350,n.id);
 }
 if(end<0)return {};
 vector<int> path;for(int id=end;id>=0;id=parent[id])path.push_back(id);
 reverse(path.begin(),path.end());return path;
}
void markPad(int idx){
 const Pad& p=pads[idx];int c=cell(p.x,p.y);
 // Only pad centre used as a goal; raw copper does not imply connection to plane.
 tree[0][c]=p.net;if(p.th)tree[1][c]=p.net;
}
void emitPath(int idx,const vector<int>& path,bool toPlane){
 const Pad& p=pads[idx];int start=path.front(),last=start;
 double sx=(start%N%NX)*STEP,sy=(start%N/NX)*STEP;
 addTrack(p.net,start/N,TRACE,p.x,p.y,sx,sy);
 int direction=0;
 auto emit=[&](int a,int b){double x1=(a%N%NX)*STEP,y1=(a%N/NX)*STEP,x2=(b%N%NX)*STEP,y2=(b%N/NX)*STEP;
  double width=TRACE;
  if(power[p.net]&&hypot(x2-x1,y2-y1)>.6&&canWide(p.net,a/N,x1,y1,x2,y2))width=.25;
  addTrack(p.net,a/N,width,x1,y1,x2,y2);};
 for(size_t i=1;i<path.size();++i){int cur=path[i];
  if(cur/N!=last/N){emit(start,last);addVia(p.net,cur%N);start=cur;direction=0;}
  else {int dir=cur-last;if(direction&&dir!=direction){emit(start,last);start=last;}direction=dir;}
  last=cur;
 }
 emit(start,last);
 if(toPlane&&tree[last/N][last%N]!=p.net)addVia(p.net,last%N);
 // A new plane path must get a via even after emitting its trace marks the goal.
 if(toPlane){bool connected=false;int c=last%N;
  for(const auto& v:result.vias)if(v.net==p.net&&cell(v.x,v.y)==c)connected=true;
  if(!connected&&viaAllowed(c,p.net))addVia(p.net,c);
 }
 markPad(idx);
}
void routePlane(int net){
 vector<int> order=groups[net];
 stable_sort(order.begin(),order.end(),[](int a,int b){return pads[a].w*pads[a].h<pads[b].w*pads[b].h;});
 for(int idx:order){const Pad& p=pads[idx];int c=cell(p.x,p.y);
  if(p.th){markPad(idx);continue;} // plated pad directly crosses both inner planes
  if(!available(c%NX,c/NX,0,net)){result.failed.push_back({idx,3});continue;}
  vector<int> path=findPath(c,net,{},true,80000);
  if(path.empty())result.failed.push_back({idx,2});else emitPath(idx,path,true);
 }
}
void routeSignal(int net){
 const auto& g=groups[net];if(g.size()<2)return;
 // Begin at the largest pad (usually a connector or test point), then grow an MST.
 int root=*max_element(g.begin(),g.end(),[](int a,int b){return pads[a].w*pads[a].h<pads[b].w*pads[b].h;});
 markPad(root);vector<int> connected{root},pending;for(int i:g)if(i!=root)pending.push_back(i);
 while(!pending.empty()){
  double best=1e99;int bestPos=0;
  for(int i=0;i<(int)pending.size();++i)for(int j:connected){const Pad& a=pads[pending[i]];const Pad& b=pads[j];
   double d=hypot(a.x-b.x,a.y-b.y);if(d<best){best=d;bestPos=i;}}
  int idx=pending[bestPos];pending.erase(pending.begin()+bestPos);const Pad& p=pads[idx];int c=cell(p.x,p.y);
  if(!available(c%NX,c/NX,0,net)){result.failed.push_back({idx,3});continue;}
  vector<int> goals;for(int j:connected)goals.push_back(cell(pads[j].x,pads[j].y));
  vector<int> path=findPath(c,net,goals,false,500000,!sensitive[net]);
  if(path.empty()&&sensitive[net])path=findPath(c,net,goals,false);
  if(path.empty())result.failed.push_back({idx,1});else{emitPath(idx,path,false);connected.push_back(idx);}
 }
}
int main(){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 int np; if(!(cin>>np>>NN>>BW>>BH)||np<0||np>5000||NN<0||NN>5000)return 2;
 NX=coord(BW)+1;NY=coord(BH)+1;N=NX*NY;
 groups.resize(NN+1);pads.resize(np);plane.resize(NN+1);power.resize(NN+1);sensitive.resize(NN+1);
 for(int i=0;i<np;++i){auto& p=pads[i];cin>>p.net>>p.x>>p.y>>p.w>>p.h>>p.th;if(p.net>0)groups[p.net].push_back(i);}
 for(int n=1;n<=NN;++n)cin>>plane[n]>>power[n]>>sensitive[n];
 dist.resize(2*N);parent.resize(2*N);stamp.assign(2*N,0);
 vector<int> signals,planes;for(int n=1;n<=NN;++n)(plane[n]?planes:signals).push_back(n);
 auto extent=[](int net){double sum=0;const auto& g=groups[net];for(size_t i=1;i<g.size();++i)sum+=hypot(pads[g[i]].x-pads[g[0]].x,pads[g[i]].y-pads[g[0]].y);return sum;};
 stable_sort(signals.begin(),signals.end(),[&](int a,int b){return extent(a)<extent(b);});
 Result best;bool have=false;
 for(int attempt=0;attempt<3;++attempt){
  initialize();
  for(int n:signals)if(sensitive[n])routeSignal(n);
  if(attempt==0)for(int n:planes)routePlane(n);
  if(attempt==2)stable_sort(signals.begin(),signals.end(),[&](int a,int b){return power[a]!=power[b]?power[a]>power[b]:extent(a)<extent(b);});
  for(int n:signals)if(!sensitive[n])routeSignal(n);
  if(attempt!=0)for(int n:planes)routePlane(n);
  cerr<<"attempt "<<attempt+1<<": "<<result.failed.size()<<" failed, "<<result.tracks.size()<<" segments, "<<result.vias.size()<<" vias\n";
  if(!have||result.failed.size()<best.failed.size()||(result.failed.size()==best.failed.size()&&result.vias.size()<best.vias.size())){best=result;have=true;}
  if(best.failed.empty())break;
 }
 cout<<fixed<<setprecision(4)<<"{\"tracks\":[";
 for(size_t i=0;i<best.tracks.size();++i){const auto&t=best.tracks[i];if(i)cout<<',';cout<<'['<<t.net<<','<<t.layer<<','<<t.width<<','<<t.x1<<','<<t.y1<<','<<t.x2<<','<<t.y2<<']';}
 cout<<"],\"vias\":[";for(size_t i=0;i<best.vias.size();++i){const auto&v=best.vias[i];if(i)cout<<',';cout<<'['<<v.net<<','<<v.x<<','<<v.y<<']';}
 cout<<"],\"failed\":[";for(size_t i=0;i<best.failed.size();++i){if(i)cout<<',';cout<<'['<<best.failed[i].first<<','<<best.failed[i].second<<']';}cout<<"]}\n";
}

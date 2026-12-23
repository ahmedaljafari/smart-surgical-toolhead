// Negotiated-congestion (PathFinder) router. F.Cu/B.Cu signals, plane nets drop vias to In1/In2.
const fs=require('fs'),path=require('path');const R=path.join(__dirname,'..');
const g=JSON.parse(fs.readFileSync(R+'/build/grid.json'));
const P=0.1,NX=Math.round(g.W/P)+1,NY=Math.round(g.H/P)+1,N=NX*NY,CL=0.16,VR=0.25,VD=0.25,SKEW=1e-6;
const T0=Date.now(),LIMIT=(+process.argv[2]||55)*1000;
const ROB=new Set(g.pads.filter(p=>p.nc=='R'&&p.net).map(p=>p.net));
['/CAN_H','/CAN_L','/+5V','GNDP'].forEach(n=>ROB.add(n));
const isP=n=>g.power.includes(n);
const hwOf=n=>ROB.has(n)?(isP(n)?0.2:0.1):(isP(n)?0.125:0.075);
const CLS=[0.075,0.1,0.125,0.2,VR],ki=h=>CLS.indexOf(h);
const PLANE=new Set(['GNDP','GNDS','/+5V','/+3V3']);
// ---- distance fields to pads: nearest and nearest-of-another-net, per layer
const far=9,d1=[0,1].map(()=>new Float32Array(N).fill(far)),d2=[0,1].map(()=>new Float32Array(N).fill(far)),n1=[0,1].map(()=>new Int32Array(N).fill(-1));
const names=[],id={};const nid=n=>{if(!(n in id)){id[n]=names.length;names.push(n)}return id[n]};
let q=0;for(const p of g.pads){p.id=nid(p.net||('~'+q++))}
function pd(poly,x,y){let ins=false,m=1e9;for(let i=0,j=poly.length-1;i<poly.length;j=i++){const[ax,ay]=poly[j],[bx,by]=poly[i];
 if((ay>y)!=(by>y)&&x<(bx-ax)*(y-ay)/(by-ay)+ax)ins=!ins;const dx=bx-ax,dy=by-ay,l=dx*dx+dy*dy;let t=l?((x-ax)*dx+(y-ay)*dy)/l:0;t=t<0?0:t>1?1:t;m=Math.min(m,Math.hypot(x-ax-t*dx,y-ay-t*dy))}return ins?-m:m}
function put(L,i,d,net){if(n1[L][i]==net){if(d<d1[L][i])d1[L][i]=d}else if(d<d1[L][i]){d2[L][i]=d1[L][i];d1[L][i]=d;n1[L][i]=net}else if(d<d2[L][i])d2[L][i]=d}
for(const p of g.pads){p.cells=[[],[]];for(const[L,k]of[[0,'F'],[1,'B']]){let poly=p.poly[k];
  if(p.hole&&!p.num){poly=[];for(let a=0;a<24;a++)poly.push([p.x+(p.hole/2+.17)*Math.cos(a*Math.PI/12),p.y+(p.hole/2+.17)*Math.sin(a*Math.PI/12)])}
  if(!poly)continue;const xs=poly.map(a=>a[0]),ys=poly.map(a=>a[1]),m=.75;
  for(let ix=Math.max(0,Math.floor((Math.min(...xs)-m)/P));ix<=Math.min(NX-1,(Math.max(...xs)+m)/P);ix++)for(let iy=Math.max(0,Math.floor((Math.min(...ys)-m)/P));iy<=Math.min(NY-1,(Math.max(...ys)+m)/P);iy++){
   const d=pd(poly,ix*P,iy*P);if(d<m){const i=iy*NX+ix;put(L,i,d,p.id);if(d<-0.04&&p.poly[k])p.cells[L].push(i)}}}}
// fixed thermal vias under the MCU
const fixed=[];const ep=g.pads.find(p=>p.ref=='U5'&&p.num=='49');
for(const a of[-1.8,0,1.8])for(const b of[-1.8,0,1.8]){const x=Math.round((ep.x+a)/P)*P,y=Math.round((ep.y+b)/P)*P;fixed.push([x,y]);
 for(let L=0;L<2;L++)for(let dx=-10;dx<=10;dx++)for(let dy=-10;dy<=10;dy++){const i=(Math.round(y/P)+dy)*NX+Math.round(x/P)+dx;put(L,i,Math.hypot(dx,dy)*P-VR,ep.id)}}
const edge=(x,y,h,rob)=>{if(x<.35+h||y<.35+h||x>g.W-.35-h||y>g.H-.35-h)return false;if(rob?x>g.bar[0]-h+SKEW:x<g.bar[1]+h-SKEW)return false;
 for(const[a,b]of g.screws)if(Math.hypot(x-a,y-b)<3.32+h)return false;const r=3;const cx=x<r?r:x>g.W-r?g.W-r:x,cy=y<r?r:y>g.H-r?g.H-r:y;return Math.hypot(x-cx,y-cy)<r-.35-h||cx==x||cy==y};
// ---- occupancy by routed nets, per width class & layer
const occ=CLS.map(()=>[new Uint8Array(N),new Uint8Array(N)]),hist=[new Float32Array(N),new Float32Array(N)];
const viaHist=new Float32Array(N);
const disk={};function dk(r){const k=r.toFixed(4);if(disk[k])return disk[k];const o=[],m=Math.ceil(r/P);for(let a=-m;a<=m;a++)for(let b=-m;b<=m;b++)if(Math.hypot(a,b)*P<r-1e-4)o.push([a,b]);return disk[k]=o}
const mark=new Int32Array(N);let ms=0;const routes={};
function stamp(net,s){const r=routes[net];if(!r)return;for(let k=0;k<CLS.length;k++)for(let L=0;L<2;L++){ms++;const O=occ[k][L];
 const go=(i,rad)=>{const x=i%NX,y=(i/NX)|0;for(const[a,b]of dk(rad)){const X=x+a,Y=y+b;if(X<0||Y<0||X>=NX||Y>=NY)continue;const j=Y*NX+X;if(mark[j]!=ms){mark[j]=ms;O[j]+=s}}};
 for(const c of r.cells[L])go(c,r.hw+CL+CLS[k]);for(const v of r.vias)go(v,VR+CL+CLS[k])}}
// ---- search
const D=new Float32Array(2*N),PR=new Int32Array(2*N),VS=new Int32Array(2*N),DN=new Int32Array(2*N);let ss=0;
let H=new Float64Array(1<<21),HI=new Int32Array(1<<21),hn=0;
function push(k,v){let i=hn++;while(i){const p=(i-1)>>1;if(H[p]<=k)break;H[i]=H[p];HI[i]=HI[p];i=p}H[i]=k;HI[i]=v}
function pop(){const v=HI[0],k=H[--hn],w=HI[hn];let i=0;for(;;){let c=2*i+1;if(c>=hn)break;if(c+1<hn&&H[c+1]<H[c])c++;if(H[c]>=k)break;H[i]=H[c];HI[i]=HI[c];i=c}H[i]=k;HI[i]=w;return v}
let pf=.6;const MV=[[1,0,1],[-1,0,1],[0,1,1],[0,-1,1],[1,1,1.4142],[1,-1,1.4142],[-1,1,1.4142],[-1,-1,1.4142]];
function routeNet(net){const me=id[net],hw=hwOf(net),k=ki(hw),kv=4,rob=ROB.has(net),pads=g.pads.filter(p=>p.net==net&&(p.cells[0].length||p.cells[1].length));
 const r={hw,cells:[new Set(),new Set()],vias:new Set(),segs:[]};
 const okC=new Int8Array(2*N),okV=new Int8Array(N);
 const free=(L,i)=>{const c=L*N+i;if(okC[c])return okC[c]>0;const x=(i%NX)*P,y=((i/NX)|0)*P;const dd=n1[L][i]==me?d2[L][i]:d1[L][i];return(okC[c]=(dd>=hw+CL-1e-4&&edge(x,y,hw,rob))?1:-1)>0};
 const via=i=>{if(okV[i])return okV[i]>0;const x=(i%NX)*P,y=((i/NX)|0)*P;let o=edge(x,y,VR,rob);for(let L=0;L<2&&o;L++){const own=n1[L][i]==me,dd=own?d2[L][i]:d1[L][i];if(dd<VR+CL-1e-4)o=false;if(own&&d1[L][i]<VR+.05)o=false}
  return(okV[i]=o?1:-1)>0};
 const viaNear=i=>{const x=i%NX,y=(i/NX)|0;for(const v of r.vias)if(v!=i&&Math.hypot(v%NX-x,((v/NX)|0)-y)*P<.55)return true;return false};
 function search(src,goal){ss++;hn=0;for(const c of src){D[c]=0;VS[c]=ss;PR[c]=-1;push(0,c)}
  while(hn){const c=pop();if(DN[c]==ss)continue;DN[c]=ss;const L=c>=N?1:0,i=c-L*N,gl=goal(c,L,i);if(gl)return c;const x=i%NX,y=(i/NX)|0,d=D[c];
   for(const[a,b,w]of MV){const X=x+a,Y=y+b;if(X<0||Y<0||X>=NX||Y>=NY)continue;const j=Y*NX+X,e=L*N+j;if(DN[e]==ss||!free(L,j))continue;
    const nd=d+w*(1+hist[L][j])*(1+pf*occ[k][L][j]);if(VS[e]!=ss||nd<D[e]){VS[e]=ss;D[e]=nd;PR[e]=c;push(nd,e)}}
   const e=(1-L)*N+i;if(DN[e]!=ss&&via(i)&&!viaNear(i)&&free(1-L,i)){const nd=d+12*(1+viaHist[i])*(1+pf*(occ[kv][0][i]+occ[kv][1][i]));if(VS[e]!=ss||nd<D[e]){VS[e]=ss;D[e]=nd;PR[e]=c;push(nd,e)}}}
  return -1}
 function take(c){const pth=[];while(c!=-1){pth.push(c);c=PR[c]}for(let a=0;a<pth.length;a++){const L=pth[a]>=N?1:0,i=pth[a]-L*N;r.cells[L].add(i);if(a&&(pth[a-1]>=N?1:0)!=L)r.vias.add(i)}r.segs.push(pth);return pth}
 let fail=0;
 if(PLANE.has(net)){for(const p of pads){if(p.hole&&p.net[0]=='G'||p.hole||(p.ref=='U5'&&p.num=='49'))continue;const src=[];for(let L=0;L<2;L++)for(const i of p.cells[L])src.push(L*N+i);
   const c=search(src,(c,L,i)=>r.vias.has(i)||(via(i)&&!viaNear(i)&&(occ[kv][0][i]+occ[kv][1][i])*pf<.7*Math.max(1,D[c]/6)));
   if(c<0){fail++;continue}const L=c>=N?1:0;take(c);r.vias.add(c-L*N)}
 }else{const left=new Set(pads.slice(1)),tree=new Set();const add=p=>{for(let L=0;L<2;L++)for(const i of p.cells[L])tree.add(L*N+i)};add(pads[0]);
  const own=new Map();for(const p of left)for(let L=0;L<2;L++)for(const i of p.cells[L])own.set(L*N+i,p);
  while(left.size){const c=search(tree,c=>own.has(c)&&left.has(own.get(c)));if(c<0){fail+=left.size;break}const p=own.get(c);for(const e of take(c))tree.add(e);for(const v of r.vias){tree.add(v);tree.add(v+N)}add(p);left.delete(p)}}
 r.fail=fail;routes[net]=r;return fail}
function conflicts(net){const r=routes[net],k=ki(r.hw);let n=0;for(let L=0;L<2;L++){for(const i of r.cells[L])if(occ[k][L][i]>1){n++;hist[L][i]+=.3}for(const v of r.vias)if(occ[4][L][v]>1){n++;viaHist[v]+=.5;hist[L][v]+=.2}}return n}
const span=n=>{const p=g.pads.filter(a=>a.net==n),x=p.map(a=>a.x),y=p.map(a=>a.y);return Math.max(...x)-Math.min(...x)+Math.max(...y)-Math.min(...y)};
const cnt={};g.pads.forEach(p=>{if(p.net)cnt[p.net]=(cnt[p.net]||0)+1});
const nets=Object.keys(cnt).filter(n=>cnt[n]>1&&!n.startsWith('unconnected')).sort((a,b)=>(PLANE.has(b)-PLANE.has(a))||span(a)-span(b));
let todo=nets,it=0,best=null;
for(;it<200&&Date.now()-T0<LIMIT;it++){for(const n of todo){stamp(n,-1);routeNet(n);stamp(n,1)}
 const bad=nets.filter(n=>conflicts(n)>0),f=nets.filter(n=>routes[n].fail);if(it%5==0||!bad.length)console.log('iter',it,'conflicting',bad.length,'unroutable',f.map(n=>n+':'+routes[n].fail).join(' '),((Date.now()-T0)/1000|0)+'s');
 if(!bad.length)break;pf=(it%40==39?1.5:Math.min(pf*1.25,60));todo=it%7==6?nets:bad;if(it%7==6)todo=[...bad,...nets.filter(n=>!bad.includes(n)&&routes[n].fail)]}
const bad=nets.filter(n=>conflicts(n)>0);console.log('done iter',it,'conflicts',bad.join(' '));
const out={tracks:[],vias:[]};const f3=v=>Math.round(v*1000)/1000;let len=0;
for(const n of nets){const r=routes[n];for(const s of r.segs){let a=0;while(a<s.length-1){const La=s[a]>=N?1:0,Lb=s[a+1]>=N?1:0;if(La!=Lb){a++;continue}const dl=s[a+1]-s[a];let b=a+1;while(b<s.length-1&&s[b+1]-s[b]==dl&&(s[b+1]>=N?1:0)==La)b++;
  const u=s[a]-La*N,v=s[b]-La*N,t=[La,f3((u%NX)*P),f3(((u/NX)|0)*P),f3((v%NX)*P),f3(((v/NX)|0)*P),2*r.hw,n];len+=Math.hypot(t[3]-t[1],t[4]-t[2]);out.tracks.push(t);a=b}}
 for(const v of r.vias)out.vias.push([f3((v%NX)*P),f3(((v/NX)|0)*P),VD,2*VR,n])}
for(const[x,y]of fixed)out.vias.push([f3(x),f3(y),VD,2*VR,'GNDS']);
fs.writeFileSync(R+'/build/routes.json',JSON.stringify(out));console.log('tracks',out.tracks.length,'vias',out.vias.length,'length mm',len|0);

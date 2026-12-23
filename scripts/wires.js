// Orthogonal schematic wire router. stdin: {nx,ny,blocks,soft,pins}; stdout: {wires,junctions,fails}
const g=JSON.parse(require('fs').readFileSync(0));const{nx,ny}=g,N=nx*ny;
const hard=new Uint8Array(N),soft=new Uint8Array(N),pin=new Int16Array(N).fill(-1);
const names=[...new Set(g.pins.map(p=>p.net))],id=Object.fromEntries(names.map((n,i)=>[n,i]));
for(const[a,b,c,d]of g.blocks)for(let y=b;y<=d;y++)for(let x=a;x<=c;x++)if(x>=0&&y>=0&&x<nx&&y<ny)hard[y*nx+x]=1;
for(const[a,b,c,d]of g.soft)for(let y=b;y<=d;y++)for(let x=a;x<=c;x++)if(x>=0&&y>=0&&x<nx&&y<ny)soft[y*nx+x]=1;
for(const p of g.pins){p.i=p.y*nx+p.x;pin[p.i]=p.net===null?-2:id[p.net]}
const DX=[1,0,-1,0],DY=[0,-1,0,1];
const use=Array.from({length:N},()=>null); // {net:mask of directions}
const fails=[];
const cost=new Float32Array(N*4),prev=new Int32Array(N*4),done=new Uint8Array(N*4);let hk=new Float64Array(1<<20),hv=new Int32Array(1<<20),hn=0;
function push(k,v){let i=hn++;while(i){const p=(i-1)>>1;if(hk[p]<=k)break;hk[i]=hk[p];hv[i]=hv[p];i=p}hk[i]=k;hv[i]=v}
function pop(){const r=[hk[0],hv[0]],k=hk[--hn],v=hv[hn];let i=0;for(;;){let c=2*i+1;if(c>=hn)break;if(c+1<hn&&hk[c+1]<hk[c])c++;if(hk[c]>=k)break;hk[i]=hk[c];hv[i]=hv[c];i=c}hk[i]=k;hv[i]=v;return r}
function search(net,src,goal){cost.fill(1e9);prev.fill(-1);done.fill(0);hn=0;
 for(const s of src)for(let d=0;d<4;d++){if(s.dir!=null&&s.dir!=d)continue;const v=s.i*4+d;cost[v]=0;push(0,v)}
 const others=i=>{const u=use[i];if(!u)return 0;let m=0;for(const k in u)if(+k!=net)m|=u[k];return m};
 while(hn){const[k,v]=pop();if(done[v])continue;done[v]=1;const i=v>>2,d=v&3;if(k>0&&goal(i,d))return{v,prev};
  const x=i%nx,y=(i/nx)|0,om=others(i),start=prev[v]<0;
  for(let e=0;e<4;e++){if(e==((d+2)&3))continue;if(start&&e!=d)continue;if(e!=d&&om)continue; // no turning on a foreign wire
   const X=x+DX[e],Y=y+DY[e];if(X<1||Y<1||X>=nx-1||Y>=ny-1)continue;const j=Y*nx+X;
   const isGoalPin=pin[j]==net;if(pin[j]!=-1&&!isGoalPin)continue;if(hard[j]&&!isGoalPin)continue;
   const m=others(j);if(m){const h=5,vv=10;const mine=(e&1)?vv:h;if(m&mine)continue;if(m!=h&&m!=vv)continue} // cross straight wires only
   let c=k+1+(e!=d?5:0)+(m?4:0)+(soft[j]?6:0);
   for(const s of[(e+1)&3,(e+3)&3]){const a=X+DX[s],b=Y+DY[s];if(a>=0&&b>=0&&a<nx&&b<ny){const o=others(b*nx+a);if(o&((e&1)?10:5))c+=1.2;if(pin[b*nx+a]!=-1&&pin[b*nx+a]!=net)c+=.8}}
   const w=j*4+e;if(c<cost[w]){cost[w]=c;prev[w]=v;push(c,w)}}}
 return null}
const mst=n=>{const p=g.pins.filter(q=>q.net==n);const x=p.map(a=>a.x),y=p.map(a=>a.y);return Math.max(...x)-Math.min(...x)+Math.max(...y)-Math.min(...y)};
const order=names.filter(n=>n!==null).sort((a,b)=>(/GND/.test(a)-/GND/.test(b))||(a[0]=='+')-(b[0]=='+')||mst(a)-mst(b));
const tree={};
for(const n of order){const ps=[];const seen=new Set();for(const p of g.pins)if(p.net==n&&!seen.has(p.i)){seen.add(p.i);ps.push(p)}
 const k=id[n],T=new Map();T.set(ps[0].i,ps[0].dir);let left=new Set(ps.slice(1));
 while(left.size){const lp=new Map([...left].map(p=>[p.i,p]));
  const src=[...T.entries()].map(([i,d])=>({i,dir:d}));
  // leave a pin only along its own direction; arrive at a pin only against it
  const r=search(k,src,(i,d)=>lp.has(i)&&((lp.get(i).dir+2)&3)==d);
  if(!r){for(const p of left)fails.push([n,p.ref,p.num]);break}
  let v=r.v;const last=v>>2;while(r.prev[v]>=0){const u=r.prev[v],a=u>>2,b=v>>2,d=v&3;(use[a]=use[a]||{})[k]=(use[a][k]||0)|(1<<d);(use[b]=use[b]||{})[k]=(use[b][k]||0)|(1<<((d+2)&3));
   if(!T.has(b))T.set(b,null);if(!T.has(a))T.set(a,null);v=u}
  left.delete(lp.get(last));T.set(last,lp.get(last).dir);
  // tree cells where a foreign wire crosses cannot host a branch
  for(const c of[...T.keys()]){const u=use[c];if(u&&Object.keys(u).length>1)T.delete(c)}
 }}
const wires=[],junctions=[];
for(const n of order){const k=id[n];const at=i=>use[i]&&use[i][k]||0;const vert=i=>{const m=at(i);return(m!=5&&m!=10)||pin[i]==k};
 for(let i=0;i<N;i++){const m=at(i);if(!m)continue;const deg=[0,1,2,3].filter(d=>m>>d&1).length+(pin[i]==k?1:0);if(deg>=3)junctions.push([i%nx,(i/nx)|0]);
  if(!vert(i))continue;for(const d of[0,3])if(m>>d&1){let j=i;do{j+=DX[d]+DY[d]*nx}while(!vert(j));wires.push([i%nx,(i/nx)|0,j%nx,(j/nx)|0,n])}}}
console.log(JSON.stringify({wires,junctions,fails}));

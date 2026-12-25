// node lidar.mjs <repo> <work>: rasterise the scan to 0.5 m top-surface heights above the game's base elevation, then summarise each building.
import { readFileSync, writeFileSync, readdirSync } from 'node:fs';
import { createRequire } from 'node:module';
const [,,repo,work]=process.argv; const req=createRequire(work+'/laz/package.json'); const { createLazPerf }=req('laz-perf'); const lp=await createLazPerf();
const R=20037508.342789244, LAT=32.9858, LON=-96.7503, A=6378137, E2=6.69437999014e-3, D=Math.PI/180, w=1-E2*Math.sin(LAT*D)**2;
const KY=A*(1-E2)/w**1.5*D, KX=A/Math.sqrt(w)*Math.cos(LAT*D)*D;
const X0=-700,Y0=-720,ST=.5,NX=2800,NY=3400; const top=new Float32Array(NX*NY).fill(-999), bld=new Float32Array(NX*NY).fill(-999), cls={}; let n=0,tmin=1e12,tmax=0;
const dir=repo+'/data/raw/lidar/';
for(const f of readdirSync(dir)){ const b=readFileSync(dir+f); const dv=new DataView(b.buffer,b.byteOffset,b.length);
  const s=[0,1,2,3,4,5].map(i=>dv.getFloat64(131+8*i,true)); 
  const p=lp._malloc(b.length); lp.HEAPU8.set(b,p); const z=new lp.LASZip(); z.open(p,b.length); const c=z.getCount(), L=z.getPointLength(), fmt=z.getPointFormat()&63, q=lp._malloc(L); 
  for(let i=0;i<c;i++){ z.getPoint(q); const h=lp.HEAPU8, g=o=>(h[q+o]|h[q+o+1]<<8|h[q+o+2]<<16|h[q+o+3]<<24);
    const mx=g(0)*s[0]+s[3], my=g(4)*s[1]+s[4], Z=g(8)*s[2]+s[5]; const k=fmt>=6?h[q+16]:h[q+15]&31; cls[k]=(cls[k]??0)+1; n++; if(k===7||k===18) continue;
    const x=(mx/R*180-LON)*KX, y=(Math.atan(Math.exp(my/R*Math.PI))*360/Math.PI-90-LAT)*KY; const I=Math.floor((x-X0)/ST), J=Math.floor((y-Y0)/ST); if(I<0||J<0||I>=NX||J>=NY) continue; const m=J*NX+I;
    if(Z>top[m]) top[m]=Z; if(k===6&&Z>bld[m]) bld[m]=Z; }
  z.delete(); lp._free(p); lp._free(q); }
console.log(n,'points',JSON.stringify(cls));
writeFileSync(work+'/top.f32',Buffer.from(top.buffer)); writeFileSync(work+'/bld.f32',Buffer.from(bld.buffer));

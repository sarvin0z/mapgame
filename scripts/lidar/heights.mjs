import { readFileSync, writeFileSync } from 'node:fs';
const [,,repo,work]=process.argv; const rd=f=>{const b=readFileSync(f);return new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length));};
const top=rd(work+'/top.f32'),X0=-700,Y0=-720,ST=.5,NX=2800,NY=3400;
const c=JSON.parse(readFileSync(repo+'/public/data/campus.json')),t=JSON.parse(readFileSync(repo+'/public/data/terrain.json')),tb=readFileSync(repo+'/public/data/terrain.bin'); const th=new Int16Array(tb.buffer.slice(tb.byteOffset,tb.byteOffset+tb.length));
const G=(x,y)=>th[Math.round((y-t.y0)/t.step)*t.nx+Math.round((x-t.x0)/t.step)]/100+t.baseElevationM;
const pin=(p,r)=>{let q=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[i],b=r[j];if((a[1]>p[1])!==(b[1]>p[1])&&p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])q=!q}return q};
// vertical datum check on road centrelines away from trees
const d=[];for(const r of c.roads)for(const p of r.pts){const I=Math.floor((p[0]-X0)/ST),J=Math.floor((p[1]-Y0)/ST);if(I<0||J<0||I>=NX||J>=NY)continue;const z=top[J*NX+I];if(z>0){const e=z-G(p[0],p[1]);if(Math.abs(e)<2)d.push(e)}} d.sort((a,b)=>a-b);console.log('scan minus game terrain on roads: median',d[d.length>>1].toFixed(2),'n',d.length);
const rows=[];for(const b of c.buildings){if(!b.name)continue;const xs=b.outer.map(p=>p[0]),ys=b.outer.map(p=>p[1]);const v=[];for(let y=Math.min(...ys);y<Math.max(...ys);y+=ST)for(let x=Math.min(...xs);x<Math.max(...xs);x+=ST)if(pin([x,y],b.outer)&&!(b.holes??[]).some(h=>pin([x,y],h))){const I=Math.floor((x-X0)/ST),J=Math.floor((y-Y0)/ST);const z=top[J*NX+I];if(z>0)v.push(z)}
 if(v.length<80)continue;v.sort((a,b)=>a-b);const g=b.outer.map(p=>G(...p));const base=Math.min(Math.max(...g),Math.min(...g)+1.2);const q=f=>+(v[Math.floor(f*(v.length-1))]-base).toFixed(1);
 const hist={};for(const z of v){const k=Math.round((z-base)*2)/2;hist[k]=(hist[k]??0)+1}const peaks=Object.entries(hist).sort((a,b)=>b[1]-a[1]).slice(0,4).map(([k,n])=>`${k}m:${Math.round(100*n/v.length)}%`).join(' ');
 rows.push({name:b.name,h:b.h,p10:q(.1),p50:q(.5),p90:q(.9),max:q(1),peaks,n:v.length});}
writeFileSync(work+'/heights.json',JSON.stringify(rows,null,1));
for(const r of rows.filter(r=>r.n>1200&&!/^University Village B/.test(r.name)).sort((a,b)=>b.n-a.n)) console.log(r.name.slice(0,44).padEnd(44),'game',String(r.h).padStart(5),'| scan p10',r.p10,'mid',r.p50,'p90',r.p90,'|',r.peaks);

// node prof.mjs <work> base axis fixed from to   -> run-length height profile, median across a 1.5 m wide strip
import { readFileSync } from 'node:fs'; const [,,work,...a]=process.argv; const b=readFileSync(work+'/top.f32'),top=new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length)),X0=-700,Y0=-720,ST=.5,NX=2800;
for(const spec of a){const [base,ax,f,lo,hi]=spec.split(',').map((v,i)=>i===1?v:+v);const r=[];for(let s=lo;s<=hi;s+=.5){const v=[];for(let k=-1;k<=1;k++){const x=ax==='x'?s:f+k*.5,y=ax==='x'?f+k*.5:s;const z=top[Math.floor((y-Y0)/ST)*NX+Math.floor((x-X0)/ST)];if(z>0)v.push(z-base)}v.sort((p,q)=>p-q);r.push([s,v.length?v[v.length>>1]:NaN])}
 let out='',st=null;for(let i=0;i<=r.length;i++){const [s,z]=r[i]??[hi+.5,1e9];if(!st){st=[s,z,z,z];continue}if(Number.isNaN(z))continue;if(Math.abs(z-st[2])>.45){out+=` ${st[0]}..${s}:${st[1].toFixed(1)}${Math.abs(st[2]-st[1])>.25?'>'+st[2].toFixed(1):''}`;st=[s,z,z]}else st[2]=z}
 console.log(spec,out)}

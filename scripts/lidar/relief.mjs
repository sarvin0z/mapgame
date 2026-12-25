// node relief.mjs <repo> <work> <out.png> <name>...  Colour-coded roof height maps (metres above each building's seat) with footprint and local ground heights.
import { readFileSync, writeFileSync } from 'node:fs'; import { deflateSync, crc32 } from 'node:zlib';
const [,,repo,work,out,...names]=process.argv; const rd=f=>{const b=readFileSync(f);return new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length));};
const top=rd(work+'/top.f32'),X0=-700,Y0=-720,ST=.5,NX=2800,NY=3400;
const c=JSON.parse(readFileSync(repo+'/public/data/campus.json')),t=JSON.parse(readFileSync(repo+'/public/data/terrain.json')),tb=readFileSync(repo+'/public/data/terrain.bin'); const th=new Int16Array(tb.buffer.slice(tb.byteOffset,tb.byteOffset+tb.length));
const G=(x,y)=>th[Math.round((y-t.y0)/t.step)*t.nx+Math.round((x-t.x0)/t.step)]/100+t.baseElevationM;
const P=620,cols=2,W=P*cols,H=P*Math.ceil(names.length/cols),px=Buffer.alloc(W*H*3,20);
const ramp=h=>{ if(h<1.2) return [40,60,40]; const k=Math.min(1,h/26); const s=[[60,60,160],[40,150,200],[60,190,90],[230,210,60],[230,110,40],[200,40,120],[250,250,250]]; const f=k*6,i=Math.min(5,Math.floor(f)); return s[i].map((v,j)=>v+(s[i+1][j]-v)*(f-i)); };
names.forEach((n,q)=>{ const b=c.buildings.find(b=>b.name===n); const g=b.outer.map(p=>G(...p)), base=Math.min(Math.max(...g),Math.min(...g)+1.2);
 const xs=b.outer.map(p=>p[0]),ys=b.outer.map(p=>p[1]),cx=(Math.min(...xs)+Math.max(...xs))/2,cy=(Math.min(...ys)+Math.max(...ys))/2,span=Math.max(Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys))+16;
 const ox=(q%cols)*P,oy=Math.floor(q/cols)*P;
 for(let v=0;v<P;v++)for(let u=0;u<P;u++){const x=cx+(u/P-.5)*span,y=cy+(.5-v/P)*span; const at=(x,y)=>{let m=-999;for(let a=-1;a<=1;a++)for(let e=-1;e<=1;e++){const z=top[(Math.floor((y-Y0)/ST)+a)*NX+Math.floor((x-X0)/ST)+e];if(z>m&&a*e===0)m=z}return m}; const z=at(x,y),h=z-base,sh=Math.max(-25,Math.min(25,(at(x-.5,y+.5)-z)*-12)); const r=ramp(h),k=((oy+v)*W+ox+u)*3; for(let j=0;j<3;j++)px[k+j]=Math.max(0,Math.min(255,r[j]+sh));}
 const R=b.outer; for(let i=0;i<R.length;i++){const a=R[i],d=R[(i+1)%R.length];for(let s=0;s<=400;s++){const x=a[0]+(d[0]-a[0])*s/400,y=a[1]+(d[1]-a[1])*s/400,u=Math.round((x-cx)/span*P+P/2),v=Math.round(P/2-(y-cy)/span*P);if(u>=0&&v>=0&&u<P&&v<P){const k=((oy+v)*W+ox+u)*3;px[k]=255;px[k+1]=px[k+2]=255;}}}
 // ascii grid of heights, 4 m cells
 console.log('\n'+n,'base',base.toFixed(2),'ground N/E/S/W rel:',[[cx,Math.max(...ys)+3],[Math.max(...xs)+3,cy],[cx,Math.min(...ys)-3],[Math.min(...xs)-3,cy]].map(p=>(G(...p)-base).toFixed(1)).join(' '));
 const s=span>85?4:3; for(let y=Math.max(...ys)+1;y>Math.min(...ys)-s;y-=s){let l=String(Math.round(y)).padStart(5)+' ';for(let x=Math.min(...xs)-1;x<Math.max(...xs)+s;x+=s){const a=[];for(let dx=0;dx<s;dx+=ST)for(let dy=0;dy<s;dy+=ST){const z=top[Math.floor((y-dy-Y0)/ST)*NX+Math.floor((x+dx-X0)/ST)];if(z>0)a.push(z-base)}a.sort((p,q)=>p-q);l+=a.length?String(Math.round(a[a.length>>1])).padStart(3):'  .'}console.log(l)}
 console.log('      x from',Math.min(...xs)-1,'step',s);
});
const ch=(k,d)=>{const l=Buffer.alloc(4);l.writeUInt32BE(d.length);const b=Buffer.concat([Buffer.from(k),d]);const e=Buffer.alloc(4);e.writeUInt32BE(crc32(b));return Buffer.concat([l,b,e])};const ih=Buffer.alloc(13);ih.writeUInt32BE(W,0);ih.writeUInt32BE(H,4);ih[8]=8;ih[9]=2;const raw=Buffer.alloc(H*(W*3+1));for(let y=0;y<H;y++)px.copy(raw,y*(W*3+1)+1,y*W*3,(y+1)*W*3);
writeFileSync(out,Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),ch('IHDR',ih),ch('IDAT',deflateSync(raw)),ch('IEND',Buffer.alloc(0))]));

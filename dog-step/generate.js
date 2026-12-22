// Dog-door step bracket generator. Run: node generate.js  (writes dog-step-bracket.stl)
// Print 2 per step. See README.md for fit notes.
// Joints: board -> bracket = 2 wood screws from below (load-bearing, so screws, per 3d-print-design).
//         bracket -> door  = open-top slot slipped under the existing frame screw (locator only, no load).
// Orientation: print lying on its side (profile flat on the bed). Layers run parallel to the profile,
// so the dog's weight loads the bracket in-plane (strong direction). No supports.
// Clearances: 4.5 mm square holes for #8 / 4 mm wood screws; slot 4.5 mm wide for the frame screw shank.
const P = {
  W: 30,            // bracket width (print height), mm
  backT: 6,         // back plate thickness (against the trim)
  thinT: 3,         // back plate thickness where the frame screw clamps it
  slotBottom: 150,  // bottom of frame-screw slot, from floor (screw measured ~158)
  top: 178,         // top of back plate; stays below trim top (~190) so the flap clears. <=180 for the bed
  shelfTop: 76,     // board rests here: 76 + 19 mm board = 95 mm step, half of 190
  shelfT: 8,        // shelf thickness
  boardDepth: 140,  // 1x6 board actual depth (5.5 in)
  legT: 8,          // front leg thickness
  gusset: 20,       // 45 deg gusset legs under the shelf
  hole: 4.5,        // screw hole / slot width
  holeX: [50, 110], // board screw holes, distance from trim face
};
function build(P){
  const {W,backT,thinT,slotBottom,top,shelfTop,shelfT,boardDepth,legT,gusset,hole,holeX}=P;
  const sb=shelfTop-shelfT, xf=backT+boardDepth, xl=xf-legT, h=hole/2;
  if(!(top<=180 && xf<=180)) throw new Error('does not fit A1 mini bed');
  if(!(holeX[0]-h>backT+gusset && holeX[1]+h<xl-gusset)) throw new Error('holes hit gussets');
  const hx=holeX.flatMap(x=>[x-h,x+h]);
  const full=[[0,0],[backT,0],[backT,sb-gusset],[backT+gusset,sb],...hx.map(x=>[x,sb]),[xl-gusset,sb],[xl,sb-gusset],[xl,0],[xf,0],[xf,shelfTop],...hx.slice().reverse().map(x=>[x,shelfTop]),[backT,shelfTop],[backT,slotBottom],[thinT,slotBottom],[thinT,top],[0,top],[0,slotBottom]];
  const mid=[
    [[0,0],[backT,0],[backT,sb-gusset],[backT+gusset,sb],[hx[0],sb],[hx[0],shelfTop],[backT,shelfTop],[backT,slotBottom],[thinT,slotBottom],[0,slotBottom]],
    [[hx[1],sb],[hx[2],sb],[hx[2],shelfTop],[hx[1],shelfTop]],
    [[hx[3],sb],[xl-gusset,sb],[xl,sb-gusset],[xl,0],[xf,0],[xf,shelfTop],[hx[3],shelfTop]],
  ];
  const caps=[[[hx[0],sb],[hx[1],sb],[hx[1],shelfTop],[hx[0],shelfTop]],[[hx[2],sb],[hx[3],sb],[hx[3],shelfTop],[hx[2],shelfTop]],[[0,slotBottom],[thinT,slotBottom],[thinT,top],[0,top]]];
  const z1=(W-hole)/2, z2=(W+hole)/2, tris=[];
  const area=p=>p.reduce((s,a,i)=>{const b=p[(i+1)%p.length];return s+a[0]*b[1]-b[0]*a[1]},0)/2;
  const ccw=p=>area(p)<0?p.slice().reverse():p;
  function earcut(poly){
    let idx=poly.map((_,i)=>i), out=[], guard=0;
    const cr=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
    while(idx.length>3 && guard++<10000){
      let cut=false;
      for(let k=0;k<idx.length;k++){
        const i0=idx[(k-1+idx.length)%idx.length], i1=idx[k], i2=idx[(k+1)%idx.length];
        const a=poly[i0],b=poly[i1],c=poly[i2];
        if(cr(a,b,c)<=1e-9) continue;
        let bad=false;
        for(const j of idx){ if(j===i0||j===i1||j===i2) continue; const q=poly[j];
          if(cr(a,b,q)>=-1e-9&&cr(b,c,q)>=-1e-9&&cr(c,a,q)>=-1e-9){bad=true;break;} }
        if(bad) continue;
        out.push([i0,i1,i2]); idx.splice(k,1); cut=true; break;
      }
      if(!cut) throw new Error('earcut stuck');
    }
    out.push(idx); return out;
  }
  const V=(p,z)=>[p[0],p[1],z];
  function cap(poly,z,up){ const p=ccw(poly); for(const [a,b,c] of earcut(p)) tris.push(up?[V(p[a],z),V(p[b],z),V(p[c],z)]:[V(p[a],z),V(p[c],z),V(p[b],z)]); }
  function walls(poly,za,zb){ const p=ccw(poly); for(let i=0;i<p.length;i++){ const a=p[i],b=p[(i+1)%p.length];
    tris.push([V(a,za),V(b,za),V(b,zb)]); tris.push([V(a,za),V(b,zb),V(a,zb)]); } }
  cap(full,0,false); walls(full,0,z1);
  for(const c of caps){ cap(c,z1,true); cap(c,z2,false); }
  for(const m of mid) walls(m,z1,z2);
  walls(full,z2,W); cap(full,W,true);
  return {tris, volume:(Math.abs(area(full))*(W-hole)+mid.reduce((s,m)=>s+Math.abs(area(m)),0)*hole)/1000};
}
function toSTL(tris,name){
  const n=(a,b,c)=>{const u=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],v=[c[0]-a[0],c[1]-a[1],c[2]-a[2]];
    const x=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];const l=Math.hypot(...x)||1;return x.map(q=>q/l);};
  const f=q=>q.toFixed(4);
  return 'solid '+name+'\n'+tris.map(([a,b,c])=>'facet normal '+n(a,b,c).map(f).join(' ')+'\n outer loop\n'+[a,b,c].map(p=>'  vertex '+p.map(f).join(' ')).join('\n')+'\n endloop\nendfacet').join('\n')+'\nendsolid '+name+'\n';
}
function check(tris){
  const m=new Map(), k=p=>p.map(q=>q.toFixed(4)).join(',');
  for(const t of tris) for(let i=0;i<3;i++){const e=k(t[i])+'>'+k(t[(i+1)%3]); m.set(e,(m.get(e)||0)+1);}
  let bad=0; for(const [e,c] of m){const [a,b]=e.split('>'); if(c!==1||m.get(b+'>'+a)!==1) bad++;}
  return bad;
}
if (typeof require!=='undefined' && typeof module!=='undefined' && require.main===module){
  const {tris}=build(P); const bad=check(tris); if(bad) throw new Error(bad+' bad edges');
  require('fs').writeFileSync(__dirname+'/dog-step-bracket.stl', toSTL(tris,'dog_step_bracket'));
  console.log('ok', tris.length, 'triangles');
}
if (typeof module!=='undefined') module.exports={P,build,toSTL,check};

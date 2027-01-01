// Criterion "typical layout + best company" — fixed before the replay was run.
// Layout (exact combinatorics, not fitted): 2-3 odd, 2-3 numbers <=21, no two consecutive,
// sum inside the exact middle half, amplitude 24..35.
// Mains: among quintets with that layout, the one whose 10 pairs came out together most often
// (same draw, both machines). Tie -> first in ascending enumeration.
// Ball: the ball under which those five numbers matched best per draw of that ball (both machines). Tie -> lower ball.
const fs = require('fs');
//   bun structure.js <draws.json> pick "<excluded numbers>" "<excluded balls>"
//   bun structure.js <draws.json> replay
const d = JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const B = d.baloto, R = d.revancha, N = B.length;

// exact sum quartiles
const sumCnt = new Float64Array(250);
for (let a=1;a<=39;a++)for(let b=a+1;b<=40;b++)for(let c=b+1;c<=41;c++)for(let e=c+1;e<=42;e++)for(let f=e+1;f<=43;f++)sumCnt[a+b+c+e+f]++;
let tot=962598, acc=0, QLO=-1, QHI=-1;
for (let s=0;s<250;s++){acc+=sumCnt[s]; if(QLO<0&&acc>=tot*0.25)QLO=s; if(QHI<0&&acc>=tot*0.75)QHI=s;}

const typical = (m)=>{ const s=[...m].sort((x,y)=>x-y); const odd=s.filter(x=>x%2).length, low=s.filter(x=>x<=21).length;
  const sum=s.reduce((x,y)=>x+y,0); let cons=0; for(let i=1;i<5;i++) if(s[i]-s[i-1]===1) cons++;
  const amp=s[4]-s[0];
  return {odd:(odd===2||odd===3), low:(low===2||low===3), sum:(sum>=QLO&&sum<=QHI), cons:cons===0, amp:(amp>=24&&amp<=35)}; };

const P = Array.from({length:44},()=>new Int32Array(44));
const BM = Array.from({length:17},()=>new Int32Array(44));
const BC = new Int32Array(17);
function add(dr){ const m=dr.main; for(let i=0;i<5;i++){ BM[dr.super][m[i]]++; for(let j=i+1;j<5;j++){P[m[i]][m[j]]++;P[m[j]][m[i]]++;} } BC[dr.super]++; }

function bestQuintet(exM){
  const ok=[]; for(let n=1;n<=43;n++) if(!exM.has(n)) ok.push(n);
  let best=-1, bq=null; const L=ok.length;
  for(let i=0;i<L;i++){const a=ok[i]; const Pa=P[a];
   for(let j=i+1;j<L;j++){const b=ok[j]; if(b===a+1)continue; const Pb=P[b]; const s2=Pa[b];
    for(let k=j+1;k<L;k++){const c=ok[k]; if(c===b+1)continue; const Pc=P[c]; const s3=s2+Pa[c]+Pb[c];
     for(let l=k+1;l<L;l++){const e=ok[l]; if(e===c+1)continue; const Pe=P[e]; const s4=s3+Pa[e]+Pb[e]+Pc[e];
      const odd4=(a&1)+(b&1)+(c&1)+(e&1), low4=(a<=21)+(b<=21)+(c<=21)+(e<=21), sum4=a+b+c+e;
      for(let q=l+1;q<L;q++){const f=ok[q]; const amp=f-a; if(amp<24)continue; if(amp>35)break; if(f===e+1)continue;
        const odd=odd4+(f&1); if(odd<2||odd>3)continue; const low=low4+(f<=21); if(low<2||low>3)continue;
        const sum=sum4+f; if(sum<QLO||sum>QHI)continue;
        const s5=s4+Pa[f]+Pb[f]+Pc[f]+Pe[f]; if(s5>best){best=s5;bq=[a,b,c,e,f];}
      }}}}}
  return {q:bq,score:best};
}
function ballRank(q,exB){ const r=[]; for(let s=1;s<=16;s++){ if(exB.has(s)||BC[s]===0)continue; let t=0; for(const m of q)t+=BM[s][m]; r.push({s,rate:t/BC[s],t,n:BC[s]}); }
  r.sort((x,y)=>y.rate-x.rate||x.s-y.s); return r; }

if (process.argv[3]==='replay'){
  const none=new Set(); let nights=0, ballHitB=0, ballHitR=0, mB=0, mR=0; const picks=new Map(); let changes=0, prev='';
  for(let i=0;i<N;i++){
    if(i>=400){
      const {q}=bestQuintet(none); const ball=ballRank(q,none)[0].s;
      const key=q.join(' ')+' + '+ball; picks.set(key,(picks.get(key)||0)+1); if(key!==prev)changes++; prev=key;
      nights++; if(B[i].super===ball)ballHitB++; if(R[i].super===ball)ballHitR++;
      const S=new Set(q); mB+=B[i].main.filter(x=>S.has(x)).length; mR+=R[i].main.filter(x=>S.has(x)).length;
    }
    add(B[i]); add(R[i]);
  }
  const draws=2*nights, exp=draws/16, sd=Math.sqrt(draws*15/256);
  const hits=ballHitB+ballHitR, avg=(mB+mR)/draws, se=Math.sqrt(5*(5/43)*(38/43)*(38/42)/draws);
  console.log(JSON.stringify({nights,draws,ball:{hitsBaloto:ballHitB,hitsRevancha:ballHitR,hits,expected:+exp.toFixed(2),z:+((hits-exp)/sd).toFixed(2)},
    mains:{matchesBaloto:mB,matchesRevancha:mR,avg:+avg.toFixed(4),expected:+(25/43).toFixed(4),z:+((avg-25/43)/se).toFixed(2)},distinctTickets:picks.size,changes},null,1));
} else {
  // description of layout in data
  const all=[...B,...R]; const c={odd:0,low:0,sum:0,cons:0,amp:0,all:0};
  for(const dr of all){const t=typical(dr.main); for(const k of ['odd','low','sum','cons','amp']) if(t[k])c[k]++; if(t.odd&&t.low&&t.sum&&t.cons&&t.amp)c.all++;}
  // exact share of typical layout
  let ex=0; for (let a=1;a<=39;a++)for(let b=a+1;b<=40;b++)for(let cc=b+1;cc<=41;cc++)for(let e=cc+1;e<=42;e++)for(let f=e+1;f<=43;f++){const t=typical([a,b,cc,e,f]); if(t.odd&&t.low&&t.sum&&t.cons&&t.amp)ex++;}
  console.log('sum middle half',QLO,QHI,'| data shares over',all.length,'draws:',Object.fromEntries(Object.entries(c).map(([k,v])=>[k,(v/all.length).toFixed(3)])),'| exact share all five:',(ex/962598).toFixed(4),ex);
  for(let i=0;i<N;i++){add(B[i]);add(R[i]);}
  // the numbers and balls of the tickets already on record for the night
  const exM=new Set(), exB=new Set();
  for(const x of (process.argv[4]||'').split(/[ ,]+/).filter(Boolean)) exM.add(+x);
  for(const x of (process.argv[5]||'').split(/[ ,]+/).filter(Boolean)) exB.add(+x);
  const free=bestQuintet(new Set()); console.log('unconstrained-by-exclusions pick:',free.q.join(' '),'score',free.score, 'ball',ballRank(free.q,new Set()).slice(0,4).map(x=>x.s+':'+x.rate.toFixed(3)).join(' '));
  const {q,score}=bestQuintet(exM); console.log('TICKET mains',q.join(' '),'pair-sum',score,'(expected for a random quintet',(10*2*N*20/1806).toFixed(1)+')','amp',q[4]-q[0],'sum',q.reduce((x,y)=>x+y,0));
  const pr=[]; for(let i=0;i<5;i++)for(let j=i+1;j<5;j++)pr.push(q[i]+'-'+q[j]+':'+P[q[i]][q[j]]); console.log('pairs',pr.join(' '));
  const br=ballRank(q,exB); console.log('balls ranked (allowed):',br.map(x=>x.s+':'+x.rate.toFixed(3)+'('+x.t+'/'+x.n+')').join(' '));
  const S=new Set(q); const bk=[]; for(let n=1;n<=43;n++){ if(exM.has(n)||S.has(n))continue; let t=0; for(const m of q)t+=P[n][m]; bk.push({n,t}); }
  bk.sort((x,y)=>y.t-x.t||x.n-y.n); console.log('backup mains by company with the ticket:',bk.slice(0,10).map(x=>x.n+':'+x.t).join(' '));
}

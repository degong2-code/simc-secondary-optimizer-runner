const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
// Exercise exact product driver closures with deterministic timers and API.
const root=path.resolve(__dirname,'..');
const flush=async()=>{for(let i=0;i<40;i++)await Promise.resolve()};
function setup(kind){
 const src=fs.readFileSync(path.join(root,'addons',`ssfindout_addon_${kind}.js`),'utf8');
 const start=src.indexOf('  // Lab168 research:');
 const end=src.indexOf('  const refreshBtn=',start); assert(start>=0&&end>start);
 const snippet=src.slice(start,end);
 let now=0,seq=0,timers=new Map(),events=[],pending=[];
 const schedule=(fn,ms)=>{let id=++seq;timers.set(id,{fn,at:now+ms});return id};
 const tick=async ms=>{const target=now+ms;while(true){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>target)break;now=next[1].at;timers.delete(next[0]);next[1].fn();await flush();}now=target;await flush()};
 const snapshot={current:{ordinal:1,state:'ACTIVE'},counts:{ACTIVE:1}};
 const b={campaign:'c',running:false,busy:false,stopRequested:false,cancelPending:false,driverTask:null,driver:null,knownStatus:snapshot,snapshot,plan:[{}],plannedCount83:1,campaignControls160:null,progressDetailOverride:null,progressError:'',actionError83:'',preparationNotice83:'',liveStep83:null,state:{},status:{},terminal:new Set(['COMPLETE','HELD','CAMPAIGN_PAUSED']),observedComparison:false,draw(){},drawLiveStatus(){},focusProgress160(){},calculationPlanFacts118(){return[]},executionFacts160(){return[]},requestCalculationConsent118:async()=>true,ordinaryBusy:()=>false,error(e){throw e},showError(e){throw e},dataUrl:()=>'/c',url:()=>'/c',button:(label,fn)=>fn,btn:(id,label,fn)=>fn,renderCampaignStatus(){},refreshStatus:async()=>{},renderComparison:async()=>{},compare:async()=>{},action:async fn=>fn(),setTimeout:schedule,clearTimeout:id=>timers.delete(id),api:(url,opt)=>{events.push({url,t:now,resume:opt.payload.resume});if(url.endsWith('/cancel'))return Promise.resolve({});return new Promise(resolve=>pending.push(resolve))}};
 vm.createContext(b);vm.runInContext(snippet+'\nglobalThis.go=runBtn;globalThis.stop='+ (kind==='a'?'cancelBtn':'stopBtn')+';',b);
 return {b,events,timers,tick,async start(){b.go();await flush()},async answer(state='ACTIVE',ordinal=1){assert(pending.length===1);pending.shift()({state,...(ordinal===null?{}:{ordinal})});await flush()},get pending(){return pending.length},async stop(){const p=b.stop();await flush();return {p}}};
}
(async()=>{
 let results=[];
 for(const kind of ['a','b']){
  const rec={kind};
  // Stop while asleep at 300 ms, no subsequent advance. Existing wait 1200 ms.
  let h=setup(kind);await h.start();await h.answer();assert.equal(h.timers.size,1);await h.tick(300);let {p}=await h.stop();assert.equal(h.events.filter(x=>x.url.endsWith('/cancel')).length,1);await h.tick(1200);await p;assert.equal(h.events.length,2);assert.equal(h.timers.size,0);rec.idle_cancel_ms=h.events[1].t-300;assert.equal(rec.idle_cancel_ms,0);
  // In-flight request must finish before cancellation, even if stop requested.
  h=setup(kind);await h.start();await h.tick(200);({p}=await h.stop());assert.equal(h.events.length,1);await h.tick(500);await h.answer();assert.equal(h.events.length,2);await h.tick(1500);await p;assert.equal(h.events.length,2);assert.equal(h.timers.size,0);rec.after_response_cancel_ms=h.events[1].t-700;assert.equal(rec.after_response_cancel_ms,0);
  // Normal loop unchanged: exact same poll delay, resume only first step.
  h=setup(kind);await h.start();await h.answer();await h.tick(1499);assert.equal(h.events.length,1);await h.tick(1);assert.equal(h.events.length,2);await h.answer('COMPLETE',null);assert.equal(h.timers.size,0);assert.deepEqual(h.events.map(x=>[x.url,x.t,x.resume]),[['/c/advance',0,true],['/c/advance',1500,false]]);rec.normal_poll_ms=1500;
  // Resume after stop and duplicate stop: only one cancel, no stale timer.
  h=setup(kind);await h.start();await h.answer();await h.tick(100);p=h.b.stop();let q=h.b.stop();await h.tick(1500);await p;await q;assert.equal(h.events.filter(x=>x.url.endsWith('/cancel')).length,1);await h.start();assert.equal(h.pending,1);await h.answer();assert.equal(h.timers.size,1);await h.tick(1500);assert.equal(h.pending,1);await h.answer('COMPLETE',null);assert.equal(h.timers.size,0);assert.equal(h.events.filter(x=>x.url.endsWith('/advance')).length,3);rec.resume=true;
  results.push(rec);
 }
 console.log(JSON.stringify({scope:'exact product driver closures with simulated API/timers',groups:8,results}));
})().catch(e=>{console.error(e);process.exitCode=1});

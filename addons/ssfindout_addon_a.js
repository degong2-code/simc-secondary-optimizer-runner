/* Lab83: status presentation from existing campaign receipts only. */
const addonProgressRenderKey92=new WeakMap();
const addonProgressCompact115=new WeakMap();
function renderAddonProgress83(root,{snapshot=null,planned=null,driving=false,stopping=false,checking=false,error='',kind='조합'}={}){
 const E=(tag,text='',cls='')=>{const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e;};
 const num=n=>Number.isInteger(n)&&n>=0,fmt=n=>num(n)?n.toLocaleString('ko-KR'):'—';
 const labels={COMPLETE:'완료',ACTIVE:'계산 중',LAUNCHING:'실행 확인 중',PREPARING:'준비 중',PREPARED:'준비 완료',PENDING:'대기',PAUSED:'일시 중지',HELD:'확인 필요',UNRESOLVED:'원본 확인 필요',EXCLUDED:'제외'};
 const counts=snapshot?.counts;const entries=counts&&typeof counts==='object'?Object.entries(counts).filter(([k,n])=>num(n)&&n>0):[];
 const validCounts=counts&&typeof counts==='object'&&Object.values(counts).every(num);
 const total=validCounts?Object.values(counts).reduce((a,b)=>a+b,0):null;
 const done=validCounts?(counts.COMPLETE??0):null;
 const attention=entries.some(([k])=>['HELD','UNRESOLVED'].includes(k));
 const active=['ACTIVE','LAUNCHING','PREPARING'].includes(snapshot?.current?.state)||entries.some(([k])=>['ACTIVE','LAUNCHING','PREPARING'].includes(k));
 const finished=validCounts&&total>0&&done>0&&done+(counts.EXCLUDED??0)===total&&(!num(planned)||planned===total);
 const title=error?'상태 확인 필요':stopping?'중단 요청 중':snapshot?.paused&&active?'현재 '+kind+' 종료 대기':snapshot?.paused?'일시 중지':driving?'순차 계산 중':checking?'상태 확인 중':attention?'확인 필요':finished?kind+' 계산 완료':active?'서버 실행 상태 확인':snapshot?'저장된 실행 상태':'상태 미확인';
 const tone=error||attention?'attention':finished&&!snapshot?.paused&&!stopping?'complete':'normal';
 const p=snapshot?.current?.native_progress;
 const live=kind==='조합'&&p&&num(p.completed_cases)&&num(p.native_attempts)&&num(p.native_budget)&&
   p.completed_cases<=p.native_attempts&&p.native_attempts<=p.native_budget&&p.native_budget>0?p:null;
 const eligible=validCounts?total-(counts.EXCLUDED??0)-(counts.UNRESOLVED??0):null;
 // A: the full-plan ordinal is a location, never another progress bar.
 if(kind==='조합'){
   const current=snapshot?.current;
   const exactPosition=validCounts&&(!num(planned)||planned===total)&&num(current?.ordinal)&&current.ordinal>0&&current.ordinal<=total;
   const position=exactPosition?fmt(current.ordinal)+' / '+fmt(total):num(current?.ordinal)&&current.ordinal>0?'#'+fmt(current.ordinal):null;
   const coverage=validCounts&&eligible>0&&done<=eligible?fmt(done)+' / '+fmt(eligible)+'개':null;
   const currentState=labels[current?.state]||current?.state||'';
   const liveCase=current?.state==='ACTIVE'?live:null;
   const bar=Boolean(liveCase&&liveCase.worker_running===true&&!error&&!snapshot?.paused);
   const displayTitle=error||stopping||snapshot?.paused?title:currentState||title;
   const summary=entries.filter(([k,n])=>!(k==='COMPLETE'&&coverage)&&!(k===current?.state&&n===1&&displayTitle===currentState)).map(([k,n])=>(labels[k]||k)+' '+fmt(n)).join(' · ');
   const structural=JSON.stringify([displayTitle,tone,error,position,coverage,summary,num(planned)?planned:null,total,validCounts,currentState,current?.detail??null,Boolean(error&&snapshot),liveCase?.native_budget??null,bar,liveCase?.worker_running??null]);
   const prev=addonProgressCompact115.get(root);
   function updateCase(ref){
     if(!liveCase||!ref.value)return;
     const val=fmt(liveCase.completed_cases)+' / '+fmt(liveCase.native_budget);
     const info=[liveCase.native_attempts!==liveCase.completed_cases?'측정 시도 '+fmt(liveCase.native_attempts)+'회':'',bar?'':'마지막 확인 기록'].filter(Boolean).join(' · ');
     if(ref.info.hidden!==!info)ref.info.hidden=!info;
     if(ref.value.textContent!==val)ref.value.textContent=val;
     if(ref.info.textContent!==info)ref.info.textContent=info;
     if(ref.track){
       const now=String(liveCase.completed_cases),width=(100*liveCase.completed_cases/liveCase.native_budget)+'%',status=liveCase.completed_cases===liveCase.native_budget?'COMPLETE':'ACTIVE';
       if(ref.track.getAttribute('aria-valuenow')!==now)ref.track.setAttribute('aria-valuenow',now);
       if(ref.fill.style.flexBasis!==width)ref.fill.style.flexBasis=width;
       if(ref.fill.dataset.state!==status)ref.fill.dataset.state=status;
     }
   }
   if(prev?.structural===structural&&root.firstChild===prev.head){updateCase(prev);return;}
   root.replaceChildren();root.classList.add('lab83-progress');root.dataset.tone=tone;
   const head=E('div','','lab83-progress-head');head.append(E('strong','조합 실행'),E('span',displayTitle,'lab83-state'));root.append(head);
   const ref={structural,head};
   const row=(label,value,cls='lab83-progress-meta')=>{const el=E('div','',cls);el.append(E('span',label),E('strong',value));root.append(el);return el;};
   if(error)root.append(E('p',error,'lab83-error'));
   if(position)row('현재 조합',position,'lab83-current');
   if(!exactPosition)row(num(planned)?'확정 계획':'상태 집계',fmt(num(planned)?planned:total)+'개');
   if(coverage)row('계산 대상 완료',coverage);
   if(summary)root.append(E('p',summary,'lab83-muted'));
   if(!validCounts)root.append(E('p','조합 상태 집계 미확인','lab83-muted'));
   else if(num(planned)&&planned!==total)root.append(E('p','계획 수와 상태 집계가 다릅니다.','lab83-muted'));
   if(currentState&&displayTitle!==currentState&&!error)root.append(E('p','현재 상태 · '+currentState,'lab83-muted'));
   if(liveCase){
     const line=row(bar?'현재 조합 측정':liveCase.worker_running?'마지막 확인 사례':'작업자 실행 확인 중','');ref.value=line.lastChild;
     ref.value.style.fontSize='16px';
     if(bar){
       ref.track=E('div','','lab83-track lab83-case-track');ref.track.style.gap='0';
       ref.track.setAttribute('role','progressbar');ref.track.setAttribute('aria-label','현재 조합 측정 완료 / 측정 한도');
       ref.track.setAttribute('aria-valuemin','0');ref.track.setAttribute('aria-valuemax',String(liveCase.native_budget));
       // Lab116: one visual segment per admitted case-budget unit.
       // Keep the same two DOM elements; the mask clips BOTH empty track and
       // committed fill at exact fractional boundaries. No new timers or reads.
       if(liveCase.native_budget<=64){
         const step=100/liveCase.native_budget;
         const edge=`calc(${step}% - min(0.8px, ${step*0.20}%))`;
         ref.track.style.maskImage=`repeating-linear-gradient(to right,#000 0,#000 ${edge},transparent ${edge},transparent ${step}%)`;
         ref.track.style.borderRadius='0';ref.track.style.height='8px';
       }
       ref.fill=E('span');ref.fill.style.flexGrow='0';ref.track.append(ref.fill);root.append(ref.track);
     }
     ref.info=E('p','','lab83-muted');root.append(ref.info);updateCase(ref);
   }
   if(current?.detail)root.append(E('p',String(current.detail),'lab83-detail-text'));
   if(error&&snapshot)root.append(E('p','위 집계는 마지막 확인 기록입니다.','lab83-muted'));
   addonProgressCompact115.set(root,ref);addonProgressRenderKey92.delete(root);return;
 }
 // Cache only the actual rendered projection, not the server status or polling.
 const key=JSON.stringify([kind,title,tone,error,num(planned)?planned:null,total,validCounts,entries,
   snapshot?.current?.ordinal??null,snapshot?.current?.state??null,snapshot?.current?.detail??null,Boolean(error&&snapshot),live]);
 if(addonProgressRenderKey92.get(root)===key&&root.firstChild)return;
 root.replaceChildren();root.classList.add('lab83-progress');root.dataset.tone=tone;
 const head=E('div','','lab83-progress-head');head.append(E('strong',kind+' 실행'),E('span',title,'lab83-state'));root.append(head);
 if(error)root.append(E('p',error,'lab83-error'));
 const meta=E('div','','lab83-progress-meta');meta.append(E('span',num(planned)?'확정 계획':'상태 집계'),E('strong',fmt(num(planned)?planned:total)+'개'));root.append(meta);
 if(validCounts&&total>0){
   const track=E('div','','lab83-track');track.setAttribute('role','img');track.setAttribute('aria-label',entries.map(([k,n])=>(labels[k]||k)+' '+n+'개').join(', '));
   for(const [k,n] of entries){const seg=E('span');seg.dataset.state=k;seg.style.flexGrow=String(n);track.append(seg);}root.append(track);
   const legend=E('div','','lab83-legend');for(const [k,n] of entries){const el=E('span');const dot=E('i');dot.dataset.state=k;el.append(dot,E('span',labels[k]||k),E('strong',fmt(n)));legend.append(el);}root.append(legend);
   if(num(planned)&&planned!==total)root.append(E('p','계획 수와 상태 집계가 다릅니다.','lab83-muted'));
 }else root.append(E('p',kind+' 상태 집계 미확인','lab83-muted'));
 if(snapshot?.current?.ordinal!=null){const current=E('div','','lab83-current');current.append(E('span','현재 '+kind),E('strong','#'+String(snapshot.current.ordinal)+' · '+(labels[snapshot.current.state]||snapshot.current.state||'상태 미확인')));root.append(current);}
 if(snapshot?.current?.detail)root.append(E('p',String(snapshot.current.detail),'lab83-detail-text'));
 if(error&&snapshot)root.append(E('p','위 집계는 마지막 확인 기록입니다.','lab83-muted'));
 addonProgressRenderKey92.set(root,key);
}

/* Lab82 presentation only: server-owned ranking, no new calculation/selection authority. */
function renderAddonComparison82(root,doc,{itemName,craftName,craftLabel=craftName,craftIcon,openDetail}={}){
  const E=(tag,text='',cls='')=>{const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e;};
  const fmt=(v,d=1)=>typeof v==='number'&&Number.isFinite(v)?v.toLocaleString('ko-KR',{minimumFractionDigits:d,maximumFractionDigits:d}):'—';
  const valid=v=>typeof v==='number'&&Number.isFinite(v);
  const keys=['crit_rating','haste_rating','mastery_rating','versatility_rating'];const labels=['치명','가속','특화','유연'];
  const rows=Array.isArray(doc.rows)?doc.rows:[],leader=rows.find(r=>r.observed_rank===1),top=leader?.observed_dps_mean;
  root.replaceChildren();root.classList.add('lab82-comparison');
  const header=E('div','','lab82-comparison-header');header.append(E('h2','조합 비교'));
  {const counts=E('div','','lab82-counts');for(const [label,key] of [['관측 세션','unique_observed_sessions'],['제외','excluded_count'],['미완료','outstanding_count'],['원본 미확정','unresolved_source_count']]){const n=E('span');n.append(E('small',label),E('strong',fmt(doc[key],0)));counts.append(n);}header.append(counts);}
  root.append(header);
  if(!rows.length){root.append(E('p','아직 관측된 조합이 없습니다. 계산 진행 및 보류 상태는 조합 계획에서 확인하세요.','empty'));return;}
  const table=E('div','','lab82-grid');table.setAttribute('role','table');table.setAttribute('aria-label','조합별 관측 DPS 및 목표 스탯 비교');
  const head=E('div','','lab82-row lab82-head');head.setAttribute('role','row');for(const label of ['순위','장신구 · 장식 · 소모품','관측 DPS / SEM','CHMV · 절대 rating / 비율','95% 비교','']){const cell=E('div',label);cell.setAttribute('role','columnheader');head.append(cell);}table.append(head);
  function gearLine(items,craft=false){const line=E('div','','lab82-gear-group');if(!items?.length){line.append(E('small','—'));return line;}for(const x of items){const title=craft?craftName(x):itemName(x.item_id);const item=E('div','','lab82-gear-item');const ico=designEquipmentIcon(craft?craftIcon(x):x.item_id);const text=E('span',craft?craftLabel(x):title);text.title=title;item.append(ico,text);line.append(item);}return line;}
  for(const row of rows){const line=E('div','','lab82-row');line.setAttribute('role','row');if(row===leader)line.dataset.leader='true';
    const rank=E('div','','lab82-rank');rank.append(E('strong',fmt(row.observed_rank,0)),E('small','조합 '+(row.ordinal??'—')));
    const gear=E('div','','lab82-gear');gear.append(gearLine(row.trinkets),gearLine(row.embellishments,true));
    if(row.consumable_variant){const v=row.consumable_variant;
      const gem=v.special_gem_id===null?'미사용':(Array.from(document.getElementById('season-verified-special-gem')?.options||[]).find(o=>o.value==='gem:'+v.special_gem_id)?.textContent||'#'+v.special_gem_id);
      const pot=Array.from(document.getElementById('potion')?.options||[]).find(o=>o.value===v.potion)?.textContent||v.potion;
      gear.append(E('small','특수보석: '+gem),E('small','딜 물약: '+pot));}
    const dps=E('div','','lab82-dps');dps.append(E('strong',fmt(row.observed_dps_mean)),E('small',valid(row.simc_sem)?'SEM '+fmt(row.simc_sem,2):'SEM —'));
    if(valid(top)&&top>0&&valid(row.observed_dps_mean)){const delta=(row.observed_dps_mean/top-1)*100;dps.append(E('small',row===leader?'관측 1순위 대비 기준':(delta>0?'+':'')+fmt(delta,2)+'% · 1순위 대비','lab82-delta'));}
    line.append(rank,gear,dps);
    const composition=E('div','','lab89-a-composition'),statGrid=E('div','','lab89-a-stats');
    const ratings=keys.map(k=>row.absolute_rating_T?.[k]);const total=row.final_T;
    keys.forEach((k,i)=>{const cell=E('div','','lab82-stat');cell.dataset.stat=String(i);cell.append(E('small',labels[i]),E('strong',fmt(ratings[i],0)),E('small',valid(row.percent_of_final_T?.[k])?fmt(row.percent_of_final_T[k],1)+'%':'—'));statGrid.append(cell);});
    composition.append(statGrid);
    // Never infer missing stats or normalize an inconsistent final budget.
    if(valid(total)&&total>0&&ratings.every(v=>valid(v)&&v>=0)&&Math.abs(ratings.reduce((a,b)=>a+b,0)-total)<1e-6){
      const bar=E('div','','lab86-statbar');bar.setAttribute('role','img');bar.setAttribute('aria-label',labels.map((n,i)=>n+' '+fmt(ratings[i],0)+' rating').join(', '));ratings.forEach((v,i)=>{if(v>0){const seg=E('span');seg.dataset.stat=i;seg.style.flexGrow=String(v);seg.title=labels[i]+' '+fmt(v,0);bar.append(seg);}});composition.append(bar);
    }
    composition.append(E('small',valid(total)?'합계 '+fmt(total,0)+' rating':'합계 미측정','lab86-total'));line.append(composition);
    const compare=E('div','','lab82-confidence');const label=row.pairwise_95_vs_observed_leader?.label;
    const msg=row===leader?'관측 1순위':label==='OBSERVED_LOWER_AT_NOMINAL_95'?'명목 95% 열세':label?'명목 95% 미확정':'비교 미확정';
    compare.append(E('strong',msg),E('small',valid(row.material_near_rating_alternative_count)?'근접 대안 '+fmt(row.material_near_rating_alternative_count,0):'근접 대안 —'));line.append(compare);
    const action=E('div','','lab82-detail');const btn=E('button','상세','btn secondary');btn.type='button';btn.disabled=!row.session_id;btn.setAttribute('aria-label',('조합 '+(row.ordinal??''))+' 상세 결과');btn.addEventListener('click',()=>openDetail?.(row.session_id));action.append(btn);line.append(action);
    [...line.children].forEach(x=>x.setAttribute('role','cell'));table.append(line);
  }
  root.append(table,E('p','95% 비교는 독립 평균 가정의 명목 비교입니다. 독립성·다중비교 보정 및 전역 최적해는 입증되지 않았습니다. 관측 DPS 순위와 통계적 우위는 별개입니다.','hint lab82-proof'));
}
/* Optional same-page Addon A controller. No core solver or background service. */
document.addEventListener("DOMContentLoaded",()=>{
  "use strict";
  const host=document.getElementById("view-optimizer");
  const submit=document.querySelector(".submit-panel");
  if(!host||!submit)return;
  const prefix="/api/v1/addon-a/campaigns";
  const node=(tag,text="",cls="")=>{const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e;};
  const button=(label,action,cls="btn secondary")=>{const b=node("button",label,cls);b.type="button";b.addEventListener("click",action);return b;};
  const panel=node("details","","panel fold");panel.id="addon-a-panel";
  panel.append(node("summary","조합 최적화 (Addon A)"));
  panel.append(node("p","기존 직업·특성·목표 레벨·특수장비·소모품·전투 설정을 그대로 사용합니다. 선택 조합마다 CHMV를 독립 탐색합니다.","hint"));
  const mode=node("select");mode.id="addon-a-mode";mode.setAttribute("aria-label","Addon A 탐색 범위");
  for(const [value,label] of [["trinkets","장신구"],["embellishments","장식"],["joint","장신구 + 장식"],["consumables","특수보석 / 딜 물약"]]){
    const o=node("option",label);o.value=value;mode.append(o);
  }
  mode.value="consumables";
  const trinketBox=node("div"),craftBox=node("div");
  const autoCraftLabel=node("label","", "joint-inline-mode");
  const autoCraftStats=node("select");autoCraftStats.id="addon-a-auto-craft-stats";
  autoCraftStats.setAttribute("aria-label","제작 스탯 배정");
  for(const [value,label] of [["auto","자동 배정"],["locked","수동 입력"]]){const o=node("option",label);o.value=value;autoCraftStats.append(o);}
  autoCraftStats.value="auto";
  autoCraftLabel.append(document.createTextNode("제작 스탯"),autoCraftStats);
  const trinkets=new Map(),crafts=new Map();
  const sharedSlots=new Map(),sharedEffects=new Set(),sharedEffectLocks=new Set();
  let sharedRows=[],sharedIssue='',sharedSignature='',sharedGear=null;
  let scope=null,campaign=null,running=false,busy=false,stopRequested=false;
  let knownStatus=null,driverTask=null,cancelPending=false,liveStep83=null;
  let plannedCount83=null,actionError83="",preparationStage83="",preparationStarted83=0,preparationNotice83="";
  const status=node("p","후보를 선택한 후 최적 조합 찾기를 실행하세요.","hint");status.id="addon-a-status";
  status.setAttribute("role","status");status.setAttribute("aria-live","polite");
  const restore=node("select");restore.id="addon-a-restore";restore.setAttribute("aria-label","저장된 Addon A 캠페인");
  const listT=node("div","","selected-trinkets"),listC=node("div");
  const tableWrap=node("div","","lab63-comparison");
  const poolSummary=node("p","","hint lab63-pool-summary");
  const planSummary=node("p","계획 미확정 · 실제 서버 계획 응답 필요","hint lab63-plan-summary");
  const candidateList=node("div","","lab63-candidates");
  const search=node("input");search.type="search";search.placeholder="장신구 후보 검색 · 이름 / ItemID";search.setAttribute("aria-label","Addon A 장신구 후보 검색");
  const poolDetails=node("details","","fold lab63-candidate-picker");poolDetails.append(node("summary","시즌 장신구 후보에서 직접 선택"),search,candidateList);
  function drawCandidatePicker(){
    const q=search.value.trim().toLowerCase();candidateList.replaceChildren();
    const rows=eligibleEquipment("trinket").filter(x=>!q||[x.name,x.name_ko,x.official_name_ko,String(x.item_id)].some(v=>String(v??"").toLowerCase().includes(q)));
    for(const item of rows){const id=Number(item.item_id),b=button("",()=>{try{if(busy||running||cancelPending)return;bindScope();if(!seasonChoice("trinket",id))throw Error("현재 전문화의 시즌 후보를 선택하세요.");if(trinkets.has(id)){if(trinkets.get(id).lock){status.textContent="고정을 해제한 후 후보를 제외하세요.";return;}trinkets.delete(id);}else trinkets.set(id,{value:id,lock:false});draw(true);}catch(e){error(e);}},"lab63-candidate");b.append(designEquipmentIcon(id),node("span",itemName(id)),node("small",trinkets.has(id)?"✓":"+"));b.setAttribute("aria-pressed",String(trinkets.has(id)));b.setAttribute("aria-label",itemName(id)+" 후보");candidateList.append(b);}
    if(!rows.length)candidateList.append(node("p","현재 조회 가능한 후보 없음","hint"));
  }
  search.addEventListener("input",drawCandidatePicker);poolDetails.addEventListener("toggle",()=>{if(poolDetails.open)drawCandidatePicker();});
  const dpsFmt=new Intl.NumberFormat("ko-KR",{maximumFractionDigits:1});
  const isT=()=>["trinkets","joint"].includes(mode.value);
  const isC=()=>["embellishments","joint"].includes(mode.value);
  const candidateBuild=()=>state.seasonGear?.season_build||
    (gemPreparationScopeMatches(state.oilCatalog)?state.oilCatalog.game_build:null);
  const currentScope=()=>JSON.stringify([weaponLayoutScope(),field("ilevel"),candidateBuild()]);
  function bindScope({allowGemSource=false}={}){
    const now=currentScope();
    if(scope!==null&&scope!==now)throw Error("전문화·무기 구성·목표 레벨·시즌이 바뀌었습니다. 후보 초기화 후 다시 선택하세요.");
    if(!state.seasonGear?.season_build&&!(allowGemSource&&candidateBuild()))
      throw Error("현재 시즌 장비 목록이 필요합니다.");
    scope=now;
  }
  function error(e){status.textContent="중단 · "+e.message;actionError83=status.textContent;updateRail83();}
  const itemName=id=>{
    const row=state.seasonGear?.choices?.trinket?.find(x=>x.item_id===id);
    return row?.official_name_ko||row?.name_ko||row?.name||("ItemID "+id);
  };
  // Independent candidate draft. Use original source resolver and serializer;
  // never edit the common form to manufacture a candidate.
  const craftItem=id=>state.seasonGear?.choices?.selectable_stat_craft?.find(x=>x.item_id===id);
  const namedItem=id=>{const r=craftItem(id);return r?.official_name_ko||r?.name_ko||r?.name||('ItemID '+id);};
  const effectToken=r=>r.options.embellishment||'inherent_craft_'+r.item_id;
  const effectMeta=r=>craftMetadata()[effectToken(r)];
  const effectLabel=r=>{const m=effectMeta(r);return m?.official_name_ko||m?.name||(r.options.embellishment||'고유 장식');};
  const statLabel=v=>String(v||'').split('/').map(x=>statNames[Object.keys(craftStats).find(k=>craftStats[k]===x)]||x).join(' / ');
  const craftName=r=>[effectLabel(r),namedItem(r.item_id),slotNames[r.slot]||r.slot,r.ilevel?'ilvl '+r.ilevel:'레벨 미확정',statLabel(r.options.crafted_stats)].join(' · ');
  const editor=node('details','','lab64-editor');editor.id='lab64-editor';
  const editorTitle=node('summary','새 장식 후보 구성');editor.append(editorTitle);
  const editorBody=node('div','','lab64-editor-body');editorBody.id='lab64-craft-input';
  const fields=node('div','','gear-row lab64-fields');editorBody.append(fields);
  const controlsBy={};
  function addField(k,label,tag='select'){
    const l=node('label',label,'lab64-field'),e=node(tag);e.dataset.field=k;e.setAttribute('form','addon-a-candidate-input-scope');e.setAttribute('aria-label','Addon A '+label);controlsBy[k]=e;l.append(e);fields.append(l);return e;
  }
  const cSlot=addField('slot','적용 부위'),cEffect=addField('embellishment','장식 종류'),cItem=addField('item_id','제작장비'),cLevel=addField('ilevel','아이템레벨','input'),cA=addField('stat_a','스탯 1'),cB=addField('stat_b','스탯 2');
  cLevel.type='number';cLevel.min='1';cLevel.max='1000';cLevel.step='1';
  const setOpts=(el,rows,empty,desired='')=>{el.replaceChildren();const o=node('option',empty);o.value='';el.append(o);for(const [v,l] of rows){const o=node('option',l);o.value=String(v);el.append(o);}el.value=[...el.options].some(o=>o.value===String(desired))?String(desired):'';};
  for(const s of [cA,cB])setOpts(s,Object.entries(statNames),'스탯 선택');
  const preview=node('div','','lab64-preview'),previewText=node('span','부위와 장식을 선택하세요.');preview.append(previewText);
  const editorMsg=node('p','','hint lab64-editor-msg');editorMsg.setAttribute('role','status');
  let editingKey=null,editorScope=null;
  function drawCraftPreview(){preview.replaceChildren();const m=craftMetadata()[cEffect.value],item=chosenCraft(cSlot.value,cItem.value?Number(cItem.value):null,cEffect.value||null);if(m&&cSlot.value&&item){preview.append(designEquipmentIcon(m.material_item_id||item.item_id),node('span',(m.official_name_ko||m.name)+' · '+namedItem(item.item_id)));}else preview.append(node('span','부위와 장식을 선택하세요.'));}
  function updateItems(desired=''){
    const token=cEffect.value,slot=cSlot.value;
    const matches=token&&slot?(state.seasonGear?.choices?.selectable_stat_craft||[]).filter(x=>chosenCraft(slot,x.item_id,token)):[];
    const defaultItem=token&&slot?chosenCraft(slot,null,token):null;
    setOpts(cItem,matches.map(x=>[x.item_id,namedItem(x.item_id)+' · #'+x.item_id]),defaultItem?'자동 · '+namedItem(defaultItem.item_id):'부위·장식 선택 후 표시',desired);cItem.disabled=!matches.length;drawCraftPreview();
  }
  function updateEffects(desired='',item=''){
    const opts=craftChoiceMatrix().get(cSlot.value)||[];
    setOpts(cEffect,opts.map(([k,m])=>[k,m.official_name_ko||m.name]),'장식 종류 선택',desired);cEffect.disabled=!opts.length;updateItems(item);
  }
  function resetEditor(r=null,key=null){
    if(scope!==null&&scope!==currentScope())throw Error('전문화·무기 구성·목표 레벨·시즌이 바뀌었습니다. 후보 초기화 후 다시 선택하세요.');if(!state.seasonGear?.season_build)throw Error('현재 시즌 장비 목록이 필요합니다.');editorScope=currentScope();editingKey=key;editorTitle.textContent=r?'장식 후보 수정':'새 장식 후보 구성';editorMsg.textContent='';
    setOpts(cSlot,[...craftChoiceMatrix().keys()].map(s=>[s,slotNames[s]||s]),'적용 부위 선택',r?.slot||'');
    updateEffects(r?effectToken(r):'',r?.item_id||'');
    if(r&&(!cSlot.value||!cEffect.value||!cItem.value))throw Error('현재 원본에서 후보를 수정할 수 없습니다. 기존 후보는 유지합니다.');
    const stats=String(r?.options.crafted_stats||'').split('/');cA.value=Object.keys(craftStats).find(k=>craftStats[k]===stats[0])||'';cB.value=Object.keys(craftStats).find(k=>craftStats[k]===stats[1])||'';
    cLevel.value=r?.ilevel??'';cLevel.placeholder=currentCraftedDefaultIlevel()===null?'직접 입력':'자동 '+currentCraftedDefaultIlevel();
    saveCraft.textContent=r?'변경 저장':'후보 추가';drawCraftPreview();
  }
  function editableCraft(v){return !v.lock&&Object.keys(v.value.options).every(k=>['crafted_stats','embellishment'].includes(k));}
  function openCraftEditor(k=null,token=null,slots=[]){
    try{if(k!==null){placeEditEditor();}if(busy||running||cancelPending)return;const v=k===null?null:crafts.get(k);if(v&&!editableCraft(v))throw Error('고정 또는 보존 옵션이 있는 후보는 직접 수정할 수 없습니다.');resetEditor(v?.value||null,k);
      if(token){
        setOpts(cSlot,slots.map(slot=>[slot,slotNames[slot]||slot]),'적용 부위 선택',slots.length===1?slots[0]:'');
        if(cSlot.value)updateEffects(token);else {setOpts(cEffect,[[token,craftMetadata()[token]?.official_name_ko||craftMetadata()[token]?.name||token]],'장식 종류 선택',token);cEffect.disabled=true;updateItems();}
        editorTitle.textContent='장식 후보 구성 · '+(craftMetadata()[token]?.official_name_ko||craftMetadata()[token]?.name||token);
      }
      editor.open=true;cSlot.focus();}catch(e){editorMsg.textContent=e.message;status.textContent=e.message;}
  }
  cSlot.addEventListener('change',()=>{const wanted=cEffect.value;updateEffects(wanted);});cEffect.addEventListener('change',()=>updateItems());cItem.addEventListener('change',drawCraftPreview);editorBody.addEventListener('change',()=>{editorMsg.textContent='';});editorBody.addEventListener('input',()=>{editorMsg.textContent='';});
  const saveCraft=button('후보 추가',()=>{try{
    if(busy||running||cancelPending)return;
    if(editorScope!==currentScope())throw Error('현재 조건이 변경되었습니다. 후보를 다시 구성하세요.');bindScope();
    const old=editingKey===null?null:crafts.get(editingKey);if(editingKey!==null&&(!old||!editableCraft(old)))throw Error('후보 상태가 변경되었습니다. 다시 선택하세요.');
    const rows=selectedGear(editorBody.id,'embellishments');if(rows.length!==1)throw Error('장식 후보의 부위·스탯·장식을 선택하세요.');
    const r=rows[0],key=JSON.stringify(r);if(crafts.has(key)&&key!==editingKey)throw Error('이미 동일한 후보가 있습니다.');
    if(editingKey!==null&&key!==editingKey){const entries=[...crafts].map(([k,v])=>k===editingKey?[key,{value:r,lock:false}]:[k,v]);crafts.clear();entries.forEach(([k,v])=>crafts.set(k,v));}else if(!crafts.has(key))crafts.set(key,{value:r,lock:false});
    status.textContent='장식 후보 '+(editingKey===null?'추가':'수정')+' 완료 · 공통 설정 유지';editor.open=false;editingKey=null;draw(true);
  }catch(e){editorMsg.textContent=e.message;}},'btn primary');saveCraft.id='lab64-save-craft';
  const cancelEdit=button('취소',()=>{editor.open=false;editingKey=null;});
  const editActions=node('div','','lab64-editor-actions');editActions.append(saveCraft,cancelEdit);editorBody.append(preview,editorMsg,editActions);editor.append(editorBody);
  editor.addEventListener('toggle',()=>{if(editor.open&&editorScope===null){try{resetEditor();}catch(e){editorMsg.textContent=e.message;}}else if(!editor.open){editorScope=null;editingKey=null;}});
  function drawPool(map,root,label){
    root.replaceChildren();
    if(!map.size)root.append(node("p","추가된 후보 없음","hint"));
    let candidateIndex=0;
    for(const [k,v] of map){
      candidateIndex++;
      const line=node("div","","lab63-pool-row");
      const lock=node("input");lock.type="checkbox";lock.checked=v.lock;
      lock.setAttribute("aria-label",label(v.value)+" 고정");
      lock.addEventListener("change",()=>{
        if(lock.checked&&([...map.values()].filter(x=>x.lock).length+(map===crafts?[...pendingDrafts.values()].filter(x=>x.pin.checked).length:0))>=2){
          lock.checked=false;status.textContent="각 종류는 최대 2개까지 고정할 수 있습니다.";return;
        }
        if(busy||running||cancelPending){lock.checked=v.lock;return;}v.lock=lock.checked;updatePoolSummary();updateCompact();
      });
      const isCraft=map===crafts;
      const l=node("div","","lab63-item-name");
      if(isCraft){l.append(node("strong",effectLabel(v.value)),node("small",namedItem(v.value.item_id)+" · "+(slotNames[v.value.slot]||v.value.slot)),node("small",(v.value.ilevel?"ilvl "+v.value.ilevel:"레벨 미확정")+" · "+statLabel(v.value.options.crafted_stats)));l.title=label(v.value)+" · ItemID "+v.value.item_id;if(v.value.options.bonus_id)l.append(node("small","저장 옵션 보존"));}else l.textContent=label(v.value);
      const pin=node("label"," 고정","lab63-pin");pin.prepend(lock);
      const itemId=isCraft?(effectMeta(v.value)?.material_item_id||v.value.item_id):v.value;
      const actions=node("div","","lab64-row-actions");
      const remove=button("×",()=>{if(busy||running||cancelPending||v.lock)return;map.delete(k);draw(true);if(map===trinkets)refreshCandidateCards();},"equipment-compact-clear");remove.disabled=v.lock;remove.title="선택 해제";remove.setAttribute("aria-label",label(v.value)+" 선택 해제");
      if(isCraft){const edit=button("수정",()=>openCraftEditor(k));edit.disabled=!editableCraft(v);if(edit.disabled)edit.title="고정 해제 또는 저장 옵션 보존 필요";actions.append(edit);lock.addEventListener("change",()=>{edit.disabled=!editableCraft(v);});}
      lock.addEventListener("change",()=>{remove.disabled=v.lock;line.dataset.locked=String(v.lock);});line.dataset.locked=String(v.lock);actions.append(remove);if(isCraft){line.classList.add('lab72-complete');const head=node('div','','lab72-craft-head');head.append(designEquipmentIcon(itemId),node('strong',effectLabel(v.value)),pin,actions);line.append(head);const detail=node('div','','lab72-fields');for(const [name,value] of [['적용 부위',slotNames[v.value.slot]||v.value.slot],['제작장비',namedItem(v.value.item_id)],['아이템레벨',v.value.ilevel??'미확정'],['스탯 1',statLabel(String(v.value.options.crafted_stats||'').split('/')[0])],['스탯 2',statLabel(String(v.value.options.crafted_stats||'').split('/')[1])]]){const cell=node('div','','lab72-value');cell.append(node('small',name),node('span',String(value||'미확정')));detail.append(cell);}line.append(detail);if(!editableCraft(v)&&Object.keys(v.value.options).some(k=>!['crafted_stats','embellishment'].includes(k)))line.append(node('small','저장 옵션 보존','hint'));}else{
        line.classList.add('selected-trinket');
        const cap=node('div','','selected-trinket-caption');cap.append(node('small','후보 '+candidateIndex),pin);
        const identity=node('div','','selected-trinket-line');l.className='selected-equipment-name';l.title=label(v.value);identity.append(designEquipmentIcon(itemId),l,cap,remove);line.append(identity);
      }
      root.append(line);
    }
  }
  function updatePoolSummary(){poolSummary.textContent=`장신구 ${trinkets.size}개 · 고정 ${[...trinkets.values()].filter(v=>v.lock).length}/2  /  장식 ${crafts.size}개 · 고정 ${[...crafts.values()].filter(v=>v.lock).length}/2`; }
  // Lab65 presentation: theoretical candidate bound, not admitted plan or actual calls.
  function choose(n,k){if(k<0||n<k)return 0;if(k===0)return 1;if(k===1)return n;if(k===2)return n*(n-1)/2;return 0;}
  function rawPairs(map,k){const pins=[...map.values()].filter(v=>v.lock).length;return choose(map.size-pins,k-pins);}
  function craftPreviewCount(pool){
    const rows=[...pool.values()],occupied=sharedOccupied();
    const pins=rows.filter(x=>x.lock),required=[...sharedEffectLocks];
    const eligible=rows.filter(x=>!occupied.has(x.value.slot));
    if(pins.length>2||pins.some(x=>!eligible.includes(x)))return 0;
    const valid=items=>pins.every(x=>items.includes(x))&&
      required.every(token=>items.some(x=>effectToken(x.value)===token));
    // Count, do not materialize a Cartesian product during every UI draw.
    // Zero/one rows are only possible on positive inherent evidence at server.
    let n=Number(valid([]));
    if(pins.length===2)return Number(pins[0].value.slot!==pins[1].value.slot&&valid(pins));
    if(pins.length===1){
      n+=Number(valid(pins));
      for(const x of eligible)if(x.value.slot!==pins[0].value.slot&&valid([pins[0],x]))n++;
      return n;
    }
    const counts=list=>{const by=new Map();for(const x of list)by.set(x.value.slot,(by.get(x.value.slot)||0)+1);return by;};
    const pairs=list=>choose(list.length,2)-[...counts(list).values()].reduce((sum,k)=>sum+choose(k,2),0);
    if(!required.length)return n+eligible.length+pairs(eligible);
    const a=eligible.filter(x=>effectToken(x.value)===required[0]);
    if(required.length===1)return n+a.length+pairs(eligible)-pairs(eligible.filter(x=>effectToken(x.value)!==required[0]));
    const b=eligible.filter(x=>effectToken(x.value)===required[1]),ac=counts(a),bc=counts(b);
    return a.length*b.length-[...ac].reduce((sum,[slot,k])=>sum+k*(bc.get(slot)||0),0);
  }
  function previewCount(pool=combinedCraftPool()){const t=isT()?rawPairs(trinkets,2):1;
    const c=isC()?craftPreviewCount(pool):1;
    const g=toggleG.checked?gems.size:1,p=toggleP.checked?potions.size:1;
    return {t,c,g,p,total:t*c*g*p};}
  let campaignControls160=null;
  let guidanceIssue117='',guidanceKey117=null, guidanceCraftCount205=0;
  function refreshAAdmission(n=previewCount(),enabled=addonEnabled(),stale=scope!==null&&scope!==currentScope()){
    guidanceIssue117=!enabled?'':stale?'조건 변경 · 후보 초기화 필요':
      toggleC.checked&&sharedIssue?sharedIssue:
      toggleC.checked&&pendingDrafts.size?'미완성 장식 후보를 확인하세요.':
      toggleT.checked&&trinkets.size<2?'장신구 후보를 두 개 이상 선택하세요.':
      toggleG.checked&&[...gems].some(id=>!gemCandidates().has(id))?'특수보석 후보의 검증 조건이 변경되었습니다.':
      toggleP.checked&&[...potions].some(token=>!potionCandidates().has(token))?'딜 물약 후보를 다시 확인하세요.':
      n.total===0?'현재 잠정 조합 없음':'';
    const sharedBlocked=state.busy||state.running||Boolean(state.pendingStartId)||state.executionStatusUncertain||!state.token;
    createBtn.disabled=busy||running||cancelPending||sharedBlocked||!enabled||stale||Boolean(toggleC.checked&&(pendingDrafts.size||sharedIssue))||Boolean(toggleT.checked&&trinkets.size<2)||!!guidanceIssue117;
    runBtn.disabled=busy||running||cancelPending||sharedBlocked||!campaign||knownStatus?.current===null;
  }
  function updateCompact(){if(!compactReady)return;
    renderConsumablePools();
    const metadata=craftMetadata(),matrix=craftChoiceMatrix();
    if(toggleC.checked)refreshSharedRows(false,{metadata,matrix});
    const pool=combinedCraftPool();
    guidanceCraftCount205=pool.size;
    const enabled=addonEnabled(), n=previewCount(pool);
    const countT=rawPairs(trinkets,2),countC=isC()?n.c:0;
    infoT.textContent=`고정 ${[...trinkets.values()].filter(v=>v.lock).length}/2`;
    const stale=scope!==null&&scope!==currentScope();
    tSummary.textContent=stale?"조건 변경 · 후보 초기화 필요":`후보 ${trinkets.size}개 · 잠정 ${countT.toLocaleString("ko-KR")}조합`;
    tSummary.title="기준 장신구 두 슬롯은 변경하지 않습니다. 목록을 클릭하여 후보 추가·제외합니다.";
    tStatus.textContent=stale?"전문화·목표 레벨·시즌이 변경되었습니다. 기존 후보 초기화 후 다시 선택하세요.":"";
    updateSharedEffectNote();
    infoC.textContent=toggleC.checked?`공용 제작부위 ${sharedSlots.size}개 · 장식 효과 ${sharedEffects.size}개 (고정 ${sharedEffectLocks.size}) · 물리 후보 ${pool.size}개 · 부위 충돌 제외 최대 ${countC}조합`:'장식 선택';
    c.section.dataset.craftExplore=String(toggleC.checked);
    craftReset.hidden=!stale&&!crafts.size&&!pendingDrafts.size&&!sharedSlots.size&&!sharedEffects.size;craftReset.disabled=busy||running||cancelPending;
    craftNotice.textContent=toggleC.checked?(stale?'조건 변경 · 후보 초기화 필요':sharedIssue||craftImportError||(!sharedEffects.size&&!crafts.size?'공용 제작부위를 설정하고 장식 효과를 선택하세요.':'')):'';
    sharedRoot.hidden=!toggleC.checked;if(toggleC.checked)syncSharedLocks(matrix,metadata);
    craftHeader.hidden=!toggleC.checked;craftSelected.hidden=!toggleC.checked||!crafts.size;pendingRoot.hidden=!toggleC.checked;editRoot.hidden=!toggleC.checked;syncDraftLocks();
    renderCraftCatalog({matrix,metadata});
    mini.textContent=enabled?(toggleC.checked&&pendingDrafts.size?`장식 ${pendingDrafts.size}개 구성 필요 · 계획 생성 전 확인`:stale?'조건 변경 · 후보 초기화 필요':n.total?`후보 조합 최대 ${n.total.toLocaleString('ko-KR')}개 · 계산 시간 증가`:'후보 추가 필요'):' ';
    mini.title='장비 확인 결과에 따라 조합 수가 달라질 수 있습니다.';
    estimate.textContent=enabled&&toggleC.checked&&pendingDrafts.size?'장식 후보 구성 필요':enabled&&n.total?`최대 ${n.total.toLocaleString('ko-KR')}개 조합`:'후보를 선택하세요.';
    tDetails.hidden=!toggleT.checked;cDetails.hidden=false;
    coreActions.hidden=enabled||running||cancelPending;planActions.hidden=!enabled;
    const requirement=toggleT.checked?'2개 이상':'2개 필수';
    if(trinketRequirement&&trinketRequirement.textContent!==requirement)trinketRequirement.textContent=requirement;
    refreshAAdmission(n,enabled,stale);
    createBtn.textContent=preparationStage83?"준비 중…":running?"계산 중": "최적 조합 찾기";
    for(const row of [...listT.querySelectorAll('.lab63-pool-row'),...listC.querySelectorAll('.lab63-pool-row')]){const pin=row.querySelector('input[type=checkbox]');if(pin)pin.disabled=stale||busy||running||cancelPending;for(const b of row.querySelectorAll('button')){if(stale||busy||running||cancelPending){if(!b.disabled)b.dataset.lab67Busy='1';b.disabled=true;}else if(b.dataset.lab67Busy){b.disabled=false;delete b.dataset.lab67Busy;}}}
    tTop.hidden=!toggleT.checked;
    document.getElementById("equipment-trinket-available").hidden=toggleT.checked;
    for(const b of document.querySelectorAll("#equipment-trinket-grid [data-addon-candidate]")) {const id=Number(b.dataset.itemId);b.disabled=Boolean(stale||busy||running||cancelPending);const pin=trinkets.get(id)?.lock===true;b.dataset.addonLocked=String(pin);b.querySelector(".inline-item-mark").textContent=pin?"고정":trinkets.has(id)?"":"+";} 
    toggleT.disabled=toggleC.disabled=toggleG.disabled=toggleP.disabled=busy||running||cancelPending;
    autoCraftStats.disabled=busy||running||cancelPending||state.busy||state.running;
    autoCraftLabel.hidden=!isC()||!toggleC.checked||!sharedSlots.size;
    updateRail83(n,pool.size);
  }
  function draw(refreshPools=false){panel.dataset.lab63Search=mode.value;
    if(refreshPools){
      trinketBox.hidden=!isT();craftBox.hidden=!isC();
      drawPool(trinkets,listT,itemName);drawPool(crafts,listC,craftName);updatePoolSummary();if(poolDetails.open)drawCandidatePicker();
    }
    const locked=busy||running||cancelPending;
    for(const el of editor.querySelectorAll('button,input,select')) {if(locked){if(!el.disabled)el.dataset.lab64Busy='1';el.disabled=true;}else if(el.dataset.lab64Busy){el.disabled=false;delete el.dataset.lab64Busy;}}
    drawExecutionControls();
    updateCompact();
  }
  function drawExecutionControls(){
    runBtn.textContent=knownStatus?.paused?"계산 재개":"저장된 계산 시작";
    runBtn.disabled=busy||running||cancelPending||!campaign||knownStatus?.paused===false&&
      knownStatus?.current===null;
    cancelBtn.disabled=cancelPending||(!running&&busy)||!campaign||knownStatus?.current===null;
    refreshBtn.disabled=busy||running||cancelPending;
    restore.disabled=busy||running||cancelPending;
  }
  function drawLiveStatus(){
    // The editor remains locked for the whole driver invocation. Only
    // actual input/scope events and start/end transitions rebuild choices.
    drawExecutionControls();
    if(compactReady){
      createBtn.textContent=preparationStage83?"준비 중…":running?"계산 중":"최적 조합 찾기";
      updateCampaignRail83();
    }
  }
  trinketBox.append(node("h3","장신구 후보"),
    button("현재 선택한 장신구 추가",()=>{try{bindScope();
      if(busy||running||cancelPending)return;const ids=["trinket1","trinket2"].map(id=>Number(field(id))).filter(id=>id>0);
      if(!ids.length||ids.some(id=>!seasonChoice("trinket",id)))throw Error("현재 시즌 장신구를 선택하세요.");
      for(const id of ids)if(!trinkets.has(id))trinkets.set(id,{value:id,lock:false});
      draw(true);}catch(e){error(e);}}),poolDetails,listT);
  craftBox.append(node("h3","장식 후보"),
    button("새 후보 구성",()=>openCraftEditor()),editor,listC);
  trinketBox.className="lab63-pool";craftBox.className="lab63-pool"; const pools=node("div","","lab63-pools");pools.append(trinketBox,craftBox);
  const modeLine=node("div","","lab63-mode-line");const ml=node("label","탐색 범위");ml.htmlFor=mode.id;modeLine.append(ml,mode,poolSummary);panel.append(modeLine,pools);
  mode.addEventListener("change",()=>draw(true));
  const dataUrl=()=>prefix+"/"+campaign;
  function view(s){
    // Old terminal pause flags are historical metadata, not a live pause.
    if(s.current===null&&s.paused)s={...s,paused:false};
    knownStatus=s;actionError83="";planSummary.textContent=Number.isInteger(plannedCount83)?"저장된 계획 "+plannedCount83+"개":"저장된 조합 계획";
    const counts=s.counts||{};
    const parts=Object.entries(counts).map(([k,n])=>({
      PENDING:"대기",PREPARING:"준비 중",PREPARED:"준비 완료",ACTIVE:"계산 중",
      LAUNCHING:"실행 확인 중",PAUSED:"일시 중지",HELD:"확인 필요",
      EXCLUDED:"제외",UNRESOLVED:"원본 확인 필요",COMPLETE:"완료"}[k]||k)+" "+n);
    const settling=s.paused&&["ACTIVE","LAUNCHING"].includes(s.current?.state);
    status.textContent=(settling?"일시 중지 요청 · 현재 계산 종료 대기 · ":s.paused?"일시 중지 · ":"")+parts.join(" / ")+
      (s.current?.detail?" · "+s.current.detail:"");
    if(running)drawLiveStatus();else draw();
  }
  async function refreshStatus(){if(campaign)view(await api(dataUrl()));}
  // One saved campaign and one comparison node, owned by the existing menus.
  const historyHost=document.getElementById("view-history");
  const resultHost=document.querySelector('#view-results .result-workspace');
  const comparePanel=node('section','','panel lab82-result-panel');comparePanel.id='addon-a-result-panel';comparePanel.hidden=true;
  const compareBack=button('조합 계산 기록',()=>{switchView('history');panel.open=true;panel.scrollIntoView({block:'start'});});
  compareBack.classList.add('lab82-return');
  comparePanel.append(compareBack,tableWrap);resultHost?.before(comparePanel);
  let observedComparison=false;
  const previousResultAvailable=window.ssfindoutAddonResultAvailable;
  window.ssfindoutAddonResultAvailable=()=>observedComparison||Boolean(previousResultAvailable?.());
  function closeComparison(){observedComparison=false;comparePanel.hidden=true;refreshResultNavigation();}
  const compareLink=button('조합 결과 보기',()=>{
    if(observedComparison){switchView('results');comparePanel.scrollIntoView({block:'start'});}
  });compareLink.id='lab82-open-comparison';compareLink.hidden=true;
  async function renderComparison(){
    if(!campaign)return;
    const requested=campaign;const doc=await api(dataUrl()+"/comparison");if(requested!==campaign)return;
    if(Number.isInteger(doc.planned_count))plannedCount83=doc.planned_count;
    renderAddonComparison82(tableWrap,doc,{itemName,craftName,craftLabel:r=>effectLabel(r)+' · '+(slotNames[r.slot]||r.slot),craftIcon:r=>effectMeta(r)?.material_item_id||r.item_id,openDetail:id=>{void openHistoryResult(id,{scrollToDetail:true});}});
    observedComparison=Array.isArray(doc.rows)&&doc.rows.length>0;
    comparePanel.hidden=!observedComparison;compareLink.hidden=!observedComparison;refreshResultNavigation();
  }
  async function list(){
    const ids=(await api(prefix)).campaign_ids;
    restore.replaceChildren(node("option","저장된 계산 선택"));
    restore.options[0].value="";
    for(const id of ids){const o=node("option",id.slice(0,12));o.value=id;restore.append(o);}
    if(campaign&&ids.includes(campaign))restore.value=campaign;
  }
  async function action(fn,{isCancel=false}={}){
    if(busy||(!isCancel&&cancelPending))return;
    if(!isCancel&&state.busy){error(Error("다른 요청 처리 중입니다. 완료 후 다시 확인하세요."));return;}
    if(!state.token){status.textContent="로컬 서버 연결을 먼저 확인하세요.";actionError83=status.textContent;updateRail83();return;}
    actionError83="";busy=true;
    try{draw();await fn();}catch(e){error(e);}finally{busy=false;draw();}
  }
  async function findBestCombination(){
    let approvedCampaign=null,timer=null;
    const stage=label=>{preparationStage83=label;createBtn.textContent="준비 중…";status.textContent=label;updatePreparationNotice83();};
    try{await action(async()=>{
    preparationNotice83="";preparationStarted83=Date.now();stage("공통 입력 확인");
    timer=setInterval(updatePreparationNotice83,1000);
    if(running||state.running||state.pendingStartId||state.executionStatusUncertain)
      throw Error("기존 실행 상태를 먼저 확인하세요.");
    bindScope({allowGemSource:toggleG.checked});
    if(!addonEnabled())throw Error("탐색할 항목을 선택하세요.");
    if(isC()&&pendingDrafts.size)throw Error('미완성 장식 후보를 구성하거나 해제하세요.');
    if(isT()&&trinkets.size<2)throw Error("장신구 후보를 두 개 이상 추가하세요.");
    if(toggleG.checked&&(!gems.size||[...gems].some(id=>!gemCandidates().has(id))))
      throw Error("현재 시즌 특수보석 후보를 다시 선택하세요.");
    const searchOptions={searchTrinkets:isT(),searchCrafts:isC()};
    let chosenGems=null;
    const request=await prepareAddonOptimizerRequest(searchOptions,{onStage:stage,
      afterRequest:toggleG.checked?async request=>{
        bindScope();
        const input=JSON.stringify(request),selection=JSON.stringify([...gems]);
        const stillMatches=()=>{
          try{return scope===currentScope()&&toggleG.checked&&selection===JSON.stringify([...gems])&&
            input===JSON.stringify(buildRequest(searchOptions));}catch(_){return false;}
        };
        chosenGems=await prepareAddonGemLayouts(request,exactGemCandidates(request),
          {onStage:stage,stillMatches});
      }:null});
    if(!request){
      preparationNotice83="환경 준비 단계에서 멈췄습니다. 현재 선택과 환경 안내를 확인한 뒤 다시 실행하세요. 계산은 시작하지 않았습니다.";
      status.textContent=preparationNotice83;setNotice(preparationNotice83,false,"inline");return;
    }
    bindScope();
    if(isT()&&[...trinkets.keys()].some(id=>!seasonChoice("trinket",id)))
      throw Error("시즌 준비 후 사용할 수 없는 장신구 후보가 있습니다. 후보를 다시 확인하세요.");
    if(isC()){refreshSharedRows(true);if(sharedIssue)throw Error(sharedIssue);}
    if(isC()&&(autoCraftStats.value==="auto")&&request.controls.research_cubic24!==true)
      throw Error("제작 스탯 자동 배정은 Cubic64 방식에서 이용할 수 있습니다.");
    const chosenPotions=toggleP.checked?[...potions]:null;
    if(chosenPotions&&(!chosenPotions.length||chosenPotions.some(t=>!potionCandidates().has(t))))
      throw Error('현재 시즌 딜 물약 후보를 다시 확인하세요.');
    const payload={base_request:{...request,max_native_calls:64,continuous:true},
      ...(chosenGems?{gem_variants:chosenGems}:{}),...(chosenPotions?{potion_tokens:chosenPotions}:{}),
      mode:mode.value,trinket_ids:isT()?[...trinkets.keys()]:null,
      embellishment_candidates:isC()?[...combinedCraftPool().values()].map(x=>x.value):null,
      locked_trinket_ids:isT()?[...trinkets.values()].filter(x=>x.lock).map(x=>x.value):null,
      locked_embellishments:isC()?[...crafts.values()].filter(x=>x.lock).map(x=>x.value):null,
      locked_effect_tokens:isC()&&sharedEffectLocks.size?[...sharedEffectLocks]:null,
      ...(isC()&&(autoCraftStats.value==="auto")?{auto_craft_stats:true}:{})};
    // The existing server plans and saves candidates without launching DPS.
    // The sole execution consent uses actual server counts, not the draft bound.
    stage("실제 조합 생성 및 저장");
    const doc=await api(prefix,{method:"POST",payload});
    closeComparison();compareLink.hidden=true;tableWrap.replaceChildren();campaign=doc.campaign_id;replaceProgressOwner160("a",campaign);plannedCount83=doc.planned_count;knownStatus=null;campaignControls160=JSON.parse(JSON.stringify(payload.base_request.controls));
    // The acknowledged POST already owns the new campaign and counts. No
    // restore-list scan or empty comparison GET is required before consent.
    if(!Array.from(restore.options).some(o=>o.value===campaign)){
      const o=node("option",campaign.slice(0,12));o.value=campaign;restore.append(o);
    }
    restore.value=campaign;panel.open=true;view(doc.status);
    const counts=doc.status?.counts||{},pending=counts.PENDING||0,excluded=counts.EXCLUDED||0,unresolved=counts.UNRESOLVED||0;
    if(!pending){
      preparationNotice83="계산 가능한 조합 없음 · 제외 "+excluded+"개 · 원본 확인 필요 "+unresolved+"개. 부위 충돌·장착 제한과 계산 기록을 확인하세요.";
      status.textContent=preparationNotice83;return;
    }
    stage("계산 시작 확인");
    const offeredCampaign=campaign;
    const approved=await requestCalculationConsent118({title:'조합 계산 시작',secondary:'계획만 저장',
      facts:[...calculationPlanFacts118(counts,doc.planned_count),...executionFacts160(campaignControls160)],notes:[
        '장비 확인 결과에 따라 계산 대상이 달라질 수 있습니다.',
        '중단 후 재개할 수 있습니다. 탭을 닫으면 다음 조합은 시작하지 않습니다.']});
    if(approved&&campaign===offeredCampaign&&!state.busy&&!state.running&&!state.pendingStartId&&!state.executionStatusUncertain&&!cancelPending)approvedCampaign=offeredCampaign;
    else {preparationNotice83="계산 시작 취소 · 계산 기록에서 다시 시작할 수 있습니다.";status.textContent=preparationNotice83;setNotice(status.textContent,false,"inline");}
    });}finally{
      if(timer!==null)clearInterval(timer);preparationStage83="";preparationStarted83=0;draw();
    }
    // Release the preparation lock before handing off to the existing driver.
    // The approval is only for this new, unchanged campaign; never reused.
    if(approvedCampaign&&approvedCampaign===campaign)driverTask=drive(approvedCampaign);
  }
  const createBtn=button("최적 조합 찾기",()=>{void findBestCombination();},"btn primary");
  const terminal=new Set(["COMPLETE","NO_ELIGIBLE_CANDIDATES","PARTIAL_SOURCE_PENDING","HELD","PAUSED","CAMPAIGN_PAUSED"]);
  // Lab168 research: wake only the driver's idle wait, never abort an HTTP request.
  let driverPollWake=null;
  function waitForDriverPoll(){
    if(stopRequested)return Promise.resolve();
    return new Promise(resolve=>{
      const finish=()=>{clearTimeout(timer);driverPollWake=null;resolve();};
      const timer=setTimeout(finish,1500);driverPollWake=finish;
    });
  }
  async function drive(approvedCampaign=null){
    if(!campaign||busy||running||cancelPending||state.busy||state.running||state.pendingStartId||state.executionStatusUncertain){
      if(campaign&&!busy&&!running&&!cancelPending)error(Error("계획은 저장됐지만 기존 실행 상태 때문에 계산을 시작하지 않았습니다. 계산 기록에서 확인 후 시작하세요."));
      return;
    }
    if(approvedCampaign!==null&&approvedCampaign!==campaign){error(Error("계획이 변경되었습니다. 계산 기록에서 확인하세요."));return;}
    if(approvedCampaign===null){
      const offeredCampaign=campaign;
      busy=true;draw();let approved=false;
      try{approved=await requestCalculationConsent118({title:knownStatus?.paused?'조합 계산 재개':'저장된 조합 계산',primary:knownStatus?.paused?'계산 재개':'계산 시작',
        facts:[...calculationPlanFacts118(knownStatus?.counts,plannedCount83,{saved:true}),...executionFacts160(campaignControls160)],notes:['저장된 조건으로 계산합니다. 탭을 닫으면 다음 조합은 시작하지 않습니다.']});}
      finally{busy=false;draw();}
      if(!approved||campaign!==offeredCampaign||running||cancelPending||state.busy||state.running||state.pendingStartId||state.executionStatusUncertain||knownStatus?.current===null)return;
    }
    actionError83="";preparationNotice83="";liveStep83=null;running=true;stopRequested=false;focusProgress160("a",campaign,campaignControls160);draw();
    let resume=true,lastStep=null,completedCampaign=false;
    try{
      while(!stopRequested){
        if(state.busy||state.running||state.pendingStartId||state.executionStatusUncertain)
          throw Error("일반 실행 상태와 충돌합니다. 캠페인 상태를 확인하고 재개하세요.");
        busy=true;drawLiveStatus();
        const step=await api(dataUrl()+"/advance",{method:"POST",payload:{resume}});
        resume=false;liveStep83=step;
        const stepKey=step.state+":"+String(step.ordinal??"");
        // Repeated ACTIVE polling does not rescan the SQLite queue or
        // re-render the entire comparison. Refresh on state transition.
        if(stepKey!==lastStep||terminal.has(step.state))await refreshStatus();
        lastStep=stepKey;
        if(step.detail==="ADDON_A_CANCEL_SETTLING")
          status.textContent="일시 중지 요청 · 현재 계산이 종료된 후 다시 재개하세요.";
        busy=false;drawLiveStatus();
        if(terminal.has(step.state)&&!(step.state==="COMPLETE"&&step.ordinal!==undefined)){
          completedCampaign=step.state==="COMPLETE"&&knownStatus?.current===null&&
            (knownStatus.counts?.COMPLETE||0)>0&&!(knownStatus.counts?.UNRESOLVED||0);
          break;
        }
        if(step.state==="ACTIVE"||step.state==="LAUNCHING")await waitForDriverPoll();
      }
      if(!stopRequested&&lastStep!=="CAMPAIGN_PAUSED:"+String(knownStatus?.current?.ordinal??"")){
        await renderComparison();
        if(completedCampaign&&!stopRequested&&!cancelPending&&observedComparison){
          switchView("results");
          comparePanel.scrollIntoView({block:"start"});
        }
      }
    }catch(e){error(e);}
    finally{running=false;busy=false;liveStep83=null;draw();}
  }
  const runBtn=button("순차 계산 시작 / 재개",()=>{driverTask=drive();},"btn primary");
  const cancelBtn=button("중단",async()=>{
    // Never race a mutation against the campaign's own lock. Stop the
    // browser driver first; explicit retry is required if network fails.
    if(cancelPending||!campaign||knownStatus?.current===null)return;
    cancelPending=true;stopRequested=true;driverPollWake?.();draw();
    try{
      // Wait only for the current in-flight request; no next candidate
      // is requested. Existing core cancels after the current case.
      if(driverTask)await driverTask;
      await action(async()=>{await api(dataUrl()+"/cancel",{method:"POST",payload:{}});await refreshStatus();await renderComparison();},{isCancel:true});
    }finally{cancelPending=false;draw();}
  });
  const refreshBtn=button("상태·결과 확인",()=>action(async()=>{await list();await refreshStatus();await renderComparison();}));
  restore.addEventListener("change",()=>action(async()=>{
    if(!restore.value)return;closeComparison();compareLink.hidden=true;tableWrap.replaceChildren();campaign=restore.value;replaceProgressOwner160("a",campaign);knownStatus=null;plannedCount83=null;campaignControls160=null;planSummary.textContent="저장된 조합 계획 · 상태 확인 중";
    await refreshStatus();await renderComparison();
  }));
  panel.append(planSummary,restore,status,compareLink);
  tableWrap.append(node("p","저장된 조합을 선택하거나 계산을 시작하면 관측 결과를 표시합니다.","hint"));
  createBtn.id="addon-a-create";runBtn.id="addon-a-run";cancelBtn.id="addon-a-cancel";refreshBtn.id="addon-a-refresh";
  const controls=node("div","","actions");controls.append(runBtn,cancelBtn,refreshBtn);
  panel.insertBefore(controls,status);
  historyHost.querySelector(".history-panel").before(panel);
  panel.classList.add('lab63-a','lab65-exec');panel.querySelector('summary').textContent='조합 계산 기록';
  panel.querySelector(':scope>p')?.remove(); modeLine.hidden=true; pools.hidden=true;
  // One canonical A pool per dimension; move existing nodes, never duplicate inputs.
  const coreActions=document.getElementById('start-btn').closest('.actions');
  const planActions=node('div','','actions lab65-plan-actions');const mini=node('p','','hint lab65-mini');
  const estimate=node('p','','hint lab65-estimate');
  planActions.append(mini,createBtn);coreActions.after(planActions);planActions.hidden=true;
  const campaignRail83=node('section','','lab83-campaign-rail');campaignRail83.hidden=true;
  const campaignProgress83=node('div');const railStop=button('계산 중단',()=>cancelBtn.click());railStop.id="addon-a-rail-stop";
  const railNotice=node("p","","hint lab83-error");railNotice.id="addon-a-rail-notice";railNotice.setAttribute("role","status");railNotice.hidden=true;
  const railOpen160=button("진행 보기",()=>{if(progressAvailable160())switchView("results");});railOpen160.hidden=true;
  campaignRail83.append(campaignProgress83,railOpen160,railStop);planActions.before(campaignRail83);planActions.append(railNotice);
  const draftRail83=node('div','','lab83-draft');mini.before(draftRail83);mini.classList.add('lab83-legacy-estimate');
  function updatePreparationNotice83(){
    const text=actionError83||(preparationStage83?preparationStage83+" · "+Math.floor((Date.now()-preparationStarted83)/1000)+"초 경과":preparationNotice83);
    const enabled=addonEnabled();
    railNotice.hidden=!enabled||!text;
    if(railNotice.textContent!==text)railNotice.textContent=text;
  }
  function updateRail83(preview=null,poolSize=null){
    if(!compactReady)return;
    const enabled=addonEnabled();draftRail83.hidden=!enabled;
    if(enabled){const n=preview||previewCount(),stale=scope!==null&&scope!==currentScope(),missing=toggleC.checked?(pendingDrafts.size+(sharedIssue?1:0)):0;
      const head=node('div','','lab83-progress-head');head.append(node('strong','탐색 설정'),node('small','현재 선택'));
      const rows=[head];const row=(label,value)=>{const e=node('div','','lab83-progress-meta');e.append(node('span',label),node('strong',value));return e;};
      if(toggleC.checked){rows.push(row('제작 부위',sharedSlots.size+'개'));rows.push(row('장식 종류',sharedEffects.size+'개'));}
      if(toggleG.checked)rows.push(row('특수보석',gems.size+'개'));
      if(toggleP.checked)rows.push(row('딜 물약',potions.size+'개'));
      const incomplete=stale||missing||toggleT.checked&&trinkets.size<2;
      rows.push(row('예상 조합',incomplete?'미확정':'최대 '+n.total.toLocaleString('ko-KR')+'개'));
      if(incomplete||!n.total)rows.push(node('p',stale?'조건 변경 · 후보 초기화 필요':toggleC.checked&&sharedIssue?sharedIssue:missing?'장식 '+missing+'개 구성 필요':toggleT.checked&&trinkets.size<2?'장신구 후보 2개 이상 선택':'현재 잠정 조합 없음','lab83-error'));
      draftRail83.replaceChildren(...rows);
    }
    updateCampaignRail83();
  }
  function updateCampaignRail83(){
    if(!compactReady)return;
    const active=Boolean(campaign&&(running||cancelPending||["ACTIVE","LAUNCHING","PREPARING"].includes(knownStatus?.current?.state)));
    campaignRail83.hidden=!active;
    const matching=running&&liveStep83?.state==="ACTIVE"&&
      knownStatus?.current?.state==="ACTIVE"&&liveStep83.ordinal===knownStatus.current.ordinal&&
      liveStep83.session_id===knownStatus.current.session_id;
    const snapshot=matching?{...knownStatus,current:{...knownStatus.current,native_progress:liveStep83.native_progress}}:knownStatus;
    if(active)renderAddonProgress83(campaignProgress83,{snapshot,planned:plannedCount83,driving:running,stopping:cancelPending,checking:busy,error:actionError83});
    railStop.disabled=cancelBtn.disabled;railStop.textContent=cancelPending?"중단 요청 중":"계산 중단";
    railOpen160.hidden=!progressAvailable160()||progressWorkspace160?.owner!=="a"||progressWorkspace160.id!==campaign;
    campaignProgress160("a",campaign,snapshot,{planned:plannedCount83,driving:running,stopping:cancelPending,error:actionError83,observed:observedComparison});
    updatePreparationNotice83();
    // On actual presentation changes only. Case-count polling never rebuilds
    // the common summary or guide. View changes already refresh the guide.
    if(currentView==='optimizer'&&designAddonATrinketView?.guidance){
      const key=JSON.stringify(designAddonATrinketView.guidance());
      if(key!==guidanceKey117){guidanceKey117=key;updateUserGuide();}
    }
  }

  mini.after(estimate);estimate.hidden=true;
  const buildToggle=(selector,label)=>{const section=document.querySelector(selector);const heading=section.querySelector('.gear-section-heading');const l=node('label','','lab65-toggle');const input=node('input');input.type='checkbox';input.setAttribute('role','switch');input.setAttribute('aria-label',label);l.append(node('span',label),input);heading.append(l);return {section,input};};
  const t=buildToggle('.gear-trinkets','최적 장신구 탐색'),c=buildToggle('.gear-embellishments','최적 장식 탐색');
  const toggleT=t.input,toggleC=c.input;
  const gems=new Set(),potions=new Set();
  function axis(fieldId,label,id){
    const select=document.getElementById(fieldId),cell=select.closest('.env-grid-cell');
    const box=node('label','','lab65-toggle addon-a-axis-toggle'),check=node('input');
    check.type='checkbox';check.id=id;check.setAttribute('role','switch');check.setAttribute('aria-label',label);
    box.append(node('span',label),check);
    cell.append(box);return {check,select};
  }
  const gemAxis=axis('season-verified-special-gem','최적 특수보석 탐색','addon-a-search-gems');
  const potionAxis=axis('potion','최적 딜 물약 탐색','addon-a-search-potions');
  const toggleG=gemAxis.check,toggleP=potionAxis.check;
  function addonEnabled(){return toggleT.checked||toggleC.checked||toggleG.checked||toggleP.checked;}
  function gemCandidates(){
    const groups=new Map();
    for(const v of matchingInstalledGemVariants().filter(v=>v.socket_total===Number(field('season-target-socket-count')))){
      const key=v.special_gem_id===null?'none':String(v.special_gem_id);
      if(!groups.has(key))groups.set(key,[]);groups.get(key).push(v);
    }
    const out=new Map();
    for(const [key,rows] of groups){const active=rows.find(v=>v.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256);
      const equivalent=rows.length>1&&rows[0].automatic_reuse_group&&rows.every(v=>v.automatic_reuse_group===rows[0].automatic_reuse_group);
      const v=rows.length===1?rows[0]:equivalent?(active||rows.find(v=>v.installed_manifest_sha256===rows[0].automatic_reuse_group)):null;
      if(v)out.set(key,{label:key==='none'?'특수보석 미사용':v.official_name_ko||'ItemID '+key,variant:v});
    }
    // Source-only candidates are selectable intent exactly as in the
    // ordinary picker. A conflicting installed group is not a miss.
    if(gemPreparationScopeMatches(state.oilCatalog)&&!groups.has('none'))
      out.set('none',{label:'특수보석 미사용',variant:null});
    for(const [id,row] of gemIntentNames()){
      const key=String(id);
      if(!groups.has(key))out.set(key,{label:row.name,variant:null});
    }
    return out;
  }
  function exactGemCandidates(request){
    const available=gemCandidates();
    if(!gems.size||[...gems].some(id=>!available.has(id)))throw Error('현재 시즌 특수보석 후보를 다시 선택하세요.');
    return [...gems].map(id=>{const v=available.get(id).variant;
      if(v&&v.socket_total!==request.user_socket_total)throw Error('특수보석 후보의 소켓 수가 다릅니다.');
      return {special_gem_id:id==='none'?null:Number(id),installed_manifest_sha256:v?.installed_manifest_sha256||null};});
  }
  function potionCandidates(){const allowed=state.options?.current_season_product_choices?.potion||[];
    return new Map(Array.from(document.getElementById('potion')?.options||[]).filter(o=>!o.disabled&&allowed.includes(o.value)).map(o=>[o.value,{label:o.textContent}]));}
  function renderAxis(axis,selected,available){
    const {check,select}=axis,picker=searchChoices.get(select);
    if(!picker)return;
    if(!check.checked){picker.setMulti(null);return;}
    // Copy presentation metadata (icons/tooltips) from the ordinary menu.
    // The single-select value is retained and never used as the pool owner.
    const native=new Map(Array.from(select.options).map(o=>[o.value,o]));
    const items=new Map([...available,...[...selected].filter(k=>!available.has(k)).map(k=>[k,{label:k+' · 재확인 필요'}])]);
    const options=[...items].map(([key,v])=>{
      const prior=native.get(check===toggleG&&key!=='none'?'gem:'+key:key);
      return {value:key,textContent:v.label,dataset:prior?.dataset||{},disabled:false};
    });
    picker.setMulti({options,selected,disabled:()=>busy||running||cancelPending||state.busy||state.running,
      emptyText:check===toggleG?'현재 시즌 특수보석 원본 없음':'현재 조건에서 확인된 후보 없음',
      toggle:key=>{try{
        if(selected.has(key)){selected.delete(key);if(!gems.size&&!potions.size&&!trinkets.size&&!crafts.size&&!sharedSlots.size&&!sharedEffects.size)scope=null;}
        else{if(!available.has(key))return;bindScope({allowGemSource:check===toggleG});selected.add(key);}
        updateCompact();
      }catch(e){error(e);}}});
  }
  function renderConsumablePools(){renderAxis(gemAxis,gems,toggleG.checked?gemCandidates():new Map());renderAxis(potionAxis,potions,toggleP.checked?potionCandidates():new Map());}
  toggleG.addEventListener('change',changeMode);toggleP.addEventListener('change',changeMode);
  toggleT.id='lab65-search-trinkets';toggleC.id='lab65-search-crafts';
  const trinketRequirement=t.section.querySelector('.gear-section-heading>span');
  const attach=(section,box)=>{const det=node('details','','lab65-candidates');const title=node('summary');const info=node('span','','lab65-count');title.append(node('strong','탐색 후보 설정'),info);det.append(title,box);section.append(det);det.hidden=true;return [det,info];};
  const cDetails=node('div','','lab67-craft-explore lab68-unified');const infoC=node('strong','','lab65-count lab67-craft-count');
  const craftHeader=node('div','','lab67-craft-header');const craftNotice=node('p','','hint lab67-craft-notice');
  const craftReset=button('후보 초기화',()=>{if(busy||running||cancelPending)return;trinkets.clear();crafts.clear();gems.clear();potions.clear();scope=null;craftSeeded=false;craftImportError='';discardPending();draw(true);refreshCandidateCards();});craftReset.classList.add('lab66-small');craftReset.hidden=true;
  craftHeader.append(infoC,craftReset);
  const craftSearch=node('input','','lab67-craft-search');craftSearch.type='search';craftSearch.placeholder='장식 이름·ItemID 검색';craftSearch.setAttribute('aria-label','장식 후보 검색');
  const craftCatalog=node('div','','lab67-craft-catalog');
  const craftSelected=node('div','','lab67-craft-selected');const craftSelectedTitle=node('strong','기존 개별 제작 구성','lab67-craft-title');craftSelected.append(craftSelectedTitle,listC);
  // Reuse the original map, editor, serializer and plan handlers, not a second form.
  const pendingRoot=node('div','','lab68-pending');
  cDetails.append(craftHeader,craftNotice,craftSelected,pendingRoot,craftSearch,craftCatalog);c.section.append(cDetails);cDetails.hidden=false;
  const pendingDrafts=new Map();let draftSequence=0;
  const editRoot=node('div','','lab71-edit-root');
  cDetails.insertBefore(editRoot,craftSearch);
  function discardPending(){sharedSlots.clear();sharedEffects.clear();sharedEffectLocks.clear();sharedRows=[];sharedIssue='';sharedSignature='';sharedSlotList.replaceChildren();pendingDrafts.clear();pendingRoot.replaceChildren();editor.open=false;editingKey=null;editorScope=null;editRoot.replaceChildren();}
  function removeDraft(id){const d=pendingDrafts.get(id);if(!d)return;pendingDrafts.delete(id);d.card.remove();draw(true);}
  function draftLocked(){return busy||running||cancelPending||state.running||state.busy||scope!==null&&scope!==currentScope();}

  // P3/P4: one physical template per slot, independent effect selection.
  // Only the existing selectedGear serializer may emit physical requests.
  const sharedRoot=node('div','','lab67-craft-selected');sharedRoot.id='addon-a-shared-crafts';sharedRoot.hidden=true;
  const sharedTitle=node('strong','공용 제작장비 설정','lab67-craft-title');
  const sharedSlotList=node('div','','lab68-pending');
  const sharedSlotSelect=node('select');sharedSlotSelect.id='addon-a-shared-slot';sharedSlotSelect.setAttribute('aria-label','공용 제작부위');
  const sharedAdd=button('부위 추가',()=>addSharedSlot(sharedSlotSelect.value));
  const sharedActions=node('div','','actions lab-shared-actions');sharedActions.append(sharedSlotSelect,sharedAdd);
  const sharedHint=node('p','부위를 추가하면 대표 제작장비를 자동 지정합니다. 장비는 변경할 수 있으며, 레벨·스탯과 비교할 장식 효과를 설정하세요.','hint');
  const sharedSerialization=node('div');sharedSerialization.id='addon-a-shared-serialization';sharedSerialization.hidden=true;
  sharedActions.append(autoCraftLabel);
  sharedRoot.append(sharedTitle,sharedHint,sharedActions,sharedSlotList,sharedSerialization);
  // The old campaign editor is no longer the visible craft owner.
  // Keep the toggle alongside the actual shared-slot templates.
  autoCraftStats.addEventListener("change",()=>{
    if(draftLocked())return;
    for(const t of sharedSlots.values())syncAutoCraftAnchor(t);
    updateCompact();
  });
  cDetails.insertBefore(sharedRoot,craftSelected);
  function craftRowKey(r){
    // Property insertion order is not a physical item difference.
    // Preserve exact options and absence of explicit level; no slot equivalence.
    return JSON.stringify([r.slot,r.item_id,Object.hasOwn(r,'ilevel')?[r.ilevel]:[],
      Object.entries(r.options).sort(([a],[b])=>a.localeCompare(b))]);
  }
  function combinedCraftPool(){
    const pool=new Map();
    for(const v of crafts.values()){
      const k=craftRowKey(v.value);
      if(!pool.has(k)||v.lock)pool.set(k,v);
    }
    for(const r of sharedRows){const k=craftRowKey(r);if(!pool.has(k))pool.set(k,{value:r,lock:false});}
    return pool;
  }
  function sharedOccupied(){return new Set(selectedPhysicalSlotRows().filter(x=>!x.craft).map(x=>x.slot));}
  function sharedItems(slot,matrix,metadata){
    const effects=matrix.get(slot)||[];
    return (state.seasonGear?.choices?.selectable_stat_craft||[]).filter(x=>
      effects.some(([token])=>chosenCraft(slot,x.item_id,token,metadata)));
  }
  function sharedRepresentative(slot,items,matrix,metadata){
    // A default physical template, NOT a DPS ranking or proof that all
    // recipes are equivalent. Prefer coverage of selected effects, then
    // all compatible effects; exact ItemID is a deterministic tie-break.
    // Once assigned it remains the exact visible selection, even if the
    // user changes effects or the source refreshes; no silent substitution.
    const tokens=(matrix.get(slot)||[]).map(([token])=>token);
    let best=null;
    for(const item of items){
      let selected=0,total=0;
      for(const token of tokens){
        if(!chosenCraft(slot,item.item_id,token,metadata))continue;
        total++;if(sharedEffects.has(token))selected++;
      }
      if(total&&(!best||selected>best.selected||
        selected===best.selected&&(total>best.total||
        total===best.total&&item.item_id<best.item_id)))
        best={item_id:item.item_id,selected,total};
    }
    return best?.item_id??'';
  }
  function syncAutoCraftAnchor(t){
    if((autoCraftStats.value==="auto")&&(!t.a.value||!t.b.value||t.a.value===t.b.value)){
      t.a.value=t.a.value||"crit";
      if(!t.b.value||t.b.value===t.a.value)t.b.value=t.a.value==="haste"?"crit":"haste";
    }
    t.card.dataset.jointCraftAuto=String((autoCraftStats.value==="auto"));
  }
  function addSharedSlot(slot){
    if(!slot||draftLocked()||sharedSlots.has(slot))return;
    try{
      bindScope();
      const matrix=craftChoiceMatrix(),metadata=craftMetadata();
      if(sharedOccupied().has(slot)||!matrix.has(slot))throw Error('현재 선택할 수 없는 제작부위입니다.');
      const card=node('div','','lab71-draft');card.dataset.sharedSlot=slot;
      const head=node('div','','lab68-pending-title');
      const remove=button('×',()=>{if(draftLocked())return;sharedSlots.delete(slot);card.remove();draw(true);},'equipment-compact-clear');
      remove.setAttribute('aria-label',(slotNames[slot]||slot)+' 공용 제작부위 해제');
      head.append(node('strong',slotNames[slot]||slot),remove);card.append(head);
      const body=node('div','','gear-row lab64-fields lab-shared-fields');card.append(body);
      function add(k,label,tag='select'){const l=node('label',label,'lab64-field'),e=node(tag);e.dataset.field=k;e.setAttribute('form','addon-a-candidate-input-scope');e.setAttribute('aria-label',(slotNames[slot]||slot)+' '+label);l.append(e);body.append(l);return e;}
      const item=add('item_id','제작장비'),level=add('ilevel','아이템레벨','input'),a=add('stat_a','스탯 1'),b=add('stat_b','스탯 2');
      level.type='number';level.min='1';level.max='1000';level.step='1';level.placeholder=craftedLevelPlaceholder(currentCraftedDefaultIlevel());
      const items=sharedItems(slot,matrix,metadata);
      const choices=items.map(x=>[x.item_id,namedItem(x.item_id)+' · #'+x.item_id]);
      const automatic=sharedRepresentative(slot,items,matrix,metadata);
      setOpts(item,choices,'제작장비 선택',automatic);item.dataset.sharedChoices=JSON.stringify(choices);
      item.title=automatic?'현재 원본에서 적용 가능한 대표 장비 자동 지정 · 필요하면 변경':'대표 제작장비 원본 확인 필요';
      for(const el of [a,b])setOpts(el,Object.entries(statNames),'스탯 선택');
      const note=node('p','','hint');card.append(note);
      sharedSlots.set(slot,{card,item,level,a,b,note,choiceGear:state.seasonGear,
        choiceItems:state.seasonGear?.choices?.selectable_stat_craft,
        choiceEffects:state.seasonGear?.embellishments??state.options?.embellishments,
        choiceScope:currentScope()});sharedSlotList.append(card);
      syncAutoCraftAnchor(sharedSlots.get(slot));
      body.addEventListener('change',()=>updateCompact());draw(true);
    }catch(e){craftNotice.textContent=e.message;}
  }
  function syncSharedLocks(matrix,metadata){
    const occupied=sharedOccupied(),locked=draftLocked();
    const available=[...matrix.keys()].filter(s=>!occupied.has(s)&&!sharedSlots.has(s));
    const key=JSON.stringify(available);
    if(sharedSlotSelect.dataset.slotKey!==key){const old=sharedSlotSelect.value;setOpts(sharedSlotSelect,available.map(s=>[s,slotNames[s]||s]),'부위 선택',old);sharedSlotSelect.dataset.slotKey=key;}
    sharedSlotSelect.disabled=locked||!available.length;sharedAdd.disabled=locked||!available.length;
    for(const [slot,t] of sharedSlots){
      // Retain an unavailable explicit choice instead of silently replacing it.
      const items=state.seasonGear?.choices?.selectable_stat_craft,
        effects=state.seasonGear?.embellishments??state.options?.embellishments,now=currentScope();
      if(t.choiceGear!==state.seasonGear||t.choiceItems!==items||t.choiceEffects!==effects||t.choiceScope!==now){
        const choices=sharedItems(slot,matrix,metadata).map(x=>[x.item_id,namedItem(x.item_id)+' · #'+x.item_id]);
        const desired=t.item.value;
        if(desired&&!choices.some(([id])=>String(id)===desired))choices.push([desired,'기존 선택 #'+desired+' · 원본 확인 필요']);
        const sig=JSON.stringify(choices);
        if(t.item.dataset.sharedChoices!==sig){setOpts(t.item,choices,'제작장비 선택',desired);t.item.dataset.sharedChoices=sig;}
        // Presentation identity only; final serializer rechecks live source.
        Object.assign(t,{choiceGear:state.seasonGear,choiceItems:items,choiceEffects:effects,choiceScope:now});
      }
      for(const e of t.card.querySelectorAll('input,select,button'))e.disabled=locked;
    }
  }
  function refreshSharedRows(force=false,context=null){
    const occupied=sharedOccupied();
    for(const t of sharedSlots.values())syncAutoCraftAnchor(t);
    const signature=JSON.stringify([currentScope(),(autoCraftStats.value==="auto"),[...occupied].sort(),[...sharedEffects],
      [...sharedSlots].map(([s,t])=>[s,t.item.value,t.level.value,t.a.value,t.b.value]),currentCraftedDefaultIlevel()]);
    if(!force&&signature===sharedSignature&&sharedGear===state.seasonGear)return;
    sharedSignature=signature;sharedGear=state.seasonGear;sharedRows=[];sharedIssue='';
    if(scope!==null&&scope!==currentScope()||(!sharedSlots.size&&!sharedEffects.size))return;
    const metadata=context?.metadata||craftMetadata(),matrix=context?.matrix||craftChoiceMatrix(),matched=new Set(),seen=new Set();
    // The scratch row is never a common-form input or a saved template.
    const scratch=node('div','','gear-row'),inputs={};
    for(const k of ['slot','item_id','ilevel','stat_a','stat_b','embellishment']){
      const el=node('input');el.dataset.field=k;el.setAttribute('form','addon-a-candidate-input-scope');scratch.append(el);inputs[k]=el;
    }
    sharedSerialization.replaceChildren(scratch);
    try{
      for(const [slot,t] of sharedSlots){
        if(occupied.has(slot)){t.note.textContent='고정 특수장비와 부위 충돌';sharedIssue||='충돌하는 공용 제작부위를 해제하세요.';continue;}
        if(!t.item.value||!t.a.value||!t.b.value||t.a.value===t.b.value||(!t.level.value&&currentCraftedDefaultIlevel()===null)){
          t.note.textContent='제작장비·레벨·서로 다른 스탯 2개 필요';sharedIssue||='공용 제작장비 설정을 완성하세요.';continue;
        }
        let count=0;
        for(const token of sharedEffects){
          if(!(matrix.get(slot)||[]).some(([k])=>k===token)||!chosenCraft(slot,Number(t.item.value),token,metadata))continue;
          const fields={slot,item_id:t.item.value,ilevel:t.level.value,stat_a:t.a.value,stat_b:t.b.value,embellishment:token};
          for(const [k,v] of Object.entries(fields))inputs[k].value=v;
          const [row]=selectedGear(sharedSerialization.id,'embellishments');
          if(!row)throw Error('공용 제작장비의 정확한 구성을 확인할 수 없습니다.');
          const key=craftRowKey(row);
          if(!seen.has(key)){seen.add(key);sharedRows.push(row);}
          matched.add(token);count++;
        }
        t.note.textContent='선택 효과 '+count+'개 배치 가능';
      }
      if(sharedEffects.size&&!sharedSlots.size)sharedIssue||='공용 제작부위를 하나 이상 추가하세요.';
      const missing=[...sharedEffects].filter(k=>!matched.has(k));
      if(missing.length)sharedIssue||='배치 가능한 공용 제작장비가 없는 효과: '+missing.map(k=>metadata[k]?.official_name_ko||metadata[k]?.name||k).join(', ');
    }catch(e){sharedRows=[];sharedIssue=e.message;}
    finally{sharedSerialization.replaceChildren();}
  }

  function syncDraftLocks(){for(const d of pendingDrafts.values())for(const el of d.card.querySelectorAll('button,input,select')){if(draftLocked()){if(!el.disabled)el.dataset.lab71Busy='1';el.disabled=true;}else if(el.dataset.lab71Busy){el.disabled=false;delete el.dataset.lab71Busy;}}}
  function normalRows(){return [...document.querySelectorAll('#crafted-rows .gear-row')];}
  const readRow=(row,k)=>row.querySelector(`[data-field="${k}"]`)?.value||'';
  const usedRow=row=>[...row.querySelectorAll('[data-field]')].some(e=>e.value);
  function decorateNormalRows(rows,matrix,metadata){
    for(const row of rows){
      const token=readRow(row,'embellishment'),m=metadata[token],title=row.querySelector('.gear-row-title');
      row.dataset.lab68Used=String(usedRow(row));row.dataset.lab68Token=String(Boolean(token));
      for(const [key,label] of [['slot','적용 부위'],['item_id','제작장비 ItemID'],['ilevel','아이템레벨'],['stat_a','스탯 1'],['stat_b','스탯 2']]){const el=row.querySelector(`[data-field=${key}]`),l=el?.closest('label');if(l&&l.firstChild?.nodeType===3){l.title=el.getAttribute('aria-label')||label;l.firstChild.textContent=label;}}
      const slot=row.querySelector('[data-field=slot]'),compatible=new Set([...matrix].filter(([s,opts])=>opts.some(([k])=>k===token)).map(([s])=>s));
      for(const opt of slot.options){if(!opt.value||opt.value===slot.value)continue;
        if(token&&compatible.size&&!compatible.has(opt.value)){if(!opt.disabled){opt.disabled=true;opt.dataset.lab68Effect='true';}}
        else if(opt.dataset.lab68Effect==='true'){delete opt.dataset.lab68Effect;opt.disabled=opt.dataset.historic==='true'||opt.dataset.slotOccupied==='true';}
      }
      const kind=row.querySelector('[data-field=embellishment]');kind.closest('.gear-choice-field')?.classList.toggle('lab68-kind-chosen',Boolean(token&&m));
      const note=row.querySelector('.craft-slot-note');if(note)note.dataset.lab72Routine=String(note.dataset.identityIssue!=='true'&&(/^선택 부위에 적용 가능한 장식 \d+종$/.test(note.textContent)||note.textContent==='부위를 먼저 선택하면 적용 가능한 장식만 표시됩니다.'));
      const label=m?.official_name_ko||m?.name||token||'장식 구성';
      const incomplete=Boolean(token&&(!readRow(row,'slot')||!readRow(row,'stat_a')||!readRow(row,'stat_b')));
      const sig=JSON.stringify([token,label,m?.material_item_id,m?.item_ids?.[0],incomplete]);
      if(title.dataset.lab68Sig!==sig){const clear=row.querySelector('.gear-clear');title.dataset.lab68Sig=sig;title.replaceChildren();if(token)title.append(designEquipmentIcon(m?.material_item_id||m?.item_ids?.[0]||0));title.append(node('span',label));if(incomplete)title.append(node('small','구성 필요','lab68-required'));if(clear)title.append(clear);}
    }
  }
  function normalAvailable(token,context=null){
    const index=context?context.freeIndex:normalRows().findIndex(row=>!usedRow(row));
    if(index<0)return false;
    const snap=context?context.snapshot:equipmentLimitSelection();
    return !projectedEquipmentLimits(snap,{craftTokens:snap.craftTokens.map((v,i)=>i===index?token:v)}).embellishmentBlocked;
  }
  function selectNormal(token,slots){
    if(busy||running||cancelPending||state.running||state.busy)return;
    const row=normalRows().find(r=>!usedRow(r));
    if(!row||!normalAvailable(token)){craftNotice.textContent='공유 장식 한도에 도달했습니다. 기존 장식을 해제한 후 선택하세요.';return;}
    const kind=row.querySelector('[data-field=embellishment]'),slot=row.querySelector('[data-field=slot]');
    const o=node('option',craftMetadata()[token]?.official_name_ko||craftMetadata()[token]?.name||token);o.value=token;kind.append(o);kind.value=token;
    if(slots.length===1&&!selectedPhysicalSlotRows().some(x=>x.slot===slots[0]))slot.value=slots[0];
    syncCraftRow(row,true);syncGearOptionOwnership(row,true);refreshEquipmentSelectionUI();syncSearchChoices();updateBudgetPreview();buttonState(state.running,state.longrunResultReady);
    renderCraftCatalog();
  }
  // Selected effects behave like trinkets. Repeated variants remain individually editable.
  function toggleCraftEffect(token,slots){
    if(busy||running||cancelPending||state.running||state.busy)return;
    if(toggleC.checked){
      if(scope!==null&&scope!==currentScope())return;
      try{bindScope();if(sharedEffectLocks.has(token)){craftNotice.textContent='효과 고정을 해제한 후 제외하세요.';return;}if(sharedEffects.has(token))sharedEffects.delete(token);else sharedEffects.add(token);draw(true);}catch(e){craftNotice.textContent=e.message;}
    }else{
      const matches=normalRows().filter(row=>readRow(row,'embellishment')===token);
      if(matches.length){matches.at(-1).querySelector('.gear-clear').click();renderCraftCatalog();return;}
      selectNormal(token,slots);
    }
  }
  // Each selected effect owns its own draft controls. Only the existing serializer
  // can promote it to the actual candidate map; no new request or calculation path.
  function selectPending(token,slots){
    if(draftLocked()||!toggleC.checked)return;
    try{bindScope();const m=craftMetadata()[token];if(!m||!slots.length)throw Error('현재 시즌 장식 후보가 필요합니다.');
      const id=++draftSequence,card=node('div','','lab71-draft'),body=node('div','','lab64-editor-body');body.id='lab71-craft-input-'+id;
      card.dataset.draftId=String(id);card.dataset.craftToken=token;
      const title=node('div','','lab68-pending-title');const pin=node('input');pin.type='checkbox';pin.setAttribute('aria-label',(m.official_name_ko||m.name||token)+' 고정');const pinLabel=node('label','고정','lab63-pin');pinLabel.prepend(pin);const remove=button('×',()=>{if(!draftLocked()&&!pin.checked)removeDraft(id);},'equipment-compact-clear');remove.title='선택 해제';remove.setAttribute('aria-label',(m.official_name_ko||m.name||token)+' 선택 해제');pin.addEventListener('change',()=>{if(draftLocked()||(pin.checked&&[...crafts.values()].filter(x=>x.lock).length+[...pendingDrafts.values()].filter(x=>x.pin.checked).length>2)){pin.checked=false;status.textContent='장식 고정은 최대 2개입니다.';}remove.disabled=pin.checked;updateCompact();});title.append(designEquipmentIcon(m.material_item_id||m.item_ids?.[0]||0),node('strong',m.official_name_ko||m.name||token),node('small','구성 필요'),pinLabel,remove);
      const grid=node('div','','gear-row lab64-fields');body.append(grid);
      function add(k,label,tag='select'){const l=node('label',label,'lab64-field'),e=node(tag);e.dataset.field=k;e.setAttribute('form','addon-a-candidate-input-scope');e.setAttribute('aria-label',label);l.append(e);grid.append(l);return e;}
      const slot=add('slot','적용 부위'),item=add('item_id','제작장비'),level=add('ilevel','아이템레벨','input'),a=add('stat_a','스탯 1'),b=add('stat_b','스탯 2');
      const effect=node('input');effect.type='hidden';effect.dataset.field='embellishment';effect.value=token;grid.append(effect);
      level.type='number';level.min='1';level.max='1000';level.step='1';level.placeholder=currentCraftedDefaultIlevel()===null?'직접 입력':'자동 '+currentCraftedDefaultIlevel();
      setOpts(slot,slots.map(x=>[x,slotNames[x]||x]),'부위 선택',slots.length===1?slots[0]:'');
      for(const el of [a,b])setOpts(el,Object.entries(statNames),'스탯 선택');
      const msg=node('p','','hint lab64-editor-msg');msg.setAttribute('role','status');body.append(msg);card.append(title,body);
      function updateDraftItems(){const matches=slot.value?(state.seasonGear?.choices?.selectable_stat_craft||[]).filter(x=>chosenCraft(slot.value,x.item_id,token)):[];
        const def=slot.value?chosenCraft(slot.value,null,token):null;setOpts(item,matches.map(x=>[x.item_id,namedItem(x.item_id)+' · #'+x.item_id]),def?'자동 · '+namedItem(def.item_id):'부위 선택 후 표시');item.disabled=!matches.length;}
      const d={id,token,scope:currentScope(),card,body,pin};pendingDrafts.set(id,d);pendingRoot.append(card);updateDraftItems();
      slot.addEventListener('change',updateDraftItems);
      body.addEventListener('change',()=>{msg.textContent='';if(!toggleC.checked||draftLocked()||d.scope!==currentScope()||!pendingDrafts.has(id)||!slot.value||!a.value||!b.value)return;
        try{const rows=selectedGear(body.id,'embellishments');if(rows.length!==1)return;const value=rows[0],key=JSON.stringify(value);if(crafts.has(key))throw Error('이미 동일한 구성이 있습니다. 부위 또는 스탯을 변경하세요.');crafts.set(key,{value,lock:pin.checked});removeDraft(id);}catch(e){msg.textContent=e.message;}});
      draw(true);
    }catch(e){craftNotice.textContent=e.message;}
  }
  // Completed candidate editing is independent of outstanding drafts.
  function placeEditEditor(){editRoot.replaceChildren(editor);cEffect.closest('label').hidden=false;editorTitle.hidden=false;saveCraft.hidden=false;cancelEdit.hidden=false;}
  c.section.dataset.lab68Unified='true';
  let craftSeeded=false,craftImportError='',lastCraftCatalogKey='',lastCraftGear=null;
  function renderCraftCatalog(contextInput=null){
    const exploring=toggleC.checked,rows=normalRows(),matrix=contextInput?.matrix||craftChoiceMatrix(),metadata=contextInput?.metadata||craftMetadata();
    // Share only within this synchronous pass; never retain selection/source state across events.
    decorateNormalRows(rows,matrix,metadata);
    const used=exploring?null:rows.map(usedRow);
    const context=exploring?null:{freeIndex:used.indexOf(false),snapshot:equipmentLimitSelection()};
    const stale=scope!==null&&scope!==currentScope(),blocked=Boolean(stale||busy||running||cancelPending);
    const query=craftSearch.value.trim().toLowerCase();const counts=new Map();if(exploring){for(const token of sharedEffects)counts.set(token,1);}else for(const row of rows){const token=readRow(row,'embellishment');if(token)counts.set(token,(counts.get(token)||0)+1);}
    const key=JSON.stringify([currentScope(),exploring,query,[...counts],[...sharedEffectLocks],blocked,pendingDrafts.size,editor.open,editingKey,context?.snapshot.craftTokens??null,used,context?.snapshot.specialIds??null,context?.snapshot.trinketIds??null,Boolean(state.running||state.busy)]);if(key===lastCraftCatalogKey&&lastCraftGear===state.seasonGear)return;lastCraftCatalogKey=key;lastCraftGear=state.seasonGear;
    const effects=new Map();for(const [slot,opts] of matrix)for(const [token,meta] of opts){if(!effects.has(token))effects.set(token,{meta,slots:[]});effects.get(token).slots.push(slot);}
    craftCatalog.replaceChildren();
    for(const inherent of [false,true]){
      const entries=[...effects].filter(([token,{meta,slots}])=>Boolean(meta.inherent)===inherent&&(!query||[token,meta.official_name_ko,meta.name,meta.material_item_id,...(meta.item_ids||[]),...slots.map(x=>slotNames[x])].some(x=>String(x??'').toLowerCase().includes(query))));
      if(!entries.length)continue;
      const heading=node('div',inherent?'고유 장식 제작장비':'제작 장식','lab67-group');craftCatalog.append(heading);
      const grid=node('div','','lab67-grid');
      for(const [token,{meta,slots}] of entries){
        const n=counts.get(token)||0,name=meta.official_name_ko||meta.name||token;
        const locked=Boolean(busy||running||cancelPending||state.running||state.busy);
        const b=button('',()=>toggleCraftEffect(token,slots),'inline-item lab67-effect');b.dataset.craftToken=token;b.dataset.selected=String(n>0);b.disabled=exploring?blocked||locked:Boolean(locked||(!n&&!normalAvailable(token,context)));
        b.setAttribute('aria-pressed',String(n>0));
        b.setAttribute('aria-label',name+(n?' · 선택 '+n+'개 · 다시 클릭하여 해제':' 선택'));if(n)b.title='다시 클릭하여 해제'+(n>1?' · 마지막 해제 가능한 구성':'');else if(!exploring&&b.disabled)b.title='기존 장식 해제 또는 공유 한도 확인';
        const label=node('span','','inline-item-label');label.append(node('span',name,'inline-item-name'),node('span',inherent?slots.map(x=>slotNames[x]||x).join(' · '):'적용 부위 '+slots.length+'종','inline-item-role'));
        b.append(designEquipmentIcon(meta.material_item_id||meta.item_ids?.[0]||0),label,node('span',n?(n>1?String(n):''):(b.disabled?'':'+'),'inline-item-mark'));
        const cell=node('div','','lab69-effect-cell');cell.dataset.count=String(n);cell.append(b);
        if(n&&exploring){
          const pinned=sharedEffectLocks.has(token);
          const pin=button(pinned?'해제':'고정',()=>{
            if(draftLocked())return;
            if(sharedEffectLocks.has(token))sharedEffectLocks.delete(token);
            else if(sharedEffectLocks.size<2)sharedEffectLocks.add(token);
            else{craftNotice.textContent='장식 효과 고정은 최대 2종입니다.';return;}
            draw(true);
          },'lab69-add-variant');
          pin.disabled=blocked||locked;pin.title=pinned?'이 효과 고정 해제':'이 효과를 한 번 이상 포함';pin.setAttribute('aria-label',name+' 효과 '+(pinned?'고정 해제':'고정'));pin.setAttribute('aria-pressed',String(pinned));
          cell.dataset.canAdd='true';cell.append(pin);
        }
        if(n&&!exploring&&!locked&&normalAvailable(token,context)){
          const extra=button('+1',()=>selectNormal(token,slots),'lab69-add-variant');extra.setAttribute('aria-label',name+' 다른 구성 추가');extra.title='같은 장식 1개 추가 · 다른 부위 또는 구성 선택';cell.dataset.canAdd='true';cell.append(extra);
        }
        grid.append(cell);
      }craftCatalog.append(grid);
    }
    if(!craftCatalog.children.length)craftCatalog.append(node('p','현재 조회 가능한 장식 없음','hint'));
  }
  craftSearch.addEventListener('input',renderCraftCatalog);
  editor.addEventListener('toggle',renderCraftCatalog);
  // Existing grid owns candidate selection in exploration mode. No second picker.
  const tTop=node('div','','lab66-trinket-top');tTop.hidden=true;
  const tSummary=node('strong','','lab66-t-summary'),tStatus=node('p','','hint lab66-t-status');
  const tDetails=node('div','','lab65-candidates lab66-pin-details lab72-pins'),tTitle=node('div','','lab72-pin-title'),infoT=node('span','','lab65-count');
  tTitle.append(infoT);tDetails.append(tTitle,listT);
  const tHeader=node('div','','lab66-t-header');tHeader.append(tSummary,tTitle);tTop.append(tHeader,tStatus,tDetails);
  document.getElementById('equipment-trinket-grid').before(tTop);
  // Optional craft editor remains separate: an effect can own a physical item/slot and stats.
  craftBox.querySelector('h3')?.remove();craftBox.querySelector(':scope>p')?.remove();
  const sharedNote=node('p','','hint lab66-shared');sharedNote.hidden=true;cDetails.before(sharedNote);
  const scopeReset=button('변경된 조건의 후보 다시 선택',()=>{if(busy||running||cancelPending)return;trinkets.clear();crafts.clear();scope=null;craftSeeded=false;craftImportError='';discardPending();draw(true);refreshCandidateCards();});scopeReset.classList.add('lab66-small');tTop.append(scopeReset);scopeReset.hidden=true;
  let compactReady=true;
  function updateSharedEffectNote(){
    const snap=equipmentLimitSelection();
    const special=snap.specialIds.map(id=>snap.bySpecial.get(id));
    const fixedTrinkets=toggleT.checked?[]:snap.trinketIds.filter(Boolean).map(id=>snap.byTrinket.get(id));
    const fixed=combinedEmbellishmentStatus(special,0,fixedTrinkets);
    const pending=special.some(x=>!x)||fixedTrinkets.some(x=>!x||x.source_crafted_equipment&&!x.equipment_limit);
    sharedNote.hidden=!toggleC.checked&&!toggleT.checked;
    sharedNote.textContent="고유 장식 포함 총 2효과 기준 · 특수효과 장비 고정"+(fixed.inherent?` · 현재 고정 장비에서 확인된 ${fixed.inherent}효과`:"")+(pending?" · 일부 원본 확인 필요":"")+(toggleT.checked?" · 장신구 조합에 따라 제작 장식 수 달라짐":"");
    sharedNote.title="내재 장식·제작 장식·장신구의 실제 효과 한도는 기존 서버 계획에서 판정합니다. 특수효과 장비 자체는 이 버전의 탐색 대상이 아닙니다.";
    scopeReset.hidden=scope===null||scope===currentScope();
  }
  function refreshCandidateCards(id=null){
    const grid=document.getElementById('equipment-trinket-grid'),y=grid.scrollTop;
    drawInlineEquipment();grid.scrollTop=y;
    if(id!==null)grid.querySelector(`[data-item-id="${id}"]`)?.focus({preventScroll:true});
  }
  designAddonATrinketView={
    active:()=>toggleT.checked,craftActive:()=>toggleT.checked||toggleC.checked,
    guidance:()=>({searchTrinkets:toggleT.checked,searchCrafts:toggleC.checked,searchConsumables:toggleG.checked||toggleP.checked,
      trinketCount:trinkets.size,craftCount:guidanceCraftCount205,stale:scope!==null&&scope!==currentScope(),
      issue:guidanceIssue117,disabled:createBtn.disabled,
      active:Boolean(campaign&&(running||cancelPending||["ACTIVE","LAUNCHING","PREPARING"].includes(knownStatus?.current?.state)))}),
    selected:id=>trinkets.has(Number(id)),locked:id=>trinkets.get(Number(id))?.lock===true,
    disabled:()=>busy||running||cancelPending||(scope!==null&&scope!==currentScope()),
    reason:id=>trinkets.has(Number(id))?'탐색 후보 · 다시 클릭하여 제외':'탐색 후보 추가 · 실제 조합은 계획에서 확인',
    caption:(total,visible,q)=>`장신구 탐색 후보 ${trinkets.size}개 · 현재 전문화 ${total}종`+(q?` · 검색 ${visible}종`:''),
    toggle:id=>{try{if(busy||running||cancelPending)return;bindScope();id=Number(id);if(!seasonChoice('trinket',id))throw Error('현재 전문화의 시즌 후보를 선택하세요.');if(trinkets.get(id)?.lock){tStatus.textContent='고정 해제 후 제외할 수 있습니다.';return;}if(trinkets.has(id))trinkets.delete(id);else trinkets.set(id,{value:id,lock:false});draw(true);refreshCandidateCards(id);}catch(e){tStatus.textContent=e.message;}}
  };
  function changeMode(event){if(busy||running||cancelPending)return;const t=toggleT.checked,c=toggleC.checked;mode.value=t&&c?'joint':t?'trinkets':c?'embellishments':'consumables';
    // Switching on seeds the currently selected pair once if the pool is empty;
    // all subsequent edits affect only the existing A pool, not the base slots.
    if(t&&event?.target===toggleT&&!trinkets.size){try{bindScope();for(const id of ['trinket1','trinket2'].map(k=>Number(field(k))))if(id>0&&seasonChoice('trinket',id))trinkets.set(id,{value:id,lock:false});}catch(e){tStatus.textContent=e.message;}}
    if(c&&event?.target===toggleC&&!craftSeeded){
      craftSeeded=true;
      if(!crafts.size)try{bindScope();for(const r of selectedGear('crafted-rows','embellishments')){const k=JSON.stringify(r);if(!crafts.has(k))crafts.set(k,{value:r,lock:false});}}catch(e){craftImportError=e.message;status.textContent=e.message;}
    }
    if(!c&&editor.open){editor.open=false;editingKey=null;editorScope=null;}
    draw(true);refreshCandidateCards();}
  toggleT.addEventListener('change',changeMode);toggleC.addEventListener('change',changeMode);
  // Existing common input events refresh only the advisory label, never the pool.
  document.getElementById('optimizer-form').addEventListener('change',()=>updateCompact());
  designAddonATrinketView.refreshCraft=()=>{if(!toggleC.checked)renderCraftCatalog();else updateCompact();};
  // Read-only restore index is loaded on explicit history expansion, never on refresh.
  panel.addEventListener('toggle',()=>{if(panel.open&&currentView==='history'&&state.token&&!busy&&!running)void action(list);});
  window.ssfindoutAddonARefreshAdmission=()=>{if(toggleG.checked||toggleP.checked)renderConsumablePools();refreshAAdmission();};
  // No automatic candidate import, no automatic POST or execution on check.
  draw(true);
});

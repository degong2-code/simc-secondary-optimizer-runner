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
  panel.append(node("summary","장신구·장식 조합 최적화 (Addon A)"));
  panel.append(node("p","기존 직업·특성·목표 레벨·특수장비·소모품·전투 설정을 그대로 사용합니다. 선택 조합마다 CHMV를 독립 탐색합니다.","hint"));
  const mode=node("select");mode.id="addon-a-mode";mode.setAttribute("aria-label","Addon A 탐색 범위");
  for(const [value,label] of [["trinkets","장신구"],["embellishments","장식"],["joint","장신구 + 장식"]]){
    const o=node("option",label);o.value=value;mode.append(o);
  }
  mode.value="joint";
  const trinketBox=node("div"),craftBox=node("div");
  const trinkets=new Map(),crafts=new Map();
  let scope=null,campaign=null,running=false,busy=false,stopRequested=false;
  let knownStatus=null,driverTask=null,cancelPending=false;
  const status=node("p","선택한 후보를 추가한 후 계산 계획을 만드세요.","hint");status.id="addon-a-status";
  status.setAttribute("role","status");status.setAttribute("aria-live","polite");
  const restore=node("select");restore.id="addon-a-restore";restore.setAttribute("aria-label","저장된 Addon A 캠페인");
  const listT=node("div"),listC=node("div");
  const tableWrap=node("div");
  const dpsFmt=new Intl.NumberFormat("ko-KR",{maximumFractionDigits:1});
  const isT=()=>mode.value!=="embellishments";
  const isC=()=>mode.value!=="trinkets";
  const currentScope=()=>JSON.stringify([field("spec"),field("ilevel"),state.seasonGear?.season_build]);
  function bindScope(){
    const now=currentScope();
    if(scope!==null&&scope!==now)throw Error("전문화·목표 레벨·시즌이 바뀌었습니다. 후보 초기화 후 다시 선택하세요.");
    if(!state.seasonGear?.season_build)throw Error("현재 시즌 장비 목록이 필요합니다.");
    scope=now;
  }
  function error(e){status.textContent="중단 · "+e.message;}
  const itemName=id=>{
    const row=state.seasonGear?.choices?.trinket?.find(x=>x.item_id===id);
    return row?.official_name_ko||row?.name_ko||row?.name||("ItemID "+id);
  };
  const craftName=r=>[slotNames[r.slot]||r.slot,"#"+r.item_id,r.ilevel?"ilvl "+r.ilevel:"",
    r.options.embellishment||"내재 장식",r.options.crafted_stats].filter(Boolean).join(" · ");
  function drawPool(map,root,label){
    root.replaceChildren();
    if(!map.size)root.append(node("p","추가된 후보 없음","hint"));
    for(const [k,v] of map){
      const line=node("div","","actions");
      const lock=node("input");lock.type="checkbox";lock.checked=v.lock;
      lock.setAttribute("aria-label",label(v.value)+" 고정");
      lock.addEventListener("change",()=>{
        if(lock.checked&&[...map.values()].filter(x=>x.lock).length>=2){
          lock.checked=false;status.textContent="각 종류는 최대 2개까지 고정할 수 있습니다.";return;
        }
        v.lock=lock.checked;
      });
      const l=node("label",label(v.value));l.prepend(lock,document.createTextNode(" 고정 "));
      line.append(l,button("제외",()=>{map.delete(k);draw(true);}));
      root.append(line);
    }
  }
  function draw(refreshPools=false){
    if(refreshPools){
      trinketBox.hidden=!isT();craftBox.hidden=!isC();
      drawPool(trinkets,listT,itemName);drawPool(crafts,listC,craftName);
    }
    createBtn.disabled=busy||running||cancelPending;
    runBtn.disabled=busy||running||cancelPending||!campaign||knownStatus?.paused===false&&
      knownStatus?.current===null;
    cancelBtn.disabled=cancelPending||(!running&&busy)||!campaign;
    refreshBtn.disabled=busy||running||cancelPending;
    restore.disabled=busy||running||cancelPending;
  }
  trinketBox.append(node("h3","장신구 후보"),node("p","기존 장신구 선택 화면에서 선택한 항목을 후보군에 누적합니다.","hint"),
    button("현재 선택한 장신구 추가",()=>{try{bindScope();
      const ids=["trinket1","trinket2"].map(id=>Number(field(id))).filter(id=>id>0);
      if(!ids.length||ids.some(id=>!seasonChoice("trinket",id)))throw Error("현재 시즌 장신구를 선택하세요.");
      for(const id of ids)if(!trinkets.has(id))trinkets.set(id,{value:id,lock:false});
      draw(true);}catch(e){error(e);}}),listT);
  craftBox.append(node("h3","장식 후보"),node("p","기존 제작 장식 화면에서 부위·장비·레벨·스탯·장식을 구성하고 후보군에 추가합니다.","hint"),
    button("현재 선택한 제작 장식 추가",()=>{try{bindScope();
      const rows=selectedGear("crafted-rows","embellishments");
      if(!rows.length)throw Error("제작 장식 후보를 먼저 선택하세요.");
      for(const r of rows){
        const k=JSON.stringify(r);if(!crafts.has(k))crafts.set(k,{value:r,lock:false});
      }draw(true);}catch(e){error(e);}}),listC);
  panel.append(mode,trinketBox,craftBox,button("후보 초기화",()=>{
    trinkets.clear();crafts.clear();scope=null;draw(true);
  }));
  mode.addEventListener("change",()=>draw(true));
  const dataUrl=()=>prefix+"/"+campaign;
  function view(s){
    knownStatus=s;
    const counts=s.counts||{};
    const parts=Object.entries(counts).map(([k,n])=>({
      PENDING:"대기",PREPARING:"준비 중",PREPARED:"준비 완료",ACTIVE:"계산 중",
      LAUNCHING:"실행 확인 중",PAUSED:"일시 중지",HELD:"확인 필요",
      EXCLUDED:"제외",UNRESOLVED:"원본 확인 필요",COMPLETE:"완료"}[k]||k)+" "+n);
    const settling=s.paused&&["ACTIVE","LAUNCHING"].includes(s.current?.state);
    status.textContent=(settling?"일시 중지 요청 · 현재 계산 종료 대기 · ":s.paused?"일시 중지 · ":"")+parts.join(" / ")+
      (s.current?.detail?" · "+s.current.detail:"");
    draw();
  }
  async function refreshStatus(){if(campaign)view(await api(dataUrl()));}
  async function renderComparison(){
    if(!campaign)return;
    const doc=await api(dataUrl()+"/comparison");
    tableWrap.replaceChildren();
    tableWrap.append(node("p","관측 결과 "+doc.unique_observed_sessions+"개 · 제외 "+doc.excluded_count+
      " · 미완료 "+doc.outstanding_count+" · 원본 미확정 "+doc.unresolved_source_count,"hint"));
    if(!doc.rows.length)return;
    const table=node("table"),thead=node("thead"),head=node("tr");
    for(const t of ["순위 / 조합","관측 DPS ± SEM","치명 / 가속 / 특화 / 유연","95% 비교"])head.append(node("th",t));
    thead.append(head);table.append(thead);
    const body=node("tbody");
    for(const row of doc.rows){
      const tr=node("tr"),gear=node("td");
      gear.append(node("strong",row.observed_rank+"위 · #"+row.ordinal),
        node("p",row.trinkets.map(x=>itemName(x.item_id)).join(" / ")),
        node("p",row.embellishments.map(craftName).join(" / "),"hint"),
        button("상세 결과",()=>{void openHistoryResult(row.session_id);}));
      const rating=row.absolute_rating_T;
      const statKeys=["crit_rating","haste_rating","mastery_rating","versatility_rating"];
      const v=statKeys.map(k=>dpsFmt.format(rating[k])+" ("+dpsFmt.format(row.percent_of_final_T[k])+"%)");
      tr.append(gear,node("td",dpsFmt.format(row.observed_dps_mean)+" ± "+dpsFmt.format(row.simc_sem)),
        node("td",v.join(" / ")+" · T "+row.final_T),
        node("td",row.pairwise_95_vs_observed_leader?.label==="OBSERVED_LOWER_AT_NOMINAL_95"?
          "명목 95% 열세":row.pairwise_95_vs_observed_leader?"명목 95% 미확정":"관측 1순위"));
      body.append(tr);
    }
    table.append(body);tableWrap.append(table,node("p","95% 비교는 독립 평균 가정의 명목 비교입니다. 독립성·다중비교 보정 및 전역 최적해는 입증되지 않았습니다.","hint"));
  }
  async function list(){
    const ids=(await api(prefix)).campaign_ids;
    restore.replaceChildren(node("option","저장된 계산 선택"));
    restore.options[0].value="";
    for(const id of ids){const o=node("option",id.slice(0,12));o.value=id;restore.append(o);}
    if(campaign&&ids.includes(campaign))restore.value=campaign;
  }
  async function action(fn,{isCancel=false}={}){
    if(busy||(!isCancel&&(state.busy||cancelPending)))return;
    if(!state.token){status.textContent="로컬 서버 연결을 먼저 확인하세요.";return;}
    busy=true;draw();
    try{await fn();}catch(e){error(e);}finally{busy=false;draw();}
  }
  const createBtn=button("조합 계획 만들기",()=>action(async()=>{
    if(running||state.running||state.pendingStartId||state.executionStatusUncertain)
      throw Error("기존 실행 상태를 먼저 확인하세요.");
    bindScope();
    if(isT()&&trinkets.size<2)throw Error("장신구 후보를 두 개 이상 추가하세요.");
    const request=buildRequest({searchTrinkets:isT(),searchCrafts:isC()});
    const payload={base_request:{...request,max_native_calls:64,continuous:true},
      mode:mode.value,trinket_ids:isT()?[...trinkets.keys()]:null,
      embellishment_candidates:isC()?[...crafts.values()].map(x=>x.value):null,
      locked_trinket_ids:isT()?[...trinkets.values()].filter(x=>x.lock).map(x=>x.value):null,
      locked_embellishments:isC()?[...crafts.values()].filter(x=>x.lock).map(x=>x.value):null};
    if(!window.confirm("현재 사용자 설정과 선택 후보를 저장해 조합 계획을 만들까요? 이 단계에서는 DPS를 계산하지 않습니다."))return;
    const doc=await api(prefix,{method:"POST",payload});
    campaign=doc.campaign_id;view(doc.status);await list();await renderComparison();
  }),"btn primary");
  const terminal=new Set(["COMPLETE","NO_ELIGIBLE_CANDIDATES","PARTIAL_SOURCE_PENDING","HELD","PAUSED","CAMPAIGN_PAUSED"]);
  async function drive(){
    if(!campaign||busy||running||cancelPending||state.busy||state.running||state.pendingStartId||state.executionStatusUncertain)return;
    if(!window.confirm("선택 조합을 현재 PC에서 순차 계산할까요? 조합별 Native 상한 64회입니다. 탭을 닫으면 다음 조합은 자동 시작되지 않습니다."))return;
    running=true;stopRequested=false;draw();
    let resume=true,lastStep=null;
    try{
      while(!stopRequested){
        if(state.busy||state.running||state.pendingStartId||state.executionStatusUncertain)
          throw Error("일반 실행 상태와 충돌합니다. 캠페인 상태를 확인하고 재개하세요.");
        busy=true;draw();
        const step=await api(dataUrl()+"/advance",{method:"POST",payload:{resume}});
        resume=false;
        const stepKey=step.state+":"+String(step.ordinal??"");
        // Repeated ACTIVE polling does not rescan the SQLite queue or
        // re-render the entire comparison. Refresh on state transition.
        if(stepKey!==lastStep||terminal.has(step.state))await refreshStatus();
        lastStep=stepKey;
        if(step.detail==="ADDON_A_CANCEL_SETTLING")
          status.textContent="일시 중지 요청 · 현재 계산이 종료된 후 다시 재개하세요.";
        busy=false;draw();
        if(terminal.has(step.state)&&!(step.state==="COMPLETE"&&step.ordinal!==undefined))break;
        if(step.state==="ACTIVE"||step.state==="LAUNCHING")await new Promise(resolve=>setTimeout(resolve,1500));
      }
      if(!stopRequested&&lastStep!=="CAMPAIGN_PAUSED:"+String(knownStatus?.current?.ordinal??""))await renderComparison();
    }catch(e){error(e);}
    finally{running=false;busy=false;draw();}
  }
  const runBtn=button("순차 계산 시작 / 재개",()=>{driverTask=drive();},"btn primary");
  const cancelBtn=button("중단",async()=>{
    // Never race a mutation against the campaign's own lock. Stop the
    // browser driver first; explicit retry is required if network fails.
    if(cancelPending||!campaign)return;
    cancelPending=true;stopRequested=true;draw();
    try{
      // Wait only for the current in-flight request; no next candidate
      // is requested. Existing core cancels after the current case.
      if(driverTask)await driverTask;
      await action(async()=>{await api(dataUrl()+"/cancel",{method:"POST",payload:{}});await refreshStatus();await renderComparison();},{isCancel:true});
    }finally{cancelPending=false;draw();}
  });
  const refreshBtn=button("상태·결과 확인",()=>action(async()=>{await list();await refreshStatus();await renderComparison();}));
  restore.addEventListener("change",()=>action(async()=>{
    if(!restore.value)return;campaign=restore.value;knownStatus=null;
    await refreshStatus();await renderComparison();
  }));
  panel.append(node("h3","실행 및 결과"),restore,status,tableWrap);
  createBtn.id="addon-a-create";runBtn.id="addon-a-run";cancelBtn.id="addon-a-cancel";refreshBtn.id="addon-a-refresh";
  const controls=node("div","","actions");controls.append(createBtn,runBtn,cancelBtn,refreshBtn);
  panel.insertBefore(controls,status);
  host.append(panel);
  // The core execution rail is intentionally narrow. Keep the full candidate
  // and result view in the existing optimizer page at full content width.
  const shortcut=button("장신구·장식 조합 최적화",()=>{
    panel.open=true;panel.scrollIntoView({block:"start"});
  });
  shortcut.id="addon-a-open";
  const startActions=document.getElementById("start-btn")?.closest(".actions");
  if(startActions)startActions.after(shortcut);else submit.append(shortcut);
  panel.addEventListener("toggle",()=>{if(panel.open&&state.token&&!busy&&!running)void action(list);});
  draw(true);
});

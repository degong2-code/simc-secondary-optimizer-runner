/* B: explicit observed evidence and real local campaign API; existing form is authoritative. */
document.addEventListener("DOMContentLoaded",()=>{
  "use strict";
  const host=document.getElementById("view-optimizer"),submit=document.querySelector(".submit-panel"),home=document.getElementById("view-home");
  if(!host||!submit||!home)return;
  const prefix="/api/v1/addon-b",campaigns=prefix+"/campaigns",evRoute=prefix+"/evidence";
  const node=(tag,text="",cls="")=>{const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n;};
  const btn=(id,label,fn,cls="btn secondary")=>{const n=node("button",label,cls);n.id=id;n.type="button";n.addEventListener("click",fn);return n;};
  const panel=node("section","","lab84 lab90-b");panel.id="addon-b-panel";panel.dataset.viewPanel="addon-b";panel.hidden=true;
  const heading=(tag,text,icon)=>{const n=node(tag,text);n.dataset.sectionIcon=icon;return n;};
  const header=node("div","","view-intro lab90-b-heading");header.append(heading("h1","전문화별 최적 스탯/DPS 측정","compare"));panel.append(header);
  const setup=node("div","","lab90-b-setup"),execution=node("div","","lab90-b-execution");
  const historyPanel=node("details","","panel fold lab65-exec");historyPanel.id="addon-b-history-panel";historyPanel.append(node("summary","특성 비교 계산 기록"),execution);
  const setupTab=btn("addon-b-tab-setup","특성 선택으로 돌아가기",()=>showPane(false));
  let skipHistoryOpenLoad=false;
  function showPane(history,{acknowledgedPlan=false}={}){if(history){execution.prepend(status);switchView("history");if(!historyPanel.open&&acknowledgedPlan)skipHistoryOpenLoad=true;historyPanel.open=true;historyPanel.scrollIntoView({block:"start"});}else{panel.insertBefore(status,setup);switchView("addon-b");updateCommon();}}
  const common=node("div","","lab90-b-common"),progress=node("div"),sourceDetails=node("details","","fold lab90-source-details");
  let progressError="",progressDetailOverride=null,campaignControls160=null;
  function updateCommon(){const label=id=>{const el=document.getElementById(id);return el?.value?el.selectedOptions?.[0]?.textContent||"미확정":"미선택";};const level=document.getElementById("ilevel")?.value||"미확정";
    const manual=document.getElementById("manual-t-mode")?.checked, total=document.getElementById("final_T");
    const budget=manual?(total?.value&&total.validity.valid?"수동 최종 T "+total.value+" (기름 포함)":"수동 최종 T 미확정"):"목표 ilvl 기준 자동 예산";
    common.replaceChildren(node("strong",label("class-choice")+" · "+label("spec")),node("span",label("race")+" · ilvl "+level,"hint"),node("span",budget,"hint"),node("span","장신구 1 · "+label("trinket1"),"hint"),node("span","장신구 2 · "+label("trinket2"),"hint"),node("span","현재 편집값 · 일반 장비·강화·시즌 모듈 사용","hint"));
    try{const c=readExecutionReviewControls();common.append(node("span",executionFacts160(c,"공통").map(([k,v])=>k.replace("공통 ","")+" "+v).join(" · "),"hint"));}catch(e){common.append(node("p",e.message,"hint"));}
    const a=document.getElementById("lab65-search-trinkets")?.checked||document.getElementById("lab65-search-crafts")?.checked;
    if(a)common.append(node("p","장신구·장식 탐색 후보는 사용하지 않습니다. 일반 선택 장비로 특성만 비교합니다.","hint"));}
  function updateProgress(){progress.hidden=!snapshot&&!progressError&&!running&&!busy&&!cancelPending;
    const displaySnapshot=progressDetailOverride&&snapshot?.current?{...snapshot,current:{...snapshot.current,detail:progressDetailOverride.detail}}:snapshot;
    if(!progress.hidden)renderAddonProgress83(progress,{snapshot:displaySnapshot,planned:plan.length||null,driving:running,stopping:cancelPending,checking:busy,error:progressError,kind:"특성"});
    campaignProgress160("b",campaign,displaySnapshot,{planned:plan.length||null,driving:running,stopping:cancelPending,error:progressError,plan,observed:observedComparison});}
  function section(title,cls=""){const e=node("section","","lab90-section "+cls);const icons={"측정 조건":"settings","관측 특성 자료":"observation","대표 특성":"module","저장된 특성 비교":"record"};e.append(heading("h3",title,icons[title]||"detail"));return e;}
  const sourceHeadline=node("p","관측 자료를 선택하세요.","lab90-source-headline");
  
  const search=node("input");search.type="search";search.placeholder="후보 번호(#1) · 영웅 특성 검색";search.setAttribute("aria-label","관측 특성 검색");search.setAttribute("aria-controls","addon-b-candidates");
  const searchCount=node("p","","hint");searchCount.id="addon-b-search-count";searchCount.setAttribute("role","status");searchCount.hidden=true;

  const file=node("input");file.type="file";file.accept=".json,application/json";file.id="addon-b-file";file.setAttribute("aria-label","관측 특성 자료 JSON");
  const evidenceSelect=node("select");evidenceSelect.id="addon-b-evidence";evidenceSelect.setAttribute("aria-label","저장된 특성 자료");
  const sourceInfo=node("p","WCL에서 특성 자료를 조회하거나 저장 자료를 불러오세요.","hint");sourceInfo.id="addon-b-source";
  const combatMode=node("select");combatMode.id="addon-b-combat-mode";
  for(const [value,label] of [["common","공통 설정 사용"],["single","단일 대상"],["multi","다중 대상"]]){
    const o=node("option",label);o.value=value;combatMode.append(o);
  }
  const combatTargets=node("input");combatTargets.id="addon-b-targets";combatTargets.type="number";
  combatTargets.min="2";combatTargets.max="40";combatTargets.step="1";combatTargets.value="3";
  const combatDuration=node("input");combatDuration.id="addon-b-duration";combatDuration.type="number";
  combatDuration.min="1";combatDuration.max="3600";combatDuration.step="1";combatDuration.placeholder="공통 설정";
  function combatField(label,input){
    const box=node("div","","field"),l=node("label",label);l.htmlFor=input.id;box.append(l,input);return box;
  }
  const targetField=combatField("대상 수",combatTargets);targetField.hidden=true;
  const combatBox=node("div","","combat-grid");
  combatBox.append(combatField("전투 유형",combatMode),targetField,combatField("전투 시간 (초)",combatDuration));
  const combatHint=node("p","","hint");combatHint.id="addon-b-combat-hint";
  function combatLabel(c){
    return c&&Number.isInteger(c.targets)&&Number.isInteger(c.duration_seconds)?
      (c.targets===1?"단일 대상":"다중 대상 "+c.targets+"명")+" · "+c.duration_seconds+"초":"전투 조건 미기록";
  }
  function updateCombat(){
    targetField.hidden=combatMode.value!=="multi";
    const commonTargets=document.getElementById("targets")?.value;
    const commonDuration=document.getElementById("duration")?.value;
    combatDuration.placeholder=commonDuration?commonDuration+"초 (공통)":"공통 설정";
    const n=combatMode.value==="single"?1:combatMode.value==="multi"?Number(combatTargets.value):Number(commonTargets);
    const seconds=combatDuration.value===""?Number(commonDuration):Number(combatDuration.value);
    combatHint.textContent=combatLabel({targets:n,duration_seconds:seconds})+" · 모든 비교 후보에 동일 적용. 관측 자료의 전투 유형을 새로 분류하지 않습니다.";
  }
  for(const el of [combatMode,combatTargets,combatDuration,document.getElementById("targets"),document.getElementById("duration")]){
    el?.addEventListener("input",updateCombat);el?.addEventListener("change",updateCombat);
  }
  const boss=node("select");boss.id="addon-b-wcl-boss";boss.setAttribute("aria-label","WCL 보스");
  const wclInfo=node("p","현재 설치 시즌의 공격대 · 영웅 기본 · 랭킹 1페이지","hint");
  const difficultyLabel=id=>id===4?"영웅":id===5?"신화":"난이도 ID "+id;
  let wclScope=null;
  const chosenInfo=node("p","선택 0/3","hint");chosenInfo.id="addon-b-selected";
  const referenceInfo=node("p","","hint");referenceInfo.id="addon-b-reference";referenceInfo.hidden=true;
  const selectedBox=node("div");selectedBox.id="addon-b-selected-detail";
  const candidates=node("div");candidates.id="addon-b-candidates";
  const all=node("details","","fold lab90-all");all.open=true;all.append(node("summary","전체 관측 후보"),candidates);
  const restore=node("select");restore.id="addon-b-restore";restore.setAttribute("aria-label","저장된 특성 비교");
  const status=node("p","특성 자료와 공통 설정을 확인하세요.","hint");status.id="addon-b-status";status.setAttribute("role","status");status.setAttribute("aria-live","polite");
  const planBox=node("div");planBox.id="addon-b-plan";
  const results=node("div");results.id="addon-b-results";
  const resultPanel=node("section","","panel lab82-result-panel lab90-b");resultPanel.id="addon-b-result-panel";resultPanel.hidden=true;
  let observedComparison=false;
  const previousResultAvailable=window.ssfindoutAddonResultAvailable;
  window.ssfindoutAddonResultAvailable=()=>observedComparison||Boolean(previousResultAvailable?.());
  const resultLink=btn("addon-b-result-link","특성 비교 결과 보기",()=>{if(observedComparison){switchView("results");resultPanel.scrollIntoView({block:"start"});}});resultLink.hidden=true;
  resultPanel.append(btn("addon-b-result-back","특성 비교 계산 기록",()=>showPane(true)),results);
  document.querySelector("#view-results .result-workspace")?.before(resultPanel);
  function clearComparison(){observedComparison=false;resultPanel.hidden=true;resultLink.hidden=true;results.replaceChildren();refreshResultNavigation();}
  let evidence=null,selected=new Set(),campaign=null,plan=[],snapshot=null,busy=false,running=false,stopRequested=false,driver=null,cancelPending=false;
  const stateLabels={PENDING:"대기",PREPARING:"준비 중",PREPARED:"준비 완료",ACTIVE:"계산 중",LAUNCHING:"실행 확인 중",PAUSED:"일시 중지",HELD:"확인 필요",UNRESOLVED:"변환 필요",EXCLUDED:"제외",COMPLETE:"완료"};
  const fmt=new Intl.NumberFormat("ko-KR",{maximumFractionDigits:1});
  const ordinaryBusy=()=>state.busy||state.running||state.pendingStartId||state.executionStatusUncertain;
  const url=()=>campaigns+"/"+campaign;
  function showError(e){progressError=e.message;status.textContent="확인 필요 · "+e.message;updateProgress();}
  function draw(){
    const locked=busy||running||cancelPending;
    for(const n of [file,evidenceSelect,restore,importBtn,loadBtn,refreshBtn,combatMode,combatTargets,combatDuration,boss,scopeBtn,collectWclBtn])n.disabled=locked;
    collectWclBtn.disabled=locked||!wclScope||!boss.value;
    for(const n of candidates.querySelectorAll("input"))n.disabled=locked||n.dataset.held==="1";
    for(const n of selectedBox.querySelectorAll("button"))n.disabled=locked;
    for(const n of [freqBtn,divBtn])n.disabled=locked||!evidence?.proposals[n===freqBtn?"joint_frequency":"distinct_specialization"];
    convertBtn.disabled=createBtn.disabled=locked||Boolean(ordinaryBusy())||!state.token||!evidence||!selected.size;
    runBtn.disabled=locked||Boolean(ordinaryBusy())||!state.token||!campaign||snapshot?.current===null;
    stopBtn.disabled=cancelPending||!campaign||(!running&&busy)||snapshot?.current===null;
    updateProgress();if(currentView==="addon-b")updateUserGuide();
  }
  function drawSelected(){
    selectedBox.replaceChildren();
    chosenInfo.textContent="선택 "+selected.size+"/3";
    referenceInfo.hidden=!evidence||!selected.size;
    if(!evidence||!selected.size)return;
    const anchor=[...evidence.builds].sort((a,b)=>b.count-a.count||a.row-b.row)[0];
    referenceInfo.textContent="전체 최다 관측 #"+anchor.row+" · "+anchor.hero_label+" 기준"+(selected.has(anchor.row)?"":" (현재 선택 제외)")+" · DPS 기준 아님";
    for(const id of selected){
      const r=evidence.builds.find(x=>x.row===id);
      const x=new Map(anchor.pairs),y=new Map(r.pairs);
      const delta=[...new Set([...x.keys(),...y.keys()])].sort((a,b)=>a-b)
        .filter(k=>(x.get(k)||0)!==(y.get(k)||0));
      const line=node("div","","lab90-talent-selected");
      const top=node("div","","lab90-talent-top");top.append(node("strong","#"+r.row+" · "+r.hero_label),node("strong",fmt.format(100*r.count/evidence.observations)+"%","lab90-frequency"));line.append(top);
      line.append(
        node("p",r.count+"건 / "+evidence.observations+" · 전문화 그룹 "+
          evidence.group_counts.spec_group[r.spec_group]+"건 · 전문화+영웅 그룹 "+evidence.group_counts.joint_group[r.joint_group]+"건","hint"),
        node("p",r.row===anchor.row?"관측 비교 기준":
          "전문화 구성 "+(r.spec_group===anchor.spec_group?"동일":"변경")+" · 영웅 구성 "+
          (r.hero_group===anchor.hero_group?"동일":"변경"),"hint"));
      if(delta.length){
        const added=delta.filter(k=>!x.has(k)),removed=delta.filter(k=>!y.has(k)),changed=delta.filter(k=>x.has(k)&&y.has(k));
        const detail=node("details","","compact-guidance");
        detail.append(node("summary","추가 "+added.length+" · 제외 "+removed.length+" · 투자 단계 변경 "+changed.length));
        for(const [name,keys] of [["추가",added],["제외",removed],["투자 단계 변경",changed]])if(keys.length)detail.append(node("p",name+" · "+keys.map(k=>k+": "+(x.get(k)||0)+" → "+(y.get(k)||0)).join(" / "),"hint"));
        detail.append(node("p","원본 특성 ID 기준 · 이름과 아이콘 미확정","hint"));line.append(detail);
      }
      const remove=btn("addon-b-remove-"+r.row,"×",()=>{if(busy||running||cancelPending)return;selected.delete(r.row);drawCandidates();},"equipment-compact-clear");remove.setAttribute("aria-label","특성 #"+r.row+" 선택 해제");top.append(remove);selectedBox.append(line);
    }
  }
  function drawCandidates(){
    candidates.replaceChildren();
    search.hidden=!evidence;searchCount.hidden=!evidence;
    if(!evidence){candidates.append(node("p","WCL 조회 또는 저장 자료를 선택하면 관측 특성이 표시됩니다.","hint"));drawSelected();draw();return;}
    const rows=[...evidence.builds].sort((a,b)=>b.count-a.count||a.row-b.row);
    for(const row of rows){
      const label=node("label","","lab90-talent"),input=node("input");
      input.type="checkbox";input.checked=selected.has(row.row);input.dataset.held=row.hold?"1":"0";
      label.dataset.row=String(row.row);label.dataset.hero=row.hero_label.toLowerCase();
      input.id="addon-b-row-"+row.row;input.setAttribute("aria-label","특성 "+row.row);
      const group=evidence.group_counts.joint_group[row.joint_group];
      const description=node("span","","lab90-talent-name");description.append(node("strong","#"+row.row+" · "+row.hero_label),node("small",row.count+"관측 · 구성 그룹 "+group+"관측"+(row.hold?" · 보류":"")));
      const percent=node("strong",fmt.format(100*row.count/evidence.observations)+"%","lab90-frequency");
      input.addEventListener("change",()=>{
        if(input.checked&&selected.size>=3){input.checked=false;status.textContent="최대 3개까지 선택할 수 있습니다.";return;}
        if(input.checked)selected.add(row.row);else selected.delete(row.row);
        drawSelected();draw();
      });
      label.append(input,description,percent,node("span","","lab90-marker"));label.title=row.hold||"관측 빈도 · DPS 우위가 아님";candidates.append(label);
    }
    drawSelected();filterCandidates();draw();
  }
  function filterCandidates(){if(!evidence)return;const q=search.value.trim().toLowerCase(),number=q.match(/^#?(\d+)$/);let visible=0;
    for(const label of candidates.children){label.hidden=Boolean(q&&(number?label.dataset.row!==String(Number(number[1])):!label.dataset.hero.includes(q)));if(!label.hidden)visible++;}
    searchCount.textContent=visible?visible+" / "+evidence.builds.length+"종 표시":"일치하는 후보 없음 · 선택된 특성은 유지됩니다.";
  }
  search.addEventListener("input",filterCandidates);
  function sourceLabel(s){return s?.encounter_name? s.encounter_name+" · "+difficultyLabel(s.difficulty)+" · "+s.observed_at:"관측 출처 미기록";}
  function useEvidence(doc){
    evidence=doc;selected.clear();search.value="";const s=doc.source;
    sourceHeadline.textContent=classLabel(doc.character_class)+" · "+specLabel(doc.character_class+"/"+doc.spec)+" / "+s.encounter_name+" · "+difficultyLabel(s.difficulty)+" · "+doc.builds.length+"종 / "+doc.observations+"관측";
    sourceInfo.textContent=doc.character_class+"/"+doc.spec+" · "+s.encounter_name+" · 난이도 ID "+s.difficulty+" ("+difficultyLabel(s.difficulty)+")"+
      " · "+s.observed_at+" · "+doc.builds.length+"종 / "+doc.observations+"관측 · "+doc.mapped_game_build+
      " 특성 데이터 연결 기준 · 조회 페이지 "+s.page+" · 집계 단위 "+s.observation_unit+
      (s.has_more_pages===true?" · 추가 페이지 있음":s.has_more_pages===false?" · 추가 페이지 없음":" · 추가 페이지 여부 미확인")+
      ". 실제 로그 빌드·파티션·기간 및 모집단 대표성 미확정. 저장 자료의 출처는 독립 인증되지 않았습니다.";
    drawCandidates();
  }
  async function lists(){
    const ids=(await api(evRoute)).evidence_ids,cs=(await api(campaigns)).campaign_ids;
    evidenceSelect.replaceChildren(node("option","저장된 자료 선택"));evidenceSelect.options[0].value="";
    for(const id of ids){const o=node("option",id.slice(0,12));o.value=id;o.title=id;evidenceSelect.append(o);}
    if(evidence&&ids.includes(evidence.evidence_id))evidenceSelect.value=evidence.evidence_id;
    restore.replaceChildren(node("option","저장된 계산 선택"));restore.options[0].value="";
    for(const id of cs){const o=node("option",id.slice(0,12));o.value=id;o.title=id;restore.append(o);}
    if(campaign&&cs.includes(campaign))restore.value=campaign;labelRestoredPlan();
  }
  async function action(fn,{cancel=false}={}){
    if(busy||(!cancel&&(running||cancelPending)))return;
    if(!cancel&&ordinaryBusy()){showError(Error("기존 실행 상태를 먼저 확인하세요."));return;}
    if(!state.token){status.textContent="로컬 서버 연결을 확인하세요.";return;}
    progressError="";
    busy=true;
    try{draw();await fn();}catch(e){showError(e);}finally{busy=false;draw();}
  }
  function sourceRequest(){
    const spec=field("spec"),source=state.defaults.find(d=>d.class+"/"+d.spec===spec);
    const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
    const level=valueInt("ilevel");
    if(!source||!verifiedInstalledGearScopeMatchesRun(build,level))
      throw Error("전문화와 현재 시즌 환경을 먼저 준비하세요.");
    return {character_class:source.class,spec:source.spec,game_build:build,
      manifest_sha256:state.seasonGear.installed_manifest_sha256,target_ilevel:level};
  }
  const scopeBtn=btn("addon-b-wcl-scope","시즌 보스 확인",()=>action(async()=>{
    wclScope=null;boss.replaceChildren();
    const req=sourceRequest(),data=await api(prefix+"/wcl/scope",{method:"POST",payload:req});
    if(![4,5].includes(data.difficulty))throw Error("WCL 난이도 범위를 확인하세요.");
    wclScope={request:req,difficulty:data.difficulty};
    for(const e of data.encounters){const o=node("option",e.name);o.value=String(e.id);boss.append(o);}
    wclInfo.textContent=data.raid_name+" · "+difficultyLabel(data.difficulty)+" · 랭킹 1페이지 · 보스 선택";
    status.textContent="조회할 보스를 선택하세요.";
  }));
  const collectWclBtn=btn("addon-b-wcl-collect","WCL 특성 조회",()=>action(async()=>{
    const req=sourceRequest();
    if(!wclScope||JSON.stringify(req)!==JSON.stringify(wclScope.request))throw Error("시즌 보스 확인을 다시 실행하세요.");
    if(!boss.value)return;
    status.textContent="WCL 관측 자료 조회 중";
    const d=await api(prefix+"/wcl/collect",{method:"POST",payload:{...req,difficulty:wclScope.difficulty,encounter_id:Number(boss.value)}});
    if(d.evidence.source.difficulty!==wclScope.difficulty)throw Error("WCL 조회 난이도와 자료 출처가 일치하지 않습니다.");
    useEvidence(d.evidence);await lists();
    const a=d.diagnostics;
    status.textContent="조회 완료 · 랭킹 "+a.ranking_rows+"행 · 매핑 "+a.mapped_observations+"관측 · 미매핑 "+a.unmapped_observations+" · 보류 "+a.held_observations+" · 후보를 직접 선택하세요.";
  }),"btn primary");
  boss.addEventListener("change",draw);
  const importBtn=btn("addon-b-import","자료 불러오기",()=>action(async()=>{
    const input=file.files[0];if(!input||input.size>120000)throw Error("120KB 이하 관측 특성 JSON 파일을 선택하세요.");
    const doc=await api(evRoute,{method:"POST",payload:JSON.parse(await input.text())});
    useEvidence(doc);await lists();status.textContent="자료 저장 완료 · 비교 후보를 선택하세요.";
  }));
  const loadBtn=btn("addon-b-load","저장 자료 열기",()=>action(async()=>{
    if(!evidenceSelect.value)return;useEvidence(await api(evRoute+"/"+evidenceSelect.value));
  }));
  function propose(key){
    if(!evidence?.proposals[key])return;
    selected=new Set(evidence.proposals[key]);drawCandidates();
    status.textContent="연구 제안 선택 · 계산 전에 후보 구성을 확인하세요.";
  }
  const freqBtn=btn("addon-b-frequency","전문화+영웅 그룹 중심",()=>propose("joint_frequency"));
  const divBtn=btn("addon-b-diversity","전문화 그룹 중심",()=>propose("distinct_specialization"));
  async function payload(){
    if(!evidence||!selected.size)throw Error("관측 후보를 선택하세요.");
    const priorEvidence=evidence,priorSelected=JSON.stringify([...selected]);
    if(field("spec")!==evidence.character_class+"/"+evidence.spec||
       (field("season-game-build")||state.verifiedInstalledBuildFromThisPage)!==evidence.mapped_game_build)
      throw Error("공통 입력의 전문화·시즌과 자료가 다릅니다.");
    const req=await prepareAddonOptimizerRequest({}, {onStage:label=>{status.textContent=label;}});
    if(!req){status.textContent="환경 준비 후 공통 조건과 특성 후보를 확인하세요. 계산은 시작하지 않았습니다.";setNotice(status.textContent,false,"inline");return null;}
    if(evidence!==priorEvidence||JSON.stringify([...selected])!==priorSelected)
      throw Error("준비 중 특성 후보가 변경되었습니다. 다시 확인하세요.");
    if(req.controls.class!==evidence.character_class||req.controls.spec!==evidence.spec||
       req.installed_season_game_build!==evidence.mapped_game_build)throw Error("공통 입력의 전문화·시즌과 자료가 다릅니다.");
    const targets=combatMode.value==="single"?1:combatMode.value==="multi"?Number(combatTargets.value):req.controls.targets;
    const duration=combatDuration.value===""?req.controls.duration_seconds:Number(combatDuration.value);
    if(!Number.isInteger(targets)||targets<1||targets>40||
       (combatMode.value==="multi"&&targets<2)||!Number.isInteger(duration)||duration<1||duration>3600)
      throw Error("대상 수 1~40명 (다중 2명 이상), 전투 시간 1~3600초를 확인하세요.");
    return {base_request:{...req,controls:{...req.controls,targets,duration_seconds:duration},max_native_calls:64,continuous:true},
      evidence_id:evidence.evidence_id,selected_pairs:[...selected].map(i=>evidence.builds.find(r=>r.row===i).pairs)};
  }
  const convertBtn=btn("addon-b-convert","선택 특성 변환",()=>action(async()=>{
    const p=await payload();if(!p)return;
    if(!window.confirm("선택한 특성 "+p.selected_pairs.length+"개를 변환할까요? 계산은 시작하지 않습니다."))return;
    status.textContent="선택 특성 변환 중";
    const d=await api(prefix+"/convert",{method:"POST",payload:p});
    status.textContent="변환 완료 "+d.conversions.length+"개 · 기존 캐시 "+d.counters.cache_hits+"회 · 신규 초기화 "+d.counters.profile_init_attempts+"회";
  }));
  function renderCampaignStatus(s,detail=s?.current?.detail){
    if(!s)return;
    const next=(s.paused?"일시 중지 · ":"")+Object.entries(s.counts||{}).map(([k,v])=>(stateLabels[k]||k)+" "+v).join(" / ")+(detail?" · "+detail:"");
    if(status.textContent!==next)status.textContent=next;
  }
  function view(s){
    // Preserve saved bytes while presenting terminal campaigns as terminal.
    if(s.current===null&&s.paused)s={...s,paused:false};
    snapshot=s;progressError="";progressDetailOverride=null;
    renderCampaignStatus(s);
    draw();
  }
  function labelRestoredPlan(){
    const option=Array.from(restore.options).find(o=>o.value===campaign);if(!option||!plan.length)return;
    const sources=plan.map(r=>r.evidence?.source),first=sources[0];
    if(first?.encounter_name&&sources.every(s=>s&&s.encounter_id===first.encounter_id&&s.difficulty===first.difficulty&&s.observed_at===first.observed_at&&s.encounter_name===first.encounter_name)){
      option.textContent=first.encounter_name+" · "+difficultyLabel(first.difficulty)+" · "+campaign.slice(0,12);
      option.title=sourceLabel(first)+" · "+campaign;
    }
  }
  function showPlan(){
    planBox.replaceChildren();
    if(!plan.length)return;
    labelRestoredPlan();
    const bound=plan.map(r=>r.evidence?.source),source=bound[0];
    planBox.append(heading("h3","저장된 실행 계획","receipt"),node("p",combatLabel(plan.find(r=>r.combat)?.combat),"hint"),node("p","저장된 특성 "+plan.length+"개 · 현재 편집값과 별개","hint"));
    if(source&&bound.every(s=>s&&s.encounter_id===source.encounter_id&&s.difficulty===source.difficulty&&s.observed_at===source.observed_at&&s.encounter_name===source.encounter_name))planBox.append(node("p","저장 관측 출처 · "+sourceLabel(source),"hint"));
    for(const r of plan)planBox.append(node("p","#"+(r.evidence?.row||r.ordinal)+" · "+(r.evidence?.hero_label||"특성")+" · "+(r.evidence?r.evidence.count+"관측 / "+r.evidence.observations+" · ":"")+(stateLabels[r.state]||r.state),"hint"));
  }
  async function refreshStatus(){if(campaign){view(await api(url()));plan=(await api(url()+"/plan")).plan;showPlan();}}
  async function compare(){
    if(!campaign)return;
    const requested=campaign,doc=await api(url()+"/comparison");if(requested!==campaign)return;results.replaceChildren();
    observedComparison=Array.isArray(doc.rows)&&doc.rows.length>0;resultPanel.hidden=!observedComparison;resultLink.hidden=!observedComparison;refreshResultNavigation();
    results.append(heading("h3","특성별 관측 결과","results"),node("p",combatLabel(plan.find(r=>r.combat)?.combat),"hint"),node("p",(doc.state==="COMPLETE"?"완료":doc.state==="NO_ELIGIBLE_CANDIDATES"?"유효한 관측 결과 없음":"부분 결과")+" · "+doc.unique_observed_sessions+"개 관측 · 미완료 "+doc.outstanding_count,"hint"));
    const rows=doc.rows,valid=v=>typeof v==="number"&&Number.isFinite(v),ratingKeys=["crit_rating","haste_rating","mastery_rating","versatility_rating"],labels=["치명","가속","특화","유연"];
    const number=(v,d=1)=>valid(v)?v.toLocaleString("ko-KR",{minimumFractionDigits:d,maximumFractionDigits:d}):"—";
    const leader=rows[0],mean=leader?.observed_dps_mean;
    const bounds=[0];for(const r of rows){const c=r.pairwise_95_vs_observed_leader;if(valid(mean)&&valid(r.observed_dps_mean))bounds.push(r.observed_dps_mean-mean);if(c?.interval_approx?.length===2&&c.interval_approx.every(valid))bounds.push(-c.interval_approx[1],-c.interval_approx[0]);}
    const min=Math.min(...bounds),max=Math.max(...bounds),step=Math.max(1,10**Math.floor(Math.log10(Math.max(1,max-min)))/2),lo=Math.floor(min/step)*step,hi=Math.max(lo+step,Math.ceil(max/step)*step);
    const position=v=>100*(v-lo)/(hi-lo);
    if(!rows.length)results.append(node("p","아직 관측된 결과가 없습니다.","empty"));
    else {const headings=node("div","","lab90-b-result-grid lab90-result-head");for(const title of ["특성 / 관측 순위","관측 DPS / SEM","1순위 대비 DPS · 95% 구간","CHMV · 절대 rating / 비율"])headings.append(node("span",title));results.append(headings);}
    for(const r of rows){
      const saved=plan.find(x=>x.ordinal===r.ordinal),c=r.pairwise_95_vs_observed_leader;
      const isReference=r===leader&&!c;
      const comparison=c?.label==="OBSERVED_LOWER_AT_NOMINAL_95"?"명목 95% 열세":c?"명목 95% 미확정":isReference?"비교 기준":"비교 미확정";
      const card=node("article","","lab90-b-result");if(isReference)card.dataset.leader="true";
      const line=node("div","","lab90-b-result-grid");const info=node("div","","lab90-result-info");info.append(node("small","관측 "+r.observed_rank+"위"),node("strong","#"+(saved?.evidence?.row||r.ordinal)+" · "+(saved?.evidence?.hero_label||"특성")),node("small",saved?.evidence?"표본 빈도 "+number(100*saved.evidence.count/saved.evidence.observations)+"%":"관측 빈도 미기록"));
      const dps=node("div","","lab90-result-dps");dps.append(node("strong",number(r.observed_dps_mean)),node("small","SEM "+number(r.simc_sem,2)),node("small",comparison));
      const contrast=node("div","","lab86-contrast");const delta=valid(mean)&&valid(r.observed_dps_mean)?r.observed_dps_mean-mean:null;
      const interval=c?.interval_approx?.length===2&&c.interval_approx.every(valid)?[-c.interval_approx[1],-c.interval_approx[0]]:null;
      contrast.append(node("small",isReference?"1순위 대비 기준":valid(delta)?(delta>0?"+":"")+number(delta)+" DPS · "+(delta>0?"+":"")+(valid(mean)&&mean!==0?number(delta/mean*100,2)+"%":"—"):"DPS 차이 미확인"));
      if(valid(delta)){
        const track=node("div","","lab86-track");track.setAttribute("role","img");track.setAttribute("aria-label","관측 DPS 차이 "+number(delta)+(interval?"; 명목 95% 구간 "+number(interval[0])+" ~ "+number(interval[1]):""));
        const axis=node("div","","lab86-axis");for(const t of [...new Set([lo,0,hi])].sort((a,b)=>a-b)){const tick=node("span","","lab86-tick");tick.style.left=position(t)+"%";tick.dataset.zero=String(t===0);track.append(tick);const l=node("span",number(t,0));l.style.left=position(t)+"%";l.dataset.zero=String(t===0);axis.append(l);}
        if(interval){const band=node("span","","lab86-interval");band.style.left=position(interval[0])+"%";band.style.width=position(interval[1])-position(interval[0])+"%";track.append(band);}
        const dot=node("span","","lab86-dot");dot.style.left=position(delta)+"%";dot.dataset.leader=String(isReference);track.append(dot);contrast.append(track,axis);
      }
      const comp=node("div","","lab86-composition"),stats=node("div","","lab89-a-stats");const ratings=ratingKeys.map(k=>r.absolute_rating_T?.[k]);
      ratingKeys.forEach((k,i)=>{const v=node("div","","lab82-stat");v.dataset.stat=String(i);v.append(node("small",labels[i]),node("strong",number(ratings[i],0)),node("small",valid(r.percent_of_final_T?.[k])?number(r.percent_of_final_T[k])+"%":"—"));stats.append(v);});comp.append(stats);
      if(valid(r.final_T)&&r.final_T>0&&ratings.every(v=>valid(v)&&v>=0)&&Math.abs(ratings.reduce((a,b)=>a+b,0)-r.final_T)<1e-6){const bar=node("div","","lab86-statbar");bar.setAttribute("role","img");bar.setAttribute("aria-label",labels.map((n,i)=>n+" "+number(ratings[i],0)+" rating").join(", "));ratings.forEach((v,i)=>{if(v>0){const seg=node("span");seg.dataset.stat=String(i);seg.style.flexGrow=String(v);bar.append(seg);}});comp.append(bar);}
      comp.append(node("small","합계 "+number(r.final_T,0)+" rating · 근접 대안 "+number(r.material_near_rating_alternative_count,0)+"개","lab86-total"));line.append(info,dps,contrast,comp);card.append(line);
      const details=node("details","","compact-guidance");details.append(node("summary","측정 조건 · 특성 상세"),node("p",combatLabel(saved?.combat),"hint"));
      if(interval)details.append(node("p","1순위 대비 차이의 명목 95% 구간: "+number(interval[0])+" ~ "+number(interval[1])+" DPS","hint"));
      if(saved?.talents){const code=node("textarea");code.readOnly=true;code.rows=2;code.value=saved.talents;code.setAttribute("aria-label","저장된 특성 코드");details.append(code);}
      if(saved?.exact_pairs){const ids=node("details","","fold");ids.append(node("summary","원본 특성 ID·rank"),node("p",saved.exact_pairs.map(([id,n])=>id+":"+n).join(" / "),"hint"));details.append(ids);}
      const foot=node("div","","lab90-result-foot");foot.append(details,btn("addon-b-result-"+r.ordinal,"상세 결과",()=>{void openHistoryResult(r.session_id);}));card.append(foot);results.append(card);
    }
    if(doc.rows.length)results.append(node("p","95%는 독립 평균 가정의 명목 비교입니다. 독립성·다중 비교 보정·전역 최적해는 입증되지 않았습니다.","hint"));
  }
  const createBtn=btn("addon-b-create","특성 변환 및 비교 계획 만들기",()=>action(async()=>{
    const p=await payload();if(!p)return;if(!window.confirm(combatLabel(p.base_request.controls)+" · 특성 "+p.selected_pairs.length+"개 비교 계획을 저장할까요? 계산은 시작하지 않습니다."))return;
    progressError="";status.textContent="특성 변환 확인 및 비교 계획 준비 중";
    const d=await api(campaigns,{method:"POST",payload:{...p,convert_missing:true}});clearComparison();campaign=d.campaign_id;replaceProgressOwner160("b",campaign);plan=d.plan;campaignControls160=JSON.parse(JSON.stringify(p.base_request.controls));
    // The new acknowledged plan is enough to show its saved record. Do not
    // block navigation on an unrelated evidence/index read or empty result.
    if(!Array.from(restore.options).some(o=>o.value===campaign)){
      const o=node("option",campaign.slice(0,12));o.value=campaign;o.title=campaign;restore.append(o);
    }
    restore.value=campaign;view(d.status);showPlan();showPane(true,{acknowledgedPlan:true});
    if(d.conversion)status.textContent+=" · 신규 특성 초기화 "+d.conversion.counters.profile_init_attempts+"회";
  }),"btn primary");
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
  async function drive(){
    if(!campaign||running||busy||cancelPending)return;
    if(ordinaryBusy()){showError(Error("기존 실행 상태를 확인하고 다시 재개하세요."));return;}
    const offeredCampaign=campaign;busy=true;draw();let approved=false;
    try{approved=await requestCalculationConsent118({title:snapshot?.paused?'특성 비교 재개':'특성 비교 시작',primary:snapshot?.paused?'계산 재개':'계산 시작',
      facts:[...calculationPlanFacts118(snapshot?.counts,plan.length||null,{saved:true}),...executionFacts160(campaignControls160)],notes:['저장된 특성 및 전투 조건으로 계산합니다. 탭을 닫으면 다음 특성은 시작하지 않습니다.']});}
    finally{busy=false;draw();}
    if(!approved||campaign!==offeredCampaign||running||cancelPending||ordinaryBusy()||snapshot?.current===null)return;
    running=true;stopRequested=false;progressError="";focusProgress160("b",campaign,campaignControls160);draw();let resume=true,last=null;
    try{
      while(!stopRequested){
        if(ordinaryBusy())throw Error("일반 실행 상태를 확인하고 다시 재개하세요.");
        busy=true;draw();const step=await api(url()+"/advance",{method:"POST",payload:{resume}});resume=false;
        const k=step.state+":"+String(step.ordinal??"");
        if(k!==last||terminal.has(step.state))await refreshStatus();last=k;
        // Display the latest step detail once, without growing the live status.
        // On a state transition refreshStatus owns the current persisted detail.
        const sameCurrent=snapshot?.current&&snapshot.current.ordinal===step.ordinal&&snapshot.current.state===step.state;
        if(sameCurrent&&step.detail!=null)progressDetailOverride={detail:step.detail};
        renderCampaignStatus(snapshot,step.detail??progressDetailOverride?.detail??snapshot?.current?.detail??null);
        busy=false;draw();
        if(terminal.has(step.state)&&!(step.state==="COMPLETE"&&step.ordinal!==undefined))break;
        if(step.state==="ACTIVE"||step.state==="LAUNCHING")await waitForDriverPoll();
      }
      if(!stopRequested)await compare();
    }catch(e){showError(e);}finally{running=false;busy=false;draw();}
  }
  const runBtn=btn("addon-b-run","순차 계산 시작 / 재개",()=>{driver=drive();},"btn primary");
  const stopBtn=btn("addon-b-cancel","중단",async()=>{
    if(cancelPending||!campaign||snapshot?.current===null)return;cancelPending=true;stopRequested=true;driverPollWake?.();draw();
    try{if(driver)await driver;await action(async()=>{await api(url()+"/cancel",{method:"POST",payload:{}});await refreshStatus();await compare();},{cancel:true});}
    finally{cancelPending=false;draw();}
  });
  const refreshBtn=btn("addon-b-refresh","상태·결과 확인",()=>action(async()=>{await lists();await refreshStatus();await compare();}));
  restore.addEventListener("change",()=>action(async()=>{if(!restore.value)return;clearComparison();campaign=restore.value;replaceProgressOwner160("b",campaign);plan=[];snapshot=null;campaignControls160=null;progressDetailOverride=null;planBox.replaceChildren();await refreshStatus();await compare();}));
  const actions=(...items)=>{const e=node("div","","actions");e.append(...items);return e;};
  const fallback=node("details","","fold");fallback.append(node("summary","저장 자료 / JSON 가져오기"),evidenceSelect,actions(loadBtn),file,actions(importBtn));
  const left=node("div","","lab90-b-main"),rail=section("측정 조건","lab90-b-rail");
  const src=section("관측 특성 자료"),srcRow=node("div","","lab90-source-row");srcRow.append(scopeBtn,boss,collectWclBtn);src.append(srcRow,wclInfo,fallback);
  sourceDetails.append(node("summary","관측 출처 및 범위"),sourceInfo);src.append(sourceHeadline,sourceDetails);
  const choice=section("대표 특성");choice.append(actions(freqBtn,divBtn),chosenInfo,referenceInfo,selectedBox,all);all.insertBefore(search,candidates);all.insertBefore(searchCount,candidates);choice.append(node("p","관측 빈도는 SimC DPS 순위가 아닙니다.","hint"));
  const advanced=node("details","","fold");advanced.append(node("summary","특성 변환만 실행"),convertBtn,node("p","계획 생성 시 미변환 특성은 자동 변환합니다. DPS 계산은 별도 시작입니다.","hint"));
  const edit=btn("addon-b-common-edit","공통 설정 수정",()=>switchView("optimizer"));rail.append(common,edit,heading("h3","비교 전투 조건","target"),combatBox,combatHint,createBtn,advanced);
  left.append(src,choice);setup.append(left,rail);
  const run=section("저장된 특성 비교");run.append(restore,actions(runBtn,stopBtn,refreshBtn),progress,planBox,resultLink,setupTab);execution.append(run);
  document.querySelector("#view-history .history-panel").before(historyPanel);
  historyPanel.addEventListener("toggle",()=>{const skip=skipHistoryOpenLoad;skipHistoryOpenLoad=false;if(historyPanel.open&&currentView==="history"){execution.prepend(status);if(!skip&&state.token&&!busy&&!running)void action(lists);}});
  // One live status node; move it with the view rather than copying messages.
  panel.append(status,setup);home.after(panel);
  const shortcut=btn("addon-b-open","",()=>{switchView("addon-b");updateCombat();showPane(false);if(state.token&&!busy&&!running)void action(lists);},"home-action lab70-b-home");
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");for(const [k,v] of Object.entries({class:"home-action-icon",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"1.6","stroke-linecap":"round","stroke-linejoin":"round","aria-hidden":"true"}))svg.setAttribute(k,v);
  const path=document.createElementNS("http://www.w3.org/2000/svg","path");path.setAttribute("d","M12 8v4m0 0H5v3m7-3h7v3M9 3h6v5H9zM2 15h6v6H2zM16 15h6v6h-6z");svg.append(path);const title=node("span","","lab70-b-label");title.append(node("strong","전문화별 최적 스탯/DPS 측정"),node("small","레이드 대표 특성 별 최적 스탯 탐색"));shortcut.append(svg,title);home.querySelector(".home-actions").append(shortcut);
  const guide=node("div","","guide-local");guide.id="lab61-guide-addon-b";rail.prepend(guide);
  window.ssfindoutAddonBGuideContext=()=>({hasEvidence:Boolean(evidence),selected:selected.size,active:Boolean(running||cancelPending),busy,error:Boolean(progressError),canCreate:!createBtn.disabled});
  window.ssfindoutAddonBRefreshAdmission=()=>{
    const blocked=busy||running||cancelPending||Boolean(ordinaryBusy())||!state.token;
    convertBtn.disabled=createBtn.disabled=blocked||!evidence||!selected.size;
    runBtn.disabled=blocked||!campaign||snapshot?.current===null;
  };
  window.ssfindoutAddonBRefreshCommon=()=>{updateCommon();updateCombat();};
  updateCommon();updateCombat();drawCandidates();
});

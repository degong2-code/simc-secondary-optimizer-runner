"use strict";
/* P1-WEB-2: browser presentation only. Python owns SimC, CHMV, budgets,
   cache safety and 95% statistical decisions. No external JS libraries. */
const $ = (id) => document.getElementById(id);
const statOrder = [
  ["crit_rating","치명","#be8b87"],
  ["haste_rating","가속","#74a4ad"],
  ["mastery_rating","특화","#a394bd"],
  ["versatility_rating","유연","#87a58c"]
];
const specLabels = {
  "paladin/retribution":"성기사 · 징벌",
  "warrior/fury":"전사 · 분노",
  "mage/frost":"마법사 · 냉기",
  "hunter/beast_mastery":"사냥꾼 · 야수",
  "rogue/subtlety":"도적 · 잠행",
  "rogue/outlaw":"도적 · 무법",
  "deathknight/frost":"죽음의 기사 · 냉기",
  "deathknight/unholy":"죽음의 기사 · 부정",
  "druid/feral":"드루이드 · 야성",
  "demonhunter/devourer":"악마사냥꾼 · 포식",
  "demonhunter/havoc":"악마사냥꾼 · 파멸",
  "hunter/marksmanship":"사냥꾼 · 사격",
  "hunter/survival":"사냥꾼 · 생존",
  "mage/arcane":"마법사 · 비전",
  "mage/fire":"마법사 · 화염",
  "monk/windwalker":"수도사 · 풍운",
  "priest/shadow":"사제 · 암흑",
  "rogue/assassination":"도적 · 암살",
  "shaman/enhancement":"주술사 · 고양",
  "warlock/affliction":"흑마법사 · 고통",
  "warlock/demonology":"흑마법사 · 악마",
  "warlock/destruction":"흑마법사 · 파괴",
  "warrior/arms":"전사 · 무기",
  "shaman/elemental":"주술사 · 정기",
  "druid/balance":"드루이드 · 조화",
  "evoker/devastation":"기원사 · 황폐"
};
// Verified Korean display strings: Blizzard Korea's playable-races page.
// A race name is display only; its exact SimC token goes into user controls.
const classNames={
  deathknight:"죽음의 기사",demonhunter:"악마사냥꾼",druid:"드루이드",
  evoker:"기원사",hunter:"사냥꾼",mage:"마법사",monk:"수도사",
  paladin:"성기사",priest:"사제",rogue:"도적",shaman:"주술사",
  warlock:"흑마법사",warrior:"전사"
};
const raceNames={
  human:"인간", dwarf:"드워프", night_elf:"나이트 엘프", gnome:"노움",
  draenei:"드레나이", worgen:"늑대인간", pandaren:"판다렌",
  orc:"오크", undead:"언데드", tauren:"타우렌", troll:"트롤",
  blood_elf:"블러드 엘프", goblin:"고블린", dracthyr:"드랙티르",
  void_elf:"공허 엘프", lightforged_draenei:"빛벼림 드레나이",
  dark_iron_dwarf:"검은무쇠 드워프", kul_tiran:"쿨 티란",
  mechagnome:"기계노움", earthen:"토석인", nightborne:"나이트본",
  highmountain_tauren:"높은산 타우렌", maghar_orc:"마그하르 오크",
  zandalari_troll:"잔달라 트롤", vulpera:"불페라"
};
const raceTokens=new Map(Object.entries(raceNames).map(([token,label])=>[label,token]));
const verifiedTerms={class:{},spec:{},race:{}};
function simcRace(value){return raceTokens.get(value.trim())||value.trim();}
function displayRace(token){return verifiedTerms.race[token]||raceNames[token]||token;}
function classLabel(token){return verifiedTerms.class[token]||classNames[token]||token;}
function specLabel(token) {
  return verifiedTerms.spec[token]||
    (specLabels[token]||token).split(" · ").slice(-1)[0];
}
function applyOfficialGameTerms(doc) {
  const legalKeys={
    class:new Set(state.defaults.map(x=>x.class)),
    spec:new Set(state.defaults.map(x=>x.class+"/"+x.spec)),
    race:new Set(Object.keys(raceNames))
  };
  if(doc?.schema!=="v336_verified_official_playable_terms_ko_KR_v1"||
    !["COMPLETE","PARTIAL_VERIFIED_NAMES"].includes(doc.status)||
    !doc.names||typeof doc.names!=="object")return false;
  const before=simcRace(field("race"));
  const selectedClass=field("class-choice");
  const selectedSpec=field("spec");
  for(const kind of ["class","spec","race"]) {
    const rows=doc.names[kind];
    if(!rows||typeof rows!=="object")continue;
    const safe={};
    for(const [key,label] of Object.entries(rows)) {
      if(!legalKeys[kind].has(key)||typeof label!=="string"||
         label.length>120||!/[가-힣]/.test(label))continue;
      safe[key]=label;
    }
    verifiedTerms[kind]=safe;
  }
  // Preserve old official/manual labels in reverse lookup for older sessions.
  raceTokens.clear();
  for(const [token,label] of Object.entries(raceNames))
    raceTokens.set(label,token);
  for(const [token,label] of Object.entries(verifiedTerms.race))
    if(!raceTokens.has(label)||raceTokens.get(label)===token)
      raceTokens.set(label,token);
  const classes=[...new Set(state.defaults.map(x=>x.class))]
    .sort((a,b)=>classLabel(a).localeCompare(classLabel(b),"ko-KR"));
  populateSelect("class-choice",classes,classLabel);
  $("class-choice").value=classes.includes(selectedClass)?selectedClass:classes[0];
  populateSpecializationsForClass(field("class-choice"),selectedSpec);
  drawClassSpecTiles();
  const item=state.defaults.find(x=>x.class+"/"+x.spec===field("spec"));
  if(item) {
    setRaceSuggestions(item);
    setRaceSelection(before||item.race);
    showCharacterDefaultHint();
  }
  return true;
}
async function refreshOfficialGameTerms(build) {
  if(!/^\d+(?:\.\d+){3}$/.test(build||""))return;
  const catalog=await api("/api/v1/environment/official-game-terms?game_build="+
    encodeURIComponent(build));
  const installed=applyOfficialGameTerms(catalog);
  $("season-terms-status").textContent=installed?
    "공식 한국어 게임 용어 확인 "+Object.values(catalog.names)
      .reduce((n,group)=>n+Object.keys(group).length,0)+
    "종 · 미확인 항목은 기존 표기 유지":
    "공식 한국어 게임 용어 원본 확인 보류 · 기존 표기 유지";
}
const statOptions = ["head","neck","shoulders","back","chest","wrists","hands",
                     "waist","legs","feet","finger1","finger2","main_hand","off_hand"];
const slotNames={head:"머리",neck:"목",shoulders:"어깨",back:"등",chest:"가슴",
  wrists:"손목",hands:"손",waist:"허리",legs:"다리",feet:"발",
  finger1:"반지 1",finger2:"반지 2",main_hand:"주무기",off_hand:"보조무기"};
const craftStats={crit:"32",haste:"36",mastery:"49",vers:"40"};
const statNames={crit:"치명",haste:"가속",mastery:"특화",vers:"유연"};
const classArmor={mage:1,warlock:1,priest:1,
  rogue:2,druid:2,monk:2,demonhunter:2,
  hunter:3,shaman:3,evoker:3,
  warrior:4,paladin:4,deathknight:4};
// Embellishment compatibility comes from the same server metadata used
// by Python validation. No client-side assumptions about jewelry/weapons.
const armorCraftSlots = new Set(["head","shoulders","back","chest",
 "wrists","hands","waist","legs","feet"]);
const gearGroups = {
  "special-rows":{title:"특수효과 장비",fields:["slot","item_id","ilevel","bonus_id","redirected_base_stats"]},
  "crafted-rows":{title:"장식 제작장비",fields:["slot","embellishment","stat_a","stat_b","item_id","ilevel","bonus_id"]}
};
const names = {
  slot:"부위",item_id:"아이템 ID",bonus_id:"bonus_id",
  redirected_base_stats:"촉매 원본 ID",crafted_stats:"제작 스탯",
  embellishment:"장식 토큰"
};
const state = { token:"", defaults:[], allowedRacesBySpec:{}, seasonGear:null, seasonGearTargetIlevel:null, verifiedExistingBudget:null, dkRuneIds:new Set(), oilLoadouts:[], oilCatalog:null,
                verifiedBaseFlaskInstalls:[], verifiedFjCollisionReport:[], eagleApproved:false,
                lastUserBlocker:null,
                exactUserEnchantIds:new Set(), exactUserEnchantScope:null,
                session:"", running:false, cancelPending:false,
                viewedSession:"", viewedStatus:"", historyEpoch:0, runResultReady:false,
                runStatusKnown:false, savedResultOnly:false,
                pendingStartId:null, startRecoveryBusy:false, executionStatusUncertain:false,
                longrunEnabled:false, longrunResultReady:false,
                longrunCompleted:false,
                busy:false, options:null, defaultOptionalChoices:null,
                optionalAuto:{food:true,potion:true},
                verifiedInstalledBuildFromThisPage:null,
                simcBuildObservation:null,
                simcConnectionObservation:null,
                budgetPreviewDirty:false, seasonOptionRequestEpoch:0,
                seasonBuildTargetManualOverride:false,
                userTargetIlevelManualOverride:false, draftCharacterSpec:"",
                equipmentIconUrls:new Map(),choicePlayableIcons:{class:{},spec:{}},
                choiceItemDetails:new Map(),choiceItemNames:new Map(),choiceEffectStatus:new Map(),choiceLinkedDetails:new Map(),equipmentDisplayBuild:"",equipmentIconScope:"",
                equipmentIconEpoch:0,
                autoSeasonTargetEnabled:true, lastVerifiedSeasonTarget:null,
                pollTimer:null, pollBusy:false, pollEpoch:0,
                pollFailures:0, nextPollAt:0, nextPassivePollAt:0 };
const number = (value,decimals=0) =>
  typeof value==="number" && Number.isFinite(value) ?
    value.toLocaleString("ko-KR",{minimumFractionDigits:decimals,
      maximumFractionDigits:decimals}) : "–";


/* v353 task-first views. A tab switch never changes a SimC session.
   v571: a new browser may have no active session but saved local sessions.
   The results view owns the visible saved-session picker. */
let currentView="optimizer";
let guideSettingsIntent="season";
function resultsAvailable(){
  return progressAvailable160()||Boolean(state.session||state.viewedSession)||$("recent-session-id").options.length>1||
    Boolean(window.ssfindoutAddonResultAvailable?.());
}
function switchView(view) {
  if(view!==currentView)calculationConsent118?.dismiss();
  if(!["home","optimizer","settings","results","history","addon-b"].includes(view))return;
  if(currentView!==view)state.historyEpoch++;
  currentView=view;
  for(const panel of document.querySelectorAll("[data-view-panel]"))
    panel.hidden=panel.dataset.viewPanel!==view;
  for(const button of document.querySelectorAll("[data-view]")) {
    const active=button.dataset.view===view;
    button.classList.toggle("is-active",active);
    if(active)button.setAttribute("aria-current","page");
    else button.removeAttribute("aria-current");
  }
  if(view==="results"){$("results-nav-btn").hidden=false;if($("history-selective-draft")?.open)renderSelectiveCurrent();designEnsureResultContext();}
  if(view==="history" && designUi.ready)designHistoryEnter();
  if(view==="addon-b")window.ssfindoutAddonBRefreshCommon?.();
  window.scrollTo({top:0,behavior:"auto"});
  if(typeof updateUserGuide==="function")updateUserGuide();
  if(view==="settings")lab192SyncEnvironment();
  renderProgressWorkspace160();
}
function refreshResultNavigation() {
  // Read-only local index can unlock the restore page, NOT a new SimC run.
  const available=resultsAvailable();
  $("results-nav-btn").hidden=false;
  $("home-results").disabled=false;
  $("home-results").title=available?"계산 결과 보기":"아직 열람할 결과가 없습니다. 계산 결과 화면 열기";
}
function updateManualTMode() {
  const manual=$("manual-t-mode").checked;
  $("manual-t-field").hidden=!manual;
  $("final_T").disabled=!manual;
  // A checked manual mode must never submit an empty T as auto-budget.
  $("final_T").required=manual;
  // The disabled input keeps its draft value; manualFinalTOrNull owns submission.
  // Explicit full initialization/restore still replaces the value.
  updateBudgetPreview();
}
// Used by BOTH first-click season setup and the final request builder.
// The mode checkbox owns authority, not a stale/empty hidden text input.
function manualFinalTOrNull() {
  if(!$("manual-t-mode").checked)return null;
  const input=$("final_T");
  if(!field("final_T")){
    input.reportValidity();
    throw Object.assign(Error("수동 최종 T를 입력해야 합니다. 비워 두면 자동 예산으로 실행하지 않습니다."),{localInputCode:"USER_MANUAL_T_REQUIRED"});
  }
  if(!input.checkValidity()){
    input.reportValidity();
    throw Object.assign(Error("수동 최종 T는 1~100000 범위의 정수로 입력해야 합니다."),{localInputCode:"USER_MANUAL_T_RANGE_INVALID"});
  }
  return valueInt("final_T");
}
// Follow the user's target ilvl for the ordinary season Build unless the
// advanced common-environment ilvl was explicitly edited. This avoids
// costly source/Native setup at a different level by default.
function syncSeasonTargetIlevel() {
  if(state.seasonBuildTargetManualOverride)return;
  const level=Number(field("ilevel"));
  if(Number.isSafeInteger(level)&&level>=1&&level<=1000)
    $("season-target-ilevel").value=String(level);
}
function updateBudgetPreview() {
  // The sealed result is not evidence for any newly edited user inputs.
  if(state.session)state.budgetPreviewDirty=true;
  const manual=$("manual-t-mode").checked;
  const t=Number(field("final_T"));
  const reused=state.verifiedExistingBudget &&
    verifiedExistingBudgetScopeMatchesRun();
  designBudgetTotal(manual?
    (Number.isSafeInteger(t)&&t>0&&t<=100000&&$("final_T").validity.valid?number(t)+" rating (수동 T)":"수동 T 입력 대기"):
    reused?number(state.verifiedExistingBudget.T)+" rating (검증된 설치본)":
    "시즌 구성 검증 후 표시");
  $("budget-preview-note").textContent=manual?
    "수동 입력 T가 자동 예산보다 우선합니다. 기름 O 포함, 고정치·분배 가능성은 실행 전 검증합니다.":
    reused?"기존 설치 원본의 G "+number(state.verifiedExistingBudget.G)+
      " + J "+number(state.verifiedExistingBudget.J)+
      " + F "+number(state.verifiedExistingBudget.F)+
      " + O 0 · 신규 Native 0회. 현재 KR Live 빌드 일치는 별도 확인해야 합니다.":
    "시즌 G/J/F/O와 선택 장비의 근거가 검증되면 T를 확정합니다. 미검증 값은 추정하지 않습니다.";
}



/* v359: image slots and names in always-visible source-bound item lists.
   Preserve the original selects as the only session/SimC ID owners. */
let activeTrinketSlot="trinket1";
// Chronology only; the original two selects remain the value owners.
let trinketSelectionOrder=[];
// Loot-spec roles describe the source designation, not equippability or
// measured DPS. Never use this display helper as a candidate filter.
function trinketLootRoleLabel(item){
  const meta=item?.loot_spec_metadata;
  if(meta?.source!=="SAME_BUILD_DB2_EXPLICIT_LOOT_SPEC_OVERRIDE"||
     !["EXPLICIT_DPS_ROLE_ONLY","EXPLICIT_SHARED_WITH_DPS","EXPLICIT_NON_DPS_ROLES_ONLY"].includes(meta.status)||
     !Array.isArray(meta.roles)||!meta.roles.length||
     meta.roles.some(role=>!["DPS","TANK","HEALER"].includes(role)))return "";
  const labels={DPS:"딜러",TANK:"탱커",HEALER:"힐러"};
  return "획득: "+["DPS","TANK","HEALER"].filter(role=>meta.roles.includes(role))
    .map(role=>labels[role]).join("·");
}
// Source categories describe acquisition, never eligibility or DPS.
const acquisitionOrder=["raid","mplus","delve","crafted","world","other"];
const acquisitionLabels={raid:"레이드",mplus:"쐐기",delve:"구렁",crafted:"제작",world:"월드",other:"기타",unknown:"미확인"};
function acquisitionCategories(item){
  const raw=item?.acquisition_categories;
  return Array.isArray(raw)?acquisitionOrder.filter(key=>raw.includes(key)):[];
}
function acquisitionLabel(item){return acquisitionCategories(item).map(key=>acquisitionLabels[key]).join(" · ");}
function groupTrinketAcquisition(items){
  const groups=new Map();
  for(const item of items){
    const key=acquisitionCategories(item)[0]||"unknown";
    if(!groups.has(key))groups.set(key,[]);
    groups.get(key).push(item);
  }
  return [...acquisitionOrder,"unknown"].filter(key=>groups.has(key))
    .map(key=>({key,label:acquisitionLabels[key],items:groups.get(key)}));
}
function explicitlyNonDpsTrinket(item){
  const m=item?.loot_spec_metadata;
  return m?.source==="SAME_BUILD_DB2_EXPLICIT_LOOT_SPEC_OVERRIDE"&&
    m.status==="EXPLICIT_NON_DPS_ROLES_ONLY"&&Array.isArray(m.roles)&&m.roles.length>0&&
    m.roles.every(role=>role==="TANK"||role==="HEALER")&&
    Array.isArray(m.unknown_spec_ids)&&m.unknown_spec_ids.length===0;
}
function visibleEquipmentChoices(group,spec,items){
  // Only a supported DPS selection activates the user's loot-role filter.
  // Keep historic/explicitly selected IDs visible for deselection, not as
  // new recommendations. Metadata can be merged into cached rows in place.
  if(group!=="trinket"||!Object.hasOwn(specLabels,spec))return items;
  const selected=new Set([field("trinket1"),field("trinket2")]);
  const outsidePrimary=item=>
    Array.isArray(item.loot_spec_metadata?.primary_loot_dps_specs)&&
    !item.loot_spec_metadata.primary_loot_dps_specs.includes(spec);
  const addonView=typeof designAddonATrinketView!=="undefined"&&
    designAddonATrinketView?.active()?designAddonATrinketView:null;
  const hidden=x=>!selected.has(String(x.item_id))&&!addonView?.selected(x.item_id)&&
    (explicitlyNonDpsTrinket(x)||outsidePrimary(x));
  // Preserve the existing sorted-array reuse when no row is removed.
  if(!items.some(hidden))return items;
  return items.filter(x=>!hidden(x));
}
function mergeTrinketRoleMetadata(items,metadata){
  if(!metadata||typeof metadata!=="object"||Array.isArray(metadata))return false;
  let changed=false;
  for(const item of items){
    if(!Object.prototype.hasOwnProperty.call(metadata,String(item.item_id)))continue;
    const next=metadata[String(item.item_id)];
    if(next?.source!=="SAME_BUILD_DB2_EXPLICIT_LOOT_SPEC_OVERRIDE"||
       !["EXPLICIT_DPS_ROLE_ONLY","EXPLICIT_SHARED_WITH_DPS","EXPLICIT_NON_DPS_ROLES_ONLY",
         "NO_EXPLICIT_OVERRIDE_UNKNOWN","OVERRIDE_REFERENCE_OR_ROLE_PENDING"].includes(next.status))continue;
    if(JSON.stringify(item.loot_spec_metadata)!==JSON.stringify(next)){
      item.loot_spec_metadata=next;changed=true;
    }
  }
  return changed;
}
// Official details arrive with the existing equipment presentation batch.
// Hover/focus never performs an API request.
const equipmentPreviewCache=new Map();
function rememberEquipmentPreview(build,id,preview){
  if(!/^\d+(?:\.\d+){3}$/.test(build||"")||!Number.isSafeInteger(id)||
     preview?.item_id!==id||typeof preview.name!=="string"||!Array.isArray(preview.lines))return false;
  const key=build+":"+id;
  // Replace an existing observation even at capacity; evict only on a new key.
  equipmentPreviewCache.delete(key);
  if(equipmentPreviewCache.size>=2048)
    equipmentPreviewCache.delete(equipmentPreviewCache.keys().next().value);
  equipmentPreviewCache.set(key,preview);
  return true;
}
let equipmentPreviewActive=null,equipmentPreviewPanel=null;
function equipmentPreviewScope(item){
  const gear=state.seasonGear,level=String(field("ilevel"));
  if(gear?.source_scope!=="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"||
     !/^\d+(?:\.\d+){3}$/.test(gear.season_build||"")||
     !/^[a-f0-9]{64}$/.test(gear.installed_manifest_sha256||"")||
     !/^[1-9][0-9]{0,3}$/.test(level)||!Number.isSafeInteger(item.item_id))return null;
  return {key:gear.season_build+":"+item.item_id,
    params:new URLSearchParams({game_build:gear.season_build,target_ilevel:level,
      installed_manifest_sha256:gear.installed_manifest_sha256,item_id:String(item.item_id)}),gear,level};
}
function closeEquipmentPreview(card){
  if(equipmentPreviewActive?.card!==card)return;
  equipmentPreviewActive=null;
  if(equipmentPreviewPanel)equipmentPreviewPanel.hidden=true;
}
// Only remove unambiguous standalone display boilerplate. Old cached
// previews are untyped; never infer an effect's target-level scaling.
function equipmentPreviewLines(preview){
  const metadata=new Set(["일반","고급","희귀","영웅","전설","유물","계승품",
    "획득 시 귀속","착용 시 귀속","사용 시 귀속","계정 귀속","전투부대 귀속",
    "장신구","머리","목","어깨","등","가슴","손목","손","허리","다리","발","반지",
    "Poor","Common","Uncommon","Rare","Epic","Legendary","Artifact","Heirloom",
    "Binds when picked up","Binds when equipped","Binds when used","Trinket"]);
  return [...new Set((Array.isArray(preview?.lines)?preview.lines:[]).slice(0,32)
    .filter(text=>typeof text==="string").map(text=>text.trim().slice(0,1200))
    .filter(text=>text&&text!==preview.name&&!metadata.has(text)&&
      !/^(?:아이템 레벨|Item Level)\s*\d+$/i.test(text))
    .map(cleanChoiceEffect).filter(Boolean))];
}
function positionEquipmentTooltip(panel,control){
  const rect=control.getBoundingClientRect(),w=panel.offsetWidth,h=panel.offsetHeight;
  const right=rect.right+8,left=rect.left-w-8;
  const x=right+w<=window.innerWidth?right:Number.isFinite(left)&&left>=8?left:right;
  panel.style.left=Math.max(8,Math.min(x,window.innerWidth-w-8))+"px";
  panel.style.top=Math.max(8,Math.min(rect.top,window.innerHeight-h-8))+"px";
}
function attachEquipmentPreview(card,item,type){
  function open(){
    if(!document.body||typeof card.getBoundingClientRect!=="function")return;
    if(!equipmentPreviewPanel){
      equipmentPreviewPanel=document.createElement("div");
      equipmentPreviewPanel.className="equipment-preview-tooltip";
      equipmentPreviewPanel.setAttribute("role","tooltip");
      document.body.appendChild(equipmentPreviewPanel);
    }
    const scope=equipmentPreviewScope(item),active={card,item,scope};
    equipmentPreviewActive=active;
    const panel=equipmentPreviewPanel;
    const render=(preview)=>{
      if(equipmentPreviewActive!==active||!card.isConnected)return;
      const head=document.createElement("strong");
      head.textContent=preview?.name||item.name_ko||item.name||"아이템 #"+item.item_id;
      const rows=[head];
      function line(text,kind=""){
        if(!text)return;
        const node=document.createElement("div");node.className=kind;node.textContent=text;rows.push(node);
      }
      if(preview){
        const original=Number.isSafeInteger(preview.preview_ilevel)?String(preview.preview_ilevel):"미확인";
        line("공식 원본 ilvl "+original+" · 선택 ilvl "+scope.level,"equipment-preview-meta");
        line("아래 수치는 원본 참고값 · 목표 레벨 수치 미확인","equipment-preview-meta");
        const details=equipmentPreviewLines(preview);
        for(const text of details)line(text);
        if(!details.length)line("상세 효과 설명 미확인","equipment-preview-meta");
      }else line("상세 원본 미확인 · 환경 선택지 갱신 시 확보","equipment-preview-meta");
      if(card.disabled&&card.title)line(card.title,"equipment-preview-meta lab59-restriction");
      panel.replaceChildren(...rows);panel.hidden=false;
      positionEquipmentTooltip(panel,card);
    };
    const saved=item.official_item_preview;
    render(scope?(equipmentPreviewCache.get(scope.key)||
      (saved?.item_id===item.item_id?saved:null)):null);
  }
  card.addEventListener("pointerenter",open);
  card.addEventListener("focus",open);
  card.addEventListener("pointerleave",()=>closeEquipmentPreview(card));
  card.addEventListener("blur",()=>closeEquipmentPreview(card));
}
// Presentation-only icon reuse; no new lookup or unverified icon URL.
function designEquipmentIcon(itemId){
  const icon=document.createElement("span");
  icon.className="inline-item-icon";icon.setAttribute("aria-hidden","true");
  const imageUrl=state.equipmentIconUrls.get(itemId);
  if(typeof imageUrl==="string"&&
     /^https:\/\/render\.worldofwarcraft\.com\/[a-z]{2}\/icons\/(?:18|36|56|64|128)\/[a-z0-9_/-]+\.(?:jpg|png|webp)$/.test(imageUrl)) {
    const image=document.createElement("img");
    image.src=imageUrl;image.alt="";image.loading="lazy";
    image.referrerPolicy="no-referrer";
    image.addEventListener("error",()=>icon.replaceChildren("◆"),{once:true});
    icon.appendChild(image);
  } else {
    // The exact ItemID alone is not an image ID; never draw a wrong icon.
    icon.textContent="◆";
  }
  return icon;
}
function inlineEquipmentCard(item,{type,selected,disabled,reason="",onSelect}){
  const b=document.createElement("button");
  b.type="button";b.className="inline-item";
  b.dataset.itemId=String(item.item_id);
  b.disabled=disabled;
  if(disabled&&reason)b.title=reason;
  b.setAttribute("aria-pressed",String(selected));
  const icon=designEquipmentIcon(item.item_id);
  const text=document.createElement("span");text.className="inline-item-label";
  const itemName=item.name_ko||item.name||"아이템 #"+item.item_id;
  text.textContent=itemName;
  const roleLabel=type==="trinket"?trinketLootRoleLabel(item):"";
  const limit=type==="trinket"?item.equipment_limit:null;
  const limitLabel=limit?.kind==="embellishment"?"장식 1개 소모":
    limit?.kind==="unique_equipped"?"동일 그룹 최대 "+limit.equipment_quantity+"개":
    type==="trinket"&&item.source_crafted_equipment?"장착 제한 미확인":"";
  const sourceLabel=acquisitionLabel(item);
  const blockedLabel=disabled&&!selected?(reason.includes("장식 하나")?"장식 한도":reason.includes("부위 또는 선택 한도")?"부위·한도 확인":"선택 제한"):"";
  const details=[blockedLabel,sourceLabel,limitLabel].filter(Boolean).join(" · ");
  if(details){
    const name=document.createElement("span");name.className="inline-item-name";
    name.textContent=itemName;
    const role=document.createElement("span");role.className="inline-item-role";
    role.textContent=details;
    if(blockedLabel)role.classList.add("lab59-restriction");
    text.replaceChildren(name,role);
  }
  const mark=document.createElement("span");mark.className="inline-item-mark";
  mark.textContent=selected?"":disabled?"":"+";
  b.append(icon,text,mark);
  b.setAttribute("aria-label",itemName+(sourceLabel?" · "+sourceLabel:"")+(roleLabel?" · "+roleLabel+" (획득 전문화 정보, DPS 판정 아님)":"")+
    (limitLabel?" · "+limitLabel:"")+
    (type==="trinket"&&selected&&explicitlyNonDpsTrinket(item)?" · 기존 선택 (딜러 획득 제외 대상)":"")+
    (reason?" · "+reason:""));
  attachEquipmentPreview(b,item,type);
  b.addEventListener("click",()=>{closeEquipmentPreview(b);onSelect();});
  return b;
}
// A preserved historical ID is visible intent, not a filled current slot.
function nextUnapprovedTrinketSlot(fallback){
  return ["trinket1","trinket2"].find(id=>
    !seasonChoice("trinket",field(id)))||fallback;
}
function syncTrinketSelectionOrder(reset=false){
  if(reset)trinketSelectionOrder=[];
  trinketSelectionOrder=trinketSelectionOrder.filter(x=>field(x.slot)===x.id&&x.id);
  for(const slot of ["trinket1","trinket2"]){
    const id=field(slot);
    if(id&&!trinketSelectionOrder.some(x=>x.slot===slot))
      trinketSelectionOrder.push({slot,id});
  }
}
function trinketReplacementSlot(){
  syncTrinketSelectionOrder();
  // Unapproved historical IDs are still visible intent, not valid occupants.
  return nextUnapprovedTrinketSlot(trinketSelectionOrder[0]?.slot||"trinket1");
}
// Presentation only: one existing eligible ID, one group. Fixed inherent
// craft markers already come from the server's exact installed source.
// A flexible weapon or ring belongs to one physical category, not each hand.
function groupSpecialEquipment(items){
  const order=["embellishment","head","neck","shoulders","back","chest","wrists",
    "hands","waist","legs","feet","finger","weapon","other"];
  const labels={embellishment:"고유 장식",finger:"반지",weapon:"무기",other:"기타 부위"};
  const groups=new Map();
  for(const item of items){
    const proof=item.inherent_crafted_input;
    const slots=specialAllowedSlots(item);
    const key=proof?.basis==="SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL"&&
      Number.isSafeInteger(proof.limit_category_id)&&proof.limit_category_id>0&&
      Number.isSafeInteger(proof.equipment_quantity)&&proof.equipment_quantity>0?"embellishment":
      slots.some(s=>s==="finger1"||s==="finger2")?"finger":
      slots.some(s=>s==="main_hand"||s==="off_hand")?"weapon":
      order.find(s=>slots.includes(s))||"other";
    if(!groups.has(key))groups.set(key,[]);
    groups.get(key).push(item);
  }
  return order.filter(key=>groups.has(key)).map(key=>({
    key,label:labels[key]||slotNames[key],items:groups.get(key)}));
}
function appendGroupedEquipmentCard(parent,card,label=""){
  if(label){
    const marker=document.createElement("div");
    marker.className="equipment-group-marker";marker.textContent=label;
    parent.appendChild(marker);
  }
  parent.appendChild(card);
}
// Selected summary is derived from the existing native owners, including historic IDs.
function designRenderTrinketSummary(){
  const host=$("design-selected-trinkets");if(!host)return;
  host.replaceChildren();
  for(const [i,id] of ["trinket1","trinket2"].entries()){
    const select=$(id),value=select.value;
    const card=document.createElement("div");card.className="selected-trinket";
    const label=document.createElement("small");label.textContent="장신구 "+(i+1);label.className="selected-trinket-caption";
    const line=document.createElement("div");line.className="selected-trinket-line";
    const name=document.createElement("span");name.className="selected-equipment-name";
    name.textContent=value?(select.selectedOptions[0]?.textContent||"#"+value):"미선택";
    if(value){
      line.appendChild(designEquipmentIcon(Number(value)));
      const item=state.seasonGear?.choices?.trinket?.find(x=>x.item_id===Number(value));
      if(item){name.textContent=item.name_ko||item.name||name.textContent;attachEquipmentPreview(name,item,"trinket");}
      if(!seasonChoice("trinket",value))name.textContent+=" · 재선택 필요";
    }
    name.title=name.textContent;line.append(name,label);
    if(value){
      const clear=document.createElement("button");clear.type="button";clear.className="equipment-compact-clear";
      clear.textContent="×";clear.setAttribute("aria-label",name.textContent+" 선택 해제");
      clear.addEventListener("click",()=>{select.value="";syncTrinketSelectionOrder();activeTrinketSlot=id;select.dispatchEvent(new Event("change",{bubbles:true}));});
      line.appendChild(clear);
    }
    card.append(line);host.appendChild(card);
  }
}
// The DOM row owns the item and physical slot. Only chronology is extra.
let specialSelectionSerial=0;
function specialSelectionRows(){
  return [...$("special-rows").querySelectorAll(".gear-row")].map(row=>{
    const select=row.querySelector('select[data-field="item_id"]');
    const slot=row.querySelector('select[data-field="slot"]');
    if(row.dataset.selectionItem!==select?.value){
      row.dataset.selectionItem=select?.value||"";
      row.dataset.selectionOrder=select?.value?String(++specialSelectionSerial):"";
    }
    return {row,select,slot};
  });
}
function specialSelectionPlan(item,rows,occupied){
  const valid=specialAllowedSlots(item);
  const free=valid.find(slot=>!occupied.some(x=>x.slot===slot));
  const empty=rows.find(x=>!x.select?.value);
  if(free&&empty)return {entry:empty,slot:free};
  // Replace only an eligible occupied physical slot. A craft reservation
  // or a different body slot is never an implicit eviction candidate.
  const eligible=rows.filter(x=>x.select?.value&&valid.includes(x.slot?.value)&&
    !occupied.some(p=>p.craft&&p.slot===x.slot.value));
  eligible.sort((a,b)=>Number(a.row.dataset.selectionOrder)-Number(b.row.dataset.selectionOrder));
  if(eligible.length)return {entry:eligible[0],slot:eligible[0].slot.value};
  return null;
}
function applyInlineSpecialChoice(item){
  const id=String(item.item_id),rows=specialSelectionRows();
  const owned=rows.find(x=>x.select?.value===id);
  const plan=owned?{entry:owned,slot:""}:
    specialSelectionPlan(item,rows,selectedPhysicalSlotRows());
  if(!plan)return;
  const {row,select,slot}=plan.entry;
  if(!owned&&item.inherent_crafted_input){
    const snapshot=equipmentLimitSelection();
    const selected=snapshot.specialIds.filter(x=>x!==select.value);
    if(projectedEquipmentLimits(snapshot,{specialIds:[...selected,id]}).embellishmentBlocked){
      setNotice("기존 장식 하나를 해제한 후 선택하세요.",true,"inline");return;
    }
  }
  // Clear only the replaced item's level/options/provenance. Other rows
  // and their assigned slots survive the single native select change.
  for(const control of row.querySelectorAll("[data-field]"))control.value="";
  delete row.dataset.optionSourceBuild;delete row.dataset.optionSourceLevel;
  select.value=owned?"":id;slot.value=plan.slot;
  if(!owned)row.hidden=false;
  syncGearOptionOwnership(row,true);
  row.dataset.selectionItem=select.value;
  row.dataset.selectionOrder=select.value?String(++specialSelectionSerial):"";
  select.dispatchEvent(new Event("change",{bubbles:true}));
}
// Lab59: view-only restriction filter. The existing card.disabled and
// aria-pressed states remain authoritative; selected intent is never hidden.
function designFilterEquipmentAvailability(kind){
  const grid=$("equipment-"+kind+"-grid"),toggle=$("equipment-"+kind+"-available");
  if(!grid||!toggle)return;
  const only=toggle.getAttribute("aria-pressed")==="true";
  grid.querySelector(".lab59-filter-empty")?.remove();
  let marker=null,groupVisible=false,hiddenCount=0,shown=0;
  const finish=()=>{if(marker)marker.hidden=!groupVisible;};
  for(const node of grid.children){
    if(node.classList.contains("equipment-group-marker")){
      finish();marker=node;groupVisible=false;continue;
    }
    if(!node.matches("button.inline-item"))continue;
    const blocked=node.disabled&&node.getAttribute("aria-pressed")!=="true";
    node.hidden=only&&blocked;
    if(node.hidden)hiddenCount++;else{shown++;groupVisible=true;}
  }
  finish();
  toggle.title=hiddenCount?hiddenCount+"개 선택 제한 항목 숨김":"현재 선택된 장비는 유지합니다.";
  const status=$("equipment-"+kind+"-status");
  if(status){
    status.querySelector(".lab59-filter-count")?.remove();
    if(hiddenCount){const count=document.createElement("span");count.className="lab59-filter-count";count.textContent=" · 선택 제한 "+hiddenCount+"종 숨김";status.appendChild(count);}
  }
  if(hiddenCount&&!shown){const p=document.createElement("p");p.className="equipment-inline-empty lab59-filter-empty";p.textContent="현재 선택 가능한 검색 결과 없음 · ‘선택 가능만’ 해제 시 제한 항목 확인";grid.appendChild(p);}
}
function designEquipmentSearchMatches(item,query){
  return !query||[item.name_ko,item.name,String(item.item_id)].some(value=>equipNorm(value).includes(query));
}
// Lab66: optional presentation adapter; ordinary slots stay core-owned.
// Lab118: one app-owned consent surface. Closing is always refusal.
let calculationConsent118=null;
function requestCalculationConsent118({title,primary='계산 시작',secondary='취소',facts=[],notes=[]}={}){
  if(calculationConsent118)return Promise.resolve(false);
  return new Promise(resolve=>{
    const previous=document.activeElement,originView=currentView,originToken=state.token;
    const dialog=document.createElement('dialog');dialog.className='lab118-consent';
    dialog.setAttribute('aria-labelledby','lab118-consent-title');dialog.setAttribute('aria-describedby','lab118-consent-notes');
    const el=(tag,text='',cls='')=>{const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e;};
    const h=el('h2',title||'계산 시작');h.id='lab118-consent-title';dialog.append(h);
    if(facts.length){const stats=el('div','','lab118-facts');for(const [label,value] of facts){const row=el('div','','lab118-fact');row.append(el('span',label),el('strong',String(value)));stats.append(row);}dialog.append(stats);}
    const info=el('div','','lab118-notes');info.id='lab118-consent-notes';for(const note of notes)if(note)info.append(el('p',note));dialog.append(info);
    const actions=el('div','','lab118-actions'),deny=el('button',secondary,'btn'),yes=el('button',primary,'btn primary');
    deny.type=yes.type='button';deny.autofocus=true;actions.append(deny,yes);dialog.append(actions);
    let settled=false;
    function settle(approved){
      if(settled)return;settled=true;
      window.removeEventListener('pagehide',onHide);calculationConsent118=null;
      if(dialog.open)dialog.close();dialog.remove();
      if(previous?.isConnected&&!previous.disabled)previous.focus({preventScroll:true});
      resolve(Boolean(approved&&currentView===originView&&state.token===originToken));
    }
    const onHide=()=>settle(false);
    calculationConsent118={dismiss:()=>settle(false)};
    deny.addEventListener('click',()=>settle(false));yes.addEventListener('click',()=>settle(true));
    dialog.addEventListener('cancel',e=>{e.preventDefault();settle(false);});dialog.addEventListener('close',()=>settle(false));
    window.addEventListener('pagehide',onHide,{once:true});
    document.body.append(dialog);
    try{dialog.showModal();deny.focus({preventScroll:true});}catch(e){settle(false);}
  });
}
// Presentation only; do not estimate runtime, Native calls or admission.
function calculationPlanFacts118(counts,planned=null,{saved=false}={}){
  const valid=n=>Number.isSafeInteger(n)&&n>=0,format=n=>n.toLocaleString('ko-KR')+'개';
  const known=['PENDING','PREPARING','PREPARED','LAUNCHING','ACTIVE','PAUSED','COMPLETE','EXCLUDED','UNRESOLVED','HELD'];
  const fallback=()=>[...(valid(planned)?[['전체 계획',format(planned)]]:[]),['계산 상태','집계 확인 필요']];
  if(!counts||typeof counts!=='object'||Array.isArray(counts)||!Object.keys(counts).length||!Object.entries(counts).every(([k,n])=>known.includes(k)&&valid(n)))return fallback();
  const total=Object.values(counts).reduce((a,b)=>a+b,0);
  if(!valid(total)||(valid(planned)&&planned!==total))return fallback();
  const out=[];
  if(saved){out.push(['완료',format(counts.COMPLETE??0)]);const remaining=total-(counts.COMPLETE??0)-(counts.EXCLUDED??0)-(counts.UNRESOLVED??0)-(counts.HELD??0);if(valid(remaining))out.push(['남은 계산 대상',format(remaining)]);}
  else if(valid(counts.PENDING))out.push(['계산 대상',format(counts.PENDING)]);
  if(valid(planned)||valid(total))out.push(['전체 계획',format(valid(planned)?planned:total)]);
  if(counts.EXCLUDED)out.push(['제외',format(counts.EXCLUDED)]);
  if(counts.UNRESOLVED)out.push(['원본 확인 필요',format(counts.UNRESOLVED)]);
  if(counts.HELD)out.push(['확인 필요',format(counts.HELD)]);
  return out;
}

let designAddonATrinketView=null;
// Lab117: advisory projection only. A owns its candidate state; ordinary/B
// retain the original fixed-slot validation and request construction.
function designAddonAContext(){
  if(currentView!=="optimizer"||state.running)return null;
  const view=designAddonATrinketView?.guidance?.();
  return view&&(view.searchTrinkets||view.searchCrafts||view.searchConsumables||view.active)?view:null;
}
// Search is display-only. Every non-search caller retains the full shared refresh.
function drawInlineEquipment(searchKind=null){
  const searchOnly=searchKind==="trinket"||searchKind==="special";
  const drawTrinkets=searchKind!=="special",drawSpecials=searchKind!=="trinket";
  const trinketGrid=$("equipment-trinket-grid");
  const specialGrid=$("equipment-special-grid");
  if(!trinketGrid||!specialGrid)return;
  const searchGrid=searchKind==="trinket"?trinketGrid:specialGrid;
  if(equipmentPreviewActive&&(!searchOnly||searchGrid.contains(equipmentPreviewActive.card)))
    closeEquipmentPreview(equipmentPreviewActive.card);
  const blank=(parent,message)=>{
    parent.replaceChildren();
    const p=document.createElement("p");p.className="equipment-inline-empty";
    p.textContent=message;parent.appendChild(p);
  };
  const limits=equipmentLimitSelection();
  const addonView=designAddonATrinketView?.active()?designAddonATrinketView:null;
  if(drawTrinkets){
    syncTrinketSelectionOrder();
    if(!searchOnly){
      designRenderTrinketSummary();
      $("design-selected-trinkets").hidden=Boolean(addonView);
    }
    const trinkets=eligibleEquipment("trinket");
    const tQuery=equipNorm($("equipment-trinket-search").value);
    const tFiltered=trinkets.filter(x=>designEquipmentSearchMatches(x,tQuery));
    trinketGrid.replaceChildren();
    if(!tFiltered.length)blank(trinketGrid,state.seasonGear?
      "검색 결과가 없습니다.":"시즌 장신구 목록을 불러오지 못했습니다.");
    const tGroups=groupTrinketAcquisition(tFiltered);
    const showAcquisition=tGroups.some(g=>g.key!=="unknown");
    for(const group of tGroups){
      let first=showAcquisition;
      for(const item of group.items){
      const id=String(item.item_id);
      if(addonView){
        const selected=addonView.selected(id),locked=addonView.locked(id);
        const b=inlineEquipmentCard(item,{type:"trinket",selected,disabled:addonView.disabled(id),
          reason:locked?"고정 후보 · 고정 해제 후 제외":addonView.reason(id),onSelect:()=>addonView.toggle(id)});
        b.dataset.addonCandidate="true";
        if(locked){b.dataset.addonLocked="true";b.querySelector(".inline-item-mark").textContent="고정";}
        appendGroupedEquipmentCard(trinketGrid,b,first?group.label:"");first=false;continue;
      }
      const used1=field("trinket1")===id,used2=field("trinket2")===id;
      const selected=used1||used2;
      const target=selected?null:trinketReplacementSlot();
      const proposed=target&&item.equipment_limit?projectedEquipmentLimits(limits,{
        trinketIds:limits.trinketIds.map((v,i)=>i===(target==="trinket1"?0:1)?id:v)}):null;
      const blocked=Boolean(proposed&&(item.equipment_limit.kind==="embellishment"?
        proposed.embellishmentBlocked:proposed.uniqueConflict));
      const b=inlineEquipmentCard(item,{type:"trinket",selected,
        disabled:blocked,
        reason:blocked?(proposed.embellishmentBlocked?"기존 장식 하나를 해제한 후 선택하세요.":proposed.reason):used1?"장신구 1 선택 · 다시 클릭하여 해제":
          used2?"장신구 2 선택 · 다시 클릭하여 해제":"",
        onSelect:()=>{
          // A second click on an already-selected item must clear the slot
          // that actually owns that item, regardless of the current focus.
          const owned=used1?"trinket1":used2?"trinket2":null;
          const target=owned||trinketReplacementSlot();
          if(!owned&&item.equipment_limit){
            const current=equipmentLimitSelection();
            const proposed=projectedEquipmentLimits(current,{trinketIds:
              current.trinketIds.map((v,i)=>i===(target==="trinket1"?0:1)?id:v)});
            if(item.equipment_limit.kind==="embellishment"?proposed.embellishmentBlocked:proposed.uniqueConflict){
              setNotice(proposed.reason,true,"inline");return;
            }
          }
          const node=$(target);
          node.value=owned?"":id;
          syncTrinketSelectionOrder();
          activeTrinketSlot=owned||nextUnapprovedTrinketSlot(target);
          node.dispatchEvent(new Event("change",{bubbles:true}));
        }});
      if(used1)b.dataset.slot="1";
      if(used2)b.dataset.slot="2";
      appendGroupedEquipmentCard(trinketGrid,b,first?group.label:"");first=false;
      }
    }
    $("equipment-trinket-status").textContent=state.seasonGear?
      "장신구 "+(["trinket1","trinket2"].filter(id=>
        seasonChoice("trinket",field(id))).length)+"/2 현재 시즌 선택"+
      " · 현재 전문화 후보 "+trinkets.length+"종"+
      (tQuery?" 중 검색 결과 "+tFiltered.length+"종":"") :
      "시즌 선택지 미확인";

    if(addonView)$("equipment-trinket-status").textContent=addonView.caption(trinkets.length,tFiltered.length,tQuery);

  }
  if(drawSpecials){
    const selectedRows=specialSelectionRows();
    const selectedIds=new Set(selectedRows.filter(x=>x.select?.value).map(x=>x.select.value));
    const occupiedSlots=selectedPhysicalSlotRows();
    const specials=eligibleEquipment("special_effect_gear_candidate");
    const sQuery=equipNorm($("equipment-special-search").value);
    const sFiltered=specials.filter(x=>designEquipmentSearchMatches(x,sQuery));
    specialGrid.replaceChildren();
    if(!sFiltered.length)blank(specialGrid,state.seasonGear?
      "검색 결과가 없습니다.":"시즌 특수효과 장비 목록이 없습니다.");
    for(const group of groupSpecialEquipment(sFiltered)){
      let first=true;
      for(const item of group.items){
      const id=String(item.item_id),selected=selectedIds.has(id);
      const plan=selected?null:specialSelectionPlan(item,selectedRows,occupiedSlots);
      const projection=plan&&item.inherent_crafted_input?projectedEquipmentLimits(limits,{
        specialIds:[...limits.specialIds.filter(x=>x!==plan.entry.select.value),id]}):null;
      const limitBlocked=Boolean(projection?.embellishmentBlocked);
      const disabled=!selected&&(!plan||limitBlocked);
      const reason=selected?"다시 클릭하여 해제":limitBlocked?"기존 장식 하나를 해제한 후 선택하세요.":
        !plan?"장착 가능 부위 또는 선택 한도 확인 필요":
        plan.entry.select.value?"같은 부위의 가장 오래된 선택 교체":"";
      const b=inlineEquipmentCard(item,{type:"special",selected,disabled,reason,
        onSelect:()=>applyInlineSpecialChoice(item)});
      appendGroupedEquipmentCard(specialGrid,b,first?group.label:"");first=false;
      }
    }
    const complete=state.seasonGear?.full_season_completeness_confirmed===true;
    $("equipment-special-status").textContent=state.seasonGear?
      "특수효과 장비 "+selectedIds.size+"개 선택 · 현재 전문화 후보 "+
      specials.length+"종"+(sQuery?" 중 검색 결과 "+sFiltered.length+"종":"")+
      (complete?" · 시즌 목록 확인됨":" · 시즌 전체 목록 완성 확인 전"):
      "시즌 특수효과 장비 후보 검증·설치 필요";
    // Selected-only controls mirror the existing native row. The catalogue
    // remains the only picker; no ordinary gear or raw bonus/catalyst editor.
    if(!searchOnly)renderSelectedSpecialControls(selectedRows);
  }
  if(drawTrinkets&&!addonView)designFilterEquipmentAvailability("trinket");
  if(drawSpecials)designFilterEquipmentAvailability("special");
}

function renderSelectedSpecialControls(rows){
  const host=$("equipment-selected-specials");
  if(!host)return;
  host.replaceChildren();
  const selected=rows.filter(entry=>entry.select?.value);
  host.hidden=!selected.length;
  for(const entry of selected){
    const {row,select}=entry;
    const itemId=select.value;
    const level=row.querySelector('[data-field="ilevel"]');
    const wrap=document.createElement("div");
    wrap.className="selected-special-control";
    wrap.dataset.itemId=itemId;
    const identity=document.createElement("div");identity.className="selected-special-identity";
    const name=document.createElement("span");name.className="selected-equipment-name";
    const item=state.seasonGear?.choices?.special_effect_gear_candidate?.find(item=>item.item_id===Number(itemId));
    name.textContent=(item?.name_ko||item?.name||select.selectedOptions[0]?.textContent||"#"+itemId)+
      (!seasonChoice("special_effect_gear_candidate",itemId)||
       !row.querySelector('[data-field="slot"]').value?" · 재확인 필요":"");
    const set=item?.crafted_set_input;
    if(set?.name&&Array.isArray(set.bonuses)&&Array.isArray(set.member_ids)){
      const count=selected.filter(x=>set.member_ids.includes(Number(x.select.value))).length;
      name.textContent+=" · "+set.name+" ("+count+"/"+Math.min(...set.bonuses.map(x=>x.threshold))+"세트)";
    }
    const label=document.createElement("label");
    const slot=row.querySelector('[data-field="slot"]')?.value;
    const meta=document.createElement("small");meta.textContent=slotNames[slot]||"부위 재확인 필요";
    const proof=item?.inherent_crafted_input;
    if(designAddonATrinketView?.craftActive()&&proof&&Number.isSafeInteger(proof.limit_category_id)&&proof.limit_category_id>0&&Number.isSafeInteger(proof.equipment_quantity)&&proof.equipment_quantity>0)meta.textContent+=" · 고유 장식 1효과";
    name.title=name.textContent;meta.title=meta.textContent;
    const text=document.createElement("div");text.className="selected-special-text";text.append(name,meta);
    identity.append(designEquipmentIcon(Number(itemId)),text);
    if(item)attachEquipmentPreview(identity,item,"special");
    label.textContent="ilvl";label.className="selected-special-level";
    const input=document.createElement("input");
    input.type="number";input.min="1";input.max="1000";input.step="1";
    input.placeholder="목표 ilvl";
    input.value=level.value;
    input.setAttribute("aria-label",name.textContent+" 아이템 레벨");
    input.addEventListener("input",()=>{
      level.value=input.value;
      level.dispatchEvent(new Event("input",{bubbles:true}));
      updateBudgetPreview();
      buttonState(state.running,state.longrunResultReady);
    });
    label.appendChild(input);
    const clear=document.createElement("button");
    clear.type="button";clear.className="equipment-compact-clear";
    clear.textContent="×";clear.title="선택 해제";
    clear.setAttribute("aria-label",name.textContent+" 선택 해제");
    // Use the existing complete-row clear path, including private options.
    clear.addEventListener("click",()=>row.querySelector(".gear-clear").click());
    wrap.append(identity,label,clear);host.appendChild(wrap);
  }
}

/* v354 — image-free card chooser. Every actual selected ID stays in the
   original native SELECT; the browser only displays eligible source candidates. */
let equipmentDialogTarget=null;
let equipmentDialogOpener=null;
const equipNorm=x=>String(x??"").normalize("NFKC").toLocaleLowerCase("ko-KR").trim();
// Installed catalog candidates never change inside a verified scope. Keep
// filtering/sorting work out of every search keystroke and selection redraw.
// A newly installed catalog gets a new object; WeakMap preserves no old UI
// approval and does not retain obsolete catalogs after replacement.
const equipmentChoicesByCatalog=new WeakMap();
function equipmentSpecCompatible(item,group,spec){
  if(!spec)return true;
  if(Array.isArray(item.compatible_dps_specs)&&!item.compatible_dps_specs.includes(spec))return false;
  // Use the existing representative weapon-form mapping. Do not confuse
  // temporary occupied slots with class/spec incompatibility.
  if(group==="special_effect_gear_candidate"&&
     selectedWeaponForm(spec)&&
     !specialAllowedSlots(item,spec).length)return false;
  return true;
}
function eligibleEquipment(group){
  const catalog=state.seasonGear;
  if(!catalog)return [];
  let cached=equipmentChoicesByCatalog.get(catalog);
  if(!cached){
    cached=new Map();
    equipmentChoicesByCatalog.set(catalog,cached);
  }
  const input=catalog.choices?.[group];
  const saved=cached.get(group);
  const spec=field("spec");
  const form=selectedWeaponForm(spec);
  if(saved&&saved.input===input&&saved.spec===spec&&saved.form===form)
    return visibleEquipmentChoices(group,spec,saved.items);
  const items=[...(input||[])]
    .filter(x=>Number.isSafeInteger(Number(x.item_id))&&Number(x.item_id)>0&&
      equipmentSpecCompatible(x,group,spec))
    .sort((a,b)=>String(a.name_ko||a.name||"").localeCompare(
      String(b.name_ko||b.name||""),"ko-KR")||a.item_id-b.item_id);
  cached.set(group,{input,spec,form,items});
  return visibleEquipmentChoices(group,spec,items);
}
// Advisory view of the v101 source-owned combined limit. No browser
// item/season rule table; server preflight remains authoritative.
function combinedEmbellishmentStatus(specialRows,added,trinkets=[]){
  let inherent=0,cap=2;
  const categories=new Set(),other=new Map();
  for(const row of specialRows){
    const proof=row?.inherent_crafted_input;
    if(!proof||!Number.isSafeInteger(proof.limit_category_id)||
       proof.limit_category_id<=0||!Number.isSafeInteger(proof.equipment_quantity)||
       proof.equipment_quantity<=0)continue;
    inherent++;
    categories.add(proof.limit_category_id);
    cap=Math.min(cap,proof.equipment_quantity);
  }
  for(const row of trinkets){
    const proof=row?.equipment_limit;
    if(!proof||!Number.isSafeInteger(proof.limit_category_id)||
       proof.limit_category_id<=0||!Number.isSafeInteger(proof.equipment_quantity)||
       proof.equipment_quantity<=0)continue;
    if(proof.kind==="embellishment"){
      inherent++;categories.add(proof.limit_category_id);
      cap=Math.min(cap,proof.equipment_quantity);
    }else if(proof.kind==="unique_equipped"){
      const prior=other.get(proof.limit_category_id)||{n:0,cap:proof.equipment_quantity};
      other.set(proof.limit_category_id,{n:prior.n+1,cap:Math.min(prior.cap,proof.equipment_quantity)});
    }
  }
  const uniqueConflict=[...other.values()].some(x=>x.n>x.cap);
  const total=inherent+added,conflict=categories.size>1;
  return {inherent,added,total,cap,remaining:Math.max(0,cap-total),
    embellishmentBlocked:conflict||total>cap,uniqueConflict,
    blocked:conflict||total>cap||uniqueConflict,
    reason:uniqueConflict?"장신구의 동일 고유 장착 제한을 초과했습니다. 장신구를 변경하세요.":conflict?"서로 다른 고유 장식 장착 제한을 함께 적용할 수 없습니다.":
      total>cap?"고유 장식과 추가 장식의 합계가 장착 한도를 초과했습니다. 장비 또는 장식을 선택 해제하세요.":""};
}
function equipmentLimitSelection(){
  const rows=id=>[...($(id)?.querySelectorAll?.(".gear-row")||[])];
  const choices=state.seasonGear?.choices||{};
  return {
    specialIds:rows("special-rows").map(row=>row.querySelector('[data-field="item_id"]')?.value).filter(Boolean),
    craftTokens:rows("crafted-rows").map(row=>row.querySelector('[data-field="embellishment"]')?.value||""),
    trinketIds:["trinket1","trinket2"].map(field),
    bySpecial:new Map((choices.special_effect_gear_candidate||[]).map(x=>[String(x.item_id),x])),
    byCraft:new Map((choices.selectable_stat_craft||[]).map(x=>["inherent_craft_"+x.item_id,x])),
    byTrinket:new Map((choices.trinket||[]).map(x=>[String(x.item_id),x]))
  };
}
function projectedEquipmentLimits(snapshot,{specialIds=snapshot.specialIds,
  craftTokens=snapshot.craftTokens,trinketIds=snapshot.trinketIds}={}){
  const tokens=craftTokens.filter(Boolean);
  const isInherent=x=>/^inherent_craft_[1-9][0-9]*$/.test(x);
  const inherent=tokens.filter(isInherent).map(x=>snapshot.byCraft.get(x));
  const trinkets=trinketIds.map(x=>snapshot.byTrinket.get(x)).filter(Boolean);
  return combinedEmbellishmentStatus(
    [...specialIds.map(x=>snapshot.bySpecial.get(x)),...inherent],
    tokens.filter(x=>!isInherent(x)).length,trinkets);
}
function refreshCraftLimitOptions(){
  const snapshot=equipmentLimitSelection();
  const rows=[...($("crafted-rows")?.querySelectorAll?.(".gear-row")||[])];
  for(const [index,row] of rows.entries()){
    const select=row.querySelector('[data-field="embellishment"]');
    let changed=false;
    for(const opt of Array.from(select?.options||[])){
      const blocked=Boolean(opt.value&&opt.value!==select.value&&
        projectedEquipmentLimits(snapshot,{craftTokens:snapshot.craftTokens.map((v,i)=>i===index?opt.value:v)}).embellishmentBlocked);
      if(blocked&&!opt.disabled){
        opt.dataset.sharedLimit="true";opt.disabled=true;
        opt.title="기존 장식 하나를 해제한 후 선택하세요.";changed=true;
      }else if(!blocked&&opt.dataset.sharedLimit==="true"){
        delete opt.dataset.sharedLimit;opt.disabled=opt.dataset.historic==="true";
        opt.title="";changed=true;
      }
    }
    if(changed)searchChoices.get(select)?.sync();
  }
}
function refreshCombinedEmbellishmentStatus(){
  const snapshot=equipmentLimitSelection();
  const trinkets=snapshot.trinketIds.map(x=>snapshot.byTrinket.get(x)).filter(Boolean);
  const status=projectedEquipmentLimits(snapshot);
  const note=$("combined-embellishment-note");
  const pending=trinkets.some(r=>r.source_crafted_equipment&&!r.equipment_limit);
  if(note)note.textContent="고유 장식 "+status.inherent+"개 · 추가 장식 "+status.added+
    "개 · "+(pending?"확인된 합계 ":"합계 ")+status.total+"/"+status.cap+"개"+
    (pending?" · 선택한 제작 장신구의 장착 제한 미확인":" · 추가 가능 "+status.remaining+"개")+
    (status.reason?" · "+status.reason:"")+
    (selectedPhysicalSlotConflict()?" · "+selectedPhysicalSlotConflict().message:"");
  const meter=$("design-craft-usage-meter");
  if(meter){
    // Only visualize the existing known shared-limit observation. Unknown
    // crafted trinket restrictions stay textual, never an asserted count.
    meter.hidden=pending||![1,2].includes(status.cap);
    meter.dataset.blocked=String(status.blocked);
    [...meter.children].forEach((part,i)=>{
      part.hidden=i>=status.cap;
      part.classList.toggle("is-used",i<status.total);
    });
  }
  return status;
}
// Physical slot ownership is independent of item or embellishment token.
// Preserve restored conflicting values so the user can correct them.
function selectedPhysicalSlotRows(){
  const out=[];
  for(const id of ["special-rows","crafted-rows"]){
    const craft=id==="crafted-rows";
    const rows=[...($(id)?.querySelectorAll?.(".gear-row")||[])];
    for(const [index,row] of rows.entries()){
      const slot=row.querySelector('[data-field="slot"]')?.value;
      if(!slot||!Object.hasOwn(slotNames,slot))continue;
      if(!craft&&!row.querySelector('[data-field="item_id"]')?.value)continue;
      out.push({row,slot,craft,label:(craft?"장식 제작장비 ":"특수효과 장비 ")+(index+1)});
    }
  }
  return out;
}
function selectedPhysicalSlotConflict(ignoreCrafts=false){
  const seen=new Map();
  for(const entry of selectedPhysicalSlotRows()){
    if(ignoreCrafts&&entry.craft)continue;
    if(seen.has(entry.slot)){
      const first=seen.get(entry.slot);
      return {slot:entry.slot,message:slotNames[entry.slot]+" 부위 중복: "+
        first.label+" · "+entry.label+" 중 하나의 부위를 변경하거나 선택 해제하세요."};
    }
    seen.set(entry.slot,entry);
  }
  return null;
}
// Positive incompatibility evidence only. Missing candidates or an old
// season/unknown inventory are not grounds to block legitimate preparation.
function knownSelectedEquipmentIssue({searchTrinkets=false,searchCrafts=false}={}){
  const gear=state.seasonGear,spec=field("spec");
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  if(!spec||!build||gear?.season_build!==build||selectedSimcBuildMismatch(build)||
     gear.source_scope!=="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES")return null;
  const incompatible=(group,id)=>{
    if(!id)return false;
    const item=gear.choices?.[group]?.find(row=>row.item_id===Number(id));
    if(!item)return false;
    if(Array.isArray(item.compatible_dps_specs)&&!item.compatible_dps_specs.includes(spec))return true;
    if(group==="special_effect_gear_candidate"){
      const form=selectedWeaponForm(spec),rules=gear.selected_slot_inventory?.[form];
      if(rules&&Object.values(rules).some(types=>Array.isArray(types)&&types.length)&&
         Number.isInteger(item.inventory_type)&&!specialAllowedSlots(item,spec).length)return true;
    }
    return false;
  };
  for(const id of ["trinket1","trinket2"])if(!searchTrinkets&&incompatible("trinket",field(id)))
    return {message:"현재 전문화와 호환되지 않는 장신구를 다시 선택하세요.",
      code:"USER_TRINKET_SOURCE_INVALID"};
  for(const row of $("special-rows").querySelectorAll(".gear-row"))
    if(incompatible("special_effect_gear_candidate",row.querySelector('[data-field="item_id"]')?.value))
      return {message:"현재 전문화와 호환되지 않는 특수효과 장비를 해제하거나 다시 선택하세요.",
        code:"USER_SPECIAL_SOURCE_INVALID"};
  for(const row of searchCrafts?[]:($("crafted-rows")?.querySelectorAll(".gear-row")||[])){
    const issue=craftIdentityIssue(row);
    if(issue)return issue;
  }
  return null;
}
function requireDistinctSelectedGearSlots(ignoreCrafts=false){
  const conflict=selectedPhysicalSlotConflict(ignoreCrafts);
  if(conflict)throw Object.assign(Error(conflict.message),
    {localInputCode:"USER_DUPLICATE_SELECTED_GEAR_SLOT",localInputSlot:conflict.slot,localInputField:"slot"});
}
function refreshCraftSlotAvailability(){
  const occupied=selectedPhysicalSlotRows();
  for(const row of [...($("crafted-rows")?.querySelectorAll?.(".gear-row")||[])]){
    const select=row.querySelector('[data-field="slot"]');
    for(const opt of Array.from(select?.options||[])){
      const taken=Boolean(opt.value&&occupied.some(x=>x.row!==row&&x.slot===opt.value));
      if(taken&&!opt.disabled){
        opt.dataset.slotOccupied="true";opt.disabled=true;
      }else if(!taken&&opt.dataset.slotOccupied==="true"){
        delete opt.dataset.slotOccupied;opt.disabled=opt.dataset.historic==="true";
      }
    }
  }
}
function refreshEquipmentSelectionUI(){
  refreshCraftSlotAvailability();
  for(const id of ["trinket1","trinket2"]){
    const select=$(id),btn=document.querySelector('[data-equip-select="'+id+'"]');
    const label=document.querySelector('[data-equip-label="'+id+'"]');
    if(!btn)continue;
    const chosen=select?.selectedOptions?.[0];
    btn.textContent=chosen?.value?chosen.textContent:"장신구 목록 열기 · 카드로 선택";
    if(label)label.textContent=chosen?.value?
      "ItemID "+select.value:"아직 선택한 장신구가 없습니다.";
    btn.disabled=!state.seasonGear;
  }
  for(const row of $("special-rows").querySelectorAll(".gear-row")){
    const select=row.querySelector('select[data-field="item_id"]');
    const btn=row.querySelector(".special-equipment-open");
    if(!btn)continue;
    const opt=select?.selectedOptions?.[0];
    btn.textContent=opt?.value?opt.textContent+" · 변경":"특수효과 장비 선택 (선택 사항)";
    btn.disabled=!state.seasonGear;
  }
  drawInlineEquipment();
  refreshCraftLimitOptions();
  if(typeof refreshCombinedEmbellishmentStatus==="function")refreshCombinedEmbellishmentStatus();
  designAddonATrinketView?.refreshCraft?.();
}
function equipmentKind(select){
  return ["trinket1","trinket2"].includes(select?.id)?
    "trinket":"special_effect_gear_candidate";
}
function closeEquipmentDialog(){
  const dlg=$("equipment-dialog"),opener=equipmentDialogOpener;
  if(dlg.open&&typeof dlg.close==="function")dlg.close();
  else dlg.removeAttribute("open");
  equipmentDialogTarget=null;equipmentDialogOpener=null;
  if(opener?.isConnected)opener.focus();
}
function openEquipmentPicker(select,opener=null){
  if(!select)return;
  const type=equipmentKind(select);
  if(type==="trinket"){
    activeTrinketSlot=select.id;
    drawInlineEquipment();
    $("equipment-trinket-search").focus();
  }else{
    drawInlineEquipment();
    $("equipment-special-search").focus();
  }
}

function renderEquipmentGallery(query){
  const select=equipmentDialogTarget,grid=$("equipment-gallery");
  grid.replaceChildren();
  if(!select)return;
  const group=equipmentKind(select);
  const all=eligibleEquipment(group);
  const q=equipNorm(query);
  const items=all.filter(item=>!q||equipNorm(item.name_ko||item.name).includes(q)||
    String(item.item_id).includes(q));
  const visible=items.slice(0,48);
  $("equipment-dialog-status").textContent=!state.seasonGear?
    "현재 시즌 후보 목록이 없습니다. 환경 설정의 시즌 설치 상태를 확인하세요.":
    "시즌 후보 "+all.length+"종 · 검색 일치 "+items.length+"종"+
    (items.length>visible.length?" · 처음 48종만 표시, 검색어를 좁혀 주세요":"")+
    " · 아이템 실장착과 예산은 서버 검증";
  if(!visible.length){
    const empty=document.createElement("p");empty.className="equipment-gallery-empty";
    empty.textContent="선택 가능한 후보가 없습니다. 검색어 또는 시즌 환경을 확인하세요.";
    grid.appendChild(empty);return;
  }
  const other=group==="trinket"?
    field(select.id==="trinket1"?"trinket2":"trinket1"):"";
  const specialOther=new Set();
  if(group!=="trinket")
    for(const row of $("special-rows").querySelectorAll(".gear-row")){
      const item=row.querySelector('select[data-field="item_id"]');
      if(item&&item!==select&&item.value)specialOther.add(item.value);
    }
  for(const item of visible){
    const id=String(item.item_id);
    const dup=group==="trinket"?id===other:specialOther.has(id);
    const compatible=group==="trinket"||specialAllowedSlots(item).length>0;
    const card=document.createElement("button");
    card.type="button";card.className="equipment-card";
    card.disabled=dup||!compatible;
    card.setAttribute("aria-pressed",String(id===select.value));
    const placeholder=document.createElement("span");
    placeholder.className="equipment-placeholder";
    placeholder.setAttribute("aria-hidden","true");
    const imageUrl=state.equipmentIconUrls.get(item.item_id);
    if(typeof imageUrl==="string"&&
       /^https:\/\/render\.worldofwarcraft\.com\/[a-z]{2}\/icons\/(?:18|36|56|64|128)\/[a-z0-9_/-]+\.(?:jpg|png|webp)$/.test(imageUrl)){
      const image=document.createElement("img");
      image.src=imageUrl;image.alt="";image.loading="lazy";
      image.referrerPolicy="no-referrer";
      image.addEventListener("error",()=>placeholder.replaceChildren("◆"),{once:true});
      placeholder.appendChild(image);
    }else placeholder.textContent="◆";
    const label=document.createElement("span");label.className="equipment-card-name";
    label.textContent=item.name_ko||item.name||"아이템 #"+id;
    const meta=document.createElement("span");meta.className="equipment-card-meta";
    const roleLabel=group==="trinket"?trinketLootRoleLabel(item):"";
    meta.textContent="ItemID "+id+(roleLabel?" · "+roleLabel:"")+(dup?" · 다른 칸에 선택됨":
      !compatible?" · 무기/부위 비호환":"");
    card.title=label.textContent+" · "+meta.textContent;
    card.append(placeholder,label,meta);
    card.addEventListener("click",()=>{
      select.value=id;
      select.dispatchEvent(new Event("change",{bubbles:true}));
      refreshEquipmentSelectionUI();
      updateBudgetPreview();
      closeEquipmentDialog();
    });
    grid.appendChild(card);
  }
}
function drawClassSpecTiles(){
  // A compact native-select presentation is active. Avoid rebuilding 13+
  // decorative tile buttons on every class/spec update when hidden.
  if($("class-choice-tiles")?.hidden && $("spec-choice-tiles")?.hidden)return;
  if(!state.defaults.length)return;
  const cls=$("class-choice"),spec=$("spec");
  const classes=$("class-choice-tiles");classes.replaceChildren();
  for(const opt of Array.from(cls.options).filter(x=>x.value)){
    const btn=document.createElement("button");btn.type="button";
    btn.className="class-choice-tile";btn.textContent=opt.textContent;
    btn.setAttribute("aria-pressed",String(opt.value===cls.value));
    btn.addEventListener("click",()=>{
      if(cls.value!==opt.value){
        cls.value=opt.value;
        cls.dispatchEvent(new Event("change",{bubbles:true}));
      }
      drawClassSpecTiles();
    });
    classes.appendChild(btn);
  }
  const specs=$("spec-choice-tiles");specs.replaceChildren();
  for(const opt of Array.from(spec.options).filter(x=>x.value)){
    const btn=document.createElement("button");btn.type="button";
    btn.className="spec-choice-tile";btn.textContent=opt.textContent;
    btn.setAttribute("aria-pressed",String(opt.value===spec.value));
    btn.addEventListener("click",()=>{
      if(spec.value!==opt.value){
        spec.value=opt.value;
        spec.dispatchEvent(new Event("change",{bubbles:true}));
      }
      drawClassSpecTiles();
    });
    specs.appendChild(btn);
  }
}
// This is an advisory UI check. Unlike valueInt(), it never throws while
// the user clears or edits the number field; the server remains authoritative.
function validTargetIlevel() {
  const raw=field("ilevel");
  return /^[0-9]+$/.test(raw) && Number.isSafeInteger(Number(raw)) &&
    Number(raw)>=1 && Number(raw)<=1000;
}
function hasRequiredSelections(){
  return Boolean(state.token&&field("spec")&&field("race")&&
    field("trinket1")&&field("trinket2")&&
    field("trinket1")!==field("trinket2")&&validTargetIlevel());
}

function setNotice(message, error=false, presentation="important") {
  const node=$("notice");
  node.textContent=message;
  node.classList.toggle("error",Boolean(error));
  if(typeof designRecordNotice==="function")designRecordNotice(message,error,presentation);
  if(typeof designPlaceNotice==="function")designPlaceNotice();
  if(typeof updateUserGuide==="function")updateUserGuide();
}
function option(value,label) {
  const el=document.createElement("option");
  el.value=String(value); el.textContent=label ?? String(value);
  return el;
}
// Exact original SELECT remains the only SimC/season ID owner.
// An accessible searchable listbox is presentation-only.
const searchChoices=new Map();
function syncSearchChoices(){for(const x of searchChoices.values())x.sync();}
function choiceDisplayBase(opt){
  const original=opt.dataset?.choiceBaseName;
  if(original===undefined)return null;
  const name=state.choiceItemNames.get(Number(opt.dataset.choiceItemId));
  return name?(opt.dataset.choiceNameKind==="enchant"?
    enchantSourceName({official_name_ko:name}):name):original;
}
function syncChoiceDisplayNames(select){
  const counts=new Map(),bases=new Map();
  for(const opt of select.options){
    if(opt.dataset?.historic==="true")continue;
    const base=choiceDisplayBase(opt);
    if(base===null)continue;
    bases.set(opt,base);counts.set(base,(counts.get(base)||0)+1);
  }
  for(const [opt,base] of bases){
    const suffix=opt.dataset.choiceSuffix||"";
    const quality=Number(opt.dataset.choiceQuality);
    const label=base+suffix+(!suffix&&counts.get(base)>1&&
      Number.isSafeInteger(quality)&&quality>0?" · 품질 "+quality:"")+
      (opt.dataset.choiceDefault==="true"?" · 기본값":"");
    if(opt.textContent!==label)opt.textContent=label;
  }
}
// Drop non-effect source boilerplate and unresolved spell references only
// from presentation. Original receipts and SimC inputs remain unchanged.
function cleanChoiceEffect(value){
  if(typeof value!=="string")return "";
  const unresolved=/\$@(?:spelldesc|spellname|spelltooltip)\d+/i.test(value);
  const detail=value.replace(/\$@(?:spelldesc|spellname|spelltooltip)\d+/gi,"")
    .replace(/경매장에서 거래할 수 있습니다[.!]?/g,"")
    .replace(/[가-힣]+[을를] 보유한 플레이어가 제작합니다[.!]?/g,"")
    .replace(/\s+/g," ").trim();
  if(!detail||/\$@|\$(?:s|d|t|m|o|a|b|h|u|k)\d+|\$\d+s\d+/i.test(detail))return "";
  return detail+(unresolved?" · 일부 상세 효과 원본 미확인":"");
}
const choiceEffectStatuses=new Set(["NOT_OBSERVED","EMPTY","UNRESOLVED_REFERENCE",
  "KOREAN_UNCONFIRMED","BOILERPLATE_ONLY","KOREAN_TEXT_AVAILABLE"]);
function choiceEffectPresentation(opt,itemId){
  if(!opt||opt.disabled||opt.dataset?.historic==="true")return null;
  const name=opt.textContent.trim();
  const cached=state.choiceItemDetails.get(itemId);
  const status=state.choiceEffectStatus.get(itemId);
  const linked=state.choiceLinkedDetails.get(itemId);
  const candidates=[cached,linked,opt.dataset?.choiceDetail,opt.dataset?.choiceFallbackDetail]
    .map(cleanChoiceEffect).filter(v=>v&&v!==name);
  // Prefer complete useful source text over a leftover partial reference.
  const koreanText=v=>/[가-힣]/.test(v.replace(/ · 일부 상세 효과 원본 미확인$/,"")
    .replace(/\[수치 미확인\]/g,""));
  const korean=candidates.find(v=>koreanText(v)&&!v.includes("일부 상세 효과 원본 미확인"))
    ||candidates.find(koreanText);
  // Prefer useful Korean source text, not a foreign string labeled as ko_KR.
  // A fallback never proves that the official effect description is complete.
  const detail=korean||candidates[0];
  if(detail)return {name,detail,notice:linked&&detail===cleanChoiceEffect(linked)&&
    detail!==cleanChoiceEffect(cached)?
      "연결된 SimC 주문 원문 · 한국어 및 변환 수치 미확인":
    !korean?"영문 등 한국어 미확인 원문":
    opt.dataset?.choiceFallbackSource==="simc_gem_source"&&
      detail===cleanChoiceEffect(opt.dataset.choiceFallbackDetail)&&
      ![cached,opt.dataset.choiceDetail].some(v=>cleanChoiceEffect(v)===detail)?
      "SimC 원본 기준 · 변환 수치 미표시":
    status&&status!=="KOREAN_TEXT_AVAILABLE"&&detail!==cleanChoiceEffect(cached)?
      "공식 상세 설명 미확인 · 확인된 대체 정보":""};
  return Number.isSafeInteger(itemId)&&itemId>0&&(status||opt.dataset?.choiceDetailExpected==="true")?
    {name,detail:"상세 효과 설명 미확인",notice:""}:null;
}
// Display-only detail from the same verified option; no hover requests.
function attachChoiceDetails(control,read){
  const open=()=>{
    const info=read();
    const detailText=cleanChoiceEffect(info?.detail);
    if(!info?.name||!detailText||detailText===info.name.trim()||!document.body||
       typeof control.getBoundingClientRect!=="function")return;
    if(!equipmentPreviewPanel){
      equipmentPreviewPanel=document.createElement("div");
      equipmentPreviewPanel.className="equipment-preview-tooltip";
      equipmentPreviewPanel.setAttribute("role","tooltip");
      document.body.appendChild(equipmentPreviewPanel);
    }
    equipmentPreviewActive={card:control};
    const panel=equipmentPreviewPanel,head=document.createElement("strong");
    head.textContent=info.name;
    const rows=[head];
    const detail=document.createElement("div");detail.textContent=detailText;rows.push(detail);
    if(info.notice){
      const note=document.createElement("div");note.className="equipment-preview-meta";
      note.textContent=info.notice;rows.push(note);
    }
    panel.replaceChildren(...rows);panel.hidden=false;
    positionEquipmentTooltip(panel,control);
  };
  control.addEventListener("pointerenter",open);
  control.addEventListener("focus",open);
  control.addEventListener("pointerleave",()=>closeEquipmentPreview(control));
  control.addEventListener("blur",()=>closeEquipmentPreview(control));
}
function enhanceSelect(select){
  if(!select||searchChoices.has(select))return;
  const box=document.createElement("div");box.className="choice-picker";
  const input=document.createElement("input");input.type="search";
  input.id="choice-"+(select.id||"row-"+searchChoices.size);
  input.autocomplete="off";input.placeholder="이름으로 검색";
  const label=select.getAttribute("aria-label")||
    select.labels?.[0]?.textContent?.trim()||"항목";
  input.setAttribute("aria-label",label+" 검색");
  input.setAttribute("role","combobox");
  input.setAttribute("aria-autocomplete","list");
  input.setAttribute("aria-expanded","false");
  const menu=document.createElement("div");menu.id=input.id+"-results";
  menu.className="choice-results";menu.setAttribute("role","listbox");
  menu.hidden=true;input.setAttribute("aria-controls",menu.id);
  const selectedIcon=document.createElement("img");
  selectedIcon.className="choice-selected-icon";selectedIcon.alt="";selectedIcon.hidden=true;
  selectedIcon.setAttribute("aria-hidden","true");
  selectedIcon.addEventListener("error",()=>{
    selectedIcon.hidden=true;input.classList.remove("choice-has-icon");
  });
  box.append(input,menu,selectedIcon);
  const gearLabel=select.closest(".gear-row")?select.closest("label"):null;
  if(gearLabel){
    // A gear control must occupy ONE grid cell with its own label.
    // Moving the label retains the native SELECT, data-field and listeners.
    const fieldWrap=document.createElement("div");
    fieldWrap.className="gear-choice-field";
    gearLabel.before(fieldWrap);fieldWrap.append(gearLabel,box);
  }else select.after(box);
  select.classList.add("choice-native-select");
  select.setAttribute("aria-hidden","true");select.tabIndex=-1;
  let shown=false,index=0,selectedSrc="",multi=null,multiSignature="",shownQuery="";
  // Optional Addon A presentation adapter. The original single SELECT
  // remains the sole common-form/season input owner, including while multi
  // candidates are being edited. Never dispatch a native change for a pool.
  const isSelected=opt=>multi?multi.selected.has(opt.value):opt.value===select.value;
  const isDisabled=()=>multi?multi.disabled():select.disabled;
  const norm=s=>String(s).normalize("NFKC").toLocaleLowerCase("ko-KR").trim();
  const kind=select.id==="class-choice"?"class":select.id==="spec"?"spec":select.id==="race"?"race":null;
  const itemIdFor=opt=>{
    const gearItem=select.id==="trinket1"||select.id==="trinket2"||
      (select.dataset.field==="item_id"&&select.closest(".gear-row")?.dataset.group==="special-rows");
    return Number(opt?.dataset?.choiceItemId||(gearItem?opt?.value:0));
  };
  const iconFor=opt=>{
    const id=itemIdFor(opt);
    return kind==="race"?null:kind?state.choicePlayableIcons?.[kind]?.[opt?.value]:
      Number.isSafeInteger(id)&&id>0?state.equipmentIconUrls?.get(id):null;
  };
  const detailsFor=opt=>{
    if(kind||!opt)return null;
    return choiceEffectPresentation(opt,itemIdFor(opt));
  };
  const sync=()=>{
    syncChoiceDisplayNames(select);
    const selected=select.selectedOptions?.[0],src=multi?"":iconFor(selected)||"";
    if(src!==selectedSrc){
      selectedSrc=src;
      selectedIcon.hidden=!src;
      input.classList.toggle("choice-has-icon",Boolean(src));
      if(src)selectedIcon.src=src;else selectedIcon.removeAttribute("src");
    }
    if(!shown){
      if(multi){
        const labels=multi.options.filter(o=>multi.selected.has(o.value)).map(o=>o.textContent);
        input.value=labels.length===1?labels[0]:labels.length?labels.length+"개 선택":"";
        input.placeholder="후보 선택";
        if(labels.length)input.title=labels.join(", ");else input.removeAttribute("title");
      }else{
        input.value=selected?.value?selected.textContent:"";
        input.placeholder=selected?.textContent||"이름으로 검색";
        // Details belong to the original option, not the editable text.
        input.removeAttribute("title");
      }
    }
    input.disabled=isDisabled();
    // Styling only: existing selected option and actual selectability are authoritative.
    if(select.closest("#env-enchant-panel")){
      const text=selected?.textContent?.trim();
      const selectable=!select.disabled&&Array.from(select.options).some(o=>o.value&&!o.disabled&&o.dataset?.historic!=="true");
      box.dataset.enchantState=!selected?.value&&text==="마법부여 미사용"&&selectable?"unused":
        !selected?.value&&text==="마법부여 확인 필요"?"unconfirmed":"";
    }
    if(!select.validity||select.validity.valid)input.removeAttribute("aria-invalid");
  };
  function close(){
    if(equipmentPreviewActive?.card&&box.contains(equipmentPreviewActive.card))
      closeEquipmentPreview(equipmentPreviewActive.card);
    shown=false;menu.hidden=true;
    input.removeAttribute("aria-activedescendant");
    input.setAttribute("aria-expanded","false");sync();
  }
  function choose(opt){
    if(multi){if(!isDisabled())multi.toggle(opt.value);return;}
    select.value=opt.value;select.dispatchEvent(new Event("change",{bubbles:true}));
    input.focus();close();
  }
  function positionMenu(){
    if(typeof box.getBoundingClientRect!=="function"||typeof menu.getBoundingClientRect!=="function")return;
    const viewport=window.innerWidth,height=window.innerHeight;
    if(!Number.isFinite(viewport)||!Number.isFinite(height))return;
    menu.style.left="0px";menu.style.top="";menu.style.bottom="";menu.style.maxHeight="";
    const anchor=box.getBoundingClientRect(),rect=menu.getBoundingClientRect();
    menu.style.left=(Math.max(8,Math.min(anchor.left,viewport-rect.width-8))-anchor.left)+"px";
    const below=Math.max(0,height-anchor.bottom-11),above=Math.max(0,anchor.top-11);
    if(below<rect.height&&above>below){
      menu.style.top="auto";menu.style.bottom="calc(100% + 3px)";
      menu.style.maxHeight=Math.min(245,above)+"px";
    }else menu.style.maxHeight=Math.min(245,below)+"px";
  }
  function draw(query,preferSelected=false){
    if(equipmentPreviewActive?.card&&menu.contains(equipmentPreviewActive.card))
      closeEquipmentPreview(equipmentPreviewActive.card);
    const rememberedScroll=multi&&shownQuery===query?menu.scrollTop:0;
    menu.replaceChildren();
    shownQuery=query;
    const q=norm(query);
    const matches=(multi?multi.options:Array.from(select.options)).filter(opt=>
      !opt.disabled&&(!q||norm(opt.textContent).includes(q)||(kind!=="race"&&norm(opt.value).includes(q))));
    matches.sort((a,b)=>Number(b.dataset?.choiceDefault==="true")-Number(a.dataset?.choiceDefault==="true"));
    const visible=matches.slice(0,50);
    const selectedIndex=preferSelected?visible.findIndex(isSelected):-1;
    index=selectedIndex>=0?selectedIndex:Math.min(index,Math.max(0,visible.length-1));
    input.removeAttribute("aria-activedescendant");
    for(const [i,opt] of visible.entries()){
      const b=document.createElement("button");b.type="button";
      b.className="choice-result";b.textContent=opt.textContent;
      b.id=menu.id+"-"+i;b.tabIndex=-1;
      const icon=iconFor(opt);
      if(icon){
        const img=document.createElement("img"),label=document.createElement("span");
        img.className="choice-result-icon";img.alt="";img.src=icon;
        img.addEventListener("error",()=>{img.hidden=true;});
        label.className="choice-result-name";label.textContent=opt.textContent;
        b.classList.add("has-icon");b.replaceChildren(img,label);
      }
      if(!kind)attachChoiceDetails(b,()=>detailsFor(opt));
      b.setAttribute("role","option");
      b.setAttribute("aria-selected",String(isSelected(opt)));
      if(i===index){b.classList.add("choice-active");input.setAttribute("aria-activedescendant",b.id);}
      b.addEventListener("mousedown",e=>e.preventDefault());
      b.addEventListener("click",()=>choose(opt));menu.appendChild(b);
    }
    if(!matches.length||matches.length>visible.length){
      const p=document.createElement("p");p.className="choice-empty";
      p.textContent=!matches.length?(multi&&!q?multi.emptyText:"검색 결과가 없습니다."):
        matches.length+"개 중 50개 표시 · 더 구체적으로 검색해 주세요.";
      menu.appendChild(p);
    }
    positionMenu();
    if(multi)menu.scrollTop=rememberedScroll;
  }
  const open=(query="")=>{
    if(isDisabled())return;
    shown=true;menu.hidden=false;index=0;
    input.setAttribute("aria-expanded","true");draw(query,!query);
  };
  if(!kind)attachChoiceDetails(input,()=>{
    if(shown||multi)return null;
    return detailsFor(select.selectedOptions?.[0]);
  });
  input.addEventListener("focus",()=>{closeEquipmentPreview(input);input.select();open();});
  input.addEventListener("click",()=>{if(!shown)open();});
  input.addEventListener("input",()=>open(input.value));
  input.addEventListener("keydown",e=>{
    if(e.key==="Escape"){e.preventDefault();close();input.blur();}
    if(e.key==="ArrowDown"||e.key==="ArrowUp"){
      e.preventDefault();if(!shown)open();
      const rows=Array.from(menu.querySelectorAll(".choice-result"));
      if(rows.length){
        index=(index+(e.key==="ArrowDown"?1:-1)+rows.length)%rows.length;
        rows.forEach((r,i)=>r.classList.toggle("choice-active",i===index));
        input.setAttribute("aria-activedescendant",rows[index].id);
        rows[index].scrollIntoView({block:"nearest"});
      }
    }
    if(e.key==="Enter"&&shown){
      const rows=menu.querySelectorAll(".choice-result");
      e.preventDefault();if(rows.length)rows[index].click();
    }
  });
  input.addEventListener("blur",()=>setTimeout(()=>{
    if(!box.contains(document.activeElement))close();
  },0));
  // A multi pick redraws its menu during the row's click. Its original
  // event path remains inside the picker even if that row was replaced.
  document.addEventListener("click",e=>{if(shown&&!box.contains(e.target)&&!(e.composedPath?.()||[]).includes(box))close();});
  select.addEventListener("change",close);
  select.addEventListener("invalid",()=>{
    input.setAttribute("aria-invalid","true");input.focus();
  });
  new MutationObserver(()=>{if(shown)draw(multi?shownQuery:input.value);else sync();}).observe(
    select,{subtree:true,childList:true,attributes:true,attributeFilter:["disabled"]});
  function setMulti(next){
    if(!next&&!multi)return;
    const modeChanged=Boolean(next)!==Boolean(multi);
    const signature=next?JSON.stringify([next.options.map(o=>[o.value,o.textContent]),[...next.selected],next.disabled()]):"";
    const changed=signature!==multiSignature;
    multi=next;multiSignature=signature;
    box.dataset.multi=String(Boolean(multi));
    if(multi)menu.setAttribute("aria-multiselectable","true");else menu.removeAttribute("aria-multiselectable");
    if(modeChanged||isDisabled()&&shown)close();
    else if(changed&&shown)draw(shownQuery);
    sync();
  }
  searchChoices.set(select,{sync,setMulti});sync();
}
function initializeSearchChoices(){
  for(const id of ["class-choice","spec","race","trinket1","trinket2","food","potion",
    "diamond","omnium","optimizer-oil-loadout","season-verified-flask",
    "season-verified-special-gem","oil-preparation-main","oil-preparation-off","augmentation",
    "season_enchant_finger1","season_enchant_finger2",
    "env-enchant-weapon","env-enchant-offhand","env-enchant-chest","env-enchant-legs",
    "env-enchant-helm","env-enchant-shoulders","env-enchant-back","env-enchant-boots",
    "env-enchant-waist","env-enchant-hands","env-enchant-wrists","env-enchant-neck",
    "dk_rune_main","dk_rune_off"])
    enhanceSelect($(id));
  for(const row of document.querySelectorAll(".gear-row")){
    const fields=row.dataset.group==="special-rows"?["item_id"]:
      row.dataset.group==="crafted-rows"?["embellishment"]:[];
    for(const key of fields)enhanceSelect(
      row.querySelector('select[data-field="'+key+'"]'));
  }
}

function populateSelect(id, values, labeler) {
  const el=$(id); el.replaceChildren();
  // A single original value can never represent two different choices.
  // Deduplicate exact select values only; distinct SimC effect tokens remain.
  const seen=new Set();
  for(const value of values){
    const key=String(value);
    if(seen.has(key))continue;
    seen.add(key);
    el.appendChild(option(value,labeler(value)));
  }
}
function field(id) {return $(id).value.trim();}
function valueInt(id) {
  const text=field(id);
  if (!/^[0-9]+$/.test(text)) throw Error(id.toUpperCase()+"_POSITIVE_INTEGER_REQUIRED");
  return Number(text);
}
// Only an actual execution option control owns these inputs; historical
// saved v098 scenarios implicitly used 0% / fixed time.

// Lab160: display only. No fetching, worker launch, timer, or guessed progress.
let progressWorkspace160=null;
const progressStates160={PENDING:"대기",PREPARING:"준비 중",PREPARED:"준비 완료",ACTIVE:"계산 중",LAUNCHING:"실행 확인 중",PAUSED:"일시 중지",HELD:"확인 필요",EXCLUDED:"제외",UNRESOLVED:"원본 확인 필요",COMPLETE:"완료"};
function executionFacts160(controls,scope="요청"){
  if(!controls||typeof controls!=="object")return [[scope+" 실행 설정","확인 필요"]];
  const p=controls.report_options,group=controls.research_profileset_group_size;
  const mode=!p?"SimC 기본값":p.report_details===false&&p.collect_action_sequence===false?"경량":p.report_details===true&&p.collect_action_sequence===false?"상세":p.report_details===true&&p.collect_action_sequence===true?"상세 + 행동 순서":"확인 필요";
  return [[scope+" 탐색 방식",controls.research_cubic24===true?"Cubic64":"기존 적응형"],[scope+" 보고서",mode],[scope+" 묶음 실행",Number.isInteger(group)&&group>=2?"최대 "+group+"개":"미사용"],...(Number.isInteger(controls.research_parallel_workers)?[[scope+" CPU 작업자(논리 코어 수)",controls.research_parallel_workers+"개"]]:[])];
}
function progressAvailable160(){return Boolean(progressWorkspace160?.visible);}
function replaceProgressOwner160(owner,id){if(progressWorkspace160?.owner===owner&&progressWorkspace160.id!==id){progressWorkspace160=null;renderProgressWorkspace160();refreshResultNavigation();}}
function focusProgress160(owner,id,controls=null){
  progressWorkspace160={owner,id,visible:true,controls,headline:"실행 시작 확인 중",active:true};
  refreshResultNavigation();switchView("results");
}
function updateProgress160(owner,id,model){
  if(!progressWorkspace160||progressWorkspace160.owner!==owner||progressWorkspace160.id!==id)return;
  progressWorkspace160={...progressWorkspace160,...model};renderProgressWorkspace160();
}
function campaignProgress160(owner,id,snapshot,{planned=null,driving=false,stopping=false,error="",plan=null,observed=false}={}){
  if(!progressWorkspace160||progressWorkspace160.owner!==owner||progressWorkspace160.id!==id)return;
  const counts=snapshot?.counts,current=snapshot?.current;
  const valid=counts&&typeof counts==="object"&&!Array.isArray(counts)&&Object.keys(counts).length&&Object.entries(counts).every(([k,n])=>Object.hasOwn(progressStates160,k)&&Number.isSafeInteger(n)&&n>=0);
  const total=valid?Object.values(counts).reduce((a,b)=>a+b,0):null;
  const known=valid&&Number.isSafeInteger(total)&&(!Number.isSafeInteger(planned)||planned===total);
  const eligible=known?total-(counts.EXCLUDED||0)-(counts.UNRESOLVED||0):null,done=known?(counts.COMPLETE||0):null;
  // A's current status exposes only one ordinal plus aggregate counts. Never invent other row states.
  const native=owner==="a"&&current?.state==="ACTIVE"?current.native_progress:null;
  const exact=native&&Number.isSafeInteger(native.completed_cases)&&Number.isSafeInteger(native.native_attempts)&&Number.isSafeInteger(native.native_budget)&&native.native_budget>0&&native.completed_cases>=0&&native.completed_cases<=native.native_attempts&&native.native_attempts<=native.native_budget;
  const controls=progressWorkspace160.controls;
  const facts=exact&&Number.isInteger(native.research_profileset_group_size)?[["확정 탐색 방식",native.research_cubic24===true?"Cubic64":"기존 적응형"],["확정 묶음 실행","최대 "+native.research_profileset_group_size+"개"],["확정 보고서","경량"]]:executionFacts160(controls);
  if(exact&&Number.isInteger(native.research_parallel_workers))facts.push(["확정 CPU 작업자(논리 코어 수)",native.research_parallel_workers+"개"]);
  const rows=known?Object.entries(counts).map(([k,n])=>({label:progressStates160[k],value:n+"개",state:k})):[];
  // B's plan arrives on an existing status-transition read. Its row states
  // must agree with the current aggregate; otherwise show aggregates only.
  if(owner==="b"&&known&&Array.isArray(plan)&&plan.length&&plan.length===total&&plan.every(r=>Number.isSafeInteger(r.ordinal)&&r.ordinal>0&&Object.hasOwn(progressStates160,r.state))&&new Set(plan.map(r=>r.ordinal)).size===total){
    const byState={};for(const row of plan)byState[row.state]=(byState[row.state]||0)+1;
    if(Object.keys(byState).every(k=>byState[k]===counts[k])&&Object.keys(counts).every(k=>(byState[k]||0)===counts[k])&&(!current||plan.some(r=>r.ordinal===current.ordinal&&r.state===current.state)))
      rows.splice(0,rows.length,...plan.map(r=>({label:"#"+r.ordinal+" · "+(r.evidence?.hero_label||"특성 후보"),value:progressStates160[r.state],state:r.state})));
  }
  const terminal=snapshot&&current===null&&!driving&&!stopping;
  const paused=!driving&&!stopping&&Boolean(snapshot?.paused||current?.state==="PAUSED");
  updateProgress160(owner,id,{visible:!terminal||!observed,active:driving||stopping,paused,headline:stopping?"중단 요청 중":error?"상태 확인 필요":paused?"일시 중지":terminal?"계산 종료":progressStates160[current?.state]||(driving?"실행 확인 중":"상태 확인 중"),
    overall:known&&eligible>0?done+" / "+eligible:null,position:Number.isInteger(current?.ordinal)?"#"+current.ordinal+(known?" / "+total:" "):null,rows,combination:owner==="a"?current?.combination||null:null,
    count:exact?native.completed_cases:null,limit:exact?native.native_budget:null,actualCubic:exact&&native.research_cubic24===true,facts,evidence:exact&&Number.isInteger(native.research_profileset_group_size)?"현재 작업자의 봉인된 실행 방식입니다.":"확인된 요청 기준이며 실제 실행 설정과 구분합니다.",
    stage:error|| (stopping?"현재 실행 단위가 종료되면 중단합니다. 완료된 계산은 보존됩니다.":owner==="b"?"확인된 특성별 상태를 표시합니다.":exact?"검증 완료 후보만 진행에 반영합니다.":"현재 후보의 완료 기록을 확인 중입니다."),
    canStop:!terminal&&!stopping&&Boolean($(owner==="a"?"addon-a-cancel":"addon-b-cancel")&&!$(owner==="a"?"addon-a-cancel":"addon-b-cancel").disabled),canResume:paused&&Boolean($(owner==="a"?"addon-a-run":"addon-b-run")&&!$(owner==="a"?"addon-a-run":"addon-b-run").disabled)});
}
function renderProgressWorkspace160(){
  const panel=$("lab160-progress"),mini=$("lab160-float");if(!panel||!mini)return;
  const m=progressWorkspace160,shown=Boolean(m?.visible&&currentView==="results");
  panel.hidden=!shown;document.body.classList.toggle("lab160-progress-active",shown);document.body.dataset.lab160Owner=shown?m.owner:"";
  document.body.dataset.lab160ResultOwner=m?.owner||"";document.body.dataset.lab160History=String(Boolean(state.viewedSession));
  document.body.dataset.lab194HasRun=String(Boolean(state.session||state.viewedSession||state.running||m?.visible));
  // Existing A rail and ordinary guide own their compact optimizer presentation.
  const floating=Boolean(m?.visible&&m.active&&currentView!=="results"&&!(currentView==="optimizer"&&["a","ordinary"].includes(m.owner)));
  mini.hidden=!floating;
  if(!m?.visible)return;
  const put=(id,v)=>{const e=$(id),t=String(v??"—");if(e&&e.textContent!==t)e.textContent=t;};
  const title=m.owner==="a"?"장신구 · 장식 조합 최적화":m.owner==="b"?"특성 비교":"일반 스탯 최적화";
  const exact=Number.isSafeInteger(m.count)&&Number.isSafeInteger(m.limit)&&m.limit>0&&m.count>=0&&m.count<=m.limit;
  const value=exact?m.count+" / "+m.limit:"—";
  put("lab160-float-title",title+" · "+m.headline);put("lab160-float-count",exact?value+" 후보 완료":m.overall||m.headline);
  if(!shown)return;
  put("lab160-title",m.headline);put("lab160-sub",title+(m.position?" · 현재 "+m.position:""));put("lab160-count",value);put("lab160-overall",m.overall);put("lab160-overall-label",m.owner==="b"?"계산 대상 특성":"계산 대상 조합");$("lab160-overall-wrap").hidden=m.owner==="ordinary";put("lab160-count-label",m.owner==="ordinary"?"완료 후보":"현재 대상 · 완료 후보");put("lab160-stage",m.stage||"실행 상태를 확인 중입니다.");
  const bar=$("lab160-bar");bar.hidden=!exact;if(exact){bar.setAttribute("aria-valuemax",String(m.limit));bar.setAttribute("aria-valuenow",String(m.count));bar.style.setProperty("--filled",100*m.count/m.limit+"%");bar.style.maskImage=m.limit<=64?`repeating-linear-gradient(to right,#000 0, #000 calc(${100/m.limit}% - min(0.8px, ${20/m.limit}%)), transparent calc(${100/m.limit}% - min(0.8px, ${20/m.limit}%)), transparent ${100/m.limit}%)`:"none";}
  const waves=$("lab160-waves"),showWave=exact&&m.actualCubic===true&&m.limit===64&&[0,24,40,56,64].includes(m.count);waves.hidden=!showWave;
  function replaceKey(root,key,build){if(root.dataset.renderKey===key)return;root.dataset.renderKey=key;root.replaceChildren(...build());}
  if(showWave)replaceKey(waves,String(m.count),()=>[[0,24,"초기 탐색"],[24,40,"영역 탐색"],[40,56,"세부 탐색"],[56,64,"정밀 계산"]].map(([a,b,t])=>{const e=designNode("div","lab160-wave");e.dataset.state=m.count>=b?"complete":m.count>=a?"active":"pending";e.append(designNode("strong","",t),document.createTextNode((b-a)+"개 · "+(m.count>=b?"완료":m.count>=a?"현재 단계":"대기")));return e;}));
  $("lab160-stop").hidden=!m.canStop;$("lab160-resume").hidden=!m.canResume;$("lab160-record").hidden=m.owner==="ordinary";
  const rows=m.rows||[];$("lab160-queue").hidden=!rows.length;replaceKey($("lab160-rows"),JSON.stringify(rows),()=>rows.map(r=>{const e=designNode("div","lab160-row");e.dataset.state=r.state;e.append(designNode("span","",r.label),designNode("strong","",r.value));return e;}));
  const combo=m.combination,comboRoot=$("lab160-combination-items");
  const items=[];
  if(m.owner==="a"&&combo&&Array.isArray(combo.trinket_ids)&&Array.isArray(combo.embellishments)){
    for(const id of combo.trinket_ids){
      if(!Number.isSafeInteger(id)||id<=0)continue;
      const entry=state.seasonGear?.choices?.trinket?.find(r=>r.item_id===id);
      items.push({id,label:entry?.official_name_ko||entry?.name_ko||entry?.name||"ItemID "+id});
    }
    const metadata=craftMetadata();
    for(const row of combo.embellishments){
      if(!row||!Number.isSafeInteger(row.item_id)||typeof row.slot!=="string")continue;
      const effect=metadata[row.effect||"inherent_craft_"+row.item_id];
      const label=effect?.official_name_ko||effect?.name||row.effect||"고유 장식";
      items.push({id:effect?.material_item_id||row.item_id,label:label+" · "+(slotNames[row.slot]||row.slot)});
    }
  }
  if(comboRoot){$("lab160-current-combination").hidden=!items.length;replaceKey(comboRoot,JSON.stringify(items),()=>items.map(item=>{const e=designNode("div","lab160-combination-item");e.append(designEquipmentIcon(item.id),designNode("span","",item.label));return e;}));}
  const facts=m.facts||executionFacts160(m.controls);replaceKey($("lab160-facts"),JSON.stringify(facts),()=>facts.flatMap(([k,v])=>[designNode("dt","",k),designNode("dd","",v)]));put("lab160-evidence",m.evidence||"계산 요청 기준입니다. 확정 실행 기록과 구분합니다.");
}
function bindProgressWorkspace160(){
  $("lab160-back")?.addEventListener("click",()=>switchView(progressWorkspace160?.owner==="b"?"addon-b":"optimizer"));
  $("lab160-float-open")?.addEventListener("click",()=>switchView("results"));
  $("lab160-record")?.addEventListener("click",()=>switchView("history"));
  for(const [id,ordinary,a,b] of [["lab160-stop","cancel-btn","addon-a-cancel","addon-b-cancel"],["lab160-resume","resume-btn","addon-a-run","addon-b-run"]])$(id)?.addEventListener("click",()=>{const owner=progressWorkspace160?.owner;if(!progressWorkspace160?.visible||owner==="ordinary"&&progressWorkspace160.id!==state.session)return;const button=$(owner==="ordinary"?ordinary:owner==="a"?a:b);if(button&&!button.disabled)button.click();});
}

function parallelRevisionAvailable(){
  const revision=$("revision")?.value?.trim();
  return state.parallelContract==="native_result_validated_v2"&&/^[a-fA-F0-9]{40}$/.test(revision||"");
}
function parallelSupportedWorkers(){
  const declared=state.parallelSupportedWorkers;
  return Array.isArray(declared)?[2,3,4,8,16].filter(n=>declared.includes(n)):[2,3,4];
}
// Display-only heuristic: leave logical capacity for other work, prefer
// observed physical capacity when available. Never change the saved choice.
function suggestedParallelWorkers(cap,physical){
  if(!Number.isSafeInteger(cap)||cap<2)return null;
  const ceiling=Math.max(1,Math.min(cap-1,
    Number.isSafeInteger(physical)&&physical>=1&&physical<=cap?physical:Math.floor(cap/2)));
  return Math.max(1,...parallelSupportedWorkers().filter(n=>n<=ceiling));
}
// Lab191: visible controls share the existing exact request fields.
function executionSettingsConflict191(){
  const mode=$("execution-report-mode"), group=$("execution-profileset-size"), method=$("execution-search-method"), workers=$("execution-parallel-workers");
  if(Number(group.value)>0&&mode.value!=="lean")return "묶음 실행은 경량 보고서에서 사용할 수 있습니다. 보고서 또는 탐색 방식을 변경하세요.";
  if(method.value==="cubic24"&&Number(group.value)<24)return "Cubic64는 최대 24개 이상의 묶음이 필요합니다.";
  if(method.value==="cubic24"&&workers.value!=="1"&&(!parallelRevisionAvailable()||!parallelSupportedWorkers().includes(Number(workers.value))||Number(workers.value)>(state.parallelCpuCapacity||1)))return "선택한 CPU 작업자를 현재 환경에서 사용할 수 없습니다. 가용 작업자를 직접 선택하세요.";
  return "";
}
function syncParallelRevisionAvailability(){
  const workers=$("execution-parallel-workers");if(!workers)return;
  const cap=Number.isInteger(state.parallelCpuCapacity)?state.parallelCpuCapacity:1;
  const supported=parallelRevisionAvailable(), cubic=$("execution-search-method").value==="cubic24";
  for(const option of workers.options){const n=Number(option.value);option.disabled=n!==1&&(!supported||!parallelSupportedWorkers().includes(n)||n>cap);}
  for(const btn of $("execution-worker-choices").querySelectorAll("button")){
    const n=Number(btn.dataset.executionWorker),effective=cubic?Number(workers.value):1;
    btn.disabled=!cubic||(n!==1&&(!supported||!parallelSupportedWorkers().includes(n)||n>cap));
    btn.setAttribute("aria-pressed",String(n===effective));
  }
  const physical=state.parallelCpuTopology?.available_physical;
  const coreText=Number.isInteger(physical)&&physical>=1&&physical<=cap?" · 가용 물리 코어 "+physical+"개":" · 물리 코어 미확인";
  const recommendation=cubic&&supported?suggestedParallelWorkers(cap,physical):null;
  const capacityNote=$("execution-parallel-capacity");
  capacityNote.textContent=!cubic?"개별/기존 적응형: 단일 작업자 적용"+(workers.value!=="1"?" · Cubic64 선택값 "+workers.value+"개 유지":""):
    "가용 논리 코어 "+cap+"개"+coreText+(supported?"":" · 전체 SimC revision 필요 · 1개(단일) 선택 가능")+
    (recommendation!==null?" · 여유 우선 제안 "+recommendation+"개(추정)":"");
  capacityNote.title=recommendation===null?"":"가용 논리 코어보다 적고, 확인된 물리 코어 이하인 지원 작업자 수를 제안합니다. 물리 코어 미확인 시 논리 코어의 절반을 기준으로 합니다. 실제 CPU 사용률이나 최단 실행시간을 보장하지 않으며 선택값은 자동 변경하지 않습니다.";
  const problem=executionSettingsConflict191();$("execution-setting-conflict").hidden=!problem;$("execution-setting-conflict-text").textContent=problem;
  $("execution-use-lean").hidden=!(Number($("execution-profileset-size").value)>0&&$("execution-report-mode").value!=="lean");
}
function syncJointFlaskHelp(){
  const help=$("joint-flask-help");
  if(help)help.hidden=$("joint-flask-auto")?.value!=="auto"||
    ($("execution-report-mode")?.value==="lean"&&$("execution-search-method")?.value==="cubic24"&&
      Number($("execution-profileset-size")?.value)>=24);
}
function syncExecutionReviewControls(){
  const mode=$("execution-report-mode"),group=$("execution-profileset-size"),method=$("execution-search-method"),choice=$("execution-method-choice");
  if(!mode||!group||!choice)return;
  const value=method.value+":"+group.value;
  choice.querySelectorAll("option[data-restored]").forEach(o=>o.remove());
  if(!Array.from(choice.options).some(o=>o.value===value)){
    const o=document.createElement("option");o.value=value;o.dataset.restored="true";
    o.textContent=(method.value==="cubic24"?"Cubic64":"기존 적응형")+" · 묶음 "+group.value+"개 (저장값)";choice.append(o);
  }
  choice.value=value;
  $("execution-method-note").textContent=method.value==="cubic24"?"64후보 · 24/16/16/8개씩 평가":Number(group.value)>0?"독립 후보만 묶어 계산":"기존 적응형 탐색";
  syncParallelRevisionAvailability();
  syncJointFlaskHelp();
}
function bindExecutionSettings191(){
  $("execution-method-choice").addEventListener("change",e=>{
    const [method,size]=e.target.value.split(":");const group=$("execution-profileset-size");
    if(!Array.from(group.options).some(o=>o.value===size))return;
    group.value=size;$("execution-search-method").value=method;
    group.dispatchEvent(new Event("change",{bubbles:true}));
  });
  $("execution-worker-choices").addEventListener("click",e=>{
    const button=e.target.closest("button[data-execution-worker]");if(!button||button.disabled)return;
    $("execution-parallel-workers").value=button.dataset.executionWorker;
    $("execution-parallel-workers").dispatchEvent(new Event("change",{bubbles:true}));
  });
  $("execution-use-lean").addEventListener("click",()=>{
    $("execution-report-mode").value="lean";$("execution-report-mode").dispatchEvent(new Event("change",{bubbles:true}));
  });
}
function readExecutionReviewControls(){
  const mode=$("execution-report-mode"),group=$("execution-profileset-size");
  if(!mode||!group)return {};
  const conflict=executionSettingsConflict191();if(conflict)throw Object.assign(Error(conflict),{localInputCode:"EXECUTION_SETTINGS_CONFLICT"});
  const pairs={lean:{report_details:false,collect_action_sequence:false},
    details:{report_details:true,collect_action_sequence:false},
    full:{report_details:true,collect_action_sequence:true}};
  if(mode.value==="legacy")return {};
  if(!Object.hasOwn(pairs,mode.value))throw Error("EXECUTION_REPORT_MODE_INVALID");
  const out={report_options:pairs[mode.value]};
  if(mode.value==="lean"&&group.value!=="0"){
    const size=Number(group.value);
    if(!Number.isInteger(size)||size<2||size>64)throw Error("EXECUTION_PROFILESET_SIZE_INVALID");
    out.research_profileset_group_size=size;
  }
  const method=$("execution-search-method");
  if(method?.value==="cubic24"){
    if(!out.research_profileset_group_size||out.research_profileset_group_size<24)throw Error("EXECUTION_CUBIC24_REQUIRES_LEAN_GROUP24");
    out.research_cubic24=true;
    const workers=$("execution-parallel-workers");
    if(workers&&workers.value!=="1"){
      if(!parallelRevisionAvailable())throw Object.assign(
        Error("병렬 실행에는 전체 SimC revision 정보가 필요합니다. CPU 작업자(논리 코어 수)를 1개(단일)로 변경할 수 있습니다."),
        {localInputCode:"PARALLEL_FULL_SIMC_REVISION_REQUIRED"});
      const n=Number(workers.value);
      if(!parallelSupportedWorkers().includes(n)||n>(state.parallelCpuCapacity||1))throw Error("LAB178_LOCAL_CPU_BUDGET_UNAVAILABLE");
      out.research_parallel_workers=n;
    }
  }
  return out;
}
function setExecutionReviewControls(source){
  const mode=$("execution-report-mode"),group=$("execution-profileset-size");
  if(!mode||!group)return;
  const p=source?.report_options,size=source?.research_profileset_group_size;
  mode.value=p?.report_details===false&&p?.collect_action_sequence===false?"lean":
    p?.report_details===true&&p?.collect_action_sequence===false?"details":
    p?.report_details===true&&p?.collect_action_sequence===true?"full":"legacy";
  group.querySelectorAll("option[data-restored]").forEach(o=>o.remove());
  if(mode.value==="lean"&&Number.isInteger(size)&&size>=2&&size<=64){
    if(!Array.from(group.options).some(o=>o.value===String(size))){
      const o=document.createElement("option");
      o.value=String(size);o.textContent="사용 (최대 "+size+"개)";o.dataset.restored="true";group.append(o);
    }
    group.value=String(size);
  }else group.value="0";
  const method=$("execution-search-method");
  if(method)method.value=source?.research_cubic24===true?"cubic24":"legacy";
  const workers=$("execution-parallel-workers");
  if(workers)workers.value=[2,3,4,8,16].includes(source?.research_parallel_workers)?String(source.research_parallel_workers):"1";
  syncExecutionReviewControls();
}
function readCombatExecutionControls(){
  const variation=$("combat-variation"),fixed=$("combat-fixed-time");
  const out={};
  if(variation){
    const raw=String(variation.value).trim(),v=Number(raw);
    if(!raw||!Number.isFinite(v)||v<0||v>100)throw Error("COMBAT_VARIATION_INVALID");
    out.vary_combat_length_pct=v;
  }
  if(fixed){
    if(!["0","1"].includes(String(fixed.value)))throw Error("COMBAT_FIXED_TIME_INVALID");
    out.fixed_time=String(fixed.value)==="1";
  }
  return out;
}
function setCombatExecutionControls(source,defaultVariation){
  const variation=$("combat-variation"),fixed=$("combat-fixed-time");
  if(variation)variation.value=String(source?.vary_combat_length_pct??defaultVariation);
  if(fixed)fixed.value=source?.fixed_time===false?"0":"1";
}
// Import ONLY a single character's identity/talents. Never read worn gear,
// gear_* totals, socket/rating values, APL, trinkets or consumable settings.
// Parsing happens entirely in this browser; no upload, persistence or Native.
function parseSimcCharacter(source) {
  if(typeof source!=="string"||!source.trim()||source.length>250000)
    throw Error("SimC 프로필 텍스트는 1~250,000자여야 합니다.");
  const classes=new Set(state.defaults.map(x=>x.class));
  const actors=[];
  const info={};
  for(const raw of source.split(/\r?\n/)) {
    const line=raw.trim();
    if(!line||line.startsWith("#"))continue;
    const matched=/^([a-z_]+)\s*=\s*(.*)$/i.exec(line);
    if(!matched)continue;
    const name=matched[1].toLowerCase(),value=matched[2].trim();
    if(classes.has(name))actors.push(name);
    if(["spec","race","talents"].includes(name)) {
      if(Object.hasOwn(info,name))throw Error("SimC 프로필에 중복된 "+name+" 항목이 있습니다.");
      info[name]=value;
    }
    if(name==="copy")throw Error("여러 캐릭터/복제 프로필은 가져올 수 없습니다.");
  }
  if(actors.length!==1||!info.spec)
    throw Error("한 캐릭터의 직업·전문화가 필요합니다.");
  const race=(info.race||"").toLowerCase(),spec=info.spec.toLowerCase();
  if((race&&!/^[a-z_]{2,40}$/.test(race))||
     !/^[a-z_]{2,60}$/.test(spec)||
     (info.talents&&!/^[A-Za-z0-9+/_=-]{10,2048}$/.test(info.talents)))
    throw Error("SimC 종족·전문화·특성 코드 형식이 올바르지 않습니다.");
  const key=actors[0]+"/"+spec;
  const matched=state.defaults.find(x=>x.class+"/"+x.spec===key);
  if(!matched)throw Error("아직 지원하지 않는 전문화: "+key);
  return {key,race,talents:info.talents||"",defaults:matched};
}
function looksLikeSimcProfile193(value){return /^\s*(?:[a-z_][a-z_0-9]*)\s*=/mi.test(value)&&!(/^[A-Za-z0-9+/_=-]{10,2048}$/.test(value.trim()));}
function talentPasteStatus193(text,error=false){const status=$("talent-paste-status");status.textContent=text;status.hidden=!text;status.dataset.error=String(error);}
let talentImportPending193=false;
async function importSimcCharacter(source){
  const parsed=parseSimcCharacter(source);
  const identityChanged=field("spec")!==parsed.key;
  let defaultOilChosen=false;
  if(identityChanged) {
    $("class-choice").value=parsed.defaults.class;
    populateSpecializationsForClass(parsed.defaults.class,parsed.key);
    // Import changes character identity, not independent scenario intent.
    defaultOilChosen=fillDefault(parsed.defaults,{preserveScenario:true});
  }
  if(parsed.race)setRaceSelection(parsed.race);
  $("talents").value=parsed.talents;
  if(identityChanged)await refreshCharacterConsumables(defaultOilChosen);
  updateBudgetPreview();
  drawClassSpecTiles();
  showCharacterDefaultHint();
  talentPasteStatus193("프로필 인식 완료 · 직업·전문화·종족·특성만 적용"+(parsed.talents?"":" · 기본 특성 사용"));
}

async function applyTalentProfile193(readSource){
  if(talentImportPending193||state.busy||state.running){talentPasteStatus193("작업이 끝난 후 프로필을 적용하세요.",true);return;}
  talentImportPending193=true;
  try{await withBusy(async()=>importSimcCharacter(await readSource()),null,{propagate:true});}
  catch(e){talentPasteStatus193(e.message,true);}
  finally{talentImportPending193=false;}
}
async function recognizeTalentProfile193(){
  const source=$("talents").value;
  if(!looksLikeSimcProfile193(source)||talentImportPending193)return;
  await applyTalentProfile193(()=>source);
}
async function importTalentFile193(file){
  if(!file)return;
  await applyTalentProfile193(()=>{
    if(file.size>250000)throw Error("SimC 프로필 파일은 250KB 이하여야 합니다.");
    return file.text();
  });
}
function validateTalentProfile193(){
  if(talentImportPending193||looksLikeSimcProfile193($("talents").value))throw Object.assign(Error("특성 입력란의 SimC 프로필을 먼저 확인하세요."),{localInputCode:"TALENT_PROFILE_UNRESOLVED"});
}
function bindTalentProfile193(){
  const node=$("talents");
  node.addEventListener("input",()=>talentPasteStatus193(""));
  node.addEventListener("paste",e=>{const value=e.clipboardData?.getData("text/plain");if(!value||!looksLikeSimcProfile193(value))return;e.preventDefault();if(talentImportPending193||state.busy||state.running){talentPasteStatus193("현재 작업이 끝난 뒤 다시 붙여넣으세요.",true);return;}node.value=value;void recognizeTalentProfile193();});
  node.addEventListener("change",()=>void recognizeTalentProfile193());
  const file=$("simc-import-file"),button=$("simc-import-btn");
  button.addEventListener("click",()=>{if(!talentImportPending193&&!state.busy&&!state.running)file.click();});
  file.addEventListener("change",()=>{const selected=file.files?.[0];file.value="";return importTalentFile193(selected);});
}
// The only user-selectable non-crafted equipment is seasonal trinkets and
// optional special-effect gear. General plain equipment stays internal.
function seasonChoice(group,id) {
  return !!state.seasonGear?.choices?.[group]?.some(x=>x.item_id===Number(id)&&
    equipmentSpecCompatible(x,group,field("spec")));
}
function setTrinketSelection(fieldId,itemId,restored=false) {
  const node=$(fieldId),value=String(itemId??"");
  // Remove historical-only choices when switching specializations.
  for(const opt of Array.from(node.options))
    if(opt.dataset.historic==="true")opt.remove();
  if(seasonChoice("trinket",value)) {
    node.value=value;
    refreshEquipmentSelectionUI();
    return;
  }
  // Show an earlier session's exact identity without silently substituting
  // another trinket. A NEW plan will require an eligible current-season pair.
  if(restored&&/^[0-9]+$/.test(value)) {
    const old=option(value,"이전 세션 장신구 #"+value+" · 새 계획은 재선택");
    old.dataset.historic="true";
    node.appendChild(old);
    node.value=value;
    refreshEquipmentSelectionUI();
    return;
  }
  node.value="";
  refreshEquipmentSelectionUI();
}

function showMenuPresentationCoverage(coverage,message="표시 자료 확인 전"){
  const valid=coverage?.schema==="v1042_observed_menu_presentation_v1"&&
    ["icons","names","effects","gear_previews"].every(key=>{
      const row=coverage[key];
      return Number.isSafeInteger(row?.requested)&&row.requested>=0&&
        Number.isSafeInteger(row.available)&&row.available>=0&&row.available<=row.requested;
    });
  if(!valid){
    renderSettingsStatusFacts("season-presentation-status-facts","pending",message,[],
      "계산 환경과 별도로 아이콘·한국어·효과 설명을 확인합니다.");
    if(typeof designSyncMediaDetails==="function")designSyncMediaDetails();
    return false;
  }
  const rows=[["icons","아이콘 URL"],["names","한국어 명칭"],
    ["effects","한국어 효과 설명"],["gear_previews","장비 상세 정보"]];
  const items=rows.map(([key,label])=>{
    const {requested,available}=coverage[key],missing=requested-available;
    return {label,value:requested?available+"/"+requested+" · 보류 "+missing:"해당 목록 없음",
      tone:missing?"pending":"ok"};
  });
  const complete=coverage.choice_scope_observed===true&&coverage.icons.requested>0&&
    coverage.media_status==="COMPLETE"&&
    rows.every(([key])=>coverage[key].available===coverage[key].requested);
  const reason=({CREDENTIALS_NOT_CONFIGURED:"공식 API 인증정보 미확인",
    MEDIA_PROVIDER_UNAVAILABLE:"공식 미디어 제공처 연결 실패",
    PARTIAL:"일부 미디어 원본 미확보",MEDIA_SOURCE_SIZE_OUT_OF_SCOPE:"조회 범위 초과"})[coverage.media_provider_status]||"";
  if(!coverage.choice_scope_observed)
    items.push({label:"표시 대상 목록",value:"일부 원본 확인 보류",tone:"pending"});
  renderSettingsStatusFacts("season-presentation-status-facts",complete?"ok":"pending",
    complete?"확인된 선택 목록의 표시 자료 확보 완료":"사용자용 표시 자료 일부 보류",
    items,[reason,"아이콘 URL 확보는 실제 브라우저 이미지 표시와 구분합니다. 전체 선택지 검증 및 품질 확인은 별도이며 DPS 계산을 차단하지 않습니다."].filter(Boolean).join(" · "));
  if(typeof designSyncMediaDetails==="function")designSyncMediaDetails();
  return complete;
}
async function refreshOfficialEquipmentIcons(gear,{completeWorklist=false}={}){
  const legalIds=new Set([
    ...(gear?.choices?.trinket||[]),
    ...(gear?.choices?.special_effect_gear_candidate||[])
  ].map(x=>x.item_id));
  const targetLevel=String(field("ilevel"));
  const scope=gear?.source_scope==="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"&&
    /^[0-9]+(?:\.[0-9]+){3}$/.test(gear.season_build||"")&&
    /^[a-f0-9]{64}$/.test(gear.installed_manifest_sha256||"")?
    gear.season_build+":"+gear.installed_manifest_sha256+":"+targetLevel+
    ":"+[...legalIds].sort((a,b)=>a-b).join(","):"";
  if(!scope) {
    state.equipmentIconEpoch++;
    state.equipmentIconScope="";
    state.equipmentDisplayBuild="";
    state.choiceLinkedDetails.clear();
    state.equipmentIconUrls.clear();
    showMenuPresentationCoverage(null);
    state.choicePlayableIcons={class:{},spec:{}};
    state.choiceItemDetails.clear();state.choiceItemNames.clear();state.choiceEffectStatus.clear();
    syncSearchChoices();
    return;
  }
  if(scope===state.equipmentIconScope&&!completeWorklist)return;
  showMenuPresentationCoverage(null,"사용자용 표시 자료 확인 중…");
  const epoch=++state.equipmentIconEpoch;
  // Linked effect text is scoped to the exact installed source, not just
  // the material ID. Never carry it across distinct same-build installs.
  state.choiceLinkedDetails.clear();
  state.equipmentIconScope=scope;
  if(state.equipmentDisplayBuild!==gear.season_build){
    state.equipmentDisplayBuild=gear.season_build;
    state.equipmentIconUrls.clear();
    state.choicePlayableIcons={class:{},spec:{}};
    state.choiceItemDetails.clear();state.choiceItemNames.clear();state.choiceEffectStatus.clear();
    syncSearchChoices();
  }
  const params=new URLSearchParams({
    game_build:gear.season_build,
    target_ilevel:targetLevel,
    installed_manifest_sha256:gear.installed_manifest_sha256,
    include_choices:"true"
  });
  if(completeWorklist)params.set("complete_worklist","true");
  try{
    const data=await api("/api/v1/season-item-icons?"+params.toString());
    if(state.equipmentIconEpoch!==epoch||state.equipmentIconScope!==scope||
       state.seasonGear?.installed_manifest_sha256!==gear.installed_manifest_sha256||
       state.seasonGear?.season_build!==gear.season_build||
       String(field("ilevel"))!==targetLevel)return;
    if(data?.schema!=="v665_official_blizzard_item_media_icons_v1"||
       !["COMPLETE","PARTIAL","CREDENTIALS_NOT_CONFIGURED",
         "MEDIA_PROVIDER_UNAVAILABLE"].includes(data.status)||
       !data.icons||typeof data.icons!=="object"){
      state.equipmentIconScope="";
      showMenuPresentationCoverage(null,"표시 자료 조회 보류");
      return;
    }
    const coverage=data.presentation_coverage;
    const scopedCoverage=coverage?.game_build===gear.season_build&&
      coverage.installed_manifest_sha256===gear.installed_manifest_sha256&&
      String(coverage.target_ilevel)===targetLevel?coverage:null;
    // Retry only on a later explicit rebind, not a polling loop.
    if(data.status!=="COMPLETE"||
       Object.keys(data.names_ko||{}).length<legalIds.size)
      state.equipmentIconScope="";
    for(const [raw,src] of Object.entries(data.icons)){
      const id=Number(raw);
      if(Number.isSafeInteger(id)&&legalIds.has(id)&&typeof src==="string"&&
         /^https:\/\/render\.worldofwarcraft\.com\/[a-z]{2}\/icons\/(?:18|36|56|64|128)\/[a-z0-9_/-]+\.(?:jpg|png|webp)$/.test(src))
        state.equipmentIconUrls.set(id,src);
    }
    const safeIcon=src=>typeof src==="string"&&
      /^https:\/\/render\.worldofwarcraft\.com\/[a-z]{2}\/icons\/(?:18|36|56|64|128)\/[a-z0-9_/-]+\.(?:jpg|png|webp)$/.test(src);
    for(const [raw,src] of Object.entries(data.choice_icons||{})){
      const id=Number(raw);
      if(Number.isSafeInteger(id)&&id>0&&id<=999999999&&safeIcon(src))
        state.equipmentIconUrls.set(id,src);
    }
    for(const [raw,name] of Object.entries(data.choice_names_ko||{})){
      const id=Number(raw);
      if(Number.isSafeInteger(id)&&id>0&&typeof name==="string"&&
         name.trim()===name&&name.length>0&&name.length<=200)
        state.choiceItemNames.set(id,name);
    }
    const materialIds=new Set(Object.values(gear.embellishments||{}).map(r=>r.material_item_id));
    for(const [raw,detail] of Object.entries(data.choice_linked_effect_details||{})){
      const id=Number(raw);
      if(materialIds.has(id)&&typeof detail==="string"&&detail.length<=600&&cleanChoiceEffect(detail))
        state.choiceLinkedDetails.set(id,detail);
    }
    for(const [raw,status] of Object.entries(data.choice_effect_status||{})){
      const id=Number(raw);
      if(Number.isSafeInteger(id)&&id>0&&choiceEffectStatuses.has(status)&&
         !(state.choiceEffectStatus.get(id)==="KOREAN_TEXT_AVAILABLE"&&
           status!=="KOREAN_TEXT_AVAILABLE"))
        state.choiceEffectStatus.set(id,status);
    }
    for(const [raw,detail] of Object.entries(data.choice_details||{})){
      const id=Number(raw);
      if(Number.isSafeInteger(id)&&id>0&&typeof detail==="string"&&detail.trim()&&detail.length<=1200)
        state.choiceItemDetails.set(id,detail);
    }
    for(const [kind,keys] of [["class",new Set(state.defaults.map(x=>x.class))],
                              ["spec",new Set(state.defaults.map(x=>x.class+"/"+x.spec))]]){
      for(const [token,src] of Object.entries(data.playable_icons?.[kind]||{}))
        if(keys.has(token)&&safeIcon(src))state.choicePlayableIcons[kind][token]=src;
    }
    // Apply only names for the exact same displayed gear ItemIDs. Do not
    // rebuild selectors, clear selected slots, or invalidate installed T.
    const names=data.names_ko||{};
    for(const [raw,preview] of Object.entries(data.item_previews||{})){
      const id=Number(raw);
      if(legalIds.has(id))rememberEquipmentPreview(gear.season_build,id,preview);
    }
    let namesChanged=false;
    for(const role of ["trinket","special_effect_gear_candidate"]){
      for(const item of state.seasonGear?.choices?.[role]||[]){
        const name=names[String(item.item_id)];
        if(legalIds.has(item.item_id)&&typeof name==="string"&&
           name.trim()===name&&name.length>0&&name.length<=200&&item.name_ko!==name){
          item.name_ko=name;namesChanged=true;
        }
      }
    }
    const selectors=[$("trinket1"),$("trinket2"),
      ...[...$("special-rows").querySelectorAll('select[data-field="item_id"]')]];
    for(const select of selectors){
      if(!select)continue;
      for(const option of select.options){
        const id=Number(option.value),name=names[String(id)];
        if(legalIds.has(id)&&typeof name==="string"&&
           name.trim()===name&&name.length>0&&name.length<=200)
          option.textContent=name;
      }
    }
    if(namesChanged)equipmentChoicesByCatalog.delete(state.seasonGear);
    syncSearchChoices();
    drawInlineEquipment();
    if(currentView==="history"&&designUi.ready&&designUi.hydrated)designRenderHistory();
    showMenuPresentationCoverage(scopedCoverage,"표시 자료 확인 범위 미보고");
    return scopedCoverage;
  }catch{
    if(state.equipmentIconEpoch===epoch){
      state.equipmentIconScope="";
      showMenuPresentationCoverage(null,"표시 자료 조회 실패 · 기존 자료 유지");
    }
    // Optional presentation never blocks selection or simulation.
  }
}

async function refreshExistingSeasonTrinkets(gear,level,refreshEmbellishments=true,force=false,deferMedia=false) {
  // An explicit equipment update or current environment preparation only;
  // merely opening a historical result remains read-only.
  if(!gear||gear.source_scope!=="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"||
     gear.choiceRefreshInFlight)return;
  // Reuse the existing exact-scope source compiler and its sealed cache.
  // An explicit retry must not be suppressed by previous partial coverage.
  const needsEmb=refreshEmbellishments&&(!gear.embellishments||gear.embellishments_source_pending);
  if(!force&&!needsEmb&&!gear.special_source_refresh_pending&&
       ["SUPPLEMENTARY_SOURCE_OBSERVED","SUPPLEMENTARY_SOURCE_PARTIAL"]
       .includes(gear.trinket_source_refresh)&&
       gear.loot_spec_source_status==="TRINKET_LOOT_SPEC_SOURCE_OBSERVED")return;
  gear.choiceRefreshInFlight=true;
  try{
    const params=new URLSearchParams({game_build:gear.season_build,
      target_ilevel:String(level),installed_manifest_sha256:gear.installed_manifest_sha256,
      refresh_embellishments:String(Boolean(needsEmb))});
    const data=await api("/api/v1/season-gear/refresh?"+params.toString(),
      {method:"POST",payload:{}});
    if(state.seasonGear!==gear||Number(field("ilevel"))!==level||
       state.seasonGearTargetIlevel!==level||
       data?.schema!=="season_selectable_gear_refresh_v1"||
       data.season_build!==gear.season_build||
       data.target_ilevel!==level||
       data.installed_manifest_sha256!==gear.installed_manifest_sha256||
       data.source_catalog_manifest_sha256!==gear.source_catalog_manifest_sha256||
       data.native_calls_now!==0||data.budget_rebuilt!==false)return;
    if(data.embellishments&&typeof data.embellishments==="object"&&
       !Array.isArray(data.embellishments)&&
       ["EMBELLISHMENT_ATTACHMENT_READY","EMBELLISHMENT_ATTACHMENT_REUSED",
        "EMBELLISHMENT_INSTALLED_OPTIONS_REUSED"].includes(data.embellishment_source_status)){
      gear.embellishments=data.embellishments;
      gear.embellishments_source_pending=false;
      refreshCraftChoices();
    }
    if(data.status!=="SEASON_TRINKET_SOURCE_REFRESHED"){
      gear.special_source_refresh_pending=true;
      return data;
    }
    gear.special_source_refresh_pending=typeof data.equipment_source_retry_pending==="boolean"
      ?data.equipment_source_retry_pending:
      data.bonus_effect_overlay_pending===true||
      (data.bonus_effect_source_status!==undefined&&
       data.bonus_effect_source_status!=="POTENTIAL_BONUS_EFFECT_LINKS_OBSERVED")||
      (data.special_generation_verified===false&&data.new_special_pending_count>0);
    const ids=new Set(Object.values(gear.choices).flat().map(x=>x.item_id));
    // A restored GET may already contain a refreshed ID. The exact scoped
    // POST can correct its public compatibility metadata without replacing
    // physical identity, selected options, or the installed numeric budget.
    const existing=new Map(),corrections=new Map();
    for(const group of ["trinket","special_effect_gear_candidate"])
      existing.set(group,new Map((gear.choices[group]||[]).map(x=>[x.item_id,x])));
    const reconcileCompatibility=(group,item)=>{
      const prior=existing.get(group).get(item.item_id);
      if(!prior||prior.inventory_type!==item.inventory_type||
         prior.class_id!==item.class_id||prior.subclass_id!==item.subclass_id||
         !Array.isArray(item.compatible_dps_specs)||
         !Object.prototype.hasOwnProperty.call(item,"source_primary_codes"))return;
      const next={compatible_dps_specs:item.compatible_dps_specs,
        primary_source_observed:item.primary_source_observed,
        source_primary_codes:item.source_primary_codes,
        source_allowed_class_mask:item.source_allowed_class_mask};
      if(group==="special_effect_gear_candidate"&&data.special_generation_verified===true&&
         prior.required_options==null&&item.season_list_basis==="SEALED_CONTEXT_FREE_EFFECT_OPTION"&&
         item.required_options&&Object.keys(item.required_options).length===1&&
         typeof item.required_options.bonus_id==="string"&&/^[1-9][0-9]{0,9}$/.test(item.required_options.bonus_id)){
        next.required_options={bonus_id:item.required_options.bonus_id};
        next.season_list_basis=item.season_list_basis;
      }
      if(group==="special_effect_gear_candidate"&&
         (prior.inherent_crafted_input||item.inherent_crafted_input))
        next.inherent_crafted_input=item.inherent_crafted_input??null;
      if(group==="special_effect_gear_candidate"&&(prior.crafted_set_input||item.crafted_set_input))
        next.crafted_set_input=item.crafted_set_input??null;
      if(Object.entries(next).every(([k,v])=>JSON.stringify(prior[k])===JSON.stringify(v)))return;
      if(!corrections.has(group))corrections.set(group,new Map());
      corrections.get(group).set(item.item_id,{...prior,...next});
    };
    const added=[];
    for(const item of data.new_trinkets||[]){
      if(!Number.isSafeInteger(item.item_id)||item.item_id<=0||
         item.inventory_type!==12||
         typeof item.name!=="string"||!item.name)continue;
      if(ids.has(item.item_id)){
        reconcileCompatibility("trinket",item);continue;
      }
      ids.add(item.item_id);added.push(item);
    }
    const specialAdded=[];
    for(const item of data.new_special_items||[]){
      if(!Number.isSafeInteger(item.item_id)||item.item_id<=0||
         !Number.isSafeInteger(item.inventory_type)||item.inventory_type===12||
         typeof item.name!=="string"||!item.name)continue;
      if(ids.has(item.item_id)){
        reconcileCompatibility("special_effect_gear_candidate",item);continue;
      }
      ids.add(item.item_id);specialAdded.push(item);
    }
    for(const [group,rows] of corrections)
      gear.choices[group]=gear.choices[group].map(x=>rows.get(x.item_id)||x);
    if(data.special_generation_verified===true&&Array.isArray(data.inherent_variable_craft_items)){
      const proofs=new Map(data.inherent_variable_craft_items.map(x=>[x.item_id,x]));
      gear.choices.selectable_stat_craft=(gear.choices.selectable_stat_craft||[]).map(prior=>{
        const item=proofs.get(prior.item_id);
        if(!item||!["class_id","subclass_id","inventory_type"].every(k=>prior[k]===item[k])||
           item.inherent_crafted_input?.basis!=="SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL")return prior;
        return {...prior,inherent_crafted_input:item.inherent_crafted_input};
      });
      refreshCraftChoices();
    }
    gear.trinket_source_refresh=data.supplementary_delve_status;
    gear.loot_spec_source_status=data.loot_spec_source_status;
    const rolesChanged=mergeTrinketRoleMetadata(
      [...(gear.choices.trinket||[]),...added],data.trinket_loot_spec_metadata);
    let acquisitionChanged=false;
    const acquisition=data.equipment_acquisition_categories;
    if(acquisition&&typeof acquisition==="object"){
      for(const item of [...(gear.choices.trinket||[]),...(gear.choices.special_effect_gear_candidate||[]),...added,...specialAdded]){
        const next=acquisition[String(item.item_id)];
        if(!Array.isArray(next))continue;
        const categories=acquisitionCategories({acquisition_categories:next});
        if(JSON.stringify(acquisitionCategories(item))!==JSON.stringify(categories)){
          item.acquisition_categories=categories;acquisitionChanged=true;
        }
      }
    }
    let limitsChanged=false;
    if(data.trinket_equipment_limits&&typeof data.trinket_equipment_limits==="object"){
      for(const row of [...(gear.choices.trinket||[]),...added]){
        const id=String(row.item_id);
        if(!Object.prototype.hasOwnProperty.call(data.trinket_equipment_limits,id))continue;
        const next=data.trinket_equipment_limits[id];
        if(JSON.stringify(row.equipment_limit??null)!==JSON.stringify(next)){
          if(next===null)delete row.equipment_limit;
          else row.equipment_limit=next;
          limitsChanged=true;
        }
      }
    }
    const unresolved=data.supplementary_delve_unresolved_count;
    const coverageNote=Number.isSafeInteger(unresolved)&&unresolved>0
      ?" · 구렁 미확인 "+unresolved+"종":"";
    let officialNamesChanged=false;
    if(data.official_equipment_display){
      // Metadata is bound to the exact refreshed server scope above. It is
      // available before the separate media request completes.
      for(const item of [...(gear.choices.trinket||[]),
          ...(gear.choices.special_effect_gear_candidate||[]),...added,...specialAdded]){
        const display=data.official_equipment_display[String(item.item_id)];
        const name=display?.official_name_ko;
        if(typeof name==="string"&&name.trim()===name&&name.length>0&&name.length<=200&&item.name_ko!==name){
          item.name_ko=name;officialNamesChanged=true;
        }
        if(rememberEquipmentPreview(gear.season_build,item.item_id,display?.official_item_preview))
          item.official_item_preview=display.official_item_preview;
      }
      if(officialNamesChanged){
        equipmentChoicesByCatalog.delete(gear);
        const selectors=[$("trinket1"),$("trinket2"),
          ...Array.from($("special-rows")?.querySelectorAll('select[data-field="item_id"]')||[])];
        for(const select of selectors)for(const opt of select?.options||[]){
          if(opt.dataset?.historic==="true")continue;
          const itemName=data.official_equipment_display[opt.value]?.official_name_ko;
          if(typeof itemName==="string"&&itemName.trim()===itemName&&itemName.length>0&&itemName.length<=200)
            opt.textContent=itemName;
        }
        syncSearchChoices();
      }
      state.equipmentIconScope="";
      if(!deferMedia&&!added.length&&!specialAdded.length)void refreshOfficialEquipmentIcons(gear);
    }
    if(!added.length&&!specialAdded.length){
      if(rolesChanged||limitsChanged||acquisitionChanged||corrections.size||officialNamesChanged)refreshEquipmentSelectionUI();
      if(coverageNote) $("season-gear-note").textContent=
        "기존 예산·목록 유지"+coverageNote+" · 시즌 전체 목록 완전성 미확인";
      return data;
    }
    // Only touch the selection controls for categories that actually changed.
    if(added.length){
      gear.choices.trinket=[...gear.choices.trinket,...added];
      for(const fieldId of ["trinket1","trinket2"]){
        const select=$(fieldId);
        for(const item of added){
          const id=String(item.item_id);
          const old=[...select.options].find(opt=>opt.value===id);
          if(old){old.textContent=item.name_ko||item.name;delete old.dataset.historic;}
          else select.appendChild(option(id,item.name_ko||item.name));
        }
      }
    }
    if(specialAdded.length){
      gear.choices.special_effect_gear_candidate=[
        ...gear.choices.special_effect_gear_candidate,...specialAdded];
      for(const row of $("special-rows").querySelectorAll(".gear-row")){
        const select=row.querySelector('select[data-field="item_id"]');
        for(const item of specialAdded){
          const id=String(item.item_id);
          const old=[...select.options].find(opt=>opt.value===id);
          if(old){old.textContent=item.name_ko||item.name;delete old.dataset.historic;}
          else select.appendChild(option(id,item.name_ko||item.name));
        }
      }
      refreshSpecialSlots();
    }
    refreshEquipmentSelectionUI();
    if(!deferMedia)void refreshOfficialEquipmentIcons(gear);
    $("season-gear-note").textContent="기존 예산 유지 · 장신구 "+added.length+
      "종, 특수효과 장비 "+specialAdded.length+"종 추가"+
      coverageNote+" · 시즌 전체 목록 완전성 미확인";
    return data;
  }catch(err){
    // Keep the original installed list usable; report only a safe reason.
    gear.special_source_refresh_pending=true;
    return {status:"EQUIPMENT_REFRESH_FAILED",
      reason:typeof err?.message==="string"&&/^[A-Z][A-Z0-9_]{0,119}$/.test(err.message)?
        err.message:"EQUIPMENT_SOURCE_REQUEST_FAILED"};
  }finally{
    gear.choiceRefreshInFlight=false;
  }
}

const explicitEquipmentUpdates=new WeakMap();
function equipmentDiagnosticCode(value){
  return typeof value==="string"&&/^[A-Z][A-Z0-9_]{0,119}(?::[A-Z][A-Z0-9_]{0,119})?$/.test(value)?value:null;
}
function rememberEquipmentUpdate(gear,level,build,data){
  if(!gear)return;
  explicitEquipmentUpdates.set(gear,{
    level,build,status:equipmentDiagnosticCode(data?.status)||"RESPONSE_UNAVAILABLE",
    source_generation_sha256:typeof data?.source_generation_sha256==="string"&&
      /^[a-f0-9]{64}$/.test(data.source_generation_sha256)?data.source_generation_sha256:null,
    reason:equipmentDiagnosticCode(data?.reason),
    delve_status:equipmentDiagnosticCode(data?.supplementary_delve_status),
    bonus_effect_status:equipmentDiagnosticCode(data?.bonus_effect_source_status),
    bonus_effect_reason:equipmentDiagnosticCode(data?.bonus_effect_reason),
    bonus_effect_source_table:typeof data?.bonus_effect_source_table==="string"&&
      /^[A-Z][A-Za-z0-9]{0,63}$/.test(data.bonus_effect_source_table)?data.bonus_effect_source_table:null,
    equipment_source_retry_pending:typeof data?.equipment_source_retry_pending==="boolean"?data.equipment_source_retry_pending:null,
    variable_craft_status:equipmentDiagnosticCode(data?.inherent_variable_craft_input_source_status),
    loot_spec_status:equipmentDiagnosticCode(data?.loot_spec_source_status),
    special_generation_verified:typeof data?.special_generation_verified==="boolean"?data.special_generation_verified:null,
    bonus_effect_overlay_pending:typeof data?.bonus_effect_overlay_pending==="boolean"?data.bonus_effect_overlay_pending:null,
    special_pending_count:Number.isSafeInteger(data?.new_special_pending_count)?data.new_special_pending_count:null,
    special_pending_items:equipmentDiagnosticPendingItems(data?.new_special_pending_items,
      data?.new_special_pending_count),
    inherent_crafted_pending_items:equipmentDiagnosticCraftPending(data?.inherent_crafted_pending_items),
    new_trinket_ids:equipmentDiagnosticIds(data?.new_trinkets),
    new_special_ids:equipmentDiagnosticIds(data?.new_special_items)
  });
}
function equipmentDiagnosticIds(rows){
  return [...new Set((Array.isArray(rows)?rows:[]).map(x=>x?.item_id)
    .filter(id=>Number.isSafeInteger(id)&&id>0))].sort((a,b)=>a-b);
}
function equipmentDiagnosticPendingItems(rows,count){
  if(!Array.isArray(rows)||!Number.isSafeInteger(count)||rows.length!==count||rows.length>2000)return null;
  const ids=new Set(),result=[];
  const reasons=new Set(["SELECTABLE_GENERATION_UNVERIFIED","UNSUPPORTED_SPECIAL_INVENTORY",
    "CRAFTED_ONLY_SOURCE_NOT_ADMITTED","CURRENT_LOOT_ORIGIN_NOT_ADMITTED"]);
  const kinds=new Set(["raid_journal","mplus_journal","localbots_delve_pool",
    "crafted_fixed_gear","selectable_stat_craft"]);
  for(const r of rows){
    if(!Number.isSafeInteger(r?.item_id)||r.item_id<=0||ids.has(r.item_id)||
       !Number.isSafeInteger(r.inventory_type)||!reasons.has(r.reason)||
       !Array.isArray(r.source_kinds)||r.source_kinds.some(x=>!kinds.has(x)))return null;
    ids.add(r.item_id);
    const detail=equipmentDiagnosticCraftReason(r.source_reason);
    result.push({item_id:r.item_id,inventory_type:r.inventory_type,
      source_kinds:[...new Set(r.source_kinds)].sort(),reason:r.reason,
      ...(r.reason==="CRAFTED_ONLY_SOURCE_NOT_ADMITTED"&&detail?{source_reason:detail}:{})});
  }
  return result.sort((a,b)=>a.item_id-b.item_id);
}
function equipmentDiagnosticCraftReason(value){
  return typeof value==="string"&&/^CRAFT_[A-Z0-9_]{1,100}$/.test(value)?value:null;
}
function equipmentDiagnosticCraftPending(rows){
  if(!Array.isArray(rows)||rows.length>2000)return null;
  const result=[],ids=new Set();
  const modes=new Set(["FIXED_STAT_SOURCE","VARIABLE_STAT_PLACEHOLDERS","STAT_SOURCE_UNRESOLVED"]);
  const categories=new Set(["special_effect_gear_candidate","selectable_stat_craft","set_piece_unclassified",
    "crafted_fixed_gear","plain_representative_candidate"]);
  for(const r of rows){
    const reason=equipmentDiagnosticCraftReason(r?.reason);
    if(!Number.isSafeInteger(r?.item_id)||r.item_id<=0||ids.has(r.item_id)||
       !reason||!modes.has(r.stat_mode)||!categories.has(r.source_category))return null;
    ids.add(r.item_id);
    result.push({item_id:r.item_id,reason,stat_mode:r.stat_mode,source_category:r.source_category});
  }
  return result.sort((a,b)=>a.item_id-b.item_id);
}
function visibleLegEnchantIds(){
  return [...new Set(Array.from($("env-enchant-legs")?.options||[])
    .filter(o=>!o.disabled&&o.dataset?.historic!=="true")
    .map(o=>/^legs:(\d+)$/.exec(o.value)).filter(Boolean).map(m=>Number(m[1]))
    .filter(n=>Number.isSafeInteger(n)&&n>0))].sort((a,b)=>a-b);
}
function equipmentDiagnosticSnapshot(){
  const gear=state.seasonGear,level=Number(field("ilevel"));
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  const validBuild=x=>typeof x==="string"&&/^\d+(?:\.\d+){3}$/.test(x)?x:null;
  const spec=field("spec");
  const current=verifiedInstalledGearScopeMatchesRun(build,level);
  const previous=gear&&explicitEquipmentUpdates.get(gear);
  const collect=(group,grid,search)=>{
    const rows=gear?.choices?.[group]||[];
    const all=equipmentDiagnosticIds(rows);
    const evidence=new Map();
    const int=x=>Number.isSafeInteger(x)?x:null;
    for(const row of rows){
      if(!Number.isSafeInteger(row.item_id)||row.item_id<=0)continue;
      const codes=Array.isArray(row.source_primary_codes)&&
        row.source_primary_codes.every(Number.isSafeInteger)
        ?[...new Set(row.source_primary_codes)].sort((a,b)=>a-b):null;
      const facts={inventory_type:int(row.inventory_type),class_id:int(row.class_id),
        subclass_id:int(row.subclass_id),allowed_class_mask:int(row.source_allowed_class_mask),
        primary_codes:codes};
      const key=JSON.stringify(facts);
      if(!evidence.has(key))evidence.set(key,{...facts,item_ids:[]});
      evidence.get(key).item_ids.push(row.item_id);
    }
    const eligible=equipmentDiagnosticIds(eligibleEquipment(group));
    const rendered=equipmentDiagnosticIds([...($(grid)?.querySelectorAll("[data-item-id]:not([hidden])")||[])]
      .map(node=>({item_id:Number(node.dataset.itemId)})));
    const scoped=state.equipmentDisplayBuild===gear?.season_build;
    return {catalog_ids:all,eligible_ids:eligible,rendered_ids:rendered,
      media_url_ids:scoped?eligible.filter(id=>state.equipmentIconUrls.has(id)):[],
      korean_name_ids:eligible.filter(id=>rows.some(r=>r.item_id===id&&
        typeof r.name_ko==="string"&&/[가-힣]/.test(r.name_ko))),
      search_active:Boolean(field(search).trim()),
      available_only:$(grid)?.parentElement?.querySelector(".lab59-available-toggle")?.getAttribute("aria-pressed")==="true",
      source_compatibility_groups:[...evidence.values()].map(x=>({
        ...x,item_ids:[...new Set(x.item_ids)].sort((a,b)=>a-b)}))};
  };
  // No arbitrary payload spreads, raw paths, keys, talents, session data,
  // or user search text. Scope and lists are observed, not approval.
  return {schema:"equipment_list_diagnostic_v1",requested_build:validBuild(build),
    catalog_build:validBuild(gear?.season_build),
    requested_ilevel:Number.isSafeInteger(level)&&level>0&&level<=1000?level:null,
    catalog_ilevel:Number.isSafeInteger(state.seasonGearTargetIlevel)?state.seasonGearTargetIlevel:null,
    spec:Object.prototype.hasOwnProperty.call(specLabels,spec)?spec:null,
    source_scope:equipmentDiagnosticCode(gear?.source_scope),
    scope_matches:current,full_season_completeness_confirmed:gear?.full_season_completeness_confirmed===true,
    special_source_refresh_pending:typeof gear?.special_source_refresh_pending==="boolean"?gear.special_source_refresh_pending:null,
    update:previous&&previous.level===level&&previous.build===build?previous:null,
    visible_leg_enchant_ids:visibleLegEnchantIds(),
    enchant_diagnostic_status:current?"NOT_REQUESTED":"SCOPE_UNAVAILABLE",
    trinkets:collect("trinket","equipment-trinket-grid","equipment-trinket-search"),
    special_items:collect("special_effect_gear_candidate","equipment-special-grid","equipment-special-search")};
}
async function copyEquipmentDiagnostic(){
  const snapshot=equipmentDiagnosticSnapshot(),gear=state.seasonGear;
  if(snapshot.scope_matches&&gear&&/^[a-f0-9]{64}$/.test(gear.installed_manifest_sha256||"")){
    try{
      const params=new URLSearchParams({game_build:gear.season_build,
        target_ilevel:String(snapshot.requested_ilevel),
        installed_manifest_sha256:gear.installed_manifest_sha256,
        include_enchant_diagnostic:"true"});
      const doc=await api("/api/v1/season-option-catalog?"+params.toString());
      if(state.seasonGear!==gear||Number(field("ilevel"))!==snapshot.requested_ilevel||
         field("spec")!==snapshot.spec||
         (field("season-game-build")||state.verifiedInstalledBuildFromThisPage)!==snapshot.requested_build){
        snapshot.enchant_diagnostic_status="SCOPE_CHANGED";
      }else if(doc?.source_scope!=="VERIFIED_INSTALLED_V212_OPTION_CATALOG"||
               doc.installed_manifest_sha256!==gear.installed_manifest_sha256){
        snapshot.enchant_diagnostic_status="RESPONSE_SCOPE_UNAVAILABLE";
      }else{
        const registration=doc.verified_installed_enchant_registrations;
        snapshot.api_registered_leg_ids=[...new Set((registration?.items||[])
          .filter(r=>r.slot==="legs"&&Number.isSafeInteger(r.enchant_id)&&r.enchant_id>0)
          .map(r=>r.enchant_id))].sort((a,b)=>a-b);
        const report=doc.supplemental_enchant_diagnostic;
        if(report?.schema==="v1003_supplemental_enchant_diagnostic_v1"&&
           report.installed_manifest_sha256===gear.installed_manifest_sha256){
          snapshot.enchant_diagnostic=report;
          snapshot.enchant_diagnostic_status=equipmentDiagnosticCode(report.status)||"SOURCE_DIAGNOSTIC_UNKNOWN";
        }else snapshot.enchant_diagnostic_status="SOURCE_DIAGNOSTIC_UNAVAILABLE";
      }
    }catch{
      snapshot.enchant_diagnostic_status="DIAGNOSTIC_REQUEST_FAILED";
    }
  }
  const safe=JSON.stringify(snapshot,null,2);
  const fallback=$("equipment-diagnostic-fallback");
  fallback.hidden=true;fallback.value="";
  try{
    if(!navigator.clipboard?.writeText)throw Error("CLIPBOARD_UNAVAILABLE");
    await navigator.clipboard.writeText(safe);
    setNotice("장비 목록 정보 복사 완료 · 채팅에 붙여넣을 수 있습니다.");
  }catch{
    fallback.value=safe;fallback.hidden=false;fallback.focus();fallback.select();
    setNotice("자동 복사가 차단되었습니다. 표시된 정보를 직접 복사해 주세요.");
  }
}
async function updateVisibleEquipmentChoices(){
  const gear=state.seasonGear,level=Number(field("ilevel"));
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  const note=$("equipment-refresh-status");
  if(!verifiedInstalledGearScopeMatchesRun(build,level)){
    note.textContent="먼저 계산 환경을 확인해 주세요. 기존 결과는 그대로 유지됩니다.";
    return;
  }
  if(gear.choiceRefreshInFlight){
    note.textContent="장비 목록을 확인 중입니다. 완료 후 다시 시도해 주세요.";
    return;
  }
  note.textContent="저장된 시즌 자료로 장비 목록 확인 중 · 기존 계산은 유지";
  const data=await refreshExistingSeasonTrinkets(gear,level,true,true);
  if(state.seasonGear!==gear||Number(field("ilevel"))!==level)return;
  rememberEquipmentUpdate(gear,level,build,data);
  if(!data||data.status!=="SEASON_TRINKET_SOURCE_REFRESHED"){
    note.textContent="일부 장비 자료를 확인하지 못했습니다. 기존 목록과 결과는 유지됩니다."+
      (typeof data?.reason==="string"?" ("+data.reason+")":"");
    return;
  }
  const trinkets=eligibleEquipment("trinket"),specials=eligibleEquipment("special_effect_gear_candidate");
  note.textContent="현재 전문화: 장신구 "+trinkets.length+"종, 특수효과 장비 "+specials.length+
    "종 · 기존 예산 유지 · 추가 계산 없음"+
    (gear.special_source_refresh_pending?" · 일부 특수효과 자료 확인 필요":"")+
    " · 전체 시즌 목록 확인 전";
}

function installSeasonGearHints(catalog,{preserveSelection=false,deferMedia=false}={}) {
  // Failed/stale Build may revoke authority without erasing user intent.
  // Only retain IDs as historical display values, not as candidate approval.
  const previousBuild=state.seasonGear?.season_build??"";
  const previousLevel=state.seasonGearTargetIlevel;
  const retain=(select,value,label)=>{
    if(!preserveSelection||!value)return;
    const old=option(value,label+" #"+value+" · 환경 재확인 필요");
    old.dataset.historic="true";
    select.appendChild(old);select.value=value;
  };
  // Any exact-SHA gear rebinding revokes the previous numeric source scope.
  state.verifiedExistingBudget=null;
  state.seasonGear=catalog?.status==="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY"
    ? catalog : null;
  syncWeaponFormChoice();
  if(typeof syncOffhandEnchantAvailability==="function")syncOffhandEnchantAvailability();
  const equipmentRefreshNote=$("equipment-refresh-status");
  if(equipmentRefreshNote)equipmentRefreshNote.textContent="";
  refreshCraftChoices();
  // Only an exact v212/SHA gear lookup below can set this run-level seal.
  state.seasonGearTargetIlevel=null;
  if(!deferMedia)void refreshOfficialEquipmentIcons(state.seasonGear);
  else {
    state.equipmentIconEpoch++;
    state.equipmentIconScope="";
    showMenuPresentationCoverage(null,"선택 목록 연결 후 표시 자료 확인 예정");
  }
  const node=$("season-gear-note");
  const current=state.seasonGear?.choices||{};
  const sortedKorean=items=>[...(items||[])].sort((a,b)=>
    (a.name_ko||a.name).localeCompare(b.name_ko||b.name,"ko-KR")||
    a.item_id-b.item_id);
  for(const fieldId of ["trinket1","trinket2"]) {
    const node=$(fieldId),value=node.value;
    node.replaceChildren(option("","이번 시즌 장신구 선택"));
    for(const item of sortedKorean(current.trinket))
      node.appendChild(option(item.item_id,(item.name_ko||item.name)));
    retain(node,value,"기존 장신구");
  }
  for(const row of $("special-rows").querySelectorAll(".gear-row")) {
    const element=row.querySelector('[data-field="item_id"]'),value=element.value;
    if(preserveSelection&&value){
      row.dataset.optionSourceBuild??=previousBuild;
      row.dataset.optionSourceLevel??=String(
        row.querySelector('[data-field="ilevel"]')?.value||previousLevel||field("ilevel"));
    }
    element.replaceChildren(option("","이번 시즌 특수효과 장비 선택"));
    for(const item of sortedKorean(current.special_effect_gear_candidate))
      element.appendChild(option(item.item_id,(item.name_ko||item.name)));
    retain(element,value,"기존 특수장비");
  }
  refreshSpecialSlots();
  refreshEquipmentSelectionUI();
  if(!state.seasonGear) {
    node.textContent=preserveSelection?
      "시즌 선택 목록 재확인 필요 · 기존 장비 선택은 보존하되 새 실행에 승인하지 않습니다.":
      "시즌 선택 목록이 없습니다. 새 장신구·특수효과 선택은 보류됩니다. 기존 세션 조회는 가능합니다.";
    return;
  }
  const specialCount=(current.special_effect_gear_candidate||[]).length;
  node.textContent=state.seasonGear.source_scope===
    "VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"?
    "이번 설치 원본의 특수효과 장비 후보 "+specialCount+
    "종 · 시즌 전체 목록의 완전성은 아직 확인되지 않았습니다. "+
    "선택한 장비의 실제 SimC 실행 가능 여부는 별도로 검증합니다.":
    "참고용 시즌 후보 목록 · 새 최적화 전에 시즌 환경을 검증·설치하세요.";
}
// Item.InventoryType determines special equipment slot. Ring and dual
// weapons have equivalent hands, so select the next free valid slot.
// The server supplies supported topology candidates. Intent is kept even
// when a catalogue is temporarily unavailable; only exact installation
// proof may authorize a new run. Default scenarios keep their old bytes.
const weaponFormLabels={dual_one_hand:"쌍수 (한손무기 2개)",dual_two_hand:"쌍수 (양손무기 2개)",
  single_two_hand:"양손무기",one_hand_frill:"한손무기 + 보조장비",
  one_hand_shield:"한손무기 + 방패",ranged:"원거리 무기"};
function selectedWeaponForm(spec=field("spec")){
  return state.weaponFormSpec===spec&&state.weaponFormIntent?
    state.weaponFormIntent:state.seasonGear?.weapon_forms?.[spec];
}
function nondefaultWeaponForm(spec=field("spec")){
  return state.weaponFormSpec===spec&&state.weaponFormIntent?
    state.weaponFormIntent:null;
}
function weaponLayoutScope(spec=field("spec"),form=nondefaultWeaponForm(spec)){
  return form?spec+"/"+form:spec;
}
function weaponLayoutMatches(requested,installed){
  const alternate=x=>typeof x==="string"&&x.split("/").length===3;
  if(alternate(requested)||alternate(installed))return requested===installed;
  return !requested||!installed||requested===installed;
}
function syncWeaponFormChoice(spec=field("spec"),intent=nondefaultWeaponForm(spec)){
  const base=state.seasonGear?.weapon_forms?.[spec];
  const choices=state.seasonGear?.weapon_form_choices?.[spec]|| (base?[base]:[]);
  state.weaponFormSpec=spec;
  state.weaponFormIntent=intent&&intent!==base?intent:null;
  const node=$("weapon-form-choice"),wrap=$("weapon-form-field");
  if(!node||!wrap)return;
  node.replaceChildren(...choices.map(form=>option(form,weaponFormLabels[form]||form)));
  if(state.weaponFormIntent&&!choices.includes(state.weaponFormIntent)){
    const saved=option(state.weaponFormIntent,(weaponFormLabels[state.weaponFormIntent]||state.weaponFormIntent)+" · 환경 재확인 필요");
    saved.disabled=true;node.appendChild(saved);
  }
  node.value=state.weaponFormIntent||base||"";
  wrap.hidden=choices.length<2&&!state.weaponFormIntent;
  node.disabled=choices.length<2;
}
function applyWeaponFormIntent(form){
  const spec=field("spec"),previous=selectedWeaponForm(spec);
  const choices=state.seasonGear?.weapon_form_choices?.[spec]||[];
  if(!choices.includes(form)||form===previous)return false;
  syncWeaponFormChoice(spec,form);
  state.seasonOptionRequestEpoch++;
  state.verifiedExistingBudget=null;state.seasonGearTargetIlevel=null;
  $("season-verified-budget").value="";
  // Explicit user choice changes physical hands, not talents or combat.
  // Clear only hand-bound inputs; preserve independent body/gear intent.
  for(const hand of ["main","off"]){
    for(const id of ["season-oil-"+hand+"-id","oil-preparation-"+hand,"optimizer-oil-"+hand+"-id"])
      $(id).value="";
    $("oil_"+hand).checked=false;$("dk_rune_"+hand).value="";
  }
  $("optimizer-oil-loadout").value="";
  state.oilSelectionTouched=true;
  for(const id of ["env-enchant-weapon","env-enchant-offhand"])$(id).value="";
  if(/^(?:main_hand|off_hand):/.test(field("season_enchant_other")))
    $("season_enchant_other").value="";
  oilCompatibility();runeCompatibility();syncOffhandEnchantAvailability();
  renderInstalledOilLoadouts(state.oilCatalog);
  renderInstalledFlaskChoices(state.oilCatalog);
  refreshSpecialSlots();refreshCraftChoices();refreshExactEnchantAvailability();
  refreshEquipmentSelectionUI();syncSearchChoices();showRepresentativeScope();
  setNotice("무기 구성 변경 · 특수효과 장비와 무기 강화 선택을 다시 확인하세요.");
  buttonState(state.running,state.longrunResultReady);
  return true;
}
function specialAllowedSlots(item,spec=field("spec")) {
  if(!item)return [];
  const form=selectedWeaponForm(spec);
  const rules=state.seasonGear?.selected_slot_inventory?.[form];
  // The same server contract also validates the submitted equipment.
  // No browser-owned second list of inventory type IDs or hand rules.
  return Object.entries(rules||{})
    .filter(([,types])=>Array.isArray(types)&&types.includes(item.inventory_type))
    .map(([slot])=>slot);
}
function refreshSpecialSlots() {
  const used=new Set(),ids=new Set(),entries=[];
  const reserved=new Set(selectedPhysicalSlotRows().filter(x=>x.craft).map(x=>x.slot));
  for(const row of $("special-rows").querySelectorAll(".gear-row")) {
    const id=row.querySelector('[data-field="item_id"]');
    const slot=row.querySelector('[data-field="slot"]');
    const note=row.querySelector(".auto-slot-note"),prior=slot.value;
    slot.value="";
    if(!id?.value){note.textContent="장비를 선택하면 부위가 자동 지정됩니다.";continue;}
    const item=state.seasonGear?.choices?.special_effect_gear_candidate
      ?.find(x=>x.item_id===Number(id.value));
    if(!item){note.textContent="이전 세션 장비 또는 시즌 목록에 없는 ID · 재선택 필요";continue;}
    const valid=specialAllowedSlots(item);
    if(!equipmentSpecCompatible(item,"special_effect_gear_candidate",field("spec"))||
       !valid.length||ids.has(item.item_id)){
      note.textContent="이 전문화에서 장착할 수 없거나 중복된 장비입니다.";continue;
    }
    ids.add(item.item_id);entries.push({slot,note,prior,valid});
  }
  // Keep valid existing owners first; adding another ring must not
  // reorder unrelated rows or silently displace a crafted selection.
  for(const entry of entries)if(entry.valid.includes(entry.prior)&&
      !used.has(entry.prior)&&!reserved.has(entry.prior)){
    entry.slot.value=entry.prior;used.add(entry.prior);
  }
  for(const {slot,note,valid} of entries){
    if(!slot.value){
      const chosen=valid.find(x=>!used.has(x)&&!reserved.has(x))||valid.find(x=>!used.has(x));
      if(chosen){slot.value=chosen;used.add(chosen);}
    }
    note.textContent=slot.value?"자동 부위: "+slotNames[slot.value]+
      (valid.length>1?" (동일 유형의 다른 장비는 남는 칸으로 배정)":""):
      "이 전문화에서 장착할 수 없거나 중복된 장비입니다.";
  }
}
// Slot-first UI uses the existing physical recipe/spec compatibility owner.
function craftChoiceMatrix(){
  const metadata=craftMetadata(),matrix=new Map();
  for(const slot of statOptions){
    const options=Object.entries(metadata).filter(([token,meta])=>
      (meta?.item_ids||(meta?.slots||[]).includes(slot)&&armorCraftSlots.has(slot))&&
      !!chosenCraft(slot,null,token,metadata));
    if(options.length)matrix.set(slot,options);
  }
  return matrix;
}
// Expose an invalid retained physical ID without silently changing the
// user's exact selection. Only a currently verified candidate scope can
// classify absence; initial/cross-level preparation remains possible.
function craftIdentityIssue(row){
  const read=k=>row.querySelector('[data-field="'+k+'"]')?.value||"";
  const slot=read("slot"),token=read("embellishment"),id=read("item_id");
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  if(!id||!slot||!token||
     !verifiedInstalledGearScopeMatchesRun(build,Number(field("ilevel")))||
     !Array.isArray(state.seasonGear?.choices?.selectable_stat_craft))return null;
  const valid=/^[1-9][0-9]{0,8}$/.test(id);
  if(valid&&chosenCraft(slot,Number(id),token))return null;
  const label="장식 "+(Number(row.dataset.index||0)+1)+" · "+(slotNames[slot]||slot);
  return {code:valid?"USER_CRAFT_ITEM_NOT_IN_SOURCE":"USER_CRAFT_ITEM_ID_INVALID",
    row,slot,itemId:valid?Number(id):null,message:label+"의 제작장비 ItemID"+(valid?" "+id:"")+
      "를 현재 후보에서 사용할 수 없습니다. 해당 ID만 비우면 현재 부위의 제작장비를 자동 선택합니다."};
}
function refreshCraftIdentityFeedback(row){
  const note=row.querySelector(".craft-slot-note"),input=row.querySelector('[data-field="item_id"]');
  if(!note||!input)return;
  const issue=craftIdentityIssue(row);
  input.setAttribute("aria-invalid",String(Boolean(issue)));
  note.textContent=issue?.message||note.dataset.baseNote||note.textContent;
  note.dataset.identityIssue=String(Boolean(issue));
}
function designSyncCraftPresentation(row){
  if(row.dataset.group!=="crafted-rows")return;
  const read=key=>row.querySelector('[data-field="'+key+'"]')?.value||"";
  const detail=["embellishment","stat_a","stat_b","ilevel","item_id","bonus_id","redirected_base_stats"].some(read);
  row.dataset.craftDisplay=detail?"detail":read("slot")?"slot":"empty";
}
function syncCraftRow(row,preserveSelection=true,matrix=null) {
  const kind=row.querySelector('[data-field="embellishment"]');
  const slot=row.querySelector('[data-field="slot"]');
  const previousSlot=slot.value,previousKind=kind.value;
  const compatible=matrix||craftChoiceMatrix();
  slot.replaceChildren(option("","적용 부위 선택"));
  for(const name of statOptions)if(compatible.has(name))
    slot.appendChild(option(name,slotNames[name]));
  if(previousSlot&&compatible.has(previousSlot))slot.value=previousSlot;
  else if(previousSlot&&preserveSelection){
    const prior=option(previousSlot,(slotNames[previousSlot]||previousSlot)+" · 재확인 필요");
    prior.dataset.historic="true";prior.disabled=true;
    slot.appendChild(prior);slot.value=previousSlot;
  }
  slot.disabled=!compatible.size&&!slot.value;
  const options=compatible.get(slot.value)||[];
  kind.replaceChildren(option("",slot.value?"장식 종류 선택":"부위를 먼저 선택하세요"));
  for(const [token,details] of options){
    // Official name belongs to the exact material, not the SimC token.
    const name=details.official_name_ko||details.name;
    const official=details.official_effect_ko||"";
    const effect=/^경매장에서 거래할 수 있습니다[.!]?\s*$/.test(official.trim())?
      (details.effect||""):(official||details.effect||"");
    const opt=option(token,name);
    opt.dataset.choiceBaseName=name;
    opt.dataset.choiceDetail=typeof effect==="string"?effect:"";
    opt.dataset.choiceFallbackDetail=typeof details.effect==="string"?details.effect:"";
    opt.dataset.choiceDetailExpected="true";
    const materialId=details.material_item_id||(details.inherent?details.item_ids?.[0]:null);
    if(Number.isSafeInteger(materialId)&&materialId>0)
      opt.dataset.choiceItemId=String(materialId);
    kind.appendChild(opt);
  }
  if(options.some(([token])=>token===previousKind))kind.value=previousKind;
  else if(previousKind&&preserveSelection){
    const details=craftMetadata()[previousKind];
    const prior=option(previousKind,(details?.name||previousKind)+" · 환경 재확인 필요");
    prior.dataset.historic="true";prior.disabled=true;
    kind.appendChild(prior);kind.value=previousKind;
  }
  kind.disabled=!options.length&&!kind.value;
  const note=row.querySelector(".craft-slot-note");
  note.textContent=!slot.value?(state.seasonGear?.embellishments_source_pending?
    "이번 시즌 장식 원본 확인 보류 · 일반 장비 최적화는 계속 가능":
    "부위를 먼저 선택하면 적용 가능한 장식만 표시됩니다."):
    !options.length?"현재 전문화·부위의 검증된 장식 없음":
    kind.value&&!options.some(([token])=>token===kind.value)?
    "이전 장식과 현재 부위가 일치하지 않습니다. 다시 선택하세요.":
    "선택 부위에 적용 가능한 장식 "+options.length+"종";
  note.dataset.baseNote=note.textContent;
  refreshCraftIdentityFeedback(row);
  designSyncCraftPresentation(row);
  syncSearchChoices();
}

function showRepresentativeScope() {
  const item=state.defaults.find(d=>d.class+"/"+d.spec===field("spec"));
  const note=$("gear-scope-note");
  note.hidden=!item;
  if(!item)return;
  note.textContent=Number(field("ilevel"))===334?
    "일반 장비·무기·티어 4세트는 자동 구성합니다.":
    "선택한 목표 레벨의 대표 장비를 자동 구성합니다. 실제 결과는 SimC에서 확인합니다.";
}

function showCharacterDefaultHint() {
  const item=state.defaults.find(d=>d.class+"/"+d.spec===field("spec"));
  const allowed=Array.isArray(state.allowedRacesBySpec[item?.class+"/"+item?.spec]);
  $("race-default-note").textContent=!item?"전문화 선택 후 종족을 지정할 수 있습니다.":
    allowed?"":"선택한 종족은 계산 시작 시 확인합니다.";
  $("talents-default-note").textContent=
    "특성 코드 또는 SimC 프로필 붙여넣기 · 비우면 기본 특성 사용";
}
function setRaceSuggestions(item) {
  const roster=$("race");
  const approved=state.allowedRacesBySpec[item?.class+"/"+item?.spec];
  const allowed=Array.isArray(approved)?new Set(approved):null;
  const entries=Object.keys(raceNames).filter(token=>!allowed||allowed.has(token))
    .map(token=>[token,displayRace(token)])
    .sort((a,b)=>a[1].localeCompare(b[1],"ko-KR"));
  // Retain the existing Korean value -> exact SimC token contract.
  roster.replaceChildren(...entries.map(([token,name])=>option(name,name)));
}
function setRaceSelection(token){
  const roster=$("race"),value=displayRace(token);
  if(!Array.from(roster.options).some(opt=>opt.value===value)){
    // Preserve a restored/imported choice, never silently substitute another race.
    const prior=option(value,(/[가-힣]/.test(value)?value+" · ":"")+"이전 종족 확인 필요");
    prior.dataset.historic="true";prior.disabled=true;
    roster.appendChild(prior);
  }
  roster.value=value;
  searchChoices.get(roster)?.sync();
}
function populateSpecializationsForClass(cls,selectedKey=""){
  const available=state.defaults.filter(x=>x.class===cls);
  const selected=available.some(x=>x.class+"/"+x.spec===selectedKey)
    ?selectedKey:(available[0]?cls+"/"+available[0].spec:"");
  $("spec").replaceChildren(...available.map(item=>{
    const key=item.class+"/"+item.spec;
    return option(key,specLabel(key));
  }));
  $("spec").value=selected;
  $("spec").disabled=!available.length;
  syncSearchChoices();
  drawClassSpecTiles();
}
function installClassSpecChoices() {
  const classes=[...new Set(state.defaults.map(x=>x.class))]
    .sort((a,b)=>classLabel(a).localeCompare(classLabel(b),"ko-KR"));
  populateSelect("class-choice",classes,classLabel);
  $("class-choice").disabled=false;
  const first=classes.includes("paladin")?"paladin":classes[0];
  $("class-choice").value=first;
  populateSpecializationsForClass(first);
}
function fillDefault(item,{preserveScenario=false}={}) {
  // Startup initializes defaults. Changing character identity is NOT a
  // new scenario: keep the user's independent target/battle preferences.
  // Character-dependent gear and hand bindings still use the new spec.
  // Explicitly display the SOURCE-approved race instead of letting the
  // server silently choose dwarf (invalid for druid/DH/evoker).
  const previousRace=simcRace(field("race"));
  const allowed=state.allowedRacesBySpec[item.class+"/"+item.spec];
  const keepRace=preserveScenario&&Array.isArray(allowed)&&allowed.includes(previousRace);
  const priorSpec=state.draftCharacterSpec,nextSpec=item.class+"/"+item.spec;
  const priorForm=selectedWeaponForm(priorSpec);
  syncWeaponFormChoice(nextSpec,priorSpec===nextSpec?nondefaultWeaponForm(nextSpec):null);
  const sameForm=Boolean(preserveScenario&&priorSpec&&priorForm&&
    priorForm===selectedWeaponForm(nextSpec));
  const sameClass=Boolean(priorSpec&&priorSpec.split("/")[0]===item.class);
  const keepOils=sameForm&&oilUseIntent&&state.oilSelectionTouched===true;
  const keepRunes=sameForm&&sameClass&&item.class==="deathknight";
  // Same class/form is a conservative draft-carry boundary, not a proof
  // that a new exact weapon profile admits the enchant.
  const keepWeaponEnchants=sameForm&&sameClass;
  const oilIds=["optimizer-oil-main-id","optimizer-oil-off-id",
    "season-oil-main-id","season-oil-off-id"];
  const hadOilChoices=preserveScenario&&oilIds.some(id=>field(id));
  const hadRunes=preserveScenario&&["dk_rune_main","dk_rune_off"].some(id=>field(id));
  const hadWeaponEnchants=preserveScenario&&["env-enchant-weapon","env-enchant-offhand"].some(id=>field(id));
  const weaponReset=(hadOilChoices&&state.oilSelectionTouched&&!keepOils)||(hadRunes&&!keepRunes)||
    (hadWeaponEnchants&&!keepWeaponEnchants);
  // An old asynchronous option response must not publish after a new spec.
  if(preserveScenario)state.seasonOptionRequestEpoch++;
  setRaceSuggestions(item);
  setRaceSelection(keepRace?previousRace:item.race);
  $("talents").value="";
  showCharacterDefaultHint();
  // Defaults belong to startup, not to a user's existing draft.
  // Keep explicit IDs (including currently unapproved IDs) and empty slots.
  // The same seasonChoice/buildRequest and slot rules still own admission.
  if(!preserveScenario){
    // Source reference trinkets are not a user's selection.
    setTrinketSelection("trinket1","");
    setTrinketSelection("trinket2","");
  }
  syncTrinketSelectionOrder(!preserveScenario);
  // A specialization change never reverts a verified new-season target to
  // historical 334, or overwrites an ilvl typed by the user.
  // An incomplete/invalid explicit draft stays editable; do not silently
  // convert it into a valid default and potentially run a different target.
  if(!state.userTargetIlevelManualOverride){
    const chosen=state.lastVerifiedSeasonTarget?.target_ilevel;
    $("ilevel").value=Number.isSafeInteger(chosen)&&chosen>=1&&chosen<=1000?
      chosen:item.ilevel;
  }
  syncSeasonTargetIlevel();
  if(!preserveScenario){
    $("final_T").value=item.final_T??"";
    $("manual-t-mode").checked=Boolean($("final_T").value);
    $("max-single-stat-percent").value=item.max_single_stat_percent??60;
    $("targets").value=item.targets;
    $("duration").value=item.duration_seconds;
    // Fresh user defaults only. Historical or edited combat settings are
    // restored separately; the automatic flask requires lean Cubic64.
    applyNewCalculationDefaults();
    $("raid_buffs").checked=item.raid_buffs;
    $("design-pi-preview").checked=false;
    setSeasonModuleDraft([]);
    oilUseIntent=true;
  }
  updateManualTMode();
  // Re-evaluate physical hand bindings without reverting an explicit
  // no-oil preference. Never assume or invent O for the new weapon form.
  if(!keepOils){
    // A changed/unknown form may require different physical choices.
    // Do not replace an existing selection with another oil automatically.
    state.oilSelectionTouched=!oilUseIntent||
      Boolean(preserveScenario&&state.oilSelectionTouched);
    for(const hand of ["main","off"]){
      $("season-oil-"+hand+"-id").value="";
      $("oil-preparation-"+hand).value="";
      $("optimizer-oil-"+hand+"-id").value="";
      $("oil_"+hand).checked=false;
    }
    $("optimizer-oil-loadout").value="";
  }
  oilCompatibility();
  const defaultOilChosen=renderInstalledOilLoadouts(state.oilCatalog);
  if(!keepRunes){
    $("dk_rune_main").value="";
    $("dk_rune_off").value="";
  }
  runeCompatibility();
  // Keep explicit off/selected choices. Automatic intent follows the spec.
  if(!preserveScenario)
    for (const id of ["augmentation","diamond","omnium"]) $(id).selectedIndex=0;
  refreshDefaultConsumableSummaries();
  // Body enchants keep their selected physical IDs as draft intent.
  // Weapon enchants retain exact draft choices only across known same
  // class/form; the existing source and per-hand checks remain authoritative.
  const bodyEnchantIds=["season_enchant_finger1","season_enchant_finger2",
    "env-enchant-helm","env-enchant-neck","env-enchant-shoulders",
    "env-enchant-back","env-enchant-chest","env-enchant-wrists",
    "env-enchant-hands","env-enchant-waist","env-enchant-legs","env-enchant-boots"];
  if(!preserveScenario)for(const id of bodyEnchantIds)$(id).value="";
  if(!keepWeaponEnchants)
    for(const id of ["env-enchant-weapon","env-enchant-offhand"])$(id).value="";
  if(!preserveScenario||(!keepWeaponEnchants&&/^(?:main_hand|off_hand):/.test(field("season_enchant_other"))))
    $("season_enchant_other").value="";
  syncOffhandEnchantAvailability();
  if(typeof refreshPrimaryEnchantChoices==="function")refreshPrimaryEnchantChoices();
  if(!preserveScenario){
    fillGearRows("special-rows",[]);
    fillGearRows("crafted-rows",[]);
    for(const row of $("crafted-rows").querySelectorAll(".gear-row"))syncCraftRow(row);
  }else{
    // Re-evaluate existing rows against the new spec without rewriting
    // exact item IDs, explicit levels, recipe fields or hidden provenance.
    refreshSpecialSlots();
    refreshCraftChoices();
    refreshExactEnchantAvailability();
  }
  showRepresentativeScope();
  syncSearchChoices();
  drawClassSpecTiles();
  refreshEquipmentSelectionUI();
  state.draftCharacterSpec=nextSpec;
  if(preserveScenario){
    const pendingTrinkets=["trinket1","trinket2"].filter(id=>
      field(id)&&!seasonChoice("trinket",field(id))).length;
    const pendingSpecial=specialSelectionRows().filter(({select,row})=>
      select?.value&&(!seasonChoice("special_effect_gear_candidate",select.value)||
        !row.querySelector('[data-field="slot"]').value)).length;
    const requiredActions=[
      pendingTrinkets?"장신구 "+pendingTrinkets+"개 재선택 필요":"",
      pendingSpecial?"특수효과 장비 "+pendingSpecial+"개 재확인 필요":"",
      weaponReset?"변경된 무기 강화·기름 재선택 필요":""
    ].filter(Boolean);
    if(requiredActions.length)setNotice(requiredActions.join(" · "));
    else if($('notice')?.textContent.startsWith("전문화 변경 ·")&&!$('notice').classList.contains("error"))setNotice("");
  }
  return defaultOilChosen;
}

/* v363: default-on is USER INTENT, not an assertion of validated O.
   Only source-verified, full-hand physical IDs can fulfill that intent. */
let oilUseIntent=true;
function oilNeedsOffhand() {
  const form=selectedWeaponForm(field("spec"));
  return form==="dual_one_hand"||form==="dual_two_hand";
}
function fullVerifiedOilMatch(item) {
  const form=selectedWeaponForm(field("spec"));
  if(!form)return false;
  const needOff=oilNeedsOffhand();
  const ids=item?.selected_oil_item_ids_by_hand||{};
  return Number.isSafeInteger(ids.main_hand)&&ids.main_hand>0&&
    Boolean(ids.off_hand)===needOff&&
    Object.keys(ids).length===(needOff?2:1);
}
function selectedFullVerifiedOil() {
  // A previously loaded season catalogue cannot authorize a new plan after
  // a build/ilevel edit or restoration of a differently pinned session.
  if(!installedConsumableScopeMatches(state.oilCatalog))return null;
  if(!$("oil_main").checked ||
      $("oil_off").checked!==oilNeedsOffhand())return null;
  const main=Number(field("optimizer-oil-main-id"));
  const off=Number(field("optimizer-oil-off-id"));
  if(!Number.isSafeInteger(main)||main<=0 ||
     (oilNeedsOffhand()&&(!Number.isSafeInteger(off)||off<=0)))return null;
  return state.oilLoadouts.find(item=>
    fullVerifiedOilMatch(item)&&
    item.selected_oil_item_ids_by_hand.main_hand===main &&
    (!oilNeedsOffhand()||
      item.selected_oil_item_ids_by_hand.off_hand===off))||null;
}
function syncOilUseToggle(){
  const box=$("optimizer-oil-enabled");
  if(!box)return;
  box.checked=oilUseIntent;
  // v652: a human-readable dropdown is only a presentation for the existing
  // boolean/O=0 contract; never invent an oil ID or a verified budget.
  const selector=$("optimizer-oil-use-mode");
  if(selector)selector.value=oilUseIntent?"use":"off";
  const verified=oilUseIntent?selectedFullVerifiedOil():null;
  $("optimizer-oil-toggle-status").textContent=!oilUseIntent?"미사용":
    verified?(oilNeedsOffhand()?"양쪽 무기 적용":"주무기 적용"):
      "기름 검증·선택 필요";
}
function tryApplyDefaultOil(){
  if(!oilUseIntent){syncOilUseToggle();return false;}
  // A restored or deliberately configured selection must not be overwritten
  // by another season installation, even if the latest catalog differs.
  if(state.oilSelectionTouched||$("oil_main").checked||$("oil_off").checked||
     ["main","off"].some(hand=>field("optimizer-oil-"+hand+"-id")||
                              field("season-oil-"+hand+"-id"))){
    syncOilUseToggle();return false;
  }
  const matches=state.oilLoadouts.filter(fullVerifiedOilMatch);
  if(matches.length!==1){syncOilUseToggle();return false;}
  $("optimizer-oil-loadout").value=matches[0].installed_manifest_sha256;
  chooseInstalledOilLoadout();
  updateBudgetPreview();
  // v579: choosing a unique physical oil does not, by itself, transfer
  // the installed F/J/O SHA. The caller must finish the exact v212 GET.
  return true;
}
function applyOilUseToggle(){
  // An installed positive-O SHA cannot authorize a subsequent O=0 run.
  // Reuse an already verified, UNIQUE O=0/F/four-gem installation via the
  // existing flask selector. Never invent a new v212 SHA or rerun G/F Native.
  const boundOil=state.oilLoadouts.find(item=>
    item.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256);
  oilUseIntent=$("optimizer-oil-enabled").checked;
  if(!oilUseIntent){
    state.oilSelectionTouched=false;
    $("optimizer-oil-loadout").value="";
    $("oil_main").checked=false;$("oil_off").checked=false;
    $("optimizer-oil-main-id").value="";
    $("optimizer-oil-off-id").value="";
    // Advanced preparation fields must not silently reactivate an oil
    // during a later selected environment Build.
    for(const hand of ["main","off"]){
      const advanced=$("season-oil-"+hand+"-id");
      if(advanced)advanced.value="";
      const menu=$("oil-preparation-"+hand);
      if(menu)menu.value="";
    }
    oilCompatibility();syncOilUseToggle();updateBudgetPreview();
    // Nondefault layouts already have an exact F/J/O resolver.
    if(valueInt("season-target-socket-count")!==4||
       field("season-existing-special-gem-id"))
      return rebindSelectedGemLayout();
    if(boundOil){
      const flask=boundOil.verified_flask_item_id;
      const selectedF=field("season-selected-flask-id");
      const available=(state.verifiedBaseFlaskInstalls||[]).filter(item=>
        item.flask_item_id===flask&&item.socket_total===4);
      const canRebind=Number.isSafeInteger(flask)&&flask>0&&
        (!selectedF||Number(selectedF)===flask)&&
        valueInt("season-target-socket-count")===4&&
        !field("season-existing-special-gem-id")&&
        installedConsumableScopeMatches(state.oilCatalog)&&
        available.length===1&&
        Array.from($("season-verified-flask").options).some(
          item=>item.value===String(flask));
      if(canRebind){
        $("season-verified-flask").value=String(flask);
        // withBusy awaits this existing one-read-only-GET binding.
        return chooseInstalledFlask();
      }
      state.seasonGearTargetIlevel=null;
      setNotice("무기 기름을 미사용(O=0)으로 변경했습니다. 이전에 연결된 기름 설치본은 실행 근거가 아닙니다. 현재 F/J의 O=0 구성 검증·준비가 필요합니다.");
    }else if(state.seasonGear?.source_scope===
        "VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES" &&
        !state.verifiedBaseFlaskInstalls.some(x=>
          x.installed_manifest_sha256===state.seasonGear.installed_manifest_sha256)){
      // A previously installed positive-O source must not be reused as O=0
      // merely because its loadout is not present in the current read list.
      state.seasonGearTargetIlevel=null;
      setNotice("무기 기름을 미사용(O=0)으로 변경했습니다. 현재 장비 구성에 맞는 기름 미사용 예산 근거가 없어 시즌 환경을 다시 검증해야 합니다.");
    }else{
      setNotice("무기 기름 미사용(O=0) · 기름 고정 스탯을 추가하지 않습니다.");
    }
    return;
  }
  tryApplyDefaultOil();
  const matches=state.oilLoadouts.filter(fullVerifiedOilMatch);
  if(matches.length!==1&&!selectedFullVerifiedOil()){
    // This is now a normal environment control, not an expert-ID menu.
    // Keep the old guidance fold behavior elsewhere; no need to expose IDs.
    if(matches.length!==1)$("env-oil-options").open=true;
    setNotice(matches.length?
      "기름 사용 기본값은 켜져 있습니다. 검증된 조합이 여러 개라 직접 고르세요.":
      "기름 사용 기본값은 켜져 있지만 검증된 조합이 없습니다. 시즌 환경 검증 또는 기름 미사용을 선택하세요.");
  }
  syncOilUseToggle();updateBudgetPreview();
  // Turning oil back ON must also bind its verified O-positive v212 source.
  // A unique physical oil match alone is NOT a valid user budget/session.
  // Existing binder checks selected F/J, 4 sockets, hands and the exact SHA;
  // on ambiguity it blocks, without a new season Build or Native.
  const verified=selectedFullVerifiedOil();
  if(verified&&state.seasonGear?.installed_manifest_sha256&&
     field("optimizer-oil-loadout")===verified.installed_manifest_sha256)
    return bindUniqueInstalledOilVariant();
}

function oilCompatibility() {
  const key=field("spec");
  const form=selectedWeaponForm(key);
  const supportsOff=form==="dual_one_hand"||form==="dual_two_hand";
  $("oil_off").disabled=!supportsOff;
  if(!supportsOff)$("oil_off").checked=false;
  $("oil_off").title=supportsOff?"두 무기에 기름 적용 가능":"이 전문화의 보조무기에는 기름을 사용할 수 없습니다.";
  syncOilUseToggle();
}


// Show actual CURRENT-SEASON SimC application, not historical v108
// spelling or unadmitted v484 candidates. This is presentation only.
function commonOptionalPreparationMenu(data){
  const source=data?.optional_preparation_source;
  if(!source)return null;
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage||
    state.flaskPreparationBuildFromThisPage;
  if(!build||data.schema!=="v113_verified_installed_oil_loadouts_v1"||
     data.game_build!==build||source.game_build!==build||
     source.schema!=="v113_common_optional_preparation_v1"||
     source.status!=="SOURCE_IDENTIFIED_PREPARATION_ONLY"||
     source.user_selectable!==false||!Array.isArray(source.items))return null;
  const items=source.items.filter(row=>["food","potion"].includes(row.kind)&&
    Number.isSafeInteger(row.item_id)&&row.item_id>0&&
    /^[a-z0-9_]{1,100}$/.test(row.simc_token||"")&&
    !["source_default","disabled"].includes(row.simc_token));
  return {schema:"v113_current_season_optional_consumables_v1",game_build:build,
    food:["source_default",...items.filter(r=>r.kind==="food").map(r=>r.simc_token)],
    potion:["source_default",...items.filter(r=>r.kind==="potion").map(r=>r.simc_token)],
    augmentation:["source_default"],items,
    recommended_tokens_by_spec:source.recommended_tokens_by_spec||{}};
}
function currentSeasonOptionalUseStatus(name) {
  const approved=state.options?.current_season_product_choices;
  const chosen=field(name);
  const label=name==="food"?"음식":"물약";
  const preparation=state.optionalPreparationMenu;
  if(chosen!=="source_default"&&preparation?.[name]?.includes(chosen)&&
     !approved?.[name]?.includes(chosen))
    return "시즌 원본 선택 · 계산 전에 현재 실행 환경에서 확인합니다.";
  if(approved?.schema!=="v113_current_season_optional_consumables_v1" ||
     approved.source_default_simc_token!=="disabled" ||
     !Array.isArray(approved[name]) ||
     !approved[name].includes("source_default"))
    return "이번 시즌 "+label+" 정보를 아직 가져오지 못했습니다. "+label+" 효과 없이 계산할 수 있습니다.";
  const selected=$(name).selectedOptions?.[0];
  if(chosen==="source_default"&&state.optionalAuto?.[name])
    return "기본 사용 설정 · 이번 시즌 전문화 기본 "+label+"이 검증된 목록에 없어 효과 없이 계산합니다.";
  if(chosen==="source_default")
    return approved[name].length>1?
      label+"을 사용하지 않고 계산합니다.":
      "이번 시즌 "+label+" 선택을 준비하지 못했습니다. "+label+" 효과 없이 계산합니다.";
  if(selected?.dataset?.historic==="true" ||
     !approved[name].includes(chosen))
    return "현재 설치본에서 검증되지 않은 기존 "+label+" 선택입니다. 환경을 재확인하거나 다른 선택(미사용 포함)을 지정해 주세요.";
  if(state.seasonOptionCatalogScope&&
     Number(field("ilevel"))!==state.seasonOptionCatalogScope.level)
    return "선택 유지 · 목표 아이템레벨의 실행 구성은 계산 전에 확인합니다.";
  // A future signed registration must be checked by the server's original
  // v218/v212 profile owner; rendering cannot authorize the SimC token.
  return "선택한 "+label+"으로 계산합니다. SimulationCraft에서 지원하지 않으면 실행 시 안내합니다.";
}
function applyOptionalAutoDefaults(){
  const approved=state.optionalPreparationMenu||state.options?.current_season_product_choices;
  if(!state.optionalAuto||approved?.schema!=="v113_current_season_optional_consumables_v1")
    return;
  const spec=field("spec");
  for(const name of ["food","potion"]){
    const token=approved.recommended_tokens_by_spec?.[spec]?.[name];
    const known=typeof token==="string"&&token!=="source_default"&&
      Array.isArray(approved[name])&&approved[name].includes(token);
    // Mark only an approved SimC-source default; explicit choice is untouched.
    const node=$(name);
    for(const opt of node.options){
      if(!opt.dataset||opt.dataset.historic==="true")continue;
      const isDefault=known&&!opt.disabled&&opt.value===token;
      if(isDefault)opt.dataset.choiceDefault="true";else delete opt.dataset.choiceDefault;
      opt.textContent=opt.textContent.replace(/ · 기본값$/,"")+(isDefault?" · 기본값":"");
    }
    if(state.optionalAuto[name])node.value=known?token:"source_default";
  }
}
function syncAugmentationToggle(){
  const toggle=document.getElementById("augmentation-toggle");
  if(!toggle)return;
  const node=$("augmentation");
  const choices=Array.from(node.options).filter(o=>o.value&&o.value!=="source_default"&&!o.disabled&&o.dataset?.historic!=="true");
  const chosen=field("augmentation");
  toggle.checked=Boolean(chosen&&chosen!=="source_default");
  toggle.disabled=!choices.length&&!toggle.checked;
  toggle.title=toggle.disabled?"선택 가능한 시즌 증강 룬 미확인":"";
  const holder=$("augmentation-choice-field");
  // Do not choose arbitrarily between distinct verified rune effects.
  holder.hidden=choices.length<=1;
  $("augmentation-toggle-status").textContent=toggle.checked?
    (node.selectedOptions?.[0]?.textContent||"증강 룬 선택 유지"):
    "";
}
function refreshDefaultConsumableSummaries({applyAuto=true}={}){
  if(applyAuto)applyOptionalAutoDefaults();
  syncAugmentationToggle();
  const fid=field("season-selected-flask-id");
  const fOption=[...$("season-verified-flask").options].find(o=>o.value===fid);
  $("env-flask-summary").textContent=fid?
    (fOption?.textContent||"영약 #"+fid+" · 검증 필요"):
    ([...$("season-verified-flask").options].find(o=>o.value==="")?.textContent||"시즌 기본값");
  const potion=$("potion"),chosen=field("potion");
  $("env-potion-summary").textContent=!chosen||chosen==="source_default"?
    "미사용":potion.selectedOptions?.[0]?.textContent||chosen;
  for(const name of ["food","potion"]){
    const status=$(name+"-application-status");
    status.textContent=currentSeasonOptionalUseStatus(name);
    if(typeof designCompactConsumableStatus==="function")designCompactConsumableStatus(status);
  }
  if(typeof renderVerifiedGemChoices==="function")renderVerifiedGemChoices();
}

function installedConsumableScopeMatches(data) {
  // The same source-bound test serves short plans, long runs, and restore.
  // Explicit user build overrides any remembered ready season.
  const build=field("season-game-build") ||
    state.verifiedInstalledBuildFromThisPage;
  // A lone old v212 installation is not evidence of the current Retail build.
  // No selectable F/O until a build is explicitly pinned or verified here.
  return Boolean(build) &&
    data?.schema==="v113_verified_installed_oil_loadouts_v1" &&
    /^\d+(?:\.\d+){3}$/.test(data.game_build||"") &&
    Number(data.target_ilevel)===Number(field("ilevel")) &&
    data.game_build===build;
}
function renderInstalledFlaskChoices(data,{preserveRequestIntent=false}={}) {
  // v676 P1: an installed environment is admissible on its OWN original
  // verified build/ilevel/v212/v113 evidence, not because it matches a
  // second installation's source paths, preflight, or profile hash.
  // Every user choice is still rechecked by exact installed SHA.
  const scoped=installedConsumableScopeMatches(data);
  state.verifiedFjCollisionReport=[];
  const diagButton=typeof document==="object"&&
    typeof document.getElementById==="function"?
    document.getElementById("season-verified-fj-diagnostic-copy"):null;
  if(diagButton){diagButton.hidden=true;diagButton.disabled=true;}
  const track=field("spec")==="warrior/fury"&&!$("manual-t-mode").checked?
    "fury_dual_2h":"general";
  state.verifiedBaseFlaskInstalls=scoped?
    (data.verified_base_flask_installs||[]).filter(item=>
      (item.reference_G_track||"general")===track &&
      item.individually_verified===true &&
      /^[a-f0-9]{64}$/.test(item.installed_manifest_sha256||"") &&
      Number.isSafeInteger(item.flask_item_id)&&item.flask_item_id>0 &&
      Number.isSafeInteger(item.J)&&item.J>=0 &&
      Number.isSafeInteger(item.F)&&item.F>=0 &&
      Number.isSafeInteger(item.flask_quality)&&item.flask_quality>=0 &&
      item.socket_total===4 &&
      Array.isArray(item.ordinary_gem_item_ids)&&
      item.ordinary_gem_item_ids.length===4 &&
      item.ordinary_gem_item_ids.every(id=>Number.isSafeInteger(id)&&id>0) &&
      new Set(item.ordinary_gem_item_ids).size===4):[];
  const budgetSelector=typeof document==="object"&&
    typeof document.getElementById==="function"?
    document.getElementById("season-verified-budget"):null;
  const group=typeof document==="object"&&
    typeof document.getElementById==="function"?
    document.getElementById("season-verified-budget-group"):null;
  if(budgetSelector&&group){
    const previous=budgetSelector.value;
    budgetSelector.replaceChildren(option("","기존 계산 환경 선택"));
    const rows=state.verifiedBaseFlaskInstalls;
    // A display group is not a verified runtime identity. Keep every
    // exact SHA selectable, including two independently verified receipts
    // with identical physical F/J choices. Never rank or merge them.
    const configurations=new Map();
    const flaskNames=new Map((data?.verified_flasks||[]).map(row=>
      [row.physical_item_id,row]));
    for(const item of rows){
      const key=JSON.stringify([item.flask_item_id,item.flask_quality,
        item.F,item.J,item.socket_total,item.ordinary_gem_item_ids]);
      if(!configurations.has(key))configurations.set(key,[]);
      configurations.get(key).push(item);
    }
    const activeSha=state.seasonGearTargetIlevel===Number(field("ilevel")) &&
      state.seasonGear?.season_build===data?.game_build &&
      state.seasonGear?.source_scope==="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"?
      state.seasonGear.installed_manifest_sha256:null;
    const groups=[...configurations.values()];
    groups.forEach((variants,i)=>{
      const first=variants[0];
      const flaskRow=flaskNames.get(first.flask_item_id);
      const flaskName=flaskRow?.official_name_ko||
        (flaskRow?.simc_input_token||"").replace(/_/g," ")||
        "영약 #"+first.flask_item_id;
      const label=flaskName+" · 영약 +"+first.F+" · 보석 +"+first.J+
        " ("+first.socket_total+"개) · 기름 미사용";
      const groupNode=document.createElement("optgroup");
      groupNode.label="구성 "+(i+1)+" · "+label;
      variants.forEach((item,j)=>{
        const rev=typeof item.simc_revision==="string"?item.simc_revision.slice(0,7):"";
        const active=item.installed_manifest_sha256===activeSha;
        const savedLabel=(active?"현재 연결 · ":"")+"구성 "+(i+1)+
          " · "+flaskName+" · 영약 +"+item.F+" · 보석 +"+item.J+
          " · 저장본 "+(j+1)+(rev?" · SimC "+rev:"");
        const candidate=option(item.installed_manifest_sha256,savedLabel);
        candidate.title=label+" · 영약 #"+item.flask_item_id+
          " (품질 "+item.flask_quality+") · 보석 "+
          item.ordinary_gem_item_ids.map(id=>"#"+id).join("/")+
          (item.simc_revision?" · 원본 SimC "+item.simc_revision:"")+
          " · 설치 식별자 "+item.installed_manifest_sha256;
        groupNode.appendChild(candidate);
      });
      budgetSelector.appendChild(groupNode);
    });
    const offered=Array.from(budgetSelector.options).some(opt=>
      opt.value===previous&&!opt.disabled);
    if(preserveRequestIntent&&previous&&!offered){
      const pending=option(previous,"요청한 설치본 · 목록 재확인 필요");
      pending.disabled=true;budgetSelector.appendChild(pending);
    }
    budgetSelector.value=offered||preserveRequestIntent?previous:"";
    group.hidden=rows.length<2;
    const status=document.getElementById("season-verified-budget-status");
    const detail=document.getElementById("season-verified-budget-diagnostic-detail");
    if(detail){detail.hidden=true;detail.open=false;}
    if(status)status.textContent=rows.length>1?
      "사용자 구성 "+groups.length+"종 · 저장본 "+rows.length+
      "개. 같은 구성의 저장본도 실행 조건은 다를 수 있습니다. "+
      "선택한 저장본만 다시 확인하며 기존 데이터는 삭제하지 않습니다.":
      rows.length===1?"검증된 환경 1건 · 정확한 원본 확인 후 적용":
      "일치하는 검증 환경이 없습니다. 현재 시즌·설치본을 확인하세요.";
  }
  const selector=$("season-verified-flask");
  const stored=field("season-selected-flask-id");
  // Automatic selection follows current verified scope. Explicit intent
  // survives catalogue refresh, including an unavailable old choice.
  const priorAuto=stored&&stored===state.autoActiveFlaskId?stored:"";
  const priorAutoScope=state.autoActiveFlaskScope;
  const prior=priorAuto&&!preserveRequestIntent?"":stored;
  if(!preserveRequestIntent){
    state.autoActiveFlaskId=null;
    state.autoActiveFlaskScope=null;
  }
  const baseInstalled=state.verifiedBaseFlaskInstalls.some(item=>
    item.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256 &&
    state.seasonGear?.source_scope===
      "VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES");
  // The current authenticated physical F is a real selection, not a
  // placeholder label. Include exact selected J/O installations as well.
  const activeSha=state.seasonGear?.installed_manifest_sha256;
  const activeScope=scoped&&state.seasonGear?.source_scope===
    "VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"&&
    state.seasonGear?.season_build===data?.game_build&&
    state.seasonGearTargetIlevel===Number(field("ilevel"))&&
    /^[a-f0-9]{64}$/.test(activeSha||"");
  const baseRows=[...state.verifiedBaseFlaskInstalls,
    ...(scoped?data.verified_gem_installs||[]:[])].filter(item=>
    item.installed_manifest_sha256===activeSha&&
    Number.isSafeInteger(item.flask_item_id)&&item.flask_item_id>0);
  const baseId=activeScope&&new Set(baseRows.map(r=>r.flask_item_id)).size===1?
    baseRows[0].flask_item_id:null;
  const blank=option("",baseInstalled?"현재 환경 기준 영약":"영약 선택");
  // Blank preserves the legacy exact-F intent; it must not misleadingly
  // promise a reset once the user has selected an explicit physical item.
  blank.disabled=Boolean(prior);
  selector.replaceChildren(blank);
  const {choices,preparationScoped}=flaskIntentChoices(data,scoped);
  const baseChoice=choices.get(baseId);
  // Preserve an automatic PHYSICAL choice for the same verified build/spec
  // only if the current source list still contains that exact item. The old
  // F/J/O installation and numbers are never re-bound for a new target.
  const carryAuto=preparationScoped&&priorAuto&&
    priorAutoScope?.build===data?.game_build&&priorAutoScope?.spec===field("spec")&&
    choices.has(Number(priorAuto));
  // A selected Build has already sent its physical F (or automatic
  // intent) to the server. This read must not silently change that request.
  const selectedId=preserveRequestIntent?stored:
    prior||(baseChoice?String(baseId):carryAuto?priorAuto:"");
  if(!preserveRequestIntent&&!prior){
    $("season-selected-flask-id").value=selectedId;
    state.autoActiveFlaskId=selectedId||null;
    state.autoActiveFlaskScope=selectedId?{build:data.game_build,spec:field("spec")}:null;
  }
  blank.disabled=Boolean(selectedId);
  const counts=new Map();
  for(const {name} of choices.values())counts.set(name,(counts.get(name)||0)+1);
  for(const [id,{name,quality,effect}] of [...choices].sort((a,b)=>
    a[1].name.localeCompare(b[1].name,"ko-KR")||a[0]-b[0])){
    const opt=option(id,name+(counts.get(name)>1?" · 품질 "+quality:""));
    opt.dataset.choiceBaseName=name;opt.dataset.choiceQuality=String(quality);
    opt.dataset.choiceDetail=effect;opt.dataset.choiceItemId=String(id);
    selector.appendChild(opt);
  }
  if(selectedId&&!choices.has(Number(selectedId))){
    const unavailable=option(selectedId,"현재 영약 (목록 확인 필요)");
    unavailable.disabled=true;selector.appendChild(unavailable);
  }
  selector.value=selectedId;
  refreshDefaultConsumableSummaries();
  $("season-verified-flask-status").textContent=choices.size?
    "영약을 선택하세요. 필요한 준비는 계산을 시작할 때 진행합니다.":
    "이번 시즌 영약 목록을 아직 가져오지 못했습니다.";
}
// Share the exact named source/verified F choice projection; no install authority.
function flaskIntentChoices(data,scoped=installedConsumableScopeMatches(data)) {
  const choices=new Map();
  const preparationScoped=scoped||(
    !field("season-game-build")&&
    data?.schema==="v113_verified_installed_oil_loadouts_v1"&&
    /^\d+(?:\.\d+){3}$/.test(data.game_build||"")&&
    data.game_build===state.flaskPreparationBuildFromThisPage&&
    Number(data.target_ilevel)===Number(field("ilevel")));
  if(preparationScoped) {
    const preparation=data?.flask_preparation_source;
    const sourceRows=preparation?.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"?
      (preparation.items||[]).filter(r=>r.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"&&r.user_selectable===false):[];
    const verifiedRows=(scoped?data.verified_flasks||[]:[]).filter(r=>
      Number.isInteger(r.F_rating)&&r.F_rating>=0);
    // Same physical choice, whether previously installed or requiring preparation.
    for(const item of [...sourceRows,...verifiedRows]){
      if(!Number.isSafeInteger(item.physical_item_id)||item.physical_item_id<=0||
         !Number.isInteger(item.crafting_quality)||item.crafting_quality<0||
         !/^[a-z0-9_]{1,90}$/.test(item.simc_input_token||"")||
         (data.conflicting_flask_item_ids||[]).includes(item.physical_item_id))continue;
      const name=typeof item.official_name_ko==="string"&&item.official_name_ko.trim()?
        item.official_name_ko:(item.source_name||item.simc_input_token.replace(/_/g," "));
      choices.set(item.physical_item_id,{name,quality:item.crafting_quality,
        effect:item.official_effect_ko||""});
    }
  }
  return {choices,preparationScoped};
}
async function copyVerifiedFjCollisionDiagnostic() {
  // Diagnostic comparison is not an authenticated current-Retail run.
  if(!installedConsumableScopeMatches(state.oilCatalog) ||
     !state.verifiedFjCollisionReport?.length)return;
  // A field label is shared by exactly the same four-gem physical group.
  // Only fixed allowlisted codes are exported, never a source path or SHA.
  const runtimeCodes=new Set([
    "SNAPSHOT_SCHEMA","SNAPSHOT_CATALOG","RUNTIME_ENTRY","RUNTIME_READY",
    "RUNTIME_REPRESENTATIVE","RUNTIME_ORDINARY_GEAR","RUNTIME_TIER_BRIDGE",
    "RUNTIME_PINNED_ITEM_SOURCE","RUNTIME_GAME_BUILD",
    "RUNTIME_PERMANENT_ENCHANT","RUNTIME_TARGET_ILEVEL","RUNTIME_OIL_IDS",
    "COMPILATION_STATUS","COMPILATION_SOURCE_CATALOG_PATH",
    "COMPILATION_STAGE_ROOT","COMPILATION_SIMC_REVISION",
    "COMPILATION_TIER_SOURCE_PATHS","COMPILATION_V098_PROFILE",
    "COMPILATION_GEM_LAYOUT","COMPILATION_GEM_BUDGET",
    "COMPILATION_GEM_ITEM_RELATION","OTHER_SNAPSHOT_FIELDS",
    "OTHER_RUNTIME_FIELDS","OTHER_COMPILATION_FIELDS"
  ]);
  const groups=state.verifiedFjCollisionReport.map(item=>{
    const matches=state.verifiedBaseFlaskInstalls.filter(row=>
      row.flask_item_id===item.flask_item_id&&
      row.flask_quality===item.flask_quality&&
      row.F===item.F&&row.J===item.J&&
      row.socket_total===item.socket_total&&
      [...row.ordinary_gem_item_ids].sort((a,b)=>a-b).join("/")===
      [...item.ordinary_gem_item_ids].sort((a,b)=>a-b).join("/"));
    const fieldCodes=[...new Set(matches.flatMap(row=>
      Array.isArray(row.verified_runtime_input_difference_codes)?
        row.verified_runtime_input_difference_codes:[]))]
      .filter(code=>runtimeCodes.has(code)).sort();
    return {
      installed_count:item.installed_count,
      flask_item_id:item.flask_item_id,
      flask_quality:item.flask_quality,
      F:item.F,J:item.J,socket_total:item.socket_total,
      ordinary_gem_item_ids:item.ordinary_gem_item_ids,
      difference_codes:item.difference_codes,
      runtime_difference_codes:fieldCodes
    };
  });
  const safe=JSON.stringify({
    schema:"v675_local_verified_fj_collision_diagnostic_v1",
    outcome:"IDENTITY_DIFFERENCE_NOT_APPROVED",
    game_build:field("season-game-build")||
      state.verifiedInstalledBuildFromThisPage,
    target_ilevel:valueInt("ilevel"),
    groups,
    current_retail_build_verified:false,
    environment_ready:false,
    native_calls:0,network_calls:0,
    note:"Source categories only; no raw SHA, profile, keys or paths."
  },null,2);
  try{
    if(!navigator.clipboard?.writeText)throw Error("CLIPBOARD_UNAVAILABLE");
    await navigator.clipboard.writeText(safe);
    setNotice("중복 F/J 원본 차이 진단 복사 완료 · SHA·개인 경로·키 제외");
  }catch{
    setNotice("브라우저에서 진단 복사가 차단됐습니다. 비교 항목을 캡처해 주세요.",true,"inline");
  }
}

async function chooseInstalledFlask() {
  const flask=field("season-verified-flask");
  // The blank dropdown means "keep the advanced physical ItemID", NOT
  // "remove F from a sealed v212 installation's verified plan".
  if(!flask) {
    refreshDefaultConsumableSummaries();
    return;
  }
  state.autoActiveFlaskId=null;
  if(field("season-selected-flask-id")!==flask)state.verifiedExistingBudget=null;
  $("season-selected-flask-id").value=flask;
  refreshDefaultConsumableSummaries();
  if(installedConsumableScopeMatches(state.oilCatalog)&&
     (state.oilCatalog?.conflicting_flask_item_ids||[]).includes(Number(flask))){
    state.seasonGearTargetIlevel=null;
    throw Error("선택한 영약의 시즌 데이터가 서로 다릅니다. 내부 정합성 확인이 필요합니다.");
  }
  // A selected oil already has a verified physical menu choice. Resolve
  // the explicit flask against its exact variants, not the O=0 list.
  if(oilUseIntent && field("optimizer-oil-loadout") &&
     selectedFullVerifiedOil()) {
    await bindUniqueInstalledOilVariant();
    return;
  }
  if(nondefaultWeaponForm()||valueInt("season-target-socket-count")!==4||
     field("season-existing-special-gem-id"))
    return rebindSelectedGemLayout();
  // A verified physical F can belong to several installed J/F/O budgets.
  // Only a UNIQUE O=0, ordinary four-gem installation is auto-bound here;
  // other user-selected variants keep the original explicit validation.
  const build=field("season-game-build")||
    state.verifiedInstalledBuildFromThisPage;
  const level=valueInt("ilevel");
  const sockets=valueInt("season-target-socket-count");
  const eligible=installedConsumableScopeMatches(state.oilCatalog) &&
    !nondefaultWeaponForm() && !oilUseIntent && sockets===4 &&
    !field("season-existing-special-gem-id");
  const selectedBudget=field("season-verified-budget");
  const track=field("spec")==="warrior/fury"&&!$("manual-t-mode").checked?
    "fury_dual_2h":"general";
  const exact=eligible?state.verifiedBaseFlaskInstalls.filter(x=>
    (x.reference_G_track||"general")===track &&
    x.flask_item_id===Number(flask) && x.socket_total===sockets &&
    (!selectedBudget || x.installed_manifest_sha256===selectedBudget)):[];
  const equivalent=exact.length>1&&exact[0].automatic_reuse_group&&
    exact.every(row=>row.automatic_reuse_group===exact[0].automatic_reuse_group);
  const chosen=exact.length===1?exact[0]:equivalent?
    exact.find(row=>row.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256)||
    exact.find(row=>row.installed_manifest_sha256===exact[0].automatic_reuse_group):null;
  if(!chosen) {
    state.seasonGearTargetIlevel=null; // never plan with an old F/J SHA
    $("season-verified-flask-status").textContent=
      "현재 영약에 맞는 환경을 자동 연결하지 못했습니다. 계산 시작 시 선택 조건을 다시 확인합니다.";
    return;
  }
  const sha=chosen.installed_manifest_sha256;
  if(verifiedInstalledGearScopeMatchesRun(build,level) &&
     state.seasonGear.installed_manifest_sha256===sha) {
    setNotice("선택한 영약은 현재 검증 설치본과 일치합니다. 바로 최적화를 계획할 수 있습니다.");
    return;
  }
  // Rebind trinket choices and source-owned options to the SAME exact v212
  // install. This is read-only; it never invokes the G/F Build or Native.
  // Until the replacement source is received, no previous SHA may authorize
  // a new run. Edits during the async read also cannot reinstate old proof.
  state.seasonGearTargetIlevel=null;
  const gear=await api("/api/v1/season-gear?game_build="+
    encodeURIComponent(build)+"&target_ilevel="+level+
    "&installed_manifest_sha256="+sha);
  // The user may edit sockets/oil while the exact gear GET is in flight.
  // Never publish the earlier O=0/four-gem SHA for a changed user choice.
  const stillMatches=()=>field("season-verified-flask")===flask &&
     field("season-selected-flask-id")===flask &&
     field("season-verified-budget")===selectedBudget &&
     (field("spec")==="warrior/fury"&&!$("manual-t-mode").checked?
       "fury_dual_2h":"general")===track &&
     !oilUseIntent && valueInt("season-target-socket-count")===sockets &&
     !field("season-existing-special-gem-id") &&
     Number(field("ilevel"))===level &&
     (field("season-game-build")||
       state.verifiedInstalledBuildFromThisPage)===build;
  if(!stillMatches()) {
    $("season-verified-flask-status").textContent=
      "조회 중 영약·보석·기름 또는 시즌 조건이 변경되었습니다. 현재 구성을 다시 선택·검증하세요.";
    return;
  }
  if(gear.status!=="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY" ||
     gear.source_scope!=="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES" ||
     gear.season_build!==build ||
     gear.installed_manifest_sha256!==sha ||
     (gear.reference_G_track||"general")!==track)
    throw Error("VERIFIED_FLASK_EXACT_INSTALLED_GEAR_UNAVAILABLE");
  const priorTrinkets=[field("trinket1"),field("trinket2")];
  const priorSpecial=Array.from($("special-rows").querySelectorAll(".gear-row"))
    .map(row=>{
      const read=name=>row.querySelector('[data-field="'+name+'"]')?.value||"";
      return {slot:read("slot"),item_id:Number(read("item_id")),
              ...(read("ilevel")?{ilevel:Number(read("ilevel"))}:{}),
              option_source_build:row.dataset?.optionSourceBuild??state.seasonGear?.season_build??"",
              option_source_level:row.dataset?.optionSourceLevel??String(read("ilevel")||state.seasonGearTargetIlevel||field("ilevel")),
              options:{bonus_id:read("bonus_id"),
                       redirected_base_stats:read("redirected_base_stats")}};
    }).filter(x=>Number.isSafeInteger(x.item_id)&&x.item_id>0);
  installSeasonGearHints(gear);
  state.seasonGearTargetIlevel=level;
  setTrinketSelection("trinket1",priorTrinkets[0],true);
  setTrinketSelection("trinket2",priorTrinkets[1],true);
  // Keep incompatible historical choices visible; never silently omit a
  // user-selected effect after an environment rebind.
  fillGearRows("special-rows",priorSpecial);
  const boundCurrent=()=>stillMatches() &&
    state.seasonGear===gear && state.seasonGearTargetIlevel===level;
  try {
    await restoreInstalledSeasonOptionCatalog({
      current_season_product:true,
      installed_season_game_build:build,
      installed_manifest_sha256:sha,
      user:{target:{ilevel:level}}},boundCurrent);
  }catch{
    if(boundCurrent())renderSeasonOptionCatalog(null);
  }
  if(!boundCurrent()){
    if(state.seasonGear===gear){
      state.seasonGearTargetIlevel=null;
      renderSeasonOptionCatalog(null);
    }
    $("season-verified-flask-status").textContent=
      "조회 중 영약·보석·기름 또는 시즌 조건이 변경되었습니다. 현재 구성을 다시 확인하세요.";
    return;
  }
  updateBudgetPreview();
  $("season-verified-flask-status").textContent=
    "정확한 영약·기본 4보석 설치본으로 연결했습니다. 장신구 선택을 확인한 뒤 "+
    "새 최적화를 계획할 수 있습니다. G/F 재측정은 하지 않았습니다.";
}
// One visible named-item selector per applicable weapon. Installed rows
// and source-only candidates express the SAME physical choice; only the
// existing server verifier and exact installed binding can authorize DPS.
function renderOilPreparationChoices(data) {
  if(typeof document.getElementById!=="function")return;
  const status=document.getElementById("oil-preparation-status");
  if(!status)return;
  const scoped=installedConsumableScopeMatches(data);
  const source=data?.oil_preparation_source;
  const rows=scoped&&source?.status==="OIL_PREPARATION_SOURCE_IDENTIFIED"?
    (source.items||[]).filter(row=>row.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"&&
      row.user_selectable===false&&Number.isSafeInteger(row.physical_item_id)&&
      row.physical_item_id>0):[];
  const installed=scoped&&data.status==="VERIFIED_INSTALLED_OIL_LOADOUTS"?
    (data.items||[]).filter(row=>/^[a-f0-9]{64}$/.test(row.installed_manifest_sha256||"")):[];
  let visibleCount=0;
  for(const [hand,id,physicalHand] of [["main","oil-preparation-main","main_hand"],
                                       ["off","oil-preparation-off","off_hand"]]){
    const node=$(id),prior=field("optimizer-oil-"+hand+"-id")||field("season-oil-"+hand+"-id");
    const choices=new Map();
    for(const row of rows){
      const name=row.official_name_ko||row.name_enUS;
      if(typeof name==="string"&&name.trim())
        choices.set(row.physical_item_id,{name,quality:row.source_quality_rank,
          effect:row.official_effect_ko||""});
    }
    for(const row of installed){
      const itemId=row.selected_oil_item_ids_by_hand?.[physicalHand];
      const name=row.oil_item_names_by_id?.[String(itemId)];
      if(Number.isSafeInteger(itemId)&&itemId>0&&typeof name==="string"&&name.trim())
        choices.set(itemId,{...choices.get(itemId),name,
          effect:row.oil_item_display_by_id?.[String(itemId)]?.official_effect_ko||
            choices.get(itemId)?.effect||""});
    }
    const applicable=hand==="main"||oilNeedsOffhand();
    const holder=document.getElementById("oil-choice-"+hand+"-field");
    if(holder)holder.hidden=!applicable||(hand==="off"&&!oilUseIntent);
    node.replaceChildren(option("","기름 선택"));
    if(hand==="main")node.appendChild(option("off",
      field("class-choice")==="shaman"?
        (field("spec")==="shaman/enhancement"?
          "직업 무기 강화 · 질풍/불꽃의 무기 (특성·APL)":
          "직업 무기 강화 · 불꽃의 무기 (특성·APL)"):"미사용"));
    const counts=new Map();
    for(const row of choices.values())counts.set(row.name,(counts.get(row.name)||0)+1);
    for(const [itemId,row] of [...choices].sort((a,b)=>a[1].name.localeCompare(b[1].name,"ko-KR")||a[0]-b[0])){
      // Distinct physical ranks are not collapsed by their translated name.
      const label=row.name+(counts.get(row.name)>1&&Number.isSafeInteger(row.quality)?
        " · 품질 "+row.quality:"");
      const opt=option(itemId,label);
      opt.dataset.choiceBaseName=row.name;opt.dataset.choiceQuality=String(row.quality??"");
      opt.dataset.choiceDetail=row.effect;opt.dataset.choiceItemId=String(itemId);
      node.appendChild(opt);
    }
    if(prior&&!choices.has(Number(prior))){
      const pending=option(prior,"현재 선택 (목록 확인 필요)");
      pending.disabled=true;node.appendChild(pending);
    }
    node.value=hand==="main"&&!oilUseIntent?"off":prior;
    // The main selector also owns the explicit no-oil choice, even before
    // any physical oil IDs become available.
    node.disabled=hand==="off"&&(!oilUseIntent||!applicable||(!choices.size&&!prior));
    if(applicable)visibleCount+=choices.size;
  }
  status.textContent=!oilUseIntent?
    (field("class-choice")==="shaman"?"기름 미사용 · 직업 강화는 특성과 기본 APL에 따릅니다.":"기름 미사용"):
    visibleCount?"필요한 확인은 계산 시작 시 진행합니다.":
    "시즌 환경 준비 후 선택";
  if(typeof designCompactConsumableStatus==="function")designCompactConsumableStatus(status);
}
// Ordinary named oil selection and history reuse consume the same row proof.
function oilIntentSourceRow(data,hand,value) {
  if(!installedConsumableScopeMatches(data)||!["main","off"].includes(hand)||
     (hand==="off"&&!oilNeedsOffhand())||!value)return null;
  const source=data.oil_preparation_source;
  const physicalHand=hand==="main"?"main_hand":"off_hand";
  const sourceRow=source?.status==="OIL_PREPARATION_SOURCE_IDENTIFIED"?
    (source.items||[]).find(x=>String(x.physical_item_id)===value &&
      x.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY" && x.user_selectable===false):null;
  const installedRow=data.status==="VERIFIED_INSTALLED_OIL_LOADOUTS"?
    (data.items||[]).find(x=>/^[a-f0-9]{64}$/.test(x.installed_manifest_sha256||"")&&
      String(x.selected_oil_item_ids_by_hand?.[physicalHand])===value):null;
  return sourceRow||installedRow||null;
}
function chooseOilPreparationCandidate(hand) {
  const data=state.oilCatalog;
  const value=field("oil-preparation-"+hand);
  if(!installedConsumableScopeMatches(data) ||
     !["main","off"].includes(hand) ||
     (hand==="off"&&!oilNeedsOffhand()))return;
  const row=oilIntentSourceRow(data,hand,value);
  if(value&&(!/^[1-9][0-9]*$/.test(value)||!row))return;
  // Clicking the same named selection is not a new environment request.
  if(value&&value===field("optimizer-oil-"+hand+"-id")&&
     $("oil_"+hand).checked&&oilUseIntent)return;
  // If the user did not separately select F, retain ONLY the physical F
  // of the current exact verified installation. Never choose a first item
  // from the flask menu, and never copy a numeric budget into a new variant.
  if(row&&!field("season-selected-flask-id")){
    const activeSha=state.seasonGear?.installed_manifest_sha256;
    const active=(data.verified_gem_installs||[]).filter(x=>
      /^[a-f0-9]{64}$/.test(activeSha||"") &&
      x.installed_manifest_sha256===activeSha &&
      Number.isSafeInteger(x.flask_item_id)&&x.flask_item_id>0);
    if(active.length===1)
      $("season-selected-flask-id").value=String(active[0].flask_item_id);
  }
  state.oilSelectionTouched=true;
  // Intent only; revoke old readiness. Existing Build independently checks
  // actual hand, ilvl, ID/token, static O and the exact F/J installation.
  $("season-oil-"+hand+"-id").value=row?value:"";
  $("optimizer-oil-"+hand+"-id").value=row?value:"";
  $("oil_"+hand).checked=Boolean(row);
  // The use/off control owns that explicit intent, not a cleared hand.
  if(row)oilUseIntent=true;
  $("optimizer-oil-loadout").value="";
  // The old O=0 exact budget cannot own a new physical oil request.
  // Retain its explicit F selection, but drop the incompatible install bind.
  $("season-verified-budget").value="";
  state.verifiedExistingBudget=null;
  state.seasonGearTargetIlevel=null;
  syncOilUseToggle();updateBudgetPreview();
  buttonState(state.running,state.longrunResultReady);
  setNotice("선택한 기름은 계산 시작 시 적용 조건을 확인합니다.");
}
function renderInstalledOilLoadouts(data,{preserveRequestIntent=false}={}) {
  state.oilCatalog=data;
  const selector=$("optimizer-oil-loadout");
  selector.replaceChildren(option("","기름 사용 안 함 (O=0)"));
  const form=selectedWeaponForm(field("spec"));
  const offAllowed=form==="dual_one_hand"||form==="dual_two_hand";
  state.oilLoadouts=[];
  if(installedConsumableScopeMatches(data) &&
     data.status==="VERIFIED_INSTALLED_OIL_LOADOUTS") {
    for(const item of data.items||[]) {
      const ids=item.selected_oil_item_ids_by_hand||{};
      if(!/^[a-f0-9]{64}$/.test(item.installed_manifest_sha256||"") ||
         !Object.keys(ids).length||Object.keys(ids).length>2||
         (ids.off_hand&&!offAllowed)||
         Object.values(ids).some(v=>!Number.isSafeInteger(v)||v<=0))continue;
      state.oilLoadouts.push(item);
      selector.appendChild(option(item.installed_manifest_sha256,
        item.display_name+" · 설치 확인"));
    }
  }
  const current={};
  for(const [hand,id] of [["main_hand","optimizer-oil-main-id"],
                          ["off_hand","optimizer-oil-off-id"]]) {
    if(field(id))current[hand]=Number(field(id));
  }
  const exact=state.oilLoadouts.find(item=>{
    const ids=item.selected_oil_item_ids_by_hand;
    return Object.keys(ids).length===Object.keys(current).length&&
      Object.entries(ids).every(([hand,id])=>current[hand]===id);
  });
  selector.value=exact?.installed_manifest_sha256||"";
  const count=state.oilLoadouts.length;
  // The selected environment already owns its O intent. Merely publishing
  // the verified catalogue must not launch another exact-variant binding.
  const defaultOilChosen=preserveRequestIntent?false:tryApplyDefaultOil();
  if(preserveRequestIntent)syncOilUseToggle();
  renderOilPreparationChoices(data);
  // A missing installed choice must be discoverable without opening the
  // expert ItemID panel. Do not open anything on a deliberate O=0 choice.
  if(typeof document.getElementById==="function" && oilUseIntent &&
     !selectedFullVerifiedOil()){
    const panel=document.getElementById("env-oil-options");
    const prepare=document.getElementById("oil-preparation-panel");
    if(panel)panel.open=true;
    if(prepare&&!count&&data?.oil_preparation_source?.status===
       "OIL_PREPARATION_SOURCE_IDENTIFIED")prepare.open=true;
  }
  $("optimizer-oil-loadout-status").textContent=count?
    "이 PC에 봉인된 "+count+"개 기름 조합 · 저장된 게임 빌드 "+
    data.game_build+" / ilvl "+data.target_ilevel+
    " · 실제 시즌·무기 적용은 실행 때 재검증":
    "현재 조건에 검증된 기름 조합이 없습니다. 아래에서 이름으로 검증할 기름을 선택하거나 "+
    "무기 기름을 ‘미사용’으로 변경하세요.";
  return defaultOilChosen;
}
// The local menu response is keyed by build/ilevel, not specialization.
// fillDefault already re-filtered oil by the current weapon form; reuse that
// same response for F/track and gem choices. Finish the exact auto-oil bind
// from the FIRST render (a second render loses its new-selection signal).
// Preparation/start still validates the exact installation server-side.
async function refreshCharacterConsumables(defaultOilChosen=false) {
  const data=state.oilCatalog;
  if(!data||!validTargetIlevel())return;
  if(!installedConsumableScopeMatches(data))
    return refreshInstalledOilLoadouts();
  renderInstalledFlaskChoices(data);
  if(defaultOilChosen)await bindUniqueInstalledOilVariant();
}
async function refreshInstalledOilLoadouts({stillMatches=null,preserveRequestIntent=false,onProjection=null}={}) {
  // withBusy skips overlapping change handlers, but the user may still edit
  // build/ilevel during the local GET. Retry that exact new scope ONCE;
  // never publish an older F/J/O list for the current controls.
  for(let attempt=0;attempt<2;attempt++) {
    const ilevel=valueInt("ilevel");
    const build=field("season-game-build") ||
      state.verifiedInstalledBuildFromThisPage||state.flaskPreparationBuildFromThisPage;
    const extra=build?"&game_build="+encodeURIComponent(build):"";
    let data,readError;
    try {
      data=await api("/api/v1/verified-oil-loadouts?ilevel="+ilevel+extra);
    }catch(error){readError=error;}
    const currentBuild=field("season-game-build") ||
      state.verifiedInstalledBuildFromThisPage||state.flaskPreparationBuildFromThisPage;
    // An owning Build must not publish (or retry) against a new user
    // request. Outside Build retain the existing one-retry read contract.
    if(stillMatches&&!stillMatches())return;
    if(valueInt("ilevel")!==ilevel || currentBuild!==build) {
      if(stillMatches)return;
      if(attempt===0)continue;
      // Repeated edits are not grounds for unbounded HTTP or stale approval.
      renderInstalledOilLoadouts(null);
      renderInstalledFlaskChoices(null);
      setNotice("검증 영약·기름 조회 중 시즌/ilvl이 다시 변경되었습니다. 현재 조건에서 목록을 새로 조회하세요.");
      return;
    }
    if(readError)throw readError;
    // Both selectors consume the SAME exact local installed receipt list.
    // v579: a unique default-on oil must bind its exact verified F/J/O
    // install SHA, not just fill the visible physical ItemID boxes.
    const defaultOilChosen=renderInstalledOilLoadouts(data,{preserveRequestIntent});
    renderInstalledFlaskChoices(data,{preserveRequestIntent});
    // One existing GET also carries the independent source-only food/potion
    // menu. Never overwrite a current exact installed menu with a draft.
    const approved=state.options?.current_season_product_choices;
    const exactOptional=approved?.installed_manifest_sha256&&
      approved.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256&&
      verifiedInstalledGearScopeMatchesRun(currentBuild,ilevel);
    // The existing GET carries common enchant intent as well. Do not
    // replace an exact catalogue or redo its installed proof.
    const scope=state.seasonOptionCatalogScope;
    const exactEnchant=scope?.build===currentBuild&&scope?.level===ilevel&&
      scope?.sha===state.seasonGear?.installed_manifest_sha256&&
      verifiedInstalledGearScopeMatchesRun(currentBuild,ilevel);
    if(!exactEnchant&&(data?.enchant_preparation_source||state.commonEnchantPreparationShown))
      renderSeasonOptionCatalog(null,exactOptional);
    else if(!exactOptional&&(data?.optional_preparation_source||state.optionalPreparationMenu))
      syncInstalledOptionalConsumables(null);
    // The ordinary common-environment entry can discover automatic
    // defaults. Its owner may adopt only this synchronous projection;
    // edits during the GET or following binding are still guarded.
    if(onProjection)onProjection();
    if(defaultOilChosen)await bindUniqueInstalledOilVariant();
    return;
  }
}
function chooseInstalledOilLoadout() {
  const chosen=state.oilLoadouts.find(item=>
    item.installed_manifest_sha256===field("optimizer-oil-loadout"));
  const ids=chosen?.selected_oil_item_ids_by_hand||{};
  oilUseIntent=Boolean(chosen);
  $("oil_main").checked=Boolean(ids.main_hand);
  $("oil_off").checked=Boolean(ids.off_hand);
  $("optimizer-oil-main-id").value=ids.main_hand??"";
  $("optimizer-oil-off-id").value=ids.off_hand??"";
  // A deliberate installed selection replaces earlier preparation intent.
  for(const hand of ["main","off"]){
    const node=$("season-oil-"+hand+"-id");
    if(node)node.value="";
    const menu=$("oil-preparation-"+hand);
    if(menu)menu.value="";
  }
  oilCompatibility();
  syncOilUseToggle();
}
// A selected verified oil is an O intent, not authority to guess a
// different J/F v212 install. Only one already sealed ordinary four-gem
// combination can be rebound here; other variants use the existing
// explicit user-variant Environment Build. No G/F Native is started.
async function bindUniqueInstalledOilVariant() {
  const menuSha=field("optimizer-oil-loadout");
  const candidate=state.oilLoadouts.find(x=>x.installed_manifest_sha256===menuSha);
  if(!candidate)return;
  // Grouped oil menu SHA is not the exact F/J/O layout identity.
  if(valueInt("season-target-socket-count")!==4||
     field("season-existing-special-gem-id")){
    if(selectedFullVerifiedOil()!==candidate){
      state.seasonGearTargetIlevel=null;
      setNotice("현재 기름 선택과 검증 목록이 일치하지 않습니다. 다시 선택하세요.");
      return;
    }
    return rebindSelectedGemLayout();
  }
  const build=field("season-game-build")||
    state.verifiedInstalledBuildFromThisPage;
  const level=valueInt("ilevel");
  const flask=field("season-selected-flask-id");
  const track=field("spec")==="warrior/fury"&&!$("manual-t-mode").checked?
    "fury_dual_2h":"general";
  // New server responses retain each exact verified F/G/J install.
  // Legacy grouped responses remain usable only when unambiguous.
  const variants=Array.isArray(candidate.verified_variants)?
    candidate.verified_variants:
    candidate.verified_variant_count===1?[candidate]:[];
  const complete=variants.length===candidate.verified_variant_count &&
    new Set(variants.map(v=>v.installed_manifest_sha256)).size===variants.length;
  const matches=complete?variants.filter(v=>
    /^[a-f0-9]{64}$/.test(v.installed_manifest_sha256||"") &&
    v.ordinary_four_gem_profile===true &&
    (!flask||Number(flask)===v.verified_flask_item_id) &&
    (v.reference_G_track||"general")===track):[];
  // Never guess between different F/J installs or replace an explicit F.
  const current=matches.find(v=>v.installed_manifest_sha256===
    state.seasonGear?.installed_manifest_sha256);
  // A current SHA alone is not proof that conflicting same-intent installs
  // are interchangeable for a new calculation. Historical replay is separate.
  const equivalent=matches.length>1&&matches[0].automatic_reuse_group&&
    matches.every(row=>row.automatic_reuse_group===matches[0].automatic_reuse_group);
  const exact=matches.length===1?matches[0]:equivalent?
    current||matches.find(row=>row.installed_manifest_sha256===matches[0].automatic_reuse_group):null;
  const sha=exact?.installed_manifest_sha256;
  const eligible=Boolean(exact) &&
    valueInt("season-target-socket-count")===4 &&
    !field("season-existing-special-gem-id") &&
    installedConsumableScopeMatches(state.oilCatalog) &&
    fullVerifiedOilMatch(candidate) &&
    /^\d+(?:\.\d+){3}$/.test(build||"");
  if(!eligible){
    // Do not select the first same-oil SHA when F or J differs.
    state.seasonGearTargetIlevel=null;
    updateBudgetPreview();
    setNotice("선택 기름의 F/J·보석 조합이 둘 이상이거나 현재 조건과 다릅니다. "+
      "‘선택 환경 검증·준비’에서 정확한 구성을 검증한 후 실행하세요.");
    return;
  }
  return bindExactInstalledGearVariant({sha,build,level,
    stillMatches:()=>field("optimizer-oil-loadout")===menuSha &&
      (field("spec")==="warrior/fury"&&!$("manual-t-mode").checked?
       "fury_dual_2h":"general")===track});
}
// Share the exact-SHA gear/options binding with other installed F/J/O layouts.
async function bindExactInstalledGearVariant({sha,build,level,stillMatches}) {
  if(!stillMatches())return false;
  if(verifiedInstalledGearScopeMatchesRun(build,level)&&
     state.seasonGear.installed_manifest_sha256===sha){
    syncOilUseToggle();
    return true;
  }
  const scope=seasonBuildInputScope(true);
  state.seasonGearTargetIlevel=null;
  const gear=await api("/api/v1/season-gear?game_build="+
    encodeURIComponent(build)+"&target_ilevel="+level+
    "&installed_manifest_sha256="+sha);
  if(seasonBuildInputScope(true)!==scope || !stillMatches()){
    setNotice("설치 장비 조회 중 기름·F/J·보석 또는 시즌 선택이 변경되었습니다. "+
      "현재 조건으로 다시 검증하세요.");
    return false;
  }
  if(gear.status!=="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY"||
     gear.source_scope!=="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"||
     gear.season_build!==build||gear.installed_manifest_sha256!==sha)
    throw Error("VERIFIED_OIL_EXACT_INSTALLED_GEAR_UNAVAILABLE");
  const oldTrinkets=[field("trinket1"),field("trinket2")];
  const oldSpecial=Array.from($("special-rows").querySelectorAll(".gear-row"))
    .map(row=>{
      const read=name=>row.querySelector('[data-field="'+name+'"]')?.value||"";
      return {slot:read("slot"),item_id:Number(read("item_id")),
              ...(read("ilevel")?{ilevel:Number(read("ilevel"))}:{}),
        option_source_build:row.dataset?.optionSourceBuild??state.seasonGear?.season_build??"",
        option_source_level:row.dataset?.optionSourceLevel??String(read("ilevel")||state.seasonGearTargetIlevel||field("ilevel")),
        options:{bonus_id:read("bonus_id"),
                 redirected_base_stats:read("redirected_base_stats")}};
    }).filter(x=>Number.isSafeInteger(x.item_id)&&x.item_id>0);
  installSeasonGearHints(gear);
  state.seasonGearTargetIlevel=level;
  setTrinketSelection("trinket1",oldTrinkets[0],true);
  setTrinketSelection("trinket2",oldTrinkets[1],true);
  fillGearRows("special-rows",oldSpecial);
  const boundCurrent=()=>seasonBuildInputScope(true)===scope && stillMatches() &&
    state.seasonGear===gear && state.seasonGearTargetIlevel===level;
  try{
    await restoreInstalledSeasonOptionCatalog({
      current_season_product:true,
      installed_season_game_build:build,
      installed_manifest_sha256:sha,
      user:{target:{ilevel:level}}},boundCurrent);
  }catch(error){if(boundCurrent())renderSeasonOptionCatalog(null);}
  if(!boundCurrent()){
    if(state.seasonGear===gear){
      state.seasonGearTargetIlevel=null;
      renderSeasonOptionCatalog(null);
    }
    setNotice("설치 선택 목록 조회 중 환경 조건이 변경되었습니다. 현재 조건으로 다시 확인하세요.");
    return false;
  }
  syncOilUseToggle();
  updateBudgetPreview();
  setNotice("현재 선택과 일치하는 검증 설치본으로 장비 목록을 연결했습니다. "+
    "추가 G/F Native는 실행하지 않았습니다.");
  return true;
}
function matchingInstalledGemVariants({allowPendingOil=false}={}) {
  const data=state.oilCatalog;
  if(!installedConsumableScopeMatches(data))return [];
  const rows=Array.isArray(data.verified_gem_installs)?data.verified_gem_installs:[];
  const active=rows.find(v=>v.installed_manifest_sha256===
    state.seasonGear?.installed_manifest_sha256);
  const explicit=field("season-selected-flask-id");
  const flask=explicit?Number(explicit):active?.flask_item_id;
  if(!Number.isSafeInteger(flask)||flask<=0)return [];
  const oils={};
  if(oilUseIntent){
    const verified=selectedFullVerifiedOil();
    // Default-on without any physical oil selection can prepare an O=0
    // gem layout; buttonState/buildRequest still enforce oil before DPS.
    // Never substitute O=0 for an explicitly requested unverified oil.
    if(!verified && (!allowPendingOil||explicitOilPreparationRequested()))return [];
    if(verified)
      for(const [hand,id,advanced] of [["main_hand","optimizer-oil-main-id","season-oil-main-id"],
                                      ["off_hand","optimizer-oil-off-id","season-oil-off-id"]]){
        // A pending advanced preparation ID cannot be silently replaced by
        // an older runtime oil ID on the same physical hand.
        if(field(advanced)&&field(advanced)!==field(id))return [];
        if(field(id))oils[hand]=Number(field(id));
      }
  }
  const track=field("spec")==="warrior/fury"&&!$("manual-t-mode").checked?
    "fury_dual_2h":"general";
  return rows.filter(v=>{
    const ids=v.selected_oil_item_ids_by_hand||{};
    const selectedSpec=field("spec");
    const exactTrack=v.socket_profile_spec==="warrior/fury"?"fury_dual_2h":track;
    // Manual T does not require switching an already bound Fury G track.
    // Do not widen candidate selection to another ambiguous installed SHA.
    const activeManualFury=selectedSpec==="warrior/fury"&&$("manual-t-mode").checked&&
      v.reference_G_track==="fury_dual_2h"&&v.installed_manifest_sha256===active?.installed_manifest_sha256;
    return /^[a-f0-9]{64}$/.test(v.installed_manifest_sha256||"") &&
      weaponLayoutMatches(weaponLayoutScope(selectedSpec),v.socket_profile_spec) &&
      v.flask_item_id===flask && (v.reference_G_track===exactTrack||activeManualFury) &&
      Number.isSafeInteger(v.socket_total)&&v.socket_total>=4&&v.socket_total<=64 &&
      (v.special_gem_id===null ||
       Number.isSafeInteger(v.special_gem_id)&&v.special_gem_id>0&&v.socket_total>=4) &&
      Object.keys(ids).length===Object.keys(oils).length &&
      Object.entries(ids).every(([hand,id])=>oils[hand]===id);
  });
}
// Source preparation is a narrower display/intent authority, not an
// installed environment. An actual current-build lookup can establish it
// before G/J/F/O installation, just as for the existing flask preparation.
function gemPreparationScopeMatches(data){
  if(installedConsumableScopeMatches(data))return true;
  return !field("season-game-build")&&
    !state.verifiedInstalledBuildFromThisPage&&
    data?.schema==="v113_verified_installed_oil_loadouts_v1"&&
    /^\d+(?:\.\d+){3}$/.test(data.game_build||"")&&
    data.game_build===state.flaskPreparationBuildFromThisPage&&
    Number(data.target_ilevel)===Number(field("ilevel"));
}
// Both ordinary and Addon A select physical intent, not an installed SHA.
function gemIntentNames(){
  const names=new Map();
  const data=state.oilCatalog;
  // Named current-source choices can be selected independently of sockets.
  // Preparation-only rows express intent; they never admit a runtime effect.
  const prep=gemPreparationScopeMatches(data)?data.gem_preparation_source:null;
  if(prep?.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY")
    for(const row of prep.items||[]){
      const id=row.physical_item_id,name=row.official_name_ko||row.source_name;
      if(Number.isSafeInteger(id)&&id>0&&typeof name==="string"&&name.trim()&&
         row.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"&&row.user_selectable===false)
        names.set(id,{name,effect:row.official_effect_ko||"",fallback:row.source_effect_display||""});
    }
  for(const row of matchingInstalledGemVariants({allowPendingOil:true})){
    const id=row.special_gem_id,name=row.official_name_ko;
    if(Number.isSafeInteger(id)&&id>0&&typeof name==="string"&&name.trim())
      names.set(id,{name,effect:row.official_effect_ko||names.get(id)?.effect||"",
        fallback:row.source_effect_display||names.get(id)?.fallback||""});
  }
  return names;
}
// User chooses a physical gem, never an installation, revision or budget.
function renderVerifiedGemChoices(){
  if(typeof document!=="object"||typeof document.getElementById!=="function")return;
  const selector=document.getElementById("season-verified-special-gem");
  if(!selector||typeof selector.replaceChildren!=="function")return;
  const special=field("season-existing-special-gem-id");
  const names=gemIntentNames();
  selector.replaceChildren(option("none","특수보석 미사용"));
  for(const [id,row] of [...names].sort((a,b)=>a[1].name.localeCompare(b[1].name,"ko-KR")||a[0]-b[0])){
    const opt=option("gem:"+id,row.name);
    opt.dataset.choiceBaseName=row.name;
    opt.dataset.choiceDetail=row.effect;opt.dataset.choiceFallbackDetail=row.fallback||"";
    if(row.fallback)opt.dataset.choiceFallbackSource="simc_gem_source";
    opt.dataset.choiceItemId=String(id);
    selector.appendChild(opt);
  }
  if(special&&!names.has(Number(special))){
    const prior=option("gem:"+special,"현재 선택 (목록 확인 필요)");
    prior.disabled=true;selector.appendChild(prior);
  }
  selector.value=special?"gem:"+special:"none";
  // Always allow clearing a prior selection.
  selector.disabled=names.size===0&&!special;
}
async function reuseVerifiedGemVariant(requestedSha=null){
  const special=field("season-existing-special-gem-id");
  const sockets=valueInt("season-target-socket-count");
  const rows=matchingInstalledGemVariants({allowPendingOil:requestedSha===null}).filter(v=>
    v.special_gem_id===(special?Number(special):null)&&v.socket_total===sockets);
  const active=rows.find(v=>v.installed_manifest_sha256===
    state.seasonGear?.installed_manifest_sha256);
  const explicit=requestedSha===null?[]:rows.filter(v=>
    v.installed_manifest_sha256===requestedSha);
  if(requestedSha!==null&&explicit.length!==1){
    state.seasonGearTargetIlevel=null;
    throw Error("선택한 검증 설치본이 현재 구성과 일치하지 않습니다. 다시 선택하세요.");
  }
  if(!rows.length)return false;
  const equivalent=rows.length>1&&rows[0].automatic_reuse_group&&
    rows.every(v=>v.automatic_reuse_group===rows[0].automatic_reuse_group);
  const chosen=requestedSha!==null?explicit[0]:rows.length===1?rows[0]:
    equivalent?active||rows.find(v=>v.installed_manifest_sha256===rows[0].automatic_reuse_group):null;
  if(!chosen){
    state.seasonGearTargetIlevel=null;
    throw Error("같은 보석 구성의 환경 데이터가 여러 개입니다. 내부 정합성 확인이 필요합니다. 새 계산은 시작하지 않았습니다.");
  }
  const sha=chosen.installed_manifest_sha256;
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  const level=valueInt("ilevel");
  const bound=await bindExactInstalledGearVariant({sha,build,level,
    stillMatches:()=>matchingInstalledGemVariants({allowPendingOil:requestedSha===null}).some(v=>
      v.installed_manifest_sha256===sha&&
      v.special_gem_id===(field("season-existing-special-gem-id")?
        Number(field("season-existing-special-gem-id")):null)&&
      v.socket_total===valueInt("season-target-socket-count"))});
  // An attempted but stale read is NOT a cache miss. Do not fall through
  // to an automatic Build after the user has changed the request scope.
  if(!bound)throw Error("보석 구성 조회 중 선택 조건이 변경되었습니다. 다시 선택하세요.");
  return true;
}
// Existing ordinary-budget selector cannot own expanded gem layouts.
async function rebindSelectedGemLayout(){
  $("season-verified-budget").value="";
  state.verifiedExistingBudget=null;
  if(await reuseVerifiedGemVariant())return true;
  state.seasonGearTargetIlevel=null;
  setNotice("선택한 영약·보석·기름 구성은 계산 시작 시 준비합니다.");
  return false;
}
// A source-identified physical gem is a selectable intent, not a runtime
// admission. Share the same check with ordinary and historical draft input.
function specialGemIntentAvailable(id){
  const source=state.oilCatalog?.gem_preparation_source;
  return matchingInstalledGemVariants({allowPendingOil:true}).some(v=>
    v.special_gem_id===id) ||
    (gemPreparationScopeMatches(state.oilCatalog)&&
      source?.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"&&
      (source.items||[]).some(r=>r.physical_item_id===id&&
        r.user_selectable===false&&r.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"));
}
async function chooseVerifiedGem(){
  const value=field("season-verified-special-gem");
  if(!value)return;
  if(value!=="none"){
    const match=/^gem:([1-9][0-9]*)$/.exec(value);
    if(!match)return;
    if(!specialGemIntentAvailable(Number(match[1]))){renderVerifiedGemChoices();return;}
    $("season-existing-special-gem-id").value=match[1];
  }else $("season-existing-special-gem-id").value="";
  $("season-verified-budget").value="";
  state.verifiedExistingBudget=null;
  updateSeasonSocketBreakdown();
  updateBudgetPreview();
  // Socket count belongs to the user. Never silently increase it.
  if(field("season-existing-special-gem-id")&&valueInt("season-target-socket-count")<4){
    state.seasonGearTargetIlevel=null;
    setNotice("전체 소켓 수는 4~64개여야 합니다.");
    renderVerifiedGemChoices();
    return;
  }
  try{
    if(!await reuseVerifiedGemVariant()){
      state.seasonGearTargetIlevel=null;
      setNotice("선택한 보석 구성은 계산 시작 시 준비합니다.");
    }
  }finally{renderVerifiedGemChoices();}
}
function refreshPrimaryEnchantChoices(){
  const spec=field("spec");
  for(const id of ["env-enchant-helm","env-enchant-neck","env-enchant-shoulders",
      "env-enchant-back","env-enchant-chest","env-enchant-wrists","env-enchant-hands",
      "env-enchant-waist","env-enchant-legs","env-enchant-boots"]){
    const select=$(id);if(!select)continue;
    for(const opt of Array.from(select.options)){
      if(!opt.dataset.primaryDisplaySpecs)continue;
      const mismatch=Boolean(spec&&!opt.dataset.primaryDisplaySpecs.split(",").includes(spec));
      // Only these ordinary armor option rows are owned by this advisory.
      // Historical and independently disabled choices remain disabled.
      opt.disabled=opt.dataset.primaryOriginalDisabled==="true"||mismatch;
    }
    searchChoices.get(select)?.sync();
  }
}
function runeCompatibility() {
  const key=field("spec");
  const isDK=key.startsWith("deathknight/");
  $("dk-runeforge-panel").hidden=!isDK;
  // Same original input owners, different visible field for DK. Hidden
  // ordinary weapon options must never leak into a new rune selection.
  for(const id of ["ordinary-main-enchant-field","ordinary-off-enchant-field"]){
    const node=$(id);if(node)node.hidden=isDK;
  }
  for(const id of ["dk-main-enchant-field","dk-off-enchant-field"]){
    const node=$(id);if(node)node.hidden=!isDK;
  }
  if(isDK){
    for(const id of ["env-enchant-weapon","env-enchant-offhand"]){
      const node=$(id);if(node)node.value="";
    }
    const mirror=$("season_enchant_other");
    if(mirror&&/^(?:main_hand|off_hand):/.test(mirror.value))mirror.value="";
  }
  const form=selectedWeaponForm(key);
  const dual=form==="dual_one_hand";
  const sourceReady=state.dkRuneIds.size>0;
  const main=$("dk_rune_main"),off=$("dk_rune_off");
  if(!isDK)main.value="";
  if(!isDK||(form&&!dual))off.value="";
  main.disabled=!isDK||(!sourceReady&&!main.value);
  // An unavailable gear catalogue is not evidence of a single weapon.
  // Preserve an unresolved off-hand intent for clearing/rechecking only.
  off.disabled=!isDK||(!dual&&!off.value)||(!sourceReady&&!off.value);
}
// The existing representative weapon form, not the class name, owns
// whether the second hand can accept a permanent weapon enchant.
// Keep historical intent clearable, never authorize a nonweapon offhand.
function syncOffhandEnchantAvailability(){
  const node=$("env-enchant-offhand"),mirror=$("season_enchant_other");
  if(!node)return;
  if(field("spec").startsWith("deathknight/"))runeCompatibility();
  const form=selectedWeaponForm(field("spec"));
  const dual=form==="dual_one_hand"||form==="dual_two_hand";
  const applicable=dual;
  const approved=state.installedOtherE0Choices;
  const update=opt=>{
    if(!opt.value||!opt.value.startsWith("off_hand:"))return;
    opt.disabled=!applicable||opt.dataset?.historic==="true"||
      (!approved?.has(opt.value)&&opt.dataset?.preparation!=="true");
  };
  for(const opt of Array.from(node.options))update(opt);
  if(mirror)for(const opt of Array.from(mirror.options))update(opt);
  const available=Array.from(node.options).some(o=>o.value&&!o.disabled);
  const empty=Array.from(node.options).find(o=>!o.value);
  if(empty)empty.textContent=available?"마법부여 미사용":node.value?"선택 해제":
    form&&!dual?"마법부여 불가":"마법부여 확인 필요";
  node.disabled=!available&&!node.value;
  if(mirror?.value?.startsWith("off_hand:")&&!available)mirror.value="";
}
function craftSlot(item) {
  if(item.slot_hint)return item.slot_hint;
  if(item.inventory_type===11)return "finger1";
  if(item.inventory_type===20)return "chest";
  return null;
}
function craftMetadata() {
  const result={...(state.seasonGear?.embellishments??state.options?.embellishments??{})};
  // UI choice key only; it is never serialized as a SimC embellishment.
  for(const item of state.seasonGear?.choices?.selectable_stat_craft||[]){
    const proof=item.inherent_crafted_input;
    if(proof?.basis!=="SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL"||
       !item.compatible_dps_specs?.includes(field("spec")))continue;
    result["inherent_craft_"+item.item_id]={name:(item.name_ko||item.name)+" (고유 장식)",
      item_ids:[item.item_id],inherent:true};
  }
  return result;
}
function craftedLevelPlaceholder(cap){
  return cap===null?"직접 입력":"자동 "+cap;
}
function currentCraftedDefaultIlevel(){
  const gear=state.seasonGear,proof=gear?.season_crafting_default;
  const level=proof?.crafted_default_ilevel;
  return proof?.game_build===gear?.season_build&&
    proof?.crafted_default_status==="MATCHED_MYTH_CURRENCY_CRAFTING_RANGE"&&
    Number.isSafeInteger(level)&&level>=1&&level<=1000?level:null;
}
// A blank crafted level depends on season CurrencyTypes, not on the
// selected F/J/O layout or the user's target minus a fixed offset.
async function prepareMissingCraftedDefault(){
  const gear=state.seasonGear,level=Number(field("ilevel"));
  if(currentCraftedDefaultIlevel()!==null)return;
  const rows=Array.from($("crafted-rows")?.querySelectorAll(".gear-row")||[]);
  const read=(row,name)=>row.querySelector('[data-field="'+name+'"]')?.value||"";
  const needsLevel=()=>rows.some(row=>read(row,"slot")&&read(row,"embellishment")&&
    read(row,"stat_a")&&read(row,"stat_b")&&!read(row,"ilevel"));
  if(!needsLevel()||!verifiedInstalledGearScopeMatchesRun(gear?.season_build,level))return;
  // A completed source observation for the same build is authoritative
  // even when ambiguous/missing; don't rescan it for every optimizer click.
  if(gear.season_crafting_default?.game_build===gear.season_build&&
     /^[a-f0-9]{64}$/.test(gear.season_crafting_default?.currency_csv_sha256||""))return;
  const params=new URLSearchParams({game_build:gear.season_build,target_ilevel:String(level),
    installed_manifest_sha256:gear.installed_manifest_sha256,
    refresh_embellishments:"false",crafting_default_only:"true"});
  const data=await api("/api/v1/season-gear/refresh?"+params.toString(),
    {method:"POST",payload:{}});
  if(state.seasonGear!==gear||Number(field("ilevel"))!==level||
     state.seasonGearTargetIlevel!==level||
     !verifiedInstalledGearScopeMatchesRun(gear.season_build,level))
    throw Error("USER_CRAFT_SOURCE_SCOPE_CHANGED");
  if(data?.schema!=="season_selectable_gear_refresh_v1"||
     data.status!=="SEASON_CRAFTING_DEFAULT_SOURCE_CHECKED"||
     data.season_build!==gear.season_build||data.target_ilevel!==level||
     data.installed_manifest_sha256!==gear.installed_manifest_sha256||
     data.source_catalog_manifest_sha256!==gear.source_catalog_manifest_sha256||
     data.native_calls_now!==0||data.budget_rebuilt!==false)
    throw Error("USER_CRAFT_SOURCE_RESPONSE_MISMATCH");
  const proof=data.season_crafting_default;
  if(proof?.game_build===gear.season_build){
    gear.season_crafting_default=proof;
    refreshCraftChoices();
  }
  // selectedGear retains the original input/source validation, including
  // the explicit-level escape when source evidence remains unavailable.
}
function refreshCraftChoices(){
  const rows=Array.from($("crafted-rows")?.querySelectorAll(".gear-row")||[]);
  if(!rows.length)return;
  const matrix=craftChoiceMatrix();
  for(const row of rows){
    syncCraftRow(row,true,matrix);
    const level=row.querySelector('[data-field="ilevel"]');
    const cap=currentCraftedDefaultIlevel();
    if(level){
      level.placeholder=craftedLevelPlaceholder(cap);
      level.title=cap===null?"시즌 제작 기본 레벨 미확인 · 아이템 레벨 직접 입력":
        "비우면 검증된 시즌 제작 레벨 "+cap+" 적용";
    }
  }
  refreshCraftSlotAvailability();
  refreshCraftLimitOptions();
  syncSearchChoices();
}
function chosenCraft(slot,exactItemId=null,token=null,metadata=null) {
  const family=classArmor[field("spec").split("/")[0]];
  const rows=state.seasonGear?.choices?.selectable_stat_craft||[];
  const meta=token?(metadata||craftMetadata())[token]:null;
  if(token&&!meta)return null;
  const valid=rows.filter(item=>{
    if(meta&&!meta.inherent&&
       item.inherent_crafted_input?.basis==="SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL")return false;
    if(meta?.item_ids){
      const spec=field("spec");
      const form=selectedWeaponForm(spec);
      const inventory=state.seasonGear?.selected_slot_inventory?.[form]?.[slot]||[];
      return meta.item_ids.includes(item.item_id)&&inventory.includes(item.inventory_type)
        &&item.compatible_dps_specs?.includes(spec);
    }
    if(item.class_id!==4)return false;
    const actual=craftSlot(item);
    if(slot==="finger2") {
      if(actual!=="finger1")return false;
    } else if(actual!==slot)return false;
    return item.subclass_id===family ||
      (["back","finger1","finger2","neck"].includes(slot) &&
       (item.subclass_id===0||slot==="back"&&item.subclass_id===1));
  }).sort((a,b)=>a.item_id-b.item_id);
  return exactItemId===null?(valid[0]||null):
    (valid.find(item=>item.item_id===exactItemId)||null);
}
// Restored hidden options belong to the exact physical gear selection.
// Editing a different item must not carry over the old catalyst/bonus IDs.
// A level edit invalidates the old bonus list, not a same-item catalyst link.
function syncGearOptionOwnership(row,reset=false) {
  const node=name=>row.querySelector('[data-field="'+name+'"]');
  const read=name=>node(name)?.value||"";
  const craft=row.dataset.group==="crafted-rows";
  const craftScope=craft?JSON.stringify([read("slot"),read("embellishment")]):"";
  // A restored historical explicit ID is retained for the same craft.
  // Editing the recipe/slot returns to automatic source-derived choice.
  if(!reset&&craft&&row.dataset.optionCraftScope!==undefined&&
     row.dataset.optionCraftScope!==craftScope){
    const id=node("item_id");if(id)id.value="";
  }
  const item=read("item_id");
  const bonusScope=JSON.stringify([item,read("ilevel"),
    ...(craft?[read("slot"),read("embellishment"),read("stat_a"),read("stat_b")]:[])]);
  if(!reset){
    if(!craft&&!item&&row.dataset.optionItem){
      // A deliberate deselection clears the entire optional row.
      for(const name of ["slot","ilevel","bonus_id","redirected_base_stats"]){
        const control=node(name);
        if(control)control.value="";
      }
    }
    if(row.dataset.optionItem!==item){
      const redirect=node("redirected_base_stats");
      if(redirect)redirect.value="";
    }
    if(row.dataset.optionBonusScope!==bonusScope){
      const bonus=node("bonus_id");
      if(bonus)bonus.value="";
    }
  }
  row.dataset.optionItem=item;
  row.dataset.optionCraftScope=craftScope;
  row.dataset.optionBonusScope=bonusScope;
  if(craft)refreshCraftIdentityFeedback(row);
  designSyncCraftPresentation(row);
}
// The remembered session owns its sealed replay, not the defaults of a
// new calculation. Explicit history copies still use fillSessionInputs.
function applyNewCalculationDefaults(){
  setCombatExecutionControls(null,20);
  setExecutionReviewControls({report_options:{report_details:false,collect_action_sequence:false},
    research_profileset_group_size:64,research_cubic24:true,research_parallel_workers:4});
  setJointFlaskMode(true);
  for(const row of $("crafted-rows")?.querySelectorAll(".gear-row")||[])
    jointCraftMode(row,true);
}
function setJointFlaskMode(auto){
  const mode=$("joint-flask-auto");
  if(mode)mode.value=auto?"auto":"locked";
  if($("joint-flask-manual"))$("joint-flask-manual").hidden=auto;
  syncJointFlaskHelp();
}
function jointCraftMode(row,auto,{seed=true}={}){
  const mode=row.querySelector(".joint-craft-auto");
  if(!mode)return;
  mode.value=auto?"auto":"locked";
  const a=row.querySelector('[data-field="stat_a"]'),b=row.querySelector('[data-field="stat_b"]');
  if(auto&&seed&&a&&b&&row.querySelector('[data-field="slot"]')?.value&&
     row.querySelector('[data-field="embellishment"]')?.value&&(!a.value||!b.value||a.value===b.value)){
    a.value=a.value||"crit";
    if(!b.value||b.value===a.value)b.value=a.value==="haste"?"crit":"haste";
    syncGearOptionOwnership(row);
  }
  row.dataset.jointCraftAuto=String(Boolean(auto));
}
function jointIntentForControls(controls,{searchCrafts=false}={}){
  const flaskAuto=$("joint-flask-auto")?.value==="auto";
  const crafted={};
  if(!searchCrafts){
    for(const r of controls.embellishments){
      if(!r.options?.crafted_stats)continue;
      const row=Array.from($("crafted-rows").querySelectorAll(".gear-row")).find(
        q=>q.querySelector('[data-field="slot"]')?.value===r.slot);
      crafted[r.slot]=row?.querySelector(".joint-craft-auto")?.value==="auto"?"auto":"locked";
    }
  }
  if(!flaskAuto&&!Object.values(crafted).includes("auto"))return null;
  return {flask:flaskAuto?"auto":"locked",crafted};
}
function requireJointExecutionControls(controls){
  if(controls.joint_static_intent&&controls.research_cubic24!==true)
    throw Object.assign(Error("영약·제작 스탯 자동 배정은 경량 보고서 · Cubic64 방식에서 이용할 수 있습니다."),
      {localInputCode:"JOINT_REQUIRES_V293_CUBIC64"});
}
function gearInputs(nodeId, config) {
  const parent=$(nodeId),isSpecial=nodeId==="special-rows";
  const limit=isSpecial?8:2;
  const title=document.createElement("h3");
  title.textContent=isSpecial?config.title+" · 최대 "+limit+"개":config.title;
  const group=document.createElement("div");
  group.className="gear-group";group.appendChild(title);
  if(!isSpecial){
    const note=document.createElement("p");
    note.id="combined-embellishment-note";note.className="hint";
    note.setAttribute("aria-live","polite");
    const meter=document.createElement("div");
    meter.id="design-craft-usage-meter";meter.className="craft-usage-meter";
    meter.hidden=true;meter.setAttribute("aria-hidden","true");
    meter.append(document.createElement("span"),document.createElement("span"));
    group.append(meter,note);
  }
  for (let i=0;i<limit;i++) {
    const row=document.createElement("div");row.className="gear-row";
    if(isSpecial&&i>=2)row.hidden=true;
    row.dataset.group=nodeId;row.dataset.index=String(i);
    const heading=document.createElement("p");heading.className="gear-row-title";
    heading.textContent=(isSpecial?config.title:"장식")+" "+(i+1);row.appendChild(heading);
    const grid=document.createElement("div");grid.className="gear-fields";
    for(const name of config.fields) {
      const label=document.createElement("label");
      const isPrivate=["bonus_id","redirected_base_stats"].includes(name)||
                  (isSpecial&&name==="slot");
      label.hidden=isPrivate;
      label.textContent=name==="item_id"?(isSpecial?"이번 시즌 장비":
        "제작장비 ItemID (선택 · 비우면 자동)"):
        name==="ilevel"?"아이템 레벨 (선택 사항)":
        name==="stat_a"?"제작 스탯 1":
        name==="stat_b"?"제작 스탯 2":
        name==="embellishment"?"장식 종류":(names[name]||name);
      const input=(name==="slot"||name==="embellishment"||
                   ["stat_a","stat_b"].includes(name)||
                   isSpecial&&name==="item_id") ?
        document.createElement("select"):document.createElement("input");
      input.dataset.field=name;
      if(name==="item_id"&&isSpecial) {
        input.appendChild(option("","이번 시즌 특수효과 장비 선택"));
        input.addEventListener("change",()=>{refreshSpecialSlots();refreshEquipmentSelectionUI();});
      }else if(name==="slot") {
        input.appendChild(option("","미선택"));
        for(const slot of statOptions)input.appendChild(option(slot,slotNames[slot]));
        if(!isSpecial)input.addEventListener("change",()=>{
          syncCraftRow(row,false);syncGearOptionOwnership(row);
          refreshEquipmentSelectionUI();syncSearchChoices();updateBudgetPreview();
          buttonState(state.running,state.longrunResultReady);
        });
      }else if(name==="embellishment") {
        input.appendChild(option("","부위를 먼저 선택하세요"));
        input.disabled=true;
        input.addEventListener("change",()=>{
          // Native disabled choices are advisory UI protection; guard the
          // same change handler for the searchable select and synthetic events.
          const prior=JSON.parse(row.dataset.optionCraftScope||'["",""]')[1];
          const blocked=input.value&&input.value!==prior&&
            projectedEquipmentLimits(equipmentLimitSelection()).embellishmentBlocked;
          if(blocked){
            input.value=prior;syncCraftRow(row,true);
            setNotice("기존 장식 하나를 해제한 후 선택하세요.",true,"inline");
          }else syncCraftRow(row,false);
          syncGearOptionOwnership(row);
          refreshEquipmentSelectionUI();
        });
      }else if(name==="stat_a"||name==="stat_b") {
        input.appendChild(option("","스탯 선택"));
        for(const [value,labelName] of Object.entries(statNames))
          input.appendChild(option(value,labelName));
      }else if(name==="ilevel") {
        input.type="number";input.min="1";input.max="1000";input.step="1";
        input.placeholder=isSpecial?"목표 ilvl":craftedLevelPlaceholder(currentCraftedDefaultIlevel());
      }else if(name==="item_id"&&!isSpecial) {
        input.type="number";input.min="1";input.max="999999999";
        input.step="1";input.placeholder="미입력 시 시즌 목록에서 자동 선택";
      }else input.type="hidden";
      input.setAttribute("aria-label",config.title+" "+(i+1)+" "+label.textContent);
      input.autocomplete="off";label.appendChild(input);grid.appendChild(label);
    }
    row.appendChild(grid);
    if(!isSpecial){
      const label=document.createElement("label");label.className="joint-inline-mode joint-craft-mode";
      const input=document.createElement("select");input.className="joint-craft-auto";
      input.setAttribute("aria-label","장식 "+(i+1)+" 제작 스탯 배정");
      input.append(option("auto","자동 배정"),option("locked","수동 입력"));
      label.append(document.createTextNode("제작 스탯"),input);
      row.append(label);
      jointCraftMode(row,true,{seed:false});
      input.addEventListener("change",()=>{jointCraftMode(row,input.value==="auto");refreshEquipmentSelectionUI();updateBudgetPreview();buttonState(state.running,state.longrunResultReady);});
    }
    const note=document.createElement("p");
    note.className="hint "+(isSpecial?"auto-slot-note":"craft-slot-note");
    note.textContent=isSpecial?"장비를 선택하면 부위가 자동 지정됩니다.":
      "부위를 먼저 선택하면 적용 가능한 장식만 표시됩니다.";
    row.appendChild(note);
    const clear=document.createElement("button");
    clear.type="button";clear.className="gear-clear equipment-compact-clear";
    clear.textContent="×";clear.setAttribute("aria-label",config.title+" "+(i+1)+" 선택 해제");clear.title="선택 해제";
    clear.addEventListener("click",()=>{
      for(const input of row.querySelectorAll("[data-field]"))input.value="";
      if(!isSpecial)jointCraftMode(row,true,{seed:false});
      syncGearOptionOwnership(row,true);
      if(isSpecial)refreshSpecialSlots();else syncCraftRow(row);
      refreshEquipmentSelectionUI();syncSearchChoices();updateBudgetPreview();
      buttonState(state.running,state.longrunResultReady);
    });
    if(isSpecial)row.appendChild(clear);
    else grid.appendChild(clear);
    group.appendChild(row);
    if(!isSpecial)syncCraftRow(row,true);
    syncGearOptionOwnership(row,true);
    for(const name of ["item_id","ilevel",...(isSpecial?[]:
        ["slot","embellishment","stat_a","stat_b"])]){
      const input=row.querySelector('[data-field="'+name+'"]');
      if(input)input.addEventListener(input.tagName==="SELECT"?"change":"input",
        ()=>{
          syncGearOptionOwnership(row);
          if(!isSpecial&&name==="item_id"){
            if(state.lastUserBlocker?.receipt?.slot===row.querySelector('[data-field="slot"]')?.value&&
               ["USER_CRAFT_ITEM_NOT_IN_SOURCE","USER_CRAFT_ITEM_ID_INVALID"].includes(state.lastUserBlocker?.receipt?.error_code)&&
               !craftIdentityIssue(row)){
              clearUserBlocker();
              setNotice("제작장비 ID 수정 · 현재 선택으로 다시 계산할 수 있습니다.");
            }
            updateBudgetPreview();
            buttonState(state.running,state.longrunResultReady);
          }
        });
    }
  }
  if(isSpecial) {
    for(const row of group.querySelectorAll(".gear-row")){
      const launch=document.createElement("button");
      launch.type="button";launch.className="btn equipment-open special-equipment-open";
      launch.textContent="특수효과 장비 선택 (선택 사항)";
      launch.addEventListener("click",()=>openEquipmentPicker(
        row.querySelector('select[data-field="item_id"]'),launch));
      row.querySelector(".gear-fields").before(launch);
    }
    const add=document.createElement("button");add.type="button";
    add.className="btn secondary";add.textContent="+ 특수효과 장비 추가";
    add.addEventListener("click",()=>{
      const next=Array.from(group.querySelectorAll(".gear-row")).find(r=>r.hidden);
      if(next)next.hidden=false;
      add.disabled=!Array.from(group.querySelectorAll(".gear-row")).some(r=>r.hidden);
    });
    group.appendChild(add);
  }
  parent.appendChild(group);
}
function fillGearRows(nodeId, entries,{refresh=true}={}) {
  const group=$(nodeId),rows=Array.from(group.querySelectorAll(".gear-row"));
  if(entries.length>rows.length)throw Error("SESSION_GEAR_ROWS_OUT_OF_RANGE");
  const byCode={32:"crit",36:"haste",49:"mastery",40:"vers"};
  for(const [index,row] of rows.entries()) {
    const entry=entries[index]||null;
    if(nodeId==="crafted-rows")jointCraftMode(row,!entry,{seed:false});
    row.hidden=nodeId==="special-rows"&&index>=Math.max(2,entries.length);
    const stats=(entry?.options?.crafted_stats||"").split("/");
    for(const input of row.querySelectorAll("[data-field]")) {
      const name=input.dataset.field;
      const value=!entry?"":name==="slot"?entry.slot:
        name==="item_id"?String(entry.item_id):
        name==="ilevel"?String(entry.ilevel??""):
        name==="stat_a"?byCode[stats[0]]||"":
        name==="stat_b"?byCode[stats[1]]||"":
        nodeId==="crafted-rows"&&name==="embellishment"&&!entry.options?.embellishment&&
          entry.options?.crafted_stats?"inherent_craft_"+entry.item_id:
        String(entry.options?.[name]??"");
      if(nodeId==="special-rows"&&name==="item_id") {
        for(const opt of Array.from(input.options))
          if(opt.dataset.historic==="true")opt.remove();
        if(value&&!seasonChoice("special_effect_gear_candidate",value)) {
          const old=option(value,"이전 세션 특수장비 #"+value+" · 새 계획은 재선택");
          old.dataset.historic="true";input.appendChild(old);
        }
      }
      if(nodeId==="crafted-rows"&&["slot","embellishment"].includes(name)&&value&&
         !Array.from(input.options).some(o=>o.value===value)){
        // A slot-first filtered menu might not yet contain a restored token.
        // Keep the exact historic value until both fields have been restored.
        const label=name==="slot"?slotNames[value]||value:craftMetadata()[value]?.name||value;
        const prior=option(value,label+" · 환경 재확인 필요");
        prior.dataset.historic="true";input.appendChild(prior);
      }
      input.value=value;
    }
    // Do not relabel options from an earlier build as newly source-bound.
    // The fields are browser-only provenance; never submit them as SimC options.
    if(nodeId==="special-rows"){
      delete row.dataset.selectionItem;delete row.dataset.selectionOrder;
    }
    row.dataset.optionSourceBuild=entry?.option_source_build??state.seasonGear?.season_build??"";
    row.dataset.optionSourceLevel=entry?.option_source_level??String(entry?.ilevel??field("ilevel"));
    syncGearOptionOwnership(row,true);
  }
  const add=group.querySelector(".gear-group > button");
  if(add)add.disabled=!rows.some(row=>row.hidden);
  if(nodeId==="special-rows")refreshSpecialSlots();
  else for(const row of rows)syncCraftRow(row,!!entries.length);
  if(refresh)refreshEquipmentSelectionUI();
}
function fillSessionInputs(payload) {
  const u=payload.user,c=u.character,t=u.target,b=u.combat;
  const spec=c.class+"/"+c.spec;
  if(!state.defaults.some(item=>item.class+"/"+item.spec===spec))
    throw Error("SESSION_SPEC_NOT_SUPPORTED");
  $("class-choice").value=c.class;
  populateSpecializationsForClass(c.class,spec);
  $("spec").value=spec;
  syncWeaponFormChoice(spec,u.weapon_form||null);
  drawClassSpecTiles();
  setRaceSuggestions(state.defaults.find(x=>x.class+"/"+x.spec===spec));
  setRaceSelection(c.race);
  $("talents").value=c.talents;
  showCharacterDefaultHint();
  $("ilevel").value=t.ilevel;
  // Restoring a sealed target is explicit user intent, not a fresh
  // auto-Myth placeholder. Keep it on subsequent new-run preparation
  // and spec changes; a different season must not silently replace it.
  state.userTargetIlevelManualOverride=true;
  state.lastVerifiedSeasonTarget=null;
  syncSeasonTargetIlevel();
  // Exact v212 installation is recovered from the sealed session, never
  // from whichever build happens to be selected on the current page.
  $("season-game-build").value=payload.installed_season_game_build??"";
  const userVariant=payload.verified_user_variant;
  $("season-target-socket-count").value=userVariant?.socket_total??4;
  $("season-existing-special-gem-id").value=userVariant?.special_gem_id??"";
  state.autoActiveFlaskId=null;
  $("season-selected-flask-id").value=userVariant?.flask_item_id??"";
  updateSeasonSocketBreakdown();
  $("final_T").value=t.final_T??"";
  $("manual-t-mode").checked=Boolean($("final_T").value);
  updateManualTMode();
  // A sealed pre-policy session has an implicit strict <50% rule.
  // Its restoration must display 50, never silently claim the new 60.
  $("max-single-stat-percent").value=u.max_single_stat_percent??50;
  setTrinketSelection("trinket1",u.trinkets[0].item_id,true);
  setTrinketSelection("trinket2",u.trinkets[1].item_id,true);
  // A restored snapshot does not contain the historical click order.
  syncTrinketSelectionOrder(true);
  $("targets").value=b.targets;
  $("duration").value=b.duration_seconds;
  setCombatExecutionControls(b,0);
  setExecutionReviewControls(b);
  $("raid_buffs").checked=b.raid_buffs;
  $("design-pi-preview").checked=b.power_infusion===true;
  oilUseIntent=u.oil_hands.length>0;
  state.oilSelectionTouched=true;
  $("oil_main").checked=u.oil_hands.includes("main_hand");
  $("oil_off").checked=u.oil_hands.includes("off_hand");
  // The server derives these exact IDs from this session's sealed v212
  // install, never from untrusted browser memory or a latest-oil guess.
  const restoredOils=payload.verified_oil_item_ids_by_hand||{};
  $("optimizer-oil-main-id").value=restoredOils.main_hand??"";
  $("optimizer-oil-off-id").value=restoredOils.off_hand??"";
  // Restoring a historical sealed session replaces uncommitted oil IDs.
  for(const hand of ["main","off"]){
    $("season-oil-"+hand+"-id").value="";
    const menu=$("oil-preparation-"+hand);
    if(menu)menu.value="";
  }
  oilCompatibility();
  renderInstalledOilLoadouts(state.oilCatalog);
  runeCompatibility();
  // Saved historical choices remain legible but are not auto-promoted to
  // the newest installed season's selectable list.
  for(const [id,hand] of [["dk_rune_main","main_hand"],
                          ["dk_rune_off","off_hand"]]) {
    const value=String(u.runeforge_by_hand?.[hand]??"");
    const node=$(id);
    for(const prior of Array.from(node.options))
      if(prior.dataset.historic==="true")prior.remove();
    if(value&&!Array.from(node.options).some(x=>x.value===value)) {
      const old=option(value,"이전 세션 룬 #"+value+" · 새 선택은 시즌 검증 필요");
      old.dataset.historic="true";old.disabled=true;node.appendChild(old);
    }
    node.value=value;
  }
  runeCompatibility();
  const choices=u.consumable_choices||{};
  // Restoration is explicit historical intent, not a new-session default.
  state.optionalAuto={food:false,potion:false};
  for(const key of ["food","potion","augmentation"]) {
    const node=$(key),value=choices[key]??"source_default";
    // Preserve old sealed-session choices for inspection. A historical
    // SimC token alone does not grant a fresh-season user option.
    for(const previous of Array.from(node.options))
      if(previous.dataset?.historic==="true")previous.remove();
    if(!Array.from(node.options).some(o=>o.value===value)) {
      const names={food:"음식",potion:"물약",augmentation:"증강 룬"};
      const old=option(value,"이전 세션 "+names[key]+" · "+value+" (새 시즌 미승인)");
      old.dataset.historic="true";node.appendChild(old);
    }
    node.value=value;
  }
  refreshDefaultConsumableSummaries();
  const oldOmnium=choices.omnium_talents??"source_default";
  const omni=$("omnium");
  for(const x of Array.from(omni.options))
    if(x.dataset.historic==="true")x.remove();
  if(!Array.from(omni.options).some(x=>x.value===oldOmnium)){
    const historical=option(oldOmnium,"기존 세션 4열 선택 유지");
    historical.dataset.historic="true";omni.appendChild(historical);
  }
  omni.value=oldOmnium;
  setSeasonModuleDraft(u.season_modules??[]);
  const diamondValue=String(choices.diamond_id??0);
  const diamond=$("diamond");
  for(const x of Array.from(diamond.options))
    if(x.dataset.historic==="true")x.remove();
  if(!Array.from(diamond.options).some(x=>x.value===diamondValue)) {
    const historical=option(diamondValue,"이전 세션 다이아몬드 #"+diamondValue+" · 새 시즌 미승인");
    historical.dataset.historic="true";diamond.appendChild(historical);
  }
  diamond.value=diamondValue;
  fillGearRows("special-rows",u.special_items||[]);
  fillGearRows("crafted-rows",u.embellishments||[]);
  setJointFlaskMode(u.joint_static_intent?.flask==="auto");
  for(const row of $("crafted-rows").querySelectorAll(".gear-row"))
    jointCraftMode(row,!row.querySelector('[data-field="slot"]')?.value||u.joint_static_intent?.crafted?.[row.querySelector('[data-field="slot"]')?.value]==="auto",{seed:false});
  const restoredId=u.selected_season_enchants?.finger1;
  const restoredSignedE0=state.installedE0Ids?.has(restoredId)===true;
  const savedEnchant=$("season_enchant_finger1");
  for(const previous of Array.from(savedEnchant.options))
    if(previous.dataset?.historic==="true")previous.remove();
  if(restoredId&&!restoredSignedE0&&
     !state.exactUserEnchantIds.has(restoredId)&&
     !(restoredId===7967&&state.eagleApproved)) {
    // History is display-only until the same original v212 + Native scope
    // is revalidated. No stored browser choice can approve a new run.
    const historical=option(String(restoredId),
      "이전 마부 #"+restoredId+" · 새 최적화는 원본 검증 필요");
    historical.dataset.historic="true";
    historical.disabled=true;
    savedEnchant.appendChild(historical);
  }
  savedEnchant.value=restoredId?String(restoredId):"";
  if(savedEnchant.value)savedEnchant.disabled=false;
  // History stays visible without permitting a new finger2 SimC session.
  const restoredFinger2=u.selected_season_enchants?.finger2;
  const savedFinger2=$("season_enchant_finger2");
  for(const prior of Array.from(savedFinger2.options))
    if(prior.dataset?.historic==="true")prior.remove();
  if(restoredFinger2&&!state.installedE0Ids?.has(restoredFinger2)) {
    const old=option(String(restoredFinger2),
      "이전 반지 2 마부 #"+restoredFinger2+" · 새 최적화는 원본 검증 필요");
    old.dataset.historic="true";old.disabled=true;savedFinger2.appendChild(old);
  }
  savedFinger2.value=restoredFinger2?String(restoredFinger2):"";
  if(savedFinger2.value)savedFinger2.disabled=false;
  // Restore every saved physical slot, even if only one was selected.
  // The hidden legacy field is a mirror of an approved single selection.
  const savedOthers=new Map(Object.entries(u.selected_season_enchants||{}));
  const otherNode=$("season_enchant_other");
  for(const old of Array.from(otherNode.options))
    if(old.dataset?.historic==="true")old.remove();
  const active=[];
  for(const [slot,id] of [["head","env-enchant-helm"],["neck","env-enchant-neck"],
    ["shoulders","env-enchant-shoulders"],["back","env-enchant-back"],
    ["chest","env-enchant-chest"],["wrists","env-enchant-wrists"],
    ["hands","env-enchant-hands"],["waist","env-enchant-waist"],
    ["legs","env-enchant-legs"],["feet","env-enchant-boots"],
    ["main_hand","env-enchant-weapon"],["off_hand","env-enchant-offhand"]]) {
    const node=$(id),eid=savedOthers.get(slot),key=eid?slot+":"+eid:"";
    for(const old of Array.from(node.options))
      if(old.dataset?.historic==="true")old.remove();
    if(key&&!Array.from(node.options).some(opt=>opt.value===key)){
      const historical=option(key,"이전 마부 "+key+" · 새 최적화는 원본 검증 필요");
      historical.dataset.historic="true";historical.disabled=true;
      node.appendChild(historical);
    }
    node.value=key;
    if(key){node.disabled=false;active.push(key);}
  }
  otherNode.value=active.length===1&&Array.from(otherNode.options).some(o=>
    o.value===active[0]&&!o.disabled)?active[0]:"";
  if(typeof syncOffhandEnchantAvailability==="function")syncOffhandEnchantAvailability();
  // Historical execution identity belongs to the sealed server session.
  // Restore game inputs only; the current connection settings belong to
  // new calculations, never to read-only history or the resume endpoint.
  state.draftCharacterSpec=spec;
  showRepresentativeScope();
  syncSearchChoices();
}
function selectedGear(nodeId, group) {
  const result=[],isCraft=group==="embellishments";
  if(!isCraft)refreshSpecialSlots();
  for(const row of $(nodeId).querySelectorAll(".gear-row")) {
    const fields={};
    for(const input of row.querySelectorAll("[data-field]"))
      fields[input.dataset.field]=input.value.trim();
    if(!Object.values(fields).some(Boolean))continue;
    // Automatic allocation still needs a valid physical source anchor.
    // Use an ordinary pair only for a blank anchor; do not invent IDs.
    if(isCraft&&row.querySelector(".joint-craft-auto")?.value==="auto"&&fields.slot&&fields.embellishment){
      jointCraftMode(row,true);
      for(const k of ["stat_a","stat_b","item_id","bonus_id"])
        fields[k]=row.querySelector('[data-field="'+k+'"]')?.value||"";
    }
    const defaultCraftLevel=isCraft?currentCraftedDefaultIlevel():null;
    const selectedLevel=fields.ilevel?Number(fields.ilevel):defaultCraftLevel;
    if(selectedLevel!==null&&((fields.ilevel&&!/^[1-9][0-9]{0,3}$/.test(fields.ilevel))||
        !Number.isSafeInteger(selectedLevel)||selectedLevel>1000))
      throw Object.assign(Error("장비 아이템 레벨은 1~1000의 정수여야 합니다."),{localInputCode:"USER_GEAR_LEVEL_INVALID"});
    const levelField=selectedLevel===null?{}:{ilevel:selectedLevel};
    // A prior build or implicit target change cannot grant authority to
    // hidden options; keep the selection visible and require a new choice.
    // Same-build F/J/O manifest changes do not invalidate these item options.
    if((fields.bonus_id||fields.redirected_base_stats) &&
       typeof row.dataset?.optionSourceBuild==="string" &&
       (!row.dataset.optionSourceBuild ||
        row.dataset.optionSourceBuild!==state.seasonGear?.season_build ||
        (fields.bonus_id&&row.dataset.optionSourceLevel!==
          String(selectedLevel??field("ilevel")))))
      throw Object.assign(Error("이전 시즌/레벨의 장비 옵션이 남아 있습니다. 해당 장비의 ‘이 장비 선택 해제’ 후 현재 조건으로 다시 선택하세요."),{localInputCode:"USER_GEAR_OPTION_SCOPE_DRIFT"});
    if(isCraft) {
      if(selectedLevel===null&&state.seasonGear?.source_scope==="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES")
        throw Object.assign(Error("시즌 제작 장비 기본 레벨을 확인하지 못했습니다. 제작 장비 아이템레벨을 직접 입력하세요."),{localInputCode:"USER_CRAFT_DEFAULT_LEVEL_PENDING"});
      if(!fields.slot||!fields.embellishment||!fields.stat_a||!fields.stat_b)
        throw Object.assign(Error("적용 부위·장식 종류·제작 스탯 2개를 선택해 주세요."),{localInputCode:"USER_CRAFT_FIELDS_REQUIRED"});
      const meta=craftMetadata()[fields.embellishment];
      if(!meta||(!meta.item_ids&&!meta.slots?.includes(fields.slot)))
        throw Object.assign(Error("이 장식은 선택 부위에 사용할 수 없습니다."),{localInputCode:"USER_CRAFT_EMBELLISHMENT_SLOT_INVALID"});
      if(fields.stat_a===fields.stat_b)
        throw Object.assign(Error("제작 스탯은 서로 다른 두 가지를 선택해야 합니다."),{localInputCode:"USER_CRAFT_STATS_DUPLICATE"});
      // Never replace an explicit/restored ID with a different first match.
      // Source candidate membership is a preflight; the server still owns
      // final item, build, budget, and profile admission.
      if(fields.item_id&&!/^[1-9][0-9]{0,8}$/.test(fields.item_id))
        throw Object.assign(Error("제작장비 ItemID는 1~999999999의 정확한 양의 정수여야 합니다."),{localInputCode:"USER_CRAFT_ITEM_ID_INVALID"});
      const resolved=chosenCraft(fields.slot,
        fields.item_id?Number(fields.item_id):null,fields.embellishment);
      if(!resolved)throw Object.assign(Error(fields.item_id?
        "지정한 제작장비 ItemID가 이번 시즌의 해당 직업·부위 후보 목록에 없습니다. 다른 장비로 대체하지 않습니다.":
        "이 직업·부위에 사용할 시즌 제작장비가 없습니다."),
        {localInputCode:fields.item_id?"USER_CRAFT_ITEM_NOT_IN_SOURCE":"USER_CRAFT_SLOT_SOURCE_PENDING",
          localInputSlot:fields.slot,localInputField:"item_id",
          ...(fields.item_id?{localCraftItemId:Number(fields.item_id)}:{})});
      const raw={"crafted_stats":craftStats[fields.stat_a]+"/"+craftStats[fields.stat_b]};
      if(!meta.inherent)raw.embellishment=fields.embellishment;
      else if(resolved.inherent_crafted_input?.basis!=="SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL")
        throw Object.assign(Error("고유 장식 제작장비 원본을 다시 확인해 주세요."),{localInputCode:"USER_INHERENT_CRAFT_SOURCE_PENDING"});
      // Existing restored bonus IDs are kept only for the EXACT same item.
      if(fields.bonus_id&&Number(fields.item_id)===resolved.item_id)
        raw.bonus_id=fields.bonus_id;
      result.push({slot:fields.slot,item_id:resolved.item_id,...levelField,options:raw});
    }else {
      if(!/^[0-9]+$/.test(fields.item_id))
        throw Object.assign(Error("시즌 특수장비를 선택해 주세요. 부위가 불가능하거나 중복됐을 수 있습니다."),{localInputCode:"USER_SPECIAL_EQUIPMENT_INVALID"});
      // Preserve the specific source/compatibility error before the slot
      // check: an incompatible retained ID intentionally has no valid slot.
      if(!seasonChoice("special_effect_gear_candidate",fields.item_id))
        throw Object.assign(Error("이번 시즌 특수효과 장비 목록에서 선택해야 합니다."),{localInputCode:"USER_SPECIAL_SOURCE_INVALID"});
      if(!fields.slot)
        throw Object.assign(Error("시즌 특수장비를 선택해 주세요. 부위가 불가능하거나 중복됐을 수 있습니다."),{localInputCode:"USER_SPECIAL_EQUIPMENT_INVALID"});
      const options={};
      for(const k of ["bonus_id","redirected_base_stats"])
        if(fields[k])options[k]=fields[k];
      result.push({slot:fields.slot,item_id:Number(fields.item_id),...levelField,options});
    }
  }
  if(result.length>(isCraft?2:8))throw Object.assign(Error("선택한 장비 수가 제한을 초과했습니다."),{localInputCode:"USER_GEAR_COUNT_EXCEEDED"});
  return result;
}
// Presentation-only observation of authenticated same-build sources.
// Level, G track and selected F/J/O are per-run preparation dimensions,
// not the identity of the common season. Never reuse their numeric values
// or authorize a run from this observation: the exact installed scope and
// server preparation still decide readiness.
function observedCommonSeasonForPreparation(build){
  if(typeof build!=="string"||!/^\d+(?:\.\d+){3}$/.test(build)||
     selectedSimcBuildMismatch(build))return false;
  const gear=state.seasonGear;
  if(gear?.status==="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY"&&
     gear.source_scope==="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"&&
     gear.season_build===build&&
     /^[a-f0-9]{64}$/.test(gear.installed_manifest_sha256||""))return true;
  const data=state.oilCatalog;
  return data?.schema==="v113_verified_installed_oil_loadouts_v1"&&
    data.game_build===build&&Array.isArray(data.verified_gem_installs)&&
    data.verified_gem_installs.some(row=>
      /^[a-f0-9]{64}$/.test(row.installed_manifest_sha256||""));
}
function verifiedInstalledGearScopeMatchesRun(build,ilevel) {
  if(state.simcBuildObservation&&selectedSimcBuildMismatch(build))return false;
  const gear=state.seasonGear;
  if(!weaponLayoutMatches(nondefaultWeaponForm()?weaponLayoutScope():null,gear?.socket_profile_spec))return false;
  // Current API binds the actual installed G reference to this exact SHA.
  // Fury manual T is authoritative and does not require either auto-G track.
  // Older gear payloads remain subject to the server's exact track check.
  if(gear?.reference_G_track!==undefined){
    const fury=field("spec")==="warrior/fury";
    if(!["general","fury_dual_2h"].includes(gear.reference_G_track) ||
       (!(fury&&$("manual-t-mode").checked) &&
        gear.reference_G_track!==(fury?"fury_dual_2h":"general")))return false;
  }
  return typeof build==="string" && /^\d+(?:\.\d+){3}$/.test(build) &&
    Number.isInteger(ilevel) && ilevel>0 &&
    gear?.status==="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY" &&
    gear.source_scope==="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES" &&
    gear.season_build===build && state.seasonGearTargetIlevel===ilevel &&
    /^[a-f0-9]{64}$/.test(gear.installed_manifest_sha256||"");
}

// A known embedded build is only evidence for these exact selected inputs.
// It is not a new Retail discovery, environment READY or history authority.
function selectedObservedSimcBuild(){
  const seen=state.simcBuildObservation;
  return seen&&seen.binary===field("binary")&&seen.revision===field("revision")&&
    /^\d+(?:\.\d+){3}$/.test(seen.build||"")?seen.build:null;
}
function selectedSimcBuildMismatch(build) {
  const seen=state.simcBuildObservation;
  return Boolean(seen&&/^\d+(?:\.\d+){3}$/.test(build||"")&&
    seen.binary===field("binary")&&seen.revision===field("revision")&&
    seen.build!==build);
}
function rememberSelectedSimcBuild(build){
  const binary=field("binary"),revision=field("revision");
  if(!binary||!revision||!/^\d+(?:\.\d+){3}$/.test(build||"")){
    state.simcBuildObservation=null;
    if(state.session)updateBudgetPreview();
    return;
  }
  const old=state.simcBuildObservation;
  if(old?.binary!==binary||old?.revision!==revision||old?.build!==build)
    state.simcBuildObservation={binary,revision,build,transitionAttempted:false};
  if(state.session)updateBudgetPreview();
}
// Only an explicit new-calculation action may change old seasonal intent.
// Saved sessions and physical installed sources are never modified.
function switchToCurrentSeasonForNewRun(build,{oneClickApproved=false}={}){
  const seen=state.simcBuildObservation;
  if(!selectedSimcBuildMismatch(build))return false;
  if(!field("season-game-build")&&seen.transitionAttempted)
    throw Error("현재 시즌 환경과 선택한 SimC 게임 빌드가 다릅니다. SimC 자동 확보·설치를 먼저 실행하세요.");
  if(!oneClickApproved&&!window.confirm("선택한 SimC 게임 빌드("+seen.build+")와 환경("+build+
    ")가 다릅니다. 현재 KR 시즌 자동 준비로 전환할까요? 이전 영약·특수보석·기름 품목 및 환경 선택만 해제하고 새 목록에서 다시 선택합니다. "+
    "캐릭터·목표 ilvl·수동 T·전체 소켓 수·기름 사용 여부와 기존 계산 기록은 유지합니다."))return false;
  seen.transitionAttempted=true;
  for(const id of ["season-game-build","season-selected-flask-id",
      "season-verified-flask","season-verified-budget","season-existing-special-gem-id",
      "optimizer-oil-loadout","optimizer-oil-main-id","optimizer-oil-off-id",
      "season-oil-main-id","season-oil-off-id","oil-preparation-main","oil-preparation-off"])
    $(id).value="";
  $("oil_main").checked=false;$("oil_off").checked=false;
  state.oilSelectionTouched=true;
  state.verifiedInstalledBuildFromThisPage=null;
  state.flaskPreparationBuildFromThisPage=null;
  state.lastVerifiedSeasonTarget=null;
  state.seasonGearTargetIlevel=null;
  state.verifiedExistingBudget=null;
  state.seasonOptionRequestEpoch++;
  renderSeasonOptionCatalog(null);
  renderInstalledOilLoadouts(null);
  renderInstalledFlaskChoices(null);
  renderVerifiedGemChoices();
  updateSeasonSocketBreakdown();
  updateBudgetPreview();
  clearUserBlocker();
  displaySeasonBuildRecovery(null);
  $("optimizer-environment-state").textContent="현재 시즌 환경 준비 필요 · 이전 자료 보존";
  setNotice("현재 시즌 환경 준비로 전환했습니다. 새 영약·특수보석·기름 목록을 확인하세요.");
  return true;
}

function verifiedExistingBudgetScopeMatchesRun() {
  const saved=state.verifiedExistingBudget;
  if(!saved||saved.schema!=="v677_verified_existing_installed_budget_v1"||
     saved.status!=="VERIFIED_EXISTING_INSTALLED_BUDGET"||
     saved.verified_saved_v113_profile!==true||
     saved.current_retail_build_verified!==false||
     saved.native_calls_now!==0)return false;
  const build=field("season-game-build")||
    state.verifiedInstalledBuildFromThisPage;
  const level=Number(field("ilevel"));
  const track=field("spec")==="warrior/fury"&&!$("manual-t-mode").checked?
    "fury_dual_2h":"general";
  const sha=field("season-verified-budget");
  const flask=Number(field("season-verified-flask"));
  const oil=saved.O;
  return verifiedInstalledGearScopeMatchesRun(build,level) &&
    saved.game_build===build && saved.target_ilevel===level &&
    saved.installed_manifest_sha256===sha &&
    state.seasonGear.installed_manifest_sha256===sha &&
    saved.selected_flask_item_id===flask &&
    saved.reference_G_track===track &&
    !oilUseIntent && Number(field("season-target-socket-count"))===4 &&
    !field("season-existing-special-gem-id") &&
    oil&&typeof oil==="object" &&
    ["crit_rating","haste_rating","mastery_rating","versatility_rating"].every(stat=>
      Number.isSafeInteger(oil[stat])&&oil[stat]===0) &&
    [saved.G,saved.J,saved.F,saved.B,saved.T].every(v=>
      Number.isSafeInteger(v)&&v>=0) &&
    saved.B===saved.G+saved.J+saved.F &&
    saved.T===saved.B;
}
// v677: existing validated ordinary environment uses read-only original
// v212/v113 evidence. This action performs no season Build or Native.
async function prepareSelectedExistingEnvironment() {
  const sha=field("season-verified-budget");
  const build=field("season-game-build")||
    state.verifiedInstalledBuildFromThisPage;
  const level=Number(field("ilevel"));
  const exact=state.verifiedBaseFlaskInstalls.find(item=>
    item.installed_manifest_sha256===sha &&
    item.individually_verified===true);
  if(!exact || !/^[a-f0-9]{64}$/.test(sha||"") ||
     !/^\d+(?:\.\d+){3}$/.test(build||"") ||
     !Number.isSafeInteger(level)||level<1||level>1000 ||
     oilUseIntent || Number(field("season-target-socket-count"))!==4 ||
     field("season-existing-special-gem-id"))
    throw Error("기름 미사용·보석 4개의 기존 검증 환경을 먼저 선택하세요.");
  const flask=String(exact.flask_item_id);
  if(field("season-verified-flask")!==flask ||
     field("season-selected-flask-id")!==flask)
    throw Error("영약 선택과 검증 설치본이 일치하지 않습니다. 다시 선택하세요.");
  const referenceTrack=field("spec")==="warrior/fury"&&
    !$("manual-t-mode").checked?"fury_dual_2h":"general";
  const scope=seasonBuildInputScope(true);
  state.verifiedExistingBudget=null;
  updateBudgetPreview();
  $("user-variant-status").textContent=
    "선택한 기존 설치본의 G/J/F/O와 프로필을 재확인 중 · 신규 Native 0회";
  const result=await api("/api/v1/environment/installed-budget?"+
    "game_build="+encodeURIComponent(build)+
    "&target_ilevel="+level+
    "&installed_manifest_sha256="+sha+
    "&selected_flask_item_id="+exact.flask_item_id+
    "&reference_G_track="+referenceTrack).catch(err=>{
      err.preparationStep="BUDGET_READ";throw err;
    });
  const currentTrack=field("spec")==="warrior/fury"&&
    !$("manual-t-mode").checked?"fury_dual_2h":"general";
  if(seasonBuildInputScope(true)!==scope ||
     field("season-verified-budget")!==sha ||
     oilUseIntent||currentTrack!==referenceTrack)
    throw Error("검증 요청 중 선택 조건이 변경됐습니다. 다시 확인하세요.");
  if(result?.schema!=="v677_verified_existing_installed_budget_v1"||
     result?.status!=="VERIFIED_EXISTING_INSTALLED_BUDGET"||
     result.game_build!==build||result.target_ilevel!==level||
     result.installed_manifest_sha256!==sha||
     result.selected_flask_item_id!==exact.flask_item_id||
     result.reference_G_track!==referenceTrack||
     result.verified_saved_v113_profile!==true||
     result.native_calls_now!==0||
     result.current_retail_build_verified!==false)
    throw Error("EXISTING_INSTALLED_BUDGET_RECEIPT_MISMATCH");
  if(!verifiedInstalledGearScopeMatchesRun(build,level) ||
     state.seasonGear.installed_manifest_sha256!==sha)
    await chooseInstalledFlask().catch(err=>{
      err.preparationStep="GEAR_BIND";throw err;
    }); // one exact read-only gear GET
  if(seasonBuildInputScope(true)!==scope ||
     !verifiedInstalledGearScopeMatchesRun(build,level) ||
     state.seasonGear.installed_manifest_sha256!==sha)
    throw Error("EXISTING_INSTALLED_GEAR_SOURCE_NOT_READY");
  state.verifiedExistingBudget=result;
  if(!verifiedExistingBudgetScopeMatchesRun()){
    state.verifiedExistingBudget=null;
    throw Error("EXISTING_INSTALLED_BUDGET_SCOPE_CHANGED");
  }
  updateBudgetPreview();
  // The already-read exact v212 budget response also contains the SAME
  // optional season menu. Do not make a second Wago/Native/HTTP request.
  if(typeof syncInstalledOptionalConsumables==="function"){
    syncInstalledOptionalConsumables({
      source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
      installed_manifest_sha256:sha,
      installed_optional_consumable_choices:
        result.installed_optional_consumable_choices
    });
  }
  state.lastUserBlocker=null;
  const oldDetail=$("user-variant-diagnostic");
  if(oldDetail){oldDetail.hidden=true;oldDetail.open=false;}
  $("user-variant-status").textContent=
    "기존 설치본 검증 완료 · G "+number(result.G)+
    " / J "+number(result.J)+" / F "+number(result.F)+
    " / O 0 · B=T "+number(result.T)+
    " · 신규 Native 0회 · 현재 KR Live 일치 별도 확인";
  setNotice("정확한 검증 설치본의 예산·프로필 연결 완료. 장신구·특성 등 사용자 조건을 확인할 수 있습니다.");
  if(typeof refreshExistingSeasonTrinkets==="function")
    void refreshExistingSeasonTrinkets(state.seasonGear,level);
  return true;
}
function explicitOilPreparationRequested() {
  return typeof oilUseIntent==="boolean" && oilUseIntent &&
    ["main","off"].some(hand=>Boolean(field("optimizer-oil-"+hand+"-id")||
                                      field("season-oil-"+hand+"-id")));
}
// Existing default-on contract requires a complete physical hand selection.
function missingOilChoiceTarget(){
  if(!oilUseIntent)return null;
  const main=field("optimizer-oil-main-id")||field("season-oil-main-id");
  const off=field("optimizer-oil-off-id")||field("season-oil-off-id");
  return !main?"oil-main":oilNeedsOffhand()&&!off?"oil-off":null;
}
function missingOilChoiceMessage(target){
  return "강화 및 소모품 → "+(target==="oil-off"?"보조무기":"주무기")+
    " 기름을 선택하세요. 사용하지 않으려면 주무기 기름에서 ‘미사용’을 선택하세요.";
}
function selectedOilInputIssue() {
  if(typeof oilUseIntent!=="boolean"||!oilUseIntent)return "";
  const main=field("optimizer-oil-main-id")||field("season-oil-main-id");
  const off=field("optimizer-oil-off-id")||field("season-oil-off-id");
  // No selection yet is allowed to prepare the initial equipment list.
  if(!main&&!off)return "";
  const form=selectedWeaponForm(field("spec"));
  if(!main)return missingOilChoiceMessage("oil-main");
  if(form==="dual_one_hand"||form==="dual_two_hand")
    return off?"":missingOilChoiceMessage("oil-off");
  if(form&&off)return "이 전문화에서는 보조무기 기름을 사용할 수 없습니다.";
  return "";
}
function explicitGemPreparationRequested() {
  const sockets=field("season-target-socket-count");
  return Boolean(nondefaultWeaponForm()||field("season-existing-special-gem-id")) ||
    (sockets!=="" && Number(sockets)!==4);
}
function activeExpandedGemLayout() {
  const rows=state.oilCatalog?.verified_gem_installs;
  const active=Array.isArray(rows)?rows.find(v=>
    v.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256):null;
  return Boolean(active&&(active.special_gem_id!==null||active.socket_total!==4));
}
function activeOilRequiresPreparation() {
  const rows=state.oilCatalog?.verified_gem_installs;
  const active=Array.isArray(rows)?rows.find(v=>
    v.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256):null;
  return Boolean(active&&!oilUseIntent&&
    installedConsumableScopeMatches(state.oilCatalog)&&
    Object.keys(active.selected_oil_item_ids_by_hand||{}).length);
}
function explicitSelectedEnvironmentRequested() {
  return explicitOilPreparationRequested()||explicitGemPreparationRequested()||
    Boolean(field("season-selected-flask-id")||field("season-verified-budget"))||
    activeExpandedGemLayout()||activeOilRequiresPreparation();
}
// Fill a missing physical F only for an explicit oil preparation. Reuse
// the current exact F when known; otherwise consume the SAME source-owned
// canonical baseline as ordinary Environment Build. Neither branch grants
// numeric or runtime authority, and no explicit F is ever replaced.
function resolveAutomaticFlaskForSelectedOil(){
  if(field("season-selected-flask-id")||!explicitOilPreparationRequested())return;
  const data=state.oilCatalog;
  if(!gemPreparationScopeMatches(data))return;
  const conflicts=data.conflicting_flask_item_ids||[];
  const active=state.seasonGear?.season_build===data.game_build?
    (data.verified_gem_installs||[]).filter(row=>
      /^[a-f0-9]{64}$/.test(row.installed_manifest_sha256||"")&&
      row.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256):[];
  const ids=new Set(active.map(row=>row.flask_item_id));
  let id=ids.size===1?[...ids][0]:null;
  if(ids.size>1|| (ids.size===1&&conflicts.includes(id)))return;
  if(!id){
    const source=data.flask_preparation_source;
    if(source?.status!=="SOURCE_IDENTIFIED_PREPARATION_ONLY"||
       source.automatic_baseline_basis!=="CANONICAL_HIGHEST_SOURCE_QUALITY_FLASK_FAMILY")return;
    const candidate=source.automatic_baseline_item_id;
    const offered=(source.items||[]).some(row=>
      row.physical_item_id===candidate&&row.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"&&
      row.user_selectable===false)||
      (data.verified_flasks||[]).some(row=>row.physical_item_id===candidate);
    if(!offered)return;
    id=candidate;
  }
  if(!Number.isSafeInteger(id)||id<=0||conflicts.includes(id))return;
  const value=String(id);
  $("season-selected-flask-id").value=value;
  state.autoActiveFlaskId=value;
  state.autoActiveFlaskScope={build:data.game_build,spec:field("spec")};
  const select=$("season-verified-flask");
  if(Array.from(select.options).some(o=>o.value===value&&!o.disabled))select.value=value;
  refreshDefaultConsumableSummaries();
}
async function prepareUserSelectedEnvironment(optimizerEntry=false) {
  requireSelectedSocketInput();
  const oilIssue=selectedOilInputIssue();
  if(oilIssue)throw Error(oilIssue);
  resolveAutomaticFlaskForSelectedOil();
  if(installedConsumableScopeMatches(state.oilCatalog)&&
     (state.oilCatalog?.conflicting_flask_item_ids||[]).includes(
       Number(field("season-selected-flask-id")))){
    state.seasonGearTargetIlevel=null;
    throw Error("선택한 영약의 시즌 데이터가 서로 다릅니다. 내부 정합성 확인이 필요합니다.");
  }
  // An ordinary O=0/four-gem SHA cannot authorize a changed physical layout.
  // Prefer the existing exact variant; never start a default Build instead.
  if(explicitOilPreparationRequested()||explicitGemPreparationRequested()){
    if(field("season-verified-budget")){
      $("season-verified-budget").value="";
      state.verifiedExistingBudget=null;
    }
    if(typeof reuseVerifiedGemVariant==="function" &&
       await reuseVerifiedGemVariant())return true;
    return buildSeasonEnvironment(true,optimizerEntry);
  }
  if(field("season-verified-budget"))
    return prepareSelectedExistingEnvironment();
  // The user selects gameplay inputs, not an internal saved receipt.
  // The existing resolver can reuse an active exact F or explicit F,
  // including equivalent receipts, with no hidden budget selection.
  if(typeof reuseVerifiedGemVariant==="function" &&
     await reuseVerifiedGemVariant())return true;
  // If F was explicitly chosen, prepare that choice. Otherwise use the
  // ordinary optimizer entry: it already resolves an installed default,
  // exposes distinct physical F choices, or prepares the current default
  // from source. Never require the user to choose an internal SHA.
  return field("season-selected-flask-id")?
    buildSeasonEnvironment(true,optimizerEntry):buildSeasonEnvironment(false,true);
}
function selectedInstalledEnvironmentConflict() {
  if(!state.oilCatalog||!installedConsumableScopeMatches(state.oilCatalog))return false;
  const active=state.oilCatalog.verified_gem_installs?.find(v=>
    v.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256);
  const flask=Number(field("season-selected-flask-id")||active?.flask_item_id);
  if((state.oilCatalog.conflicting_flask_item_ids||[]).includes(flask))return true;
  const special=field("season-existing-special-gem-id");
  const sockets=Number(field("season-target-socket-count"));
  let rows=matchingInstalledGemVariants({allowPendingOil:true}).filter(v=>
    v.socket_total===sockets&&v.special_gem_id===(special?Number(special):null));
  // A bound manual Fury G track is a legitimate distinct execution scope,
  // not a competing proof of the general automatic G track.
  if(field("spec")==="warrior/fury"&&$("manual-t-mode").checked&&
     active?.reference_G_track==="fury_dual_2h"&&rows.includes(active))
    rows=rows.filter(v=>v.reference_G_track==="fury_dual_2h");
  return rows.length>1&&(!rows[0].automatic_reuse_group||
    rows.some(v=>v.automatic_reuse_group!==rows[0].automatic_reuse_group));
}
function optimizerNeedsSeasonPreparation() {
  const build=field("season-game-build") ||
    state.verifiedInstalledBuildFromThisPage;
  // Status refresh must not raise before withBusy() can show an input error.
  // A temporarily invalid ilvl is not a verified installed season scope.
  if(!validTargetIlevel())return true;
  if(selectedInstalledEnvironmentConflict())return true;
  if(!verifiedInstalledGearScopeMatchesRun(build,Number(field("ilevel"))))return true;
  // The gear list alone proves neither the selected F/J/O configuration
  // nor its physical layout. Compare the same installed SHA against the
  // already-read verified variant list, not merely the build and ilvl.
  const selectedBudget=field("season-verified-budget");
  if(selectedBudget&&!explicitOilPreparationRequested()&&!explicitGemPreparationRequested()&&
     selectedBudget!==state.seasonGear?.installed_manifest_sha256)return true;
  if(explicitSelectedEnvironmentRequested()){
    const special=field("season-existing-special-gem-id");
    const sockets=Number(field("season-target-socket-count"));
    return !(typeof matchingInstalledGemVariants==="function" &&
      matchingInstalledGemVariants({allowPendingOil:true}).some(v=>
        v.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256 &&
        v.socket_total===sockets &&
        v.special_gem_id===(special?Number(special):null)));
  }
  return false;
}
// v568: existing v113/v216/v212 source owners only. This user click does
// not automatically run DPS; exact installed SHA gear is required first.
// Early equipment action reuses the existing preparation-only start path.
// A ready environment must never start DPS from this button.
function prepareEquipmentFromStep() {
  if(state.busy||state.running||!state.token||!validTargetIlevel()||
     !optimizerNeedsSeasonPreparation())return;
  // The early equipment action is explicitly preparation only, even if
  // the user already selected two trinkets in another environment.
  state.equipmentPreparationOnly=true;
  try{$("start-btn").click();}finally{state.equipmentPreparationOnly=false;}
}
// Every explicit preparation entry uses the same transition before touching
// old season-specific selections. Never change restored history on startup.
async function prepareMismatchedSeason(optimizerEntry=false,onReport=null,{oneClickApproved=false}={}){
  const existingBuild=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  if(!selectedSimcBuildMismatch(existingBuild))return false;
  if(!switchToCurrentSeasonForNewRun(existingBuild,{oneClickApproved}))return true;
  // Common sources first; no DPS and no stale F/J/O IDs. Settings retains
  // its independently selected common ilvl and explicit advanced controls.
  guideSettingsIntent="season";
  switchView("settings");
  const transitioned=await buildSeasonEnvironment(false,optimizerEntry,...(oneClickApproved?[{oneClickApproved}]:[]));
  onReport?.(transitioned);
  if(transitioned?.web_environment_scope?.environment_ready===true&&
     transitioned?.web_environment_scope?.environment_installed===true){
    if(selectedSimcBuildMismatch(transitioned.web_environment_scope.game_build))
      throw Error("현재 시즌 환경과 선택한 SimC 게임 빌드가 다릅니다. SimC 자동 확보·설치를 먼저 실행하세요.");
    if(optimizerEntry)switchView("optimizer");
    setNotice("시즌 환경 준비 완료 · 새 장비·영약·보석·기름 선택을 확인하세요.");
  }
  return true;
}
async function prepareSeasonFromSettings(onReport=null,{oneClickApproved=false}={}){
  if(await prepareMismatchedSeason(false,onReport,{oneClickApproved}))return;
  const report=await buildSeasonEnvironment(false,...(oneClickApproved?[false,{oneClickApproved}]:[]));onReport?.(report);return report;
}
async function prepareSelectedEnvironmentFromSettings(){
  if(await prepareMismatchedSeason(true))return;
  return prepareUserSelectedEnvironment();
}
async function prepareSeasonBeforeOptimizerStart(continueWhenReady=false,{searchTrinkets=false}={}) {
  if(!optimizerNeedsSeasonPreparation())return false;
  if(await prepareMismatchedSeason(true))return true;
  if(selectedInstalledEnvironmentConflict()){
    state.seasonGearTargetIlevel=null;
    throw Error("같은 조건의 환경 데이터가 여러 개이거나 영약 원본이 서로 다릅니다. 내부 정합성 확인이 필요합니다. 새 계산은 시작하지 않았습니다.");
  }
  const priorTrinkets=continueWhenReady?[field("trinket1"),field("trinket2")]:[];
  const initialScope=JSON.stringify([weaponLayoutScope(),field("race"),field("ilevel")]);
  const canContinue=()=>continueWhenReady&&
    (searchTrinkets?Boolean(state.token&&field("spec")&&field("race")&&validTargetIlevel()):hasRequiredSelections())&&
    initialScope===JSON.stringify([weaponLayoutScope(),field("race"),field("ilevel")])&&
    (!oilUseIntent||Boolean(selectedFullVerifiedOil()))&&
    (searchTrinkets||priorTrinkets.every((id,i)=>id&&id===field("trinket"+(i+1))&&
      seasonChoice("trinket",Number(id))))&&!optimizerNeedsSeasonPreparation();
  // Exact selected sources must not invoke Native Build from optimizer entry.
  const selectedVariant=explicitSelectedEnvironmentRequested();
  // Any changed target/track/layout within an observed common season is
  // part of the requested calculation. Only actual Start may stay here;
  // first-season and explicit equipment preparation keep their old flow.
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  const keepOptimizer=continueWhenReady&&observedCommonSeasonForPreparation(build);
  if(!keepOptimizer){
    guideSettingsIntent="season";
    switchView("settings");
  }
  const report=selectedVariant?
    await prepareUserSelectedEnvironment(keepOptimizer):await buildSeasonEnvironment(false,true);
  if(report===null)return true; // cancellation or stale response
  // The exact installed read-only path returns true, not a Build receipt.
  if(selectedVariant&&report===true&&!optimizerNeedsSeasonPreparation()){
    if(currentView!=="optimizer")switchView("optimizer");
    if(canContinue())return false;
    setNotice("환경 준비 완료 · 장신구와 계산 조건을 확인하세요.");
    return true;
  }
  if(report?.web_environment_scope?.environment_ready!==true ||
     report?.web_environment_scope?.environment_installed!==true ||
     optimizerNeedsSeasonPreparation()) {
    if(!keepOptimizer)switchView("settings");
    throw Error("SEASON_INITIAL_USER_BUILD_READY_REQUIRED");
  }
  if(currentView!=="optimizer")switchView("optimizer");
  if(canContinue())return false;
  setNotice("시즌 준비 완료 · 장신구와 계산 조건을 확인하세요.");
  return true;
}
// All explicit new-run entry points share preparation and final input validation.
function validateOptimizerPreparationInput({equipmentOnly=false,searchTrinkets=false,searchCrafts=false}={}) {
  // Validate the SimC link before any costly season-source/API or Native work.
  // Explicit season-only setup in settings remains independently available.
  manualFinalTOrNull();
  if(!equipmentOnly){
    // Reject an incompatible execution draft before expensive source preparation.
    readExecutionReviewControls();
    validateTalentProfile193();
    requireAppliedSeasonModuleInputs();
    // Only inspect resolved choices here. Catalog preparation can still
    // restore a missing definition; final buildRequest verifies all refs.
    requireSeasonModuleOwnership(seasonModuleDraft());
    requireSelectedSocketInput();
    requireDistinctSelectedGearSlots(searchCrafts);
    const issue=knownSelectedEquipmentIssue({searchTrinkets,searchCrafts});
    if(issue)throw Object.assign(Error(issue.message),{localInputCode:issue.code,
      ...(issue.row?{localInputSlot:issue.slot,localInputField:"item_id",
        localCraftItemId:issue.itemId}:{} )});
  }
  if(!$("binary").checkValidity()||!$("revision").checkValidity()) {
    switchView("settings");
    $("simc-auto-prepare-btn").focus();
    throw Object.assign(Error("SimulationCraft를 먼저 준비하세요. 자동 설치 또는 기존 설치 직접 연결을 이용할 수 있습니다."),{localInputCode:"USER_SIMC_CONNECTION_REQUIRED"});
  }
}
async function prepareCommonOptimizerRequest(options={}, {markPhase=()=>{},onOptions=()=>{},onStage=()=>{}}={}) {
  onStage("시즌 환경 확인 및 준비");
  if(await prepareSeasonBeforeOptimizerStart(true,options))return null;
  onOptions();markPhase("ENVIRONMENT_PREPARATION");
  if(!options.searchCrafts){onStage("제작장비 입력 준비");await prepareMissingCraftedDefault();}
  onStage("선택 옵션 원본 확인");
  await retrySelectedCommonOptionCatalogBeforeStart();
  onStage("소모품 선택 확인");
  await repairSelectedOptionalBeforeStart();
  markPhase("REQUEST_INPUT");onStage("최종 계산 조건 검증");
  return buildRequest(options);
}
// Addons use the existing core busy/diagnostic owner, not another Build or
// solver. A null result means preparation stopped for explicit user review.
async function prepareAddonOptimizerRequest(options={}, {onStage=()=>{},afterRequest=null}={}) {
  if(state.busy||state.running||state.pendingStartId||state.executionStatusUncertain)
    throw Error("기존 실행 상태를 먼저 확인하세요.");
  const origin=currentView;
  return withBusy(async(markPhase)=>{
    markPhase("INITIAL_INPUT");onStage("공통 입력 확인");validateOptimizerPreparationInput(options);
    markPhase("ENVIRONMENT_PREPARATION");
    const request=await prepareCommonOptimizerRequest(options,{markPhase,onStage});
    if(request&&afterRequest)await afterRequest(request);
    if(request&&origin==="addon-b"&&currentView==="optimizer")switchView("addon-b");
    return request;
  },"optimizer",{propagate:true});
}
// Prepare only missing selected J variants against the already validated
// common request. The original selected-layout Build owns source reuse,
// Native static evidence, and installation. Never temporarily edit the
// ordinary gem selector or bind a different candidate's equipment catalog.
async function prepareAddonGemLayouts(request,intents,{onStage=()=>{},stillMatches=()=>true}={}){
  const guard=()=>{
    if(!stillMatches())throw Error("특수보석 준비 중 계산 조건이 변경되었습니다. 다시 선택하세요.");
  };
  guard();
  const sockets=request.user_socket_total,build=request.installed_season_game_build;
  const level=request.controls.ilevel,spec=request.controls.class+"/"+request.controls.spec;
  const alternate=request.controls.weapon_form||null;
  const layoutScope=weaponLayoutScope(spec,alternate);
  const shaPattern=/^[a-f0-9]{64}$/;
  const sameOils=(a,b)=>Object.keys(a||{}).length===Object.keys(b||{}).length&&
    Object.entries(a||{}).every(([hand,id])=>(b||{})[hand]===id);
  if(!Array.isArray(intents)||!intents.length||intents.length>64||
     new Set(intents.map(x=>x.special_gem_id)).size!==intents.length||
     !Number.isSafeInteger(sockets)||sockets<4||sockets>64)
    throw Error("특수보석 후보 또는 소켓 수를 다시 확인하세요.");
  const rows=matchingInstalledGemVariants().filter(v=>v.socket_total===sockets);
  const base=rows.find(v=>v.installed_manifest_sha256===request.installed_manifest_sha256&&
    v.special_gem_id===request.user_special_gem_id);
  const matches=(v,gem,sha)=>v.special_gem_id===gem&&v.installed_manifest_sha256===sha&&
    v.socket_total===sockets;
  // Cached-only campaigns retain the original SHA-only path with no new
  // source reads or Build calls. For an actual miss the physical F/O
  // anchor must be the exact common installation, not a menu default.
  for(const x of intents){
    if(x.special_gem_id!==null&&(!Number.isSafeInteger(x.special_gem_id)||x.special_gem_id<=0))
      throw Error("특수보석 후보를 다시 선택하세요.");
    if(x.installed_manifest_sha256!==null&&
       (!shaPattern.test(x.installed_manifest_sha256)||
        !rows.some(v=>matches(v,x.special_gem_id,x.installed_manifest_sha256))))
      throw Error("설치된 특수보석 후보의 조건이 변경되었습니다.");
  }
  const missing=intents.filter(x=>x.installed_manifest_sha256===null);
  if(!missing.length)return intents;
  const oils=request.selected_oil_item_ids_by_hand||{};
  if(!base||!Number.isSafeInteger(base.flask_item_id)||base.flask_item_id<=0||
     !["general","fury_dual_2h"].includes(base.reference_G_track)||
     !sameOils(base.selected_oil_item_ids_by_hand,oils)||
     (request.selected_flask_item_id!==null&&request.selected_flask_item_id!==base.flask_item_id)||
     !installedConsumableScopeMatches(state.oilCatalog)||
     state.oilCatalog.game_build!==build||Number(state.oilCatalog.target_ilevel)!==level)
    throw Error("특수보석 비교의 공통 영약·기름 설치 조건을 다시 확인하세요.");
  // Source-only choices are intent, not trusted numeric J. Conflicting
  // already-installed layouts may not be treated as a cache miss.
  for(const x of missing){
    if(rows.some(v=>v.special_gem_id===x.special_gem_id)||
       (x.special_gem_id!==null&&!specialGemIntentAvailable(x.special_gem_id)))
      throw Error("특수보석 후보의 원본 또는 검증 설치본을 다시 확인하세요.");
    if(spec==="warrior/fury"&&(sockets>4||x.special_gem_id!==null)&&
       base.reference_G_track!=="fury_dual_2h")
      throw Error("분노 전사의 보석 비교에는 동일한 양손 무기 G 환경이 필요합니다.");
  }
  const prepared=new Map();
  for(const [i,x] of missing.entries()){
    guard();
    const gem=x.special_gem_id;
    onStage("특수보석 환경 준비 "+(i+1)+"/"+missing.length);
    const observed=selectedObservedSimcBuild();
    // Same parameters as the ordinary selected-user environment Build,
    // with the exact common F and O pinned, and cache-first G/F/O reuse.
    const payload={game_build:build,target_ilevel:level,reference_G_track:base.reference_G_track,
      native_G_binary:request.binary,consumable_native_binary:request.binary,
      auto_native_F_requested:true,auto_native_O_requested:Object.keys(oils).length>0,
      selected_flask_item_id:base.flask_item_id,selected_oil_item_ids_by_hand:oils,
      prefer_installed_variant:true,existing_special_gem_id:gem,source_target_socket_count:sockets,
      ...(alternate||sockets>4||gem!==null?{socket_profile_spec:layoutScope}:{}),
      ...(observed?{observed_simc_build:observed}:{}),simc_revision_hint:request.revision};
    const report=await api("/api/v1/environment/season-build",{method:"POST",payload});
    guard();
    const scope=report?.web_environment_scope;
    const sha=report?.installed_manifest_sha256||
      report?.source_compilation?.verified_environment_install?.manifest_sha256||
      report?.zero_history_build?.versioned_environment_installed?.manifest_sha256;
    if(scope?.environment_ready!==true||scope.environment_installed!==true||
       scope.dps_optimization_started!==false||scope.game_build!==build||
       scope.target_ilevel!==level||scope.reference_G_track_requested!==base.reference_G_track||
       scope.selected_flask_item_id!==base.flask_item_id||
       !sameOils(scope.selected_oil_item_ids_by_hand,oils)||
       scope.existing_special_gem_id!==gem||scope.source_target_socket_count!==sockets||
       (payload.socket_profile_spec&&(scope.socket_profile_spec!==layoutScope))||
       !shaPattern.test(sha||""))
      throw Error("선택 특수보석 환경 준비 미완료 · "+(gem===null?"미사용":"ItemID "+gem));
    prepared.set(gem,sha);
  }
  // Read the exact installed catalogue once for all newly prepared variants;
  // preserve the user's original single selection and common bound SHA.
  onStage("특수보석 검증 설치본 확인");
  await refreshInstalledOilLoadouts({stillMatches,preserveRequestIntent:true});
  guard();
  const verified=matchingInstalledGemVariants();
  const exact=intents.map(x=>({special_gem_id:x.special_gem_id,
    installed_manifest_sha256:x.installed_manifest_sha256||prepared.get(x.special_gem_id)}));
  if(exact.some(x=>!verified.some(v=>matches(v,x.special_gem_id,x.installed_manifest_sha256)&&
       v.reference_G_track===base.reference_G_track&&v.flask_item_id===base.flask_item_id&&
       sameOils(v.selected_oil_item_ids_by_hand,oils))))
    throw Error("특수보석별 정확한 검증 설치본을 확인할 수 없습니다.");
  return exact;
}
// Optional data modules are separate from the core environment and budget.
let seasonModuleCatalog=null,seasonModuleReadSequence=0;
let seasonAutoPreparation=null,seasonAutoPending=null;
const seasonDisabledModules=new Set();
// Page-local edits are neither applied modules nor saved scenarios.
const seasonPendingInputs=new Map();
function seasonPendingKey(doc){
  return JSON.stringify([seasonModuleScope(),doc.definition_id,doc.definition_sha256]);
}
function seasonPendingFor(doc){return seasonPendingInputs.get(seasonPendingKey(doc));}
function rememberSeasonPending(doc,value,changed){
  const key=seasonPendingKey(doc);
  if(changed)seasonPendingInputs.set(key,{label:seasonModuleDisplayLabel(doc),value});
  else seasonPendingInputs.delete(key);
  const row=document.querySelector('#season-module-list [data-definition-id="'+doc.definition_id+'"]');
  if(row)lab88ModuleState(row,!!seasonPendingFor(doc));
}
// Presentation only: never create, apply or remove a module reference here.
function lab88ModuleState(row,pending){
  const label=row.querySelector('.lab88-module-state');if(!label)return;
  const applied=row.dataset.applied==='true';
  label.dataset.state=pending?'pending':applied?'applied':'off';
  label.textContent=pending?(applied?'변경 미적용 · 이전 설정 유지':'변경 미적용'):applied?'적용됨':'미사용';
}
function lab88ModuleHeading(row,applied,pending){
  const title=row.querySelector(':scope > label');if(!title)return;
  row.dataset.applied=String(applied);
  const header=document.createElement('div');header.className='lab88-module-heading';
  const status=document.createElement('span');status.className='lab88-module-state';status.setAttribute('role','status');
  title.before(header);header.append(title,status);lab88ModuleState(row,pending);
}
function requireAppliedSeasonModuleInputs(){
  if(!seasonPendingInputs.size)return;
  const labels=[...seasonPendingInputs.values()].map(x=>x.label).join(", ");
  $("season-module-status").textContent="미적용 변경사항 · "+labels+" · 적용하거나 변경을 취소하세요.";
  throw Object.assign(Error("특수 콘텐츠에 미적용 변경사항이 있습니다. 적용하거나 변경을 취소해 주세요."),
    {localInputCode:"USER_SEASON_MODULE_EDIT_PENDING"});
}
async function prepareSeasonModuleModels(){
  const scope=seasonModuleScope(),key=JSON.stringify(scope);
  if(!/^\d+(?:\.\d+){3}$/.test(scope.game_build)||!/^[a-f0-9]{40}$/.test(scope.revision))return;
  if(seasonAutoPending?.key===key)return seasonAutoPending.promise;
  const owner={key};seasonAutoPending=owner;
  owner.promise=(async()=>{
    const status=$("season-module-status");
    try{
      status.textContent="SimC 원본에서 선택형 입력을 준비하는 중…";
      const prepared=await api("/api/v1/season-content/prepare-models",{method:"POST",payload:scope});
      if(seasonAutoPending!==owner||key!==JSON.stringify(seasonModuleScope()))return;
      if(prepared.scope&&(prepared.scope.revision!==scope.revision||prepared.scope.game_build!==scope.game_build))
        throw Error("SEASON_MODULE_PREPARATION_SCOPE_MISMATCH");
      seasonAutoPreparation={key,report:prepared};
      await refreshSeasonModules();
    }catch(err){
      if(seasonAutoPending===owner&&key===JSON.stringify(seasonModuleScope())){
        await refreshSeasonModules();
        status.textContent="특수 콘텐츠 원본 준비 미확정 · "+err.message+" · 기본 계산 이용 가능";
      }
    }finally{if(seasonAutoPending===owner)seasonAutoPending=null;}
  })();
  return owner.promise;
}
let seasonDiscoveryScopeKey="",seasonDiscoveryPending=null;
function resetSeasonDiscoveryScope(){
  const key=JSON.stringify(seasonModuleScope());
  if(key===seasonDiscoveryScopeKey)return;
  seasonDiscoveryScopeKey=key;seasonDiscoveryPending=null;
  seasonDisabledModules.clear();
  seasonPendingInputs.clear(); // source-scope switch, never change saved refs
  if(seasonAutoPreparation?.key!==key)seasonAutoPreparation=null;
  $("season-module-discover").disabled=false;
  $("season-module-discovery-status").textContent="";
  $("season-module-discovery-list").replaceChildren();
}
async function createManualSeasonInputModel(){
  const scope=seasonModuleScope(),scopeKey=JSON.stringify(scope),button=$("season-local-create");
  const status=$("season-module-discovery-status");
  const name=field("season-local-key").trim(),source=field("season-local-source").trim();
  if(button.disabled)return;
  if(!/^\d+(?:\.\d+){3}$/.test(scope.game_build)||!/^[a-f0-9]{40}$/.test(scope.revision)||
     !/^[A-Za-z_][A-Za-z0-9_]*$/.test(name)||!source){
    status.textContent="현재 빌드·revision, 정확한 옵션명과 SimC 원본 경로를 입력하세요.";return;
  }
  button.disabled=true;
  try{
    const result=await api("/api/v1/season-content/register-local",{method:"POST",payload:{
      ...scope,label:name,fields:[{key:name,label:name,separator:"",source_path:source}]}});
    if(scopeKey!==JSON.stringify(seasonModuleScope()))return;
    if(result?.status!=="LOCAL_INPUT_DEFINITION_AVAILABLE")throw Error("SEASON_LOCAL_REGISTRATION_FAILED");
    await refreshSeasonModules();
    if(scopeKey===JSON.stringify(seasonModuleScope()))status.textContent="입력 모델 생성 완료 · 모듈 목록에서 값을 적용하세요.";
  }catch(err){if(scopeKey===JSON.stringify(seasonModuleScope()))status.textContent="직접 입력 모델 생성 실패 · "+err.message;}
  finally{button.disabled=false;}
}
async function discoverSeasonInputs(){
  resetSeasonDiscoveryScope();
  const scope=seasonModuleScope(),key=seasonDiscoveryScopeKey;
  const status=$("season-module-discovery-status"),root=$("season-module-discovery-list");
  const button=$("season-module-discover");
  if(seasonDiscoveryPending)return;
  if(!/^\d+(?:\.\d+){3}$/.test(scope.game_build)||!/^[a-f0-9]{40}$/.test(scope.revision)){
    status.textContent="정확한 게임 빌드와 SimC revision이 필요합니다. 기본 계산은 이용 가능합니다.";
    return;
  }
  const owner={};seasonDiscoveryPending=owner;button.disabled=true;
  status.textContent="SimC 입력 후보 조사 중…";root.replaceChildren();
  const current=()=>seasonDiscoveryPending===owner&&key===JSON.stringify(seasonModuleScope());
  try{
    const report=await api("/api/v1/season-content/inspect-source",
      {method:"POST",payload:{...scope,auto_discover:true}});
    if(!current())return;
    if(!report||!Array.isArray(report.candidates))throw Error("SOURCE_DISCOVERY_RESPONSE_INVALID");
    if(report.source_revision&&(report.source_revision!==scope.revision||report.game_build!==scope.game_build))
      throw Error("SOURCE_DISCOVERY_SCOPE_MISMATCH");
    const coverage=report.examined_profiles===undefined?"":(" · 대표 프로필 "+report.examined_profiles+"/"+(report.plan?.profile_count??"?")+"개 표본");
    status.textContent=report.status==="OPTION_INPUT_CANDIDATES"?
      ("입력 후보 "+report.candidate_count+"개"+coverage+" · 용도 확인 필요"):
      report.status==="NO_CANDIDATES_IN_EXAMINED_SCOPE"?
      ("조사 범위 내 후보 없음"+coverage+" · 기본 계산 이용 가능"):
      "자동 조사 미확정 · 기본 계산은 이용 가능합니다.";
    for(const candidate of report.candidates){
      const details=document.createElement("details");details.className="fold";
      const summary=document.createElement("summary");
      summary.textContent=candidate.option_key+(candidate.registration_evidence?.length?" · 등록 위치 발견":" · 등록 위치 미확인");
      const input=document.createElement("textarea");input.readOnly=true;input.rows=3;
      input.value=(candidate.observed_values||[]).map(v=>candidate.option_key+v.operator+v.value).join("\n");
      input.setAttribute("aria-label",candidate.option_key+" 원본 관측 입력");
      const evidence=document.createElement("p");evidence.className="hint";
      evidence.textContent=(candidate.registration_evidence||[]).map(x=>x.path+":"+x.line).join(" · ")||"자동 입력으로 확정되지 않았습니다.";
      details.append(summary,input,evidence);
      const callback=candidate.callback_observation;
      if(callback){
        const finding=document.createElement("div");finding.className="source-callback-observation";
        const message=document.createElement("p");message.className="hint";
        if(callback.status==="FINITE_ACTOR_ENUM_OBSERVED"){
          summary.textContent=candidate.option_key+" · 선택 문법 확인";
          message.textContent="원본 소비 함수에서 확인된 값입니다. 적용 범위·기본값·예산 소유권은 미확정이며 자동 적용되지 않습니다.";
          finding.append(message);
          for(const choice of callback.input_model.choices){
            const line=document.createElement("p");line.className="hint";
            line.textContent=[choice.token,...choice.aliases].join(" / ");finding.append(line);
          }
          const source=document.createElement("p");source.className="hint";
          source.textContent=callback.source.path+":"+callback.consumer_lines.join("–")+" · "+callback.target_member;
          finding.append(source);
        }else{
          message.textContent="콜백형 입력 · 분석되지 않은 문법 (자동 적용하지 않음)";
          finding.append(message);
        }
        details.append(finding);
      }
      if(candidate.local_input?.available){
        const label=document.createElement("input");label.type="text";label.value=candidate.option_key;
        label.maxLength=160;label.setAttribute("aria-label","사용자 모듈 이름");
        const sep=document.createElement("select");sep.setAttribute("aria-label","값 구분자");
        for(const delimiter of ["","/",",",";","|",":"])sep.appendChild(option(delimiter,delimiter||"단일 값 · 직접 입력"));
        sep.value=candidate.local_input.separator||"";
        const hint=document.createElement("p");hint.className="hint";
        hint.textContent="선택한 옵션의 직접 입력 모델을 만듭니다. 기존 CHMV 예산 외 정적 rating을 추가하지 않는 입력에 사용하세요. 실제 효과·오류는 SimC가 처리합니다.";
        const create=document.createElement("button");create.type="button";create.className="btn secondary";create.textContent="입력 모델 만들기";
        create.addEventListener("click",async()=>{
          if(create.disabled||key!==JSON.stringify(seasonModuleScope()))return;
          create.disabled=true;
          try{
            const result=await api("/api/v1/season-content/register-local",{method:"POST",payload:{
              ...scope,label:label.value,fields:[{key:candidate.option_key,label:label.value,separator:sep.value}]}});
            if(key!==JSON.stringify(seasonModuleScope()))return;
            if(result?.status!=="LOCAL_INPUT_DEFINITION_AVAILABLE")throw Error("SEASON_LOCAL_REGISTRATION_FAILED");
            await refreshSeasonModules();
            if(key===JSON.stringify(seasonModuleScope()))status.textContent="입력 모델 생성 완료 · 모듈 목록에서 값을 적용하세요.";
          }catch(err){if(key===JSON.stringify(seasonModuleScope()))status.textContent="입력 모델 생성 실패 · "+err.message;}
          finally{create.disabled=false;}
        });
        details.append(hint,label,sep,create);
      }
      root.append(details);
    }
  }catch(err){
    if(current())status.textContent="원본 조사 실패 · "+err.message+" · 기존 선택 유지";
  }finally{
    if(seasonDiscoveryPending===owner){seasonDiscoveryPending=null;button.disabled=false;}
  }
}
function seasonModuleScope(){
  return {game_build:field("season-game-build")||state.verifiedInstalledBuildFromThisPage||
    (state.oilCatalog?.game_build===selectedObservedSimcBuild()?state.oilCatalog?.game_build:"")||"",
    revision:field("revision")};
}
function seasonModuleScopeMatches(catalog=seasonModuleCatalog){
  const scope=seasonModuleScope();
  return catalog?.game_build===scope.game_build&&catalog?.simc_revision===scope.revision;
}
function seasonModuleReferences(rows){
  if(!Array.isArray(rows)||rows.length>4)throw Error("시즌 특수 콘텐츠 저장 형식을 확인해 주세요.");
  const seen=new Set();
  return rows.map(row=>{
    if(!row||typeof row!=="object"||!/^[a-z][a-z0-9_]{0,95}$/.test(row.definition_id||"")||
       !/^[a-f0-9]{64}$/.test(row.definition_sha256||"")||
       !/^[a-z][a-z0-9_]{0,95}$/.test(row.variant_id||"")||seen.has(row.definition_id))
      throw Error("시즌 특수 콘텐츠 저장 형식을 확인해 주세요.");
    seen.add(row.definition_id);
    const ref={definition_id:row.definition_id,definition_sha256:row.definition_sha256,variant_id:row.variant_id};
    if(Object.hasOwn(row,"manual_assignments")){
      const values=row.manual_assignments;
      if(row.variant_id!=="manual"||!values||typeof values!=="object"||Array.isArray(values)||
         !Object.keys(values).length||Object.keys(values).length>16||
         Object.entries(values).some(([k,v])=>!/^[A-Za-z_][A-Za-z0-9_.]*$/.test(k)||
           typeof v!=="string"||!v.length||v.length>4096||/[\s"'\\#]/u.test(v)||v.includes("$(")))
        throw Error("시즌 특수 콘텐츠 수동 입력 형식을 확인해 주세요.");
      ref.manual_assignments=Object.fromEntries(Object.entries(values).sort(([a],[b])=>a.localeCompare(b)));
    }
    return ref;
  }).sort((a,b)=>a.definition_id.localeCompare(b.definition_id));
}
function seasonModuleDraft(){
  return seasonModuleReferences(JSON.parse(field("season-module-intent")||"[]"));
}
function seasonModuleOptionKeys(doc){
  if(doc.input_model)return doc.input_model.fields.map(f=>f.key);
  return doc.choice_model?[doc.choice_model.option_key]:Object.keys(doc.variants?.[0]?.assignments||{});
}
function seasonModuleRefVariant(doc,ref){
  if(ref?.variant_id!=="manual")return seasonModuleVariant(doc,ref?.variant_id);
  const keys=seasonModuleOptionKeys(doc),values=ref.manual_assignments;
  return values&&Object.keys(values).length&&Object.keys(values).every(k=>keys.includes(k))?
    {id:"manual",label:"사용자 직접 입력",assignments:values}:null;
}
function seasonModuleVariant(doc,id){
  if(!doc?.choice_model)return doc?.variants?.find(v=>v.id===id)||null;
  if(!/^pick_(?:0|[1-9][0-9]?)(?:_(?:0|[1-9][0-9]?))*$/.test(id||""))return null;
  const model=doc.choice_model,picks=id.split("_").slice(1).map(Number);
  if(picks.length!==model.groups.length)return null;
  const choices=[];
  for(let i=0;i<picks.length;i++){
    const group=model.groups[i],pick=picks[i];
    if(!pick){if(group.required)return null;continue;}
    if(!group.choices[pick-1])return null;
    choices.push(group.choices[pick-1]);
  }
  return {id,label:choices.map(c=>c.label).join(" / "),
    assignments:{[model.option_key]:choices.map(c=>c.token).join(model.separator)}};
}
function seasonModulePickForAssignments(doc,assignments){
  const model=doc.choice_model;
  if(!model||!assignments||Object.keys(assignments).length!==1||
     typeof assignments[model.option_key]!=="string")return null;
  const tokens=assignments[model.option_key].split(model.separator);
  if(new Set(tokens).size!==tokens.length)return null;
  const picks=[];
  for(const g of model.groups){
    const hits=g.choices.map((c,i)=>tokens.includes(c.token)?i+1:0).filter(Boolean);
    if(hits.length>1)return null;
    picks.push(hits[0]||0);
  }
  const id="pick_"+picks.join("_");
  const reconstructed=model.groups.map((g,i)=>g.choices[picks[i]-1]?.token)
    .filter(Boolean).join(model.separator);
  return reconstructed===assignments[model.option_key]?id:null;
}
function seasonModuleDefinition(ref,catalog=seasonModuleCatalog){
  if(!seasonModuleScopeMatches(catalog))return null;
  const doc=catalog.modules?.find(m=>m.definition_id===ref.definition_id&&
    m.definition_sha256===ref.definition_sha256);
  return doc&&seasonModuleRefVariant(doc,ref)?doc:null;
}
// Match the existing backend ownership rule on effective assignments, not
// merely the list of options a definition is capable of exposing.
function requireSeasonModuleOwnership(refs){
  const modules=new Map(),keys=new Map();
  for(const ref of refs){
    const doc=seasonModuleDefinition(ref);
    if(!doc)continue; // unresolved saved refs have their own existing recovery path
    const assignments=seasonModuleRefVariant(doc,ref).assignments;
    const conflict=modules.get(doc.module_key);
    const key=Object.keys(assignments).find(k=>keys.has(k.toLowerCase()));
    if(conflict||key){
      const prior=conflict||keys.get(key.toLowerCase());
      throw Object.assign(Error("특수 콘텐츠 입력이 중복됩니다 · "+seasonModuleDisplayLabel(prior)+" / "+seasonModuleDisplayLabel(doc)+(key?" · "+key:"")+" · 한쪽의 중복 입력을 해제하세요."),
        {localInputCode:"USER_SEASON_MODULE_OWNERSHIP_CONFLICT"});
    }
    modules.set(doc.module_key,doc);
    for(const k of Object.keys(assignments))keys.set(k.toLowerCase(),doc);
  }
}
function requireSeasonModuleChoices(refs){
  if(refs.some(ref=>!seasonModuleDefinition(ref)))
    throw Object.assign(Error("시즌 특수 콘텐츠 선택을 현재 SimC 원본에서 다시 확인하거나 미사용으로 바꿔 주세요."),
      {localInputCode:"USER_SEASON_MODULE_UNVERIFIED"});
  requireSeasonModuleOwnership(refs);
  return refs;
}
function seasonModuleDescription(refs){
  if(!refs.length)return "미사용";
  return refs.map(ref=>{
    const doc=seasonModuleDefinition(ref);
    return doc?doc.label+" · "+seasonModuleRefVariant(doc,ref).label+
      (ref.variant_id==="manual"?" · "+Object.entries(ref.manual_assignments).map(([k,v])=>k+"="+v).join(" / "):""):
      ref.definition_id+" · "+ref.variant_id+" (현재 원본 미확인)";
  }).join("\n");
}
function setSeasonModuleDraft(rows,{edited=false,settledDoc=null}={}){
  const refs=seasonModuleReferences(rows);
  if(!edited||!settledDoc)seasonPendingInputs.clear();
  else seasonPendingInputs.delete(seasonPendingKey(settledDoc));
  $("season-module-intent").value=JSON.stringify(refs);
  for(const ref of refs)seasonDisabledModules.delete(ref.definition_id);
  // Restores and user edits use the same reference owner.
  renderSeasonModules();
  if(edited){
    if(state.lastUserBlocker)clearUserBlocker();
    updateBudgetPreview();
    if(typeof designRefreshOptimizer==="function")designRefreshOptimizer();
  }
}
function changeSeasonModule(doc,variantId,manualAssignments=null,displayRef=null){
  const targetKeys=seasonModuleOptionKeys(doc).slice().sort().join("|");
  // Explicit apply may replace an unresolved manual reference only when the
  // new verified definition owns the exact same input keys. Never auto-admit
  // the old reference, infer a variant, or clear an unrelated saved module.
  const replacement=variantId?seasonModuleRefVariant(doc,{variant_id:variantId,manual_assignments:manualAssignments}):null;
  const replacementKeys=replacement?Object.keys(replacement.assignments).sort().join("|"):null;
  const remaining=seasonModuleDraft().filter(r=>{
    const prior=seasonModuleDefinition(r);
    return r.definition_id!==doc.definition_id&&r.definition_id!==displayRef?.definition_id&&
      !(doc.choice_model?.supersedes||[]).includes(r.definition_id)&&
      prior?.module_key!==doc.module_key&&
      (!variantId||!prior||seasonModuleOptionKeys(prior).slice().sort().join("|")!==targetKeys)&&
      !(!prior&&replacementKeys&&r.variant_id==="manual"&&
        Object.keys(r.manual_assignments||{}).sort().join("|")===replacementKeys);
  });
  if(variantId){
    const ref={definition_id:doc.definition_id,definition_sha256:doc.definition_sha256,variant_id:variantId};
    if(manualAssignments!==null)ref.manual_assignments=manualAssignments;
    requireSeasonModuleChoices(seasonModuleReferences([ref]));remaining.push(ref);
    // Validate before replacing the applied draft or discarding its edit.
    requireSeasonModuleOwnership(seasonModuleReferences(remaining));
  }
  setSeasonModuleDraft(remaining,{edited:true,settledDoc:doc});
}
function renderReviewedModuleChoices(doc,refs,row){
  const model=doc.choice_model,selected=refs.find(r=>r.definition_id===doc.definition_id||
    (model.supersedes||[]).includes(r.definition_id));
  const previous=selected&&seasonModuleDefinition(selected);
  const previousVariant=previous&&seasonModuleRefVariant(previous,selected);
  const initial=previous===doc&&selected.variant_id!=="manual"?selected.variant_id:
    previousVariant?seasonModulePickForAssignments(doc,previousVariant.assignments):null;
  const initialPicks=initial?initial.split("_").slice(1).map(Number):[];
  const picks=seasonPendingFor(doc)?.value?.picks||initialPicks;
  const scope=document.createElement("p");scope.className="hint";scope.textContent="SimC 입력 항목을 선택하세요. 일부만 적용해도 됩니다. 게임 내 해금 상태는 사용자 판단입니다.";
  row.append(scope);
  const selectors=[];
  const groupGrid=document.createElement("div");groupGrid.className="lab88-module-fields";
  for(let i=0;i<model.groups.length;i++){
    const group=model.groups[i],fieldRow=document.createElement("div");fieldRow.className="field";
    const id="season-module-"+doc.definition_id+"-"+group.id;
    const label=document.createElement("label");label.htmlFor=id;label.textContent=group.label;
    const select=document.createElement("select");select.id=id;
    select.appendChild(option("0","미적용"));
    group.choices.forEach((choice,j)=>select.appendChild(option(String(j+1),choice.label)));
    select.value=String(picks[i]??0);
    selectors.push(select);fieldRow.append(label,select);groupGrid.append(fieldRow);
  }
  row.append(groupGrid);
  const controls=document.createElement("div");controls.className="actions";
  const apply=document.createElement("button");apply.type="button";apply.className="btn secondary";
  apply.textContent="선택 적용";
  const off=document.createElement("button");off.type="button";off.className="btn secondary";
  off.textContent="미사용";
  const currentId=()=> "pick_"+selectors.map(s=>s.value).join("_");
  const value=()=>model.groups.map((g,i)=>g.choices[Number(selectors[i].value)-1]?.token)
    .filter(Boolean).join(model.separator);
  const preview=document.createElement("p");preview.className="hint";
  const undo=document.createElement("button");undo.type="button";undo.className="btn secondary";undo.textContent="변경 취소";
  undo.addEventListener("click",()=>{seasonPendingInputs.delete(seasonPendingKey(doc));renderSeasonModules();});
  const refresh=(track=false)=>{
    const v=value(),chosen=selectors.map(s=>Number(s.value));
    const changed=chosen.some((x,i)=>x!==(initialPicks[i]??0));
    if(track===true)rememberSeasonPending(doc,{picks:chosen},changed);
    const pending=!!seasonPendingFor(doc);
    preview.textContent=(pending?"변경 미적용 · ":"")+(v?chosen.filter(Boolean).length+"개 항목 선택":"선택 없음");
    preview.title=v?model.option_key+"="+v:"";
    undo.hidden=!pending;
    apply.disabled=!v||(previousVariant?.assignments?.[model.option_key]===v);
  };
  selectors.forEach(s=>s.addEventListener("change",()=>refresh(true)));
  apply.addEventListener("click",()=>{
    const id=currentId(),v=value();
    if(!v)return;
    try{
      if(seasonModuleVariant(doc,id))changeSeasonModule(doc,id);
      else changeSeasonModule(doc,"manual",{[model.option_key]:v});
    }catch(err){$("season-module-status").textContent=err.message+" · 기존 선택 유지";}
  });
  off.addEventListener("click",()=>{seasonDisabledModules.add(doc.definition_id);changeSeasonModule(doc,"",null,selected);});
  controls.classList.add("lab88-module-actions");controls.append(preview,apply,undo,off);row.append(controls);refresh();
}


function sourceChoiceState(structure,value){
  const tokens=value?value.split(structure.separator):[],selected=new Map();
  let unknown=false;
  for(const token of tokens){
    const key=token.split(structure.suffix_separator)[0].toLowerCase();
    const found=structure.groups.flatMap((g,i)=>g.choices.filter(c=>key===c.token||c.aliases.includes(key)).map(c=>({i,c})));
    if(found.length!==1||selected.has(found[0].i)){unknown=true;continue;}
    selected.set(found[0].i,{token,c:found[0].c});
  }
  return {tokens,selected,unknown};
}
// UI-only normalized model. Exact assignment strings remain the sole input owner.
// Historical structure definitions are projected at read time, not rewritten.
function sourceInputModel(field){
  if(field.structure){
    return {kind:"ordered_choices",grammar:field.structure,rows:field.structure.groups.map((g,i)=>({
      kind:g.mode==="OPTIONAL_INDEPENDENT"?"independent":"enum",mode:g.mode,
      label:"항목 "+(i+1),choices:g.choices,position:g.position??null
    }))};
  }
  const p=field.presentation;
  if(p?.kind==="scalar"&&["boolean","integer","unsigned","decimal"].includes(p.value_type)){
    return {kind:"scalar",grammar:p,rows:[{kind:p.value_type==="boolean"?"enum":"number",
      label:"값",choices:p.value_type==="boolean"?[{token:"0",label:"끄기 (0)"},{token:"1",label:"켜기 (1)"}]:[]}]};
  }
  return {kind:"raw",rows:[]};
}
function sourceScalarKnown(grammar,value){
  if(value==="")return true;
  return ({boolean:/^[01]$/,integer:/^[+-]?[0-9]+$/,unsigned:/^\+?[0-9]+$/,
    decimal:/^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$/})[grammar.value_type]?.test(value)===true;
}
function sourceInputState(model,value){
  if(model.kind==="ordered_choices")return sourceChoiceState(model.grammar,value);
  return {unknown:model.kind==="scalar"&&!sourceScalarKnown(model.grammar,value),
    selected:new Map([[0,{token:value,c:{token:value}}]])};
}
function sourceInputEdit(model,raw,i,value){
  const state=sourceInputState(model,raw);
  if(model.kind==="scalar")return value;
  if(model.kind!=="ordered_choices"||state.unknown)return raw;
  const old=state.selected.get(i);
  if(old?.c.token===value)return raw;
  if(old){
    const at=state.tokens.indexOf(old.token);
    if(value)state.tokens[at]=value;else state.tokens.splice(at,1);
  }else if(value)state.tokens.push(value);
  return state.tokens.join(model.grammar.separator);
}
function sourceHasStructuredInput(field){
  return !!field.structure||(field.presentation?.kind==="scalar"&&
    ["boolean","integer","unsigned","decimal"].includes(field.presentation.value_type));
}
function sourceFieldDisplayLabel(field){
  return field.label===field.key&&/^[a-z][a-z0-9_]*$/.test(field.label)?
    field.label.replaceAll("_"," ").replace(/^\w/,c=>c.toUpperCase()):field.label;
}
function seasonModuleDisplayLabel(doc){
  const fields=doc.input_model?.fields||[];
  return fields.length===1&&doc.label===fields[0].key&&/^[a-z][a-z0-9_]*$/.test(doc.label)?
    doc.label.replaceAll("_"," ").replace(/^\w/,c=>c.toUpperCase()):doc.label;
}
function sourceModelPresentation(modules,refs,automatic){
  // Presentation-only association. Never change saved refs until user applies.
  const signature=m=>JSON.stringify(seasonModuleOptionKeys(m).slice().sort());
  const bySignature=new Map(),displayRefs=new Map(),hidden=new Set();
  for(const m of modules.filter(m=>m.input_model?.fields.some(sourceHasStructuredInput))){
    const key=signature(m);if(!bySignature.has(key))bySignature.set(key,[]);
    bySignature.get(key).push(m);
  }
  for(const [key,models] of bySignature){
    const same=modules.filter(m=>signature(m)===key);
    const chosenRefs=refs.filter(r=>same.some(m=>m.definition_id===r.definition_id&&m.definition_sha256===r.definition_sha256));
    if(chosenRefs.length>1)continue;
    const selected=chosenRefs[0],prior=selected&&same.find(m=>m.definition_id===selected.definition_id);
    const target=models.find(m=>m.definition_id===prior?.definition_id)||
      models.find(m=>automatic?.models?.some(r=>r.definition_id===m.definition_id&&r.definition_sha256===m.definition_sha256))||
      (models.length===1?models[0]:null);
    if(!target)continue;
    // Do not hide custom distinct schemas merely because their keys overlap.
    // An exact selected same-scope predecessor is shown through the new editor
    // only if its existing assignment is recognized by the catalog.
    if(selected&&prior&&seasonModuleRefVariant(prior,selected)){
      displayRefs.set(target.definition_id,selected);
      if(prior!==target)hidden.add(prior.definition_id);
    }
    for(const m of same){
      if(m===target||m===prior)continue;
      if(m.input_model?.fields.every(f=>!sourceHasStructuredInput(f))&&m.module_key===target.module_key)hidden.add(m.definition_id);
    }
  }
  return {displayRefs,hidden};
}

function renderSourceInput(field,input,row,refresh,{compact=false}={}){
  const model=sourceInputModel(field),controls=[];
  const wrap=document.createElement("div");wrap.className="season-source-choices";
  wrap.dataset.inputKind=model.kind;
  const note=document.createElement("p");note.className="hint";
  const sync=()=>{
    const state=sourceInputState(model,input.value);
    for(const {i,control,kind} of controls){
      const choice=state.selected.get(i);
      if(kind==="independent")control.checked=!!choice;
      else control.value=choice?.c.token||"";
      control.disabled=state.unknown&&kind!=="number";
      if(kind==="number")control.setAttribute("aria-invalid",String(state.unknown));
    }
    note.textContent=state.unknown?"구조화할 수 없는 원문 값 · 직접 입력에서 확인하세요.":"";
    note.hidden=!state.unknown;
    return state;
  };
  const change=(i,token)=>{
    input.value=sourceInputEdit(model,input.value,i,token);
    sync();refresh();
  };
  if(!compact){
    const guide=document.createElement("p");guide.className="hint season-source-guide";
    guide.textContent=model.kind==="ordered_choices"?"각 항목은 선택 사항입니다.":"비워 두면 옵션을 전달하지 않습니다.";
    wrap.append(guide);
  }else if(model.kind==="ordered_choices"){
    const heading=document.createElement("div");heading.className="season-source-field-heading";
    heading.textContent=sourceFieldDisplayLabel(field);wrap.append(heading);
  }
  // Layout order is independent of input serialization and selection priority.
  model.rows.forEach((g,i)=>{
    const line=document.createElement("div");line.className="field";
    const id="source-choice-"+field.key+"-"+i+"-"+row.dataset.definitionId;
    const label=document.createElement("label");
    label.textContent=compact&&model.kind==="scalar"?sourceFieldDisplayLabel(field):g.label;
    label.htmlFor=id;
    line.dataset.sourceGroupIndex=String(i);
    if(g.mode)line.dataset.sourceGroupMode=g.mode;
    if(g.position){line.dataset.sourceRow=String(g.position.row);line.dataset.sourceCol=String(g.position.col);}
    let control,value;
    if(g.kind==="independent"){
      control=document.createElement("input");control.type="checkbox";
      const check=document.createElement("label");check.className="season-source-check";check.htmlFor=id;
      const name=document.createElement("span");name.textContent=g.choices[0].label;
      check.append(control,name);value=check;
      control.setAttribute("aria-label",g.label+" "+g.choices[0].label);
      control.addEventListener("change",()=>change(i,control.checked?g.choices[0].token:""));
    }else if(g.kind==="number"){
      // Text preserves exact lexical values (leading zeros, sign, exponent).
      // No numeric coercion and no invented bounds or game validity claim.
      control=document.createElement("input");control.type="text";
      control.inputMode=model.grammar.value_type==="decimal"?"decimal":"numeric";
      control.maxLength=4096;control.placeholder="입력 생략";
      control.className="season-source-number";value=control;
      control.setAttribute("aria-label",field.key+" 값");
      control.addEventListener("input",()=>change(i,control.value));
      control.addEventListener("change",()=>{sync();refresh();});
    }else{
      control=document.createElement("select");value=control;
      control.setAttribute("aria-label",field.key+" "+g.label);
      control.appendChild(option("",model.kind==="scalar"?"입력 생략":"선택 안 함"));
      g.choices.forEach(c=>control.appendChild(option(c.token,c.label)));
      control.addEventListener("change",()=>change(i,control.value));
    }
    control.id=id;line.append(label,value);
    if(model.kind==="scalar"&&model.grammar.bounds){
      const bounds=document.createElement("p");bounds.className="hint season-source-bounds";
      bounds.textContent="원본 범위 "+model.grammar.bounds.min+" ~ "+model.grammar.bounds.max;
      line.append(bounds);
    }
    wrap.append(line);controls.push({i,control,kind:g.kind});
  });
  wrap.append(note);row.append(wrap);sync();return sync;
}

// Lexical editing aid for unfamiliar compound inputs. This is not a parser
// for game effects, ranks, slot roles or accepted SimC grammar.
function sourceRecordDelimiters(value){
  return typeof value==="string"&&/^[/,;|:]{1,5}$/.test(value)&&
    new Set(value).size===value.length?[...value]:null;
}
function sourceRecordSplit(raw,delimiters){
  const selected=new Set(delimiters),records=[];
  if(raw==="")return records;
  let before="",value="";
  for(const c of raw){
    if(selected.has(c)){records.push({before,value});before=c;value="";}
    else value+=c;
  }
  records.push({before,value});
  return records;
}
function sourceRecordJoin(records){
  return records.map(r=>r.before+r.value).join("");
}
function renderSourceRecordEditor(field,input,refresh){
  const editor=document.createElement("details");editor.className="fold season-record-editor";
  const summary=document.createElement("summary");summary.textContent="항목 나누어 편집";
  const guide=document.createElement("p");guide.className="hint";
  guide.textContent="구분자만 기준으로 편집합니다. 각 값의 의미나 게임 내 유효성은 판단하지 않습니다.";
  const tools=document.createElement("div");tools.className="season-record-tools";
  const label=document.createElement("label");label.textContent="구분자";
  const sep=document.createElement("input");sep.type="text";sep.value=field.separator||"/";sep.maxLength=5;
  sep.className="season-record-delimiters";sep.setAttribute("aria-label",field.key+" 구분자");
  sep.placeholder="/|";label.append(sep);
  const status=document.createElement("p");status.className="hint";status.setAttribute("aria-live","polite");
  const list=document.createElement("div");list.className="season-record-list";
  const button=(name,action,aria=name)=>{
    const el=document.createElement("button");el.type="button";el.className="btn secondary";
    el.textContent=name;el.setAttribute("aria-label",aria);el.addEventListener("click",action);return el;
  };
  let records=null,base="",parsedDelimiters=[];
  const delimiters=()=>sourceRecordDelimiters(sep.value);
  const note=msg=>{status.textContent=msg;};
  const fresh=()=>{
    if(records===null){note("먼저 현재 값을 분리하세요.");return false;}
    if(input.value!==base){note("원문이 변경되었습니다. 현재 값을 다시 분리하세요.");return false;}
    return true;
  };
  const render=()=>{
    list.replaceChildren();
    if(records===null)return;
    records.forEach((record,i)=>{
      const line=document.createElement("div");line.className="season-record-row";
      const n=document.createElement("span");n.textContent=String(i+1).padStart(2,"0");
      const boundary=document.createElement("select");boundary.className="season-record-boundary";
      boundary.setAttribute("aria-label","항목 "+(i+1)+" 앞 구분자");
      if(i===0){boundary.appendChild(option("","—"));boundary.disabled=true;}
      else [...new Set([...parsedDelimiters,...(delimiters()||[]),record.before])].filter(Boolean)
        .forEach(c=>boundary.appendChild(option(c,c)));
      boundary.value=record.before;
      boundary.addEventListener("change",()=>{record.before=boundary.value;});
      const value=document.createElement("input");value.type="text";value.maxLength=4096;
      value.className="season-record-value";value.value=record.value;value.placeholder="빈 항목";
      value.setAttribute("aria-label","항목 "+(i+1)+" 값");
      value.addEventListener("input",()=>{record.value=value.value;});
      const actions=document.createElement("div");actions.className="season-record-row-actions";
      const move=delta=>{
        const j=i+delta;if(j<0||j>=records.length)return;
        // Boundary positions are kept; explicitly moving a value changes only its order.
        [records[i].value,records[j].value]=[records[j].value,records[i].value];render();
      };
      const up=button("↑",()=>move(-1),"항목 "+(i+1)+" 위로");up.disabled=i===0;
      const down=button("↓",()=>move(1),"항목 "+(i+1)+" 아래로");down.disabled=i===records.length-1;
      const remove=button("×",()=>{
        records.splice(i,1);if(records.length)records[0].before="";render();
      },"항목 "+(i+1)+" 삭제");
      actions.append(up,down,remove);line.append(n,boundary,value,actions);list.append(line);
    });
  };
  const split=button("현재 값 분리",()=>{
    const ds=delimiters();
    if(!ds){note("서로 다른 구분자 문자 / , ; | : 를 지정하세요.");return;}
    const next=sourceRecordSplit(input.value,ds);
    if(next.length>128){note("128개를 초과하는 항목은 원문에서 수정하세요.");return;}
    records=next;base=input.value;parsedDelimiters=ds;render();
    note(records.length+"개 항목 · 빈 항목과 원래 구분자 유지");
  });
  const add=button("항목 추가",()=>{
    if(!fresh())return;
    const ds=delimiters();
    if(!ds||records.length>=128){note("구분자 또는 항목 수를 확인하세요.");return;}
    records.push({before:records.length?ds[0]:"",value:""});render();
  });
  const unify=button("구분자 통일",()=>{
    if(!fresh())return;
    const ds=delimiters();
    if(ds?.length!==1){note("통일할 구분자 하나를 지정하세요.");return;}
    records.forEach((rec,i)=>{rec.before=i?ds[0]:"";});parsedDelimiters=ds;render();
    note("구분자 변경 초안 · 연결하기 전까지 원문 유지");
  });
  const join=button("수정 항목 연결",()=>{
    if(!fresh())return;
    const next=sourceRecordJoin(records);
    if(next.length>4096||/[\s"'\\#]/u.test(next)||next.includes("$(")){
      note("입력 길이 또는 SimC 단일 값 형식을 확인하세요. 원문은 유지됩니다.");return;
    }
    input.value=next;base=next;refresh();
    note("원문 편집값 반영 · 모듈 적용은 별도로 실행하세요.");
  });
  tools.append(label,split,add,unify,join);
  editor.append(summary,guide,tools,list,status);return editor;
}

function renderLocalModuleInputs(doc,refs,row,displayRef=null){
  const selected=displayRef||refs.find(r=>r.definition_id===doc.definition_id);
  const prior=selected&&seasonModuleDefinition(selected);
  const current=prior?seasonModuleRefVariant(prior,selected)?.assignments||{}:{};
  const editable=seasonPendingFor(doc)?.value?.assignments??current;
  const inputs=[];
  const compact=doc.input_model.fields.length>1&&doc.input_model.fields.some(sourceHasStructuredInput);
  const shared=compact?document.createElement("details"):null;
  if(compact){
    row.dataset.compactInput="true";
    const guide=document.createElement("p");guide.className="hint season-source-guide";
    guide.textContent="선택하지 않거나 비워 둔 항목은 SimC에 전달하지 않습니다.";
    row.append(guide);
    shared.className="fold season-source-advanced";
    const summary=document.createElement("summary");summary.textContent="원본 예시 · 직접 입력";
    shared.append(summary);
  }
  for(const field of doc.input_model.fields){
    const label=document.createElement("label");
    label.textContent=compact?sourceFieldDisplayLabel(field):field.label===field.key?field.key:field.label+" · "+field.key;
    const input=document.createElement("textarea");input.rows=2;input.maxLength=4096;
    input.value=editable[field.key]??"";input.setAttribute("aria-label",field.key);
    input.placeholder="값 입력 (비워 두면 미적용)";
    let syncStructure=()=>{};
    const examples=document.createElement("select");examples.setAttribute("aria-label",field.key+" 원본 예시");
    examples.appendChild(option("","원본 예시에서 선택"));
    field.examples.forEach((v,i)=>{
      const parsed=field.structure&&sourceChoiceState(field.structure,v);
      const names=parsed&&!parsed.unknown?[...parsed.selected.values()].map(x=>x.c.label):[];
      const label=names.length?"예시 "+(i+1)+" · "+names[0]+(names.length>1?" 외 "+(names.length-1)+"개":""):v;
      const item=option(String(i+1),label);item.title=v;examples.appendChild(item);
    });
    examples.addEventListener("change",()=>{if(Number(examples.value)>0){input.value=field.examples[Number(examples.value)-1];syncStructure();refresh();}});
    const editor=renderSourceRecordEditor(field,input,()=>{syncStructure();refresh();});
    let rawTools=row;
    if(sourceHasStructuredInput(field)){
      syncStructure=renderSourceInput(field,input,row,()=>refresh(),{compact});
      const advanced=document.createElement("details");advanced.className="fold season-source-raw";
      const title=document.createElement("summary");title.textContent=compact?sourceFieldDisplayLabel(field)+" · "+field.key:"원문 입력 · "+field.key;
      advanced.append(title);
      if(compact&&field.examples.length)advanced.append(examples);
      advanced.append(input);
      if(field.separator)advanced.append(editor);
      if(!compact&&field.examples.length)row.append(examples);
      (shared||row).append(advanced);
      const originalSync=syncStructure;
      syncStructure=()=>{const parsed=originalSync();if(parsed.unknown){if(shared)shared.open=true;advanced.open=true;}};
      syncStructure();
    }else if(compact){
      const line=document.createElement("div");line.className="field season-source-raw-primary";
      input.id="source-raw-"+field.key+"-"+row.dataset.definitionId;label.htmlFor=input.id;
      line.append(label,input);row.append(line);
      if(field.examples.length||field.separator){
        rawTools=document.createElement("details");rawTools.className="fold";
        const title=document.createElement("summary");title.textContent=sourceFieldDisplayLabel(field)+" · "+field.key;
        rawTools.append(title);
        if(field.examples.length)rawTools.append(examples);
        if(field.separator)rawTools.append(editor);
        shared.append(rawTools);
      }
    }else row.append(label,input,examples,editor);
    if(field.separator&&!sourceHasStructuredInput(field)){
      const observed=[...new Set(field.examples.flatMap(v=>v.split(field.separator)).filter(Boolean))];
      if(observed.length>1){
        const pick=document.createElement("select");
        pick.setAttribute("aria-label",field.key+" 원본에서 관측된 항목 추가");
        pick.appendChild(option("","원본 관측 항목 추가"));
        observed.forEach((v,i)=>pick.appendChild(option(String(i+1),v)));
        pick.addEventListener("change",()=>{const v=observed[Number(pick.value)-1];if(v){
          input.value=input.value?input.value+field.separator+v:v;refresh();}pick.value="";});
        rawTools.append(pick);
      }
    }
    inputs.push({field,input});input.addEventListener("input",()=>{syncStructure();refresh();});
  }
  if(shared)row.append(shared);
  const preview=document.createElement("p");preview.className="hint";
  const apply=document.createElement("button");apply.type="button";apply.className="btn secondary";apply.textContent="입력 적용";
  const off=document.createElement("button");off.type="button";off.className="btn secondary";off.textContent="미사용";
  const undo=document.createElement("button");undo.type="button";undo.className="btn secondary";undo.textContent="변경 취소";
  undo.addEventListener("click",()=>{seasonPendingInputs.delete(seasonPendingKey(doc));renderSeasonModules();});
  const values=()=>Object.fromEntries(inputs.filter(({input})=>input.value!=="").map(({field,input})=>[field.key,input.value]));
  const refresh=()=>{
    const v=values();
    const same=JSON.stringify(Object.entries(v).sort())===JSON.stringify(Object.entries(current).sort());
    const count=inputs.reduce((n,{field,input})=>n+(input.value?(field.separator?input.value.split(field.separator).length:1):0),0);
    preview.textContent=(same?(selected?"적용됨":"미사용"):"변경사항 미적용")+(count?" · "+count+"개 항목":"");
    rememberSeasonPending(doc,{assignments:v},!same);
    undo.hidden=same;
    apply.disabled=same;
    apply.textContent=Object.keys(v).length?(inputs.some(({field})=>sourceHasStructuredInput(field))?"선택 적용":"입력 적용"):"선택 해제";
  };
  apply.addEventListener("click",()=>{
    try{const v=values();changeSeasonModule(doc,Object.keys(v).length?"manual":"",Object.keys(v).length?v:null,selected);}
    catch(err){$("season-module-status").textContent=err.message+" · 기존 선택 유지";}
  });
  off.addEventListener("click",()=>{seasonDisabledModules.add(doc.definition_id);changeSeasonModule(doc,"",null,selected);});
  const hint=document.createElement("p");hint.className="hint";hint.textContent="사용자 정의 입력 · 기존 예산 밖 정적 CHMV가 추가되지 않는다는 가정으로 계산합니다. 게임 내 적격성은 확인하지 않습니다.";
  const actions=document.createElement("div");actions.className="season-source-actions";actions.append(preview,apply,undo,off);
  row.append(hint,actions);refresh();
}
function renderSeasonModules(){
  resetSeasonDiscoveryScope();
  const root=$("season-module-list"),status=$("season-module-status");
  const refs=seasonModuleDraft();
  const matching=seasonModuleScopeMatches();
  const modules=matching?(seasonModuleCatalog.modules||[]):[];
  root.replaceChildren();
  const stale=refs.filter(ref=>!seasonModuleDefinition(ref));
  const superseded=new Set(modules.flatMap(m=>m.choice_model?.supersedes||[]));
  const automatic=seasonAutoPreparation?.key===JSON.stringify(seasonModuleScope())?
    seasonAutoPreparation.report:null;
  const generatedKeys=new Set(modules.filter(m=>m.input_model?.fields.some(f=>f.examples.length)||
    automatic?.models?.some(r=>r.definition_id===m.definition_id)).flatMap(seasonModuleOptionKeys));
  const presentation=sourceModelPresentation(modules,refs,automatic);
  const visiblePending=new Set();
  for(const doc of modules.filter(m=>seasonPendingFor(m)||(!superseded.has(m.definition_id)&&!presentation.hidden.has(m.definition_id)&&
      (m.input_model||refs.some(r=>r.definition_id===m.definition_id||
       (m.choice_model?.supersedes||[]).includes(r.definition_id))||
       !seasonModuleOptionKeys(m).every(k=>generatedKeys.has(k)))))){
    if(seasonPendingFor(doc))visiblePending.add(seasonPendingKey(doc));
    const row=document.createElement("div");row.className="season-module-card";row.dataset.definitionId=doc.definition_id;
    const displayRef=presentation.displayRefs.get(doc.definition_id);
    const id="season-module-"+doc.definition_id;
    const label=document.createElement("label");label.textContent=seasonModuleDisplayLabel(doc);label.htmlFor=id;
    if(!seasonPendingFor(doc)&&seasonDisabledModules.has(doc.definition_id)&&!displayRef&&!refs.some(r=>r.definition_id===doc.definition_id||
        (doc.choice_model?.supersedes||[]).includes(r.definition_id))){
      const enable=document.createElement("button");enable.type="button";enable.className="btn secondary";
      enable.textContent="사용";enable.addEventListener("click",()=>{seasonDisabledModules.delete(doc.definition_id);renderSeasonModules();});
      label.removeAttribute("for");row.append(label,enable);lab88ModuleHeading(row,false,false);root.append(row);continue;
    }
    if(doc.input_model){
      label.removeAttribute("for");row.append(label);renderLocalModuleInputs(doc,refs,row,displayRef);
    }else if(doc.choice_model){
      label.removeAttribute("for");row.append(label);renderReviewedModuleChoices(doc,refs,row);
    }else{
      const select=document.createElement("select");select.id=id;
      select.appendChild(option("","미사용"));
      for(const v of doc.variants)select.appendChild(option(v.id,v.label+" · 원본 관측 설정"));
      const selected=refs.find(r=>r.definition_id===doc.definition_id);
      if(selected&&seasonModuleDefinition(selected)){
        if(selected.variant_id==="manual")select.appendChild(option("manual","사용자 직접 입력"));
        select.value=selected.variant_id;
      }
      else select.value="";
      select.addEventListener("change",()=>{
        if(select.value==="manual")return;
        try{changeSeasonModule(doc,select.value);}
        catch(err){select.value=selected?.variant_id||"";$("season-module-status").textContent=err.message+" · 기존 선택 유지";}
      });
      row.append(label,select);
    }
    const details=document.createElement("details");details.className="fold";
    const summary=document.createElement("summary");summary.textContent="직접 입력 · /simc 가져오기";
    const input=document.createElement("textarea");input.rows=3;input.maxLength=65536;
    input.placeholder=seasonModuleOptionKeys(doc).map(k=>k+"=값").join("\n");input.setAttribute("aria-label",doc.label+" SimC 입력");
    const current=displayRef||refs.find(r=>r.definition_id===doc.definition_id||(doc.choice_model?.supersedes||[]).includes(r.definition_id));
    const previous=current&&seasonModuleDefinition(current);
    const applied=previous&&seasonModuleRefVariant(previous,current);
    if(applied)input.value=Object.entries(applied.assignments).map(([k,v])=>k+"="+v).join("\n");
    const help=document.createElement("p");help.className="hint";
    help.textContent="이 모듈의 옵션만 적용: "+seasonModuleOptionKeys(doc).join(", ")+" · 직접 수정한 값은 SimC가 처리합니다.";
    const button=document.createElement("button");button.type="button";button.className="btn secondary";
    button.textContent="설정 확인·가져오기";
    button.addEventListener("click",()=>withBusy(async()=>{
      try{await importSeasonModule(doc,input.value,true);}
      catch(err){$("season-module-status").textContent="가져오기 실패 · "+err.message+" · 기존 선택 유지";}
    }));
    details.append(summary,help,input,button);row.append(details);
    lab88ModuleHeading(row,!!(current&&seasonModuleDefinition(current)),!!seasonPendingFor(doc));root.append(row);
  }
  // Removed exact definition: retain edit until explicit cancellation.
  for(const [key,pending] of seasonPendingInputs){
    if(visiblePending.has(key))continue;
    const p=document.createElement("p");p.className="hint";
    p.textContent=pending.label+" · 편집한 원본을 현재 목록에서 확인할 수 없습니다.";
    const undo=document.createElement("button");undo.type="button";undo.className="btn secondary";undo.textContent="변경 취소";
    undo.addEventListener("click",()=>{seasonPendingInputs.delete(key);renderSeasonModules();});
    root.append(p,undo);
  }
  if(stale.length){
    const recovery=document.createElement("div");recovery.className="season-module-recovery";
    const p=document.createElement("p");p.className="hint";
    p.textContent="이전 원본의 선택이 남아 있습니다. 현재 모듈에서 같은 입력을 다시 적용하거나 아래의 미확인 선택만 해제하세요.";
    recovery.append(p);
    for(const ref of stale){
      const line=document.createElement("div");line.className="season-module-recovery-row";
      const label=document.createElement("span");label.textContent=seasonModuleDescription([ref]);
      const remove=document.createElement("button");remove.type="button";remove.className="btn secondary";remove.textContent="이 선택 해제";
      remove.addEventListener("click",()=>setSeasonModuleDraft(seasonModuleDraft().filter(r=>r.definition_id!==ref.definition_id||r.definition_sha256!==ref.definition_sha256),{edited:true}));
      line.append(label,remove);recovery.append(line);
    }
    root.prepend(recovery);
  }
  const legacy=field("omnium");
  $("season-module-legacy-note").hidden=!legacy||legacy==="source_default";
  $("season-module-clear").disabled=!refs.length&&!modules.some(m=>!seasonDisabledModules.has(m.definition_id))&&(!legacy||legacy==="source_default");
  status.textContent=seasonPendingInputs.size?"미적용 변경사항 "+seasonPendingInputs.size+"개 · 적용하거나 변경을 취소하세요.":stale.length?"저장된 선택을 유지했습니다. 현재 원본을 확인하거나 미사용으로 바꿔 주세요.":
    matching?(modules.length?(refs.length?"적용된 콘텐츠 "+refs.length+"개":"미사용 · 선택형 콘텐츠") :(automatic?.status==="NO_CANDIDATES_IN_EXAMINED_SCOPE"?"조사 범위에서 입력 후보 없음 · 기본 계산 이용 가능":"현재 선택형 입력 없음 · 원본 조사 미확정일 수 있습니다.")):
    "환경 구축에서 현재 SimC 입력을 자동 준비합니다. 기본 계산에는 미적용 상태입니다.";
}
async function refreshSeasonModules(){
  const scope=seasonModuleScope(),sequence=++seasonModuleReadSequence;
  const status=$("season-module-status");
  if(!/^\d+(?:\.\d+){3}$/.test(scope.game_build)||!/^[a-f0-9]{40}$/.test(scope.revision)){
    status.textContent="게임 빌드와 정확한 전체 SimC revision이 필요합니다. 기본 최적화는 이용 가능합니다.";
    return;
  }
  status.textContent="등록된 선택형 모듈 확인 중…";
  try{
    const data=await api("/api/v1/season-content/modules?"+new URLSearchParams(scope));
    if(sequence!==seasonModuleReadSequence||JSON.stringify(scope)!==JSON.stringify(seasonModuleScope()))return;
    if(data?.status!=="SOURCE_REVIEWED_MODULE_CATALOG"||
       data.game_build!==scope.game_build||data.simc_revision!==scope.revision||!Array.isArray(data.modules))
      throw Error("SEASON_MODULE_CATALOG_SCOPE_MISMATCH");
    seasonModuleCatalog=data;
    renderSeasonModules();
  }catch(err){
    if(sequence===seasonModuleReadSequence&&JSON.stringify(scope)===JSON.stringify(seasonModuleScope()))
      status.textContent="모듈 목록 조회 실패 · "+err.message+" · 기존 선택 유지";
  }
}
async function importSeasonModule(doc,profileText,allowManual=false){
  const scope=seasonModuleScope(),before=JSON.stringify(seasonModuleDraft());
  if(!seasonModuleScopeMatches()||!seasonModuleCatalog.modules.includes(doc))throw Error("현재 모듈 목록을 다시 확인하세요.");
  const response=await api("/api/v1/season-content/import-module",{method:"POST",payload:{
    ...scope,definition_id:doc.definition_id,definition_sha256:doc.definition_sha256,profile_text:profileText,...(allowManual?{allow_manual:true}:{})}});
  if(JSON.stringify(scope)!==JSON.stringify(seasonModuleScope())||
     before!==JSON.stringify(seasonModuleDraft())||!seasonModuleScopeMatches()||
     !seasonModuleCatalog.modules.includes(doc))return;
  if(!["EXACT_OBSERVED_VARIANT_MATCH","MANUAL_OPTION_INPUT"].includes(response?.status)||!response.choice){
    $("season-module-status").textContent="현재 등록된 설정과 일치하지 않습니다. 기존 선택 유지 · 추가 모듈 조사 필요.";
    return;
  }
  const [ref]=seasonModuleReferences([response.choice]);
  if(ref.definition_id!==doc.definition_id||ref.definition_sha256!==doc.definition_sha256||
     !seasonModuleDefinition(ref))throw Error("SEASON_MODULE_IMPORT_SCOPE_MISMATCH");
  changeSeasonModule(doc,ref.variant_id,ref.manual_assignments??null);
}

function buildRequest() {
  validateTalentProfile193();
  const {searchTrinkets=false,searchCrafts=false}=arguments[0]||{};
  // Optional outer combination planner supplies only the searched dimensions.
  // All ordinary calls retain the original complete input/validation path.
  requireAppliedSeasonModuleInputs();
  // v356: binary/revision moved into settings and are no longer form descendants.
  // Keep their same required/pattern validation before any session request.
  if(!$("binary").checkValidity()||!$("revision").checkValidity()){
    switchView("settings");
    $("simc-auto-prepare-btn").focus();
    throw Object.assign(Error("SimulationCraft를 먼저 준비하세요. 자동 설치 또는 기존 설치 직접 연결을 이용할 수 있습니다."),{localInputCode:"USER_SIMC_CONNECTION_REQUIRED"});
  }
  const selectedBuild=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  if(selectedSimcBuildMismatch(selectedBuild))
    throw Error("선택한 시즌 환경과 SimC 게임 빌드가 다릅니다. 환경 "+selectedBuild+
      " / SimC "+selectedObservedSimcBuild()+" · 현재 시즌 환경을 준비하거나 호환 SimC를 연결하세요.");
  if(!searchTrinkets&&(!field("trinket1")||!field("trinket2"))){
    switchView("optimizer");
    openEquipmentPicker($(!field("trinket1")?"trinket1":"trinket2"));
    throw Object.assign(Error("장신구 두 개를 이번 시즌 목록에서 선택해 주세요."),{localInputCode:"USER_TRINKETS_REQUIRED"});
  }
  // v576: manual total is authoritative. Validate before planning.
  const manualFinalT=manualFinalTOrNull();
  const form=$("optimizer-form");
  const addonSearch=searchTrinkets||searchCrafts;
  const invalid=addonSearch?Array.from(form.elements||[]).find(input=>input.willValidate&&input.validity?.valid===false&&
    !(searchTrinkets&&["trinket1","trinket2"].includes(input.id))&&
    !(searchCrafts&&input.closest("#crafted-rows"))):null;
  if(addonSearch?Boolean(invalid):!form.reportValidity()){
    if(addonSearch)invalid.reportValidity();
    const invalidInput=invalid||Array.from(form.elements||[]).find(input=>input.willValidate&&input.validity?.valid===false);
    throw Object.assign(Error("필수 입력과 수치 범위를 확인해 주세요."),
      {localInputCode:"USER_FORM_CONSTRAINT_INVALID",localInputField:invalidInput?.id||invalidInput?.dataset?.field});
  }
  const spec=field("spec");
  const source=state.defaults.find(d=>d.class+"/"+d.spec===spec);
  if(!source) throw Object.assign(Error("지원되는 전문화를 선택해 주세요."),{localInputCode:"USER_SPEC_INVALID"});
  if(nondefaultWeaponForm(spec)&&!state.seasonGear?.weapon_form_choices?.[spec]?.includes(nondefaultWeaponForm(spec)))
    throw Error("선택한 무기 구성의 시즌 목록을 다시 확인하세요.");
  const resolvedRace=simcRace(field("race"));
  const provenRaces=state.allowedRacesBySpec[spec];
  if(Array.isArray(provenRaces)&&
     !provenRaces.includes(resolvedRace))
    throw Object.assign(Error("이 전문화에서 확인된 종족을 선택해 주세요."),{localInputCode:"USER_RACE_INVALID"});
  if(["druid","demonhunter","evoker"].includes(source.class)&&
     (!resolvedRace||resolvedRace==="dwarf"))
    throw Object.assign(Error("이 전문화에서 사용할 수 있는 종족을 선택해 주세요."),{localInputCode:"USER_RACE_NOT_APPLICABLE"});
  if(!searchTrinkets&&(!seasonChoice("trinket",valueInt("trinket1"))||
     !seasonChoice("trinket",valueInt("trinket2"))))
    throw Object.assign(Error("장신구 2개를 이번 시즌 목록에서 선택해 주세요."),{localInputCode:"USER_TRINKET_SOURCE_INVALID"});
  const approvedOptional=state.options?.current_season_product_choices;
  for(const name of ["food","potion","augmentation"]) {
    const allowed=approvedOptional?.[name];
    if(!Array.isArray(allowed)||!allowed.includes(field(name)))
      throw Object.assign(Error("이전 세션 또는 미검증 "+name+" 선택은 이번 시즌 새 최적화에 사용할 수 없습니다."),
        {localInputCode:"USER_OPTIONAL_"+name.toUpperCase()+"_UNVERIFIED"});
  }
  if(!Array.isArray(approvedOptional?.diamond_id) ||
     !approvedOptional.diamond_id.includes(Number(field("diamond"))) ||
     !Array.isArray(approvedOptional?.omnium_talents) ||
     !approvedOptional.omnium_talents.includes(field("omnium")))
    throw Object.assign(Error("이번 시즌 미검증 다이아몬드·Omnium 선택은 새 최적화에 사용할 수 없습니다."),
      {localInputCode:"USER_OPTIONAL_GEM_MODULE_UNVERIFIED"});
  const controls={
    class:source.class,spec:source.spec,
    ...(nondefaultWeaponForm(spec)?{weapon_form:nondefaultWeaponForm(spec)}:{}),
    race:resolvedRace,talents:field("talents"),
    ilevel:valueInt("ilevel"),final_T:manualFinalT,
    max_single_stat_percent:valueInt("max-single-stat-percent"),
    trinket_ids:searchTrinkets?[]:[valueInt("trinket1"),valueInt("trinket2")],
    oil_hands:["main_hand","off_hand"].filter(
      hand=>$(hand==="main_hand"?"oil_main":"oil_off").checked),
    targets:valueInt("targets"),duration_seconds:valueInt("duration"),
    ...readCombatExecutionControls(),
    ...readExecutionReviewControls(),
    raid_buffs:$("raid_buffs").checked,
    ...($("design-pi-preview").checked?{power_infusion:true}:{}),
    special_items:selectedGear("special-rows","special_items"),
    embellishments:searchCrafts?[]:selectedGear("crafted-rows","embellishments"),
    consumable_choices:{
      flask:"source_default", food:field("food"),potion:field("potion"),
      augmentation:field("augmentation"),
      diamond_id:Number(field("diamond")),omnium_talents:field("omnium")
    }
  };
  const joint=jointIntentForControls(controls,{searchCrafts});
  if(joint)controls.joint_static_intent=joint;
  requireJointExecutionControls(controls);
  const moduleRefs=requireSeasonModuleChoices(seasonModuleDraft());
  if(moduleRefs.length)controls.season_modules=moduleRefs;
  requireDistinctSelectedGearSlots(searchCrafts);
  const combined=!addonSearch&&typeof refreshCombinedEmbellishmentStatus==="function"?
    refreshCombinedEmbellishmentStatus():null;
  if(combined?.blocked)throw Object.assign(Error(combined.reason),
    {localInputCode:"USER_COMBINED_EMBELLISHMENT_BLOCKED"});
  if(source.class==="deathknight") {
    const runeByHand={};
    if(field("dk_rune_main"))runeByHand.main_hand=Number(field("dk_rune_main"));
    if(field("dk_rune_off"))runeByHand.off_hand=Number(field("dk_rune_off"));
    if(Object.keys(runeByHand).length) {
      const invalid=Object.entries(runeByHand).find(([hand,id])=>{
        const node=$(hand==="main_hand"?"dk_rune_main":"dk_rune_off");
        return !(state.dkRuneIds.has(id)&&!node.disabled&&
          (hand!=="off_hand"||selectedWeaponForm(spec)==="dual_one_hand")&&
          Array.from(node.options).some(o=>o.value===String(id)&&!o.disabled));
      });
      if(invalid)
        throw Object.assign(Error("설치된 SimC에서 확인된 죽음의 기사 룬만 새 세션에 적용할 수 있습니다."),
          {localInputCode:"USER_RUNEFORGE_SELECTION_UNVERIFIED",localInputSlot:invalid[0]});
      controls.runeforge_by_hand=runeByHand;
    }
  }
  if(source.class==="deathknight")runeCompatibility();
  // Each physical slot can have one registered permanent enchant.
  // No total slot cap, ring/armor exclusion, or duplicate-ID ban.
  const slotControls=[["head","env-enchant-helm"],["neck","env-enchant-neck"],
    ["shoulders","env-enchant-shoulders"],["back","env-enchant-back"],
    ["chest","env-enchant-chest"],["wrists","env-enchant-wrists"],
    ["hands","env-enchant-hands"],["waist","env-enchant-waist"],
    ["legs","env-enchant-legs"],["feet","env-enchant-boots"],
    ["main_hand","env-enchant-weapon"],["off_hand","env-enchant-offhand"]];
  const knownSlots=new Map(slotControls);
  const chosen={};
  let historicalSingle=false;
  for(const [slot,id] of [["finger1","season_enchant_finger1"],
                          ["finger2","season_enchant_finger2"]]) {
    const value=field(id);
    if(!value)continue;
    const eid=Number(value);
    if(!Number.isSafeInteger(eid)||eid<=0)
      throw Object.assign(Error("UNVERIFIED_ENCHANT_SELECTION_BLOCKED"),{localInputSlot:slot});
    const installed=state.installedE0Ids?.has(eid);
    const historic=slot==="finger1" &&
      ((state.exactUserEnchantIds?.has(eid) &&
        exactUserEnchantInputsMatch()) ||
       (eid===7967&&state.eagleApproved));
    const enabled=Array.from($(id).options).some(
      item=>item.value===value&&!item.disabled);
    if(!enabled || (!installed&&!historic))
      throw Object.assign(Error("UNVERIFIED_ENCHANT_SELECTION_BLOCKED"),{localInputSlot:slot});
    if(!installed)historicalSingle=true;
    chosen[slot]=eid;
  }
  for(const [slot,id] of slotControls) {
    const value=field(id);
    if(!value)continue;
    const match=new RegExp("^"+slot+":([1-9][0-9]*)$").exec(value);
    if(!match || !state.installedOtherE0Choices?.has(value) ||
       !Array.from($(id).options).some(item=>
         item.value===value&&!item.disabled))
      throw Object.assign(Error("UNVERIFIED_ENCHANT_SELECTION_BLOCKED"),{localInputSlot:slot});
    const eid=Number(match[1]);
    if(!Number.isSafeInteger(eid))
      throw Object.assign(Error("UNVERIFIED_ENCHANT_SELECTION_BLOCKED"),{localInputSlot:slot});
    chosen[slot]=eid;
  }
  // Legacy single-select field mirrors one actual slot, never a second
  // independent enchant. Keep old saved sessions and v621 browser path.
  const legacy=field("season_enchant_other");
  if(legacy) {
    const match=/^([a-z][a-z0-9_]*):([1-9][0-9]*)$/.exec(legacy);
    if(!match || !knownSlots.has(match[1]) ||
       !state.installedOtherE0Choices?.has(legacy) ||
       !Array.from($("season_enchant_other").options).some(item=>
         item.value===legacy&&!item.disabled))
      throw Object.assign(Error("UNVERIFIED_ENCHANT_SELECTION_BLOCKED"),{localInputSlot:match?.[1]});
    const eid=Number(match[2]);
    if(!Number.isSafeInteger(eid) ||
       (chosen[match[1]]!==undefined && chosen[match[1]]!==eid))
      throw Object.assign(Error("ENCHANT_ONE_PER_PHYSICAL_SLOT_REQUIRED"),{localInputSlot:match[1]});
    chosen[match[1]]=eid;
  }
  const enchantWeaponForm=selectedWeaponForm(spec);
  if(chosen.off_hand&&enchantWeaponForm!=="dual_one_hand"&&enchantWeaponForm!=="dual_two_hand")
    throw Object.assign(Error("USER_OFFHAND_ENCHANT_NOT_APPLICABLE"),
      {localInputCode:"USER_OFFHAND_ENCHANT_NOT_APPLICABLE",localInputSlot:"off_hand"});
  if(historicalSingle && Object.keys(chosen).length!==1)
    throw Object.assign(Error("과거 단일 마부 증거는 다른 부위와 동시 적용할 수 없습니다. 검증된 시즌 마부를 선택해 주세요."),
      {localInputCode:"USER_HISTORICAL_ENCHANT_SCOPE_CONFLICT"});
  for(const hand of ["main_hand","off_hand"])
    if(chosen[hand] && controls.runeforge_by_hand?.[hand])
      throw Object.assign(Error("같은 무기에 룬벼리기와 일반 영구 마부를 동시에 적용할 수 없습니다."),
        {localInputCode:"USER_WEAPON_ENCHANT_RUNEFORGE_CONFLICT",localInputSlot:hand});
  if(Object.keys(chosen).length)controls.enchant_choices=chosen;
  if(!Number.isInteger(controls.ilevel)||controls.ilevel<1||controls.ilevel>1000)
    throw Object.assign(Error("목표 ilvl은 1~1000 범위여야 합니다."),{localInputCode:"USER_TARGET_LEVEL_INVALID"});
  // Beyond historical reference levels, only a matching v212 installation
  // can authorize the server-side optimizer session.
  // A checked, default-on oil switch cannot silently turn into O=0.
  // Only a fully source-bound manifest for this class, hand count and
  // current ilvl is eligible for a NEW optimizer session.
  if(oilUseIntent&&!selectedFullVerifiedOil())
    throw Object.assign(Error("무기 기름 사용이 선택되어 있지만 이 시즌·전문화의 검증된 전체 무기 조합이 없습니다. 환경 구축 또는 미사용을 선택하세요."),{localInputCode:"USER_OIL_LOADOUT_UNVERIFIED"});
  const exactOils={};
  for(const [hand,node] of [["main_hand","optimizer-oil-main-id"],
                            ["off_hand","optimizer-oil-off-id"]]) {
    const input=field(node);
    if(!input)continue;
    if(!/^[1-9][0-9]*$/.test(input))
      throw Object.assign(Error("기름 ItemID는 양의 정수여야 합니다."),{localInputCode:"USER_OIL_ID_INVALID"});
    const id=Number(input);
    if(!Number.isSafeInteger(id)||id>999999999)
      throw Object.assign(Error("기름 ItemID 범위가 올바르지 않습니다."),{localInputCode:"USER_OIL_ID_RANGE_INVALID"});
    if(!controls.oil_hands.includes(hand))
      throw Object.assign(Error("기름 ItemID를 지정한 무기 손도 체크해 주세요."),{localInputCode:"USER_OIL_HAND_UNSELECTED"});
    exactOils[hand]=id;
  }
  if(Object.keys(exactOils).length&&
     Object.keys(exactOils).length!==controls.oil_hands.length)
    throw Object.assign(Error("기름 ItemID를 지정하려면 선택한 모든 손의 ID가 필요합니다."),{localInputCode:"USER_OIL_HAND_IDS_INCOMPLETE"});
  requireSelectedSocketInput();
  const gemSocketTotal=valueInt("season-target-socket-count");
  const specialText=field("season-existing-special-gem-id");
  const userSpecialGem=specialText?Number(specialText):null;
  const flaskText=field("season-selected-flask-id");
  if(flaskText&&!/^[1-9][0-9]*$/.test(flaskText))
    throw Object.assign(Error("영약 ID는 검증된 양의 정수여야 합니다."),{localInputCode:"USER_FLASK_ID_INVALID"});
  const flaskId=flaskText?Number(flaskText):null;
  if(flaskId!==null&&(!Number.isSafeInteger(flaskId)||flaskId>999999999))
    throw Object.assign(Error("영약 ID 범위가 잘못됐습니다."),{localInputCode:"USER_FLASK_ID_RANGE_INVALID"});
  const request={controls,binary:field("binary"),revision:field("revision"),
                 user_socket_total:gemSocketTotal,
                 user_special_gem_id:userSpecialGem,
                 selected_flask_item_id:flaskId,
                 static_cache:field("static_cache")||null,
                 current_season_product:true};
  // Explicit Build UI selection binds the following session to that exact
  // ALREADY INSTALLED season. This never asks v216 to collect fresh sources.
  const installedBuild=field("season-game-build") ||
    state.verifiedInstalledBuildFromThisPage;
  if(installedBuild && !/^\d+(?:\.\d+){3}$/.test(installedBuild))
    throw Object.assign(Error("설치 시즌 게임 빌드 형식이 올바르지 않습니다."),{localInputCode:"USER_INSTALL_BUILD_INVALID"});
  // New runs must not use the packaged v167/v196 browsing catalogue as
  // proof of installed v212/v213 user-selectable physical trinkets.
  if(!verifiedInstalledGearScopeMatchesRun(installedBuild,controls.ilevel))
    throw Object.assign(Error("새 최적화에는 현재 선택한 빌드·ilvl의 검증 설치 장비 목록이 필요합니다. 시즌 환경을 확인·구축한 뒤 장신구를 선택해 주세요."),{localInputCode:"USER_INSTALL_GEAR_SCOPE_MISMATCH"});
  request.installed_season_game_build=installedBuild;
  // Carry the same installed v212 source already used for the trinket list.
  // The server revalidates this SHA with exact F/gem/O before SimC planning.
  request.installed_manifest_sha256=state.seasonGear.installed_manifest_sha256;
  if(nondefaultWeaponForm()&&!matchingInstalledGemVariants().some(v=>
      v.installed_manifest_sha256===request.installed_manifest_sha256&&
      v.socket_total===gemSocketTotal&&v.special_gem_id===userSpecialGem))
    throw Error("선택한 무기 구성과 보석의 검증 설치 환경을 다시 확인하세요.");
  if(Object.keys(exactOils).length)
    request.selected_oil_item_ids_by_hand=exactOils;
  return request;
}
async function api(path,{method="GET",payload=null,publicRoute=false,progressId=null}={}) {
  const headers={"Accept":"application/json"};
  if(!publicRoute) headers["x-simc-local-token"]=state.token;
  if(progressId)headers["x-simc-season-progress"]=progressId;
  if(payload!==null) headers["Content-Type"]="application/json";
  const response=await fetch(path,{method,headers,cache:"no-store",
       credentials:"same-origin",body:payload===null?undefined:JSON.stringify(payload)});
  let data=null;
  try{data=await response.json();}catch{ /* Stable fail-closed network/UI error */ }
  if(!response.ok){
    // Never echo arbitrary user-controlled request body or raw backend traceback.
    const code=typeof data?.detail?.code==="string" ?
      data.detail.code : "HTTP_"+response.status;
    const error=new Error(code);
    // Only the server's allowlisted class/stage, never a traceback or path.
    const kind=data?.detail?.kind,stage=data?.detail?.stage;
    if(typeof kind==="string"&&/^[A-Za-z][A-Za-z0-9_]{1,90}$/.test(kind))
      error.safeKind=kind;
    if(stage==="SEASON_ENVIRONMENT_BUILD"){
      error.safeStage=stage;
      error.seasonRequestObservation=safeSeasonRequestObservation(data.detail.season_request_observation);
    }
    if(stage==="SIMC_LOCAL_BUILD"){
      error.safeStage=stage;
      const phase=data.detail.build_phase;
      if(Object.hasOwn(SIMC_LOCAL_BUILD_PHASES,phase))error.safeBuildPhase=phase;
      const path=data.detail.build_log_path;
      if(typeof path==="string"&&path.length<=2048&&!/[\x00-\x1f\x7f]/.test(path))
        error.localBuildLogPath=path;
    }
    if(code==="V216_ZERO_HISTORY_SOURCE_COMPILER_INVALID" && stage==="SEASON_ENVIRONMENT_BUILD"){
      const phase=data.detail.compiler_phase;
      if(["SOURCE_COMPILER","DEFAULT_CONSUMABLES","SOCKET_SOURCE","GEM_SOURCE","SOURCE_PREFLIGHT","PREFLIGHT_RESULT"].includes(phase))error.safeCompilerPhase=phase;
      if(Array.isArray(data.detail.cause_codes))error.safeCompilerCauses=data.detail.cause_codes.slice(0,8).filter(v=>typeof v==="string"&&/^(?:V[0-9]+_|STAGE_|FRESH_|GEM_|SIMC_|SOURCE_)[A-Z0-9_]{2,105}$/.test(v));
    }
    if(code==="SIMC_CURRENT_GAME_BUILD_MISMATCH"){
      for(const k of ["observed_simc_build","current_game_build"]){
        if(/^\d+(?:\.\d+){3}$/.test(data?.detail?.[k]||""))error[k]=data.detail[k];
      }
    }
    const check=data?.detail?.check;
    if(typeof check==="string"&&/^[A-Z][A-Z0-9_]{2,60}$/.test(check))
      error.safeCheck=check;
    if(code==="V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA" &&
       Array.isArray(data?.detail?.difference_codes))
      error.safeDifferenceCodes=data.detail.difference_codes.slice(0,64).filter(v=>
        typeof v==="string"&&/^[A-Z][A-Z0-9_]{2,80}$/.test(v));
    if(code==="V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA" &&
       stage==="SEASON_ENVIRONMENT_BUILD" &&
       /^\d+(?:\.\d+){3}$/.test(data?.detail?.verified_retail_game_build||"") &&
       /^[a-f0-9]{64}$/.test(data?.detail?.retail_build_source_sha256||"") &&
       Number.isSafeInteger(data?.detail?.target_ilevel) &&
       data.detail.environment_ready===false) {
      error.verifiedRetailSelectionBuild=data.detail.verified_retail_game_build;
      error.verifiedRetailSelectionLevel=data.detail.target_ilevel;
    }
    if(code==="FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING")
      error.socketCapacity=safeSocketCapacity(data?.detail?.socket_capacity);
    error.httpStatus=response.status;
    throw error;
  }
  return data;
}
function markSession(id) {
  if (!/^[a-f0-9]{20}$/.test(id)) throw Error("세션 ID는 20자리 해시여야 합니다.");
  replaceProgressOwner160("ordinary",id);
  const changed=id!==state.session, wasViewing=Boolean(state.viewedSession);
  clearHistoryView();
  state.session=id;
  if(changed||wasViewing) {
    clearResultContext();
    // A different session must not inherit the previous idle poll cooldown.
    state.nextPassivePollAt=0;
    // A new plan is not the result of the previously selected session.
    $("filled-result").hidden=true;
    $("empty-result").hidden=false;
    designRunDetails(false);
    $("run-label").textContent="대기";
    $("progress-label").textContent="평가 0회";
    $("progress-pct").textContent="0%";
    $("progress-bar").style.width="0%";
    $("stage-text").textContent="이 세션의 상태를 조회 중입니다.";
    showEnvironmentBuild(null,"execution");
    state.longrunEnabled=false;state.longrunResultReady=false;
    state.longrunCompleted=false;
    state.cancelPending=false;
    state.runResultReady=false;
    state.runStatusKnown=false;state.savedResultOnly=false;
  }
  refreshHistoryControls();
  // This plan/restore is now sealed against its exact visible inputs.
  state.budgetPreviewDirty=false;
  $("session-id").textContent=id;
  refreshResultNavigation();
  switchView("results");
  $("restore-id").value=id;
  // Only the opaque ID (not talents, paths or other personal details) persists.
  try{localStorage.setItem("simc_secondary_session_id",id);}catch{}
}
// A previously failed ORIGINAL check is not a new approval gate. Only
// exact allowlisted check labels appear, never paths/SHA/profiles/secrets.
function safeSocketCapacity(data){
  if(data?.schema!=="final_socket_capacity_diagnostic_v1"||
     data.evidence_only_no_ready_authority!==true||
     !Array.isArray(data.attempts)||data.attempts.length<1||data.attempts.length>2)return null;
  const integer=(n,min,max)=>Number.isSafeInteger(n)&&n>=min&&n<=max?n:null;
  const counts=(values,max)=>Array.isArray(values)?[...new Set(values.filter(n=>integer(n,0,max)!==null))].slice(0,max+1):[];
  const row=r=>({slot:r.slot,item_id:integer(r.item_id,1,999999999),
    ilevel:integer(r.ilevel,1,1000),original_item_id:integer(r.original_item_id,1,999999999),
    original_socket_count:integer(r.original_socket_count,0,3),
    intrinsic_source_count:integer(r.intrinsic_source_count,0,3),
    has_bonus_option:r.has_bonus_option===true,has_redirect_option:r.has_redirect_option===true,
    source_candidate_count:integer(r.source_candidate_count,0,100000),
    pure_candidate_count:integer(r.pure_candidate_count,0,100000),
    prior_bonus_reusable:r.prior_bonus_reusable===true,
    eligible_socket_counts:counts(r.eligible_socket_counts,3)});
  const attempts=data.attempts.map(a=>({
    requested_socket_total:integer(a?.requested_socket_total,4,64),
    reachable_socket_counts:counts(a?.reachable_socket_counts,64),
    rows:(Array.isArray(a?.rows)?a.rows:[]).filter(r=>r&&Object.hasOwn(slotNames,r.slot)&&
      integer(r.item_id,1,999999999)!==null).slice(0,24).map(row)}));
  const recovery=data.recovery||{};
  const status=["NOT_ATTEMPTED","NO_ELIGIBLE_ITEMS","RAW_SOURCE_MISSING","RAW_SOURCE_UNAVAILABLE",
    "RAW_REPROJECTED","NO_RAW_CANDIDATES"].includes(recovery.status)?recovery.status:null;
  const table=["ItemXBonusTree","ItemBonusTreeNode","ItemBonusListGroupEntry","ItemBonus"].includes(recovery.table)?recovery.table:null;
  const reason=typeof recovery.reason==="string"&&/^[A-Za-z][A-Za-z0-9_]{1,100}$/.test(recovery.reason)?recovery.reason:null;
  return {schema:data.schema,attempts,recovery:{status,table,reason},evidence_only_no_ready_authority:true};
}
function describeUserBlocker(err,context,optimizerPhase=null) {
  // Local selection checks already know the first failing input. Carry
  // only allowlisted enum codes/slots, not arbitrary exception text or IDs.
  const localChecks={
    USER_SIMC_CONNECTION_REQUIRED:["SimulationCraft","SimulationCraft 실행 파일 경로와 revision을 먼저 확인하세요."],
    USER_MANUAL_T_REQUIRED:["최종 스탯 총량","수동 최종 T를 입력해야 합니다."],
    USER_MANUAL_T_RANGE_INVALID:["최종 스탯 총량","수동 최종 T는 1~100000 범위의 정수여야 합니다."],
    USER_TRINKETS_REQUIRED:["장신구","이번 시즌 장신구 두 개를 선택해야 합니다."],
    USER_FORM_CONSTRAINT_INVALID:["입력 조건","필수 입력 또는 수치 범위 검사가 통과하지 않았습니다."],
    USER_SPEC_INVALID:["전문화","지원되는 전문화를 선택해야 합니다."],
    USER_RACE_INVALID:["종족","이 전문화에서 확인된 종족을 선택해야 합니다."],
    USER_RACE_NOT_APPLICABLE:["종족","현재 전문화에서 사용할 수 있는 종족을 선택해야 합니다."],
    USER_TRINKET_SOURCE_INVALID:["장신구","이번 시즌의 장신구 후보에 해당 선택이 없습니다."],
    USER_GEAR_LEVEL_INVALID:["선택 장비 레벨","장비 아이템레벨은 1~1000의 정수여야 합니다."],
    USER_GEAR_OPTION_SCOPE_DRIFT:["선택 장비 옵션","기존 장비 옵션의 원본 빌드 또는 레벨이 현재 선택과 일치하지 않습니다."],
    USER_CRAFT_DEFAULT_LEVEL_PENDING:["제작장비 레벨","현재 시즌 제작장비 기본 레벨을 확인하지 못했습니다. 직접 입력할 수 있습니다."],
    USER_CRAFT_FIELDS_REQUIRED:["장식 제작장비","부위·장식·제작 스탯 두 종류를 확인하세요."],
    USER_CRAFT_EMBELLISHMENT_SLOT_INVALID:["장식 제작장비","현재 선택 부위의 장식 원본을 확인하지 못했습니다."],
    JOINT_REQUIRES_V293_CUBIC64:["실행 설정","자동 배정은 경량 보고서 · Cubic64 방식에서 이용할 수 있습니다."],
    V106_JOINT_GROUP_AUTO_SCOPE_PENDING:["영약","자동 배정에 필요한 영약 수치 증거가 부족합니다. 원본 준비를 확인하거나 영약을 고정하세요."],
    JOINT_GROUP_AUTO_SCOPE_PENDING:["영약","자동 배정에 필요한 영약 수치 증거가 부족합니다. 원본 준비를 확인하거나 영약을 고정하세요."],
    JOINT_GROUP_OWNER_SCOPE_PENDING:["제작장비","자동 배정에 필요한 제작 스탯 원본 증거가 부족합니다. 해당 장비를 확인하거나 고정하세요."],
    JOINT_SESSION_FLASK_SOURCE_SCOPE_CHANGED:["영약","검증된 영약 후보가 변경되었습니다. 기존 기록은 보존되며 새 계산 조건으로 시작해야 합니다."],
    USER_CRAFT_STATS_DUPLICATE:["장식 제작장비","제작 스탯 두 종류는 서로 달라야 합니다."],
    USER_DUPLICATE_SELECTED_GEAR_SLOT:["선택 장비 부위","같은 물리적 장비 부위에 두 장비를 지정했습니다."],
    V106_DUPLICATE_SELECTED_GEAR_SLOT:["선택 장비 부위","같은 물리적 장비 부위에 두 장비를 지정했습니다."],
    V106_SELECTED_SPECIAL_AND_CRAFTED_SLOT_CONFLICT:["선택 장비 부위","특수효과 장비와 장식 제작장비의 부위가 겹칩니다."],
    USER_CRAFT_ITEM_ID_INVALID:["장식 제작장비","제작장비 ItemID는 1~999999999의 정수여야 합니다."],
    USER_INHERENT_CRAFT_SOURCE_PENDING:["고유 장식","고유 장식 제작장비의 정확한 원본 확인이 필요합니다."],
    USER_SPECIAL_EQUIPMENT_INVALID:["특수효과 장비","선택 부위 또는 장비 ID를 확인하세요."],
    USER_SPECIAL_SOURCE_INVALID:["특수효과 장비","이번 시즌 특수효과 장비 후보에 없는 선택입니다."],
    USER_GEAR_COUNT_EXCEEDED:["선택 장비","선택한 장비 수가 제한을 초과했습니다."],
    USER_TARGET_LEVEL_INVALID:["목표 아이템레벨","목표 ilvl은 1~1000 범위여야 합니다."],
    USER_OIL_LOADOUT_UNVERIFIED:["무기 기름","현재 선택에 맞는 검증된 전체 무기 조합을 연결하지 못했습니다."],
    USER_OIL_ID_INVALID:["무기 기름","기름 ItemID가 양의 정수가 아닙니다."],
    USER_OIL_ID_RANGE_INVALID:["무기 기름","기름 ItemID 범위를 확인하세요."],
    USER_OIL_HAND_UNSELECTED:["무기 기름","기름 ID를 지정한 무기 손이 선택되지 않았습니다."],
    USER_OIL_HAND_IDS_INCOMPLETE:["무기 기름","선택한 모든 무기 손의 기름 ID가 필요합니다."],
    USER_SPECIAL_GEM_ID_INVALID:["특수보석","특수보석 ItemID가 양의 정수가 아닙니다."],
    USER_SOCKET_TOTAL_INVALID:["보석 소켓","전체 소켓 수는 특수보석 포함 4~64개여야 합니다."],
    USER_FLASK_ID_INVALID:["영약","검증된 양의 정수 영약 ID가 필요합니다."],
    USER_FLASK_ID_RANGE_INVALID:["영약","영약 ID 범위를 확인하세요."],
    USER_INSTALL_BUILD_INVALID:["시즌 환경","설치 시즌 게임 빌드 형식을 확인하세요."],
    USER_INSTALL_GEAR_SCOPE_MISMATCH:["시즌 환경·장비 목록","현재 빌드·ilvl과 검증 설치 장비 목록의 연결이 일치하지 않습니다."],
    USER_CRAFT_ITEM_NOT_IN_SOURCE:["장식 제작장비","지정한 제작장비 ID가 현재 직업·부위의 후보 원본에 없습니다."],
    USER_CRAFT_SLOT_SOURCE_PENDING:["장식 제작장비","현재 직업·부위의 제작장비 후보가 확인되지 않았습니다."],
    USER_COMBINED_EMBELLISHMENT_BLOCKED:["장식 합계·장착 제한","선택 장비의 기존 장식 합계 또는 장착 제한 검사가 통과하지 않았습니다."],
    USER_OPTIONAL_FOOD_UNVERIFIED:["음식","현재 설치본에서 승인되지 않은 음식 선택입니다."],
    USER_OPTIONAL_POTION_UNVERIFIED:["물약","현재 설치본에서 승인되지 않은 물약 선택입니다."],
    USER_OPTIONAL_AUGMENTATION_UNVERIFIED:["증강 룬","현재 설치본에서 승인되지 않은 증강 룬 선택입니다."],
    USER_SEASON_MODULE_UNVERIFIED:["시즌 특수 콘텐츠","현재 SimC 원본에서 확인되지 않은 모듈 선택입니다. 모듈을 확인하거나 미사용으로 변경하세요."],
    USER_OPTIONAL_GEM_MODULE_UNVERIFIED:["특수보석·시즌 모듈","현재 설치본에서 승인되지 않은 다이아몬드·Omnium 선택입니다."],
    USER_RUNEFORGE_SELECTION_UNVERIFIED:["룬벼리기","현재 설치본·무기 손의 적용 조건에 맞지 않는 룬벼리기입니다."],
    UNVERIFIED_ENCHANT_SELECTION_BLOCKED:["영구 마부","현재 설치본의 해당 부위에서 승인되지 않은 마부 선택입니다."],
    ENCHANT_ONE_PER_PHYSICAL_SLOT_REQUIRED:["영구 마부","동일한 장비 부위에 서로 다른 마부가 선택되었습니다."],
    USER_HISTORICAL_ENCHANT_SCOPE_CONFLICT:["영구 마부","기존 단일 마부 검증 범위를 벗어난 동시 적용입니다."],
    USER_OFFHAND_ENCHANT_NOT_APPLICABLE:["보조무기 마부","현재 대표 무기 구성에는 마법부여 가능한 두 번째 무기가 없습니다."],
    USER_WEAPON_ENCHANT_RUNEFORGE_CONFLICT:["무기 마부·룬벼리기","같은 무기에 일반 마부와 룬벼리기를 동시에 선택했습니다."]
  };
  const code=Object.hasOwn(localChecks,err?.localInputCode)?err.localInputCode:
    /^[A-Z][A-Z0-9_]{2,120}$/.test(err?.message||"")?err.message:null;
  const stages={
    SCOPE_INPUT:["환경 요청 조건","빌드·아이템레벨·설치본·영약·G 기준 중 입력 범위가 맞지 않습니다."],
    INSTALLED_SOURCE_DIRECTORY:["기존 시즌 원본 폴더","해당 빌드의 검증 원본 디렉터리가 없습니다."],
    INSTALLED_ENVIRONMENT:["검증 설치본 조회","선택 SHA·빌드·ilvl·G 기준의 설치본 검증이 통과하지 않았습니다."],
    INSTALL_OR_PROFILE_RECEIPT:["설치·저장 프로필 영수증","v212 설치 영수증 또는 v113 저장 프로필을 확인할 수 없습니다."],
    INSTALL_MANIFEST_IDENTITY:["설치 원본 정합성","설치 영수증의 봉인·빌드·ilvl·G 기준 검증이 통과하지 않았습니다."],
    FLASK_OR_OIL_PHYSICAL_IDENTITY:["영약·기름 원본","영약 ItemID·F 또는 기름 미사용 조건이 원본과 맞지 않습니다."],
    SAVED_PROFILE_INPUTS:["저장된 SimC 프로필","v113 실행 프로필 원본 입력이 검증되지 않았습니다."],
    FOUR_GEM_LAYOUT:["일반 보석 배치","기본 보석 4개의 원본 배치가 검증되지 않았습니다."],
    OIL_FIXED_BUDGET:["기름 고정 O","기름 미사용의 O=0 증거를 확인하지 못했습니다."],
    GJFO_TOTAL_CONSISTENCY:["예산 G/J/F/O·B/T","원본과 재사용 영수증의 예산 또는 B/T 회계가 일치하지 않습니다."],
    UNCLASSIFIED_ORIGINAL:["내부 검증 단계 미확정","서버 응답만으로 첫 내부 원인을 알 수 없습니다."]
  };
  let step,problem,next;
  if(Object.hasOwn(localChecks,code)){
    [step,problem]=localChecks[code];
    if(Object.hasOwn(slotNames,err?.localInputSlot))step+=" · "+slotNames[err.localInputSlot];
    next="해당 항목의 환경을 재확인하거나 승인된 선택(미사용 포함)으로 변경하세요. 새 계산은 시작하지 않았습니다.";
    if(code==="USER_SOCKET_TOTAL_INVALID"||code==="USER_SPECIAL_GEM_ID_INVALID")
      next="강화 및 소모품 → 전체 소켓 수·특수보석을 확인하세요. 특수보석을 사용하면 전체 소켓 중 1개를 우선 배정합니다. 시즌 재구축은 필요하지 않습니다.";
    if(["USER_CRAFT_ITEM_NOT_IN_SOURCE","USER_CRAFT_ITEM_ID_INVALID"].includes(code))
      next="강화 및 소모품 → 해당 장식의 제작장비 ItemID만 비우면 현재 후보에서 자동 선택합니다. 정확한 ID를 직접 입력할 수도 있습니다. 부위·장식·스탯은 유지하세요. 시즌 재구축은 필요하지 않습니다.";
    if(["USER_DUPLICATE_SELECTED_GEAR_SLOT","V106_DUPLICATE_SELECTED_GEAR_SLOT",
        "V106_SELECTED_SPECIAL_AND_CRAFTED_SLOT_CONFLICT"].includes(code)){
      const conflict=selectedPhysicalSlotConflict();
      if(conflict)problem=conflict.message;
      next="중복 부위만 변경하거나 선택 해제하세요. 같은 장식 종류를 서로 다른 부위에 사용하는 것은 가능합니다. 시즌 재구축은 필요하지 않습니다.";
    }
  }else if(code==="B8_SELECTED_G_L_PREFLIGHT_BLOCKED"){
    step="선택 장비·최종 CHMV 예산";
    problem="선택 특수효과 장비·제작장비의 정적 rating 및 최종 예산 정합 검사에서 차단됐습니다.";
    next="현재 선택과 기존 환경을 유지하고 최적화 오류 진단을 복사하세요. 하위 확인 코드로 원인을 구분합니다. 임의의 장비 해제나 시즌 재구축이 해결책이라고 단정하지 않습니다.";
  }else if(code==="FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING"){
    step="최종 장비 보석 소켓";
    const last=err.socketCapacity?.attempts?.at(-1);
    const available=last?.reachable_socket_counts;
    problem=last&&available?.length?
      "요청 "+last.requested_socket_total+"개 · 현재 원본에서 확인한 최대 조합 "+Math.max(...available)+"개. 게임의 실제 소켓 제한을 확정한 것은 아닙니다.":
      "최종 장비의 소켓 구성을 원본에서 확인하지 못했습니다.";
    next="최적화 오류 진단을 복사해 주세요. 기존 설정이나 소켓 수를 변경할 필요는 없습니다.";
  }else if(code==="EXISTING_INSTALLED_BUDGET_SOURCE_NOT_VERIFIED"){
    [step,problem]=stages[err.safeCheck]||stages.UNCLASSIFIED_ORIGINAL;
    next="해당 설치본의 원본·입력 조건을 확인하세요. 새 Native나 시즌 재구축은 자동 실행하지 않습니다.";
  }else if(code==="EXISTING_INSTALLED_BUDGET_SCOPE_INVALID"){
    [step,problem]=stages.SCOPE_INPUT;
    next="기존 환경 선택과 빌드·아이템레벨·영약을 확인하세요.";
  }else if(["EXISTING_INSTALLED_GEAR_SOURCE_NOT_READY",
             "VERIFIED_FLASK_EXACT_INSTALLED_GEAR_UNAVAILABLE"].includes(code)){
    step="동일 설치본 장비 목록 연결";
    problem="예산 조회 이후 같은 SHA의 장비 후보를 연결하지 못했습니다.";
    next="현재 선택한 검증 환경의 장비 목록을 다시 확인하세요.";
  }else if(code==="EXISTING_INSTALLED_BUDGET_RECEIPT_MISMATCH"){
    step="서버 예산 응답 검증";
    problem="원본 승인·SHA·빌드·ilvl·영약·G 기준의 응답 정합이 맞지 않습니다.";
    next="응답 근거 확인 전 예산을 사용하지 마세요.";
  }else if(code==="EXISTING_INSTALLED_BUDGET_SCOPE_CHANGED"||
    (err?.message||"").includes("검증 요청 중 선택 조건이 변경")){
    step="조회 중 입력 변경";
    problem="검증 요청 도중 입력이 바뀌어 이전 응답을 적용하지 않았습니다.";
    next="현재 조건으로 다시 한 번 검증·준비하세요.";
  }else if(code==="SELECTED_GEAR_AND_PERMANENT_ENCHANT_RUNTIME_BINDING_PENDING"){
    step="선택 장비·장식과 영구 마부 동시 적용";
    problem="현재 프로그램의 선택 장비 실행 경로에 영구 마부 예산·프로필 연결이 미구현 상태입니다. 사용자 입력이나 게임의 장착 제한 문제가 아닙니다.";
    next="선택은 유지됩니다. 프로그램의 동시 적용 경로 개선이 필요하며, 시즌 환경 재구축으로 해결되지 않습니다.";
  }else if(code==="FOUR_TIER_CONVERSION_EVIDENCE_PENDING"){
    step="특수효과 장비·티어 4세트";
    problem="선택 장비의 특수효과를 유지하는 정확한 티어 변환 근거를 확인하지 못했습니다. 게임 내 변환이 불가능하다고 확정한 것은 아닙니다.";
    next="현재 선택은 유지됩니다. 변환 근거를 확인하거나 원하는 경우 다른 장비 구성을 선택하세요.";
  }else if(code==="FOUR_TIER_IMPOSSIBLE_USER_OCCUPIES_TOO_MANY_SLOTS"){
    step="티어 4세트 구성";
    problem="선택한 부위를 유지하면 티어 4세트를 구성할 수 있는 부위가 부족합니다.";
    next="장비 또는 제작 장식의 적용 부위를 확인하세요.";
  }else if(code==="WEB_SELECTED_B8_EXACT_STATIC_VARIANTS_PENDING"||
            code==="WEB_SELECTED_B8_PROFILE_SOURCE_PENDING"||
            code==="WEB_SELECTED_B8_PROFILE_OR_STATIC_VARIANTS_PENDING"){
    step="선택 특수장비·장식";
    problem=code==="WEB_SELECTED_B8_EXACT_STATIC_VARIANTS_PENDING"?
      "정확한 정적 rating 변형 근거가 부족합니다.":
      code==="WEB_SELECTED_B8_PROFILE_SOURCE_PENDING"?
      "실행 SimC 프로필 원본이 준비되지 않았습니다.":
      "정적 변형 또는 프로필 중 누락 항목이 이 응답에서 구분되지 않습니다.";
    next="선택한 변형만 검증하세요. 기름과는 별개이며 미선택 기본 구성은 유지됩니다.";
  }else if(code==="WEB_FRESH_SELECTED_OIL_ITEM_IDS_NOT_INSTALLED"||
            code==="SEASON_PROFILE_OIL_PHYSICAL_ITEMS_OR_HANDS_DRIFT"){
    step="무기 기름 적용";
    problem="검증된 기름 ItemID·무기 손·고정 O의 연결이 일치하지 않습니다.";
    next="해당 기름 구성을 검증하거나 사용자가 선택한 미사용 구성으로 진행하세요.";
  }else if(code==="V958_DEFAULT_TALENTS_SOURCE_UNAVAILABLE"){
    step="SimC 기본 특성";
    problem="연결한 SimC revision의 해당 전문화 대표 특성 원본을 확인하지 못했습니다.";
    next="다시 시도하거나 현재 게임의 특성 코드를 직접 입력하세요. 과거 기본 특성을 대신 적용하지 않습니다.";
  }else if(code==="SIMC_CURRENT_GAME_BUILD_MISMATCH"){
    step="SimulationCraft 연결";
    problem="선택한 SimC 내장 게임 빌드와 확인한 현재 시즌 원본이 다릅니다."+
      (err.observed_simc_build&&err.current_game_build?
        " SimC "+err.observed_simc_build+" / 현재 게임 "+err.current_game_build+".":"");
    next="설정에서 SimC 자동 확보·설치를 실행하세요. 새 환경 구축이나 DPS 계산은 시작하지 않았습니다.";
  }else if(code==="LOCAL_SESSION_PRECHECK_BLOCKED"){
    step="최적화 사전검사";
    problem="서버 사전검사가 중단됐지만 실제 내부 원인은 이 응답으로 확정할 수 없습니다.";
    next="안전한 오류 코드·유형만 확인하세요. 원본 프로필이나 개인 경로는 보내지 마세요.";
  }else if(context==="environment"&&
       err?.message==="검증된 기존 환경을 먼저 선택하세요. 새 측정은 시작하지 않았습니다."){
    step="기존 환경 선택";problem="검증 설치본이 있지만 아직 선택하지 않았습니다.";
    next="검증된 환경 구성에서 하나를 선택한 후 준비하세요.";
  }else if(context==="environment"&&
       err?.message==="영약 선택과 검증 설치본이 일치하지 않습니다. 다시 선택하세요."){
    step="영약 선택";problem="영약과 선택 설치본의 ItemID가 일치하지 않습니다.";
    next="해당 검증 환경을 다시 선택하세요.";
  }else if(context==="environment"&&
       err?.message==="기름 미사용·보석 4개의 기존 검증 환경을 먼저 선택하세요."){
    step="기존 환경 사용 조건";
    problem="선택 SHA·빌드·ilvl 또는 기름 OFF·일반보석4 조건이 일치하지 않습니다.";
    next="현재 조건을 확인하고 다른 변형은 별도로 검증하세요.";
  }else{
    step=context==="environment"?"환경 준비 사전검사":"최적화 사전검사";
    problem="현재 응답만으로 최초 차단 원인을 확정할 수 없습니다.";
    next="아래 진단 코드와 최초 실패 단계를 확인하세요.";
  }
  if(err?.preparationStep==="BUDGET_READ")step+=" · 기존 예산 조회";
  if(err?.preparationStep==="GEAR_BIND")step+=" · 장비 후보 조회";
  const phases={
    INITIAL_INPUT:"기본 입력 확인",ENVIRONMENT_PREPARATION:"선택 환경 준비·연결",
    REQUEST_INPUT:"실행 요청 입력 검증",SESSION_START:"서버 최적화 시작 요청",
    INITIAL_STATUS:"최초 계산 상태 조회"
  };
  const phase=Object.hasOwn(phases,optimizerPhase)?optimizerPhase:null;
  if(phase && !code)step=phases[phase];
  const inputFields={spec:"전문화",race:"종족",ilevel:"목표 아이템레벨",final_T:"최종 T",
    "max-single-stat-percent":"개별 스탯 최대 비율",targets:"대상 수",duration:"전투 시간",
    "season-target-socket-count":"보석 소켓 수","season-existing-special-gem-id":"특수보석",trinket1:"장신구 1",trinket2:"장신구 2",
    slot:"장비 부위",item_id:"장비 ID",embellishment:"장식",stat_a:"제작 스탯 1",
    stat_b:"제작 스탯 2",bonus_id:"장비 보너스 ID",redirected_base_stats:"전환 스탯"};
  const inputField=["USER_FORM_CONSTRAINT_INVALID","USER_DUPLICATE_SELECTED_GEAR_SLOT",
    "USER_CRAFT_ITEM_NOT_IN_SOURCE","USER_CRAFT_ITEM_ID_INVALID","USER_SOCKET_TOTAL_INVALID",
    "USER_SPECIAL_GEM_ID_INVALID"].includes(code)&&
    Object.hasOwn(inputFields,err?.localInputField)?err.localInputField:null;
  if(inputField)step+=" · "+inputFields[inputField];
  const safeCode=value=>typeof value==="string"&&/^[A-Z][A-Z0-9_]{2,120}$/.test(value)?value:null;
  const safeKind=typeof err?.safeKind==="string"&&/^[A-Za-z][A-Za-z0-9_]{1,90}$/.test(err.safeKind)?
    err.safeKind:(["TypeError","ReferenceError","RangeError","SyntaxError"].includes(err?.name)?err.name:null);
  const check=safeCode(err?.safeCheck);
  const slot=Object.hasOwn(slotNames,err?.localInputSlot)?err.localInputSlot:null;
  const httpStatus=Number.isInteger(err?.httpStatus)&&err.httpStatus>=100&&err.httpStatus<=599?err.httpStatus:null;
  const serverPhases={OPTIMIZER_INPUT:"실행 입력",OPTIMIZER_STATIC:"정적 스탯",
    OPTIMIZER_PROFILE:"실행 프로필",OPTIMIZER_SESSION:"세션 준비",OPTIMIZER_LAUNCH:"실행 요청"};
  const serverPhase=Object.hasOwn(serverPhases,err?.safeStartPhase)?err.safeStartPhase:null;
  const technical=[code,check,safeKind,serverPhase,httpStatus!==null?"HTTP "+httpStatus:null]
    .filter(Boolean).join(" · ")||"기술 코드 미관측";
  return {context,technical,
    noticePresentation:Object.hasOwn(localChecks,code)?"inline":"important",
    receipt:{phase,error_code:code,check,error_kind:safeKind,slot,input_field:inputField,http_status:httpStatus,
      ...(serverPhase?{server_last_phase:serverPhase}:{}),
      ...(code==="USER_CRAFT_ITEM_NOT_IN_SOURCE"&&Number.isSafeInteger(err.localCraftItemId)&&
          err.localCraftItemId>0&&err.localCraftItemId<=999999999?{craft_item_id:err.localCraftItemId}:{}),
      ...(code==="FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING"&&err.socketCapacity?
        {socket_capacity:err.socketCapacity}:{})},
    message:"차단 단계: "+step+" · 확인된 문제: "+problem+
      (serverPhase?" · 이전 요청의 마지막 서버 보고 단계: "+serverPhases[serverPhase]:"")+
      " · 다음 조치: "+next};
}
function clearUserBlocker(){
  const copy=$("optimizer-diagnostic-copy-btn");
  if(copy){copy.hidden=true;copy.textContent="최적화 오류 진단 복사";}
  if(!state.lastUserBlocker)return;
  const issue=state.lastUserBlocker;
  const message="차단: "+issue.message+" · "+issue.technical;
  // Only the retired request's exact notice is removed. Other pending
  // errors remain visible, and no execution/diagnostic receipt is changed.
  state.lastUserBlocker=null;
  for(let i=lab61PendingErrors.length-1;i>=0;i--)if(lab61PendingErrors[i]===message)lab61PendingErrors.splice(i,1);
  if(lab61AcknowledgedError===message)lab61AcknowledgedError="";
  const notice=$("notice");
  if(notice?.textContent===message)setNotice("",false,"inline");
  else designPlaceNotice();
  const detail=$("user-variant-diagnostic");
  if(detail){detail.hidden=true;detail.open=false;}
  $("user-variant-status").textContent=
    "입력 변경 · 이전 차단 진단은 현재 선택에 적용되지 않습니다. 다시 검증하세요.";
}
function buttonState(active=false,ready=false) {
  state.running=active;
  const busy=state.busy;
  syncParallelRevisionAvailability();
  window.ssfindoutAddonARefreshAdmission?.();
  window.ssfindoutAddonBRefreshAdmission?.();
  const unresolved=Boolean(state.pendingStartId)||state.executionStatusUncertain;
  const recovery=$("start-recovery-btn");
  if(recovery){recovery.hidden=!state.pendingStartId;recovery.disabled=busy||state.startRecoveryBusy;}
  const abandon=$("start-recovery-dismiss");
  if(abandon){abandon.hidden=!state.pendingStartId;abandon.disabled=busy||state.startRecoveryBusy; }
  const reset=$("environment-reset-btn"),restoreWorkspace=$("environment-restore-btn");
  const workspace=state.environmentWorkspace;
  if(reset)reset.disabled=unresolved||busy||active||!state.token||!workspace||workspace.restart_required;
  if(restoreWorkspace){
    restoreWorkspace.hidden=!workspace?.can_restore;
    restoreWorkspace.disabled=unresolved||busy||active||!state.token||!workspace?.can_restore||workspace.restart_required;
  }
  // Ignore overlapping flask changes while the exact install is rebinding.
  $("season-verified-flask").disabled=busy;
  $("joint-flask-auto").disabled=busy||active;
  $("optimizer-oil-use-mode").disabled=busy||active;
  $("optimizer-oil-apply-btn").disabled=busy||active||!state.token||
    !field("optimizer-oil-loadout");
  $("plan-btn").disabled=unresolved||busy||active||!state.token;
  $("season-build-btn").disabled=busy||active||!state.token;
  $("user-variant-prepare-btn").disabled=busy||active||!state.token||Boolean(selectedSocketInputIssue());
  const equipmentRefresh=$("equipment-refresh-btn");
  if(equipmentRefresh)equipmentRefresh.disabled=busy||active||!state.token;
  if(busy){
    $("source-credentials-save-btn").disabled=true;
    $("source-credentials-clear-btn").disabled=true;
  }
  const socketIssue=updateSeasonSocketBreakdown();
  const needsEnvironment=Boolean(state.token)&&optimizerNeedsSeasonPreparation();
  const equipmentPrepare=$("equipment-prepare-btn");
  if(equipmentPrepare){
    equipmentPrepare.disabled=busy||active||!state.token||!validTargetIlevel()||!needsEnvironment;
    equipmentPrepare.hidden=Boolean(state.token)&&!needsEnvironment;
    const preparationStatus=$("equipment-prepare-status");
    if(preparationStatus)preparationStatus.textContent=busy?"준비 작업 중입니다.":
      !state.token?"프로그램 연결을 확인하고 있습니다.":
      !validTargetIlevel()?"목표 아이템레벨을 먼저 입력하세요.":
      needsEnvironment?"장비·보석·소모품을 포함한 이번 시즌 환경을 준비하세요.":
      "장비를 선택할 수 있습니다. 찾는 장비가 없으면 목록을 업데이트하세요.";
  }
  $("start-btn").textContent="최적 스탯 찾기";
  // An unavailable oil is a real executable-profile blocker, not a button
  // condition the user should discover only after a failed click. The
  // environment-preparation button still works before an install exists.
  const oilPending=!needsEnvironment &&
    typeof oilUseIntent==="boolean"&&oilUseIntent &&
    typeof selectedFullVerifiedOil==="function"&&!selectedFullVerifiedOil();
  // Old physical oil choices must not disable the preparation-only
  // transition action. The new-run guard still blocks actual calculation.
  const changingSeason=state.simcBuildObservation&&selectedSimcBuildMismatch(
    field("season-game-build")||state.verifiedInstalledBuildFromThisPage);
  const oilIssue=changingSeason?"":selectedOilInputIssue();
  const combined=typeof refreshCombinedEmbellishmentStatus==="function"?
    refreshCombinedEmbellishmentStatus():null;
  const gearConflict=selectedPhysicalSlotConflict();
  const knownGearIssue=knownSelectedEquipmentIssue();
  const reason=unresolved?"이전 실행 요청·상태를 먼저 확인하세요.":
    busy?"다른 요청 처리 중입니다.":
    active?"최적화가 실행 중입니다. 중단하거나 완료한 뒤 다시 시작하세요.":
    !state.token?"로컬 서버 연결을 확인하고 다시 시작하세요.":
    !validTargetIlevel()?"목표 아이템레벨을 1~1000의 정수로 입력하세요.":
    socketIssue?socketIssue.message:
    oilIssue?oilIssue:
    gearConflict?gearConflict.message:
    knownGearIssue?knownGearIssue.message:
    changingSeason?"선택한 SimC와 이전 시즌 환경이 다릅니다. 최적 스탯 찾기에서 현재 시즌으로 전환하세요.":
    needsEnvironment?
      "계산에 필요한 시즌 환경을 자동으로 준비합니다. 장신구를 아직 선택하지 않았다면 목록을 먼저 불러옵니다.":
    !field("spec")?"직업과 전문화를 선택하세요.":
    !field("race")?"종족을 선택하세요.":
    !field("trinket1")||!field("trinket2")?
      "장비 선택에서 장신구 2개를 지정하세요.":
    field("trinket1")===field("trinket2")?
      "같은 장신구를 두 칸에 중복 선택할 수 없습니다.":
    oilPending?
      (missingOilChoiceTarget()?missingOilChoiceMessage(missingOilChoiceTarget()):
        "강화 및 소모품 → 무기 기름에서 선택한 품목의 검증 상태를 확인하세요."):
    combined?.blocked?combined.reason:"";
  $("start-btn").disabled=unresolved||busy||active||!state.token||
    !validTargetIlevel()||Boolean(socketIssue)||Boolean(oilIssue)||Boolean(knownGearIssue)||(!needsEnvironment&&
      (!hasRequiredSelections()||oilPending||combined?.blocked===true||Boolean(gearConflict)));
  // Store the reason beside the button where a disabled button can be read
  // by keyboard, touch and screen-reader users alike; tooltip alone is not.
  const submitNote=$("optimizer-submit-note");
  if(submitNote){
    const specialSelected=typeof document!=="undefined"&&
      ["special-rows","crafted-rows"].some(id=>
        [...($(id)?.querySelectorAll?.(".gear-row")||[])].some(row=>
          id==="crafted-rows"?
            Boolean(row.querySelector('[data-field="embellishment"]')?.value):
            Boolean(row.querySelector('[data-field="item_id"]')?.value)));
    submitNote.textContent=(!busy&&!active&&state.lastUserBlocker?
      state.lastUserBlocker.message:null)||reason||(
      specialSelected?
       "선택한 특수효과 장비·장식은 계산 시작 시 추가 확인합니다.":
       "계산 준비 완료");
  }
  if(submitNote&&submitNote.dataset)submitNote.dataset.designRoutine=String(!reason&&!state.lastUserBlocker&&
    ["선택한 특수효과 장비·장식은 계산 시작 시 추가 확인합니다.","계산 준비 완료"].includes(submitNote.textContent));
  $("start-btn").title=(!busy&&!active&&state.lastUserBlocker?
    state.lastUserBlocker.message:null)||reason||"선택한 조건으로 SimC 최적화 시작";
  $("start-btn").setAttribute?.("aria-describedby","optimizer-submit-note");
  $("resume-btn").disabled=unresolved||busy||active||!state.session||state.longrunCompleted;
  $("cache-btn").disabled=unresolved||busy||active||!state.session||!ready;
  $("cancel-btn").disabled=busy||!active||Boolean(state.cancelPending);
  $("cancel-btn").textContent=state.cancelPending?"중단 요청됨":"계산 중단";
  $("longrun-prepare-btn").disabled=unresolved||busy||active||!state.token;
  $("longrun-start-btn").disabled=unresolved||busy||active||!state.token;
  $("longrun-resume-btn").disabled=unresolved||busy||active||!state.session||
                                   !state.longrunEnabled||state.longrunCompleted;
  $("longrun-cache-btn").disabled=unresolved||busy||active||!state.longrunEnabled||
                                  !state.longrunResultReady;
  $("longrun-cancel-btn").disabled=busy||!active||!state.longrunEnabled||Boolean(state.cancelPending);
  $("longrun-import-btn").disabled=unresolved||busy||active||!state.longrunEnabled;
  $("resume-btn").disabled=unresolved||busy||active||!state.session||state.longrunCompleted;
  $("cache-btn").disabled=unresolved||busy||active||!state.session||!ready||state.longrunEnabled;
  $("restore-btn").disabled=busy;
  const saved=$("previous-result-btn");
  if(saved){saved.hidden=!state.savedResultOnly; saved.disabled=busy||active||!state.runStatusKnown;}
  refreshHistoryControls();
  if(typeof updateUserGuide==="function")updateUserGuide(needsEnvironment);
  lab192SyncEnvironment();
}
// A successful connection action is distinct from an entered path and
// from a season READY receipt. This observation is guide-only.
function guideSimcConnectionConfirmed(){
  const seen=state.simcConnectionObservation;
  return Boolean(seen&&seen.binary===field("binary")&&
    seen.revision===field("revision")&&seen.static_cache===field("static_cache"));
}
function rememberGuideSimcConnection(){
  state.simcConnectionObservation={binary:field("binary"),
    revision:field("revision"),static_cache:field("static_cache")};
}
// Presentation only: reuse existing admission, recovery and session state.
// No request, polling timer, extra READY flag or execution policy.
function updateUserGuide(needsEnvironment){
  const panel=$("user-guide"),title=$("user-guide-title"),
        detail=$("user-guide-detail"),action=$("user-guide-action"),
        checklist=$("user-guide-steps");
  if(!panel||!title||!detail||!action||!checklist)return;
  const addon=designAddonAContext();
  // The ordinary button still owns its exact blocker/aria description.
  // Its note is not the advice for an independently selected A search.
  const submitNote=$("optimizer-submit-note");
  if(submitNote)submitNote.hidden=Boolean(addon);
  let heading="",message="",label="",next="",tone="normal",resultQuiet=false,resultAttention=false;
  const rows=[];
  const row=(name,value="",status="todo",compact=false)=>rows.push({name,value,status,compact});
  const inputLabel=id=>$(id).selectedOptions?.[0]?.textContent||field(id);
  const remediation=$("season-build-remedy"),notice=$("notice"),
        building=$("season-build-running");
  const hasError=notice?.classList?.contains?.("error");
  if(state.running){
    heading="최적 스탯 계산 중";
    message=$("progress-label").textContent+" · "+$("progress-pct").textContent;
    row("계산 완료까지 프로그램을 유지하세요","","active",true);
    label="진행 상황 보기";next="results";
  }else if(addon?.active&&!state.busy&&!hasError&&!state.pendingStartId&&!state.executionStatusUncertain){
    // The existing campaign rail is the live status owner. No second guide.
    resultQuiet=true;
  }else if(state.busy){
    const season=building&&!building.hidden&&$("season-build-elapsed").textContent;
    const preparing=state.simcPrepareActivity===true;
    const start=season?null:state.optimizerStartActivity;
    const variant=season&&state.seasonVariantActivity;
    heading=preparing?"SimC 확보·설치 중":start?"최적화 실행 준비 중":
      variant?"선택한 보석·영약·기름 구성 준비 중":season?"시즌 환경 준비 중":"요청 처리 중";
    message=preparing?$("simc-prepare-elapsed").textContent:start?
      optimizerStartActivityText(start):season?$("season-build-elapsed").textContent:"현재 요청을 처리하고 있습니다.";
    row(preparing?"SimC 호환 버전 확보·검증":start?"실제 후보 평가 시작 전 준비 단계":
      variant?"기존 시즌 원본 우선 재사용 · 선택 구성 검증":season?"시즌 환경 및 사용자용 표시 자료 확인 중":"요청 완료를 기다리세요","","active",true);
    row("같은 요청을 반복 실행하지 마세요","","todo");
    if(preparing){label="진행 상황 보기";next="simc";}
    else if(season){label="진행 상황 보기";next="settings";}
  }else if(!state.token){
    heading="프로그램 연결 확인";message=notice?.textContent||"로컬 서버에 연결하고 있습니다.";
  }else if(["addon-b","history"].includes(currentView)&&hasError){
    heading="요청 확인 필요";message="최근 오류와 해결 방법을 확인하세요.";label="오류 보기";next="notice";tone="error";
  }else if(currentView==="addon-b"){
    const b=window.ssfindoutAddonBGuideContext?.();
    if(!b){heading="측정 조건 확인";message="특성 비교 화면을 확인하고 있습니다.";}
    else if(b.active){heading="특성 비교 진행 중";message="현재 실행 기록에서 상태를 확인하세요.";label="계산 기록 보기";next="b-history";}
    else if(b.error){heading="특성 비교 확인 필요";message="최근 요청의 오류 안내를 확인하세요.";label="안내 보기";next="b-status";tone="error";}
    else if(state.pendingStartId||state.executionStatusUncertain){heading="기존 실행 상태 확인";message="새 계획을 만들기 전에 이전 실행 요청을 확인하세요.";label="계산 상태 보기";next="conditions";tone="attention";}
    else if(b.busy){heading="특성 자료 준비 중";message="현재 요청을 처리하고 있습니다.";}
    else if(!b.hasEvidence){heading="관측 특성 자료 선택";message="시즌 보스를 확인하거나 저장된 특성 자료를 불러오세요.";label="특성 자료 선택 위치";next="b-source";}
    else if(!b.selected){heading="대표 특성 선택";message="비교할 특성을 최대 3개 선택하세요.";label="대표 특성 선택 위치";next="b-select";}
    else if(b.canCreate){heading="비교 계획 확인";message="공통 설정과 전투 조건을 확인한 후 비교 계획을 만드세요.";label="계획 만들기 위치";next="b-plan";}
    else{heading="측정 조건 확인";message="현재 계획 생성 가능 상태를 확인하세요.";label="공통 설정 보기";next="optimizer-entry";}
    if(b&&!b.active){row("관측 특성 자료",b.hasEvidence?"불러옴":"선택 필요",b.hasEvidence?"observed":"todo",true);row("대표 특성",b.selected+"/3",b.selected?"check":"todo",true);}
  }else if(currentView==="home"){
    heading="작업 선택";
    message="시작 화면에서 원하는 작업을 선택하세요.";
    row("최적 스탯 찾기 또는 계산 기록","","todo",true);
    row("환경·SimC 관리가 필요할 때만 설정 선택","","optional");
  }else if(currentView==="history"){
    const selected=designUi.history.find(r=>r.session_id===designUi.detailId);
    if(designUi.pending||!designUi.indexReady||!designUi.hydrated){heading="계산 기록 확인";message="현재 저장 환경의 기록을 확인하세요.";label="기록 목록 위치";next="history";}
    else if(!designUi.history.length){heading="저장된 일반 계산 기록 없음";message="새 최적화 또는 특성 비교 기록을 선택할 수 있습니다.";label="최적 스탯 찾기";next="optimizer-entry";}
    else if(selected){heading="선택한 기록 확인";message="아래 상세에서 결과 또는 기록을 열 수 있습니다.";label="기록 상세 보기";next="history-detail";}
    else{heading="계산 기록 선택";message="기록 상세 또는 결과 보기를 선택하세요.";label="기록 목록 위치";next="history";}

  }else if(currentView==="results"&&(state.session||state.viewedSession)){
    // Lab62: execution owner and displayed result are independent. A result review is not an error.
    const shown=!$("filled-result").hidden&&$("dps").textContent&&$("dps").textContent!=="–";
    const runKind=state.executionStatusUncertain?"unknown":
      state.session&&state.runStatusKnown?$("run-label").dataset.lab62Kind||"unknown":"unknown";
    const blocked=runKind==="blocked",uncertain=runKind==="unknown"&&Boolean(state.session),paused=runKind==="paused";
    const historical=Boolean(state.viewedSession);
    const available=shown||state.savedResultOnly;
    const attention=blocked||uncertain||state.savedResultOnly||paused||hasError;
    resultAttention=Boolean(attention||!shown);
    if(!attention&&shown){
      resultQuiet=true; // the result itself already provides DPS, confidence and context
    }else{
      heading=blocked?"현재 실행 차단":uncertain?"현재 실행 상태 확인 필요":
        state.savedResultOnly?"이전 관측 결과 열람 가능":paused?"계산 중단 · 재개 상태 확인":
        hasError?"최근 요청 안내 확인":available?"저장 결과 확인":"계산 상태 확인";
      tone=blocked?"error":uncertain||hasError?"attention":"normal";
      message=historical?"열람 중인 과거 결과와 현재 실행 상태는 별개입니다.":
        state.savedResultOnly?"이전 관측은 보존되며 이번 회차의 완료 결과는 아닙니다.":
        blocked||uncertain?"실행 상세에서 원인과 다음 조치를 확인하세요.":
        paused?"실제 재개 가능 여부는 기존 실행 관리 버튼을 확인하세요.":
        hasError?"최근 요청의 안내를 확인하세요.":"현재 실행 기록을 확인하세요.";
      if(state.session)row("현재 실행",$("run-label").textContent,blocked?"blocked":uncertain?"unknown":paused?"check":"observed",true);
      row(historical?"열람 중인 과거 결과":"관측 결과",shown?"표시 중":state.savedResultOnly?"이전 저장 결과 열람 가능":"아직 표시되지 않음",available?"observed":"unknown",true);
      if(hasError){row("최근 요청","안내 확인 필요","todo",true);label="오류 안내 보기";next="notice";}
      else if(state.session){label="실행 상세 확인";next="run-details";}
    }
  }else if(currentView==="results"){
    resultQuiet=true; // Empty/result add-on states have their own content.
  }else if(currentView==="settings"&&guideSettingsIntent==="simc"&&
      !guideSimcConnectionConfirmed()&&!hasError){
    heading="SimC 연결";
    message="기존 설치를 확인하고 필요하면 설치합니다.";
    label="SimC 연결 위치";next="simc";
  }else if((currentView==="settings"||currentView==="optimizer")&&
      remediation&&!remediation.hidden&&$("season-build-remedy-title").textContent&&
      (currentView==="settings"||(needsEnvironment??optimizerNeedsSeasonPreparation()))){
    // The settings panel retains technical diagnostics. The floating
    // guide only tells the user what they can actually do next.
    const actionLabel=$("season-build-remedy-action").textContent;
    heading="시즌 환경 준비가 필요합니다";
    message=seasonBuildRemedyAction==="simc"?"현재 시즌과 호환되는 SimC 연결을 확인하세요.":
      seasonBuildRemedyAction==="credentials"?"시즌 원본 조회에 필요한 인증정보를 확인하세요.":
      seasonBuildRemedyAction==="optimizer"?"사용할 영약을 선택해 환경을 연결하세요.":
      seasonBuildRemedyAction==="retry"?"시즌 원본 조회를 다시 시도할 수 있습니다.":
      "필수 시즌 원본 확인이 끝나지 않아 계산할 수 없습니다. 기존 설정을 유지하고 해결 안내를 확인하세요.";
    if(guideSimcConnectionConfirmed())row("SimC 연결","확인·저장 완료","done",true);
    row("시즌 환경","준비 보류","todo",true);
    label=seasonBuildRemedyAction==="diagnostic"?"문제 해결 보기":actionLabel||"문제 해결 보기";
    next="remedy";tone="error";
  }else if(currentView==="settings"){
    // Lab119: the environment screen guides environment actions, not draft
    // character/gear admission. Recent receipts are not current READY.
    const link=Boolean(field("binary")&&field("revision"));
    const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
    const gear=state.seasonGear;
    const storedGear=gear?.status==="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY"&&
      gear.source_scope==="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"&&
      /^\d+(?:\.\d+){3}$/.test(gear.season_build||"")&&
      /^[a-f0-9]{64}$/.test(gear.installed_manifest_sha256||"");
    if(hasError){
      heading="환경 관리 안내 확인";message="최근 오류와 해결 방법을 확인하세요.";
      next="notice";label="오류 보기";tone="error";
    }else if(state.pendingStartId||state.executionStatusUncertain){
      heading="기존 실행 상태 확인";message="이전 실행 상태를 먼저 확인하세요.";
      next="conditions";label="계산 상태 보기";tone="attention";
    }else if(!link||selectedSimcBuildMismatch(build)){
      heading="SimC 연결";message=link?"선택한 시즌과 SimC 빌드가 다릅니다.":"계산에 필요한 SimC를 연결하세요.";
      next="simc";label="SimC 확인 위치";
    }else if(storedGear&&(!build||gear.season_build===build)&&!field("season-refresh-reason")&&
      (!state.seasonBuildTargetManualOverride||Number(field("season-target-ilevel"))===state.seasonGearTargetIlevel)){
      // Allow the existing optimizer entry to perform its own checks. A
      // restored link is not fresh verification, and a data record is not READY.
      const confirmed=guideSimcConnectionConfirmed();
      heading=confirmed?"기존 시즌 자료 있음":"저장된 연결·시즌 자료 있음";
      message=confirmed?"새 계산의 조건은 최적 스탯 찾기에서 확인합니다.":"현재 연결과 새 계산 조건은 실행 전에 확인합니다.";
      next="optimizer-entry";label="최적 스탯 찾기";
    }else if(!guideSimcConnectionConfirmed()){
      heading="저장된 SimC 연결";message="필요하면 현재 연결을 다시 확인할 수 있습니다.";
      next="simc";label="SimC 확인 위치";
    }else{
      heading="시즌 환경 준비";message="기존 시즌 자료를 우선 사용합니다.";
      next="season";label="시즌 준비 위치";
    }
  }else{
    const needs=needsEnvironment??optimizerNeedsSeasonPreparation();
    const link=Boolean(field("binary")&&field("revision"));
    const spec=Boolean(field("spec")),race=Boolean(field("race")),level=validTargetIlevel();
    const gearIssue=knownSelectedEquipmentIssue(addon||{}),oilTarget=missingOilChoiceTarget();
    const addonSlotIssue=addon?selectedPhysicalSlotConflict(addon.searchCrafts):null;
    const socketIssue=selectedSocketInputIssue();
    const charRows=()=>{
      row("직업 확인",inputLabel("class-choice")||"선택 필요",field("class-choice")?"check":"todo",!field("class-choice"));
      row("전문화 확인",inputLabel("spec")||"선택 필요",spec?"check":"todo",!spec);
      row("종족 확인",inputLabel("race")||"선택 필요",race?"check":"todo",!race);
      row("목표 아이템레벨 확인",level?field("ilevel"):"입력 필요",level?"check":"todo",true);
      row("특성 코드","선택 사항 · 비우면 대표 특성","optional");
    };
    if(hasError){
      heading="현재 요청을 완료하지 못했습니다";
      message="오류와 다음 조치를 확인하세요.";
      row("오류 안내 확인","","todo",true);
      const craft=state.lastUserBlocker?.receipt;
      const rowIndex=craft&&["USER_CRAFT_ITEM_NOT_IN_SOURCE","USER_CRAFT_ITEM_ID_INVALID"].includes(craft.error_code)?
        Array.from($("crafted-rows")?.querySelectorAll(".gear-row")||[]).findIndex(r=>
          r.querySelector('[data-field="slot"]')?.value===craft.slot):-1;
      const socketBlocked=socketIssue&&["USER_SOCKET_TOTAL_INVALID","USER_SPECIAL_GEM_ID_INVALID"].includes(craft?.error_code);
      label=rowIndex>=0?"문제 제작장비 입력 위치":socketBlocked?"보석 선택 확인":"오류 보기";
      next=rowIndex>=0?"craft-"+rowIndex:socketBlocked?"sockets":"notice";tone="error";
    }else if(addon&&(state.pendingStartId||state.executionStatusUncertain)){
      heading="기존 실행 상태 확인";message="이전 실행 요청·상태를 먼저 확인하세요.";
      label="계산 조건 보기";next="conditions";tone="attention";
    }else if(!link){
      heading="SimulationCraft 준비";
      message="환경 관리에서 원클릭 환경 준비를 진행하세요.";
      row("설정에서 SimC 자동 확보·설치","","todo",true);
      row("연결 상태 확인","","todo",true);
      label="SimC 설정 열기";next="simc";
    }else if(!spec||!race||!level||!field("class-choice")){
      heading="1. 캐릭터 및 목표 설정";
      message="필수 입력을 확인하세요.";
      charRows();label="캐릭터 선택 위치";next="character";
    }else if(socketIssue){
      heading="보석 선택 확인";message=socketIssue.message;
      row("전체 소켓 수·특수보석","선택 확인 필요","todo",true);
      label="보석 선택 확인";next="sockets";
    }else if(gearIssue?.row){
      heading="제작장비 선택 확인";message=gearIssue.message;
      row("제작장비 ItemID","현재 후보와 불일치","todo",true);
      label="문제 제작장비 입력 위치";next="craft-"+gearIssue.row.dataset.index;
    }else if(addon&&(gearIssue||addonSlotIssue)){
      heading="장비 선택 확인";message=(gearIssue||addonSlotIssue).message;
      label="장비 선택 위치";next="equipment";tone="attention";
    }else if(oilTarget&&selectedOilInputIssue()){
      heading="무기 기름 선택 필요";message=missingOilChoiceMessage(oilTarget);
      row(oilTarget==="oil-off"?"보조무기 기름":"주무기 기름","선택 필요","todo",true);
      label=oilTarget==="oil-off"?"보조무기 기름 선택":"주무기 기름 선택";next=oilTarget;
    }else if(needs){
      const confirmed=guideSimcConnectionConfirmed();
      heading=confirmed?"2. 시즌 환경 준비":"1. 캐릭터 및 목표 확인";
      message=confirmed?"SimC 연결 확인이 완료되었습니다. 현재 캐릭터·목표에 필요한 시즌 환경을 준비하세요.":
        "현재 선택이 맞는지 확인하세요.";
      if(confirmed)row("SimC 연결","확인·저장 완료","done",true);
      charRows();
      row("2. 시즌 환경 준비","준비 필요","todo",true);
      row("장비·소모품 선택","환경 준비 후","optional");
      label="선택 확인 · 시즌 환경 준비";next="prepare";
    }else if(addon&&(addon.searchTrinkets||addon.searchCrafts||addon.searchConsumables)){
      if(!addon.searchTrinkets&&(!field("trinket1")||!field("trinket2")||field("trinket1")===field("trinket2"))){
        heading="장신구 선택";message="조합 탐색에 사용할 서로 다른 장신구 두 개를 선택하세요.";
        label="장비 선택 위치";next="equipment";
      }else if(addon.issue){
        heading="탐색 후보 확인";message=addon.issue;
        label="장비 선택 위치";next="equipment";tone="attention";
      }else if(addon.disabled){
        heading="조합 실행 상태 확인";message="현재 요청·실행 상태를 확인하세요.";
        label="계산 조건 보기";next="conditions";
      }else{
        // This is a plan action, not a claim of final profile admission.
        heading="최적 조합 찾기";message="현재 선택으로 계산 계획을 확인하세요.";
        next="addon-start";label="계산 시작 위치";
      }
    }else if(!field("trinket1")||!field("trinket2")||field("trinket1")===field("trinket2")){
      heading="3. 장비 선택";
      message="시즌 환경이 준비되었습니다. 서로 다른 장신구 두 개를 선택하세요.";
      row("시즌 환경","준비됨","done");
      row("장신구 1",inputLabel("trinket1")||"선택 필요",field("trinket1")?"done":"todo",true);
      row("장신구 2",field("trinket2")===field("trinket1")&&field("trinket2")?"다른 장신구 선택":inputLabel("trinket2")||"선택 필요",field("trinket2")&&field("trinket2")!==field("trinket1")?"done":"todo",true);
      row("특수효과 장비·장식","선택 사항","optional");
      label="장비 선택 위치";next="equipment";
    }else{
      heading=$("start-btn").disabled?"4. 소모품·전투조건 확인":"최적 스탯 찾기 준비 완료";
      message=$("start-btn").disabled?"미충족 필수조건을 먼저 해결하세요.":"현재 선택의 시즌 환경이 준비되었습니다. 소모품·전투조건 확인 후 최적 스탯 찾기를 누르세요.";
      if(guideSimcConnectionConfirmed())row("SimC 연결","확인·저장 완료","done",true);
      row("시즌 환경","준비됨","done",true);
      row("장신구 2개","선택됨","done");
      row("대상 수·전투 시간",field("targets")+"명 · "+field("duration")+"초","check",true);
      row("보석·영약·기름 및 기타 소모품","","check",true);
      if($("start-btn").disabled)row("계산 조건", $("optimizer-submit-note").textContent,"todo",true);
      else row("5. 최적 스탯 찾기","실행 가능","todo",true);
      label=$("start-btn").disabled?"계산 조건 보기":"계산 시작 위치";
      next=$("start-btn").disabled?"conditions":"start";
      if($("start-btn").disabled){
        if(oilTarget){
          next=oilTarget;label=oilTarget==="oil-off"?"보조무기 기름 선택":"주무기 기름 선택";
        }
      }
    }
  }
  action.disabled=false;
  heading=heading.replace(/^\d+\.\s*/,"");
  if(title.textContent!==heading)title.textContent=heading;
  if(detail.textContent!==message)detail.textContent=message;
  detail.hidden=!message;
  panel.dataset.tone=tone;
  panel.dataset.lab62ResultAttention=String(currentView==="results"&&resultAttention);
  // Self-explanatory idle views need no duplicate fixed checklist.
  // Error, preparation and active calculation guidance remains visible.
  // Lab199: hide the optimizer setup guide after the existing selected
  // environment is prepared. Presentation only, never execution admission.
  const optimizerEnvironmentPrepared=currentView==="optimizer"&&Boolean(
    state.token&&field("binary")&&field("revision")&&
    !(needsEnvironment??optimizerNeedsSeasonPreparation())&&
    !state.environmentWorkspace?.restart_required&&!state.simcPrepareActivity&&
    !state.seasonVariantActivity&&!(state.busy&&building&&!building.hidden));
  panel.dataset.quiet=String(optimizerEnvironmentPrepared||resultQuiet||Boolean(state.token&&!state.running&&!state.busy&&
    !hasError&&tone!=="error"&&
    (currentView==="home"||
      (currentView==="results"&&!$("filled-result").hidden&&!resultAttention))));
  if(designUi.ready){designSummary(needsEnvironment);designEnvironmentSummary();}
  action.dataset.next=next;
  const settingsPanel=$("view-settings");
  if(currentView==="settings"&&settingsPanel&&settingsPanel.dataset.lab119Next!==next)settingsPanel.dataset.lab119Next=next;
  action.hidden=!next;
  if(action.textContent!==label)action.textContent=label;
  // Presentation only: focus the original action, never bypass its admission/consent.
  if(["start","addon-start"].includes(next))action.disabled=Boolean(state.busy||state.running||$(next==="start"?"start-btn":"addon-a-create")?.disabled);
  if(currentView==="settings"){
    const combined=!state.busy&&!state.running&&!hasError&&!lab192SetupActive&&["simc","season"].includes(next);
    if(combined){
      action.hidden=false;
      action.textContent="원클릭 환경 준비";
      action.dataset.next="prepare-all";
      detail.textContent=message+" 기존 설치와 검증 자료를 우선 사용합니다.";
    }
    if(combined)action.disabled=!lab192CanPrepareAll();
    // For a known specific next action, keep the existing recovery/navigation button.
  }
  // Only collapse routine guidance, never active work or an actionable failure.
  const readyGuide=["start","addon-start"].includes(next)&&!state.running&&!state.busy&&!hasError&&tone!=="error";
  panel.dataset.readyCompact="false";
  const disclosure=$("design-guide-checklist");
  if(disclosure){
    const mode=readyGuide?"routine":"attention";
    if(disclosure.dataset.mode!==mode){disclosure.dataset.mode=mode;disclosure.open=!readyGuide;}
    disclosure.hidden=rows.length===0;
    const summary=disclosure.querySelector("summary");
    const summaryLabel=currentView==="results"?"상태 확인":"준비 체크리스트";
    if(summary&&summary.textContent!==summaryLabel)summary.textContent=summaryLabel;
  }
  panel.dataset.duplicateNotice=String(Boolean(!state.token&&!state.running&&!state.busy&&!next&&message&&notice?.textContent===message));
  const signature=JSON.stringify(rows);
  if(checklist.dataset.signature!==signature){
    checklist.dataset.signature=signature;
    checklist.replaceChildren(...rows.map(r=>{
      const li=document.createElement("li");
      li.className="guide-step";li.dataset.status=r.status;
      li.dataset.compact=String(r.compact);
      const mark=document.createElement("span");mark.className="guide-mark";
      const visual={done:["✓","완료"],optional:["–","선택 사항"],active:["◉","진행 중"],check:["·","확인 항목"],todo:["○","확인 필요"],observed:["✓","기록 확인"],unknown:["?","미확인"],blocked:["!","차단"]}[r.status]||["?","미확인"];
      mark.textContent=visual[0];
      mark.setAttribute("aria-hidden","true");
      const body=document.createElement("span");body.className="guide-step-body";
      const text=document.createElement("strong");text.textContent=r.name;
      body.append(text);
      if(r.value){const value=document.createElement("small");value.textContent=r.value;body.append(value);}
      const status=document.createElement("small");status.className="lab62-guide-status";status.textContent=visual[1];
      li.append(mark,body,status);return li;
    }));
  }
  if(designUi.ready)designPlaceGuide(next,hasError,tone);
}
function followUserGuide(){
  const next=$("user-guide-action").dataset.next;
  if(next==="prepare-all"){
    if(currentView!=="settings")return;
    if(lab192CanPrepareAll())lab192PrepareAll();
    return;
  }
  if(next==="prepare"){prepareEquipmentFromStep();return;}
  if(next==="results"){switchView("results");return;}
  if(next==="run-details"){const details=$("design-run-details");if(!details)return;details.open=true;const summary=details.querySelector("summary");summary?.scrollIntoView({block:"center"});summary?.focus({preventScroll:true});return;}
  if(next==="remedy"){
    if($("season-build-remedy").hidden)return;
    if(seasonBuildRemedyAction!=="diagnostic"){
      performSeasonBuildRecovery();return;
    }
    // Diagnosis is available in settings, not a mandatory developer task.
    guideSettingsIntent="season";
    switchView("settings");
    $("season-build-remedy").scrollIntoView({block:"center"});
    return;
  }
  const routes={
    simc:["settings","user-guide-action"],
    "simc-confirm":["settings","simc-connection-confirm-btn"],
    settings:["settings","season-build-running"],
    season:["settings","season-build-btn"],remedy:["settings","season-build-remedy"],
    "optimizer-entry":["optimizer","input-title"],character:["optimizer","input-title"],equipment:["optimizer","equipment-title"],
    start:["optimizer","start-btn"],"addon-start":["optimizer","addon-a-create"],conditions:["optimizer","conditions-title"],
    history:["history","design-history-search"],"history-detail":["history","design-history-detail-title"],
    "b-source":["addon-b","addon-b-wcl-scope"],"b-select":["addon-b","addon-b-selected"],"b-plan":["addon-b","addon-b-create"],"b-status":["addon-b","addon-b-status"],"b-history":["history","addon-b-history-panel"]
  };
  if(next==="notice"){const target=$("lab61-critical-alert")&&!$("lab61-critical-alert").hidden?$("lab61-alert-ack"):$("notice");target.scrollIntoView({block:"center"});target.focus?.({preventScroll:true});return;}
  if(/^craft-[01]$/.test(next)){
    const row=Array.from($("crafted-rows")?.querySelectorAll(".gear-row")||[])[Number(next.slice(-1))];
    switchView("optimizer");if(designUi.ready)designSetTask("character");
    const input=row?.querySelector('[data-field="item_id"]');
    input?.scrollIntoView?.({block:"center"});input?.focus?.({preventScroll:true});return;
  }
  if(next==="sockets"){
    switchView("optimizer");if(designUi.ready)designSetTask("enhance");
    const input=$("season-target-socket-count");
    input.scrollIntoView?.({block:"center"});input.focus?.({preventScroll:true});return;
  }
  if(next==="oil-main"||next==="oil-off"){
    switchView("optimizer");if(designUi.ready)designSetTask("enhance");
    const id="oil-preparation-"+next.slice(4),select=$(id);
    const input=document.getElementById("choice-"+id)||select;
    input.scrollIntoView?.({block:"center"});input.focus?.({preventScroll:true});return;
  }
  if(!routes[next])return;
  const [view,routeId]=routes[next];
  const id=next==="simc"&&state.busy?"simc-auto-prepare-btn":routeId;
  if(next==="simc"||next==="simc-confirm")guideSettingsIntent="simc";
  else if(view==="settings")guideSettingsIntent="season";
  switchView(view);
  if(view==="optimizer"&&designUi.ready)designSetTask(next==="conditions"?"enhance":"character");
  const target=$(id);if(!target)return;
  if(next==="b-history")target.open=true;
  target.scrollIntoView({block:"center"});
  if(["b-select","b-status"].includes(next))target.tabIndex=-1;
  target.focus?.({preventScroll:true});
}

async function withBusy(fn,context=null,{propagate=false}={}) {
  if(state.busy) return;
  // Invalidate any passive status/result GET already in flight before an
  // explicit user action. Same-session resume/cancel must not be overwritten
  // by an older snapshot just because its session ID is unchanged.
  state.pollEpoch=(state.pollEpoch||0)+1;
  state.historyEpoch++;
  state.busy=true;
  let optimizerPhase=null;
  try{
    buttonState(state.running,false);
    const result=context==="optimizer"?await fn(phase=>{optimizerPhase=phase;}):await fn();
    if(context==="environment"||context==="optimizer")
      clearUserBlocker();
    return result;
  }catch(err){
    if(context){
      const issue=describeUserBlocker(err,context,optimizerPhase);
      state.lastUserBlocker=issue;
      const copy=$("optimizer-diagnostic-copy-btn");
      if(copy){copy.hidden=context!=="optimizer";copy.textContent="최적화 오류 진단 복사";}
      if(context==="environment"){
        $("user-variant-status").textContent=issue.message;
        const detail=$("user-variant-diagnostic");
        if(detail){
          detail.hidden=false;
          $("user-variant-diagnostic-text").textContent=
            "기술 진단: "+issue.technical+" · 추가 Native 실행 증거 아님.";
        }
      }
      setNotice("차단: "+issue.message+" · "+issue.technical,true,issue.noticePresentation);
    }else if(err.message==="SESSION_NOT_FOUND")
      setNotice("현재 PC에는 해당 세션이 없습니다. 다른 컴퓨터에서 실행했다면 그 PC에서 조회해야 합니다.",true,"inline");
    else {
      // Never treat missing exact L as zero or run Native to guess it.
      const guidance={
        "SIMC_CURRENT_GAME_BUILD_MISMATCH":
          "현재 시즌과 연결된 SimC 게임 빌드가 다릅니다. SimC 자동 확보·설치를 먼저 실행하세요. 신규 환경 구축이나 DPS는 시작하지 않았습니다.",
        "V106_SPECIAL_EQUIPMENT_REQUIRES_EXACT_STATIC_CACHE":
          "선택 특수장비의 정적 캐시가 없습니다. 최신 시즌 경로에서 ‘SimC 최적화 실행’을 누르면 내부에서 정확한 L을 먼저 조회합니다.",
        "V106_STATIC_CACHE_NOT_FOUND":
          "지정한 정적 캐시 JSON 파일을 찾을 수 없습니다. 경로를 확인하세요.",
        "SPECIAL_L_REQUIRES_EXACT_NATIVE_STATIC_VARIANT":
          "정확한 L이 없어 예산 미리 확인은 차단됐습니다. 직접 캐시를 준비할 필요는 없습니다. ‘SimC 최적화 실행’을 누르면 로컬 SimC가 누락된 선택 특수장비의 정적 L을 최대 1회 조회한 뒤 DPS 계산을 진행합니다. 다른 레벨의 레코드를 대신 적용하지 않습니다.",
        "REFERENCE_FIXED_L_CONSTRAINT_UNRESOLVED":
          "선택 장비의 정확한 고정 스탯 L 하한을 확인할 수 없습니다.",
        "SPECIAL_L_DECORATED_NUMERIC_VARIANT_NOT_YET_ATTRIBUTABLE":
          "선택 특수장비의 보석·마부 옵션이 정적 스탯 L과 섞여 있어 안전하게 분리할 수 없습니다. 임의로 합산하지 않으며, 현재 이 조합은 차단합니다.",
        "SELECTED_SPECIAL_FLOOR_UNFEASIBLE":
          "선택 장비의 고정 스탯 하한 L과 입력 총량 T가 충돌합니다.",
        "SEASON_PROFILE_OIL_PHYSICAL_ITEMS_OR_HANDS_DRIFT":
          "선택한 무기 기름의 정확한 시즌 아이템·무기 적용 조건·고정 O가 현재 설치 환경과 일치하지 않습니다. 새 세션에서 기름을 해제하거나 정확한 기름이 등록된 환경을 사용하세요. 검증되지 않은 O를 0으로 처리하지 않습니다.",
        "WEB_FRESH_SELECTED_OIL_ITEM_IDS_NOT_INSTALLED":
          "선택한 물리 기름 ItemID·무기 손과 정확히 일치하는 검증된 시즌 환경이 설치되어 있지 않습니다. ‘변경한 소켓·영약·기름 구성 검증·준비’에서 해당 조합을 검증한 뒤 선택하세요.",
        "WEB_USER_VARIANT_REQUIRES_VERIFIED_SEASON_INSTALL":
          "선택한 소켓·특수보석·영약·기름 구성과 정확히 일치하는 검증 설치본이 없습니다. ‘변경한 소켓·영약·기름 구성 검증·준비’를 먼저 실행하세요. 기존 4소켓 구성의 J/F/O를 대신 적용하지 않습니다.",
        "WEB_USER_TOTAL_SOCKETS_INCLUDE_SPECIAL_INVALID":
          "전체 소켓 수는 특수보석을 포함한 4~64개입니다.",
        "WEB_USER_VARIANT_NOT_INSTALLED_OR_AMBIGUOUS":
          "현재 최적화 조건에 맞는 검증 설치본이 없거나 둘 이상입니다. 선택한 품목과 시즌·ilvl을 확인하고 해당 구성만 검증·준비하세요.",
        "WEB_PRIMARY_VERIFIED_SEASON_INSTALL_REQUIRED":
          "기본 최적화(64회)를 시작하려면 현재 게임 빌드의 G/J/F/O 검증 시즌 환경이 먼저 설치돼 있어야 합니다. ‘시즌 환경 확인·설치’를 완료한 뒤 시작하세요. ZIP에 들어 있는 과거 카탈로그는 현재 시즌 READY를 증명하지 않습니다.",
        "WEB_FRESH_FURY_DISTINCT_G_AUTO_BUDGET_SOURCE_REQUIRED":
          "분노 전사의 자동 총량은 양손 무기 2개를 반영한 별도 G 측정이 필요합니다. 환경 설정에서 현재 시즌·목표 ilvl로 ‘시즌 환경 확인·설치’를 실행하세요. 기존 일반 전문화 G나 과거 시즌 수치를 대신 적용하지 않습니다. 최종 T를 직접 입력한 경우에는 그 값이 우선하지만, 동일 시즌의 검증된 장비·J/F/O 환경은 필요합니다.",
        "SEASON_INITIAL_CORE_SIMC_BINARY_REQUIRED":
          "현재 게임 빌드·목표 ilvl에 재사용 가능한 검증 프로필이 없습니다. 새 시즌 G/F 측정에는 SimC 실행 파일 경로가 필요합니다. 설정에서 경로를 지정하고 시즌 환경을 다시 확인하세요.",
        "WEB_FRESH_EXACT_OIL_HAND_ID_SELECTION_INVALID":
          "기름 ItemID와 체크한 무기 손이 서로 다릅니다. 선택한 모든 손에 정확한 ItemID를 지정하세요.",
        "V216_REUSE_OIL_HANDS_MULTIPLE_VERIFIED_ITEMS_SELECT_ID":
          "같은 손에 서로 다른 검증 기름이 있습니다. 고급 기름 ItemID 항목에 정확한 물리 ID를 지정하세요.",
        "FIVE_TIER_LAYOUT_OUTSIDE_FOUR_ROW_CONTRACT":
          "기본 티어 4세트에 다섯 번째 티어 아이템이 추가되었습니다. 이미 포함된 티어 부위로 선택하거나 다른 특수장비 슬롯을 사용하세요.",
        "WEB_SELECTED_B8_EXACT_STATIC_VARIANTS_PENDING":
          "기름 설정과 별개로, 선택한 특수효과 장비 또는 장식의 정확한 정적 스탯 변형이 아직 확인되지 않았습니다. 이 구성은 지금 실행할 수 없습니다. 검증된 별도 장비 변형을 준비해야 하며, 일반 장비 구성으로 먼저 실행하려면 선택한 특수효과 장비·장식을 해제하세요. 미확정 스탯을 0으로 처리하지 않습니다.",
        "WEB_SELECTED_B8_PROFILE_SOURCE_PENDING":
          "기름과 무관하게 선택한 특수효과 장비·장식의 최종 SimC 프로필 원본 입력이 아직 준비되지 않았습니다. 해당 선택 구성의 프로필 생성 경로를 검증해야 합니다. 다른 장비 선택을 임의로 대입하지 않습니다.",
        "WEB_SELECTED_B8_PROFILE_OR_STATIC_VARIANTS_PENDING":
          "기름과 무관하게 선택한 특수효과 장비·장식에 대한 최종 프로필 또는 정적 스탯 근거가 부족합니다. 검증되지 않은 구성을 실행할 수 없습니다. 해당 장비를 제외한 기본 구성은 별도로 실행할 수 있습니다."
      };
      setNotice("요청 차단 또는 오류: "+(guidance[err.message]||err.message),true,
        ["WEB_USER_TOTAL_SOCKETS_INCLUDE_SPECIAL_INVALID","SELECTED_SPECIAL_FLOOR_UNFEASIBLE","WEB_FRESH_EXACT_OIL_HAND_ID_SELECTION_INVALID","FIVE_TIER_LAYOUT_OUTSIDE_FOUR_ROW_CONTRACT"].includes(err.message)?"inline":"important");
    }
    if(propagate)throw err;
  }
  finally{
    state.busy=false;buttonState(state.running,state.viewedSession?state.runResultReady:$("filled-result").hidden===false);
  }
}

 // An explicitly copied diagnosis only; never persist raw source, private paths or API credentials.
let lastSeasonDiagnosticReceipt=null;
function compactSeasonBuildReceipt(data,forUserVariant=false) {
  // Read-only, allowlisted evidence projection; not an approval or READY Gate.
  const scope=data?.web_environment_scope||{};
  const source=data?.source_compilation||{};
  const progress=data?.zero_history_build||{};
  const owner=progress.required_core_source_owner_report||
    source.required_core_source_owner_report||null;
  const cleanCode=x=>typeof x==="string"&&/^[A-Z][A-Z0-9_]{0,119}$/.test(x)?
    x:null;
  const cleanProducer=x=>typeof x==="string"&&/^v\d+(?:\/v\d+)*$/.test(x)?
    x:null;
  const codes=x=>Array.isArray(x)?x.slice(0,100).map(cleanCode)
    .filter(Boolean):null;
  const build=x=>typeof x==="string"&&/^\d+(?:\.\d+){3}$/.test(x)?x:null;
  const sha=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x)?x:null;
  const integer=x=>Number.isSafeInteger(x)&&x>=0?x:null;
  const seenBoolean=x=>typeof x==="boolean"?x:null;
  // Retain the existing per-hand numeric/mask outcome, not raw Native logs
  // or local paths. Null means the upstream stage did not report that fact.
  const oilStage=progress.automatic_O_native_measurements_unadmitted||
    source.automatic_O_native_measurements_unadmitted;
  const oilScope=oilStage?.selected_oil_scope_pending_by_hand;
  const oilEvidence=oilStage?{
    status:cleanCode(oilStage.status),
    per_item:Array.isArray(oilStage.per_item)?oilStage.per_item.slice(0,8)
      .filter(row=>["main_hand","off_hand"].includes(row?.hand)).map(row=>({
        physical_item_id:integer(row.physical_item_id),hand:row.hand,
        status:cleanCode(row.status),reason:cleanCode(row.reason),
        new_native_calls:integer(row.new_native_calls)
      })):null,
    selected_oil_scope_pending_by_hand:oilScope?
      Object.fromEntries(["main_hand","off_hand"].filter(hand=>Object.hasOwn(oilScope,hand))
        .map(hand=>[hand,cleanCode(oilScope[hand])])):null,
    // Existing progress codes contain the exact source exception after a
    // colon. Export only the known V278/V297 code, never arbitrary suffixes.
    source_errors:Array.isArray(progress.requires)?progress.requires.slice(0,100)
      .map(code=>typeof code==="string"?
        /^SELECTED_OIL_(MAIN_HAND|OFF_HAND)_SIMC_GEAR_SOURCE_PENDING:(V(?:278|297)_[A-Z0-9_]{1,100})$/.exec(code):null)
      .filter(Boolean).map(match=>({hand:match[1].toLowerCase(),reason:match[2]})):null
  }:null;
  const missingOwners=source.compiler_input_impact?.catalog_input_missing;
  const compilerMissingOwners=Array.isArray(missingOwners)?
    missingOwners.slice(0,30).map(row=>({
      input:cleanCode(row?.input),
      existing_producer:cleanProducer(row?.existing_producer)
    })).filter(row=>row.input!==null&&row.existing_producer!==null):null;
  const ready=scope.environment_ready===true&&
    scope.environment_installed===true;
  const installed=source.verified_environment_install||
    progress.versioned_environment_installed||{};
  const observed=owner?.original_source_owner_numeric_present;
  const gJFO=observed&&["G","J","F","O"].every(k=>
    typeof observed[k]==="boolean")?
    Object.fromEntries(["G","J","F","O"].map(k=>[k,observed[k]])):null;
  // A missing source_compilation in a verified-install cache hit is NOT
  // evidence of missing compiler inputs. Null means unobserved, not [].
  const stats={};
  if(ready)for(const key of ["G","J","F","B","T"]){
    stats[key]=integer(data?.[key]);
  }
  if(ready){
    stats.O=["crit_rating","haste_rating","mastery_rating",
      "versatility_rating"].every(k=>integer(data?.O?.[k])!==null)?
      Object.fromEntries(["crit_rating","haste_rating","mastery_rating",
        "versatility_rating"].map(k=>[k,data.O[k]])):null;
  }
  return JSON.stringify({
    schema:"v384_user_copied_season_build_diagnostic_v1",
    evidence_only_no_ready_authority:true,
    for_user_variant:forUserVariant===true,
    outcome:ready?"VERIFIED_ENVIRONMENT_INSTALLED":cleanCode(data?.status),
    source_outcome:cleanCode(data?.status),
    game_build:build(scope.game_build||data?.installed_source_game_build),
    target_ilevel:integer(scope.target_ilevel),
    requested_layout:forUserVariant?{
      flask_item_id:integer(scope.selected_flask_item_id),
      socket_total:integer(scope.source_target_socket_count),
      special_gem_id:integer(scope.existing_special_gem_id),
      oil_item_ids_by_hand:scope.selected_oil_item_ids_by_hand&&
        typeof scope.selected_oil_item_ids_by_hand==="object"?
        Object.fromEntries(["main_hand","off_hand"].filter(k=>
          integer(scope.selected_oil_item_ids_by_hand[k])!==null).map(k=>
            [k,integer(scope.selected_oil_item_ids_by_hand[k])])):null,
      socket_profile_spec:typeof scope.socket_profile_spec==="string"&&
        /^[a-z_]+\/[a-z_]+(?:\/[a-z_]+)?$/.test(scope.socket_profile_spec)?scope.socket_profile_spec:null,
      reference_G_track:["general","fury_dual_2h"].includes(scope.reference_G_track_requested)?
        scope.reference_G_track_requested:null
    }:null,
    source_mode:{
      auto_initial_core:seenBoolean(scope.auto_initial_core_build_requested),
      native_G:seenBoolean(scope.local_native_G_requested),
      native_F:seenBoolean(scope.auto_native_F_requested),
      native_O:seenBoolean(scope.auto_native_O_requested),
      reused_verified_install:seenBoolean(scope.reused_verified_installed_season),
      installed_layout_status:cleanCode(data?.automatic_installed_layout_resolution?.status),
      installed_layout_fallback:cleanCode(data?.automatic_installed_layout_resolution?.fallback)
    },
    season_discovery_status:cleanCode(data?.season_discovery?.status),
    season_join_status:cleanCode(data?.season_join?.status),
    source_stage_status:cleanCode(progress.source_stage_status||
      data?.source_stage?.status),
    simc_source_status:cleanCode(data?.fresh_pinned_first_party_simc_source?.status),
    simc_source_reason:cleanCode(data?.fresh_pinned_first_party_simc_source?.reason),
    simc_revision_resolution_status:cleanCode(
      data?.fresh_pinned_simc_commit_resolution?.status),
    simc_revision_resolution_reason:cleanCode(
      data?.fresh_pinned_simc_commit_resolution?.reason),
    simc_classification_status:cleanCode(data?.fresh_pinned_v211_source?.status),
    simc_classification_reason:cleanCode(data?.fresh_pinned_v211_source?.reason),
    recovery_kind:seasonBuildRecoveryPlan(data)?.kind||null,
    compiler_status:cleanCode(source.status||progress.source_compilation_status),
    compiler_missing:codes(source.missing??progress.source_compilation_missing),
    compiler_missing_existing_producers:compilerMissingOwners,
    tier_source_diagnostic:tierSourceFailureEvidence(data),
    default_G_native_skipped_missing_compiler_inputs:codes(
      progress.default_G_native_skipped_missing_compiler_inputs),
    core_numeric_owner_present:gJFO,
    core_numeric_owner_missing:codes(
      owner?.original_source_owner_missing_for_selected_request),
    oil_selection_status:cleanCode(owner?.oil_selection_status),
    oil_measurement_diagnostic:oilEvidence,
    explicit_no_oil_awaits_v222:
      typeof owner?.explicit_no_oil_awaits_v222==="boolean"?
      owner.explicit_no_oil_awaits_v222:null,
    installed_by_v212:seenBoolean(owner?.full_environment_installed_verified_by_v212),
    requires:codes(progress.requires),
    native_G_status:cleanCode(progress.native_G_status),
    // Observed component counts, not an inferred split of the total.
    // Linked gem calls are a subset of the socket/special total.
    native_call_breakdown:{
      representative_G_or_physical_baseline:integer(data?.native_G_numeric_source?.new_native_calls),
      ordinary_gem_fallback:integer(source.four_stat_simc_native_j_source_unadmitted?.new_native_calls),
      selected_socket_and_special_gem:integer(progress.selected_socket_bonus_native?.new_native_calls),
      linked_special_gem_subset:integer(progress.selected_socket_bonus_native?.linked_special_static?.new_native_calls),
      automatic_flask:integer(progress.automatic_F_native_measurements_unadmitted?.new_native_calls),
      scaled_oil:integer(progress.automatic_O_native_measurements_unadmitted?.new_native_calls),
      permanent_enchant_repair:integer(source.optional_permanent_enchant_E_native_repair?.new_native_calls),
      G_budget_owner:cleanCode(progress.native_G_source_owner_status)
    },
    ...(data?.supplemental_enchant_refresh?{supplemental_enchants:{
      status:cleanCode(data.supplemental_enchant_refresh.status),
      reason:cleanCode(data.supplemental_enchant_refresh.reason),
      registered:integer(data.supplemental_enchant_refresh.registered),
      pending_count:Array.isArray(data.supplemental_enchant_refresh.pending_ids)?
        new Set(data.supplemental_enchant_refresh.pending_ids.filter(x=>integer(x)!==null&&x>0)).size:null,
      pending_ids:Array.isArray(data.supplemental_enchant_refresh.pending_ids)?
        data.supplemental_enchant_refresh.pending_ids.filter(x=>integer(x)!==null).slice(0,100):null
    }}:{}),
    optional_maintenance:{
      permanent_enchants:cleanCode(data?.optional_permanent_enchant_refresh?.status),
      permanent_enchants_reason:cleanCode(data?.optional_permanent_enchant_refresh?.reason),
      embellishments:cleanCode(data?.optional_embellishment_refresh?.status),
      embellishments_reason:cleanCode(data?.optional_embellishment_refresh?.reason),
      embellishment_count:integer(data?.optional_embellishment_refresh?.option_count),
      consumables:cleanCode(data?.optional_consumable_refresh?.status),
      consumables_reason:cleanCode(data?.optional_consumable_refresh?.reason),
      consumable_counts:Object.fromEntries(["food","potion","augmentation"].map(k=>
        [k,integer(data?.optional_consumable_refresh?.new_counts?.[k])])),
      consumable_category_statuses:Object.fromEntries(["food","potion","augmentation"].map(k=>
        [k,cleanCode(data?.optional_consumable_refresh?.category_statuses?.[k])])),
      selected_profile_reuse:seenBoolean(scope.selected_profile_reused_without_optional_refresh)
    },
    installed_manifest_sha256:sha(installed.manifest_sha256||
      data?.installed_manifest_sha256),
    verified_budget:ready?stats:null,
    environment_ready:ready,
    new_native_calls:integer(data?.native_calls),
    note:"Null means not observed in this response; not zero, false, or failure."
  },null,2);
}
async function copyOptimizerDiagnostic(){
  const issue=state.lastUserBlocker;
  if(issue?.context!=="optimizer"||!issue.receipt)return;
  const copy=$("optimizer-diagnostic-copy-btn");
  try{
    if(!navigator.clipboard?.writeText)throw Error("CLIPBOARD_UNAVAILABLE");
    await navigator.clipboard.writeText(JSON.stringify({
      schema:"v1040_optimizer_blocker_diagnostic_v1",
      evidence_only_no_ready_authority:true,
      optimizer_blocker:issue.receipt,
      last_season_environment:lastSeasonDiagnosticReceipt===null?null:
        JSON.parse(lastSeasonDiagnosticReceipt)
    },null,2));
    if(copy)copy.textContent="최적화 오류 진단 복사 완료";
  }catch{if(copy)copy.textContent="복사 실패 · 다시 시도";}
}
async function copySeasonBuildDiagnostic() {
  if(lastSeasonDiagnosticReceipt===null)return;
  try {
    if(!navigator.clipboard?.writeText)throw Error("CLIPBOARD_UNAVAILABLE");
    const issue=state.lastUserBlocker;
    const receipt=issue?.context==="optimizer"&&issue.receipt?
      JSON.stringify({...JSON.parse(lastSeasonDiagnosticReceipt),
        optimizer_blocker:issue.receipt},null,2):lastSeasonDiagnosticReceipt;
    await navigator.clipboard.writeText(receipt);
    setNotice("시즌 진단 요약 복사 완료 · 비밀키·원본 파일 경로는 제외");
  }catch{
    setNotice("진단 복사를 지원하지 않는 브라우저입니다. localhost에서 다시 시도하세요.",true,"inline");
  }
}

// Only existing v216/v229 source evidence decides the root cause.
function tierSourceFailureEvidence(data) {
  // Every row is an existing source producer result, not a new verification.
  // PENDING is also part of legitimate *candidate success* enum names.
  // Compare explicit statuses, never guess failure from the suffix.
  const compiler=data?.source_compilation;
  if(!Array.isArray(compiler?.missing)||!compiler.missing.includes("TIER_V168"))
    return null;
  const safe=x=>typeof x==="string"&&/^[A-Z][A-Z0-9_]{0,119}$/.test(x)?x:null;
  const chain=[
    ["DB2_TIER","DB2 티어 후보 확인","fresh_tier",
      "DB2_CLASS_TIER_CANDIDATES_SEASON_PENDING"],
    ["RAID_TIER","활성 레이드와 티어 연계","fresh_tier_raid_bonus_corroboration",
      "UNIQUE_RAID_BONUS_CORRELATED_TIER_COHORT_SEASON_PENDING"],
    ["PHYSICAL_TIER","13직업 티어 장비 구성","fresh_tier_simc_candidate_bridge",
      "OBSERVED_CURRENT_RAID_CORRELATED_65_PIECE_TIER_CANDIDATE"],
    ["SIMC_TIER","SimC 세트 효과 원본 일치","fresh_tier_first_party_simc_options",
      "EXACT_13_CLASS_SIMC_SET_OPTIONS_MATCHED_SEASON_PENDING"],
    ["TIER_REUSE","검증된 티어 원본 연결","fresh_tier_selected_from_existing_evidence",
      "EXISTING_ACTIVE_RAID_SIMC_EXACT_TIER_SOURCE_REUSED"],
    ["COMPILER_TIER","대표 티어 컴파일 원본 생성","fresh_compiler_tier_source",
      "V251_DB2_SIMC_EXACT_13_CLASS_PHYSICAL_TIER_SEASON_PENDING"]
  ].map(([stage,label,key,success])=>{
    const result=data?.[key],status=safe(result?.status);
    return {stage,label,status,reason:safe(result?.reason),
      candidate_stage_complete:status===null?null:status===success};
  });
  // An unreported earlier stage cannot prove a later pending row is first.
  const first=chain.find(row=>row.candidate_stage_complete!==true)||null;
  return {first_unfinished:first,stages:chain};
}

// A dependent compiler PENDING row is not an instruction to install 8 files.
function seasonBuildRecoveryPlan(data,errorCode=null) {
  const safe=x=>typeof x==="string"&&/^[A-Z][A-Z0-9_]{0,119}$/.test(x)?x:null;
  const scope=data?.web_environment_scope||{};
  const expected=/^\d+(?:\.\d+){3}$/.test(scope.game_build||"")?
    scope.game_build:null;
  const source=data?.fresh_pinned_first_party_simc_source||{};
  const resolution=data?.fresh_pinned_simc_commit_resolution||{};
  const compiler=data?.source_compilation||{};
  const discovery=data?.season_discovery||{};
  const joined=data?.season_join||{};
  const first=source.reason||resolution.reason||
    data?.fresh_pinned_v211_source?.reason;
  const codes=[safe(errorCode),safe(source.reason),safe(resolution.reason),
    safe(data?.fresh_pinned_v211_source?.reason)].filter(Boolean);
  const mismatches=new Set([
    "V229_GENERATED_SIMC_COMPILED_BUILD_MISMATCH",
    "V229_ITEM_DATA_BUILT_FOR_DIFFERENT_GAME_BUILD"
  ]);
  if(codes.some(x=>x==="STAGE_INPUT_FINGERPRINT_MISMATCH"||
      x.startsWith("V960_ORIGINAL_SIMC_SOURCE_")||x.startsWith("V962_INTERRUPTED_SOURCE_")))return {
    kind:"source-cache",title:"저장된 시즌 원본과 현재 요청의 정합성을 확인하지 못했습니다.",
    detail:"이 오류만으로 SimC 버전이 잘못됐다고 판단할 수 없습니다. 기존 자료를 삭제하거나 재설치하지 말고 진단 영수증을 복사해 주세요. "+
      (safe(first)?"기술 진단: "+safe(first):""),
    action:"diagnostic",button:"진단 영수증 복사"
  };
  if(codes.some(x=>mismatches.has(x)))return {
    kind:"simc",title:"SimC 원본 데이터와 요청 게임 빌드 불일치",
    detail:"대상 "+(expected||"현재 KR Retail")+" 빌드에 맞지 않는 SimC 생성 원본이 발견됐습니다. "+
      "SimC Git revision과 실제 내장 데이터 빌드를 확인하세요. "+
      "GitHub 대체 Nightly는 최신/호환 버전임이 검증되지 않았습니다. "+
      "올바른 공식 실행파일·revision을 확인하고 저장한 다음 시즌 환경을 다시 구축하세요.",
    action:"simc",button:"SimC 경로·revision 확인하기"
  };
  if(codes.includes("RETAIL_VERSION_LIVE_SOURCE_UNAVAILABLE")||
     codes.some(x=>x.startsWith("RETAIL_VERSION_")))return {
    kind:"network",title:"현재 KR Retail 빌드를 공식 서버에서 확인하지 못했습니다.",
    detail:"Blizzard 공개 버전 조회가 실패했습니다. 네트워크·HTTPS 인증서를 점검하고 다시 시도하세요. "+
      "임의의 과거 빌드를 현재 빌드로 대체하지 않습니다.",
    action:"retry",button:"공식 빌드 다시 확인"
  };
  if(discovery.status==="AUTHENTICATED_SEASON_CREDENTIALS_MISSING"||
     codes.includes("MYTH_TARGET_AUTHENTICATED_SOURCE_CREDENTIALS_UNAVAILABLE")||
     (joined.status==="AUTHENTICATED_SEASON_JOIN_NOT_READY"&&
      discovery.status==="AUTHENTICATED_SEASON_CREDENTIALS_MISSING"))return {
    kind:"credentials",title:"활성 시즌·레이드 정보를 조회할 인증정보가 없습니다.",
    detail:"Blizzard 및 Warcraft Logs API 키를 Windows 보안 저장소에 저장한 뒤 재시도하세요. "+
      "저장 성공은 API 접근 권한 검증과 다르며, 최신 시즌 원본이 아직 준비되지 않았을 수도 있습니다.",
    action:"credentials",button:"API 인증정보 설정 열기"
  };
  if(source.status==="SIMC_PINNED_REVISION_NOT_AVAILABLE_PENDING"||
     resolution.status==="SIMC_SOURCE_COMMIT_NOT_YET_RESOLVABLE_PENDING"||
     codes.includes("V216_SOURCE_REVISION_HINT_INVALID"))return {
    kind:"simc",title:"SimC 원본을 고정할 Git revision이 확인되지 않았습니다.",
    detail:"실행파일 경로와 정확한 Git revision을 입력하고 ‘SimC 연결 확인·저장’을 누르세요. "+
      "저장된 revision은 자동으로 게임 빌드와 일치한다고 인증되는 값이 아닙니다.",
    action:"simc",button:"SimC 경로·revision 확인하기"
  };
  if(resolution.status==="SIMC_SOURCE_COMMIT_RESOLUTION_PENDING"||
     source.status==="SIMC_FIRST_PARTY_SOURCE_COLLECTION_PENDING"){
    const setBonusHeaderIssue=codes.includes("V229_SET_BONUS_BUILD_OR_HEADER_MISMATCH");
    return {
      kind:"simc-source",
      title:setBonusHeaderIssue?
        "SimC 세트 효과 원본의 빌드 정보를 확인하지 못했습니다.":
        "SimC 공식 원본 일부를 확인하지 못했습니다.",
      detail:(setBonusHeaderIssue?
        "세트 효과 데이터의 빌드 정보 또는 원본 헤더 검증이 중단됐습니다. "+
        "게임 빌드 불일치가 확정된 것은 아닙니다. ":
        "요청한 SimC Git revision의 공식 원본을 확인하는 중 문제가 발생했습니다. ")+
        "먼저 SimC 연결 상태와 Git revision을 확인하세요. "+
        "원본 접근이나 헤더 문제라면 올바른 버전을 설치해도 해결되지 않을 수 있습니다. "+
        "그 경우 아래 진단 영수증으로 원본 수집 단계를 확인해야 합니다."+
        (safe(first)?" · 기술 진단: "+safe(first):""),
      action:"simc",button:"SimC 연결 상태 확인하기"
    };
  }
  if(codes.includes("V216_FRESH_WAGO_SOURCE_FETCH_UNAVAILABLE")||
     codes.includes("V216_FRESH_WAGO_SOURCE_TIMEOUT"))return {
    kind:"network",title:"시즌 DB2 원본 수집 중 네트워크 오류가 발생했습니다.",
    detail:"Wago 원본 조회가 실패했습니다. 연결 상태와 응답을 확인한 뒤 재시도하세요. "+
      "이미 검증된 같은 시즌 원본은 그대로 유지됩니다.",
    action:"retry",button:"시즌 원본 다시 확인"
  };
  if(errorCode==="V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA")
    return {kind:"selection",title:"현재 시즌 환경을 자동으로 연결하지 못했습니다.",
    detail:"최적화 화면에서 사용할 영약을 선택하세요. 동일한 조건의 원본 충돌은 "+
      "내부 정합성 확인이 필요하며 임의의 값을 적용하지 않습니다.",
    action:"optimizer",button:"영약 선택 화면 열기"};
  const tierIssue=tierSourceFailureEvidence(data)?.first_unfinished;
  if(tierIssue)return {
    kind:"source",
    title:"대표 티어 원본 준비 보류 · "+tierIssue.label,
    detail:(tierIssue.status?
      "최초 미완료 단계: "+tierIssue.label+". "+
      "상태: "+tierIssue.status+(tierIssue.reason?" · 원인 코드: "+tierIssue.reason:"")+". ":
      "이 단계의 구체적인 원인은 서버 응답에 기록되지 않았습니다. ")+
      "이 때문에 G/J/F/O와 DPS 계산이 진행되지 않았습니다. 기존 자료를 유지하고 첫 원인 진단 영수증을 복사해 전달하세요. "+
      "SimC 재설치나 캐시 삭제를 먼저 할 필요는 없습니다.",
    action:"diagnostic",button:"첫 원인 진단 영수증 복사"
  };
  const absent=Array.isArray(compiler.missing)?compiler.missing:[];
  if(absent.length)return {
    kind:"source",title:"시즌 원본 입력 "+absent.length+"종이 아직 확보되지 않았습니다.",
    detail:"후속 PENDING은 연쇄 진단이며 각각의 사용자 입력 오류가 아닙니다. "+
      "현재 보고서만으로 최초 실패가 버전·권한·원본 공개 지연 중 무엇인지는 확정되지 않았습니다. "+
      "진단 영수증에서 최초 원본 상태를 확인해 주세요.",
    action:"diagnostic",button:"첫 원인 진단 영수증 복사"
  };
  if(errorCode||data)return {
    kind:"unknown",title:"환경 구축을 완료하지 못했습니다. 원인 확인이 필요합니다.",
    detail:"확인된 첫 실패 코드가 없으므로 특정 버전 변경이나 재설치를 지시하지 않습니다. "+
      "진단 영수증에 포함된 상태를 확인하고 필요한 원본만 보완해야 합니다.",
    action:"diagnostic",button:"진단 영수증 복사"
  };
  return null;
}
let seasonBuildRemedyAction="diagnostic";
function displaySeasonBuildRecovery(plan) {
  const node=$("season-build-remedy");
  node.hidden=!plan;
  seasonBuildRemedyAction=plan?.action||"diagnostic";
  if(!plan)return;
  $("season-build-remedy-title").textContent=plan.title;
  $("season-build-remedy-detail").textContent=plan.detail;
  $("season-build-remedy-action").textContent=plan.button;
}
function performSeasonBuildRecovery() {
  if(seasonBuildRemedyAction==="simc"){
    guideSettingsIntent="simc";
    switchView("settings");
    $("simc-auto-prepare-btn").focus();
  }else if(seasonBuildRemedyAction==="credentials"){
    switchView("settings");
    $("season-credentials-panel").open=true;
    $("source-credentials-status").scrollIntoView({block:"center"});
    $("source-blizzard-id").focus();
  }else if(seasonBuildRemedyAction==="optimizer"){
    switchView("optimizer");
    designSetTask("enhance");
    $("joint-flask-manual").hidden=false;
    $("season-verified-flask").focus();
  }else if(seasonBuildRemedyAction==="retry"){
    guideSettingsIntent="season";switchView("settings");
    $("season-build-btn").focus();
    // User explicitly clicks the original build button to retry; no
    // duplicate source/API/Native work is silently started by the hint.
  }else{
    switchView("settings");
    $("season-build-remedy").scrollIntoView({block:"center"});
    copySeasonBuildDiagnostic();
  }
}
function diagnoseSeasonBuildEvidence(data) {
  // UI-only, read-only classification. v212/v216 own ALL real admission.
  // A sealed DB2/WCL content-candidate join is NOT evidence that every loot
  // item belongs to this season; neither is an unknown optional WSE a global
  // blocker for an otherwise fully proven G/J/F/O installation.
  const scope=data?.web_environment_scope||{};
  const compiled=data?.source_compilation||{};
  const step=data?.zero_history_build||{};
  const join=data?.season_join?.status||"";
  const contentCandidatesJoined=
    join==="DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING";
  const sourceSealed=step.season_content_candidate_join_sealed===true;
  const mode=(scope.auto_initial_core_build_requested===true?
    "기본 자동 G/F 구축 요청":
    scope.local_native_G_requested===true||
    scope.auto_native_F_requested===true||
    scope.auto_native_O_requested===true?
    "고급 선택 Native 요청":
    "원본 확인·수집 요청");
  const missing=Array.isArray(compiled.missing)?compiled.missing:[];
  const missingOwners=Array.isArray(compiled.compiler_input_impact?.catalog_input_missing)?
    compiled.compiler_input_impact.catalog_input_missing:[];
  const rawProducer=missingOwners.find(row=>row?.input===missing[0])?.existing_producer;
  const firstProducer=typeof rawProducer==="string"&&/^v\d+(?:\/v\d+)*$/.test(rawProducer)?
    rawProducer:null;
  const requires=Array.isArray(step.requires)?
    step.requires.filter(v=>!(sourceSealed&&v==="SOURCE_SEASON_JOIN_PENDING")):[];
  const sourceNames={
    TIER_V168:"대표 티어 원본",
    V189:"SimC 소모품 효과 원본",
    V190:"소모품 ItemID·효과 관계",
    GENERATED_PERMANENT:"영구 마부 원본",
    GENERATED_TEMPORARY:"기름 등 기존 SimC 임시 마부 분류 원본",
    GENERATED_GEM:"보석 원본",
    SIMC_V211_SIX_SOURCE_FILES_AND_MANIFEST:"SimC 효과 분류 원본 파일·SHA 묶음",
    PINNED_SIMC_REVISION:"원본 SimC Git revision",
    GEAR_V167:"대표 일반 장비 목록 원본"
  };
  const firstMissing=(missing.length?
    "원본 컴파일에 필요한 파일 "+missing.length+"종 미확정"+
      " · 우선 확인: "+(sourceNames[missing[0]]||String(missing[0])):
    requires.length?"후속 검증: "+String(requires[0]):
    "필수 원본의 상세 미완료 항목 미보고");
  const owners=step.required_core_source_owner_report;
  const observedOwners=owners?.original_source_owner_numeric_present;
  const coreOwnerSummary=observedOwners&&
      ["G","J","F","O"].every(key=>typeof observedOwners[key]==="boolean")?
    ["G","J","F","O"].map(key=>
      key+"="+(observedOwners[key]?"원본 확인":
        key==="O"&&owners.explicit_no_oil_awaits_v222?
          "기름 미사용·v222 확정 전":"증거 대기")).join(" / "):null;
  return {mode,contentCandidatesJoined,sourceSealed,
          firstMissing,coreOwnerSummary,
          compilerMissingCount:missing.length,
          requiredMissingCount:requires.length,
          isEnvironmentReady:scope.environment_ready===true&&
                             scope.environment_installed===true};
}
// v668: plain text-only results. Visual emphasis must never increase
// the proof level: saved != verified-now, source-only != installed READY.
function renderSettingsStatusFacts(id,stateLabel,headline,items=[],footnote="",technicalLabels=[]){
  if(typeof document==="undefined"||
     typeof document.getElementById!=="function"||
     typeof document.createElement!=="function")return;
  const root=document.getElementById(id);
  if(!root)return;
  const state=["ok","pending","error","neutral"].includes(stateLabel)?
    stateLabel:"neutral";
  const head=document.createElement("p");
  head.className="settings-status-head";
  head.textContent=String(headline).slice(0,175);
  const grid=document.createElement("div");
  grid.className="settings-status-rows";
  const technical=technicalLabels.length?document.createElement("div"):null;if(technical)technical.className="settings-status-rows";
  for(const fact of items.slice(0,6)){
    if(!fact||typeof fact.label!=="string")continue;
    const item=document.createElement("div");
    item.className="settings-status-pair";
    const label=document.createElement("span");
    label.className="settings-status-label";
    label.textContent=fact.label.slice(0,65);
    const value=document.createElement("strong");
    value.className="settings-status-value";
    value.textContent=String(fact.value??"확인 전").slice(0,145);
    if(["ok","pending","error"].includes(fact.tone))
      value.dataset.state=fact.tone;
    item.append(label,value);
    (technicalLabels.includes(fact.label)?technical:grid).append(item);
  }
  const children=[head,grid];
  if(technical?.childElementCount){
    const detail=document.createElement("details"),summary=document.createElement("summary");
    detail.className="fold lab119-budget-details";summary.textContent="환경 예산 세부 정보";
    detail.open=Boolean(root.querySelector(".lab119-budget-details")?.open);detail.append(summary,technical);children.push(detail);
  }
  if(footnote){
    const note=document.createElement("p");
    note.className="settings-status-footnote";
    note.textContent=String(footnote).slice(0,340);
    children.push(note);
  }
  root.dataset.state=state;
  root.replaceChildren(...children);
  root.hidden=false;
  if(id==="season-environment-status-facts"||id==="simc-auto-prepare-facts"||id==="simc-connection-status-facts")designEnvironmentSummary();
}
function displaySeasonEnvironmentFacts(data,forUserVariant=false){
  const facts=$("season-environment-status-facts");
  if(facts)facts.dataset.designReceiptScope=forUserVariant?"선택 구성":"시즌 공통";
  const scope=data?.web_environment_scope||{};
  const ready=scope.environment_ready===true&&
              scope.environment_installed===true;
  const build=typeof scope.game_build==="string"&&
    /^\d+(?:\.\d+){3}$/.test(scope.game_build)?
    scope.game_build:"원본 확인 대기";
  const level=Number.isSafeInteger(scope.target_ilevel)?
    String(scope.target_ilevel):"확인 대기";
  // The verified budget contract carries O as a four-rating vector,
  // including an explicit all-zero vector for no oil.
  const oilKeys=["crit_rating","haste_rating","mastery_rating","versatility_rating"];
  const oil=data?.O;
  const rating=value=>Number.isSafeInteger(value)&&value>=0;
  const oilTotal=oilKeys.every(k=>rating(oil?.[k]))?
    oilKeys.reduce((sum,k)=>sum+oil[k],0):null;
  const numeric=ready&&["G","J","F","T"].every(k=>rating(data?.[k]))&&rating(oilTotal);
  const items=[
    {label:"게임 빌드",value:build},
    {label:"환경 기준 아이템레벨",value:level},
    {label:"G/J/F/O 예산",value:numeric?
      "G "+data.G+" · J "+data.J+" · F "+data.F+" · O "+oilTotal:
      "정식 확인 대기",tone:numeric?"ok":"pending"},
    {label:"환경 기준 스탯 총량 T",value:numeric?
      data.T.toLocaleString("ko-KR")+" rating":"정식 확인 대기",
      tone:numeric?"ok":"pending"}
  ];
  const reused=ready&&data?.status==="VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED";
  renderSettingsStatusFacts("season-environment-status-facts",
    ready?"ok":"pending",
    ready?(reused?"기존 계산 환경 재사용":"시즌 계산 환경 검증·설치 완료"):
          "시즌 계산 환경 설치 보류",
    items,ready?
    "새 계산의 장비·소모품은 실행 전에 확인합니다.":
    "환경 준비가 끝나지 않았습니다. 아래 해결 안내를 확인하세요.",["G/J/F/O 예산","환경 기준 스탯 총량 T"]);
}
function displaySeasonEnvironmentAttempt(state,headline,build,level,reason=""){
  const facts=$("season-environment-status-facts");
  if(facts)facts.dataset.designReceiptScope="환경 요청";
  renderSettingsStatusFacts("season-environment-status-facts",state,headline,[
    {label:"요청한 게임 빌드",value:
      typeof build==="string"&&/^\d+(?:\.\d+){3}$/.test(build)?build:"확인 필요"},
    {label:"목표 아이템레벨",value:Number.isSafeInteger(level)?
      String(level):"확인 필요"},
    {label:"이번 요청 상태",value:state==="error"?"실패 · READY 아님":
      "검증 진행 중 · READY 아님",tone:state==="error"?"error":"pending"},
    {label:"미완료 원인",value:reason||"서버 응답 확인 중",
     tone:state==="error"?"error":"pending"}
  ],state==="error"?
    "이전에 검증된 설치본은 보존되지만 이번 선택 구성의 환경 준비를 입증하지 않습니다.":
    "기존 검증 설치를 먼저 확인합니다. 이번 요청의 실제 결과가 도착하기 전에는 완료로 표시하지 않습니다.");
}

function showSeasonEnvironmentBuild(data,forUserVariant=false) {
  const scope=data?.web_environment_scope||{};
  const step=data?.zero_history_build||{};
  const source=data?.source_compilation||{};
  const diagnosed=diagnoseSeasonBuildEvidence(data);
  const needs=[...(Array.isArray(step.requires)?
    step.requires.filter(v=>!(diagnosed.sourceSealed&&
                            v==="SOURCE_SEASON_JOIN_PENDING")):[]),
    ...(Array.isArray(source.missing)?source.missing.map(x=>"SOURCE_COMPILER:"+x):[]),
    ...(Array.isArray(source.selected_J_F_source_owner_numeric_unadmitted?.missing)?
      source.selected_J_F_source_owner_numeric_unadmitted.missing.map(x=>"J/F 원본: "+x):[]),
    ...(Array.isArray(source.selected_J_F_source_owner_quality_unadmitted?.missing)?
      source.selected_J_F_source_owner_quality_unadmitted.missing.map(x=>"J/F 품질: "+x):[])];
  const ready=scope.environment_ready===true&&scope.environment_installed===true;
  displaySeasonEnvironmentFacts(data,forUserVariant);
  $("optimizer-environment-state").textContent=ready?
    "시즌 자료 준비됨 · 선택한 조건에 따라 추가 확인이 필요할 수 있습니다":
    "시즌 자료 준비 필요 · 설정에서 문제를 확인하세요";
  // Only a user-specific installed v212 READY report can show this T.
  // Source-only numeric previews or unadmitted candidate joins are not budgets.
  if(ready&&forUserVariant&&!$("manual-t-mode").checked&&
     Number.isSafeInteger(Number(data?.T))&&Number(data.T)>0){
    designBudgetTotal(number(Number(data.T))+" rating · 개인 구성 검증");
    $("budget-preview-note").textContent=
      "같은 시즌 원본에서 검증한 G/J/F/O · B/T입니다. 구성 변경 후에는 다시 확인해야 합니다.";
  }
  // v347: public Wago DB2 + pinned SimC source may be sealed, but without
  // independently verified season/raid membership cannot approve G/J/F/O.
  // Explain a real PENDING result without asking users for developer keys.
  const missingSeasonScope=!ready&&
    data?.season_discovery?.status==="AUTHENTICATED_SEASON_CREDENTIALS_MISSING"&&
    data?.season_join?.status==="AUTHENTICATED_SEASON_JOIN_NOT_READY";
  const unique=[...new Set([...needs,...(missingSeasonScope?[
    "현재 시즌·레이드 범위를 검증할 공인 원본이 부족합니다. 개발자용 비밀키를 입력하는 대신 검증된 시즌 자료 업데이트가 필요합니다. 환경 READY 전에는 기본 계산을 시작할 수 없습니다."
  ]:[])])];
  const node=$("season-build-stage");
  const headline=$("season-build-summary");
  const technicalPanel=$("season-build-technical-panel");
  const technical=$("season-build-technical");
  technical.textContent="";technicalPanel.hidden=true;
  const discovery=data?.season_discovery?.status||"원본 단계 미보고";
  const joined=data?.season_join?.status||"원본 단계 미보고";
  const wago=step.source_stage_status||data?.source_stage?.status||"원본 단계 미보고";
  if(ready) {
    headline.textContent="시즌 G/J/F/O 검증 환경 설치 완료 · 새 최적화 실행 프로필은 해당 소켓 구성과 일치해야 합니다.";
  } else if(joined==="AUTHENTICATED_SEASON_JOIN_NOT_READY"){
    headline.textContent="설치 보류 · 활성 시즌·레이드 연결이 아직 확인되지 않았습니다. 인증정보가 저장됐는지만으로는 확인 완료가 아닙니다. "+
      "원본 수집 상태: "+wago+" · Blizzard/WCL 단계: "+discovery+". "+
      "아래 1차 미완료 원인 때문에 후속 티어·장비·G/J/F/O 조건이 함께 보류될 수 있습니다.";
  } else if(joined==="DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING"){
    headline.textContent="시즌 콘텐츠 후보 결합 완료 · 일부 개별 아이템 조건은 미해석 상태입니다. "+
      "미선택 후보의 미해석은 그 자체로 환경 전체의 설치 차단 근거가 아닙니다. "+
      diagnosed.mode+" · "+diagnosed.firstMissing+
      " · 실제 설치는 선택된 필수 G/J/F/O·티어 증거로 판정합니다.";
  } else if(joined==="LIVE_SEASON_SCOPE_AMBIGUOUS_PENDING"){
    headline.textContent="설치 보류 · 원본은 조회했지만 활성 시즌 범위를 하나로 확정할 수 없습니다. "+
      "Blizzard/WCL 단계: "+discovery+" · Wago DB2 단계: "+wago+".";
  } else {
    headline.textContent="설치 보류 · 시즌 원본과 예산의 필수 검증이 남았습니다. "+
      "Blizzard/WCL 단계: "+discovery+" · 시즌 연결: "+joined+
      " · Wago DB2 단계: "+wago+".";
  }
  if(!ready&&diagnosed.compilerMissingCount>0)
    headline.textContent+=" 미완료 코드는 연쇄 진단이며, 사용자에게 각각 입력을 요구하는 항목이 아닙니다. 현재 게임 빌드의 원본·SimC 출처 검증이 먼저 필요합니다.";
  displaySeasonBuildRecovery(ready?null:seasonBuildRecoveryPlan(data));
  if(data?.status==="VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED"&&ready){
    node.textContent="기존 검증 시즌 환경 재사용 완료 · 저장된 원본 빌드 "+
      data.installed_source_game_build+
      (data.official_F_physical_source?.physical_item_id?
        " · F 영약 ItemID "+data.official_F_physical_source.physical_item_id+
        " (원본 SimC Native 확인)":"")+
      " · G="+data.G+" J="+data.J+" F="+data.F+
      (data.selected_oil_item_ids_by_hand&&
        Object.keys(data.selected_oil_item_ids_by_hand).length?
        " · 확인된 기름 "+Object.entries(data.selected_oil_item_ids_by_hand)
          .map(([hand,id])=>hand+" #"+id).join(", "):"")+
      " / B="+data.B+" T="+data.T+
      " · 신규 수집/Native 0회 · 최신 서버 시즌 재인증 없음"+
      " · SimC DPS 캐시는 사용한 실행 바이너리별 분리";
    const details=$("season-build-pending");
    $("season-build-missing").replaceChildren();
    details.hidden=true;
    return;
  }
  const numeric=step.selected_auto_v222_numeric_preview_unadmitted?.calculation;
  const autoFO=source.automatic_F_O_measurement_candidates_unadmitted;
  const measuredF=source.automatic_F_native_measurements_unadmitted;
  const measuredO=source.automatic_O_native_measurements_unadmitted;
  const autoFlask=source.auto_observed_flask_budget_preview_unadmitted;
  const sourceDefaultF=source.automatic_default_F_source_selection_unadmitted;
  const originalVerifiedF=source.original_J_F_verified_components_not_full_environment?.F;
  node.textContent=(ready?"시즌 환경 설치 완료":"원본 수집·검증 진행 결과 (설치 미완료)")+
    " · 요청 빌드 "+(scope.game_build||"–")+
    (scope.selected_flask_item_id?" · 지정 F ItemID "+scope.selected_flask_item_id:"")+
    (scope.selected_oil_item_ids_by_hand&&
      Object.keys(scope.selected_oil_item_ids_by_hand).length?
      " · 선택 기름 "+Object.entries(scope.selected_oil_item_ids_by_hand)
        .map(([hand,id])=>hand+" #"+id).join(", "):"")+
    (scope.source_target_socket_count?" · "+(forUserVariant?"개별 선택":"시즌 내부 대표")+" 소켓 "+scope.source_target_socket_count+"개 (SimC 적용 미검증)":"")+
    (scope.game_build_source==="BLIZZARD_PUBLIC_RETAIL_KR"?" (Retail 자동)":"")+
    " · 원본 "+(step.source_stage_status||data?.source_stage?.status||"미확정")+
    " · 컴파일 "+(source.status||step.source_compilation_status||"대기")+
    " · G 관측 "+(step.native_G_status||"대기")+
    (autoFO?.source_only===true&&autoFO.candidate_count>0?
      " · F/O 자동 발견 "+autoFO.candidate_count+"건(측정 후보·미승인)":"")+
    (measuredF?.status==="AUTO_F_NATIVE_MEASURED_SOURCE_ONLY"?
      " · F Native "+measuredF.attempted+"/"+measuredF.total_source_candidates+
      "건(미승인)":"")+
    (measuredO?.status==="AUTO_O_NATIVE_MEASURED_SOURCE_ONLY"?
      " · O Native "+measuredO.attempted+"/"+measuredO.total_source_candidates+
      "건(손별 측정 후보·미승인)":"")+
    (sourceDefaultF?.status==="AUTO_DEFAULT_F_SOURCE_ITEM_SELECTED_UNADMITTED"?
        " · 대표 F ItemID "+sourceDefaultF.selected_physical_items_unadmitted.flask_item_id+
        " (시즌 원본 최고품질 후보·최적 영약 추천 아님)":"")+
    (originalVerifiedF?.source_verification==="EXACT_NATIVE"?
        " · F 원본 실측 "+originalVerifiedF.rating+" (환경 정식 등록 전)":"")+
    (scope.four_stat_ordinary_default_requested===true?
        " · 일반보석 4종 기본 배치 요청(특수효과 SimC 담당)":
      scope.four_stat_ordinary_source_requested===true?
        " · 일반보석 4종 시즌 원본 수집 요청(J 승인·배치 별도)":"")+
    (diagnosed.coreOwnerSummary?
      " · 필수 G/J/F/O 원본 "+diagnosed.coreOwnerSummary:"")+
    " · 실행 경로 "+diagnosed.mode+
    " · 신규 Native "+(Number(data?.native_calls)||0)+"회"+
    (autoFlask?.status==="ONE_OBSERVED_FLASK_NO_OIL_NUMERIC_PREVIEW_UNADMITTED"?
      (scope.auto_select_observed_F_no_oil===true?
        " · F 관측 1가족 선택 요청·기름 미사용(실제 원본 인증 대기)":
        " · F 관측 1가족 · 기름 미적용 가정(공식 선택 아님)"):"")+
    (numeric?.numeric_preview_only===true&&numeric.environment_ready===false?
       " · 관측 수치(미승인) G="+numeric.reference_G+
       " J="+numeric.J+" F="+numeric.F+
       " O="+Object.values(numeric.fixed_O||{}).reduce((a,b)=>a+Number(b||0),0)+
       " / B="+numeric.base_B+" T="+numeric.final_T:"")+
    " · 환경 매니페스트 "+(step.versioned_environment_source_stage?.stage_status||"입력 대기")+
    " · 진단 항목 "+unique.length+"개(연쇄 포함) · DPS 최적화 0회"+
    (scope.user_character_or_trinkets_required===false?" · 사용자 장비 입력 없음":"")+
    (missingSeasonScope?" · 현재 시즌·레이드 범위 미검증(환경 설치 보류)":"");
  // Preserve full source/Native diagnostics for troubleshooting, without
  // treating dependent PENDING rows as separate user-facing failures.
  technical.textContent=node.textContent;
  technicalPanel.hidden=false;
  node.textContent=ready?
    "시즌 G/J/F/O 검증 환경 설치 완료 · 새 세션의 소켓·영약·기름 구성은 별도로 확인합니다.":
    joined==="DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING"?
    "시즌 콘텐츠 후보 결합 완료 · "+diagnosed.mode+
    " · "+diagnosed.firstMissing:
    "시즌 환경 설치 보류 · "+diagnosed.mode+
    " · "+diagnosed.firstMissing;
  const details=$("season-build-pending"),list=$("season-build-missing");
  list.replaceChildren();
  for(const missing of unique){
    const item=document.createElement("li");
    item.textContent=String(missing);
    list.appendChild(item);
  }
  details.hidden=unique.length===0;
}
const sourceCredentialFields=[
  ["source-blizzard-id","blizzard_client_id"],
  ["source-blizzard-secret","blizzard_client_secret"],
  ["source-wcl-id","wcl_client_id"],
  ["source-wcl-secret","wcl_client_secret"]
];
async function refreshSourceCredentialStatus() {
  const status=await api("/api/v1/source-credentials/status");
  $("source-credentials-status").textContent=(
    !status.supported?"Windows 자격 증명 관리자 전용 기능입니다.":
    status.configured?"Blizzard·WCL API 인증정보 저장됨 · 실제 API 인증과 최신 시즌 접근 권한은 아직 별도 확인이 필요합니다.":
    "저장된 API 인증정보가 없습니다. 새 시즌 갱신에 인증이 필요할 경우 등록하세요.");
  $("source-credentials-save-btn").disabled=!status.supported||!state.token;
  $("source-credentials-clear-btn").disabled=!status.supported||!status.configured||!state.token;
}
async function saveSourceCredentials() {
  const status=$("source-credentials-status");
  const payload={};
  for(const [id,key] of sourceCredentialFields){
    payload[key]=$(id).value;
    if(!payload[key]||payload[key].trim()!==payload[key])
      throw Error("네 개의 API 인증정보를 모두 정확히 입력해야 합니다.");
  }
  if(!window.confirm("이 Windows 계정의 자격 증명 관리자에 API 인증정보를 저장할까요? 외부 서버로 키를 전송하지 않습니다."))return;
  status.textContent="Windows 자격 증명 관리자에 API 키 저장 중…";
  try {
    await api("/api/v1/source-credentials/save",{method:"POST",payload});
    // A successful write is not a provider authentication test.
    await refreshSourceCredentialStatus();
    for(const [id] of sourceCredentialFields)$(id).value="";
    setNotice("API 키 저장 확인 완료 · 실제 제공자 인증은 시즌 원본 수집 시 검증됩니다.");
  }catch(err){
    status.textContent="API 키 저장 실패 ("+err.message+"). 값을 확인하고 다시 저장하세요.";
    throw err;
  }finally {
    for(const key of Object.keys(payload))payload[key]="";
  }
}
async function clearSourceCredentials() {
  if(!window.confirm("이 Windows 계정에 저장된 두 API 인증정보를 삭제할까요? 기존 시즌 데이터·세션은 보존됩니다."))return;
  await api("/api/v1/source-credentials/clear",{method:"POST",payload:{}});
  for(const [id] of sourceCredentialFields)$(id).value="";
  setNotice("API 인증정보 삭제 완료 · 저장된 시즌 결과는 변경하지 않았습니다.");
  await refreshSourceCredentialStatus();
}
// One local input rule for the guide, selected preparation and request.
function selectedSocketInputIssue(){
  const raw=field("season-target-socket-count"),total=Number(raw);
  const gem=field("season-existing-special-gem-id");
  if(gem&&(!/^[1-9][0-9]*$/.test(gem)||!Number.isSafeInteger(Number(gem))||Number(gem)>999999999))
    return {code:"USER_SPECIAL_GEM_ID_INVALID",field:"season-existing-special-gem-id",
      message:"특수보석 ItemID는 올바른 양의 정수여야 합니다."};
  if(!/^[0-9]+$/.test(raw)||!Number.isSafeInteger(total)||total<4||total>64)
    return {code:"USER_SOCKET_TOTAL_INVALID",field:"season-target-socket-count",
      message:"전체 소켓 수는 4~64개여야 합니다."};
  return null;
}
function requireSelectedSocketInput(){
  const issue=selectedSocketInputIssue();
  if(issue)throw Object.assign(Error(issue.message),{
    localInputCode:issue.code,localInputField:issue.field});
}
function updateSeasonSocketBreakdown() {
  const total=Number(field("season-target-socket-count"));
  const special=field("season-existing-special-gem-id")!==""?1:0;
  const issue=selectedSocketInputIssue(),note=$("season-socket-breakdown");
  note.textContent=issue?issue.message:
      "일반보석 "+(total-special)+"개 + 특수보석 "+special+
      "개 = 전체 소켓 "+total+"개 · 변경 시 새 구성 재검증 필요";
  // R5 keeps ordinary explanatory text hidden; actual invalid input is visible.
  note.hidden=!issue;
  for(const [id,owner] of [["season-target-socket-count","season-target-socket-count"],
    ["season-verified-special-gem","season-existing-special-gem-id"]]){
    const e=$(id);
    e.setAttribute("aria-invalid",String(issue?.field===owner));
    if(issue?.field===owner)e.setAttribute("aria-describedby","season-socket-breakdown");
    else e.removeAttribute("aria-describedby");
  }
  return issue;
}
const optimizerStartLabels={
  OPTIMIZER_INPUT:"선택 입력 및 설치 환경 확인",
  OPTIMIZER_STATIC:"선택 장비의 정확한 정적 rating 확인 · 캐시 우선 재사용",
  OPTIMIZER_PROFILE:"최종 대표 프로필 및 CHMV 예산 구성·검증",
  OPTIMIZER_SESSION:"실행 세션 및 저장 조건 확인",
  OPTIMIZER_LAUNCH:"SimC 후보 평가 작업자 시작"
};
const optimizerLocalStartLabels={
  ENVIRONMENT:"현재 선택 및 기존 시즌 환경 확인",
  OPTIONS:"선택 장비·마부·소모품 연결 확인",
  CONFIRM:"최종 계산 조건 확인"
};
function optimizerStartActivityText(activity){
  return Math.floor((Date.now()-activity.started)/1000)+"초 경과 · "+
    (optimizerStartLabels[activity.phase]||optimizerLocalStartLabels[activity.phase]||
      "서버 준비 상태 확인 중");
}
function beginOptimizerStartActivity(deferServer=false){
  const progressId=window.crypto?.getRandomValues?
    Array.from(window.crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,"0")).join(""):null;
  const activity={started:Date.now(),phase:deferServer?"ENVIRONMENT":null};
  state.optimizerStartActivity=activity;
  let stopped=false,inFlight=false,tracking=!deferServer,nextPoll=activity.started+1000;
  let lastMessage=null;
  const render=()=>{
    if(stopped)return;
    const building=$("season-build-running");
    if(building&&!building.hidden&&$("season-build-elapsed").textContent){
      updateUserGuide();return; // the existing real season progress owns this phase
    }
    const message="최적화 실행 준비 중 · "+optimizerStartActivityText(activity);
    if(message!==lastMessage){
      lastMessage=message;setNotice(message);
    }else updateUserGuide();
  };
  const tick=()=>{
    render();
    if(!tracking||!progressId||stopped||inFlight||Date.now()<nextPoll)return;
    nextPoll=Date.now()+2000;inFlight=true;
    api("/api/v1/environment/season-build-progress?request_id="+progressId)
      .then(data=>{
        if(stopped)return;
        activity.phase=Object.hasOwn(optimizerStartLabels,data?.phase)?data.phase:null;
        render();
      }).catch(()=>{if(!stopped){activity.phase=null;render();}})
      .finally(()=>{inFlight=false;});
  };
  tick();
  const timer=window.setInterval(tick,1000);
  const stop=()=>{
    if(stopped)return;
    stopped=true;window.clearInterval(timer);
    if(state.optimizerStartActivity===activity)state.optimizerStartActivity=null;
    if(lastMessage!==null&&$("notice").textContent===lastMessage)
      setNotice("최적화 준비 요청 종료 · 계산 상태를 확인합니다.");
    else updateUserGuide();
  };
  stop.phase=phase=>{
    if(stopped||tracking||!Object.hasOwn(optimizerLocalStartLabels,phase))return;
    activity.phase=phase;render();
  };
  stop.startServer=()=>{
    if(stopped||tracking)return;
    tracking=true;activity.phase=null;nextPoll=Date.now()+1000;render();
  };
  stop.progressId=progressId;
  return stop;
}
function seasonBuildPhaseLabels(){
  return {
    CHECK_MYTH_TARGET:"현재 게임 빌드·목표 ilvl 원본 확인",
    CHECK_REQUEST:"요청 조건 확인",
    CHECK_BUILD:"현재 게임 빌드 확인",
    CHECK_EXISTING:"기존 시즌 환경 확인",
    WAIT_SOURCE_LOCK:"다른 시즌 데이터 작업 종료 대기",
    UPDATE_EXISTING_OPTIONS:"기존 환경의 선택 장비·마부 확인",
    BUILD_ENVIRONMENT:"시즌 환경 구축 준비",
    DISCOVER_SEASON:"Blizzard·WCL 시즌 및 레이드 정보 확인",
    WAGO_SOURCE:"Wago 장비·아이템·던전 DB2 원본 확인 및 수집",
    JOIN_SEASON_SOURCE:"시즌 원본과 레이드·던전 정보 대조",
    TIER_SOURCE:"티어 세트 및 시즌 장비 확인",
    SIMC_SOURCE:"현재 빌드의 SimC 데이터 원본 확인",
    CONSUMABLE_SOURCE:"음식·물약·영약·기름 원본 대조",
    ENCHANT_EMBELLISHMENT_SOURCE:"영구 마부·장식·적용 조건 확인",
    REPRESENTATIVE_GEAR:"대표 장비·무기 및 SimC 프로필 구성",
    VERIFY_G:"대표 장비 CHMV 예산 G 확인",
    COMPILE_ENVIRONMENT:"장비·효과·SimC 입력 원본 통합",
    REGISTER_CONSUMABLES:"음식·물약·영약 선택지 및 품질 확인",
    VERIFY_J:"보석 품질·소켓·예산 J 확인",
    VERIFY_F_O:"영약·무기 기름 예산 확인",
    RECONCILE_BUDGET:"G/J/F/O 및 최종 CHMV 예산 대조",
    LOCALIZE_ENVIRONMENT:"공식 한국어 명칭·상세정보 갱신",
    FINALIZE_ENVIRONMENT:"환경 결과 및 사용자 목록 정리"
  };
}
function safeSeasonRequestObservation(raw){
  if(!raw||typeof raw!=="object")return null;
  const labels=seasonBuildPhaseLabels();
  const phase=Object.hasOwn(labels,raw.last_phase)&&raw.last_phase!=="CHECK_MYTH_TARGET"?raw.last_phase:null;
  const evidence={};
  for(const key of ["CHECK_BUILD","CHECK_EXISTING","WAGO_SOURCE","VERIFY_G","RECONCILE_BUDGET"]){
    const status=raw.evidence?.[key];
    if(["VERIFIED","REUSED","OBSERVED","PENDING"].includes(status))evidence[key]=status;
  }
  return {last_phase:phase,evidence};
}
function seasonBuildFailureRecovery(err){
  const code=err.message;
  if(code==="SIMC_CURRENT_GAME_BUILD_MISMATCH")return {
    kind:"simc",title:"현재 게임과 연결된 SimC 빌드 불일치",
    detail:"현재 게임 "+(err.current_game_build||"미확인")+" / SimC "+(err.observed_simc_build||"미확인")+
      ". SimC 자동 확보·설치에서 호환 소스 또는 실행파일을 확인하세요. 기존 환경과 계산 기록은 삭제하지 마세요.",
    action:"simc",button:"SimC 자동 확보 위치 보기"
  };
  const known=seasonBuildRecoveryPlan(null,code);
  if(known&&["network","source-cache","simc","simc-source","credentials"].includes(known.kind))return known;
  const compilerLabels={SOURCE_COMPILER:"장비·원본 컴파일",DEFAULT_CONSUMABLES:"기본 소모품 확인",
    SOCKET_SOURCE:"소켓 원본 연결",GEM_SOURCE:"보석 원본 및 수치",
    SOURCE_PREFLIGHT:"시즌 환경 사전 검증",PREFLIGHT_RESULT:"사전 검증 결과 처리"};
  const compiler=Object.hasOwn(compilerLabels,err.safeCompilerPhase)?compilerLabels[err.safeCompilerPhase]:null;
  const phase=err.seasonRequestObservation?.last_phase;
  const labels=seasonBuildPhaseLabels();
  const last=Object.hasOwn(labels,phase)?labels[phase]:null;
  return {kind:"diagnostic",title:"시즌 환경 요청이 실패했습니다.",
    detail:(compiler?"확인된 원본 처리 실패 단계: "+compiler+". ":
      last?"마지막으로 보고된 처리 단계: "+last+". 세부 실패 원인은 별도 확인이 필요합니다. ":
      "서버의 처리 단계는 확인되지 않았습니다. ")+
      "기존 자료를 삭제하지 말고 진단 영수증을 확인하세요.",
    action:"diagnostic",button:"진단 영수증 복사"};
}
function beginSeasonBuildActivity(initialPhase=null,selectedVariant=false) {
  state.seasonVariantActivity=selectedVariant===true;
  const section=$("season-build-running");
  const elapsed=$("season-build-elapsed");
  const started=Date.now();
  // Older browsers/clients retain the ordinary elapsed-only display.
  const progressId=window.crypto?.getRandomValues?
    Array.from(window.crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,"0")).join(""):null;
  const labels=seasonBuildPhaseLabels();
  // These stages belong to awaited client-side work after the season POST.
  // They are not server progress phases and carry no completion percentage.
  const localLabels={
    CONNECT_OPTIONS:"검증된 장비·강화 선택 목록 연결",
    GAME_TERMS:"공식 한국어 게임 용어 확인",
    DISPLAY_ASSETS:"사용자용 표시 자료 확인·구축"
  };
  let phase=initialPhase,tracking=!initialPhase,stopped=false,inFlight=false,nextPoll=started+3000;
  let evidence={},lastChecklistKey=null,enchantSummary=null,acceptedReportLabel=null;
  const checklist=$("season-build-checklist"),checklistPanel=$("season-build-checklist-panel");
  const checklistTitle=$("season-build-checklist-title");
  const groups=[
    ["게임 빌드 확인",["CHECK_MYTH_TARGET","CHECK_REQUEST","CHECK_BUILD"],"CHECK_BUILD"],
    ["기존 환경 확인",["CHECK_EXISTING","UPDATE_EXISTING_OPTIONS"],"CHECK_EXISTING"],
    ["시즌 원본 확보",["DISCOVER_SEASON","WAGO_SOURCE","JOIN_SEASON_SOURCE"],"WAGO_SOURCE"],
    ["장비·티어·SimC 자료",["TIER_SOURCE","SIMC_SOURCE","REPRESENTATIVE_GEAR"],"REPRESENTATIVE_GEAR"],
    ["보석·영약·기름",["CONSUMABLE_SOURCE","VERIFY_J","VERIFY_F_O"],"VERIFY_F_O"],
    ["영구 마부",["ENCHANT_EMBELLISHMENT_SOURCE"],"OPTIONAL_ENCHANTS"],
    ["장식",["ENCHANT_EMBELLISHMENT_SOURCE"],"OPTIONAL_EMBELLISHMENTS"],
    ["선택 소모품",["REGISTER_CONSUMABLES"],"OPTIONAL_CONSUMABLES"],
    ["대표 장비 스탯 확인",["VERIFY_G"],"VERIFY_G"],
    ["스탯 총량·환경 설치",["COMPILE_ENVIRONMENT","RECONCILE_BUDGET","FINALIZE_ENVIRONMENT"],"RECONCILE_BUDGET"],
    ["한국어 표시 정보",["LOCALIZE_ENVIRONMENT"],"LOCALIZE_ENVIRONMENT"]
  ];
  const statusLabels={VERIFIED:"확인 완료",REUSED:"재사용 확인",OBSERVED:"수치 관측",PENDING:"확인 보류",
    PARTIAL:"일부 확인",NOT_REQUIRED:"별도 구축 불필요",
    REGISTERED:"등록 확인",OPTIONS_REUSED:"등록 재사용",SOURCE_CHECKED:"원본 확인",
    NO_ADDITIONAL:"추가 등록 불필요",NO_REFRESH:"별도 갱신 불필요"};
  const mergeServerEvidence=data=>{
    for(const key of ["CHECK_BUILD","CHECK_EXISTING","WAGO_SOURCE","VERIFY_G","RECONCILE_BUDGET"]){
      const status=data?.[key];
      if(["VERIFIED","REUSED","OBSERVED","PENDING"].includes(status))evidence[key]=status;
    }
  };
  const renderChecklist=()=>{
    const key=JSON.stringify([phase,evidence,enchantSummary]);
    if(key===lastChecklistKey)return;
    lastChecklistKey=key;
    checklist.replaceChildren(...groups.map(([label,phases,proof])=>{
      const row=document.createElement("li"),name=document.createElement("span"),status=document.createElement("span");
      name.textContent=label;
      // The source receipt verifies Wago bytes, not all joined source facts.
      const verified=proof&&evidence[proof];
      const active=phases.includes(phase);
      status.textContent=active?"진행 중":statusLabels[verified]||"미확인";
      if(!active&&proof==="WAGO_SOURCE"&&verified==="VERIFIED")status.textContent="DB2 확보 확인";
      if(!active&&proof==="WAGO_SOURCE"&&verified==="REUSED")status.textContent="DB2 재사용";
      if(!active&&proof==="OPTIONAL_ENCHANTS"&&enchantSummary){
        status.textContent=enchantSummary.label;
        if(enchantSummary.detail)status.title=enchantSummary.detail;
      }
      row.dataset.status=active?"ACTIVE":verified||"UNKNOWN";
      row.append(name,status);return row;
    }));
  };
  section.hidden=false;checklistPanel.hidden=false;
  checklistTitle.textContent=selectedVariant?"선택한 보석·영약·기름 구성 준비 단계":"시즌 환경 준비 단계";
  const render=()=>{
    if(stopped)return;
    elapsed.textContent=Math.floor((Date.now()-started)/1000)+"초 경과 · "+
      (labels[phase]||localLabels[phase]||"서버 작업 확인 중");
    renderChecklist();
    if(typeof updateUserGuide==="function")updateUserGuide();
  };
  const redraw=()=>{
    if(stopped)return;
    render();
    if(!tracking||!progressId||inFlight||Date.now()<nextPoll)return;
    nextPoll=Date.now()+5000;inFlight=true;
    api("/api/v1/environment/season-build-progress?request_id="+progressId)
      .then(data=>{
        if(stopped||!tracking)return;
        phase=Object.hasOwn(labels,data?.phase)?data.phase:null;
        mergeServerEvidence(data?.evidence);
        render();
      }).catch(()=>{
        if(!stopped&&tracking){phase=null;render();}
      }).finally(()=>{inFlight=false;});
  };
  redraw();
  const clock=window.setInterval(redraw,1000);
  const stop=()=>{
    if(stopped)return;
    stopped=true;window.clearInterval(clock);section.hidden=true;checklistPanel.hidden=true;
    state.seasonVariantActivity=false;
    if(typeof updateUserGuide==="function")updateUserGuide();
  };
  // This summary is evidence for the last request, not current inputs
  // or an additional optimizer admission authority.
  const applyReportEvidence=report=>{
    mergeServerEvidence(report?.web_progress_evidence);
    const scope=report?.web_environment_scope||{};
    const ready=scope.environment_ready===true&&scope.environment_installed===true;
    const reused=ready&&scope.reused_verified_installed_season===true;
    const owners=report?.zero_history_build?.required_core_source_owner_report||
      report?.source_compilation?.required_core_source_owner_report;
    const numeric=owners?.original_source_owner_numeric_present;
    if(scope.schema==="v113_web_season_environment_build_scope_v1"&&
       /^\d+(?:\.\d+){3}$/.test(scope.game_build||""))evidence.CHECK_BUILD="VERIFIED";
    if(ready){
      evidence.RECONCILE_BUDGET=reused?"REUSED":"VERIFIED";
      evidence.VERIFY_G=reused?"REUSED":"VERIFIED";
      evidence.VERIFY_F_O=reused?"REUSED":"VERIFIED";
      // Installed representative source is not proof of a restored
      // exact runtime profile or all optional items.
      evidence.REPRESENTATIVE_GEAR=report.verified_v113_profile_source_restored===false?
        "PARTIAL":reused?"REUSED":"VERIFIED";
      if(reused){
        evidence.CHECK_EXISTING="REUSED";
        if(!evidence.WAGO_SOURCE)evidence.WAGO_SOURCE="NOT_REQUIRED";
      }
    }else{
      evidence.RECONCILE_BUDGET="PENDING";
      if(typeof numeric?.G==="boolean")evidence.VERIFY_G=numeric.G?"VERIFIED":
        evidence.VERIFY_G==="OBSERVED"?"OBSERVED":"PENDING";
      if(["J","F","O"].every(k=>typeof numeric?.[k]==="boolean")){
        evidence.VERIFY_F_O=["J","F","O"].every(k=>numeric[k])?"VERIFIED":
          ["J","F","O"].some(k=>numeric[k])?"PARTIAL":"PENDING";
      }
    }
    const raw=report?.source_stage?.status||report?.zero_history_build?.source_stage_status;
    if(["REUSED_VERIFIED","RECOVERED_VERIFIED"].includes(raw))evidence.WAGO_SOURCE="REUSED";
    else if(raw==="EXECUTED_AND_SEALED")evidence.WAGO_SOURCE="VERIFIED";
    if(!ready&&report?.source_compilation?.status==="FRESH_V191_V211_V213_COMPILED_UNADMITTED")
      evidence.REPRESENTATIVE_GEAR="PARTIAL";
    // Optional maintenance reports describe the observed registration,
    // not completeness of every in-game item or a new optimizer gate.
    const enchant=report?.supplemental_enchant_refresh;
    const baseEnchant=report?.optional_permanent_enchant_refresh;
    const emb=report?.optional_embellishment_refresh;
    const cons=report?.optional_consumable_refresh;
    const hasPending=x=>Array.isArray(x?.pending_ids)&&x.pending_ids.length>0;
    const enchantSuccess=["SUPPLEMENTAL_ENCHANTS_REGISTERED",
      "SUPPLEMENTAL_ENCHANTS_REUSED"].includes(enchant?.status);
    const installedBaseRegistered=ready&&Array.isArray(report?.published_verified_options)&&
      report.published_verified_options.some(row=>row?.ui_selectable===true&&
        Number.isSafeInteger(row.enchant_id)&&row.enchant_id>0);
    const baseRegistered=["PERMANENT_ENCHANT_RECOVERED_OPTIONS_REGISTERED",
      "PERMANENT_ENCHANT_RECOVERED_OPTIONS_REUSED"].includes(baseEnchant?.status);
    const basePending=["PERMANENT_ENCHANT_SOURCE_PENDING",
      "PERMANENT_ENCHANT_SOURCE_RECOVERED_POLICY_A_PENDING"].includes(baseEnchant?.status);
    const registeredCount=Number.isSafeInteger(enchant?.registered)&&enchant.registered>=0?
      enchant.registered:null;
    const pendingIds=Array.isArray(enchant?.pending_ids)?
      [...new Set(enchant.pending_ids.filter(i=>Number.isSafeInteger(i)&&i>0))]:null;
    if(enchant?.status==="SUPPLEMENTAL_ENCHANTS_PENDING"||hasPending(enchant)||basePending){
      const registered=enchantSuccess||baseRegistered||installedBaseRegistered||registeredCount>0;
      evidence.OPTIONAL_ENCHANTS=registered?"PARTIAL":"PENDING";
      const countText=pendingIds?.length?"보류 "+pendingIds.length+"종": "원본 확인 보류";
      // Count is the supplemental subset, not all registered enchants.
      const parts=[registeredCount>0?"추가 등록 "+registeredCount+"종":
        registered?"기존 등록 확인":null,countText].filter(Boolean);
      const reasons=[];
      if(basePending)reasons.push("기본 마부 원본 또는 등록 확인 보류");
      if(enchant?.status==="SUPPLEMENTAL_ENCHANTS_PENDING"||pendingIds?.length)
        reasons.push("추가 마부의 정확한 적용·품질·스탯 근거 또는 등록 확인 보류");
      if(pendingIds?.length)reasons.push("보류 마부 ID: "+pendingIds.join(", "));
      for(const reason of [enchant?.reason,baseEnchant?.reason])
        if(typeof reason==="string"&&/^[A-Z][A-Z0-9_]{0,119}$/.test(reason))reasons.push(reason);
      enchantSummary={label:parts.join(" · "),detail:reasons.join(" / ")};
    }
    else if(enchantSuccess)
      evidence.OPTIONAL_ENCHANTS=enchant.status==="SUPPLEMENTAL_ENCHANTS_REUSED"?"OPTIONS_REUSED":"REGISTERED";
    else if(baseRegistered)
      evidence.OPTIONAL_ENCHANTS=baseEnchant.status==="PERMANENT_ENCHANT_RECOVERED_OPTIONS_REUSED"?"OPTIONS_REUSED":"REGISTERED";
    else if(enchant?.status==="SUPPLEMENTAL_ENCHANTS_NOT_REQUIRED")
      evidence.OPTIONAL_ENCHANTS="NO_ADDITIONAL";
    else if(baseEnchant?.status==="PERMANENT_ENCHANT_SOURCE_ALREADY_COMPLETE")
      evidence.OPTIONAL_ENCHANTS="SOURCE_CHECKED";
    if(emb?.status==="EMBELLISHMENT_SOURCE_PENDING")evidence.OPTIONAL_EMBELLISHMENTS="PENDING";
    else if(["EMBELLISHMENT_INSTALLED_OPTIONS_REUSED","EMBELLISHMENT_ATTACHMENT_REUSED",
      "EMBELLISHMENT_ATTACHMENT_READY"].includes(emb?.status)){
      evidence.OPTIONAL_EMBELLISHMENTS=emb.option_count===0?"PENDING":
        emb.status==="EMBELLISHMENT_ATTACHMENT_READY"?"REGISTERED":"OPTIONS_REUSED";
    }
    if(cons?.status==="OPTIONAL_CONSUMABLE_REFRESH_PENDING")
      evidence.OPTIONAL_CONSUMABLES="PENDING";
    else if(["OPTIONAL_CONSUMABLE_REFRESH_READY","OPTIONAL_CONSUMABLE_REFRESH_REUSED",
      "OPTIONAL_CONSUMABLE_REFRESH_UNCHANGED"].includes(cons?.status)){
      // A sealed projection can still lack one of the ordinary DPS food or
      // potion menus. Do not equate sealing a registry with full coverage.
      const states=cons.category_statuses;
      const counts=cons.new_counts;
      const available=["food","potion"].map(k=>states?.[k]===undefined?
        (Number.isInteger(counts?.[k])?counts[k]>0:null):
        states[k]==="SOURCE_BACKED_OPTIONS_READY");
      evidence.OPTIONAL_CONSUMABLES=available.includes(false)?
        (available.includes(true)?"PARTIAL":"PENDING"):
        available.every(x=>x===null)?"SOURCE_CHECKED":
        available.includes(null)?"PARTIAL":
        cons.status==="OPTIONAL_CONSUMABLE_REFRESH_REUSED"?"OPTIONS_REUSED":"REGISTERED";
    }
    if(scope.selected_profile_reused_without_optional_refresh===true){
      for(const key of ["OPTIONAL_ENCHANTS","OPTIONAL_EMBELLISHMENTS","OPTIONAL_CONSUMABLES"])
        if(!evidence[key])evidence[key]="NO_REFRESH";
    }
    const names=report?.official_ko_localization,terms=report?.official_ko_terms;
    if(names?.status==="VERIFIED_OFFICIAL_NAMES_COMPLETE"&&terms?.status==="COMPLETE")
      evidence.LOCALIZE_ENVIRONMENT="VERIFIED";
    else if(Number(names?.verified_names)>0||["COMPLETE","PARTIAL_VERIFIED_NAMES"].includes(terms?.status))
      evidence.LOCALIZE_ENVIRONMENT="PARTIAL";
    else if(names||terms)evidence.LOCALIZE_ENVIRONMENT="PENDING";
    return (ready?"검증 설치 확인":"설치 보류")+
      (/^\d+(?:\.\d+){3}$/.test(scope.game_build||"")?" · "+scope.game_build:"")+
      (Number.isInteger(scope.target_ilevel)?" · ilvl "+scope.target_ilevel:"");
  };
  // The accepted POST receipt belongs to this request, even while the client
  // is still connecting its choices and checking optional display materials.
  // Never derive completion from local stage labels or an older receipt.
  stop.acceptReport=report=>{
    if(stopped||acceptedReportLabel!==null)return;
    tracking=false;
    acceptedReportLabel=applyReportEvidence(report);
    checklistTitle.textContent=(selectedVariant?"현재 선택 구성 요청 · ":"현재 환경 요청 · ")+
      acceptedReportLabel+" · 후속 작업 중";
    render();
  };
  stop.finish=report=>{
    stop();phase=null;
    const label=acceptedReportLabel??applyReportEvidence(report);
    checklistTitle.textContent=(selectedVariant?"마지막 선택 구성 요청 · ":"마지막 환경 요청 · ")+label;
    checklistPanel.hidden=false;renderChecklist();
  };
  stop.fail=()=>{
    stop();phase=null;
    checklistTitle.textContent=acceptedReportLabel===null?"마지막 환경 요청 실패 · 관측된 단계만 표시":
      "마지막 환경 요청 · "+acceptedReportLabel+" · 후속 작업 실패";
    checklistPanel.hidden=false;renderChecklist();
  };
  stop.stale=()=>{stop();checklistPanel.hidden=true;};
  stop.progressId=progressId;
  stop.trackBuild=()=>{tracking=true;phase="CHECK_REQUEST";nextPoll=Date.now()+3000;render();};
  stop.localPhase=next=>{
    if(stopped||!Object.hasOwn(localLabels,next))return;
    // End server polling immediately, including any late in-flight response,
    // but retain the existing elapsed clock and activity bar until all awaited
    // client-side work finishes, fails, or is rejected as stale.
    tracking=false;phase=next;render();
  };
  return stop;
}
// Bind only a freshly verified, installed current-Retail response to the
// next user run. A local oil catalogue or last season's folder is not a
// current-build authority. Keep the optional build input EMPTY so future
// season builds still discover the latest Retail version.
function rememberVerifiedSeasonBuildForRun(report) {
  state.verifiedInstalledBuildFromThisPage=null;
  const scope=report?.web_environment_scope;
  const build=scope?.game_build;
  if(field("season-game-build") ||
     scope?.environment_ready!==true ||
     scope?.environment_installed!==true ||
     scope?.active_season_reverified_in_this_lookup!==true ||
     report?.verified_v113_profile_source_restored===false ||
     typeof build!=="string" ||
     !/^\d+(?:\.\d+){3}$/.test(build) ||
     (typeof report?.installed_source_game_build==="string" &&
      report.installed_source_game_build!==build))
    return false;
  state.verifiedInstalledBuildFromThisPage=build;
  return true;
}
// A verified season Build is a completed response for its STARTING controls,
// not authorization for any subsequent user edits made while HTTP is in flight.
function seasonBuildInputScope(forUserVariant=false,optimizerEntry=false) {
  const names=(forUserVariant||optimizerEntry)?
    ["season-game-build","ilevel","season-target-socket-count",
     "season-existing-special-gem-id","season-selected-flask-id",
     "season-verified-budget","season-oil-main-id","season-oil-off-id",
     "optimizer-oil-main-id","optimizer-oil-off-id",
     "oil_main","oil_off","optimizer-oil-enabled"]:
    ["season-game-build","season-target-ilevel","season-refresh-reason",
     "season-auto-core","season-native-g","season-native-f",
     "season-native-o","season-auto-f-no-oil"];
  return JSON.stringify([
    ...names.map(id=>{
      const node=$(id);
      return [id,node.type==="checkbox"?node.checked:field(id)];
    }),
    ...((forUserVariant||optimizerEntry)?[["oilUseIntent",oilUseIntent]]:[]),
    // All Build entry points consume the chosen SimC identity. An older
    // response must not bind after an executable/revision edit, even when
    // preparation was started from settings or the selected F/J/O path.
    ["binary",field("binary")],["revision",field("revision")],
    ...(optimizerEntry?[["season-module-intent",field("season-module-intent")],["userTargetManual",state.userTargetIlevelManualOverride],
      ["autoTarget",state.autoSeasonTargetEnabled]]:[]),
    // Season G track follows the actual selected spec, not an ilvl guess.
    ["referenceGSpec",field("spec")],["weaponFormScope",weaponLayoutScope()],["referenceGManualT",field("final_T")]
  ]);
}
// A live-build receipt is separate from an installed F/J budget receipt.
// Recover a read-only selection list from the original failed request,
// never set environment READY or substitute an arbitrary installed SHA.
async function recoverVerifiedFjSelection(err,targetLevel,scope,forUserVariant,optimizerEntry=false) {
  const explicit=field("season-game-build");
  const build=explicit||err.verifiedRetailSelectionBuild;
  if(err.message!=="V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA" ||
     !/^\d+(?:\.\d+){3}$/.test(build||"") ||
     (!explicit && err.verifiedRetailSelectionLevel!==targetLevel) ||
     Number(field("ilevel"))!==targetLevel ||
     seasonBuildInputScope(forUserVariant,optimizerEntry)!==scope)return false;
  // Do not turn a missing/different internal proof into a flask choice.
  // Only the server's confirmed distinct physical options (or old API
  // responses with no reason code) use the existing named-flask route.
  if(err.safeCheck&&err.safeCheck!=="DISTINCT_FLASK_CHOICES")return false;
  // This remembers only the verified build, NOT a chosen install. All
  // run-level gates still require exact v212 SHA and the saved v113 profile.
  if(!explicit)state.verifiedInstalledBuildFromThisPage=build;
  state.verifiedExistingBudget=null;
  state.seasonGearTargetIlevel=null;
  try{await refreshInstalledOilLoadouts();}
  catch(error){return false;}
  if(seasonBuildInputScope(forUserVariant,optimizerEntry)!==scope ||
     Number(field("ilevel"))!==targetLevel ||
     (field("season-game-build")||state.verifiedInstalledBuildFromThisPage)!==build ||
     state.verifiedBaseFlaskInstalls.length<2)return false;
  if(err.safeCheck==="DISTINCT_FLASK_CHOICES"){
    const track=field("spec")==="warrior/fury"&&!$("manual-t-mode").checked?
      "fury_dual_2h":"general";
    const options=new Set(state.verifiedBaseFlaskInstalls.filter(v=>
      (v.reference_G_track||"general")===track&&
      !(state.oilCatalog?.conflicting_flask_item_ids||[]).includes(v.flask_item_id))
      .map(v=>v.flask_item_id).filter(id=>Number.isSafeInteger(id)&&id>0));
    if(options.size<2)return false;
  }
  updateBudgetPreview();
  switchView("optimizer");
  designSetTask("enhance");
  $("joint-flask-manual").hidden=false;
  $("season-verified-flask").focus();
  setNotice("환경 데이터가 여러 개입니다. 사용할 영약을 선택하세요. 같은 조건의 데이터가 충돌하면 내부 정합성 확인이 필요합니다. 새 측정은 시작하지 않았습니다.");
  return true;
}
async function buildSeasonEnvironment(forUserVariant=false,optimizerEntry=false,{oneClickApproved=false}={}) {
  // A normal optimizer click owns the target and automatic preparation.
  // Advanced settings apply only to their explicitly requested Build.
  if(forUserVariant){
    requireSelectedSocketInput();
    const oilIssue=selectedOilInputIssue();
    if(oilIssue)throw Error(oilIssue);
  }
  const supplied_build=field("season-game-build");
  if(selectedSimcBuildMismatch(supplied_build))
    throw Error("선택한 시즌 환경과 SimC 게임 빌드가 다릅니다. 환경 "+supplied_build+
      " / SimC "+selectedObservedSimcBuild()+" · 현재 시즌 환경을 준비하거나 호환 SimC를 연결하세요.");
  if(supplied_build&&!/^\d+(?:\.\d+){3}$/.test(supplied_build))
    throw Error("게임 빌드는 네 개의 숫자 그룹 형식이어야 합니다.");
  const game_build=supplied_build||null;
  let autoMythTargetSourceBuild=null;
  let autoMythTargetSourceSha256=null;
  const refresh_reason=(forUserVariant||optimizerEntry)?null:
    (field("season-refresh-reason")||null);
  if(refresh_reason!==null&&!["season_change","expansion_change",
      "item_content_change"].includes(refresh_reason))
    throw Error("지원하지 않는 시즌 갱신 조건입니다.");
  // The initial 334 in the old starter catalogue is a DISPLAY placeholder,
  // not next season's verified default. Before the user's ordinary Build,
  // inspect the current same-build Myth currency + v163 active raid source.
  // Manual target ilvl (or advanced common ilvl) always wins.
  const autoTarget=state.autoSeasonTargetEnabled===true &&
    !forUserVariant && !state.userTargetIlevelManualOverride &&
    (optimizerEntry||!state.seasonBuildTargetManualOverride);
  let target_ilevel=(forUserVariant||optimizerEntry)?valueInt("ilevel"):
    valueInt("season-target-ilevel");
  if(target_ilevel<1||target_ilevel>1000)
    throw Error("목표 ilvl은 1~1000 범위여야 합니다.");
  // This is a separate explicit per-user numeric/source preparation.
  // A new selectable budget cannot silently borrow G/J/F/O from the
  // canonical four-gem season environment.
  let reference_G_track=(
    field("spec")==="warrior/fury"&&!field("final_T"))
    ?"fury_dual_2h":"general";
  const nativeRequested=forUserVariant||(!optimizerEntry&&$("season-native-g").checked);
  const auto_native_F_requested=forUserVariant||(!optimizerEntry&&$("season-native-f").checked);
  // The base season Build flags do not govern a selected user's variant.
  // Otherwise an earlier default-F/no-oil selection blocks a valid oil.
  const selectedFlask=forUserVariant?field("season-selected-flask-id"):"";
  if(selectedFlask&&!/^[1-9][0-9]*$/.test(selectedFlask))
    throw Error("영약 ItemID는 양의 정수여야 합니다.");
  const selected_flask_item_id=selectedFlask?Number(selectedFlask):null;
  if(selected_flask_item_id!==null&&
      (!Number.isSafeInteger(selected_flask_item_id)||
       selected_flask_item_id>999999999))
    throw Error("영약 ItemID 범위가 올바르지 않습니다.");
  // The advanced oil controls select physical item identities only. Their
  // static CHMV values, spell syntax, quality and eligibility are *never*
  // supplied by the browser; existing season source owners determine them.
  const selected_oil_item_ids_by_hand={};
  for(const [hand,node] of [["main_hand","season-oil-main-id"],
                           ["off_hand","season-oil-off-id"]]) {
    const runtimeId=hand==="main_hand"?"optimizer-oil-main-id":
      "optimizer-oil-off-id";
    const advanced=field(node),userSelected=field(runtimeId);
    if(forUserVariant&&advanced&&userSelected&&advanced!==userSelected)
      throw Error("사용자 기름 ItemID와 고급 검증 ID가 서로 다릅니다.");
    const value=forUserVariant?(advanced||userSelected):"";
    if(value&&!/^[1-9][0-9]*$/.test(value))
      throw Error("선택한 기름 ItemID는 양의 정수여야 합니다.");
    if(value){
      const physical=Number(value);
      if(!Number.isSafeInteger(physical)||physical>999999999)
        throw Error("선택한 기름 ItemID 범위가 올바르지 않습니다.");
      selected_oil_item_ids_by_hand[hand]=physical;
    }
  }
  const oilHands=Object.keys(selected_oil_item_ids_by_hand);
  const auto_native_O_requested=forUserVariant?oilHands.length>0:
    !optimizerEntry&&$("season-native-o").checked;
  const auto_select_observed_F_no_oil=forUserVariant?
    selected_flask_item_id===null&&!oilHands.length:
    !optimizerEntry&&$("season-auto-f-no-oil").checked;
  if(selected_flask_item_id!==null&&auto_select_observed_F_no_oil)
    throw Error("정확한 영약 ItemID 선택과 영약 자동 선택은 함께 사용할 수 없습니다.");
  if(oilHands.length&&selected_flask_item_id===null)
    throw Error("기름을 선택한 시즌 환경은 정확한 영약 ItemID도 지정해야 합니다.");
  if(oilHands.length&&auto_select_observed_F_no_oil)
    throw Error("기름 선택과 기름 미사용 영약 자동 선택은 함께 실행할 수 없습니다.");
  const existingSpecial=forUserVariant?field("season-existing-special-gem-id"):"";
  const existing_special_gem_id=existingSpecial?Number(existingSpecial):null;
  const requested_sockets=forUserVariant?valueInt("season-target-socket-count"):4;
  const source_target_socket_count=requested_sockets;
  const socket_profile_spec=forUserVariant&&(nondefaultWeaponForm()||requested_sockets>4||existing_special_gem_id!==null)?weaponLayoutScope():null;
  if(socket_profile_spec==="warrior/fury")reference_G_track="fury_dual_2h";
  if(auto_select_observed_F_no_oil&&(!auto_native_F_requested||auto_native_O_requested))
    throw Error("영약 자동 선택은 F Native 측정을 켜고 기름 O 측정을 끈 상태에서만 사용할 수 있습니다.");
  // A selected, scaled oil uses only the existing SimC precombat gear
  // runner/cache. Unselected oil candidates remain pinned-source-only.
  const selectedOilNative=oilHands.length>0&&auto_native_O_requested;
  const native_F_O_requested=auto_native_F_requested||selectedOilNative;
  const executable=(nativeRequested||native_F_O_requested)?field("binary"):null;
  if((nativeRequested||native_F_O_requested)&&!executable)
    throw Error("G/F 또는 선택된 기름의 정적 SimC 측정에는 실행 파일 경로가 필요합니다.");
  // G is truly optional even if F/O uses the same executable.
  const native_G_binary=nativeRequested?executable:null;
  const consumable_native_binary=native_F_O_requested?executable:null;
  // Existing v216 source-owned G/F measurements, never a new effect engine.
  // Advanced item/native selection takes precedence over this default.
  const explicitAdvanced=Boolean(nativeRequested||auto_native_F_requested||
      auto_native_O_requested||auto_select_observed_F_no_oil||
      selected_flask_item_id!==null||oilHands.length);
  const auto_initial_core_build=(optimizerEntry||$("season-auto-core").checked)&&!explicitAdvanced;
  // Original v113 reuses a sealed same-build v212+v113 profile before
  // checking the SimC executable. An empty path must reach that cache-hit
  // route, while a cache miss still fails closed BEFORE any G/F Native.
  const auto_initial_core_simc_binary=
      auto_initial_core_build?(field("binary")||null):null;
  const revision=field("revision");
  if(revision&&!/^(?:[a-f0-9]{7,12}|[a-f0-9]{40})$/.test(revision))
    throw Error("SimC revision은 7~12자리 또는 40자리 소문자 16진수여야 합니다.");
  // Exact installed variants are already handled by the read-only caller.
  // This action is a cache miss for the requested F/J/O layout, not
  // evidence that the common season source must be rebuilt.
  const verifiedBuild=game_build||state.verifiedInstalledBuildFromThisPage;
  const selectedScopeReady=forUserVariant&&
    observedCommonSeasonForPreparation(verifiedBuild);
  const preparationPrompt=forUserVariant?
    (selectedScopeReady?
      "기존 시즌 환경 확인 완료. 선택한 보석·영약·기름 구성을 준비할까요? ":
      "선택한 보석·영약·기름 구성을 준비할까요? 기존 환경이 없으면 시즌 원본 구축도 필요합니다. ")+
      "같은 시즌의 기존 원본과 측정값을 우선 재사용합니다. 필요한 경우 외부 원본 조회 및 정적 SimC 측정이 발생할 수 있습니다. DPS 계산은 아직 시작하지 않습니다.":
    (refresh_reason?
      "선택한 시즌/콘텐츠 갱신 요청을 시작할까요? 기존 봉인 자료는 보존됩니다. ":
      "기존 검증 시즌 환경을 우선 재사용하고, 없으면 원본 구축을 시작할까요? ")+
      "필요 시 외부 네트워크를 사용할 수 있습니다.";
  // The optimizer button is the explicit selected-layout preparation
  // action. Keep explicit settings and first-season consent unchanged.
  if(!oneClickApproved&&!(forUserVariant&&optimizerEntry&&selectedScopeReady)&&!window.confirm(preparationPrompt+
      (auto_initial_core_build?
       " 동일 시즌·ilvl 검증 프로필이 있으면 SimC 경로 없이 Native 0회로 재사용합니다. 없으면 실행 파일 경로가 필요하며, 신규 시즌 G 최대 1회와 대표 영약 F 최대 2회만 측정할 수 있습니다. 원본 검증이 부족하면 설치하지 않습니다.":
       (nativeRequested?" 기존 G Native 최대 1회 실행될 수 있습니다.":" Native는 기본적으로 실행하지 않습니다."))+
      (auto_native_F_requested?
       (auto_select_observed_F_no_oil?
         " 기본 영약 F 후보 1종만 신규 SimC Native 최대 2회 측정합니다. 기존 캐시를 재사용하며 공식 F 등록은 별도입니다.":
         " 영약 F 후보만 최대 8회 신규 Native로 관측할 수 있습니다. 기름은 Native를 실행하지 않습니다."):"")+
      (auto_native_O_requested?
       (selectedOilNative?
        " 선택한 기름의 스케일링 값은 기존 실행 캐시를 먼저 재사용하고, 필요한 손에만 SimC 측정을 수행합니다.":
        " 선택한 기름이 없으므로 SimC 원본 확인만 수행하며 O Native는 실행하지 않습니다."):"")))
    return null;
  // Start the existing progress display before the source-only preflight.
  const stopSeasonActivity=beginSeasonBuildActivity(autoTarget?"CHECK_MYTH_TARGET":null,forUserVariant);
  const observed_simc_build=selectedObservedSimcBuild();
  let requestedInputScope=null;
  try {
  // Only after the user's consent may the optional Wago CurrencyTypes
  // source request execute. This source-only preflight performs no Native.
  if(autoTarget) {
    const before=seasonBuildInputScope(false,optimizerEntry);
    $("season-build-stage").textContent=
      "현재 시즌 일반 Myth 트랙의 최고 ilvl 원본 확인 중 · 기존 시즌 값을 복사하지 않습니다…";
    const evidence=await api("/api/v1/environment/myth-target",{
      method:"POST",payload:{game_build,...(observed_simc_build?{observed_simc_build}:{})}
    });
    if(seasonBuildInputScope(false,optimizerEntry)!==before ||
       state.userTargetIlevelManualOverride ||
       (!optimizerEntry&&state.seasonBuildTargetManualOverride))
      throw Error("시즌 목표 ilvl 확인 중 설정이 변경되었습니다. 현재 입력을 다시 확인하세요.");
    if(evidence?.status==="SIMC_CURRENT_GAME_BUILD_MISMATCH" &&
       /^\d+(?:\.\d+){3}$/.test(evidence.game_build||"")&&observed_simc_build){
      const err=Error("SIMC_CURRENT_GAME_BUILD_MISMATCH");
      err.observed_simc_build=observed_simc_build;err.current_game_build=evidence.game_build;
      $("season-build-stage").textContent="SimC "+observed_simc_build+" / 현재 게임 "+evidence.game_build+" · SimC 자동 확보 필요";
      throw err;
    }
    const detected=evidence?.target_ilevel;
    if(evidence?.status!=="MYTH_TARGET_CANDIDATE_FROM_MATCHED_WAGO_V163_SOURCE" ||
       !Number.isSafeInteger(detected)||detected<1||detected>1000) {
      $("season-build-stage").textContent=
        "일반 Myth 트랙 최고 ilvl 자동 판정 보류 · 목표 ilvl을 직접 입력하면 계속할 수 있습니다.";
      throw Error("MYTH_TARGET_SOURCE_PENDING_ENTER_MANUAL_ILEVEL");
    }
    if(typeof evidence.game_build!=="string" ||
       !/^\d+(?:\.\d+){3}$/.test(evidence.game_build))
      throw Error("MYTH_TARGET_SOURCE_BUILD_INVALID");
    if(typeof evidence.currency_csv_sha256!=="string" ||
       !/^[a-f0-9]{64}$/.test(evidence.currency_csv_sha256))
      throw Error("MYTH_TARGET_SOURCE_SHA_INVALID");
    // We now know the verified Retail source build. If the selected CLI
    // is already known to differ, stop before changing the user's target
    // or sending a costly environment Build with the wrong executable.
    if(state.simcBuildObservation&&selectedSimcBuildMismatch(evidence.game_build)){
      $("season-build-stage").textContent=
        "현재 시즌과 선택한 SimC 게임 빌드 불일치 · SimC 자동 확보·설치가 필요합니다.";
      const err=Error("SIMC_CURRENT_GAME_BUILD_MISMATCH");
      err.observed_simc_build=observed_simc_build;err.current_game_build=evidence.game_build;
      throw err;
    }
    autoMythTargetSourceBuild=evidence.game_build;
    autoMythTargetSourceSha256=evidence.currency_csv_sha256;
    state.lastVerifiedSeasonTarget={
      game_build:evidence.game_build,target_ilevel:detected,
      currency_csv_sha256:evidence.currency_csv_sha256
    };
    const wasLevel=Number(field("ilevel"));
    $("ilevel").value=String(detected);
    if(!optimizerEntry||!state.seasonBuildTargetManualOverride)
      $("season-target-ilevel").value=String(detected);
    target_ilevel=detected;
    if(wasLevel!==detected) {
      state.seasonOptionRequestEpoch++;
      renderSeasonOptionCatalog(null);
      updateBudgetPreview();
    }
    $("season-build-stage").textContent=
      "시즌 Myth 일반 최고 ilvl "+detected+
      " 원본 확인 · 기존 G/J/F/O 설치 검증 진행";
  }
  // A new build attempt revokes a previous implicit current-build bind.
  // A failed/PENDING response must never reuse an earlier READY build.
  state.verifiedInstalledBuildFromThisPage=null;
  state.flaskPreparationBuildFromThisPage=null;
  $("season-build-stage").textContent=selectedScopeReady?
    "기존 시즌 자료 확인 · 선택 구성 준비 중…":
    "시즌 환경 요청 처리 중 · 응답을 받으면 원본 단계 결과를 구분해서 표시합니다…";
  if(forUserVariant) $("user-variant-status").textContent=
    "선택한 보석·영약·기름 구성의 예산 확인 중 · 기존 자료 우선 재사용…";
  lastSeasonDiagnosticReceipt=null;
  showMenuPresentationCoverage(null,"시즌 계산 환경 확인 후 표시 자료를 확인합니다");
  displaySeasonBuildRecovery(null);
  $("season-diagnostic-copy-btn").disabled=true;
  $("season-build-pending").hidden=true;
  $("season-build-summary").textContent="검증 진행 중 · 결과 미확정 (READY 아님)";
  displaySeasonEnvironmentAttempt("pending",forUserVariant?
    "선택 구성 확인 중":"시즌 환경 확인 중",
    game_build,target_ilevel);
  requestedInputScope=seasonBuildInputScope(forUserVariant,optimizerEntry);
  stopSeasonActivity.trackBuild?.();
    const report=await api("/api/v1/environment/season-build",
      {method:"POST",progressId:stopSeasonActivity.progressId,payload:{game_build,target_ilevel,reference_G_track,
                              native_G_binary,
                              consumable_native_binary,
                              auto_initial_core_build,auto_initial_core_simc_binary,
                              prefer_installed_variant:forUserVariant&&selected_flask_item_id!==null,
                              auto_native_F_requested,auto_native_O_requested,
                              auto_select_observed_F_no_oil,
                              selected_flask_item_id,
                              selected_oil_item_ids_by_hand,
                              existing_special_gem_id,source_target_socket_count,
                              ...(socket_profile_spec?{socket_profile_spec}:{}),
                              refresh_reason,
                              ...(autoMythTargetSourceBuild?{
                                auto_myth_target_source_build:autoMythTargetSourceBuild,
                                auto_myth_target_source_sha256:autoMythTargetSourceSha256
                              }:{}),
                              ...(observed_simc_build?{observed_simc_build}:{}),
                              simc_revision_hint:revision||null}});
    stopSeasonActivity.localPhase("CONNECT_OPTIONS");
    lastSeasonDiagnosticReceipt=compactSeasonBuildReceipt(report,forUserVariant);
    $("season-diagnostic-copy-btn").disabled=false;
    const rejectStaleBuildResponse=stage=>{
      const before=new Map(JSON.parse(requestedInputScope));
      const changed_fields=JSON.parse(seasonBuildInputScope(forUserVariant,optimizerEntry))
        .filter(([key,value])=>before.get(key)!==value).map(([key])=>key);
      // Field names only, never raw values/paths/keys. Server READY remains
      // historical receipt evidence, not authority for the changed request.
      lastSeasonDiagnosticReceipt=JSON.stringify({...JSON.parse(lastSeasonDiagnosticReceipt),
        client_connection:{outcome:"STALE_SCOPE_REJECTED",stage,changed_fields}},null,2);
      stopSeasonActivity.stale();
      // The original v216 Build may have succeeded for the old selection.
      // Keep its diagnostic receipt, but never bind its GJFO/T or v212 SHA
      // after either the initial POST or the subsequent gear GET completes.
      state.verifiedInstalledBuildFromThisPage=null;
      state.flaskPreparationBuildFromThisPage=null;
      installSeasonGearHints(null,{preserveSelection:true});
      renderSeasonOptionCatalog(null);
      updateBudgetPreview();
      displaySeasonBuildRecovery(null);
      displaySeasonEnvironmentAttempt("pending",
        "선택한 구성이 변경됨 · 다시 확인 필요",
        game_build,target_ilevel,"변경 전 환경을 현재 조건의 완료로 인정하지 않습니다.");
      $("season-build-summary").textContent=
        "요청 중 시즌·레벨·보석·영약·기름 또는 SimC 설정이 변경되었습니다. "+
        "이전 조건의 구축 응답은 진단 영수증으로만 보존하며 현재 구성의 준비 완료로 인정하지 않습니다.";
      $("season-build-stage").textContent=
        "변경 전 조건의 환경 구축 응답 수신 · 현재 선택 구성은 다시 검증해야 합니다.";
      if(forUserVariant)$("user-variant-status").textContent=
        "요청 도중 선택 구성이 변경되어 기존 T·설치 SHA를 적용하지 않았습니다.";
      setNotice("환경 연결 보류 · 요청 중 변경된 조건을 확인해야 합니다. 진단 영수증에 변경 항목을 기록했습니다.",true);
    };
    if(seasonBuildInputScope(forUserVariant,optimizerEntry)!==requestedInputScope) {
      rejectStaleBuildResponse("SEASON_POST");
      return null;
    }
    stopSeasonActivity.acceptReport(report);
    showSeasonEnvironmentBuild(report,forUserVariant);
    rememberVerifiedSeasonBuildForRun(report);
    // A live-build source response may expose names before installation.
    // This separate display scope confers NO READY/gear/run authority.
    const preparationScope=report?.web_environment_scope;
    state.flaskPreparationBuildFromThisPage=
      preparationScope?.active_season_reverified_in_this_lookup===true&&
      /^\d+(?:\.\d+){3}$/.test(preparationScope.game_build||"")?
      preparationScope.game_build:null;
    // Refresh user equipment options from the exact installed v212/v213
    // candidate source, never promote this runtime's packaged older build.
    const installedScope=report.web_environment_scope||{};
    // Use one exact v212 identity for equipment AND installed runeforges.
    // An unscoped v196 catalogue can reflect an older packaged season.
    const installedSha=report.installed_manifest_sha256 ||
      report.source_compilation?.verified_environment_install?.manifest_sha256 ||
      report.zero_history_build?.versioned_environment_installed?.manifest_sha256;
    const installedBuild=installedScope.game_build;
    const installedLevel=installedScope.target_ilevel;
    if(installedScope.environment_ready===true &&
       installedScope.environment_installed===true) {
      const sha=installedSha,build=installedBuild,level=installedLevel;
      try{
        if(typeof sha!=="string"||!/^[a-f0-9]{64}$/.test(sha) ||
           typeof build!=="string"||!/^\d+(?:\.\d+){3}$/.test(build) ||
           !Number.isInteger(level)||level<1||level>1000)
          throw Error("SEASON_GEAR_INSTALLED_SOURCE_ID_MISSING");
        const gear=await api("/api/v1/season-gear?game_build="+
          encodeURIComponent(build)+"&target_ilevel="+level+
          "&installed_manifest_sha256="+sha);
        if(seasonBuildInputScope(forUserVariant,optimizerEntry)!==requestedInputScope) {
          rejectStaleBuildResponse("GEAR_GET");
          return null;
        }
        if(gear.status!=="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY" ||
           gear.source_scope!=="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES" ||
           gear.season_build!==build||gear.installed_manifest_sha256!==sha)
          throw Error("SEASON_GEAR_INSTALLED_SOURCE_UNAVAILABLE");
      const priorTrinkets=[field("trinket1"),field("trinket2")];
      const priorSpecial=Array.from($("special-rows").querySelectorAll(".gear-row"))
        .map(row=>{
          const read=name=>row.querySelector('[data-field="'+name+'"]')?.value||"";
          return {slot:read("slot"),item_id:Number(read("item_id")),
              ...(read("ilevel")?{ilevel:Number(read("ilevel"))}:{}),
            option_source_build:row.dataset?.optionSourceBuild??state.seasonGear?.season_build??"",
            option_source_level:row.dataset?.optionSourceLevel??String(read("ilevel")||state.seasonGearTargetIlevel||field("ilevel")),
            options:{bonus_id:read("bonus_id"),
                     redirected_base_stats:read("redirected_base_stats")}};
        }).filter(x=>Number.isSafeInteger(x.item_id)&&x.item_id>0);
        installSeasonGearHints(gear,{deferMedia:!optimizerEntry});
        state.seasonGearTargetIlevel=level;
        setTrinketSelection("trinket1",priorTrinkets[0],true);
        setTrinketSelection("trinket2",priorTrinkets[1],true);
        // Preserve every explicit choice, even when the new catalogue has
        // no approved matching ID/slot. fillGearRows marks historic choices;
        // selectedGear rejects them instead of quietly omitting their effect.
        fillGearRows("special-rows",priorSpecial);
        if(priorSpecial.length ||
           (priorTrinkets[0]&&!field("trinket1")) ||
           (priorTrinkets[1]&&!field("trinket2")))
          updateBudgetPreview();
        if(installedScope.reused_verified_installed_season===true &&
           installedScope.selected_profile_reused_without_optional_refresh!==true &&
           typeof refreshExistingSeasonTrinkets==="function")
          if(optimizerEntry)void refreshExistingSeasonTrinkets(gear,level,!report.optional_embellishment_refresh);
          else await refreshExistingSeasonTrinkets(gear,level,!report.optional_embellishment_refresh,false,true);
      }catch(error){
        installSeasonGearHints(null,{preserveSelection:true});
        $("season-gear-note").textContent=
          "검증 설치의 장신구·특수장비 후보 연결이 보류되었습니다. "+
          "다른 시즌 패키지 목록을 대신 사용하지 않습니다.";
      }
    }else{
      // A selected F/J/O failure does not invalidate an already verified
      // current-season gear choice catalogue. Keep it for editing only.
      // The failed layout cannot inherit the former SHA/level budget bind.
      const prior=state.seasonGear,priorMenu=state.oilCatalog;
      const sameLevel=state.seasonGearTargetIlevel===installedLevel||
        (priorMenu?.game_build===installedBuild&&
         priorMenu.target_ilevel===installedLevel&&
         (priorMenu.verified_gem_installs||[]).some(row=>
           row.installed_manifest_sha256===prior?.installed_manifest_sha256));
      const keepBrowsing=forUserVariant&&selectedScopeReady&&
        installedScope.environment_ready===false&&
        installedScope.environment_installed===false&&
        installedBuild===verifiedBuild&&installedLevel===target_ilevel&&sameLevel&&
        prior?.season_build===installedBuild&&
        prior.status==="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY"&&
        prior.source_scope==="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"&&
        /^[a-f0-9]{64}$/.test(prior.installed_manifest_sha256||"")&&
        !selectedSimcBuildMismatch(installedBuild);
      if(keepBrowsing){
        state.verifiedExistingBudget=null;
        state.seasonGearTargetIlevel=null;
        $("season-gear-note").textContent=
          "기존 같은 시즌 장비 선택 목록 유지 · 선택 구성의 예산 검증 완료 후 계산할 수 있습니다.";
      }else installSeasonGearHints(null,{preserveSelection:true});
    }
    if(forUserVariant) $("user-variant-status").textContent=(
      report.web_environment_scope?.environment_ready===true?
        "선택 구성의 J/F/O와 G/B/T 검증 설치 완료 · 최적화 단계에서도 같은 구성·SHA를 재확인합니다.":
        "선택 구성 검증 보류 · 시즌 원본 또는 품목·보석의 근거가 부족합니다. 이전 예산을 대신 사용하지 않습니다.");
    const localization=report.official_ko_localization;
    const localized=$("season-locale-status");
    if(localization?.status==="VERIFIED_OFFICIAL_NAMES_COMPLETE") {
      localized.textContent="현재 검증된 선택 목록의 한국어 명칭 "+
        localization.verified_names+"종 확인 완료 · 기존 이름 재사용 "+
        localization.existing_same_build_name_records_reused+"종";
    }else if(localization) {
      localized.textContent="한국어 이름 구축: "+
        (localization.verified_names||0)+"종 확인 · "+
        (localization.pending_names||0)+"종 확인 보류 · "+
        "미확정 명칭은 원본 이름을 표시합니다.";
    }
    // Official character labels are display-only and already observed
    // for this common season. Do not repeat a full display refresh on Start.
    if(report.web_environment_scope?.game_build &&
       !(forUserVariant&&optimizerEntry&&selectedScopeReady)) {
      stopSeasonActivity.localPhase("GAME_TERMS");
      try {await refreshOfficialGameTerms(report.web_environment_scope.game_build);}
      catch(error){$("season-terms-status").textContent=
        "공식 한국어 게임 용어 조회 오류 · 기존 표기 유지";}
    }
    // Do not continue reading the old environment after a late input edit.
    const buildStillCurrent=()=>seasonBuildInputScope(forUserVariant,optimizerEntry)===requestedInputScope;
    if(!buildStillCurrent()){
      rejectStaleBuildResponse("GEAR_TERMS");
      return null;
    }
    // The SAME sealed v212 SHA used for gear owns the DK rune roster.
    // A v213 source-only enchant candidate cannot be auto-approved.
    stopSeasonActivity.localPhase("CONNECT_OPTIONS");
    try{
      if(installedScope.environment_ready===true &&
         installedScope.environment_installed===true)
        await restoreInstalledSeasonOptionCatalog({
          current_season_product:true,
          installed_season_game_build:installedBuild,
          installed_manifest_sha256:installedSha,
          user:{target:{ilevel:installedLevel}}
        },buildStillCurrent);
      else renderSeasonOptionCatalog(null);
    }catch(error){
      renderSeasonOptionCatalog(null);
      $("dk-runeforge-status").textContent=
        "설치된 SimC 룬 원본 확인 실패 · 선택 잠금";
    }
    if(!buildStillCurrent()){
      rejectStaleBuildResponse("OPTION_CATALOG");
      return null;
    }
    try{await refreshInstalledOilLoadouts({
      stillMatches:buildStillCurrent,preserveRequestIntent:forUserVariant,
      onProjection:forUserVariant?null:()=>{
        // Common preparation did not request a selected F/J/O variant.
        // Existing default selection may update only its derived controls
        // in this synchronous render, not the target or SimC identity.
        const after=seasonBuildInputScope(forUserVariant,optimizerEntry);
        const prior=new Map(JSON.parse(requestedInputScope));
        const derived=new Set(["season-selected-flask-id","season-verified-budget",
          "season-oil-main-id","season-oil-off-id","optimizer-oil-main-id","optimizer-oil-off-id",
          "oil_main","oil_off","optimizer-oil-enabled","oilUseIntent"]);
        if(JSON.parse(after).every(([key,value])=>prior.get(key)===value||derived.has(key)))
          requestedInputScope=after;
      }
    });}
    catch(error){$("optimizer-oil-loadout-status").textContent=
      "검증 설치 기름 목록 조회 실패 · 고급 입력 유지";}
    if(!buildStillCurrent()){
      rejectStaleBuildResponse("CONSUMABLE_CATALOG");
      return null;
    }
    if(!optimizerEntry&&state.seasonGear&&
       installedScope.environment_ready===true&&installedScope.environment_installed===true){
      stopSeasonActivity.localPhase("DISPLAY_ASSETS");
      const coverage=await refreshOfficialEquipmentIcons(state.seasonGear,{completeWorklist:true});
      if(!buildStillCurrent()){rejectStaleBuildResponse("DISPLAY_ASSETS");return null;}
      if(coverage&&lastSeasonDiagnosticReceipt){
        lastSeasonDiagnosticReceipt=JSON.stringify({...JSON.parse(lastSeasonDiagnosticReceipt),
          presentation_coverage:coverage},null,2);
      }
    }
    if(installedScope.environment_ready===true&&installedScope.environment_installed===true){
      await prepareSeasonModuleModels();
      if(!buildStillCurrent()){rejectStaleBuildResponse("OPTIONAL_INPUT_MODELS");return null;}
    }
    stopSeasonActivity.finish(report);
    setNotice(report?.web_environment_scope?.environment_ready===true&&
      report?.web_environment_scope?.environment_installed===true?
      (forUserVariant?"선택 구성 확인 완료 · 기존 시즌 환경 우선 재사용":
        "시즌 계산 환경 검증·설치 완료 · 사용자용 표시 자료와 선택지 검증은 별도 상태를 확인하세요."):
      (forUserVariant?"선택 구성 확인 보류 · 계산은 시작되지 않았습니다.":
        "시즌 환경 구축 단계 조회 완료 · 환경 준비 미완료 · 개별 DPS 최적화는 시작되지 않았습니다."));
    return report;
  }catch(err){
    if(requestedInputScope!==null&&seasonBuildInputScope(forUserVariant,optimizerEntry)!==requestedInputScope)
      stopSeasonActivity.stale();
    else stopSeasonActivity.fail();
    // A failed HTTP response supplies no trusted source/owner report.
    const safeError=/^[A-Z][A-Z0-9_]{0,119}$/.test(err.message)?
      err.message:"REQUEST_ERROR_NOT_EXPORTED";
    lastSeasonDiagnosticReceipt=JSON.stringify({
      schema:"v384_user_copied_season_build_diagnostic_v1",
      evidence_only_no_ready_authority:true,
      for_user_variant:forUserVariant,
      outcome:"REQUEST_FAILED_NO_SOURCE_REPORT",
      game_build,target_ilevel,error_code:safeError,
      observed_simc_build:err.observed_simc_build||null,
      current_game_build:err.current_game_build||null,
      error_kind:typeof err.safeKind==="string"?err.safeKind:null,
      check:typeof err.safeCheck==="string"?err.safeCheck:null,
      difference_codes:Array.isArray(err.safeDifferenceCodes)?err.safeDifferenceCodes:[],
      compiler_phase:err.safeCompilerPhase||null,
      cause_codes:err.safeCompilerCauses||[],
      failure_stage:err.safeStage==="SEASON_ENVIRONMENT_BUILD"?
        err.safeStage:null,
      season_request_observation:err.seasonRequestObservation||null,
      http_status:Number.isInteger(err.httpStatus)?err.httpStatus:null,
      compiler_missing:null,core_numeric_owner_present:null,
      environment_ready:false,
      note:"Request failed before usable source evidence; missing is not zero."
    },null,2);
    $("season-diagnostic-copy-btn").disabled=false;
    const multipleInstalledBudgets=
      err.message==="V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA";
    const actualFlaskChoice=multipleInstalledBudgets&&
      (!err.safeCheck||err.safeCheck==="DISTINCT_FLASK_CHOICES");
    $("season-build-summary").textContent=actualFlaskChoice?
      "같은 시즌·아이템레벨에 검증된 영약/보석 예산이 여러 개 있어 임의로 선택하지 않았습니다. "+
      "사용할 영약을 선택하세요. 동일 조건의 원본 충돌은 내부 확인이 필요합니다.":
      multipleInstalledBudgets?
      "현재 환경의 내부 실행 근거를 자동으로 확정하지 못했습니다. 영약이나 소켓을 다시 선택할 필요는 없습니다. 기존 자료를 보존했습니다.":
      "요청 차단 또는 오류 · 실행 완료가 아닙니다. 오류 코드를 확인하세요.";
    displaySeasonEnvironmentAttempt("error","시즌 환경 요청 실패",
      game_build,target_ilevel,safeError);
    $("season-build-stage").textContent=
      (err.message==="SIMC_CURRENT_GAME_BUILD_MISMATCH"?"SimC "+(err.observed_simc_build||"확인 불가")+" / 현재 게임 "+(err.current_game_build||"확인 불가")+" · SimC 자동 확보 필요 · ":"")+
      "시즌 환경 요청 종료 · 실패 · "+safeError+
      (err.safeStage?" · 단계: 시즌 환경 구축":"")+
      (err.safeKind?" · 유형: "+err.safeKind:"")+
      (err.safeCompilerPhase?" · 최초 확인 단계: "+err.safeCompilerPhase:"")+
      (err.seasonRequestObservation?.last_phase?
        " · 마지막 보고 단계: "+seasonBuildPhaseLabels()[err.seasonRequestObservation.last_phase]:"")+
      (err.safeCompilerCauses?.length?" · 원인: "+err.safeCompilerCauses.join(" → "):"")+
      " · 진단 영수증 복사 가능";
    if(forUserVariant)$("user-variant-status").textContent=
      "선택 환경 검증이 실패했습니다. 준비 완료가 아닙니다. "+
      "‘진단 영수증 복사’에서 실패 코드·안전한 오류 유형을 확인하세요.";
    $("season-build-pending").hidden=true;
    displaySeasonBuildRecovery(actualFlaskChoice?{
      kind:"selection",
      title:"시즌 환경을 자동으로 연결하지 못했습니다.",
      detail:"기존 자료를 보존하고, 정확한 영약·보석·기름 조건을 구분해야 합니다. "+
        "하나를 임의로 선택하거나 G/J/F/O를 재측정하지 않습니다.",
      action:"optimizer",button:"영약 선택 화면 열기"
    }:seasonBuildFailureRecovery(err));
    if(actualFlaskChoice && requestedInputScope!==null &&
       await recoverVerifiedFjSelection(
         err,target_ilevel,requestedInputScope,forUserVariant,optimizerEntry)){
      displaySeasonEnvironmentAttempt("pending","시즌 환경 확인 필요",
        field("season-game-build")||state.verifiedInstalledBuildFromThisPage,
        target_ilevel,"영약 조건 또는 내부 원본 정합성을 확인해야 합니다.");
      $("season-build-stage").textContent="게임 빌드 확인 완료 · 환경 확인 필요 · 재측정 없음";
      return null;
    }
    throw err;
  } finally {
    stopSeasonActivity();
  }
}
function showEnvironmentBuild(build,scope="plan") {
  const node=$("environment-build-status");
  if(!node)return;
  if(!build) {
    node.textContent=scope==="execution"?
      "실행 세션 기준 · 환경 준비 상세 기록 미제공 · 현재 설치 상태와 별개":
      "현재 계획의 환경 준비 상세 기록 미제공 · 설치 여부와 별개";
    return;
  }
  const labels={
    "READY":"준비 완료",
    "READY_WITH_LIMITATIONS":"제한 사항 포함 준비 완료",
    "BLOCKED":"차단"
  };
  const change=build.dependency_change||{};
  const reused=Array.isArray(change.reused_components)?change.reused_components.length:0;
  const rebuilt=Array.isArray(change.rebuilt_components)?change.rebuilt_components.length:0;
  const changed=Array.isArray(change.changed_inputs)?change.changed_inputs.length:0;
  const hits=Number(build.cache_reuse?.installed_v213_artifact_hits)||0;
  const audit=build.readiness?.source_join_audit;
  const joinLabels={
    "gear_inventory_slot":"일반 장비 부위",
    "permanent_enchant_slot":"무기 마부 손·부위",
    "embellishment_effect_item_slot":"장식 아이템·부위",
    "temporary_enchant_weapon_hand":"임시 마부 무기 손",
    "gem_property_item":"보석 아이템 ID"
  };
  const pendingSource=(
    audit?.schema==="v213_source_join_audit_v1" && audit.families
  )?Object.entries(audit.families)
    .filter(([,entry])=>Number(entry.pending_rows)>0)
    .map(([key,entry])=>(joinLabels[key]||key)+" "+entry.pending_rows)
    .join(" · "):null;
  const joinText=pendingSource===null?
    " · DB Join Audit 없음(구형 카탈로그)":
    pendingSource?" · DB 연결 근거 보류(소스 행) "+pendingSource:
    " · DB 연결 근거 미해결 없음(조사 범위 한정)";
  const coverage=build.readiness?.profile_plan_suppliers;
  const coverageText=coverage?
    " · 계획 공급원 "+coverage.count+"/"+coverage.total+
    (coverage.adaptive_native_evidence_complete?"":" (adaptive Native 미완료)"):"";
  node.textContent=(scope==="execution"?"실행 세션의 환경 준비 기록 ":"계획의 환경 준비 기록 ")+(labels[build.status]||build.status)+
    " · 재사용 "+reused+" · 재구축 "+rebuilt+
    " · 변경 입력 "+changed+" · v213 artifact 재사용 "+hits+
    coverageText+joinText+" · 계획 단계 Native 0 · Network 0 (전체 준비 비용 아님)";
}
function showPlan(plan) {
  if(!plan?.plan) return;
  const o=Object.values(plan.plan.fixed_O).reduce((a,n)=>a+n,0);
  const environment=plan.environment_manifest;
  showEnvironmentBuild(plan.environment_build);
  const coverage=environment?.profile_supplier_coverage;
  const supplierText=coverage?
    " · 프로필 공급원 "+coverage.current_season_profile_supplier_count+
    "/"+coverage.contract_count+" (계획 경로; 전체 적응형 Native 미검증)":
    "";
  const environmentText=environment?
    " · 환경 "+environment.status+
    " · 미해결 "+(environment.unresolved_dependencies||[]).length+
    supplierText:
    "";
  if(!$("manual-t-mode").checked && !state.budgetPreviewDirty) {
    designBudgetTotal(number(plan.plan.final_T)+" rating · 검증된 계획");
    $("budget-preview-note").textContent="선택한 조건의 서버 계획 결과입니다. 입력 변경 시 다시 확인해야 합니다.";
  }
  setNotice("계산 준비 확인 · B "+number(plan.plan.base_B)+
    " + 고정 기름 O "+number(o)+" = 최종 T "+number(plan.plan.final_T)+
    " · 계획 Native 최대 "+plan.plan.native_limit+"회 (지금 실행 0회)"+
    (plan.plan.current_season_product?" · 새 시즌 대표장비 별도 세션":"")+
    (plan.static_cache_auto_used?" · 저장된 정적 캐시 자동 적용":"")+
    environmentText);
}
// A prior V291_RESULT.json can outlive a failed or interrupted resume.
// A saved result is still durable, but it is not the current invocation's
// completed observation when its worker ended blocked or never finished.
function recordedWorkerStatus(data){
  return data?.progress?.worker?.status||data?.progress?.status||"";
}
function longrunSavedResultDisplayable(data) {
  const worker=recordedWorkerStatus(data);
  return ["BUDGET_EXHAUSTED","PAUSED_USER_CANCEL","PAUSED_ELAPSED_BUDGET",
    "PAUSED_INVOCATION_NATIVE_BUDGET","PAUSED_CACHE_ONLY","PASS"].includes(worker);
}
function currentResultMatchesStatus(data,result,longrun){
  const worker=recordedWorkerStatus(data);
  if(!result||data.active||!data.result_ready)return false;
  if(longrun)return longrunSavedResultDisplayable(data)&&
    result.status===worker&&Number.isSafeInteger(result.completed_cases)&&
    result.completed_cases>0&&result.completed_cases===data.progress?.completed_jobs;
  return worker.startsWith("PASS")&&result.status?.startsWith("PASS");
}
function historicalExecutionLabel(data){
  const worker=recordedWorkerStatus(data);
  return data?.active?"실행 중":
    ["BLOCKED_OR_PARTIAL","PARTIAL_OR_BLOCKED"].includes(worker)?"실행 차단":
    ["RUNNING","QUEUED"].includes(worker)?"실행 중단":
    worker==="BUDGET_EXHAUSTED"?"탐색 상한 도달":
    worker.startsWith("PAUSED_")?"회차 중단":
    worker.startsWith("PASS")?"완료 기록":worker==="NOT_STARTED"?"계산 대기":"실행 상태 미확인";
}
function designRunDetails(compact){
  const el=$("design-run-details");if(!el)return;
  const mode=compact?"compact":"full";
  if(el.dataset.mode!==mode){el.dataset.mode=mode;el.open=!compact;}
  if(typeof designUpdateRunFold==="function")designUpdateRunFold();
}
// Lab62-R2: presentation only. The existing verified current-result detail mode
// is the completion authority; percentages or a historical result cannot certify it.
function designUpdateRunFold(toggleRequested=false){
  const card=$("lab62-run-card"),button=$("lab62-run-toggle"),top=$("lab62-run-top"),body=$("lab62-run-body");
  if(!card||!button||!top||!body)return;
  const notice=$("notice"),details=$("design-run-details"),status=$("run-label");
  const compact=Boolean(state.session&&state.runStatusKnown&&state.runResultReady&&
    !state.running&&!state.busy&&!state.cancelPending&&!state.executionStatusUncertain&&
    !state.pendingStartId&&!state.savedResultOnly&&!state.viewedSession&&
    !$("filled-result").hidden&&details.dataset.mode==="compact"&&
    status.dataset.lab62Kind==="complete"&&!notice.classList.contains("error"));
  const mode=compact?"compact":"full";
  const changed=card.dataset.runFoldMode!==mode||card.dataset.runFoldSession!==(state.session||"");
  const expanded=!compact||(changed?false:toggleRequested?button.getAttribute("aria-expanded")!=="true":button.getAttribute("aria-expanded")==="true");
  const focusWasInside=top.contains(document.activeElement)||body.contains(document.activeElement);
  card.dataset.runFoldMode=mode;card.dataset.runFoldSession=state.session||"";
  card.dataset.runFoldExpanded=String(expanded);
  button.hidden=!compact;button.setAttribute("aria-expanded",String(expanded));
  top.hidden=!expanded;body.hidden=!expanded;
  if(compact&&toggleRequested)details.open=expanded;
  if(compact){
    $("lab62-run-complete-label").textContent=status.textContent;
    $("lab62-run-count").textContent=$("progress-label").textContent;
    $("lab62-run-toggle-label").textContent=expanded?"상세 접기":"상세 보기";
  }
  // Only redundant, exact known routine notices are folded with the run.
  // Other notices and all diagnostic/recovery actions remain outside the fold.
  const routine=!notice.classList.contains("error")&&(
    /^기존 세션·입력 복원 성공 · [0-9a-f]{20} · 새 Native 계산 0회$/.test(notice.textContent)||
    ["로컬 SimC 작업 시작. 계산은 이 PC에서 수행됩니다.","최적화 준비 요청 종료 · 계산 상태를 확인합니다.","동일 세션 재개 요청됨."].includes(notice.textContent));
  card.dataset.runFoldRoutine=String(routine);
  if(compact&&!expanded&&focusWasInside&&currentView==="results")button.focus({preventScroll:true});
}
function renderProgress(data) {
  state.runStatusKnown=true;
  state.executionStatusUncertain=false;
  state.runResultReady=Boolean(data?.result_ready);
  state.longrunEnabled=Boolean(data?.enabled);
  state.longrunResultReady=Boolean(data?.enabled && data?.result_ready);
  // The existing server-side CANCEL flag is the authority after refresh.
  state.cancelPending=Boolean(data?.active && data?.cancel_requested);
  const p=data?.progress||{};
  // Status GET reads durable worker files. Avoid repeatedly reading unchanged
  // paused/blocked results; keep active Native at the original 1.4s cadence.
  // A queued worker is checked sooner so an imminent launch remains visible.
  const observedWorker=p.worker?.status||p.status||"NOT_STARTED";
  state.nextPassivePollAt=data?.active ? 0 : Date.now()+(
    ["RUNNING","QUEUED"].includes(observedWorker)?5000:15000);
  // A resumed v291 run may leave its previous V291_RESULT.json in place.
  // Do not present that older observation as the active run's final result.
  const previousResultOnly=data?.enabled===true ?
    !longrunSavedResultDisplayable(data):!recordedWorkerStatus(data).startsWith("PASS");
  state.savedResultOnly=Boolean(!data?.active&&data?.result_ready&&previousResultOnly);
  if(!state.viewedSession && (data?.active || !data?.result_ready || previousResultOnly)) {
    if(state.resultContextKey||!$("result-context").hidden)clearResultContext();
    $("filled-result").hidden=true;
    $("empty-result").hidden=false;
  }
  const n=Number(p.completed_jobs)||0,limit=Number(p.planned_jobs)||6;
  const pct=Number(p.progress_percent)||0;
  $("progress-label").textContent="평가 "+n+"회 · 최대 "+limit+"회";
  $("progress-pct").textContent=number(pct,0)+"%";
  $("progress-bar").style.width=Math.max(0,Math.min(100,pct))+"%";
  if(designUi.ready){const el=$("design-run-metrics"),facts=[];
    for(const [label,value] of [["측정 시도",p.native_attempts],["이번 회차 재사용",p.cache_hits],
      ["묶음 실행 요청",data.active?null:data.profileset_execution?.group_process_launch_intents]]){
      if(Number.isSafeInteger(value)&&value>=0)facts.push(designNode("span","",label+" "+number(value)));}
    el.replaceChildren(...facts);el.hidden=!facts.length;
  }
  const worker=p.worker?.status||p.status||"NOT_STARTED";
  // A failed resumed worker may stop before v094 overwrites old progress.
  // Show its NEW reason, rather than repeating an older Native error forever.
  const cancelled=!data.active && (worker==="CANCELLED_PARTIAL"||
                                      worker==="PAUSED_USER_CANCEL");
  // A sealed budget that reached the user-selected ceiling cannot advance.
  const finished=!data.active && state.longrunEnabled &&
    worker==="BUDGET_EXHAUSTED" && data.result_ready===true;
  const paused=!data.active && state.longrunEnabled &&
    (worker==="PAUSED_ELAPSED_BUDGET"||
     worker==="PAUSED_INVOCATION_NATIVE_BUDGET"||worker==="PAUSED_CACHE_ONLY");
  state.longrunCompleted=Boolean(finished);
  // After an interrupted Windows server/worker lifetime, the sealed worker
  // file can still say RUNNING or QUEUED while no OS worker is active.
  // Its stored N56 session remains resumable; never label it as idle.
  const interrupted=!data.active && state.longrunEnabled &&
    (worker==="RUNNING"||worker==="QUEUED");
  const blocked=["BLOCKED_OR_PARTIAL","PARTIAL_OR_BLOCKED"].includes(worker);
  const unknown=!data.active&&!blocked&&!cancelled&&!paused&&!interrupted&&
    worker!=="NOT_STARTED"&&worker!=="BUDGET_EXHAUSTED"&&!worker.startsWith("PASS");
  const status=data.active?worker:
    cancelled?"사용자 요청으로 중단 · 완료한 후보 보존 · 같은 세션 재개 가능":
    blocked?
      (p.worker?.status?(p.worker?.reason||worker):(p.worker?.reason||p.error||worker)):
      (p.error||p.worker?.reason||worker);
  const environment=data?.environment_manifest;
  const environmentText=environment?" · 환경 "+environment.status:"";
  showEnvironmentBuild(data?.environment_build,"execution");
  $("stage-text").textContent=state.cancelPending?
    (data.research_profileset_group_size?"중단 요청이 접수되었습니다. 현재 실행 중인 후보 또는 묶음이 끝나면 중단합니다. 완료된 계산은 보존됩니다.":"중단 요청이 접수되었습니다. 현재 후보의 계산이 끝나면 중단합니다. 완료된 계산은 보존됩니다."):
    data.active?"SimC에서 후보를 평가 중입니다. 현재 "+n+"회 완료 / 세션 상한 "+limit+"회 · 확정된 관측만 결과에 표시합니다.":
    interrupted?"작업자가 실행 중이지 않습니다 · 저장된 세션을 재개할 수 있습니다":
    ({BUDGET_EXHAUSTED:finished?"탐색 완료":"탐색 상한 도달 · 결과 확인 필요",PAUSED_USER_CANCEL:"중단됨 · 재개 가능",PAUSED_ELAPSED_BUDGET:"시간 제한 도달 · 재개 가능",PAUSED_INVOCATION_NATIVE_BUDGET:"중단된 계산 · 재개 가능",PAUSED_CACHE_ONLY:"캐시 조회 완료 · 재개 가능",NOT_STARTED:"계산 대기"})[worker]||status;
  if(state.longrunEnabled&&!data.active&&n===0&&(cancelled||paused))
    $("stage-text").textContent+=" · 아직 완료한 후보가 없습니다.";
  const diagnostic=data?.failure_diagnostic;
  if(state.longrunEnabled&&!data.active&&diagnostic){
    const stages={SESSION_PREPARE:"세션 준비",NATIVE_OR_REPLAY:"후보 실행·기존 결과 재검증",PORTABLE_IMPORT:"기존 결과 가져오기"};
    const guidance={
      WORKER_LAUNCH:"로컬 작업자 실행에 실패했습니다. Python 실행 환경과 작업자 로그를 확인하세요.",
      UNVERIFIED_ATTEMPT:"실행 기록은 있으나 검증 가능한 완료 영수증이 부족합니다. 해당 후보의 원본을 보존하고 확인하세요. 같은 실행을 자동 반복하지 않습니다.",
      CACHE_INTEGRITY:"기존 계산 기록과 입력 또는 결과가 일치하지 않습니다. 원본 세션을 보존하고 불일치 근거를 확인하세요.",
      SESSION_IDENTITY:"저장된 실행 조건과 현재 조건이 다릅니다. 기존 세션의 SimC·프로필·예산을 확인하세요. 무조건 시즌 환경을 다시 구축하지 마세요.",
      NATIVE_EXIT:"SimC가 오류 코드로 종료됐습니다. 해당 후보 폴더의 stderr.txt 및 작업자 로그에서 원문을 확인하세요.",
      NATIVE_TIMEOUT:"SimC 프로세스가 실행 시간 제한을 넘겼습니다. 작업자 로그와 남은 후보 파일을 확인하세요. 완료 영수증 없는 실행은 자동 반복하지 않습니다.",
      NATIVE_OUTPUT:"SimC 출력이 기존 검증 조건을 통과하지 못했습니다. JSON2·입력·작업자 로그를 확인하세요.",
      UNKNOWN:"현재 오류만으로 최초 원인을 확정할 수 없습니다. 작업자 로그에서 원문을 확인하세요."
    };
    const detail=guidance[diagnostic.category]||guidance.UNKNOWN;
    $("stage-text").textContent+=" · "+(stages[diagnostic.stage]?"실패 단계: "+stages[diagnostic.stage]+" · ":"")+
      detail+(diagnostic.code?" · 코드: "+diagnostic.code:"")+" · 로컬 로그: V293_WORKER.log";
  }
  if(unknown) $("stage-text").textContent+=" · 확인되지 않은 실행 상태입니다.";
  if(state.savedResultOnly)
    $("stage-text").textContent+=
      " · 이전 관측 파일은 보존되지만 이번 중단·차단 회차의 완료 결과는 아닙니다.";
  $("run-label").dataset.lab62Kind=data.active?"active":blocked?"blocked":unknown?"unknown":cancelled||paused||interrupted?"paused":finished||worker.startsWith("PASS")?"complete":"observed";
  $("run-label").textContent=state.cancelPending?"중단 요청됨":
    data.active?"진행 중":
    finished?"탐색 상한 완료 · 결과 저장":
    cancelled?"취소됨 · 재개 가능":
    paused?"회차 중단 · 재개 가능":
    interrupted?"실행 중단 · 재개 가능":
    blocked?"실행 차단":
    unknown?"실행 상태 미확인":
    worker==="BUDGET_EXHAUSTED"?"탐색 상한 도달 · 결과 확인 필요":
    state.longrunEnabled&&data.result_ready?"관측 결과 저장 · 재개 가능":
    data.result_ready&&worker.startsWith("PASS")?"완료":"대기";
  if(data.active||!data.result_ready||!((worker==="BUDGET_EXHAUSTED"&&finished)||worker.startsWith("PASS"))||diagnostic||state.savedResultOnly)designRunDetails(false);
  buttonState(Boolean(data.active),Boolean(data.result_ready));
  if(progressWorkspace160?.owner==="ordinary"&&progressWorkspace160.id===state.session){
    const verified=Number.isSafeInteger(p.completed_jobs)&&Number.isSafeInteger(p.planned_jobs)&&p.completed_jobs>=0&&p.planned_jobs>0&&p.completed_jobs<=p.planned_jobs;
    const facts=data.enabled===true?[["확정 탐색 방식",data.research_cubic24===true?"Cubic64":"기존 적응형"],["확정 묶음 실행",data.research_profileset_group_size?"최대 "+data.research_profileset_group_size+"개":"미사용"],...(data.research_profileset_group_size?[["확정 보고서","경량"]]:executionFacts160(progressWorkspace160.controls).filter(([k])=>k.endsWith("보고서")))]:executionFacts160(progressWorkspace160.controls);
    if(data.enabled===true&&Number.isInteger(data.research_parallel_workers))facts.push(["확정 CPU 작업자(논리 코어 수)",data.research_parallel_workers+"개"]);
    updateProgress160("ordinary",state.session,{visible:!finished&&!(!data.active&&worker.startsWith("PASS")&&data.result_ready),active:Boolean(data.active),paused:cancelled||paused||interrupted,headline:$("run-label").textContent,count:verified?p.completed_jobs:null,limit:verified?p.planned_jobs:null,actualCubic:data.research_cubic24===true,stage:$("stage-text").textContent,facts,evidence:"서버에서 확인된 실행 방식과 요청 보고서를 구분해 표시합니다.",canStop:!$("cancel-btn").disabled,canResume:!$("resume-btn").disabled});
  }
}
function resultContextKey(payload) {
  const best=payload?.user_result?.observed_first_choice;
  if(!best||typeof payload.scout_iterations_per_CHMV!=="number"||
     payload.session_id!==(state.viewedSession||state.session))return null;
  return JSON.stringify([payload.session_id,payload.native_calls_cumulative,
    best.absolute_rating_T,best.observed_dps_mean,best.simc_sem]);
}
function clearResultContext(){
  const allocation=$("joint-result-options");
  if(allocation){$("result-context").before(allocation);allocation.replaceChildren();allocation.hidden=true;}
  state.resultContextKey=null;
  state.resultExportSelection=null;
  $("result-best-export").hidden=true;$("result-best-export").disabled=false;
  $("result-export-status").textContent="";
  state.resultContextRequest=(state.resultContextRequest||0)+1;
  $("result-context").hidden=true;$("design-context-details").open=false;$("design-context-details").hidden=true;
  $("design-context-summary").replaceChildren();$("design-context-summary").hidden=true;
  $("design-context-icons").replaceChildren();$("design-context-icons").hidden=true;
  $("result-context-load").hidden=true;
  $("design-context-unavailable").hidden=false;
  $("result-context-rows").replaceChildren();
  $("result-context-status").textContent="";
  $("result-context-load").disabled=false;
}
function renderResultContextState(payload){
  const key=resultContextKey(payload);
  if(state.resultContextKey!==key){
    clearResultContext();state.resultContextKey=key;
    state.designContextAttempted=null;
  }
  $("result-context").hidden=!key;
  $("design-context-unavailable").hidden=Boolean(key);
  if(currentView==="results")designEnsureResultContext();
}
function designEnsureResultContext(){
  if(state.resultContextKey&&!$("filled-result").hidden&&state.designContextAttempted!==state.resultContextKey){
    state.designContextAttempted=state.resultContextKey;void loadResultContext();
  }
}
function acceptedInputChoiceRows(doc){
  const projection=doc?.accepted_input_choices;
  if(projection?.source!=="RECEIPT_BOUND_NATIVE_INPUT"||
     projection.independent_effect_verification!==false)return null;
  return designSlotOrder.map(([key,label])=>{
    const row=projection.choices?.[key];
    const token=typeof row?.token==="string"&&/^[A-Za-z0-9_]{1,90}$/.test(row.token)?row.token:null;
    const id=Number.isSafeInteger(row?.item_id)&&row.item_id>0&&row.item_id<=999999999?row.item_id:null;
    let value="입력 근거 미확인";
    if(key==="flask"||key==="potion"){
      if(row?.state==="INPUT_DISABLED"&&token==="disabled")value="미사용 (disabled)";
      else if(row?.state==="INPUT_TOKEN"&&token&&token!=="source_default"&&token!=="disabled")value=token;
    }else if(key.startsWith("trinket")){
      if(row?.state==="INPUT_ITEM"&&id)value="ItemID "+id;
    }else if(row?.state==="INPUT_EXPLICIT_EMBELLISHMENT"&&id&&token&&
             typeof row.slot==="string"&&Object.hasOwn(slotNames,row.slot)){
      value=token+" · "+slotNames[row.slot]+" · ItemID "+id;
    }else value="명시 장식 미확인 · 고유 장식 여부 미확인";
    return [label,value];
  });
}
function renderResultContext(doc){
  const root=$("result-context-rows");root.replaceChildren();
  const show=v=>v===null||v===undefined?"기록 없음":v===""?"빈 입력":
    v==="disabled"?"미사용 (disabled)":String(v);
  const section=(title,rows)=>{
    const heading=document.createElement("h3");heading.textContent=title;
    const list=document.createElement("dl");
    for(const [label,value] of rows){
      const dt=document.createElement("dt"),dd=document.createElement("dd");
      dt.textContent=label;dd.textContent=show(value);list.append(dt,dd);
    }
    root.append(heading,list);
  };
  const u=doc.user,ch=u.character,p=doc.profile_settings;
  // Same already authenticated saved-context response, never the draft.
  const summary=$("design-context-summary"),dl=document.createElement("dl");
  summary.replaceChildren();
  for(const [label,value] of [["게임 빌드",doc.game_build],["전문화",classLabel(ch.class)+" · "+specLabel(ch.class+"/"+ch.spec)],
      ["종족",displayRace(p.race??ch.race)],["목표 ilvl",u.target.ilevel],
      ["대상 수",p.desired_targets],["전투 시간(초)",p.max_time]]){
    dl.append(designNode("dt","",label),designNode("dd","",show(value)));
  }
  const talent=designNode("dd"),copy=designNode("button","btn secondary context-copy","복사");copy.type="button";
  copy.disabled=typeof p.talents!=="string"||!p.talents;copy.setAttribute("aria-label","저장된 실제 특성 코드 복사");
  const copyStatus=designNode("span","context-copy-status");copyStatus.setAttribute("role","status");
  copy.addEventListener("click",async()=>{try{await navigator.clipboard.writeText(p.talents);copyStatus.textContent="복사 완료";}catch{const t=document.createElement("textarea");t.value=p.talents;t.className="context-copy-buffer";document.body.append(t);t.select();try{copyStatus.textContent=document.execCommand("copy")?"복사 완료":"복사 실패";}catch{copyStatus.textContent="복사 실패";}finally{t.remove();copy.focus();}}});
  talent.append(copy,copyStatus);dl.append(designNode("dt","","특성 코드"),talent);
  summary.append(dl);summary.hidden=false;$("design-context-details").hidden=false;
  // Display the accepted result's allocation next to the saved condition summary.
  if($("joint-result-options"))summary.after($("joint-result-options"));
  section("캐릭터·목표",[
    ["전문화",classLabel(ch.class)+" · "+specLabel(ch.class+"/"+ch.spec)],
    ["종족",displayRace(p.race??ch.race)],
    ["목표 ilvl",u.target.ilevel],["최종 CHMV 입력",u.target.final_T??"자동"],
    ["단일 스탯 최대 비중",u.max_single_stat_percent==null?null:u.max_single_stat_percent+"%"],
    ["게임 빌드",doc.game_build],["SimC revision",doc.revision],
    ["Native 보고 revision",doc.simc_reported_revision]
  ]);
  const itemSummary=rows=>Array.isArray(rows)?(rows.map(x=>(slotNames[x.slot]||x.slot)+
    " #"+x.item_id+(x.ilevel?" · ilvl "+x.ilevel:"")).join(" / ")||"미선택"):null;
  const accepted=acceptedInputChoiceRows(doc);
  if(accepted)section("관측 1순위의 실제 실행 입력 (발동 인증 아님)",[
    ...accepted,["장식 범위","명시적 장식 옵션만 확인 · 고유 장식/보너스 효과 미분류"]
  ]);
  section("사용자 장비 선택 (저장 요청)",[
    ["특수효과 장비",itemSummary(u.special_items)],
    ["장식 제작장비",itemSummary(u.embellishments)],
    ["기름 적용 손",Array.isArray(u.oil_hands)?u.oil_hands.map(k=>slotNames[k]||k).join(" · ")||"미사용":null]
  ]);
  section("실제 SimC 전투·소모품 입력",[
    ["전투 유형",p.fight_style],["대상 수",p.desired_targets],
    ["전투 시간(초)",p.max_time],["시간 변동",p.vary_combat_length],
    ["시간 고정",p.fixed_time],["공격대 버프",p.optimal_raid],
    ["기본 APL",p.default_actions],
    ["외부 마력 주입 공급",p["external_buffs.pool"]],
    ["음식",p.food],["영약",p.flask],
    ["전투 물약",p.potion],["증강 룬",p.augmentation],["무기 기름",p.temporary_enchant],
    ...(doc.applied_season_modules?.length?[]:[["옴니움 장서 (이전 형식)",p.omnium_talents]])
  ]);
  if(Array.isArray(doc.applied_season_modules)&&doc.applied_season_modules.length)
    section("시즌 특수 콘텐츠 · 실제 실행 입력",doc.applied_season_modules.flatMap(m=>
      Object.entries(m.assignments||{}).map(([key,value])=>[m.module_key+" · "+key,value]).concat(
        m.definition_id?.startsWith("local_input_")?[["사용자 정의 입력 · CHMV","기존 예산 외 정적 rating 추가 없음 가정 (독립 검증 아님)"]]:[])));
  section("실제 장비 입력 (보석·마부·장식 옵션 포함)",
    [["티어 구성",doc.configured_tier_pieces?.map(t=>{
       const line=doc.equipment?.[t.slot];
       const original=typeof line==="string"?line.match(/(?:^|,)redirected_base_stats=([1-9][0-9]*)(?:,|$)/):null;
       return (slotNames[t.slot]||t.slot)+" #"+t.item_id+
         (original?" (촉매 변환 · 원본 #"+original[1]+")":"");
     }).join(" · ")??null],
     ...Object.entries(doc.equipment).map(([k,v])=>[
       k==="trinket1"?"장신구 1":k==="trinket2"?"장신구 2":slotNames[k]||k,v])]);
  const r=doc.user_result,best=r.observed_first_choice;
  const budget=doc.saved_budget_context;
  if(budget?.source==="V435_BOUND_FINAL_SCENARIO_AND_ACCEPTED_RESULT"&&
     ["AUTO_ILEVEL","MANUAL_FINAL_T"].includes(budget.mode)&&
     ["base_B","final_T","J","F","residual_B_minus_J_F"].every(k=>
       Number.isSafeInteger(budget[k])&&budget[k]>=0)&&
     budget.base_B===r.base_B&&budget.final_T===r.final_T&&
     budget.residual_B_minus_J_F+budget.J+budget.F===budget.base_B&&
     statOrder.every(([k])=>Number.isSafeInteger(budget.fixed_O?.[k])&&
       budget.fixed_O[k]>=0&&budget.fixed_O[k]===r.fixed_O?.[k])&&
     budget.base_B+statOrder.reduce((sum,[k])=>sum+budget.fixed_O[k],0)===budget.final_T){
    const auto=budget.mode==="AUTO_ILEVEL";
    section("확정된 세션 예산 구성",[
      ["예산 기준",auto?"목표 ilvl · 대표장비 참조 예산":"사용자 지정 최종 T"],
      [auto?"유효 G 예산 (마부 E 포함)":"J/F 제외 잔여 B (실측 G 아님)",number(budget.residual_B_minus_J_F)],
      ["보석 J",number(budget.J)],["영약 F",number(budget.F)],
      ["기본 B",number(budget.base_B)],
      ["기름 O",number(statOrder.reduce((sum,[k])=>sum+budget.fixed_O[k],0))],
      ["최종 T",number(budget.final_T)],
      ["근거 범위",auto?"참조 G는 반올림된 값일 수 있음 · 교체 장비별 차이 및 E/L 개별 수치 미분리":
        "수동 T에서 O를 한 번 제외한 B · G 실측 또는 추가 가산 아님"]
    ]);
  }
  // This is saved receipt evidence, not the current draft or a new
  // browser-side budget. Keep policy T and actual static input distinct.
  const external=doc.external_trinkets,combined=doc.native_static_rating_including_known_trinkets;
  if(external?.outside_T===true&&Array.isArray(external.slots)&&external.slots.length===2&&
     ["trinket1","trinket2"].every(slot=>external.slots.filter(x=>x?.slot===slot).length===1)&&
     external.slots.every(x=>Number.isSafeInteger(x.item_id)&&x.item_id>0&&
       (x.observed_vector===null||statOrder.every(([k])=>
         Number.isSafeInteger(x.observed_vector?.[k])&&x.observed_vector[k]>=0)))&&
     Array.isArray(external.unknown_slots)&&
     ["trinket1","trinket2"].every(slot=>external.unknown_slots.includes(slot)===
       (external.slots.find(x=>x.slot===slot).observed_vector===null))&&
     external.unknown_slots.length===external.slots.filter(x=>x.observed_vector===null).length&&
     statOrder.every(([k])=>Number.isSafeInteger(external.known_vector?.[k])&&
       external.known_vector[k]>=0&&external.known_vector[k]===
         external.slots.reduce((sum,x)=>sum+(x.observed_vector?.[k]??0),0)&&
       Number.isSafeInteger(combined?.[k])&&combined[k]===
         best.absolute_rating_T[k]+external.known_vector[k])){
    const formatVector=v=>statOrder.filter(([k])=>v[k]>0).map(([k,label])=>
      label+" "+number(v[k])).join(" · ")||"분류된 CHMV 0";
    section("장신구 고정 스탯 · T 외부",[
      ...["trinket1","trinket2"].map((slot,i)=>{
        const row=external.slots.find(x=>x.slot===slot);
        return ["장신구 "+(i+1)+" · #"+row.item_id,row.observed_vector===null?
          "정적 스탯 미확정 · 추가 반영 없음":formatVector(row.observed_vector)];
      }),
      ["확인된 외부 고정치",formatVector(external.known_vector)],
      ["정적 입력 합계 (확인분 포함)",number(statOrder.reduce((sum,[k])=>sum+combined[k],0))],
      ["근거 범위",external.unknown_slots.length?
        "미확정 항목은 실제 0을 의미하지 않음 · 사용자 T는 그대로":
        "캐시에 분류된 정적 rating만 포함 · 사용자 T 및 효과 계산과 별개"]
    ]);
  }
  section("관측 1순위 실행 기록",[
    ["최종 CHMV",number(r.final_T)],["기본 B",number(r.base_B)],
    ...statOrder.map(([k,label])=>[label,number(best.absolute_rating_T[k])+
      " ("+number(best.percent_of_final_T[k],2)+"%)"]),
    ["iterations",doc.candidate.iterations],["실제 DPS 샘플",doc.candidate.samples],
    ["누적 DPS Native 호출",doc.native_calls_cumulative],
    ["DPS",number(best.observed_dps_mean,1)],["SEM",number(best.simc_sem,2)]
  ]);
}
async function loadResultContext(){
  const key=state.resultContextKey,id=state.viewedSession||state.session;
  const historical=Boolean(state.viewedSession);
  if(!key||$("filled-result").hidden)return;
  const epoch=state.pollEpoch;
  const button=$("result-context-load"),status=$("result-context-status");
  if(button.disabled)return;
  const request=state.resultContextRequest=(state.resultContextRequest||0)+1;
  const sameRequest=()=>state.resultContextRequest===request&&
    (state.viewedSession||state.session)===id&&state.resultContextKey===key;
  const current=()=>sameRequest()&&(historical||state.pollEpoch===epoch)&&!$("filled-result").hidden;
  button.disabled=true;status.textContent="저장된 관측 기록 확인 중…";
  try{
    const doc=await api("/api/v1/sessions/"+id+"/longrun/result-context");
    if(!current())return;
    if(doc.schema!=="v959_saved_result_context_v1"||
       resultContextKey(doc)!==key)
      throw Error("V959_RESULT_CONTEXT_CHANGED");
    renderResultContext(doc);
    const exportable=/^[a-f0-9]{64}$/.test(doc.candidate?.case_key||"")&&
      Number.isSafeInteger(doc.native_calls_cumulative);
    state.resultExportSelection=exportable?{caseKey:doc.candidate.case_key,
      nativeCalls:doc.native_calls_cumulative}:null;
    $("result-best-export").hidden=!exportable;
    status.textContent="";button.hidden=true;
    void designSavedContextIcons(doc,id,current);
  }catch(error){
    if(!current())return;
    $("result-context-rows").replaceChildren();
    // The accepted result can still contain allocation evidence when the
    // independent detailed-context request fails. Do not hide that evidence.
    if($("joint-result-options"))$("result-context").before($("joint-result-options"));
    $("design-context-summary").replaceChildren();$("design-context-summary").hidden=true;$("design-context-details").hidden=true;
    state.resultExportSelection=null;$("result-best-export").hidden=true;
    status.textContent="실행 조건을 확인하지 못했습니다.";button.hidden=false;
  }finally{if(sameRequest()){button.disabled=false;if(!current()&&$("design-context-summary").hidden){status.textContent="실행 조건을 다시 확인할 수 있습니다.";button.hidden=false;}}}
}
async function exportBestResult(){
  const key=state.resultContextKey,id=state.viewedSession||state.session;
  const selection=state.resultExportSelection;
  const button=$("result-best-export"),status=$("result-export-status");
  if(!key||!selection||button.hidden||button.disabled)return;
  const request=state.resultContextRequest;
  const current=()=>state.resultContextRequest===request&&state.resultContextKey===key&&
    (state.viewedSession||state.session)===id&&state.resultExportSelection===selection;
  button.disabled=true;status.textContent="저장된 1순위 기록 확인 중…";
  try{
    const query=new URLSearchParams({case_key:selection.caseKey,native_calls:String(selection.nativeCalls)});
    const response=await fetch("/api/v1/sessions/"+id+"/longrun/export-best?"+query,
      {headers:{"Accept":"application/zip","x-simc-local-token":state.token},cache:"no-store",credentials:"same-origin"});
    if(!response.ok){
      let code="";try{code=(await response.json())?.detail?.code;}catch{}
      throw Error(code||"RESULT_EXPORT_FAILED");
    }
    if(!response.headers.get("content-type")?.startsWith("application/zip"))
      throw Error("RESULT_EXPORT_FAILED");
    const blob=await response.blob();
    if(!current())return;
    const url=URL.createObjectURL(blob),link=document.createElement("a");
    try{link.href=url;link.download="SSfindout-"+id+"-best.zip";
      document.body.appendChild(link);link.click();}
    finally{link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
    status.textContent="다운로드 요청 완료 · 원본에는 캐릭터 정보와 로컬 경로가 포함될 수 있습니다.";
  }catch(error){
    if(!current())return;
    const messages={RESULT_EXPORT_RUNNING:"실행 종료 후 다시 저장해 주세요.",
      V959_RESULT_CONTEXT_CHANGED:"결과가 변경되었습니다. 최신 결과를 다시 확인해 주세요.",
      RESULT_EXPORT_NATIVE_MISSING:"저장된 SimC JSON2가 없습니다.",
      RESULT_EXPORT_NATIVE_HASH_MISMATCH:"저장된 JSON2가 원래 기록과 일치하지 않습니다.",
      RESULT_EXPORT_SIZE_LIMIT:"저장된 JSON2가 내보내기 크기 한도를 초과합니다."};
    status.textContent=messages[error.message]||"저장된 기록을 내보낼 수 없습니다.";
  }finally{if(current())button.disabled=false;}
}
// Read-only presentation cache: exact saved install identity, not draft.
const designContextMediaCache=new Map();
async function designSavedContextIcons(doc,id,current){
  const root=$("design-context-icons");
  const p=doc.profile_settings,u=doc.user;
  const rows=[{label:"영약",token:p.flask},{label:"전투 물약",token:p.potion},{label:"무기 기름",token:p.temporary_enchant}];
  const itemId=x=>{
    const line=doc.equipment?.[x.slot];if(typeof line!=="string")return null;
    const m=line.match(/(?:^|,)id=([1-9][0-9]*)(?:,|$)/);
    if(m&&Number(m[1])===x.item_id)return x.item_id;
    const redirected=line.match(/(?:^|,)redirected_base_stats=([1-9][0-9]*)(?:,|$)/);
    // Use the selected special source icon only when the accepted profile
    // explicitly redirects that item into the actual configured tier slot.
    if(m&&redirected&&Number(redirected[1])===x.item_id&&
       doc.configured_tier_pieces?.some(t=>t.slot===x.slot&&t.item_id===Number(m[1])))return x.item_id;
    return null;
  };
  const groups=[{label:"소모품",items:rows},{label:"장신구",items:(u.trinkets||[]).map(x=>({label:slotNames[x.slot]||x.slot,id:itemId(x)}))},{label:"특수효과",items:(u.special_items||[]).map(x=>({label:slotNames[x.slot]||x.slot,id:itemId(x)}))}];
  function draw(media){if(!current())return;root.replaceChildren();root.hidden=false;
    for(const group of groups){const line=designNode("div","context-icon-row"),label=designNode("span","context-icon-label",group.label),items=designNode("div","context-icon-items");line.append(label,items);
      if(!group.items.length)items.append(designNode("span","hint","미선택"));
      for(const x of group.items){const name=media?.choice_names_ko?.[x.id]||media?.names_ko?.[x.id]||x.token||(x.id?"ItemID "+x.id:"기록 없음"),src=media?.icons?.[x.id]||media?.choice_icons?.[x.id];
        const box=designNode("span","context-icon");box.title=x.label+" · "+name;box.setAttribute("aria-label",box.title);box.tabIndex=0;
        if(typeof src==="string"&&/^https:\/\/render\.worldofwarcraft\.com\/[a-z]{2}\/icons\/(?:18|36|56|64|128)\/[a-z0-9_/-]+\.(?:jpg|png|webp)$/.test(src)){const img=document.createElement("img");img.alt=box.title;img.referrerPolicy="no-referrer";img.src=src;img.addEventListener("error",()=>{box.replaceChildren("?");},{once:true});box.append(img);}else box.textContent=x.token==="disabled"?"–":"?";
        items.append(box);
      }root.append(line);
    }
  }
  draw(null);
  try{
    const inputs=await api("/api/v1/sessions/"+id+"/inputs");
    if(!current()||inputs.session_id!==id||inputs.installed_season_game_build!==doc.game_build||inputs.user?.target?.ilevel!==u.target.ilevel||!/^([a-f0-9]{64})$/.test(inputs.installed_manifest_sha256||""))return;
    const params=new URLSearchParams({game_build:doc.game_build,target_ilevel:String(u.target.ilevel),installed_manifest_sha256:inputs.installed_manifest_sha256});
    const key=params.toString();let cached=designContextMediaCache.get(key);
    if(!cached){cached=Promise.all([api("/api/v1/season-item-icons?"+key+"&include_choices=true"),api("/api/v1/season-option-catalog?"+key),api("/api/v1/verified-oil-loadouts?ilevel="+encodeURIComponent(u.target.ilevel)+"&game_build="+encodeURIComponent(doc.game_build))]);designContextMediaCache.set(key,cached);if(designContextMediaCache.size>8)designContextMediaCache.delete(designContextMediaCache.keys().next().value);}
    let media,catalog,oils;try{[media,catalog,oils]=await cached;}catch(e){designContextMediaCache.delete(key);throw e;}
    if(!current())return;
    const cov=media.presentation_coverage;if(media.schema!=="v665_official_blizzard_item_media_icons_v1"||cov?.game_build!==doc.game_build||cov?.installed_manifest_sha256!==inputs.installed_manifest_sha256||String(cov?.target_ilevel)!==String(u.target.ilevel))return;
    const flask=oils.game_build===doc.game_build&&String(oils.target_ilevel)===String(u.target.ilevel)?oils.verified_flasks?.find(x=>x.physical_item_id===inputs.verified_user_variant?.flask_item_id&&x.simc_input_token===p.flask):null;
    if(flask)rows[0].id=flask.physical_item_id;
    const pot=catalog.season_build===doc.game_build&&catalog.installed_manifest_sha256===inputs.installed_manifest_sha256&&catalog.installed_optional_consumable_choices?.installed_manifest_sha256===inputs.installed_manifest_sha256?catalog.installed_optional_consumable_choices.items?.filter(x=>x.kind==="potion"&&x.simc_token===p.potion)||[]:[];if(pot.length===1)rows[1].id=pot[0].item_id;
    const oilProof=oils.game_build===doc.game_build&&String(oils.target_ilevel)===String(u.target.ilevel)?
      (oils.items||[]).find(x=>x.installed_manifest_sha256===inputs.installed_manifest_sha256||
        x.verified_variants?.some(v=>v.installed_manifest_sha256===inputs.installed_manifest_sha256)):null;
    const hands=Object.entries(inputs.verified_oil_item_ids_by_hand||{}).filter(([hand,item])=>
      oilProof?.selected_oil_item_ids_by_hand?.[hand]===item&&
      typeof p.temporary_enchant==="string"&&p.temporary_enchant.includes(hand+":"));
    if(hands.length){rows.splice(2,1,...hands.map(([hand,item])=>({label:"무기 기름 · "+(slotNames[hand]||hand),id:item,token:p.temporary_enchant})));}
    draw(media);
  }catch{/* Missing evidence stays explicitly unknown. */}
}
// Project the already recorded comparison, not a new statistical decision.
function selectedPair95Presentation(payload) {
  const r=payload.user_result,p=payload.confirmed_selected_pair_95;
  const insufficient={label:"비교 근거 부족",detail:""};
  if(r.selected_pair_95_only!==true || !p ||
     p.schema!=="v291_selected_confirmed_pair_approx95_v1" ||
     p.comparison_scope!=="SELECTED_CONFIRMED_PAIR_ONLY") {
    // Legacy results may retain a verdict but not the actual pair/seed proof.
    return {...insufficient,detail:r.confirmation_pair_direction_supported_at_95===true
      ?" · 저장된 방향 지지 기록은 있으나 확인 쌍·seed 근거 미확인":""};
  }
  const keys=statOrder.map(([key])=>key);
  const vector=v=>v && keys.every(k=>Number.isSafeInteger(v[k])&&v[k]>=0);
  const sum=v=>keys.reduce((n,k)=>n+v[k],0);
  const first=p.first_target,second=p.second_target,o=r.fixed_O;
  if(!vector(first)||!vector(second)||!vector(o)||
     !Number.isSafeInteger(r.base_B)||r.base_B<=0||
     sum(first)!==r.base_B||sum(second)!==r.base_B||
     r.base_B+sum(o)!==r.final_T||keys.every(k=>first[k]===second[k]))
    return insufficient;
  // Both pair vectors are in B; show the final T ratings using the same O once.
  const show=v=>keys.map(k=>number(v[k]+o[k])).join("/");
  const detail=" · 확인 후보 (치명/가속/특화/유연, 최종 rating): "+
    show(first)+" ↔ "+show(second);
  if(p.distinct_simc_seeds_observed!==true ||
     typeof p.pairwise_direction_supported!=="boolean")
    return {...insufficient,detail:detail+" · 독립 seed 근거 부족"};
  return {label:p.pairwise_direction_supported
    ?"선택된 두 후보의 방향 지지":"우열 미확정",
    detail:detail+" · 선택 쌍만 95% 근사 비교 (다중선택 보정 없음)"};
}
// Presentation only: exact existing material fraction, never a new optimizer
// or a confidence decision. Return null for legacy or incomplete evidence.
function materialAlternativeGroups(r){
  const rows=r.material_near_alternatives, B=r.base_B, T=r.final_T,
    fraction=r.material_threshold_B_fraction, keys=statOrder.map(([k])=>k);
  if(!Array.isArray(rows)||rows.length<2||!Number.isSafeInteger(B)||B<=0||
     !Number.isSafeInteger(T)||T<B||typeof fraction!=="number"||
     !Number.isFinite(fraction)||fraction<=0||fraction>1)return null;
  const vector=v=>v&&keys.every(k=>Number.isSafeInteger(v[k])&&v[k]>=0);
  const sum=v=>keys.reduce((n,k)=>n+v[k],0);
  const O=r.fixed_O,best=r.observed_first_choice?.absolute_rating_T;
  if(!vector(O)||!vector(best)||sum(O)!==T-B||sum(best)!==T||
     keys.some(k=>best[k]<O[k]))return null;
  // The same O is fixed for every candidate, so T-vector differences equal
  // B-vector differences. The denominator is always B, never T.
  const distance=(a,b)=>keys.reduce((n,k)=>n+Math.abs(a[k]-b[k]),0)/2;
  const threshold=Math.ceil(B*fraction), seen=new Set([keys.map(k=>best[k]).join("/")]);
  if(threshold<=1)return null;
  let previous=Infinity;
  for(const row of rows){
    const v=row?.absolute_rating_T;
    if(!vector(v)||sum(v)!==T||keys.some(k=>v[k]<O[k])||
       !Number.isFinite(row.observed_dps_mean)||row.observed_dps_mean<=0||
       row.observed_dps_mean>previous||distance(v,best)<threshold||
       !["OBSERVED_NEAR_BUT_LOWER_AT_95","OBSERVED_NEAR_UNRESOLVED_AT_95"].includes(row.pairwise_95_label))
      return null;
    const key=keys.map(k=>v[k]).join("/");
    if(seen.has(key))return null;
    seen.add(key);previous=row.observed_dps_mean;
  }
  const groups=[];
  for(const [index,row] of rows.entries()){
    let nearest=null,minimum=threshold;
    for(const group of groups){
      const d=distance(row.absolute_rating_T,rows[group.representative].absolute_rating_T);
      if(d<minimum){nearest=group;minimum=d;}
    }
    if(nearest)nearest.members.push({index,distance:minimum});
    else groups.push({representative:index,members:[]});
  }
  return groups;
}
let alternativePresentationSession=null,alternativePresentationAll=false;

function jointAllocationLabels(candidate){
  const w=candidate?.joint?.allocation;
  if(!w||!Array.isArray(w.options))return [];
  const rows=[...(state.oilCatalog?.verified_flasks||[]),...(state.oilCatalog?.flask_preparation_source?.items||[])];
  return w.options.map(opt=>{
    const ratings=Array.isArray(opt.rating)?opt.rating:[];
    const stats=statOrder.map(([,label],i)=>ratings[i]>0?label+" +"+number(ratings[i]):null).filter(Boolean).join(" · ");
    if(opt.owner==="flask"){
      const source=rows.find(r=>r.simc_input_token===opt.token);
      const name=source?.official_name_ko||source?.source_name||"";
      return {label:"영약",value:[name,stats].filter(Boolean).join(" · ")||opt.token,stats,token:opt.token};
    }
    return {label:slotNames[opt.owner]||opt.owner,value:stats,stats,token:opt.token};
  });
}
function renderJointAllocation(candidate,scope){
  const root=$("joint-result-options");if(!root)return;
  root.replaceChildren();const rows=jointAllocationLabels(candidate);root.hidden=!rows.length;
  if(!rows.length)return;
  root.append(designNode("h4","","관측 1순위 배정"));
  const list=designNode("dl","joint-result-list");
  for(const item of rows){
    const label=designNode("dt","",item.label);
    const value=designNode("dd","",item.stats||(item.token==="disabled"?"미사용":"스탯 기록 없음"));
    value.title=item.token;
    list.append(label,value);
  }
  root.append(list);
  if(Number.isInteger(scope?.verified_tuple_count)&&Number.isInteger(scope?.pending_count)){
    const label="검증된 배정 조합 "+number(scope.verified_tuple_count)+"개"+
      (scope.pending_count?" · 보류 증거 "+number(scope.pending_count)+"건 제외":"");
    root.append(designNode("small","hint",label));
  }
}
function renderResult(payload,scope="") {
  const r=payload.user_result;
  if(r.confidence_level!==0.95||r.global_optimum_proven!==false)
    throw Error("ONLY_95_RESULT_ALLOWED");
  const comparison=selectedPair95Presentation(payload);
  const warning=$("result-panel").querySelector(".result-warning");
  if(warning) warning.textContent="관측 1순위 · 전역 최적해 입증 아님"+
    comparison.detail+
    (scope==="saved"?" · 이전 저장 관측 · 이번 실행 완료 결과 아님":"")+
    (state.viewedSession?" · 저장된 과거 계산 기준":
      state.budgetPreviewDirty?" · 현재 입력이 변경됨: 이 결과는 이전 세션 기준":"");
  const scopeNode=$("design-result-scope");
  if(scopeNode)scopeNode.textContent=["전역 최적성 미입증",
    scope==="saved"?"이전 저장 관측 · 이번 실행 완료 결과 아님":"",
    state.viewedSession?"저장된 과거 계산 기준":state.budgetPreviewDirty?"현재 입력과 다른 계산 조건":""].filter(Boolean).join(" · ");
  const best=r.observed_first_choice;
  const total=r.final_T;
  $("dps").textContent=number(best.observed_dps_mean,1);
  $("sem").textContent=number(best.simc_sem,2);
  if(scope!=="saved" && !state.viewedSession && !$("manual-t-mode").checked && !state.budgetPreviewDirty) {
    designBudgetTotal(number(total)+" rating · 검증된 세션");
    $("budget-preview-note").textContent="현재 표시된 값은 이 세션의 확정된 T입니다. 입력을 변경하면 재검증해야 합니다.";
  }
  $("budget").textContent="최종 보조능력치 합계 "+number(total)+" rating (기름 포함)";
  if(designUi.ready){const band=$("design-result-band");band.replaceChildren();band.hidden=true;}
  const statValues=statOrder.map(([key])=>Number(best.absolute_rating_T[key]));
  const maxRating=Math.max(...statValues),minRating=Math.min(...statValues);
  const axisMax=Number.isFinite(maxRating)&&maxRating>0?Math.ceil(maxRating/100)*100:100;
  $("design-stat-axis").textContent="공통 눈금 0–"+number(axisMax)+" rating";
  const bars=$("stat-bars");bars.replaceChildren();
  for(const [key,label,color] of statOrder){
    const value=best.absolute_rating_T[key],pct=best.percent_of_final_T[key];
    const container=document.createElement("div");
    const head=document.createElement("div");head.className="stat-heading";
    const name=document.createElement("span");name.className="stat-label";
    const dot=document.createElement("span");dot.className="stat-dot";dot.style.backgroundColor=color;
    name.append(dot,document.createTextNode(label));
    const val=document.createElement("span");
    val.className="result-stat-value";
    val.textContent=number(value);
    const percent=designNode("span","result-stat-percent",number(pct,2)+"%");
    head.append(name,val,percent);
    const numericValue=Number(value);
    container.className="result-stat-column";
    if(maxRating>minRating&&Number.isFinite(numericValue)){
      const extreme=numericValue===maxRating?"최고":numericValue===minRating?"최저":"";
      if(extreme){container.dataset.extreme=extreme;name.append(designNode("span","stat-extreme",extreme));}
    }
    const line=document.createElement("div");line.className="stat-line";line.setAttribute("aria-hidden","true");
    const fill=document.createElement("div");fill.className="stat-fill";
    fill.style.backgroundColor=color;fill.style.height=Math.max(0,Math.min(100,numericValue/axisMax*100))+"%";
    line.appendChild(fill);container.append(head,line);bars.appendChild(container);
  }
  $("conf95").textContent=comparison.label;
  // Reuse the result adapter's existing observations; never infer new
  // candidates, confidence decisions, or approximate DPS in the browser.
  const alts=r.material_near_alternatives||[];
  $("alt-count").textContent=alts.length+"개 / 관측 "+number(r.observed_unique_candidates)+"분배";
  const list=$("alt-list");list.replaceChildren();
  // Keep the user's display choice through ordinary polling, but reset it
  // on another session. This state is never stored or sent to the server.
  const altSession=typeof payload.session_id==="string"?payload.session_id:null;
  if(altSession===null||alternativePresentationSession!==altSession){
    alternativePresentationSession=altSession;alternativePresentationAll=false;
  }
  if(!alts.length) {
    const row=document.createElement("div");row.className="alt-row";
    row.textContent="관측된 분배 중 조건에 맞는 근접 대안이 없습니다. 미탐색 분배의 성능은 알 수 없습니다.";
    list.appendChild(row);
  }
  // 53E: display the same observed candidates in shared comparison columns.
  // Rating deltas are arithmetic only, not a statistical decision or new candidate.
  if(alts.length){
    const groups=materialAlternativeGroups(r);
    const grouped=groups&&groups.length<alts.length;
    const representativeIndices=new Set(grouped?groups.map(g=>g.representative):[]);
    let toggle=null,viewNote=null;
    if(grouped){
      const controls=designNode("div","actions");
      viewNote=designNode("span","hint");
      toggle=designNode("button","btn secondary");toggle.type="button";
      toggle.id="alternative-view-toggle";
      toggle.setAttribute("aria-controls","alternative-comparison-table");
      controls.append(viewNote,toggle);list.append(controls);
      const explanation=designNode("p","hint","대표는 관측 DPS 순으로 분배 이동 "+number(100*r.material_threshold_B_fraction,1)+"% B 미만인 유사 후보를 묶은 표시입니다. 95% 판정은 각 후보와 관측 1순위의 비교이며, 그룹 내 동등성을 뜻하지 않습니다.");
      list.append(explanation);
    }
    const table=designNode("div","comparison-table");table.id="alternative-comparison-table";table.setAttribute("role","table");
    table.setAttribute("aria-label","관측 1순위와 근접 대안 비교");
    const header=designNode("div","comparison-row comparison-header");header.setAttribute("role","row");
    const columns=["후보",...statOrder.map(([,label])=>label),"관측 DPS","DPS 차이","SEM","분배 이동 (B)","95% 비교"];
    for(const [i,label] of columns.entries()){
      const cell=designNode("div","comparison-cell",label);cell.setAttribute("role","columnheader");
      if(i>=1&&i<=4)cell.style.color=statOrder[i-1][2];header.append(cell);
    }
    table.append(header);
    const extremes=v=>{const values=statOrder.map(([k])=>v[k]);if(!values.every(Number.isFinite))return {high:[],low:[]};const hi=Math.max(...values),lo=Math.min(...values);return hi===lo?{high:[],low:[]}: {high:statOrder.filter(([k])=>v[k]===hi).map(([k])=>k),low:statOrder.filter(([k])=>v[k]===lo).map(([k])=>k)};};
    const referenceExtremes=extremes(best.absolute_rating_T);
    const addRow=(alt,index,reference=false)=>{
      const ex=extremes(alt.absolute_rating_T);
      const row=designNode("div","comparison-row"+(reference?" comparison-reference":""));row.setAttribute("role","row");
      const cell=(cls,label)=>{const el=designNode("div","comparison-cell "+cls);el.setAttribute("role","cell");
        el.append(designNode("span","comparison-mobile-label",label));row.append(el);return el;};
      const name=cell("comparison-name","후보");name.setAttribute("role","rowheader");
      name.append(designNode("strong","",reference?"관측 1순위":"대안 "+(index+1)));
      const applied=jointAllocationLabels(alt);
      if(!reference&&applied.length)name.append(designNode("small","hint joint-alt-options",applied.map(x=>x.label+" "+x.value).join(" / ")));
      if(!reference&&grouped&&representativeIndices.has(index)){
        const count=groups.find(g=>g.representative===index).members.length;
        if(count)name.append(designNode("small","hint","유사 분포 "+count+"개"));
      }
      for(const [i,[key,label,color]] of statOrder.entries()){
        const el=cell("comparison-stat comparison-stat-"+i,label);
        el.firstChild.style.color=color;
        const v=alt.absolute_rating_T[key],base=best.absolute_rating_T[key];
        const valueNode=designNode("strong","",number(v));
        if(!reference){const change=ex.high.includes(key)&&!referenceExtremes.high.includes(key)?"최고 스탯 변경":ex.low.includes(key)&&!referenceExtremes.low.includes(key)?"최저 스탯 변경":"";
          if(change){const mark=designNode("span","extreme-change");mark.title=change;mark.setAttribute("aria-label",change);valueNode.append(mark);}}
        el.append(valueNode);
        const sub=designNode("span","comparison-stat-sub");
        sub.append(designNode("small","comparison-ratio",number(alt.percent_of_final_T[key],2)+"%"));
        if(!reference&&Number.isSafeInteger(v)&&Number.isSafeInteger(base)){
          const delta=v-base;
          sub.append(designNode("small","comparison-delta",delta>0?"+"+number(delta):delta<0?"−"+number(-delta):"0"));
        }
        el.append(sub);
      }
      const metric=(cls,label,value)=>cell(cls,label).append(designNode("strong","",value));
      metric("comparison-dps","관측 DPS",number(alt.observed_dps_mean,1));
      metric("comparison-loss","DPS 차이",reference?"—":number(alt.observed_dps_loss_pct,3)+"%");
      metric("comparison-sem","SEM","±"+number(alt.simc_sem,2));
      metric("comparison-move","분배 이동 (B)",reference?"—":number(100*alt.rating_moved_fraction_B,1)+"%");
      const verdict=reference?"기준 후보":alt.pairwise_95_label==="OBSERVED_NEAR_BUT_LOWER_AT_95"
        ?"95% 기준 낮음":alt.pairwise_95_label==="OBSERVED_NEAR_UNRESOLVED_AT_95"
        ?"95% 우열 미확정":"95% 비교 미확인";
      cell("comparison-verdict","95% 비교").append(designNode("span",reference?"":"alt-verdict",verdict));
      table.append(row);
      return row;
    };
    const renderAlternativeRows=()=>{
      table.replaceChildren(header);
      addRow(best,0,true);
      for(const [index,alt] of alts.entries()){
        if(!grouped||alternativePresentationAll||representativeIndices.has(index))
          addRow(alt,index);
      }
      if(grouped){
        viewNote.textContent="대표 "+groups.length+"개 · 전체 "+alts.length+"개";
        toggle.textContent=alternativePresentationAll?"대표 후보 보기":"전체 "+alts.length+"개 보기";
        toggle.setAttribute("aria-expanded",String(alternativePresentationAll));
      }
    };
    if(toggle)toggle.addEventListener("click",()=>{
      alternativePresentationAll=!alternativePresentationAll;
      renderAlternativeRows();
    });
    renderAlternativeRows();
    list.append(table);
  }
  $("empty-result").hidden=true;$("filled-result").hidden=false;
  renderResultContextState(payload);
  renderJointAllocation(best,payload.joint_scope);
  if(typeof updateUserGuide==="function")updateUserGuide();
}
async function readSession(id,includeResult=true,history=false) {
  // GET only. Do not parse a result file during ordinary blocked/active polls.
  const prefix="/api/v1/sessions/"+id;
  const longrun=await api(prefix+"/longrun/status");
  const extended=longrun.enabled===true;
  const progress=extended?longrun:await api(prefix+"/status");
  const eligible=extended?longrunSavedResultDisplayable(progress):
    recordedWorkerStatus(progress).startsWith("PASS");
  const snapshot={progress,result:null,longrun:extended};
  if(!includeResult||progress.active||!progress.result_ready||(!eligible&&!history))
    return snapshot;
  try{
    snapshot.result=await api(prefix+(extended?"/longrun/result":"/result"));
    snapshot.resultScope=currentResultMatchesStatus(progress,snapshot.result,extended)?"current":"saved";
    // A status/result mismatch is not a fresh successful invocation. Keep
    // the actual result available only as an explicitly selected saved view.
    if(snapshot.resultScope==="saved"&&!history)snapshot.result=null;
  }catch(error){
    snapshot.result=null;snapshot.resultError=error.message;
  }
  return snapshot;
}
function renderExecutionSnapshot(snapshot){
  renderProgress(snapshot.progress);
  if(snapshot.resultScope==="saved"||snapshot.resultError){
    designRunDetails(false);
    state.savedResultOnly=Boolean(snapshot.progress?.result_ready&&!snapshot.progress?.active);
    if(!state.viewedSession){
      clearResultContext();
      $("filled-result").hidden=true;$("empty-result").hidden=false;
    }
    $("stage-text").textContent+=snapshot.resultError?
      " · 저장 결과 조회 실패: "+snapshot.resultError:
      " · 저장 결과와 현재 실행 기록의 일치 미확인";
    if(!snapshot.progress?.active && recordedWorkerStatus(snapshot.progress)==="BUDGET_EXHAUSTED")
      $("run-label").textContent="탐색 상한 도달 · 결과 확인 필요";
    // A verified ceiling still prohibits resume; result read failure is
    // not permission to run more candidates.
    state.longrunCompleted=Boolean(!snapshot.progress?.active&&
      recordedWorkerStatus(snapshot.progress)==="BUDGET_EXHAUSTED");
    buttonState(Boolean(snapshot.progress?.active),false);
  }
  if(snapshot.result&&!state.viewedSession){
    renderResult(snapshot.result,snapshot.resultScope);
    const worker=recordedWorkerStatus(snapshot.progress);
    designRunDetails(snapshot.resultScope==="current"&&!snapshot.progress.active&&
      !snapshot.progress.failure_diagnostic&&(worker==="BUDGET_EXHAUSTED"||worker.startsWith("PASS")));
  }
}
async function pollOnce(announceNewExecution=false) {
  if(!state.session)return;
  const id=state.session,epoch=state.pollEpoch;
  // While B is viewed, A needs only status; fetch A's result on return.
  const snapshot=await readSession(id,!state.viewedSession);
  if(id!==state.session||epoch!==state.pollEpoch)return;
  const observedActive=state.running;
  renderExecutionSnapshot(snapshot);
  // A new acknowledged invocation or observed active→terminal failure is not a historical alert.
  const worker=recordedWorkerStatus(snapshot.progress);
  const terminalFailure=!snapshot.progress?.active&&["BLOCKED_OR_PARTIAL","PARTIAL_OR_BLOCKED"].includes(worker);
  if((announceNewExecution||observedActive)&&terminalFailure&&typeof designRecordNotice==="function"){
    designRecordNotice("계산 실행 차단 · "+$("stage-text").textContent,true,"important");
    designPlaceNotice();
  }
}
function handlePollFailure(err,id) {
  if(id!==state.session)return;
  designRunDetails(false);
  if(err.message==="SESSION_NOT_FOUND") {
    // A remembered ID from another PC is not evidence of a local session.
    state.session="";
    state.cancelPending=false;
    state.runResultReady=false;
    state.runStatusKnown=false;state.savedResultOnly=false;
    state.executionStatusUncertain=false;
    $("session-id").textContent="없음";
    $("run-label").textContent="기록 없음";
    $("progress-label").textContent="평가 기록 없음";
    $("progress-pct").textContent="–";
    $("progress-bar").style.width="0%";
    $("stage-text").textContent="현재 PC에 세션 파일이 없습니다.";
    $("environment-build-status").textContent="실행 세션 기록 없음 · 현재 설치 상태와 별개";
    if(!state.viewedSession){$("filled-result").hidden=true;$("empty-result").hidden=false;}
    refreshResultNavigation();
    try{localStorage.removeItem("simc_secondary_session_id");}catch{}
    buttonState(false,false);
    setNotice("현재 PC에 해당 세션이 없습니다. 다른 컴퓨터에서 만든 세션일 수 있습니다.",true);
    return; // Stop polling this missing ID.
  }
  state.runStatusKnown=false;state.executionStatusUncertain=true;
  buttonState(state.running,false);
  $("run-label").textContent="실행 상태 미확인";
  $("stage-text").textContent="로컬 서버 상태 조회 실패 · 마지막 관측은 현재 실행 상태를 증명하지 않습니다.";
  $("environment-build-status").textContent="실행 세션의 환경 준비 상태 미확인 · 현재 설치 상태와 별개";
  const saved=$("previous-result-btn");if(saved)saved.disabled=true;
  state.pollFailures=Math.min(state.pollFailures+1,5);
  state.nextPollAt=Date.now()+Math.min(30000,1400*Math.pow(2,state.pollFailures));
  setNotice("로컬 서버 상태 조회 오류 · 연결을 확인하는 동안 재시도 간격을 늘립니다.",true);
}
function beginPolling() {
  if(state.pollTimer!==null)clearInterval(state.pollTimer);
  state.pollTimer=setInterval(()=>{
    // A verified full-budget result cannot gain new cases by passive reads.
    // Keep polling if result rendering failed; explicit restore remains readable.
    if(state.runStatusKnown&&state.longrunCompleted && (state.viewedSession||!$("filled-result").hidden))return;
    if(state.busy||state.pollBusy||!state.session||
       Date.now()<state.nextPollAt||Date.now()<state.nextPassivePollAt)return;
    state.pollBusy=true;
    const id=state.session,epoch=state.pollEpoch;
    pollOnce().then(()=>{
      if(id===state.session&&epoch===state.pollEpoch){
        state.pollFailures=0;state.nextPollAt=0;
      }
    }).catch(err=>{
      if(id===state.session&&epoch===state.pollEpoch)handlePollFailure(err,id);
    }).finally(()=>{state.pollBusy=false;});
  },1400);
}
async function loadRecentSessions(includeSummary=true) {
  // Startup uses the original lightweight index. Explicit refresh additionally
  // requests bounded saved observations; neither path starts any calculation.
  const base="/api/v1/sessions";
  const request=designUi.ready?++designUi.historyRequest:0;
  const data=await api(includeSummary?base+"?include_summary=true":base);
  if(designUi.ready&&request!==designUi.historyRequest)return;
  if(data.read_only!==true||data.native_calls_now!==0||
     !Array.isArray(data.sessions))throw Error("SESSION_LIST_READ_ONLY_CONTRACT");
  const list=$("recent-session-id");
  // Preserve the selection at response time, not at request time: the user
  // may select a different saved record while this read-only GET is pending.
  const selected=list.value;
  list.replaceChildren(option("","이 PC의 저장된 세션 선택"));
  for(const item of data.sessions) {
    if(typeof item.session_id!=="string"||
       !/^[a-f0-9]{20}$/.test(item.session_id))continue;
    const label=(specLabels[item.class+"/"+item.spec]||
      item.class+" · "+item.spec).split(" (")[0];
    const status=item.result_saved?"결과 저장":
      ({
        NOT_STARTED:"계산 대기",
        QUEUED:"계산 대기 또는 재개 필요",
        RUNNING:"계산 중 또는 재개 필요",
        PAUSED_USER_CANCEL:"사용자 중단 · 재개 가능",
        PAUSED_ELAPSED_BUDGET:"시간 제한 중단 · 재개 가능",
        PAUSED_INVOCATION_NATIVE_BUDGET:"회차 중단 · 재개 가능",
        PAUSED_CACHE_ONLY:"캐시 조회 완료 · 재개 가능",
        BLOCKED_OR_PARTIAL:"실행 차단 · 결과 확인 필요",
        PARTIAL_OR_BLOCKED:"부분 실행 · 결과 확인 필요",
        BUDGET_EXHAUSTED:"탐색 상한 도달 · 결과 미확인"
      }[item.recorded_status]||item.recorded_status);
    const stamp=Number.isFinite(item.updated_unix)?
      new Date(item.updated_unix*1000).toLocaleString("ko-KR"):"";
    // Intent from the sealed saved user, never an estimated automatic T.
    const scope=["목표 "+item.target_ilevel];
    if(item.requested_final_T===null)scope.push("자동 총합");
    else if(Number.isInteger(item.requested_final_T)&&
      item.requested_final_T>=1&&item.requested_final_T<=100000)
      scope.push("수동 총합 "+number(item.requested_final_T));
    else scope.push("총합 입력 미확인");
    if(Number.isInteger(item.combat_targets)&&
      item.combat_targets>=1&&item.combat_targets<=40)
      scope.push("대상 "+item.combat_targets+"명");
    if(Number.isInteger(item.combat_duration_seconds)&&
      item.combat_duration_seconds>=1&&item.combat_duration_seconds<=3600)
      scope.push(item.combat_duration_seconds+"초");
    const observation=item.result_preview;
    const hasObservation=["MATCHING_RECORDED_STATE","PREVIOUS_SAVED_OBSERVATION"].includes(observation?.state)&&
      Number.isFinite(observation.observed_dps_mean)&&observation.observed_dps_mean>=0&&
      Number.isInteger(observation.final_T)&&observation.final_T>0&&observation.final_T<=100000;
    if(hasObservation)scope.push(
      (observation.state==="PREVIOUS_SAVED_OBSERVATION"?"이전 저장 관측 DPS ":"관측 DPS ")+
      number(observation.observed_dps_mean,1)+" / 최종 T "+number(observation.final_T));
    list.appendChild(option(item.session_id,
      [label,...scope,status,stamp,"ID "+item.session_id.slice(-6)]
        .filter(Boolean).join(" · ")));
  }
  list.value=Array.from(list.options).some(x=>x.value===selected)?selected:"";
  $("recent-open-btn").disabled=!list.value;
  refreshResultNavigation();
  if(designUi.ready)designReceiveHistory(data.sessions,includeSummary);
  $("recent-session-note").textContent=
    "이 PC의 계산 기록 "+(list.options.length-1)+"개 · "+
    "기록을 열어도 새 계산은 시작되지 않습니다.";
}
// A restored new-season session is bound to a specific v212 installation.
// Refill its candidate dropdowns BEFORE restoring its exact item IDs; do not
// mislabel supported items as historic because the page loaded old v167 rows.
async function restoreInstalledSeasonGearChoices(inputs) {
  if(inputs?.current_season_product!==true)return;
  // Never offer a previous browser session's choices on this sealed restore.
  installSeasonGearHints(null);
  const build=inputs.installed_season_game_build;
  const sha=inputs.installed_manifest_sha256;
  const level=inputs.user?.target?.ilevel;
  const unavailable="저장 세션의 검증 설치 장비 후보를 불러올 수 없습니다. "+
    "이전 선택은 조회만 가능하며 새 계획에 자동 승인하지 않습니다.";
  if(typeof build!=="string"||!/^\d+(?:\.\d+){3}$/.test(build) ||
     typeof sha!=="string"||!/^[a-f0-9]{64}$/.test(sha) ||
     !Number.isInteger(level)||level<1||level>1000) {
    $("season-gear-note").textContent=unavailable;
    return;
  }
  try{
    const gear=await api("/api/v1/season-gear?game_build="+
      encodeURIComponent(build)+"&target_ilevel="+level+
      "&installed_manifest_sha256="+sha);
    if(gear.status!=="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY" ||
       gear.source_scope!=="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES" ||
       gear.season_build!==build||gear.installed_manifest_sha256!==sha)
      throw Error("RESTORED_INSTALLED_SEASON_GEAR_IDENTITY_MISMATCH");
    installSeasonGearHints(gear);
    state.seasonGearTargetIlevel=level;
    $("season-gear-note").textContent=
      "저장 세션의 설치 원본 "+build+
      " · 장비 후보 복원 (현재 Retail 재확인 또는 새 시즌 승인 아님)";
  }catch(error){
    installSeasonGearHints(null);
    $("season-gear-note").textContent=unavailable;
  }
}
// Restore installed-season rune/enchant choices BEFORE the saved rune IDs.
// Packaged v196 options are not proof that this saved v212 source admitted
// the same choice. Source failure leaves read-only history and no new approval.
// A READY gear/budget install does not prove that its option catalogue was
// successfully read. Recover selected common-source intent at the actual
// Start boundary using the existing exact loader, not another season Build.
async function retrySelectedCommonOptionCatalogBeforeStart(){
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  const level=Number(field("ilevel")),gear=state.seasonGear;
  if(!verifiedInstalledGearScopeMatchesRun(build,level))return;
  const sha=gear.installed_manifest_sha256,scope=state.seasonOptionCatalogScope;
  if(scope?.build===build&&scope?.level===level&&scope?.sha===sha)return;
  const data=state.oilCatalog;
  if(data?.game_build!==build)return;
  const optional=commonOptionalPreparationMenu(data);
  const selectedOptional=["food","potion"].some(name=>
    field(name)!=="source_default"&&optional?.[name]?.includes(field(name)));
  const source=data.enchant_preparation_source;
  const selectedEnchant=source?.game_build===build&&
    source.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"&&
    source.runtime_selectable===false&&Array.isArray(source.items)&&
    ["season_enchant_finger1","season_enchant_finger2",
      "env-enchant-helm","env-enchant-neck","env-enchant-shoulders",
      "env-enchant-back","env-enchant-chest","env-enchant-wrists",
      "env-enchant-hands","env-enchant-waist","env-enchant-legs",
      "env-enchant-boots","env-enchant-weapon","env-enchant-offhand"].some(id=>
        Array.from($(id).options).some(o=>o.value&&o.value===field(id)&&
          !o.disabled&&o.dataset?.preparation==="true"));
  if(!selectedOptional&&!selectedEnchant)return;
  const stillMatches=()=>state.seasonGear===gear&&
    (field("season-game-build")||state.verifiedInstalledBuildFromThisPage)===build&&
    Number(field("ilevel"))===level&&verifiedInstalledGearScopeMatchesRun(build,level);
  await restoreInstalledSeasonOptionCatalog({current_season_product:true,
    installed_season_game_build:build,installed_manifest_sha256:sha,
    user:{target:{ilevel:level}}},stillMatches);
  if(!stillMatches()||optimizerNeedsSeasonPreparation())
    throw Error("선택 목록 확인 중 실행 조건이 변경되었습니다. 현재 조건을 다시 확인하세요.");
  // No runtime permission on read failure. Existing buildRequest validates
  // the preserved selection against the exact admitted catalogue.
}
async function repairSelectedOptionalBeforeStart(){
  const gear=state.seasonGear,scope=state.seasonOptionCatalogScope;
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  const level=Number(field("ilevel")),sha=gear?.installed_manifest_sha256;
  const approved=state.options?.current_season_product_choices;
  // This is an actual missing option in a known exact catalogue, not a
  // transient read gap. Never trigger another whole Environment Build.
  if(!verifiedInstalledGearScopeMatchesRun(build,level)||
     scope?.build!==build||scope?.level!==level||scope?.sha!==sha||
     approved?.installed_manifest_sha256!==sha)return;
  const names=["food","potion","augmentation"];
  const selected=Object.fromEntries(names.map(name=>[name,field(name)])
    .filter(([name,token])=>token&&token!=="source_default"&&token!=="disabled"&&
      !approved[name]?.includes(token)));
  if(!Object.keys(selected).length)return;
  // Preserve ALL optional choices and user intent while the repair runs.
  const snapshot=JSON.stringify(names.map(name=>[field(name),state.optionalAuto?.[name]]));
  const spec=field("spec"),epoch=state.seasonOptionRequestEpoch;
  const stillMatches=()=>state.seasonGear===gear&&state.seasonOptionCatalogScope===scope&&
    state.seasonOptionRequestEpoch===epoch&&
    (field("season-game-build")||state.verifiedInstalledBuildFromThisPage)===build&&
    Number(field("ilevel"))===level&&field("spec")===spec&&
    JSON.stringify(names.map(name=>[field(name),state.optionalAuto?.[name]]))===snapshot&&
    verifiedInstalledGearScopeMatchesRun(build,level);
  const result=await api("/api/v1/season-option-catalog",{method:"POST",payload:{
    game_build:build,target_ilevel:level,installed_manifest_sha256:sha,selected_tokens:selected}});
  if(!stillMatches()||optimizerNeedsSeasonPreparation())
    throw Error("소모품 준비 중 실행 조건이 변경되었습니다. 현재 조건을 다시 확인하세요.");
  const choices=result?.installed_optional_consumable_choices;
  if(result?.schema!=="v1060_selected_optional_repair_v1"||
     result.source_scope!=="VERIFIED_INSTALLED_V212_OPTION_CATALOG"||
     result.season_build!==build||result.target_ilevel!==level||
     result.installed_manifest_sha256!==sha||choices?.installed_manifest_sha256!==sha||
     choices.schema!=="v113_current_season_optional_consumables_v1"||
     choices.source_default_simc_token!=="disabled"||
     !Object.entries(selected).every(([name,token])=>choices[name]?.includes(token)))return;
  // Do not clear, downgrade or re-render unrelated gear/enchant choices.
  // If the exact source remains incomplete, buildRequest keeps blocking
  // the preserved explicit token. Never pretend an absent effect is off.
  syncInstalledOptionalConsumables(result);
}
async function restoreInstalledSeasonOptionCatalog(inputs,stillMatches=()=>true) {
  if(inputs?.current_season_product!==true||!stillMatches())return;
  // Only the latest source-bound request can publish option approvals.
  // A user edit or another restore invalidates all older async replies.
  const requestEpoch=++state.seasonOptionRequestEpoch;
  const build=inputs.installed_season_game_build;
  const sha=inputs.installed_manifest_sha256;
  const level=inputs.user?.target?.ilevel;
  renderSeasonOptionCatalog(null);
  if(typeof build!=="string"||!/^\d+(?:\.\d+){3}$/.test(build) ||
     typeof sha!=="string"||!/^[a-f0-9]{64}$/.test(sha) ||
     !Number.isInteger(level)||level<1||level>1000)return;
  try{
    const catalog=await api("/api/v1/season-option-catalog?game_build="+
      encodeURIComponent(build)+"&target_ilevel="+level+
      "&installed_manifest_sha256="+sha);
    if(requestEpoch!==state.seasonOptionRequestEpoch||!stillMatches())return;
    const freshUnapproved=
      catalog.status==="FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY" &&
      catalog.new_approval_granted===false &&
      catalog.environment_ready===false &&
      catalog.enchant_candidates?.selectable_count===0 &&
      catalog.automatic_admission?.approved_count===0;
    if(catalog.schema!=="v196_current_season_ui_catalog_v1" ||
       !(catalog.status==="SOURCE_COMBINED_WITH_CLEAR_APPROVAL_BOUNDARY" ||
         freshUnapproved) ||
       catalog.source_scope!=="VERIFIED_INSTALLED_V212_OPTION_CATALOG" ||
       catalog.installed_manifest_sha256!==sha||
       catalog.season_build!==build)
      throw Error("RESTORED_SEASON_OPTION_SOURCE_NOT_VERIFIED");
    state.seasonOptionCatalogScope={build,level,sha};
    renderSeasonOptionCatalog(catalog);
  }catch(error){
    if(requestEpoch===state.seasonOptionRequestEpoch&&stillMatches())
      renderSeasonOptionCatalog(null);
  }
}
async function restore(id) {
  if(!/^[a-f0-9]{20}$/.test(id))
    throw Error("세션 ID는 20자리 해시여야 합니다.");
  // Check existence, result and stored inputs BEFORE marking success.
  const [snapshot,inputs]=await Promise.all([
    readSession(id),api("/api/v1/sessions/"+id+"/inputs")
  ]);
  await applyStoredDraft(inputs);
  markSession(id);
  // The local dropdown scope follows the restored sealed build; avoid
  // showing loadouts from a previous page selection.
  await refreshStoredDraftOil();
  // A restored result cannot certify the new calculation's current SimC
  // inputs. Keep its result visible, but never adopt its T as a fresh preview
  // when the configured binary, revision or static cache differs.
  if(["binary","revision","static_cache"].some(key=>
       field(key)!==String(inputs[key]??"").trim()))
    updateBudgetPreview();
  state.pollFailures=0;state.nextPollAt=0;
  $("filled-result").hidden=true;$("empty-result").hidden=false;
  renderExecutionSnapshot(snapshot);
  setNotice("기존 세션·입력 복원 성공 · "+id+" · 새 Native 계산 0회");
  return snapshot;
}
// A historical result view is neither a draft nor a worker selection.
function refreshHistoryControls(){
  const panel=$("history-result-controls");
  if(!panel)return;
  panel.hidden=!state.viewedSession;
  if(!state.viewedSession)return;
  $("history-view-note").textContent="열람 기록 "+state.viewedSession.slice(-6)+
    " · "+state.viewedStatus+
    (state.session?" · 실행 관리 대상 "+state.session.slice(-6):" · 선택된 실행 관리 대상 없음");
  $("history-return-btn").textContent=state.session?"실행 결과로 돌아가기":"계산 기록으로 돌아가기";
  $("history-return-btn").disabled=state.busy;
  $("history-draft-btn").disabled=state.busy||state.running;
  refreshSelectiveDraftControls();
  $("history-manage-btn").disabled=state.busy||state.running||Boolean(state.pendingStartId)||state.executionStatusUncertain||state.viewedSession===state.session;
}
function clearHistoryView(){
  state.historyEpoch++;
  state.viewedSession="";
  state.viewedStatus="";
  resetSelectiveDraftControls();
  refreshHistoryControls();
}
async function openHistoryResult(id,{scrollToDetail=false}={}){
  if(state.busy)return;
  const epoch=++state.historyEpoch;
  try{
    if(!/^[a-f0-9]{20}$/.test(id))throw Error("세션 ID는 20자리 해시여야 합니다.");
    const snapshot=await readSession(id,true,true);
    if(epoch!==state.historyEpoch||state.busy)return;
    if(state.viewedSession!==id)resetSelectiveDraftControls();
    state.viewedSession=id;
    state.viewedStatus=historicalExecutionLabel(snapshot.progress)+" · "+
      (snapshot.result?(snapshot.resultScope==="saved"?"이전 저장 관측":"저장 결과"):
        snapshot.resultError?"저장 결과 조회 실패: "+snapshot.resultError:
        snapshot.progress?.active?"저장 결과 미표시":"열람 가능한 결과 없음");
    clearResultContext();
    $("filled-result").hidden=true;$("empty-result").hidden=false;
    if(snapshot.result)renderResult(snapshot.result,snapshot.resultScope);
    refreshResultNavigation();refreshHistoryControls();
    switchView("results");
    setNotice("계산 기록 열람 · 현재 입력 및 실행 대상 유지 · 새 Native 0회");
    if(scrollToDetail&&snapshot.result&&!$("filled-result").hidden){
      // The result view resets scroll on entry. Move only after the
      // requested, non-stale saved result is actually rendered.
      const detail=$("result-panel"),header=document.querySelector(".topbar");
      const offset=(header?.getBoundingClientRect().bottom||0)+12;
      window.scrollTo({top:Math.max(0,window.scrollY+detail.getBoundingClientRect().top-offset),behavior:"auto"});
    }
  }catch(error){
    if(epoch===state.historyEpoch)
      setNotice("계산 기록 조회 실패: "+error.message,true,"inline");
  }
}
async function returnToExecution(){
  clearHistoryView();clearResultContext();
  $("filled-result").hidden=true;$("empty-result").hidden=false;
  if(!state.session){refreshResultNavigation();switchView("history");return;}
  switchView("results");await pollOnce();
}
async function applyStoredDraft(inputs){
  await restoreInstalledSeasonGearChoices(inputs);
  await restoreInstalledSeasonOptionCatalog(inputs);
  fillSessionInputs(inputs);
}
async function refreshStoredDraftOil(){
  try{await refreshInstalledOilLoadouts();}
  catch(error){$("optimizer-oil-loadout-status").textContent=
    "검증 설치 기름 목록 조회 실패 · 복원한 세션은 그대로 유지";}
}
// Partial draft copying has no authority over the stored session or installed
// source. Only explicitly selected, present input fields can be copied.
const selectiveDraftGroups=["combat","talents","level","total","cap","trinkets","special","craft","gems","flask","oil","enchants","runes","consumables","modules"];
function permanentEnchantSlotControls(){
  return [["head","env-enchant-helm"],["neck","env-enchant-neck"],
    ["shoulders","env-enchant-shoulders"],["back","env-enchant-back"],
    ["chest","env-enchant-chest"],["wrists","env-enchant-wrists"],
    ["hands","env-enchant-hands"],["waist","env-enchant-waist"],
    ["legs","env-enchant-legs"],["feet","env-enchant-boots"],
    ["main_hand","env-enchant-weapon"],["off_hand","env-enchant-offhand"]];
}
function selectiveEnchantSlotControls(){
  return [["finger1","season_enchant_finger1"],["finger2","season_enchant_finger2"],
    ...permanentEnchantSlotControls()];
}
function selectiveRuneSlotControls(){
  return [["main_hand","dk_rune_main"],["off_hand","dk_rune_off"]];
}
function selectedDraftGroups(){
  return selectiveDraftGroups.filter(key=>$("history-copy-"+key)?.checked);
}
// 53C: optional read-only preview. The existing apply path still obtains
// fresh sealed inputs, validates the full selected plan, and owns all writes.
let selectivePreviewSequence=0,selectivePreviewPending=false;
function selectivePreviewValue(key,value){
  const node=document.querySelector('[data-'+key[0]+'="'+key[1]+'"]');
  if(node&&node.textContent!==value)node.textContent=value??"기록 없음";
}
function selectiveChoiceText(id){
  const e=$(id),o=e?.selectedOptions?.[0];
  return e?.value?(o?.textContent||e.value):"미선택";
}
function selectiveStoredChoice(id,value){
  if(value==null)return "기록 없음";
  if(value==="disabled")return "미사용";
  if(value==="source_default")return "원본 기본값";
  const o=Array.from($(id)?.options||[]).find(x=>x.value===String(value));
  return o?.textContent||String(value);
}
function selectiveCurrentGear(host,craft){
  const rows=Array.from($(host).querySelectorAll('.gear-row'));
  const labels=rows.map(row=>{
    const get=k=>row.querySelector('[data-field="'+k+'"]');
    const slot=get('slot')?.value,item=get('item_id')?.value,kind=get('embellishment')?.value;
    if(!slot&&!item&&!kind)return null;
    const e=craft?get('embellishment'):get('item_id');
    const label=e?.selectedOptions?.[0]?.textContent||(craft?kind:item);
    return [slotNames[slot]||slot,label||"선택 미완료",get('ilevel')?.value?"ilvl "+get('ilevel').value:""] .filter(Boolean).join(' · ');
  }).filter(Boolean);
  return labels.join('\n')||"미선택";
}
function selectiveSavedGear(rows,craft){
  if(rows===undefined)return "기록 없음";
  if(!Array.isArray(rows))return "기록 형식 확인 필요";
  if(!rows.length)return "미선택 · 복원 시 비움";
  return rows.map(r=>{
    const id=r?.item_id,slot=r?.slot;
    const e=$(craft?"crafted-rows":"special-rows").querySelector('[data-field="item_id"]');
    const o=Array.from(e?.options||[]).find(x=>x.value===String(id));
    return [slotNames[slot]||slot||"부위 미기록",o?.textContent||(id?"#"+id:"ID 미기록"),r?.ilevel!=null?"ilvl "+r.ilevel:""] .filter(Boolean).join(' · ');
  }).join('\n');
}
function selectiveCurrentMap(slots){
  return slots.filter(([,id])=>field(id)).map(([slot,id])=>
    (slotNames[slot]||slot)+" · "+selectiveChoiceText(id)).join("\n")||"미선택";
}
function selectiveSavedMap(raw,slots,kind){
  if(raw===undefined)return "기록 없음";
  if(!raw||typeof raw!=="object"||Array.isArray(raw))return "기록 형식 확인 필요";
  const keys=Object.keys(raw);
  if(keys.some(k=>!slots.some(([slot])=>slot===k)))return "기록 형식 확인 필요";
  return slots.filter(([slot])=>Object.hasOwn(raw,slot)).map(([slot,id])=>
    (slotNames[slot]||slot)+" · "+selectiveStoredChoice(id,
      kind==="enchant"&&!slot.startsWith("finger")?slot+":"+raw[slot]:raw[slot])).join("\n")||"미선택 · 복원 시 비움";
}
function renderSelectiveCurrent(){
  const v=id=>field(id)||"미입력";
  const execution=$("combat-variation")&&$("combat-fixed-time")?
    ' · 시간 변동 '+v('combat-variation')+'% · '+(field('combat-fixed-time')==="0"?'생명력 기준':'시간 기준'):"";
  const values={combat:v('targets')+' 대상 · '+v('duration')+'초'+execution+' · 공대 버프 '+($('raid_buffs').checked?'사용':'미사용')+' · 마력 주입 '+($('design-pi-preview').checked?'사용':'미사용'),
    talents:field('talents')?'코드 입력됨 · '+specLabel(field('spec')):'미입력',level:v('ilevel'),
    total:$('manual-t-mode').checked?'수동 '+v('final_T'):'자동',cap:v('max-single-stat-percent')+'%',
    trinkets:['trinket1','trinket2'].map(selectiveChoiceText).join('\n'),
    special:selectiveCurrentGear('special-rows',false),craft:selectiveCurrentGear('crafted-rows',true),
    gems:'소켓 '+v('season-target-socket-count')+'개 · '+(field('season-existing-special-gem-id')?selectiveStoredChoice('season-verified-special-gem','gem:'+field('season-existing-special-gem-id')):'특수보석 미선택'),
    flask:field("season-selected-flask-id")?selectiveStoredChoice("season-verified-flask",field("season-selected-flask-id")):"자동 선택 / 확인 필요",
    oil:oilUseIntent?[["main","main_hand"],["off","off_hand"]].filter(([hand])=>hand==="main"||oilNeedsOffhand()).map(([hand,slot])=>
      (slotNames[slot]||slot)+" · "+(field("optimizer-oil-"+hand+"-id")?selectiveStoredChoice("oil-preparation-"+hand,field("optimizer-oil-"+hand+"-id")):"선택 확인 필요")).join("\n"):"미사용",
    enchants:selectiveCurrentMap(selectiveEnchantSlotControls()),runes:selectiveCurrentMap(selectiveRuneSlotControls()),
    consumables:['food','potion','augmentation'].map((k,i)=>['음식','물약','룬'][i]+' · '+selectiveChoiceText(k)).join('\n'),modules:seasonModuleDescription(seasonModuleDraft())};
  for(const key of selectiveDraftGroups)selectivePreviewValue(['current',key],values[key]);
}
function renderSelectiveSaved(inputs){
  const u=inputs?.user;if(!u||typeof u!=="object")throw Error("저장 계산 조건을 확인할 수 없습니다.");
  const has=(o,k)=>o!=null&&Object.hasOwn(o,k);
  const present=(o,k,fmt=String)=>has(o,k)?fmt(o[k]):"기록 없음";
  const combat=u.combat,ch=u.character,t=u.target;
  const historical=u.schema==="v098_target_ilevel_user_scenario_v1"&&has(combat,"duration_seconds");
  const execution=has(combat,"vary_combat_length_pct")?"시간 변동 "+combat.vary_combat_length_pct+"%":historical?"시간 변동 0%":"시간 변동 기록 없음";
  const ending=has(combat,"fixed_time")?(combat.fixed_time===false?"생명력 기준":"시간 기준"):historical?"시간 기준":"종료 조건 기록 없음";
  const values={combat:[present(combat,'targets',v=>v+' 대상'),present(combat,'duration_seconds',v=>v+'초'),execution,ending,present(combat,'raid_buffs',v=>typeof v==='boolean'?'공대 버프 '+(v?'사용':'미사용'):'버프 기록 확인 필요'),
    Object.hasOwn(combat||{},"power_infusion")?
      (typeof combat.power_infusion==="boolean"?"마력 주입 "+(combat.power_infusion?"사용":"미사용"):"마력 주입 기록 확인 필요"):
      u.schema==="v098_target_ilevel_user_scenario_v1"?"마력 주입 미사용":"마력 주입 기록 없음"].join(' · '),
    talents:present(ch,'talents',v=>(typeof v==='string'?(v?'코드 저장됨':'빈 코드'):'코드 확인 필요')+' · '+(ch.class&&ch.spec?specLabel(ch.class+'/'+ch.spec):'전문화 미기록')),
    level:present(t,'ilevel'),total:present(t,'final_T',v=>v===null?'자동':'수동 '+v),cap:present(u,'max_single_stat_percent',v=>v+'%'),
    trinkets:present(u,'trinkets',v=>Array.isArray(v)?v.map((r,i)=>selectiveStoredChoice('trinket'+(i+1),r?.item_id)).join('\n')||'빈 기록':'기록 형식 확인 필요'),
    special:selectiveSavedGear(u.special_items,false),craft:selectiveSavedGear(u.embellishments,true),
    gems:present(inputs.verified_user_variant,'socket_total',v=>'소켓 '+v+'개')+' · '+present(inputs.verified_user_variant,'special_gem_id',v=>v===null?'특수보석 미사용':selectiveStoredChoice('season-verified-special-gem','gem:'+v)),
    flask:present(inputs.verified_user_variant,"flask_item_id",v=>v===null?"기록 없음":selectiveStoredChoice("season-verified-flask",v)),
    oil:present(u,"oil_hands",hands=>Array.isArray(hands)?hands.map(hand=>{
      const id=inputs.verified_oil_item_ids_by_hand?.[hand];
      return (slotNames[hand]||hand)+" · "+(id?selectiveStoredChoice("oil-preparation-"+(hand==="main_hand"?"main":"off"),id):"정확한 품목 기록 없음");
    }).join("\n")||"미사용":"기록 형식 확인 필요"),
    enchants:selectiveSavedMap(u.selected_season_enchants,selectiveEnchantSlotControls(),"enchant"),
    runes:selectiveSavedMap(u.runeforge_by_hand,selectiveRuneSlotControls(),"rune"),
    consumables:['food','potion','augmentation'].map((k,i)=>['음식','물약','룬'][i]+' · '+present(u.consumable_choices,k,v=>selectiveStoredChoice(k,v))).join('\n'),modules:has(u,'season_modules')?seasonModuleDescription(seasonModuleReferences(u.season_modules)):u.schema==='v098_target_ilevel_user_scenario_v1'?'신규 모듈 미사용':'기록 없음'};
  for(const key of selectiveDraftGroups)selectivePreviewValue(['saved',key],values[key]);
}
function resetSelectivePreview(){
  selectivePreviewSequence++;selectivePreviewPending=false;
  for(const key of selectiveDraftGroups)selectivePreviewValue(['saved',key],'조회 전');
  $('history-copy-preview-status').textContent='저장 조건을 조회하면 현재 입력과 나란히 볼 수 있습니다.';
}
async function previewSelectiveDraft(){
  const id=state.viewedSession,epoch=state.historyEpoch;
  if(!id||state.busy||state.running||selectivePreviewPending)return;
  const request=++selectivePreviewSequence;
  selectivePreviewPending=true;refreshSelectiveDraftControls();
  const status=$('history-copy-preview-status');status.textContent='저장 조건 확인 중…';
  const current=()=>request===selectivePreviewSequence&&id===state.viewedSession&&epoch===state.historyEpoch;
  try{
    const inputs=await api('/api/v1/sessions/'+id+'/inputs');
    if(!current())return;
    renderSelectiveCurrent();renderSelectiveSaved(inputs);
    status.textContent='저장 사용자 입력 요약 · 반영 직전에 기록 및 현재 조건을 다시 확인합니다.';
  }catch(error){
    if(!current())return;
    for(const key of selectiveDraftGroups)selectivePreviewValue(['saved',key],'미확인');
    status.textContent='저장 조건 조회 실패: '+error.message+' · 현재 입력은 유지됩니다.';
  }finally{
    if(request===selectivePreviewSequence){
      selectivePreviewPending=false;
      if(!current()&&status.textContent==='저장 조건 확인 중…')status.textContent='조회가 중단되었습니다. 필요하면 다시 확인하세요.';
      refreshSelectiveDraftControls();
    }
  }
}
function refreshSelectiveDraftControls(){
  const apply=$("history-selective-apply");
  if(!apply)return;
  const disabled=!state.viewedSession||state.busy||state.running;
  for(const key of selectiveDraftGroups){
    const input=$("history-copy-"+key);
    if(input)input.disabled=disabled;
  }
  const count=selectedDraftGroups().length;
  apply.disabled=disabled||!count;
  const preview=$("history-copy-preview");if(preview)preview.disabled=disabled||selectivePreviewPending;
  const countText="선택 "+count+"/"+selectiveDraftGroups.length;
  const summary=$("history-copy-count");if(summary&&summary.textContent!==countText)summary.textContent=countText;
  const note=$("history-copy-selection-note"),message=count?count+"개 조건 그룹 선택 · 선택하지 않은 입력 유지":"아직 선택한 조건이 없습니다.";
  if(note&&note.textContent!==message)note.textContent=message;
  const label=count?count+"개 조건 불러오기":"선택 조건 불러오기";
  if(apply.textContent!==label)apply.textContent=label;
}
function resetSelectiveDraftControls(){
  resetSelectivePreview();
  for(const key of selectiveDraftGroups){
    const input=$("history-copy-"+key);
    if(input)input.checked=false;
  }
  const details=$("history-selective-draft");
  if(details)details.open=false;
  refreshSelectiveDraftControls();
}
function planSelectiveDraft(inputs,groups,currentSpec){
  const u=inputs?.user;
  if(!u||typeof u!=="object")throw Error("저장 계산 조건을 확인할 수 없습니다.");
  const selected=new Set(groups);
  const plan={},has=(obj,key)=>obj!=null&&Object.prototype.hasOwnProperty.call(obj,key);
  const integer=(value,min,max,label)=>{
    if(!Number.isSafeInteger(value)||value<min||value>max)
      throw Error("저장된 "+label+" 값이 유효하지 않습니다.");
    return value;
  };
  if(selected.has("combat")){
    const b=u.combat;
    if(has(b,"targets"))plan.targets=integer(b.targets,1,40,"대상 수");
    if(has(b,"duration_seconds"))plan.duration=integer(b.duration_seconds,1,3600,"전투 시간");
    if(has(b,"vary_combat_length_pct")){
      const v=b.vary_combat_length_pct;
      if(typeof v!=="number"||!Number.isFinite(v)||v<0||v>100)throw Error("저장된 시간 변동률이 유효하지 않습니다.");
      plan.vary_combat_length_pct=v;
    }else if(u.schema==="v098_target_ilevel_user_scenario_v1"&&has(b,"duration_seconds"))plan.vary_combat_length_pct=0;
    if(has(b,"fixed_time")){
      if(typeof b.fixed_time!=="boolean")throw Error("저장된 전투 종료 조건이 유효하지 않습니다.");
      plan.fixed_time=b.fixed_time;
    }else if(u.schema==="v098_target_ilevel_user_scenario_v1"&&has(b,"duration_seconds"))plan.fixed_time=true;
    if(has(b,"raid_buffs")){
      if(typeof b.raid_buffs!=="boolean")throw Error("저장된 공대 버프 값이 유효하지 않습니다.");
      plan.raid_buffs=b.raid_buffs;
    }
    if(has(b,"power_infusion")){
      if(typeof b.power_infusion!=="boolean")throw Error("저장된 마력 주입 값이 유효하지 않습니다.");
      plan.power_infusion=b.power_infusion;
    }else if(u.schema==="v098_target_ilevel_user_scenario_v1"&&b&&
      has(b,"targets")&&has(b,"duration_seconds")&&has(b,"raid_buffs")){
      // The old normalized product schema always had external PI off.
      // Canonical absence is its known OFF default, not an unknown choice.
      plan.power_infusion=false;
    }
  }
  if(selected.has("talents")&&has(u.character,"talents")){
    const c=u.character;
    if(c.class+"/"+c.spec!==currentSpec)throw Error("특성 코드는 같은 전문화의 기록에서만 가져올 수 있습니다.");
    if(typeof c.talents!=="string")throw Error("저장된 특성 코드가 유효하지 않습니다.");
    plan.talents=c.talents;
  }
  if(selected.has("level")&&has(u.target,"ilevel"))
    plan.ilevel=integer(u.target.ilevel,1,1000,"목표 ilvl");
  if(selected.has("total")&&has(u.target,"final_T")){
    const t=u.target.final_T;
    plan.final_T=t===null?null:integer(t,1,100000,"최종 T");
  }
  if(selected.has("cap")&&has(u,"max_single_stat_percent"))
    plan.cap=integer(u.max_single_stat_percent,25,100,"개별 스탯 상한");
  // Copy physical choice intent only against the current verified menu.
  // Never import the previous installed SHA, numeric budget or build.
  const requireSameBuild=()=>{
    const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
    if(!/^\d+(?:\.\d+){3}$/.test(build||"")||
       inputs.installed_season_game_build!==build||
       state.seasonGear?.season_build!==build||
       state.seasonGear?.source_scope!=="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"||
       selectedSimcBuildMismatch(build))
      throw Error("장비·소모품은 현재 확인된 같은 시즌의 기록에서만 가져올 수 있습니다.");
    return build;
  };
  const enabledChoice=(id,value)=>Array.from($(id).options).some(o=>
    o.value===String(value)&&!o.disabled&&o.dataset?.historic!=="true");
  const sameEnhancementBuild=()=>{
    const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage||
      state.flaskPreparationBuildFromThisPage;
    return /^\d+(?:\.\d+){3}$/.test(build||"")&&
      inputs.installed_season_game_build===build&&!selectedSimcBuildMismatch(build);
  };
  if(selected.has("trinkets")&&has(u,"trinkets")){
    requireSameBuild();
    if(!Array.isArray(u.trinkets)||u.trinkets.length!==2)
      throw Error("저장된 장신구 2개를 확인할 수 없습니다.");
    const ids=u.trinkets.map(row=>integer(row?.item_id,1,999999999,"장신구 ID"));
    if(ids[0]===ids[1]||ids.some((id,i)=>!seasonChoice("trinket",id)||
       !enabledChoice("trinket"+(i+1),id)))
      throw Error("저장된 장신구를 현재 전문화에서 선택할 수 없습니다. 현재 입력을 유지합니다.");
    // Current product input owns the pair, not historical trinket ilvl/options.
    plan.trinkets=ids;
  }
  // Prepare the complete replacement groups before touching either DOM
  // owner. Empty recorded groups explicitly clear; missing groups do not.
  for(const [group,key,host,limit] of [
    ["special","special_items","special-rows",8],["craft","embellishments","crafted-rows",2]]){
    if(!selected.has(group)||!has(u,key))continue;
    const entries=u[key];
    const controls=Array.from($(host).querySelectorAll(".gear-row"));
    if(!Array.isArray(entries)||entries.length>Math.min(limit,controls.length))
      throw Error("저장된 장비 수 또는 입력 구조가 유효하지 않습니다.");
    const build=entries.length?requireSameBuild():null;
    const target=plan.ilevel??Number(field("ilevel"));
    const isCraft=group==="craft";
    const allowedOptions=isCraft?["crafted_stats","embellishment","bonus_id"]:
      ["bonus_id","redirected_base_stats"];
    const metadata=isCraft?craftMetadata():null;
    const matrix=isCraft?craftChoiceMatrix():null;
    const ids=new Set();
    plan[group]=entries.map((entry,i)=>{
      const id=integer(entry?.item_id,1,999999999,"장비 ID");
      const slot=entry.slot;
      if(typeof slot!=="string"||!Object.hasOwn(slotNames,slot))
        throw Error("저장된 장비 부위가 유효하지 않습니다.");
      const level=has(entry,"ilevel")&&entry.ilevel!==null?
        integer(entry.ilevel,1,1000,"장비 ilvl"):null;
      const raw=entry.options??{};
      if(typeof raw!=="object"||Array.isArray(raw)||
         Object.entries(raw).some(([k,v])=>!allowedOptions.includes(k)||
            typeof v!=="string"||v.length>1024))
        throw Error("저장 장비의 옵션을 정확히 복원할 수 없습니다.");
      const options={...raw};
      if(isCraft){
        const stats=options.crafted_stats?.split("/")||[];
        const token=options.embellishment||"inherent_craft_"+id;
        const meta=metadata[token];
        if(stats.length!==2||stats[0]===stats[1]||
           stats.some(v=>!Object.values(craftStats).map(String).includes(v))||
           !meta||!matrix.get(slot)?.some(([key])=>key===token)||
           !chosenCraft(slot,id,token,metadata))
          throw Error("저장된 제작장비·장식·스탯을 현재 전문화에서 선택할 수 없습니다.");
        if(level===null&&!currentCraftedDefaultIlevel())
          throw Error("저장된 제작장비 레벨을 확인할 수 없습니다. 직접 지정하세요.");
      }else{
        const item=state.seasonGear.choices?.special_effect_gear_candidate?.find(x=>x.item_id===id);
        const select=controls[i].querySelector('[data-field="item_id"]');
        if(ids.has(id)||!item||!seasonChoice("special_effect_gear_candidate",id)||
           !specialAllowedSlots(item,currentSpec).includes(slot)||
           !Array.from(select.options).some(o=>o.value===String(id)&&o.dataset?.historic!=="true"))
          throw Error("저장된 특수효과 장비·부위를 현재 전문화에서 선택할 수 없습니다.");
        ids.add(id);
      }
      // A historical hidden option is owned by its sealed original item
      // and level, not by today's active F/J/O installation.
      const sourceLevel=entry.option_source_level??(level??u.target?.ilevel);
      const sourceBuild=entry.option_source_build??build;
      if(options.bonus_id||options.redirected_base_stats){
        const effective=level??(isCraft?currentCraftedDefaultIlevel():target);
        if(inputs.current_season_product!==true||
           !/^[a-f0-9]{64}$/.test(inputs.installed_manifest_sha256||"")||
           sourceBuild!==build||
           (options.bonus_id&&(!Number.isSafeInteger(Number(sourceLevel))||
             Number(sourceLevel)!==effective)))
          throw Error("이전 장비 옵션의 시즌·레벨 근거가 현재 입력과 일치하지 않습니다.");
      }
      return {slot,item_id:id,...(level===null?{}:{ilevel:level}),options,
        option_source_build:sourceBuild,option_source_level:String(sourceLevel??"")};
    });
  }
  if(has(plan,"special")||has(plan,"craft")||has(plan,"trinkets")){
    const slots=selectedPhysicalSlotRows().filter(row=>row.craft?!has(plan,"craft"):!has(plan,"special")).map(row=>row.slot);
    slots.push(...(plan.special||[]).map(row=>row.slot),...(plan.craft||[]).map(row=>row.slot));
    if(new Set(slots).size!==slots.length)
      throw Error("현재 선택과 저장 장비의 장착 부위가 중복됩니다. 해당 장비 그룹을 함께 선택하거나 기존 장비를 해제하세요.");
    const snapshot=equipmentLimitSelection();
    const projected=projectedEquipmentLimits(snapshot,{
      specialIds:has(plan,"special")?plan.special.map(row=>String(row.item_id)):snapshot.specialIds,
      craftTokens:has(plan,"craft")?plan.craft.map(row=>row.options.embellishment||"inherent_craft_"+row.item_id):snapshot.craftTokens,
      trinketIds:has(plan,"trinkets")?plan.trinkets.map(String):snapshot.trinketIds});
    if(projected.blocked)throw Error(projected.reason);
  }
  if(selected.has("gems")){
    // This optional read-only API projection is from the saved verified
    // physical layout. Missing evidence must not become 4 sockets/no gem.
    const variant=inputs.verified_user_variant;
    const copy={};
    if(has(variant,"socket_total"))
      copy.socket_total=integer(variant.socket_total,4,64,"전체 소켓 수");
    if(has(variant,"special_gem_id")){
      const id=variant.special_gem_id;
      copy.special_gem_id=id===null?null:integer(id,1,999999999,"특수보석 ID");
      if(id!==null){
        if(!sameEnhancementBuild()||!specialGemIntentAvailable(id))
          throw Error("저장된 특수보석을 현재 시즌에서 선택할 수 없습니다. 현재 입력을 유지합니다.");
      }
    }
    if(Object.keys(copy).length){
      const sockets=has(copy,"socket_total")?copy.socket_total:
        integer(Number(field("season-target-socket-count")),4,64,"현재 전체 소켓 수");
      const special=has(copy,"special_gem_id")?copy.special_gem_id:
        field("season-existing-special-gem-id");
      plan.gems=copy;
    }
  }
  if(selected.has("flask")&&has(inputs.verified_user_variant,"flask_item_id")){
    const id=inputs.verified_user_variant.flask_item_id;
    // Missing/null historical F is not an instruction to disable flask.
    // The sealed applied physical ID does not encode the old automatic mode.
    if(id!==null){
      integer(id,1,999999999,"영약 ID");
      if(!sameEnhancementBuild()||!flaskIntentChoices(state.oilCatalog).choices.has(id)||
         !enabledChoice("season-verified-flask",id))
        throw Error("저장된 영약을 현재 시즌에서 선택할 수 없습니다. 현재 입력을 유지합니다.");
      plan.flask=String(id);
    }
  }
  if(selected.has("oil")&&has(u,"oil_hands")){
    const hands=u.oil_hands;
    if(!Array.isArray(hands)||hands.length>2||
       new Set(hands).size!==hands.length||
       hands.some(h=>!["main_hand","off_hand"].includes(h)))
      throw Error("저장된 무기 기름 적용 손이 유효하지 않습니다.");
    if(!hands.length)plan.oil={};
    else {
      const form=selectedWeaponForm(currentSpec);
      const ids=inputs.verified_oil_item_ids_by_hand;
      if(!sameEnhancementBuild()||!form||
         state.seasonGear?.season_build!==inputs.installed_season_game_build||
         !hands.includes("main_hand")||hands.includes("off_hand")!==oilNeedsOffhand())
        throw Error("저장된 기름의 시즌 또는 적용 무기가 현재 선택과 일치하지 않습니다.");
      if(!ids||typeof ids!=="object"||Array.isArray(ids)||
         Object.keys(ids).length!==hands.length||hands.some(h=>!has(ids,h)))
        throw Error("저장된 기름의 정확한 품목 ID를 확인할 수 없습니다. 현재 입력을 유지합니다.");
      const copy={};
      for(const h of hands){
        const id=integer(ids[h],1,999999999,"기름 ID");
        if(!oilIntentSourceRow(state.oilCatalog,h==="main_hand"?"main":"off",String(id)))
          throw Error("저장된 기름을 현재 시즌에서 선택할 수 없습니다. 현재 입력을 유지합니다.");
        copy[h]=id;
      }
      plan.oil=copy;
    }
  }
  // The saved physical map is replacement intent for that group only.
  // A missing map is not a recorded "none". Current catalogue proof is
  // checked independently; a historical exact-scope receipt grants nothing.
  const enchantSlots=selectiveEnchantSlotControls(),runeSlots=selectiveRuneSlotControls();
  const currentBuild=field("season-game-build")||state.verifiedInstalledBuildFromThisPage||
    state.flaskPreparationBuildFromThisPage;
  const scope=state.seasonOptionCatalogScope;
  const exactOptions=Boolean(sameEnhancementBuild()&&scope?.build===currentBuild&&
    scope?.level===Number(field("ilevel"))&&
    /^[a-f0-9]{64}$/.test(scope?.sha||"")&&
    scope.sha===state.seasonGear?.installed_manifest_sha256&&
    verifiedInstalledGearScopeMatchesRun(currentBuild,Number(field("ilevel"))));
  const form=state.seasonGear?.season_build===currentBuild?
    selectedWeaponForm(currentSpec):null;
  const source=state.oilCatalog?.enchant_preparation_source;
  const sourceOptions=Boolean(sameEnhancementBuild()&&state.commonEnchantPreparationShown&&
    state.oilCatalog?.schema==="v113_verified_installed_oil_loadouts_v1"&&
    state.oilCatalog.game_build===currentBuild&&source?.game_build===currentBuild&&
    source.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"&&source.runtime_selectable===false);
  const readMap=(raw,slots,label)=>{
    if(!raw||typeof raw!=="object"||Array.isArray(raw)||
       Object.keys(raw).some(k=>!slots.some(([slot])=>slot===k)))
      throw Error("저장된 "+label+" 부위가 유효하지 않습니다.");
    return Object.fromEntries(Object.entries(raw).map(([slot,id])=>
      [slot,integer(id,1,999999999,label+" ID")]));
  };
  if(selected.has("enchants")&&has(u,"selected_season_enchants")){
    const copy=readMap(u.selected_season_enchants,enchantSlots,"영구 마부");
    for(const [slot,id] of Object.entries(copy)){
      if(currentSpec.startsWith("deathknight/")&&["main_hand","off_hand"].includes(slot))
        throw Error("죽음의 기사 무기는 새 계산에서 룬벼리기만 선택합니다. 과거 일반 무기 마부는 원본 기록에 유지됩니다.");
      const node=$(enchantSlots.find(([key])=>key===slot)[1]);
      const ring=slot.startsWith("finger"),value=ring?String(id):slot+":"+id;
      const opt=Array.from(node.options).find(o=>o.value===value&&!o.disabled&&o.dataset?.historic!=="true");
      const installed=exactOptions&&(ring?state.installedE0Ids?.has(id):state.installedOtherE0Choices?.has(value));
      const preparation=sourceOptions&&opt?.dataset?.preparation==="true";
      if(!opt||(!installed&&!preparation)||
         (slot==="off_hand"&&!["dual_one_hand","dual_two_hand"].includes(form))||
         (slot==="main_hand"&&!form))
        throw Error("저장된 영구 마부를 현재 시즌·장비 부위에서 선택할 수 없습니다. 현재 입력을 유지합니다.");
    }
    plan.enchants=copy;
  }
  if(selected.has("runes")&&has(u,"runeforge_by_hand")){
    const copy=readMap(u.runeforge_by_hand,runeSlots,"룬벼리기");
    for(const [hand,id] of Object.entries(copy)){
      const node=runeSlots.find(([key])=>key===hand)[1];
      if(!exactOptions||!currentSpec.startsWith("deathknight/")||!form||
         (hand==="off_hand"&&form!=="dual_one_hand")||
         !state.dkRuneIds.has(id)||!enabledChoice(node,id))
        throw Error("저장된 룬벼리기를 현재 죽음의 기사·무기에 적용할 수 없습니다. 현재 입력을 유지합니다.");
    }
    plan.runes=copy;
  }
  if(has(plan,"enchants")||has(plan,"runes")){
    // Compare projected owners, including the legacy single-slot mirror,
    // before modifying either group. Never auto-remove an unselected group.
    for(const [hand,runeNode] of runeSlots){
      const enchantNode=enchantSlots.find(([slot])=>slot===hand)[1];
      const enchant=has(plan,"enchants")?plan.enchants[hand]:
        (field(enchantNode)||field("season_enchant_other").startsWith(hand+":"));
      const rune=has(plan,"runes")?plan.runes[hand]:field(runeNode);
      if(enchant&&rune)
        throw Error("같은 무기에 룬벼리기와 영구 마부를 동시에 적용할 수 없습니다. 두 그룹을 함께 선택하거나 기존 선택을 해제하세요.");
    }
  }
  if(selected.has("consumables")){
    const choices=u.consumable_choices;
    const keys=["food","potion","augmentation"].filter(key=>has(choices,key));
    if(keys.length){
      const build=requireSameBuild();
      const approved=state.options?.current_season_product_choices;
      const scope=state.seasonOptionCatalogScope;
      const copy={};
      for(const key of keys){
        const value=choices[key];
        // Only current admitted tokens, or explicit disabled. The old
        // token by itself cannot approve a seasonal effect.
        if(typeof value!=="string"||!Array.isArray(approved?.[key])||
           !approved[key].includes(value)||!enabledChoice(key,value)||
           (value!=="source_default"&&(scope?.build!==build||
              scope?.level!==Number(field("ilevel"))||
              scope?.sha!==state.seasonGear.installed_manifest_sha256)))
          throw Error("저장된 음식·물약·증강 룬 중 현재 검증 목록에 없는 선택이 있습니다. 현재 입력을 유지합니다.");
        copy[key]=value;
      }
      plan.consumables=copy;
    }
  }
  if(selected.has("modules")){
    if(has(u,"season_modules"))plan.modules=requireSeasonModuleChoices(seasonModuleReferences(u.season_modules));
    else if(u.schema==="v098_target_ilevel_user_scenario_v1")plan.modules=[];
  }
  return plan;
}
function applySelectiveDraft(plan){
  const has=key=>Object.prototype.hasOwnProperty.call(plan,key);
  for(const key of ["targets","duration","talents"])if(has(key))$(key).value=String(plan[key]);
  const levelChanged=has("ilevel")&&Number(field("ilevel"))!==plan.ilevel;
  let layoutChanged=false;
  if(has("ilevel")){
    $("ilevel").value=String(plan.ilevel);
    state.userTargetIlevelManualOverride=true;
    state.lastVerifiedSeasonTarget=null;
    syncSeasonTargetIlevel();
    if(levelChanged){
      state.seasonOptionRequestEpoch++;
      // Drop only old exact-budget authority. Keep current user's physical
      // F/J/O and gear choices; the existing Start resolver rechecks them.
      state.verifiedExistingBudget=null;
      $("season-verified-budget").value="";
    }
    showRepresentativeScope();
  }
  if(has("trinkets")){
    for(const [i,id] of plan.trinkets.entries())$("trinket"+(i+1)).value=String(id);
    syncTrinketSelectionOrder(true);
  }
  // Craft reservations must be present before assigning special slots.
  // Both groups were validated together; do not paint intermediate choices.
  if(has("craft"))fillGearRows("crafted-rows",plan.craft,{refresh:false});
  if(has("special"))fillGearRows("special-rows",plan.special,{refresh:false});
  if(has("trinkets")||has("craft")||has("special"))refreshEquipmentSelectionUI();
  if(has("consumables")){
    for(const [key,value] of Object.entries(plan.consumables)){
      $(key).value=value;
      if(key==="food"||key==="potion")state.optionalAuto[key]=false;
    }
  }
  if(has("gems")){
    const g=plan.gems;
    const socketField=$("season-target-socket-count"),gemField=$("season-existing-special-gem-id");
    const oldSockets=String(socketField.value),oldGem=String(gemField.value);
    if(Object.hasOwn(g,"socket_total"))socketField.value=String(g.socket_total);
    if(Object.hasOwn(g,"special_gem_id"))gemField.value=String(g.special_gem_id??"");
    layoutChanged=String(socketField.value)!==oldSockets||String(gemField.value)!==oldGem;
    updateSeasonSocketBreakdown();
  }
  if(has("flask")){
    layoutChanged=layoutChanged||field("season-selected-flask-id")!==plan.flask;
    state.autoActiveFlaskId=null;state.autoActiveFlaskScope=null;
    $("season-selected-flask-id").value=plan.flask;
    $("season-verified-flask").value=plan.flask;
    setJointFlaskMode(false);
  }
  if(has("oil")){
    const ids=plan.oil,enabled=Object.keys(ids).length>0;
    layoutChanged=layoutChanged||oilUseIntent!==enabled;
    oilUseIntent=enabled;state.oilSelectionTouched=true;
    for(const [hand,key] of [["main","main_hand"],["off","off_hand"]]){
      const value=String(ids[key]??"");
      const runtime=$("optimizer-oil-"+hand+"-id"),advanced=$("season-oil-"+hand+"-id");
      const check=$("oil_"+hand);
      layoutChanged=layoutChanged||String(runtime.value)!==value||
        (Boolean(advanced.value)&&String(advanced.value)!==value)||check.checked!==Boolean(value);
      runtime.value=value;advanced.value="";check.checked=Boolean(value);
    }
    // The existing physical IDs own intent. Never copy a historical menu SHA.
    const current=enabled?selectedFullVerifiedOil():null;
    $("optimizer-oil-loadout").value=current?.installed_manifest_sha256||"";
    oilCompatibility();
    renderOilPreparationChoices(state.oilCatalog);
  }
  if(has("enchants")){
    for(const [slot,id] of selectiveEnchantSlotControls()){
      const eid=plan.enchants[slot];
      $(id).value=eid?(slot.startsWith("finger")?String(eid):slot+":"+eid):"";
    }
    // Reuse the normal physical-slot mirror owner, without a separate paint.
    synchronizeInstalledEnchantChoice("env-enchant-helm",{refresh:false});
  }
  if(has("runes")){
    for(const [hand,id] of selectiveRuneSlotControls())
      $(id).value=String(plan.runes[hand]??"");
    runeCompatibility();
  }
  if(has("modules"))setSeasonModuleDraft(plan.modules);
  if(has("vary_combat_length_pct")&&$("combat-variation"))$("combat-variation").value=String(plan.vary_combat_length_pct);
  if(has("fixed_time")&&$("combat-fixed-time"))$("combat-fixed-time").value=plan.fixed_time?"1":"0";
  if(has("raid_buffs"))$("raid_buffs").checked=plan.raid_buffs;
  if(has("power_infusion"))$("design-pi-preview").checked=plan.power_infusion;
  if(has("cap"))$("max-single-stat-percent").value=String(plan.cap);
  if(has("final_T")){
    const manual=plan.final_T!==null;
    const changed=$("manual-t-mode").checked!==manual;
    // A saved automatic mode is explicit, but owns no dormant manual draft.
    if(manual)$("final_T").value=String(plan.final_T);
    $("manual-t-mode").checked=manual;
    if(changed&&!levelChanged&&field("spec")==="warrior/fury"&&state.oilCatalog)
      renderInstalledFlaskChoices(state.oilCatalog);
  }
  // Reconcile F/J/O once, after all selected inputs and T mode have changed.
  // The existing Start resolver may reuse an exact install or prepare the gap.
  if(layoutChanged){
    $("season-verified-budget").value="";
    state.verifiedExistingBudget=null;
    const special=field("season-existing-special-gem-id");
    if(!matchingInstalledGemVariants({allowPendingOil:true}).some(v=>
      v.installed_manifest_sha256===state.seasonGear?.installed_manifest_sha256&&
      v.socket_total===Number(field("season-target-socket-count"))&&
      v.special_gem_id===(special?Number(special):null)))
      state.seasonGearTargetIlevel=null;
  }
  if(has("final_T"))updateManualTMode();else updateBudgetPreview();
  if(has("consumables")||has("flask")||has("oil")){
    refreshDefaultConsumableSummaries({applyAuto:false});syncSearchChoices();
  }else if(levelChanged||has("gems"))renderVerifiedGemChoices();
  if((has("enchants")||has("runes"))&&!has("consumables")&&!has("flask")&&!has("oil"))
    syncSearchChoices();
  if(state.lastUserBlocker)clearUserBlocker();
}
async function loadSelectedViewedDraft(){
  const id=state.viewedSession,epoch=state.historyEpoch,groups=selectedDraftGroups();
  if(!id||state.running||!groups.length)return;
  const inputs=await api("/api/v1/sessions/"+id+"/inputs");
  if(id!==state.viewedSession||epoch!==state.historyEpoch||state.running)return;
  const plan=planSelectiveDraft(inputs,groups,field("spec"));
  if(!Object.keys(plan).length){
    setNotice("선택한 조건이 저장 기록에 없습니다. 현재 입력을 유지합니다.");return;
  }
  applySelectiveDraft(plan);
  resetSelectiveDraftControls();
  switchView("optimizer");
  if(designUi.ready)designSetTask(Object.keys(plan).every(key=>
    ["gems","flask","oil","enchants","runes","consumables","modules"].includes(key))?"enhance":"character");
  setNotice("선택한 이전 조건만 반영했습니다. 기록에 없는 값과 나머지 입력·실행 대상은 유지됩니다."+
    (Object.hasOwn(plan,"ilevel")?" · 목표 레벨의 환경은 실행 전 확인":""));
}
async function loadViewedDraft(){
  const id=state.viewedSession;
  if(!id||state.running)return;
  if(!window.confirm("이전 계산 조건으로 현재 편집값을 바꿀까요? 실행 대상과 기존 결과는 유지됩니다."))return;
  const inputs=await api("/api/v1/sessions/"+id+"/inputs");
  if(id!==state.viewedSession)return;
  await applyStoredDraft(inputs);await refreshStoredDraftOil();
  updateBudgetPreview();
  switchView("optimizer");
  setNotice("이전 조건을 편집 초안으로 불러왔습니다. 새 계산은 별도로 시작해야 합니다.");
}
async function selectViewedForExecution(){
  const id=state.viewedSession,prior=state.session;
  if(!id||id===prior||state.running||state.pendingStartId||state.executionStatusUncertain)return;
  // Selecting a management target is not starting or resuming a worker.
  if(prior){
    let existing;
    try{existing=await readSession(prior,false);}
    catch(error){
      // A removed historical record does not prove an active worker.
      // Other status failures cannot safely authorize a change of target.
      if(error.message!=="SESSION_NOT_FOUND")throw error;
    }
    if(existing?.progress?.active){
      renderProgress(existing.progress);
      throw Error("기존 계산이 실행 중입니다. 완료 또는 중단 후 실행 대상을 변경하세요.");
    }
  }
  const snapshot=await readSession(id);
  if(id!==state.viewedSession||prior!==state.session)return;
  markSession(id);
  // The current draft was not restored from this session.
  state.budgetPreviewDirty=true;
  renderExecutionSnapshot(snapshot);
  setNotice("실행 관리 대상 변경 · 편집값 유지 · 새 Native 0회");
}
function exactUserEnchantInputsMatch() {
  // UI is advisory. Python rechecks full source SHA, actual SimC profile,
  // fixed-E budget, binary identity, gear and race before ANY Native.
  const scope=state.exactUserEnchantScope;
  if(!scope)return false;
  const selected=state.defaults.find(d=>d.class+"/"+d.spec===field("spec"));
  const currentRace=simcRace(field("race"));
  const oils=["main_hand","off_hand"].filter(hand=>
    $(hand==="main_hand"?"oil_main":"oil_off").checked);
  let specials,crafted;
  try {
    specials=selectedGear("special-rows","special_items");
    crafted=selectedGear("crafted-rows","embellishments");
  } catch {
    // Partially edited gear rows are not proof of an exact loadout.
    return false;
  }
  return selected?.class===scope.class && selected?.spec===scope.spec &&
    currentRace===scope.race && Number(field("ilevel"))===334 &&
    Number(field("trinket1"))===scope.trinket_ids[0] &&
    Number(field("trinket2"))===scope.trinket_ids[1] &&
    oils.length===0 && specials.length===0 && crafted.length===0 &&
    !field("talents") && !field("optimizer-oil-main-id") &&
    !field("optimizer-oil-off-id");
}
function refreshExactEnchantAvailability() {
  const hasE0=!!state.installedE0Ids?.size;
  if(!state.exactUserEnchantIds.size&&!hasE0)return;
  const selector=$("season_enchant_finger1");
  const second=$("season_enchant_finger2");
  second.disabled=!hasE0&&!second.value;
  const permitted=state.exactUserEnchantIds.size &&
    exactUserEnchantInputsMatch();
  selector.disabled=!permitted&&!hasE0&&!selector.value;
  for(const opt of selector.options) {
    const id=Number(opt.value);
    if(state.exactUserEnchantIds.has(id)&&
       !state.installedE0Ids?.has(id))opt.disabled=!permitted;
  }
}

/* v665: use source-identified enchant names, never the raw technical ID as
   the only visible name. Stronger ring stats require independently recorded
   same-effect family AND signed E vectors for both variants. */
function enchantSourceName(row){
  const token=row?.simc_token;
  if(typeof row?.official_name_ko==="string"&&row.official_name_ko.trim())
    return row.official_name_ko.trim().replace(/^(?:(?:무기|주무기|보조무기|반지|가슴보호구|가슴|다리보호구|다리|투구|머리보호구|머리|어깨보호구|어깨|등|망토|발|장화|허리|손|장갑|손목보호구|손목|목)\s*)?마법부여\s*[-–—:]\s*/u,"");
  if(typeof token!=="string"||!/^enchant_[a-z0-9_]+__[a-z0-9_]+$/.test(token))
    return "이름 미확인";
  const words=token.split("__")[1].split("_");
  return words.map(w=>w[0].toUpperCase()+w.slice(1)).join(" ");
}
function verifiedEnchantStats(row){
  const E=row?.verified_fixed_E;
  const stats=["crit_rating","haste_rating","mastery_rating","versatility_rating"];
  if(!E||typeof E!=="object"||
    !stats.every(k=>Number.isSafeInteger(E[k])&&E[k]>=0&&E[k]<=100000))
    return null;
  return E;
}
function enchantRatingLabel(row){
  const E=verifiedEnchantStats(row),names={
    crit_rating:"치명",haste_rating:"가속",mastery_rating:"특화",
    versatility_rating:"유연"};
  return E?Object.entries(E).filter(([,amount])=>amount>0)
    .map(([name,amount])=>names[name]+" +"+amount).join(" · "):"";
}
function enchantVisibleLabel(row,candidate=null){
  const name=enchantSourceName(row), stat=enchantRatingLabel(row);
  if(stat)return name+" · "+stat;
  // Keep exact static CHMV in the row; all other effects live in the tooltip.
  return name;
}
function sourceSupportedStrongRingEnchants(rows,catalog){
  const raw=catalog?.enchant_candidates?.items||[];
  const sources=new Map(raw.filter(x=>Number.isSafeInteger(x.enchant_id))
    .map(x=>[x.enchant_id,x]));
  const single=(row)=>{
    if(row.slot!=="finger1/finger2")return null;
    const src=sources.get(row.enchant_id),E=verifiedEnchantStats(row);
    if(!src||src.token!==row.simc_token||!E||
       !["STRONGER_VARIANT_REPORTED","WEAKER_VARIANT_REPORTED"]
         .includes(src.preferred_if_same_effect_source))return null;
    const stat=src.effect_family;
    if(!["crit_rating","haste_rating","mastery_rating",
          "versatility_rating"].includes(stat)||E[stat]===0||
       Object.entries(E).some(([k,v])=>k!==stat&&v!==0))
      return null;
    // A family source is advisory; only a signed positive scalar E can
    // participate, and the stronger candidate must have strictly more.
    return {family:stat,value:E[stat],kind:src.preferred_if_same_effect_source};
  };
  return rows.filter(row=>{
    const info=single(row);
    if(!info||info.kind!=="WEAKER_VARIANT_REPORTED")return true;
    return !rows.some(other=>{
      const strong=single(other);
      return strong&&strong.kind==="STRONGER_VARIANT_REPORTED"&&
        strong.family===info.family&&strong.value>info.value&&
        other.slot===row.slot;
    });
  });
}

// The installed season is the only optional-consumable option owner.
function syncInstalledOptionalConsumables(catalog){
  if(!state.options)return;
  const payload=catalog?.installed_optional_consumable_choices;
  const exact=catalog?.source_scope===
       "VERIFIED_INSTALLED_V212_OPTION_CATALOG" &&
    /^[a-f0-9]{64}$/.test(catalog.installed_manifest_sha256||"") &&
    payload?.installed_manifest_sha256===
      catalog.installed_manifest_sha256 &&
    payload?.schema==="v113_current_season_optional_consumables_v1" &&
    payload?.source_default_simc_token==="disabled";
  const original=state.defaultOptionalChoices||
    {food:["source_default"],potion:["source_default"],
     augmentation:["source_default"]};
  const approved=(exact?payload:original);
  const next={...approved,
    schema:"v113_current_season_optional_consumables_v1",
    source_default_simc_token:"disabled",
    diamond_id:[0],omnium_talents:["source_default"]};
  state.options.current_season_product_choices=next;
  // Preparation choices are UI intent only. buildRequest continues to
  // consume next (the exact installed registry), never this display menu.
  state.optionalPreparationMenu=exact?null:commonOptionalPreparationMenu(state.oilCatalog);
  const menu=state.optionalPreparationMenu||next;
  for(const name of ["food","potion","augmentation"]){
    const allowed=Array.isArray(menu[name])&&
      menu[name].includes("source_default")?
        menu[name]:["source_default"];
    const displayRows=(Array.isArray(menu.items)?
      menu.items:[]).filter(item=>item.kind===name&&allowed.includes(item.simc_token))
      .map(item=>({token:item.simc_token,quality:item.quality,
        label:(typeof item.official_name_ko==="string"&&
           item.official_name_ko.trim()===item.official_name_ko&&
           item.official_name_ko.length>0&&item.official_name_ko.length<=200?
           item.official_name_ko:item.label),
        itemId:item.item_id,
        effect:typeof item.official_effect_ko==="string"&&
          item.official_effect_ko.length<=600?item.official_effect_ko:""}));
    const labelCounts=new Map();
    for(const row of displayRows)
      labelCounts.set(row.label,(labelCounts.get(row.label)||0)+1);
    // A quality tradeoff is a real gameplay choice, not a duplicate.
    // Add quality only when names collide; a sole verified rank stays simple.
    const names=new Map(displayRows.map(row=>[row.token,row.label+
      (labelCounts.get(row.label)>1&&Number.isSafeInteger(row.quality)&&row.quality>0?
        " · 품질 "+row.quality:"")]));
    const node=$(name),previously=field(name);
    const prior=node.selectedOptions?.[0];
    const explicit=state.optionalAuto?.[name]!==true;
    const priorLabel=prior?.dataset?.unverifiedLabel||prior?.textContent||previously;
    populateSelect(name,allowed,token=>
       token==="source_default"?(name==="augmentation"?
         "미사용 (이번 시즌 기본)":"미사용"):
       (names.get(token)||token.replace(/_/g," ")));
    for(const opt of node.options){
      const row=displayRows.find(r=>r.token===opt.value);
      if(!row)continue;
      opt.dataset.choiceBaseName=row.label;opt.dataset.choiceQuality=String(row.quality??"");
      opt.dataset.choiceDetail=row.effect;
      if(Number.isSafeInteger(row.itemId)&&row.itemId>0)
        opt.dataset.choiceItemId=String(row.itemId);
    }
    // Environment rebinding deliberately clears approval before the new
    // catalogue arrives. Do not turn that transient gap into an explicit
    // "off" choice. Keep unapproved intent display-only, never in `next`.
    if(explicit&&previously&&previously!=="source_default"&&!allowed.includes(previously)){
      const old=option(previously,priorLabel+" · 환경 재확인 필요");
      old.dataset.historic="true";
      old.dataset.unverifiedLabel=priorLabel;
      old.disabled=true;
      node.appendChild(old);
    }
    node.value=(allowed.includes(previously)||
      (explicit&&previously&&previously!=="source_default"))?previously:"source_default";
  }
  refreshDefaultConsumableSummaries();
}
function restoreCatalogueSelection(node,prior){
  if(!prior?.value)return;
  const current=Array.from(node.options).find(o=>o.value===prior.value);
  if(!current){
    const old=option(prior.value,prior.label+" · 환경 재확인 필요");
    old.dataset.historic="true";
    old.dataset.unverifiedLabel=prior.label;
    old.disabled=true;
    node.appendChild(old);
  }
  node.value=prior.value;
  // Keep the empty choice available even when the only saved selection
  // is unapproved. The option itself stays disabled; approval is unchanged.
  node.disabled=false;
}
function renderSeasonOptionCatalog(catalog,preserveExactOptional=false) {
  if(!catalog||catalog.source_scope!=="VERIFIED_INSTALLED_V212_OPTION_CATALOG"||
     catalog.installed_manifest_sha256!==state.seasonOptionCatalogScope?.sha)
    state.seasonOptionCatalogScope=null;
  const directSlotSelectors=Object.fromEntries([["head","env-enchant-helm"],["neck","env-enchant-neck"],
    ["shoulders","env-enchant-shoulders"],["back","env-enchant-back"],
    ["chest","env-enchant-chest"],["wrists","env-enchant-wrists"],
    ["hands","env-enchant-hands"],["waist","env-enchant-waist"],
    ["legs","env-enchant-legs"],["feet","env-enchant-boots"],
    ["main_hand","env-enchant-weapon"],["off_hand","env-enchant-offhand"]]);
  const ids=["dk_rune_main","dk_rune_off","season_enchant_finger1",
    "season_enchant_finger2",...Object.values(directSlotSelectors)];
  const snapshot=id=>{
    const node=$(id),value=node.value;
    if(!value)return null;
    const selected=Array.from(node.options).find(o=>o.value===value);
    return {value,label:selected?.dataset?.unverifiedLabel||selected?.textContent||value};
  };
  const prior=new Map(ids.map(id=>[id,snapshot(id)]));
  // Older sessions may use only the hidden single-slot mirror. Recover
  // that intent into the visible physical slot, not a second enchant.
  const legacy=snapshot("season_enchant_other");
  const legacySlot=legacy&&directSlotSelectors[legacy.value.split(":")[0]];
  if(legacySlot&&!prior.get(legacySlot))prior.set(legacySlot,legacy);
  renderSeasonOptionCatalogChoices(catalog,directSlotSelectors,preserveExactOptional);
  // Source-only intent is available only before an exact environment is
  // bound. Normal preparation restores the exact catalogue before Start.
  // No draft ID enters installedE0Ids/installedOtherE0Choices.
  appendCommonEnchantPreparation(catalog,directSlotSelectors);
  for(const id of ids){
    const saved=prior.get(id);
    if(!saved)continue;
    if(id.startsWith("dk_rune_")){
      const spec=field("spec");
      const form=selectedWeaponForm(spec);
      if(!spec.startsWith("deathknight/")||
         (id==="dk_rune_off"&&form&&form!=="dual_one_hand"))continue;
    }
    restoreCatalogueSelection($(id),saved);
  }
  // Do not conflate deliberate non-use with an unavailable source.
  for(const id of ["season_enchant_finger1","season_enchant_finger2",...Object.values(directSlotSelectors)]){
    const node=$(id),options=Array.from(node.options);
    const empty=options.find(o=>!o.value);
    if(empty)empty.textContent=options.some(o=>o.value&&!o.disabled&&o.dataset?.historic!=="true")?
      "마법부여 미사용":node.value?"선택 해제":"마법부여 확인 필요";
  }
  if(typeof syncOffhandEnchantAvailability==="function")syncOffhandEnchantAvailability();
  runeCompatibility();
  if(typeof refreshPrimaryEnchantChoices==="function")refreshPrimaryEnchantChoices();
  const active=Object.values(directSlotSelectors).map(id=>$(id).value).filter(Boolean);
  const mirror=$("season_enchant_other");
  // Only mirror a single currently offered slot. An unapproved visible
  // selection is already blocked by the existing physical-slot guard.
  mirror.value=active.length===1&&Array.from(mirror.options).some(o=>
    o.value===active[0]&&!o.disabled)?active[0]:"";
}
function appendCommonEnchantPreparation(catalog,directSlotSelectors){
  state.commonEnchantPreparationShown=false;
  const data=state.oilCatalog,source=data?.enchant_preparation_source;
  if(catalog||!source)return;
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage||
    state.flaskPreparationBuildFromThisPage;
  if(!build||data.schema!=="v113_verified_installed_oil_loadouts_v1"||
     data.game_build!==build||source.game_build!==build||
     source.status!=="SOURCE_IDENTIFIED_PREPARATION_ONLY"||
     source.runtime_selectable!==false||!Array.isArray(source.items))return;
  const form=selectedWeaponForm(field("spec"));
  const slots={...directSlotSelectors,finger1:"season_enchant_finger1",
    finger2:"season_enchant_finger2"};
  let count=0;
  for(const row of source.items){
    if(!Number.isSafeInteger(row.enchant_id)||row.enchant_id<=0||
       !Number.isSafeInteger(row.physical_scroll_item_id)||row.physical_scroll_item_id<=0||
       !Number.isSafeInteger(row.highest_verified_quality_rank)||row.highest_verified_quality_rank<=0||
       !/^enchant_[a-z0-9_]+__[a-z0-9_]+$/.test(row.simc_token||"")||
       row.status!=="SOURCE_IDENTIFIED_PREPARATION_ONLY"||row.user_selectable!==false)continue;
    const applicable=row.slot==="finger1/finger2"?["finger1","finger2"]:
      row.slot==="WEAPON_SUBCLASS_NOT_YET_USER_SLOT_CERTIFIED"?
        (["dual_one_hand","dual_two_hand"].includes(form)?["main_hand","off_hand"]:["main_hand"]):
        [row.slot];
    for(const slot of applicable){
      if(!Object.hasOwn(slots,slot))continue;
      const node=$(slots[slot]),value=slot.startsWith("finger")?
        String(row.enchant_id):slot+":"+row.enchant_id;
      if(Array.from(node.options).some(o=>o.value===value))continue;
      const name=enchantSourceName(row),opt=option(value,name+" · 적용 확인 필요");
      opt.dataset.choiceBaseName=name;opt.dataset.choiceNameKind="enchant";
      opt.dataset.choiceSuffix=" · 적용 확인 필요";
      opt.dataset.choiceItemId=String(row.physical_scroll_item_id);
      opt.dataset.choiceDetail=row.official_effect_ko||row.source_effect_display||"";
      opt.dataset.preparation="true";
      node.appendChild(opt);node.disabled=false;count++;
    }
  }
  state.commonEnchantPreparationShown=count>0;
  if(count) $("season-option-catalog-status").textContent=
    "시즌 원본의 마법부여 선택 가능 · 현재 장비의 적용 조건은 환경 준비 후 확인합니다.";
}
function renderSeasonOptionCatalogChoices(catalog,directSlotSelectors,preserveExactOptional=false) {
  if(!preserveExactOptional&&typeof syncInstalledOptionalConsumables==="function")
    syncInstalledOptionalConsumables(catalog);
  const runeSource=catalog?.verified_weapon_enhancements?.dk_runeforges;
  const runes=(runeSource?.status==="PINNED_DK_RUNES_INSTALLED" &&
       Array.isArray(runeSource.items))?runeSource.items:[];
  state.dkRuneIds=new Set();
  for(const name of ["dk_rune_main","dk_rune_off"]) {
    const node=$(name);
    node.replaceChildren(option("","사용자 선택 없음 (기존 SimC 입력)"));
    for(const row of runes) {
      if(!Number.isSafeInteger(row.enchant_id)||row.enchant_id<=0||
         row.class!=="deathknight"||
         !Array.isArray(row.weapon_hands)||
         !row.weapon_hands.includes(name==="dk_rune_main"?"main_hand":"off_hand"))
        continue;
      state.dkRuneIds.add(row.enchant_id);
      node.appendChild(option(row.enchant_id,
        row.display_name+" · #"+row.enchant_id));
    }
  }
  $("dk-runeforge-status").textContent=state.dkRuneIds.size?
    "설치된 SimC 원본 확인 룬 "+state.dkRuneIds.size+"종 선택 가능":
    "SimC 룬 원본이 설치되지 않아 신규 선택 잠금";
  runeCompatibility();
  const status=$("season-option-catalog-status");
  const host=$("season-enchant-groups");
  const selector=$("season_enchant_finger1");
  const second=$("season_enchant_finger2");
  const other=$("season_enchant_other");
  state.installedOtherE0Choices=new Set();
  state.eagleApproved=false;
  state.exactUserEnchantIds=new Set();
  state.installedE0Ids=new Set();
  state.exactUserEnchantScope=null;
  selector.replaceChildren(option("","마법부여 없음 (기존 설정)"));
  selector.disabled=true;
  second.replaceChildren(option("","마법부여 없음 (검증 대기)"));
  second.disabled=true;
  other.replaceChildren(option("","마법부여 없음 (검증 대기)"));
  other.disabled=true;
  // The visible controls are the physical-slot owners. The legacy
  // single-select is only a compatibility mirror.
  for(const id of Object.values(directSlotSelectors)) {
    const node=$(id);
    node.replaceChildren(option("","선택 없음 (검증 대기)"));
    node.disabled=true;
  }
  host.replaceChildren();
  if(catalog?.schema==="v196_current_season_ui_catalog_v1" &&
     catalog.status==="FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY") {
    // Fresh v213 rows remain candidates. Even a verified installed v212
    // option with CHMV-owned E is not an executable user SimC profile yet.
    const registration=catalog.verified_installed_enchant_registrations;
    const rows=registration?.status===
      "INSTALLED_POLICY_A_REGISTRATIONS_RUNTIME_BINDING_PENDING" &&
      registration.runtime_selectable===false &&
      registration.new_approval_granted===false &&
      registration.installed_manifest_sha256===catalog.installed_manifest_sha256 &&
      catalog.source_scope==="VERIFIED_INSTALLED_V212_OPTION_CATALOG" &&
      Array.isArray(registration.items)?registration.items:[];
    status.textContent="이번 시즌 마법부여 원본 후보는 미승인 상태입니다. "+
      "검증된 직업 룬만 선택할 수 있으며 일반 마부는 잠금 유지."+
      (rows.length?" · 설치에 등록된 영구 마부 "+
       rows.length+"종은 사용자 최종 프로필 연결 전까지 실행 선택 불가":"");
    // This source-only catalogue remains globally unapproved. Exact
    // v528/v530/v532/v533 Native-witnessed choices live in a separate
    // read-only installed SHA scope and must also match current user input.
    // The separately signed v212/Policy A E0 subset is stat-accounting
    // ready. v098/v096 independently check final representative ring,
    // SimC enchant_id, actual item and cache identity before execution.
    // Prior exact v528 IDs retain their historical scoped entry instead.
    const sourceNamed=new Map((catalog.enchant_candidates?.items||[])
      .filter(x=>Number.isSafeInteger(x.enchant_id)).map(x=>[x.enchant_id,x]));
    const approvedVisible=sourceSupportedStrongRingEnchants(rows,catalog);
    const visibleIds=new Set(approvedVisible.map(x=>x.enchant_id));
    const e0Candidates=(Array.isArray(
      registration?.installed_E0_final_finger_candidates)?
      registration.installed_E0_final_finger_candidates:[]).filter(
        item=>visibleIds.has(item.enchant_id));
    for(const item of e0Candidates) {
      if(!Number.isSafeInteger(item.enchant_id)||
         item.enchant_id<=0 || item.slot!=="finger1/finger2" ||
         !rows.some(row=>row.enchant_id===item.enchant_id &&
           row.slot===item.slot &&
           row.chmv_budget_receipt_sha256===
              item.chmv_budget_receipt_sha256 &&
           !!row.verified_fixed_E &&
           ["crit_rating","haste_rating","mastery_rating",
             "versatility_rating"].every(k=>
               Number.isSafeInteger(row.verified_fixed_E[k]) &&
               row.verified_fixed_E[k]>=0&&row.verified_fixed_E[k]<=100000)))
        continue;
      state.installedE0Ids.add(item.enchant_id);
      const certified=rows.find(row=>row.enchant_id===item.enchant_id);
      const label=enchantVisibleLabel(certified,sourceNamed.get(item.enchant_id));
      for(const target of [selector,second]){
        const opt=option(String(item.enchant_id),label);
        opt.dataset.choiceBaseName=enchantSourceName(certified);opt.dataset.choiceNameKind="enchant";
        opt.dataset.choiceSuffix=label.slice(opt.dataset.choiceBaseName.length);
        if(Number.isSafeInteger(certified.physical_scroll_item_id))
          opt.dataset.choiceItemId=String(certified.physical_scroll_item_id);
        const source=sourceNamed.get(item.enchant_id);
        opt.dataset.choiceDetail=certified.official_effect_ko||source?.effect_description||"";
        opt.dataset.choiceFallbackDetail=source?.effect_description||enchantRatingLabel(certified);
        target.appendChild(opt);
      }
    }
    // Only signed installed v212 E0. v098 must still match actual
    // representative item and SimC input before running.
    const ordinarySlots=new Set(["head","neck","shoulders","back",
      "chest","wrists","hands","waist","legs","feet"]);
    const names={head:"머리",neck:"목",shoulders:"어깨",back:"등",
      chest:"가슴",wrists:"손목",hands:"손",waist:"허리",legs:"다리",
      feet:"발",main_hand:"주무기",off_hand:"보조무기"};
    for(const item of approvedVisible) {
      if(!Number.isSafeInteger(item.enchant_id)||item.enchant_id<=0 ||
        typeof item.verified_fixed_E!=="object"||
        item.verified_fixed_E===null ||
        Object.keys(item.verified_fixed_E).length!==4 ||
        !["crit_rating","haste_rating","mastery_rating",
          "versatility_rating"].every(k=>
            Number.isSafeInteger(item.verified_fixed_E[k]) &&
            item.verified_fixed_E[k]>=0 &&
            item.verified_fixed_E[k]<=100000) ||
        !/^[0-9a-f]{64}$/.test(item.chmv_budget_receipt_sha256||""))
        continue;
      // A signed weapon family can be SHOWN on each hand; only v216
      // may accept the actual final physical hand/subclass at Start.
      const slots=ordinarySlots.has(item.slot)?[item.slot]:
        item.slot==="WEAPON_SUBCLASS_NOT_YET_USER_SLOT_CERTIFIED"?
          ["main_hand","off_hand"]:[];
      const Elabel=enchantVisibleLabel(item,sourceNamed.get(item.enchant_id));
      for(const slot of slots) {
        const key=slot+":"+item.enchant_id;
        state.installedOtherE0Choices.add(key);
        other.appendChild(option(key,names[slot]+" · "+Elabel));
        const directId=directSlotSelectors[slot];
        if(directId) {
          const widget=$(directId);
          const opt=option(key,Elabel);
          if(ordinarySlots.has(slot)&&Array.isArray(item.primary_display_dps_specs)){
            opt.dataset.primaryDisplaySpecs=item.primary_display_dps_specs.join(",");
            opt.dataset.primaryOriginalDisabled=String(opt.disabled);
          }
          opt.dataset.choiceBaseName=enchantSourceName(item);opt.dataset.choiceNameKind="enchant";
          opt.dataset.choiceSuffix=Elabel.slice(opt.dataset.choiceBaseName.length);
          if(Number.isSafeInteger(item.physical_scroll_item_id))
            opt.dataset.choiceItemId=String(item.physical_scroll_item_id);
          opt.dataset.choiceDetail=item.official_effect_ko||sourceNamed.get(item.enchant_id)?.effect_description||"";
          opt.dataset.choiceFallbackDetail=sourceNamed.get(item.enchant_id)?.effect_description||enchantRatingLabel(item);
          widget.appendChild(opt);
          widget.disabled=false;
        }
      }
    }
    other.disabled=state.installedOtherE0Choices.size===0;
    const signedRingCount=state.installedE0Ids.size;
    const signedOrdinaryCount=state.installedOtherE0Choices.size;
    if(signedRingCount||signedOrdinaryCount) {
      if(signedRingCount)refreshExactEnchantAvailability();
      status.textContent="설치 검증 원본에서 마부별 정적 CHMV E 확인 · "+
        (signedRingCount?"반지 마부 "+signedRingCount+"종":"")+
        (signedRingCount&&signedOrdinaryCount?" · ":"")+
        (signedOrdinaryCount?"기타 일반 장비 마부 "+signedOrdinaryCount+"종":"")+
        " 선택 가능 · 검증된 모든 부위의 마부는 각 부위마다 하나씩 동시 선택 가능 · "+
        "최종 실물 ID와 SimC 입력은 실행 전에 다시 검증. "+
        "원본 미승인·고정 E 미확정 마부는 잠금 유지. 정적 E 양수는 예산에 한 번만 반영.";
    }
    const exact=catalog.verified_exact_user_enchant_runtime;
    if(exact?.status==="EXACT_V528_V530_V532_V533_USER_ONLY" &&
       exact.general_selectable===false &&
       exact.installed_manifest_sha256===catalog.installed_manifest_sha256 &&
       exact.game_build===catalog.season_build &&
       exact.target_ilevel===334 &&
       exact.scope?.class==="hunter" &&
       exact.scope?.spec==="survival" &&
       exact.scope?.race==="human" &&
       exact.scope?.finger1_item_id===268266 &&
       Array.isArray(exact.scope?.trinket_ids) &&
       exact.scope.trinket_ids.join(",")==="270175,270173" &&
       Array.isArray(exact.items) && exact.items.length===3 &&
       exact.items.map(x=>x.enchant_id).sort((a,b)=>a-b).join(",")===
          "7965,7967,8025" &&
       exact.items.every(x=>x.status==="EXACT_RUNTIME_NATIVE_WITNESSED")) {
      state.exactUserEnchantScope=exact.scope;
      for(const row of exact.items) {
        state.exactUserEnchantIds.add(row.enchant_id);
        if(!state.installedE0Ids.has(row.enchant_id))
          selector.appendChild(option(String(row.enchant_id),
            row.name+" · #"+row.enchant_id+" · 특정 사용자 Native 검증"));
      }
      refreshExactEnchantAvailability();
      const oldScope="반지 1의 기존 3종은 생존 사냥꾼 334·검증 장비 조건에서만 사용 가능하며 "+
        "조건이 다르면 실행 전 차단됩니다.";
      if(signedRingCount||signedOrdinaryCount)
        status.textContent+=" "+oldScope;
      else
        status.textContent="이번 시즌 일반 원본 마부 후보는 미승인입니다. "+oldScope;
    }
    if(rows.length) {
      const details=document.createElement("details");
      details.className="catalog-source-group";
      const summary=document.createElement("summary");
      summary.textContent="설치 검증 등록 "+rows.length+
        "종 · 정확한 정적 E 확정 항목만 입력 가능, 나머지는 적용 대기";
      details.appendChild(summary);
      const list=document.createElement("ul");
      for(const item of rows) {
        const li=document.createElement("li");
        const stats=["crit_rating","haste_rating","mastery_rating",
          "versatility_rating"];
        const hasE=!!item.verified_fixed_E &&
          typeof item.verified_fixed_E==="object" &&
          stats.every(k=>Number.isSafeInteger(item.verified_fixed_E[k]) &&
            item.verified_fixed_E[k]>=0);
        li.textContent="마부 #"+item.enchant_id+" · "+
          item.slot+" · 최고 검증 등급 "+item.highest_verified_quality_rank+
          (hasE?(stats.every(k=>item.verified_fixed_E[k]===0)
            ?" · 정적 CHMV E=0 (정상, 효과는 SimC 처리)"
            :" · 고정 E 원본 확인"):" · 고정 E 미확정")+
          (state.installedE0Ids.has(item.enchant_id) &&
             item.slot==="finger1/finger2"
            ?" · 반지 1·2 중 한 곳 선택 가능, 실행 전 장비/SimC 확인"
            :state.installedOtherE0Choices.has(
                item.slot+":"+item.enchant_id)
            ?" · 기타 일반 장비 선택 가능, 실행 전 장비/SimC 확인"
            :" · 최종 SimC 프로필 연결 대기 (선택 불가)");
        list.appendChild(li);
      }
      details.appendChild(list);
      host.appendChild(details);
    }
    return;
  }
  if(catalog?.schema!=="v196_current_season_ui_catalog_v1" ||
     catalog?.status!=="SOURCE_COMBINED_WITH_CLEAR_APPROVAL_BOUNDARY") {
    status.textContent="이번 빌드·ilvl의 룬·마부 검증 목록이 없습니다. 새 실행 선택은 잠금 상태이며 저장 세션 결과는 유지됩니다.";
    return;
  }
  const enchants=catalog.enchant_candidates||{};
  const selectable=(enchants.items||[]).filter(x=>x.ui_selectable===true);
  if(enchants.total!==(enchants.items||[]).length ||
     selectable.length!==enchants.selectable_count ||
     selectable.length>1 ||
     selectable.some(x=>x.enchant_id!==7967 ||
       x.effect_family!=="crit_effectiveness" ||
       x.static_CHMV_budget_impact!=="NO_INCREMENT_FROM_NONCHMV_EFFECT")) {
    status.textContent="마법부여 선택 승인 상태가 일치하지 않아 목록을 차단했습니다.";
    return;
  }
  state.eagleApproved=selectable.length===1;
  if(state.eagleApproved) {
    selector.appendChild(option("7967","독수리의 눈 · 치명타 효과 증가 (CHMV 변동 없음)"));
    selector.disabled=false;
  }
  const raw=catalog.related_source_counts||{};
  status.textContent="게임 빌드 "+catalog.season_build+
    " · SimC "+catalog.simc_revision.slice(0,10)+
    " · 일반장비 후보 "+(raw.gear_item_candidates??"?")+
    " · 티어 ID "+(raw.tier_piece_ids??"?")+
    " · 음식 원시 후보 "+(raw.food_raw_item_candidates??"?")+
    " · 물약 원시 후보 "+(raw.potion_raw_item_candidates??"?")+
    " · SimC 장식/다크문 효과 등록 "+(raw.embellishment_darkmoon_registrations??"?")+
    " · 보석 속성 기록 "+(raw.gem_property_records??"?")+
    " · 최고 품질 마부 후보 "+enchants.total+
    "개 (독수리의 눈 "+(state.eagleApproved?"1종 선택 가능":"미검증 잠금")+
    " · 나머지 마부는 잠금)"+
    (catalog.one_enchant_native_evidence_status==="EXACT_SCOPE_OBSERVED_READ_ONLY"?
      " · 조건부 마부 Native 증거 1건 관측":
      " · 조건부 마부 Native 증거 확인 불가, 수치 표시 생략");
  const names={boots:"장화",chest:"가슴",helm:"머리",ring:"반지",
               shoulders:"어깨",weapon:"무기"};
  for(const kind of ["helm","shoulders","chest","boots","ring","weapon"]) {
    const rows=enchants.items.filter(x=>x.kind===kind);
    if(!rows.length)continue;
    const detail=document.createElement("details");
    detail.className="catalog-source-group";
    const head=document.createElement("summary");
    head.textContent=(names[kind]||kind)+" · "+rows.length+
      "종 · 가장 높은 등록 품질 · 선택 기능 준비 중";
    detail.appendChild(head);
    const list=document.createElement("ul");
    for(const entry of rows) {
      const li=document.createElement("li");
      const kind=entry.preferred_if_same_effect_source;
      const qualifier=kind==="STRONGER_VARIANT_REPORTED"?
        " · 동일 효과 상위형 후보":
        kind==="WEAKER_VARIANT_REPORTED"?
        " · 같은 효과의 더 강한 후보 존재":
        kind==="DISTINCT_EFFECT_NO_DOMINANCE"?
        " · 별개의 효과이므로 유지":"";
      const proof=entry.measured_E_in_one_simc_native_scope;
      const observed=proof?
        " · Native 관측: 가속 +"+proof.haste_rating+
        " (냉법 334·Linux SimC 한정, gear_* 중복 가산 없음)":"";
      li.textContent=(entry.display_name||entry.token)+
        " · "+(entry.effect_description||"효과 원본 연결 필요")+
        qualifier+" · enchant ID "+entry.enchant_id+
        " · 최고 관측 등급 "+entry.highest_source_quality_rank+
        observed+(entry.ui_selectable?" · 사용자 선택 가능 (고정 CHMV B/T 불변)":
                  " · 사용자 선택은 아직 비활성");
      list.appendChild(li);
    }
    detail.appendChild(list);
    host.appendChild(detail);
  }
}
function installOptions(options) {
  state.options=options;
  state.defaultOptionalChoices=options.current_season_product_choices;
  const label=(key,value)=>options.display_labels?.[key]?.[String(value)]??
    String(value);
  // /options also contains source-known historical v108 tokens for saved
  // sessions; the actual product always uses current_season_product=true.
  // Render ONLY its explicit approved subset. A missing/malformed subset
  // fails closed to a no-optional-effect source_default (SimC disabled).
  const approved=options.current_season_product_choices;
  for(const name of ["food","potion","augmentation"]) {
    const offered=options[name]||[];
    const permitted=approved?.schema==="v113_current_season_optional_consumables_v1" &&
      approved?.source_default_simc_token==="disabled" &&
      Array.isArray(approved[name])&&approved[name].includes("source_default") &&
      approved[name].every(token=>offered.includes(token)) ?
      approved[name]:["source_default"];
    populateSelect(name,permitted,v=>v==="source_default"?
      (name==="augmentation"?"미사용 (이번 시즌 기본)":"미사용"):label(name,v));
  }
  // Preserve historical catalogues in /options, but never advertise a
  // diamond or season module selection that v218 cannot admit at runtime.
  const seasonScope=approved?.schema==="v113_current_season_optional_consumables_v1";
  const diamonds=seasonScope && Array.isArray(approved.diamond_id) &&
    approved.diamond_id.includes(0) &&
    approved.diamond_id.every(id=>(options.diamond_id||[]).includes(id)) ?
    approved.diamond_id:[0];
  populateSelect("diamond",diamonds,v=>v===0?
    "선택 없음 (이번 시즌 기본)":label("diamond_id",v));
  const omnium=seasonScope && Array.isArray(approved.omnium_talents) &&
    approved.omnium_talents.includes("source_default") &&
    approved.omnium_talents.every(token=>(options.omnium_talents||[]).includes(token)) ?
    approved.omnium_talents:["source_default"];
  populateSelect("omnium",omnium,v=>({
     source_default:"전문화 기본값 유지 (추가 선택 미검증)",
     row4_crit:"치명",row4_haste:"가속",
     row4_mastery:"특화",row4_vers:"유연"
  })[v]||label("omnium_talents",v));
  refreshDefaultConsumableSummaries();
  refreshCraftChoices();
}

function displaySimcConnectionFacts(result,restored=false){
  const saved=result?.saved;
  if(!saved){
    renderSettingsStatusFacts("simc-connection-status-facts","pending",
      "SimC 연결 정보 없음",[
        {label:"실행파일 상태",value:"확인·저장 필요",tone:"pending"},
        {label:"게임 데이터 빌드",value:"확인 전",tone:"pending"}
      ],"경로·revision을 입력하고 연결 확인을 실행해야 합니다.");
    return;
  }
  const justVerified=result.verified_now===true&&!restored;
  const build=typeof saved.observed_game_build==="string"&&
    /^\d+(?:\.\d+){3}$/.test(saved.observed_game_build)?
      saved.observed_game_build:"출력에서 확인되지 않음";
  const revision=typeof saved.revision==="string"&&
    /^(?:[a-f0-9]{7,12}|[a-f0-9]{40})$/.test(saved.revision)?
      saved.revision:"확인 필요";
  const printed=saved.revision_identity==="SIMC_CLI_PRINTED_REVISION_VERIFIED";
  renderSettingsStatusFacts("simc-connection-status-facts",
    justVerified?"ok":"pending",
    justVerified?"SimC CLI 실행 확인 · 설정 저장 완료":
      "저장된 SimC 설정 불러옴 · 현재 실행 검증 전",[
      {label:justVerified?"SimC 출력 게임 빌드":"저장 당시 게임 빌드",
       value:build,tone:build==="출력에서 확인되지 않음"?"pending":"neutral"},
      {label:"입력된 Git revision",value:revision},
      {label:"revision 확인 수준",
       value:printed?"당시 CLI 출력과 일치":
             "입력값·파일명 확인 수준 (독립 인증 전)",
       tone:printed?"ok":"pending"},
      {label:"현재 게임·시즌 일치",value:"별도 원본 검증 필요",
       tone:"pending"}
    ],justVerified?
    "SimC CLI 연결 검사는 DPS 계산이 아닙니다. 이 빌드가 현재 게임 시즌과 호환되는지는 환경 구축에서 별도로 확인합니다.":
    "이전 연결 설정을 읽었을 뿐 현재 simc.exe를 다시 실행해 검사한 것은 아닙니다. 연결 확인·저장으로 재검증할 수 있습니다.");
}
// Confirm a manual SimC link explicitly; the persisted local path is not
// a season provenance receipt or proof of the user's declared Git revision.
function displaySimcConnectionReceipt(result,restored=false) {
  const saved=result?.saved;
  const home=document.getElementById("home-simc-info");
  const gameInfo=document.getElementById("home-game-info");
  if(home)home.textContent=saved?.revision?
    "SimC revision "+saved.revision.slice(0,12)+" · 업데이트 날짜 미기록":"SimC 연결 정보 없음";
  if(gameInfo)gameInfo.textContent=saved?.observed_game_build?
    "저장된 SimC 게임 빌드 "+saved.observed_game_build:"게임 빌드 확인 전";
  const line=$("simc-connection-status");
  if(!saved){
    displaySimcConnectionFacts(result,restored);
    line.textContent="확인·저장한 SimC 설정이 없습니다. 경로와 Git revision을 입력한 뒤 확인해 주세요.";
    return;
  }
  displaySimcConnectionFacts(result,restored);
  const game=saved.observed_game_build?
    " · SimC 출력 게임 데이터 빌드 "+saved.observed_game_build:
    " · 내장 게임 빌드는 출력에서 판독되지 않음";
  const revisionVerified=saved.revision_identity==="SIMC_CLI_PRINTED_REVISION_VERIFIED"?
    " · CLI가 출력한 Git revision과 입력값 일치":
    " · Git revision은 입력값·파일명 확인 수준(독립 인증 아님)";
  line.textContent=(restored?
    "저장된 SimC 설정을 불러왔습니다. 현재 실행파일의 재검증은 아직 수행하지 않았습니다.":
    "SimC CLI 기동 확인 및 설정 저장 완료 (DPS 계산 0회).")+
    game+revisionVerified+
    " · 현재 게임·시즌 원본 일치는 환경 구축에서 별도 확인합니다.";
}
async function refreshSavedSimcConnection() {
  const result=await api("/api/v1/simc-connection/status");
  if(result.saved){
    for(const [id,key] of [["binary","binary"],["revision","revision"],
                           ["static_cache","static_cache"]]){
      if(!field(id))$(id).value=result.saved[key]||"";
    }
  }
  displaySimcConnectionReceipt(result,true);
  return result;
}
async function confirmSimcConnection() {
  const button=$("simc-connection-confirm-btn");
  const message=$("simc-connection-status");
  const binary=field("binary"),rawRevision=field("revision"),
        revision=rawRevision.toLowerCase();
  const static_cache=field("static_cache");
  state.simcConnectionObservation=null;
  if(!binary||!$( "binary" ).checkValidity()||
     !revision||!/^(?:[a-f0-9]{7,12}|[a-f0-9]{40})$/.test(revision)){
    message.textContent="실행파일 경로와 정확한 Git revision(7~12 또는 40자리)을 확인해 주세요.";
    renderSettingsStatusFacts("simc-connection-status-facts","error",
      "SimC 입력값 확인 필요",[
        {label:"연결 상태",value:"요청 전 차단",tone:"error"},
        {label:"입력 조건",value:"실행파일 경로·Git revision 확인"}
      ],"이전에 저장한 SimC 설정은 변경되지 않습니다.");
    $("simc-technical-panel").open=true;
    throw Error("SIMC_CONNECTION_INPUTS_INVALID");
  }
  button.disabled=true;
  button.textContent="SimC 연결 확인 중…";
  message.textContent="선택한 simc.exe를 display_build=2로 기동 확인 중입니다. DPS 계산은 실행하지 않습니다.";
  renderSettingsStatusFacts("simc-connection-status-facts","pending",
    "SimC CLI 연결 확인 중",[
      {label:"실행파일 검사",value:"진행 중",tone:"pending"},
      {label:"게임 데이터 빌드",value:"CLI 응답 대기",tone:"pending"}
    ],"현재 연결 검증만 진행합니다. DPS 최적화는 시작하지 않습니다.");
  try{
    const result=await api("/api/v1/simc-connection/confirm",{
      method:"POST",payload:{binary,revision,static_cache}});
    if(field("binary")!==binary||field("revision")!==rawRevision||
       field("static_cache")!==static_cache)
      throw Error("SIMC_CONNECTION_INPUTS_CHANGED");
    if(result.verified_now!==true||!result.saved)
      throw Error("SIMC_CONNECTION_CONFIRMATION_NOT_VERIFIED");
    $("revision").value=revision;
    displaySimcConnectionReceipt(result,false);
    rememberSelectedSimcBuild(result.saved.observed_game_build);
    rememberGuideSimcConnection();
    $("simc-auto-prepare-status").textContent="기존 SimC CLI 연결 확인·저장 완료 · 현재 Live 빌드 일치는 별도 확인합니다.";
    setNotice("SimC 연결 확인·저장 완료 · 시즌 원본 검증은 별도입니다.");
  }catch(err){
    message.textContent="SimC 설정 확인·저장 실패 ("+err.message+
      "). 실행파일·Git revision·선택 캐시 경로를 확인하세요. 기존 저장 설정은 유지됩니다.";
    renderSettingsStatusFacts("simc-connection-status-facts","error",
      "SimC 연결 확인 실패",[
        {label:"현재 시도",value:"연결·저장 실패",tone:"error"},
        {label:"오류 코드",value:/^[A-Z][A-Z0-9_]{0,119}$/.test(err.message)?
          err.message:"상세 확인 필요",tone:"error"}
      ],"기존 저장 설정은 유지됩니다. 이번 연결 검증을 성공으로 표시하지 않습니다.");
    throw err;
  }finally{
    button.disabled=false;
    button.textContent="SimC 연결 확인·저장";
  }
}

// Settings: user-triggered official SimC download, separate from season DB.
// The existing manually supplied binary remains usable and is never overwritten.
let simcOffer=null;
let manualSimcBeforeUpdate=null;
function rememberPreManagedBinary() {
  if(manualSimcBeforeUpdate||!field("binary"))return;
  manualSimcBeforeUpdate={binary:field("binary"),revision:field("revision")};
  try{localStorage.setItem("simc_secondary_manual_simc_before_update",
                           JSON.stringify(manualSimcBeforeUpdate));}catch{}
}
function savedPreManagedBinary() {
  if(manualSimcBeforeUpdate)return manualSimcBeforeUpdate;
  try{
    const parsed=JSON.parse(localStorage.getItem("simc_secondary_manual_simc_before_update"));
    if(parsed&&typeof parsed.binary==="string"&&typeof parsed.revision==="string"
       &&parsed.binary.length<=4096&&/^[a-f0-9]{7,40}$/i.test(parsed.revision))
      return parsed;
  }catch{}
  return null;
}
function managedFullSimcSourceRevision(data) {
  // v664: A source-built managed executable already has a 40-char source
  // commit in its installed receipt. Reuse that ID rather than performing
  // GitHub's huge /commits/<short> lookup at season-build time.
  // This is a receipt-backed identity, not an upstream signature or READY.
  const installed=data?.installed||{};
  const full=installed.source_revision_full,short=installed.revision_short;
  return typeof full==="string"&&/^[a-f0-9]{40}$/.test(full)&&
    typeof short==="string"&&/^[a-f0-9]{7,12}$/.test(short)&&
    full.startsWith(short)?full:null;
}
function renderHomeManagedSimc(data){
  const installed=data?.installed;
  const home=document.getElementById("home-simc-info");
  if(!home||!installed||data.active_binary!==field("binary"))return;
  const date=typeof installed.activated_at_utc==="string"&&/^\d{4}-\d{2}-\d{2}T/.test(installed.activated_at_utc)?
    installed.activated_at_utc.slice(0,10)+" (UTC 설치/업데이트)":"업데이트 날짜 미기록";
  home.textContent="SimC "+installed.filename+" · "+date;
  const game=document.getElementById("home-game-info");
  if(game)game.textContent=installed.source_game_build?
    "SimC 원본 게임 빌드 "+installed.source_game_build:"SimC 게임 빌드 확인 전";
}
function applyManagedSimc(data) {
  if(!data?.active_binary||!data?.installed)return false;
  state.simcConnectionObservation=null;
  $("binary").value=data.active_binary;
  $("revision").value=managedFullSimcSourceRevision(data)||
    data.installed.revision_short;
  // v977's official and existing self-built receipts are bound to the
  // exact installed binary. No remote check or new CLI call here.
  rememberSelectedSimcBuild(data.installed.source_game_build||
    (["ALREADY_COMPATIBLE_MANAGED","OFFICIAL_BINARY_INSTALLED",
      "PUBLIC_SELF_BUILT_BINARY_INSTALLED","LOCAL_SOURCE_BUILT_INSTALLED"].includes(data.status)?data.game_build:null));
  const verifiedNow=data.connection_preference_saved===true&&
    ["ALREADY_COMPATIBLE_MANAGED","OFFICIAL_BINARY_INSTALLED",
      "PUBLIC_SELF_BUILT_BINARY_INSTALLED","LOCAL_SOURCE_BUILT_INSTALLED"].includes(data.status);
  if(verifiedNow)rememberGuideSimcConnection();
  renderHomeManagedSimc(data);
  $("simc-connection-status").textContent=data.connection_preference_saved===false?
    "관리 SimC 적용 완료 · 선택 저장 실패. 다음 실행 전에 기존 연결을 확인하세요.":
    verifiedNow?"관리 SimC 연결 확인·저장 완료 · 시즌 환경 확인으로 진행하세요.":
    "관리 SimC 경로 선택됨 · 연결 확인·저장을 실행할 수 있습니다.";
  renderSettingsStatusFacts("simc-connection-status-facts",verifiedNow?"ok":"pending",
    verifiedNow?"관리 SimC 연결 확인·저장 완료":"관리 SimC 경로 선택됨",[
      {label:"게임 데이터 빌드",value:verifiedNow?(data.game_build||data.installed.source_game_build||"확인됨"):"현재 CLI 검증 전",tone:verifiedNow?"ok":"pending"},
      {label:"Git revision 입력값",value:field("revision")}
    ],verifiedNow?"호환 SimC 확보·연결 완료. 시즌 환경 준비 상태는 별도로 확인합니다.":
      "저장된 관리 설치본을 선택했습니다. 현재 CLI 재검증이나 시즌 환경 완료를 의미하지 않습니다.");
  return true;
}
function displaySimcUpdater(data) {
  const supported=Boolean(data.windows_supported);
  $("simc-check-btn").disabled=!supported;
  $("simc-rollback-btn").disabled=!supported||!data.installed;
  const current=data.installed;
  renderHomeManagedSimc(data);
  $("simc-update-status").textContent=!supported?
    "SimC 업데이트 관리는 Windows x64에서 지원합니다. 직접 지정한 경로는 유지됩니다.":
    current?"관리 중: "+current.filename+" · "+current.revision_short+
      " · SHA256 "+current.sha256.slice(0,16)+"…":
    "앱 관리 SimC 없음 · 직접 지정한 실행 파일은 변경하지 않습니다.";
  if(supported&&!data.archive_extractor_available)
    $("simc-update-status").textContent+=" · 7z 압축 해제 기능이 필요합니다.";
  $("simc-local-install-status").textContent=!supported?
    "SimC 설치 관리는 Windows x64에서만 지원합니다.":
    !data.archive_extractor_available?
    "7-Zip 실행파일과 Python 7z 해제 기능을 모두 찾지 못했습니다. 프로그램 설치 환경을 복구하거나 아래 7-Zip 안내를 이용하세요.":
    "7z 압축 해제 기능 준비됨 (설치된 7-Zip 또는 프로그램 Python) · 공식 Windows x64 .7z 설치가 가능합니다.";
}
async function refreshSimcUpdater(preferManaged=false,savedConnection=null) {
  const status=await api("/api/v1/simc-updates/status");
  displaySimcUpdater(status);
  if(status.active_binary&&(preferManaged||!field("binary")))applyManagedSimc(status);
  else if(preferManaged&&!status.active_binary&&status.previous?.sha256&&
          savedConnection?.binary_sha256===status.previous.sha256){
    // The only saved connection was the now-deactivated managed binary.
    // Do not silently resurrect it after rollback.
    $("binary").value="";$("revision").value="";
    state.simcBuildObservation=null;
    state.simcConnectionObservation=null;
    $("simc-connection-status").textContent="관리 SimC가 해제되었습니다. 자동 설치 또는 기존 설치 직접 연결을 이용하세요.";
  } else {
    // Preserve an independently selected executable. Only upgrade a saved
    // short revision if this is the SAME managed executable, the short ID is
    // exactly its saved managed prefix, and a 40-char source receipt exists.
    // Do not silently rewrite the durable user setting: explicit confirmation
    // remains necessary to save the newly displayed full revision.
    const full=managedFullSimcSourceRevision(status);
    if(full&&field("binary")===status.active_binary&&
       field("revision")===status.installed.revision_short) {
      $("revision").value=full;
      renderSettingsStatusFacts("simc-connection-status-facts","pending",
        "관리 SimC 전체 원본 SHA 입력됨 · 다시 저장 필요",[
          {label:"Git 원본 SHA 입력값",value:full},
          {label:"CLI 연결 상태",value:"전체 SHA 반영 후 검증 전",tone:"pending"}
        ],"화면 입력값만 변경했습니다. 기존 저장값과 실행파일 검증 결과는 그대로이며 자동으로 인증되지는 않습니다.");
      $("simc-connection-status").textContent=
        "관리 자체 빌드의 전체 소스 Git SHA를 현재 입력칸에 적용했습니다. "+
        "GitHub 단축 revision 조회 없이 시즌 원본을 확인할 수 있습니다. "+
        "다음 실행에도 저장하려면 ‘SimC 연결 확인·저장’을 눌러주세요.";
    }
  }
  return status;
}
const SIMC_LOCAL_BUILD_PHASES=Object.freeze({
  CHECK_EXISTING:["기존 설치 확인","기존 관리 설치 상태를 확인하세요."],
  VERIFY_EXISTING:["기존 실행파일 검증","기존 실행파일과 현재 게임 빌드를 확인하세요."],
  TOOLS:["빌드 도구 확인","Git, Visual Studio C++ Build Tools, Windows SDK, CMake, Ninja 설치 상태를 확인하세요."],
  PREPARE_LOG:["빌드 작업 폴더 준비","관리 폴더 접근 권한과 디스크 여유 공간을 확인하세요."],
  INSTALL_TOOLS:["빌드 도구 설치","설치 프로그램의 오류, 관리자 승인 및 디스크 여유 공간을 확인하세요."],
  CHECK_LIVE:["현재 게임 빌드 재확인","네트워크와 현재 게임 빌드를 확인한 뒤 자동 확보를 다시 실행하세요."],
  SOURCE:["공식 소스 다운로드·검증","Git 연결, 디스크 공간 및 소스 검증 오류를 확인하세요."],
  CONFIGURE:["CLI 빌드 설정","CMake 설정 및 C++ 컴파일러·Windows SDK 구성을 확인하세요."],
  COMPILE:["SimC CLI 컴파일","컴파일 오류 및 디스크·메모리 여유를 아래 로그에서 확인하세요."],
  VERIFY:["새 실행파일·내장 게임 빌드 검증","실행파일 검증 오류를 확인하세요. 기존 설치를 강제로 교체하지 않습니다."]
});
function simcLocalBuildFailureMessage(err){
  if(err.safeStage!=="SIMC_LOCAL_BUILD")return null;
  const info=Object.hasOwn(SIMC_LOCAL_BUILD_PHASES,err.safeBuildPhase)?
    SIMC_LOCAL_BUILD_PHASES[err.safeBuildPhase]:["로컬 빌드","실패 원인을 확인하세요."];
  const code=/^[A-Z][A-Z0-9_]{1,119}$/.test(err.message||"")?err.message:"SIMC_LOCAL_BUILD_FAILED";
  const next=code==="SIMC_LOCAL_LIVE_BUILD_CHANGED"?
    "빌드 준비 또는 실행 중 게임 빌드가 변경되었습니다. 현재 게임에 맞는 소스를 확인하도록 자동 확보를 다시 실행하세요.":
    code==="SIMC_LOCAL_WINGET_UNAVAILABLE"?
    "Windows 앱 설치 관리자(winget) 또는 필요한 빌드 도구 설치 상태를 확인하세요.":info[1];
  const path=err.localBuildLogPath;
  const log=typeof path==="string"&&path.length<=2048&&!/[\x00-\x1f\x7f]/.test(path)?
    " · 이번 시도의 로컬 로그: "+path+" (다음 빌드에서 덮어쓰므로 필요하면 먼저 복사하세요. 공유 전 개인정보를 확인하세요.)":
    " · 이번 시도의 로그 파일 위치가 기록되지 않았습니다.";
  return info[0]+" 실패 ("+code+") · "+next+log+" 기존 설치·계산 기록은 유지됩니다.";
}
function beginSimcPrepareActivity(){
  const section=$("simc-prepare-running"),elapsed=$("simc-prepare-elapsed");
  const started=Date.now();
  const progressId=window.crypto?.getRandomValues?
    Array.from(window.crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,"0")).join(""):null;
  const labels={
    CHECK_LIVE:"현재 KR Live 게임 빌드 확인",CHECK_EXISTING:"기존 SimC 설치 확인",
    VERIFY_SAVED:"기존 연결 검증",CHECK_OFFICIAL:"공식 배포본·소스 호환 확인",
    DOWNLOAD_OFFICIAL:"공식 실행파일 다운로드",CHECK_PUBLIC_CACHE:"기존 공개 자체 빌드 확인",
    VERIFY_PUBLIC_SOURCE:"공개 자체 빌드 원본 확인",DOWNLOAD_PUBLIC:"공개 자체 빌드 다운로드",
    VERIFY_ARCHIVE:"다운로드 파일·영수증 검증",EXTRACT_INSTALL:"압축 해제·설치",
    VERIFY_CLI:"실행파일·내장 게임 빌드 검증",SAVE_CONNECTION:"연결 설정 저장",
    CHECK_SOURCE_FALLBACK:"공식 소스 빌드 가능 여부 확인",LOCAL_BUILD:"로컬 빌드 준비",
    TOOLS:"빌드 도구 확인",VERIFY_EXISTING:"기존 실행파일 검증",PREPARE_LOG:"빌드 작업 폴더 준비",
    INSTALL_TOOLS:"최초 빌드 도구 설치",SOURCE:"공식 소스 다운로드·검증",
    CONFIGURE:"CLI 빌드 설정",COMPILE:"SimC CLI 컴파일",VERIFY:"게임 빌드·실행파일 검증",
    CONSENT:"빌드 도구 설치 동의 확인"
  };
  let phase="CHECK_LIVE",stopped=false,reading=false,paused=false,nextPoll=started+1000,epoch=0;
  state.simcPrepareActivity=true;
  section.hidden=false;
  const render=()=>{
    elapsed.textContent=Math.floor((Date.now()-started)/1000)+"초 경과 · "+(labels[phase]||"서버 작업 확인 중");
    updateUserGuide();
  };
  const tick=()=>{
    render();
    if(!progressId||stopped||reading||paused||Date.now()<nextPoll)return;
    reading=true;nextPoll=Date.now()+2000;const observedEpoch=epoch;
    api("/api/v1/simc-updates/prepare-progress?request_id="+progressId).then(data=>{
      if(!stopped&&observedEpoch===epoch&&Object.hasOwn(labels,data?.phase)){phase=data.phase;render();}
    }).catch(()=>{if(!stopped&&observedEpoch===epoch){phase=null;render();}})
      .finally(()=>{reading=false;});
  };
  render();
  const clock=window.setInterval(tick,1000);
  const stop=()=>{stopped=true;epoch++;window.clearInterval(clock);section.hidden=true;state.simcPrepareActivity=false;updateUserGuide();};
  stop.progressId=progressId;
  stop.consent=()=>{paused=true;epoch++;phase="CONSENT";render();};
  stop.resume=()=>{paused=false;epoch++;phase="CHECK_LIVE";nextPoll=Date.now();render();};
  return stop;
}
function simcProvisionFailureMessage(result) {
  const diag=result.source_diagnostics||{};
  const head=diag.head_source||{};
  const build=v=>typeof v==="string"&&/^\d+(?:\.\d+){3}$/.test(v)?v:null;
  const code=v=>typeof v==="string"&&/^[A-Z][A-Z0-9_]{1,100}$/.test(v)?v:null;
  let reason;
  if(result.status==="LIVE_UPDATE_SOURCE_APPROVAL_REQUIRED")
    reason="현재 Live에 맞는 공식 갱신 브랜치가 있습니다. 미병합 원본이므로 별도 동의가 필요합니다.";
  else if(result.status==="LOCAL_BUILD_TOOLS_REQUIRED")
    reason="호환 공식 소스를 확인했습니다. 로컬 빌드 도구 설치 동의가 필요합니다.";
  else if(result.status==="LOCAL_BUILD_RESTART_REQUIRED")
    reason="빌드 도구 설치 후 Windows를 재시작하고 SimC 자동 확보·설치를 실행하세요.";
  else if(result.status==="SOURCE_BUILD_REQUIRES_REMOTE_BUILDER")
    reason="현재 게임과 일치하는 공식 소스는 확인했지만 호환 실행파일을 확보하지 못했습니다. 자동 확보에서 로컬 빌드 가능 여부를 다시 확인하세요.";
  else if(head.status==="BUILD_MISMATCH"&&build(head.source_build)&&build(result.game_build)&&head.source_build!==result.game_build)
    reason="최신 공식 SimC 소스의 게임 빌드는 "+head.source_build+"입니다. 현재 KR Live "+result.game_build+"와 다르므로 이 소스를 컴파일해도 해결되지 않습니다. 공식 소스 갱신 후 자동 확보·설치를 다시 실행하세요.";
  else if(head.status==="UNVERIFIED")
    reason="최신 공식 SimC 소스의 게임 빌드를 확인하지 못했습니다. 소스 조회·검증 실패이며 실제 빌드 불일치 여부는 미확정입니다. 네트워크 연결을 확인하고 자동 확보·설치를 다시 실행하세요.";
  else
    reason="현재 Live 빌드에 일치하는 다운로드 가능한 실행파일을 확보하지 못했습니다. 공식 소스 호환 여부는 확인되지 않았습니다.";
  const details=[];
  if(code(head.problem))details.push("공식 소스: "+head.problem);
  const liveUpdate=diag.live_update_source||{};
  if(liveUpdate.status==="NOT_FOUND")details.push("해당 Live 갱신 브랜치 미발견");
  if(code(liveUpdate.problem))details.push("Live 갱신 원본: "+liveUpdate.problem);
  if(code(diag.official_index_problem))details.push("공식 배포 조회: "+diag.official_index_problem);
  if(code(diag.official_install_error))details.push("공식 배포 설치: "+diag.official_install_error);
  if((diag.public_release_errors??result.public_release_errors)>0)details.push("공개 자체 빌드 조회 또는 검증·설치 실패");
  return reason+(details.length?" · "+details.join(" · ")+".":"");
}
async function autoPrepareSimc({combined=false}={}) {
  const status=$("simc-auto-prepare-status");
  const button=$("simc-auto-prepare-btn");
  if(!window.confirm("현재 한국 Live 빌드에 맞는 기존 SimC를 확인하고, 없으면 공식 배포본 또는 기존 자체 빌드를 다운로드합니다. 모두 없으면 공식 소스를 이 PC에서 컴파일합니다. 연결 확인과 저장까지 자동으로 처리할까요?"+(combined?"\n\n이어서 시즌 환경을 자동으로 확인·준비합니다. 필요 시 공식 안정 배포판이 아닌 Live 갱신 브랜치의 정확한 커밋을 검증해 빌드하고, C++ Build Tools·Windows SDK·CMake·Ninja·Git 설치(수 GB, Windows 관리자 승인 가능)를 진행합니다. Microsoft/Git 설치 및 소스·패키지 라이선스 약관에 동의하는 경우 확인을 선택하세요. 시즌이 바뀌면 이전 시즌의 영약·보석·기름 선택만 해제하며, 기존 검증 자료를 보존·재사용합니다. 필요한 원본 수집 및 정적 SimC 측정이 발생할 수 있습니다. DPS 계산은 시작하지 않습니다.":"")))return false;
  button.disabled=true;
  rememberPreManagedBinary();
  status.textContent="현재 게임 빌드 및 호환 SimC 확보 경로 확인 중…";
  $("simc-technical-panel").open=false;
  $("simc-auto-prepare-facts").hidden=true;
  const activity=beginSimcPrepareActivity();
  try{
    let result=await api("/api/v1/simc-updates/prepare-auto",
      {method:"POST",payload:{allow_local_build:true,...(combined?{allow_tool_install:true}:{})},progressId:activity.progressId});
    let approvedLiveUpdateSha=null;
    // Bind approval to the exact source, never to a floating branch.
    // A second offer (branch moved) is displayed without auto approval.
    if(result.status==="LIVE_UPDATE_SOURCE_APPROVAL_REQUIRED"){
      const source=result.source_only_candidate||{};
      if(typeof source.revision_full==="string"&&/^[a-f0-9]{40}$/.test(source.revision_full)){
        if(!combined)activity.consent();
        if(combined||window.confirm("현재 KR Live "+result.game_build+"에 맞는 공식 SimC 게임 데이터 갱신 브랜치가 있습니다. 아직 기본 브랜치에 병합되지 않았을 수 있으며 공식 안정 배포판이 아닙니다.\n\n"+source.source_branch+"\n"+source.revision_full+"\n\n이 정확한 커밋으로 로컬 컴파일하고 실제 실행파일 검증 후 연결할까요?")){
          approvedLiveUpdateSha=source.revision_full;
          if(!combined)activity.resume();
          result=await api("/api/v1/simc-updates/prepare-auto",
            {method:"POST",payload:{allow_local_build:true,approved_live_update_sha:approvedLiveUpdateSha,...(combined?{allow_tool_install:true}:{})},progressId:activity.progressId});
        }
      }
    }
    if(!combined&&result.status==="LOCAL_BUILD_TOOLS_REQUIRED"){
      activity.consent();
      if(window.confirm("호환 실행파일이 없어 이 PC에서 공식 SimC 소스를 빌드해야 합니다. 필요한 경우 Microsoft C++ Build Tools·Windows SDK·CMake·Ninja·Git을 설치합니다. 수 GB의 디스크 공간 및 관리자 승인이 필요할 수 있습니다. Microsoft/Git 설치 및 패키지 라이선스·소스 약관에 동의하고 계속할까요?")){
        activity.resume();
        status.textContent="필요한 빌드 도구 설치 및 로컬 컴파일 중…";
        result=await api("/api/v1/simc-updates/prepare-auto",
          {method:"POST",payload:{allow_local_build:true,allow_tool_install:true,...(approvedLiveUpdateSha?{approved_live_update_sha:approvedLiveUpdateSha}:{})},progressId:activity.progressId});
      }
    }
    const ready=result.status==="ALREADY_COMPATIBLE_SAVED_CONNECTION"?result.connection?.verified_now===true:
      ["ALREADY_COMPATIBLE_MANAGED","OFFICIAL_BINARY_INSTALLED","PUBLIC_SELF_BUILT_BINARY_INSTALLED","LOCAL_SOURCE_BUILT_INSTALLED"].includes(result.status)&&result.connection_preference_saved===true;
    const old=result.previous_simc_game_build||selectedObservedSimcBuild();
    renderSettingsStatusFacts("simc-auto-prepare-facts",ready?"ok":"pending",
      ready?"현재 게임과 호환되는 SimC 사용 중":"SimC 확보 상태",[
        {label:"현재 KR Live",value:result.game_build||"확인 불가"},
        {label:"SimC 게임 빌드",value:ready?result.game_build:old||"확인 전"},
        {label:"배포 출처",value:result.status==="LOCAL_SOURCE_BUILT_INSTALLED"?(result.source_only_candidate?.source_origin==="OFFICIAL_LIVE_UPDATE_UNMERGED_POSSIBLE"?"이 PC에서 공식 Live 갱신 브랜치 빌드":"이 PC에서 공식 소스 빌드"):result.status==="PUBLIC_SELF_BUILT_BINARY_INSTALLED"?"공식 소스 기반 자체 빌드":result.status==="OFFICIAL_BINARY_INSTALLED"?"공식 배포본":ready?"기존 설치본":"호환 실행파일 미확보"}
      ],ready?"연결 확인·저장 완료":"기존 설치 및 계산 기록 보존");
    if(ready)button.textContent="업데이트 확인";
    if(result.status==="ALREADY_COMPATIBLE_SAVED_CONNECTION"&&result.connection?.verified_now&&result.connection.saved){
      const saved=result.connection.saved;
      $("binary").value=saved.binary;$("revision").value=saved.revision;
      $("static_cache").value=saved.static_cache||"";
      displaySimcConnectionReceipt(result.connection,false);
      rememberSelectedSimcBuild(result.game_build);rememberGuideSimcConnection();
      status.textContent="기존 SimC 연결 완료 · 현재 KR Live "+result.game_build+" 일치 · 다운로드 없음";
      setNotice("기존 호환 SimC 연결·저장 완료 · 시즌 환경 확인으로 진행하세요.");
    }else if(["ALREADY_COMPATIBLE_MANAGED","OFFICIAL_BINARY_INSTALLED",
        "PUBLIC_SELF_BUILT_BINARY_INSTALLED","LOCAL_SOURCE_BUILT_INSTALLED"].includes(result.status)&&
       result.active_binary&&result.installed){
      // Keep the existing local status refresh for updater controls.
      // Selection itself is already established by the successful response.
      try{displaySimcUpdater(await api("/api/v1/simc-updates/status"));}catch(err){
        $("simc-update-status").textContent="관리 상태 추가 조회 실패 · 설치 응답은 정상 ("+err.message+")";
      }
      applyManagedSimc(result);
      simcOffer=null;$("simc-install-btn").disabled=true;
      const selected=result.installed;
      const label=result.status==="LOCAL_SOURCE_BUILT_INSTALLED"?"로컬에서 빌드한 SimC":result.status==="OFFICIAL_BINARY_INSTALLED"?"공식 SimC":
        result.status==="PUBLIC_SELF_BUILT_BINARY_INSTALLED"?"검증된 공개 자체 빌드 SimC":
        "기존 호환 SimC";
      status.textContent=label+" 적용 · 게임 빌드 "+result.game_build+
        " · revision "+selected.revision_short+
        (result.connection_preference_saved===false?
          " · 연결 선택 저장 실패. 재실행 전 확인 필요":" · 다음 실행에도 관리 설치본을 사용합니다.");
      setNotice(result.connection_preference_saved===false?
        "SimC 설치 성공 · 연결 선택 저장 실패":"SimC 확보·설치 및 연결 성공 · 기존 사용자 파일·세션은 유지됩니다.");
    }else{
      const problem=simcProvisionFailureMessage(result);
      button.textContent="SimC 자동 확보·설치";
      state.simcConnectionObservation=null;
      const comparison=/^\d+(?:\.\d+){3}$/.test(result.game_build||"")?
        "현재 KR Live "+result.game_build+(old?" · 기존 SimC "+old+(old!==result.game_build?" (불일치)":" (저장된 빌드 일치)"):"")+" · ":"";
      status.textContent=comparison+problem+
        (result.saved_connection_reuse_error?" 기존 연결 확인: "+result.saved_connection_reuse_error+".":"")+
        " 기존 SimC 경로를 변경하지 않았으며 계산 기록은 유지됩니다.";
    }
    return ready&&guideSimcConnectionConfirmed()&&selectedObservedSimcBuild()===result.game_build;
  }catch(err){
    button.textContent="SimC 자동 확보·설치";
    state.simcConnectionObservation=null;
    status.textContent=simcLocalBuildFailureMessage(err)||("SimC 자동 확보 실패 ("+err.message+
      ") · 기존 설치·세션 유지. 서버·7z 해제 기능 또는 공개 배포 상태를 확인해 주세요.");
    throw err;
  }finally{
    activity();button.disabled=false;
  }
}
// Lab192 REVIEW: startup display uses existing local observations only.
let lab192StartupChecked=false,lab192SetupActive=false;
function lab192CanPrepareAll(){
  const blocked=state.busy||state.running||progressWorkspace160?.active||designAddonAContext()?.active||state.pendingStartId||state.executionStatusUncertain||state.environmentWorkspace?.restart_required;
  return Boolean(currentView==="settings"&&lab192StartupChecked&&state.token&&!blocked&&!lab192SetupActive);
}
function lab192SyncEnvironment(){
  const guide=$("user-guide-action");if(guide?.dataset.next==="prepare-all")guide.disabled=!lab192CanPrepareAll();
}
async function lab192PrepareAll(){
  if(!lab192CanPrepareAll())return;
  lab192SetupActive=true;
  try{
    await withBusy(async()=>{

      if(!await autoPrepareSimc({combined:true}))return;

      let report=null;
      await prepareSeasonFromSettings(value=>{report=value;},{oneClickApproved:true});
      const scope=report?.web_environment_scope;
      if(scope?.environment_ready===true&&scope?.environment_installed===true&&scope.game_build===selectedObservedSimcBuild())
        setNotice("시즌 환경 확인 완료 · 개별 계산 조건은 실행 전에 확인합니다.");
    },null,{propagate:true});
  }catch(e){setNotice("환경 준비 실패 · 단계별 진단을 확인하세요.",true);}
  finally{lab192SetupActive=false;lab192SyncEnvironment();updateUserGuide();}
}
async function checkSimcUpdater() {
  const button=$("simc-check-btn");
  const line=$("simc-update-candidate");
  simcOffer=null;
  $("simc-install-btn").disabled=true;
  // Upstream nightly and fallback metadata can take time. Show feedback
  // next to the control *before* awaiting HTTP, not only in the page notice.
  button.disabled=true;
  button.textContent="공식 업데이트 조회 중…";
  line.textContent="SimC 공식 배포 목록 확인 중입니다. 서버 연결 상태에 따라 시간이 걸릴 수 있습니다.";
  try {
    const result=await api("/api/v1/simc-updates/check-compatible",
      {method:"POST",payload:{}});
    const match=result.retail_compatibility||{};
    simcOffer=result.candidate?.filename||null;
    const live=match.kr_game_build||"확인 불가";
    const installed=match.saved_simc_observed_build;
    const observed=installed?
      " · 이전 저장 SimC 관측 빌드 "+installed+
      (match.saved_simc_matches_kr_build===false?" (불일치)":
       match.saved_simc_matches_kr_build===true?" (일치)":" (비교 불가)")+
      " · 현재 재검증은 별도":"";
  if(simcOffer && match.status==="SOURCE_BUILD_MATCHED_BINARY_UNVERIFIED") {
    line.replaceChildren(document.createTextNode(
      "KR Live "+live+" · SimC 후보 원본 데이터 "+
      match.simc_generated_build+" (3종 헤더 일치) · revision "+
      result.candidate.revision_short+" · 실제 실행파일 내장 빌드 및 사용 가능 여부는 설치 후 검증 필요"+
      observed+(result.archive_extractor_available?"":" · 설치에는 7z 해제 기능 필요")+". "));
    if(/^https:\/\/downloads\.simulationcraft\.org\/nightly\/simc-[a-z0-9.\-]+-win64(?:-[a-f0-9]{7,12})?\.7z$/i.test(result.matching_download_url||"")){
      const link=document.createElement("a");
      link.href=result.matching_download_url;
      link.target="_blank";link.rel="noopener noreferrer";
      link.textContent="같은 소스 빌드 후보 .7z 다운로드";
      line.appendChild(link);
    }
  }else{
    const reasons={
      OFFICIAL_NIGHTLY_TLS_CERTIFICATE_INVALID:"공식 nightly 다운로드 서버의 HTTPS 인증서를 검증할 수 없습니다.",
      OFFICIAL_NIGHTLY_CONNECTION_TIMEOUT:"공식 nightly 다운로드 서버 연결 시간이 초과됐습니다.",
      OFFICIAL_NIGHTLY_CONNECTION_UNAVAILABLE:"공식 nightly 다운로드 서버에 연결할 수 없습니다.",
      NO_OFFICIAL_WIN64_NIGHTLY_FOUND:"공식 nightly 목록에서 Windows x64 패키지를 찾지 못했습니다."
    };
    const buildReason=match.status==="SIMC_SOURCE_BUILD_MISMATCH"?
      "공식 후보 "+(match.official_candidates_checked||0)+"개를 검사했으나 KR Live "+live+
      "와 소스 빌드가 일치하지 않았습니다. 자동 설치는 차단했습니다. ":
      match.status==="SIMC_SOURCE_BUILD_UNVERIFIED"?
      "공식 배포 후보 일부의 원본 데이터 빌드를 검증할 수 없어 자동 설치를 차단했습니다. ":
      match.status==="LIVE_BUILD_UNKNOWN"?
      "현재 KR Live 게임 빌드를 공인 원본에서 확인할 수 없어 일치 다운로드를 판정하지 않습니다. ":
      match.status==="MATCHING_SOURCE_REQUIRES_BUILD"?
      "KR Live "+live+"에 맞는 공식 SimC 소스는 발견했으나, 해당 실행파일의 배포본은 확인되지 않았습니다. ‘SimC 자동 확보·설치’에서 로컬 빌드를 시도할 수 있습니다. ":
      "현재 KR Live "+live+"에 맞는 Windows 배포본은 아직 확인되지 않았습니다. ";
    line.replaceChildren(document.createTextNode(
      buildReason+observed+" · "+
      (reasons[result.official_index_problem]||
       (result.official_index_problem?
        "공식 nightly 조회: "+result.official_index_problem+". ":""))+
      " 인증서 검증은 우회하지 않습니다. "));
    const sourceOnly=match.source_only_candidate;
    if(sourceOnly?.requires_separate_build&&
       /^[a-f0-9]{40}$/.test(sourceOnly.revision_full||"")) {
      const sourceLink=document.createElement("a");
      sourceLink.href="https://github.com/simulationcraft/simc/commit/"+
        sourceOnly.revision_full;
      sourceLink.target="_blank";sourceLink.rel="noopener noreferrer";
      sourceLink.textContent="공식 SimC 소스 커밋 확인 (실행파일 아님)";
      line.appendChild(sourceLink);
      line.appendChild(document.createTextNode(" · "));
    }
    const alt=result.github_alternative;
    if(alt?.source==="OFFICIAL_SIMC_GITHUB_ACTIONS"&&
       /^https:\/\/github\.com\/simulationcraft\/simc-publish\/actions\/runs\/\d+$/.test(alt.run_url)){
      const link=document.createElement("a");
      link.href=alt.run_url;
      link.target="_blank";link.rel="noopener noreferrer";
      link.textContent="공식 GitHub Windows x64 배포 실행 기록";
      line.appendChild(link);
      line.appendChild(document.createTextNode(
        " · 배포 기록 "+(/^(?:20\d{2})-\d{2}-\d{2}$/.test(String(alt.created_at||"").slice(0,10))?
          String(alt.created_at).slice(0,10):"날짜 미확정")+
        " · GitHub에 로그인한 뒤 해당 실행의 Artifacts에서 "+alt.name+
        "을 다운로드하세요. 전체 workflow 실패여도 x64 artifact는 존재할 수 있습니다. 최신 소스/현재 KR Live 빌드와 일치한다는 뜻은 아닙니다. ZIP에서 .7z를 꺼내 아래 수동 설치를 사용하세요."));
    }else{
      const link=document.createElement("a");
      link.href="https://github.com/simulationcraft/simc-publish/actions";
      link.target="_blank";link.rel="noopener noreferrer";
      link.textContent="공식 GitHub nightly 기록 열기";
      line.appendChild(link);
      line.appendChild(document.createTextNode(
        " · Windows x64 artifact에서 .7z를 찾아 아래에서 설치하세요."));
    }
  }
    $("simc-install-btn").disabled=!simcOffer||!result.archive_extractor_available;
  }catch(err){
    line.textContent="공식 업데이트 조회 실패 ("+err.message+
      "). 인터넷·로컬 서버를 확인하거나 아래 공식 .7z 수동 설치 경로를 이용하세요.";
    throw err;
  }finally{
    button.disabled=false;
    button.textContent="공식 업데이트 확인";
  }
}
async function installSimcUpdater() {
  if(!simcOffer)throw Error("먼저 공식 업데이트를 확인해 주세요.");
  if(!window.confirm("공식 SimulationCraft Windows x64 패키지를 다운로드하고 앱 전용 폴더에 설치할까요? 기존 실행 파일과 세션은 변경하지 않습니다."))return;
  rememberPreManagedBinary();
  const candidate=simcOffer;
  $("simc-install-btn").disabled=true;
  try{
    const result=await api("/api/v1/simc-updates/install",
       {method:"POST",payload:{filename:candidate}});
    simcOffer=null;
    displaySimcUpdater(result);
    applyManagedSimc(result);
    const alreadyCurrent=result.status==="MANAGED_SIMC_ALREADY_CURRENT";
    $("simc-update-candidate").textContent=alreadyCurrent?
      "이미 설치된 동일 공식 SimC입니다. 다운로드·압축 해제를 반복하지 않았습니다.":
      "설치 완료 · 신규 최적화에만 새 SimC가 적용됩니다. 시즌 DB와 과거 캐시는 그대로입니다.";
    setNotice(alreadyCurrent?
      "동일 공식 SimC 사용 중 · 기존 세션과 캐시를 유지합니다.":
      "SimC 설치 완료 · 바이너리 SHA에 따라 새 최적화 세션이 분리됩니다.");
  }catch(err){
    $("simc-install-btn").disabled=false;
    throw err;
  }
}
async function installLocalSimcUpdater() {
  const path=field("simc-local-archive");
  const status=$("simc-local-install-status");
  if(!path.toLowerCase().endsWith(".7z")){
    status.textContent="설치할 공식 Windows x64 .7z 파일의 전체 경로를 입력하세요.";
    throw Error("공식 Windows x64 SimC .7z 파일의 로컬 경로를 입력해 주세요.");
  }
  if(!window.confirm("이 PC의 파일을 SimC 관리 폴더에 설치할까요? 사용자가 직접 내려받은 파일은 공식 서명을 독립 확인할 수 없습니다."))return;
  rememberPreManagedBinary();
  status.textContent="로컬 .7z 파일 확인 및 압축 해제·SimC 기동 검증 중…";
  try{
    const result=await api("/api/v1/simc-updates/install-local",
      {method:"POST",payload:{archive_path:path}});
    displaySimcUpdater(result);
    applyManagedSimc(result);
    simcOffer=null;$("simc-install-btn").disabled=true;
    $("simc-update-candidate").textContent="로컬 파일 설치 완료. 출처는 독립 인증되지 않았으며 기존 사용자 실행 파일과 세션은 유지됩니다.";
    status.textContent="수동 SimC 설치 및 기동 검증 완료 · 새 실행파일과 revision이 반영됐습니다.";
    setNotice("로컬 SimC 설치 완료 · 신규 계산은 다른 바이너리 SHA의 세션으로 분리됩니다.");
  }catch(err){
    if(err.message==="SEVEN_ZIP_REQUIRED"){
      status.textContent="7-Zip 실행파일(7z.exe)을 찾지 못했습니다. Windows의 일반 설치 폴더(Program Files\\7-Zip) 또는 PATH에 7z.exe가 있어야 합니다. 아래 공식 설치 안내를 확인하세요.";
      throw Error("SEVEN_ZIP_REQUIRED · 압축파일 .7z가 아니라 실행 도구 7z.exe가 필요합니다.");
    }
    const archiveReasons={
      ARCHIVE_LINK_OR_ENCRYPTION_REFUSED:
        "압축 내부에 링크·재분석 지점 또는 특수 파일이 감지되어 설치를 중단했습니다. 파일이나 검증 규칙을 우회하지 마세요.",
      ARCHIVE_ENCRYPTION_REFUSED:
        "암호화된 항목이 감지되어 설치하지 않았습니다. 공식 배포 파일을 다시 확인하세요.",
      ARCHIVE_ATTRIBUTES_UNRECOGNIZED:
        "압축 내부 파일 속성을 안전하게 판별할 수 없어 설치하지 않았습니다. 정확한 오류 코드를 전달해 주세요."
    };
    status.textContent=archiveReasons[err.message]?
      err.message+" · "+archiveReasons[err.message]:
      "수동 SimC 설치 실패 ("+err.message+"). 파일·압축 해제 도구·기동 조건을 확인하세요.";
    throw err;
  }
}
async function installSelfBuiltSimcUpdater() {
  const path=field("simc-self-built-artifact");
  const status=$("simc-self-built-status");
  if(!path.toLowerCase().endsWith(".zip")){
    status.textContent="빌드 영수증이 포함된 Windows CLI GitHub Actions ZIP 경로를 입력하세요.";
    throw Error("SELF_BUILT_ARTIFACT_ZIP_PATH_REQUIRED");
  }
  if(!window.confirm("이 ZIP은 공식 SimulationCraft 배포본이 아닌 자체 빌드 파일입니다. 원본 SHA, 내부 .7z, 실행파일 SHA와 게임 빌드를 검사한 뒤 앱 전용 폴더에 설치할까요? ZIP 영수증 자체는 공식 서명이 아닙니다."))return;
  rememberPreManagedBinary();
  status.textContent="자체 빌드 ZIP 영수증·.7z·실행파일 SHA 및 SimC 기동 검증 중…";
  try{
    const result=await api("/api/v1/simc-updates/install-self-built",
      {method:"POST",payload:{artifact_path:path}});
    displaySimcUpdater(result);
    applyManagedSimc(result);
    simcOffer=null;$("simc-install-btn").disabled=true;
    const current=result.installed||{};
    const build=current.source_game_build||"확인 불가";
    status.textContent="자체 빌드 SimC 설치 완료 · 실행파일 내장 게임 빌드 "+build+
      " 확인 · 소스 revision "+(current.source_revision_full||"확인 불가")+
      " · 원본의 공식 배포 서명은 별도로 인증되지 않았습니다.";
    $("simc-update-candidate").textContent="자체 빌드 SimC를 앱 전용 관리 폴더에 설치했습니다. 기존 사용자 파일·시즌 DB·세션은 변경하지 않았습니다.";
    setNotice("자체 빌드 SimC 설치 완료 · 기존 세션과 다른 바이너리 SHA로 분리됩니다.");
  }catch(err){
    status.textContent="자체 빌드 ZIP 설치 실패 ("+err.message+"). ZIP 영수증, 7z 해제 기능, 실행파일을 확인하세요. 기존 관리 버전은 유지됩니다.";
    throw err;
  }
}
async function rollbackSimcUpdater() {
  if(!window.confirm("관리 중인 SimC를 이전 버전으로 되돌릴까요? 기존 사용자 파일은 변경하지 않습니다."))return;
  const result=await api("/api/v1/simc-updates/rollback",
       {method:"POST",payload:{}});
  displaySimcUpdater(result);
  if(result.active_binary)applyManagedSimc(result);
  else if(savedPreManagedBinary()) {
    const previous=savedPreManagedBinary();
    $("binary").value=previous.binary;
    $("revision").value=previous.revision;
  }else {
    $("binary").value="";$("revision").value="";
  }
  if(!result.active_binary){
    state.simcBuildObservation=null;state.simcConnectionObservation=null;
  }
  $("simc-update-candidate").textContent="복원 완료. 기존 세션과 계산 결과는 그대로 보존됩니다.";
  setNotice("SimC 관리 버전 복원 완료 · 사용자 원본 설치는 유지됩니다.");
}
// v620: independent visible armor-slot controls feed the SAME existing
// season_enchant_other field and server-side v106/v098/v096 E0 contract.
// One physical enchant at a time until multi-slot B/T proof is implemented.
function synchronizeInstalledEnchantChoice(sourceId,{refresh=true}={}) {
  const slotControls=permanentEnchantSlotControls();
  const directIds=slotControls.map(([,id])=>id);
  const value=field(sourceId);
  if(directIds.includes(sourceId)) {
    const node=$(sourceId);
    const selected=Array.from(node.options).find(x=>x.value===value&&!x.disabled);
    if(value && (!selected||(!state.installedOtherE0Choices?.has(value)&&
       selected.dataset?.preparation!=="true")))
      node.value="";
    const active=directIds.map(id=>field(id)).filter(Boolean);
    // Draft choices must never enter the legacy installed-only mirror.
    $("season_enchant_other").value=active.length===1&&
      state.installedOtherE0Choices?.has(active[0])?active[0]:"";
  } else if(sourceId==="season_enchant_other" && value) {
    const match=/^([a-z][a-z0-9_]*):([1-9][0-9]*)$/.exec(value);
    const found=match && slotControls.find(([slot])=>slot===match[1]);
    if(found) {
      const node=$(found[1]);
      node.value=Array.from(node.options).some(x=>
        x.value===value&&!x.disabled)?value:"";
    }
  }
  // Rings and all other physical slots are independent selections.
  if(refresh)updateBudgetPreview();
}
// Both existing stop controls use the same acknowledged server action.
// No retry, new worker, cache mutation or cancellation on navigation.
// The existing progress ID becomes a bounded start receipt lookup key.
function rememberPendingStart(id){
  state.pendingStartId=id;
  try{if(id)window.sessionStorage?.setItem("simc_pending_start",id);
      else window.sessionStorage?.removeItem("simc_pending_start");}catch{}
}
function validStartId(id){return typeof id==="string"&&/^[a-f0-9]{32}$/.test(id);}
function startRequestId(){
  return window.crypto?.getRandomValues?
    Array.from(window.crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,"0")).join(""):null;
}
function recoveredStartError(receipt){
  const safeCode=value=>typeof value==="string"&&/^[A-Z][A-Z0-9_]{0,119}$/.test(value);
  const error=Error(safeCode(receipt?.code)?receipt.code:"START_REJECTED");
  const d=receipt?.diagnostic;
  if(Number.isInteger(d?.http_status)&&d.http_status>=400&&d.http_status<500)
    error.httpStatus=d.http_status;
  if(typeof d?.check==="string"&&/^[A-Z][A-Z0-9_]{2,60}$/.test(d.check))
    error.safeCheck=d.check;
  if(typeof d?.kind==="string"&&/^[A-Za-z][A-Za-z0-9_]{1,90}$/.test(d.kind))
    error.safeKind=d.kind;
  if(["OPTIMIZER_INPUT","OPTIMIZER_STATIC","OPTIMIZER_PROFILE","OPTIMIZER_SESSION",
      "OPTIMIZER_LAUNCH"].includes(d?.last_phase))error.safeStartPhase=d.last_phase;
  return error;
}
async function recoverPendingStart(){
  const id=state.pendingStartId;
  if(!id||state.startRecoveryBusy)return null;
  state.startRecoveryBusy=true;
  try{
    const receipt=await api("/api/v1/longrun/start-receipt?request_id="+id);
    if(state.pendingStartId!==id)return null;
    if(receipt?.state==="ACCEPTED"&&/^[a-f0-9]{20}$/.test(receipt.session_id||"")){
      rememberPendingStart(null);
      markSession(receipt.session_id);
      // Recovery may occur after refresh or draft edits, never certify the draft.
      state.budgetPreviewDirty=true;
      setNotice("이전 실행 요청 접수 확인 · 서버의 실제 세션 상태를 조회합니다.");
      try{await pollOnce(true);}catch(error){handlePollFailure(error,state.session);}
      return receipt;
    }
    if(receipt?.state==="REJECTED"){
      rememberPendingStart(null);
      const error=recoveredStartError(receipt);
      const technical=[error.message,error.safeCheck,error.safeKind,error.safeStartPhase,
        error.httpStatus?"HTTP "+error.httpStatus:null].filter(Boolean).join(" · ");
      setNotice("이전 실행 요청 거절 확인 · "+technical+
        " · 현재 편집 조건과 별개인 이전 요청 기록입니다. 기존 환경은 유지하고 거절 원인을 확인하세요.",true);
      return receipt;
    }
    setNotice(receipt?.state==="PENDING"?"이전 실행 요청 처리 중 · 새 실행 요청을 보내지 않습니다.":
      "이전 실행 요청의 접수 여부 미확인 · 서버 재시작 또는 기록 만료 가능 · 계산 기록 확인 필요",true,receipt?.state==="PENDING"?"inline":"important");
    return receipt;
  }catch(error){
    setNotice("이전 실행 요청 조회 실패 · 새 실행을 보내지 않습니다.",true);
    return null;
  }finally{state.startRecoveryBusy=false;buttonState(state.running,state.runResultReady);}
}
async function submitTrackedStart(payload,progressId=null){
  if(state.pendingStartId||state.executionStatusUncertain)throw Error("PREVIOUS_EXECUTION_UNRESOLVED");
  const id=validStartId(progressId)?progressId:startRequestId();
  if(id)rememberPendingStart(id);
  try{
    const response=await api("/api/v1/longrun/start",{method:"POST",payload,progressId:id});
    if(!/^[a-f0-9]{20}$/.test(response?.session_id||""))throw Error("START_RESPONSE_UNCONFIRMED");
    rememberPendingStart(null);
    return response;
  }catch(error){
    // A structured 4xx is an explicit rejection, except a duplicate request
    // ID which must be reconciled to its original receipt.
    if(error.httpStatus>=400&&error.httpStatus<500&&error.message!=="START_REQUEST_ALREADY_RECORDED"){
      rememberPendingStart(null);throw error;
    }
    if(id){
      const receipt=await recoverPendingStart();
      // An explicitly rejected original POST must reach the normal optimizer
      // failure handler, not be mistaken for a successful null return.
      if(receipt?.state==="REJECTED")throw recoveredStartError(receipt);
      return null;
    }
    // Older environments without secure request IDs cannot correlate a lost response.
    state.executionStatusUncertain=true;
    setNotice("실행 응답 미확인 · 계산 기록 및 서버 상태 확인 필요",true);
    return null;
  }
}
async function refreshAcknowledgedExecution(id){
  try{await pollOnce(true);return true;}
  catch(error){
    if(state.session===id){
      handlePollFailure(error,id);
      setNotice("실행 요청 접수 확인 · 현재 상태 조회 실패 · 새 실행을 반복하지 마세요.",true);
    }
    return false;
  }
}
async function resumeKnownSession(path,payload){
  if(state.pendingStartId||state.executionStatusUncertain)return;
  const id=state.session;
  try{await api(path,{method:"POST",payload});}
  catch(error){
    if(error.httpStatus>=400&&error.httpStatus<500&&error.message!=="SESSION_ALREADY_RUNNING")throw error;
    // Never replay a mutating request. Observe its known session instead.
    try{await pollOnce();}
    catch(statusError){handlePollFailure(statusError,id);throw error;}
    setNotice("재개 응답 미확인 · 서버에서 조회한 현재 실행 상태를 표시합니다.",true);
    return;
  }
  setNotice("동일 세션 재개 요청됨.");await refreshAcknowledgedExecution(id);
}
async function requestSessionCancel() {
  if(state.cancelPending)return;
  const id=state.session;
  const path="/api/v1/sessions/"+id+(state.longrunEnabled?"/longrun/cancel":"/cancel");
  let acknowledgement;
  try{
    acknowledgement=await api(path,{method:"POST",payload:{}});
  }catch(err){
    // A worker may have finished between the last status and the click.
    // Re-read once; never retry the cancellation or claim it was accepted.
    if(!["LONGRUN_NOT_RUNNING","SESSION_NOT_RUNNING"].includes(err.message)){
      if(err.httpStatus>=400&&err.httpStatus<500)throw err;
      try{await pollOnce();}catch(statusError){handlePollFailure(statusError,id);throw err;}
      setNotice("중단 응답 미확인 · 서버의 현재 상태를 표시합니다.",true);return;
    }
    await pollOnce();
    if(state.session===id&&!state.running){
      setNotice("계산이 이미 종료되었습니다. 현재 저장된 실행 상태를 확인하세요.");
      return;
    }
    throw err;
  }
  if(state.session!==id)return;
  state.cancelPending=true;
  $("run-label").textContent="중단 요청됨";
  const boundary=acknowledgement?.cancel_boundary==="candidate_or_group"?"현재 후보 또는 묶음":"현재 후보";
  $("stage-text").textContent="중단 요청이 접수되었습니다. "+boundary+"의 계산이 끝나면 중단합니다. 완료된 계산은 보존됩니다.";
  setNotice("중단 요청됨 · "+boundary+" 완료 후 중단");
  try{await pollOnce();}catch(error){handlePollFailure(error,id);throw error;}
}
function renderEnvironmentWorkspace(workspace){
  state.environmentWorkspace=workspace||null;
  designEnvironmentSummary();
  const panel=$("environment-workspace-panel");
  if(!panel)return;
  panel.hidden=!workspace;
  if(!workspace)return;
  $("environment-workspace-status").textContent=workspace.restart_required?
    (workspace.automatic_restart?"새 환경으로 자동 전환 중입니다.":"변경이 준비됐습니다. 서버 CMD 창을 종료하고 다시 실행하세요."):
    (workspace.can_restore?"이전 환경을 복원할 수 있습니다.":"");
}
function clearWorkspaceBrowserState(){
  try{
    localStorage.removeItem("simc_secondary_session_id");
    localStorage.removeItem("simc_secondary_manual_simc_before_update");
  }catch{}
}
async function reconnectEnvironmentWorkspace(selected){
  // A fresh bootstrap confirms the requested workspace, not just that an
  // HTTP listener responds. Never issue another reset or execute calculations.
  for(let attempt=0;attempt<60;attempt++){
    try{
      const boot=await api("/api/v1/bootstrap",{publicRoute:true});
      if(boot?.environment_workspace?.name===selected&&
         boot.environment_workspace.restart_required===false&&boot.session_token){
        window.location.reload();
        return true;
      }
    }catch{ /* expected briefly during graceful local server restart */ }
    await new Promise(resolve=>setTimeout(resolve,500));
  }
  setNotice("자동 환경 전환을 아직 확인하지 못했습니다. 브라우저를 새로고침하여 확인하세요. 기존 자료는 보존됩니다.",true);
  return false;
}
async function requestEnvironmentWorkspaceChange(action){
  if(!["reset","restore"].includes(action)||!state.environmentWorkspace||
     state.environmentWorkspace.restart_required||state.running)return;
  if(action==="restore"&&!state.environmentWorkspace.can_restore)return;
  const prompt=action==="reset"?
    "새 시즌 환경으로 초기화할까요? 기존 시즌 자료와 계산 기록은 보존되며 새 환경에서는 보이지 않습니다. SimC 설치·연결, API 인증정보와 Python은 유지됩니다.":
    "이전 시즌 환경으로 복원할까요? 현재 자료와 SimC 설치·연결도 보존됩니다.";
  if(!window.confirm(prompt))return;
  try{
    const result=await api("/api/v1/environment/workspace-change",
      {method:"POST",payload:{action,confirm:true}});
    if(result?.restart_required!==true)throw Error("WORKSPACE_CHANGE_RESPONSE_INVALID");
    clearWorkspaceBrowserState();
    renderEnvironmentWorkspace({...state.environmentWorkspace,restart_required:true,can_restore:false,
      automatic_restart:result.automatic_restart===true});
    state.pollEpoch=(state.pollEpoch||0)+1;
    if(state.pollTimer!==null){clearInterval(state.pollTimer);state.pollTimer=null;}
    if(result.automatic_restart===true&&typeof result.selected==="string"){
      setNotice("새 환경으로 자동 전환 중 · 잠시 후 화면이 다시 열립니다.");
      await reconnectEnvironmentWorkspace(result.selected);
    }else{
      setNotice("환경 전환 준비 완료 · 서버 CMD 창을 닫고 START_HERE_AUTO_SETUP_AND_RUN.bat를 다시 실행하세요.");
    }
  }catch(err){
    const reasons={
      WORKSPACE_ACTIVE_CALCULATION:"실행 중인 계산을 먼저 중단하거나 완료하세요.",
      WORKSPACE_CHANGE_BUSY:"다른 작업이 진행 중입니다. 완료 후 다시 시도하세요.",
      WORKSPACE_RESTART_REQUIRED:"서버 CMD 창을 종료하고 프로그램을 다시 실행하세요.",
      WORKSPACE_PREVIOUS_NOT_AVAILABLE:"복원할 이전 환경이 없습니다.",
      WORKSPACE_CHANGE_IO_FAILED:"환경 전환 파일을 저장하지 못했습니다. 기존 자료는 유지됩니다."
    };
    setNotice(reasons[err.message]||"환경 전환 실패 · "+err.message,true);
  }
}
function registerHandlers() {
  bindProgressWorkspace160();
  bindExecutionSettings191();
  $("execution-report-mode")?.addEventListener("change",syncExecutionReviewControls);
  $("execution-profileset-size")?.addEventListener("change",syncExecutionReviewControls);
  $("execution-search-method")?.addEventListener("change",syncExecutionReviewControls);
  $("execution-parallel-workers")?.addEventListener("change",syncExecutionReviewControls);
  syncExecutionReviewControls();
  $("season-module-refresh").addEventListener("click",prepareSeasonModuleModels);
  $("season-module-discover").addEventListener("click",discoverSeasonInputs);
  $("season-local-create").addEventListener("click",createManualSeasonInputModel);
  $("season-module-clear").addEventListener("click",()=>{
    $("omnium").value="source_default";
    if(seasonModuleScopeMatches())for(const doc of seasonModuleCatalog.modules)seasonDisabledModules.add(doc.definition_id);
    setSeasonModuleDraft([],{edited:true});
  });
  $("environment-reset-btn").addEventListener("click",()=>withBusy(()=>requestEnvironmentWorkspaceChange("reset")));
  $("environment-restore-btn").addEventListener("click",()=>withBusy(()=>requestEnvironmentWorkspaceChange("restore")));
  $("result-context-load").addEventListener("click",loadResultContext);
  $("result-best-export").addEventListener("click",exportBestResult);
  // The existing result continues to belong to its sealed session.
  // Ignore search text and unapplied profile drafts; track actual user choices.
  const resultBoundInputIds=new Set([
    "class-choice","spec","race","talents","ilevel","manual-t-mode","final_T",
    "max-single-stat-percent","trinket1","trinket2","targets","duration",
    "combat-variation","combat-fixed-time","execution-report-mode","execution-profileset-size","execution-search-method","execution-parallel-workers","raid_buffs","design-pi-preview","food","potion","augmentation","diamond","omnium",
    "season-target-socket-count","season-existing-special-gem-id",
    "season-selected-flask-id","season-verified-flask","joint-flask-auto",
    "optimizer-oil-enabled","optimizer-oil-use-mode","optimizer-oil-loadout",
    "optimizer-oil-main-id","optimizer-oil-off-id","oil_main","oil_off",
    "season_enchant_finger1","season_enchant_finger2",
    "season_enchant_other",...["env-enchant-helm","env-enchant-neck","env-enchant-shoulders",
      "env-enchant-back","env-enchant-chest","env-enchant-wrists",
      "env-enchant-hands","env-enchant-waist","env-enchant-legs",
      "env-enchant-boots","env-enchant-weapon","env-enchant-offhand"],
    "dk_rune_main","dk_rune_off"
  ]);
  const editedUserChoice=event=>{
    const target=event.target;
    if(resultBoundInputIds.has(target?.id) ||
       target?.closest?.(".gear-row"))refreshExactEnchantAvailability();
    if(state.session && (resultBoundInputIds.has(target?.id) ||
       target?.closest?.(".gear-row")))updateBudgetPreview();
    if(state.lastUserBlocker && (resultBoundInputIds.has(target?.id)||
       target?.closest?.(".gear-row"))){
      clearUserBlocker();buttonState(state.running,state.longrunResultReady);
    }
  };
  for(const name of ["input","change"])
    $("optimizer-form").addEventListener(name,editedUserChoice);
  for(const id of ["binary","revision","static_cache","season-game-build"])
    $(id).addEventListener("input",()=>{
      if(state.lastUserBlocker){clearUserBlocker();buttonState(state.running,state.longrunResultReady);}
      if(id==="binary"||id==="revision")state.simcBuildObservation=null;
      if(id==="revision")syncParallelRevisionAvailability();
      if(id==="revision"||id==="season-game-build"){seasonModuleReadSequence++;renderSeasonModules();}
      if(id!=="season-game-build")state.simcConnectionObservation=null;
      if(id!=="season-game-build")
        $("simc-connection-status").textContent=
          "SimC 설정이 변경됐습니다. 저장된 기존 설정은 유지되며 새 값은 확인·저장 전입니다.";
      if(state.session)updateBudgetPreview();
      updateUserGuide();
    });
  $("simc-connection-confirm-btn").addEventListener("click",
    ()=>withBusy(confirmSimcConnection));
  $("season-build-remedy-action").addEventListener("click",performSeasonBuildRecovery);
  $("optimizer-oil-enabled").addEventListener("change",()=>withBusy(applyOilUseToggle));
  $("optimizer-oil-use-mode").addEventListener("change",()=>{
    if(state.busy||state.running){syncOilUseToggle();return;}
    const selection=$("optimizer-oil-use-mode").value;
    if(selection!=="use"&&selection!=="off"){
      syncOilUseToggle();return;
    }
    $("optimizer-oil-enabled").checked=selection==="use";
    // Existing oil ownership/selection/installation checks remain authoritative.
    withBusy(async()=>{
      try{await applyOilUseToggle();}finally{
        renderOilPreparationChoices(state.oilCatalog);renderVerifiedGemChoices();
      }
    });
  });
  $("equipment-refresh-btn").addEventListener("click",()=>withBusy(updateVisibleEquipmentChoices));
  $("equipment-diagnostic-copy").addEventListener("click",copyEquipmentDiagnostic);
  $("equipment-prepare-btn")?.addEventListener("click",()=>prepareEquipmentFromStep());
  $("user-guide-action").addEventListener("click",followUserGuide);
  $("equipment-trinket-search").addEventListener("input",()=>drawInlineEquipment("trinket"));
  $("equipment-special-search").addEventListener("input",()=>drawInlineEquipment("special"));
  for(const kind of ["trinket","special"]){
    $("equipment-"+kind+"-available")?.addEventListener("click",event=>{
      const b=event.currentTarget;b.setAttribute("aria-pressed",String(b.getAttribute("aria-pressed")!=="true"));
      if(equipmentPreviewActive)closeEquipmentPreview(equipmentPreviewActive.card);
      designFilterEquipmentAvailability(kind);
    });
  }
  for(const launch of document.querySelectorAll("[data-equip-select]"))
    launch.addEventListener("click",()=>openEquipmentPicker(
      $(launch.dataset.equipSelect),launch));
  $("equipment-dialog-close").addEventListener("click",closeEquipmentDialog);
  $("equipment-dialog-clear").addEventListener("click",()=>{
    if(!equipmentDialogTarget)return;
    equipmentDialogTarget.value="";
    equipmentDialogTarget.dispatchEvent(new Event("change",{bubbles:true}));
    refreshEquipmentSelectionUI();updateBudgetPreview();
    closeEquipmentDialog();
  });
  $("equipment-search").addEventListener("input",()=>renderEquipmentGallery(field("equipment-search")));
  $("equipment-dialog").addEventListener("close",()=>{
    equipmentDialogTarget=null;equipmentDialogOpener=null;
  });
  for(const id of ["trinket1","trinket2"])
    $(id).addEventListener("change",()=>{
      refreshEquipmentSelectionUI();
      buttonState(state.running,state.longrunResultReady);
    });
  for(const button of document.querySelectorAll("[data-view]"))
    button.addEventListener("click",()=>{
      if(button.dataset.view==="settings")guideSettingsIntent="season";
      switchView(button.dataset.view);
    });
  $("recent-session-id").addEventListener("change",()=>updateUserGuide());
  $("manual-t-mode").addEventListener("change",()=>{
    updateManualTMode();
    // The local list already owns both tracks. Refilter without another GET.
    if(state.oilCatalog)renderInstalledFlaskChoices(state.oilCatalog);
  });
  for(const id of ["season_enchant_finger1","season_enchant_finger2",
                   "season_enchant_other",...["env-enchant-helm","env-enchant-neck","env-enchant-shoulders",
      "env-enchant-back","env-enchant-chest","env-enchant-wrists",
      "env-enchant-hands","env-enchant-waist","env-enchant-legs",
      "env-enchant-boots","env-enchant-weapon","env-enchant-offhand"]])
    $(id).addEventListener("change",()=>
      synchronizeInstalledEnchantChoice(id));
  $("final_T").addEventListener("input",updateBudgetPreview);
  // A verified T is scoped to the exact user choices. Any CHMV ownership
  // change invalidates its visual preview, never just the backend cache key.
  for(const id of ["ilevel","season-target-socket-count","season-existing-special-gem-id",
    "season-selected-flask-id","season-verified-flask","optimizer-oil-loadout",
    "optimizer-oil-main-id","optimizer-oil-off-id","oil_main","oil_off",
    "spec","trinket1","trinket2","season_enchant_finger1",
    "season_enchant_finger2","season_enchant_other","diamond","omnium"])
    $(id).addEventListener("change",updateBudgetPreview);
  for(const group of ["special-rows","crafted-rows"])
    $(group).addEventListener("change",()=>{
      updateBudgetPreview();
      buttonState(state.running,state.longrunResultReady);
    });


  $("simc-auto-prepare-btn").addEventListener("click",()=>withBusy(autoPrepareSimc));
  $("simc-check-btn").addEventListener("click",()=>{
    // withBusy otherwise silently drops a click while another operation runs.
    if(state.busy){
      $("simc-update-candidate").textContent=
        "다른 요청을 처리 중입니다. 완료된 뒤 공식 업데이트 확인을 다시 눌러주세요.";
      return;
    }
    return withBusy(checkSimcUpdater);
  });
  $("simc-install-btn").addEventListener("click",()=>withBusy(installSimcUpdater));
  $("simc-install-local-btn").addEventListener("click",()=>withBusy(installLocalSimcUpdater));
  $("simc-install-self-built-btn").addEventListener("click",()=>withBusy(installSelfBuiltSimcUpdater));
  $("simc-rollback-btn").addEventListener("click",()=>withBusy(rollbackSimcUpdater));
  bindTalentProfile193();
  $("season-build-btn").addEventListener("click",()=>withBusy(prepareSeasonFromSettings));
  $("season-diagnostic-copy-btn").addEventListener("click",copySeasonBuildDiagnostic);
  $("optimizer-diagnostic-copy-btn")?.addEventListener("click",copyOptimizerDiagnostic);
  $("user-variant-prepare-btn").addEventListener("click",()=>withBusy(prepareSelectedEnvironmentFromSettings,"environment"));
  for(const id of ["season-target-socket-count","season-existing-special-gem-id"])
    $(id).addEventListener("input",()=>{
      updateSeasonSocketBreakdown();
      buttonState(state.running,state.longrunResultReady);
    });
  $("season-verified-special-gem").addEventListener("change",()=>withBusy(chooseVerifiedGem));
  for(const id of ["season-target-socket-count","season-existing-special-gem-id",
    "season-verified-flask","optimizer-oil-loadout","optimizer-oil-use-mode","spec"])
    $(id).addEventListener("change",renderVerifiedGemChoices);
  updateSeasonSocketBreakdown();
  $("source-credentials-save-btn").addEventListener("click",()=>withBusy(saveSourceCredentials));
  $("source-credentials-clear-btn").addEventListener("click",()=>withBusy(clearSourceCredentials));
  $("season-verified-fj-diagnostic-copy").addEventListener("click",copyVerifiedFjCollisionDiagnostic);
  $("season-verified-flask").addEventListener("change",()=>withBusy(async()=>{
    $("season-verified-budget").value="";
    await chooseInstalledFlask();
  }));
  $("season-verified-budget").addEventListener("change",()=>withBusy(async()=>{
    const sha=field("season-verified-budget");
    const exact=state.verifiedBaseFlaskInstalls.find(item=>
      item.installed_manifest_sha256===sha);
    if(!exact)return;
    $("season-verified-flask").value=String(exact.flask_item_id);
    await chooseInstalledFlask();
  }));
  $("augmentation-toggle").addEventListener("change",()=>{
    const node=$("augmentation");
    if(!$("augmentation-toggle").checked)node.value="source_default";
    else {
      const options=Array.from(node.options).filter(o=>o.value&&o.value!=="source_default"&&!o.disabled&&o.dataset?.historic!=="true");
      if(options.length===1)node.value=options[0].value;
      else if(options.length>1){$("augmentation-choice-field").hidden=false;node.focus();}
    }
    node.dispatchEvent(new Event("change",{bubbles:true}));
    syncAugmentationToggle();
  });
  $("augmentation").addEventListener("change",syncAugmentationToggle);
  for(const name of ["food","potion"])
    $(name).addEventListener("change",()=>{
      state.optionalAuto[name]=false;
      refreshDefaultConsumableSummaries();
    });
  $("season-selected-flask-id").addEventListener("input",()=>{
    state.autoActiveFlaskId=null;
    $("season-verified-flask").value="";
    $("season-verified-budget").value="";
    state.verifiedExistingBudget=null;
    refreshDefaultConsumableSummaries();
    buttonState(state.running,state.longrunResultReady);
  });
  for(const hand of ["main","off"])
    $("oil-preparation-"+hand)?.addEventListener("change",()=>{
      if(!state.busy&&!state.running){
        if(hand==="main"&&field("oil-preparation-main")==="off"){
          $("optimizer-oil-enabled").checked=false;
          withBusy(async()=>{
            try{await applyOilUseToggle();}finally{
              renderOilPreparationChoices(state.oilCatalog);renderVerifiedGemChoices();
            }
          });
          return;
        }
        chooseOilPreparationCandidate(hand);renderOilPreparationChoices(state.oilCatalog);
        renderVerifiedGemChoices();
      }
    });
  $("optimizer-oil-loadout").addEventListener("change",()=>withBusy(async()=>{
    state.oilSelectionTouched=true;
    chooseInstalledOilLoadout();
    try{await bindUniqueInstalledOilVariant();}finally{renderVerifiedGemChoices();}
  }));
  // The one verified oil loadout may already be preselected by the default
  // oil intent, in which case the SELECT change handler will never fire.
  $("optimizer-oil-apply-btn").addEventListener("click",()=>withBusy(async()=>{
    state.oilSelectionTouched=true;
    chooseInstalledOilLoadout();
    try{await bindUniqueInstalledOilVariant();}finally{renderVerifiedGemChoices();}
  }));
  for(const [check,id] of [["oil_main","optimizer-oil-main-id"],
                           ["oil_off","optimizer-oil-off-id"]]) {
    $(check).addEventListener("change",()=>{
      state.oilSelectionTouched=true;
      oilUseIntent=$("oil_main").checked||$("oil_off").checked;
      syncOilUseToggle();
      $("optimizer-oil-loadout").value="";
      if(!$(check).checked)$(id).value="";
      buttonState(state.running,state.longrunResultReady);
    });
    $(id).addEventListener("input",()=>{
      state.oilSelectionTouched=true;
      $("optimizer-oil-loadout").value="";
      buttonState(state.running,state.longrunResultReady);
    });
  }
  $("class-choice").addEventListener("change",()=>{
    populateSpecializationsForClass(field("class-choice"));
    const selected=state.defaults.find(d=>d.class+"/"+d.spec===field("spec"));
    const defaultOilChosen=selected?fillDefault(selected,{preserveScenario:true}):false;
    drawClassSpecTiles();
    buttonState(state.running,state.longrunResultReady);
    if(state.oilCatalog)return withBusy(()=>refreshCharacterConsumables(defaultOilChosen));
  });
  $("spec").addEventListener("change",()=>{
    const selected=state.defaults.find(d=>d.class+"/"+d.spec===field("spec"));
    const defaultOilChosen=selected?fillDefault(selected,{preserveScenario:true}):false;
    drawClassSpecTiles();
    buttonState(state.running,state.longrunResultReady);
    if(state.oilCatalog)return withBusy(()=>refreshCharacterConsumables(defaultOilChosen));
  });
  $("weapon-form-choice").addEventListener("change",()=>applyWeaponFormIntent(field("weapon-form-choice")));
  $("race").addEventListener("change",()=>buttonState(state.running,state.longrunResultReady));
  $("ilevel").addEventListener("input",()=>{
    state.userTargetIlevelManualOverride=true;
    syncSeasonTargetIlevel();
    // Editing a target does not delete the user's same-build choices.
    // These are selection drafts until the exact new profile/catalogue is
    // bound by preparation. An old level still cannot authorize buildRequest.
    state.seasonOptionRequestEpoch++;
    const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
    if(!build||state.seasonOptionCatalogScope?.build!==build)
      renderSeasonOptionCatalog(null);
    else refreshDefaultConsumableSummaries();
    buttonState(state.running,state.longrunResultReady);
  });
  $("ilevel").addEventListener("change",showRepresentativeScope);
  $("ilevel").addEventListener("change",()=>withBusy(refreshInstalledOilLoadouts));
  $("season-target-ilevel").addEventListener("input",()=>{
    // An explicit common-level override remains independent of the user run.
    state.seasonBuildTargetManualOverride=true;
  });
  $("season-target-ilevel").addEventListener("change",()=>{
    // Advanced common level is independent of the user's actual run level.
    // Do not re-read that unchanged user's F/J/O list or rebind its gear.
    state.seasonBuildTargetManualOverride=true;
  });
  $("season-game-build").addEventListener("input",()=>{
    // A manual edit supersedes the earlier auto-discovered season binding.
    state.verifiedInstalledBuildFromThisPage=null;
    state.flaskPreparationBuildFromThisPage=null;
    state.lastVerifiedSeasonTarget=null;
    // An in-flight installed option catalogue cannot re-approve the old build.
    state.seasonOptionRequestEpoch++;
    // A different build cannot keep an older rune or permanent-enchant
    // selection approved before the new installed source is restored.
    renderSeasonOptionCatalog(null);
    buttonState(state.running,state.longrunResultReady);
  });
  $("season-game-build").addEventListener("change",()=>
    withBusy(refreshInstalledOilLoadouts));
  $("plan-btn").addEventListener("click",()=>withBusy(async()=>{
    const p=await api("/api/v1/sessions/plan",{method:"POST",payload:buildRequest()});
    markSession(p.session_id);showPlan(p);await pollOnce();
  }));
  $("longrun-prepare-btn").addEventListener("click",()=>withBusy(async()=>{
    const budget=valueInt("longrun-budget");
    if(budget<12||budget>2000)throw Error("Native 예산은 12~2,000회여야 합니다.");
    if(!window.confirm("장기 세션만 준비할까요? DPS Native 0회이며, 미확정 특수장비 L은 기존 정적 Native로 확인할 수 있습니다."))return;
    const response=await api("/api/v1/longrun/prepare",{
      method:"POST",payload:{...buildRequest(),max_native_calls:budget}});
    markSession(response.session_id);
    setNotice("장기 세션 프로필·예산 봉인 완료 · 새 DPS Native 0회 · "+
      (response.static_L_native_calls_this_start||0)+"회 정적 L Native");
    await pollOnce();
  }));
  $("longrun-start-btn").addEventListener("click",()=>withBusy(async()=>{
    const budget=valueInt("longrun-budget");
    const batch=valueInt("longrun-batch");
    if(budget<12||budget>2000||batch<1||batch>32)
      throw Error("장기 탐색 Native 예산은 12~2000, 회차 상한은 1~32여야 합니다.");
    if(!window.confirm("현재 PC에서 적응형 장기 탐색을 시작할까요? 총 Native 상한 "+budget+"회, 이번 회차 최대 "+batch+"회입니다."))return;
    const payload={...buildRequest(),max_native_calls:budget,
                   max_new_native_this_invocation:batch};
    const response=await submitTrackedStart(payload);
    if(!response)return;
    markSession(response.session_id);
    setNotice("장기 적응형 탐색 시작 · 이번 회차 Native 최대 "+batch+"회");
    await refreshAcknowledgedExecution(response.session_id);
  }));
  $("longrun-resume-btn").addEventListener("click",()=>withBusy(async()=>{
    const batch=valueInt("longrun-batch");
    if(batch<1||batch>32)throw Error("회차 Native 상한은 1~32회여야 합니다.");
    if(!window.confirm("동일한 장기 세션을 최대 "+batch+"회 신규 SimC로 재개할까요?"))return;
    await resumeKnownSession("/api/v1/sessions/"+state.session+"/longrun/resume",
      {max_new_native_this_invocation:batch});
  }));
  $("longrun-cache-btn").addEventListener("click",()=>withBusy(async()=>{
    await api("/api/v1/sessions/"+state.session+"/longrun/cache-only",{
      method:"POST",payload:{}});
    setNotice("기존 장기 Native 결과 SHA 재검증 · 신규 실행 0회");
    await pollOnce();
  }));
  $("longrun-cancel-btn").addEventListener("click",()=>withBusy(requestSessionCancel));
  $("longrun-import-btn").addEventListener("click",()=>withBusy(async()=>{
    const archive=field("longrun-archive-path");
    const sha=field("longrun-archive-sha");
    if(!archive||!/^[0-9a-f]{64}$/.test(sha))
      throw Error("정확한 로컬 ZIP 경로와 원본 SHA256을 입력해 주세요.");
    if(!window.confirm("기존 Native ZIP을 원본·현재 조건으로 검증한 뒤, 신규 Native 0회로 가져올까요?"))return;
    await api("/api/v1/sessions/"+state.session+"/longrun/import",{
      method:"POST",payload:{archive_path:archive,archive_sha256:sha}});
    setNotice("원본 ZIP 및 현재 프로필 검증을 시작했습니다. 신규 DPS Native 0회");
    await pollOnce();
  }));
  $("start-btn").addEventListener("click",()=>withBusy(async(markPhase=()=>{})=>{
    markPhase("INITIAL_INPUT");
    const equipmentOnly=typeof state!=="undefined"&&state.equipmentPreparationOnly===true;
    validateOptimizerPreparationInput({equipmentOnly});
    // Same explicit click continues after exact readiness, only when the
    // originally selected trinkets remain available. The equipment-only
    // action and incomplete/stale/cancelled preparation never start DPS.
    markPhase("ENVIRONMENT_PREPARATION");
    // Equipment-only setup retains its original separate action. A real
    // Start owns one elapsed activity from the first preparation request
    // through the server's actual Start phases.
    if(equipmentOnly){await prepareSeasonBeforeOptimizerStart(false);return;}
    const activity=beginOptimizerStartActivity(true);
    try{
    // Validate once before asking consent. A preparation-only result never starts DPS.
    const request=await prepareCommonOptimizerRequest({}, {markPhase,onOptions:()=>activity.phase("OPTIONS")});
    if(!request)return;
    // This is the only new-job action. Never start SimC on page load or refresh.
    // A successful BASE run may deliberately omit optional consumables.
    // Make that DPS condition visible at the final user confirmation.
    const approved=typeof state==="undefined"?null:
      state.options?.current_season_product_choices;
    const disabledOptional=approved?.schema==="v113_current_season_optional_consumables_v1" &&
      approved.source_default_simc_token==="disabled"?
      ["food","potion"].filter(name=>field(name)==="source_default"):[];
    const omitted=disabledOptional.map(name=>name==="food"?"음식":"물약").join("·");
    const warning=omitted?
      omitted+"은 현재 시즌 SimC 미사용입니다. 이 효과를 제외한 DPS 조건으로 계산합니다.\n\n":"";
    activity.phase("CONFIRM");
    if(!await requestCalculationConsent118({title:'최적 스탯 찾기',facts:executionFacts160(request.controls),notes:[warning.trim(),'현재 설정으로 이 PC에서 계산합니다. 중단 후 재개할 수 있습니다.']})||state.running||state.pendingStartId||state.executionStatusUncertain){
      setNotice("최적화 실행 취소 · 현재 선택 유지");return;
    }
    markPhase("SESSION_START");
    activity.startServer();
    const p=await submitTrackedStart({...request,max_native_calls:64,continuous:true},activity.progressId);
    activity();
    if(!p)return;
    markPhase("INITIAL_STATUS");
    progressWorkspace160={owner:"ordinary",id:p.session_id,visible:true,controls:request.controls,headline:"실행 시작 확인 중",active:true};
    markSession(p.session_id);$("filled-result").hidden=true;
    $("empty-result").hidden=false;
    setNotice("로컬 SimC 작업 시작. 계산은 이 PC에서 수행됩니다.");
    await refreshAcknowledgedExecution(p.session_id);
    }finally{activity();}
  },"optimizer"));
  $("resume-btn").addEventListener("click",()=>withBusy(async()=>{
    const offered=state.session;
    if(!await requestCalculationConsent118({title:"계산 재개",primary:"계산 재개",notes:["저장된 동일 세션을 재개합니다. 완료한 후보는 보존됩니다."]})||offered!==state.session||state.running||state.pendingStartId||state.executionStatusUncertain)return;
    if(!progressWorkspace160||progressWorkspace160.owner!=="ordinary"||progressWorkspace160.id!==offered)
      progressWorkspace160={owner:"ordinary",id:offered,visible:true,controls:null,headline:"재개 확인 중",active:true};
    await resumeKnownSession("/api/v1/sessions/"+state.session+(state.longrunEnabled?"/longrun/resume":"/resume"),
              state.longrunEnabled?{continuous:true}:{});
  }));
  $("cache-btn").addEventListener("click",()=>withBusy(async()=>{
    await api("/api/v1/sessions/"+state.session+"/cache-only",
              {method:"POST",payload:{}});
    setNotice("기존 Native 6/6 캐시 검증 시작 · 추가 Native 호출 0회");
    await pollOnce();
  }));
  $("cancel-btn").addEventListener("click",()=>withBusy(requestSessionCancel));
  $("recent-session-id").addEventListener("change",()=>{
    $("recent-open-btn").disabled=!field("recent-session-id");
  });
  $("recent-open-btn").addEventListener("click",()=>openHistoryResult(field("recent-session-id")));
  $("recent-refresh-btn").addEventListener("click",refreshHistoryList);
  $("restore-btn").addEventListener("click",()=>openHistoryResult(field("restore-id")));
  $("start-recovery-btn").addEventListener("click",()=>withBusy(recoverPendingStart));
  $("start-recovery-dismiss").addEventListener("click",()=>withBusy(async()=>{
    const id=state.pendingStartId;if(!id)return;
    const receipt=await recoverPendingStart();
    if(state.pendingStartId!==id||receipt?.state!=="UNKNOWN")return;
    if(window.confirm("요청 기록을 확인할 수 없습니다. 계산 기록과 실행 중인 작업을 직접 확인했습니까? 이 확인은 이전 요청을 취소하지 않습니다.")){
      rememberPendingStart(null);setNotice("미확인 요청 추적 해제 · 이전 실행의 종료를 의미하지 않습니다.",true,"inline");
    }
  }));
  $("previous-result-btn").addEventListener("click",()=>openHistoryResult(state.session));
  $("history-return-btn").addEventListener("click",()=>withBusy(returnToExecution));
  $("history-draft-btn").addEventListener("click",()=>withBusy(loadViewedDraft));
  for(const key of selectiveDraftGroups)$("history-copy-"+key)?.addEventListener("change",refreshSelectiveDraftControls);
  $("history-copy-preview")?.addEventListener("click",previewSelectiveDraft);
  $("history-selective-draft")?.addEventListener("toggle",()=>{if($("history-selective-draft").open)renderSelectiveCurrent();});
  $("history-selective-apply")?.addEventListener("click",()=>withBusy(loadSelectedViewedDraft));
  $("history-manage-btn").addEventListener("click",()=>withBusy(selectViewedForExecution));
}
async function initialize() {
  designInitialize();
  for(const [id,config] of Object.entries(gearGroups))gearInputs(id,config);
  registerHandlers();
  initializeSearchChoices();
  try {
    const boot=await api("/api/v1/bootstrap",{publicRoute:true});
    state.token=boot.session_token;
    state.parallelCpuCapacity=Number.isInteger(boot.parallel_cpu_capacity)&&boot.parallel_cpu_capacity>=1?boot.parallel_cpu_capacity:1;
    state.parallelCpuTopology=boot.parallel_cpu_topology;
    state.parallelContract=boot.parallel_contract;
    state.parallelSupportedWorkers=boot.parallel_supported_workers;
    syncExecutionReviewControls();
    const workspace=boot.environment_workspace;
    renderEnvironmentWorkspace(workspace);
    if(workspace){
      try{
        const prior=localStorage.getItem("simc_secondary_workspace");
        if((prior!==null&&prior!==workspace.name)||
           (prior===null&&workspace.name!=="SIMC_Secondary_Optimizer")||
           workspace.restart_required)clearWorkspaceBrowserState();
        localStorage.setItem("simc_secondary_workspace",workspace.name);
      }catch{}
    }
    const [d,opt,gear]=await Promise.all([api("/api/v1/defaults"),api("/api/v1/options"),
      api("/api/v1/season-gear").catch(()=>null)]);
    state.defaults=d.archetypes;
    state.allowedRacesBySpec=d.allowed_races_by_spec||{};
    installClassSpecChoices();
    installOptions(opt);
    installSeasonGearHints(gear);
    try{await refreshSourceCredentialStatus();}catch(err){
      $("source-credentials-status").textContent="로컬 인증정보 상태 조회 오류: "+err.message;}
    try{renderSeasonOptionCatalog(await api("/api/v1/season-option-catalog"));}
    catch(err){
      $("season-option-catalog-status").textContent=
        "시즌 마법부여 데이터 조회 실패 · 기존 승인 선택을 유지합니다: "+err.message;
    }
    // A saved local SimC link is a user choice, not a new automatically
    // validated provenance. Load it before managed-version defaulting.
    let savedSimcConnection=null;
    try{savedSimcConnection=await refreshSavedSimcConnection();}catch(err){
      $("simc-connection-status").textContent="저장된 SimC 설정 조회 오류: "+err.message;
      renderSettingsStatusFacts("simc-connection-status-facts","error",
        "저장된 SimC 설정 조회 실패",[
          {label:"현재 실행 확인",value:"미확인",tone:"error"},
          {label:"오류 코드",value:/^[A-Z][A-Z0-9_]{0,119}$/.test(err.message)?
            err.message:"설정 조회 실패"}
        ],"이전 저장 파일을 확인하지 못했습니다. 현재 연결 완료로 표시하지 않습니다.");
    }
    // Read-only local status. No remote release lookup on page load.
    try{await refreshSimcUpdater(savedSimcConnection?.prefer_managed===true,
                                 savedSimcConnection?.saved);}catch(err){
      $("simc-update-status").textContent="SimC 관리 상태 조회 오류: "+err.message;
    }
    // Normal setup is the visible automatic install action; manual linkage remains optional.
    $("simc-technical-panel").open=false;
    try{await loadRecentSessions(false);}
    catch(err){$("recent-session-note").textContent="세션 목록 조회 오류: "+err.message;}
    const paladin=state.defaults.find(v=>v.class==="paladin"&&v.spec==="retribution");
    if(paladin) {
      $("class-choice").value=paladin.class;
      populateSpecializationsForClass(paladin.class,paladin.class+"/"+paladin.spec);
      fillDefault(paladin);
    }else if(state.defaults.length) {
      const first=state.defaults[0];
      $("class-choice").value=first.class;
      populateSpecializationsForClass(first.class,first.class+"/"+first.spec);
      fillDefault(first);
    }
    // v579: select the real specialization/weapon form BEFORE the local
    // verified-O lookup. The sole default-on oil can then bind one exact
    // installed F/J/O SHA, not just populate the physical ItemID fields.
    // One existing read-only HTTP GET; no Build or additional Native.
    // Read-only local choices. No SimC, new approval or source downloads.
    try{await refreshInstalledOilLoadouts();}
    catch(err){$("optimizer-oil-loadout-status").textContent=
      "검증 설치 기름 목록 조회 실패: "+err.message;}
    // Load saved exact-scope module choices automatically. Source collection
    // is owned by environment preparation, not ordinary startup.
    if(state.oilCatalog?.game_build&&state.oilCatalog.game_build===selectedObservedSimcBuild())
      await prepareSeasonModuleModels();
    else await refreshSeasonModules();
    // Local verified season only: zero external API calls on web startup.
    if(state.oilCatalog?.game_build) {
      try{await refreshOfficialGameTerms(state.oilCatalog.game_build);}
      catch(err){$("season-terms-status").textContent=
        "공식 한국어 용어 조회 오류 · 기존 표기 유지";}
    }
    try{const pending=window.sessionStorage?.getItem("simc_pending_start");
      if(validStartId(pending))state.pendingStartId=pending;}catch{}
    buttonState();
    beginPolling();
    let previous=null;
    try{previous=localStorage.getItem("simc_secondary_session_id");}catch{}
    if(state.pendingStartId){await recoverPendingStart();}
    else if(previous&&/^[a-f0-9]{20}$/.test(previous)){
      try{
        const restored=await restore(previous);
        // A running worker retains its exact form. On ordinary startup the
        // previous character/equipment remain, but new calculations use the
        // approved execution/automatic-allocation defaults. Resume uses the
        // original sealed inputs on the server, never this editable form.
        if(!restored.progress?.active){
          applyNewCalculationDefaults();
          syncSearchChoices();updateBudgetPreview();buttonState(false,state.runResultReady);
        }
      }catch(err){
        if(err.message==="SESSION_NOT_FOUND") {
          try{localStorage.removeItem("simc_secondary_session_id");}catch{}
          setNotice("현재 PC에 이전 세션이 없습니다. 다른 컴퓨터에 저장된 기록일 수 있습니다.",true,"inline");
        } else {
          setNotice("이전 세션 조회 오류: "+err.message,true);
        }
      }
    }else setNotice("");
    lab192StartupChecked=true;lab192SyncEnvironment();
    if(workspace?.restart_required){
      setNotice("환경 전환 준비 완료 · 서버 CMD 창을 닫고 프로그램을 다시 실행하세요.");
      switchView("settings");
    }else switchView("optimizer");
  }catch(e){
    setNotice("로컬 서버/사용자 입력 정보 연결 실패: "+e.message,true);
    buttonState();
  }
}
/* V1085 Lab50O production presentation. No second draft, execution owner,
   solver, remote data provider, timer or persisted calculation identity. */
const designUi={ready:false,task:"character",history:[],selected:[],detailId:null,historyFilter:"all",hydrated:false,pending:null,settings:null,indexReady:false,historyRequest:0};
const designPrefsKey="ssfindout_design_v1";
const designThemes=["charcoal","indigo","obsidian","steel","teal","slate","petrol","graphite"];
const designTabStyles=["f4","e8","e10","e11"];
const designDefault={theme:"indigo",scene:"b",a:92,b:110,icons:true,tabStyle:"f4",gearLayout:"list"};

// 53B presentation only. Reparent existing guide and receipt, never duplicate owners.
function designPlaceGuide(next,hasError,tone){
  const panel=$("user-guide"),local=$("design-local-guide"),global=$("design-global-guide");
  if(!panel||!local||!global)return;
  const settingsRail=$("design-settings-guide"),settingsNarrow=$("design-settings-guide-narrow");
  const settings=window.matchMedia?.("(max-width:960px)")?.matches&&settingsNarrow?settingsNarrow:settingsRail;
  const other=$("lab61-guide-"+currentView);
  const target=currentView==="optimizer"?local:currentView==="settings"&&settings?settings:other||global;
  if(panel.parentNode!==target)target.append(panel);
  const copy=panel.querySelector(".user-guide-copy"),disclosure198=$("design-guide-checklist"),action198=$("user-guide-action");
  const railView=["optimizer","settings","addon-b"].includes(currentView);
  panel.dataset.lab198Rail=String(railView);
  if(railView&&disclosure198?.parentNode!==panel)panel.append(disclosure198);
  else if(!railView&&disclosure198?.parentNode!==copy)copy.append(disclosure198);
  if(action198)action198.classList.toggle("lab198-primary",railView&&!action198.hidden);
  const suppressed=currentView==="settings"&&!state.busy&&!state.running&&!hasError&&tone!=="error"&&["equipment","character","conditions","start"].includes(next);
  if(currentView==="settings"){
    panel.dataset.lab194Next=next||"";
    const active=$("user-guide-action");if(active)active.classList.toggle("lab194-next-action",!active.hidden);
  }else{
    delete panel.dataset.lab194Next;
    $("user-guide-action")?.classList.remove("lab194-next-action");
  }
  global.dataset.suppressed=String(suppressed);
  for(const dock of [settingsRail,settingsNarrow])if(dock)dock.dataset.suppressed=String(suppressed);
  // In the optimizer, keep guidance compact; active work and failures remain expanded.
  const disclosure=$("design-guide-checklist");
  if(disclosure&&(target===local||target===settings)){
    const urgent=state.busy||state.running||hasError||tone==="error";
    const mode=target===settings?`${target.id}:${urgent?"urgent":"compact"}:${disclosure.dataset.mode||""}`:urgent?"urgent":"compact";
    if(disclosure.dataset.localMode!==mode){disclosure.dataset.localMode=mode;disclosure.open=urgent;}
  }else if(disclosure&&disclosure.dataset.localMode){
    delete disclosure.dataset.localMode;disclosure.open=disclosure.dataset.mode!=="routine";
  }
  if(disclosure&&currentView==="results"&&panel.dataset.lab62ResultAttention==="true"){
    const mode="result-attention:"+tone+":"+next;
    if(disclosure.dataset.lab62Mode!==mode){disclosure.dataset.lab62Mode=mode;disclosure.open=true;}
  }else if(disclosure)delete disclosure.dataset.lab62Mode;
  // Active result progress already has its own visible run-card.
  if(other)other.dataset.suppressed=String(currentView==="results"&&state.running&&next==="results"&&!hasError);
  designPlaceNotice();
}
// Lab61: presentation only. Existing notice text/class and all admission logic remain authoritative.
// Keep a bounded presentation-only queue; routine updates never dismiss a pending alert.
const lab61PendingErrors=[];let lab61AcknowledgedError="",lab61OmittedErrors=0;
function designRecordNotice(message,error,presentation){
  if(!error){lab61AcknowledgedError="";return;}
  if(presentation==="inline"||!message||message===lab61AcknowledgedError)return;
  if(lab61PendingErrors.includes(String(message)))return;
  if(lab61PendingErrors.length>=5){lab61OmittedErrors++;return;}
  lab61PendingErrors.push(String(message));
}
function designPlaceNotice(){
  const notice=$("notice"),home=$("design-notice-home"),receipt=$("design-restore-receipt"),alert=$("lab61-critical-alert"),alertMessage=$("lab61-alert-message");
  if(!notice||!home||!receipt||!alert||!alertMessage)return;
  receipt.hidden=true;home.hidden=true;
  const key=currentView==="settings"&&window.matchMedia?.("(max-width:960px)")?.matches?"settings-narrow":currentView;
  const target=$("lab61-notice-"+key)||$("lab61-notice-optimizer");
  if(target&&notice.parentNode!==target)target.append(notice);
  const actions=$("lab61-notice-actions");if(target&&actions&&actions.parentNode!==target)target.append(actions);
  const pending=lab61PendingErrors[0]||"";
  if(alertMessage.textContent!==pending)alertMessage.textContent=pending;
  const title="확인이 필요한 오류"+(lab61PendingErrors.length>1?" · "+lab61PendingErrors.length+"건":"")+(lab61OmittedErrors?" · 추가 기록 "+lab61OmittedErrors+"건은 화면 진단 확인":"");
  if($("lab61-alert-title").textContent!==title)$("lab61-alert-title").textContent=title;
  alert.hidden=!pending;
  const message=notice.textContent,heading=$("user-guide-title")?.textContent,detail=$("user-guide-detail")?.textContent,guide=$("user-guide");
  const guideVisible=guide&&guide.getClientRects().length>0;
  // Keep exact source text available; avoid showing it twice when the same failure or active phase is visible.
  const duplicate=Boolean(message&&((pending&&message===pending&&notice.classList.contains("error"))||
    (guideVisible&&(message===detail||message===heading+" · "+detail))));
  const restore=!notice.classList.contains("error")&&/^기존 세션·입력 복원 성공 · [0-9a-f]{20} · 새 Native 계산 0회$/.test(message);
  notice.dataset.lab61Restore=String(restore);
  if(restore)notice.title=message;else notice.removeAttribute("title");
  notice.hidden=duplicate||!message;
  designUpdateRunFold();
}
function designAcknowledgeNotice(){
  lab61AcknowledgedError=lab61PendingErrors.shift()||"";
  if(!lab61PendingErrors.length)lab61OmittedErrors=0;
  designPlaceNotice();
  const notice=$("notice");if(!lab61PendingErrors.length&&notice&&!notice.hidden)notice.focus?.({preventScroll:true});
}
function designCompactConsumableStatus(node){
  if(!node||!node.dataset)return;
  // Preserve all source strings, including unknown and failure conditions.
  const routine=["필요한 확인은 계산 시작 시 진행합니다.","선택한 음식으로 계산합니다. SimulationCraft에서 지원하지 않으면 실행 시 안내합니다.","선택한 물약으로 계산합니다. SimulationCraft에서 지원하지 않으면 실행 시 안내합니다."];
  node.dataset.designRoutine=String(routine.includes(node.textContent));
}
function designSyncMediaDetails(){
  const media=$("season-presentation-status-facts"),details=$("design-media-details");
  if(!media||!details)return;
  details.hidden=media.hidden;
  designText("design-media-title",media.querySelector(".settings-status-head")?.textContent||"사용자용 표시 자료");
  details.dataset.state=media.dataset.state||"";
}
function designApplyGearLayout(mode){
  if(!document.body?.dataset)return;
  document.body.dataset.gearLayout=mode;
  const control=$("design-gear-layout");if(control)control.value=mode;
  for(const id of ["design-selected-trinkets","equipment-selected-specials"]){
    const summary=$(id),host=summary?.parentNode,filter=host?.querySelector?.(".equipment-filter");
    if(!summary||!filter)continue;
    if(mode==="selected"){if(summary.nextElementSibling!==filter)host.insertBefore(summary,filter);}
    else if(filter.nextElementSibling!==summary)host.insertBefore(filter,summary);
  }
}

function designPrefs(raw){
  const x=raw&&typeof raw==="object"?raw:{};
  const bound=(v,min,max,fallback)=>Number.isInteger(v)&&v>=min&&v<=max?v:fallback;
  return {theme:designThemes.includes(x.theme)?x.theme:designDefault.theme,
    scene:["a","b"].includes(x.scene)?x.scene:designDefault.scene,
    a:bound(x.a,35,100,92),b:bound(x.b,5,140,110),surface:bound(x.surface,0,100,50),icons:typeof x.icons==="boolean"?x.icons:true,
    tabStyle:designTabStyles.includes(x.tabStyle)?x.tabStyle:designDefault.tabStyle,gearLayout:x.gearLayout==="selected"?"selected":"list"};
}
function designApplyPrefs(save=false){
  if(!designUi.ready)return;
  const p=designUi.settings=designPrefs(designUi.settings);
  document.body.dataset.theme=p.theme;document.body.dataset.scene=p.scene;
  document.body.dataset.headingIcons=String(p.icons);
  document.body.dataset.tabStyle=p.tabStyle;
  designApplyGearLayout(p.gearLayout);
  const tabStyleControl=$("design-tab-style");if(tabStyleControl)tabStyleControl.value=p.tabStyle;
  document.documentElement.style.setProperty("--a-strength",String(p.a/100));
  document.documentElement.style.setProperty("--b-strength",String(p.b/100));
  // Plate opacity only; field tint and backdrop strengths remain independent.
  document.body.style.setProperty("--plate-alpha",String(p.surface<=50?100-p.surface*.92:54-(p.surface-50)*1.08)+"%");
  document.body.style.setProperty("--rail-alpha",String(p.surface<=50?100-p.surface*1.1:45-(p.surface-50)*.9)+"%");
  document.body.style.setProperty("--plate-blur",String(p.surface<=50?7:(100-p.surface)*.14)+"px");
  document.body.style.setProperty("--rail-blur",String(p.surface<=50?8:(100-p.surface)*.16)+"px");
  $("design-surface-intensity").value=String(p.surface);$("design-surface-value").textContent=String(p.surface);
  $("design-theme").value=p.theme;$("design-a-intensity").value=String(p.a);
  $("design-b-intensity").value=String(p.b);$("design-heading-icons").checked=p.icons;
  $("design-a-value").textContent=String(p.a);$("design-b-value").textContent=String(p.b);
  $("design-scene-name").textContent=p.scene==="a"?"그라데이션 배경":"이미지 배경";
  for(const b of document.querySelectorAll("[data-design-scene]"))b.setAttribute("aria-pressed",String(b.dataset.designScene===p.scene));
  if(save)try{localStorage.setItem(designPrefsKey,JSON.stringify(p));}catch{}
}
// Lab58: navigation geometry only; never changes input/session ownership.
function designScrollChrome(){
  const header=document.querySelector(".topbar"),tabs=document.querySelector(".task-tabs");
  const headerBottom=header?.getBoundingClientRect().bottom||0;
  const sticky=Boolean(tabs?.getClientRects().length&&getComputedStyle(tabs).position==="sticky");
  return {header,tabs,headerBottom,sticky};
}
function designInitScrollSafety(){
  const {header,tabs}=designScrollChrome();
  const update=()=>{
    const {headerBottom,tabs,sticky}=designScrollChrome();
    const tabEnd=sticky?(parseFloat(getComputedStyle(tabs).top)||headerBottom)+tabs.offsetHeight:0;
    document.documentElement.style.setProperty("--design-scroll-safe-top",Math.ceil(Math.max(headerBottom,tabEnd)+8)+"px");
  };
  if(typeof ResizeObserver!=="undefined"){
    const observer=new ResizeObserver(update);
    if(header)observer.observe(header);if(tabs)observer.observe(tabs);
  }
  window.addEventListener("resize",update);update();
  // Native focus may stay under sticky chrome even when technically in the viewport.
  document.addEventListener("focusin",event=>{
    const target=event.target;
    if(!(target instanceof HTMLElement)||target.closest(".topbar,dialog,[role=dialog]")||target.classList.contains("choice-native-select"))return;
    requestAnimationFrame(()=>{
      if(document.activeElement!==target||!target.getClientRects().length)return;
      const {headerBottom,tabs,sticky}=designScrollChrome(),r=target.getBoundingClientRect();
      if(sticky&&tabs.contains(target))return;
      let safe=headerBottom+8;
      if(sticky){const t=tabs.getBoundingClientRect();if(r.left<t.right&&r.right>t.left&&t.top<headerBottom+32)safe=Math.max(safe,t.bottom+8);}
      if(r.top<safe&&r.bottom>0&&r.height<=innerHeight-safe)window.scrollBy({top:r.top-safe,behavior:"instant"});
    });
  });
}
function designChooseTask(key){
  if(designUi.task===key)return;
  const main=document.querySelector(".atelier-main"),{headerBottom}=designScrollChrome();
  const returnToStart=main&&main.getBoundingClientRect().top<headerBottom+20;
  designSetTask(key);
  if(returnToStart)window.scrollTo({top:Math.max(0,scrollY+main.getBoundingClientRect().top-headerBottom-20),behavior:"instant"});
}
function designSetTask(key){
  if(!designUi.ready||!["character","enhance"].includes(key))return;
  if(designUi.task!==key){
    if(equipmentPreviewActive)closeEquipmentPreview(equipmentPreviewActive.card);designUi.task=key;
  }
  for(const el of document.querySelectorAll("[data-task-pane]"))el.setAttribute("aria-pressed",String(el.dataset.taskPane===key));
  for(const name of ["character","enhance"])$("design-task-"+name).hidden=name!==key;
}
// Display only. All callers retain their original budget authority and exact text.
function designBudgetTotal(value){
  const node=$("budget-preview-total");if(!node)return;
  const match=/^([\d,]+)( rating.*)$/.exec(value);
  const empty=$("design-budget-empty");
  if(empty){empty.hidden=Boolean(match);empty.textContent=value==="수동 T 입력 대기"?"입력 확인 필요":"";}
  const hint=$("lab201-manual-hint"),manual=$("manual-t-mode")?.checked,input=$("final_T");
  if(hint&&manual&&input){
    const invalid=Boolean(input.value&&!input.validity.valid);
    hint.textContent=invalid?"1~100,000 범위의 정수를 입력하세요.":"기름의 스탯 포함 · 실행 전 고정치 검증";
    hint.classList.toggle("lab201-input-warning",invalid);
  }
  if(node.dataset)node.dataset.numeric=String(Boolean(match));
  if(node.textContent===value&&(!match||node.querySelector?.(".budget-number")))return;
  if(match&&node.replaceChildren&&document.createElement){
    node.replaceChildren(designNode("span","budget-number",match[1]),designNode("span","budget-source",match[2]));
  }else node.textContent=value;
}
function designText(id,value){const e=$(id);if(e&&e.textContent!==value)e.textContent=value;}
function designNode(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function designEnvironmentSummary(){
  if(typeof document==="undefined"||!document.getElementById?.("design-environment-simc"))return;
  const simc=state.simcPrepareActivity?"확보·설치 중":
    guideSimcConnectionConfirmed()?"현재 입력 연결 확인":
    field("binary")&&field("revision")?"재확인 가능":"확인 필요";
  designText("design-environment-simc",simc);
  designSyncMediaDetails();
  const facts=$("season-environment-status-facts");
  const building=state.busy&&!$("season-build-running").hidden;
  const scope=facts?.dataset.designReceiptScope||"환경 요청";
  const verdict=facts?.dataset.state;
  const checklist=$("season-build-checklist-panel");
  if(checklist&&!checklist.hidden){
    const mode=building||verdict!=="ok"?"attention":"record";
    if(checklist.dataset.designMode!==mode){checklist.dataset.designMode=mode;checklist.open=mode==="attention";}
  }
  designText("design-environment-receipt-label",building?
    "환경 확인 기록 · 아래 진행 단계는 현재 요청 기준":
    "최근 "+scope+" 확인 기록");
  $("design-environment-receipt-label").hidden=!facts||facts.hidden;
  designText("design-environment-receipt",building?(state.seasonVariantActivity?"선택 구성 준비 중":"환경 준비 중"):
    !facts||facts.hidden?"기록 확인 전":scope+" · "+(verdict==="ok"?"확인 기록":verdict==="error"?"실패 기록":verdict==="pending"?"미완료 기록":"상태 확인"));
  const label=$("design-environment-current");
  if(label){const checking=Boolean(state.optimizerStartActivity||building&&state.seasonVariantActivity);
    const row=$("lab201-current-check");if(row)row.hidden=!checking;
    designText(label.id,"확인 중");
  }
  const workspace=state.environmentWorkspace;
  designText("design-environment-workspace",!workspace?"확인 전":workspace.restart_required?"전환 안내 확인":workspace.can_restore?"이전 환경 복원 가능":"현재 환경 사용");
}
let designReadyLimitCache={gear:null,key:null,status:null};
function designSummary(needs){
  if(!designUi.ready)return;
  const spec=field("spec"),race=field("race"),level=field("ilevel");
  const label=spec?classLabel(field("class-choice"))+" · "+specLabel(spec):"전문화 선택 필요";
  const addon=designAddonAContext();
  const trinkets=[field("trinket1"),field("trinket2")].filter(Boolean).length;
  const specials=[...$("special-rows").querySelectorAll('[data-field="item_id"]')].filter(x=>x.value).length;
  const crafts=[...$("crafted-rows").querySelectorAll('[data-field="embellishment"]')].filter(x=>x.value).length;
  designText("design-summary-character",label);
  designText("design-summary-combat",[race?displayRace(simcRace(race)):"종족 미선택",level?"ilvl "+level:"목표 미입력",field("targets")?field("targets")+" 대상":"대상 미입력",field("duration")?field("duration")+"초":"시간 미입력"].join(" · "));
  const variation=field("combat-variation"),end=field("combat-fixed-time");
  designText("design-summary-combat-extra",(variation!==""?"시간 변동 "+variation+"%":"시간 변동 확인 필요")+" · "+(end==="1"?"시간 기준":end==="0"?"생명력 기준":"종료 조건 확인 필요"));
  designText("design-summary-gear",(addon?.searchTrinkets?"장신구 후보 "+addon.trinketCount+"개":"장신구 "+trinkets+"/2")+" · 특수효과 "+specials+(addon?.searchCrafts?" · 장식 탐색":" · 제작 장식 "+crafts));
  const gem=Boolean(Number(field("season-existing-special-gem-id")));
  const validTrinkets=trinkets===2&&field("trinket1")===field("trinket2")?1:trinkets;
  const slotRoot=$("design-ready-slots");
  // Same existing shared-limit calculation, only when actual gear selection/catalog changes.
  const candidateDependent=Boolean(addon?.searchTrinkets||addon?.searchCrafts);
  const limitKey=candidateDependent?null:JSON.stringify([field("trinket1"),field("trinket2"),[...$("special-rows").querySelectorAll('[data-field="item_id"]')].map(e=>e.value),[...$("crafted-rows").querySelectorAll('[data-field="embellishment"]')].map(e=>e.value)]);
  if(!candidateDependent&&(designReadyLimitCache.gear!==state.seasonGear||designReadyLimitCache.key!==limitKey)){
    const selection=equipmentLimitSelection(),limit=projectedEquipmentLimits(selection);
    const pending=selection.trinketIds.filter(Boolean).some(x=>!selection.byTrinket.has(x)||selection.byTrinket.get(x)?.source_crafted_equipment&&!selection.byTrinket.get(x)?.equipment_limit)||selection.specialIds.some(x=>!selection.bySpecial.has(x))||selection.craftTokens.some(x=>/^inherent_craft_/.test(x)&&!selection.byCraft.has(x));
    designReadyLimitCache={gear:state.seasonGear,key:limitKey,status:{...limit,pending}};
  }
  const limit=designReadyLimitCache.status;
  // Lab205: selected candidate count is not the physical two-item limit.
  const poolStatus=(label,n)=>[label,Number.isSafeInteger(n)&&n>=0?n:"확인 필요",null,"",addon.stale?"조건 변경 · 후보 다시 선택":"조합 탐색 후보 수 · 실제 조합은 계획에서 확인",true];
  const statuses=[addon?.searchTrinkets?poolStatus("장신구 후보",addon.trinketCount):["장신구",validTrinkets,2],addon?.searchCrafts?poolStatus("장식 후보",addon.craftCount):candidateDependent?["장식","조합별 확인",null]:["장식",limit.total,limit.cap,limit.pending?"확인 필요":limit.embellishmentBlocked?"한도 초과":""],["특수보석",Number(gem),1],["특수효과 장비",specials,null]];
  const socketCount=Number(field("season-target-socket-count"));
  const flaskId=field("season-selected-flask-id")||field("season-verified-flask");
  const mainOil=field("optimizer-oil-main-id")||field("season-oil-main-id");
  const offOil=field("optimizer-oil-off-id")||field("season-oil-off-id");
  const form=selectedWeaponForm(spec);
  const oilCap=form?(oilNeedsOffhand()?2:1):null;
  const oilN=oilUseIntent?Number(Boolean(mainOil))+Number(oilCap===2&&Boolean(offOil)):0;
  const selectedOption=id=>$(id).selectedOptions?.[0];
  const isSelectable=o=>Boolean(o?.value&&!o.disabled&&o.dataset?.historic!=="true");
  const food=field("food"),potion=field("potion");
  const foodChosen=Boolean(food&&!["source_default","disabled"].includes(food));
  const potionChosen=Boolean(potion&&!["source_default","disabled"].includes(potion));
  const enchantControls=["env-enchant-weapon","env-enchant-offhand","season_enchant_finger1","season_enchant_finger2","env-enchant-chest","env-enchant-legs","env-enchant-helm","env-enchant-shoulders","env-enchant-back","env-enchant-boots","env-enchant-waist","env-enchant-hands","env-enchant-wrists","env-enchant-neck"].filter(id=>!spec.startsWith("deathknight/")||!["env-enchant-weapon","env-enchant-offhand"].includes(id));
  let enchantCap=0,enchantN=0,enchantPending=0;
  for(const id of enchantControls){const e=$(id),chosen=selectedOption(id),available=!e.disabled&&Array.from(e.options).some(isSelectable);
    if(available){enchantCap++;if(isSelectable(chosen))enchantN++;}
    if(e.value&&(!available||!isSelectable(chosen)))enchantPending++;
  }
  // Lab202: all conditions visible; filled segments represent selected slots,
  // not confirmed SimC application. Unknown capacities never imply zero.
  const rows=[],add=(label,n,max=null,warning="",detail="",pool=false)=>rows.push({label,n,max,warning,detail,pool});
  for(const [label,n,max,warning,detail,pool] of statuses)add(label,n,max,warning||"",detail||"",Boolean(pool));
  const socketIssue=selectedSocketInputIssue();
  add("전체 소켓",Number.isInteger(socketCount)&&socketCount>=4&&socketCount<=64?socketCount+"개":"확인 필요",null,socketIssue?"확인 필요":"",socketIssue?.message||"");
  const flaskOption=[...$("season-verified-flask").options].find(o=>o.value===flaskId);
  add($("joint-flask-auto")?.value==="auto"?"영약 · 자동":"영약",Number(flaskId)>0?1:0,1,Number(flaskId)>0&&!isSelectable(flaskOption)?"확인 필요":"",Number(flaskId)>0?"":"시즌 기본값 준비 전");
  const oilWarning=oilUseIntent?(oilCap===null?"무기 손 확인 필요":selectedOilInputIssue()?"확인 필요":""):"";
  add("무기 기름",oilCap===null?(oilUseIntent?"확인 필요":"미사용"):oilN,oilCap,oilWarning,!oilUseIntent?"미사용":"");
  for(const [id,label,chosen] of [["food","음식",foodChosen],["potion","딜 물약",potionChosen]]){
    add(label,Number(chosen),1,chosen&&!isSelectable(selectedOption(id))?"확인 필요":"",field(id)==="disabled"?"미사용":field(id)==="source_default"?"시즌 기본값":"");
  }
  const rune=field("augmentation"),runeChosen=Boolean(rune&&!['source_default','disabled'].includes(rune));
  add("증강 룬",Number(runeChosen),1,runeChosen&&!isSelectable(selectedOption("augmentation"))?"확인 필요":"");
  add("공대 버프",Number($("raid_buffs").checked),1);
  add("마력 주입",Number($("design-pi-preview").checked),1);
  const moduleRefs=seasonModuleDraft();
  add("시즌 특수 콘텐츠",moduleRefs.length,null,moduleRefs.some(r=>!seasonModuleDefinition(r))?"확인 필요":"");
  if(field("class-choice")==="deathknight"){
    const n=[field("dk_rune_main"),field("dk_rune_off")].filter(Boolean).length;
    add("룬벼리기",n,oilCap);
  }
  const legacyDiamond=field("diamond"),legacyOmnium=field("omnium");
  if(Number(legacyDiamond)>0)add("이전 특수보석",1,1);
  if(legacyOmnium&&!['source_default','disabled'].includes(legacyOmnium))add("이전 시즌 콘텐츠",1,1);
  if(enchantCap>0)add("마법부여",enchantN,enchantCap,enchantPending?"확인 필요":"",enchantPending?`미확인 선택 ${enchantPending}개`:"");
  else add("마법부여","목록 확인 전",null,enchantPending?"확인 필요":"",enchantPending?`미확인 선택 ${enchantPending}개`:"");
  const key=JSON.stringify(rows);
  if(slotRoot.dataset.key!==key){
    slotRoot.dataset.key=key;slotRoot.replaceChildren();
    const append=(host,r)=>{
      const row=designNode("div","ready-slot-row lab202-condition-row");
      row.append(designNode("span","",r.label));
      const meter=designNode("span","ready-slot-meter");
      const counted=Number.isInteger(r.max)&&r.max>0&&Number.isInteger(r.n)&&r.n>=0;
      const value=counted?`${r.n}/${r.max}`:typeof r.n==="number"?`${r.n}개`:String(r.n);
      meter.setAttribute("aria-label",[r.label,value,r.warning,r.detail].filter(Boolean).join(" · "));
      if(counted){
        if(r.max>4)meter.classList.add("lab202-dense-meter");
        for(let i=0;i<r.max;i++){
          const bar=designNode("i",i<r.n?"filled":"");bar.setAttribute("aria-hidden","true");meter.append(bar);
        }
      }
      if(r.pool&&Number.isSafeInteger(r.n)&&r.n>0){
        // No artificial capacity: one segment per candidate up to the display
        // budget, then ellipsis and the full count. No unselected placeholders.
        const shown=Math.min(r.n,14);
        if(shown>4)meter.classList.add("lab202-dense-meter");
        for(let i=0;i<shown;i++){const bar=designNode("i","filled");bar.setAttribute("aria-hidden","true");meter.append(bar);}
        if(r.n>shown){const more=designNode("span","lab205-pool-more","…");more.setAttribute("aria-hidden","true");meter.append(more);}
        meter.title=[value,r.detail,r.n>shown?"막대 일부 생략":""].filter(Boolean).join(" · ");
      }
      const text=designNode("strong",r.warning?"ready-slot-warning":"",r.warning||value);
      if(r.warning||r.detail)text.title=[value,r.warning,r.detail].filter(Boolean).join(" · ");
      meter.append(text);row.append(meter);host.append(row);
    };
    const group=designNode("div","ready-condition-group lab202-conditions");
    group.setAttribute("aria-label","현재 선택 조건 · 실제 적용은 계산 준비에서 확인");
    rows.forEach(r=>append(group,r));slotRoot.append(group);
  }

  const inputs=Boolean(spec&&race&&validTargetIlevel()&&(addon?.searchTrinkets?addon.trinketCount>=2&&!addon.stale:trinkets===2&&field("trinket1")!==field("trinket2")));
  const env=needs??(state.token?optimizerNeedsSeasonPreparation():null);
  designText("design-input-state",inputs?"캐릭터·장신구 지정":"선택 확인 필요");
  designText("design-env-state",!state.token?"연결 확인 중":env?"준비 필요":"기존 환경 확인");
  const activity=state.optimizerStartActivity;
  const building=$("season-build-running");
  const season=state.busy&&building&&!building.hidden;
  const running=state.running;
  designText("design-run-state",running?"후보 평가 중":activity||season?"준비 중":"실행 전 확인");
  $("design-preparation-activity").hidden=!activity&&!season;
  if(activity||season)designText("design-preparation-text",season?$("season-build-elapsed").textContent:optimizerStartActivityText(activity));
  // Do not turn the previous result or a currently installed environment
  // into proof of the draft's final execution readiness.
}
function designObserved(row){
  const r=row?.result_preview;
  if(!r||!["MATCHING_RECORDED_STATE","PREVIOUS_SAVED_OBSERVATION"].includes(r.state)||
     !Number.isFinite(r.observed_dps_mean)||r.observed_dps_mean<0||!Number.isFinite(r.simc_sem)||r.simc_sem<0||
     !Number.isSafeInteger(r.final_T)||r.final_T<1||r.final_T>100000||
     !statOrder.every(([key])=>Number.isSafeInteger(r.absolute_rating_T?.[key])&&r.absolute_rating_T[key]>=0)||
     statOrder.reduce((sum,[key])=>sum+r.absolute_rating_T[key],0)!==r.final_T)return null;
  return r;
}
function designRatingBand(ratings,total){
  const band=designNode("div","rating-band");
  if(!ratings||!Number.isSafeInteger(total)||total<1||!statOrder.every(([k])=>Number.isSafeInteger(ratings[k])&&ratings[k]>=0)||statOrder.reduce((n,[k])=>n+ratings[k],0)!==total)return band;
  for(const [key,label,color] of statOrder){const e=designNode("span");e.style.flexGrow=String(ratings[key]);e.style.backgroundColor=color;e.title=label+" "+number(ratings[key]);band.append(e);}
  return band;
}
const designSlotOrder=[["flask","영약","♧"],["potion","딜 물약","♢"],["embellishment1","장식 1","◇"],["embellishment2","장식 2","◇"],["trinket1","장신구 1","◆"],["trinket2","장신구 2","◆"]];
function designChoice(row,key){
  const p=row?.selection_preview;
  if(p?.source!=="SEALED_USER_INTENT")return null;
  const x=p.choices?.[key];
  if(!x||!["REQUESTED","REQUESTED_DEFAULT","REQUESTED_DISABLED","NO_REQUESTED_CRAFTED_ROW"].includes(x.state))return null;
  if(x.state==="REQUESTED_DISABLED")return {value:"미사용 요청",state:"off",known:true};
  if(x.state==="REQUESTED_DEFAULT")return {value:"원본 기본값 요청 · 적용값 미확인",state:"unknown",known:false};
  // No explicit crafted row does not prove an absent inherent embellishment.
  if(x.state==="NO_REQUESTED_CRAFTED_ROW")return {value:"제작 행 없음 · 고유 장식 미확인",state:"unknown",known:false};
  if(Number.isSafeInteger(x.item_id)&&x.item_id>0)return {value:"ItemID "+x.item_id,state:"id",id:x.item_id,known:true};
  if(typeof x.token==="string"&&/^[A-Za-z0-9_]{1,90}$/.test(x.token))return {value:x.token,token:x.token,slot:x.slot,state:"id",known:true};
  return null;
}
// Lab212: saved observed options take precedence over the requested flask tile.
function historyStatTile(index,rating,title){
  const [key,label,color]=statOrder[index];
  const tile=designNode("span","history-icon history-stat-tile",label[0]);
  tile.style.setProperty("--history-stat-color",color);tile.dataset.stat=key;
  tile.title=title||label+" +"+number(rating);tile.setAttribute("aria-label",tile.title);tile.tabIndex=0;return tile;
}
// Presentation only: exact saved token -> same-season physical item. Do not
// derive a flask from its stat, a potion from today's default, or a material
// from the selected character. No additional history reads or Native calls.
function designHistoryTokenItem(row,key,token){
  if(typeof token!=="string"||!row?.game_build||["disabled","source_default"].includes(token))return null;
  const build=row.game_build,c=state.oilCatalog,gear=state.seasonGear;
  let ids=[];
  if(key==="flask"&&c?.schema==="v113_verified_installed_oil_loadouts_v1"&&c.game_build===build){
    const source=c.flask_preparation_source;
    const prep=source?.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"?
      (source.items||[]).filter(x=>x.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"&&x.user_selectable===false):[];
    ids=[...(c.verified_flasks||[]),...prep].filter(x=>x.simc_input_token===token&&
      !(c.conflicting_flask_item_ids||[]).includes(x.physical_item_id)).map(x=>x.physical_item_id);
  }else if(key==="potion"){
    const opt=state.options?.current_season_product_choices,scope=state.seasonOptionCatalogScope;
    const source=c?.optional_preparation_source;
    const installed=scope?.build===build&&opt?.schema==="v113_current_season_optional_consumables_v1"&&
      opt.installed_manifest_sha256===scope.sha&&/^[a-f0-9]{64}$/.test(scope.sha||"")?opt.items||[]:[];
    const prep=c?.schema==="v113_verified_installed_oil_loadouts_v1"&&c.game_build===build&&
      source?.schema==="v113_common_optional_preparation_v1"&&source.game_build===build&&
      source.status==="SOURCE_IDENTIFIED_PREPARATION_ONLY"&&source.user_selectable===false?source.items||[]:[];
    ids=[...installed,...prep].filter(x=>x.kind==="potion"&&x.simc_token===token).map(x=>x.item_id);
  }else if(key.startsWith("embellishment")&&gear?.season_build===build){
    if(Object.hasOwn(gear.embellishments||{},token))ids=[gear.embellishments[token]?.material_item_id];
  }
  ids=[...new Set(ids.filter(i=>Number.isSafeInteger(i)&&i>0&&i<=999999999))];
  return ids.length===1?ids[0]:null;
}
function designHistoryImage(e,row,id){
  const url=id&&row.game_build&&row.game_build===state.equipmentDisplayBuild?state.equipmentIconUrls.get(id):null;
  if(typeof url!=="string"||!/^https:\/\/render\.worldofwarcraft\.com\/[a-z]{2}\/icons\/(?:18|36|56|64|128)\/[a-z0-9_/-]+\.(?:jpg|png|webp)$/.test(url))return;
  const fallback=e.textContent,img=designNode("img");img.src=url;img.alt="";img.loading="lazy";img.referrerPolicy="no-referrer";
  img.addEventListener("error",()=>e.replaceChildren(fallback),{once:true});e.replaceChildren(img);
}
function designHistoryItemName(row,id){
  if(!id||row.game_build!==state.equipmentDisplayBuild)return null;
  const name=state.choiceItemNames.get(id);
  if(name)return name;
  const gear=state.seasonGear;
  if(gear?.season_build!==row.game_build)return null;
  return [...(gear.choices?.trinket||[]),...(gear.choices?.special_effect_gear_candidate||[])].find(x=>x.item_id===id)?.name_ko||null;
}
function designHistoryObservedFlask(row,opt){
  const id=designHistoryTokenItem(row,"flask",opt.token);
  const name=designHistoryItemName(row,id)||opt.token;
  const title="영약 · "+(name&&!opt.disabled?name+" · ":"")+opt.stats+" · 저장 관측 배정";
  const active=opt.rating.map((n,i)=>n>0?i:-1).filter(i=>i>=0);
  const e=active.length===1?historyStatTile(active[0],opt.rating[active[0]],title):designNode("span","history-icon",opt.disabled?"–":"?");
  e.title=title;e.setAttribute("aria-label",title);e.tabIndex=0;e.dataset.observedOwner="flask";
  if(opt.disabled)e.dataset.state="off";
  else designHistoryImage(e,row,id);
  return e;
}
function designHistoryIcons(row){
  const allocation=designHistoryAllocation(row),flask=allocation.find(o=>o.owner==="flask");
  const icons=designNode("div","history-icons");icons.setAttribute("aria-label",allocation.length?"저장 요청 아이콘 및 저장 관측 배정":"저장 요청 선택 · 적용 결과 미확인");
  for(const [key,label,glyph] of designSlotOrder){
    if(key==="flask"&&flask){icons.append(designHistoryObservedFlask(row,flask));continue;}
    const v=designChoice(row,key),id=v?.id||designHistoryTokenItem(row,key,v?.token);
    const e=designNode("span","history-icon",v?.state==="off"?"–":v?.state==="id"?glyph:"?");
    const slot=v?.slot&&Object.hasOwn(slotNames,v.slot)?" · "+slotNames[v.slot]:"";
    const name=designHistoryItemName(row,id);
    e.dataset.state=v?.state||"unknown";e.title=label+slot+" · "+(name||v?.value||"미제공")+" · 저장 요청 기준";e.setAttribute("aria-label",e.title);e.tabIndex=0;
    designHistoryImage(e,row,id);icons.append(e);
  }
  for(const opt of allocation.filter(o=>o.owner!=="flask")){
    const group=designNode("span","history-craft-pair");group.dataset.owner=opt.owner;
    const title=opt.label+" · "+opt.stats+" · 저장 관측 배정";
    group.title=title;group.setAttribute("aria-label",title);
    opt.rating.forEach((n,i)=>{if(n>0)group.append(historyStatTile(i,n,title));});
    if(!opt.rating.some(n=>n>0)){const tile=designNode("span","history-icon","–");tile.title=title;group.append(tile);}
    icons.append(group);
  }
  const p=row?.selection_preview;
  if(p?.source==="SEALED_USER_INTENT"&&Array.isArray(p.special_items)&&p.special_items.length<=Object.keys(slotNames).length){
    const group=designNode("span","history-special-items"),seen=new Set();
    group.setAttribute("aria-label","특수효과 장비 · 저장 요청 기준");
    for(const item of p.special_items){
      if(!item||!Object.hasOwn(slotNames,item.slot)||seen.has(item.slot)||
         !Number.isSafeInteger(item.item_id)||item.item_id<=0||item.item_id>999999999)continue;
      seen.add(item.slot);
      const e=designNode("span","history-icon","◆");
      e.dataset.state="id";e.title="특수효과 장비 · "+slotNames[item.slot]+" · "+(designHistoryItemName(row,item.item_id)||"ItemID "+item.item_id)+" · 저장 요청 기준";
      e.setAttribute("aria-label",e.title);e.tabIndex=0;designHistoryImage(e,row,item.item_id);group.append(e);
    }
    if(seen.size)icons.append(group);
  }
  return icons;
}
function designRecordTitle(row){return specLabels[row.class+"/"+row.spec]||row.class+" · "+row.spec;}
function designRecordScope(row){return ["ilvl "+row.target_ilevel,Number.isSafeInteger(row.combat_targets)?row.combat_targets+" 대상":"대상 미확인",Number.isSafeInteger(row.combat_duration_seconds)?row.combat_duration_seconds+"초":"시간 미확인"].join(" · ");}
function designHistoryStatus(row){const p=designObserved(row);if(p?.state==="PREVIOUS_SAVED_OBSERVATION")return "이전 저장 관측";
  if(p?.state==="MATCHING_RECORDED_STATE")return row.recorded_status?.startsWith("PAUSED_")?"중단 · 저장 관측":"저장 관측";
  return ({NOT_STARTED:"계산 대기",RUNNING:"실행 중 또는 재개",QUEUED:"실행 대기",PAUSED_USER_CANCEL:"중단 · 재개 가능",PAUSED_ELAPSED_BUDGET:"시간 제한 중단",PAUSED_INVOCATION_NATIVE_BUDGET:"회차 중단",PAUSED_CACHE_ONLY:"캐시 조회 완료",BLOCKED_OR_PARTIAL:"실행 차단",PARTIAL_OR_BLOCKED:"부분 실행",BUDGET_EXHAUSTED:"상한 도달",PASS:"저장 기록"})[row.recorded_status]||"상태 미확인";
}
function designHistoryDps(row){const p=designObserved(row),n=designNode("div","history-dps");n.append(designNode("small","",p?.state==="PREVIOUS_SAVED_OBSERVATION"?"이전 관측 DPS":"관측 DPS"),designNode("strong","",p?number(p.observed_dps_mean,1):"–"));return n;}
function designHistoryStats(row){const p=designObserved(row),grid=designNode("div","history-stats");for(const [key,label] of statOrder){const v=designNode("div");v.append(designNode("small","",label),designNode("strong","",p?number(p.absolute_rating_T[key]):"–"));grid.append(v);}return grid;}
function designOpenRecord(id){if(!designUi.ready||state.busy)return;$("recent-session-id").value=id;$("recent-open-btn").disabled=false;return openHistoryResult(id);}
// Lab211: compact, saved observation only; never substitute requested or current options.
function designHistoryAllocation(row){
  const a=designObserved(row)?.allocation_preview;
  if(a?.source!=="RECORDED_JOINT_OPTIONS"||!Array.isArray(a.options)||a.options.length<1||a.options.length>3)return [];
  const seen=new Set(),result=[];
  for(const o of a.options){
    if(!o||!(o.owner==="flask"||Object.hasOwn(slotNames,o.owner))||seen.has(o.owner)||!Array.isArray(o.rating)||o.rating.length!==4||!o.rating.every(n=>Number.isSafeInteger(n)&&n>=0))return [];
    seen.add(o.owner);
    const label=o.owner==="flask"?"영약":slotNames[o.owner];
    const stats=statOrder.map(([,name],i)=>o.rating[i]>0?name+" +"+number(o.rating[i]):null).filter(Boolean).join(" · ");
    result.push({owner:o.owner,label,stats:stats||(o.owner==="flask"&&o.disabled===true?"미사용":"고정 rating 0"),rating:o.rating,disabled:o.disabled===true,token:o.owner==="flask"&&typeof o.token==="string"&&/^[A-Za-z0-9_]{1,90}$/.test(o.token)?o.token:null});
  }
  if(!seen.has("flask"))return [];
  return result.sort((a,b)=>a.owner==="flask"?-1:b.owner==="flask"?1:statOptions.indexOf(a.owner)-statOptions.indexOf(b.owner));
}
function designRecordCard(row){
  const card=designNode("article","history-card"),head=designNode("div","history-card-head"),identity=designNode("div","history-card-identity");
  card.dataset.recordId=row.session_id;
  identity.append(designNode("strong","",designRecordTitle(row)),designNode("small","",designRecordScope(row)));
  const right=designNode("div","history-card-status"),p=designObserved(row);
  right.append(designNode("span","",designHistoryStatus(row)),designNode("small","",Number.isFinite(row.updated_unix)?new Date(row.updated_unix*1000).toLocaleDateString("ko-KR"):"날짜 미확인"));
  right.dataset.observed=p?.state||"none";
  head.append(identity,designHistoryIcons(row),designHistoryDps(row),right);card.append(head);
  if(p)card.append(designHistoryStats(row),designRatingBand(p.absolute_rating_T,p.final_T));
  else card.append(designNode("p","hint history-no-observation","저장된 관측 수치 없음 · "+designHistoryStatus(row)));
  const foot=designNode("div","history-card-foot"),scope=designNode("small","",(p?"최종 T "+number(p.final_T)+" · SEM "+number(p.simc_sem,2)+" · ":"")+"ID "+row.session_id.slice(-6));
  const label=designNode("label","history-compare-check"),check=designNode("input");check.type="checkbox";check.dataset.compareRecord=row.session_id;check.setAttribute("aria-label",designRecordTitle(row)+" 비교 선택");
  check.addEventListener("change",()=>{if(check.checked){if(designUi.selected.length<2)designUi.selected.push(row.session_id);}else designUi.selected=designUi.selected.filter(id=>id!==row.session_id);designUpdateHistorySelection();});label.append(check,document.createTextNode("조건 비교"));
  const actions=designNode("div","actions"),detail=designNode("button","btn secondary history-detail-action","기록 상세");detail.type="button";detail.dataset.detailRecord=row.session_id;detail.setAttribute("aria-expanded","false");detail.setAttribute("aria-controls","lab212-history-detail");detail.addEventListener("click",()=>{const opening=designUi.detailId!==row.session_id;designUi.detailId=opening?row.session_id:null;designUpdateHistoryDetail();if(currentView==="history")updateUserGuide();if(opening){const title=$("design-history-detail-title");title.focus({preventScroll:true});title.scrollIntoView({block:"nearest"});}else detail.focus();});
  const open=designNode("button","btn secondary history-open-action",p?"결과 보기 →":"기록 열기 →");open.type="button";open.addEventListener("click",()=>designOpenRecord(row.session_id));actions.append(detail,open);foot.append(label,scope,actions);card.append(foot);return card;
}
function designUpdateHistorySelection(){
  for(const e of $("design-history-list").querySelectorAll("[data-compare-record]")){e.checked=designUi.selected.includes(e.dataset.compareRecord);e.disabled=!e.checked&&designUi.selected.length>=2;}
  const jump=$("design-compare-jump");jump.hidden=!designUi.selected.length;jump.textContent="선택 비교 보기 ("+designUi.selected.length+"/2)";
  designRenderCompare();
}
function designUpdateHistoryDetail(){
  const panel=$("design-history-detail"),inline=$("lab212-history-detail"),parking=$("lab212-history-detail-parking");if(!panel||!inline||!parking)return;
  let selectedCard=null;
  for(const card of $("design-history-list").querySelectorAll("[data-record-id]")){const on=card.dataset.recordId===designUi.detailId;card.dataset.detailSelected=String(on);const button=card.querySelector("[data-detail-record]");button?.setAttribute("aria-pressed",String(on));button?.setAttribute("aria-expanded",String(on));if(button)button.textContent=on?"상세 닫기":"기록 상세";if(on)selectedCard=card;}
  panel.replaceChildren();const row=designUi.history.find(x=>x.session_id===designUi.detailId);
  if(!row||!selectedCard){inline.hidden=true;parking.append(inline);return;}
  selectedCard.append(inline);inline.hidden=false;
  const p=designObserved(row),status=designNode("p","history-detail-status",designHistoryStatus(row));status.dataset.observed=p?.state||"none";
  panel.append(status,designNode("h3","",designRecordTitle(row)),designNode("p","hint",designRecordScope(row)),designHistoryIcons(row));
  const facts=designNode("dl","history-detail-facts"),add=(label,value)=>{facts.append(designNode("dt","",label),designNode("dd","",value));};
  add("기록 갱신",Number.isFinite(row.updated_unix)?new Date(row.updated_unix*1000).toLocaleDateString("ko-KR"):"미제공");
  add("게임 빌드",row.game_build||"미제공");add("SimC revision",row.simc_revision||"미제공");
  add("총량 입력",Object.hasOwn(row,"requested_final_T")?(row.requested_final_T===null?"자동":String(row.requested_final_T)):"미제공");
  add("최종 T",p?number(p.final_T):"관측 없음");add(p?.state==="PREVIOUS_SAVED_OBSERVATION"?"이전 관측 DPS":"관측 DPS",p?number(p.observed_dps_mean,1):"관측 없음");add("SEM",p?number(p.simc_sem,2):"미제공");panel.append(facts);
  if(p)panel.append(designHistoryStats(row),designRatingBand(p.absolute_rating_T,p.final_T));
  const allocation=designHistoryAllocation(row);
  panel.append(designNode("p","hint",allocation.length?"영약·제작 스탯 아이콘은 저장 관측 배정입니다. 수치는 아이콘에 마우스를 올리거나 선택해 확인하세요.":"저장 요청 기준 · 실제 적용 미확인. 결과 보기에서 실행 입력을 확인할 수 있습니다."));
  const choices=designNode("dl","history-detail-facts");for(const [key,label] of designSlotOrder){choices.append(designNode("dt","",label),designNode("dd","",designChoice(row,key)?.value||"미제공"));}const detail=designNode("details","history-request-detail"),summary=designNode("summary","","요청한 장비·소모품 세부값");detail.append(summary,choices);
  const open=designNode("button","btn",p?"결과 보기 →":"기록 열기 →");open.type="button";open.addEventListener("click",()=>designOpenRecord(row.session_id));panel.append(open,detail,designNode("p","hint","열람은 현재 편집 및 실행 대상을 변경하지 않습니다."));
}
function designCompareValues(row){
  const p=designObserved(row),choice=key=>{const v=designChoice(row,key);return v?{value:v.value,known:v.known}:null;};
  const val=(x,display=x)=>x===undefined||x===null?null:{value:String(display),key:x,known:true};
  const options=designHistoryAllocation(row);
  const allocated=options.length?{value:options.map(o=>o.label+" "+o.stats).join(" / "),key:JSON.stringify(options.map(o=>[o.owner,o.rating,o.disabled])),known:true}:null;
  return [["전문화",val(designRecordTitle(row))],["목표 ilvl",val(row.target_ilevel)],["SimC revision",val(row.simc_revision)], ["게임 빌드",val(row.game_build)], ["대상 수",val(row.combat_targets)],["전투 시간 (초)",val(row.combat_duration_seconds)],["총합 입력",Object.hasOwn(row,"requested_final_T")?val(row.requested_final_T===null?"자동":row.requested_final_T):null],["실제 최종 T",val(p?.final_T)],["관측 DPS",val(p?.observed_dps_mean,p?number(p.observed_dps_mean,1):null)],["SEM",val(p?.simc_sem,p?number(p.simc_sem,2):null)],...statOrder.map(([key,label])=>[label,val(p?.absolute_rating_T[key])]),["저장 관측 배정",allocated],...designSlotOrder.map(([key,label])=>[label+" (요청)",choice(key)])];
}
function designRenderCompare(){
  const panel=$("design-history-compare"),pair=$("design-compare-pair");if(!panel||!pair)return;
  const selected=designUi.selected.map(id=>designUi.history.find(x=>x.session_id===id)).filter(Boolean);panel.hidden=!selected.length;pair.replaceChildren();if(!selected.length)return;
  const a=selected[0],b=selected[1];for(const row of [a,b]){
    const cell=designNode("div","history-compare-hero");if(row){cell.append(designNode("strong","",designRecordTitle(row)),designNode("small","",designRecordScope(row)),designHistoryDps(row),designHistoryIcons(row),designHistoryStats(row));const p=designObserved(row);if(p)cell.append(designRatingBand(p.absolute_rating_T,p.final_T));const remove=designNode("button","btn secondary","선택 해제");remove.type="button";remove.addEventListener("click",()=>{designUi.selected=designUi.selected.filter(x=>x!==row.session_id);designUpdateHistorySelection();$(designUi.selected.length?"design-compare-clear":"design-history-search").focus();});cell.append(remove);}else cell.append(designNode("p","hint","비교할 두 번째 기록을 선택하세요."));pair.append(cell);
  }
  const av=designCompareValues(a),bv=b?designCompareValues(b):[];
  for(let i=0;i<av.length;i++){const [label,x]=av[i],y=bv[i]?.[1];const same=Boolean(x?.known&&y?.known&&(x.key??x.value)===(y.key??y.value));if($("design-compare-diff").checked&&same)continue;
    for(const v of [x,y]){const cell=designNode("div","history-compare-field");cell.dataset.compare=!v?.known||!x?.known||!y?.known?"unknown":same?"same":"different";cell.append(designNode("small","",label),designNode("strong","",v?.value||"미제공"));pair.append(cell);}}
}
function designHistoryMatches(row,filter){
  if(filter==="observed")return Boolean(designObserved(row));
  if(filter==="unobserved")return !designObserved(row);
  if(filter==="paused")return Boolean(row.recorded_status?.startsWith("PAUSED_"));
  return true;
}
function designRenderHistory(){
  if(!designUi.ready)return;
  const list=$("design-history-list"),query=$("design-history-search").value.trim().normalize("NFKC").toLocaleLowerCase("ko-KR");
  const searched=designUi.history.filter(r=>!query||[designRecordTitle(r),r.session_id,String(r.target_ilevel),r.simc_revision||""].join(" ").normalize("NFKC").toLocaleLowerCase("ko-KR").includes(query));
  for(const b of $("design-history-filters").querySelectorAll("[data-history-filter]")){const f=b.dataset.historyFilter;b.setAttribute("aria-pressed",String(f===designUi.historyFilter));b.textContent=({all:"전체",observed:"결과 기록",unobserved:"관측 없음",paused:"중단 기록"})[f]+" "+searched.filter(r=>designHistoryMatches(r,f)).length;}
  const rows=searched.filter(r=>designHistoryMatches(r,designUi.historyFilter));
  if($("design-history-sort").value==="dps")rows.sort((a,b)=>(designObserved(b)?.observed_dps_mean??-1)-(designObserved(a)?.observed_dps_mean??-1));
  const inline=$("lab212-history-detail");if(inline){inline.hidden=true;$("lab212-history-detail-parking").append(inline);}
  list.replaceChildren(...rows.map(designRecordCard));if(!rows.length)list.append(designNode("p","hint history-empty",query||designUi.historyFilter!=="all"?"해당 조건의 기록이 없습니다.":"저장된 계산 기록이 없습니다."));
  designText("design-history-message",rows.length+" / "+designUi.history.length+"개 · 현재 저장 환경 · 최대 48개 · 아이콘에 마우스를 올려 선택 및 배정 확인");
  designUpdateHistorySelection();designUpdateHistoryDetail();
}
function designReceiveHistory(rows,summary){
  if(!designUi.ready)return;designUi.indexReady=true;designUi.history=rows.filter(x=>typeof x.session_id==="string"&&/^[a-f0-9]{20}$/.test(x.session_id)).slice(0,48);designUi.selected=designUi.selected.filter(id=>designUi.history.some(x=>x.session_id===id));if(!designUi.history.some(x=>x.session_id===designUi.detailId))designUi.detailId=null;designUi.hydrated=summary===true;designRenderHistory();if(currentView==="history")updateUserGuide();
}
// History is a read-only projection, not an execution/editing transaction.
// Both automatic hydration and explicit refresh share this local in-flight
// request. Never invalidate worker polling or history-result reads for it.
function refreshHistoryList(){
  if(designUi.pending)return designUi.pending;
  if(!state.token)return;
  const button=$("recent-refresh-btn"),note=$("recent-session-note");
  button.disabled=true;
  const message="저장된 계산 기록 확인 중…";
  note.textContent=message;
  if(designUi.ready)designText("design-history-message",message);
  designUi.pending=loadRecentSessions(true).catch(()=>{
    const failure="저장 요약 조회 실패 · 기존 기록 유지 · 새로고침으로 다시 확인하세요.";
    note.textContent=failure;
    if(designUi.ready)designText("design-history-message",failure);
  }).finally(()=>{
    designUi.pending=null;button.disabled=false;if(currentView==="history")updateUserGuide();
  });
  return designUi.pending;
}
function designHistoryEnter(){
  if(!designUi.ready||!state.token||!designUi.indexReady||designUi.hydrated)return;
  return refreshHistoryList();
}
const designBackgroundKey="ssfindout_design_background_v1";
let designBackgroundEpoch=0;
const designBackgroundPattern=/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/;
function designShowBackground(data){
  if(typeof data==="string"&&data.length<=1400000&&designBackgroundPattern.test(data)){
    document.body.style.setProperty("--design-background-image",`url("${data}")`);
    designText("design-background-status","사용자 배경 사용");return true;
  }
  document.body.style.removeProperty("--design-background-image");designText("design-background-status","기본 배경 사용");return false;
}
function designInitBackground(){
  const file=$("design-background-file"),reset=$("design-background-reset");
  try{designShowBackground(localStorage.getItem(designBackgroundKey));}catch{designShowBackground(null);}
  reset.addEventListener("click",()=>{designBackgroundEpoch++;file.value="";designShowBackground(null);try{localStorage.removeItem(designBackgroundKey);}catch{}});
  file.addEventListener("change",async()=>{
    const chosen=file.files?.[0],epoch=++designBackgroundEpoch;file.value="";if(!chosen)return;
    if(!["image/png","image/jpeg","image/webp"].includes(chosen.type)||chosen.size>12*1024*1024){designText("design-background-status","JPG·PNG·WebP, 12MB 이하만 선택 가능");return;}
    let bitmap;
    try{
      bitmap=await createImageBitmap(chosen);
      if(epoch!==designBackgroundEpoch)return;
      const ratio=Math.min(1,1920/Math.max(bitmap.width,bitmap.height)),canvas=document.createElement("canvas");
      canvas.width=Math.max(1,Math.round(bitmap.width*ratio));canvas.height=Math.max(1,Math.round(bitmap.height*ratio));
      const ctx=canvas.getContext("2d",{alpha:false});ctx.fillStyle="#151922";ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);
      let data=canvas.toDataURL("image/jpeg",.84);if(data.length>1400000)data=canvas.toDataURL("image/jpeg",.60);
      if(data.length>1400000||!designBackgroundPattern.test(data))throw Error("image size");
      designShowBackground(data);designUi.settings.scene="b";designApplyPrefs(true);
      try{localStorage.setItem(designBackgroundKey,data);}catch{designText("design-background-status","사용자 배경 사용 · 이번 창에만 적용");}
    }catch{if(epoch===designBackgroundEpoch)designText("design-background-status","이미지를 읽지 못했습니다. 기존 배경 유지");}finally{bitmap?.close();}
  });
}
// Lab60: presentation of the existing receipt only. Never infer READY or change request state.
function designInitEnvironmentReceipt(){
  const facts=$("season-environment-status-facts"),summary=$("season-build-summary"),stage=$("season-build-stage"),details=$("lab60-receipt-details"),body=$("lab60-receipt-body"),note=$("lab60-receipt-note"),running=$("season-build-running"),remedy=$("season-build-remedy");
  if(!facts||!summary||!stage||!details||!body||!note||!running||!remedy)return;
  const receipt=note.parentNode;
  const readySummary="시즌 G/J/F/O 검증 환경 설치 완료 · 새 최적화 실행 프로필은 해당 소켓 구성과 일치해야 합니다.";
  const readyStage="시즌 G/J/F/O 검증 환경 설치 완료 · 새 세션의 소켓·영약·기름 구성은 별도로 확인합니다.";
  const reusedStage=/^기존 검증 시즌 환경 재사용 완료 · 저장된 원본 빌드 \d+(?:\.\d+){3}(?: · F 영약 ItemID \d+ \(원본 SimC Native 확인\))? · G=\d+ J=\d+ F=\d+(?: · 확인된 기름 (?:main_hand|off_hand) #\d+(?:, (?:main_hand|off_hand) #\d+)?)? \/ B=\d+ T=\d+ · 신규 수집\/Native 0회 · 최신 서버 시즌 재인증 없음 · SimC DPS 캐시는 사용한 실행 바이너리별 분리$/;
  function sync(){
    const reused=reusedStage.test(stage.textContent);
    // Exact recognized successful text only; all other messages remain in the normal flow.
    const compact=!facts.hidden&&facts.dataset.state==="ok"&&running.hidden&&remedy.hidden&&summary.textContent===readySummary&&(reused||stage.textContent===readyStage);
    if(compact){
      if(summary.parentNode!==body){body.append(summary,stage);details.open=false;}
      details.hidden=false;
      const message=reused?"저장 원본 기준 · 최신 서버 시즌 재인증 없음":"";
      if(note.textContent!==message)note.textContent=message;
      note.hidden=!message;
    }else{
      if(summary.parentNode!==receipt){receipt.insertBefore(summary,note);receipt.insertBefore(stage,note);}
      details.hidden=true;details.open=false;note.hidden=true;
    }
  }
  // Coalesce browser DOM mutations; no polling, no API reads, no extra state owner.
  if(typeof MutationObserver!=="undefined"){
    const observer=new MutationObserver(sync);
    for(const el of [facts,summary,stage])observer.observe(el,{attributes:true,attributeFilter:["hidden","data-state"],childList:true,characterData:true,subtree:true});
    for(const el of [running,remedy])observer.observe(el,{attributes:true,attributeFilter:["hidden"]});
  }
  sync();
}
function designInitialize(){
  if(!document.body?.dataset||!document.documentElement?.style||!$("design-theme"))return;designUi.ready=true;
  window.matchMedia?.("(max-width:960px)")?.addEventListener?.("change",()=>{
    if(currentView==="settings")designPlaceGuide($("user-guide-action")?.dataset.next,$("notice")?.classList.contains("error"),$("user-guide")?.dataset.tone);
    designPlaceNotice();
  });
  try{designUi.settings=designPrefs(JSON.parse(localStorage.getItem(designPrefsKey)||"null"));}catch{designUi.settings=designPrefs(null);}
  designApplyPrefs();
  designInitBackground();
  for(const b of document.querySelectorAll("[data-design-scene]"))b.addEventListener("click",()=>{designUi.settings.scene=b.dataset.designScene;designApplyPrefs(true);});
  $("design-theme").addEventListener("change",()=>{designUi.settings.theme=$("design-theme").value;designApplyPrefs(true);});
  const gearLayoutControl=$("design-gear-layout");
  if(gearLayoutControl)gearLayoutControl.addEventListener("change",()=>{designUi.settings.gearLayout=gearLayoutControl.value;designApplyPrefs(true);});
  const tabStyleControl=$("design-tab-style");
  if(tabStyleControl)tabStyleControl.addEventListener("change",()=>{designUi.settings.tabStyle=tabStyleControl.value;designApplyPrefs(true);});
  for(const key of ["a","b","surface"])$("design-"+key+"-intensity").addEventListener("input",()=>{designUi.settings[key]=Number($("design-"+key+"-intensity").value);designApplyPrefs(true);});
  $("design-heading-icons").addEventListener("change",()=>{designUi.settings.icons=$("design-heading-icons").checked;designApplyPrefs(true);});
  designInitScrollSafety();
  designInitEnvironmentReceipt();
  $("lab61-alert-ack")?.addEventListener("click",designAcknowledgeNotice);
  $("lab62-run-toggle")?.addEventListener("click",()=>designUpdateRunFold(true));
  $("notice")?.setAttribute("tabindex","-1");
  designPlaceNotice();
  for(const b of document.querySelectorAll("[data-task-pane]"))b.addEventListener("click",()=>designChooseTask(b.dataset.taskPane));
  // Hidden required inputs must become visible before native validation focus.
  let invalidShown=false;
  $("optimizer-form").addEventListener("invalid",event=>{if(invalidShown)return;invalidShown=true;queueMicrotask(()=>{invalidShown=false;});const pane=event.target.closest(".task-pane");if(pane)designSetTask(pane.id.endsWith("enhance")?"enhance":"character");},true);
  $("optimizer-form").addEventListener("input",()=>{if(!state.busy)designSummary();});
  $("optimizer-form").addEventListener("change",()=>queueMicrotask(()=>{if(!state.busy)designSummary();}));
  $("design-history-search").addEventListener("input",designRenderHistory);$("design-history-sort").addEventListener("change",designRenderHistory);
  $("design-compare-jump").addEventListener("click",()=>{const title=$("design-compare-title");title.focus({preventScroll:true});$("design-history-compare").scrollIntoView({block:"start"});});
  $("design-history-filters").addEventListener("click",event=>{const b=event.target.closest("[data-history-filter]");if(b){designUi.historyFilter=b.dataset.historyFilter;designRenderHistory();}});
  $("design-compare-diff").addEventListener("change",designRenderCompare);$("design-compare-clear").addEventListener("click",()=>{designUi.selected=[];designUpdateHistorySelection();$("design-history-search").focus();});
  designSetTask("character");
}

document.addEventListener("DOMContentLoaded",initialize);

// Lab208 display-only: reflect explicit flask automation in the selection summary.
document.addEventListener("DOMContentLoaded",()=>{$("joint-flask-auto")?.addEventListener("change",()=>{
  setJointFlaskMode($("joint-flask-auto").value==="auto");syncSearchChoices();updateBudgetPreview();
  buttonState(state.running,state.longrunResultReady);updateUserGuide();
});});

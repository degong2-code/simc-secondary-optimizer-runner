"use strict";
/* P1-WEB-2: browser presentation only. Python owns SimC, CHMV, budgets,
   cache safety and 95% statistical decisions. No external JS libraries. */
const $ = (id) => document.getElementById(id);
const statOrder = [
  ["crit_rating","ì¹˜ëª…","#be8b87"],
  ["haste_rating","ê°€ì†","#74a4ad"],
  ["mastery_rating","íŠ¹í™”","#a394bd"],
  ["versatility_rating","ìœ ì—°","#87a58c"]
];
const specLabels = {
  "paladin/retribution":"ì„±ê¸°ì‚¬ Â· ì§•ë²Œ",
  "warrior/fury":"ì „ì‚¬ Â· ë¶„ë…¸",
  "mage/frost":"ë§ˆë²•ì‚¬ Â· ëƒ‰ê¸°",
  "hunter/beast_mastery":"ì‚¬ëƒ¥ê¾¼ Â· ì•¼ìˆ˜",
  "rogue/subtlety":"ë„ì  Â· ìž í–‰",
  "rogue/outlaw":"ë„ì  Â· ë¬´ë²•",
  "deathknight/frost":"ì£½ìŒì˜ ê¸°ì‚¬ Â· ëƒ‰ê¸°",
  "deathknight/unholy":"ì£½ìŒì˜ ê¸°ì‚¬ Â· ë¶€ì •",
  "druid/feral":"ë“œë£¨ì´ë“œ Â· ì•¼ì„±",
  "demonhunter/devourer":"ì•…ë§ˆì‚¬ëƒ¥ê¾¼ Â· í¬ì‹",
  "demonhunter/havoc":"ì•…ë§ˆì‚¬ëƒ¥ê¾¼ Â· íŒŒë©¸",
  "hunter/marksmanship":"ì‚¬ëƒ¥ê¾¼ Â· ì‚¬ê²©",
  "hunter/survival":"ì‚¬ëƒ¥ê¾¼ Â· ìƒì¡´",
  "mage/arcane":"ë§ˆë²•ì‚¬ Â· ë¹„ì „",
  "mage/fire":"ë§ˆë²•ì‚¬ Â· í™”ì—¼",
  "monk/windwalker":"ìˆ˜ë„ì‚¬ Â· í’ìš´",
  "priest/shadow":"ì‚¬ì œ Â· ì•”í‘",
  "rogue/assassination":"ë„ì  Â· ì•”ì‚´",
  "shaman/enhancement":"ì£¼ìˆ ì‚¬ Â· ê³ ì–‘",
  "warlock/affliction":"í‘ë§ˆë²•ì‚¬ Â· ê³ í†µ",
  "warlock/demonology":"í‘ë§ˆë²•ì‚¬ Â· ì•…ë§ˆ",
  "warlock/destruction":"í‘ë§ˆë²•ì‚¬ Â· íŒŒê´´",
  "warrior/arms":"ì „ì‚¬ Â· ë¬´ê¸°",
  "shaman/elemental":"ì£¼ìˆ ì‚¬ Â· ì •ê¸°",
  "druid/balance":"ë“œë£¨ì´ë“œ Â· ì¡°í™”",
  "evoker/devastation":"ê¸°ì›ì‚¬ Â· í™©í"
};
// Verified Korean display strings: Blizzard Korea's playable-races page.
// A race name is display only; its exact SimC token goes into user controls.
const classNames={
  deathknight:"ì£½ìŒì˜ ê¸°ì‚¬",demonhunter:"ì•…ë§ˆì‚¬ëƒ¥ê¾¼",druid:"ë“œë£¨ì´ë“œ",
  evoker:"ê¸°ì›ì‚¬",hunter:"ì‚¬ëƒ¥ê¾¼",mage:"ë§ˆë²•ì‚¬",monk:"ìˆ˜ë„ì‚¬",
  paladin:"ì„±ê¸°ì‚¬",priest:"ì‚¬ì œ",rogue:"ë„ì ",shaman:"ì£¼ìˆ ì‚¬",
  warlock:"í‘ë§ˆë²•ì‚¬",warrior:"ì „ì‚¬"
};
const raceNames={
  human:"ì¸ê°„", dwarf:"ë“œì›Œí”„", night_elf:"ë‚˜ì´íŠ¸ ì—˜í”„", gnome:"ë…¸ì›€",
  draenei:"ë“œë ˆë‚˜ì´", worgen:"ëŠ‘ëŒ€ì¸ê°„", pandaren:"íŒë‹¤ë Œ",
  orc:"ì˜¤í¬", undead:"ì–¸ë°ë“œ", tauren:"íƒ€ìš°ë Œ", troll:"íŠ¸ë¡¤",
  blood_elf:"ë¸”ëŸ¬ë“œ ì—˜í”„", goblin:"ê³ ë¸”ë¦°", dracthyr:"ë“œëž™í‹°ë¥´",
  void_elf:"ê³µí—ˆ ì—˜í”„", lightforged_draenei:"ë¹›ë²¼ë¦¼ ë“œë ˆë‚˜ì´",
  dark_iron_dwarf:"ê²€ì€ë¬´ì‡  ë“œì›Œí”„", kul_tiran:"ì¿¨ í‹°ëž€",
  mechagnome:"ê¸°ê³„ë…¸ì›€", earthen:"í† ì„ì¸", nightborne:"ë‚˜ì´íŠ¸ë³¸",
  highmountain_tauren:"ë†’ì€ì‚° íƒ€ìš°ë Œ", maghar_orc:"ë§ˆê·¸í•˜ë¥´ ì˜¤í¬",
  zandalari_troll:"ìž”ë‹¬ë¼ íŠ¸ë¡¤", vulpera:"ë¶ˆíŽ˜ë¼"
};
const raceTokens=new Map(Object.entries(raceNames).map(([token,label])=>[label,token]));
const verifiedTerms={class:{},spec:{},race:{}};
function simcRace(value){return raceTokens.get(value.trim())||value.trim();}
function displayRace(token){return verifiedTerms.race[token]||raceNames[token]||token;}
function classLabel(token){return verifiedTerms.class[token]||classNames[token]||token;}
function specLabel(token) {
  return verifiedTerms.spec[token]||
    (specLabels[token]||token).split(" Â· ").slice(-1)[0];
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
         label.length>120||!/[ê°€-íž£]/.test(label))continue;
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
    "ê³µì‹ í•œêµ­ì–´ ê²Œìž„ ìš©ì–´ í™•ì¸ "+Object.values(catalog.names)
      .reduce((n,group)=>n+Object.keys(group).length,0)+
    "ì¢… Â· ë¯¸í™•ì¸ í•­ëª©ì€ ê¸°ì¡´ í‘œê¸° ìœ ì§€":
    "ê³µì‹ í•œêµ­ì–´ ê²Œìž„ ìš©ì–´ ì›ë³¸ í™•ì¸ ë³´ë¥˜ Â· ê¸°ì¡´ í‘œê¸° ìœ ì§€";
}
const statOptions = ["head","neck","shoulders","back","chest","wrists","hands",
                     "waist","legs","feet","finger1","finger2","main_hand","off_hand"];
const slotNames={head:"ë¨¸ë¦¬",neck:"ëª©",shoulders:"ì–´ê¹¨",back:"ë“±",chest:"ê°€ìŠ´",
  wrists:"ì†ëª©",hands:"ì†",waist:"í—ˆë¦¬",legs:"ë‹¤ë¦¬",feet:"ë°œ",
  finger1:"ë°˜ì§€ 1",finger2:"ë°˜ì§€ 2",main_hand:"ì£¼ë¬´ê¸°",off_hand:"ë³´ì¡°ë¬´ê¸°"};
const craftStats={crit:"32",haste:"36",mastery:"49",vers:"40"};
const statNames={crit:"ì¹˜ëª…",haste:"ê°€ì†",mastery:"íŠ¹í™”",vers:"ìœ ì—°"};
const classArmor={mage:1,warlock:1,priest:1,
  rogue:2,druid:2,monk:2,demonhunter:2,
  hunter:3,shaman:3,evoker:3,
  warrior:4,paladin:4,deathknight:4};
// Embellishment compatibility comes from the same server metadata used
// by Python validation. No client-side assumptions about jewelry/weapons.
const armorCraftSlots = new Set(["head","shoulders","back","chest",
 "wrists","hands","waist","legs","feet"]);
const gearGroups = {
  "special-rows":{title:"íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„",fields:["slot","item_id","ilevel","bonus_id","redirected_base_stats"]},
  "crafted-rows":{title:"ìž¥ì‹ ì œìž‘ìž¥ë¹„",fields:["slot","embellishment","stat_a","stat_b","item_id","ilevel","bonus_id"]}
};
const names = {
  slot:"ë¶€ìœ„",item_id:"ì•„ì´í…œ ID",bonus_id:"bonus_id",
  redirected_base_stats:"ì´‰ë§¤ ì›ë³¸ ID",crafted_stats:"ì œìž‘ ìŠ¤íƒ¯",
  embellishment:"ìž¥ì‹ í† í°"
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
      maximumFractionDigits:decimals}) : "â€“";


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
  $("home-results").title=available?"ê³„ì‚° ê²°ê³¼ ë³´ê¸°":"ì•„ì§ ì—´ëžŒí•  ê²°ê³¼ê°€ ì—†ìŠµë‹ˆë‹¤. ê³„ì‚° ê²°ê³¼ í™”ë©´ ì—´ê¸°";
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
    throw Object.assign(Error("ìˆ˜ë™ ìµœì¢… Të¥¼ ìž…ë ¥í•´ì•¼ í•©ë‹ˆë‹¤. ë¹„ì›Œ ë‘ë©´ ìžë™ ì˜ˆì‚°ìœ¼ë¡œ ì‹¤í–‰í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤."),{localInputCode:"USER_MANUAL_T_REQUIRED"});
  }
  if(!input.checkValidity()){
    input.reportValidity();
    throw Object.assign(Error("ìˆ˜ë™ ìµœì¢… TëŠ” 1~100000 ë²”ìœ„ì˜ ì •ìˆ˜ë¡œ ìž…ë ¥í•´ì•¼ í•©ë‹ˆë‹¤."),{localInputCode:"USER_MANUAL_T_RANGE_INVALID"});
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
    (Number.isSafeInteger(t)&&t>0&&t<=100000&&$("final_T").validity.valid?number(t)+" rating (ìˆ˜ë™ T)":"ìˆ˜ë™ T ìž…ë ¥ ëŒ€ê¸°"):
    reused?number(state.verifiedExistingBudget.T)+" rating (ê²€ì¦ëœ ì„¤ì¹˜ë³¸)":
    "ì‹œì¦Œ êµ¬ì„± ê²€ì¦ í›„ í‘œì‹œ");
  $("budget-preview-note").textContent=manual?
    "ìˆ˜ë™ ìž…ë ¥ Tê°€ ìžë™ ì˜ˆì‚°ë³´ë‹¤ ìš°ì„ í•©ë‹ˆë‹¤. ê¸°ë¦„ O í¬í•¨, ê³ ì •ì¹˜Â·ë¶„ë°° ê°€ëŠ¥ì„±ì€ ì‹¤í–‰ ì „ ê²€ì¦í•©ë‹ˆë‹¤.":
    reused?"ê¸°ì¡´ ì„¤ì¹˜ ì›ë³¸ì˜ G "+number(state.verifiedExistingBudget.G)+
      " + J "+number(state.verifiedExistingBudget.J)+
      " + F "+number(state.verifiedExistingBudget.F)+
      " + O 0 Â· ì‹ ê·œ Native 0íšŒ. í˜„ìž¬ KR Live ë¹Œë“œ ì¼ì¹˜ëŠ” ë³„ë„ í™•ì¸í•´ì•¼ í•©ë‹ˆë‹¤.":
    "ì‹œì¦Œ G/J/F/Oì™€ ì„ íƒ ìž¥ë¹„ì˜ ê·¼ê±°ê°€ ê²€ì¦ë˜ë©´ Të¥¼ í™•ì •í•©ë‹ˆë‹¤. ë¯¸ê²€ì¦ ê°’ì€ ì¶”ì •í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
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
  const labels={DPS:"ë”œëŸ¬",TANK:"íƒ±ì»¤",HEALER:"ížëŸ¬"};
  return "íšë“: "+["DPS","TANK","HEALER"].filter(role=>meta.roles.includes(role))
    .map(role=>labels[role]).join("Â·");
}
// Source categories describe acquisition, never eligibility or DPS.
const acquisitionOrder=["raid","mplus","delve","crafted","world","other"];
const acquisitionLabels={raid:"ë ˆì´ë“œ",mplus:"ìê¸°",delve:"êµ¬ë ",crafted:"ì œìž‘",world:"ì›”ë“œ",other:"ê¸°íƒ€",unknown:"ë¯¸í™•ì¸"};
function acquisitionCategories(item){
  const raw=item?.acquisition_categories;
  return Array.isArray(raw)?acquisitionOrder.filter(key=>raw.includes(key)):[];
}
function acquisitionLabel(item){return acquisitionCategories(item).map(key=>acquisitionLabels[key]).join(" Â· ");}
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
  if(!items.some(x=>explicitlyNonDpsTrinket(x)&&!selected.has(String(x.item_id))))return items;
  return items.filter(x=>!explicitlyNonDpsTrinket(x)||selected.has(String(x.item_id)));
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
  const metadata=new Set(["ì¼ë°˜","ê³ ê¸‰","í¬ê·€","ì˜ì›…","ì „ì„¤","ìœ ë¬¼","ê³„ìŠ¹í’ˆ",
    "íšë“ ì‹œ ê·€ì†","ì°©ìš© ì‹œ ê·€ì†","ì‚¬ìš© ì‹œ ê·€ì†","ê³„ì • ê·€ì†","ì „íˆ¬ë¶€ëŒ€ ê·€ì†",
    "ìž¥ì‹ êµ¬","ë¨¸ë¦¬","ëª©","ì–´ê¹¨","ë“±","ê°€ìŠ´","ì†ëª©","ì†","í—ˆë¦¬","ë‹¤ë¦¬","ë°œ","ë°˜ì§€",
    "Poor","Common","Uncommon","Rare","Epic","Legendary","Artifact","Heirloom",
    "Binds when picked up","Binds when equipped","Binds when used","Trinket"]);
  return [...new Set((Array.isArray(preview?.lines)?preview.lines:[]).slice(0,32)
    .filter(text=>typeof text==="string").map(text=>text.trim().slice(0,1200))
    .filter(text=>text&&text!==preview.name&&!metadata.has(text)&&
      !/^(?:ì•„ì´í…œ ë ˆë²¨|Item Level)\s*\d+$/i.test(text))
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
      head.textContent=preview?.name||item.name_ko||item.name||"ì•„ì´í…œ #"+item.item_id;
      const rows=[head];
      function line(text,kind=""){
        if(!text)return;
        const node=document.createElement("div");node.className=kind;node.textContent=text;rows.push(node);
      }
      if(preview){
        const original=Number.isSafeInteger(preview.preview_ilevel)?String(preview.preview_ilevel):"ë¯¸í™•ì¸";
        line("ê³µì‹ ì›ë³¸ ilvl "+original+" Â· ì„ íƒ ilvl "+scope.level,"equipment-preview-meta");
        line("ì•„ëž˜ ìˆ˜ì¹˜ëŠ” ì›ë³¸ ì°¸ê³ ê°’ Â· ëª©í‘œ ë ˆë²¨ ìˆ˜ì¹˜ ë¯¸í™•ì¸","equipment-preview-meta");
        const details=equipmentPreviewLines(preview);
        for(const text of details)line(text);
        if(!details.length)line("ìƒì„¸ íš¨ê³¼ ì„¤ëª… ë¯¸í™•ì¸","equipment-preview-meta");
      }else line("ìƒì„¸ ì›ë³¸ ë¯¸í™•ì¸ Â· í™˜ê²½ ì„ íƒì§€ ê°±ì‹  ì‹œ í™•ë³´","equipment-preview-meta");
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
    image.addEventListener("error",()=>icon.replaceChildren("â—†"),{once:true});
    icon.appendChild(image);
  } else {
    // The exact ItemID alone is not an image ID; never draw a wrong icon.
    icon.textContent="â—†";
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
  const itemName=item.name_ko||item.name||"ì•„ì´í…œ #"+item.item_id;
  text.textContent=itemName;
  const roleLabel=type==="trinket"?trinketLootRoleLabel(item):"";
  const limit=type==="trinket"?item.equipment_limit:null;
  const limitLabel=limit?.kind==="embellishment"?"ìž¥ì‹ 1ê°œ ì†Œëª¨":
    limit?.kind==="unique_equipped"?"ë™ì¼ ê·¸ë£¹ ìµœëŒ€ "+limit.equipment_quantity+"ê°œ":
    type==="trinket"&&item.source_crafted_equipment?"ìž¥ì°© ì œí•œ ë¯¸í™•ì¸":"";
  const sourceLabel=acquisitionLabel(item);
  const blockedLabel=disabled&&!selected?(reason.includes("ìž¥ì‹ í•˜ë‚˜")?"ìž¥ì‹ í•œë„":reason.includes("ë¶€ìœ„ ë˜ëŠ” ì„ íƒ í•œë„")?"ë¶€ìœ„Â·í•œë„ í™•ì¸":"ì„ íƒ ì œí•œ"):"";
  const details=[blockedLabel,sourceLabel,limitLabel].filter(Boolean).join(" Â· ");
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
  b.setAttribute("aria-label",itemName+(sourceLabel?" Â· "+sourceLabel:"")+(roleLabel?" Â· "+roleLabel+" (íšë“ ì „ë¬¸í™” ì •ë³´, DPS íŒì • ì•„ë‹˜)":"")+
    (limitLabel?" Â· "+limitLabel:"")+
    (type==="trinket"&&selected&&explicitlyNonDpsTrinket(item)?" Â· ê¸°ì¡´ ì„ íƒ (ë”œëŸ¬ íšë“ ì œì™¸ ëŒ€ìƒ)":"")+
    (reason?" Â· "+reason:""));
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
  const labels={embellishment:"ê³ ìœ  ìž¥ì‹",finger:"ë°˜ì§€",weapon:"ë¬´ê¸°",other:"ê¸°íƒ€ ë¶€ìœ„"};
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
    const label=document.createElement("small");label.textContent="ìž¥ì‹ êµ¬ "+(i+1);label.className="selected-trinket-caption";
    const line=document.createElement("div");line.className="selected-trinket-line";
    const name=document.createElement("span");name.className="selected-equipment-name";
    name.textContent=value?(select.selectedOptions[0]?.textContent||"#"+value):"ë¯¸ì„ íƒ";
    if(value){
      line.appendChild(designEquipmentIcon(Number(value)));
      const item=state.seasonGear?.choices?.trinket?.find(x=>x.item_id===Number(value));
      if(item){name.textContent=item.name_ko||item.name||name.textContent;attachEquipmentPreview(name,item,"trinket");}
      if(!seasonChoice("trinket",value))name.textContent+=" Â· ìž¬ì„ íƒ í•„ìš”";
    }
    name.title=name.textContent;line.append(name,label);
    if(value){
      const clear=document.createElement("button");clear.type="button";clear.className="equipment-compact-clear";
      clear.textContent="Ã—";clear.setAttribute("aria-label",name.textContent+" ì„ íƒ í•´ì œ");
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
      setNotice("ê¸°ì¡´ ìž¥ì‹ í•˜ë‚˜ë¥¼ í•´ì œí•œ í›„ ì„ íƒí•˜ì„¸ìš”.",true,"inline");return;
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
  toggle.title=hiddenCount?hiddenCount+"ê°œ ì„ íƒ ì œí•œ í•­ëª© ìˆ¨ê¹€":"í˜„ìž¬ ì„ íƒëœ ìž¥ë¹„ëŠ” ìœ ì§€í•©ë‹ˆë‹¤.";
  const status=$("equipment-"+kind+"-status");
  if(status){
    status.querySelector(".lab59-filter-count")?.remove();
    if(hiddenCount){const count=document.createElement("span");count.className="lab59-filter-count";count.textContent=" Â· ì„ íƒ ì œí•œ "+hiddenCount+"ì¢… ìˆ¨ê¹€";status.appendChild(count);}
  }
  if(hiddenCount&&!shown){const p=document.createElement("p");p.className="equipment-inline-empty lab59-filter-empty";p.textContent="í˜„ìž¬ ì„ íƒ ê°€ëŠ¥í•œ ê²€ìƒ‰ ê²°ê³¼ ì—†ìŒ Â· â€˜ì„ íƒ ê°€ëŠ¥ë§Œâ€™ í•´ì œ ì‹œ ì œí•œ í•­ëª© í™•ì¸";grid.appendChild(p);}
}
function designEquipmentSearchMatches(item,query){
  return !query||[item.name_ko,item.name,String(item.item_id)].some(value=>equipNorm(value).includes(query));
}
// Lab66: optional presentation adapter; ordinary slots stay core-owned.
// Lab118: one app-owned consent surface. Closing is always refusal.
let calculationConsent118=null;
function requestCalculationConsent118({title,primary='ê³„ì‚° ì‹œìž‘',secondary='ì·¨ì†Œ',facts=[],notes=[]}={}){
  if(calculationConsent118)return Promise.resolve(false);
  return new Promise(resolve=>{
    const previous=document.activeElement,originView=currentView,originToken=state.token;
    const dialog=document.createElement('dialog');dialog.className='lab118-consent';
    dialog.setAttribute('aria-labelledby','lab118-consent-title');dialog.setAttribute('aria-describedby','lab118-consent-notes');
    const el=(tag,text='',cls='')=>{const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e;};
    const h=el('h2',title||'ê³„ì‚° ì‹œìž‘');h.id='lab118-consent-title';dialog.append(h);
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
  const valid=n=>Number.isSafeInteger(n)&&n>=0,format=n=>n.toLocaleString('ko-KR')+'ê°œ';
  const known=['PENDING','PREPARING','PREPARED','LAUNCHING','ACTIVE','PAUSED','COMPLETE','EXCLUDED','UNRESOLVED','HELD'];
  const fallback=()=>[...(valid(planned)?[['ì „ì²´ ê³„íš',format(planned)]]:[]),['ê³„ì‚° ìƒíƒœ','ì§‘ê³„ í™•ì¸ í•„ìš”']];
  if(!counts||typeof counts!=='object'||Array.isArray(counts)||!Object.keys(counts).length||!Object.entries(counts).every(([k,n])=>known.includes(k)&&valid(n)))return fallback();
  const total=Object.values(counts).reduce((a,b)=>a+b,0);
  if(!valid(total)||(valid(planned)&&planned!==total))return fallback();
  const out=[];
  if(saved){out.push(['ì™„ë£Œ',format(counts.COMPLETE??0)]);const remaining=total-(counts.COMPLETE??0)-(counts.EXCLUDED??0)-(counts.UNRESOLVED??0)-(counts.HELD??0);if(valid(remaining))out.push(['ë‚¨ì€ ê³„ì‚° ëŒ€ìƒ',format(remaining)]);}
  else if(valid(counts.PENDING))out.push(['ê³„ì‚° ëŒ€ìƒ',format(counts.PENDING)]);
  if(valid(planned)||valid(total))out.push(['ì „ì²´ ê³„íš',format(valid(planned)?planned:total)]);
  if(counts.EXCLUDED)out.push(['ì œì™¸',format(counts.EXCLUDED)]);
  if(counts.UNRESOLVED)out.push(['ì›ë³¸ í™•ì¸ í•„ìš”',format(counts.UNRESOLVED)]);
  if(counts.HELD)out.push(['í™•ì¸ í•„ìš”',format(counts.HELD)]);
  return out;
}

let designAddonATrinketView=null;
// Lab117: advisory projection only. A owns its candidate state; ordinary/B
// retain the original fixed-slot validation and request construction.
function designAddonAContext(){
  if(currentView!=="optimizer"||state.running)return null;
  const view=designAddonATrinketView?.guidance?.();
  return view&&(view.searchTrinkets||view.searchCrafts||view.active)?view:null;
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
      "ê²€ìƒ‰ ê²°ê³¼ê°€ ì—†ìŠµë‹ˆë‹¤.":"ì‹œì¦Œ ìž¥ì‹ êµ¬ ëª©ë¡ì„ ë¶ˆëŸ¬ì˜¤ì§€ ëª»í–ˆìŠµë‹ˆë‹¤.");
    const tGroups=groupTrinketAcquisition(tFiltered);
    const showAcquisition=tGroups.some(g=>g.key!=="unknown");
    for(const group of tGroups){
      let first=showAcquisition;
      for(const item of group.items){
      const id=String(item.item_id);
      if(addonView){
        const selected=addonView.selected(id),locked=addonView.locked(id);
        const b=inlineEquipmentCard(item,{type:"trinket",selected,disabled:addonView.disabled(id),
          reason:locked?"ê³ ì • í›„ë³´ Â· ê³ ì • í•´ì œ í›„ ì œì™¸":addonView.reason(id),onSelect:()=>addonView.toggle(id)});
        b.dataset.addonCandidate="true";
        if(locked){b.dataset.addonLocked="true";b.querySelector(".inline-item-mark").textContent="ê³ ì •";}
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
        reason:blocked?(proposed.embellishmentBlocked?"ê¸°ì¡´ ìž¥ì‹ í•˜ë‚˜ë¥¼ í•´ì œí•œ í›„ ì„ íƒí•˜ì„¸ìš”.":proposed.reason):used1?"ìž¥ì‹ êµ¬ 1 ì„ íƒ Â· ë‹¤ì‹œ í´ë¦­í•˜ì—¬ í•´ì œ":
          used2?"ìž¥ì‹ êµ¬ 2 ì„ íƒ Â· ë‹¤ì‹œ í´ë¦­í•˜ì—¬ í•´ì œ":"",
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
      "ìž¥ì‹ êµ¬ "+(["trinket1","trinket2"].filter(id=>
        seasonChoice("trinket",field(id))).length)+"/2 í˜„ìž¬ ì‹œì¦Œ ì„ íƒ"+
      " Â· í˜„ìž¬ ì „ë¬¸í™” í›„ë³´ "+trinkets.length+"ì¢…"+
      (tQuery?" ì¤‘ ê²€ìƒ‰ ê²°ê³¼ "+tFiltered.length+"ì¢…":"") :
      "ì‹œì¦Œ ì„ íƒì§€ ë¯¸í™•ì¸";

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
      "ê²€ìƒ‰ ê²°ê³¼ê°€ ì—†ìŠµë‹ˆë‹¤.":"ì‹œì¦Œ íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ ëª©ë¡ì´ ì—†ìŠµë‹ˆë‹¤.");
    for(const group of groupSpecialEquipment(sFiltered)){
      let first=true;
      for(const item of group.items){
      const id=String(item.item_id),selected=selectedIds.has(id);
      const plan=selected?null:specialSelectionPlan(item,selectedRows,occupiedSlots);
      const projection=plan&&item.inherent_crafted_input?projectedEquipmentLimits(limits,{
        specialIds:[...limits.specialIds.filter(x=>x!==plan.entry.select.value),id]}):null;
      const limitBlocked=Boolean(projection?.embellishmentBlocked);
      const disabled=!selected&&(!plan||limitBlocked);
      const reason=selected?"ë‹¤ì‹œ í´ë¦­í•˜ì—¬ í•´ì œ":limitBlocked?"ê¸°ì¡´ ìž¥ì‹ í•˜ë‚˜ë¥¼ í•´ì œí•œ í›„ ì„ íƒí•˜ì„¸ìš”.":
        !plan?"ìž¥ì°© ê°€ëŠ¥ ë¶€ìœ„ ë˜ëŠ” ì„ íƒ í•œë„ í™•ì¸ í•„ìš”":
        plan.entry.select.value?"ê°™ì€ ë¶€ìœ„ì˜ ê°€ìž¥ ì˜¤ëž˜ëœ ì„ íƒ êµì²´":"";
      const b=inlineEquipmentCard(item,{type:"special",selected,disabled,reason,
        onSelect:()=>applyInlineSpecialChoice(item)});
      appendGroupedEquipmentCard(specialGrid,b,first?group.label:"");first=false;
      }
    }
    const complete=state.seasonGear?.full_season_completeness_confirmed===true;
    $("equipment-special-status").textContent=state.seasonGear?
      "íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ "+selectedIds.size+"ê°œ ì„ íƒ Â· í˜„ìž¬ ì „ë¬¸í™” í›„ë³´ "+
      specials.length+"ì¢…"+(sQuery?" ì¤‘ ê²€ìƒ‰ ê²°ê³¼ "+sFiltered.length+"ì¢…":"")+
      (complete?" Â· ì‹œì¦Œ ëª©ë¡ í™•ì¸ë¨":" Â· ì‹œì¦Œ ì „ì²´ ëª©ë¡ ì™„ì„± í™•ì¸ ì „"):
      "ì‹œì¦Œ íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ í›„ë³´ ê²€ì¦Â·ì„¤ì¹˜ í•„ìš”";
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
       !row.querySelector('[data-field="slot"]').value?" Â· ìž¬í™•ì¸ í•„ìš”":"");
    const set=item?.crafted_set_input;
    if(set?.name&&Array.isArray(set.bonuses)&&Array.isArray(set.member_ids)){
      const count=selected.filter(x=>set.member_ids.includes(Number(x.select.value))).length;
      name.textContent+=" Â· "+set.name+" ("+count+"/"+Math.min(...set.bonuses.map(x=>x.threshold))+"ì„¸íŠ¸)";
    }
    const label=document.createElement("label");
    const slot=row.querySelector('[data-field="slot"]')?.value;
    const meta=document.createElement("small");meta.textContent=slotNames[slot]||"ë¶€ìœ„ ìž¬í™•ì¸ í•„ìš”";
    const proof=item?.inherent_crafted_input;
    if(designAddonATrinketView?.craftActive()&&proof&&Number.isSafeInteger(proof.limit_category_id)&&proof.limit_category_id>0&&Number.isSafeInteger(proof.equipment_quantity)&&proof.equipment_quantity>0)meta.textContent+=" Â· ê³ ìœ  ìž¥ì‹ 1íš¨ê³¼";
    name.title=name.textContent;meta.title=meta.textContent;
    const text=document.createElement("div");text.className="selected-special-text";text.append(name,meta);
    identity.append(designEquipmentIcon(Number(itemId)),text);
    if(item)attachEquipmentPreview(identity,item,"special");
    label.textContent="ilvl";label.className="selected-special-level";
    const input=document.createElement("input");
    input.type="number";input.min="1";input.max="1000";input.step="1";
    input.placeholder="ëª©í‘œ ilvl";
    input.value=level.value;
    input.setAttribute("aria-label",name.textContent+" ì•„ì´í…œ ë ˆë²¨");
    input.addEventListener("input",()=>{
      level.value=input.value;
      level.dispatchEvent(new Event("input",{bubbles:true}));
      updateBudgetPreview();
      buttonState(state.running,state.longrunResultReady);
    });
    label.appendChild(input);
    const clear=document.createElement("button");
    clear.type="button";clear.className="equipment-compact-clear";
    clear.textContent="Ã—";clear.title="ì„ íƒ í•´ì œ";
    clear.setAttribute("aria-label",name.textContent+" ì„ íƒ í•´ì œ");
    // Use the existing complete-row clear path, including private options.
    clear.addEventListener("click",()=>row.querySelector(".gear-clear").click());
    wrap.append(identity,label,clear);host.appendChild(wrap);
  }
}

/* v354 â€” image-free card chooser. Every actual selected ID stays in the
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
     state.seasonGear?.weapon_forms?.[spec]&&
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
  if(saved&&saved.input===input&&saved.spec===spec)
    return visibleEquipmentChoices(group,spec,saved.items);
  const items=[...(input||[])]
    .filter(x=>Number.isSafeInteger(Number(x.item_id))&&Number(x.item_id)>0&&
      equipmentSpecCompatible(x,group,spec))
    .sort((a,b)=>String(a.name_ko||a.name||"").localeCompare(
      String(b.name_ko||b.name||""),"ko-KR")||a.item_id-b.item_id);
  cached.set(group,{input,spec,items});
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
    reason:uniqueConflict?"ìž¥ì‹ êµ¬ì˜ ë™ì¼ ê³ ìœ  ìž¥ì°© ì œí•œì„ ì´ˆê³¼í–ˆìŠµë‹ˆë‹¤. ìž¥ì‹ êµ¬ë¥¼ ë³€ê²½í•˜ì„¸ìš”.":conflict?"ì„œë¡œ ë‹¤ë¥¸ ê³ ìœ  ìž¥ì‹ ìž¥ì°© ì œí•œì„ í•¨ê»˜ ì ìš©í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤.":
      total>cap?"ê³ ìœ  ìž¥ì‹ê³¼ ì¶”ê°€ ìž¥ì‹ì˜ í•©ê³„ê°€ ìž¥ì°© í•œë„ë¥¼ ì´ˆê³¼í–ˆìŠµë‹ˆë‹¤. ìž¥ë¹„ ë˜ëŠ” ìž¥ì‹ì„ ì„ íƒ í•´ì œí•˜ì„¸ìš”.":""};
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
        opt.title="ê¸°ì¡´ ìž¥ì‹ í•˜ë‚˜ë¥¼ í•´ì œí•œ í›„ ì„ íƒí•˜ì„¸ìš”.";changed=true;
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
  if(note)note.textContent="ê³ ìœ  ìž¥ì‹ "+status.inherent+"ê°œ Â· ì¶”ê°€ ìž¥ì‹ "+status.added+
    "ê°œ Â· "+(pending?"í™•ì¸ëœ í•©ê³„ ":"í•©ê³„ ")+status.total+"/"+status.cap+"ê°œ"+
    (pending?" Â· ì„ íƒí•œ ì œìž‘ ìž¥ì‹ êµ¬ì˜ ìž¥ì°© ì œí•œ ë¯¸í™•ì¸":" Â· ì¶”ê°€ ê°€ëŠ¥ "+status.remaining+"ê°œ")+
    (status.reason?" Â· "+status.reason:"")+
    (selectedPhysicalSlotConflict()?" Â· "+selectedPhysicalSlotConflict().message:"");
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
      out.push({row,slot,craft,label:(craft?"ìž¥ì‹ ì œìž‘ìž¥ë¹„ ":"íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ ")+(index+1)});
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
      return {slot:entry.slot,message:slotNames[entry.slot]+" ë¶€ìœ„ ì¤‘ë³µ: "+
        first.label+" Â· "+entry.label+" ì¤‘ í•˜ë‚˜ì˜ ë¶€ìœ„ë¥¼ ë³€ê²½í•˜ê±°ë‚˜ ì„ íƒ í•´ì œí•˜ì„¸ìš”."};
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
      const form=gear.weapon_forms?.[spec],rules=gear.selected_slot_inventory?.[form];
      if(rules&&Object.values(rules).some(types=>Array.isArray(types)&&types.length)&&
         Number.isInteger(item.inventory_type)&&!specialAllowedSlots(item,spec).length)return true;
    }
    return false;
  };
  for(const id of ["trinket1","trinket2"])if(!searchTrinkets&&incompatible("trinket",field(id)))
    return {message:"í˜„ìž¬ ì „ë¬¸í™”ì™€ í˜¸í™˜ë˜ì§€ ì•ŠëŠ” ìž¥ì‹ êµ¬ë¥¼ ë‹¤ì‹œ ì„ íƒí•˜ì„¸ìš”.",
      code:"USER_TRINKET_SOURCE_INVALID"};
  for(const row of $("special-rows").querySelectorAll(".gear-row"))
    if(incompatible("special_effect_gear_candidate",row.querySelector('[data-field="item_id"]')?.value))
      return {message:"í˜„ìž¬ ì „ë¬¸í™”ì™€ í˜¸í™˜ë˜ì§€ ì•ŠëŠ” íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ë¥¼ í•´ì œí•˜ê±°ë‚˜ ë‹¤ì‹œ ì„ íƒí•˜ì„¸ìš”.",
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
    btn.textContent=chosen?.value?chosen.textContent:"ìž¥ì‹ êµ¬ ëª©ë¡ ì—´ê¸° Â· ì¹´ë“œë¡œ ì„ íƒ";
    if(label)label.textContent=chosen?.value?
      "ItemID "+select.value:"ì•„ì§ ì„ íƒí•œ ìž¥ì‹ êµ¬ê°€ ì—†ìŠµë‹ˆë‹¤.";
    btn.disabled=!state.seasonGear;
  }
  for(const row of $("special-rows").querySelectorAll(".gear-row")){
    const select=row.querySelector('select[data-field="item_id"]');
    const btn=row.querySelector(".special-equipment-open");
    if(!btn)continue;
    const opt=select?.selectedOptions?.[0];
    btn.textContent=opt?.value?opt.textContent+" Â· ë³€ê²½":"íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ ì„ íƒ (ì„ íƒ ì‚¬í•­)";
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
    "í˜„ìž¬ ì‹œì¦Œ í›„ë³´ ëª©ë¡ì´ ì—†ìŠµë‹ˆë‹¤. í™˜ê²½ ì„¤ì •ì˜ ì‹œì¦Œ ì„¤ì¹˜ ìƒíƒœë¥¼ í™•ì¸í•˜ì„¸ìš”.":
    "ì‹œì¦Œ í›„ë³´ "+all.length+"ì¢… Â· ê²€ìƒ‰ ì¼ì¹˜ "+items.length+"ì¢…"+
    (items.length>visible.length?" Â· ì²˜ìŒ 48ì¢…ë§Œ í‘œì‹œ, ê²€ìƒ‰ì–´ë¥¼ ì¢í˜€ ì£¼ì„¸ìš”":"")+
    " Â· ì•„ì´í…œ ì‹¤ìž¥ì°©ê³¼ ì˜ˆì‚°ì€ ì„œë²„ ê²€ì¦";
  if(!visible.length){
    const empty=document.createElement("p");empty.className="equipment-gallery-empty";
    empty.textContent="ì„ íƒ ê°€ëŠ¥í•œ í›„ë³´ê°€ ì—†ìŠµë‹ˆë‹¤. ê²€ìƒ‰ì–´ ë˜ëŠ” ì‹œì¦Œ í™˜ê²½ì„ í™•ì¸í•˜ì„¸ìš”.";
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
      image.addEventListener("error",()=>placeholder.replaceChildren("â—†"),{once:true});
      placeholder.appendChild(image);
    }else placeholder.textContent="â—†";
    const label=document.createElement("span");label.className="equipment-card-name";
    label.textContent=item.name_ko||item.name||"ì•„ì´í…œ #"+id;
    const meta=document.createElement("span");meta.className="equipment-card-meta";
    const roleLabel=group==="trinket"?trinketLootRoleLabel(item):"";
    meta.textContent="ItemID "+id+(roleLabel?" Â· "+roleLabel:"")+(dup?" Â· ë‹¤ë¥¸ ì¹¸ì— ì„ íƒë¨":
      !compatible?" Â· ë¬´ê¸°/ë¶€ìœ„ ë¹„í˜¸í™˜":"");
    card.title=label.textContent+" Â· "+meta.textContent;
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
      Number.isSafeInteger(quality)&&quality>0?" Â· í’ˆì§ˆ "+quality:"")+
      (opt.dataset.choiceDefault==="true"?" Â· ê¸°ë³¸ê°’":"");
    if(opt.textContent!==label)opt.textContent=label;
  }
}
// Drop non-effect source boilerplate and unresolved spell references only
// from presentation. Original receipts and SimC inputs remain unchanged.
function cleanChoiceEffect(value){
  if(typeof value!=="string")return "";
  const unresolved=/\$@(?:spelldesc|spellname|spelltooltip)\d+/i.test(value);
  const detail=value.replace(/\$@(?:spelldesc|spellname|spelltooltip)\d+/gi,"")
    .replace(/ê²½ë§¤ìž¥ì—ì„œ ê±°ëž˜í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤[.!]?/g,"")
    .replace(/[ê°€-íž£]+[ì„ë¥¼] ë³´ìœ í•œ í”Œë ˆì´ì–´ê°€ ì œìž‘í•©ë‹ˆë‹¤[.!]?/g,"")
    .replace(/\s+/g," ").trim();
  if(!detail||/\$@|\$(?:s|d|t|m|o|a|b|h|u|k)\d+|\$\d+s\d+/i.test(detail))return "";
  return detail+(unresolved?" Â· ì¼ë¶€ ìƒì„¸ íš¨ê³¼ ì›ë³¸ ë¯¸í™•ì¸":"");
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
  const koreanText=v=>/[ê°€-íž£]/.test(v.replace(/ Â· ì¼ë¶€ ìƒì„¸ íš¨ê³¼ ì›ë³¸ ë¯¸í™•ì¸$/,"")
    .replace(/\[ìˆ˜ì¹˜ ë¯¸í™•ì¸\]/g,""));
  const korean=candidates.find(v=>koreanText(v)&&!v.includes("ì¼ë¶€ ìƒì„¸ íš¨ê³¼ ì›ë³¸ ë¯¸í™•ì¸"))
    ||candidates.find(koreanText);
  // Prefer useful Korean source text, not a foreign string labeled as ko_KR.
  // A fallback never proves that the official effect description is complete.
  const detail=korean||candidates[0];
  if(detail)return {name,detail,notice:linked&&detail===cleanChoiceEffect(linked)&&
    detail!==cleanChoiceEffect(cached)?
      "ì—°ê²°ëœ SimC ì£¼ë¬¸ ì›ë¬¸ Â· í•œêµ­ì–´ ë° ë³€í™˜ ìˆ˜ì¹˜ ë¯¸í™•ì¸":
    !korean?"ì˜ë¬¸ ë“± í•œêµ­ì–´ ë¯¸í™•ì¸ ì›ë¬¸":
    opt.dataset?.choiceFallbackSource==="simc_gem_source"&&
      detail===cleanChoiceEffect(opt.dataset.choiceFallbackDetail)&&
      ![cached,opt.dataset.choiceDetail].some(v=>cleanChoiceEffect(v)===detail)?
      "SimC ì›ë³¸ ê¸°ì¤€ Â· ë³€í™˜ ìˆ˜ì¹˜ ë¯¸í‘œì‹œ":
    status&&status!=="KOREAN_TEXT_AVAILABLE"&&detail!==cleanChoiceEffect(cached)?
      "ê³µì‹ ìƒì„¸ ì„¤ëª… ë¯¸í™•ì¸ Â· í™•ì¸ëœ ëŒ€ì²´ ì •ë³´":""};
  return Number.isSafeInteger(itemId)&&itemId>0&&(status||opt.dataset?.choiceDetailExpected==="true")?
    {name,detail:"ìƒì„¸ íš¨ê³¼ ì„¤ëª… ë¯¸í™•ì¸",notice:""}:null;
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
  input.autocomplete="off";input.placeholder="ì´ë¦„ìœ¼ë¡œ ê²€ìƒ‰";
  const label=select.getAttribute("aria-label")||
    select.labels?.[0]?.textContent?.trim()||"í•­ëª©";
  input.setAttribute("aria-label",label+" ê²€ìƒ‰");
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
  let shown=false,index=0,selectedSrc="";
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
    const selected=select.selectedOptions?.[0],src=iconFor(selected)||"";
    if(src!==selectedSrc){
      selectedSrc=src;
      selectedIcon.hidden=!src;
      input.classList.toggle("choice-has-icon",Boolean(src));
      if(src)selectedIcon.src=src;else selectedIcon.removeAttribute("src");
    }
    if(!shown){
      input.value=selected?.value?selected.textContent:"";
      input.placeholder=selected?.textContent||"ì´ë¦„ìœ¼ë¡œ ê²€ìƒ‰";
      // Details belong to the original option, not the editable text.
      input.removeAttribute("title");}
    input.disabled=select.disabled;
    // Styling only: existing selected option and actual selectability are authoritative.
    if(select.closest("#env-enchant-panel")){
      const text=selected?.textContent?.trim();
      const selectable=!select.disabled&&Array.from(select.options).some(o=>o.value&&!o.disabled&&o.dataset?.historic!=="true");
      box.dataset.enchantState=!selected?.value&&text==="ë§ˆë²•ë¶€ì—¬ ë¯¸ì‚¬ìš©"&&selectable?"unused":
        !selected?.value&&text==="ë§ˆë²•ë¶€ì—¬ í™•ì¸ í•„ìš”"?"unconfirmed":"";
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
    menu.replaceChildren();
    const q=norm(query);
    const matches=Array.from(select.options).filter(opt=>
      !opt.disabled&&(!q||norm(opt.textContent).includes(q)||(kind!=="race"&&norm(opt.value).includes(q))));
    matches.sort((a,b)=>Number(b.dataset?.choiceDefault==="true")-Number(a.dataset?.choiceDefault==="true"));
    const visible=matches.slice(0,50);
    const selectedIndex=preferSelected?visible.findIndex(opt=>opt.value===select.value):-1;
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
      b.setAttribute("aria-selected",String(opt.value===select.value));
      if(i===index){b.classList.add("choice-active");input.setAttribute("aria-activedescendant",b.id);}
      b.addEventListener("mousedown",e=>e.preventDefault());
      b.addEventListener("click",()=>choose(opt));menu.appendChild(b);
    }
    if(!matches.length||matches.length>visible.length){
      const p=document.createElement("p");p.className="choice-empty";
      p.textContent=!matches.length?"ê²€ìƒ‰ ê²°ê³¼ê°€ ì—†ìŠµë‹ˆë‹¤.":
        matches.length+"ê°œ ì¤‘ 50ê°œ í‘œì‹œ Â· ë” êµ¬ì²´ì ìœ¼ë¡œ ê²€ìƒ‰í•´ ì£¼ì„¸ìš”.";
      menu.appendChild(p);
    }
    positionMenu();
  }
  const open=(query="")=>{
    if(select.disabled)return;
    shown=true;menu.hidden=false;index=0;
    input.setAttribute("aria-expanded","true");draw(query,!query);
  };
  if(!kind)attachChoiceDetails(input,()=>{
    if(shown)return null;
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
  document.addEventListener("click",e=>{if(shown&&!box.contains(e.target))close();});
  select.addEventListener("change",close);
  select.addEventListener("invalid",()=>{
    input.setAttribute("aria-invalid","true");input.focus();
  });
  new MutationObserver(()=>{if(shown)draw(input.value);else sync();}).observe(
    select,{subtree:true,childList:true,attributes:true,attributeFilter:["disabled"]});
  searchChoices.set(select,{sync});sync();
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
const progressStates160={PENDING:"ëŒ€ê¸°",PREPARING:"ì¤€ë¹„ ì¤‘",PREPARED:"ì¤€ë¹„ ì™„ë£Œ",ACTIVE:"ê³„ì‚° ì¤‘",LAUNCHING:"ì‹¤í–‰ í™•ì¸ ì¤‘",PAUSED:"ì¼ì‹œ ì¤‘ì§€",HELD:"í™•ì¸ í•„ìš”",EXCLUDED:"ì œì™¸",UNRESOLVED:"ì›ë³¸ í™•ì¸ í•„ìš”",COMPLETE:"ì™„ë£Œ"};
function executionFacts160(controls,scope="ìš”ì²­"){
  if(!controls||typeof controls!=="object")return [[scope+" ì‹¤í–‰ ì„¤ì •","í™•ì¸ í•„ìš”"]];
  const p=controls.report_options,group=controls.research_profileset_group_size;
  const mode=!p?"SimC ê¸°ë³¸ê°’":p.report_details===false&&p.collect_action_sequence===false?"ê²½ëŸ‰":p.report_details===true&&p.collect_action_sequence===false?"ìƒì„¸":p.report_details===true&&p.collect_action_sequence===true?"ìƒì„¸ + í–‰ë™ ìˆœì„œ":"í™•ì¸ í•„ìš”";
  return [[scope+" íƒìƒ‰ ë°©ì‹",controls.research_cubic24===true?"Cubic64":"ê¸°ì¡´ ì ì‘í˜•"],[scope+" ë³´ê³ ì„œ",mode],[scope+" ë¬¶ìŒ ì‹¤í–‰",Number.isInteger(group)&&group>=2?"ìµœëŒ€ "+group+"ê°œ":"ë¯¸ì‚¬ìš©"],...(Number.isInteger(controls.research_parallel_workers)?[[scope+" CPU ìž‘ì—…ìž(ë…¼ë¦¬ ì½”ì–´ ìˆ˜)",controls.research_parallel_workers+"ê°œ"]]:[])];
}
function progressAvailable160(){return Boolean(progressWorkspace160?.visible);}
function replaceProgressOwner160(owner,id){if(progressWorkspace160?.owner===owner&&progressWorkspace160.id!==id){progressWorkspace160=null;renderProgressWorkspace160();refreshResultNavigation();}}
function focusProgress160(owner,id,controls=null){
  progressWorkspace160={owner,id,visible:true,controls,headline:"ì‹¤í–‰ ì‹œìž‘ í™•ì¸ ì¤‘",active:true};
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
  const facts=exact&&Number.isInteger(native.research_profileset_group_size)?[["í™•ì • íƒìƒ‰ ë°©ì‹",native.research_cubic24===true?"Cubic64":"ê¸°ì¡´ ì ì‘í˜•"],["í™•ì • ë¬¶ìŒ ì‹¤í–‰","ìµœëŒ€ "+native.research_profileset_group_size+"ê°œ"],["í™•ì • ë³´ê³ ì„œ","ê²½ëŸ‰"]]:executionFacts160(controls);
  if(exact&&Number.isInteger(native.research_parallel_workers))facts.push(["í™•ì • CPU ìž‘ì—…ìž(ë…¼ë¦¬ ì½”ì–´ ìˆ˜)",native.research_parallel_workers+"ê°œ"]);
  const rows=known?Object.entries(counts).map(([k,n])=>({label:progressStates160[k],value:n+"ê°œ",state:k})):[];
  // B's plan arrives on an existing status-transition read. Its row states
  // must agree with the current aggregate; otherwise show aggregates only.
  if(owner==="b"&&known&&Array.isArray(plan)&&plan.length&&plan.length===total&&plan.every(r=>Number.isSafeInteger(r.ordinal)&&r.ordinal>0&&Object.hasOwn(progressStates160,r.state))&&new Set(plan.map(r=>r.ordinal)).size===total){
    const byState={};for(const row of plan)byState[row.state]=(byState[row.state]||0)+1;
    if(Object.keys(byState).every(k=>byState[k]===counts[k])&&Object.keys(counts).every(k=>(byState[k]||0)===counts[k])&&(!current||plan.some(r=>r.ordinal===current.ordinal&&r.state===current.state)))
      rows.splice(0,rows.length,...plan.map(r=>({label:"#"+r.ordinal+" Â· "+(r.evidence?.hero_label||"íŠ¹ì„± í›„ë³´"),value:progressStates160[r.state],state:r.state})));
  }
  const terminal=snapshot&&current===null&&!driving&&!stopping;
  const paused=!driving&&!stopping&&Boolean(snapshot?.paused||current?.state==="PAUSED");
  updateProgress160(owner,id,{visible:!terminal||!observed,active:driving||stopping,paused,headline:stopping?"ì¤‘ë‹¨ ìš”ì²­ ì¤‘":error?"ìƒíƒœ í™•ì¸ í•„ìš”":paused?"ì¼ì‹œ ì¤‘ì§€":terminal?"ê³„ì‚° ì¢…ë£Œ":progressStates160[current?.state]||(driving?"ì‹¤í–‰ í™•ì¸ ì¤‘":"ìƒíƒœ í™•ì¸ ì¤‘"),
    overall:known&&eligible>0?done+" / "+eligible:null,position:Number.isInteger(current?.ordinal)?"#"+current.ordinal+(known?" / "+total:" "):null,rows,combination:owner==="a"?current?.combination||null:null,
    count:exact?native.completed_cases:null,limit:exact?native.native_budget:null,actualCubic:exact&&native.research_cubic24===true,facts,evidence:exact&&Number.isInteger(native.research_profileset_group_size)?"í˜„ìž¬ ìž‘ì—…ìžì˜ ë´‰ì¸ëœ ì‹¤í–‰ ë°©ì‹ìž…ë‹ˆë‹¤.":"í™•ì¸ëœ ìš”ì²­ ê¸°ì¤€ì´ë©° ì‹¤ì œ ì‹¤í–‰ ì„¤ì •ê³¼ êµ¬ë¶„í•©ë‹ˆë‹¤.",
    stage:error|| (stopping?"í˜„ìž¬ ì‹¤í–‰ ë‹¨ìœ„ê°€ ì¢…ë£Œë˜ë©´ ì¤‘ë‹¨í•©ë‹ˆë‹¤. ì™„ë£Œëœ ê³„ì‚°ì€ ë³´ì¡´ë©ë‹ˆë‹¤.":owner==="b"?"í™•ì¸ëœ íŠ¹ì„±ë³„ ìƒíƒœë¥¼ í‘œì‹œí•©ë‹ˆë‹¤.":exact?"ê²€ì¦ ì™„ë£Œ í›„ë³´ë§Œ ì§„í–‰ì— ë°˜ì˜í•©ë‹ˆë‹¤.":"í˜„ìž¬ í›„ë³´ì˜ ì™„ë£Œ ê¸°ë¡ì„ í™•ì¸ ì¤‘ìž…ë‹ˆë‹¤."),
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
  const put=(id,v)=>{const e=$(id),t=String(v??"â€”");if(e&&e.textContent!==t)e.textContent=t;};
  const title=m.owner==="a"?"ìž¥ì‹ êµ¬ Â· ìž¥ì‹ ì¡°í•© ìµœì í™”":m.owner==="b"?"íŠ¹ì„± ë¹„êµ":"ì¼ë°˜ ìŠ¤íƒ¯ ìµœì í™”";
  const exact=Number.isSafeInteger(m.count)&&Number.isSafeInteger(m.limit)&&m.limit>0&&m.count>=0&&m.count<=m.limit;
  const value=exact?m.count+" / "+m.limit:"â€”";
  put("lab160-float-title",title+" Â· "+m.headline);put("lab160-float-count",exact?value+" í›„ë³´ ì™„ë£Œ":m.overall||m.headline);
  if(!shown)return;
  put("lab160-title",m.headline);put("lab160-sub",title+(m.position?" Â· í˜„ìž¬ "+m.position:""));put("lab160-count",value);put("lab160-overall",m.overall);put("lab160-overall-label",m.owner==="b"?"ê³„ì‚° ëŒ€ìƒ íŠ¹ì„±":"ê³„ì‚° ëŒ€ìƒ ì¡°í•©");$("lab160-overall-wrap").hidden=m.owner==="ordinary";put("lab160-count-label",m.owner==="ordinary"?"ì™„ë£Œ í›„ë³´":"í˜„ìž¬ ëŒ€ìƒ Â· ì™„ë£Œ í›„ë³´");put("lab160-stage",m.stage||"ì‹¤í–‰ ìƒíƒœë¥¼ í™•ì¸ ì¤‘ìž…ë‹ˆë‹¤.");
  const bar=$("lab160-bar");bar.hidden=!exact;if(exact){bar.setAttribute("aria-valuemax",String(m.limit));bar.setAttribute("aria-valuenow",String(m.count));bar.style.setProperty("--filled",100*m.count/m.limit+"%");bar.style.maskImage=m.limit<=64?`repeating-linear-gradient(to right,#000 0, #000 calc(${100/m.limit}% - min(0.8px, ${20/m.limit}%)), transparent calc(${100/m.limit}% - min(0.8px, ${20/m.limit}%)), transparent ${100/m.limit}%)`:"none";}
  const waves=$("lab160-waves"),showWave=exact&&m.actualCubic===true&&m.limit===64&&[0,24,40,56,64].includes(m.count);waves.hidden=!showWave;
  function replaceKey(root,key,build){if(root.dataset.renderKey===key)return;root.dataset.renderKey=key;root.replaceChildren(...build());}
  if(showWave)replaceKey(waves,String(m.count),()=>[[0,24,"ì´ˆê¸° íƒìƒ‰"],[24,40,"ì˜ì—­ íƒìƒ‰"],[40,56,"ì„¸ë¶€ íƒìƒ‰"],[56,64,"ì •ë°€ ê³„ì‚°"]].map(([a,b,t])=>{const e=designNode("div","lab160-wave");e.dataset.state=m.count>=b?"complete":m.count>=a?"active":"pending";e.append(designNode("strong","",t),document.createTextNode((b-a)+"ê°œ Â· "+(m.count>=b?"ì™„ë£Œ":m.count>=a?"í˜„ìž¬ ë‹¨ê³„":"ëŒ€ê¸°")));return e;}));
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
      const label=effect?.official_name_ko||effect?.name||row.effect||"ê³ ìœ  ìž¥ì‹";
      items.push({id:effect?.material_item_id||row.item_id,label:label+" Â· "+(slotNames[row.slot]||row.slot)});
    }
  }
  if(comboRoot){$("lab160-current-combination").hidden=!items.length;replaceKey(comboRoot,JSON.stringify(items),()=>items.map(item=>{const e=designNode("div","lab160-combination-item");e.append(designEquipmentIcon(item.id),designNode("span","",item.label));return e;}));}
  const facts=m.facts||executionFacts160(m.controls);replaceKey($("lab160-facts"),JSON.stringify(facts),()=>facts.flatMap(([k,v])=>[designNode("dt","",k),designNode("dd","",v)]));put("lab160-evidence",m.evidence||"ê³„ì‚° ìš”ì²­ ê¸°ì¤€ìž…ë‹ˆë‹¤. í™•ì • ì‹¤í–‰ ê¸°ë¡ê³¼ êµ¬ë¶„í•©ë‹ˆë‹¤.");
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
  if(Number(group.value)>0&&mode.value!=="lean")return "ë¬¶ìŒ ì‹¤í–‰ì€ ê²½ëŸ‰ ë³´ê³ ì„œì—ì„œ ì‚¬ìš©í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤. ë³´ê³ ì„œ ë˜ëŠ” íƒìƒ‰ ë°©ì‹ì„ ë³€ê²½í•˜ì„¸ìš”.";
  if(method.value==="cubic24"&&Number(group.value)<24)return "Cubic64ëŠ” ìµœëŒ€ 24ê°œ ì´ìƒì˜ ë¬¶ìŒì´ í•„ìš”í•©ë‹ˆë‹¤.";
  if(method.value==="cubic24"&&workers.value!=="1"&&(!parallelRevisionAvailable()||!parallelSupportedWorkers().includes(Number(workers.value))||Number(workers.value)>(state.parallelCpuCapacity||1)))return "ì„ íƒí•œ CPU ìž‘ì—…ìžë¥¼ í˜„ìž¬ í™˜ê²½ì—ì„œ ì‚¬ìš©í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤. ê°€ìš© ìž‘ì—…ìžë¥¼ ì§ì ‘ ì„ íƒí•˜ì„¸ìš”.";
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
  const coreText=Number.isInteger(physical)&&physical>=1&&physical<=cap?" Â· ê°€ìš© ë¬¼ë¦¬ ì½”ì–´ "+physical+"ê°œ":" Â· ë¬¼ë¦¬ ì½”ì–´ ë¯¸í™•ì¸";
  const recommendation=cubic&&supported?suggestedParallelWorkers(cap,physical):null;
  const capacityNote=$("execution-parallel-capacity");
  capacityNote.textContent=!cubic?"ê°œë³„/ê¸°ì¡´ ì ì‘í˜•: ë‹¨ì¼ ìž‘ì—…ìž ì ìš©"+(workers.value!=="1"?" Â· Cubic64 ì„ íƒê°’ "+workers.value+"ê°œ ìœ ì§€":""):
    "ê°€ìš© ë…¼ë¦¬ ì½”ì–´ "+cap+"ê°œ"+coreText+(supported?"":" Â· ì „ì²´ SimC revision í•„ìš” Â· 1ê°œ(ë‹¨ì¼) ì„ íƒ ê°€ëŠ¥")+
    (recommendation!==null?" Â· ì—¬ìœ  ìš°ì„  ì œì•ˆ "+recommendation+"ê°œ(ì¶”ì •)":"");
  capacityNote.title=recommendation===null?"":"ê°€ìš© ë…¼ë¦¬ ì½”ì–´ë³´ë‹¤ ì ê³ , í™•ì¸ëœ ë¬¼ë¦¬ ì½”ì–´ ì´í•˜ì¸ ì§€ì› ìž‘ì—…ìž ìˆ˜ë¥¼ ì œì•ˆí•©ë‹ˆë‹¤. ë¬¼ë¦¬ ì½”ì–´ ë¯¸í™•ì¸ ì‹œ ë…¼ë¦¬ ì½”ì–´ì˜ ì ˆë°˜ì„ ê¸°ì¤€ìœ¼ë¡œ í•©ë‹ˆë‹¤. ì‹¤ì œ CPU ì‚¬ìš©ë¥ ì´ë‚˜ ìµœë‹¨ ì‹¤í–‰ì‹œê°„ì„ ë³´ìž¥í•˜ì§€ ì•Šìœ¼ë©° ì„ íƒê°’ì€ ìžë™ ë³€ê²½í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
  const problem=executionSettingsConflict191();$("execution-setting-conflict").hidden=!problem;$("execution-setting-conflict-text").textContent=problem;
  $("execution-use-lean").hidden=!(Number($("execution-profileset-size").value)>0&&$("execution-report-mode").value!=="lean");
}
function syncExecutionReviewControls(){
  const mode=$("execution-report-mode"),group=$("execution-profileset-size"),method=$("execution-search-method"),choice=$("execution-method-choice");
  if(!mode||!group||!choice)return;
  const value=method.value+":"+group.value;
  choice.querySelectorAll("option[data-restored]").forEach(o=>o.remove());
  if(!Array.from(choice.options).some(o=>o.value===value)){
    const o=document.createElement("option");o.value=value;o.dataset.restored="true";
    o.textContent=(method.value==="cubic24"?"Cubic64":"ê¸°ì¡´ ì ì‘í˜•")+" Â· ë¬¶ìŒ "+group.value+"ê°œ (ì €ìž¥ê°’)";choice.append(o);
  }
  choice.value=value;
  $("execution-method-note").textContent=method.value==="cubic24"?"64í›„ë³´ Â· 24/16/16/8ê°œì”© í‰ê°€":Number(group.value)>0?"ë…ë¦½ í›„ë³´ë§Œ ë¬¶ì–´ ê³„ì‚°":"ê¸°ì¡´ ì ì‘í˜• íƒìƒ‰";
  syncParallelRevisionAvailability();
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
        Error("ë³‘ë ¬ ì‹¤í–‰ì—ëŠ” ì „ì²´ SimC revision ì •ë³´ê°€ í•„ìš”í•©ë‹ˆë‹¤. CPU ìž‘ì—…ìž(ë…¼ë¦¬ ì½”ì–´ ìˆ˜)ë¥¼ 1ê°œ(ë‹¨ì¼)ë¡œ ë³€ê²½í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤."),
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
      o.value=String(size);o.textContent="ì‚¬ìš© (ìµœëŒ€ "+size+"ê°œ)";o.dataset.restored="true";group.append(o);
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
    throw Error("SimC í”„ë¡œí•„ í…ìŠ¤íŠ¸ëŠ” 1~250,000ìžì—¬ì•¼ í•©ë‹ˆë‹¤.");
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
      if(Object.hasOwn(info,name))throw Error("SimC í”„ë¡œí•„ì— ì¤‘ë³µëœ "+name+" í•­ëª©ì´ ìžˆìŠµë‹ˆë‹¤.");
      info[name]=value;
    }
    if(name==="copy")throw Error("ì—¬ëŸ¬ ìºë¦­í„°/ë³µì œ í”„ë¡œí•„ì€ ê°€ì ¸ì˜¬ ìˆ˜ ì—†ìŠµë‹ˆë‹¤.");
  }
  if(actors.length!==1||!info.spec)
    throw Error("í•œ ìºë¦­í„°ì˜ ì§ì—…Â·ì „ë¬¸í™”ê°€ í•„ìš”í•©ë‹ˆë‹¤.");
  const race=(info.race||"").toLowerCase(),spec=info.spec.toLowerCase();
  if((race&&!/^[a-z_]{2,40}$/.test(race))||
     !/^[a-z_]{2,60}$/.test(spec)||
     (info.talents&&!/^[A-Za-z0-9+/_=-]{10,2048}$/.test(info.talents)))
    throw Error("SimC ì¢…ì¡±Â·ì „ë¬¸í™”Â·íŠ¹ì„± ì½”ë“œ í˜•ì‹ì´ ì˜¬ë°”ë¥´ì§€ ì•ŠìŠµë‹ˆë‹¤.");
  const key=actors[0]+"/"+spec;
  const matched=state.defaults.find(x=>x.class+"/"+x.spec===key);
  if(!matched)throw Error("ì•„ì§ ì§€ì›í•˜ì§€ ì•ŠëŠ” ì „ë¬¸í™”: "+key);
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
  talentPasteStatus193("í”„ë¡œí•„ ì¸ì‹ ì™„ë£Œ Â· ì§ì—…Â·ì „ë¬¸í™”Â·ì¢…ì¡±Â·íŠ¹ì„±ë§Œ ì ìš©"+(parsed.talents?"":" Â· ê¸°ë³¸ íŠ¹ì„± ì‚¬ìš©"));
}

async function applyTalentProfile193(readSource){
  if(talentImportPending193||state.busy||state.running){talentPasteStatus193("ìž‘ì—…ì´ ëë‚œ í›„ í”„ë¡œí•„ì„ ì ìš©í•˜ì„¸ìš”.",true);return;}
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
    if(file.size>250000)throw Error("SimC í”„ë¡œí•„ íŒŒì¼ì€ 250KB ì´í•˜ì—¬ì•¼ í•©ë‹ˆë‹¤.");
    return file.text();
  });
}
function validateTalentProfile193(){
  if(talentImportPending193||looksLikeSimcProfile193($("talents").value))throw Object.assign(Error("íŠ¹ì„± ìž…ë ¥ëž€ì˜ SimC í”„ë¡œí•„ì„ ë¨¼ì € í™•ì¸í•˜ì„¸ìš”."),{localInputCode:"TALENT_PROFILE_UNRESOLVED"});
}
function bindTalentProfile193(){
  const node=$("talents");
  node.addEventListener("input",()=>talentPasteStatus193(""));
  node.addEventListener("paste",e=>{const value=e.clipboardData?.getData("text/plain");if(!value||!looksLikeSimcProfile193(value))return;e.preventDefault();if(talentImportPending193||state.busy||state.running){talentPasteStatus193("í˜„ìž¬ ìž‘ì—…ì´ ëë‚œ ë’¤ ë‹¤ì‹œ ë¶™ì—¬ë„£ìœ¼ì„¸ìš”.",true);return;}node.value=value;void recognizeTalentProfile193();});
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
    const old=option(value,"ì´ì „ ì„¸ì…˜ ìž¥ì‹ êµ¬ #"+value+" Â· ìƒˆ ê³„íšì€ ìž¬ì„ íƒ");
    old.dataset.historic="true";
    node.appendChild(old);
    node.value=value;
    refreshEquipmentSelectionUI();
    return;
  }
  node.value="";
  refreshEquipmentSelectionUI();
}

function showMenuPresentationCoverage(coverage,message="í‘œì‹œ ìžë£Œ í™•ì¸ ì „"){
  const valid=coverage?.schema==="v1042_observed_menu_presentation_v1"&&
    ["icons","names","effects","gear_previews"].every(key=>{
      const row=coverage[key];
      return Number.isSafeInteger(row?.requested)&&row.requested>=0&&
        Number.isSafeInteger(row.available)&&row.available>=0&&row.available<=row.requested;
    });
  if(!valid){
    renderSettingsStatusFacts("season-presentation-status-facts","pending",message,[],
      "ê³„ì‚° í™˜ê²½ê³¼ ë³„ë„ë¡œ ì•„ì´ì½˜Â·í•œêµ­ì–´Â·íš¨ê³¼ ì„¤ëª…ì„ í™•ì¸í•©ë‹ˆë‹¤.");
    if(typeof designSyncMediaDetails==="function")designSyncMediaDetails();
    return false;
  }
  const rows=[["icons","ì•„ì´ì½˜ URL"],["names","í•œêµ­ì–´ ëª…ì¹­"],
    ["effects","í•œêµ­ì–´ íš¨ê³¼ ì„¤ëª…"],["gear_previews","ìž¥ë¹„ ìƒì„¸ ì •ë³´"]];
  const items=rows.map(([key,label])=>{
    const {requested,available}=coverage[key],missing=requested-available;
    return {label,value:requested?available+"/"+requested+" Â· ë³´ë¥˜ "+missing:"í•´ë‹¹ ëª©ë¡ ì—†ìŒ",
      tone:missing?"pending":"ok"};
  });
  const complete=coverage.choice_scope_observed===true&&coverage.icons.requested>0&&
    coverage.media_status==="COMPLETE"&&
    rows.every(([key])=>coverage[key].available===coverage[key].requested);
  const reason=({CREDENTIALS_NOT_CONFIGURED:"ê³µì‹ API ì¸ì¦ì •ë³´ ë¯¸í™•ì¸",
    MEDIA_PROVIDER_UNAVAILABLE:"ê³µì‹ ë¯¸ë””ì–´ ì œê³µì²˜ ì—°ê²° ì‹¤íŒ¨",
    PARTIAL:"ì¼ë¶€ ë¯¸ë””ì–´ ì›ë³¸ ë¯¸í™•ë³´",MEDIA_SOURCE_SIZE_OUT_OF_SCOPE:"ì¡°íšŒ ë²”ìœ„ ì´ˆê³¼"})[coverage.media_provider_status]||"";
  if(!coverage.choice_scope_observed)
    items.push({label:"í‘œì‹œ ëŒ€ìƒ ëª©ë¡",value:"ì¼ë¶€ ì›ë³¸ í™•ì¸ ë³´ë¥˜",tone:"pending"});
  renderSettingsStatusFacts("season-presentation-status-facts",complete?"ok":"pending",
    complete?"í™•ì¸ëœ ì„ íƒ ëª©ë¡ì˜ í‘œì‹œ ìžë£Œ í™•ë³´ ì™„ë£Œ":"ì‚¬ìš©ìžìš© í‘œì‹œ ìžë£Œ ì¼ë¶€ ë³´ë¥˜",
    items,[reason,"ì•„ì´ì½˜ URL í™•ë³´ëŠ” ì‹¤ì œ ë¸Œë¼ìš°ì € ì´ë¯¸ì§€ í‘œì‹œì™€ êµ¬ë¶„í•©ë‹ˆë‹¤. ì „ì²´ ì„ íƒì§€ ê²€ì¦ ë° í’ˆì§ˆ í™•ì¸ì€ ë³„ë„ì´ë©° DPS ê³„ì‚°ì„ ì°¨ë‹¨í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤."].filter(Boolean).join(" Â· "));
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
  showMenuPresentationCoverage(null,"ì‚¬ìš©ìžìš© í‘œì‹œ ìžë£Œ í™•ì¸ ì¤‘â€¦");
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
      showMenuPresentationCoverage(null,"í‘œì‹œ ìžë£Œ ì¡°íšŒ ë³´ë¥˜");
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
    showMenuPresentationCoverage(scopedCoverage,"í‘œì‹œ ìžë£Œ í™•ì¸ ë²”ìœ„ ë¯¸ë³´ê³ ");
    return scopedCoverage;
  }catch{
    if(state.equipmentIconEpoch===epoch){
      state.equipmentIconScope="";
      showMenuPresentationCoverage(null,"í‘œì‹œ ìžë£Œ ì¡°íšŒ ì‹¤íŒ¨ Â· ê¸°ì¡´ ìžë£Œ ìœ ì§€");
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
      ?" Â· êµ¬ë  ë¯¸í™•ì¸ "+unresolved+"ì¢…":"";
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
        "ê¸°ì¡´ ì˜ˆì‚°Â·ëª©ë¡ ìœ ì§€"+coverageNote+" Â· ì‹œì¦Œ ì „ì²´ ëª©ë¡ ì™„ì „ì„± ë¯¸í™•ì¸";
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
    $("season-gear-note").textContent="ê¸°ì¡´ ì˜ˆì‚° ìœ ì§€ Â· ìž¥ì‹ êµ¬ "+added.length+
      "ì¢…, íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ "+specialAdded.length+"ì¢… ì¶”ê°€"+
      coverageNote+" Â· ì‹œì¦Œ ì „ì²´ ëª©ë¡ ì™„ì „ì„± ë¯¸í™•ì¸";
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
        typeof r.name_ko==="string"&&/[ê°€-íž£]/.test(r.name_ko))),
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
    setNotice("ìž¥ë¹„ ëª©ë¡ ì •ë³´ ë³µì‚¬ ì™„ë£Œ Â· ì±„íŒ…ì— ë¶™ì—¬ë„£ì„ ìˆ˜ ìžˆìŠµë‹ˆë‹¤.");
  }catch{
    fallback.value=safe;fallback.hidden=false;fallback.focus();fallback.select();
    setNotice("ìžë™ ë³µì‚¬ê°€ ì°¨ë‹¨ë˜ì—ˆìŠµë‹ˆë‹¤. í‘œì‹œëœ ì •ë³´ë¥¼ ì§ì ‘ ë³µì‚¬í•´ ì£¼ì„¸ìš”.");
  }
}
async function updateVisibleEquipmentChoices(){
  const gear=state.seasonGear,level=Number(field("ilevel"));
  const build=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  const note=$("equipment-refresh-status");
  if(!verifiedInstalledGearScopeMatchesRun(build,level)){
    note.textContent="ë¨¼ì € ê³„ì‚° í™˜ê²½ì„ í™•ì¸í•´ ì£¼ì„¸ìš”. ê¸°ì¡´ ê²°ê³¼ëŠ” ê·¸ëŒ€ë¡œ ìœ ì§€ë©ë‹ˆë‹¤.";
    return;
  }
  if(gear.choiceRefreshInFlight){
    note.textContent="ìž¥ë¹„ ëª©ë¡ì„ í™•ì¸ ì¤‘ìž…ë‹ˆë‹¤. ì™„ë£Œ í›„ ë‹¤ì‹œ ì‹œë„í•´ ì£¼ì„¸ìš”.";
    return;
  }
  note.textContent="ì €ìž¥ëœ ì‹œì¦Œ ìžë£Œë¡œ ìž¥ë¹„ ëª©ë¡ í™•ì¸ ì¤‘ Â· ê¸°ì¡´ ê³„ì‚°ì€ ìœ ì§€";
  const data=await refreshExistingSeasonTrinkets(gear,level,true,true);
  if(state.seasonGear!==gear||Number(field("ilevel"))!==level)return;
  rememberEquipmentUpdate(gear,level,build,data);
  if(!data||data.status!=="SEASON_TRINKET_SOURCE_REFRESHED"){
    note.textContent="ì¼ë¶€ ìž¥ë¹„ ìžë£Œë¥¼ í™•ì¸í•˜ì§€ ëª»í–ˆìŠµë‹ˆë‹¤. ê¸°ì¡´ ëª©ë¡ê³¼ ê²°ê³¼ëŠ” ìœ ì§€ë©ë‹ˆë‹¤."+
      (typeof data?.reason==="string"?" ("+data.reason+")":"");
    return;
  }
  const trinkets=eligibleEquipment("trinket"),specials=eligibleEquipment("special_effect_gear_candidate");
  note.textContent="í˜„ìž¬ ì „ë¬¸í™”: ìž¥ì‹ êµ¬ "+trinkets.length+"ì¢…, íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ "+specials.length+
    "ì¢… Â· ê¸°ì¡´ ì˜ˆì‚° ìœ ì§€ Â· ì¶”ê°€ ê³„ì‚° ì—†ìŒ"+
    (gear.special_source_refresh_pending?" Â· ì¼ë¶€ íŠ¹ìˆ˜íš¨ê³¼ ìžë£Œ í™•ì¸ í•„ìš”":"")+
    " Â· ì „ì²´ ì‹œì¦Œ ëª©ë¡ í™•ì¸ ì „";
}

function installSeasonGearHints(catalog,{preserveSelection=false,deferMedia=false}={}) {
  // Failed/stale Build may revoke authority without erasing user intent.
  // Only retain IDs as historical display values, not as candidate approval.
  const previousBuild=state.seasonGear?.season_build??"";
  const previousLevel=state.seasonGearTargetIlevel;
  const retain=(select,value,label)=>{
    if(!preserveSelection||!value)return;
    const old=option(value,label+" #"+value+" Â· í™˜ê²½ ìž¬í™•ì¸ í•„ìš”");
    old.dataset.historic="true";
    select.appendChild(old);select.value=value;
  };
  // Any exact-SHA gear rebinding revokes the previous numeric source scope.
  state.verifiedExistingBudget=null;
  state.seasonGear=catalog?.status==="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY"
    ? catalog : null;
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
    showMenuPresentationCoverage(null,"ì„ íƒ ëª©ë¡ ì—°ê²° í›„ í‘œì‹œ ìžë£Œ í™•ì¸ ì˜ˆì •");
  }
  const node=$("season-gear-note");
  const current=state.seasonGear?.choices||{};
  const sortedKorean=items=>[...(items||[])].sort((a,b)=>
    (a.name_ko||a.name).localeCompare(b.name_ko||b.name,"ko-KR")||
    a.item_id-b.item_id);
  for(const fieldId of ["trinket1","trinket2"]) {
    const node=$(fieldId),value=node.value;
    node.replaceChildren(option("","ì´ë²ˆ ì‹œì¦Œ ìž¥ì‹ êµ¬ ì„ íƒ"));
    for(const item of sortedKorean(current.trinket))
      node.appendChild(option(item.item_id,(item.name_ko||item.name)));
    retain(node,value,"ê¸°ì¡´ ìž¥ì‹ êµ¬");
  }
  for(const row of $("special-rows").querySelectorAll(".gear-row")) {
    const element=row.querySelector('[data-field="item_id"]'),value=element.value;
    if(preserveSelection&&value){
      row.dataset.optionSourceBuild??=previousBuild;
      row.dataset.optionSourceLevel??=String(
        row.querySelector('[data-field="ilevel"]')?.value||previousLevel||field("ilevel"));
    }
    element.replaceChildren(option("","ì´ë²ˆ ì‹œì¦Œ íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ ì„ íƒ"));
    for(const item of sortedKorean(current.special_effect_gear_candidate))
      element.appendChild(option(item.item_id,(item.name_ko||item.name)));
    retain(element,value,"ê¸°ì¡´ íŠ¹ìˆ˜ìž¥ë¹„");
  }
  refreshSpecialSlots();
  refreshEquipmentSelectionUI();
  if(!state.seasonGear) {
    node.textContent=preserveSelection?
      "ì‹œì¦Œ ì„ íƒ ëª©ë¡ ìž¬í™•ì¸ í•„ìš” Â· ê¸°ì¡´ ìž¥ë¹„ ì„ íƒì€ ë³´ì¡´í•˜ë˜ ìƒˆ ì‹¤í–‰ì— ìŠ¹ì¸í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.":
      "ì‹œì¦Œ ì„ íƒ ëª©ë¡ì´ ì—†ìŠµë‹ˆë‹¤. ìƒˆ ìž¥ì‹ êµ¬Â·íŠ¹ìˆ˜íš¨ê³¼ ì„ íƒì€ ë³´ë¥˜ë©ë‹ˆë‹¤. ê¸°ì¡´ ì„¸ì…˜ ì¡°íšŒëŠ” ê°€ëŠ¥í•©ë‹ˆë‹¤.";
    return;
  }
  const specialCount=(current.special_effect_gear_candidate||[]).length;
  node.textContent=state.seasonGear.source_scope===
    "VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"?
    "ì´ë²ˆ ì„¤ì¹˜ ì›ë³¸ì˜ íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ í›„ë³´ "+specialCount+
    "ì¢… Â· ì‹œì¦Œ ì „ì²´ ëª©ë¡ì˜ ì™„ì „ì„±ì€ ì•„ì§ í™•ì¸ë˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤. "+
    "ì„ íƒí•œ ìž¥ë¹„ì˜ ì‹¤ì œ SimC ì‹¤í–‰ ê°€ëŠ¥ ì—¬ë¶€ëŠ” ë³„ë„ë¡œ ê²€ì¦í•©ë‹ˆë‹¤.":
    "ì°¸ê³ ìš© ì‹œì¦Œ í›„ë³´ ëª©ë¡ Â· ìƒˆ ìµœì í™” ì „ì— ì‹œì¦Œ í™˜ê²½ì„ ê²€ì¦Â·ì„¤ì¹˜í•˜ì„¸ìš”.";
}
// Item.InventoryType determines special equipment slot. Ring and dual
// weapons have equivalent hands, so select the next free valid slot.
function specialAllowedSlots(item,spec=field("spec")) {
  if(!item)return [];
  const form=state.seasonGear?.weapon_forms?.[spec];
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
    if(!id?.value){note.textContent="ìž¥ë¹„ë¥¼ ì„ íƒí•˜ë©´ ë¶€ìœ„ê°€ ìžë™ ì§€ì •ë©ë‹ˆë‹¤.";continue;}
    const item=state.seasonGear?.choices?.special_effect_gear_candidate
      ?.find(x=>x.item_id===Number(id.value));
    if(!item){note.textContent="ì´ì „ ì„¸ì…˜ ìž¥ë¹„ ë˜ëŠ” ì‹œì¦Œ ëª©ë¡ì— ì—†ëŠ” ID Â· ìž¬ì„ íƒ í•„ìš”";continue;}
    const valid=specialAllowedSlots(item);
    if(!equipmentSpecCompatible(item,"special_effect_gear_candidate",field("spec"))||
       !valid.length||ids.has(item.item_id)){
      note.textContent="ì´ ì „ë¬¸í™”ì—ì„œ ìž¥ì°©í•  ìˆ˜ ì—†ê±°ë‚˜ ì¤‘ë³µëœ ìž¥ë¹„ìž…ë‹ˆë‹¤.";continue;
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
    note.textContent=slot.value?"ìžë™ ë¶€ìœ„: "+slotNames[slot.value]+
      (valid.length>1?" (ë™ì¼ ìœ í˜•ì˜ ë‹¤ë¥¸ ìž¥ë¹„ëŠ” ë‚¨ëŠ” ì¹¸ìœ¼ë¡œ ë°°ì •)":""):
      "ì´ ì „ë¬¸í™”ì—ì„œ ìž¥ì°©í•  ìˆ˜ ì—†ê±°ë‚˜ ì¤‘ë³µëœ ìž¥ë¹„ìž…ë‹ˆë‹¤.";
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
  const label="ìž¥ì‹ "+(Number(row.dataset.index||0)+1)+" Â· "+(slotNames[slot]||slot);
  return {code:valid?"USER_CRAFT_ITEM_NOT_IN_SOURCE":"USER_CRAFT_ITEM_ID_INVALID",
    row,slot,itemId:valid?Number(id):null,message:label+"ì˜ ì œìž‘ìž¥ë¹„ ItemID"+(valid?" "+id:"")+
      "ë¥¼ í˜„ìž¬ í›„ë³´ì—ì„œ ì‚¬ìš©í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤. í•´ë‹¹ IDë§Œ ë¹„ìš°ë©´ í˜„ìž¬ ë¶€ìœ„ì˜ ì œìž‘ìž¥ë¹„ë¥¼ ìžë™ ì„ íƒí•©ë‹ˆë‹¤."};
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
  slot.replaceChildren(option("","ì ìš© ë¶€ìœ„ ì„ íƒ"));
  for(const name of statOptions)if(compatible.has(name))
    slot.appendChild(option(name,slotNames[name]));
  if(previousSlot&&compatible.has(previousSlot))slot.value=previousSlot;
  else if(previousSlot&&preserveSelection){
    const prior=option(previousSlot,(slotNames[previousSlot]||previousSlot)+" Â· ìž¬í™•ì¸ í•„ìš”");
    prior.dataset.historic="true";prior.disabled=true;
    slot.appendChild(prior);slot.value=previousSlot;
  }
  slot.disabled=!compatible.size&&!slot.value;
  const options=compatible.get(slot.value)||[];
  kind.replaceChildren(option("",slot.value?"ìž¥ì‹ ì¢…ë¥˜ ì„ íƒ":"ë¶€ìœ„ë¥¼ ë¨¼ì € ì„ íƒí•˜ì„¸ìš”"));
  for(const [token,details] of options){
    // Official name belongs to the exact material, not the SimC token.
    const name=details.official_name_ko||details.name;
    const official=details.official_effect_ko||"";
    const effect=/^ê²½ë§¤ìž¥ì—ì„œ ê±°ëž˜í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤[.!]?\s*$/.test(official.trim())?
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
    const prior=option(previousKind,(details?.name||previousKind)+" Â· í™˜ê²½ ìž¬í™•ì¸ í•„ìš”");
    prior.dataset.historic="true";prior.disabled=true;
    kind.appendChild(prior);kind.value=previousKind;
  }
  kind.disabled=!options.length&&!kind.value;
  const note=row.querySelector(".craft-slot-note");
  note.textContent=!slot.value?(state.seasonGear?.embellishments_source_pending?
    "ì´ë²ˆ ì‹œì¦Œ ìž¥ì‹ ì›ë³¸ í™•ì¸ ë³´ë¥˜ Â· ì¼ë°˜ ìž¥ë¹„ ìµœì í™”ëŠ” ê³„ì† ê°€ëŠ¥":
    "ë¶€ìœ„ë¥¼ ë¨¼ì € ì„ íƒí•˜ë©´ ì ìš© ê°€ëŠ¥í•œ ìž¥ì‹ë§Œ í‘œì‹œë©ë‹ˆë‹¤."):
    !options.length?"í˜„ìž¬ ì „ë¬¸í™”Â·ë¶€ìœ„ì˜ ê²€ì¦ëœ ìž¥ì‹ ì—†ìŒ":
    kind.value&&!options.some(([token])=>token===kind.value)?
    "ì´ì „ ìž¥ì‹ê³¼ í˜„ìž¬ ë¶€ìœ„ê°€ ì¼ì¹˜í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤. ë‹¤ì‹œ ì„ íƒí•˜ì„¸ìš”.":
    "ì„ íƒ ë¶€ìœ„ì— ì ìš© ê°€ëŠ¥í•œ ìž¥ì‹ "+options.length+"ì¢…";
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
    "ì¼ë°˜ ìž¥ë¹„Â·ë¬´ê¸°Â·í‹°ì–´ 4ì„¸íŠ¸ëŠ” ìžë™ êµ¬ì„±í•©ë‹ˆë‹¤.":
    "ì„ íƒí•œ ëª©í‘œ ë ˆë²¨ì˜ ëŒ€í‘œ ìž¥ë¹„ë¥¼ ìžë™ êµ¬ì„±í•©ë‹ˆë‹¤. ì‹¤ì œ ê²°ê³¼ëŠ” SimCì—ì„œ í™•ì¸í•©ë‹ˆë‹¤.";
}

function showCharacterDefaultHint() {
  const item=state.defaults.find(d=>d.class+"/"+d.spec===field("spec"));
  const allowed=Array.isArray(state.allowedRacesBySpec[item?.class+"/"+item?.spec]);
  $("race-default-note").textContent=!item?"ì „ë¬¸í™” ì„ íƒ í›„ ì¢…ì¡±ì„ ì§€ì •í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤.":
    allowed?"":"ì„ íƒí•œ ì¢…ì¡±ì€ ê³„ì‚° ì‹œìž‘ ì‹œ í™•ì¸í•©ë‹ˆë‹¤.";
  $("talents-default-note").textContent=
    "íŠ¹ì„± ì½”ë“œ ë˜ëŠ” SimC í”„ë¡œí•„ ë¶™ì—¬ë„£ê¸° Â· ë¹„ìš°ë©´ ê¸°ë³¸ íŠ¹ì„± ì‚¬ìš©";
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
    const prior=option(value,(/[ê°€-íž£]/.test(value)?value+" Â· ":"")+"ì´ì „ ì¢…ì¡± í™•ì¸ í•„ìš”");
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
  const forms=state.seasonGear?.weapon_forms;
  const sameForm=Boolean(preserveScenario&&priorSpec&&forms?.[priorSpec]&&
    forms[priorSpec]===forms[nextSpec]);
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
    setTrinketSelection("trinket1",item.trinket_ids[0]);
    setTrinketSelection("trinket2",item.trinket_ids[1]);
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
    setCombatExecutionControls(null,20);
    setExecutionReviewControls({report_options:{report_details:false,collect_action_sequence:false},
      research_profileset_group_size:64,research_cubic24:true});
    if($("joint-flask-auto"))$("joint-flask-auto").checked=true;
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
      pendingTrinkets?"ìž¥ì‹ êµ¬ "+pendingTrinkets+"ê°œ ìž¬ì„ íƒ í•„ìš”":"",
      pendingSpecial?"íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ "+pendingSpecial+"ê°œ ìž¬í™•ì¸ í•„ìš”":"",
      weaponReset?"ë³€ê²½ëœ ë¬´ê¸° ê°•í™”Â·ê¸°ë¦„ ìž¬ì„ íƒ í•„ìš”":""
    ].filter(Boolean);
    if(requiredActions.length)setNotice(requiredActions.join(" Â· "));
    else if($('notice')?.textContent.startsWith("ì „ë¬¸í™” ë³€ê²½ Â·")&&!$('notice').classList.contains("error"))setNotice("");
  }
  return defaultOilChosen;
}

/* v363: default-on is USER INTENT, not an assertion of validated O.
   Only source-verified, full-hand physical IDs can fulfill that intent. */
let oilUseIntent=true;
function oilNeedsOffhand() {
  const form=state.seasonGear?.weapon_forms?.[field("spec")];
  return form==="dual_one_hand"||form==="dual_two_hand";
}
function fullVerifiedOilMatch(item) {
  const form=state.seasonGear?.weapon_forms?.[field("spec")];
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
  $("optimizer-oil-toggle-status").textContent=!oilUseIntent?"ë¯¸ì‚¬ìš©":
    verified?(oilNeedsOffhand()?"ì–‘ìª½ ë¬´ê¸° ì ìš©":"ì£¼ë¬´ê¸° ì ìš©"):
      "ê¸°ë¦„ ê²€ì¦Â·ì„ íƒ í•„ìš”";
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
      setNotice("ë¬´ê¸° ê¸°ë¦„ì„ ë¯¸ì‚¬ìš©(O=0)ìœ¼ë¡œ ë³€ê²½í–ˆìŠµë‹ˆë‹¤. ì´ì „ì— ì—°ê²°ëœ ê¸°ë¦„ ì„¤ì¹˜ë³¸ì€ ì‹¤í–‰ ê·¼ê±°ê°€ ì•„ë‹™ë‹ˆë‹¤. í˜„ìž¬ F/Jì˜ O=0 êµ¬ì„± ê²€ì¦Â·ì¤€ë¹„ê°€ í•„ìš”í•©ë‹ˆë‹¤.");
    }else if(state.seasonGear?.source_scope===
        "VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES" &&
        !state.verifiedBaseFlaskInstalls.some(x=>
          x.installed_manifest_sha256===state.seasonGear.installed_manifest_sha256)){
      // A previously installed positive-O source must not be reused as O=0
      // merely because its loadout is not present in the current read list.
      state.seasonGearTargetIlevel=null;
      setNotice("ë¬´ê¸° ê¸°ë¦„ì„ ë¯¸ì‚¬ìš©(O=0)ìœ¼ë¡œ ë³€ê²½í–ˆìŠµë‹ˆë‹¤. í˜„ìž¬ ìž¥ë¹„ êµ¬ì„±ì— ë§žëŠ” ê¸°ë¦„ ë¯¸ì‚¬ìš© ì˜ˆì‚° ê·¼ê±°ê°€ ì—†ì–´ ì‹œì¦Œ í™˜ê²½ì„ ë‹¤ì‹œ ê²€ì¦í•´ì•¼ í•©ë‹ˆë‹¤.");
    }else{
      setNotice("ë¬´ê¸° ê¸°ë¦„ ë¯¸ì‚¬ìš©(O=0) Â· ê¸°ë¦„ ê³ ì • ìŠ¤íƒ¯ì„ ì¶”ê°€í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.");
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
      "ê¸°ë¦„ ì‚¬ìš© ê¸°ë³¸ê°’ì€ ì¼œì ¸ ìžˆìŠµë‹ˆë‹¤. ê²€ì¦ëœ ì¡°í•©ì´ ì—¬ëŸ¬ ê°œë¼ ì§ì ‘ ê³ ë¥´ì„¸ìš”.":
      "ê¸°ë¦„ ì‚¬ìš© ê¸°ë³¸ê°’ì€ ì¼œì ¸ ìžˆì§€ë§Œ ê²€ì¦ëœ ì¡°í•©ì´ ì—†ìŠµë‹ˆë‹¤. ì‹œì¦Œ í™˜ê²½ ê²€ì¦ ë˜ëŠ” ê¸°ë¦„ ë¯¸ì‚¬ìš©ì„ ì„ íƒí•˜ì„¸ìš”.");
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
  const form=state.seasonGear?.weapon_forms?.[key];
  const supportsOff=form==="dual_one_hand"||form==="dual_two_hand";
  $("oil_off").disabled=!supportsOff;
  if(!supportsOff)$("oil_off").checked=false;
  $("oil_off").title=supportsOff?"ë‘ ë¬´ê¸°ì— ê¸°ë¦„ ì ìš© ê°€ëŠ¥":"ì´ ì „ë¬¸í™”ì˜ ë³´ì¡°ë¬´ê¸°ì—ëŠ” ê¸°ë¦„ì„ ì‚¬ìš©í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤.";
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
  const label=name==="food"?"ìŒì‹":"ë¬¼ì•½";
  const preparation=state.optionalPreparationMenu;
  if(chosen!=="source_default"&&preparation?.[name]?.includes(chosen)&&
     !approved?.[name]?.includes(chosen))
    return "ì‹œì¦Œ ì›ë³¸ ì„ íƒ Â· ê³„ì‚° ì „ì— í˜„ìž¬ ì‹¤í–‰ í™˜ê²½ì—ì„œ í™•ì¸í•©ë‹ˆë‹¤.";
  if(approved?.schema!=="v113_current_season_optional_consumables_v1" ||
     approved.source_default_simc_token!=="disabled" ||
     !Array.isArray(approved[name]) ||
     !approved[name].includes("source_default"))
    return "ì´ë²ˆ ì‹œì¦Œ "+label+" ì •ë³´ë¥¼ ì•„ì§ ê°€ì ¸ì˜¤ì§€ ëª»í–ˆìŠµë‹ˆë‹¤. "+label+" íš¨ê³¼ ì—†ì´ ê³„ì‚°í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤.";
  const selected=$(name).selectedOptions?.[0];
  if(chosen==="source_default"&&state.optionalAuto?.[name])
    return "ê¸°ë³¸ ì‚¬ìš© ì„¤ì • Â· ì´ë²ˆ ì‹œì¦Œ ì „ë¬¸í™” ê¸°ë³¸ "+label+"ì´ ê²€ì¦ëœ ëª©ë¡ì— ì—†ì–´ íš¨ê³¼ ì—†ì´ ê³„ì‚°í•©ë‹ˆë‹¤.";
  if(chosen==="source_default")
    return approved[name].length>1?
      label+"ì„ ì‚¬ìš©í•˜ì§€ ì•Šê³  ê³„ì‚°í•©ë‹ˆë‹¤.":
      "ì´ë²ˆ ì‹œì¦Œ "+label+" ì„ íƒì„ ì¤€ë¹„í•˜ì§€ ëª»í–ˆìŠµë‹ˆë‹¤. "+label+" íš¨ê³¼ ì—†ì´ ê³„ì‚°í•©ë‹ˆë‹¤.";
  if(selected?.dataset?.historic==="true" ||
     !approved[name].includes(chosen))
    return "í˜„ìž¬ ì„¤ì¹˜ë³¸ì—ì„œ ê²€ì¦ë˜ì§€ ì•Šì€ ê¸°ì¡´ "+label+" ì„ íƒìž…ë‹ˆë‹¤. í™˜ê²½ì„ ìž¬í™•ì¸í•˜ê±°ë‚˜ ë‹¤ë¥¸ ì„ íƒ(ë¯¸ì‚¬ìš© í¬í•¨)ì„ ì§€ì •í•´ ì£¼ì„¸ìš”.";
  if(state.seasonOptionCatalogScope&&
     Number(field("ilevel"))!==state.seasonOptionCatalogScope.level)
    return "ì„ íƒ ìœ ì§€ Â· ëª©í‘œ ì•„ì´í…œë ˆë²¨ì˜ ì‹¤í–‰ êµ¬ì„±ì€ ê³„ì‚° ì „ì— í™•ì¸í•©ë‹ˆë‹¤.";
  // A future signed registration must be checked by the server's original
  // v218/v212 profile owner; rendering cannot authorize the SimC token.
  return "ì„ íƒí•œ "+label+"ìœ¼ë¡œ ê³„ì‚°í•©ë‹ˆë‹¤. SimulationCraftì—ì„œ ì§€ì›í•˜ì§€ ì•Šìœ¼ë©´ ì‹¤í–‰ ì‹œ ì•ˆë‚´í•©ë‹ˆë‹¤.";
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
      opt.textContent=opt.textContent.replace(/ Â· ê¸°ë³¸ê°’$/,"")+(isDefault?" Â· ê¸°ë³¸ê°’":"");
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
  toggle.title=toggle.disabled?"ì„ íƒ ê°€ëŠ¥í•œ ì‹œì¦Œ ì¦ê°• ë£¬ ë¯¸í™•ì¸":"";
  const holder=$("augmentation-choice-field");
  // Do not choose arbitrarily between distinct verified rune effects.
  holder.hidden=choices.length<=1;
  $("augmentation-toggle-status").textContent=toggle.checked?
    (node.selectedOptions?.[0]?.textContent||"ì¦ê°• ë£¬ ì„ íƒ ìœ ì§€"):
    "";
}
function refreshDefaultConsumableSummaries({applyAuto=true}={}){
  if(applyAuto)applyOptionalAutoDefaults();
  syncAugmentationToggle();
  const fid=field("season-selected-flask-id");
  const fOption=[...$("season-verified-flask").options].find(o=>o.value===fid);
  $("env-flask-summary").textContent=fid?
    (fOption?.textContent||"ì˜ì•½ #"+fid+" Â· ê²€ì¦ í•„ìš”"):
    ([...$("season-verified-flask").options].find(o=>o.value==="")?.textContent||"ì‹œì¦Œ ê¸°ë³¸ê°’");
  const potion=$("potion"),chosen=field("potion");
  $("env-potion-summary").textContent=!chosen||chosen==="source_default"?
    "ë¯¸ì‚¬ìš©":potion.selectedOptions?.[0]?.textContent||chosen;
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
    budgetSelector.replaceChildren(option("","ê¸°ì¡´ ê³„ì‚° í™˜ê²½ ì„ íƒ"));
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
        "ì˜ì•½ #"+first.flask_item_id;
      const label=flaskName+" Â· ì˜ì•½ +"+first.F+" Â· ë³´ì„ +"+first.J+
        " ("+first.socket_total+"ê°œ) Â· ê¸°ë¦„ ë¯¸ì‚¬ìš©";
      const groupNode=document.createElement("optgroup");
      groupNode.label="êµ¬ì„± "+(i+1)+" Â· "+label;
      variants.forEach((item,j)=>{
        const rev=typeof item.simc_revision==="string"?item.simc_revision.slice(0,7):"";
        const active=item.installed_manifest_sha256===activeSha;
        const savedLabel=(active?"í˜„ìž¬ ì—°ê²° Â· ":"")+"êµ¬ì„± "+(i+1)+
          " Â· "+flaskName+" Â· ì˜ì•½ +"+item.F+" Â· ë³´ì„ +"+item.J+
          " Â· ì €ìž¥ë³¸ "+(j+1)+(rev?" Â· SimC "+rev:"");
        const candidate=option(item.installed_manifest_sha256,savedLabel);
        candidate.title=label+" Â· ì˜ì•½ #"+item.flask_item_id+
          " (í’ˆì§ˆ "+item.flask_quality+") Â· ë³´ì„ "+
          item.ordinary_gem_item_ids.map(id=>"#"+id).join("/")+
          (item.simc_revision?" Â· ì›ë³¸ SimC "+item.simc_revision:"")+
          " Â· ì„¤ì¹˜ ì‹ë³„ìž "+item.installed_manifest_sha256;
        groupNode.appendChild(candidate);
      });
      budgetSelector.appendChild(groupNode);
    });
    const offered=Array.from(budgetSelector.options).some(opt=>
      opt.value===previous&&!opt.disabled);
    if(preserveRequestIntent&&previous&&!offered){
      const pending=option(previous,"ìš”ì²­í•œ ì„¤ì¹˜ë³¸ Â· ëª©ë¡ ìž¬í™•ì¸ í•„ìš”");
      pending.disabled=true;budgetSelector.appendChild(pending);
    }
    budgetSelector.value=offered||preserveRequestIntent?previous:"";
    group.hidden=rows.length<2;
    const status=document.getElementById("season-verified-budget-status");
    const detail=document.getElementById("season-verified-budget-diagnostic-detail");
    if(detail){detail.hidden=true;detail.open=false;}
    if(status)status.textContent=rows.length>1?
      "ì‚¬ìš©ìž êµ¬ì„± "+groups.length+"ì¢… Â· ì €ìž¥ë³¸ "+rows.length+
      "ê°œ. ê°™ì€ êµ¬ì„±ì˜ ì €ìž¥ë³¸ë„ ì‹¤í–‰ ì¡°ê±´ì€ ë‹¤ë¥¼ ìˆ˜ ìžˆìŠµë‹ˆë‹¤. "+
      "ì„ íƒí•œ ì €ìž¥ë³¸ë§Œ ë‹¤ì‹œ í™•ì¸í•˜ë©° ê¸°ì¡´ ë°ì´í„°ëŠ” ì‚­ì œí•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.":
      rows.length===1?"ê²€ì¦ëœ í™˜ê²½ 1ê±´ Â· ì •í™•í•œ ì›ë³¸ í™•ì¸ í›„ ì ìš©":
      "ì¼ì¹˜í•˜ëŠ” ê²€ì¦ í™˜ê²½ì´ ì—†ìŠµë‹ˆë‹¤. í˜„ìž¬ ì‹œì¦ŒÂ·ì„¤ì¹˜ë³¸ì„ í™•ì¸í•˜ì„¸ìš”.";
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
  const blank=option("",baseInstalled?"í˜„ìž¬ í™˜ê²½ ê¸°ì¤€ ì˜ì•½":"ì˜ì•½ ì„ íƒ");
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
    const opt=option(id,name+(counts.get(name)>1?" Â· í’ˆì§ˆ "+quality:""));
    opt.dataset.choiceBaseName=name;opt.dataset.choiceQuality=String(quality);
    opt.dataset.choiceDetail=effect;opt.dataset.choiceItemId=String(id);
    selector.appendChild(opt);
  }
  if(selectedId&&!choices.has(Number(selectedId))){
    const unavailable=option(selectedId,"í˜„ìž¬ ì˜ì•½ (ëª©ë¡ í™•ì¸ í•„ìš”)");
    unavailable.disabled=true;selector.appendChild(unavailable);
  }
  selector.value=selectedId;
  refreshDefaultConsumableSummaries();
  $("season-verified-flask-status").textContent=choices.size?
    "ì˜ì•½ì„ ì„ íƒí•˜ì„¸ìš”. í•„ìš”í•œ ì¤€ë¹„ëŠ” ê³„ì‚°ì„ ì‹œìž‘í•  ë•Œ ì§„í–‰í•©ë‹ˆë‹¤.":
    "ì´ë²ˆ ì‹œì¦Œ ì˜ì•½ ëª©ë¡ì„ ì•„ì§ ê°€ì ¸ì˜¤ì§€ ëª»í–ˆìŠµë‹ˆë‹¤.";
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
    setNotice("ì¤‘ë³µ F/J ì›ë³¸ ì°¨ì´ ì§„ë‹¨ ë³µì‚¬ ì™„ë£Œ Â· SHAÂ·ê°œì¸ ê²½ë¡œÂ·í‚¤ ì œì™¸");
  }catch{
    setNotice("ë¸Œë¼ìš°ì €ì—ì„œ ì§„ë‹¨ ë³µì‚¬ê°€ ì°¨ë‹¨ëìŠµë‹ˆë‹¤. ë¹„êµ í•­ëª©ì„ ìº¡ì²˜í•´ ì£¼ì„¸ìš”.",true,"inline");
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
    throw Error("ì„ íƒí•œ ì˜ì•½ì˜ ì‹œì¦Œ ë°ì´í„°ê°€ ì„œë¡œ ë‹¤ë¦…ë‹ˆë‹¤. ë‚´ë¶€ ì •í•©ì„± í™•ì¸ì´ í•„ìš”í•©ë‹ˆë‹¤.");
  }
  // A selected oil already has a verified physical menu choice. Resolve
  // the explicit flask against its exact variants, not the O=0 list.
  if(oilUseIntent && field("optimizer-oil-loadout") &&
     selectedFullVerifiedOil()) {
    await bindUniqueInstalledOilVariant();
    return;
  }
  if(valueInt("season-target-socket-count")!==4||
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
    !oilUseIntent && sockets===4 &&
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
      "í˜„ìž¬ ì˜ì•½ì— ë§žëŠ” í™˜ê²½ì„ ìžë™ ì—°ê²°í•˜ì§€ ëª»í–ˆìŠµë‹ˆë‹¤. ê³„ì‚° ì‹œìž‘ ì‹œ ì„ íƒ ì¡°ê±´ì„ ë‹¤ì‹œ í™•ì¸í•©ë‹ˆë‹¤.";
    return;
  }
  const sha=chosen.installed_manifest_sha256;
  if(verifiedInstalledGearScopeMatchesRun(build,level) &&
     state.seasonGear.installed_manifest_sha256===sha) {
    setNotice("ì„ íƒí•œ ì˜ì•½ì€ í˜„ìž¬ ê²€ì¦ ì„¤ì¹˜ë³¸ê³¼ ì¼ì¹˜í•©ë‹ˆë‹¤. ë°”ë¡œ ìµœì í™”ë¥¼ ê³„íší•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤.");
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
      "ì¡°íšŒ ì¤‘ ì˜ì•½Â·ë³´ì„Â·ê¸°ë¦„ ë˜ëŠ” ì‹œì¦Œ ì¡°ê±´ì´ ë³€ê²½ë˜ì—ˆìŠµë‹ˆë‹¤. í˜„ìž¬ êµ¬ì„±ì„ ë‹¤ì‹œ ì„ íƒÂ·ê²€ì¦í•˜ì„¸ìš”.";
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
      "ì¡°íšŒ ì¤‘ ì˜ì•½Â·ë³´ì„Â·ê¸°ë¦„ ë˜ëŠ” ì‹œì¦Œ ì¡°ê±´ì´ ë³€ê²½ë˜ì—ˆìŠµë‹ˆë‹¤. í˜„ìž¬ êµ¬ì„±ì„ ë‹¤ì‹œ í™•ì¸í•˜ì„¸ìš”.";
    return;
  }
  updateBudgetPreview();
  $("season-verified-flask-status").textContent=
    "ì •í™•í•œ ì˜ì•½Â·ê¸°ë³¸ 4ë³´ì„ ì„¤ì¹˜ë³¸ìœ¼ë¡œ ì—°ê²°í–ˆìŠµë‹ˆë‹¤. ìž¥ì‹ êµ¬ ì„ íƒì„ í™•ì¸í•œ ë’¤ "+
    "ìƒˆ ìµœì í™”ë¥¼ ê³„íší•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤. G/F ìž¬ì¸¡ì •ì€ í•˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤.";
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
    node.replaceChildren(option("","ê¸°ë¦„ ì„ íƒ"));
    if(hand==="main")node.appendChild(option("off",
      field("class-choice")==="shaman"?
        (field("spec")==="shaman/enhancement"?
          "ì§ì—… ë¬´ê¸° ê°•í™” Â· ì§ˆí’/ë¶ˆê½ƒì˜ ë¬´ê¸° (íŠ¹ì„±Â·APL)":
          "ì§ì—… ë¬´ê¸° ê°•í™” Â· ë¶ˆê½ƒì˜ ë¬´ê¸° (íŠ¹ì„±Â·APL)"):"ë¯¸ì‚¬ìš©"));
    const counts=new Map();
    for(const row of choices.values())counts.set(row.name,(counts.get(row.name)||0)+1);
    for(const [itemId,row] of [...choices].sort((a,b)=>a[1].name.localeCompare(b[1].name,"ko-KR")||a[0]-b[0])){
      // Distinct physical ranks are not collapsed by their translated name.
      const label=row.name+(counts.get(row.name)>1&&Number.isSafeInteger(row.quality)?
        " Â· í’ˆì§ˆ "+row.quality:"");
      const opt=option(itemId,label);
      opt.dataset.choiceBaseName=row.name;opt.dataset.choiceQuality=String(row.quality??"");
      opt.dataset.choiceDetail=row.effect;opt.dataset.choiceItemId=String(itemId);
      node.appendChild(opt);
    }
    if(prior&&!choices.has(Number(prior))){
      const pending=option(prior,"í˜„ìž¬ ì„ íƒ (ëª©ë¡ í™•ì¸ í•„ìš”)");
      pending.disabled=true;node.appendChild(pending);
    }
    node.value=hand==="main"&&!oilUseIntent?"off":prior;
    // The main selector also owns the explicit no-oil choice, even before
    // any physical oil IDs become available.
    node.disabled=hand==="off"&&(!oilUseIntent||!applicable||(!choices.size&&!prior));
    if(applicable)visibleCount+=choices.size;
  }
  status.textContent=!oilUseIntent?
    (field("class-choice")==="shaman"?"ê¸°ë¦„ ë¯¸ì‚¬ìš© Â· ì§ì—… ê°•í™”ëŠ” íŠ¹ì„±ê³¼ ê¸°ë³¸ APLì— ë”°ë¦…ë‹ˆë‹¤.":"ê¸°ë¦„ ë¯¸ì‚¬ìš©"):
    visibleCount?"í•„ìš”í•œ í™•ì¸ì€ ê³„ì‚° ì‹œìž‘ ì‹œ ì§„í–‰í•©ë‹ˆë‹¤.":
    "ì‹œì¦Œ í™˜ê²½ ì¤€ë¹„ í›„ ì„ íƒ";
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
  setNotice("ì„ íƒí•œ ê¸°ë¦„ì€ ê³„ì‚° ì‹œìž‘ ì‹œ ì ìš© ì¡°ê±´ì„ í™•ì¸í•©ë‹ˆë‹¤.");
}
function renderInstalledOilLoadouts(data,{preserveRequestIntent=false}={}) {
  state.oilCatalog=data;
  const selector=$("optimizer-oil-loadout");
  selector.replaceChildren(option("","ê¸°ë¦„ ì‚¬ìš© ì•ˆ í•¨ (O=0)"));
  const form=state.seasonGear?.weapon_forms?.[field("spec")];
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
        item.display_name+" Â· ì„¤ì¹˜ í™•ì¸"));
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
    "ì´ PCì— ë´‰ì¸ëœ "+count+"ê°œ ê¸°ë¦„ ì¡°í•© Â· ì €ìž¥ëœ ê²Œìž„ ë¹Œë“œ "+
    data.game_build+" / ilvl "+data.target_ilevel+
    " Â· ì‹¤ì œ ì‹œì¦ŒÂ·ë¬´ê¸° ì ìš©ì€ ì‹¤í–‰ ë•Œ ìž¬ê²€ì¦":
    "í˜„ìž¬ ì¡°ê±´ì— ê²€ì¦ëœ ê¸°ë¦„ ì¡°í•©ì´ ì—†ìŠµë‹ˆë‹¤. ì•„ëž˜ì—ì„œ ì´ë¦„ìœ¼ë¡œ ê²€ì¦í•  ê¸°ë¦„ì„ ì„ íƒí•˜ê±°ë‚˜ "+
    "ë¬´ê¸° ê¸°ë¦„ì„ â€˜ë¯¸ì‚¬ìš©â€™ìœ¼ë¡œ ë³€ê²½í•˜ì„¸ìš”.";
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
      setNotice("ê²€ì¦ ì˜ì•½Â·ê¸°ë¦„ ì¡°íšŒ ì¤‘ ì‹œì¦Œ/ilvlì´ ë‹¤ì‹œ ë³€ê²½ë˜ì—ˆìŠµë‹ˆë‹¤. í˜„ìž¬ ì¡°ê±´ì—ì„œ ëª©ë¡ì„ ìƒˆë¡œ ì¡°íšŒí•˜ì„¸ìš”.");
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
      setNotice("í˜„ìž¬ ê¸°ë¦„ ì„ íƒê³¼ ê²€ì¦ ëª©ë¡ì´ ì¼ì¹˜í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤. ë‹¤ì‹œ ì„ íƒí•˜ì„¸ìš”.");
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
    setNotice("ì„ íƒ ê¸°ë¦„ì˜ F/JÂ·ë³´ì„ ì¡°í•©ì´ ë‘˜ ì´ìƒì´ê±°ë‚˜ í˜„ìž¬ ì¡°ê±´ê³¼ ë‹¤ë¦…ë‹ˆë‹¤. "+
      "â€˜ì„ íƒ í™˜ê²½ ê²€ì¦Â·ì¤€ë¹„â€™ì—ì„œ ì •í™•í•œ êµ¬ì„±ì„ ê²€ì¦í•œ í›„ ì‹¤í–‰í•˜ì„¸ìš”.");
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
    setNotice("ì„¤ì¹˜ ìž¥ë¹„ ì¡°íšŒ ì¤‘ ê¸°ë¦„Â·F/JÂ·ë³´ì„ ë˜ëŠ” ì‹œì¦Œ ì„ íƒì´ ë³€ê²½ë˜ì—ˆìŠµë‹ˆë‹¤. "+
      "í˜„ìž¬ ì¡°ê±´ìœ¼ë¡œ ë‹¤ì‹œ ê²€ì¦í•˜ì„¸ìš”.");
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
    setNotice("ì„¤ì¹˜ ì„ íƒ ëª©ë¡ ì¡°íšŒ ì¤‘ í™˜ê²½ ì¡°ê±´ì´ ë³€ê²½ë˜ì—ˆìŠµë‹ˆë‹¤. í˜„ìž¬ ì¡°ê±´ìœ¼ë¡œ ë‹¤ì‹œ í™•ì¸í•˜ì„¸ìš”.");
    return false;
  }
  syncOilUseToggle();
  updateBudgetPreview();
  setNotice("í˜„ìž¬ ì„ íƒê³¼ ì¼ì¹˜í•˜ëŠ” ê²€ì¦ ì„¤ì¹˜ë³¸ìœ¼ë¡œ ìž¥ë¹„ ëª©ë¡ì„ ì—°ê²°í–ˆìŠµë‹ˆë‹¤. "+
    "ì¶”ê°€ G/F NativeëŠ” ì‹¤í–‰í•˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤.");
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
      (!v.socket_profile_spec||v.socket_profile_spec===selectedSpec) &&
      v.flask_item_id===flask && (v.reference_G_track===exactTrack||activeManualFury) &&
      Number.isSafeInteger(v.socket_total)&&v.socket_total>=4&&v.socket_total<=64 &&
      (v.special_gem_id===null ||
       Number.isSafeInteger(v.special_gem_id)&&v.special_gem_id>0&&v.socket_total>=5) &&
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
// User chooses a physical gem, never an installation, revision or budget.
function renderVerifiedGemChoices(){
  if(typeof document!=="object"||typeof document.getElementById!=="function")return;
  const selector=document.getElementById("season-verified-special-gem");
  if(!selector||typeof selector.replaceChildren!=="function")return;
  const special=field("season-existing-special-gem-id");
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
  selector.replaceChildren(option("none","íŠ¹ìˆ˜ë³´ì„ ë¯¸ì‚¬ìš©"));
  for(const [id,row] of [...names].sort((a,b)=>a[1].name.localeCompare(b[1].name,"ko-KR")||a[0]-b[0])){
    const opt=option("gem:"+id,row.name);
    opt.dataset.choiceBaseName=row.name;
    opt.dataset.choiceDetail=row.effect;opt.dataset.choiceFallbackDetail=row.fallback||"";
    if(row.fallback)opt.dataset.choiceFallbackSource="simc_gem_source";
    opt.dataset.choiceItemId=String(id);
    selector.appendChild(opt);
  }
  if(special&&!names.has(Number(special))){
    const prior=option("gem:"+special,"í˜„ìž¬ ì„ íƒ (ëª©ë¡ í™•ì¸ í•„ìš”)");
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
    throw Error("ì„ íƒí•œ ê²€ì¦ ì„¤ì¹˜ë³¸ì´ í˜„ìž¬ êµ¬ì„±ê³¼ ì¼ì¹˜í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤. ë‹¤ì‹œ ì„ íƒí•˜ì„¸ìš”.");
  }
  if(!rows.length)return false;
  const equivalent=rows.length>1&&rows[0].automatic_reuse_group&&
    rows.every(v=>v.automatic_reuse_group===rows[0].automatic_reuse_group);
  const chosen=requestedSha!==null?explicit[0]:rows.length===1?rows[0]:
    equivalent?active||rows.find(v=>v.installed_manifest_sha256===rows[0].automatic_reuse_group):null;
  if(!chosen){
    state.seasonGearTargetIlevel=null;
    throw Error("ê°™ì€ ë³´ì„ êµ¬ì„±ì˜ í™˜ê²½ ë°ì´í„°ê°€ ì—¬ëŸ¬ ê°œìž…ë‹ˆë‹¤. ë‚´ë¶€ ì •í•©ì„± í™•ì¸ì´ í•„ìš”í•©ë‹ˆë‹¤. ìƒˆ ê³„ì‚°ì€ ì‹œìž‘í•˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤.");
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
  if(!bound)throw Error("ë³´ì„ êµ¬ì„± ì¡°íšŒ ì¤‘ ì„ íƒ ì¡°ê±´ì´ ë³€ê²½ë˜ì—ˆìŠµë‹ˆë‹¤. ë‹¤ì‹œ ì„ íƒí•˜ì„¸ìš”.");
  return true;
}
// Existing ordinary-budget selector cannot own expanded gem layouts.
async function rebindSelectedGemLayout(){
  $("season-verified-budget").value="";
  state.verifiedExistingBudget=null;
  if(await reuseVerifiedGemVariant())return true;
  state.seasonGearTargetIlevel=null;
  setNotice("ì„ íƒí•œ ì˜ì•½Â·ë³´ì„Â·ê¸°ë¦„ êµ¬ì„±ì€ ê³„ì‚° ì‹œìž‘ ì‹œ ì¤€ë¹„í•©ë‹ˆë‹¤.");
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
  if(field("season-existing-special-gem-id")&&valueInt("season-target-socket-count")<5){
    state.seasonGearTargetIlevel=null;
    setNotice("íŠ¹ìˆ˜ë³´ì„ì„ ì‚¬ìš©í•˜ë ¤ë©´ ì „ì²´ ì†Œì¼“ ìˆ˜ë¥¼ 5ê°œ ì´ìƒìœ¼ë¡œ ìž…ë ¥í•˜ì„¸ìš”.");
    renderVerifiedGemChoices();
    return;
  }
  try{
    if(!await reuseVerifiedGemVariant()){
      state.seasonGearTargetIlevel=null;
      setNotice("ì„ íƒí•œ ë³´ì„ êµ¬ì„±ì€ ê³„ì‚° ì‹œìž‘ ì‹œ ì¤€ë¹„í•©ë‹ˆë‹¤.");
    }
  }finally{renderVerifiedGemChoices();}
}
function runeCompatibility() {
  const key=field("spec");
  const isDK=key.startsWith("deathknight/");
  $("dk-runeforge-panel").hidden=!isDK;
  const form=state.seasonGear?.weapon_forms?.[key];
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
  const form=state.seasonGear?.weapon_forms?.[field("spec")];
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
  if(empty)empty.textContent=available?"ë§ˆë²•ë¶€ì—¬ ë¯¸ì‚¬ìš©":node.value?"ì„ íƒ í•´ì œ":
    form&&!dual?"ë§ˆë²•ë¶€ì—¬ ë¶ˆê°€":"ë§ˆë²•ë¶€ì—¬ í™•ì¸ í•„ìš”";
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
    result["inherent_craft_"+item.item_id]={name:(item.name_ko||item.name)+" (ê³ ìœ  ìž¥ì‹)",
      item_ids:[item.item_id],inherent:true};
  }
  return result;
}
function craftedLevelPlaceholder(cap){
  return cap===null?"ì§ì ‘ ìž…ë ¥":"ìžë™ "+cap;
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
      level.title=cap===null?"ì‹œì¦Œ ì œìž‘ ê¸°ë³¸ ë ˆë²¨ ë¯¸í™•ì¸ Â· ì•„ì´í…œ ë ˆë²¨ ì§ì ‘ ìž…ë ¥":
        "ë¹„ìš°ë©´ ê²€ì¦ëœ ì‹œì¦Œ ì œìž‘ ë ˆë²¨ "+cap+" ì ìš©";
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
      const form=state.seasonGear?.weapon_forms?.[spec];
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
function jointCraftMode(row,auto,{seed=true}={}){
  const mode=row.querySelector(".joint-craft-auto");
  if(!mode)return;
  mode.checked=Boolean(auto);
  const a=row.querySelector('[data-field="stat_a"]'),b=row.querySelector('[data-field="stat_b"]');
  if(mode.checked&&seed&&a&&b&&(!a.value||!b.value||a.value===b.value)){
    a.value=a.value||"crit";
    if(!b.value||b.value===a.value)b.value=a.value==="haste"?"crit":"haste";
    syncGearOptionOwnership(row);
  }
  row.dataset.jointCraftAuto=String(mode.checked);
}
function jointIntentForControls(controls,{searchCrafts=false}={}){
  const flaskAuto=$("joint-flask-auto")?.checked===true;
  const crafted={};
  if(!searchCrafts){
    for(const r of controls.embellishments){
      if(!r.options?.crafted_stats)continue;
      const row=Array.from($("crafted-rows").querySelectorAll(".gear-row")).find(
        q=>q.querySelector('[data-field="slot"]')?.value===r.slot);
      crafted[r.slot]=row?.querySelector(".joint-craft-auto")?.checked?"auto":"locked";
    }
  }
  if(!flaskAuto&&!Object.values(crafted).includes("auto"))return null;
  return {flask:flaskAuto?"auto":"locked",crafted};
}
function requireJointExecutionControls(controls){
  if(controls.joint_static_intent&&controls.research_cubic24!==true)
    throw Object.assign(Error("ì˜ì•½Â·ì œìž‘ ìŠ¤íƒ¯ ìžë™ ë°°ì •ì€ ê²½ëŸ‰ ë³´ê³ ì„œ Â· Cubic64 ë°©ì‹ì—ì„œ ì´ìš©í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤."),
      {localInputCode:"JOINT_REQUIRES_V293_CUBIC64"});
}
function gearInputs(nodeId, config) {
  const parent=$(nodeId),isSpecial=nodeId==="special-rows";
  const limit=isSpecial?8:2;
  const title=document.createElement("h3");
  title.textContent=isSpecial?config.title+" Â· ìµœëŒ€ "+limit+"ê°œ":config.title;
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
    heading.textContent=(isSpecial?config.title:"ìž¥ì‹")+" "+(i+1);row.appendChild(heading);
    const grid=document.createElement("div");grid.className="gear-fields";
    for(const name of config.fields) {
      const label=document.createElement("label");
      const isPrivate=["bonus_id","redirected_base_stats"].includes(name)||
                  (isSpecial&&name==="slot");
      label.hidden=isPrivate;
      label.textContent=name==="item_id"?(isSpecial?"ì´ë²ˆ ì‹œì¦Œ ìž¥ë¹„":
        "ì œìž‘ìž¥ë¹„ ItemID (ì„ íƒ Â· ë¹„ìš°ë©´ ìžë™)"):
        name==="ilevel"?"ì•„ì´í…œ ë ˆë²¨ (ì„ íƒ ì‚¬í•­)":
        name==="stat_a"?"ì œìž‘ ìŠ¤íƒ¯ 1":
        name==="stat_b"?"ì œìž‘ ìŠ¤íƒ¯ 2":
        name==="embellishment"?"ìž¥ì‹ ì¢…ë¥˜":(names[name]||name);
      const input=(name==="slot"||name==="embellishment"||
                   ["stat_a","stat_b"].includes(name)||
                   isSpecial&&name==="item_id") ?
        document.createElement("select"):document.createElement("input");
      input.dataset.field=name;
      if(name==="item_id"&&isSpecial) {
        input.appendChild(option("","ì´ë²ˆ ì‹œì¦Œ íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ ì„ íƒ"));
        input.addEventListener("change",()=>{refreshSpecialSlots();refreshEquipmentSelectionUI();});
      }else if(name==="slot") {
        input.appendChild(option("","ë¯¸ì„ íƒ"));
        for(const slot of statOptions)input.appendChild(option(slot,slotNames[slot]));
        if(!isSpecial)input.addEventListener("change",()=>{
          syncCraftRow(row,false);syncGearOptionOwnership(row);
          refreshEquipmentSelectionUI();syncSearchChoices();updateBudgetPreview();
          buttonState(state.running,state.longrunResultReady);
        });
      }else if(name==="embellishment") {
        input.appendChild(option("","ë¶€ìœ„ë¥¼ ë¨¼ì € ì„ íƒí•˜ì„¸ìš”"));
        input.disabled=true;
        input.addEventListener("change",()=>{
          // Native disabled choices are advisory UI protection; guard the
          // same change handler for the searchable select and synthetic events.
          const prior=JSON.parse(row.dataset.optionCraftScope||'["",""]')[1];
          const blocked=input.value&&input.value!==prior&&
            projectedEquipmentLimits(equipmentLimitSelection()).embellishmentBlocked;
          if(blocked){
            input.value=prior;syncCraftRow(row,true);
            setNotice("ê¸°ì¡´ ìž¥ì‹ í•˜ë‚˜ë¥¼ í•´ì œí•œ í›„ ì„ íƒí•˜ì„¸ìš”.",true,"inline");
          }else syncCraftRow(row,false);
          syncGearOptionOwnership(row);
          refreshEquipmentSelectionUI();
        });
      }else if(name==="stat_a"||name==="stat_b") {
        input.appendChild(option("","ìŠ¤íƒ¯ ì„ íƒ"));
        for(const [value,labelName] of Object.entries(statNames))
          input.appendChild(option(value,labelName));
      }else if(name==="ilevel") {
        input.type="number";input.min="1";input.max="1000";input.step="1";
        input.placeholder=isSpecial?"ëª©í‘œ ilvl":craftedLevelPlaceholder(currentCraftedDefaultIlevel());
      }else if(name==="item_id"&&!isSpecial) {
        input.type="number";input.min="1";input.max="999999999";
        input.step="1";input.placeholder="ë¯¸ìž…ë ¥ ì‹œ ì‹œì¦Œ ëª©ë¡ì—ì„œ ìžë™ ì„ íƒ";
      }else input.type="hidden";
      input.setAttribute("aria-label",config.title+" "+(i+1)+" "+label.textContent);
      input.autocomplete="off";label.appendChild(input);grid.appendChild(label);
    }
    row.appendChild(grid);
    if(!isSpecial){
      const label=document.createElement("label");label.className="joint-inline-mode joint-craft-mode";
      const input=document.createElement("input");input.type="checkbox";input.className="joint-craft-auto";
      input.setAttribute("aria-label","ìž¥ì‹ "+(i+1)+" ì œìž‘ ìŠ¤íƒ¯ ìžë™ ë°°ì •");
      label.append(input,document.createTextNode("ì œìž‘ ìŠ¤íƒ¯ ìžë™ ë°°ì •"));
      row.append(label);
      input.addEventListener("change",()=>{jointCraftMode(row,input.checked);refreshEquipmentSelectionUI();updateBudgetPreview();buttonState(state.running,state.longrunResultReady);});
    }
    const note=document.createElement("p");
    note.className="hint "+(isSpecial?"auto-slot-note":"craft-slot-note");
    note.textContent=isSpecial?"ìž¥ë¹„ë¥¼ ì„ íƒí•˜ë©´ ë¶€ìœ„ê°€ ìžë™ ì§€ì •ë©ë‹ˆë‹¤.":
      "ë¶€ìœ„ë¥¼ ë¨¼ì € ì„ íƒí•˜ë©´ ì ìš© ê°€ëŠ¥í•œ ìž¥ì‹ë§Œ í‘œì‹œë©ë‹ˆë‹¤.";
    row.appendChild(note);
    const clear=document.createElement("button");
    clear.type="button";clear.className="gear-clear equipment-compact-clear";
    clear.textContent="Ã—";clear.setAttribute("aria-label",config.title+" "+(i+1)+" ì„ íƒ í•´ì œ");clear.title="ì„ íƒ í•´ì œ";
    clear.addEventListener("click",()=>{
      for(const input of row.querySelectorAll("[data-field]"))input.value="";
      if(!isSpecial)jointCraftMode(row,false,{seed:false});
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
              setNotice("ì œìž‘ìž¥ë¹„ ID ìˆ˜ì • Â· í˜„ìž¬ ì„ íƒìœ¼ë¡œ ë‹¤ì‹œ ê³„ì‚°í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤.");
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
      launch.textContent="íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ ì„ íƒ (ì„ íƒ ì‚¬í•­)";
      launch.addEventListener("click",()=>openEquipmentPicker(
        row.querySelector('select[data-field="item_id"]'),launch));
      row.querySelector(".gear-fields").before(launch);
    }
    const add=document.createElement("button");add.type="button";
    add.className="btn secondary";add.textContent="+ íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ ì¶”ê°€";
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
    if(nodeId==="crafted-rows")jointCraftMode(row,false,{seed:false});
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
          const old=option(value,"ì´ì „ ì„¸ì…˜ íŠ¹ìˆ˜ìž¥ë¹„ #"+value+" Â· ìƒˆ ê³„íšì€ ìž¬ì„ íƒ");
          old.dataset.historic="true";input.appendChild(old);
        }
      }
      if(nodeId==="crafted-rows"&&["slot","embellishment"].includes(name)&&value&&
         !Array.from(input.options).some(o=>o.value===value)){
        // A slot-first filtered menu might not yet contain a restored token.
        // Keep the exact historic value until both fields have been restored.
        const label=name==="slot"?slotNames[value]||value:craftMetadata()[value]?.name||value;
        const prior=option(value,label+" Â· í™˜ê²½ ìž¬í™•ì¸ í•„ìš”");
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
      const old=option(value,"ì´ì „ ì„¸ì…˜ ë£¬ #"+value+" Â· ìƒˆ ì„ íƒì€ ì‹œì¦Œ ê²€ì¦ í•„ìš”");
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
      const names={food:"ìŒì‹",potion:"ë¬¼ì•½",augmentation:"ì¦ê°• ë£¬"};
      const old=option(value,"ì´ì „ ì„¸ì…˜ "+names[key]+" Â· "+value+" (ìƒˆ ì‹œì¦Œ ë¯¸ìŠ¹ì¸)");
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
    const historical=option(oldOmnium,"ê¸°ì¡´ ì„¸ì…˜ 4ì—´ ì„ íƒ ìœ ì§€");
    historical.dataset.historic="true";omni.appendChild(historical);
  }
  omni.value=oldOmnium;
  setSeasonModuleDraft(u.season_modules??[]);
  const diamondValue=String(choices.diamond_id??0);
  const diamond=$("diamond");
  for(const x of Array.from(diamond.options))
    if(x.dataset.historic==="true")x.remove();
  if(!Array.from(diamond.options).some(x=>x.value===diamondValue)) {
    const historical=option(diamondValue,"ì´ì „ ì„¸ì…˜ ë‹¤ì´ì•„ëª¬ë“œ #"+diamondValue+" Â· ìƒˆ ì‹œì¦Œ ë¯¸ìŠ¹ì¸");
    historical.dataset.historic="true";diamond.appendChild(historical);
  }
  diamond.value=diamondValue;
  fillGearRows("special-rows",u.special_items||[]);
  fillGearRows("crafted-rows",u.embellishments||[]);
  if($("joint-flask-auto"))$("joint-flask-auto").checked=u.joint_static_intent?.flask==="auto";
  for(const row of $("crafted-rows").querySelectorAll(".gear-row"))
    jointCraftMode(row,u.joint_static_intent?.crafted?.[row.querySelector('[data-field="slot"]')?.value]==="auto",{seed:false});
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
      "ì´ì „ ë§ˆë¶€ #"+restoredId+" Â· ìƒˆ ìµœì í™”ëŠ” ì›ë³¸ ê²€ì¦ í•„ìš”");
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
      "ì´ì „ ë°˜ì§€ 2 ë§ˆë¶€ #"+restoredFinger2+" Â· ìƒˆ ìµœì í™”ëŠ” ì›ë³¸ ê²€ì¦ í•„ìš”");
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
      const historical=option(key,"ì´ì „ ë§ˆë¶€ "+key+" Â· ìƒˆ ìµœì í™”ëŠ” ì›ë³¸ ê²€ì¦ í•„ìš”");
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
    if(isCraft&&row.querySelector(".joint-craft-auto")?.checked&&fields.slot&&fields.embellishment){
      jointCraftMode(row,true);
      for(const k of ["stat_a","stat_b","item_id","bonus_id"])
        fields[k]=row.querySelector('[data-field="'+k+'"]')?.value||"";
    }
    const defaultCraftLevel=isCraft?currentCraftedDefaultIlevel():null;
    const selectedLevel=fields.ilevel?Number(fields.ilevel):defaultCraftLevel;
    if(selectedLevel!==null&&((fields.ilevel&&!/^[1-9][0-9]{0,3}$/.test(fields.ilevel))||
        !Number.isSafeInteger(selectedLevel)||selectedLevel>1000))
      throw Object.assign(Error("ìž¥ë¹„ ì•„ì´í…œ ë ˆë²¨ì€ 1~1000ì˜ ì •ìˆ˜ì—¬ì•¼ í•©ë‹ˆë‹¤."),{localInputCode:"USER_GEAR_LEVEL_INVALID"});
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
      throw Object.assign(Error("ì´ì „ ì‹œì¦Œ/ë ˆë²¨ì˜ ìž¥ë¹„ ì˜µì…˜ì´ ë‚¨ì•„ ìžˆìŠµë‹ˆë‹¤. í•´ë‹¹ ìž¥ë¹„ì˜ â€˜ì´ ìž¥ë¹„ ì„ íƒ í•´ì œâ€™ í›„ í˜„ìž¬ ì¡°ê±´ìœ¼ë¡œ ë‹¤ì‹œ ì„ íƒí•˜ì„¸ìš”."),{localInputCode:"USER_GEAR_OPTION_SCOPE_DRIFT"});
    if(isCraft) {
      if(selectedLevel===null&&state.seasonGear?.source_scope==="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES")
        throw Object.assign(Error("ì‹œì¦Œ ì œìž‘ ìž¥ë¹„ ê¸°ë³¸ ë ˆë²¨ì„ í™•ì¸í•˜ì§€ ëª»í–ˆìŠµë‹ˆë‹¤. ì œìž‘ ìž¥ë¹„ ì•„ì´í…œë ˆë²¨ì„ ì§ì ‘ ìž…ë ¥í•˜ì„¸ìš”."),{localInputCode:"USER_CRAFT_DEFAULT_LEVEL_PENDING"});
      if(!fields.slot||!fields.embellishment||!fields.stat_a||!fields.stat_b)
        throw Object.assign(Error("ì ìš© ë¶€ìœ„Â·ìž¥ì‹ ì¢…ë¥˜Â·ì œìž‘ ìŠ¤íƒ¯ 2ê°œë¥¼ ì„ íƒí•´ ì£¼ì„¸ìš”."),{localInputCode:"USER_CRAFT_FIELDS_REQUIRED"});
      const meta=craftMetadata()[fields.embellishment];
      if(!meta||(!meta.item_ids&&!meta.slots?.includes(fields.slot)))
        throw Object.assign(Error("ì´ ìž¥ì‹ì€ ì„ íƒ ë¶€ìœ„ì— ì‚¬ìš©í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤."),{localInputCode:"USER_CRAFT_EMBELLISHMENT_SLOT_INVALID"});
      if(fields.stat_a===fields.stat_b)
        throw Object.assign(Error("ì œìž‘ ìŠ¤íƒ¯ì€ ì„œë¡œ ë‹¤ë¥¸ ë‘ ê°€ì§€ë¥¼ ì„ íƒí•´ì•¼ í•©ë‹ˆë‹¤."),{localInputCode:"USER_CRAFT_STATS_DUPLICATE"});
      // Never replace an explicit/restored ID with a different first match.
      // Source candidate membership is a preflight; the server still owns
      // final item, build, budget, and profile admission.
      if(fields.item_id&&!/^[1-9][0-9]{0,8}$/.test(fields.item_id))
        throw Object.assign(Error("ì œìž‘ìž¥ë¹„ ItemIDëŠ” 1~999999999ì˜ ì •í™•í•œ ì–‘ì˜ ì •ìˆ˜ì—¬ì•¼ í•©ë‹ˆë‹¤."),{localInputCode:"USER_CRAFT_ITEM_ID_INVALID"});
      const resolved=chosenCraft(fields.slot,
        fields.item_id?Number(fields.item_id):null,fields.embellishment);
      if(!resolved)throw Object.assign(Error(fields.item_id?
        "ì§€ì •í•œ ì œìž‘ìž¥ë¹„ ItemIDê°€ ì´ë²ˆ ì‹œì¦Œì˜ í•´ë‹¹ ì§ì—…Â·ë¶€ìœ„ í›„ë³´ ëª©ë¡ì— ì—†ìŠµë‹ˆë‹¤. ë‹¤ë¥¸ ìž¥ë¹„ë¡œ ëŒ€ì²´í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.":
        "ì´ ì§ì—…Â·ë¶€ìœ„ì— ì‚¬ìš©í•  ì‹œì¦Œ ì œìž‘ìž¥ë¹„ê°€ ì—†ìŠµë‹ˆë‹¤."),
        {localInputCode:fields.item_id?"USER_CRAFT_ITEM_NOT_IN_SOURCE":"USER_CRAFT_SLOT_SOURCE_PENDING",
          localInputSlot:fields.slot,localInputField:"item_id",
          ...(fields.item_id?{localCraftItemId:Number(fields.item_id)}:{})});
      const raw={"crafted_stats":craftStats[fields.stat_a]+"/"+craftStats[fields.stat_b]};
      if(!meta.inherent)raw.embellishment=fields.embellishment;
      else if(resolved.inherent_crafted_input?.basis!=="SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL")
        throw Object.assign(Error("ê³ ìœ  ìž¥ì‹ ì œìž‘ìž¥ë¹„ ì›ë³¸ì„ ë‹¤ì‹œ í™•ì¸í•´ ì£¼ì„¸ìš”."),{localInputCode:"USER_INHERENT_CRAFT_SOURCE_PENDING"});
      // Existing restored bonus IDs are kept only for the EXACT same item.
      if(fields.bonus_id&&Number(fields.item_id)===resolved.item_id)
        raw.bonus_id=fields.bonus_id;
      result.push({slot:fields.slot,item_id:resolved.item_id,...levelField,options:raw});
    }else {
      if(!/^[0-9]+$/.test(fields.item_id))
        throw Object.assign(Error("ì‹œì¦Œ íŠ¹ìˆ˜ìž¥ë¹„ë¥¼ ì„ íƒí•´ ì£¼ì„¸ìš”. ë¶€ìœ„ê°€ ë¶ˆê°€ëŠ¥í•˜ê±°ë‚˜ ì¤‘ë³µëì„ ìˆ˜ ìžˆìŠµë‹ˆë‹¤."),{localInputCode:"USER_SPECIAL_EQUIPMENT_INVALID"});
      // Preserve the specific source/compatibility error before the slot
      // check: an incompatible retained ID intentionally has no valid slot.
      if(!seasonChoice("special_effect_gear_candidate",fields.item_id))
        throw Object.assign(Error("ì´ë²ˆ ì‹œì¦Œ íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ ëª©ë¡ì—ì„œ ì„ íƒí•´ì•¼ í•©ë‹ˆë‹¤."),{localInputCode:"USER_SPECIAL_SOURCE_INVALID"});
      if(!fields.slot)
        throw Object.assign(Error("ì‹œì¦Œ íŠ¹ìˆ˜ìž¥ë¹„ë¥¼ ì„ íƒí•´ ì£¼ì„¸ìš”. ë¶€ìœ„ê°€ ë¶ˆê°€ëŠ¥í•˜ê±°ë‚˜ ì¤‘ë³µëì„ ìˆ˜ ìžˆìŠµë‹ˆë‹¤."),{localInputCode:"USER_SPECIAL_EQUIPMENT_INVALID"});
      const options={};
      for(const k of ["bonus_id","redirected_base_stats"])
        if(fields[k])options[k]=fields[k];
      result.push({slot:fields.slot,item_id:Number(fields.item_id),...levelField,options});
    }
  }
  if(result.length>(isCraft?2:8))throw Object.assign(Error("ì„ íƒí•œ ìž¥ë¹„ ìˆ˜ê°€ ì œí•œì„ ì´ˆê³¼í–ˆìŠµë‹ˆë‹¤."),{localInputCode:"USER_GEAR_COUNT_EXCEEDED"});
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
function switchToCurrentSeasonForNewRun(build){
  const seen=state.simcBuildObservation;
  if(!selectedSimcBuildMismatch(build))return false;
  if(!field("season-game-build")&&seen.transitionAttempted)
    throw Error("í˜„ìž¬ ì‹œì¦Œ í™˜ê²½ê³¼ ì„ íƒí•œ SimC ê²Œìž„ ë¹Œë“œê°€ ë‹¤ë¦…ë‹ˆë‹¤. SimC ìžë™ í™•ë³´Â·ì„¤ì¹˜ë¥¼ ë¨¼ì € ì‹¤í–‰í•˜ì„¸ìš”.");
  if(!window.confirm("ì„ íƒí•œ SimC ê²Œìž„ ë¹Œë“œ("+seen.build+")ì™€ í™˜ê²½("+build+
    ")ê°€ ë‹¤ë¦…ë‹ˆë‹¤. í˜„ìž¬ KR ì‹œì¦Œ ìžë™ ì¤€ë¹„ë¡œ ì „í™˜í• ê¹Œìš”? ì´ì „ ì˜ì•½Â·íŠ¹ìˆ˜ë³´ì„Â·ê¸°ë¦„ í’ˆëª© ë° í™˜ê²½ ì„ íƒë§Œ í•´ì œí•˜ê³  ìƒˆ ëª©ë¡ì—ì„œ ë‹¤ì‹œ ì„ íƒí•©ë‹ˆë‹¤. "+
    "ìºë¦­í„°Â·ëª©í‘œ ilvlÂ·ìˆ˜ë™ TÂ·ì „ì²´ ì†Œì¼“ ìˆ˜Â·ê¸°ë¦„ ì‚¬ìš© ì—¬ë¶€ì™€ ê¸°ì¡´ ê³„ì‚° ê¸°ë¡ì€ ìœ ì§€í•©ë‹ˆë‹¤."))return false;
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
  $("optimizer-environment-state").textContent="í˜„ìž¬ ì‹œì¦Œ í™˜ê²½ ì¤€ë¹„ í•„ìš” Â· ì´ì „ ìžë£Œ ë³´ì¡´";
  setNotice("í˜„ìž¬ ì‹œì¦Œ í™˜ê²½ ì¤€ë¹„ë¡œ ì „í™˜í–ˆìŠµë‹ˆë‹¤. ìƒˆ ì˜ì•½Â·íŠ¹ìˆ˜ë³´ì„Â·ê¸°ë¦„ ëª©ë¡ì„ í™•ì¸í•˜ì„¸ìš”.");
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
    throw Error("ê¸°ë¦„ ë¯¸ì‚¬ìš©Â·ë³´ì„ 4ê°œì˜ ê¸°ì¡´ ê²€ì¦ í™˜ê²½ì„ ë¨¼ì € ì„ íƒí•˜ì„¸ìš”.");
  const flask=String(exact.flask_item_id);
  if(field("season-verified-flask")!==flask ||
     field("season-selected-flask-id")!==flask)
    throw Error("ì˜ì•½ ì„ íƒê³¼ ê²€ì¦ ì„¤ì¹˜ë³¸ì´ ì¼ì¹˜í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤. ë‹¤ì‹œ ì„ íƒí•˜ì„¸ìš”.");
  const referenceTrack=field("spec")==="warrior/fury"&&
    !$("manual-t-mode").checked?"fury_dual_2h":"general";
  const scope=seasonBuildInputScope(true);
  state.verifiedExistingBudget=null;
  updateBudgetPreview();
  $("user-variant-status").textContent=
    "ì„ íƒí•œ ê¸°ì¡´ ì„¤ì¹˜ë³¸ì˜ G/J/F/Oì™€ í”„ë¡œí•„ì„ ìž¬í™•ì¸ ì¤‘ Â· ì‹ ê·œ Native 0íšŒ";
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
    throw Error("ê²€ì¦ ìš”ì²­ ì¤‘ ì„ íƒ ì¡°ê±´ì´ ë³€ê²½ëìŠµë‹ˆë‹¤. ë‹¤ì‹œ í™•ì¸í•˜ì„¸ìš”.");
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
    "ê¸°ì¡´ ì„¤ì¹˜ë³¸ ê²€ì¦ ì™„ë£Œ Â· G "+number(result.G)+
    " / J "+number(result.J)+" / F "+number(result.F)+
    " / O 0 Â· B=T "+number(result.T)+
    " Â· ì‹ ê·œ Native 0íšŒ Â· í˜„ìž¬ KR Live ì¼ì¹˜ ë³„ë„ í™•ì¸";
  setNotice("ì •í™•í•œ ê²€ì¦ ì„¤ì¹˜ë³¸ì˜ ì˜ˆì‚°Â·í”„ë¡œí•„ ì—°ê²° ì™„ë£Œ. ìž¥ì‹ êµ¬Â·íŠ¹ì„± ë“± ì‚¬ìš©ìž ì¡°ê±´ì„ í™•ì¸í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤.");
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
  return "ê°•í™” ë° ì†Œëª¨í’ˆ â†’ "+(target==="oil-off"?"ë³´ì¡°ë¬´ê¸°":"ì£¼ë¬´ê¸°")+
    " ê¸°ë¦„ì„ ì„ íƒí•˜ì„¸ìš”. ì‚¬ìš©í•˜ì§€ ì•Šìœ¼ë ¤ë©´ ì£¼ë¬´ê¸° ê¸°ë¦„ì—ì„œ â€˜ë¯¸ì‚¬ìš©â€™ì„ ì„ íƒí•˜ì„¸ìš”.";
}
function selectedOilInputIssue() {
  if(typeof oilUseIntent!=="boolean"||!oilUseIntent)return "";
  const main=field("optimizer-oil-main-id")||field("season-oil-main-id");
  const off=field("optimizer-oil-off-id")||field("season-oil-off-id");
  // No selection yet is allowed to prepare the initial equipment list.
  if(!main&&!off)return "";
  const form=state.seasonGear?.weapon_forms?.[field("spec")];
  if(!main)return missingOilChoiceMessage("oil-main");
  if(form==="dual_one_hand"||form==="dual_two_hand")
    return off?"":missingOilChoiceMessage("oil-off");
  if(form&&off)return "ì´ ì „ë¬¸í™”ì—ì„œëŠ” ë³´ì¡°ë¬´ê¸° ê¸°ë¦„ì„ ì‚¬ìš©í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤.";
  return "";
}
function explicitGemPreparationRequested() {
  const sockets=field("season-target-socket-count");
  return Boolean(field("season-existing-special-gem-id")) ||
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
    throw Error("ì„ íƒí•œ ì˜ì•½ì˜ ì‹œì¦Œ ë°ì´í„°ê°€ ì„œë¡œ ë‹¤ë¦…ë‹ˆë‹¤. ë‚´ë¶€ ì •í•©ì„± í™•ì¸ì´ í•„ìš”í•©ë‹ˆë‹¤.");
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
async function prepareMismatchedSeason(optimizerEntry=false,onReport=null){
  const existingBuild=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  if(!selectedSimcBuildMismatch(existingBuild))return false;
  if(!switchToCurrentSeasonForNewRun(existingBuild))return true;
  // Common sources first; no DPS and no stale F/J/O IDs. Settings retains
  // its independently selected common ilvl and explicit advanced controls.
  guideSettingsIntent="season";
  switchView("settings");
  const transitioned=await buildSeasonEnvironment(false,optimizerEntry);
  onReport?.(transitioned);
  if(transitioned?.web_environment_scope?.environment_ready===true&&
     transitioned?.web_environment_scope?.environment_installed===true){
    if(selectedSimcBuildMismatch(transitioned.web_environment_scope.game_build))
      throw Error("í˜„ìž¬ ì‹œì¦Œ í™˜ê²½ê³¼ ì„ íƒí•œ SimC ê²Œìž„ ë¹Œë“œê°€ ë‹¤ë¦…ë‹ˆë‹¤. SimC ìžë™ í™•ë³´Â·ì„¤ì¹˜ë¥¼ ë¨¼ì € ì‹¤í–‰í•˜ì„¸ìš”.");
    if(optimizerEntry)switchView("optimizer");
    setNotice("ì‹œì¦Œ í™˜ê²½ ì¤€ë¹„ ì™„ë£Œ Â· ìƒˆ ìž¥ë¹„Â·ì˜ì•½Â·ë³´ì„Â·ê¸°ë¦„ ì„ íƒì„ í™•ì¸í•˜ì„¸ìš”.");
  }
  return true;
}
async function prepareSeasonFromSettings(onReport=null){
  if(await prepareMismatchedSeason(false,onReport))return;
  const report=await buildSeasonEnvironment(false);onReport?.(report);return report;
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
    throw Error("ê°™ì€ ì¡°ê±´ì˜ í™˜ê²½ ë°ì´í„°ê°€ ì—¬ëŸ¬ ê°œì´ê±°ë‚˜ ì˜ì•½ ì›ë³¸ì´ ì„œë¡œ ë‹¤ë¦…ë‹ˆë‹¤. ë‚´ë¶€ ì •í•©ì„± í™•ì¸ì´ í•„ìš”í•©ë‹ˆë‹¤. ìƒˆ ê³„ì‚°ì€ ì‹œìž‘í•˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤.");
  }
  const priorTrinkets=continueWhenReady?[field("trinket1"),field("trinket2")]:[];
  const initialScope=JSON.stringify([field("spec"),field("race"),field("ilevel")]);
  const canContinue=()=>continueWhenReady&&
    (searchTrinkets?Boolean(state.token&&field("spec")&&field("race")&&validTargetIlevel()):hasRequiredSelections())&&
    initialScope===JSON.stringify([field("spec"),field("race"),field("ilevel")])&&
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
    setNotice("í™˜ê²½ ì¤€ë¹„ ì™„ë£Œ Â· ìž¥ì‹ êµ¬ì™€ ê³„ì‚° ì¡°ê±´ì„ í™•ì¸í•˜ì„¸ìš”.");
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
  setNotice("ì‹œì¦Œ ì¤€ë¹„ ì™„ë£Œ Â· ìž¥ì‹ êµ¬ì™€ ê³„ì‚° ì¡°ê±´ì„ í™•ì¸í•˜ì„¸ìš”.");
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
    throw Object.assign(Error("SimulationCraftë¥¼ ë¨¼ì € ì¤€ë¹„í•˜ì„¸ìš”. ìžë™ ì„¤ì¹˜ ë˜ëŠ” ê¸°ì¡´ ì„¤ì¹˜ ì§ì ‘ ì—°ê²°ì„ ì´ìš©í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤."),{localInputCode:"USER_SIMC_CONNECTION_REQUIRED"});
  }
}
async function prepareCommonOptimizerRequest(options={}, {markPhase=()=>{},onOptions=()=>{},onStage=()=>{}}={}) {
  onStage("ì‹œì¦Œ í™˜ê²½ í™•ì¸ ë° ì¤€ë¹„");
  if(await prepareSeasonBeforeOptimizerStart(true,options))return null;
  onOptions();markPhase("ENVIRONMENT_PREPARATION");
  if(!options.searchCrafts){onStage("ì œìž‘ìž¥ë¹„ ìž…ë ¥ ì¤€ë¹„");await prepareMissingCraftedDefault();}
  onStage("ì„ íƒ ì˜µì…˜ ì›ë³¸ í™•ì¸");
  await retrySelectedCommonOptionCatalogBeforeStart();
  onStage("ì†Œëª¨í’ˆ ì„ íƒ í™•ì¸");
  await repairSelectedOptionalBeforeStart();
  markPhase("REQUEST_INPUT");onStage("ìµœì¢… ê³„ì‚° ì¡°ê±´ ê²€ì¦");
  return buildRequest(options);
}
// Addons use the existing core busy/diagnostic owner, not another Build or
// solver. A null result means preparation stopped for explicit user review.
async function prepareAddonOptimizerRequest(options={}, {onStage=()=>{}}={}) {
  if(state.busy||state.running||state.pendingStartId||state.executionStatusUncertain)
    throw Error("ê¸°ì¡´ ì‹¤í–‰ ìƒíƒœë¥¼ ë¨¼ì € í™•ì¸í•˜ì„¸ìš”.");
  const origin=currentView;
  return withBusy(async(markPhase)=>{
    markPhase("INITIAL_INPUT");onStage("ê³µí†µ ìž…ë ¥ í™•ì¸");validateOptimizerPreparationInput(options);
    markPhase("ENVIRONMENT_PREPARATION");
    const request=await prepareCommonOptimizerRequest(options,{markPhase,onStage});
    if(request&&origin==="addon-b"&&currentView==="optimizer")switchView("addon-b");
    return request;
  },"optimizer",{propagate:true});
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
  label.textContent=pending?(applied?'ë³€ê²½ ë¯¸ì ìš© Â· ì´ì „ ì„¤ì • ìœ ì§€':'ë³€ê²½ ë¯¸ì ìš©'):applied?'ì ìš©ë¨':'ë¯¸ì‚¬ìš©';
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
  $("season-module-status").textContent="ë¯¸ì ìš© ë³€ê²½ì‚¬í•­ Â· "+labels+" Â· ì ìš©í•˜ê±°ë‚˜ ë³€ê²½ì„ ì·¨ì†Œí•˜ì„¸ìš”.";
  throw Object.assign(Error("íŠ¹ìˆ˜ ì½˜í…ì¸ ì— ë¯¸ì ìš© ë³€ê²½ì‚¬í•­ì´ ìžˆìŠµë‹ˆë‹¤. ì ìš©í•˜ê±°ë‚˜ ë³€ê²½ì„ ì·¨ì†Œí•´ ì£¼ì„¸ìš”."),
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
      status.textContent="SimC ì›ë³¸ì—ì„œ ì„ íƒí˜• ìž…ë ¥ì„ ì¤€ë¹„í•˜ëŠ” ì¤‘â€¦";
      const prepared=await api("/api/v1/season-content/prepare-models",{method:"POST",payload:scope});
      if(seasonAutoPending!==owner||key!==JSON.stringify(seasonModuleScope()))return;
      if(prepared.scope&&(prepared.scope.revision!==scope.revision||prepared.scope.game_build!==scope.game_build))
        throw Error("SEASON_MODULE_PREPARATION_SCOPE_MISMATCH");
      seasonAutoPreparation={key,report:prepared};
      await refreshSeasonModules();
    }catch(err){
      if(seasonAutoPending===owner&&key===JSON.stringify(seasonModuleScope())){
        await refreshSeasonModules();
        status.textContent="íŠ¹ìˆ˜ ì½˜í…ì¸  ì›ë³¸ ì¤€ë¹„ ë¯¸í™•ì • Â· "+err.message+" Â· ê¸°ë³¸ ê³„ì‚° ì´ìš© ê°€ëŠ¥";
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
    status.textContent="í˜„ìž¬ ë¹Œë“œÂ·revision, ì •í™•í•œ ì˜µì…˜ëª…ê³¼ SimC ì›ë³¸ ê²½ë¡œë¥¼ ìž…ë ¥í•˜ì„¸ìš”.";return;
  }
  button.disabled=true;
  try{
    const result=await api("/api/v1/season-content/register-local",{method:"POST",payload:{
      ...scope,label:name,fields:[{key:name,label:name,separator:"",source_path:source}]}});
    if(scopeKey!==JSON.stringify(seasonModuleScope()))return;
    if(result?.status!=="LOCAL_INPUT_DEFINITION_AVAILABLE")throw Error("SEASON_LOCAL_REGISTRATION_FAILED");
    await refreshSeasonModules();
    if(scopeKey===JSON.stringify(seasonModuleScope()))status.textContent="ìž…ë ¥ ëª¨ë¸ ìƒì„± ì™„ë£Œ Â· ëª¨ë“ˆ ëª©ë¡ì—ì„œ ê°’ì„ ì ìš©í•˜ì„¸ìš”.";
  }catch(err){if(scopeKey===JSON.stringify(seasonModuleScope()))status.textContent="ì§ì ‘ ìž…ë ¥ ëª¨ë¸ ìƒì„± ì‹¤íŒ¨ Â· "+err.message;}
  finally{button.disabled=false;}
}
async function discoverSeasonInputs(){
  resetSeasonDiscoveryScope();
  const scope=seasonModuleScope(),key=seasonDiscoveryScopeKey;
  const status=$("season-module-discovery-status"),root=$("season-module-discovery-list");
  const button=$("season-module-discover");
  if(seasonDiscoveryPending)return;
  if(!/^\d+(?:\.\d+){3}$/.test(scope.game_build)||!/^[a-f0-9]{40}$/.test(scope.revision)){
    status.textContent="ì •í™•í•œ ê²Œìž„ ë¹Œë“œì™€ SimC revisionì´ í•„ìš”í•©ë‹ˆë‹¤. ê¸°ë³¸ ê³„ì‚°ì€ ì´ìš© ê°€ëŠ¥í•©ë‹ˆë‹¤.";
    return;
  }
  const owner={};seasonDiscoveryPending=owner;button.disabled=true;
  status.textContent="SimC ìž…ë ¥ í›„ë³´ ì¡°ì‚¬ ì¤‘â€¦";root.replaceChildren();
  const current=()=>seasonDiscoveryPending===owner&&key===JSON.stringify(seasonModuleScope());
  try{
    const report=await api("/api/v1/season-content/inspect-source",
      {method:"POST",payload:{...scope,auto_discover:true}});
    if(!current())return;
    if(!report||!Array.isArray(report.candidates))throw Error("SOURCE_DISCOVERY_RESPONSE_INVALID");
    if(report.source_revision&&(report.source_revision!==scope.revision||report.game_build!==scope.game_build))
      throw Error("SOURCE_DISCOVERY_SCOPE_MISMATCH");
    const coverage=report.examined_profiles===undefined?"":(" Â· ëŒ€í‘œ í”„ë¡œí•„ "+report.examined_profiles+"/"+(report.plan?.profile_count??"?")+"ê°œ í‘œë³¸");
    status.textContent=report.status==="OPTION_INPUT_CANDIDATES"?
      ("ìž…ë ¥ í›„ë³´ "+report.candidate_count+"ê°œ"+coverage+" Â· ìš©ë„ í™•ì¸ í•„ìš”"):
      report.status==="NO_CANDIDATES_IN_EXAMINED_SCOPE"?
      ("ì¡°ì‚¬ ë²”ìœ„ ë‚´ í›„ë³´ ì—†ìŒ"+coverage+" Â· ê¸°ë³¸ ê³„ì‚° ì´ìš© ê°€ëŠ¥"):
      "ìžë™ ì¡°ì‚¬ ë¯¸í™•ì • Â· ê¸°ë³¸ ê³„ì‚°ì€ ì´ìš© ê°€ëŠ¥í•©ë‹ˆë‹¤.";
    for(const candidate of report.candidates){
      const details=document.createElement("details");details.className="fold";
      const summary=document.createElement("summary");
      summary.textContent=candidate.option_key+(candidate.registration_evidence?.length?" Â· ë“±ë¡ ìœ„ì¹˜ ë°œê²¬":" Â· ë“±ë¡ ìœ„ì¹˜ ë¯¸í™•ì¸");
      const input=document.createElement("textarea");input.readOnly=true;input.rows=3;
      input.value=(candidate.observed_values||[]).map(v=>candidate.option_key+v.operator+v.value).join("\n");
      input.setAttribute("aria-label",candidate.option_key+" ì›ë³¸ ê´€ì¸¡ ìž…ë ¥");
      const evidence=document.createElement("p");evidence.className="hint";
      evidence.textContent=(candidate.registration_evidence||[]).map(x=>x.path+":"+x.line).join(" Â· ")||"ìžë™ ìž…ë ¥ìœ¼ë¡œ í™•ì •ë˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤.";
      details.append(summary,input,evidence);
      const callback=candidate.callback_observation;
      if(callback){
        const finding=document.createElement("div");finding.className="source-callback-observation";
        const message=document.createElement("p");message.className="hint";
        if(callback.status==="FINITE_ACTOR_ENUM_OBSERVED"){
          summary.textContent=candidate.option_key+" Â· ì„ íƒ ë¬¸ë²• í™•ì¸";
          message.textContent="ì›ë³¸ ì†Œë¹„ í•¨ìˆ˜ì—ì„œ í™•ì¸ëœ ê°’ìž…ë‹ˆë‹¤. ì ìš© ë²”ìœ„Â·ê¸°ë³¸ê°’Â·ì˜ˆì‚° ì†Œìœ ê¶Œì€ ë¯¸í™•ì •ì´ë©° ìžë™ ì ìš©ë˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
          finding.append(message);
          for(const choice of callback.input_model.choices){
            const line=document.createElement("p");line.className="hint";
            line.textContent=[choice.token,...choice.aliases].join(" / ");finding.append(line);
          }
          const source=document.createElement("p");source.className="hint";
          source.textContent=callback.source.path+":"+callback.consumer_lines.join("â€“")+" Â· "+callback.target_member;
          finding.append(source);
        }else{
          message.textContent="ì½œë°±í˜• ìž…ë ¥ Â· ë¶„ì„ë˜ì§€ ì•Šì€ ë¬¸ë²• (ìžë™ ì ìš©í•˜ì§€ ì•ŠìŒ)";
          finding.append(message);
        }
        details.append(finding);
      }
      if(candidate.local_input?.available){
        const label=document.createElement("input");label.type="text";label.value=candidate.option_key;
        label.maxLength=160;label.setAttribute("aria-label","ì‚¬ìš©ìž ëª¨ë“ˆ ì´ë¦„");
        const sep=document.createElement("select");sep.setAttribute("aria-label","ê°’ êµ¬ë¶„ìž");
        for(const delimiter of ["","/",",",";","|",":"])sep.appendChild(option(delimiter,delimiter||"ë‹¨ì¼ ê°’ Â· ì§ì ‘ ìž…ë ¥"));
        sep.value=candidate.local_input.separator||"";
        const hint=document.createElement("p");hint.className="hint";
        hint.textContent="ì„ íƒí•œ ì˜µì…˜ì˜ ì§ì ‘ ìž…ë ¥ ëª¨ë¸ì„ ë§Œë“­ë‹ˆë‹¤. ê¸°ì¡´ CHMV ì˜ˆì‚° ì™¸ ì •ì  ratingì„ ì¶”ê°€í•˜ì§€ ì•ŠëŠ” ìž…ë ¥ì— ì‚¬ìš©í•˜ì„¸ìš”. ì‹¤ì œ íš¨ê³¼Â·ì˜¤ë¥˜ëŠ” SimCê°€ ì²˜ë¦¬í•©ë‹ˆë‹¤.";
        const create=document.createElement("button");create.type="button";create.className="btn secondary";create.textContent="ìž…ë ¥ ëª¨ë¸ ë§Œë“¤ê¸°";
        create.addEventListener("click",async()=>{
          if(create.disabled||key!==JSON.stringify(seasonModuleScope()))return;
          create.disabled=true;
          try{
            const result=await api("/api/v1/season-content/register-local",{method:"POST",payload:{
              ...scope,label:label.value,fields:[{key:candidate.option_key,label:label.value,separator:sep.value}]}});
            if(key!==JSON.stringify(seasonModuleScope()))return;
            if(result?.status!=="LOCAL_INPUT_DEFINITION_AVAILABLE")throw Error("SEASON_LOCAL_REGISTRATION_FAILED");
            await refreshSeasonModules();
            if(key===JSON.stringify(seasonModuleScope()))status.textContent="ìž…ë ¥ ëª¨ë¸ ìƒì„± ì™„ë£Œ Â· ëª¨ë“ˆ ëª©ë¡ì—ì„œ ê°’ì„ ì ìš©í•˜ì„¸ìš”.";
          }catch(err){if(key===JSON.stringify(seasonModuleScope()))status.textContent="ìž…ë ¥ ëª¨ë¸ ìƒì„± ì‹¤íŒ¨ Â· "+err.message;}
          finally{create.disabled=false;}
        });
        details.append(hint,label,sep,create);
      }
      root.append(details);
    }
  }catch(err){
    if(current())status.textContent="ì›ë³¸ ì¡°ì‚¬ ì‹¤íŒ¨ Â· "+err.message+" Â· ê¸°ì¡´ ì„ íƒ ìœ ì§€";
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
  if(!Array.isArray(rows)||rows.length>4)throw Error("ì‹œì¦Œ íŠ¹ìˆ˜ ì½˜í…ì¸  ì €ìž¥ í˜•ì‹ì„ í™•ì¸í•´ ì£¼ì„¸ìš”.");
  const seen=new Set();
  return rows.map(row=>{
    if(!row||typeof row!=="object"||!/^[a-z][a-z0-9_]{0,95}$/.test(row.definition_id||"")||
       !/^[a-f0-9]{64}$/.test(row.definition_sha256||"")||
       !/^[a-z][a-z0-9_]{0,95}$/.test(row.variant_id||"")||seen.has(row.definition_id))
      throw Error("ì‹œì¦Œ íŠ¹ìˆ˜ ì½˜í…ì¸  ì €ìž¥ í˜•ì‹ì„ í™•ì¸í•´ ì£¼ì„¸ìš”.");
    seen.add(row.definition_id);
    const ref={definition_id:row.definition_id,definition_sha256:row.definition_sha256,variant_id:row.variant_id};
    if(Object.hasOwn(row,"manual_assignments")){
      const values=row.manual_assignments;
      if(row.variant_id!=="manual"||!values||typeof values!=="object"||Array.isArray(values)||
         !Object.keys(values).length||Object.keys(values).length>16||
         Object.entries(values).some(([k,v])=>!/^[A-Za-z_][A-Za-z0-9_.]*$/.test(k)||
           typeof v!=="string"||!v.length||v.length>4096||/[\s"'\\#]/u.test(v)||v.includes("$(")))
        throw Error("ì‹œì¦Œ íŠ¹ìˆ˜ ì½˜í…ì¸  ìˆ˜ë™ ìž…ë ¥ í˜•ì‹ì„ í™•ì¸í•´ ì£¼ì„¸ìš”.");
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
    {id:"manual",label:"ì‚¬ìš©ìž ì§ì ‘ ìž…ë ¥",assignments:values}:null;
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
      throw Object.assign(Error("íŠ¹ìˆ˜ ì½˜í…ì¸  ìž…ë ¥ì´ ì¤‘ë³µë©ë‹ˆë‹¤ Â· "+seasonModuleDisplayLabel(prior)+" / "+seasonModuleDisplayLabel(doc)+(key?" Â· "+key:"")+" Â· í•œìª½ì˜ ì¤‘ë³µ ìž…ë ¥ì„ í•´ì œí•˜ì„¸ìš”."),
        {localInputCode:"USER_SEASON_MODULE_OWNERSHIP_CONFLICT"});
    }
    modules.set(doc.module_key,doc);
    for(const k of Object.keys(assignments))keys.set(k.toLowerCase(),doc);
  }
}
function requireSeasonModuleChoices(refs){
  if(refs.some(ref=>!seasonModuleDefinition(ref)))
    throw Object.assign(Error("ì‹œì¦Œ íŠ¹ìˆ˜ ì½˜í…ì¸  ì„ íƒì„ í˜„ìž¬ SimC ì›ë³¸ì—ì„œ ë‹¤ì‹œ í™•ì¸í•˜ê±°ë‚˜ ë¯¸ì‚¬ìš©ìœ¼ë¡œ ë°”ê¿” ì£¼ì„¸ìš”."),
      {localInputCode:"USER_SEASON_MODULE_UNVERIFIED"});
  requireSeasonModuleOwnership(refs);
  return refs;
}
function seasonModuleDescription(refs){
  if(!refs.length)return "ë¯¸ì‚¬ìš©";
  return refs.map(ref=>{
    const doc=seasonModuleDefinition(ref);
    return doc?doc.label+" Â· "+seasonModuleRefVariant(doc,ref).label+
      (ref.variant_id==="manual"?" Â· "+Object.entries(ref.manual_assignments).map(([k,v])=>k+"="+v).join(" / "):""):
      ref.definition_id+" Â· "+ref.variant_id+" (í˜„ìž¬ ì›ë³¸ ë¯¸í™•ì¸)";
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
  const scope=document.createElement("p");scope.className="hint";scope.textContent="SimC ìž…ë ¥ í•­ëª©ì„ ì„ íƒí•˜ì„¸ìš”. ì¼ë¶€ë§Œ ì ìš©í•´ë„ ë©ë‹ˆë‹¤. ê²Œìž„ ë‚´ í•´ê¸ˆ ìƒíƒœëŠ” ì‚¬ìš©ìž íŒë‹¨ìž…ë‹ˆë‹¤.";
  row.append(scope);
  const selectors=[];
  const groupGrid=document.createElement("div");groupGrid.className="lab88-module-fields";
  for(let i=0;i<model.groups.length;i++){
    const group=model.groups[i],fieldRow=document.createElement("div");fieldRow.className="field";
    const id="season-module-"+doc.definition_id+"-"+group.id;
    const label=document.createElement("label");label.htmlFor=id;label.textContent=group.label;
    const select=document.createElement("select");select.id=id;
    select.appendChild(option("0","ë¯¸ì ìš©"));
    group.choices.forEach((choice,j)=>select.appendChild(option(String(j+1),choice.label)));
    select.value=String(picks[i]??0);
    selectors.push(select);fieldRow.append(label,select);groupGrid.append(fieldRow);
  }
  row.append(groupGrid);
  const controls=document.createElement("div");controls.className="actions";
  const apply=document.createElement("button");apply.type="button";apply.className="btn secondary";
  apply.textContent="ì„ íƒ ì ìš©";
  const off=document.createElement("button");off.type="button";off.className="btn secondary";
  off.textContent="ë¯¸ì‚¬ìš©";
  const currentId=()=> "pick_"+selectors.map(s=>s.value).join("_");
  const value=()=>model.groups.map((g,i)=>g.choices[Number(selectors[i].value)-1]?.token)
    .filter(Boolean).join(model.separator);
  const preview=document.createElement("p");preview.className="hint";
  const undo=document.createElement("button");undo.type="button";undo.className="btn secondary";undo.textContent="ë³€ê²½ ì·¨ì†Œ";
  undo.addEventListener("click",()=>{seasonPendingInputs.delete(seasonPendingKey(doc));renderSeasonModules();});
  const refresh=(track=false)=>{
    const v=value(),chosen=selectors.map(s=>Number(s.value));
    const changed=chosen.some((x,i)=>x!==(initialPicks[i]??0));
    if(track===true)rememberSeasonPending(doc,{picks:chosen},changed);
    const pending=!!seasonPendingFor(doc);
    preview.textContent=(pending?"ë³€ê²½ ë¯¸ì ìš© Â· ":"")+(v?chosen.filter(Boolean).length+"ê°œ í•­ëª© ì„ íƒ":"ì„ íƒ ì—†ìŒ");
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
    }catch(err){$("season-module-status").textContent=err.message+" Â· ê¸°ì¡´ ì„ íƒ ìœ ì§€";}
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
      label:"í•­ëª© "+(i+1),choices:g.choices,position:g.position??null
    }))};
  }
  const p=field.presentation;
  if(p?.kind==="scalar"&&["boolean","integer","unsigned","decimal"].includes(p.value_type)){
    return {kind:"scalar",grammar:p,rows:[{kind:p.value_type==="boolean"?"enum":"number",
      label:"ê°’",choices:p.value_type==="boolean"?[{token:"0",label:"ë„ê¸° (0)"},{token:"1",label:"ì¼œê¸° (1)"}]:[]}]};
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
    note.textContent=state.unknown?"êµ¬ì¡°í™”í•  ìˆ˜ ì—†ëŠ” ì›ë¬¸ ê°’ Â· ì§ì ‘ ìž…ë ¥ì—ì„œ í™•ì¸í•˜ì„¸ìš”.":"";
    note.hidden=!state.unknown;
    return state;
  };
  const change=(i,token)=>{
    input.value=sourceInputEdit(model,input.value,i,token);
    sync();refresh();
  };
  if(!compact){
    const guide=document.createElement("p");guide.className="hint season-source-guide";
    guide.textContent=model.kind==="ordered_choices"?"ê° í•­ëª©ì€ ì„ íƒ ì‚¬í•­ìž…ë‹ˆë‹¤.":"ë¹„ì›Œ ë‘ë©´ ì˜µì…˜ì„ ì „ë‹¬í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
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
      control.maxLength=4096;control.placeholder="ìž…ë ¥ ìƒëžµ";
      control.className="season-source-number";value=control;
      control.setAttribute("aria-label",field.key+" ê°’");
      control.addEventListener("input",()=>change(i,control.value));
      control.addEventListener("change",()=>{sync();refresh();});
    }else{
      control=document.createElement("select");value=control;
      control.setAttribute("aria-label",field.key+" "+g.label);
      control.appendChild(option("",model.kind==="scalar"?"ìž…ë ¥ ìƒëžµ":"ì„ íƒ ì•ˆ í•¨"));
      g.choices.forEach(c=>control.appendChild(option(c.token,c.label)));
      control.addEventListener("change",()=>change(i,control.value));
    }
    control.id=id;line.append(label,value);
    if(model.kind==="scalar"&&model.grammar.bounds){
      const bounds=document.createElement("p");bounds.className="hint season-source-bounds";
      bounds.textContent="ì›ë³¸ ë²”ìœ„ "+model.grammar.bounds.min+" ~ "+model.grammar.bounds.max;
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
  const summary=document.createElement("summary");summary.textContent="í•­ëª© ë‚˜ëˆ„ì–´ íŽ¸ì§‘";
  const guide=document.createElement("p");guide.className="hint";
  guide.textContent="êµ¬ë¶„ìžë§Œ ê¸°ì¤€ìœ¼ë¡œ íŽ¸ì§‘í•©ë‹ˆë‹¤. ê° ê°’ì˜ ì˜ë¯¸ë‚˜ ê²Œìž„ ë‚´ ìœ íš¨ì„±ì€ íŒë‹¨í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
  const tools=document.createElement("div");tools.className="season-record-tools";
  const label=document.createElement("label");label.textContent="êµ¬ë¶„ìž";
  const sep=document.createElement("input");sep.type="text";sep.value=field.separator||"/";sep.maxLength=5;
  sep.className="season-record-delimiters";sep.setAttribute("aria-label",field.key+" êµ¬ë¶„ìž");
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
    if(records===null){note("ë¨¼ì € í˜„ìž¬ ê°’ì„ ë¶„ë¦¬í•˜ì„¸ìš”.");return false;}
    if(input.value!==base){note("ì›ë¬¸ì´ ë³€ê²½ë˜ì—ˆìŠµë‹ˆë‹¤. í˜„ìž¬ ê°’ì„ ë‹¤ì‹œ ë¶„ë¦¬í•˜ì„¸ìš”.");return false;}
    return true;
  };
  const render=()=>{
    list.replaceChildren();
    if(records===null)return;
    records.forEach((record,i)=>{
      const line=document.createElement("div");line.className="season-record-row";
      const n=document.createElement("span");n.textContent=String(i+1).padStart(2,"0");
      const boundary=document.createElement("select");boundary.className="season-record-boundary";
      boundary.setAttribute("aria-label","í•­ëª© "+(i+1)+" ì•ž êµ¬ë¶„ìž");
      if(i===0){boundary.appendChild(option("","â€”"));boundary.disabled=true;}
      else [...new Set([...parsedDelimiters,...(delimiters()||[]),record.before])].filter(Boolean)
        .forEach(c=>boundary.appendChild(option(c,c)));
      boundary.value=record.before;
      boundary.addEventListener("change",()=>{record.before=boundary.value;});
      const value=document.createElement("input");value.type="text";value.maxLength=4096;
      value.className="season-record-value";value.value=record.value;value.placeholder="ë¹ˆ í•­ëª©";
      value.setAttribute("aria-label","í•­ëª© "+(i+1)+" ê°’");
      value.addEventListener("input",()=>{record.value=value.value;});
      const actions=document.createElement("div");actions.className="season-record-row-actions";
      const move=delta=>{
        const j=i+delta;if(j<0||j>=records.length)return;
        // Boundary positions are kept; explicitly moving a value changes only its order.
        [records[i].value,records[j].value]=[records[j].value,records[i].value];render();
      };
      const up=button("â†‘",()=>move(-1),"í•­ëª© "+(i+1)+" ìœ„ë¡œ");up.disabled=i===0;
      const down=button("â†“",()=>move(1),"í•­ëª© "+(i+1)+" ì•„ëž˜ë¡œ");down.disabled=i===records.length-1;
      const remove=button("Ã—",()=>{
        records.splice(i,1);if(records.length)records[0].before="";render();
      },"í•­ëª© "+(i+1)+" ì‚­ì œ");
      actions.append(up,down,remove);line.append(n,boundary,value,actions);list.append(line);
    });
  };
  const split=button("í˜„ìž¬ ê°’ ë¶„ë¦¬",()=>{
    const ds=delimiters();
    if(!ds){note("ì„œë¡œ ë‹¤ë¥¸ êµ¬ë¶„ìž ë¬¸ìž / , ; | : ë¥¼ ì§€ì •í•˜ì„¸ìš”.");return;}
    const next=sourceRecordSplit(input.value,ds);
    if(next.length>128){note("128ê°œë¥¼ ì´ˆê³¼í•˜ëŠ” í•­ëª©ì€ ì›ë¬¸ì—ì„œ ìˆ˜ì •í•˜ì„¸ìš”.");return;}
    records=next;base=input.value;parsedDelimiters=ds;render();
    note(records.length+"ê°œ í•­ëª© Â· ë¹ˆ í•­ëª©ê³¼ ì›ëž˜ êµ¬ë¶„ìž ìœ ì§€");
  });
  const add=button("í•­ëª© ì¶”ê°€",()=>{
    if(!fresh())return;
    const ds=delimiters();
    if(!ds||records.length>=128){note("êµ¬ë¶„ìž ë˜ëŠ” í•­ëª© ìˆ˜ë¥¼ í™•ì¸í•˜ì„¸ìš”.");return;}
    records.push({before:records.length?ds[0]:"",value:""});render();
  });
  const unify=button("êµ¬ë¶„ìž í†µì¼",()=>{
    if(!fresh())return;
    const ds=delimiters();
    if(ds?.length!==1){note("í†µì¼í•  êµ¬ë¶„ìž í•˜ë‚˜ë¥¼ ì§€ì •í•˜ì„¸ìš”.");return;}
    records.forEach((rec,i)=>{rec.before=i?ds[0]:"";});parsedDelimiters=ds;render();
    note("êµ¬ë¶„ìž ë³€ê²½ ì´ˆì•ˆ Â· ì—°ê²°í•˜ê¸° ì „ê¹Œì§€ ì›ë¬¸ ìœ ì§€");
  });
  const join=button("ìˆ˜ì • í•­ëª© ì—°ê²°",()=>{
    if(!fresh())return;
    const next=sourceRecordJoin(records);
    if(next.length>4096||/[\s"'\\#]/u.test(next)||next.includes("$(")){
      note("ìž…ë ¥ ê¸¸ì´ ë˜ëŠ” SimC ë‹¨ì¼ ê°’ í˜•ì‹ì„ í™•ì¸í•˜ì„¸ìš”. ì›ë¬¸ì€ ìœ ì§€ë©ë‹ˆë‹¤.");return;
    }
    input.value=next;base=next;refresh();
    note("ì›ë¬¸ íŽ¸ì§‘ê°’ ë°˜ì˜ Â· ëª¨ë“ˆ ì ìš©ì€ ë³„ë„ë¡œ ì‹¤í–‰í•˜ì„¸ìš”.");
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
    guide.textContent="ì„ íƒí•˜ì§€ ì•Šê±°ë‚˜ ë¹„ì›Œ ë‘” í•­ëª©ì€ SimCì— ì „ë‹¬í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
    row.append(guide);
    shared.className="fold season-source-advanced";
    const summary=document.createElement("summary");summary.textContent="ì›ë³¸ ì˜ˆì‹œ Â· ì§ì ‘ ìž…ë ¥";
    shared.append(summary);
  }
  for(const field of doc.input_model.fields){
    const label=document.createElement("label");
    label.textContent=compact?sourceFieldDisplayLabel(field):field.label===field.key?field.key:field.label+" Â· "+field.key;
    const input=document.createElement("textarea");input.rows=2;input.maxLength=4096;
    input.value=editable[field.key]??"";input.setAttribute("aria-label",field.key);
    input.placeholder="ê°’ ìž…ë ¥ (ë¹„ì›Œ ë‘ë©´ ë¯¸ì ìš©)";
    let syncStructure=()=>{};
    const examples=document.createElement("select");examples.setAttribute("aria-label",field.key+" ì›ë³¸ ì˜ˆì‹œ");
    examples.appendChild(option("","ì›ë³¸ ì˜ˆì‹œì—ì„œ ì„ íƒ"));
    field.examples.forEach((v,i)=>{
      const parsed=field.structure&&sourceChoiceState(field.structure,v);
      const names=parsed&&!parsed.unknown?[...parsed.selected.values()].map(x=>x.c.label):[];
      const label=names.length?"ì˜ˆì‹œ "+(i+1)+" Â· "+names[0]+(names.length>1?" ì™¸ "+(names.length-1)+"ê°œ":""):v;
      const item=option(String(i+1),label);item.title=v;examples.appendChild(item);
    });
    examples.addEventListener("change",()=>{if(Number(examples.value)>0){input.value=field.examples[Number(examples.value)-1];syncStructure();refresh();}});
    const editor=renderSourceRecordEditor(field,input,()=>{syncStructure();refresh();});
    let rawTools=row;
    if(sourceHasStructuredInput(field)){
      syncStructure=renderSourceInput(field,input,row,()=>refresh(),{compact});
      const advanced=document.createElement("details");advanced.className="fold season-source-raw";
      const title=document.createElement("summary");title.textContent=compact?sourceFieldDisplayLabel(field)+" Â· "+field.key:"ì›ë¬¸ ìž…ë ¥ Â· "+field.key;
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
        const title=document.createElement("summary");title.textContent=sourceFieldDisplayLabel(field)+" Â· "+field.key;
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
        pick.setAttribute("aria-label",field.key+" ì›ë³¸ì—ì„œ ê´€ì¸¡ëœ í•­ëª© ì¶”ê°€");
        pick.appendChild(option("","ì›ë³¸ ê´€ì¸¡ í•­ëª© ì¶”ê°€"));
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
  const apply=document.createElement("button");apply.type="button";apply.className="btn secondary";apply.textContent="ìž…ë ¥ ì ìš©";
  const off=document.createElement("button");off.type="button";off.className="btn secondary";off.textContent="ë¯¸ì‚¬ìš©";
  const undo=document.createElement("button");undo.type="button";undo.className="btn secondary";undo.textContent="ë³€ê²½ ì·¨ì†Œ";
  undo.addEventListener("click",()=>{seasonPendingInputs.delete(seasonPendingKey(doc));renderSeasonModules();});
  const values=()=>Object.fromEntries(inputs.filter(({input})=>input.value!=="").map(({field,input})=>[field.key,input.value]));
  const refresh=()=>{
    const v=values();
    const same=JSON.stringify(Object.entries(v).sort())===JSON.stringify(Object.entries(current).sort());
    const count=inputs.reduce((n,{field,input})=>n+(input.value?(field.separator?input.value.split(field.separator).length:1):0),0);
    preview.textContent=(same?(selected?"ì ìš©ë¨":"ë¯¸ì‚¬ìš©"):"ë³€ê²½ì‚¬í•­ ë¯¸ì ìš©")+(count?" Â· "+count+"ê°œ í•­ëª©":"");
    rememberSeasonPending(doc,{assignments:v},!same);
    undo.hidden=same;
    apply.disabled=same;
    apply.textContent=Object.keys(v).length?(inputs.some(({field})=>sourceHasStructuredInput(field))?"ì„ íƒ ì ìš©":"ìž…ë ¥ ì ìš©"):"ì„ íƒ í•´ì œ";
  };
  apply.addEventListener("click",()=>{
    try{const v=values();changeSeasonModule(doc,Object.keys(v).length?"manual":"",Object.keys(v).length?v:null,selected);}
    catch(err){$("season-module-status").textContent=err.message+" Â· ê¸°ì¡´ ì„ íƒ ìœ ì§€";}
  });
  off.addEventListener("click",()=>{seasonDisabledModules.add(doc.definition_id);changeSeasonModule(doc,"",null,selected);});
  const hint=document.createElement("p");hint.className="hint";hint.textContent="ì‚¬ìš©ìž ì •ì˜ ìž…ë ¥ Â· ê¸°ì¡´ ì˜ˆì‚° ë°– ì •ì  CHMVê°€ ì¶”ê°€ë˜ì§€ ì•ŠëŠ”ë‹¤ëŠ” ê°€ì •ìœ¼ë¡œ ê³„ì‚°í•©ë‹ˆë‹¤. ê²Œìž„ ë‚´ ì ê²©ì„±ì€ í™•ì¸í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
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
      enable.textContent="ì‚¬ìš©";enable.addEventListener("click",()=>{seasonDisabledModules.delete(doc.definition_id);renderSeasonModules();});
      label.removeAttribute("for");row.append(label,enable);lab88ModuleHeading(row,false,false);root.append(row);continue;
    }
    if(doc.input_model){
      label.removeAttribute("for");row.append(label);renderLocalModuleInputs(doc,refs,row,displayRef);
    }else if(doc.choice_model){
      label.removeAttribute("for");row.append(label);renderReviewedModuleChoices(doc,refs,row);
    }else{
      const select=document.createElement("select");select.id=id;
      select.appendChild(option("","ë¯¸ì‚¬ìš©"));
      for(const v of doc.variants)select.appendChild(option(v.id,v.label+" Â· ì›ë³¸ ê´€ì¸¡ ì„¤ì •"));
      const selected=refs.find(r=>r.definition_id===doc.definition_id);
      if(selected&&seasonModuleDefinition(selected)){
        if(selected.variant_id==="manual")select.appendChild(option("manual","ì‚¬ìš©ìž ì§ì ‘ ìž…ë ¥"));
        select.value=selected.variant_id;
      }
      else select.value="";
      select.addEventListener("change",()=>{
        if(select.value==="manual")return;
        try{changeSeasonModule(doc,select.value);}
        catch(err){select.value=selected?.variant_id||"";$("season-module-status").textContent=err.message+" Â· ê¸°ì¡´ ì„ íƒ ìœ ì§€";}
      });
      row.append(label,select);
    }
    const details=document.createElement("details");details.className="fold";
    const summary=document.createElement("summary");summary.textContent="ì§ì ‘ ìž…ë ¥ Â· /simc ê°€ì ¸ì˜¤ê¸°";
    const input=document.createElement("textarea");input.rows=3;input.maxLength=65536;
    input.placeholder=seasonModuleOptionKeys(doc).map(k=>k+"=ê°’").join("\n");input.setAttribute("aria-label",doc.label+" SimC ìž…ë ¥");
    const current=displayRef||refs.find(r=>r.definition_id===doc.definition_id||(doc.choice_model?.supersedes||[]).includes(r.definition_id));
    const previous=current&&seasonModuleDefinition(current);
    const applied=previous&&seasonModuleRefVariant(previous,current);
    if(applied)input.value=Object.entries(applied.assignments).map(([k,v])=>k+"="+v).join("\n");
    const help=document.createElement("p");help.className="hint";
    help.textContent="ì´ ëª¨ë“ˆì˜ ì˜µì…˜ë§Œ ì ìš©: "+seasonModuleOptionKeys(doc).join(", ")+" Â· ì§ì ‘ ìˆ˜ì •í•œ ê°’ì€ SimCê°€ ì²˜ë¦¬í•©ë‹ˆë‹¤.";
    const button=document.createElement("button");button.type="button";button.className="btn secondary";
    button.textContent="ì„¤ì • í™•ì¸Â·ê°€ì ¸ì˜¤ê¸°";
    button.addEventListener("click",()=>withBusy(async()=>{
      try{await importSeasonModule(doc,input.value,true);}
      catch(err){$("season-module-status").textContent="ê°€ì ¸ì˜¤ê¸° ì‹¤íŒ¨ Â· "+err.message+" Â· ê¸°ì¡´ ì„ íƒ ìœ ì§€";}
    }));
    details.append(summary,help,input,button);row.append(details);
    lab88ModuleHeading(row,!!(current&&seasonModuleDefinition(current)),!!seasonPendingFor(doc));root.append(row);
  }
  // Removed exact definition: retain edit until explicit cancellation.
  for(const [key,pending] of seasonPendingInputs){
    if(visiblePending.has(key))continue;
    const p=document.createElement("p");p.className="hint";
    p.textContent=pending.label+" Â· íŽ¸ì§‘í•œ ì›ë³¸ì„ í˜„ìž¬ ëª©ë¡ì—ì„œ í™•ì¸í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤.";
    const undo=document.createElement("button");undo.type="button";undo.className="btn secondary";undo.textContent="ë³€ê²½ ì·¨ì†Œ";
    undo.addEventListener("click",()=>{seasonPendingInputs.delete(key);renderSeasonModules();});
    root.append(p,undo);
  }
  if(stale.length){
    const recovery=document.createElement("div");recovery.className="season-module-recovery";
    const p=document.createElement("p");p.className="hint";
    p.textContent="ì´ì „ ì›ë³¸ì˜ ì„ íƒì´ ë‚¨ì•„ ìžˆìŠµë‹ˆë‹¤. í˜„ìž¬ ëª¨ë“ˆì—ì„œ ê°™ì€ ìž…ë ¥ì„ ë‹¤ì‹œ ì ìš©í•˜ê±°ë‚˜ ì•„ëž˜ì˜ ë¯¸í™•ì¸ ì„ íƒë§Œ í•´ì œí•˜ì„¸ìš”.";
    recovery.append(p);
    for(const ref of stale){
      const line=document.createElement("div");line.className="season-module-recovery-row";
      const label=document.createElement("span");label.textContent=seasonModuleDescription([ref]);
      const remove=document.createElement("button");remove.type="button";remove.className="btn secondary";remove.textContent="ì´ ì„ íƒ í•´ì œ";
      remove.addEventListener("click",()=>setSeasonModuleDraft(seasonModuleDraft().filter(r=>r.definition_id!==ref.definition_id||r.definition_sha256!==ref.definition_sha256),{edited:true}));
      line.append(label,remove);recovery.append(line);
    }
    root.prepend(recovery);
  }
  const legacy=field("omnium");
  $("season-module-legacy-note").hidden=!legacy||legacy==="source_default";
  $("season-module-clear").disabled=!refs.length&&!modules.some(m=>!seasonDisabledModules.has(m.definition_id))&&(!legacy||legacy==="source_default");
  status.textContent=seasonPendingInputs.size?"ë¯¸ì ìš© ë³€ê²½ì‚¬í•­ "+seasonPendingInputs.size+"ê°œ Â· ì ìš©í•˜ê±°ë‚˜ ë³€ê²½ì„ ì·¨ì†Œí•˜ì„¸ìš”.":stale.length?"ì €ìž¥ëœ ì„ íƒì„ ìœ ì§€í–ˆìŠµë‹ˆë‹¤. í˜„ìž¬ ì›ë³¸ì„ í™•ì¸í•˜ê±°ë‚˜ ë¯¸ì‚¬ìš©ìœ¼ë¡œ ë°”ê¿” ì£¼ì„¸ìš”.":
    matching?(modules.length?(refs.length?"ì ìš©ëœ ì½˜í…ì¸  "+refs.length+"ê°œ":"ë¯¸ì‚¬ìš© Â· ì„ íƒí˜• ì½˜í…ì¸ ") :(automatic?.status==="NO_CANDIDATES_IN_EXAMINED_SCOPE"?"ì¡°ì‚¬ ë²”ìœ„ì—ì„œ ìž…ë ¥ í›„ë³´ ì—†ìŒ Â· ê¸°ë³¸ ê³„ì‚° ì´ìš© ê°€ëŠ¥":"í˜„ìž¬ ì„ íƒí˜• ìž…ë ¥ ì—†ìŒ Â· ì›ë³¸ ì¡°ì‚¬ ë¯¸í™•ì •ì¼ ìˆ˜ ìžˆìŠµë‹ˆë‹¤.")):
    "í™˜ê²½ êµ¬ì¶•ì—ì„œ í˜„ìž¬ SimC ìž…ë ¥ì„ ìžë™ ì¤€ë¹„í•©ë‹ˆë‹¤. ê¸°ë³¸ ê³„ì‚°ì—ëŠ” ë¯¸ì ìš© ìƒíƒœìž…ë‹ˆë‹¤.";
}
async function refreshSeasonModules(){
  const scope=seasonModuleScope(),sequence=++seasonModuleReadSequence;
  const status=$("season-module-status");
  if(!/^\d+(?:\.\d+){3}$/.test(scope.game_build)||!/^[a-f0-9]{40}$/.test(scope.revision)){
    status.textContent="ê²Œìž„ ë¹Œë“œì™€ ì •í™•í•œ ì „ì²´ SimC revisionì´ í•„ìš”í•©ë‹ˆë‹¤. ê¸°ë³¸ ìµœì í™”ëŠ” ì´ìš© ê°€ëŠ¥í•©ë‹ˆë‹¤.";
    return;
  }
  status.textContent="ë“±ë¡ëœ ì„ íƒí˜• ëª¨ë“ˆ í™•ì¸ ì¤‘â€¦";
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
      status.textContent="ëª¨ë“ˆ ëª©ë¡ ì¡°íšŒ ì‹¤íŒ¨ Â· "+err.message+" Â· ê¸°ì¡´ ì„ íƒ ìœ ì§€";
  }
}
async function importSeasonModule(doc,profileText,allowManual=false){
  const scope=seasonModuleScope(),before=JSON.stringify(seasonModuleDraft());
  if(!seasonModuleScopeMatches()||!seasonModuleCatalog.modules.includes(doc))throw Error("í˜„ìž¬ ëª¨ë“ˆ ëª©ë¡ì„ ë‹¤ì‹œ í™•ì¸í•˜ì„¸ìš”.");
  const response=await api("/api/v1/season-content/import-module",{method:"POST",payload:{
    ...scope,definition_id:doc.definition_id,definition_sha256:doc.definition_sha256,profile_text:profileText,...(allowManual?{allow_manual:true}:{})}});
  if(JSON.stringify(scope)!==JSON.stringify(seasonModuleScope())||
     before!==JSON.stringify(seasonModuleDraft())||!seasonModuleScopeMatches()||
     !seasonModuleCatalog.modules.includes(doc))return;
  if(!["EXACT_OBSERVED_VARIANT_MATCH","MANUAL_OPTION_INPUT"].includes(response?.status)||!response.choice){
    $("season-module-status").textContent="í˜„ìž¬ ë“±ë¡ëœ ì„¤ì •ê³¼ ì¼ì¹˜í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤. ê¸°ì¡´ ì„ íƒ ìœ ì§€ Â· ì¶”ê°€ ëª¨ë“ˆ ì¡°ì‚¬ í•„ìš”.";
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
    throw Object.assign(Error("SimulationCraftë¥¼ ë¨¼ì € ì¤€ë¹„í•˜ì„¸ìš”. ìžë™ ì„¤ì¹˜ ë˜ëŠ” ê¸°ì¡´ ì„¤ì¹˜ ì§ì ‘ ì—°ê²°ì„ ì´ìš©í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤."),{localInputCode:"USER_SIMC_CONNECTION_REQUIRED"});
  }
  const selectedBuild=field("season-game-build")||state.verifiedInstalledBuildFromThisPage;
  if(selectedSimcBuildMismatch(selectedBuild))
    throw Error("ì„ íƒí•œ ì‹œì¦Œ í™˜ê²½ê³¼ SimC ê²Œìž„ ë¹Œë“œê°€ ë‹¤ë¦…ë‹ˆë‹¤. í™˜ê²½ "+selectedBuild+
      " / SimC "+selectedObservedSimcBuild()+" Â· í˜„ìž¬ ì‹œì¦Œ í™˜ê²½ì„ ì¤€ë¹„í•˜ê±°ë‚˜ í˜¸í™˜ SimCë¥¼ ì—°ê²°í•˜ì„¸ìš”.");
  if(!searchTrinkets&&(!field("trinket1")||!field("trinket2"))){
    switchView("optimizer");
    openEquipmentPicker($(!field("trinket1")?"trinket1":"trinket2"));
    throw Object.assign(Error("ìž¥ì‹ êµ¬ ë‘ ê°œë¥¼ ì´ë²ˆ ì‹œì¦Œ ëª©ë¡ì—ì„œ ì„ íƒí•´ ì£¼ì„¸ìš”."),{localInputCode:"USER_TRINKETS_REQUIRED"});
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
    throw Object.assign(Error("í•„ìˆ˜ ìž…ë ¥ê³¼ ìˆ˜ì¹˜ ë²”ìœ„ë¥¼ í™•ì¸í•´ ì£¼ì„¸ìš”."),
      {localInputCode:"USER_FORM_CONSTRAINT_INVALID",localInputField:invalidInput?.id||invalidInput?.dataset?.field});
  }
  const spec=field("spec");
  const source=state.defaults.find(d=>d.class+"/"+d.spec===spec);
  if(!source) throw Object.assign(Error("ì§€ì›ë˜ëŠ” ì „ë¬¸í™”ë¥¼ ì„ íƒí•´ ì£¼ì„¸ìš”."),{localInputCode:"USER_SPEC_INVALID"});
  const resolvedRace=simcRace(field("race"));
  const provenRaces=state.allowedRacesBySpec[spec];
  if(Array.isArray(provenRaces)&&
     !provenRaces.includes(resolvedRace))
    throw Object.assign(Error("ì´ ì „ë¬¸í™”ì—ì„œ í™•ì¸ëœ ì¢…ì¡±ì„ ì„ íƒí•´ ì£¼ì„¸ìš”."),{localInputCode:"USER_RACE_INVALID"});
  if(["druid","demonhunter","evoker"].includes(source.class)&&
     (!resolvedRace||resolvedRace==="dwarf"))
    throw Object.assign(Error("ì´ ì „ë¬¸í™”ì—ì„œ ì‚¬ìš©í•  ìˆ˜ ìžˆëŠ” ì¢…ì¡±ì„ ì„ íƒí•´ ì£¼ì„¸ìš”."),{localInputCode:"USER_RACE_NOT_APPLICABLE"});
  if(!searchTrinkets&&(!seasonChoice("trinket",valueInt("trinket1"))||
     !seasonChoice("trinket",valueInt("trinket2"))))
    throw Object.assign(Error("ìž¥ì‹ êµ¬ 2ê°œë¥¼ ì´ë²ˆ ì‹œì¦Œ ëª©ë¡ì—ì„œ ì„ íƒí•´ ì£¼ì„¸ìš”."),{localInputCode:"USER_TRINKET_SOURCE_INVALID"});
  const approvedOptional=state.options?.current_season_product_choices;
  for(const name of ["food","potion","augmentation"]) {
    const allowed=approvedOptional?.[name];
    if(!Array.isArray(allowed)||!allowed.includes(field(name)))
      throw Object.assign(Error("ì´ì „ ì„¸ì…˜ ë˜ëŠ” ë¯¸ê²€ì¦ "+name+" ì„ íƒì€ ì´ë²ˆ ì‹œì¦Œ ìƒˆ ìµœì í™”ì— ì‚¬ìš©í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤."),
        {localInputCode:"USER_OPTIONAL_"+name.toUpperCase()+"_UNVERIFIED"});
  }
  if(!Array.isArray(approvedOptional?.diamond_id) ||
     !approvedOptional.diamond_id.includes(Number(field("diamond"))) ||
     !Array.isArray(approvedOptional?.omnium_talents) ||
     !approvedOptional.omnium_talents.includes(field("omnium")))
    throw Object.assign(Error("ì´ë²ˆ ì‹œì¦Œ ë¯¸ê²€ì¦ ë‹¤ì´ì•„ëª¬ë“œÂ·Omnium ì„ íƒì€ ìƒˆ ìµœì í™”ì— ì‚¬ìš©í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤."),
      {localInputCode:"USER_OPTIONAL_GEM_MODULE_UNVERIFIED"});
  const controls={
    class:source.class,spec:source.spec,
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
          (hand!=="off_hand"||state.seasonGear?.weapon_forms?.[spec]==="dual_one_hand")&&
          Array.from(node.options).some(o=>o.value===String(id)&&!o.disabled));
      });
      if(invalid)
        throw Object.assign(Error("ì„¤ì¹˜ëœ SimCì—ì„œ í™•ì¸ëœ ì£½ìŒì˜ ê¸°ì‚¬ ë£¬ë§Œ ìƒˆ ì„¸ì…˜ì— ì ìš©í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤."),
          {localInputCode:"USER_RUNEFORGE_SELECTION_UNVERIFIED",localInputSlot:invalid[0]});
      controls.runeforge_by_hand=runeByHand;
    }
  }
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
  const enchantWeaponForm=state.seasonGear?.weapon_forms?.[spec];
  if(chosen.off_hand&&enchantWeaponForm!=="dual_one_hand"&&enchantWeaponForm!=="dual_two_hand")
    throw Object.assign(Error("USER_OFFHAND_ENCHANT_NOT_APPLICABLE"),
      {localInputCode:"USER_OFFHAND_ENCHANT_NOT_APPLICABLE",localInputSlot:"off_hand"});
  if(historicalSingle && Object.keys(chosen).length!==1)
    throw Object.assign(Error("ê³¼ê±° ë‹¨ì¼ ë§ˆë¶€ ì¦ê±°ëŠ” ë‹¤ë¥¸ ë¶€ìœ„ì™€ ë™ì‹œ ì ìš©í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤. ê²€ì¦ëœ ì‹œì¦Œ ë§ˆë¶€ë¥¼ ì„ íƒí•´ ì£¼ì„¸ìš”."),
      {localInputCode:"USER_HISTORICAL_ENCHANT_SCOPE_CONFLICT"});
  for(const hand of ["main_hand","off_hand"])
    if(chosen[hand] && controls.runeforge_by_hand?.[hand])
      throw Object.assign(Error("ê°™ì€ ë¬´ê¸°ì— ë£¬ë²¼ë¦¬ê¸°ì™€ ì¼ë°˜ ì˜êµ¬ ë§ˆë¶€ë¥¼ ë™ì‹œì— ì ìš©í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤."),
        {localInputCode:"USER_WEAPON_ENCHANT_RUNEFORGE_CONFLICT",localInputSlot:hand});
  if(Object.keys(chosen).length)controls.enchant_choices=chosen;
  if(!Number.isInteger(controls.ilevel)||controls.ilevel<1||controls.ilevel>1000)
    throw Object.assign(Error("ëª©í‘œ ilvlì€ 1~1000 ë²”ìœ„ì—¬ì•¼ í•©ë‹ˆë‹¤."),{localInputCode:"USER_TARGET_LEVEL_INVALID"});
  // Beyond historical reference levels, only a matching v212 installation
  // can authorize the server-side optimizer session.
  // A checked, default-on oil switch cannot silently turn into O=0.
  // Only a fully source-bound manifest for this class, hand count and
  // current ilvl is eligible for a NEW optimizer session.
  if(oilUseIntent&&!selectedFullVerifiedOil())
    throw Object.assign(Error("ë¬´ê¸° ê¸°ë¦„ ì‚¬ìš©ì´ ì„ íƒë˜ì–´ ìžˆì§€ë§Œ ì´ ì‹œì¦ŒÂ·ì „ë¬¸í™”ì˜ ê²€ì¦ëœ ì „ì²´ ë¬´ê¸° ì¡°í•©ì´ ì—†ìŠµë‹ˆë‹¤. í™˜ê²½ êµ¬ì¶• ë˜ëŠ” ë¯¸ì‚¬ìš©ì„ ì„ íƒí•˜ì„¸ìš”."),{localInputCode:"USER_OIL_LOADOUT_UNVERIFIED"});
  const exactOils={};
  for(const [hand,node] of [["main_hand","optimizer-oil-main-id"],
                            ["off_hand","optimizer-oil-off-id"]]) {
    const input=field(node);
    if(!input)continue;
    if(!/^[1-9][0-9]*$/.test(input))
      throw Object.assign(Error("ê¸°ë¦„ ItemIDëŠ” ì–‘ì˜ ì •ìˆ˜ì—¬ì•¼ í•©ë‹ˆë‹¤."),{localInputCode:"USER_OIL_ID_INVALID"});
    const id=Number(input);
    if(!Number.isSafeInteger(id)||id>999999999)
      throw Object.assign(Error("ê¸°ë¦„ ItemID ë²”ìœ„ê°€ ì˜¬ë°”ë¥´ì§€ ì•ŠìŠµë‹ˆë‹¤."),{localInputCode:"USER_OIL_ID_RANGE_INVALID"});
    if(!controls.oil_hands.includes(hand))
      throw Object.assign(Error("ê¸°ë¦„ ItemIDë¥¼ ì§€ì •í•œ ë¬´ê¸° ì†ë„ ì²´í¬í•´ ì£¼ì„¸ìš”."),{localInputCode:"USER_OIL_HAND_UNSELECTED"});
    exactOils[hand]=id;
  }
  if(Object.keys(exactOils).length&&
     Object.keys(exactOils).length!==controls.oil_hands.length)
    throw Object.assign(Error("ê¸°ë¦„ ItemIDë¥¼ ì§€ì •í•˜ë ¤ë©´ ì„ íƒí•œ ëª¨ë“  ì†ì˜ IDê°€ í•„ìš”í•©ë‹ˆë‹¤."),{localInputCode:"USER_OIL_HAND_IDS_INCOMPLETE"});
  requireSelectedSocketInput();
  const gemSocketTotal=valueInt("season-target-socket-count");
  const specialText=field("season-existing-special-gem-id");
  const userSpecialGem=specialText?Number(specialText):null;
  const flaskText=field("season-selected-flask-id");
  if(flaskText&&!/^[1-9][0-9]*$/.test(flaskText))
    throw Object.assign(Error("ì˜ì•½ IDëŠ” ê²€ì¦ëœ ì–‘ì˜ ì •ìˆ˜ì—¬ì•¼ í•©ë‹ˆë‹¤."),{localInputCode:"USER_FLASK_ID_INVALID"});
  const flaskId=flaskText?Number(flaskText):null;
  if(flaskId!==null&&(!Number.isSafeInteger(flaskId)||flaskId>999999999))
    throw Object.assign(Error("ì˜ì•½ ID ë²”ìœ„ê°€ ìž˜ëª»ëìŠµë‹ˆë‹¤."),{localInputCode:"USER_FLASK_ID_RANGE_INVALID"});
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
    throw Object.assign(Error("ì„¤ì¹˜ ì‹œì¦Œ ê²Œìž„ ë¹Œë“œ í˜•ì‹ì´ ì˜¬ë°”ë¥´ì§€ ì•ŠìŠµë‹ˆë‹¤."),{localInputCode:"USER_INSTALL_BUILD_INVALID"});
  // New runs must not use the packaged v167/v196 browsing catalogue as
  // proof of installed v212/v213 user-selectable physical trinkets.
  if(!verifiedInstalledGearScopeMatchesRun(installedBuild,controls.ilevel))
    throw Object.assign(Error("ìƒˆ ìµœì í™”ì—ëŠ” í˜„ìž¬ ì„ íƒí•œ ë¹Œë“œÂ·ilvlì˜ ê²€ì¦ ì„¤ì¹˜ ìž¥ë¹„ ëª©ë¡ì´ í•„ìš”í•©ë‹ˆë‹¤. ì‹œì¦Œ í™˜ê²½ì„ í™•ì¸Â·êµ¬ì¶•í•œ ë’¤ ìž¥ì‹ êµ¬ë¥¼ ì„ íƒí•´ ì£¼ì„¸ìš”."),{localInputCode:"USER_INSTALL_GEAR_SCOPE_MISMATCH"});
  request.installed_season_game_build=installedBuild;
  // Carry the same installed v212 source already used for the trinket list.
  // The server revalidates this SHA with exact F/gem/O before SimC planning.
  request.installed_manifest_sha256=state.seasonGear.installed_manifest_sha256;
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
  if (!/^[a-f0-9]{20}$/.test(id)) throw Error("ì„¸ì…˜ IDëŠ” 20ìžë¦¬ í•´ì‹œì—¬ì•¼ í•©ë‹ˆë‹¤.");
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
    $("run-label").textContent="ëŒ€ê¸°";
    $("progress-label").textContent="í‰ê°€ 0íšŒ";
    $("progress-pct").textContent="0%";
    $("progress-bar").style.width="0%";
    $("stage-text").textContent="ì´ ì„¸ì…˜ì˜ ìƒíƒœë¥¼ ì¡°íšŒ ì¤‘ìž…ë‹ˆë‹¤.";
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
    USER_SIMC_CONNECTION_REQUIRED:["SimulationCraft","SimulationCraft ì‹¤í–‰ íŒŒì¼ ê²½ë¡œì™€ revisionì„ ë¨¼ì € í™•ì¸í•˜ì„¸ìš”."],
    USER_MANUAL_T_REQUIRED:["ìµœì¢… ìŠ¤íƒ¯ ì´ëŸ‰","ìˆ˜ë™ ìµœì¢… Të¥¼ ìž…ë ¥í•´ì•¼ í•©ë‹ˆë‹¤."],
    USER_MANUAL_T_RANGE_INVALID:["ìµœì¢… ìŠ¤íƒ¯ ì´ëŸ‰","ìˆ˜ë™ ìµœì¢… TëŠ” 1~100000 ë²”ìœ„ì˜ ì •ìˆ˜ì—¬ì•¼ í•©ë‹ˆë‹¤."],
    USER_TRINKETS_REQUIRED:["ìž¥ì‹ êµ¬","ì´ë²ˆ ì‹œì¦Œ ìž¥ì‹ êµ¬ ë‘ ê°œë¥¼ ì„ íƒí•´ì•¼ í•©ë‹ˆë‹¤."],
    USER_FORM_CONSTRAINT_INVALID:["ìž…ë ¥ ì¡°ê±´","í•„ìˆ˜ ìž…ë ¥ ë˜ëŠ” ìˆ˜ì¹˜ ë²”ìœ„ ê²€ì‚¬ê°€ í†µê³¼í•˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤."],
    USER_SPEC_INVALID:["ì „ë¬¸í™”","ì§€ì›ë˜ëŠ” ì „ë¬¸í™”ë¥¼ ì„ íƒí•´ì•¼ í•©ë‹ˆë‹¤."],
    USER_RACE_INVALID:["ì¢…ì¡±","ì´ ì „ë¬¸í™”ì—ì„œ í™•ì¸ëœ ì¢…ì¡±ì„ ì„ íƒí•´ì•¼ í•©ë‹ˆë‹¤."],
    USER_RACE_NOT_APPLICABLE:["ì¢…ì¡±","í˜„ìž¬ ì „ë¬¸í™”ì—ì„œ ì‚¬ìš©í•  ìˆ˜ ìžˆëŠ” ì¢…ì¡±ì„ ì„ íƒí•´ì•¼ í•©ë‹ˆë‹¤."],
    USER_TRINKET_SOURCE_INVALID:["ìž¥ì‹ êµ¬","ì´ë²ˆ ì‹œì¦Œì˜ ìž¥ì‹ êµ¬ í›„ë³´ì— í•´ë‹¹ ì„ íƒì´ ì—†ìŠµë‹ˆë‹¤."],
    USER_GEAR_LEVEL_INVALID:["ì„ íƒ ìž¥ë¹„ ë ˆë²¨","ìž¥ë¹„ ì•„ì´í…œë ˆë²¨ì€ 1~1000ì˜ ì •ìˆ˜ì—¬ì•¼ í•©ë‹ˆë‹¤."],
    USER_GEAR_OPTION_SCOPE_DRIFT:["ì„ íƒ ìž¥ë¹„ ì˜µì…˜","ê¸°ì¡´ ìž¥ë¹„ ì˜µì…˜ì˜ ì›ë³¸ ë¹Œë“œ ë˜ëŠ” ë ˆë²¨ì´ í˜„ìž¬ ì„ íƒê³¼ ì¼ì¹˜í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤."],
    USER_CRAFT_DEFAULT_LEVEL_PENDING:["ì œìž‘ìž¥ë¹„ ë ˆë²¨","í˜„ìž¬ ì‹œì¦Œ ì œìž‘ìž¥ë¹„ ê¸°ë³¸ ë ˆë²¨ì„ í™•ì¸í•˜ì§€ ëª»í–ˆìŠµë‹ˆë‹¤. ì§ì ‘ ìž…ë ¥í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤."],
    USER_CRAFT_FIELDS_REQUIRED:["ìž¥ì‹ ì œìž‘ìž¥ë¹„","ë¶€ìœ„Â·ìž¥ì‹Â·ì œìž‘ ìŠ¤íƒ¯ ë‘ ì¢…ë¥˜ë¥¼ í™•ì¸í•˜ì„¸ìš”."],
    USER_CRAFT_EMBELLISHMENT_SLOT_INVALID:["ìž¥ì‹ ì œìž‘ìž¥ë¹„","í˜„ìž¬ ì„ íƒ ë¶€ìœ„ì˜ ìž¥ì‹ ì›ë³¸ì„ í™•ì¸í•˜ì§€ ëª»í–ˆìŠµë‹ˆë‹¤."],
    JOINT_REQUIRES_V293_CUBIC64:["ì‹¤í–‰ ì„¤ì •","ìžë™ ë°°ì •ì€ ê²½ëŸ‰ ë³´ê³ ì„œ Â· Cubic64 ë°©ì‹ì—ì„œ ì´ìš©í•  ìˆ˜ ìžˆìŠµë‹ˆë‹¤."],
    V106_JOINT_GROUP_AUTO_SCOPE_PENDING:["ì˜ì•½","ìžë™ ë°°ì •ì— í•„ìš”í•œ ì˜ì•½ ìˆ˜ì¹˜ ì¦ê±°ê°€ ë¶€ì¡±í•©ë‹ˆë‹¤. ì›ë³¸ ì¤€ë¹„ë¥¼ í™•ì¸í•˜ê±°ë‚˜ ì˜ì•½ì„ ê³ ì •í•˜ì„¸ìš”."],
    JOINT_GROUP_AUTO_SCOPE_PENDING:["ì˜ì•½","ìžë™ ë°°ì •ì— í•„ìš”í•œ ì˜ì•½ ìˆ˜ì¹˜ ì¦ê±°ê°€ ë¶€ì¡±í•©ë‹ˆë‹¤. ì›ë³¸ ì¤€ë¹„ë¥¼ í™•ì¸í•˜ê±°ë‚˜ ì˜ì•½ì„ ê³ ì •í•˜ì„¸ìš”."],
    JOINT_GROUP_OWNER_SCOPE_PENDING:["ì œìž‘ìž¥ë¹„","ìžë™ ë°°ì •ì— í•„ìš”í•œ ì œìž‘ ìŠ¤íƒ¯ ì›ë³¸ ì¦ê±°ê°€ ë¶€ì¡±í•©ë‹ˆë‹¤. í•´ë‹¹ ìž¥ë¹„ë¥¼ í™•ì¸í•˜ê±°ë‚˜ ê³ ì •í•˜ì„¸ìš”."],
    JOINT_SESSION_FLASK_SOURCE_SCOPE_CHANGED:["ì˜ì•½","ê²€ì¦ëœ ì˜ì•½ í›„ë³´ê°€ ë³€ê²½ë˜ì—ˆìŠµë‹ˆë‹¤. ê¸°ì¡´ ê¸°ë¡ì€ ë³´ì¡´ë˜ë©° ìƒˆ ê³„ì‚° ì¡°ê±´ìœ¼ë¡œ ì‹œìž‘í•´ì•¼ í•©ë‹ˆë‹¤."],
    USER_CRAFT_STATS_DUPLICATE:["ìž¥ì‹ ì œìž‘ìž¥ë¹„","ì œìž‘ ìŠ¤íƒ¯ ë‘ ì¢…ë¥˜ëŠ” ì„œë¡œ ë‹¬ë¼ì•¼ í•©ë‹ˆë‹¤."],
    USER_DUPLICATE_SELECTED_GEAR_SLOT:["ì„ íƒ ìž¥ë¹„ ë¶€ìœ„","ê°™ì€ ë¬¼ë¦¬ì  ìž¥ë¹„ ë¶€ìœ„ì— ë‘ ìž¥ë¹„ë¥¼ ì§€ì •í–ˆìŠµë‹ˆë‹¤."],
    V106_DUPLICATE_SELECTED_GEAR_SLOT:["ì„ íƒ ìž¥ë¹„ ë¶€ìœ„","ê°™ì€ ë¬¼ë¦¬ì  ìž¥ë¹„ ë¶€ìœ„ì— ë‘ ìž¥ë¹„ë¥¼ ì§€ì •í–ˆìŠµë‹ˆë‹¤."],
    V106_SELECTED_SPECIAL_AND_CRAFTED_SLOT_CONFLICT:["ì„ íƒ ìž¥ë¹„ ë¶€ìœ„","íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ì™€ ìž¥ì‹ ì œìž‘ìž¥ë¹„ì˜ ë¶€ìœ„ê°€ ê²¹ì¹©ë‹ˆë‹¤."],
    USER_CRAFT_ITEM_ID_INVALID:["ìž¥ì‹ ì œìž‘ìž¥ë¹„","ì œìž‘ìž¥ë¹„ ItemIDëŠ” 1~999999999ì˜ ì •ìˆ˜ì—¬ì•¼ í•©ë‹ˆë‹¤."],
    USER_INHERENT_CRAFT_SOURCE_PENDING:["ê³ ìœ  ìž¥ì‹","ê³ ìœ  ìž¥ì‹ ì œìž‘ìž¥ë¹„ì˜ ì •í™•í•œ ì›ë³¸ í™•ì¸ì´ í•„ìš”í•©ë‹ˆë‹¤."],
    USER_SPECIAL_EQUIPMENT_INVALID:["íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„","ì„ íƒ ë¶€ìœ„ ë˜ëŠ” ìž¥ë¹„ IDë¥¼ í™•ì¸í•˜ì„¸ìš”."],
    USER_SPECIAL_SOURCE_INVALID:["íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„","ì´ë²ˆ ì‹œì¦Œ íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„ í›„ë³´ì— ì—†ëŠ” ì„ íƒìž…ë‹ˆë‹¤."],
    USER_GEAR_COUNT_EXCEEDED:["ì„ íƒ ìž¥ë¹„","ì„ íƒí•œ ìž¥ë¹„ ìˆ˜ê°€ ì œí•œì„ ì´ˆê³¼í–ˆìŠµë‹ˆë‹¤."],
    USER_TARGET_LEVEL_INVALID:["ëª©í‘œ ì•„ì´í…œë ˆë²¨","ëª©í‘œ ilvlì€ 1~1000 ë²”ìœ„ì—¬ì•¼ í•©ë‹ˆë‹¤."],
    USER_OIL_LOADOUT_UNVERIFIED:["ë¬´ê¸° ê¸°ë¦„","í˜„ìž¬ ì„ íƒì— ë§žëŠ” ê²€ì¦ëœ ì „ì²´ ë¬´ê¸° ì¡°í•©ì„ ì—°ê²°í•˜ì§€ ëª»í–ˆìŠµë‹ˆë‹¤."],
    USER_OIL_ID_INVALID:["ë¬´ê¸° ê¸°ë¦„","ê¸°ë¦„ ItemIDê°€ ì–‘ì˜ ì •ìˆ˜ê°€ ì•„ë‹™ë‹ˆë‹¤."],
    USER_OIL_ID_RANGE_INVALID:["ë¬´ê¸° ê¸°ë¦„","ê¸°ë¦„ ItemID ë²”ìœ„ë¥¼ í™•ì¸í•˜ì„¸ìš”."],
    USER_OIL_HAND_UNSELECTED:["ë¬´ê¸° ê¸°ë¦„","ê¸°ë¦„ IDë¥¼ ì§€ì •í•œ ë¬´ê¸° ì†ì´ ì„ íƒë˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤."],
    USER_OIL_HAND_IDS_INCOMPLETE:["ë¬´ê¸° ê¸°ë¦„","ì„ íƒí•œ ëª¨ë“  ë¬´ê¸° ì†ì˜ ê¸°ë¦„ IDê°€ í•„ìš”í•©ë‹ˆë‹¤."],
    USER_SPECIAL_GEM_ID_INVALID:["íŠ¹ìˆ˜ë³´ì„","íŠ¹ìˆ˜ë³´ì„ ItemIDê°€ ì–‘ì˜ ì •ìˆ˜ê°€ ì•„ë‹™ë‹ˆë‹¤."],
    USER_SOCKET_TOTAL_INVALID:["ë³´ì„ ì†Œì¼“","ì¼ë°˜ë³´ì„ì€ ìµœì†Œ 4ê°œ, íŠ¹ìˆ˜ë³´ì„ í¬í•¨ ì‹œ ì´ 5ê°œ ì´ìƒì´ì–´ì•¼ í•©ë‹ˆë‹¤."],
    USER_FLASK_ID_INVALID:["ì˜ì•½","ê²€ì¦ëœ ì–‘ì˜ ì •ìˆ˜ ì˜ì•½ IDê°€ í•„ìš”í•©ë‹ˆë‹¤."],
    USER_FLASK_ID_RANGE_INVALID:["ì˜ì•½","ì˜ì•½ ID ë²”ìœ„ë¥¼ í™•ì¸í•˜ì„¸ìš”."],
    USER_INSTALL_BUILD_INVALID:["ì‹œì¦Œ í™˜ê²½","ì„¤ì¹˜ ì‹œì¦Œ ê²Œìž„ ë¹Œë“œ í˜•ì‹ì„ í™•ì¸í•˜ì„¸ìš”."],
    USER_INSTALL_GEAR_SCOPE_MISMATCH:["ì‹œì¦Œ í™˜ê²½Â·ìž¥ë¹„ ëª©ë¡","í˜„ìž¬ ë¹Œë“œÂ·ilvlê³¼ ê²€ì¦ ì„¤ì¹˜ ìž¥ë¹„ ëª©ë¡ì˜ ì—°ê²°ì´ ì¼ì¹˜í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤."],
    USER_CRAFT_ITEM_NOT_IN_SOURCE:["ìž¥ì‹ ì œìž‘ìž¥ë¹„","ì§€ì •í•œ ì œìž‘ìž¥ë¹„ IDê°€ í˜„ìž¬ ì§ì—…Â·ë¶€ìœ„ì˜ í›„ë³´ ì›ë³¸ì— ì—†ìŠµë‹ˆë‹¤."],
    USER_CRAFT_SLOT_SOURCE_PENDING:["ìž¥ì‹ ì œìž‘ìž¥ë¹„","í˜„ìž¬ ì§ì—…Â·ë¶€ìœ„ì˜ ì œìž‘ìž¥ë¹„ í›„ë³´ê°€ í™•ì¸ë˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤."],
    USER_COMBINED_EMBELLISHMENT_BLOCKED:["ìž¥ì‹ í•©ê³„Â·ìž¥ì°© ì œí•œ","ì„ íƒ ìž¥ë¹„ì˜ ê¸°ì¡´ ìž¥ì‹ í•©ê³„ ë˜ëŠ” ìž¥ì°© ì œí•œ ê²€ì‚¬ê°€ í†µê³¼í•˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤."],
    USER_OPTIONAL_FOOD_UNVERIFIED:["ìŒì‹","í˜„ìž¬ ì„¤ì¹˜ë³¸ì—ì„œ ìŠ¹ì¸ë˜ì§€ ì•Šì€ ìŒì‹ ì„ íƒìž…ë‹ˆë‹¤."],
    USER_OPTIONAL_POTION_UNVERIFIED:["ë¬¼ì•½","í˜„ìž¬ ì„¤ì¹˜ë³¸ì—ì„œ ìŠ¹ì¸ë˜ì§€ ì•Šì€ ë¬¼ì•½ ì„ íƒìž…ë‹ˆë‹¤."],
    USER_OPTIONAL_AUGMENTATION_UNVERIFIED:["ì¦ê°• ë£¬","í˜„ìž¬ ì„¤ì¹˜ë³¸ì—ì„œ ìŠ¹ì¸ë˜ì§€ ì•Šì€ ì¦ê°• ë£¬ ì„ íƒìž…ë‹ˆë‹¤."],
    USER_SEASON_MODULE_UNVERIFIED:["ì‹œì¦Œ íŠ¹ìˆ˜ ì½˜í…ì¸ ","í˜„ìž¬ SimC ì›ë³¸ì—ì„œ í™•ì¸ë˜ì§€ ì•Šì€ ëª¨ë“ˆ ì„ íƒìž…ë‹ˆë‹¤. ëª¨ë“ˆì„ í™•ì¸í•˜ê±°ë‚˜ ë¯¸ì‚¬ìš©ìœ¼ë¡œ ë³€ê²½í•˜ì„¸ìš”."],
    USER_OPTIONAL_GEM_MODULE_UNVERIFIED:["íŠ¹ìˆ˜ë³´ì„Â·ì‹œì¦Œ ëª¨ë“ˆ","í˜„ìž¬ ì„¤ì¹˜ë³¸ì—ì„œ ìŠ¹ì¸ë˜ì§€ ì•Šì€ ë‹¤ì´ì•„ëª¬ë“œÂ·Omnium ì„ íƒìž…ë‹ˆë‹¤."],
    USER_RUNEFORGE_SELECTION_UNVERIFIED:["ë£¬ë²¼ë¦¬ê¸°","í˜„ìž¬ ì„¤ì¹˜ë³¸Â·ë¬´ê¸° ì†ì˜ ì ìš© ì¡°ê±´ì— ë§žì§€ ì•ŠëŠ” ë£¬ë²¼ë¦¬ê¸°ìž…ë‹ˆë‹¤."],
    UNVERIFIED_ENCHANT_SELECTION_BLOCKED:["ì˜êµ¬ ë§ˆë¶€","í˜„ìž¬ ì„¤ì¹˜ë³¸ì˜ í•´ë‹¹ ë¶€ìœ„ì—ì„œ ìŠ¹ì¸ë˜ì§€ ì•Šì€ ë§ˆë¶€ ì„ íƒìž…ë‹ˆë‹¤."],
    ENCHANT_ONE_PER_PHYSICAL_SLOT_REQUIRED:["ì˜êµ¬ ë§ˆë¶€","ë™ì¼í•œ ìž¥ë¹„ ë¶€ìœ„ì— ì„œë¡œ ë‹¤ë¥¸ ë§ˆë¶€ê°€ ì„ íƒë˜ì—ˆìŠµë‹ˆë‹¤."],
    USER_HISTORICAL_ENCHANT_SCOPE_CONFLICT:["ì˜êµ¬ ë§ˆë¶€","ê¸°ì¡´ ë‹¨ì¼ ë§ˆë¶€ ê²€ì¦ ë²”ìœ„ë¥¼ ë²—ì–´ë‚œ ë™ì‹œ ì ìš©ìž…ë‹ˆë‹¤."],
    USER_OFFHAND_ENCHANT_NOT_APPLICABLE:["ë³´ì¡°ë¬´ê¸° ë§ˆë¶€","í˜„ìž¬ ëŒ€í‘œ ë¬´ê¸° êµ¬ì„±ì—ëŠ” ë§ˆë²•ë¶€ì—¬ ê°€ëŠ¥í•œ ë‘ ë²ˆì§¸ ë¬´ê¸°ê°€ ì—†ìŠµë‹ˆë‹¤."],
    USER_WEAPON_ENCHANT_RUNEFORGE_CONFLICT:["ë¬´ê¸° ë§ˆë¶€Â·ë£¬ë²¼ë¦¬ê¸°","ê°™ì€ ë¬´ê¸°ì— ì¼ë°˜ ë§ˆë¶€ì™€ ë£¬ë²¼ë¦¬ê¸°ë¥¼ ë™ì‹œì— ì„ íƒí–ˆìŠµë‹ˆë‹¤."]
  };
  const code=Object.hasOwn(localChecks,err?.localInputCode)?err.localInputCode:
    /^[A-Z][A-Z0-9_]{2,120}$/.test(err?.message||"")?err.message:null;
  const stages={
    SCOPE_INPUT:["í™˜ê²½ ìš”ì²­ ì¡°ê±´","ë¹Œë“œÂ·ì•„ì´í…œë ˆë²¨Â·ì„¤ì¹˜ë³¸Â·ì˜ì•½Â·G ê¸°ì¤€ ì¤‘ ìž…ë ¥ ë²”ìœ„ê°€ ë§žì§€ ì•ŠìŠµë‹ˆë‹¤."],
    INSTALLED_SOURCE_DIRECTORY:["ê¸°ì¡´ ì‹œì¦Œ ì›ë³¸ í´ë”","í•´ë‹¹ ë¹Œë“œì˜ ê²€ì¦ ì›ë³¸ ë””ë ‰í„°ë¦¬ê°€ ì—†ìŠµë‹ˆë‹¤."],
    INSTALLED_ENVIRONMENT:["ê²€ì¦ ì„¤ì¹˜ë³¸ ì¡°íšŒ","ì„ íƒ SHAÂ·ë¹Œë“œÂ·ilvlÂ·G ê¸°ì¤€ì˜ ì„¤ì¹˜ë³¸ ê²€ì¦ì´ í†µê³¼í•˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤."],
    INSTALL_OR_PROFILE_RECEIPT:["ì„¤ì¹˜Â·ì €ìž¥ í”„ë¡œí•„ ì˜ìˆ˜ì¦","v212 ì„¤ì¹˜ ì˜ìˆ˜ì¦ ë˜ëŠ” v113 ì €ìž¥ í”„ë¡œí•„ì„ í™•ì¸í•  ìˆ˜ ì—†ìŠµë‹ˆë‹¤."],
    INSTALL_MANIFEST_IDENTITY:["ì„¤ì¹˜ ì›ë³¸ ì •í•©ì„±","ì„¤ì¹˜ ì˜ìˆ˜ì¦ì˜ ë´‰ì¸Â·ë¹Œë“œÂ·ilvlÂ·G ê¸°ì¤€ ê²€ì¦ì´ í†µê³¼í•˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤."],
    FLASK_OR_OIL_PHYSICAL_IDENTITY:["ì˜ì•½Â·ê¸°ë¦„ ì›ë³¸","ì˜ì•½ ItemIDÂ·F ë˜ëŠ” ê¸°ë¦„ ë¯¸ì‚¬ìš© ì¡°ê±´ì´ ì›ë³¸ê³¼ ë§žì§€ ì•ŠìŠµë‹ˆë‹¤."],
    SAVED_PROFILE_INPUTS:["ì €ìž¥ëœ SimC í”„ë¡œí•„","v113 ì‹¤í–‰ í”„ë¡œí•„ ì›ë³¸ ìž…ë ¥ì´ ê²€ì¦ë˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤."],
    FOUR_GEM_LAYOUT:["ì¼ë°˜ ë³´ì„ ë°°ì¹˜","ê¸°ë³¸ ë³´ì„ 4ê°œì˜ ì›ë³¸ ë°°ì¹˜ê°€ ê²€ì¦ë˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤."],
    OIL_FIXED_BUDGET:["ê¸°ë¦„ ê³ ì • O","ê¸°ë¦„ ë¯¸ì‚¬ìš©ì˜ O=0 ì¦ê±°ë¥¼ í™•ì¸í•˜ì§€ ëª»í–ˆìŠµë‹ˆë‹¤."],
    GJFO_TOTAL_CONSISTENCY:["ì˜ˆì‚° G/J/F/OÂ·B/T","ì›ë³¸ê³¼ ìž¬ì‚¬ìš© ì˜ìˆ˜ì¦ì˜ ì˜ˆì‚° ë˜ëŠ” B/T íšŒê³„ê°€ ì¼ì¹˜í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤."],
    UNCLASSIFIED_ORIGINAL:["ë‚´ë¶€ ê²€ì¦ ë‹¨ê³„ ë¯¸í™•ì •","ì„œë²„ ì‘ë‹µë§Œìœ¼ë¡œ ì²« ë‚´ë¶€ ì›ì¸ì„ ì•Œ ìˆ˜ ì—†ìŠµë‹ˆë‹¤."]
  };
  let step,problem,next;
  if(Object.hasOwn(localChecks,code)){
    [step,problem]=localChecks[code];
    if(Object.hasOwn(slotNames,err?.localInputSlot))step+=" Â· "+slotNames[err.localInputSlot];
    next="í•´ë‹¹ í•­ëª©ì˜ í™˜ê²½ì„ ìž¬í™•ì¸í•˜ê±°ë‚˜ ìŠ¹ì¸ëœ ì„ íƒ(ë¯¸ì‚¬ìš© í¬í•¨)ìœ¼ë¡œ ë³€ê²½í•˜ì„¸ìš”. ìƒˆ ê³„ì‚°ì€ ì‹œìž‘í•˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤.";
    if(code==="USER_SOCKET_TOTAL_INVALID"||code==="USER_SPECIAL_GEM_ID_INVALID")
      next="ê°•í™” ë° ì†Œëª¨í’ˆ â†’ ì „ì²´ ì†Œì¼“ ìˆ˜Â·íŠ¹ìˆ˜ë³´ì„ì„ í™•ì¸í•˜ì„¸ìš”. ì¼ë°˜ë³´ì„ 4ê°œë¥¼ ìœ ì§€í•˜ë ¤ë©´ íŠ¹ìˆ˜ë³´ì„ í¬í•¨ 5ê°œ ì´ìƒì´ í•„ìš”í•©ë‹ˆë‹¤. ì‹œì¦Œ ìž¬êµ¬ì¶•ì€ í•„ìš”í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
    if(["USER_CRAFT_ITEM_NOT_IN_SOURCE","USER_CRAFT_ITEM_ID_INVALID"].includes(code))
      next="ê°•í™” ë° ì†Œëª¨í’ˆ â†’ í•´ë‹¹ ìž¥ì‹ì˜ ì œìž‘ìž¥ë¹„ ItemIDë§Œ ë¹„ìš°ë©´ í˜„ìž¬ í›„ë³´ì—ì„œ ìžë™ ì„ íƒí•©ë‹ˆë‹¤. ì •í™•í•œ IDë¥¼ ì§ì ‘ ìž…ë ¥í•  ìˆ˜ë„ ìžˆìŠµë‹ˆë‹¤. ë¶€ìœ„Â·ìž¥ì‹Â·ìŠ¤íƒ¯ì€ ìœ ì§€í•˜ì„¸ìš”. ì‹œì¦Œ ìž¬êµ¬ì¶•ì€ í•„ìš”í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
    if(["USER_DUPLICATE_SELECTED_GEAR_SLOT","V106_DUPLICATE_SELECTED_GEAR_SLOT",
        "V106_SELECTED_SPECIAL_AND_CRAFTED_SLOT_CONFLICT"].includes(code)){
      const conflict=selectedPhysicalSlotConflict();
      if(conflict)problem=conflict.message;
      next="ì¤‘ë³µ ë¶€ìœ„ë§Œ ë³€ê²½í•˜ê±°ë‚˜ ì„ íƒ í•´ì œí•˜ì„¸ìš”. ê°™ì€ ìž¥ì‹ ì¢…ë¥˜ë¥¼ ì„œë¡œ ë‹¤ë¥¸ ë¶€ìœ„ì— ì‚¬ìš©í•˜ëŠ” ê²ƒì€ ê°€ëŠ¥í•©ë‹ˆë‹¤. ì‹œì¦Œ ìž¬êµ¬ì¶•ì€ í•„ìš”í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
    }
  }else if(code==="B8_SELECTED_G_L_PREFLIGHT_BLOCKED"){
    step="ì„ íƒ ìž¥ë¹„Â·ìµœì¢… CHMV ì˜ˆì‚°";
    problem="ì„ íƒ íŠ¹ìˆ˜íš¨ê³¼ ìž¥ë¹„Â·ì œìž‘ìž¥ë¹„ì˜ ì •ì  rating ë° ìµœì¢… ì˜ˆì‚° ì •í•© ê²€ì‚¬ì—ì„œ ì°¨ë‹¨ëìŠµë‹ˆë‹¤.";
    next="í˜„ìž¬ ì„ íƒê³¼ ê¸°ì¡´ í™˜ê²½ì„ ìœ ì§€í•˜ê³  ìµœì í™” ì˜¤ë¥˜ ì§„ë‹¨ì„ ë³µì‚¬í•˜ì„¸ìš”. í•˜ìœ„ í™•ì¸ ì½”ë“œë¡œ ì›ì¸ì„ êµ¬ë¶„í•©ë‹ˆë‹¤. ìž„ì˜ì˜ ìž¥ë¹„ í•´ì œë‚˜ ì‹œì¦Œ ìž¬êµ¬ì¶•ì´ í•´ê²°ì±…ì´ë¼ê³  ë‹¨ì •í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
  }else if(code==="FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING"){
    step="ìµœì¢… ìž¥ë¹„ ë³´ì„ ì†Œì¼“";
    const last=err.socketCapacity?.attempts?.at(-1);
    const available=last?.reachable_socket_counts;
    problem=last&&available?.length?
      "ìš”ì²­ "+last.requested_socket_total+"ê°œ Â· í˜„ìž¬ ì›ë³¸ì—ì„œ í™•ì¸í•œ ìµœëŒ€ ì¡°í•© "+Math.max(...available)+"ê°œ. ê²Œìž„ì˜ ì‹¤ì œ ì†Œì¼“ ì œí•œì„ í™•ì •í•œ ê²ƒì€ ì•„ë‹™ë‹ˆë‹¤.":
      "ìµœì¢… ìž¥ë¹„ì˜ ì†Œì¼“ êµ¬ì„±ì„ ì›ë³¸ì—ì„œ í™•ì¸í•˜ì§€ ëª»í–ˆìŠµë‹ˆë‹¤.";
    next="ìµœì í™” ì˜¤ë¥˜ ì§„ë‹¨ì„ ë³µì‚¬í•´ ì£¼ì„¸ìš”. ê¸°ì¡´ ì„¤ì •ì´ë‚˜ ì†Œì¼“ ìˆ˜ë¥¼ ë³€ê²½í•  í•„ìš”ëŠ” ì—†ìŠµë‹ˆë‹¤.";
  }else if(code==="EXISTING_INSTALLED_BUDGET_SOURCE_NOT_VERIFIED"){
    [step,problem]=stages[err.safeCheck]||stages.UNCLASSIFIED_ORIGINAL;
    next="í•´ë‹¹ ì„¤ì¹˜ë³¸ì˜ ì›ë³¸Â·ìž…ë ¥ ì¡°ê±´ì„ í™•ì¸í•˜ì„¸ìš”. ìƒˆ Nativeë‚˜ ì‹œì¦Œ ìž¬êµ¬ì¶•ì€ ìžë™ ì‹¤í–‰í•˜ì§€ ì•ŠìŠµë‹ˆë‹¤.";
  }else if(code==="EXISTING_INSTALLED_BUDGET_SCOPE_INVALID"){
    [step,problem]=stages.SCOPE_INPUT;
    next="ê¸°ì¡´ í™˜ê²½ ì„ íƒê³¼ ë¹Œë“œÂ·ì•„ì´í…œë ˆë²¨Â·ì˜ì•½ì„ í™•ì¸í•˜ì„¸ìš”.";
  }else if(["EXISTING_INSTALLED_GEAR_SOURCE_NOT_READY",
             "VERIFIED_FLASK_EXACT_INSTALLED_GEAR_UNAVAILABLE"].includes(code)){
    step="ë™ì¼ ì„¤ì¹˜ë³¸ ìž¥ë¹„ ëª©ë¡ ì—°ê²°";
    problem="ì˜ˆì‚° ì¡°íšŒ ì´í›„ ê°™ì€ SHAì˜ ìž¥ë¹„ í›„ë³´ë¥¼ ì—°ê²°í•˜ì§€ ëª»í–ˆìŠµë‹ˆë‹¤.";
    next="í˜„ìž¬ ì„ íƒí•œ ê²€ì¦ í™˜ê²½ì˜ ìž¥ë¹„ ëª©ë¡ì„ ë‹¤ì‹œ í™•ì¸í•˜ì„¸ìš”.";
  }else if(code==="EXISTING_INSTALLED_BUDGET_RECEIPT_MISMATCH"){
    step="ì„œë²„ ì˜ˆì‚° ì‘ë‹µ ê²€ì¦";
    problem="ì›ë³¸ ìŠ¹ì¸Â·SHAÂ·ë¹Œë“œÂ·ilvlÂ·ì˜ì•½Â·G ê¸°ì¤€ì˜ ì‘ë‹µ ì •í•©ì´ ë§žì§€ ì•ŠìŠµë‹ˆë‹¤.";
    next="ì‘ë‹µ ê·¼ê±° í™•ì¸ ì „ ì˜ˆì‚°ì„ ì‚¬ìš©í•˜ì§€ ë§ˆì„¸ìš”.";
  }else if(code==="EXISTING_INSTALLED_BUDGET_SCOPE_CHANGED"||
    (err?.message||"").includes("ê²€ì¦ ìš”ì²­ ì¤‘ ì„ íƒ ì¡°ê±´ì´ ë³€ê²½")){
    step="ì¡°íšŒ ì¤‘ ìž…ë ¥ ë³€ê²½";
    problem="ê²€ì¦ ìš”ì²­ ë„ì¤‘ ìž…ë ¥ì´ ë°”ë€Œì–´ ì´ì „ ì‘ë‹µì„ ì ìš©í•˜ì§€ ì•Šì•˜ìŠµë‹ˆë‹¤.";
    next="í˜„ìž¬ ì¡°ê±´ìœ¼ë¡œ ë‹¤ì‹œ í•œ ë²ˆ ê²€ì¦Â·ì¤€ë¹„í•˜ì„¸ìš”.";
  }else if(code==="SELECTED_GEAR_AND_PERMANENT_ENCHANT_RUNTIME_BINDING_PENDING"){
    step="ì„ íƒ ìž¥ë¹„Â·ìž¥ì‹ê³¼ ì˜êµ¬ ë§ˆë¶€ ë™ì‹œ ì ìš©";
    problem="í˜„ìž¬ í”„ë¡œê·¸ë÷nýÙ¼­zÊ&ŠÛ^u½ÝÌƒ®ÎÓ²V ƒ²‚²z—²3²^@ƒ²‚²z—¶Vpƒ®Jƒ²z³².s®>¶Vc²ã²jP¸€ˆ¬(€€€€€€‹²‚²z”ƒ²ÇªÎ×²v A$ƒ²‚GªÞðƒªÚ3¶VpƒªÊ²šwªÎðƒ®.“®–Ó®¦À°ƒ²Ös².€ƒ².s²š0ƒ²nC®Îã²vÐƒ²V²žƒ²’®æ®Bc²ž ƒ²V+²Vc²vƒ²"c®>ƒ²z#²*×®.#®.¸ˆ°(€€€…Ñ¥½¸è‰É•‘•¹Ñ¥…±Ìˆ±‰ÕÑÑ½¸è‰A$ƒ²vã²šw²‚W®ÎÐƒ²“²‚Tƒ²^ÓªâÀˆ(€ôì(€¥˜¡Í½ÕÉ”¹ÍÑ…ÑÕÌôôô‰M%5}A%99}IY%M%=9}9=Q}Y%1	1}A9%9‰ñð(€€€€É•Í½±ÕÑ¥½¸¹ÍÑ…ÑÕÌôôô‰M%5}M=UI}=55%Q}9=Q}eQ}IM=1Y	1}A9%9‰ñð(€€€€½‘•Ì¹¥¹±Õ‘•Ì ‰XÈÄÙ}M=UI}IY%M%=9}!%9Q}%9Y1%ˆ¤¥É•ÑÕÉ¸ì(€€€­¥¹è‰Í¥µŒˆ±Ñ¥Ñ±”è‰M¥µƒ²nC®Îã²vƒªÎƒ²‚W¶V€¥ÐÉ•Ù¥Í¥½»²vÐƒ¶fW²vã®Bc²ž ƒ²V+²Vc²*×®.#®.¸ˆ°(€€€‘•Ñ…¥°è‹².“¶Z'¶23²vðƒªÊ÷®†s²f ƒ²‚W¶fW¶Vp¥ÐÉ•Ù¥Í¥½»²vƒ²z®‚—¶VcªÎ€ƒŠaM¥µƒ²^ÃªÊÀƒ¶fW²vã
ß²‚²z—Šg²vƒ®"®–Ó²ã²jP¸€ˆ¬(€€€€€€‹²‚²z—®BpÉ•Ù¥Í¥½»²v ƒ²zC®>g²ró®†pƒªÊ3²zƒ®æ3®Ns²f ƒ²vó²æc¶Vs®.“ªÎ€ƒ²vã²šw®Bc®*PƒªÂK²vÐƒ²V®.g®.#®.¸ˆ°(€€€…Ñ¥½¸è‰Í¥µŒˆ±‰ÕÑÑ½¸è‰M¥µƒªÊ÷®†s
ÝÉ•Ù¥Í¥½¸ƒ¶fW²vã¶VcªâÀˆ(€ôì(€¥˜¡É•Í½±ÕÑ¥½¸¹ÍÑ…ÑÕÌôôô‰M%5}M=UI}=55%Q}IM=1UQ%=9}A9%9‰ñð(€€€€Í½ÕÉ”¹ÍÑ…ÑÕÌôôô‰M%5}%IMQ}AIQe}M=UI}=11Q%=9}A9%9ˆ¥ì(€€€½¹ÍÐÍ•Ñ	½¹ÕÍ!•…‘•É%ÍÍÕ”õ½‘•Ì¹¥¹±Õ‘•Ì ‰XÈÈå}MQ}	=9UM}	U%1}=I}!I}5%M5Q ˆ¤ì(€€€É•ÑÕÉ¸ì(€€€€€­¥¹è‰Í¥µŒµÍ½ÕÉ”ˆ°(€€€€€Ñ¥Ñ±”éÍ•Ñ	½¹ÕÍ!•…‘•É%ÍÍÕ”ü(€€€€€€€€‰M¥µƒ²ã¶*àƒ¶j£ªÎðƒ²nC®Îã²v`ƒ®æ3®Npƒ²‚W®ÎÓ®–ðƒ¶fW²vã¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ˆè(€€€€€€€€‰M¥µƒªÎ×².tƒ²nC®Îàƒ²vó®Ú®–ðƒ¶fW²vã¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ˆ°(€€€€€‘•Ñ…¥°è¡Í•Ñ	½¹ÕÍ!•…‘•É%ÍÍÕ”ü(€€€€€€€€‹²ã¶*àƒ¶j£ªÎðƒ®6Ã²vÓ¶Ã²v`ƒ®æ3®Npƒ²‚W®ÎÐƒ®bC®*Pƒ²nC®Îàƒ¶^“®6PƒªÊ²šw²vÐƒ²’G®.£®BC²*×®.#®.¸€ˆ¬(€€€€€€€€‹ªÊ3²zƒ®æ3®Npƒ®Ú#²vó²æcªÂ ƒ¶fW²‚W®BpƒªÊ²v ƒ²V®.g®.#®.¸€ˆè(€€€€€€€€‹²jS²Ê·¶VpM¥µ¥ÐÉ•Ù¥Í¥½»²v`ƒªÎ×².tƒ²nC®Îã²vƒ¶fW²vã¶Vc®*Pƒ²’Dƒ®²ã²‚sªÂ ƒ®Âs²w¶Z#²*×®.#®.¸€ˆ¤¬(€€€€€€€€‹®¢ó²‚ M¥µƒ²^ÃªÊÀƒ²¶s²f ¥ÐÉ•Ù¥Í¥½»²vƒ¶fW²vã¶Vc²ã²jP¸€ˆ¬(€€€€€€€€‹²nC®Îàƒ²‚GªÞó²vÓ®
`ƒ¶^“®6Pƒ®²ã²‚s®vó®¦Ðƒ²b³®ÂS®–àƒ®Ê²‚²vƒ²“²æc¶VÓ®>ƒ¶VÓªÊÃ®Bc²ž ƒ²V+²vƒ²"`ƒ²z#²*×®.#®.¸€ˆ¬(€€€€€€€€‹ªÞàƒªÊ÷²jÀƒ²V®z`ƒ²ž®. ƒ²b²"c²šw²ró®†pƒ²nC®Îàƒ²"c²žDƒ®.£ªÎ®–ðƒ¶fW²vã¶VÓ²Vðƒ¶V§®.#®.¸ˆ¬(€€€€€€€€¡Í…™”¡™¥ÉÍÐ¤üˆƒ
ÜƒªâÃ²"€ƒ²ž®. è€ˆ­Í…™”¡™¥ÉÍÐ¤èˆˆ¤°(€€€€€…Ñ¥½¸è‰Í¥µŒˆ±‰ÕÑÑ½¸è‰M¥µƒ²^ÃªÊÀƒ²¶pƒ¶fW²vã¶VcªâÀˆ(€€€ôì(€ô(€¥˜¡½‘•Ì¹¥¹±Õ‘•Ì ‰XÈÄÙ}IM!}]=}M=UI}Q!}U9Y%1	1ˆ¥ñð(€€€€½‘•Ì¹¥¹±Õ‘•Ì ‰XÈÄÙ}IM!}]=}M=UI}Q%5=UPˆ¤¥É•ÑÕÉ¸ì(€€€­¥¹è‰¹•ÑÝ½É¬ˆ±Ñ¥Ñ±”è‹².s²š0Èƒ²nC®Îàƒ²"c²žDƒ²’Dƒ®“¶*ã²n3¶°ƒ²b“®–cªÂ ƒ®Âs²w¶Z#²*×®.#®.¸ˆ°(€€€‘•Ñ…¥°è‰]…¼ƒ²nC®Îàƒ²†Ã¶j3ªÂ ƒ².“¶2£¶Z#²*×®.#®.¸ƒ²^ÃªÊÀƒ²¶s²f ƒ²vG®.×²vƒ¶fW²vã¶Vpƒ®Jƒ²z³².s®>¶Vc²ã²jP¸€ˆ¬(€€€€€€‹²vÓ®¾àƒªÊ²šw®BpƒªÂg²v ƒ².s²š0ƒ²nC®Îã²v ƒªÞã®2®†pƒ²rƒ²ž®B§®.#®.¸ˆ°(€€€…Ñ¥½¸è‰É•ÑÉäˆ±‰ÕÑÑ½¸è‹².s²š0ƒ²nC®Îàƒ®.“².pƒ¶fW²vàˆ(€ôì(€¥˜¡•ÉÉ½É½‘”ôôô‰XÈÄÙ}U9EU1%%}5U1Q%A1}%9MQ11})}YI%9QM}M1Q}aQ}M!ˆ¤(€€€É•ÑÕÉ¸í­¥¹è‰Í•±•Ñ¥½¸ˆ±Ñ¥Ñ±”è‹¶b²z°ƒ².s²š0ƒ¶fcªÊ÷²vƒ²zC®>g²ró®†pƒ²^ÃªÊÃ¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ˆ°(€€€‘•Ñ…¥°è‹²Ös²‚¶fPƒ¶fS®¦Ó²^C²pƒ²
³²j§¶V€ƒ²b²V÷²vƒ²ƒ¶w¶Vc²ã²jP¸ƒ®>g²vó¶Vpƒ²†ÃªÆÓ²v`ƒ²nC®Îàƒ²Ú§®>3²v €ˆ¬(€€€€€€‹®
Ó®Ú ƒ²‚W¶V§²Äƒ¶fW²vã²vÐƒ¶V²jS¶Vc®¦Àƒ²z²vc²v`ƒªÂK²vƒ²‚²j§¶Vc²ž ƒ²V+²*×®.#®.¸ˆ°(€€€…Ñ¥½¸è‰½ÁÑ¥µ¥é•Èˆ±‰ÕÑÑ½¸è‹²b²Vôƒ²ƒ¶tƒ¶fS®¦Ðƒ²^ÓªâÀ‰ôì(€½¹ÍÐÑ¥•É%ÍÍÕ”õÑ¥•ÉM½ÕÉ•…¥±ÕÉ•Ù¥‘•¹”¡‘…Ñ„¤ü¹™¥ÉÍÑ}Õ¹™¥¹¥Í¡•ì(€¥˜¡Ñ¥•É%ÍÍÕ”¥É•ÑÕÉ¸ì(€€€­¥¹è‰Í½ÕÉ”ˆ°(€€€Ñ¥Ñ±”è‹®2¶Fpƒ¶.Ã²ZÐƒ²nC®Îàƒ²’®æƒ®ÎÓ®–`ƒ
Ü€ˆ­Ñ¥•É%ÍÍÕ”¹±…‰•°°(€€€‘•Ñ…¥°è¡Ñ¥•É%ÍÍÕ”¹ÍÑ…ÑÕÌü(€€€€€€‹²Ös²Ò ƒ®¾ã²f®Ž0ƒ®.£ªÎè€ˆ­Ñ¥•É%ÍÍÕ”¹±…‰•°¬ˆ¸€ˆ¬(€€€€€€‹²¶pè€ˆ­Ñ¥•É%ÍÍÕ”¹ÍÑ…ÑÕÌ¬¡Ñ¥•É%ÍÍÕ”¹É•…Í½¸üˆƒ
Üƒ²nC²vàƒ²öS®Npè€ˆ­Ñ¥•É%ÍÍÕ”¹É•…Í½¸èˆˆ¤¬ˆ¸€ˆè(€€€€€€‹²vÐƒ®.£ªÎ²v`ƒªÖ³²ÊÓ²‚²vàƒ²nC²vã²v ƒ²s®Êƒ²vG®.×²^@ƒªâÃ®†w®Bc²ž ƒ²V+²Vc²*×®.#®.¸€ˆ¤¬(€€€€€€‹²vÐƒ®V3®²ã²^@½(½½?²f ALƒªÎ²
Ã²vÐƒ²ž¶Z'®Bc²ž ƒ²V+²Vc²*×®.#®.¸ƒªâÃ²†Ðƒ²zC®Ž3®–ðƒ²rƒ²ž¶VcªÎ€ƒ²Ê¬ƒ²nC²vàƒ²ž®. ƒ²b²"c²šw²vƒ®Î×²
³¶VÐƒ²‚®.³¶Vc²ã²jP¸€ˆ¬(€€€€€€‰M¥µƒ²z³²“²æc®
`ƒ²êC².pƒ²
·²‚s®–ðƒ®¢ó²‚ ƒ¶V€ƒ¶V²jS®*Pƒ²^²*×®.#®.¸ˆ°(€€€…Ñ¥½¸è‰‘¥…¹½ÍÑ¥Œˆ±‰ÕÑÑ½¸è‹²Ê¬ƒ²nC²vàƒ²ž®. ƒ²b²"c²štƒ®Î×²
°ˆ(€ôì(€½¹ÍÐ…‰Í•¹ÐõÉÉ…ä¹¥ÍÉÉ…ä¡½µÁ¥±•È¹µ¥ÍÍ¥¹œ¤ý½µÁ¥±•È¹µ¥ÍÍ¥¹œémtì(€¥˜¡…‰Í•¹Ð¹±•¹Ñ ¥É•ÑÕÉ¸ì(€€€­¥¹è‰Í½ÕÉ”ˆ±Ñ¥Ñ±”è‹².s²š0ƒ²nC®Îàƒ²z®‚”€ˆ­…‰Í•¹Ð¹±•¹Ñ ¬‹²Š²vÐƒ²V²žƒ¶fW®ÎÓ®Bc²ž ƒ²V+²Vc²*×®.#®.¸ˆ°(€€€‘•Ñ…¥°è‹¶n²4A9%9²v ƒ²^Ã²ƒ²ž®.£²vÓ®¦ÀƒªÂªÂ²v`ƒ²
³²j§²z@ƒ²z®‚”ƒ²b“®–cªÂ ƒ²V®.g®.#®.¸€ˆ¬(€€€€€€‹¶b²z°ƒ®ÎÓªÎƒ²s®ž3²ró®†pƒ²Ös²Ò ƒ².“¶2£ªÂ ƒ®Ê²‚
ßªÚ3¶Vs
ß²nC®ÎàƒªÎ×ªÂpƒ²ž²^Àƒ²’Dƒ®²Ó²^²vã²ž®*Pƒ¶fW²‚W®Bc²ž ƒ²V+²Vc²*×®.#®.¸€ˆ¬(€€€€€€‹²ž®. ƒ²b²"c²šw²^C²pƒ²Ös²Ò ƒ²nC®Îàƒ²¶s®–ðƒ¶fW²vã¶VÐƒ²Žó²ã²jP¸ˆ°(€€€…Ñ¥½¸è‰‘¥…¹½ÍÑ¥Œˆ±‰ÕÑÑ½¸è‹²Ê¬ƒ²nC²vàƒ²ž®. ƒ²b²"c²štƒ®Î×²
°ˆ(€ôì(€¥˜¡•ÉÉ½É½‘•ññ‘…Ñ„¥É•ÑÕÉ¸ì(€€€­¥¹è‰Õ¹­¹½Ý¸ˆ±Ñ¥Ñ±”è‹¶fcªÊôƒªÖ³²ÚW²vƒ²f®Ž3¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ƒ²nC²vàƒ¶fW²vã²vÐƒ¶V²jS¶V§®.#®.¸ˆ°(€€€‘•Ñ…¥°è‹¶fW²vã®Bpƒ²Ê¬ƒ².“¶2 ƒ²öS®NsªÂ ƒ²^²ró®¾®†pƒ¶*ç²‚Tƒ®Ê²‚ƒ®ÎªÊ÷²vÓ®
`ƒ²z³²“²æc®–ðƒ²ž².s¶Vc²ž ƒ²V+²*×®.#®.¸€ˆ¬(€€€€€€‹²ž®. ƒ²b²"c²šw²^@ƒ¶>³¶V£®Bpƒ²¶s®–ðƒ¶fW²vã¶VcªÎ€ƒ¶V²jS¶Vpƒ²nC®Îã®ž0ƒ®ÎÓ²f¶VÓ²Vðƒ¶V§®.#®.¸ˆ°(€€€…Ñ¥½¸è‰‘¥…¹½ÍÑ¥Œˆ±‰ÕÑÑ½¸è‹²ž®. ƒ²b²"c²štƒ®Î×²
°ˆ(€ôì(€É•ÑÕÉ¸¹Õ±°ì)ô)±•ÐÍ•…Í½¹	Õ¥±‘I•µ•‘åÑ¥½¸ô‰‘¥…¹½ÍÑ¥Œˆì)™Õ¹Ñ¥½¸‘¥ÍÁ±…åM•…Í½¹	Õ¥±‘I•½Ù•Éä¡Á±…¸¤ì(€½¹ÍÐ¹½‘”ô ‰Í•…Í½¸µ‰Õ¥±µÉ•µ•‘äˆ¤ì(€¹½‘”¹¡¥‘‘•¸ô…Á±…¸ì(€Í•…Í½¹	Õ¥±‘I•µ•‘åÑ¥½¸õÁ±…¸ü¹…Ñ¥½¹ñð‰‘¥…¹½ÍÑ¥Œˆì(€¥˜ …Á±…¸¥É•ÑÕÉ¸ì(€€ ‰Í•…Í½¸µ‰Õ¥±µÉ•µ•‘äµÑ¥Ñ±”ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÁ±…¸¹Ñ¥Ñ±”ì(€€ ‰Í•…Í½¸µ‰Õ¥±µÉ•µ•‘äµ‘•Ñ…¥°ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÁ±…¸¹‘•Ñ…¥°ì(€€ ‰Í•…Í½¸µ‰Õ¥±µÉ•µ•‘äµ…Ñ¥½¸ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÁ±…¸¹‰ÕÑÑ½¸ì)ô)™Õ¹Ñ¥½¸Á•É™½ÉµM•…Í½¹	Õ¥±‘I•½Ù•Éä ¤ì(€¥˜¡Í•…Í½¹	Õ¥±‘I•µ•‘åÑ¥½¸ôôô‰Í¥µŒˆ¥ì(€€€Õ¥‘•M•ÑÑ¥¹Í%¹Ñ•¹Ðô‰Í¥µŒˆì(€€€ÍÝ¥Ñ¡Y¥•Ü ‰Í•ÑÑ¥¹Ìˆ¤ì(€€€€ ‰Í¥µŒµ…ÕÑ¼µÁÉ•Á…É”µ‰Ñ¸ˆ¤¹™½ÕÌ ¤ì(€õ•±Í”¥˜¡Í•…Í½¹	Õ¥±‘I•µ•‘åÑ¥½¸ôôô‰É•‘•¹Ñ¥…±Ìˆ¥ì(€€€ÍÝ¥Ñ¡Y¥•Ü ‰Í•ÑÑ¥¹Ìˆ¤ì(€€€€ ‰Í•…Í½¸µÉ•‘•¹Ñ¥…±ÌµÁ…¹•°ˆ¤¹½Á•¸õÑÉÕ”ì(€€€€ ‰Í½ÕÉ”µÉ•‘•¹Ñ¥…±ÌµÍÑ…ÑÕÌˆ¤¹ÍÉ½±±%¹Ñ½Y¥•Ü¡í‰±½¬è‰•¹Ñ•È‰ô¤ì(€€€€ ‰Í½ÕÉ”µ‰±¥éé…Éµ¥ˆ¤¹™½ÕÌ ¤ì(€õ•±Í”¥˜¡Í•…Í½¹	Õ¥±‘I•µ•‘åÑ¥½¸ôôô‰½ÁÑ¥µ¥é•Èˆ¥ì(€€€ÍÝ¥Ñ¡Y¥•Ü ‰½ÁÑ¥µ¥é•Èˆ¤ì(€€€‘•Í¥¹M•ÑQ…Í¬ ‰•¹¡…¹”ˆ¤ì(€€€€ ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ¤¹™½ÕÌ ¤ì(€õ•±Í”¥˜¡Í•…Í½¹	Õ¥±‘I•µ•‘åÑ¥½¸ôôô‰É•ÑÉäˆ¥ì(€€€Õ¥‘•M•ÑÑ¥¹Í%¹Ñ•¹Ðô‰Í•…Í½¸ˆíÍÝ¥Ñ¡Y¥•Ü ‰Í•ÑÑ¥¹Ìˆ¤ì(€€€€ ‰Í•…Í½¸µ‰Õ¥±µ‰Ñ¸ˆ¤¹™½ÕÌ ¤ì(€€€€¼¼UÍ•È•áÁ±¥¥Ñ±ä±¥­ÌÑ¡”½É¥¥¹…°‰Õ¥±‰ÕÑÑ½¸Ñ¼É•ÑÉäì¹¼(€€€€¼¼‘ÕÁ±¥…Ñ”Í½ÕÉ”½A$½9…Ñ¥Ù”Ý½É¬¥ÌÍ¥±•¹Ñ±äÍÑ…ÉÑ•‰äÑ¡”¡¥¹Ð¸(€õ•±Í•ì(€€€ÍÝ¥Ñ¡Y¥•Ü ‰Í•ÑÑ¥¹Ìˆ¤ì(€€€€ ‰Í•…Í½¸µ‰Õ¥±µÉ•µ•‘äˆ¤¹ÍÉ½±±%¹Ñ½Y¥•Ü¡í‰±½¬è‰•¹Ñ•È‰ô¤ì(€€€½ÁåM•…Í½¹	Õ¥±‘¥…¹½ÍÑ¥Œ ¤ì(€ô)ô)™Õ¹Ñ¥½¸‘¥…¹½Í•M•…Í½¹	Õ¥±‘Ù¥‘•¹”¡‘…Ñ„¤ì(€€¼¼U$µ½¹±ä°É•…µ½¹±ä±…ÍÍ¥™¥…Ñ¥½¸¸ØÈÄÈ½ØÈÄØ½Ý¸10É•…°…‘µ¥ÍÍ¥½¸¸(€€¼¼Í•…±•È½]0½¹Ñ•¹Ðµ…¹‘¥‘…Ñ”©½¥¸¥Ì9=P•Ù¥‘•¹”Ñ¡…Ð•Ù•Éä±½½Ð(€€¼¼¥Ñ•´‰•±½¹ÌÑ¼Ñ¡¥ÌÍ•…Í½¸ì¹•¥Ñ¡•È¥Ì…¸Õ¹­¹½Ý¸½ÁÑ¥½¹…°]M„±½‰…°(€€¼¼‰±½­•È™½È…¸½Ñ¡•ÉÝ¥Í”™Õ±±äÁÉ½Ù•¸½(½½<¥¹ÍÑ…±±…Ñ¥½¸¸(€½¹ÍÐÍ½Á”õ‘…Ñ„ü¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á•ññíôì(€½¹ÍÐ½µÁ¥±•õ‘…Ñ„ü¹Í½ÕÉ•}½µÁ¥±…Ñ¥½¹ññíôì(€½¹ÍÐÍÑ•Àõ‘…Ñ„ü¹é•É½}¡¥ÍÑ½Éå}‰Õ¥±‘ññíôì(€½¹ÍÐ©½¥¸õ‘…Ñ„ü¹Í•…Í½¹}©½¥¸ü¹ÍÑ…ÑÕÍñðˆˆì(€½¹ÍÐ½¹Ñ•¹Ñ…¹‘¥‘…Ñ•Í)½¥¹•ô(€€€©½¥¸ôôô‰É}]1}9%QM})=%9}MM=9}=9%Q%=9M}A9%9ˆì(€½¹ÍÐÍ½ÕÉ•M•…±•õÍÑ•À¹Í•…Í½¹}½¹Ñ•¹Ñ}…¹‘¥‘…Ñ•}©½¥¹}Í•…±•ôôõÑÉÕ”ì(€½¹ÍÐµ½‘”ô¡Í½Á”¹…ÕÑ½}¥¹¥Ñ¥…±}½É•}‰Õ¥±‘}É•ÅÕ•ÍÑ•ôôõÑÉÕ”ü(€€€€‹ªâÃ®Îàƒ²zC®>d½ƒªÖ³²ÚTƒ²jS²Ê´ˆè(€€€Í½Á”¹±½…±}¹…Ñ¥Ù•}}É•ÅÕ•ÍÑ•ôôõÑÉÕ•ñð(€€€Í½Á”¹…ÕÑ½}¹…Ñ¥Ù•}}É•ÅÕ•ÍÑ•ôôõÑÉÕ•ñð(€€€Í½Á”¹…ÕÑ½}¹…Ñ¥Ù•}=}É•ÅÕ•ÍÑ•ôôõÑÉÕ”ü(€€€€‹ªÎƒªâ$ƒ²ƒ¶t9…Ñ¥Ù”ƒ²jS²Ê´ˆè(€€€€‹²nC®Îàƒ¶fW²vã
ß²"c²žDƒ²jS²Ê´ˆ¤ì(€½¹ÍÐµ¥ÍÍ¥¹œõÉÉ…ä¹¥ÍÉÉ…ä¡½µÁ¥±•¹µ¥ÍÍ¥¹œ¤ý½µÁ¥±•¹µ¥ÍÍ¥¹œémtì(€½¹ÍÐµ¥ÍÍ¥¹=Ý¹•ÉÌõÉÉ…ä¹¥ÍÉÉ…ä¡½µÁ¥±•¹½µÁ¥±•É}¥¹ÁÕÑ}¥µÁ…Ðü¹…Ñ…±½}¥¹ÁÕÑ}µ¥ÍÍ¥¹œ¤ü(€€€½µÁ¥±•¹½µÁ¥±•É}¥¹ÁÕÑ}¥µÁ…Ð¹…Ñ…±½}¥¹ÁÕÑ}µ¥ÍÍ¥¹œémtì(€½¹ÍÐÉ…ÝAÉ½‘Õ•Èõµ¥ÍÍ¥¹=Ý¹•ÉÌ¹™¥¹¡É½ÜôùÉ½Üü¹¥¹ÁÕÐôôõµ¥ÍÍ¥¹lÁt¤ü¹•á¥ÍÑ¥¹}ÁÉ½‘Õ•Èì(€½¹ÍÐ™¥ÉÍÑAÉ½‘Õ•ÈõÑåÁ•½˜É…ÝAÉ½‘Õ•Èôôô‰ÍÑÉ¥¹œˆ˜˜½yÙq¬ üép½Ùq¬¤¨¼¹Ñ•ÍÐ¡É…ÝAÉ½‘Õ•È¤ü(€€€É…ÝAÉ½‘Õ•Èé¹Õ±°ì(€½¹ÍÐÉ•ÅÕ¥É•ÌõÉÉ…ä¹¥ÍÉÉ…ä¡ÍÑ•À¹É•ÅÕ¥É•Ì¤ü(€€€ÍÑ•À¹É•ÅÕ¥É•Ì¹™¥±Ñ•È¡Øôø„¡Í½ÕÉ•M•…±•˜™Øôôô‰M=UI}MM=9})=%9}A9%9ˆ¤¤émtì(€½¹ÍÐÍ½ÕÉ•9…µ•Ìõì(€€€Q%I}XÄØàè‹®2¶Fpƒ¶.Ã²ZÐƒ²nC®Îàˆ°(€€€XÄàäè‰M¥µƒ²3®ª£¶J ƒ¶j£ªÎðƒ²nC®Îàˆ°(€€€XÄäÀè‹²3®ª£¶J %Ñ•µ%
ß¶j£ªÎðƒªÒªÎˆ°(€€€9IQ}AI599Pè‹²bªÖ°ƒ®ž#®Ú ƒ²nC®Îàˆ°(€€€9IQ}Q5A=IIdè‹ªâÃ®šƒ®NÄƒªâÃ²†ÐM¥µƒ²z².pƒ®ž#®Ú ƒ®Ú®–`ƒ²nC®Îàˆ°(€€€9IQ}4è‹®ÎÓ²tƒ²nC®Îàˆ°(€€€M%5}XÈÄÅ}M%a}M=UI}%1M}9}59%MPè‰M¥µƒ¶j£ªÎðƒ®Ú®–`ƒ²nC®Îàƒ¶23²vó
ÝM!ƒ®²Û²v0ˆ°(€€€A%99}M%5}IY%M%=8è‹²nC®ÎàM¥µ¥ÐÉ•Ù¥Í¥½¸ˆ°(€€€I}XÄØÜè‹®2¶Fpƒ²vó®Â`ƒ²z—®æƒ®ª§®†tƒ²nC®Îàˆ(€ôì(€½¹ÍÐ™¥ÉÍÑ5¥ÍÍ¥¹œô¡µ¥ÍÍ¥¹œ¹±•¹Ñ ü(€€€€‹²nC®Îàƒ²îÓ¶23²vó²^@ƒ¶V²jS¶Vpƒ¶23²vð€ˆ­µ¥ÍÍ¥¹œ¹±•¹Ñ ¬‹²Šƒ®¾ã¶fW²‚Tˆ¬(€€€€€€ˆƒ
Üƒ²jÃ²€ƒ¶fW²vàè€ˆ¬¡Í½ÕÉ•9…µ•Ímµ¥ÍÍ¥¹lÁuuññMÑÉ¥¹œ¡µ¥ÍÍ¥¹lÁt¤¤è(€€€É•ÅÕ¥É•Ì¹±•¹Ñ ü‹¶n²4ƒªÊ²štè€ˆ­MÑÉ¥¹œ¡É•ÅÕ¥É•ÍlÁt¤è(€€€€‹¶V²"`ƒ²nC®Îã²v`ƒ²²àƒ®¾ã²f®Ž0ƒ¶V·®ª¤ƒ®¾ã®ÎÓªÎ€ˆ¤ì(€½¹ÍÐ½Ý¹•ÉÌõÍÑ•À¹É•ÅÕ¥É•‘}½É•}Í½ÕÉ•}½Ý¹•É}É•Á½ÉÐì(€½¹ÍÐ½‰Í•ÉÙ•‘=Ý¹•ÉÌõ½Ý¹•ÉÌü¹½É¥¥¹…±}Í½ÕÉ•}½Ý¹•É}¹Õµ•É¥}ÁÉ•Í•¹Ðì(€½¹ÍÐ½É•=Ý¹•ÉMÕµµ…Éäõ½‰Í•ÉÙ•‘=Ý¹•ÉÌ˜˜(€€€€€l‰ˆ°‰(ˆ°‰ˆ°‰<‰t¹•Ù•Éä¡­•äôùÑåÁ•½˜½‰Í•ÉÙ•‘=Ý¹•ÉÍm­•åtôôô‰‰½½±•…¸ˆ¤ü(€€€l‰ˆ°‰(ˆ°‰ˆ°‰<‰t¹µ…À¡­•äôø(€€€€€­•ä¬ˆôˆ¬¡½‰Í•ÉÙ•‘=Ý¹•ÉÍm­•åtü‹²nC®Îàƒ¶fW²vàˆè(€€€€€€€­•äôôô‰<ˆ˜™½Ý¹•ÉÌ¹•áÁ±¥¥Ñ}¹½}½¥±}…Ý…¥ÑÍ}ØÈÈÈü(€€€€€€€€€€‹ªâÃ®šƒ®¾ã²
³²j§
ÝØÈÈÈƒ¶fW²‚Tƒ²‚ˆè‹²šwªÆÀƒ®2ªâÀˆ¤¤¹©½¥¸ ˆ€¼€ˆ¤é¹Õ±°ì(€É•ÑÕÉ¸íµ½‘”±½¹Ñ•¹Ñ…¹‘¥‘…Ñ•Í)½¥¹•±Í½ÕÉ•M•…±•°(€€€€€€€€€™¥ÉÍÑ5¥ÍÍ¥¹œ±½É•=Ý¹•ÉMÕµµ…Éä°(€€€€€€€€€½µÁ¥±•É5¥ÍÍ¥¹½Õ¹Ðéµ¥ÍÍ¥¹œ¹±•¹Ñ °(€€€€€€€€€É•ÅÕ¥É•‘5¥ÍÍ¥¹½Õ¹ÐéÉ•ÅÕ¥É•Ì¹±•¹Ñ °(€€€€€€€€€¥Í¹Ù¥É½¹µ•¹ÑI•…‘äéÍ½Á”¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”˜˜(€€€€€€€€€€€€€€€€€€€€€€€€€€€€Í½Á”¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ôôõÑÉÕ•ôì)ô(¼¼ØØØàèÁ±…¥¸Ñ•áÐµ½¹±äÉ•ÍÕ±ÑÌ¸Y¥ÍÕ…°•µÁ¡…Í¥ÌµÕÍÐ¹•Ù•È¥¹É•…Í”(¼¼Ñ¡”ÁÉ½½˜±•Ù•°èÍ…Ù•€„ôÙ•É¥™¥•µ¹½Ü°Í½ÕÉ”µ½¹±ä€„ô¥¹ÍÑ…±±•Id¸)™Õ¹Ñ¥½¸É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ¡¥±ÍÑ…Ñ•1…‰•°±¡•…‘±¥¹”±¥Ñ•µÌõmt±™½½Ñ¹½Ñ”ôˆˆ±Ñ•¡¹¥…±1…‰•±Ìõmt¥ì(€¥˜¡ÑåÁ•½˜‘½Õµ•¹Ðôôô‰Õ¹‘•™¥¹•‰ñð(€€€€ÑåÁ•½˜‘½Õµ•¹Ð¹•Ñ±•µ•¹Ñ	å%„ôô‰™Õ¹Ñ¥½¸‰ñð(€€€€ÑåÁ•½˜‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð„ôô‰™Õ¹Ñ¥½¸ˆ¥É•ÑÕÉ¸ì(€½¹ÍÐÉ½½Ðõ‘½Õµ•¹Ð¹•Ñ±•µ•¹Ñ	å%¡¥¤ì(€¥˜ …É½½Ð¥É•ÑÕÉ¸ì(€½¹ÍÐÍÑ…Ñ”õl‰½¬ˆ°‰Á•¹‘¥¹œˆ°‰•ÉÉ½Èˆ°‰¹•ÕÑÉ…°‰t¹¥¹±Õ‘•Ì¡ÍÑ…Ñ•1…‰•°¤ü(€€€ÍÑ…Ñ•1…‰•°è‰¹•ÕÑÉ…°ˆì(€½¹ÍÐ¡•…õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰Àˆ¤ì(€¡•…¹±…ÍÍ9…µ”ô‰Í•ÑÑ¥¹ÌµÍÑ…ÑÕÌµ¡•…ˆì(€¡•…¹Ñ•áÑ½¹Ñ•¹ÐõMÑÉ¥¹œ¡¡•…‘±¥¹”¤¹Í±¥” À°ÄÜÔ¤ì(€½¹ÍÐÉ¥õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘¥Øˆ¤ì(€É¥¹±…ÍÍ9…µ”ô‰Í•ÑÑ¥¹ÌµÍÑ…ÑÕÌµÉ½ÝÌˆì(€½¹ÍÐÑ•¡¹¥…°õÑ•¡¹¥…±1…‰•±Ì¹±•¹Ñ ý‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘¥Øˆ¤é¹Õ±°í¥˜¡Ñ•¡¹¥…°¥Ñ•¡¹¥…°¹±…ÍÍ9…µ”ô‰Í•ÑÑ¥¹ÌµÍÑ…ÑÕÌµÉ½ÝÌˆì(€™½È¡½¹ÍÐ™…Ð½˜¥Ñ•µÌ¹Í±¥” À°Ø¤¥ì(€€€¥˜ …™…ÑññÑåÁ•½˜™…Ð¹±…‰•°„ôô‰ÍÑÉ¥¹œˆ¥½¹Ñ¥¹Õ”ì(€€€½¹ÍÐ¥Ñ•´õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘¥Øˆ¤ì(€€€¥Ñ•´¹±…ÍÍ9…µ”ô‰Í•ÑÑ¥¹ÌµÍÑ…ÑÕÌµÁ…¥Èˆì(€€€½¹ÍÐ±…‰•°õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ÍÁ…¸ˆ¤ì(€€€±…‰•°¹±…ÍÍ9…µ”ô‰Í•ÑÑ¥¹ÌµÍÑ…ÑÕÌµ±…‰•°ˆì(€€€±…‰•°¹Ñ•áÑ½¹Ñ•¹Ðõ™…Ð¹±…‰•°¹Í±¥” À°ØÔ¤ì(€€€½¹ÍÐÙ…±Õ”õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ÍÑÉ½¹œˆ¤ì(€€€Ù…±Õ”¹±…ÍÍ9…µ”ô‰Í•ÑÑ¥¹ÌµÍÑ…ÑÕÌµÙ…±Õ”ˆì(€€€Ù…±Õ”¹Ñ•áÑ½¹Ñ•¹ÐõMÑÉ¥¹œ¡™…Ð¹Ù…±Õ”üü‹¶fW²vàƒ²‚ˆ¤¹Í±¥” À°ÄÐÔ¤ì(€€€¥˜¡l‰½¬ˆ°‰Á•¹‘¥¹œˆ°‰•ÉÉ½È‰t¹¥¹±Õ‘•Ì¡™…Ð¹Ñ½¹”¤¤(€€€€€Ù…±Õ”¹‘…Ñ…Í•Ð¹ÍÑ…Ñ”õ™…Ð¹Ñ½¹”ì(€€€¥Ñ•´¹…ÁÁ•¹¡±…‰•°±Ù…±Õ”¤ì(€€€€¡Ñ•¡¹¥…±1…‰•±Ì¹¥¹±Õ‘•Ì¡™…Ð¹±…‰•°¤ýÑ•¡¹¥…°éÉ¥¤¹…ÁÁ•¹¡¥Ñ•´¤ì(€ô(€½¹ÍÐ¡¥±‘É•¸õm¡•…±É¥‘tì(€¥˜¡Ñ•¡¹¥…°ü¹¡¥±‘±•µ•¹Ñ½Õ¹Ð¥ì(€€€½¹ÍÐ‘•Ñ…¥°õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘•Ñ…¥±Ìˆ¤±ÍÕµµ…Éäõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ÍÕµµ…Éäˆ¤ì(€€€‘•Ñ…¥°¹±…ÍÍ9…µ”ô‰™½±±…ˆÄÄäµ‰Õ‘•Ðµ‘•Ñ…¥±ÌˆíÍÕµµ…Éä¹Ñ•áÑ½¹Ñ•¹Ðô‹¶fcªÊôƒ²b#²
Àƒ²ã®Ú ƒ²‚W®ÎÐˆì(€€€‘•Ñ…¥°¹½Á•¸õ	½½±•…¸¡É½½Ð¹ÅÕ•ÉåM•±•Ñ½È ˆ¹±…ˆÄÄäµ‰Õ‘•Ðµ‘•Ñ…¥±Ìˆ¤ü¹½Á•¸¤í‘•Ñ…¥°¹…ÁÁ•¹¡ÍÕµµ…Éä±Ñ•¡¹¥…°¤í¡¥±‘É•¸¹ÁÕÍ ¡‘•Ñ…¥°¤ì(€ô(€¥˜¡™½½Ñ¹½Ñ”¥ì(€€€½¹ÍÐ¹½Ñ”õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰Àˆ¤ì(€€€¹½Ñ”¹±…ÍÍ9…µ”ô‰Í•ÑÑ¥¹ÌµÍÑ…ÑÕÌµ™½½Ñ¹½Ñ”ˆì(€€€¹½Ñ”¹Ñ•áÑ½¹Ñ•¹ÐõMÑÉ¥¹œ¡™½½Ñ¹½Ñ”¤¹Í±¥” À°ÌÐÀ¤ì(€€€¡¥±‘É•¸¹ÁÕÍ ¡¹½Ñ”¤ì(€ô(€É½½Ð¹‘…Ñ…Í•Ð¹ÍÑ…Ñ”õÍÑ…Ñ”ì(€É½½Ð¹É•Á±…•¡¥±‘É•¸ ¸¸¹¡¥±‘É•¸¤ì(€É½½Ð¹¡¥‘‘•¸õ™…±Í”ì(€¥˜¡¥ôôô‰Í•…Í½¸µ•¹Ù¥É½¹µ•¹ÐµÍÑ…ÑÕÌµ™…ÑÌ‰ññ¥ôôô‰Í¥µŒµ…ÕÑ¼µÁÉ•Á…É”µ™…ÑÌ‰ññ¥ôôô‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌµ™…ÑÌˆ¥‘•Í¥¹¹Ù¥É½¹µ•¹ÑMÕµµ…Éä ¤ì)ô)™Õ¹Ñ¥½¸‘¥ÍÁ±…åM•…Í½¹¹Ù¥É½¹µ•¹Ñ…ÑÌ¡‘…Ñ„±™½ÉUÍ•ÉY…É¥…¹Ðõ™…±Í”¥ì(€½¹ÍÐ™…ÑÌô ‰Í•…Í½¸µ•¹Ù¥É½¹µ•¹ÐµÍÑ…ÑÕÌµ™…ÑÌˆ¤ì(€¥˜¡™…ÑÌ¥™…ÑÌ¹‘…Ñ…Í•Ð¹‘•Í¥¹I••¥ÁÑM½Á”õ™½ÉUÍ•ÉY…É¥…¹Ðü‹²ƒ¶tƒªÖ³²Äˆè‹².s²š0ƒªÎ×¶Ôˆì(€½¹ÍÐÍ½Á”õ‘…Ñ„ü¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á•ññíôì(€½¹ÍÐÉ•…‘äõÍ½Á”¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”˜˜(€€€€€€€€€€€€€Í½Á”¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ôôõÑÉÕ”ì(€½¹ÍÐ‰Õ¥±õÑåÁ•½˜Í½Á”¹…µ•}‰Õ¥±ôôô‰ÍÑÉ¥¹œˆ˜˜(€€€€½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡Í½Á”¹…µ•}‰Õ¥±¤ü(€€€Í½Á”¹…µ•}‰Õ¥±è‹²nC®Îàƒ¶fW²vàƒ®2ªâÀˆì(€½¹ÍÐ±•Ù•°õ9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Í½Á”¹Ñ…É•Ñ}¥±•Ù•°¤ü(€€€MÑÉ¥¹œ¡Í½Á”¹Ñ…É•Ñ}¥±•Ù•°¤è‹¶fW²vàƒ®2ªâÀˆì(€€¼¼Q¡”Ù•É¥™¥•‰Õ‘•Ð½¹ÑÉ…Ð…ÉÉ¥•Ì<…Ì„™½ÕÈµÉ…Ñ¥¹œÙ•Ñ½È°(€€¼¼¥¹±Õ‘¥¹œ…¸•áÁ±¥¥Ð…±°µé•É¼Ù•Ñ½È™½È¹¼½¥°¸(€½¹ÍÐ½¥±-•åÌõl‰É¥Ñ}É…Ñ¥¹œˆ°‰¡…ÍÑ•}É…Ñ¥¹œˆ°‰µ…ÍÑ•Éå}É…Ñ¥¹œˆ°‰Ù•ÉÍ…Ñ¥±¥Ñå}É…Ñ¥¹œ‰tì(€½¹ÍÐ½¥°õ‘…Ñ„ü¹<ì(€½¹ÍÐÉ…Ñ¥¹œõÙ…±Õ”ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Ù…±Õ”¤˜™Ù…±Õ”øôÀì(€½¹ÍÐ½¥±Q½Ñ…°õ½¥±-•åÌ¹•Ù•Éä¡¬ôùÉ…Ñ¥¹œ¡½¥°ü¹m­t¤¤ü(€€€½¥±-•åÌ¹É•‘Õ” ¡ÍÕ´±¬¤ôùÍÕ´­½¥±m­t°À¤é¹Õ±°ì(€½¹ÍÐ¹Õµ•É¥ŒõÉ•…‘ä˜™l‰ˆ°‰(ˆ°‰ˆ°‰P‰t¹•Ù•Éä¡¬ôùÉ…Ñ¥¹œ¡‘…Ñ„ü¹m­t¤¤˜™É…Ñ¥¹œ¡½¥±Q½Ñ…°¤ì(€½¹ÍÐ¥Ñ•µÌõl(€€€í±…‰•°è‹ªÊ3²zƒ®æ3®Npˆ±Ù…±Õ”é‰Õ¥±‘ô°(€€€í±…‰•°è‹¶fcªÊôƒªâÃ²’ ƒ²V²vÓ¶s®‚#®Ê ˆ±Ù…±Õ”é±•Ù•±ô°(€€€í±…‰•°è‰½(½½<ƒ²b#²
Àˆ±Ù…±Õ”é¹Õµ•É¥Œü(€€€€€€‰€ˆ­‘…Ñ„¹¬ˆƒ
Ü(€ˆ­‘…Ñ„¹(¬ˆƒ
Ü€ˆ­‘…Ñ„¹¬ˆƒ
Ü<€ˆ­½¥±Q½Ñ…°è(€€€€€€‹²‚W².tƒ¶fW²vàƒ®2ªâÀˆ±Ñ½¹”é¹Õµ•É¥Œü‰½¬ˆè‰Á•¹‘¥¹œ‰ô°(€€€í±…‰•°è‹¶fcªÊôƒªâÃ²’ ƒ²*“¶¼ƒ²Òw®~$Pˆ±Ù…±Õ”é¹Õµ•É¥Œü(€€€€€‘…Ñ„¹P¹Ñ½1½…±•MÑÉ¥¹œ ‰­¼µ-Hˆ¤¬ˆÉ…Ñ¥¹œˆè‹²‚W².tƒ¶fW²vàƒ®2ªâÀˆ°(€€€€€Ñ½¹”é¹Õµ•É¥Œü‰½¬ˆè‰Á•¹‘¥¹œ‰ô(€tì(€½¹ÍÐÉ•ÕÍ•õÉ•…‘ä˜™‘…Ñ„ü¹ÍÑ…ÑÕÌôôô‰YI%%}%9MQ11}M5}MM=9}M=UI}IUMˆì(€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í•…Í½¸µ•¹Ù¥É½¹µ•¹ÐµÍÑ…ÑÕÌµ™…ÑÌˆ°(€€€É•…‘äü‰½¬ˆè‰Á•¹‘¥¹œˆ°(€€€É•…‘äü¡É•ÕÍ•ü‹ªâÃ²†ÐƒªÎ²
Àƒ¶fcªÊôƒ²z³²
³²j¤ˆè‹².s²š0ƒªÎ²
Àƒ¶fcªÊôƒªÊ²šw
ß²“²æ`ƒ²f®Ž0ˆ¤è(€€€€€€€€€€‹².s²š0ƒªÎ²
Àƒ¶fcªÊôƒ²“²æ`ƒ®ÎÓ®–`ˆ°(€€€¥Ñ•µÌ±É•…‘äü(€€€€‹² ƒªÎ²
Ã²v`ƒ²z—®æ
ß²3®ª£¶J#²v ƒ².“¶Z$ƒ²‚²^@ƒ¶fW²vã¶V§®.#®.¸ˆè(€€€€‹¶fcªÊôƒ²’®æªÂ ƒ®w®
c²ž ƒ²V+²Vc²*×®.#®.¸ƒ²V®z`ƒ¶VÓªÊÀƒ²V#®
Ó®–ðƒ¶fW²vã¶Vc²ã²jP¸ˆ±l‰½(½½<ƒ²b#²
Àˆ°‹¶fcªÊôƒªâÃ²’ ƒ²*“¶¼ƒ²Òw®~$P‰t¤ì)ô)™Õ¹Ñ¥½¸‘¥ÍÁ±…åM•…Í½¹¹Ù¥É½¹µ•¹ÑÑÑ•µÁÐ¡ÍÑ…Ñ”±¡•…‘±¥¹”±‰Õ¥±±±•Ù•°±É•…Í½¸ôˆˆ¥ì(€½¹ÍÐ™…ÑÌô ‰Í•…Í½¸µ•¹Ù¥É½¹µ•¹ÐµÍÑ…ÑÕÌµ™…ÑÌˆ¤ì(€¥˜¡™…ÑÌ¥™…ÑÌ¹‘…Ñ…Í•Ð¹‘•Í¥¹I••¥ÁÑM½Á”ô‹¶fcªÊôƒ²jS²Ê´ˆì(€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í•…Í½¸µ•¹Ù¥É½¹µ•¹ÐµÍÑ…ÑÕÌµ™…ÑÌˆ±ÍÑ…Ñ”±¡•…‘±¥¹”±l(€€€í±…‰•°è‹²jS²Ê·¶VpƒªÊ3²zƒ®æ3®Npˆ±Ù…±Õ”è(€€€€€ÑåÁ•½˜‰Õ¥±ôôô‰ÍÑÉ¥¹œˆ˜˜½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡‰Õ¥±¤ý‰Õ¥±è‹¶fW²vàƒ¶V²jP‰ô°(€€€í±…‰•°è‹®ª§¶Fpƒ²V²vÓ¶s®‚#®Ê ˆ±Ù…±Õ”é9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡±•Ù•°¤ü(€€€€€MÑÉ¥¹œ¡±•Ù•°¤è‹¶fW²vàƒ¶V²jP‰ô°(€€€í±…‰•°è‹²vÓ®Ê ƒ²jS²Ê´ƒ²¶pˆ±Ù…±Õ”éÍÑ…Ñ”ôôô‰•ÉÉ½Èˆü‹².“¶2 ƒ
ÜIdƒ²V®.`ˆè(€€€€€€‹ªÊ²štƒ²ž¶Z$ƒ²’Dƒ
ÜIdƒ²V®.`ˆ±Ñ½¹”éÍÑ…Ñ”ôôô‰•ÉÉ½Èˆü‰•ÉÉ½Èˆè‰Á•¹‘¥¹œ‰ô°(€€€í±…‰•°è‹®¾ã²f®Ž0ƒ²nC²vàˆ±Ù…±Õ”éÉ•…Í½¹ñð‹²s®Êƒ²vG®.Ôƒ¶fW²vàƒ²’Dˆ°(€€€€Ñ½¹”éÍÑ…Ñ”ôôô‰•ÉÉ½Èˆü‰•ÉÉ½Èˆè‰Á•¹‘¥¹œ‰ô(€t±ÍÑ…Ñ”ôôô‰•ÉÉ½Èˆü(€€€€‹²vÓ²‚²^@ƒªÊ²šw®Bpƒ²“²æc®Îã²v ƒ®ÎÓ²†Ó®Bc²ž®ž0ƒ²vÓ®Ê ƒ²ƒ¶tƒªÖ³²Ç²v`ƒ¶fcªÊôƒ²’®æ®–ðƒ²z²šw¶Vc²ž ƒ²V+²*×®.#®.¸ˆè(€€€€‹ªâÃ²†ÐƒªÊ²štƒ²“²æc®–ðƒ®¢ó²‚ ƒ¶fW²vã¶V§®.#®.¸ƒ²vÓ®Ê ƒ²jS²Ê·²v`ƒ².“²‚pƒªÊÃªÎóªÂ ƒ®>²Â§¶VcªâÀƒ²‚²^C®*Pƒ²f®Ž3®†pƒ¶Fs².s¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì)ô()™Õ¹Ñ¥½¸Í¡½ÝM•…Í½¹¹Ù¥É½¹µ•¹Ñ	Õ¥±¡‘…Ñ„±™½ÉUÍ•ÉY…É¥…¹Ðõ™…±Í”¤ì(€½¹ÍÐÍ½Á”õ‘…Ñ„ü¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á•ññíôì(€½¹ÍÐÍÑ•Àõ‘…Ñ„ü¹é•É½}¡¥ÍÑ½Éå}‰Õ¥±‘ññíôì(€½¹ÍÐÍ½ÕÉ”õ‘…Ñ„ü¹Í½ÕÉ•}½µÁ¥±…Ñ¥½¹ññíôì(€½¹ÍÐ‘¥…¹½Í•õ‘¥…¹½Í•M•…Í½¹	Õ¥±‘Ù¥‘•¹”¡‘…Ñ„¤ì(€½¹ÍÐ¹••‘Ìõl¸¸¸¡ÉÉ…ä¹¥ÍÉÉ…ä¡ÍÑ•À¹É•ÅÕ¥É•Ì¤ü(€€€ÍÑ•À¹É•ÅÕ¥É•Ì¹™¥±Ñ•È¡Øôø„¡‘¥…¹½Í•¹Í½ÕÉ•M•…±•˜˜(€€€€€€€€€€€€€€€€€€€€€€€€€€€Øôôô‰M=UI}MM=9})=%9}A9%9ˆ¤¤émt¤°(€€€€¸¸¸¡ÉÉ…ä¹¥ÍÉÉ…ä¡Í½ÕÉ”¹µ¥ÍÍ¥¹œ¤ýÍ½ÕÉ”¹µ¥ÍÍ¥¹œ¹µ…À¡àôø‰M=UI}=5A%1Hèˆ­à¤émt¤°(€€€€¸¸¸¡ÉÉ…ä¹¥ÍÉÉ…ä¡Í½ÕÉ”¹Í•±•Ñ•‘})}}Í½ÕÉ•}½Ý¹•É}¹Õµ•É¥}Õ¹…‘µ¥ÑÑ•ü¹µ¥ÍÍ¥¹œ¤ü(€€€€€Í½ÕÉ”¹Í•±•Ñ•‘})}}Í½ÕÉ•}½Ý¹•É}¹Õµ•É¥}Õ¹…‘µ¥ÑÑ•¹µ¥ÍÍ¥¹œ¹µ…À¡àôø‰(½ƒ²nC®Îàè€ˆ­à¤émt¤°(€€€€¸¸¸¡ÉÉ…ä¹¥ÍÉÉ…ä¡Í½ÕÉ”¹Í•±•Ñ•‘})}}Í½ÕÉ•}½Ý¹•É}ÅÕ…±¥Ñå}Õ¹…‘µ¥ÑÑ•ü¹µ¥ÍÍ¥¹œ¤ü(€€€€€Í½ÕÉ”¹Í•±•Ñ•‘})}}Í½ÕÉ•}½Ý¹•É}ÅÕ…±¥Ñå}Õ¹…‘µ¥ÑÑ•¹µ¥ÍÍ¥¹œ¹µ…À¡àôø‰(½ƒ¶J#²ž è€ˆ­à¤émt¥tì(€½¹ÍÐÉ•…‘äõÍ½Á”¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”˜™Í½Á”¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ôôõÑÉÕ”ì(€‘¥ÍÁ±…åM•…Í½¹¹Ù¥É½¹µ•¹Ñ…ÑÌ¡‘…Ñ„±™½ÉUÍ•ÉY…É¥…¹Ð¤ì(€€ ‰½ÁÑ¥µ¥é•Èµ•¹Ù¥É½¹µ•¹ÐµÍÑ…Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÉ•…‘äü(€€€€‹².s²š0ƒ²zC®Ž0ƒ²’®æ®B ƒ
Üƒ²ƒ¶w¶Vpƒ²†ÃªÆÓ²^@ƒ®RÃ®vðƒ²ÚSªÂ ƒ¶fW²vã²vÐƒ¶V²jS¶V€ƒ²"`ƒ²z#²*×®.#®.ˆè(€€€€‹².s²š0ƒ²zC®Ž0ƒ²’®æƒ¶V²jPƒ
Üƒ²“²‚W²^C²pƒ®²ã²‚s®–ðƒ¶fW²vã¶Vc²ã²jPˆì(€€¼¼=¹±ä„ÕÍ•ÈµÍÁ•¥™¥Œ¥¹ÍÑ…±±•ØÈÄÈIdÉ•Á½ÉÐ…¸Í¡½ÜÑ¡¥ÌP¸(€€¼¼M½ÕÉ”µ½¹±ä¹Õµ•É¥ŒÁÉ•Ù¥•ÝÌ½ÈÕ¹…‘µ¥ÑÑ•…¹‘¥‘…Ñ”©½¥¹Ì…É”¹½Ð‰Õ‘•ÑÌ¸(€¥˜¡É•…‘ä˜™™½ÉUÍ•ÉY…É¥…¹Ð˜˜„ ‰µ…¹Õ…°µÐµµ½‘”ˆ¤¹¡•­•˜˜(€€€€9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡9Õµ‰•È¡‘…Ñ„ü¹P¤¤˜™9Õµ‰•È¡‘…Ñ„¹P¤øÀ¥ì(€€€‘•Í¥¹	Õ‘•ÑQ½Ñ…°¡¹Õµ‰•È¡9Õµ‰•È¡‘…Ñ„¹P¤¤¬ˆÉ…Ñ¥¹œƒ
ÜƒªÂs²vàƒªÖ³²ÄƒªÊ²štˆ¤ì(€€€€ ‰‰Õ‘•ÐµÁÉ•Ù¥•Üµ¹½Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€‹ªÂg²v ƒ².s²š0ƒ²nC®Îã²^C²pƒªÊ²šw¶Vp½(½½<ƒ
Ü½S²z®.#®.¸ƒªÖ³²Äƒ®ÎªÊôƒ¶n²^C®*Pƒ®.“².pƒ¶fW²vã¶VÓ²Vðƒ¶V§®.#®.¸ˆì(€ô(€€¼¼ØÌÐÜèÁÕ‰±¥Œ]…¼È€¬Á¥¹¹•M¥µÍ½ÕÉ”µ…ä‰”Í•…±•°‰ÕÐÝ¥Ñ¡½ÕÐ(€€¼¼¥¹‘•Á•¹‘•¹Ñ±äÙ•É¥™¥•Í•…Í½¸½É…¥µ•µ‰•ÉÍ¡¥À…¹¹½Ð…ÁÁÉ½Ù”½(½½<¸(€€¼¼áÁ±…¥¸„É•…°A9%9É•ÍÕ±ÐÝ¥Ñ¡½ÕÐ…Í­¥¹œÕÍ•ÉÌ™½È‘•Ù•±½Á•È­•åÌ¸(€½¹ÍÐµ¥ÍÍ¥¹M•…Í½¹M½Á”ô…É•…‘ä˜˜(€€€‘…Ñ„ü¹Í•…Í½¹}‘¥Í½Ù•Éäü¹ÍÑ…ÑÕÌôôô‰UQ!9Q%Q}MM=9}I9Q%1M}5%MM%9ˆ˜˜(€€€‘…Ñ„ü¹Í•…Í½¹}©½¥¸ü¹ÍÑ…ÑÕÌôôô‰UQ!9Q%Q}MM=9})=%9}9=Q}Idˆì(€½¹ÍÐÕ¹¥ÅÕ”õl¸¸¹¹•ÜM•Ð¡l¸¸¹¹••‘Ì°¸¸¸¡µ¥ÍÍ¥¹M•…Í½¹M½Á”ýl(€€€€‹¶b²z°ƒ².s²š3
ß®‚#²vÓ®Npƒ®ÊS²r®–ðƒªÊ²šw¶V€ƒªÎ×²vàƒ²nC®Îã²vÐƒ®Ú²†Ç¶V§®.#®.¸ƒªÂs®Âs²zC²j¤ƒ®æ®Â¶
“®–ðƒ²z®‚—¶Vc®*Pƒ®2².€ƒªÊ²šw®Bpƒ².s²š0ƒ²zC®Ž0ƒ²^®6Ã²vÓ¶*ãªÂ ƒ¶V²jS¶V§®.#®.¸ƒ¶fcªÊôIdƒ²‚²^C®*PƒªâÃ®ÎàƒªÎ²
Ã²vƒ².s²zG¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ(€témt¥t¥tì(€½¹ÍÐ¹½‘”ô ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤ì(€½¹ÍÐ¡•…‘±¥¹”ô ‰Í•…Í½¸µ‰Õ¥±µÍÕµµ…Éäˆ¤ì(€½¹ÍÐÑ•¡¹¥…±A…¹•°ô ‰Í•…Í½¸µ‰Õ¥±µÑ•¡¹¥…°µÁ…¹•°ˆ¤ì(€½¹ÍÐÑ•¡¹¥…°ô ‰Í•…Í½¸µ‰Õ¥±µÑ•¡¹¥…°ˆ¤ì(€Ñ•¡¹¥…°¹Ñ•áÑ½¹Ñ•¹ÐôˆˆíÑ•¡¹¥…±A…¹•°¹¡¥‘‘•¸õÑÉÕ”ì(€½¹ÍÐ‘¥Í½Ù•Éäõ‘…Ñ„ü¹Í•…Í½¹}‘¥Í½Ù•Éäü¹ÍÑ…ÑÕÍñð‹²nC®Îàƒ®.£ªÎƒ®¾ã®ÎÓªÎ€ˆì(€½¹ÍÐ©½¥¹•õ‘…Ñ„ü¹Í•…Í½¹}©½¥¸ü¹ÍÑ…ÑÕÍñð‹²nC®Îàƒ®.£ªÎƒ®¾ã®ÎÓªÎ€ˆì(€½¹ÍÐÝ…¼õÍÑ•À¹Í½ÕÉ•}ÍÑ…•}ÍÑ…ÑÕÍññ‘…Ñ„ü¹Í½ÕÉ•}ÍÑ…”ü¹ÍÑ…ÑÕÍñð‹²nC®Îàƒ®.£ªÎƒ®¾ã®ÎÓªÎ€ˆì(€¥˜¡É•…‘ä¤ì(€€€¡•…‘±¥¹”¹Ñ•áÑ½¹Ñ•¹Ðô‹².s²š0½(½½<ƒªÊ²štƒ¶fcªÊôƒ²“²æ`ƒ²f®Ž0ƒ
Üƒ² ƒ²Ös²‚¶fPƒ².“¶Z$ƒ¶R®†s¶V²v ƒ¶VÓ®.äƒ²3²òLƒªÖ³²ÇªÎðƒ²vó²æc¶VÓ²Vðƒ¶V§®.#®.¸ˆì(€ô•±Í”¥˜¡©½¥¹•ôôô‰UQ!9Q%Q}MM=9})=%9}9=Q}Idˆ¥ì(€€€¡•…‘±¥¹”¹Ñ•áÑ½¹Ñ•¹Ðô‹²“²æ`ƒ®ÎÓ®–`ƒ
Üƒ¶fs²Äƒ².s²š3
ß®‚#²vÓ®Npƒ²^ÃªÊÃ²vÐƒ²V²žƒ¶fW²vã®Bc²ž ƒ²V+²Vc²*×®.#®.¸ƒ²vã²šw²‚W®ÎÓªÂ ƒ²‚²z—®BC®*S²ž®ž3²ró®†s®*Pƒ¶fW²vàƒ²f®Ž3ªÂ ƒ²V®.g®.#®.¸€ˆ¬(€€€€€€‹²nC®Îàƒ²"c²žDƒ²¶pè€ˆ­Ý…¼¬ˆƒ
Ü	±¥éé…É½]0ƒ®.£ªÎè€ˆ­‘¥Í½Ù•Éä¬ˆ¸€ˆ¬(€€€€€€‹²V®z`€Ç²Â ƒ®¾ã²f®Ž0ƒ²nC²vàƒ®V3®²ã²^@ƒ¶n²4ƒ¶.Ã²ZÓ
ß²z—®æ
Ý½(½½<ƒ²†ÃªÆÓ²vÐƒ¶V£ªî`ƒ®ÎÓ®–c®B€ƒ²"`ƒ²z#²*×®.#®.¸ˆì(€ô•±Í”¥˜¡©½¥¹•ôôô‰É}]1}9%QM})=%9}MM=9}=9%Q%=9M}A9%9ˆ¥ì(€€€¡•…‘±¥¹”¹Ñ•áÑ½¹Ñ•¹Ðô‹².s²š0ƒ²öc¶C²â€ƒ¶n®ÎÐƒªÊÃ¶V¤ƒ²f®Ž0ƒ
Üƒ²vó®Ú ƒªÂs®Îƒ²V²vÓ¶pƒ²†ÃªÆÓ²v ƒ®¾ã¶VÓ²tƒ²¶s²z®.#®.¸€ˆ¬(€€€€€€‹®¾ã²ƒ¶tƒ¶n®ÎÓ²v`ƒ®¾ã¶VÓ²w²v ƒªÞàƒ²zC²ÊÓ®†pƒ¶fcªÊôƒ²‚²ÊÓ²v`ƒ²“²æ`ƒ²Â£®. ƒªÞóªÆÃªÂ ƒ²V®.g®.#®.¸€ˆ¬(€€€€€‘¥…¹½Í•¹µ½‘”¬ˆƒ
Ü€ˆ­‘¥…¹½Í•¹™¥ÉÍÑ5¥ÍÍ¥¹œ¬(€€€€€€ˆƒ
Üƒ².“²‚pƒ²“²æc®*Pƒ²ƒ¶w®Bpƒ¶V²"`½(½½?
ß¶.Ã²ZÐƒ²šwªÆÃ®†pƒ¶2C²‚W¶V§®.#®.¸ˆì(€ô•±Í”¥˜¡©½¥¹•ôôô‰1%Y}MM=9}M=A}5	%U=UM}A9%9ˆ¥ì(€€€¡•…‘±¥¹”¹Ñ•áÑ½¹Ñ•¹Ðô‹²“²æ`ƒ®ÎÓ®–`ƒ
Üƒ²nC®Îã²v ƒ²†Ã¶j3¶Z#²ž®ž0ƒ¶fs²Äƒ².s²š0ƒ®ÊS²r®–ðƒ¶Vc®
c®†pƒ¶fW²‚W¶V€ƒ²"`ƒ²^²*×®.#®.¸€ˆ¬(€€€€€€‰	±¥éé…É½]0ƒ®.£ªÎè€ˆ­‘¥Í½Ù•Éä¬ˆƒ
Ü]…¼Èƒ®.£ªÎè€ˆ­Ý…¼¬ˆ¸ˆì(€ô•±Í”ì(€€€¡•…‘±¥¹”¹Ñ•áÑ½¹Ñ•¹Ðô‹²“²æ`ƒ®ÎÓ®–`ƒ
Üƒ².s²š0ƒ²nC®ÎãªÎðƒ²b#²
Ã²v`ƒ¶V²"`ƒªÊ²šw²vÐƒ®
£²Vc²*×®.#®.¸€ˆ¬(€€€€€€‰	±¥éé…É½]0ƒ®.£ªÎè€ˆ­‘¥Í½Ù•Éä¬ˆƒ
Üƒ².s²š0ƒ²^ÃªÊÀè€ˆ­©½¥¹•¬(€€€€€€ˆƒ
Ü]…¼Èƒ®.£ªÎè€ˆ­Ý…¼¬ˆ¸ˆì(€ô(€¥˜ …É•…‘ä˜™‘¥…¹½Í•¹½µÁ¥±•É5¥ÍÍ¥¹½Õ¹ÐøÀ¤(€€€¡•…‘±¥¹”¹Ñ•áÑ½¹Ñ•¹Ð¬ôˆƒ®¾ã²f®Ž0ƒ²öS®Ns®*Pƒ²^Ã²ƒ²ž®.£²vÓ®¦À°ƒ²
³²j§²zC²^CªÊ0ƒªÂªÂƒ²z®‚—²vƒ²jSªÖ³¶Vc®*Pƒ¶V·®ª§²vÐƒ²V®.g®.#®.¸ƒ¶b²z°ƒªÊ3²zƒ®æ3®Ns²v`ƒ²nC®Îã
ÝM¥µƒ²Ús²Ê`ƒªÊ²šw²vÐƒ®¢ó²‚ ƒ¶V²jS¶V§®.#®.¸ˆì(€‘¥ÍÁ±…åM•…Í½¹	Õ¥±‘I•½Ù•Éä¡É•…‘äý¹Õ±°éÍ•…Í½¹	Õ¥±‘I•½Ù•ÉåA±…¸¡‘…Ñ„¤¤ì(€¥˜¡‘…Ñ„ü¹ÍÑ…ÑÕÌôôô‰YI%%}%9MQ11}M5}MM=9}M=UI}IUMˆ˜™É•…‘ä¥ì(€€€¹½‘”¹Ñ•áÑ½¹Ñ•¹Ðô‹ªâÃ²†ÐƒªÊ²štƒ².s²š0ƒ¶fcªÊôƒ²z³²
³²j¤ƒ²f®Ž0ƒ
Üƒ²‚²z—®Bpƒ²nC®Îàƒ®æ3®Np€ˆ¬(€€€€€‘…Ñ„¹¥¹ÍÑ…±±•‘}Í½ÕÉ•}…µ•}‰Õ¥±¬(€€€€€€¡‘…Ñ„¹½™™¥¥…±}}Á¡åÍ¥…±}Í½ÕÉ”ü¹Á¡åÍ¥…±}¥Ñ•µ}¥ü(€€€€€€€€ˆƒ
Üƒ²b²Vô%Ñ•µ%€ˆ­‘…Ñ„¹½™™¥¥…±}}Á¡åÍ¥…±}Í½ÕÉ”¹Á¡åÍ¥…±}¥Ñ•µ}¥¬(€€€€€€€€ˆ€£²nC®ÎàM¥µ9…Ñ¥Ù”ƒ¶fW²và¤ˆèˆˆ¤¬(€€€€€€ˆƒ
Üôˆ­‘…Ñ„¹¬ˆ(ôˆ­‘…Ñ„¹(¬ˆôˆ­‘…Ñ„¹¬(€€€€€€¡‘…Ñ„¹Í•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹˜˜(€€€€€€€=‰©•Ð¹­•åÌ¡‘…Ñ„¹Í•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹¤¹±•¹Ñ ü(€€€€€€€€ˆƒ
Üƒ¶fW²vã®BpƒªâÃ®š€ˆ­=‰©•Ð¹•¹ÑÉ¥•Ì¡‘…Ñ„¹Í•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹¤(€€€€€€€€€€¹µ…À ¡m¡…¹±¥‘t¤ôù¡…¹¬ˆ€Œˆ­¥¤¹©½¥¸ ˆ°€ˆ¤èˆˆ¤¬(€€€€€€ˆ€¼ôˆ­‘…Ñ„¹¬ˆPôˆ­‘…Ñ„¹P¬(€€€€€€ˆƒ
Üƒ².ƒªÞpƒ²"c²žD½9…Ñ¥Ù”€Ã¶j0ƒ
Üƒ²Ös².€ƒ²s®Êƒ².s²š0ƒ²z³²vã²štƒ²^²v0ˆ¬(€€€€€€ˆƒ
ÜM¥µALƒ²êC².s®*Pƒ²
³²j§¶Vpƒ².“¶Z$ƒ®ÂS²vÓ®#®š³®Îƒ®Ú®š°ˆì(€€€½¹ÍÐ‘•Ñ…¥±Ìô ‰Í•…Í½¸µ‰Õ¥±µÁ•¹‘¥¹œˆ¤ì(€€€€ ‰Í•…Í½¸µ‰Õ¥±µµ¥ÍÍ¥¹œˆ¤¹É•Á±…•¡¥±‘É•¸ ¤ì(€€€‘•Ñ…¥±Ì¹¡¥‘‘•¸õÑÉÕ”ì(€€€É•ÑÕÉ¸ì(€ô(€½¹ÍÐ¹Õµ•É¥ŒõÍÑ•À¹Í•±•Ñ•‘}…ÕÑ½}ØÈÈÉ}¹Õµ•É¥}ÁÉ•Ù¥•Ý}Õ¹…‘µ¥ÑÑ•ü¹…±Õ±…Ñ¥½¸ì(€½¹ÍÐ…ÕÑ½<õÍ½ÕÉ”¹…ÕÑ½µ…Ñ¥}}=}µ•…ÍÕÉ•µ•¹Ñ}…¹‘¥‘…Ñ•Í}Õ¹…‘µ¥ÑÑ•ì(€½¹ÍÐµ•…ÍÕÉ•‘õÍ½ÕÉ”¹…ÕÑ½µ…Ñ¥}}¹…Ñ¥Ù•}µ•…ÍÕÉ•µ•¹ÑÍ}Õ¹…‘µ¥ÑÑ•ì(€½¹ÍÐµ•…ÍÕÉ•‘<õÍ½ÕÉ”¹…ÕÑ½µ…Ñ¥}=}¹…Ñ¥Ù•}µ•…ÍÕÉ•µ•¹ÑÍ}Õ¹…‘µ¥ÑÑ•ì(€½¹ÍÐ…ÕÑ½±…Í¬õÍ½ÕÉ”¹…ÕÑ½}½‰Í•ÉÙ•‘}™±…Í­}‰Õ‘•Ñ}ÁÉ•Ù¥•Ý}Õ¹…‘µ¥ÑÑ•ì(€½¹ÍÐÍ½ÕÉ••™…Õ±ÑõÍ½ÕÉ”¹…ÕÑ½µ…Ñ¥}‘•™…Õ±Ñ}}Í½ÕÉ•}Í•±•Ñ¥½¹}Õ¹…‘µ¥ÑÑ•ì(€½¹ÍÐ½É¥¥¹…±Y•É¥™¥•‘õÍ½ÕÉ”¹½É¥¥¹…±})}}Ù•É¥™¥•‘}½µÁ½¹•¹ÑÍ}¹½Ñ}™Õ±±}•¹Ù¥É½¹µ•¹Ðü¹ì(€¹½‘”¹Ñ•áÑ½¹Ñ•¹Ðô¡É•…‘äü‹².s²š0ƒ¶fcªÊôƒ²“²æ`ƒ²f®Ž0ˆè‹²nC®Îàƒ²"c²žG
ßªÊ²štƒ²ž¶Z$ƒªÊÃªÎð€£²“²æ`ƒ®¾ã²f®Ž0¤ˆ¤¬(€€€€ˆƒ
Üƒ²jS²Ê´ƒ®æ3®Np€ˆ¬¡Í½Á”¹…µ•}‰Õ¥±‘ñð‹ŠLˆ¤¬(€€€€¡Í½Á”¹Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥üˆƒ
Üƒ²ž²‚T%Ñ•µ%€ˆ­Í½Á”¹Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥èˆˆ¤¬(€€€€¡Í½Á”¹Í•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹˜˜(€€€€€=‰©•Ð¹­•åÌ¡Í½Á”¹Í•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹¤¹±•¹Ñ ü(€€€€€€ˆƒ
Üƒ²ƒ¶tƒªâÃ®š€ˆ­=‰©•Ð¹•¹ÑÉ¥•Ì¡Í½Á”¹Í•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹¤(€€€€€€€€¹µ…À ¡m¡…¹±¥‘t¤ôù¡…¹¬ˆ€Œˆ­¥¤¹©½¥¸ ˆ°€ˆ¤èˆˆ¤¬(€€€€¡Í½Á”¹Í½ÕÉ•}Ñ…É•Ñ}Í½­•Ñ}½Õ¹Ðüˆƒ
Ü€ˆ¬¡™½ÉUÍ•ÉY…É¥…¹Ðü‹ªÂs®Îƒ²ƒ¶tˆè‹².s²š0ƒ®
Ó®Ú ƒ®2¶Fpˆ¤¬ˆƒ²3²òL€ˆ­Í½Á”¹Í½ÕÉ•}Ñ…É•Ñ}Í½­•Ñ}½Õ¹Ð¬‹ªÂp€¡M¥µƒ²‚²j¤ƒ®¾ãªÊ²št¤ˆèˆˆ¤¬(€€€€¡Í½Á”¹…µ•}‰Õ¥±‘}Í½ÕÉ”ôôô‰	1%iiI}AU	1%}IQ%1}-Hˆüˆ€¡I•Ñ…¥°ƒ²zC®>d¤ˆèˆˆ¤¬(€€€€ˆƒ
Üƒ²nC®Îà€ˆ¬¡ÍÑ•À¹Í½ÕÉ•}ÍÑ…•}ÍÑ…ÑÕÍññ‘…Ñ„ü¹Í½ÕÉ•}ÍÑ…”ü¹ÍÑ…ÑÕÍñð‹®¾ã¶fW²‚Tˆ¤¬(€€€€ˆƒ
Üƒ²îÓ¶23²vð€ˆ¬¡Í½ÕÉ”¹ÍÑ…ÑÕÍññÍÑ•À¹Í½ÕÉ•}½µÁ¥±…Ñ¥½¹}ÍÑ…ÑÕÍñð‹®2ªâÀˆ¤¬(€€€€ˆƒ
ÜƒªÒ²â„€ˆ¬¡ÍÑ•À¹¹…Ñ¥Ù•}}ÍÑ…ÑÕÍñð‹®2ªâÀˆ¤¬(€€€€¡…ÕÑ½<ü¹Í½ÕÉ•}½¹±äôôõÑÉÕ”˜™…ÕÑ½<¹…¹‘¥‘…Ñ•}½Õ¹ÐøÀü(€€€€€€ˆƒ
Ü½<ƒ²zC®>dƒ®ÂsªÊ°€ˆ­…ÕÑ½<¹…¹‘¥‘…Ñ•}½Õ¹Ð¬‹ªÆÐ£²â‡²‚Tƒ¶n®ÎÓ
ß®¾ã²*ç²và¤ˆèˆˆ¤¬(€€€€¡µ•…ÍÕÉ•‘ü¹ÍÑ…ÑÕÌôôô‰UQ=}}9Q%Y}5MUI}M=UI}=91dˆü(€€€€€€ˆƒ
Ü9…Ñ¥Ù”€ˆ­µ•…ÍÕÉ•‘¹…ÑÑ•µÁÑ•¬ˆ¼ˆ­µ•…ÍÕÉ•‘¹Ñ½Ñ…±}Í½ÕÉ•}…¹‘¥‘…Ñ•Ì¬(€€€€€€‹ªÆÐ£®¾ã²*ç²và¤ˆèˆˆ¤¬(€€€€¡µ•…ÍÕÉ•‘<ü¹ÍÑ…ÑÕÌôôô‰UQ=}=}9Q%Y}5MUI}M=UI}=91dˆü(€€€€€€ˆƒ
Ü<9…Ñ¥Ù”€ˆ­µ•…ÍÕÉ•‘<¹…ÑÑ•µÁÑ•¬ˆ¼ˆ­µ•…ÍÕÉ•‘<¹Ñ½Ñ…±}Í½ÕÉ•}…¹‘¥‘…Ñ•Ì¬(€€€€€€‹ªÆÐ£²C®Îƒ²â‡²‚Tƒ¶n®ÎÓ
ß®¾ã²*ç²và¤ˆèˆˆ¤¬(€€€€¡Í½ÕÉ••™…Õ±Ñü¹ÍÑ…ÑÕÌôôô‰UQ=}U1Q}}M=UI}%Q5}M1Q}U95%QQˆü(€€€€€€€€ˆƒ
Üƒ®2¶Fp%Ñ•µ%€ˆ­Í½ÕÉ••™…Õ±Ñ¹Í•±•Ñ•‘}Á¡åÍ¥…±}¥Ñ•µÍ}Õ¹…‘µ¥ÑÑ•¹™±…Í­}¥Ñ•µ}¥¬(€€€€€€€€ˆ€£².s²š0ƒ²nC®Îàƒ²ÖsªÎƒ¶J#²ž ƒ¶n®ÎÓ
ß²Ös²‚ƒ²b²Vôƒ²ÚS²Êpƒ²V®.`¤ˆèˆˆ¤¬(€€€€¡½É¥¥¹…±Y•É¥™¥•‘ü¹Í½ÕÉ•}Ù•É¥™¥…Ñ¥½¸ôôô‰aQ}9Q%Yˆü(€€€€€€€€ˆƒ
Üƒ²nC®Îàƒ².“²â„€ˆ­½É¥¥¹…±Y•É¥™¥•‘¹É…Ñ¥¹œ¬ˆ€£¶fcªÊôƒ²‚W².tƒ®NÇ®†tƒ²‚¤ˆèˆˆ¤¬(€€€€¡Í½Á”¹™½ÕÉ}ÍÑ…Ñ}½É‘¥¹…Éå}‘•™…Õ±Ñ}É•ÅÕ•ÍÑ•ôôõÑÉÕ”ü(€€€€€€€€ˆƒ
Üƒ²vó®Âc®ÎÓ²t€Ó²ŠƒªâÃ®Îàƒ®ÂÃ²æ`ƒ²jS²Ê´£¶*ç²"c¶j£ªÎðM¥µƒ®.Ó®.ä¤ˆè(€€€€€Í½Á”¹™½ÕÉ}ÍÑ…Ñ}½É‘¥¹…Éå}Í½ÕÉ•}É•ÅÕ•ÍÑ•ôôõÑÉÕ”ü(€€€€€€€€ˆƒ
Üƒ²vó®Âc®ÎÓ²t€Ó²Šƒ².s²š0ƒ²nC®Îàƒ²"c²žDƒ²jS²Ê´¡(ƒ²*ç²vã
ß®ÂÃ²æ`ƒ®Î®>¤ˆèˆˆ¤¬(€€€€¡‘¥…¹½Í•¹½É•=Ý¹•ÉMÕµµ…Éäü(€€€€€€ˆƒ
Üƒ¶V²"`½(½½<ƒ²nC®Îà€ˆ­‘¥…¹½Í•¹½É•=Ý¹•ÉMÕµµ…Éäèˆˆ¤¬(€€€€ˆƒ
Üƒ².“¶Z$ƒªÊ÷®†p€ˆ­‘¥…¹½Í•¹µ½‘”¬(€€€€ˆƒ
Üƒ².ƒªÞp9…Ñ¥Ù”€ˆ¬¡9Õµ‰•È¡‘…Ñ„ü¹¹…Ñ¥Ù•}…±±Ì¥ñðÀ¤¬‹¶j0ˆ¬(€€€€¡…ÕÑ½±…Í¬ü¹ÍÑ…ÑÕÌôôô‰=9}=	MIY}1M-}9=}=%1}9U5I%}AIY%]}U95%QQˆü(€€€€€€¡Í½Á”¹…ÕÑ½}Í•±•Ñ}½‰Í•ÉÙ•‘}}¹½}½¥°ôôõÑÉÕ”ü(€€€€€€€€ˆƒ
ÜƒªÒ²â„€ÇªÂ²†Äƒ²ƒ¶tƒ²jS²Ê·
ßªâÃ®šƒ®¾ã²
³²j¤£².“²‚pƒ²nC®Îàƒ²vã²štƒ®2ªâÀ¤ˆè(€€€€€€€€ˆƒ
ÜƒªÒ²â„€ÇªÂ²†Äƒ
ÜƒªâÃ®šƒ®¾ã²‚²j¤ƒªÂ²‚T£ªÎ×².tƒ²ƒ¶tƒ²V®.`¤ˆ¤èˆˆ¤¬(€€€€¡¹Õµ•É¥Œü¹¹Õµ•É¥}ÁÉ•Ù¥•Ý}½¹±äôôõÑÉÕ”˜™¹Õµ•É¥Œ¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõ™…±Í”ü(€€€€€€€ˆƒ
ÜƒªÒ²â„ƒ²"c²æ`£®¾ã²*ç²và¤ôˆ­¹Õµ•É¥Œ¹É•™•É•¹•}¬(€€€€€€€ˆ(ôˆ­¹Õµ•É¥Œ¹(¬ˆôˆ­¹Õµ•É¥Œ¹¬(€€€€€€€ˆ<ôˆ­=‰©•Ð¹Ù…±Õ•Ì¡¹Õµ•É¥Œ¹™¥á•‘}=ññíô¤¹É•‘Õ” ¡„±ˆ¤ôù„­9Õµ‰•È¡‰ñðÀ¤°À¤¬(€€€€€€€ˆ€¼ôˆ­¹Õµ•É¥Œ¹‰…Í•}¬ˆPôˆ­¹Õµ•É¥Œ¹™¥¹…±}Pèˆˆ¤¬(€€€€ˆƒ
Üƒ¶fcªÊôƒ®ž“®.#¶:c²*“¶*à€ˆ¬¡ÍÑ•À¹Ù•ÉÍ¥½¹•‘}•¹Ù¥É½¹µ•¹Ñ}Í½ÕÉ•}ÍÑ…”ü¹ÍÑ…•}ÍÑ…ÑÕÍñð‹²z®‚”ƒ®2ªâÀˆ¤¬(€€€€ˆƒ
Üƒ²ž®. ƒ¶V·®ª¤€ˆ­Õ¹¥ÅÕ”¹±•¹Ñ ¬‹ªÂp£²^Ã²ƒ¶>³¶V ¤ƒ
ÜALƒ²Ös²‚¶fP€Ã¶j0ˆ¬(€€€€¡Í½Á”¹ÕÍ•É}¡…É…Ñ•É}½É}ÑÉ¥¹­•ÑÍ}É•ÅÕ¥É•ôôõ™…±Í”üˆƒ
Üƒ²
³²j§²z@ƒ²z—®æƒ²z®‚”ƒ²^²v0ˆèˆˆ¤¬(€€€€¡µ¥ÍÍ¥¹M•…Í½¹M½Á”üˆƒ
Üƒ¶b²z°ƒ².s²š3
ß®‚#²vÓ®Npƒ®ÊS²rƒ®¾ãªÊ²št£¶fcªÊôƒ²“²æ`ƒ®ÎÓ®–`¤ˆèˆˆ¤ì(€€¼¼AÉ•Í•ÉÙ”™Õ±°Í½ÕÉ”½9…Ñ¥Ù”‘¥…¹½ÍÑ¥Ì™½ÈÑÉ½Õ‰±•Í¡½½Ñ¥¹œ°Ý¥Ñ¡½ÕÐ(€€¼¼ÑÉ•…Ñ¥¹œ‘•Á•¹‘•¹ÐA9%9É½ÝÌ…ÌÍ•Á…É…Ñ”ÕÍ•Èµ™…¥¹œ™…¥±ÕÉ•Ì¸(€Ñ•¡¹¥…°¹Ñ•áÑ½¹Ñ•¹Ðõ¹½‘”¹Ñ•áÑ½¹Ñ•¹Ðì(€Ñ•¡¹¥…±A…¹•°¹¡¥‘‘•¸õ™…±Í”ì(€¹½‘”¹Ñ•áÑ½¹Ñ•¹ÐõÉ•…‘äü(€€€€‹².s²š0½(½½<ƒªÊ²štƒ¶fcªÊôƒ²“²æ`ƒ²f®Ž0ƒ
Üƒ² ƒ²ã²c²v`ƒ²3²òO
ß²b²V÷
ßªâÃ®šƒªÖ³²Ç²v ƒ®Î®>®†pƒ¶fW²vã¶V§®.#®.¸ˆè(€€€©½¥¹•ôôô‰É}]1}9%QM})=%9}MM=9}=9%Q%=9M}A9%9ˆü(€€€€‹².s²š0ƒ²öc¶C²â€ƒ¶n®ÎÐƒªÊÃ¶V¤ƒ²f®Ž0ƒ
Ü€ˆ­‘¥…¹½Í•¹µ½‘”¬(€€€€ˆƒ
Ü€ˆ­‘¥…¹½Í•¹™¥ÉÍÑ5¥ÍÍ¥¹œè(€€€€‹².s²š0ƒ¶fcªÊôƒ²“²æ`ƒ®ÎÓ®–`ƒ
Ü€ˆ­‘¥…¹½Í•¹µ½‘”¬(€€€€ˆƒ
Ü€ˆ­‘¥…¹½Í•¹™¥ÉÍÑ5¥ÍÍ¥¹œì(€½¹ÍÐ‘•Ñ…¥±Ìô ‰Í•…Í½¸µ‰Õ¥±µÁ•¹‘¥¹œˆ¤±±¥ÍÐô ‰Í•…Í½¸µ‰Õ¥±µµ¥ÍÍ¥¹œˆ¤ì(€±¥ÍÐ¹É•Á±…•¡¥±‘É•¸ ¤ì(€™½È¡½¹ÍÐµ¥ÍÍ¥¹œ½˜Õ¹¥ÅÕ”¥ì(€€€½¹ÍÐ¥Ñ•´õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰±¤ˆ¤ì(€€€¥Ñ•´¹Ñ•áÑ½¹Ñ•¹ÐõMÑÉ¥¹œ¡µ¥ÍÍ¥¹œ¤ì(€€€±¥ÍÐ¹…ÁÁ•¹‘¡¥±¡¥Ñ•´¤ì(€ô(€‘•Ñ…¥±Ì¹¡¥‘‘•¸õÕ¹¥ÅÕ”¹±•¹Ñ ôôôÀì)ô)½¹ÍÐÍ½ÕÉ•É•‘•¹Ñ¥…±¥•±‘Ìõl(€l‰Í½ÕÉ”µ‰±¥éé…Éµ¥ˆ°‰‰±¥éé…É‘}±¥•¹Ñ}¥‰t°(€l‰Í½ÕÉ”µ‰±¥éé…ÉµÍ•É•Ðˆ°‰‰±¥éé…É‘}±¥•¹Ñ}Í•É•Ð‰t°(€l‰Í½ÕÉ”µÝ°µ¥ˆ°‰Ý±}±¥•¹Ñ}¥‰t°(€l‰Í½ÕÉ”µÝ°µÍ•É•Ðˆ°‰Ý±}±¥•¹Ñ}Í•É•Ð‰t)tì)…Íå¹Œ™Õ¹Ñ¥½¸É•™É•Í¡M½ÕÉ•É•‘•¹Ñ¥…±MÑ…ÑÕÌ ¤ì(€½¹ÍÐÍÑ…ÑÕÌõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í½ÕÉ”µÉ•‘•¹Ñ¥…±Ì½ÍÑ…ÑÕÌˆ¤ì(€€ ‰Í½ÕÉ”µÉ•‘•¹Ñ¥…±ÌµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô (€€€€…ÍÑ…ÑÕÌ¹ÍÕÁÁ½ÉÑ•ü‰]¥¹‘½ÝÌƒ²zCªÊ¤ƒ²šw®ªƒªÒ®š³²z@ƒ²‚²j¤ƒªâÃ®*—²z®.#®.¸ˆè(€€€ÍÑ…ÑÕÌ¹½¹™¥ÕÉ•ü‰	±¥éé…É“
Ý]0A$ƒ²vã²šw²‚W®ÎÐƒ²‚²z—®B ƒ
Üƒ².“²‚pA$ƒ²vã²šwªÎðƒ²Ös².€ƒ².s²š0ƒ²‚GªÞðƒªÚ3¶Vs²v ƒ²V²žƒ®Î®>ƒ¶fW²vã²vÐƒ¶V²jS¶V§®.#®.¸ˆè(€€€€‹²‚²z—®BpA$ƒ²vã²šw²‚W®ÎÓªÂ ƒ²^²*×®.#®.¸ƒ² ƒ².s²š0ƒªÂÇ².ƒ²^@ƒ²vã²šw²vÐƒ¶V²jS¶V€ƒªÊ÷²jÀƒ®NÇ®†w¶Vc²ã²jP¸ˆ¤ì(€€ ‰Í½ÕÉ”µÉ•‘•¹Ñ¥…±ÌµÍ…Ù”µ‰Ñ¸ˆ¤¹‘¥Í…‰±•ô…ÍÑ…ÑÕÌ¹ÍÕÁÁ½ÉÑ•‘ñð…ÍÑ…Ñ”¹Ñ½­•¸ì(€€ ‰Í½ÕÉ”µÉ•‘•¹Ñ¥…±Ìµ±•…Èµ‰Ñ¸ˆ¤¹‘¥Í…‰±•ô…ÍÑ…ÑÕÌ¹ÍÕÁÁ½ÉÑ•‘ñð…ÍÑ…ÑÕÌ¹½¹™¥ÕÉ•‘ñð…ÍÑ…Ñ”¹Ñ½­•¸ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸Í…Ù•M½ÕÉ•É•‘•¹Ñ¥…±Ì ¤ì(€½¹ÍÐÍÑ…ÑÕÌô ‰Í½ÕÉ”µÉ•‘•¹Ñ¥…±ÌµÍÑ…ÑÕÌˆ¤ì(€½¹ÍÐÁ…å±½…õíôì(€™½È¡½¹ÍÐm¥±­•åt½˜Í½ÕÉ•É•‘•¹Ñ¥…±¥•±‘Ì¥ì(€€€Á…å±½…‘m­•åtô¡¥¤¹Ù…±Õ”ì(€€€¥˜ …Á…å±½…‘m­•åuññÁ…å±½…‘m­•åt¹ÑÉ¥´ ¤„ôõÁ…å±½…‘m­•åt¤(€€€€€Ñ¡É½ÜÉÉ½È ‹®ƒªÂs²v`A$ƒ²vã²šw²‚W®ÎÓ®–ðƒ®ª£®F@ƒ²‚W¶fW¶z ƒ²z®‚—¶VÓ²Vðƒ¶V§®.#®.¸ˆ¤ì(€ô(€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹²vÐ]¥¹‘½ÝÌƒªÎ²‚W²v`ƒ²zCªÊ¤ƒ²šw®ªƒªÒ®š³²zC²^@A$ƒ²vã²šw²‚W®ÎÓ®–ðƒ²‚²z—¶Vƒªæ3²jPüƒ²fã®Ú ƒ²s®Ê®†pƒ¶
“®–ðƒ²‚²‡¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤¥É•ÑÕÉ¸ì(€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‰]¥¹‘½ÝÌƒ²zCªÊ¤ƒ²šw®ªƒªÒ®š³²zC²^@A$ƒ¶
ƒ²‚²z”ƒ²’GŠ˜ˆì(€ÑÉäì(€€€…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í½ÕÉ”µÉ•‘•¹Ñ¥…±Ì½Í…Ù”ˆ±íµ•Ñ¡½è‰A=MPˆ±Á…å±½…‘ô¤ì(€€€€¼¼ÍÕ•ÍÍ™Õ°ÝÉ¥Ñ”¥Ì¹½Ð„ÁÉ½Ù¥‘•È…ÕÑ¡•¹Ñ¥…Ñ¥½¸Ñ•ÍÐ¸(€€€…Ý…¥ÐÉ•™É•Í¡M½ÕÉ•É•‘•¹Ñ¥…±MÑ…ÑÕÌ ¤ì(€€€™½È¡½¹ÍÐm¥‘t½˜Í½ÕÉ•É•‘•¹Ñ¥…±¥•±‘Ì¤¡¥¤¹Ù…±Õ”ôˆˆì(€€€Í•Ñ9½Ñ¥” ‰A$ƒ¶
ƒ²‚²z”ƒ¶fW²vàƒ²f®Ž0ƒ
Üƒ².“²‚pƒ²‚sªÎ×²z@ƒ²vã²šw²v ƒ².s²š0ƒ²nC®Îàƒ²"c²žDƒ².pƒªÊ²šw®B§®.#®.¸ˆ¤ì(€õ…Ñ ¡•ÉÈ¥ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‰A$ƒ¶
ƒ²‚²z”ƒ².“¶2 € ˆ­•ÉÈ¹µ•ÍÍ…”¬ˆ¤¸ƒªÂK²vƒ¶fW²vã¶VcªÎ€ƒ®.“².pƒ²‚²z—¶Vc²ã²jP¸ˆì(€€€Ñ¡É½Ü•ÉÈì(€õ™¥¹…±±äì(€€€™½È¡½¹ÍÐ­•ä½˜=‰©•Ð¹­•åÌ¡Á…å±½…¤¥Á…å±½…‘m­•åtôˆˆì(€ô)ô)…Íå¹Œ™Õ¹Ñ¥½¸±•…ÉM½ÕÉ•É•‘•¹Ñ¥…±Ì ¤ì(€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹²vÐ]¥¹‘½ÝÌƒªÎ²‚W²^@ƒ²‚²z—®Bpƒ®F@A$ƒ²vã²šw²‚W®ÎÓ®–ðƒ²
·²‚s¶Vƒªæ3²jPüƒªâÃ²†Ðƒ².s²š0ƒ®6Ã²vÓ¶Ã
ß²ã²c²v ƒ®ÎÓ²†Ó®B§®.#®.¸ˆ¤¥É•ÑÕÉ¸ì(€…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í½ÕÉ”µÉ•‘•¹Ñ¥…±Ì½±•…Èˆ±íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éíõô¤ì(€™½È¡½¹ÍÐm¥‘t½˜Í½ÕÉ•É•‘•¹Ñ¥…±¥•±‘Ì¤¡¥¤¹Ù…±Õ”ôˆˆì(€Í•Ñ9½Ñ¥” ‰A$ƒ²vã²šw²‚W®ÎÐƒ²
·²‚pƒ²f®Ž0ƒ
Üƒ²‚²z—®Bpƒ².s²š0ƒªÊÃªÎó®*Pƒ®ÎªÊ÷¶Vc²ž ƒ²V+²Vc²*×®.#®.¸ˆ¤ì(€…Ý…¥ÐÉ•™É•Í¡M½ÕÉ•É•‘•¹Ñ¥…±MÑ…ÑÕÌ ¤ì)ô(¼¼=¹”±½…°¥¹ÁÕÐÉÕ±”™½ÈÑ¡”Õ¥‘”°Í•±•Ñ•ÁÉ•Á…É…Ñ¥½¸…¹É•ÅÕ•ÍÐ¸)™Õ¹Ñ¥½¸Í•±•Ñ•‘M½­•Ñ%¹ÁÕÑ%ÍÍÕ” ¥ì(€½¹ÍÐÉ…Üõ™¥•± ‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ¤±Ñ½Ñ…°õ9Õµ‰•È¡É…Ü¤ì(€½¹ÍÐ•´õ™¥•± ‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ¤ì(€¥˜¡•´˜˜ „½ylÄ´åulÀ´åt¨¼¹Ñ•ÍÐ¡•´¥ñð…9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡9Õµ‰•È¡•´¤¥ññ9Õµ‰•È¡•´¤øäääääääää¤¤(€€€É•ÑÕÉ¸í½‘”è‰UMI}MA%1}5}%}%9Y1%ˆ±™¥•±è‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ°(€€€€€µ•ÍÍ…”è‹¶*ç²"c®ÎÓ²t%Ñ•µ%®*Pƒ²b³®ÂS®–àƒ²ZG²v`ƒ²‚W²"c²^³²Vðƒ¶V§®.#®.¸‰ôì(€¥˜ „½ylÀ´åt¬¼¹Ñ•ÍÐ¡É…Ü¥ñð…9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Ñ½Ñ…°¥ññÑ½Ñ…°ðÑññÑ½Ñ…°øØÐ¤(€€€É•ÑÕÉ¸í½‘”è‰UMI}M=-Q}Q=Q1}%9Y1%ˆ±™¥•±è‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ°(€€€€€µ•ÍÍ…”è‹²‚²ÊÐƒ²3²òLƒ²"c®*P€ÑøØÓªÂs²^³²Vðƒ¶V§®.#®.¸‰ôì(€¥˜¡•´˜™Ñ½Ñ…°ðÔ¤(€€€É•ÑÕÉ¸í½‘”è‰UMI}M=-Q}Q=Q1}%9Y1%ˆ±™¥•±è‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ°(€€€€€µ•ÍÍ…”è‹¶*ç²"c®ÎÓ²tƒ²
³²j¤ƒ².pƒ²‚²ÊÐƒ²3²òLƒ²"c®–ð€×ªÂpƒ²vÓ²²ró®†pƒ²z®‚—¶VcªÆÃ®
`ƒ¶*ç²"c®ÎÓ²w²vƒ®¾ã²
³²j§²ró®†pƒ®ÎªÊ÷¶Vc²ã²jP¸‰ôì(€É•ÑÕÉ¸¹Õ±°ì)ô)™Õ¹Ñ¥½¸É•ÅÕ¥É•M•±•Ñ•‘M½­•Ñ%¹ÁÕÐ ¥ì(€½¹ÍÐ¥ÍÍÕ”õÍ•±•Ñ•‘M½­•Ñ%¹ÁÕÑ%ÍÍÕ” ¤ì(€¥˜¡¥ÍÍÕ”¥Ñ¡É½Ü=‰©•Ð¹…ÍÍ¥¸¡ÉÉ½È¡¥ÍÍÕ”¹µ•ÍÍ…”¤±ì(€€€±½…±%¹ÁÕÑ½‘”é¥ÍÍÕ”¹½‘”±±½…±%¹ÁÕÑ¥•±é¥ÍÍÕ”¹™¥•±‘ô¤ì)ô)™Õ¹Ñ¥½¸ÕÁ‘…Ñ•M•…Í½¹M½­•Ñ	É•…­‘½Ý¸ ¤ì(€½¹ÍÐÑ½Ñ…°õ9Õµ‰•È¡™¥•± ‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ¤¤ì(€½¹ÍÐÍÁ•¥…°õ™¥•± ‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ¤„ôôˆˆüÄèÀì(€½¹ÍÐ¥ÍÍÕ”õÍ•±•Ñ•‘M½­•Ñ%¹ÁÕÑ%ÍÍÕ” ¤±¹½Ñ”ô ‰Í•…Í½¸µÍ½­•Ðµ‰É•…­‘½Ý¸ˆ¤ì(€¹½Ñ”¹Ñ•áÑ½¹Ñ•¹Ðõ¥ÍÍÕ”ý¥ÍÍÕ”¹µ•ÍÍ…”è(€€€€€€‹²vó®Âc®ÎÓ²t€ˆ¬¡Ñ½Ñ…°µÍÁ•¥…°¤¬‹ªÂp€¬ƒ¶*ç²"c®ÎÓ²t€ˆ­ÍÁ•¥…°¬(€€€€€€‹ªÂp€ôƒ²‚²ÊÐƒ²3²òL€ˆ­Ñ½Ñ…°¬‹ªÂpƒ
Üƒ®ÎªÊôƒ².pƒ² ƒªÖ³²Äƒ²z³ªÊ²štƒ¶V²jPˆì(€€¼¼HÔ­••ÁÌ½É‘¥¹…Éä•áÁ±…¹…Ñ½ÉäÑ•áÐ¡¥‘‘•¸ì…ÑÕ…°¥¹Ù…±¥¥¹ÁÕÐ¥ÌÙ¥Í¥‰±”¸(€¹½Ñ”¹¡¥‘‘•¸ô…¥ÍÍÕ”ì(€™½È¡½¹ÍÐm¥±½Ý¹•Ét½˜ml‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ°‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ð‰t°(€€€l‰Í•…Í½¸µÙ•É¥™¥•µÍÁ•¥…°µ•´ˆ°‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥‰ut¥ì(€€€½¹ÍÐ”ô¡¥¤ì(€€€”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ¥¹Ù…±¥ˆ±MÑÉ¥¹œ¡¥ÍÍÕ”ü¹™¥•±ôôõ½Ý¹•È¤¤ì(€€€¥˜¡¥ÍÍÕ”ü¹™¥•±ôôõ½Ý¹•È¥”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ‘•ÍÉ¥‰•‘‰äˆ°‰Í•…Í½¸µÍ½­•Ðµ‰É•…­‘½Ý¸ˆ¤ì(€€€•±Í””¹É•µ½Ù•ÑÑÉ¥‰ÕÑ” ‰…É¥„µ‘•ÍÉ¥‰•‘‰äˆ¤ì(€ô(€É•ÑÕÉ¸¥ÍÍÕ”ì)ô)½¹ÍÐ½ÁÑ¥µ¥é•ÉMÑ…ÉÑ1…‰•±Ìõì(€=AQ%5%iI}%9AUPè‹²ƒ¶tƒ²z®‚”ƒ®Â<ƒ²“²æ`ƒ¶fcªÊôƒ¶fW²vàˆ°(€=AQ%5%iI}MQQ%è‹²ƒ¶tƒ²z—®æ²v`ƒ²‚W¶fW¶Vpƒ²‚W²‚É…Ñ¥¹œƒ¶fW²vàƒ
Üƒ²êC².pƒ²jÃ²€ƒ²z³²
³²j¤ˆ°(€=AQ%5%iI}AI=%1è‹²Ös²Šƒ®2¶Fpƒ¶R®†s¶Vƒ®Â<!5Xƒ²b#²
ÀƒªÖ³²Ç
ßªÊ²štˆ°(€=AQ%5%iI}MMM%=8è‹².“¶Z$ƒ²ã²`ƒ®Â<ƒ²‚²z”ƒ²†ÃªÆÐƒ¶fW²vàˆ°(€=AQ%5%iI}1U9 è‰M¥µƒ¶n®ÎÐƒ¶>'ªÂ ƒ²zG²^²z@ƒ².s²zDˆ)ôì)½¹ÍÐ½ÁÑ¥µ¥é•É1½…±MÑ…ÉÑ1…‰•±Ìõì(€9Y%I=959Pè‹¶b²z°ƒ²ƒ¶tƒ®Â<ƒªâÃ²†Ðƒ².s²š0ƒ¶fcªÊôƒ¶fW²vàˆ°(€=AQ%=9Lè‹²ƒ¶tƒ²z—®æ
ß®ž#®Ú
ß²3®ª£¶J ƒ²^ÃªÊÀƒ¶fW²vàˆ°(€=9%I4è‹²Ös²ŠƒªÎ²
Àƒ²†ÃªÆÐƒ¶fW²vàˆ)ôì)™Õ¹Ñ¥½¸½ÁÑ¥µ¥é•ÉMÑ…ÉÑÑ¥Ù¥ÑåQ•áÐ¡…Ñ¥Ù¥Ñä¥ì(€É•ÑÕÉ¸5…Ñ ¹™±½½È ¡…Ñ”¹¹½Ü ¤µ…Ñ¥Ù¥Ñä¹ÍÑ…ÉÑ•¤¼ÄÀÀÀ¤¬‹²Ò ƒªÊ÷ªÎðƒ
Ü€ˆ¬(€€€€¡½ÁÑ¥µ¥é•ÉMÑ…ÉÑ1…‰•±Ím…Ñ¥Ù¥Ñä¹Á¡…Í•uññ½ÁÑ¥µ¥é•É1½…±MÑ…ÉÑ1…‰•±Ím…Ñ¥Ù¥Ñä¹Á¡…Í•uñð(€€€€€€‹²s®Êƒ²’®æƒ²¶pƒ¶fW²vàƒ²’Dˆ¤ì)ô)™Õ¹Ñ¥½¸‰•¥¹=ÁÑ¥µ¥é•ÉMÑ…ÉÑÑ¥Ù¥Ñä¡‘•™•ÉM•ÉÙ•Èõ™…±Í”¥ì(€½¹ÍÐÁÉ½É•ÍÍ%õÝ¥¹‘½Ü¹ÉåÁÑ¼ü¹•ÑI…¹‘½µY…±Õ•Ìü(€€€ÉÉ…ä¹™É½´¡Ý¥¹‘½Ü¹ÉåÁÑ¼¹•ÑI…¹‘½µY…±Õ•Ì¡¹•ÜU¥¹ÐáÉÉ…ä ÄØ¤¤±ØôùØ¹Ñ½MÑÉ¥¹œ ÄØ¤¹Á…‘MÑ…ÉÐ È°ˆÀˆ¤¤¹©½¥¸ ˆˆ¤é¹Õ±°ì(€½¹ÍÐ…Ñ¥Ù¥ÑäõíÍÑ…ÉÑ•é…Ñ”¹¹½Ü ¤±Á¡…Í”é‘•™•ÉM•ÉÙ•Èü‰9Y%I=959Pˆé¹Õ±±ôì(€ÍÑ…Ñ”¹½ÁÑ¥µ¥é•ÉMÑ…ÉÑÑ¥Ù¥Ñäõ…Ñ¥Ù¥Ñäì(€±•ÐÍÑ½ÁÁ•õ™…±Í”±¥¹±¥¡Ðõ™…±Í”±ÑÉ…­¥¹œô…‘•™•ÉM•ÉÙ•È±¹•áÑA½±°õ…Ñ¥Ù¥Ñä¹ÍÑ…ÉÑ•¬ÄÀÀÀì(€±•Ð±…ÍÑ5•ÍÍ…”õ¹Õ±°ì(€½¹ÍÐÉ•¹‘•Èô ¤ôùì(€€€¥˜¡ÍÑ½ÁÁ•¥É•ÑÕÉ¸ì(€€€½¹ÍÐ‰Õ¥±‘¥¹œô ‰Í•…Í½¸µ‰Õ¥±µÉÕ¹¹¥¹œˆ¤ì(€€€¥˜¡‰Õ¥±‘¥¹œ˜˜…‰Õ¥±‘¥¹œ¹¡¥‘‘•¸˜˜ ‰Í•…Í½¸µ‰Õ¥±µ•±…ÁÍ•ˆ¤¹Ñ•áÑ½¹Ñ•¹Ð¥ì(€€€€€ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤íÉ•ÑÕÉ¸ì€¼¼Ñ¡”•á¥ÍÑ¥¹œÉ•…°Í•…Í½¸ÁÉ½É•ÍÌ½Ý¹ÌÑ¡¥ÌÁ¡…Í”(€€€ô(€€€½¹ÍÐµ•ÍÍ…”ô‹²Ös²‚¶fPƒ².“¶Z$ƒ²’®æƒ²’Dƒ
Ü€ˆ­½ÁÑ¥µ¥é•ÉMÑ…ÉÑÑ¥Ù¥ÑåQ•áÐ¡…Ñ¥Ù¥Ñä¤ì(€€€¥˜¡µ•ÍÍ…”„ôõ±…ÍÑ5•ÍÍ…”¥ì(€€€€€±…ÍÑ5•ÍÍ…”õµ•ÍÍ…”íÍ•Ñ9½Ñ¥”¡µ•ÍÍ…”¤ì(€€€õ•±Í”ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤ì(€ôì(€½¹ÍÐÑ¥¬ô ¤ôùì(€€€É•¹‘•È ¤ì(€€€¥˜ …ÑÉ…­¥¹ñð…ÁÉ½É•ÍÍ%‘ññÍÑ½ÁÁ•‘ññ¥¹±¥¡Ñññ…Ñ”¹¹½Ü ¤ñ¹•áÑA½±°¥É•ÑÕÉ¸ì(€€€¹•áÑA½±°õ…Ñ”¹¹½Ü ¤¬ÈÀÀÀí¥¹±¥¡ÐõÑÉÕ”ì(€€€…Á¤ ˆ½…Á¤½ØÄ½•¹Ù¥É½¹µ•¹Ð½Í•…Í½¸µ‰Õ¥±µÁÉ½É•ÍÌýÉ•ÅÕ•ÍÑ}¥ôˆ­ÁÉ½É•ÍÍ%¤(€€€€€€¹Ñ¡•¸¡‘…Ñ„ôùì(€€€€€€€¥˜¡ÍÑ½ÁÁ•¥É•ÑÕÉ¸ì(€€€€€€€…Ñ¥Ù¥Ñä¹Á¡…Í”õ=‰©•Ð¹¡…Í=Ý¸¡½ÁÑ¥µ¥é•ÉMÑ…ÉÑ1…‰•±Ì±‘…Ñ„ü¹Á¡…Í”¤ý‘…Ñ„¹Á¡…Í”é¹Õ±°ì(€€€€€€€É•¹‘•È ¤ì(€€€€€ô¤¹…Ñ   ¤ôùí¥˜ …ÍÑ½ÁÁ•¥í…Ñ¥Ù¥Ñä¹Á¡…Í”õ¹Õ±°íÉ•¹‘•È ¤íõô¤(€€€€€€¹™¥¹…±±ä  ¤ôùí¥¹±¥¡Ðõ™…±Í”íô¤ì(€ôì(€Ñ¥¬ ¤ì(€½¹ÍÐÑ¥µ•ÈõÝ¥¹‘½Ü¹Í•Ñ%¹Ñ•ÉÙ…°¡Ñ¥¬°ÄÀÀÀ¤ì(€½¹ÍÐÍÑ½Àô ¤ôùì(€€€¥˜¡ÍÑ½ÁÁ•¥É•ÑÕÉ¸ì(€€€ÍÑ½ÁÁ•õÑÉÕ”íÝ¥¹‘½Ü¹±•…É%¹Ñ•ÉÙ…°¡Ñ¥µ•È¤ì(€€€¥˜¡ÍÑ…Ñ”¹½ÁÑ¥µ¥é•ÉMÑ…ÉÑÑ¥Ù¥Ñäôôõ…Ñ¥Ù¥Ñä¥ÍÑ…Ñ”¹½ÁÑ¥µ¥é•ÉMÑ…ÉÑÑ¥Ù¥Ñäõ¹Õ±°ì(€€€¥˜¡±…ÍÑ5•ÍÍ…”„ôõ¹Õ±°˜˜ ‰¹½Ñ¥”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðôôõ±…ÍÑ5•ÍÍ…”¤(€€€€€Í•Ñ9½Ñ¥” ‹²Ös²‚¶fPƒ²’®æƒ²jS²Ê´ƒ²Š®Ž0ƒ
ÜƒªÎ²
Àƒ²¶s®–ðƒ¶fW²vã¶V§®.#®.¸ˆ¤ì(€€€•±Í”ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤ì(€ôì(€ÍÑ½À¹Á¡…Í”õÁ¡…Í”ôùì(€€€¥˜¡ÍÑ½ÁÁ•‘ññÑÉ…­¥¹ñð…=‰©•Ð¹¡…Í=Ý¸¡½ÁÑ¥µ¥é•É1½…±MÑ…ÉÑ1…‰•±Ì±Á¡…Í”¤¥É•ÑÕÉ¸ì(€€€…Ñ¥Ù¥Ñä¹Á¡…Í”õÁ¡…Í”íÉ•¹‘•È ¤ì(€ôì(€ÍÑ½À¹ÍÑ…ÉÑM•ÉÙ•Èô ¤ôùì(€€€¥˜¡ÍÑ½ÁÁ•‘ññÑÉ…­¥¹œ¥É•ÑÕÉ¸ì(€€€ÑÉ…­¥¹œõÑÉÕ”í…Ñ¥Ù¥Ñä¹Á¡…Í”õ¹Õ±°í¹•áÑA½±°õ…Ñ”¹¹½Ü ¤¬ÄÀÀÀíÉ•¹‘•È ¤ì(€ôì(€ÍÑ½À¹ÁÉ½É•ÍÍ%õÁÉ½É•ÍÍ%ì(€É•ÑÕÉ¸ÍÑ½Àì)ô)™Õ¹Ñ¥½¸Í•…Í½¹	Õ¥±‘A¡…Í•1…‰•±Ì ¥ì(€É•ÑÕÉ¸ì(€€€!-}5eQ!}QIPè‹¶b²z°ƒªÊ3²zƒ®æ3®Ns
ß®ª§¶Fp¥±Ù°ƒ²nC®Îàƒ¶fW²vàˆ°(€€€!-}IEUMPè‹²jS²Ê´ƒ²†ÃªÆÐƒ¶fW²vàˆ°(€€€!-}	U%1è‹¶b²z°ƒªÊ3²zƒ®æ3®Npƒ¶fW²vàˆ°(€€€!-}a%MQ%9è‹ªâÃ²†Ðƒ².s²š0ƒ¶fcªÊôƒ¶fW²vàˆ°(€€€]%Q}M=UI}1=,è‹®.“®–àƒ².s²š0ƒ®6Ã²vÓ¶Àƒ²zG²^ƒ²Š®Ž0ƒ®2ªâÀˆ°(€€€UAQ}a%MQ%9}=AQ%=9Lè‹ªâÃ²†Ðƒ¶fcªÊ÷²v`ƒ²ƒ¶tƒ²z—®æ
ß®ž#®Ú ƒ¶fW²vàˆ°(€€€	U%1}9Y%I=959Pè‹².s²š0ƒ¶fcªÊôƒªÖ³²ÚTƒ²’®æˆ°(€€€%M=YI}MM=8è‰	±¥éé…É“
Ý]0ƒ².s²š0ƒ®Â<ƒ®‚#²vÓ®Npƒ²‚W®ÎÐƒ¶fW²vàˆ°(€€€]=}M=UIè‰]…¼ƒ²z—®æ
ß²V²vÓ¶s
ß®6c²‚Èƒ²nC®Îàƒ¶fW²vàƒ®Â<ƒ²"c²žDˆ°(€€€)=%9}MM=9}M=UIè‹².s²š0ƒ²nC®ÎãªÎðƒ®‚#²vÓ®Ns
ß®6c²‚ƒ²‚W®ÎÐƒ®2²†Àˆ°(€€€Q%I}M=UIè‹¶.Ã²ZÐƒ²ã¶*àƒ®Â<ƒ².s²š0ƒ²z—®æƒ¶fW²vàˆ°(€€€M%5}M=UIè‹¶b²z°ƒ®æ3®Ns²v`M¥µƒ®6Ã²vÓ¶Àƒ²nC®Îàƒ¶fW²vàˆ°(€€€=9MU5	1}M=UIè‹²v3².w
ß®²ó²V÷
ß²b²V÷
ßªâÃ®šƒ²nC®Îàƒ®2²†Àˆ°(€€€9!9Q}5	11%M!59Q}M=UIè‹²bªÖ°ƒ®ž#®Ú
ß²z—².w
ß²‚²j¤ƒ²†ÃªÆÐƒ¶fW²vàˆ°(€€€IAIM9QQ%Y}Hè‹®2¶Fpƒ²z—®æ
ß®²ÓªâÀƒ®Â<M¥µƒ¶R®†s¶VƒªÖ³²Äˆ°(€€€YI%e}è‹®2¶Fpƒ²z—®æ!5Xƒ²b#²
Àƒ¶fW²vàˆ°(€€€=5A%1}9Y%I=959Pè‹²z—®æ
ß¶j£ªÎó
ÝM¥µƒ²z®‚”ƒ²nC®Îàƒ¶×¶V¤ˆ°(€€€I%MQI}=9MU5	1Lè‹²v3².w
ß®²ó²V÷
ß²b²Vôƒ²ƒ¶w²ž ƒ®Â<ƒ¶J#²ž ƒ¶fW²vàˆ°(€€€YI%e}(è‹®ÎÓ²tƒ¶J#²ž#
ß²3²òO
ß²b#²
À(ƒ¶fW²vàˆ°(€€€YI%e}}<è‹²b²V÷
ß®²ÓªâÀƒªâÃ®šƒ²b#²
Àƒ¶fW²vàˆ°(€€€I=9%1}	UPè‰½(½½<ƒ®Â<ƒ²Ös²Š!5Xƒ²b#²
Àƒ®2²†Àˆ°(€€€1=1%i}9Y%I=959Pè‹ªÎ×².tƒ¶VsªÖ·²ZÐƒ®ª²æ·
ß²²ã²‚W®ÎÐƒªÂÇ².€ˆ°(€€€%91%i}9Y%I=959Pè‹¶fcªÊôƒªÊÃªÎðƒ®Â<ƒ²
³²j§²z@ƒ®ª§®†tƒ²‚W®š°ˆ(€ôì)ô)™Õ¹Ñ¥½¸Í…™•M•…Í½¹I•ÅÕ•ÍÑ=‰Í•ÉÙ…Ñ¥½¸¡É…Ü¥ì(€¥˜ …É…ÝññÑåÁ•½˜É…Ü„ôô‰½‰©•Ðˆ¥É•ÑÕÉ¸¹Õ±°ì(€½¹ÍÐ±…‰•±ÌõÍ•…Í½¹	Õ¥±‘A¡…Í•1…‰•±Ì ¤ì(€½¹ÍÐÁ¡…Í”õ=‰©•Ð¹¡…Í=Ý¸¡±…‰•±Ì±É…Ü¹±…ÍÑ}Á¡…Í”¤˜™É…Ü¹±…ÍÑ}Á¡…Í”„ôô‰!-}5eQ!}QIPˆýÉ…Ü¹±…ÍÑ}Á¡…Í”é¹Õ±°ì(€½¹ÍÐ•Ù¥‘•¹”õíôì(€™½È¡½¹ÍÐ­•ä½˜l‰!-}	U%1ˆ°‰!-}a%MQ%9ˆ°‰]=}M=UIˆ°‰YI%e}ˆ°‰I=9%1}	UP‰t¥ì(€€€½¹ÍÐÍÑ…ÑÕÌõÉ…Ü¹•Ù¥‘•¹”ü¹m­•åtì(€€€¥˜¡l‰YI%%ˆ°‰IUMˆ°‰=	MIYˆ°‰A9%9‰t¹¥¹±Õ‘•Ì¡ÍÑ…ÑÕÌ¤¥•Ù¥‘•¹•m­•åtõÍÑ…ÑÕÌì(€ô(€É•ÑÕÉ¸í±…ÍÑ}Á¡…Í”éÁ¡…Í”±•Ù¥‘•¹•ôì)ô)™Õ¹Ñ¥½¸Í•…Í½¹	Õ¥±‘…¥±ÕÉ•I•½Ù•Éä¡•ÉÈ¥ì(€½¹ÍÐ½‘”õ•ÉÈ¹µ•ÍÍ…”ì(€¥˜¡½‘”ôôô‰M%5}UII9Q}5}	U%1}5%M5Q ˆ¥É•ÑÕÉ¸ì(€€€­¥¹è‰Í¥µŒˆ±Ñ¥Ñ±”è‹¶b²z°ƒªÊ3²zªÎðƒ²^ÃªÊÃ®BpM¥µƒ®æ3®Npƒ®Ú#²vó²æ`ˆ°(€€€‘•Ñ…¥°è‹¶b²z°ƒªÊ3²z€ˆ¬¡•ÉÈ¹ÕÉÉ•¹Ñ}…µ•}‰Õ¥±‘ñð‹®¾ã¶fW²vàˆ¤¬ˆ€¼M¥µ€ˆ¬¡•ÉÈ¹½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±‘ñð‹®¾ã¶fW²vàˆ¤¬(€€€€€€ˆ¸M¥µƒ²zC®>dƒ¶fW®ÎÓ
ß²“²æc²^C²pƒ¶bã¶f`ƒ²3²*ƒ®bC®*Pƒ².“¶Z'¶23²vó²vƒ¶fW²vã¶Vc²ã²jP¸ƒªâÃ²†Ðƒ¶fcªÊ÷ªÎðƒªÎ²
ÀƒªâÃ®†w²v ƒ²
·²‚s¶Vc²ž ƒ®ž#²ã²jP¸ˆ°(€€€…Ñ¥½¸è‰Í¥µŒˆ±‰ÕÑÑ½¸è‰M¥µƒ²zC®>dƒ¶fW®ÎÐƒ²r²æ`ƒ®ÎÓªâÀˆ(€ôì(€½¹ÍÐ­¹½Ý¸õÍ•…Í½¹	Õ¥±‘I•½Ù•ÉåA±…¸¡¹Õ±°±½‘”¤ì(€¥˜¡­¹½Ý¸˜™l‰¹•ÑÝ½É¬ˆ°‰Í½ÕÉ”µ…¡”ˆ°‰Í¥µŒˆ°‰Í¥µŒµÍ½ÕÉ”ˆ°‰É•‘•¹Ñ¥…±Ì‰t¹¥¹±Õ‘•Ì¡­¹½Ý¸¹­¥¹¤¥É•ÑÕÉ¸­¹½Ý¸ì(€½¹ÍÐ½µÁ¥±•É1…‰•±ÌõíM=UI}=5A%1Hè‹²z—®æ
ß²nC®Îàƒ²îÓ¶23²vðˆ±U1Q}=9MU5	1Lè‹ªâÃ®Îàƒ²3®ª£¶J ƒ¶fW²vàˆ°(€€€M=-Q}M=UIè‹²3²òLƒ²nC®Îàƒ²^ÃªÊÀˆ±5}M=UIè‹®ÎÓ²tƒ²nC®Îàƒ®Â<ƒ²"c²æ`ˆ°(€€€M=UI}AI1%!Pè‹².s²š0ƒ¶fcªÊôƒ²
³²‚ƒªÊ²štˆ±AI1%!Q}IMU1Pè‹²
³²‚ƒªÊ²štƒªÊÃªÎðƒ²Êc®š°‰ôì(€½¹ÍÐ½µÁ¥±•Èõ=‰©•Ð¹¡…Í=Ý¸¡½µÁ¥±•É1…‰•±Ì±•ÉÈ¹Í…™•½µÁ¥±•ÉA¡…Í”¤ý½µÁ¥±•É1…‰•±Ím•ÉÈ¹Í…™•½µÁ¥±•ÉA¡…Í•té¹Õ±°ì(€½¹ÍÐÁ¡…Í”õ•ÉÈ¹Í•…Í½¹I•ÅÕ•ÍÑ=‰Í•ÉÙ…Ñ¥½¸ü¹±…ÍÑ}Á¡…Í”ì(€½¹ÍÐ±…‰•±ÌõÍ•…Í½¹	Õ¥±‘A¡…Í•1…‰•±Ì ¤ì(€½¹ÍÐ±…ÍÐõ=‰©•Ð¹¡…Í=Ý¸¡±…‰•±Ì±Á¡…Í”¤ý±…‰•±ÍmÁ¡…Í•té¹Õ±°ì(€É•ÑÕÉ¸í­¥¹è‰‘¥…¹½ÍÑ¥Œˆ±Ñ¥Ñ±”è‹².s²š0ƒ¶fcªÊôƒ²jS²Ê·²vÐƒ².“¶2£¶Z#²*×®.#®.¸ˆ°(€€€‘•Ñ…¥°è¡½µÁ¥±•Èü‹¶fW²vã®Bpƒ²nC®Îàƒ²Êc®š°ƒ².“¶2 ƒ®.£ªÎè€ˆ­½µÁ¥±•È¬ˆ¸€ˆè(€€€€€±…ÍÐü‹®ž#²ž®ž'²ró®†pƒ®ÎÓªÎƒ®Bpƒ²Êc®š°ƒ®.£ªÎè€ˆ­±…ÍÐ¬ˆ¸ƒ²ã®Ú ƒ².“¶2 ƒ²nC²vã²v ƒ®Î®>ƒ¶fW²vã²vÐƒ¶V²jS¶V§®.#®.¸€ˆè(€€€€€€‹²s®Ê²v`ƒ²Êc®š°ƒ®.£ªÎ®*Pƒ¶fW²vã®Bc²ž ƒ²V+²Vc²*×®.#®.¸€ˆ¤¬(€€€€€€‹ªâÃ²†Ðƒ²zC®Ž3®–ðƒ²
·²‚s¶Vc²ž ƒ®žCªÎ€ƒ²ž®. ƒ²b²"c²šw²vƒ¶fW²vã¶Vc²ã²jP¸ˆ°(€€€…Ñ¥½¸è‰‘¥…¹½ÍÑ¥Œˆ±‰ÕÑÑ½¸è‹²ž®. ƒ²b²"c²štƒ®Î×²
°‰ôì)ô)™Õ¹Ñ¥½¸‰•¥¹M•…Í½¹	Õ¥±‘Ñ¥Ù¥Ñä¡¥¹¥Ñ¥…±A¡…Í”õ¹Õ±°±Í•±•Ñ•‘Y…É¥…¹Ðõ™…±Í”¤ì(€ÍÑ…Ñ”¹Í•…Í½¹Y…É¥…¹ÑÑ¥Ù¥ÑäõÍ•±•Ñ•‘Y…É¥…¹ÐôôõÑÉÕ”ì(€½¹ÍÐÍ•Ñ¥½¸ô ‰Í•…Í½¸µ‰Õ¥±µÉÕ¹¹¥¹œˆ¤ì(€½¹ÍÐ•±…ÁÍ•ô ‰Í•…Í½¸µ‰Õ¥±µ•±…ÁÍ•ˆ¤ì(€½¹ÍÐÍÑ…ÉÑ•õ…Ñ”¹¹½Ü ¤ì(€€¼¼=±‘•È‰É½ÝÍ•ÉÌ½±¥•¹ÑÌÉ•Ñ…¥¸Ñ¡”½É‘¥¹…Éä•±…ÁÍ•µ½¹±ä‘¥ÍÁ±…ä¸(€½¹ÍÐÁÉ½É•ÍÍ%õÝ¥¹‘½Ü¹ÉåÁÑ¼ü¹•ÑI…¹‘½µY…±Õ•Ìü(€€€ÉÉ…ä¹™É½´¡Ý¥¹‘½Ü¹ÉåÁÑ¼¹•ÑI…¹‘½µY…±Õ•Ì¡¹•ÜU¥¹ÐáÉÉ…ä ÄØ¤¤±ØôùØ¹Ñ½MÑÉ¥¹œ ÄØ¤¹Á…‘MÑ…ÉÐ È°ˆÀˆ¤¤¹©½¥¸ ˆˆ¤é¹Õ±°ì(€½¹ÍÐ±…‰•±ÌõÍ•…Í½¹	Õ¥±‘A¡…Í•1…‰•±Ì ¤ì(€€¼¼Q¡•Í”ÍÑ…•Ì‰•±½¹œÑ¼…Ý…¥Ñ•±¥•¹ÐµÍ¥‘”Ý½É¬…™Ñ•ÈÑ¡”Í•…Í½¸A=MP¸(€€¼¼Q¡•ä…É”¹½ÐÍ•ÉÙ•ÈÁÉ½É•ÍÌÁ¡…Í•Ì…¹…ÉÉä¹¼½µÁ±•Ñ¥½¸Á•É•¹Ñ…”¸(€½¹ÍÐ±½…±1…‰•±Ìõì(€€€=99Q}=AQ%=9Lè‹ªÊ²šw®Bpƒ²z—®æ
ßªÂW¶fPƒ²ƒ¶tƒ®ª§®†tƒ²^ÃªÊÀˆ°(€€€5}QI5Lè‹ªÎ×².tƒ¶VsªÖ·²ZÐƒªÊ3²zƒ²j§²ZÐƒ¶fW²vàˆ°(€€€%MA1e}MMQLè‹²
³²j§²zC²j¤ƒ¶Fs².pƒ²zC®Ž0ƒ¶fW²vã
ßªÖ³²ÚTˆ(€ôì(€±•ÐÁ¡…Í”õ¥¹¥Ñ¥…±A¡…Í”±ÑÉ…­¥¹œô…¥¹¥Ñ¥…±A¡…Í”±ÍÑ½ÁÁ•õ™…±Í”±¥¹±¥¡Ðõ™…±Í”±¹•áÑA½±°õÍÑ…ÉÑ•¬ÌÀÀÀì(€±•Ð•Ù¥‘•¹”õíô±±…ÍÑ¡•­±¥ÍÑ-•äõ¹Õ±°±•¹¡…¹ÑMÕµµ…Éäõ¹Õ±°±…•ÁÑ•‘I•Á½ÉÑ1…‰•°õ¹Õ±°ì(€½¹ÍÐ¡•­±¥ÍÐô ‰Í•…Í½¸µ‰Õ¥±µ¡•­±¥ÍÐˆ¤±¡•­±¥ÍÑA…¹•°ô ‰Í•…Í½¸µ‰Õ¥±µ¡•­±¥ÍÐµÁ…¹•°ˆ¤ì(€½¹ÍÐ¡•­±¥ÍÑQ¥Ñ±”ô ‰Í•…Í½¸µ‰Õ¥±µ¡•­±¥ÍÐµÑ¥Ñ±”ˆ¤ì(€½¹ÍÐÉ½ÕÁÌõl(€€€l‹ªÊ3²zƒ®æ3®Npƒ¶fW²vàˆ±l‰!-}5eQ!}QIPˆ°‰!-}IEUMPˆ°‰!-}	U%1‰t°‰!-}	U%1‰t°(€€€l‹ªâÃ²†Ðƒ¶fcªÊôƒ¶fW²vàˆ±l‰!-}a%MQ%9ˆ°‰UAQ}a%MQ%9}=AQ%=9L‰t°‰!-}a%MQ%9‰t°(€€€l‹².s²š0ƒ²nC®Îàƒ¶fW®ÎÐˆ±l‰%M=YI}MM=8ˆ°‰]=}M=UIˆ°‰)=%9}MM=9}M=UI‰t°‰]=}M=UI‰t°(€€€l‹²z—®æ
ß¶.Ã²ZÓ
ÝM¥µƒ²zC®Ž0ˆ±l‰Q%I}M=UIˆ°‰M%5}M=UIˆ°‰IAIM9QQ%Y}H‰t°‰IAIM9QQ%Y}H‰t°(€€€l‹®ÎÓ²w
ß²b²V÷
ßªâÃ®šˆ±l‰=9MU5	1}M=UIˆ°‰YI%e}(ˆ°‰YI%e}}<‰t°‰YI%e}}<‰t°(€€€l‹²bªÖ°ƒ®ž#®Ú ˆ±l‰9!9Q}5	11%M!59Q}M=UI‰t°‰=AQ%=91}9!9QL‰t°(€€€l‹²z—².tˆ±l‰9!9Q}5	11%M!59Q}M=UI‰t°‰=AQ%=91}5	11%M!59QL‰t°(€€€l‹²ƒ¶tƒ²3®ª£¶J ˆ±l‰I%MQI}=9MU5	1L‰t°‰=AQ%=91}=9MU5	1L‰t°(€€€l‹®2¶Fpƒ²z—®æƒ²*“¶¼ƒ¶fW²vàˆ±l‰YI%e}‰t°‰YI%e}‰t°(€€€l‹²*“¶¼ƒ²Òw®~'
ß¶fcªÊôƒ²“²æ`ˆ±l‰=5A%1}9Y%I=959Pˆ°‰I=9%1}	UPˆ°‰%91%i}9Y%I=959P‰t°‰I=9%1}	UP‰t°(€€€l‹¶VsªÖ·²ZÐƒ¶Fs².pƒ²‚W®ÎÐˆ±l‰1=1%i}9Y%I=959P‰t°‰1=1%i}9Y%I=959P‰t(€tì(€½¹ÍÐÍÑ…ÑÕÍ1…‰•±ÌõíYI%%è‹¶fW²vàƒ²f®Ž0ˆ±IUMè‹²z³²
³²j¤ƒ¶fW²vàˆ±=	MIYè‹²"c²æ`ƒªÒ²â„ˆ±A9%9è‹¶fW²vàƒ®ÎÓ®–`ˆ°(€€€AIQ%0è‹²vó®Ú ƒ¶fW²vàˆ±9=Q}IEU%Iè‹®Î®>ƒªÖ³²ÚTƒ®Ú#¶V²jPˆ°(€€€I%MQIè‹®NÇ®†tƒ¶fW²vàˆ±=AQ%=9M}IUMè‹®NÇ®†tƒ²z³²
³²j¤ˆ±M=UI}!-è‹²nC®Îàƒ¶fW²vàˆ°(€€€9=}%Q%=90è‹²ÚSªÂ ƒ®NÇ®†tƒ®Ú#¶V²jPˆ±9=}IIM è‹®Î®>ƒªÂÇ².€ƒ®Ú#¶V²jP‰ôì(€½¹ÍÐµ•É•M•ÉÙ•ÉÙ¥‘•¹”õ‘…Ñ„ôùì(€€€™½È¡½¹ÍÐ­•ä½˜l‰!-}	U%1ˆ°‰!-}a%MQ%9ˆ°‰]=}M=UIˆ°‰YI%e}ˆ°‰I=9%1}	UP‰t¥ì(€€€€€½¹ÍÐÍÑ…ÑÕÌõ‘…Ñ„ü¹m­•åtì(€€€€€¥˜¡l‰YI%%ˆ°‰IUMˆ°‰=	MIYˆ°‰A9%9‰t¹¥¹±Õ‘•Ì¡ÍÑ…ÑÕÌ¤¥•Ù¥‘•¹•m­•åtõÍÑ…ÑÕÌì(€€€ô(€ôì(€½¹ÍÐÉ•¹‘•É¡•­±¥ÍÐô ¤ôùì(€€€½¹ÍÐ­•äõ)M=8¹ÍÑÉ¥¹¥™ä¡mÁ¡…Í”±•Ù¥‘•¹”±•¹¡…¹ÑMÕµµ…Éåt¤ì(€€€¥˜¡­•äôôõ±…ÍÑ¡•­±¥ÍÑ-•ä¥É•ÑÕÉ¸ì(€€€±…ÍÑ¡•­±¥ÍÑ-•äõ­•äì(€€€¡•­±¥ÍÐ¹É•Á±…•¡¥±‘É•¸ ¸¸¹É½ÕÁÌ¹µ…À ¡m±…‰•°±Á¡…Í•Ì±ÁÉ½½™t¤ôùì(€€€€€½¹ÍÐÉ½Üõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰±¤ˆ¤±¹…µ”õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ÍÁ…¸ˆ¤±ÍÑ…ÑÕÌõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ÍÁ…¸ˆ¤ì(€€€€€¹…µ”¹Ñ•áÑ½¹Ñ•¹Ðõ±…‰•°ì(€€€€€€¼¼Q¡”Í½ÕÉ”É••¥ÁÐÙ•É¥™¥•Ì]…¼‰åÑ•Ì°¹½Ð…±°©½¥¹•Í½ÕÉ”™…ÑÌ¸(€€€€€½¹ÍÐÙ•É¥™¥•õÁÉ½½˜˜™•Ù¥‘•¹•mÁÉ½½™tì(€€€€€½¹ÍÐ…Ñ¥Ù”õÁ¡…Í•Ì¹¥¹±Õ‘•Ì¡Á¡…Í”¤ì(€€€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðõ…Ñ¥Ù”ü‹²ž¶Z$ƒ²’DˆéÍÑ…ÑÕÍ1…‰•±ÍmÙ•É¥™¥•‘uñð‹®¾ã¶fW²vàˆì(€€€€€¥˜ ……Ñ¥Ù”˜™ÁÉ½½˜ôôô‰]=}M=UIˆ˜™Ù•É¥™¥•ôôô‰YI%%ˆ¥ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‰Èƒ¶fW®ÎÐƒ¶fW²vàˆì(€€€€€¥˜ ……Ñ¥Ù”˜™ÁÉ½½˜ôôô‰]=}M=UIˆ˜™Ù•É¥™¥•ôôô‰IUMˆ¥ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‰Èƒ²z³²
³²j¤ˆì(€€€€€¥˜ ……Ñ¥Ù”˜™ÁÉ½½˜ôôô‰=AQ%=91}9!9QLˆ˜™•¹¡…¹ÑMÕµµ…Éä¥ì(€€€€€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðõ•¹¡…¹ÑMÕµµ…Éä¹±…‰•°ì(€€€€€€€¥˜¡•¹¡…¹ÑMÕµµ…Éä¹‘•Ñ…¥°¥ÍÑ…ÑÕÌ¹Ñ¥Ñ±”õ•¹¡…¹ÑMÕµµ…Éä¹‘•Ñ…¥°ì(€€€€€ô(€€€€€É½Ü¹‘…Ñ…Í•Ð¹ÍÑ…ÑÕÌõ…Ñ¥Ù”ü‰Q%YˆéÙ•É¥™¥•‘ñð‰U9-9=]8ˆì(€€€€€É½Ü¹…ÁÁ•¹¡¹…µ”±ÍÑ…ÑÕÌ¤íÉ•ÑÕÉ¸É½Üì(€€€ô¤¤ì(€ôì(€Í•Ñ¥½¸¹¡¥‘‘•¸õ™…±Í”í¡•­±¥ÍÑA…¹•°¹¡¥‘‘•¸õ™…±Í”ì(€¡•­±¥ÍÑQ¥Ñ±”¹Ñ•áÑ½¹Ñ•¹ÐõÍ•±•Ñ•‘Y…É¥…¹Ðü‹²ƒ¶w¶Vpƒ®ÎÓ²w
ß²b²V÷
ßªâÃ®šƒªÖ³²Äƒ²’®æƒ®.£ªÎˆè‹².s²š0ƒ¶fcªÊôƒ²’®æƒ®.£ªÎˆì(€½¹ÍÐÉ•¹‘•Èô ¤ôùì(€€€¥˜¡ÍÑ½ÁÁ•¥É•ÑÕÉ¸ì(€€€•±…ÁÍ•¹Ñ•áÑ½¹Ñ•¹Ðõ5…Ñ ¹™±½½È ¡…Ñ”¹¹½Ü ¤µÍÑ…ÉÑ•¤¼ÄÀÀÀ¤¬‹²Ò ƒªÊ÷ªÎðƒ
Ü€ˆ¬(€€€€€€¡±…‰•±ÍmÁ¡…Í•uññ±½…±1…‰•±ÍmÁ¡…Í•uñð‹²s®Êƒ²zG²^ƒ¶fW²vàƒ²’Dˆ¤ì(€€€É•¹‘•É¡•­±¥ÍÐ ¤ì(€€€¥˜¡ÑåÁ•½˜ÕÁ‘…Ñ•UÍ•ÉÕ¥‘”ôôô‰™Õ¹Ñ¥½¸ˆ¥ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤ì(€ôì(€½¹ÍÐÉ•‘É…Üô ¤ôùì(€€€¥˜¡ÍÑ½ÁÁ•¥É•ÑÕÉ¸ì(€€€É•¹‘•È ¤ì(€€€¥˜ …ÑÉ…­¥¹ñð…ÁÉ½É•ÍÍ%‘ññ¥¹±¥¡Ñññ…Ñ”¹¹½Ü ¤ñ¹•áÑA½±°¥É•ÑÕÉ¸ì(€€€¹•áÑA½±°õ…Ñ”¹¹½Ü ¤¬ÔÀÀÀí¥¹±¥¡ÐõÑÉÕ”ì(€€€…Á¤ ˆ½…Á¤½ØÄ½•¹Ù¥É½¹µ•¹Ð½Í•…Í½¸µ‰Õ¥±µÁÉ½É•ÍÌýÉ•ÅÕ•ÍÑ}¥ôˆ­ÁÉ½É•ÍÍ%¤(€€€€€€¹Ñ¡•¸¡‘…Ñ„ôùì(€€€€€€€¥˜¡ÍÑ½ÁÁ•‘ñð…ÑÉ…­¥¹œ¥É•ÑÕÉ¸ì(€€€€€€€Á¡…Í”õ=‰©•Ð¹¡…Í=Ý¸¡±…‰•±Ì±‘…Ñ„ü¹Á¡…Í”¤ý‘…Ñ„¹Á¡…Í”é¹Õ±°ì(€€€€€€€µ•É•M•ÉÙ•ÉÙ¥‘•¹”¡‘…Ñ„ü¹•Ù¥‘•¹”¤ì(€€€€€€€É•¹‘•È ¤ì(€€€€€ô¤¹…Ñ   ¤ôùì(€€€€€€€¥˜ …ÍÑ½ÁÁ•˜™ÑÉ…­¥¹œ¥íÁ¡…Í”õ¹Õ±°íÉ•¹‘•È ¤íô(€€€€€ô¤¹™¥¹…±±ä  ¤ôùí¥¹±¥¡Ðõ™…±Í”íô¤ì(€ôì(€É•‘É…Ü ¤ì(€½¹ÍÐ±½¬õÝ¥¹‘½Ü¹Í•Ñ%¹Ñ•ÉÙ…°¡É•‘É…Ü°ÄÀÀÀ¤ì(€½¹ÍÐÍÑ½Àô ¤ôùì(€€€¥˜¡ÍÑ½ÁÁ•¥É•ÑÕÉ¸ì(€€€ÍÑ½ÁÁ•õÑÉÕ”íÝ¥¹‘½Ü¹±•…É%¹Ñ•ÉÙ…°¡±½¬¤íÍ•Ñ¥½¸¹¡¥‘‘•¸õÑÉÕ”í¡•­±¥ÍÑA…¹•°¹¡¥‘‘•¸õÑÉÕ”ì(€€€ÍÑ…Ñ”¹Í•…Í½¹Y…É¥…¹ÑÑ¥Ù¥Ñäõ™…±Í”ì(€€€¥˜¡ÑåÁ•½˜ÕÁ‘…Ñ•UÍ•ÉÕ¥‘”ôôô‰™Õ¹Ñ¥½¸ˆ¥ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤ì(€ôì(€€¼¼Q¡¥ÌÍÕµµ…Éä¥Ì•Ù¥‘•¹”™½ÈÑ¡”±…ÍÐÉ•ÅÕ•ÍÐ°¹½ÐÕÉÉ•¹Ð¥¹ÁÕÑÌ(€€¼¼½È…¸…‘‘¥Ñ¥½¹…°½ÁÑ¥µ¥é•È…‘µ¥ÍÍ¥½¸…ÕÑ¡½É¥Ñä¸(€½¹ÍÐ…ÁÁ±åI•Á½ÉÑÙ¥‘•¹”õÉ•Á½ÉÐôùì(€€€µ•É•M•ÉÙ•ÉÙ¥‘•¹”¡É•Á½ÉÐü¹Ý•‰}ÁÉ½É•ÍÍ}•Ù¥‘•¹”¤ì(€€€½¹ÍÐÍ½Á”õÉ•Á½ÉÐü¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á•ññíôì(€€€½¹ÍÐÉ•…‘äõÍ½Á”¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”˜™Í½Á”¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ôôõÑÉÕ”ì(€€€½¹ÍÐÉ•ÕÍ•õÉ•…‘ä˜™Í½Á”¹É•ÕÍ•‘}Ù•É¥™¥•‘}¥¹ÍÑ…±±•‘}Í•…Í½¸ôôõÑÉÕ”ì(€€€½¹ÍÐ½Ý¹•ÉÌõÉ•Á½ÉÐü¹é•É½}¡¥ÍÑ½Éå}‰Õ¥±ü¹É•ÅÕ¥É•‘}½É•}Í½ÕÉ•}½Ý¹•É}É•Á½ÉÑñð(€€€€€É•Á½ÉÐü¹Í½ÕÉ•}½µÁ¥±…Ñ¥½¸ü¹É•ÅÕ¥É•‘}½É•}Í½ÕÉ•}½Ý¹•É}É•Á½ÉÐì(€€€½¹ÍÐ¹Õµ•É¥Œõ½Ý¹•ÉÌü¹½É¥¥¹…±}Í½ÕÉ•}½Ý¹•É}¹Õµ•É¥}ÁÉ•Í•¹Ðì(€€€¥˜¡Í½Á”¹Í¡•µ„ôôô‰ØÄÄÍ}Ý•‰}Í•…Í½¹}•¹Ù¥É½¹µ•¹Ñ}‰Õ¥±‘}Í½Á•}ØÄˆ˜˜(€€€€€€€½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡Í½Á”¹…µ•}‰Õ¥±‘ñðˆˆ¤¥•Ù¥‘•¹”¹!-}	U%1ô‰YI%%ˆì(€€€¥˜¡É•…‘ä¥ì(€€€€€•Ù¥‘•¹”¹I=9%1}	UPõÉ•ÕÍ•ü‰IUMˆè‰YI%%ˆì(€€€€€•Ù¥‘•¹”¹YI%e}õÉ•ÕÍ•ü‰IUMˆè‰YI%%ˆì(€€€€€•Ù¥‘•¹”¹YI%e}}<õÉ•ÕÍ•ü‰IUMˆè‰YI%%ˆì(€€€€€€¼¼%¹ÍÑ…±±•É•ÁÉ•Í•¹Ñ…Ñ¥Ù”Í½ÕÉ”¥Ì¹½ÐÁÉ½½˜½˜„É•ÍÑ½É•(€€€€€€¼¼•á…ÐÉÕ¹Ñ¥µ”ÁÉ½™¥±”½È…±°½ÁÑ¥½¹…°¥Ñ•µÌ¸(€€€€€•Ù¥‘•¹”¹IAIM9QQ%Y}HõÉ•Á½ÉÐ¹Ù•É¥™¥•‘}ØÄÄÍ}ÁÉ½™¥±•}Í½ÕÉ•}É•ÍÑ½É•ôôõ™…±Í”ü(€€€€€€€€‰AIQ%0ˆéÉ•ÕÍ•ü‰IUMˆè‰YI%%ˆì(€€€€€¥˜¡É•ÕÍ•¥ì(€€€€€€€•Ù¥‘•¹”¹!-}a%MQ%9ô‰IUMˆì(€€€€€€€¥˜ …•Ù¥‘•¹”¹]=}M=UI¥•Ù¥‘•¹”¹]=}M=UIô‰9=Q}IEU%Iˆì(€€€€€ô(€€€õ•±Í•ì(€€€€€•Ù¥‘•¹”¹I=9%1}	UPô‰A9%9ˆì(€€€€€¥˜¡ÑåÁ•½˜¹Õµ•É¥Œü¹ôôô‰‰½½±•…¸ˆ¥•Ù¥‘•¹”¹YI%e}õ¹Õµ•É¥Œ¹ü‰YI%%ˆè(€€€€€€€•Ù¥‘•¹”¹YI%e}ôôô‰=	MIYˆü‰=	MIYˆè‰A9%9ˆì(€€€€€¥˜¡l‰(ˆ°‰ˆ°‰<‰t¹•Ù•Éä¡¬ôùÑåÁ•½˜¹Õµ•É¥Œü¹m­tôôô‰‰½½±•…¸ˆ¤¥ì(€€€€€€€•Ù¥‘•¹”¹YI%e}}<õl‰(ˆ°‰ˆ°‰<‰t¹•Ù•Éä¡¬ôù¹Õµ•É¥m­t¤ü‰YI%%ˆè(€€€€€€€€€l‰(ˆ°‰ˆ°‰<‰t¹Í½µ”¡¬ôù¹Õµ•É¥m­t¤ü‰AIQ%0ˆè‰A9%9ˆì(€€€€€ô(€€€ô(€€€½¹ÍÐÉ…ÜõÉ•Á½ÉÐü¹Í½ÕÉ•}ÍÑ…”ü¹ÍÑ…ÑÕÍññÉ•Á½ÉÐü¹é•É½}¡¥ÍÑ½Éå}‰Õ¥±ü¹Í½ÕÉ•}ÍÑ…•}ÍÑ…ÑÕÌì(€€€¥˜¡l‰IUM}YI%%ˆ°‰I=YI}YI%%‰t¹¥¹±Õ‘•Ì¡É…Ü¤¥•Ù¥‘•¹”¹]=}M=UIô‰IUMˆì(€€€•±Í”¥˜¡É…Üôôô‰aUQ}9}M1ˆ¥•Ù¥‘•¹”¹]=}M=UIô‰YI%%ˆì(€€€¥˜ …É•…‘ä˜™É•Á½ÉÐü¹Í½ÕÉ•}½µÁ¥±…Ñ¥½¸ü¹ÍÑ…ÑÕÌôôô‰IM!}XÄäÅ}XÈÄÅ}XÈÄÍ}=5A%1}U95%QQˆ¤(€€€€€•Ù¥‘•¹”¹IAIM9QQ%Y}Hô‰AIQ%0ˆì(€€€€¼¼=ÁÑ¥½¹…°µ…¥¹Ñ•¹…¹”É•Á½ÉÑÌ‘•ÍÉ¥‰”Ñ¡”½‰Í•ÉÙ•É•¥ÍÑÉ…Ñ¥½¸°(€€€€¼¼¹½Ð½µÁ±•Ñ•¹•ÍÌ½˜•Ù•Éä¥¸µ…µ”¥Ñ•´½È„¹•Ü½ÁÑ¥µ¥é•È…Ñ”¸(€€€½¹ÍÐ•¹¡…¹ÐõÉ•Á½ÉÐü¹ÍÕÁÁ±•µ•¹Ñ…±}•¹¡…¹Ñ}É•™É•Í ì(€€€½¹ÍÐ‰…Í•¹¡…¹ÐõÉ•Á½ÉÐü¹½ÁÑ¥½¹…±}Á•Éµ…¹•¹Ñ}•¹¡…¹Ñ}É•™É•Í ì(€€€½¹ÍÐ•µˆõÉ•Á½ÉÐü¹½ÁÑ¥½¹…±}•µ‰•±±¥Í¡µ•¹Ñ}É•™É•Í ì(€€€½¹ÍÐ½¹ÌõÉ•Á½ÉÐü¹½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•}É•™É•Í ì(€€€½¹ÍÐ¡…ÍA•¹‘¥¹œõàôùÉÉ…ä¹¥ÍÉÉ…ä¡àü¹Á•¹‘¥¹}¥‘Ì¤˜™à¹Á•¹‘¥¹}¥‘Ì¹±•¹Ñ øÀì(€€€½¹ÍÐ•¹¡…¹ÑMÕ•ÍÌõl‰MUAA159Q1}9!9QM}I%MQIˆ°(€€€€€€‰MUAA159Q1}9!9QM}IUM‰t¹¥¹±Õ‘•Ì¡•¹¡…¹Ðü¹ÍÑ…ÑÕÌ¤ì(€€€½¹ÍÐ¥¹ÍÑ…±±•‘	…Í•I•¥ÍÑ•É•õÉ•…‘ä˜™ÉÉ…ä¹¥ÍÉÉ…ä¡É•Á½ÉÐü¹ÁÕ‰±¥Í¡•‘}Ù•É¥™¥•‘}½ÁÑ¥½¹Ì¤˜˜(€€€€€É•Á½ÉÐ¹ÁÕ‰±¥Í¡•‘}Ù•É¥™¥•‘}½ÁÑ¥½¹Ì¹Í½µ”¡É½ÜôùÉ½Üü¹Õ¥}Í•±•Ñ…‰±”ôôõÑÉÕ”˜˜(€€€€€€€9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Ü¹•¹¡…¹Ñ}¥¤˜™É½Ü¹•¹¡…¹Ñ}¥øÀ¤ì(€€€½¹ÍÐ‰…Í•I•¥ÍÑ•É•õl‰AI599Q}9!9Q}I=YI}=AQ%=9M}I%MQIˆ°(€€€€€€‰AI599Q}9!9Q}I=YI}=AQ%=9M}IUM‰t¹¥¹±Õ‘•Ì¡‰…Í•¹¡…¹Ðü¹ÍÑ…ÑÕÌ¤ì(€€€½¹ÍÐ‰…Í•A•¹‘¥¹œõl‰AI599Q}9!9Q}M=UI}A9%9ˆ°(€€€€€€‰AI599Q}9!9Q}M=UI}I=YI}A=1%e}}A9%9‰t¹¥¹±Õ‘•Ì¡‰…Í•¹¡…¹Ðü¹ÍÑ…ÑÕÌ¤ì(€€€½¹ÍÐÉ•¥ÍÑ•É•‘½Õ¹Ðõ9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡•¹¡…¹Ðü¹É•¥ÍÑ•É•¤˜™•¹¡…¹Ð¹É•¥ÍÑ•É•øôÀü(€€€€€•¹¡…¹Ð¹É•¥ÍÑ•É•é¹Õ±°ì(€€€½¹ÍÐÁ•¹‘¥¹%‘ÌõÉÉ…ä¹¥ÍÉÉ…ä¡•¹¡…¹Ðü¹Á•¹‘¥¹}¥‘Ì¤ü(€€€€€l¸¸¹¹•ÜM•Ð¡•¹¡…¹Ð¹Á•¹‘¥¹}¥‘Ì¹™¥±Ñ•È¡¤ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡¤¤˜™¤øÀ¤¥té¹Õ±°ì(€€€¥˜¡•¹¡…¹Ðü¹ÍÑ…ÑÕÌôôô‰MUAA159Q1}9!9QM}A9%9‰ññ¡…ÍA•¹‘¥¹œ¡•¹¡…¹Ð¥ññ‰…Í•A•¹‘¥¹œ¥ì(€€€€€½¹ÍÐÉ•¥ÍÑ•É•õ•¹¡…¹ÑMÕ•ÍÍññ‰…Í•I•¥ÍÑ•É•‘ññ¥¹ÍÑ…±±•‘	…Í•I•¥ÍÑ•É•‘ññÉ•¥ÍÑ•É•‘½Õ¹ÐøÀì(€€€€€•Ù¥‘•¹”¹=AQ%=91}9!9QLõÉ•¥ÍÑ•É•ü‰AIQ%0ˆè‰A9%9ˆì(€€€€€½¹ÍÐ½Õ¹ÑQ•áÐõÁ•¹‘¥¹%‘Ìü¹±•¹Ñ ü‹®ÎÓ®–`€ˆ­Á•¹‘¥¹%‘Ì¹±•¹Ñ ¬‹²Šˆè€‹²nC®Îàƒ¶fW²vàƒ®ÎÓ®–`ˆì(€€€€€€¼¼½Õ¹Ð¥ÌÑ¡”ÍÕÁÁ±•µ•¹Ñ…°ÍÕ‰Í•Ð°¹½Ð…±°É•¥ÍÑ•É••¹¡…¹ÑÌ¸(€€€€€½¹ÍÐÁ…ÉÑÌõmÉ•¥ÍÑ•É•‘½Õ¹ÐøÀü‹²ÚSªÂ ƒ®NÇ®†t€ˆ­É•¥ÍÑ•É•‘½Õ¹Ð¬‹²Šˆè(€€€€€€€É•¥ÍÑ•É•ü‹ªâÃ²†Ðƒ®NÇ®†tƒ¶fW²vàˆé¹Õ±°±½Õ¹ÑQ•áÑt¹™¥±Ñ•È¡	½½±•…¸¤ì(€€€€€½¹ÍÐÉ•…Í½¹Ìõmtì(€€€€€¥˜¡‰…Í•A•¹‘¥¹œ¥É•…Í½¹Ì¹ÁÕÍ  ‹ªâÃ®Îàƒ®ž#®Ú ƒ²nC®Îàƒ®bC®*Pƒ®NÇ®†tƒ¶fW²vàƒ®ÎÓ®–`ˆ¤ì(€€€€€¥˜¡•¹¡…¹Ðü¹ÍÑ…ÑÕÌôôô‰MUAA159Q1}9!9QM}A9%9‰ññÁ•¹‘¥¹%‘Ìü¹±•¹Ñ ¤(€€€€€€€É•…Í½¹Ì¹ÁÕÍ  ‹²ÚSªÂ ƒ®ž#®Ú²v`ƒ²‚W¶fW¶Vpƒ²‚²j§
ß¶J#²ž#
ß²*“¶¼ƒªÞóªÆÀƒ®bC®*Pƒ®NÇ®†tƒ¶fW²vàƒ®ÎÓ®–`ˆ¤ì(€€€€€¥˜¡Á•¹‘¥¹%‘Ìü¹±•¹Ñ ¥É•…Í½¹Ì¹ÁÕÍ  ‹®ÎÓ®–`ƒ®ž#®Ú %è€ˆ­Á•¹‘¥¹%‘Ì¹©½¥¸ ˆ°€ˆ¤¤ì(€€€€€™½È¡½¹ÍÐÉ•…Í½¸½˜m•¹¡…¹Ðü¹É•…Í½¸±‰…Í•¹¡…¹Ðü¹É•…Í½¹t¤(€€€€€€€¥˜¡ÑåÁ•½˜É•…Í½¸ôôô‰ÍÑÉ¥¹œˆ˜˜½ymµiumµhÀ´å}uìÀ°ÄÄåô¼¹Ñ•ÍÐ¡É•…Í½¸¤¥É•…Í½¹Ì¹ÁÕÍ ¡É•…Í½¸¤ì(€€€€€•¹¡…¹ÑMÕµµ…Éäõí±…‰•°éÁ…ÉÑÌ¹©½¥¸ ˆƒ
Ü€ˆ¤±‘•Ñ…¥°éÉ•…Í½¹Ì¹©½¥¸ ˆ€¼€ˆ¥ôì(€€€ô(€€€•±Í”¥˜¡•¹¡…¹ÑMÕ•ÍÌ¤(€€€€€•Ù¥‘•¹”¹=AQ%=91}9!9QLõ•¹¡…¹Ð¹ÍÑ…ÑÕÌôôô‰MUAA159Q1}9!9QM}IUMˆü‰=AQ%=9M}IUMˆè‰I%MQIˆì(€€€•±Í”¥˜¡‰…Í•I•¥ÍÑ•É•¤(€€€€€•Ù¥‘•¹”¹=AQ%=91}9!9QLõ‰…Í•¹¡…¹Ð¹ÍÑ…ÑÕÌôôô‰AI599Q}9!9Q}I=YI}=AQ%=9M}IUMˆü‰=AQ%=9M}IUMˆè‰I%MQIˆì(€€€•±Í”¥˜¡•¹¡…¹Ðü¹ÍÑ…ÑÕÌôôô‰MUAA159Q1}9!9QM}9=Q}IEU%Iˆ¤(€€€€€•Ù¥‘•¹”¹=AQ%=91}9!9QLô‰9=}%Q%=90ˆì(€€€•±Í”¥˜¡‰…Í•¹¡…¹Ðü¹ÍÑ…ÑÕÌôôô‰AI599Q}9!9Q}M=UI}1Ie}=5A1Qˆ¤(€€€€€•Ù¥‘•¹”¹=AQ%=91}9!9QLô‰M=UI}!-ˆì(€€€¥˜¡•µˆü¹ÍÑ…ÑÕÌôôô‰5	11%M!59Q}M=UI}A9%9ˆ¥•Ù¥‘•¹”¹=AQ%=91}5	11%M!59QLô‰A9%9ˆì(€€€•±Í”¥˜¡l‰5	11%M!59Q}%9MQ11}=AQ%=9M}IUMˆ°‰5	11%M!59Q}QQ!59Q}IUMˆ°(€€€€€€‰5	11%M!59Q}QQ!59Q}Id‰t¹¥¹±Õ‘•Ì¡•µˆü¹ÍÑ…ÑÕÌ¤¥ì(€€€€€•Ù¥‘•¹”¹=AQ%=91}5	11%M!59QLõ•µˆ¹½ÁÑ¥½¹}½Õ¹ÐôôôÀü‰A9%9ˆè(€€€€€€€•µˆ¹ÍÑ…ÑÕÌôôô‰5	11%M!59Q}QQ!59Q}Idˆü‰I%MQIˆè‰=AQ%=9M}IUMˆì(€€€ô(€€€¥˜¡½¹Ìü¹ÍÑ…ÑÕÌôôô‰=AQ%=91}=9MU5	1}IIM!}A9%9ˆ¤(€€€€€•Ù¥‘•¹”¹=AQ%=91}=9MU5	1Lô‰A9%9ˆì(€€€•±Í”¥˜¡l‰=AQ%=91}=9MU5	1}IIM!}Idˆ°‰=AQ%=91}=9MU5	1}IIM!}IUMˆ°(€€€€€€‰=AQ%=91}=9MU5	1}IIM!}U9!9‰t¹¥¹±Õ‘•Ì¡½¹Ìü¹ÍÑ…ÑÕÌ¤¥ì(€€€€€€¼¼Í•…±•ÁÉ½©•Ñ¥½¸…¸ÍÑ¥±°±…¬½¹”½˜Ñ¡”½É‘¥¹…ÉäAL™½½½È(€€€€€€¼¼Á½Ñ¥½¸µ•¹ÕÌ¸¼¹½Ð•ÅÕ…Ñ”Í•…±¥¹œ„É•¥ÍÑÉäÝ¥Ñ ™Õ±°½Ù•É…”¸(€€€€€½¹ÍÐÍÑ…Ñ•Ìõ½¹Ì¹…Ñ•½Éå}ÍÑ…ÑÕÍ•Ìì(€€€€€½¹ÍÐ½Õ¹ÑÌõ½¹Ì¹¹•Ý}½Õ¹ÑÌì(€€€€€½¹ÍÐ…Ù…¥±…‰±”õl‰™½½ˆ°‰Á½Ñ¥½¸‰t¹µ…À¡¬ôùÍÑ…Ñ•Ìü¹m­tôôõÕ¹‘•™¥¹•ü(€€€€€€€€¡9Õµ‰•È¹¥Í%¹Ñ••È¡½Õ¹ÑÌü¹m­t¤ý½Õ¹ÑÍm­tøÀé¹Õ±°¤è(€€€€€€€ÍÑ…Ñ•Ím­tôôô‰M=UI}	-}=AQ%=9M}Idˆ¤ì(€€€€€•Ù¥‘•¹”¹=AQ%=91}=9MU5	1Lõ…Ù…¥±…‰±”¹¥¹±Õ‘•Ì¡™…±Í”¤ü(€€€€€€€€¡…Ù…¥±…‰±”¹¥¹±Õ‘•Ì¡ÑÉÕ”¤ü‰AIQ%0ˆè‰A9%9ˆ¤è(€€€€€€€…Ù…¥±…‰±”¹•Ù•Éä¡àôùàôôõ¹Õ±°¤ü‰M=UI}!-ˆè(€€€€€€€…Ù…¥±…‰±”¹¥¹±Õ‘•Ì¡¹Õ±°¤ü‰AIQ%0ˆè(€€€€€€€½¹Ì¹ÍÑ…ÑÕÌôôô‰=AQ%=91}=9MU5	1}IIM!}IUMˆü‰=AQ%=9M}IUMˆè‰I%MQIˆì(€€€ô(€€€¥˜¡Í½Á”¹Í•±•Ñ•‘}ÁÉ½™¥±•}É•ÕÍ•‘}Ý¥Ñ¡½ÕÑ}½ÁÑ¥½¹…±}É•™É•Í ôôõÑÉÕ”¥ì(€€€€€™½È¡½¹ÍÐ­•ä½˜l‰=AQ%=91}9!9QLˆ°‰=AQ%=91}5	11%M!59QLˆ°‰=AQ%=91}=9MU5	1L‰t¤(€€€€€€€¥˜ …•Ù¥‘•¹•m­•åt¥•Ù¥‘•¹•m­•åtô‰9=}IIM ˆì(€€€ô(€€€½¹ÍÐ¹…µ•ÌõÉ•Á½ÉÐü¹½™™¥¥…±}­½}±½…±¥é…Ñ¥½¸±Ñ•ÉµÌõÉ•Á½ÉÐü¹½™™¥¥…±}­½}Ñ•ÉµÌì(€€€¥˜¡¹…µ•Ìü¹ÍÑ…ÑÕÌôôô‰YI%%}=%%1}95M}=5A1Qˆ˜™Ñ•ÉµÌü¹ÍÑ…ÑÕÌôôô‰=5A1Qˆ¤(€€€€€•Ù¥‘•¹”¹1=1%i}9Y%I=959Pô‰YI%%ˆì(€€€•±Í”¥˜¡9Õµ‰•È¡¹…µ•Ìü¹Ù•É¥™¥•‘}¹…µ•Ì¤øÁññl‰=5A1Qˆ°‰AIQ%1}YI%%}95L‰t¹¥¹±Õ‘•Ì¡Ñ•ÉµÌü¹ÍÑ…ÑÕÌ¤¤(€€€€€•Ù¥‘•¹”¹1=1%i}9Y%I=959Pô‰AIQ%0ˆì(€€€•±Í”¥˜¡¹…µ•ÍññÑ•ÉµÌ¥•Ù¥‘•¹”¹1=1%i}9Y%I=959Pô‰A9%9ˆì(€€€É•ÑÕÉ¸€¡É•…‘äü‹ªÊ²štƒ²“²æ`ƒ¶fW²vàˆè‹²“²æ`ƒ®ÎÓ®–`ˆ¤¬(€€€€€€ ½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡Í½Á”¹…µ•}‰Õ¥±‘ñðˆˆ¤üˆƒ
Ü€ˆ­Í½Á”¹…µ•}‰Õ¥±èˆˆ¤¬(€€€€€€¡9Õµ‰•È¹¥Í%¹Ñ••È¡Í½Á”¹Ñ…É•Ñ}¥±•Ù•°¤üˆƒ
Ü¥±Ù°€ˆ­Í½Á”¹Ñ…É•Ñ}¥±•Ù•°èˆˆ¤ì(€ôì(€€¼¼Q¡”…•ÁÑ•A=MPÉ••¥ÁÐ‰•±½¹ÌÑ¼Ñ¡¥ÌÉ•ÅÕ•ÍÐ°•Ù•¸Ý¡¥±”Ñ¡”±¥•¹Ð(€€¼¼¥ÌÍÑ¥±°½¹¹•Ñ¥¹œ¥ÑÌ¡½¥•Ì…¹¡•­¥¹œ½ÁÑ¥½¹…°‘¥ÍÁ±…äµ…Ñ•É¥…±Ì¸(€€¼¼9•Ù•È‘•É¥Ù”½µÁ±•Ñ¥½¸™É½´±½…°ÍÑ…”±…‰•±Ì½È…¸½±‘•ÈÉ••¥ÁÐ¸(€ÍÑ½À¹…•ÁÑI•Á½ÉÐõÉ•Á½ÉÐôùì(€€€¥˜¡ÍÑ½ÁÁ•‘ññ…•ÁÑ•‘I•Á½ÉÑ1…‰•°„ôõ¹Õ±°¥É•ÑÕÉ¸ì(€€€ÑÉ…­¥¹œõ™…±Í”ì(€€€…•ÁÑ•‘I•Á½ÉÑ1…‰•°õ…ÁÁ±åI•Á½ÉÑÙ¥‘•¹”¡É•Á½ÉÐ¤ì(€€€¡•­±¥ÍÑQ¥Ñ±”¹Ñ•áÑ½¹Ñ•¹Ðô¡Í•±•Ñ•‘Y…É¥…¹Ðü‹¶b²z°ƒ²ƒ¶tƒªÖ³²Äƒ²jS²Ê´ƒ
Ü€ˆè‹¶b²z°ƒ¶fcªÊôƒ²jS²Ê´ƒ
Ü€ˆ¤¬(€€€€€…•ÁÑ•‘I•Á½ÉÑ1…‰•°¬ˆƒ
Üƒ¶n²4ƒ²zG²^ƒ²’Dˆì(€€€É•¹‘•È ¤ì(€ôì(€ÍÑ½À¹™¥¹¥Í õÉ•Á½ÉÐôùì(€€€ÍÑ½À ¤íÁ¡…Í”õ¹Õ±°ì(€€€½¹ÍÐ±…‰•°õ…•ÁÑ•‘I•Á½ÉÑ1…‰•°üý…ÁÁ±åI•Á½ÉÑÙ¥‘•¹”¡É•Á½ÉÐ¤ì(€€€¡•­±¥ÍÑQ¥Ñ±”¹Ñ•áÑ½¹Ñ•¹Ðô¡Í•±•Ñ•‘Y…É¥…¹Ðü‹®ž#²ž®ž$ƒ²ƒ¶tƒªÖ³²Äƒ²jS²Ê´ƒ
Ü€ˆè‹®ž#²ž®ž$ƒ¶fcªÊôƒ²jS²Ê´ƒ
Ü€ˆ¤­±…‰•°ì(€€€¡•­±¥ÍÑA…¹•°¹¡¥‘‘•¸õ™…±Í”íÉ•¹‘•É¡•­±¥ÍÐ ¤ì(€ôì(€ÍÑ½À¹™…¥°ô ¤ôùì(€€€ÍÑ½À ¤íÁ¡…Í”õ¹Õ±°ì(€€€¡•­±¥ÍÑQ¥Ñ±”¹Ñ•áÑ½¹Ñ•¹Ðõ…•ÁÑ•‘I•Á½ÉÑ1…‰•°ôôõ¹Õ±°ü‹®ž#²ž®ž$ƒ¶fcªÊôƒ²jS²Ê´ƒ².“¶2 ƒ
ÜƒªÒ²â‡®Bpƒ®.£ªÎ®ž0ƒ¶Fs².pˆè(€€€€€€‹®ž#²ž®ž$ƒ¶fcªÊôƒ²jS²Ê´ƒ
Ü€ˆ­…•ÁÑ•‘I•Á½ÉÑ1…‰•°¬ˆƒ
Üƒ¶n²4ƒ²zG²^ƒ².“¶2 ˆì(€€€¡•­±¥ÍÑA…¹•°¹¡¥‘‘•¸õ™…±Í”íÉ•¹‘•É¡•­±¥ÍÐ ¤ì(€ôì(€ÍÑ½À¹ÍÑ…±”ô ¤ôùíÍÑ½À ¤í¡•­±¥ÍÑA…¹•°¹¡¥‘‘•¸õÑÉÕ”íôì(€ÍÑ½À¹ÁÉ½É•ÍÍ%õÁÉ½É•ÍÍ%ì(€ÍÑ½À¹ÑÉ…­	Õ¥±ô ¤ôùíÑÉ…­¥¹œõÑÉÕ”íÁ¡…Í”ô‰!-}IEUMPˆí¹•áÑA½±°õ…Ñ”¹¹½Ü ¤¬ÌÀÀÀíÉ•¹‘•È ¤íôì(€ÍÑ½À¹±½…±A¡…Í”õ¹•áÐôùì(€€€¥˜¡ÍÑ½ÁÁ•‘ñð…=‰©•Ð¹¡…Í=Ý¸¡±½…±1…‰•±Ì±¹•áÐ¤¥É•ÑÕÉ¸ì(€€€€¼¼¹Í•ÉÙ•ÈÁ½±±¥¹œ¥µµ•‘¥…Ñ•±ä°¥¹±Õ‘¥¹œ…¹ä±…Ñ”¥¸µ™±¥¡ÐÉ•ÍÁ½¹Í”°(€€€€¼¼‰ÕÐÉ•Ñ…¥¸Ñ¡”•á¥ÍÑ¥¹œ•±…ÁÍ•±½¬…¹…Ñ¥Ù¥Ñä‰…ÈÕ¹Ñ¥°…±°…Ý…¥Ñ•(€€€€¼¼±¥•¹ÐµÍ¥‘”Ý½É¬™¥¹¥Í¡•Ì°™…¥±Ì°½È¥ÌÉ•©•Ñ•…ÌÍÑ…±”¸(€€€ÑÉ…­¥¹œõ™…±Í”íÁ¡…Í”õ¹•áÐíÉ•¹‘•È ¤ì(€ôì(€É•ÑÕÉ¸ÍÑ½Àì)ô(¼¼	¥¹½¹±ä„™É•Í¡±äÙ•É¥™¥•°¥¹ÍÑ…±±•ÕÉÉ•¹ÐµI•Ñ…¥°É•ÍÁ½¹Í”Ñ¼Ñ¡”(¼¼¹•áÐÕÍ•ÈÉÕ¸¸±½…°½¥°…Ñ…±½Õ”½È±…ÍÐÍ•…Í½¸Ì™½±‘•È¥Ì¹½Ð„(¼¼ÕÉÉ•¹Ðµ‰Õ¥±…ÕÑ¡½É¥Ñä¸-••ÀÑ¡”½ÁÑ¥½¹…°‰Õ¥±¥¹ÁÕÐ5AQdÍ¼™ÕÑÕÉ”(¼¼Í•…Í½¸‰Õ¥±‘ÌÍÑ¥±°‘¥Í½Ù•ÈÑ¡”±…Ñ•ÍÐI•Ñ…¥°Ù•ÉÍ¥½¸¸)™Õ¹Ñ¥½¸É•µ•µ‰•ÉY•É¥™¥•‘M•…Í½¹	Õ¥±‘½ÉIÕ¸¡É•Á½ÉÐ¤ì(€ÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”õ¹Õ±°ì(€½¹ÍÐÍ½Á”õÉ•Á½ÉÐü¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á”ì(€½¹ÍÐ‰Õ¥±õÍ½Á”ü¹…µ•}‰Õ¥±ì(€¥˜¡™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¤ñð(€€€€Í½Á”ü¹•¹Ù¥É½¹µ•¹Ñ}É•…‘ä„ôõÑÉÕ”ñð(€€€€Í½Á”ü¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•„ôõÑÉÕ”ñð(€€€€Í½Á”ü¹…Ñ¥Ù•}Í•…Í½¹}É•Ù•É¥™¥•‘}¥¹}Ñ¡¥Í}±½½­ÕÀ„ôõÑÉÕ”ñð(€€€€É•Á½ÉÐü¹Ù•É¥™¥•‘}ØÄÄÍ}ÁÉ½™¥±•}Í½ÕÉ•}É•ÍÑ½É•ôôõ™…±Í”ñð(€€€€ÑåÁ•½˜‰Õ¥±„ôô‰ÍÑÉ¥¹œˆñð(€€€€€„½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡‰Õ¥±¤ñð(€€€€€¡ÑåÁ•½˜É•Á½ÉÐü¹¥¹ÍÑ…±±•‘}Í½ÕÉ•}…µ•}‰Õ¥±ôôô‰ÍÑÉ¥¹œˆ€˜˜(€€€€€É•Á½ÉÐ¹¥¹ÍÑ…±±•‘}Í½ÕÉ•}…µ•}‰Õ¥±„ôõ‰Õ¥±¤¤(€€€É•ÑÕÉ¸™…±Í”ì(€ÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”õ‰Õ¥±ì(€É•ÑÕÉ¸ÑÉÕ”ì)ô(¼¼Ù•É¥™¥•Í•…Í½¸	Õ¥±¥Ì„½µÁ±•Ñ•É•ÍÁ½¹Í”™½È¥ÑÌMQIQ%9½¹ÑÉ½±Ì°(¼¼¹½Ð…ÕÑ¡½É¥é…Ñ¥½¸™½È…¹äÍÕ‰Í•ÅÕ•¹ÐÕÍ•È•‘¥ÑÌµ…‘”Ý¡¥±”!QQ@¥Ì¥¸™±¥¡Ð¸)™Õ¹Ñ¥½¸Í•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™½ÉUÍ•ÉY…É¥…¹Ðõ™…±Í”±½ÁÑ¥µ¥é•É¹ÑÉäõ™…±Í”¤ì(€½¹ÍÐ¹…µ•Ìô¡™½ÉUÍ•ÉY…É¥…¹Ñññ½ÁÑ¥µ¥é•É¹ÑÉä¤ü(€€€l‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ°‰¥±•Ù•°ˆ°‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ°(€€€€€‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ°‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ°(€€€€€‰Í•…Í½¸µÙ•É¥™¥•µ‰Õ‘•Ðˆ°‰Í•…Í½¸µ½¥°µµ…¥¸µ¥ˆ°‰Í•…Í½¸µ½¥°µ½™˜µ¥ˆ°(€€€€€‰½ÁÑ¥µ¥é•Èµ½¥°µµ…¥¸µ¥ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µ½™˜µ¥ˆ°(€€€€€‰½¥±}µ…¥¸ˆ°‰½¥±}½™˜ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µ•¹…‰±•‰tè(€€€l‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ°‰Í•…Í½¸µÑ…É•Ðµ¥±•Ù•°ˆ°‰Í•…Í½¸µÉ•™É•Í µÉ•…Í½¸ˆ°(€€€€€‰Í•…Í½¸µ…ÕÑ¼µ½É”ˆ°‰Í•…Í½¸µ¹…Ñ¥Ù”µœˆ°‰Í•…Í½¸µ¹…Ñ¥Ù”µ˜ˆ°(€€€€€‰Í•…Í½¸µ¹…Ñ¥Ù”µ¼ˆ°‰Í•…Í½¸µ…ÕÑ¼µ˜µ¹¼µ½¥°‰tì(€É•ÑÕÉ¸)M=8¹ÍÑÉ¥¹¥™ä¡l(€€€€¸¸¹¹…µ•Ì¹µ…À¡¥ôùì(€€€€€½¹ÍÐ¹½‘”ô¡¥¤ì(€€€€€É•ÑÕÉ¸m¥±¹½‘”¹ÑåÁ”ôôô‰¡•­‰½àˆý¹½‘”¹¡•­•é™¥•±¡¥¥tì(€€€ô¤°(€€€€¸¸¸ ¡™½ÉUÍ•ÉY…É¥…¹Ñññ½ÁÑ¥µ¥é•É¹ÑÉä¤ýml‰½¥±UÍ•%¹Ñ•¹Ðˆ±½¥±UÍ•%¹Ñ•¹Ñutémt¤°(€€€€¼¼±°	Õ¥±•¹ÑÉäÁ½¥¹ÑÌ½¹ÍÕµ”Ñ¡”¡½Í•¸M¥µ¥‘•¹Ñ¥Ñä¸¸½±‘•È(€€€€¼¼É•ÍÁ½¹Í”µÕÍÐ¹½Ð‰¥¹…™Ñ•È…¸•á•ÕÑ…‰±”½É•Ù¥Í¥½¸•‘¥Ð°•Ù•¸Ý¡•¸(€€€€¼¼ÁÉ•Á…É…Ñ¥½¸Ý…ÌÍÑ…ÉÑ•™É½´Í•ÑÑ¥¹Ì½ÈÑ¡”Í•±•Ñ•½(½<Á…Ñ ¸(€€€l‰‰¥¹…Éäˆ±™¥•± ‰‰¥¹…Éäˆ¥t±l‰É•Ù¥Í¥½¸ˆ±™¥•± ‰É•Ù¥Í¥½¸ˆ¥t°(€€€€¸¸¸¡½ÁÑ¥µ¥é•É¹ÑÉäýml‰Í•…Í½¸µµ½‘Õ±”µ¥¹Ñ•¹Ðˆ±™¥•± ‰Í•…Í½¸µµ½‘Õ±”µ¥¹Ñ•¹Ðˆ¥t±l‰ÕÍ•ÉQ…É•Ñ5…¹Õ…°ˆ±ÍÑ…Ñ”¹ÕÍ•ÉQ…É•Ñ%±•Ù•±5…¹Õ…±=Ù•ÉÉ¥‘•t°(€€€€€l‰…ÕÑ½Q…É•Ðˆ±ÍÑ…Ñ”¹…ÕÑ½M•…Í½¹Q…É•Ñ¹…‰±•‘utémt¤°(€€€€¼¼M•…Í½¸ÑÉ…¬™½±±½ÝÌÑ¡”…ÑÕ…°Í•±•Ñ•ÍÁ•Œ°¹½Ð…¸¥±Ù°Õ•ÍÌ¸(€€€l‰É•™•É•¹•MÁ•Œˆ±™¥•± ‰ÍÁ•Œˆ¥t±l‰É•™•É•¹•5…¹Õ…±Pˆ±™¥•± ‰™¥¹…±}Pˆ¥t(€t¤ì)ô(¼¼±¥Ù”µ‰Õ¥±É••¥ÁÐ¥ÌÍ•Á…É…Ñ”™É½´…¸¥¹ÍÑ…±±•½(‰Õ‘•ÐÉ••¥ÁÐ¸(¼¼I•½Ù•È„É•…µ½¹±äÍ•±•Ñ¥½¸±¥ÍÐ™É½´Ñ¡”½É¥¥¹…°™…¥±•É•ÅÕ•ÍÐ°(¼¼¹•Ù•ÈÍ•Ð•¹Ù¥É½¹µ•¹ÐId½ÈÍÕ‰ÍÑ¥ÑÕÑ”…¸…É‰¥ÑÉ…Éä¥¹ÍÑ…±±•M!¸)…Íå¹Œ™Õ¹Ñ¥½¸É•½Ù•ÉY•É¥™¥•‘©M•±•Ñ¥½¸¡•ÉÈ±Ñ…É•Ñ1•Ù•°±Í½Á”±™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉäõ™…±Í”¤ì(€½¹ÍÐ•áÁ±¥¥Ðõ™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¤ì(€½¹ÍÐ‰Õ¥±õ•áÁ±¥¥Ñññ•ÉÈ¹Ù•É¥™¥•‘I•Ñ…¥±M•±•Ñ¥½¹	Õ¥±ì(€¥˜¡•ÉÈ¹µ•ÍÍ…”„ôô‰XÈÄÙ}U9EU1%%}5U1Q%A1}%9MQ11})}YI%9QM}M1Q}aQ}M!ˆñð(€€€€€„½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡‰Õ¥±‘ñðˆˆ¤ñð(€€€€€ …•áÁ±¥¥Ð€˜˜•ÉÈ¹Ù•É¥™¥•‘I•Ñ…¥±M•±•Ñ¥½¹1•Ù•°„ôõÑ…É•Ñ1•Ù•°¤ñð(€€€€9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤„ôõÑ…É•Ñ1•Ù•°ñð(€€€€Í•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉä¤„ôõÍ½Á”¥É•ÑÕÉ¸™…±Í”ì(€€¼¼¼¹½ÐÑÕÉ¸„µ¥ÍÍ¥¹œ½‘¥™™•É•¹Ð¥¹Ñ•É¹…°ÁÉ½½˜¥¹Ñ¼„™±…Í¬¡½¥”¸(€€¼¼=¹±äÑ¡”Í•ÉÙ•ÈÌ½¹™¥Éµ•‘¥ÍÑ¥¹ÐÁ¡åÍ¥…°½ÁÑ¥½¹Ì€¡½È½±A$(€€¼¼É•ÍÁ½¹Í•ÌÝ¥Ñ ¹¼É•…Í½¸½‘”¤ÕÍ”Ñ¡”•á¥ÍÑ¥¹œ¹…µ•µ™±…Í¬É½ÕÑ”¸(€¥˜¡•ÉÈ¹Í…™•¡•¬˜™•ÉÈ¹Í…™•¡•¬„ôô‰%MQ%9Q}1M-}!=%Lˆ¥É•ÑÕÉ¸™…±Í”ì(€€¼¼Q¡¥ÌÉ•µ•µ‰•ÉÌ½¹±äÑ¡”Ù•É¥™¥•‰Õ¥±°9=P„¡½Í•¸¥¹ÍÑ…±°¸±°(€€¼¼ÉÕ¸µ±•Ù•°…Ñ•ÌÍÑ¥±°É•ÅÕ¥É”•á…ÐØÈÄÈM!…¹Ñ¡”Í…Ù•ØÄÄÌÁÉ½™¥±”¸(€¥˜ …•áÁ±¥¥Ð¥ÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”õ‰Õ¥±ì(€ÍÑ…Ñ”¹Ù•É¥™¥•‘á¥ÍÑ¥¹	Õ‘•Ðõ¹Õ±°ì(€ÍÑ…Ñ”¹Í•…Í½¹•…ÉQ…É•Ñ%±•Ù•°õ¹Õ±°ì(€ÑÉåí…Ý…¥ÐÉ•™É•Í¡%¹ÍÑ…±±•‘=¥±1½…‘½ÕÑÌ ¤íô(€…Ñ ¡•ÉÉ½È¥íÉ•ÑÕÉ¸™…±Í”íô(€¥˜¡Í•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉä¤„ôõÍ½Á”ñð(€€€€9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤„ôõÑ…É•Ñ1•Ù•°ñð(€€€€€¡™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”¤„ôõ‰Õ¥±ñð(€€€€ÍÑ…Ñ”¹Ù•É¥™¥•‘	…Í•±…Í­%¹ÍÑ…±±Ì¹±•¹Ñ ðÈ¥É•ÑÕÉ¸™…±Í”ì(€¥˜¡•ÉÈ¹Í…™•¡•¬ôôô‰%MQ%9Q}1M-}!=%Lˆ¥ì(€€€½¹ÍÐÑÉ…¬õ™¥•± ‰ÍÁ•Œˆ¤ôôô‰Ý…ÉÉ¥½È½™ÕÉäˆ˜˜„ ‰µ…¹Õ…°µÐµµ½‘”ˆ¤¹¡•­•ü(€€€€€€‰™ÕÉå}‘Õ…±|É ˆè‰•¹•É…°ˆì(€€€½¹ÍÐ½ÁÑ¥½¹Ìõ¹•ÜM•Ð¡ÍÑ…Ñ”¹Ù•É¥™¥•‘	…Í•±…Í­%¹ÍÑ…±±Ì¹™¥±Ñ•È¡Øôø(€€€€€€¡Ø¹É•™•É•¹•}}ÑÉ…­ñð‰•¹•É…°ˆ¤ôôõÑÉ…¬˜˜(€€€€€€„¡ÍÑ…Ñ”¹½¥±…Ñ…±½œü¹½¹™±¥Ñ¥¹}™±…Í­}¥Ñ•µ}¥‘Íññmt¤¹¥¹±Õ‘•Ì¡Ø¹™±…Í­}¥Ñ•µ}¥¤¤(€€€€€€¹µ…À¡ØôùØ¹™±…Í­}¥Ñ•µ}¥¤¹™¥±Ñ•È¡¥ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡¥¤˜™¥øÀ¤¤ì(€€€¥˜¡½ÁÑ¥½¹Ì¹Í¥é”ðÈ¥É•ÑÕÉ¸™…±Í”ì(€ô(€ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€ÍÝ¥Ñ¡Y¥•Ü ‰½ÁÑ¥µ¥é•Èˆ¤ì(€‘•Í¥¹M•ÑQ…Í¬ ‰•¹¡…¹”ˆ¤ì(€€ ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ¤¹™½ÕÌ ¤ì(€Í•Ñ9½Ñ¥” ‹¶fcªÊôƒ®6Ã²vÓ¶ÃªÂ ƒ²^³®~°ƒªÂs²z®.#®.¸ƒ²
³²j§¶V€ƒ²b²V÷²vƒ²ƒ¶w¶Vc²ã²jP¸ƒªÂg²v ƒ²†ÃªÆÓ²v`ƒ®6Ã²vÓ¶ÃªÂ ƒ²Ú§®>3¶Vc®¦Ðƒ®
Ó®Ú ƒ²‚W¶V§²Äƒ¶fW²vã²vÐƒ¶V²jS¶V§®.#®.¸ƒ² ƒ²â‡²‚W²v ƒ².s²zG¶Vc²ž ƒ²V+²Vc²*×®.#®.¸ˆ¤ì(€É•ÑÕÉ¸ÑÉÕ”ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸‰Õ¥±‘M•…Í½¹¹Ù¥É½¹µ•¹Ð¡™½ÉUÍ•ÉY…É¥…¹Ðõ™…±Í”±½ÁÑ¥µ¥é•É¹ÑÉäõ™…±Í”¤ì(€€¼¼¹½Éµ…°½ÁÑ¥µ¥é•È±¥¬½Ý¹ÌÑ¡”Ñ…É•Ð…¹…ÕÑ½µ…Ñ¥ŒÁÉ•Á…É…Ñ¥½¸¸(€€¼¼‘Ù…¹•Í•ÑÑ¥¹Ì…ÁÁ±ä½¹±äÑ¼Ñ¡•¥È•áÁ±¥¥Ñ±äÉ•ÅÕ•ÍÑ•	Õ¥±¸(€¥˜¡™½ÉUÍ•ÉY…É¥…¹Ð¥ì(€€€É•ÅÕ¥É•M•±•Ñ•‘M½­•Ñ%¹ÁÕÐ ¤ì(€€€½¹ÍÐ½¥±%ÍÍÕ”õÍ•±•Ñ•‘=¥±%¹ÁÕÑ%ÍÍÕ” ¤ì(€€€¥˜¡½¥±%ÍÍÕ”¥Ñ¡É½ÜÉÉ½È¡½¥±%ÍÍÕ”¤ì(€ô(€½¹ÍÐÍÕÁÁ±¥•‘}‰Õ¥±õ™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¤ì(€¥˜¡Í•±•Ñ•‘M¥µ	Õ¥±‘5¥Íµ…Ñ ¡ÍÕÁÁ±¥•‘}‰Õ¥±¤¤(€€€Ñ¡É½ÜÉÉ½È ‹²ƒ¶w¶Vpƒ².s²š0ƒ¶fcªÊ÷ªÎðM¥µƒªÊ3²zƒ®æ3®NsªÂ ƒ®.“®š®.#®.¸ƒ¶fcªÊô€ˆ­ÍÕÁÁ±¥•‘}‰Õ¥±¬(€€€€€€ˆ€¼M¥µ€ˆ­Í•±•Ñ•‘=‰Í•ÉÙ•‘M¥µ	Õ¥± ¤¬ˆƒ
Üƒ¶b²z°ƒ².s²š0ƒ¶fcªÊ÷²vƒ²’®æ¶VcªÆÃ®
`ƒ¶bã¶f`M¥µ®–ðƒ²^ÃªÊÃ¶Vc²ã²jP¸ˆ¤ì(€¥˜¡ÍÕÁÁ±¥•‘}‰Õ¥±˜˜„½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡ÍÕÁÁ±¥•‘}‰Õ¥±¤¤(€€€Ñ¡É½ÜÉÉ½È ‹ªÊ3²zƒ®æ3®Ns®*Pƒ®ƒªÂs²v`ƒ²"¯²z@ƒªÞã®Žäƒ¶bW².w²vÓ²ZÓ²Vðƒ¶V§®.#®.¸ˆ¤ì(€½¹ÍÐ…µ•}‰Õ¥±õÍÕÁÁ±¥•‘}‰Õ¥±‘ññ¹Õ±°ì(€±•Ð…ÕÑ½5åÑ¡Q…É•ÑM½ÕÉ•	Õ¥±õ¹Õ±°ì(€±•Ð…ÕÑ½5åÑ¡Q…É•ÑM½ÕÉ•M¡„ÈÔØõ¹Õ±°ì(€½¹ÍÐÉ•™É•Í¡}É•…Í½¸ô¡™½ÉUÍ•ÉY…É¥…¹Ñññ½ÁÑ¥µ¥é•É¹ÑÉä¤ý¹Õ±°è(€€€€¡™¥•± ‰Í•…Í½¸µÉ•™É•Í µÉ•…Í½¸ˆ¥ññ¹Õ±°¤ì(€¥˜¡É•™É•Í¡}É•…Í½¸„ôõ¹Õ±°˜˜…l‰Í•…Í½¹}¡…¹”ˆ°‰•áÁ…¹Í¥½¹}¡…¹”ˆ°(€€€€€€‰¥Ñ•µ}½¹Ñ•¹Ñ}¡…¹”‰t¹¥¹±Õ‘•Ì¡É•™É•Í¡}É•…Í½¸¤¤(€€€Ñ¡É½ÜÉÉ½È ‹²ž²nC¶Vc²ž ƒ²V+®*Pƒ².s²š0ƒªÂÇ².€ƒ²†ÃªÆÓ²z®.#®.¸ˆ¤ì(€€¼¼Q¡”¥¹¥Ñ¥…°€ÌÌÐ¥¸Ñ¡”½±ÍÑ…ÉÑ•È…Ñ…±½Õ”¥Ì„%MA1dÁ±…•¡½±‘•È°(€€¼¼¹½Ð¹•áÐÍ•…Í½¸ÌÙ•É¥™¥•‘•™…Õ±Ð¸	•™½É”Ñ¡”ÕÍ•ÈÌ½É‘¥¹…Éä	Õ¥±°(€€¼¼¥¹ÍÁ•ÐÑ¡”ÕÉÉ•¹ÐÍ…µ”µ‰Õ¥±5åÑ ÕÉÉ•¹ä€¬ØÄØÌ…Ñ¥Ù”É…¥Í½ÕÉ”¸(€€¼¼5…¹Õ…°Ñ…É•Ð¥±Ù°€¡½È…‘Ù…¹•½µµ½¸¥±Ù°¤…±Ý…åÌÝ¥¹Ì¸(€½¹ÍÐ…ÕÑ½Q…É•ÐõÍÑ…Ñ”¹…ÕÑ½M•…Í½¹Q…É•Ñ¹…‰±•ôôõÑÉÕ”€˜˜(€€€€…™½ÉUÍ•ÉY…É¥…¹Ð€˜˜€…ÍÑ…Ñ”¹ÕÍ•ÉQ…É•Ñ%±•Ù•±5…¹Õ…±=Ù•ÉÉ¥‘”€˜˜(€€€€¡½ÁÑ¥µ¥é•É¹ÑÉåñð…ÍÑ…Ñ”¹Í•…Í½¹	Õ¥±‘Q…É•Ñ5…¹Õ…±=Ù•ÉÉ¥‘”¤ì(€±•ÐÑ…É•Ñ}¥±•Ù•°ô¡™½ÉUÍ•ÉY…É¥…¹Ñññ½ÁÑ¥µ¥é•É¹ÑÉä¤ýÙ…±Õ•%¹Ð ‰¥±•Ù•°ˆ¤è(€€€Ù…±Õ•%¹Ð ‰Í•…Í½¸µÑ…É•Ðµ¥±•Ù•°ˆ¤ì(€¥˜¡Ñ…É•Ñ}¥±•Ù•°ðÅññÑ…É•Ñ}¥±•Ù•°øÄÀÀÀ¤(€€€Ñ¡É½ÜÉÉ½È ‹®ª§¶Fp¥±Ù³²v €ÅøÄÀÀÀƒ®ÊS²r²^³²Vðƒ¶V§®.#®.¸ˆ¤ì(€€¼¼Q¡¥Ì¥Ì„Í•Á…É…Ñ”•áÁ±¥¥ÐÁ•ÈµÕÍ•È¹Õµ•É¥Œ½Í½ÕÉ”ÁÉ•Á…É…Ñ¥½¸¸(€€¼¼¹•ÜÍ•±•Ñ…‰±”‰Õ‘•Ð…¹¹½ÐÍ¥±•¹Ñ±ä‰½ÉÉ½Ü½(½½<™É½´Ñ¡”(€€¼¼…¹½¹¥…°™½ÕÈµ•´Í•…Í½¸•¹Ù¥É½¹µ•¹Ð¸(€±•ÐÉ•™•É•¹•}}ÑÉ…¬ô (€€€™¥•± ‰ÍÁ•Œˆ¤ôôô‰Ý…ÉÉ¥½È½™ÕÉäˆ˜˜…™¥•± ‰™¥¹…±}Pˆ¤¤(€€€€ü‰™ÕÉå}‘Õ…±|É ˆè‰•¹•É…°ˆì(€½¹ÍÐ¹…Ñ¥Ù•I•ÅÕ•ÍÑ•õ™½ÉUÍ•ÉY…É¥…¹Ññð …½ÁÑ¥µ¥é•É¹ÑÉä˜˜ ‰Í•…Í½¸µ¹…Ñ¥Ù”µœˆ¤¹¡•­•¤ì(€½¹ÍÐ…ÕÑ½}¹…Ñ¥Ù•}}É•ÅÕ•ÍÑ•õ™½ÉUÍ•ÉY…É¥…¹Ññð …½ÁÑ¥µ¥é•É¹ÑÉä˜˜ ‰Í•…Í½¸µ¹…Ñ¥Ù”µ˜ˆ¤¹¡•­•¤ì(€€¼¼Q¡”‰…Í”Í•…Í½¸	Õ¥±™±…Ì‘¼¹½Ð½Ù•É¸„Í•±•Ñ•ÕÍ•ÈÌÙ…É¥…¹Ð¸(€€¼¼=Ñ¡•ÉÝ¥Í”…¸•…É±¥•È‘•™…Õ±Ðµ½¹¼µ½¥°Í•±•Ñ¥½¸‰±½­Ì„Ù…±¥½¥°¸(€½¹ÍÐÍ•±•Ñ•‘±…Í¬õ™½ÉUÍ•ÉY…É¥…¹Ðý™¥•± ‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ¤èˆˆì(€¥˜¡Í•±•Ñ•‘±…Í¬˜˜„½ylÄ´åulÀ´åt¨¼¹Ñ•ÍÐ¡Í•±•Ñ•‘±…Í¬¤¤(€€€Ñ¡É½ÜÉÉ½È ‹²b²Vô%Ñ•µ%®*Pƒ²ZG²v`ƒ²‚W²"c²^³²Vðƒ¶V§®.#®.¸ˆ¤ì(€½¹ÍÐÍ•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥õÍ•±•Ñ•‘±…Í¬ý9Õµ‰•È¡Í•±•Ñ•‘±…Í¬¤é¹Õ±°ì(€¥˜¡Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥„ôõ¹Õ±°˜˜(€€€€€€ …9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥¥ñð(€€€€€€Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥øäääääääää¤¤(€€€Ñ¡É½ÜÉÉ½È ‹²b²Vô%Ñ•µ%ƒ®ÊS²rªÂ ƒ²b³®ÂS®–Ó²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€¼¼Q¡”…‘Ù…¹•½¥°½¹ÑÉ½±ÌÍ•±•ÐÁ¡åÍ¥…°¥Ñ•´¥‘•¹Ñ¥Ñ¥•Ì½¹±ä¸Q¡•¥È(€€¼¼ÍÑ…Ñ¥Œ!5XÙ…±Õ•Ì°ÍÁ•±°Íå¹Ñ…à°ÅÕ…±¥Ñä…¹•±¥¥‰¥±¥Ñä…É”€©¹•Ù•È¨(€€¼¼ÍÕÁÁ±¥•‰äÑ¡”‰É½ÝÍ•Èì•á¥ÍÑ¥¹œÍ•…Í½¸Í½ÕÉ”½Ý¹•ÉÌ‘•Ñ•Éµ¥¹”Ñ¡•´¸(€½¹ÍÐÍ•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹õíôì(€™½È¡½¹ÍÐm¡…¹±¹½‘•t½˜ml‰µ…¥¹}¡…¹ˆ°‰Í•…Í½¸µ½¥°µµ…¥¸µ¥‰t°(€€€€€€€€€€€€€€€€€€€€€€€€€€l‰½™™}¡…¹ˆ°‰Í•…Í½¸µ½¥°µ½™˜µ¥‰ut¤ì(€€€½¹ÍÐÉÕ¹Ñ¥µ•%õ¡…¹ôôô‰µ…¥¹}¡…¹ˆü‰½ÁÑ¥µ¥é•Èµ½¥°µµ…¥¸µ¥ˆè(€€€€€€‰½ÁÑ¥µ¥é•Èµ½¥°µ½™˜µ¥ˆì(€€€½¹ÍÐ…‘Ù…¹•õ™¥•±¡¹½‘”¤±ÕÍ•ÉM•±•Ñ•õ™¥•±¡ÉÕ¹Ñ¥µ•%¤ì(€€€¥˜¡™½ÉUÍ•ÉY…É¥…¹Ð˜™…‘Ù…¹•˜™ÕÍ•ÉM•±•Ñ•˜™…‘Ù…¹•„ôõÕÍ•ÉM•±•Ñ•¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²
³²j§²z@ƒªâÃ®š%Ñ•µ%²f ƒªÎƒªâ$ƒªÊ²št%ªÂ ƒ²s®†pƒ®.“®š®.#®.¸ˆ¤ì(€€€½¹ÍÐÙ…±Õ”õ™½ÉUÍ•ÉY…É¥…¹Ðü¡…‘Ù…¹•‘ññÕÍ•ÉM•±•Ñ•¤èˆˆì(€€€¥˜¡Ù…±Õ”˜˜„½ylÄ´åulÀ´åt¨¼¹Ñ•ÍÐ¡Ù…±Õ”¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²ƒ¶w¶VpƒªâÃ®š%Ñ•µ%®*Pƒ²ZG²v`ƒ²‚W²"c²^³²Vðƒ¶V§®.#®.¸ˆ¤ì(€€€¥˜¡Ù…±Õ”¥ì(€€€€€½¹ÍÐÁ¡åÍ¥…°õ9Õµ‰•È¡Ù…±Õ”¤ì(€€€€€¥˜ …9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Á¡åÍ¥…°¥ññÁ¡åÍ¥…°øäääääääää¤(€€€€€€€Ñ¡É½ÜÉÉ½È ‹²ƒ¶w¶VpƒªâÃ®š%Ñ•µ%ƒ®ÊS²rªÂ ƒ²b³®ÂS®–Ó²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€Í•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹‘m¡…¹‘tõÁ¡åÍ¥…°ì(€€€ô(€ô(€½¹ÍÐ½¥±!…¹‘Ìõ=‰©•Ð¹­•åÌ¡Í•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹¤ì(€½¹ÍÐ…ÕÑ½}¹…Ñ¥Ù•}=}É•ÅÕ•ÍÑ•õ™½ÉUÍ•ÉY…É¥…¹Ðý½¥±!…¹‘Ì¹±•¹Ñ øÀè(€€€€…½ÁÑ¥µ¥é•É¹ÑÉä˜˜ ‰Í•…Í½¸µ¹…Ñ¥Ù”µ¼ˆ¤¹¡•­•ì(€½¹ÍÐ…ÕÑ½}Í•±•Ñ}½‰Í•ÉÙ•‘}}¹½}½¥°õ™½ÉUÍ•ÉY…É¥…¹Ðü(€€€Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥ôôõ¹Õ±°˜˜…½¥±!…¹‘Ì¹±•¹Ñ è(€€€€…½ÁÑ¥µ¥é•É¹ÑÉä˜˜ ‰Í•…Í½¸µ…ÕÑ¼µ˜µ¹¼µ½¥°ˆ¤¹¡•­•ì(€¥˜¡Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥„ôõ¹Õ±°˜™…ÕÑ½}Í•±•Ñ}½‰Í•ÉÙ•‘}}¹½}½¥°¤(€€€Ñ¡É½ÜÉÉ½È ‹²‚W¶fW¶Vpƒ²b²Vô%Ñ•µ%ƒ²ƒ¶wªÎðƒ²b²Vôƒ²zC®>dƒ²ƒ¶w²v ƒ¶V£ªî`ƒ²
³²j§¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ¤ì(€¥˜¡½¥±!…¹‘Ì¹±•¹Ñ ˜™Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥ôôõ¹Õ±°¤(€€€Ñ¡É½ÜÉÉ½È ‹ªâÃ®š²vƒ²ƒ¶w¶Vpƒ².s²š0ƒ¶fcªÊ÷²v ƒ²‚W¶fW¶Vpƒ²b²Vô%Ñ•µ%®>ƒ²ž²‚W¶VÓ²Vðƒ¶V§®.#®.¸ˆ¤ì(€¥˜¡½¥±!…¹‘Ì¹±•¹Ñ ˜™…ÕÑ½}Í•±•Ñ}½‰Í•ÉÙ•‘}}¹½}½¥°¤(€€€Ñ¡É½ÜÉÉ½È ‹ªâÃ®šƒ²ƒ¶wªÎðƒªâÃ®šƒ®¾ã²
³²j¤ƒ²b²Vôƒ²zC®>dƒ²ƒ¶w²v ƒ¶V£ªî`ƒ².“¶Z'¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ¤ì(€½¹ÍÐ•á¥ÍÑ¥¹MÁ•¥…°õ™½ÉUÍ•ÉY…É¥…¹Ðý™¥•± ‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ¤èˆˆì(€½¹ÍÐ•á¥ÍÑ¥¹}ÍÁ•¥…±}•µ}¥õ•á¥ÍÑ¥¹MÁ•¥…°ý9Õµ‰•È¡•á¥ÍÑ¥¹MÁ•¥…°¤é¹Õ±°ì(€½¹ÍÐÉ•ÅÕ•ÍÑ•‘}Í½­•ÑÌõ™½ÉUÍ•ÉY…É¥…¹ÐýÙ…±Õ•%¹Ð ‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ¤èÐì(€½¹ÍÐÍ½ÕÉ•}Ñ…É•Ñ}Í½­•Ñ}½Õ¹ÐõÉ•ÅÕ•ÍÑ•‘}Í½­•ÑÌì(€½¹ÍÐÍ½­•Ñ}ÁÉ½™¥±•}ÍÁ•Œõ™½ÉUÍ•ÉY…É¥…¹Ð˜™É•ÅÕ•ÍÑ•‘}Í½­•ÑÌøÐý™¥•± ‰ÍÁ•Œˆ¤é¹Õ±°ì(€¥˜¡Í½­•Ñ}ÁÉ½™¥±•}ÍÁ•Œôôô‰Ý…ÉÉ¥½È½™ÕÉäˆ¥É•™•É•¹•}}ÑÉ…¬ô‰™ÕÉå}‘Õ…±|É ˆì(€¥˜¡…ÕÑ½}Í•±•Ñ}½‰Í•ÉÙ•‘}}¹½}½¥°˜˜ ……ÕÑ½}¹…Ñ¥Ù•}}É•ÅÕ•ÍÑ•‘ññ…ÕÑ½}¹…Ñ¥Ù•}=}É•ÅÕ•ÍÑ•¤¤(€€€Ñ¡É½ÜÉÉ½È ‹²b²Vôƒ²zC®>dƒ²ƒ¶w²v 9…Ñ¥Ù”ƒ²â‡²‚W²vƒ²òsªÎ€ƒªâÃ®š<ƒ²â‡²‚W²vƒ® ƒ²¶s²^C²s®ž0ƒ²
³²j§¶V€ƒ²"`ƒ²z#²*×®.#®.¸ˆ¤ì(€€¼¼Í•±•Ñ•°Í…±•½¥°ÕÍ•Ì½¹±äÑ¡”•á¥ÍÑ¥¹œM¥µÁÉ•½µ‰…Ð•…È(€€¼¼ÉÕ¹¹•È½…¡”¸U¹Í•±•Ñ•½¥°…¹‘¥‘…Ñ•ÌÉ•µ…¥¸Á¥¹¹•µÍ½ÕÉ”µ½¹±ä¸(€½¹ÍÐÍ•±•Ñ•‘=¥±9…Ñ¥Ù”õ½¥±!…¹‘Ì¹±•¹Ñ øÀ˜™…ÕÑ½}¹…Ñ¥Ù•}=}É•ÅÕ•ÍÑ•ì(€½¹ÍÐ¹…Ñ¥Ù•}}=}É•ÅÕ•ÍÑ•õ…ÕÑ½}¹…Ñ¥Ù•}}É•ÅÕ•ÍÑ•‘ññÍ•±•Ñ•‘=¥±9…Ñ¥Ù”ì(€½¹ÍÐ•á•ÕÑ…‰±”ô¡¹…Ñ¥Ù•I•ÅÕ•ÍÑ•‘ññ¹…Ñ¥Ù•}}=}É•ÅÕ•ÍÑ•¤ý™¥•± ‰‰¥¹…Éäˆ¤é¹Õ±°ì(€¥˜ ¡¹…Ñ¥Ù•I•ÅÕ•ÍÑ•‘ññ¹…Ñ¥Ù•}}=}É•ÅÕ•ÍÑ•¤˜˜…•á•ÕÑ…‰±”¤(€€€Ñ¡É½ÜÉÉ½È ‰½ƒ®bC®*Pƒ²ƒ¶w®BpƒªâÃ®š²v`ƒ²‚W²‚M¥µƒ²â‡²‚W²^C®*Pƒ².“¶Z$ƒ¶23²vðƒªÊ÷®†sªÂ ƒ¶V²jS¶V§®.#®.¸ˆ¤ì(€€¼¼¥ÌÑÉÕ±ä½ÁÑ¥½¹…°•Ù•¸¥˜½<ÕÍ•ÌÑ¡”Í…µ”•á•ÕÑ…‰±”¸(€½¹ÍÐ¹…Ñ¥Ù•}}‰¥¹…Éäõ¹…Ñ¥Ù•I•ÅÕ•ÍÑ•ý•á•ÕÑ…‰±”é¹Õ±°ì(€½¹ÍÐ½¹ÍÕµ…‰±•}¹…Ñ¥Ù•}‰¥¹…Éäõ¹…Ñ¥Ù•}}=}É•ÅÕ•ÍÑ•ý•á•ÕÑ…‰±”é¹Õ±°ì(€€¼¼á¥ÍÑ¥¹œØÈÄØÍ½ÕÉ”µ½Ý¹•½µ•…ÍÕÉ•µ•¹ÑÌ°¹•Ù•È„¹•Ü•™™•Ð•¹¥¹”¸(€€¼¼‘Ù…¹•¥Ñ•´½¹…Ñ¥Ù”Í•±•Ñ¥½¸Ñ…­•ÌÁÉ••‘•¹”½Ù•ÈÑ¡¥Ì‘•™…Õ±Ð¸(€½¹ÍÐ•áÁ±¥¥Ñ‘Ù…¹•õ	½½±•…¸¡¹…Ñ¥Ù•I•ÅÕ•ÍÑ•‘ññ…ÕÑ½}¹…Ñ¥Ù•}}É•ÅÕ•ÍÑ•‘ñð(€€€€€…ÕÑ½}¹…Ñ¥Ù•}=}É•ÅÕ•ÍÑ•‘ññ…ÕÑ½}Í•±•Ñ}½‰Í•ÉÙ•‘}}¹½}½¥±ñð(€€€€€Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥„ôõ¹Õ±±ññ½¥±!…¹‘Ì¹±•¹Ñ ¤ì(€½¹ÍÐ…ÕÑ½}¥¹¥Ñ¥…±}½É•}‰Õ¥±ô¡½ÁÑ¥µ¥é•É¹ÑÉåñð ‰Í•…Í½¸µ…ÕÑ¼µ½É”ˆ¤¹¡•­•¤˜˜…•áÁ±¥¥Ñ‘Ù…¹•ì(€€¼¼=É¥¥¹…°ØÄÄÌÉ•ÕÍ•Ì„Í•…±•Í…µ”µ‰Õ¥±ØÈÄÈ­ØÄÄÌÁÉ½™¥±”‰•™½É”(€€¼¼¡•­¥¹œÑ¡”M¥µ•á•ÕÑ…‰±”¸¸•µÁÑäÁ…Ñ µÕÍÐÉ•… Ñ¡…Ð…¡”µ¡¥Ð(€€¼¼É½ÕÑ”°Ý¡¥±”„…¡”µ¥ÍÌÍÑ¥±°™…¥±Ì±½Í•	=I…¹ä½9…Ñ¥Ù”¸(€½¹ÍÐ…ÕÑ½}¥¹¥Ñ¥…±}½É•}Í¥µ}‰¥¹…Éäô(€€€€€…ÕÑ½}¥¹¥Ñ¥…±}½É•}‰Õ¥±ü¡™¥•± ‰‰¥¹…Éäˆ¥ññ¹Õ±°¤é¹Õ±°ì(€½¹ÍÐÉ•Ù¥Í¥½¸õ™¥•± ‰É•Ù¥Í¥½¸ˆ¤ì(€¥˜¡É•Ù¥Í¥½¸˜˜„½x üém„µ˜À´åuìÜ°ÄÉõñm„µ˜À´åuìÐÁô¤¼¹Ñ•ÍÐ¡É•Ù¥Í¥½¸¤¤(€€€Ñ¡É½ÜÉÉ½È ‰M¥µÉ•Ù¥Í¥½»²v €ÝøÄË²zC®š°ƒ®bC®*P€ÐÃ²zC®š°ƒ²3®²ã²z@€ÄÛ²ž²"c²^³²Vðƒ¶V§®.#®.¸ˆ¤ì(€€¼¼á…Ð¥¹ÍÑ…±±•Ù…É¥…¹ÑÌ…É”…±É•…‘ä¡…¹‘±•‰äÑ¡”É•…µ½¹±ä…±±•È¸(€€¼¼Q¡¥Ì…Ñ¥½¸¥Ì„…¡”µ¥ÍÌ™½ÈÑ¡”É•ÅÕ•ÍÑ•½(½<±…å½ÕÐ°¹½Ð(€€¼¼•Ù¥‘•¹”Ñ¡…ÐÑ¡”½µµ½¸Í•…Í½¸Í½ÕÉ”µÕÍÐ‰”É•‰Õ¥±Ð¸(€½¹ÍÐÙ•É¥™¥•‘	Õ¥±õ…µ•}‰Õ¥±‘ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”ì(€½¹ÍÐÍ•±•Ñ•‘M½Á•I•…‘äõ™½ÉUÍ•ÉY…É¥…¹Ð˜˜(€€€½‰Í•ÉÙ•‘½µµ½¹M•…Í½¹½ÉAÉ•Á…É…Ñ¥½¸¡Ù•É¥™¥•‘	Õ¥±¤ì(€½¹ÍÐÁÉ•Á…É…Ñ¥½¹AÉ½µÁÐõ™½ÉUÍ•ÉY…É¥…¹Ðü(€€€€¡Í•±•Ñ•‘M½Á•I•…‘äü(€€€€€€‹ªâÃ²†Ðƒ².s²š0ƒ¶fcªÊôƒ¶fW²vàƒ²f®Ž0¸ƒ²ƒ¶w¶Vpƒ®ÎÓ²w
ß²b²V÷
ßªâÃ®šƒªÖ³²Ç²vƒ²’®æ¶Vƒªæ3²jPü€ˆè(€€€€€€‹²ƒ¶w¶Vpƒ®ÎÓ²w
ß²b²V÷
ßªâÃ®šƒªÖ³²Ç²vƒ²’®æ¶Vƒªæ3²jPüƒªâÃ²†Ðƒ¶fcªÊ÷²vÐƒ²^²ró®¦Ðƒ².s²š0ƒ²nC®ÎàƒªÖ³²ÚW®>ƒ¶V²jS¶V§®.#®.¸€ˆ¤¬(€€€€€€‹ªÂg²v ƒ².s²š3²v`ƒªâÃ²†Ðƒ²nC®ÎãªÎðƒ²â‡²‚WªÂK²vƒ²jÃ²€ƒ²z³²
³²j§¶V§®.#®.¸ƒ¶V²jS¶VpƒªÊ÷²jÀƒ²fã®Ú ƒ²nC®Îàƒ²†Ã¶j0ƒ®Â<ƒ²‚W²‚M¥µƒ²â‡²‚W²vÐƒ®Âs²w¶V€ƒ²"`ƒ²z#²*×®.#®.¸ALƒªÎ²
Ã²v ƒ²V²žƒ².s²zG¶Vc²ž ƒ²V+²*×®.#®.¸ˆè(€€€€¡É•™É•Í¡}É•…Í½¸ü(€€€€€€‹²ƒ¶w¶Vpƒ².s²š0¿²öc¶C²â€ƒªÂÇ².€ƒ²jS²Ê·²vƒ².s²zG¶Vƒªæ3²jPüƒªâÃ²†Ðƒ®Ò'²vàƒ²zC®Ž3®*Pƒ®ÎÓ²†Ó®B§®.#®.¸€ˆè(€€€€€€‹ªâÃ²†ÐƒªÊ²štƒ².s²š0ƒ¶fcªÊ÷²vƒ²jÃ²€ƒ²z³²
³²j§¶VcªÎ€°ƒ²^²ró®¦Ðƒ²nC®ÎàƒªÖ³²ÚW²vƒ².s²zG¶Vƒªæ3²jPü€ˆ¤¬(€€€€€€‹¶V²jPƒ².pƒ²fã®Ú ƒ®“¶*ã²n3¶³®–ðƒ²
³²j§¶V€ƒ²"`ƒ²z#²*×®.#®.¸ˆì(€€¼¼Q¡”½ÁÑ¥µ¥é•È‰ÕÑÑ½¸¥ÌÑ¡”•áÁ±¥¥ÐÍ•±•Ñ•µ±…å½ÕÐÁÉ•Á…É…Ñ¥½¸(€€¼¼…Ñ¥½¸¸-••À•áÁ±¥¥ÐÍ•ÑÑ¥¹Ì…¹™¥ÉÍÐµÍ•…Í½¸½¹Í•¹ÐÕ¹¡…¹•¸(€¥˜ „¡™½ÉUÍ•ÉY…É¥…¹Ð˜™½ÁÑ¥µ¥é•É¹ÑÉä˜™Í•±•Ñ•‘M½Á•I•…‘ä¤˜˜…Ý¥¹‘½Ü¹½¹™¥É´¡ÁÉ•Á…É…Ñ¥½¹AÉ½µÁÐ¬(€€€€€€¡…ÕÑ½}¥¹¥Ñ¥…±}½É•}‰Õ¥±ü(€€€€€€€ˆƒ®>g²vðƒ².s²š3
Ý¥±Ù°ƒªÊ²štƒ¶R®†s¶V²vÐƒ²z#²ró®¦ÐM¥µƒªÊ÷®†pƒ²^²vÐ9…Ñ¥Ù”€Ã¶j3®†pƒ²z³²
³²j§¶V§®.#®.¸ƒ²^²ró®¦Ðƒ².“¶Z$ƒ¶23²vðƒªÊ÷®†sªÂ ƒ¶V²jS¶Vc®¦À°ƒ².ƒªÞpƒ².s²š0ƒ²Ös®2 €Ç¶j3²f ƒ®2¶Fpƒ²b²Vôƒ²Ös®2 €Ë¶j3®ž0ƒ²â‡²‚W¶V€ƒ²"`ƒ²z#²*×®.#®.¸ƒ²nC®ÎàƒªÊ²šw²vÐƒ®Ú²†Ç¶Vc®¦Ðƒ²“²æc¶Vc²ž ƒ²V+²*×®.#®.¸ˆè(€€€€€€€¡¹…Ñ¥Ù•I•ÅÕ•ÍÑ•üˆƒªâÃ²†Ð9…Ñ¥Ù”ƒ²Ös®2 €Ç¶j0ƒ².“¶Z'®B€ƒ²"`ƒ²z#²*×®.#®.¸ˆèˆ9…Ñ¥Ù—®*PƒªâÃ®Îã²‚²ró®†pƒ².“¶Z'¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤¤¬(€€€€€€¡…ÕÑ½}¹…Ñ¥Ù•}}É•ÅÕ•ÍÑ•ü(€€€€€€€¡…ÕÑ½}Í•±•Ñ}½‰Í•ÉÙ•‘}}¹½}½¥°ü(€€€€€€€€€ˆƒªâÃ®Îàƒ²b²Vôƒ¶n®ÎÐ€Ç²Š®ž0ƒ².ƒªÞpM¥µ9…Ñ¥Ù”ƒ²Ös®2 €Ë¶j0ƒ²â‡²‚W¶V§®.#®.¸ƒªâÃ²†Ðƒ²êC².s®–ðƒ²z³²
³²j§¶Vc®¦ÀƒªÎ×².tƒ®NÇ®†w²v ƒ®Î®>²z®.#®.¸ˆè(€€€€€€€€€ˆƒ²b²Vôƒ¶n®ÎÓ®ž0ƒ²Ös®2 €ã¶j0ƒ².ƒªÞp9…Ñ¥Ù—®†pƒªÒ²â‡¶V€ƒ²"`ƒ²z#²*×®.#®.¸ƒªâÃ®š²v 9…Ñ¥Ù—®–ðƒ².“¶Z'¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤èˆˆ¤¬(€€€€€€¡…ÕÑ½}¹…Ñ¥Ù•}=}É•ÅÕ•ÍÑ•ü(€€€€€€€¡Í•±•Ñ•‘=¥±9…Ñ¥Ù”ü(€€€€€€€€ˆƒ²ƒ¶w¶VpƒªâÃ®š²v`ƒ²*“²ò²vó®žƒªÂK²v ƒªâÃ²†Ðƒ².“¶Z$ƒ²êC².s®–ðƒ®¢ó²‚ ƒ²z³²
³²j§¶VcªÎ€°ƒ¶V²jS¶Vpƒ²C²^C®ž0M¥µƒ²â‡²‚W²vƒ²"c¶Z'¶V§®.#®.¸ˆè(€€€€€€€€ˆƒ²ƒ¶w¶VpƒªâÃ®š²vÐƒ²^²ró®¾®†pM¥µƒ²nC®Îàƒ¶fW²vã®ž0ƒ²"c¶Z'¶Vc®¦À<9…Ñ¥Ù—®*Pƒ².“¶Z'¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤èˆˆ¤¤¤(€€€É•ÑÕÉ¸¹Õ±°ì(€€¼¼MÑ…ÉÐÑ¡”•á¥ÍÑ¥¹œÁÉ½É•ÍÌ‘¥ÍÁ±…ä‰•™½É”Ñ¡”Í½ÕÉ”µ½¹±äÁÉ•™±¥¡Ð¸(€½¹ÍÐÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñäõ‰•¥¹M•…Í½¹	Õ¥±‘Ñ¥Ù¥Ñä¡…ÕÑ½Q…É•Ðü‰!-}5eQ!}QIPˆé¹Õ±°±™½ÉUÍ•ÉY…É¥…¹Ð¤ì(€½¹ÍÐ½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±õÍ•±•Ñ•‘=‰Í•ÉÙ•‘M¥µ	Õ¥± ¤ì(€±•ÐÉ•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”õ¹Õ±°ì(€ÑÉäì(€€¼¼=¹±ä…™Ñ•ÈÑ¡”ÕÍ•ÈÌ½¹Í•¹Ðµ…äÑ¡”½ÁÑ¥½¹…°]…¼ÕÉÉ•¹åQåÁ•Ì(€€¼¼Í½ÕÉ”É•ÅÕ•ÍÐ•á•ÕÑ”¸Q¡¥ÌÍ½ÕÉ”µ½¹±äÁÉ•™±¥¡ÐÁ•É™½ÉµÌ¹¼9…Ñ¥Ù”¸(€¥˜¡…ÕÑ½Q…É•Ð¤ì(€€€½¹ÍÐ‰•™½É”õÍ•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™…±Í”±½ÁÑ¥µ¥é•É¹ÑÉä¤ì(€€€€ ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€‹¶b²z°ƒ².s²š0ƒ²vó®Â`5åÑ ƒ¶*ã®zg²v`ƒ²ÖsªÎ€¥±Ù°ƒ²nC®Îàƒ¶fW²vàƒ²’Dƒ
ÜƒªâÃ²†Ðƒ².s²š0ƒªÂK²vƒ®Î×²
³¶Vc²ž ƒ²V+²*×®.#®.“Š˜ˆì(€€€½¹ÍÐ•Ù¥‘•¹”õ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½•¹Ù¥É½¹µ•¹Ð½µåÑ µÑ…É•Ðˆ±ì(€€€€€µ•Ñ¡½è‰A=MPˆ±Á…å±½…éí…µ•}‰Õ¥±°¸¸¸¡½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±ýí½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±‘ôéíô¥ô(€€€ô¤ì(€€€¥˜¡Í•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™…±Í”±½ÁÑ¥µ¥é•É¹ÑÉä¤„ôõ‰•™½É”ñð(€€€€€€ÍÑ…Ñ”¹ÕÍ•ÉQ…É•Ñ%±•Ù•±5…¹Õ…±=Ù•ÉÉ¥‘”ñð(€€€€€€€ …½ÁÑ¥µ¥é•É¹ÑÉä˜™ÍÑ…Ñ”¹Í•…Í½¹	Õ¥±‘Q…É•Ñ5…¹Õ…±=Ù•ÉÉ¥‘”¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‹².s²š0ƒ®ª§¶Fp¥±Ù°ƒ¶fW²vàƒ²’Dƒ²“²‚W²vÐƒ®ÎªÊ÷®Bc²^#²*×®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ®.“².pƒ¶fW²vã¶Vc²ã²jP¸ˆ¤ì(€€€¥˜¡•Ù¥‘•¹”ü¹ÍÑ…ÑÕÌôôô‰M%5}UII9Q}5}	U%1}5%M5Q ˆ€˜˜(€€€€€€€½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡•Ù¥‘•¹”¹…µ•}‰Õ¥±‘ñðˆˆ¤˜™½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±¥ì(€€€€€½¹ÍÐ•ÉÈõÉÉ½È ‰M%5}UII9Q}5}	U%1}5%M5Q ˆ¤ì(€€€€€•ÉÈ¹½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±õ½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±í•ÉÈ¹ÕÉÉ•¹Ñ}…µ•}‰Õ¥±õ•Ù¥‘•¹”¹…µ•}‰Õ¥±ì(€€€€€€ ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‰M¥µ€ˆ­½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±¬ˆ€¼ƒ¶b²z°ƒªÊ3²z€ˆ­•Ù¥‘•¹”¹…µ•}‰Õ¥±¬ˆƒ
ÜM¥µƒ²zC®>dƒ¶fW®ÎÐƒ¶V²jPˆì(€€€€€Ñ¡É½Ü•ÉÈì(€€€ô(€€€½¹ÍÐ‘•Ñ•Ñ•õ•Ù¥‘•¹”ü¹Ñ…É•Ñ}¥±•Ù•°ì(€€€¥˜¡•Ù¥‘•¹”ü¹ÍÑ…ÑÕÌ„ôô‰5eQ!}QIQ}9%Q}I=5}5Q!}]=}XÄØÍ}M=UIˆñð(€€€€€€€…9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡‘•Ñ•Ñ•¥ññ‘•Ñ•Ñ•ðÅññ‘•Ñ•Ñ•øÄÀÀÀ¤ì(€€€€€€ ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹²vó®Â`5åÑ ƒ¶*ã®zdƒ²ÖsªÎ€¥±Ù°ƒ²zC®>dƒ¶2C²‚Tƒ®ÎÓ®–`ƒ
Üƒ®ª§¶Fp¥±Ù³²vƒ²ž²‚Dƒ²z®‚—¶Vc®¦ÐƒªÎ²7¶V€ƒ²"`ƒ²z#²*×®.#®.¸ˆì(€€€€€Ñ¡É½ÜÉÉ½È ‰5eQ!}QIQ}M=UI}A9%9}9QI}59U1}%1Y0ˆ¤ì(€€€ô(€€€¥˜¡ÑåÁ•½˜•Ù¥‘•¹”¹…µ•}‰Õ¥±„ôô‰ÍÑÉ¥¹œˆñð(€€€€€€€„½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡•Ù¥‘•¹”¹…µ•}‰Õ¥±¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‰5eQ!}QIQ}M=UI}	U%1}%9Y1%ˆ¤ì(€€€¥˜¡ÑåÁ•½˜•Ù¥‘•¹”¹ÕÉÉ•¹å}ÍÙ}Í¡„ÈÔØ„ôô‰ÍÑÉ¥¹œˆñð(€€€€€€€„½ym„µ˜À´åuìØÑô¼¹Ñ•ÍÐ¡•Ù¥‘•¹”¹ÕÉÉ•¹å}ÍÙ}Í¡„ÈÔØ¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‰5eQ!}QIQ}M=UI}M!}%9Y1%ˆ¤ì(€€€€¼¼]”¹½Ü­¹½ÜÑ¡”Ù•É¥™¥•I•Ñ…¥°Í½ÕÉ”‰Õ¥±¸%˜Ñ¡”Í•±•Ñ•1$(€€€€¼¼¥Ì…±É•…‘ä­¹½Ý¸Ñ¼‘¥™™•È°ÍÑ½À‰•™½É”¡…¹¥¹œÑ¡”ÕÍ•ÈÌÑ…É•Ð(€€€€¼¼½ÈÍ•¹‘¥¹œ„½ÍÑ±ä•¹Ù¥É½¹µ•¹Ð	Õ¥±Ý¥Ñ Ñ¡”ÝÉ½¹œ•á•ÕÑ…‰±”¸(€€€¥˜¡ÍÑ…Ñ”¹Í¥µ	Õ¥±‘=‰Í•ÉÙ…Ñ¥½¸˜™Í•±•Ñ•‘M¥µ	Õ¥±‘5¥Íµ…Ñ ¡•Ù¥‘•¹”¹…µ•}‰Õ¥±¤¥ì(€€€€€€ ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹¶b²z°ƒ².s²š3ªÎðƒ²ƒ¶w¶VpM¥µƒªÊ3²zƒ®æ3®Npƒ®Ú#²vó²æ`ƒ
ÜM¥µƒ²zC®>dƒ¶fW®ÎÓ
ß²“²æcªÂ ƒ¶V²jS¶V§®.#®.¸ˆì(€€€€€½¹ÍÐ•ÉÈõÉÉ½È ‰M%5}UII9Q}5}	U%1}5%M5Q ˆ¤ì(€€€€€•ÉÈ¹½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±õ½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±í•ÉÈ¹ÕÉÉ•¹Ñ}…µ•}‰Õ¥±õ•Ù¥‘•¹”¹…µ•}‰Õ¥±ì(€€€€€Ñ¡É½Ü•ÉÈì(€€€ô(€€€…ÕÑ½5åÑ¡Q…É•ÑM½ÕÉ•	Õ¥±õ•Ù¥‘•¹”¹…µ•}‰Õ¥±ì(€€€…ÕÑ½5åÑ¡Q…É•ÑM½ÕÉ•M¡„ÈÔØõ•Ù¥‘•¹”¹ÕÉÉ•¹å}ÍÙ}Í¡„ÈÔØì(€€€ÍÑ…Ñ”¹±…ÍÑY•É¥™¥•‘M•…Í½¹Q…É•Ðõì(€€€€€…µ•}‰Õ¥±é•Ù¥‘•¹”¹…µ•}‰Õ¥±±Ñ…É•Ñ}¥±•Ù•°é‘•Ñ•Ñ•°(€€€€€ÕÉÉ•¹å}ÍÙ}Í¡„ÈÔØé•Ù¥‘•¹”¹ÕÉÉ•¹å}ÍÙ}Í¡„ÈÔØ(€€€ôì(€€€½¹ÍÐÝ…Í1•Ù•°õ9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤ì(€€€€ ‰¥±•Ù•°ˆ¤¹Ù…±Õ”õMÑÉ¥¹œ¡‘•Ñ•Ñ•¤ì(€€€¥˜ …½ÁÑ¥µ¥é•É¹ÑÉåñð…ÍÑ…Ñ”¹Í•…Í½¹	Õ¥±‘Q…É•Ñ5…¹Õ…±=Ù•ÉÉ¥‘”¤(€€€€€€ ‰Í•…Í½¸µÑ…É•Ðµ¥±•Ù•°ˆ¤¹Ù…±Õ”õMÑÉ¥¹œ¡‘•Ñ•Ñ•¤ì(€€€Ñ…É•Ñ}¥±•Ù•°õ‘•Ñ•Ñ•ì(€€€¥˜¡Ý…Í1•Ù•°„ôõ‘•Ñ•Ñ•¤ì(€€€€€ÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹I•ÅÕ•ÍÑÁ½ ¬¬ì(€€€€€É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡¹Õ±°¤ì(€€€€€ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€€€ô(€€€€ ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€‹².s²š05åÑ ƒ²vó®Â`ƒ²ÖsªÎ€¥±Ù°€ˆ­‘•Ñ•Ñ•¬(€€€€€€ˆƒ²nC®Îàƒ¶fW²vàƒ
ÜƒªâÃ²†Ð½(½½<ƒ²“²æ`ƒªÊ²štƒ²ž¶Z$ˆì(€ô(€€¼¼¹•Ü‰Õ¥±…ÑÑ•µÁÐÉ•Ù½­•Ì„ÁÉ•Ù¥½ÕÌ¥µÁ±¥¥ÐÕÉÉ•¹Ðµ‰Õ¥±‰¥¹¸(€€¼¼™…¥±•½A9%9É•ÍÁ½¹Í”µÕÍÐ¹•Ù•ÈÉ•ÕÍ”…¸•…É±¥•ÈId‰Õ¥±¸(€ÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”õ¹Õ±°ì(€ÍÑ…Ñ”¹™±…Í­AÉ•Á…É…Ñ¥½¹	Õ¥±‘É½µQ¡¥ÍA…”õ¹Õ±°ì(€€ ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÍ•±•Ñ•‘M½Á•I•…‘äü(€€€€‹ªâÃ²†Ðƒ².s²š0ƒ²zC®Ž0ƒ¶fW²vàƒ
Üƒ²ƒ¶tƒªÖ³²Äƒ²’®æƒ²’GŠ˜ˆè(€€€€‹².s²š0ƒ¶fcªÊôƒ²jS²Ê´ƒ²Êc®š°ƒ²’Dƒ
Üƒ²vG®.×²vƒ®Âo²ró®¦Ðƒ²nC®Îàƒ®.£ªÎƒªÊÃªÎó®–ðƒªÖ³®Ú¶VÓ²pƒ¶Fs².s¶V§®.#®.“Š˜ˆì(€¥˜¡™½ÉUÍ•ÉY…É¥…¹Ð¤€ ‰ÕÍ•ÈµÙ…É¥…¹ÐµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€‹²ƒ¶w¶Vpƒ®ÎÓ²w
ß²b²V÷
ßªâÃ®šƒªÖ³²Ç²v`ƒ²b#²
Àƒ¶fW²vàƒ²’Dƒ
ÜƒªâÃ²†Ðƒ²zC®Ž0ƒ²jÃ²€ƒ²z³²
³²j§Š˜ˆì(€±…ÍÑM•…Í½¹¥…¹½ÍÑ¥I••¥ÁÐõ¹Õ±°ì(€Í¡½Ý5•¹ÕAÉ•Í•¹Ñ…Ñ¥½¹½Ù•É…”¡¹Õ±°°‹².s²š0ƒªÎ²
Àƒ¶fcªÊôƒ¶fW²vàƒ¶nƒ¶Fs².pƒ²zC®Ž3®–ðƒ¶fW²vã¶V§®.#®.ˆ¤ì(€‘¥ÍÁ±…åM•…Í½¹	Õ¥±‘I•½Ù•Éä¡¹Õ±°¤ì(€€ ‰Í•…Í½¸µ‘¥…¹½ÍÑ¥Œµ½Áäµ‰Ñ¸ˆ¤¹‘¥Í…‰±•õÑÉÕ”ì(€€ ‰Í•…Í½¸µ‰Õ¥±µÁ•¹‘¥¹œˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€€ ‰Í•…Í½¸µ‰Õ¥±µÍÕµµ…Éäˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÊ²štƒ²ž¶Z$ƒ²’Dƒ
ÜƒªÊÃªÎðƒ®¾ã¶fW²‚T€¡Idƒ²V®.`¤ˆì(€‘¥ÍÁ±…åM•…Í½¹¹Ù¥É½¹µ•¹ÑÑÑ•µÁÐ ‰Á•¹‘¥¹œˆ±™½ÉUÍ•ÉY…É¥…¹Ðü(€€€€‹²ƒ¶tƒªÖ³²Äƒ¶fW²vàƒ²’Dˆè‹².s²š0ƒ¶fcªÊôƒ¶fW²vàƒ²’Dˆ°(€€€…µ•}‰Õ¥±±Ñ…É•Ñ}¥±•Ù•°¤ì(€É•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”õÍ•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉä¤ì(€ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹ÑÉ…­	Õ¥±ü¸ ¤ì(€€€½¹ÍÐÉ•Á½ÉÐõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½•¹Ù¥É½¹µ•¹Ð½Í•…Í½¸µ‰Õ¥±ˆ°(€€€€€íµ•Ñ¡½è‰A=MPˆ±ÁÉ½É•ÍÍ%éÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹ÁÉ½É•ÍÍ%±Á…å±½…éí…µ•}‰Õ¥±±Ñ…É•Ñ}¥±•Ù•°±É•™•É•¹•}}ÑÉ…¬°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€¹…Ñ¥Ù•}}‰¥¹…Éä°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€½¹ÍÕµ…‰±•}¹…Ñ¥Ù•}‰¥¹…Éä°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€…ÕÑ½}¥¹¥Ñ¥…±}½É•}‰Õ¥±±…ÕÑ½}¥¹¥Ñ¥…±}½É•}Í¥µ}‰¥¹…Éä°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€ÁÉ•™•É}¥¹ÍÑ…±±•‘}Ù…É¥…¹Ðé™½ÉUÍ•ÉY…É¥…¹Ð˜™Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥„ôõ¹Õ±°°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€…ÕÑ½}¹…Ñ¥Ù•}}É•ÅÕ•ÍÑ•±…ÕÑ½}¹…Ñ¥Ù•}=}É•ÅÕ•ÍÑ•°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€…ÕÑ½}Í•±•Ñ}½‰Í•ÉÙ•‘}}¹½}½¥°°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€Í•±•Ñ•‘}™±…Í­}¥Ñ•µ}¥°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€Í•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€•á¥ÍÑ¥¹}ÍÁ•¥…±}•µ}¥±Í½ÕÉ•}Ñ…É•Ñ}Í½­•Ñ}½Õ¹Ð°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€¸¸¸¡Í½­•Ñ}ÁÉ½™¥±•}ÍÁ•ŒýíÍ½­•Ñ}ÁÉ½™¥±•}ÍÁ•ôéíô¤°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€É•™É•Í¡}É•…Í½¸°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€¸¸¸¡…ÕÑ½5åÑ¡Q…É•ÑM½ÕÉ•	Õ¥±ýì(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€…ÕÑ½}µåÑ¡}Ñ…É•Ñ}Í½ÕÉ•}‰Õ¥±é…ÕÑ½5åÑ¡Q…É•ÑM½ÕÉ•	Õ¥±°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€…ÕÑ½}µåÑ¡}Ñ…É•Ñ}Í½ÕÉ•}Í¡„ÈÔØé…ÕÑ½5åÑ¡Q…É•ÑM½ÕÉ•M¡„ÈÔØ(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€ôéíô¤°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€¸¸¸¡½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±ýí½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±‘ôéíô¤°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€Í¥µ}É•Ù¥Í¥½¹}¡¥¹ÐéÉ•Ù¥Í¥½¹ññ¹Õ±±õô¤ì(€€€ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹±½…±A¡…Í” ‰=99Q}=AQ%=9Lˆ¤ì(€€€±…ÍÑM•…Í½¹¥…¹½ÍÑ¥I••¥ÁÐõ½µÁ…ÑM•…Í½¹	Õ¥±‘I••¥ÁÐ¡É•Á½ÉÐ±™½ÉUÍ•ÉY…É¥…¹Ð¤ì(€€€€ ‰Í•…Í½¸µ‘¥…¹½ÍÑ¥Œµ½Áäµ‰Ñ¸ˆ¤¹‘¥Í…‰±•õ™…±Í”ì(€€€½¹ÍÐÉ•©•ÑMÑ…±•	Õ¥±‘I•ÍÁ½¹Í”õÍÑ…”ôùì(€€€€€½¹ÍÐ‰•™½É”õ¹•Ü5…À¡)M=8¹Á…ÉÍ”¡É•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”¤¤ì(€€€€€½¹ÍÐ¡…¹•‘}™¥•±‘Ìõ)M=8¹Á…ÉÍ”¡Í•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉä¤¤(€€€€€€€€¹™¥±Ñ•È ¡m­•ä±Ù…±Õ•t¤ôù‰•™½É”¹•Ð¡­•ä¤„ôõÙ…±Õ”¤¹µ…À ¡m­•åt¤ôù­•ä¤ì(€€€€€€¼¼¥•±¹…µ•Ì½¹±ä°¹•Ù•ÈÉ…ÜÙ…±Õ•Ì½Á…Ñ¡Ì½­•åÌ¸M•ÉÙ•ÈIdÉ•µ…¥¹Ì(€€€€€€¼¼¡¥ÍÑ½É¥…°É••¥ÁÐ•Ù¥‘•¹”°¹½Ð…ÕÑ¡½É¥Ñä™½ÈÑ¡”¡…¹•É•ÅÕ•ÍÐ¸(€€€€€±…ÍÑM•…Í½¹¥…¹½ÍÑ¥I••¥ÁÐõ)M=8¹ÍÑÉ¥¹¥™ä¡ì¸¸¹)M=8¹Á…ÉÍ”¡±…ÍÑM•…Í½¹¥…¹½ÍÑ¥I••¥ÁÐ¤°(€€€€€€€±¥•¹Ñ}½¹¹•Ñ¥½¸éí½ÕÑ½µ”è‰MQ1}M=A}I)Qˆ±ÍÑ…”±¡…¹•‘}™¥•±‘Íõô±¹Õ±°°È¤ì(€€€€€ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹ÍÑ…±” ¤ì(€€€€€€¼¼Q¡”½É¥¥¹…°ØÈÄØ	Õ¥±µ…ä¡…Ù”ÍÕ••‘•™½ÈÑ¡”½±Í•±•Ñ¥½¸¸(€€€€€€¼¼-••À¥ÑÌ‘¥…¹½ÍÑ¥ŒÉ••¥ÁÐ°‰ÕÐ¹•Ù•È‰¥¹¥ÑÌ)<½P½ÈØÈÄÈM!(€€€€€€¼¼…™Ñ•È•¥Ñ¡•ÈÑ¡”¥¹¥Ñ¥…°A=MP½ÈÑ¡”ÍÕ‰Í•ÅÕ•¹Ð•…ÈP½µÁ±•Ñ•Ì¸(€€€€€ÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”õ¹Õ±°ì(€€€€€ÍÑ…Ñ”¹™±…Í­AÉ•Á…É…Ñ¥½¹	Õ¥±‘É½µQ¡¥ÍA…”õ¹Õ±°ì(€€€€€¥¹ÍÑ…±±M•…Í½¹•…É!¥¹ÑÌ¡¹Õ±°±íÁÉ•Í•ÉÙ•M•±•Ñ¥½¸éÑÉÕ•ô¤ì(€€€€€É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡¹Õ±°¤ì(€€€€€ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€€€€€‘¥ÍÁ±…åM•…Í½¹	Õ¥±‘I•½Ù•Éä¡¹Õ±°¤ì(€€€€€‘¥ÍÁ±…åM•…Í½¹¹Ù¥É½¹µ•¹ÑÑÑ•µÁÐ ‰Á•¹‘¥¹œˆ°(€€€€€€€€‹²ƒ¶w¶VpƒªÖ³²Ç²vÐƒ®ÎªÊ÷®B ƒ
Üƒ®.“².pƒ¶fW²vàƒ¶V²jPˆ°(€€€€€€€…µ•}‰Õ¥±±Ñ…É•Ñ}¥±•Ù•°°‹®ÎªÊôƒ²‚ƒ¶fcªÊ÷²vƒ¶b²z°ƒ²†ÃªÆÓ²v`ƒ²f®Ž3®†pƒ²vã²‚W¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€€ ‰Í•…Í½¸µ‰Õ¥±µÍÕµµ…Éäˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹²jS²Ê´ƒ²’Dƒ².s²š3
ß®‚#®Ê£
ß®ÎÓ²w
ß²b²V÷
ßªâÃ®šƒ®bC®*PM¥µƒ²“²‚W²vÐƒ®ÎªÊ÷®Bc²^#²*×®.#®.¸€ˆ¬(€€€€€€€€‹²vÓ²‚ƒ²†ÃªÆÓ²v`ƒªÖ³²ÚTƒ²vG®.×²v ƒ²ž®. ƒ²b²"c²šw²ró®†s®ž0ƒ®ÎÓ²†Ó¶Vc®¦Àƒ¶b²z°ƒªÖ³²Ç²v`ƒ²’®æƒ²f®Ž3®†pƒ²vã²‚W¶Vc²ž ƒ²V+²*×®.#®.¸ˆì(€€€€€€ ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹®ÎªÊôƒ²‚ƒ²†ÃªÆÓ²v`ƒ¶fcªÊôƒªÖ³²ÚTƒ²vG®.Ôƒ²"c².€ƒ
Üƒ¶b²z°ƒ²ƒ¶tƒªÖ³²Ç²v ƒ®.“².pƒªÊ²šw¶VÓ²Vðƒ¶V§®.#®.¸ˆì(€€€€€¥˜¡™½ÉUÍ•ÉY…É¥…¹Ð¤ ‰ÕÍ•ÈµÙ…É¥…¹ÐµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹²jS²Ê´ƒ®>²’Dƒ²ƒ¶tƒªÖ³²Ç²vÐƒ®ÎªÊ÷®Bc²ZÐƒªâÃ²†ÐS
ß²“²æ`M!®–ðƒ²‚²j§¶Vc²ž ƒ²V+²Vc²*×®.#®.¸ˆì(€€€€€Í•Ñ9½Ñ¥” ‹¶fcªÊôƒ²^ÃªÊÀƒ®ÎÓ®–`ƒ
Üƒ²jS²Ê´ƒ²’Dƒ®ÎªÊ÷®Bpƒ²†ÃªÆÓ²vƒ¶fW²vã¶VÓ²Vðƒ¶V§®.#®.¸ƒ²ž®. ƒ²b²"c²šw²^@ƒ®ÎªÊôƒ¶V·®ª§²vƒªâÃ®†w¶Z#²*×®.#®.¸ˆ±ÑÉÕ”¤ì(€€€ôì(€€€¥˜¡Í•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉä¤„ôõÉ•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”¤ì(€€€€€É•©•ÑMÑ…±•	Õ¥±‘I•ÍÁ½¹Í” ‰MM=9}A=MPˆ¤ì(€€€€€É•ÑÕÉ¸¹Õ±°ì(€€€ô(€€€ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹…•ÁÑI•Á½ÉÐ¡É•Á½ÉÐ¤ì(€€€Í¡½ÝM•…Í½¹¹Ù¥É½¹µ•¹Ñ	Õ¥±¡É•Á½ÉÐ±™½ÉUÍ•ÉY…É¥…¹Ð¤ì(€€€É•µ•µ‰•ÉY•É¥™¥•‘M•…Í½¹	Õ¥±‘½ÉIÕ¸¡É•Á½ÉÐ¤ì(€€€€¼¼±¥Ù”µ‰Õ¥±Í½ÕÉ”É•ÍÁ½¹Í”µ…ä•áÁ½Í”¹…µ•Ì‰•™½É”¥¹ÍÑ…±±…Ñ¥½¸¸(€€€€¼¼Q¡¥ÌÍ•Á…É…Ñ”‘¥ÍÁ±…äÍ½Á”½¹™•ÉÌ9<Id½•…È½ÉÕ¸…ÕÑ¡½É¥Ñä¸(€€€½¹ÍÐÁÉ•Á…É…Ñ¥½¹M½Á”õÉ•Á½ÉÐü¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á”ì(€€€ÍÑ…Ñ”¹™±…Í­AÉ•Á…É…Ñ¥½¹	Õ¥±‘É½µQ¡¥ÍA…”ô(€€€€€ÁÉ•Á…É…Ñ¥½¹M½Á”ü¹…Ñ¥Ù•}Í•…Í½¹}É•Ù•É¥™¥•‘}¥¹}Ñ¡¥Í}±½½­ÕÀôôõÑÉÕ”˜˜(€€€€€€½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡ÁÉ•Á…É…Ñ¥½¹M½Á”¹…µ•}‰Õ¥±‘ñðˆˆ¤ü(€€€€€ÁÉ•Á…É…Ñ¥½¹M½Á”¹…µ•}‰Õ¥±é¹Õ±°ì(€€€€¼¼I•™É•Í ÕÍ•È•ÅÕ¥Áµ•¹Ð½ÁÑ¥½¹Ì™É½´Ñ¡”•á…Ð¥¹ÍÑ…±±•ØÈÄÈ½ØÈÄÌ(€€€€¼¼…¹‘¥‘…Ñ”Í½ÕÉ”°¹•Ù•ÈÁÉ½µ½Ñ”Ñ¡¥ÌÉÕ¹Ñ¥µ”ÌÁ…­…•½±‘•È‰Õ¥±¸(€€€½¹ÍÐ¥¹ÍÑ…±±•‘M½Á”õÉ•Á½ÉÐ¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á•ññíôì(€€€€¼¼UÍ”½¹”•á…ÐØÈÄÈ¥‘•¹Ñ¥Ñä™½È•ÅÕ¥Áµ•¹Ð9¥¹ÍÑ…±±•ÉÕ¹•™½É•Ì¸(€€€€¼¼¸Õ¹Í½Á•ØÄäØ…Ñ…±½Õ”…¸É•™±•Ð…¸½±‘•ÈÁ…­…•Í•…Í½¸¸(€€€½¹ÍÐ¥¹ÍÑ…±±•‘M¡„õÉ•Á½ÉÐ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØñð(€€€€€É•Á½ÉÐ¹Í½ÕÉ•}½µÁ¥±…Ñ¥½¸ü¹Ù•É¥™¥•‘}•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±°ü¹µ…¹¥™•ÍÑ}Í¡„ÈÔØñð(€€€€€É•Á½ÉÐ¹é•É½}¡¥ÍÑ½Éå}‰Õ¥±ü¹Ù•ÉÍ¥½¹•‘}•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ü¹µ…¹¥™•ÍÑ}Í¡„ÈÔØì(€€€½¹ÍÐ¥¹ÍÑ…±±•‘	Õ¥±õ¥¹ÍÑ…±±•‘M½Á”¹…µ•}‰Õ¥±ì(€€€½¹ÍÐ¥¹ÍÑ…±±•‘1•Ù•°õ¥¹ÍÑ…±±•‘M½Á”¹Ñ…É•Ñ}¥±•Ù•°ì(€€€¥˜¡¥¹ÍÑ…±±•‘M½Á”¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”€˜˜(€€€€€€¥¹ÍÑ…±±•‘M½Á”¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ôôõÑÉÕ”¤ì(€€€€€½¹ÍÐÍ¡„õ¥¹ÍÑ…±±•‘M¡„±‰Õ¥±õ¥¹ÍÑ…±±•‘	Õ¥±±±•Ù•°õ¥¹ÍÑ…±±•‘1•Ù•°ì(€€€€€ÑÉåì(€€€€€€€¥˜¡ÑåÁ•½˜Í¡„„ôô‰ÍÑÉ¥¹œ‰ñð„½ym„µ˜À´åuìØÑô¼¹Ñ•ÍÐ¡Í¡„¤ñð(€€€€€€€€€€ÑåÁ•½˜‰Õ¥±„ôô‰ÍÑÉ¥¹œ‰ñð„½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡‰Õ¥±¤ñð(€€€€€€€€€€€…9Õµ‰•È¹¥Í%¹Ñ••È¡±•Ù•°¥ññ±•Ù•°ðÅññ±•Ù•°øÄÀÀÀ¤(€€€€€€€€€Ñ¡É½ÜÉÉ½È ‰MM=9}I}%9MQ11}M=UI}%}5%MM%9ˆ¤ì(€€€€€€€½¹ÍÐ•…Èõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•…Í½¸µ•…Èý…µ•}‰Õ¥±ôˆ¬(€€€€€€€€€•¹½‘•UI%½µÁ½¹•¹Ð¡‰Õ¥±¤¬ˆ™Ñ…É•Ñ}¥±•Ù•°ôˆ­±•Ù•°¬(€€€€€€€€€€ˆ™¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôˆ­Í¡„¤ì(€€€€€€€¥˜¡Í•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉä¤„ôõÉ•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”¤ì(€€€€€€€€€É•©•ÑMÑ…±•	Õ¥±‘I•ÍÁ½¹Í” ‰I}Pˆ¤ì(€€€€€€€€€É•ÑÕÉ¸¹Õ±°ì(€€€€€€€ô(€€€€€€€¥˜¡•…È¹ÍÑ…ÑÕÌ„ôô‰UII9Q}MM=9}9%Q}M1Q%=9}=91dˆñð(€€€€€€€€€€•…È¹Í½ÕÉ•}Í½Á”„ôô‰YI%%}%9MQ11}XÈÄÉ}M=UI}XÈÄÍ}9%QLˆñð(€€€€€€€€€€•…È¹Í•…Í½¹}‰Õ¥±„ôõ‰Õ¥±‘ññ•…È¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ„ôõÍ¡„¤(€€€€€€€€€Ñ¡É½ÜÉÉ½È ‰MM=9}I}%9MQ11}M=UI}U9Y%1	1ˆ¤ì(€€€€€½¹ÍÐÁÉ¥½ÉQÉ¥¹­•ÑÌõm™¥•± ‰ÑÉ¥¹­•ÐÄˆ¤±™¥•± ‰ÑÉ¥¹­•ÐÈˆ¥tì(€€€€€½¹ÍÐÁÉ¥½ÉMÁ•¥…°õÉÉ…ä¹™É½´  ‰ÍÁ•¥…°µÉ½ÝÌˆ¤¹ÅÕ•ÉåM•±•Ñ½É±° ˆ¹•…ÈµÉ½Üˆ¤¤(€€€€€€€€¹µ…À¡É½Üôùì(€€€€€€€€€½¹ÍÐÉ•…õ¹…µ”ôùÉ½Ü¹ÅÕ•ÉåM•±•Ñ½È m‘…Ñ„µ™¥•±ôˆœ­¹…µ”¬œ‰tœ¤ü¹Ù…±Õ•ñðˆˆì(€€€€€€€€€É•ÑÕÉ¸íÍ±½ÐéÉ•… ‰Í±½Ðˆ¤±¥Ñ•µ}¥é9Õµ‰•È¡É•… ‰¥Ñ•µ}¥ˆ¤¤°(€€€€€€€€€€€€€€¸¸¸¡É•… ‰¥±•Ù•°ˆ¤ýí¥±•Ù•°é9Õµ‰•È¡É•… ‰¥±•Ù•°ˆ¤¥ôéíô¤°(€€€€€€€€€€€½ÁÑ¥½¹}Í½ÕÉ•}‰Õ¥±éÉ½Ü¹‘…Ñ…Í•Ðü¹½ÁÑ¥½¹M½ÕÉ•	Õ¥±üýÍÑ…Ñ”¹Í•…Í½¹•…Èü¹Í•…Í½¹}‰Õ¥±üüˆˆ°(€€€€€€€€€€€½ÁÑ¥½¹}Í½ÕÉ•}±•Ù•°éÉ½Ü¹‘…Ñ…Í•Ðü¹½ÁÑ¥½¹M½ÕÉ•1•Ù•°üýMÑÉ¥¹œ¡É•… ‰¥±•Ù•°ˆ¥ññÍÑ…Ñ”¹Í•…Í½¹•…ÉQ…É•Ñ%±•Ù•±ññ™¥•± ‰¥±•Ù•°ˆ¤¤°(€€€€€€€€€€€½ÁÑ¥½¹Ìéí‰½¹ÕÍ}¥éÉ•… ‰‰½¹ÕÍ}¥ˆ¤°(€€€€€€€€€€€€€€€€€€€€É•‘¥É•Ñ•‘}‰…Í•}ÍÑ…ÑÌéÉ•… ‰É•‘¥É•Ñ•‘}‰…Í•}ÍÑ…ÑÌˆ¥õôì(€€€€€€€ô¤¹™¥±Ñ•È¡àôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡à¹¥Ñ•µ}¥¤˜™à¹¥Ñ•µ}¥øÀ¤ì(€€€€€€€¥¹ÍÑ…±±M•…Í½¹•…É!¥¹ÑÌ¡•…È±í‘•™•É5•‘¥„è…½ÁÑ¥µ¥é•É¹ÑÉåô¤ì(€€€€€€€ÍÑ…Ñ”¹Í•…Í½¹•…ÉQ…É•Ñ%±•Ù•°õ±•Ù•°ì(€€€€€€€Í•ÑQÉ¥¹­•ÑM•±•Ñ¥½¸ ‰ÑÉ¥¹­•ÐÄˆ±ÁÉ¥½ÉQÉ¥¹­•ÑÍlÁt±ÑÉÕ”¤ì(€€€€€€€Í•ÑQÉ¥¹­•ÑM•±•Ñ¥½¸ ‰ÑÉ¥¹­•ÐÈˆ±ÁÉ¥½ÉQÉ¥¹­•ÑÍlÅt±ÑÉÕ”¤ì(€€€€€€€€¼¼AÉ•Í•ÉÙ”•Ù•Éä•áÁ±¥¥Ð¡½¥”°•Ù•¸Ý¡•¸Ñ¡”¹•Ü…Ñ…±½Õ”¡…Ì(€€€€€€€€¼¼¹¼…ÁÁÉ½Ù•µ…Ñ¡¥¹œ%½Í±½Ð¸™¥±±•…ÉI½ÝÌµ…É­Ì¡¥ÍÑ½É¥Œ¡½¥•Ìì(€€€€€€€€¼¼Í•±•Ñ•‘•…ÈÉ•©•ÑÌÑ¡•´¥¹ÍÑ•…½˜ÅÕ¥•Ñ±ä½µ¥ÑÑ¥¹œÑ¡•¥È•™™•Ð¸(€€€€€€€™¥±±•…ÉI½ÝÌ ‰ÍÁ•¥…°µÉ½ÝÌˆ±ÁÉ¥½ÉMÁ•¥…°¤ì(€€€€€€€¥˜¡ÁÉ¥½ÉMÁ•¥…°¹±•¹Ñ ñð(€€€€€€€€€€€¡ÁÉ¥½ÉQÉ¥¹­•ÑÍlÁt˜˜…™¥•± ‰ÑÉ¥¹­•ÐÄˆ¤¤ñð(€€€€€€€€€€€¡ÁÉ¥½ÉQÉ¥¹­•ÑÍlÅt˜˜…™¥•± ‰ÑÉ¥¹­•ÐÈˆ¤¤¤(€€€€€€€€€ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€€€€€€€¥˜¡¥¹ÍÑ…±±•‘M½Á”¹É•ÕÍ•‘}Ù•É¥™¥•‘}¥¹ÍÑ…±±•‘}Í•…Í½¸ôôõÑÉÕ”€˜˜(€€€€€€€€€€¥¹ÍÑ…±±•‘M½Á”¹Í•±•Ñ•‘}ÁÉ½™¥±•}É•ÕÍ•‘}Ý¥Ñ¡½ÕÑ}½ÁÑ¥½¹…±}É•™É•Í „ôõÑÉÕ”€˜˜(€€€€€€€€€€ÑåÁ•½˜É•™É•Í¡á¥ÍÑ¥¹M•…Í½¹QÉ¥¹­•ÑÌôôô‰™Õ¹Ñ¥½¸ˆ¤(€€€€€€€€€¥˜¡½ÁÑ¥µ¥é•É¹ÑÉä¥Ù½¥É•™É•Í¡á¥ÍÑ¥¹M•…Í½¹QÉ¥¹­•ÑÌ¡•…È±±•Ù•°°…É•Á½ÉÐ¹½ÁÑ¥½¹…±}•µ‰•±±¥Í¡µ•¹Ñ}É•™É•Í ¤ì(€€€€€€€€€•±Í”…Ý…¥ÐÉ•™É•Í¡á¥ÍÑ¥¹M•…Í½¹QÉ¥¹­•ÑÌ¡•…È±±•Ù•°°…É•Á½ÉÐ¹½ÁÑ¥½¹…±}•µ‰•±±¥Í¡µ•¹Ñ}É•™É•Í ±™…±Í”±ÑÉÕ”¤ì(€€€€€õ…Ñ ¡•ÉÉ½È¥ì(€€€€€€€¥¹ÍÑ…±±M•…Í½¹•…É!¥¹ÑÌ¡¹Õ±°±íÁÉ•Í•ÉÙ•M•±•Ñ¥½¸éÑÉÕ•ô¤ì(€€€€€€€€ ‰Í•…Í½¸µ•…Èµ¹½Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€€€‹ªÊ²štƒ²“²æc²v`ƒ²z—².ƒªÖ³
ß¶*ç²"c²z—®æƒ¶n®ÎÐƒ²^ÃªÊÃ²vÐƒ®ÎÓ®–c®Bc²^#²*×®.#®.¸€ˆ¬(€€€€€€€€€€‹®.“®–àƒ².s²š0ƒ¶2£¶
“²ž ƒ®ª§®†w²vƒ®2².€ƒ²
³²j§¶Vc²ž ƒ²V+²*×®.#®.¸ˆì(€€€€€ô(€€€õ•±Í•ì(€€€€€¥¹ÍÑ…±±M•…Í½¹•…É!¥¹ÑÌ¡¹Õ±°±íÁÉ•Í•ÉÙ•M•±•Ñ¥½¸éÑÉÕ•ô¤ì(€€€ô(€€€¥˜¡™½ÉUÍ•ÉY…É¥…¹Ð¤€ ‰ÕÍ•ÈµÙ…É¥…¹ÐµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô (€€€€€É•Á½ÉÐ¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á”ü¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”ü(€€€€€€€€‹²ƒ¶tƒªÖ³²Ç²v`(½½?²f ½½PƒªÊ²štƒ²“²æ`ƒ²f®Ž0ƒ
Üƒ²Ös²‚¶fPƒ®.£ªÎ²^C²s®>ƒªÂg²v ƒªÖ³²Ç
ÝM!®–ðƒ²z³¶fW²vã¶V§®.#®.¸ˆè(€€€€€€€€‹²ƒ¶tƒªÖ³²ÄƒªÊ²štƒ®ÎÓ®–`ƒ
Üƒ².s²š0ƒ²nC®Îàƒ®bC®*Pƒ¶J#®ª§
ß®ÎÓ²w²v`ƒªÞóªÆÃªÂ ƒ®Ú²†Ç¶V§®.#®.¸ƒ²vÓ²‚ƒ²b#²
Ã²vƒ®2².€ƒ²
³²j§¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€½¹ÍÐ±½…±¥é…Ñ¥½¸õÉ•Á½ÉÐ¹½™™¥¥…±}­½}±½…±¥é…Ñ¥½¸ì(€€€½¹ÍÐ±½…±¥é•ô ‰Í•…Í½¸µ±½…±”µÍÑ…ÑÕÌˆ¤ì(€€€¥˜¡±½…±¥é…Ñ¥½¸ü¹ÍÑ…ÑÕÌôôô‰YI%%}=%%1}95M}=5A1Qˆ¤ì(€€€€€±½…±¥é•¹Ñ•áÑ½¹Ñ•¹Ðô‹¶b²z°ƒªÊ²šw®Bpƒ²ƒ¶tƒ®ª§®†w²v`ƒ¶VsªÖ·²ZÐƒ®ª²æ´€ˆ¬(€€€€€€€±½…±¥é…Ñ¥½¸¹Ù•É¥™¥•‘}¹…µ•Ì¬‹²Šƒ¶fW²vàƒ²f®Ž0ƒ
ÜƒªâÃ²†Ðƒ²vÓ®šƒ²z³²
³²j¤€ˆ¬(€€€€€€€±½…±¥é…Ñ¥½¸¹•á¥ÍÑ¥¹}Í…µ•}‰Õ¥±‘}¹…µ•}É•½É‘Í}É•ÕÍ•¬‹²Šˆì(€€€õ•±Í”¥˜¡±½…±¥é…Ñ¥½¸¤ì(€€€€€±½…±¥é•¹Ñ•áÑ½¹Ñ•¹Ðô‹¶VsªÖ·²ZÐƒ²vÓ®šƒªÖ³²ÚTè€ˆ¬(€€€€€€€€¡±½…±¥é…Ñ¥½¸¹Ù•É¥™¥•‘}¹…µ•ÍñðÀ¤¬‹²Šƒ¶fW²vàƒ
Ü€ˆ¬(€€€€€€€€¡±½…±¥é…Ñ¥½¸¹Á•¹‘¥¹}¹…µ•ÍñðÀ¤¬‹²Šƒ¶fW²vàƒ®ÎÓ®–`ƒ
Ü€ˆ¬(€€€€€€€€‹®¾ã¶fW²‚Tƒ®ª²æ·²v ƒ²nC®Îàƒ²vÓ®š²vƒ¶Fs².s¶V§®.#®.¸ˆì(€€€ô(€€€€¼¼=™™¥¥…°¡…É…Ñ•È±…‰•±Ì…É”‘¥ÍÁ±…äµ½¹±ä…¹…±É•…‘ä½‰Í•ÉÙ•(€€€€¼¼™½ÈÑ¡¥Ì½µµ½¸Í•…Í½¸¸¼¹½ÐÉ•Á•…Ð„™Õ±°‘¥ÍÁ±…äÉ•™É•Í ½¸MÑ…ÉÐ¸(€€€¥˜¡É•Á½ÉÐ¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á”ü¹…µ•}‰Õ¥±€˜˜(€€€€€€€„¡™½ÉUÍ•ÉY…É¥…¹Ð˜™½ÁÑ¥µ¥é•É¹ÑÉä˜™Í•±•Ñ•‘M½Á•I•…‘ä¤¤ì(€€€€€ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹±½…±A¡…Í” ‰5}QI5Lˆ¤ì(€€€€€ÑÉäí…Ý…¥ÐÉ•™É•Í¡=™™¥¥…±…µ•Q•ÉµÌ¡É•Á½ÉÐ¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á”¹…µ•}‰Õ¥±¤íô(€€€€€…Ñ ¡•ÉÉ½È¥ì ‰Í•…Í½¸µÑ•ÉµÌµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹ªÎ×².tƒ¶VsªÖ·²ZÐƒªÊ3²zƒ²j§²ZÐƒ²†Ã¶j0ƒ²b“®–`ƒ
ÜƒªâÃ²†Ðƒ¶FsªâÀƒ²rƒ²ž ˆíô(€€€ô(€€€€¼¼¼¹½Ð½¹Ñ¥¹Õ”É•…‘¥¹œÑ¡”½±•¹Ù¥É½¹µ•¹Ð…™Ñ•È„±…Ñ”¥¹ÁÕÐ•‘¥Ð¸(€€€½¹ÍÐ‰Õ¥±‘MÑ¥±±ÕÉÉ•¹Ðô ¤ôùÍ•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉä¤ôôõÉ•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”ì(€€€¥˜ …‰Õ¥±‘MÑ¥±±ÕÉÉ•¹Ð ¤¥ì(€€€€€É•©•ÑMÑ…±•	Õ¥±‘I•ÍÁ½¹Í” ‰I}QI5Lˆ¤ì(€€€€€É•ÑÕÉ¸¹Õ±°ì(€€€ô(€€€€¼¼Q¡”M5Í•…±•ØÈÄÈM!ÕÍ•™½È•…È½Ý¹ÌÑ¡”,ÉÕ¹”É½ÍÑ•È¸(€€€€¼¼ØÈÄÌÍ½ÕÉ”µ½¹±ä•¹¡…¹Ð…¹‘¥‘…Ñ”…¹¹½Ð‰”…ÕÑ¼µ…ÁÁÉ½Ù•¸(€€€ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹±½…±A¡…Í” ‰=99Q}=AQ%=9Lˆ¤ì(€€€ÑÉåì(€€€€€¥˜¡¥¹ÍÑ…±±•‘M½Á”¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”€˜˜(€€€€€€€€¥¹ÍÑ…±±•‘M½Á”¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ôôõÑÉÕ”¤(€€€€€€€…Ý…¥ÐÉ•ÍÑ½É•%¹ÍÑ…±±•‘M•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡ì(€€€€€€€€€ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÐéÑÉÕ”°(€€€€€€€€€¥¹ÍÑ…±±•‘}Í•…Í½¹}…µ•}‰Õ¥±é¥¹ÍÑ…±±•‘	Õ¥±°(€€€€€€€€€¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØé¥¹ÍÑ…±±•‘M¡„°(€€€€€€€€€ÕÍ•ÈéíÑ…É•Ðéí¥±•Ù•°é¥¹ÍÑ…±±•‘1•Ù•±õô(€€€€€€€ô±‰Õ¥±‘MÑ¥±±ÕÉÉ•¹Ð¤ì(€€€€€•±Í”É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡¹Õ±°¤ì(€€€õ…Ñ ¡•ÉÉ½È¥ì(€€€€€É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡¹Õ±°¤ì(€€€€€€ ‰‘¬µÉÕ¹•™½É”µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹²“²æc®BpM¥µƒ®Ž°ƒ²nC®Îàƒ¶fW²vàƒ².“¶2 ƒ
Üƒ²ƒ¶tƒ²zƒªâ ˆì(€€€ô(€€€¥˜ …‰Õ¥±‘MÑ¥±±ÕÉÉ•¹Ð ¤¥ì(€€€€€É•©•ÑMÑ…±•	Õ¥±‘I•ÍÁ½¹Í” ‰=AQ%=9}Q1=ˆ¤ì(€€€€€É•ÑÕÉ¸¹Õ±°ì(€€€ô(€€€ÑÉåí…Ý…¥ÐÉ•™É•Í¡%¹ÍÑ…±±•‘=¥±1½…‘½ÕÑÌ¡ì(€€€€€ÍÑ¥±±5…Ñ¡•Ìé‰Õ¥±‘MÑ¥±±ÕÉÉ•¹Ð±ÁÉ•Í•ÉÙ•I•ÅÕ•ÍÑ%¹Ñ•¹Ðé™½ÉUÍ•ÉY…É¥…¹Ð°(€€€€€½¹AÉ½©•Ñ¥½¸é™½ÉUÍ•ÉY…É¥…¹Ðý¹Õ±°è ¤ôùì(€€€€€€€€¼¼½µµ½¸ÁÉ•Á…É…Ñ¥½¸‘¥¹½ÐÉ•ÅÕ•ÍÐ„Í•±•Ñ•½(½<Ù…É¥…¹Ð¸(€€€€€€€€¼¼á¥ÍÑ¥¹œ‘•™…Õ±ÐÍ•±•Ñ¥½¸µ…äÕÁ‘…Ñ”½¹±ä¥ÑÌ‘•É¥Ù•½¹ÑÉ½±Ì(€€€€€€€€¼¼¥¸Ñ¡¥ÌÍå¹¡É½¹½ÕÌÉ•¹‘•È°¹½ÐÑ¡”Ñ…É•Ð½ÈM¥µ¥‘•¹Ñ¥Ñä¸(€€€€€€€½¹ÍÐ…™Ñ•ÈõÍ•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉä¤ì(€€€€€€€½¹ÍÐÁÉ¥½Èõ¹•Ü5…À¡)M=8¹Á…ÉÍ”¡É•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”¤¤ì(€€€€€€€½¹ÍÐ‘•É¥Ù•õ¹•ÜM•Ð¡l‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ°‰Í•…Í½¸µÙ•É¥™¥•µ‰Õ‘•Ðˆ°(€€€€€€€€€€‰Í•…Í½¸µ½¥°µµ…¥¸µ¥ˆ°‰Í•…Í½¸µ½¥°µ½™˜µ¥ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µµ…¥¸µ¥ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µ½™˜µ¥ˆ°(€€€€€€€€€€‰½¥±}µ…¥¸ˆ°‰½¥±}½™˜ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µ•¹…‰±•ˆ°‰½¥±UÍ•%¹Ñ•¹Ð‰t¤ì(€€€€€€€¥˜¡)M=8¹Á…ÉÍ”¡…™Ñ•È¤¹•Ù•Éä ¡m­•ä±Ù…±Õ•t¤ôùÁÉ¥½È¹•Ð¡­•ä¤ôôõÙ…±Õ•ññ‘•É¥Ù•¹¡…Ì¡­•ä¤¤¤(€€€€€€€€€É•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”õ…™Ñ•Èì(€€€€€ô(€€€ô¤íô(€€€…Ñ ¡•ÉÉ½È¥ì ‰½ÁÑ¥µ¥é•Èµ½¥°µ±½…‘½ÕÐµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€‹ªÊ²štƒ²“²æ`ƒªâÃ®šƒ®ª§®†tƒ²†Ã¶j0ƒ².“¶2 ƒ
ÜƒªÎƒªâ$ƒ²z®‚”ƒ²rƒ²ž ˆíô(€€€¥˜ …‰Õ¥±‘MÑ¥±±ÕÉÉ•¹Ð ¤¥ì(€€€€€É•©•ÑMÑ…±•	Õ¥±‘I•ÍÁ½¹Í” ‰=9MU5	1}Q1=ˆ¤ì(€€€€€É•ÑÕÉ¸¹Õ±°ì(€€€ô(€€€¥˜ …½ÁÑ¥µ¥é•É¹ÑÉä˜™ÍÑ…Ñ”¹Í•…Í½¹•…È˜˜(€€€€€€¥¹ÍÑ…±±•‘M½Á”¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”˜™¥¹ÍÑ…±±•‘M½Á”¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ôôõÑÉÕ”¥ì(€€€€€ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹±½…±A¡…Í” ‰%MA1e}MMQLˆ¤ì(€€€€€½¹ÍÐ½Ù•É…”õ…Ý…¥ÐÉ•™É•Í¡=™™¥¥…±ÅÕ¥Áµ•¹Ñ%½¹Ì¡ÍÑ…Ñ”¹Í•…Í½¹•…È±í½µÁ±•Ñ•]½É­±¥ÍÐéÑÉÕ•ô¤ì(€€€€€¥˜ …‰Õ¥±‘MÑ¥±±ÕÉÉ•¹Ð ¤¥íÉ•©•ÑMÑ…±•	Õ¥±‘I•ÍÁ½¹Í” ‰%MA1e}MMQLˆ¤íÉ•ÑÕÉ¸¹Õ±°íô(€€€€€¥˜¡½Ù•É…”˜™±…ÍÑM•…Í½¹¥…¹½ÍÑ¥I••¥ÁÐ¥ì(€€€€€€€±…ÍÑM•…Í½¹¥…¹½ÍÑ¥I••¥ÁÐõ)M=8¹ÍÑÉ¥¹¥™ä¡ì¸¸¹)M=8¹Á…ÉÍ”¡±…ÍÑM•…Í½¹¥…¹½ÍÑ¥I••¥ÁÐ¤°(€€€€€€€€€ÁÉ•Í•¹Ñ…Ñ¥½¹}½Ù•É…”é½Ù•É…•ô±¹Õ±°°È¤ì(€€€€€ô(€€€ô(€€€¥˜¡¥¹ÍÑ…±±•‘M½Á”¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”˜™¥¹ÍÑ…±±•‘M½Á”¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ôôõÑÉÕ”¥ì(€€€€€…Ý…¥ÐÁÉ•Á…É•M•…Í½¹5½‘Õ±•5½‘•±Ì ¤ì(€€€€€¥˜ …‰Õ¥±‘MÑ¥±±ÕÉÉ•¹Ð ¤¥íÉ•©•ÑMÑ…±•	Õ¥±‘I•ÍÁ½¹Í” ‰=AQ%=91}%9AUQ}5=1Lˆ¤íÉ•ÑÕÉ¸¹Õ±°íô(€€€ô(€€€ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹™¥¹¥Í ¡É•Á½ÉÐ¤ì(€€€Í•Ñ9½Ñ¥”¡É•Á½ÉÐü¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á”ü¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”˜˜(€€€€€É•Á½ÉÐü¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á”ü¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ôôõÑÉÕ”ü(€€€€€€¡™½ÉUÍ•ÉY…É¥…¹Ðü‹²ƒ¶tƒªÖ³²Äƒ¶fW²vàƒ²f®Ž0ƒ
ÜƒªâÃ²†Ðƒ².s²š0ƒ¶fcªÊôƒ²jÃ²€ƒ²z³²
³²j¤ˆè(€€€€€€€€‹².s²š0ƒªÎ²
Àƒ¶fcªÊôƒªÊ²šw
ß²“²æ`ƒ²f®Ž0ƒ
Üƒ²
³²j§²zC²j¤ƒ¶Fs².pƒ²zC®Ž3²f ƒ²ƒ¶w²ž ƒªÊ²šw²v ƒ®Î®>ƒ²¶s®–ðƒ¶fW²vã¶Vc²ã²jP¸ˆ¤è(€€€€€€¡™½ÉUÍ•ÉY…É¥…¹Ðü‹²ƒ¶tƒªÖ³²Äƒ¶fW²vàƒ®ÎÓ®–`ƒ
ÜƒªÎ²
Ã²v ƒ².s²zG®Bc²ž ƒ²V+²Vc²*×®.#®.¸ˆè(€€€€€€€€‹².s²š0ƒ¶fcªÊôƒªÖ³²ÚTƒ®.£ªÎƒ²†Ã¶j0ƒ²f®Ž0ƒ
Üƒ¶fcªÊôƒ²’®æƒ®¾ã²f®Ž0ƒ
ÜƒªÂs®ÎALƒ²Ös²‚¶fS®*Pƒ².s²zG®Bc²ž ƒ²V+²Vc²*×®.#®.¸ˆ¤¤ì(€€€É•ÑÕÉ¸É•Á½ÉÐì(€õ…Ñ ¡•ÉÈ¥ì(€€€¥˜¡É•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”„ôõ¹Õ±°˜™Í•…Í½¹	Õ¥±‘%¹ÁÕÑM½Á”¡™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉä¤„ôõÉ•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”¤(€€€€€ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹ÍÑ…±” ¤ì(€€€•±Í”ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä¹™…¥° ¤ì(€€€€¼¼™…¥±•!QQ@É•ÍÁ½¹Í”ÍÕÁÁ±¥•Ì¹¼ÑÉÕÍÑ•Í½ÕÉ”½½Ý¹•ÈÉ•Á½ÉÐ¸(€€€½¹ÍÐÍ…™•ÉÉ½Èô½ymµiumµhÀ´å}uìÀ°ÄÄåô¼¹Ñ•ÍÐ¡•ÉÈ¹µ•ÍÍ…”¤ü(€€€€€•ÉÈ¹µ•ÍÍ…”è‰IEUMQ}II=I}9=Q}aA=IQˆì(€€€±…ÍÑM•…Í½¹¥…¹½ÍÑ¥I••¥ÁÐõ)M=8¹ÍÑÉ¥¹¥™ä¡ì(€€€€€Í¡•µ„è‰ØÌàÑ}ÕÍ•É}½Á¥•‘}Í•…Í½¹}‰Õ¥±‘}‘¥…¹½ÍÑ¥}ØÄˆ°(€€€€€•Ù¥‘•¹•}½¹±å}¹½}É•…‘å}…ÕÑ¡½É¥ÑäéÑÉÕ”°(€€€€€™½É}ÕÍ•É}Ù…É¥…¹Ðé™½ÉUÍ•ÉY…É¥…¹Ð°(€€€€€½ÕÑ½µ”è‰IEUMQ}%1}9=}M=UI}IA=IPˆ°(€€€€€…µ•}‰Õ¥±±Ñ…É•Ñ}¥±•Ù•°±•ÉÉ½É}½‘”éÍ…™•ÉÉ½È°(€€€€€½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±é•ÉÈ¹½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±‘ññ¹Õ±°°(€€€€€ÕÉÉ•¹Ñ}…µ•}‰Õ¥±é•ÉÈ¹ÕÉÉ•¹Ñ}…µ•}‰Õ¥±‘ññ¹Õ±°°(€€€€€•ÉÉ½É}­¥¹éÑåÁ•½˜•ÉÈ¹Í…™•-¥¹ôôô‰ÍÑÉ¥¹œˆý•ÉÈ¹Í…™•-¥¹é¹Õ±°°(€€€€€¡•¬éÑåÁ•½˜•ÉÈ¹Í…™•¡•¬ôôô‰ÍÑÉ¥¹œˆý•ÉÈ¹Í…™•¡•¬é¹Õ±°°(€€€€€‘¥™™•É•¹•}½‘•ÌéÉÉ…ä¹¥ÍÉÉ…ä¡•ÉÈ¹Í…™•¥™™•É•¹•½‘•Ì¤ý•ÉÈ¹Í…™•¥™™•É•¹•½‘•Ìémt°(€€€€€½µÁ¥±•É}Á¡…Í”é•ÉÈ¹Í…™•½µÁ¥±•ÉA¡…Í•ññ¹Õ±°°(€€€€€…ÕÍ•}½‘•Ìé•ÉÈ¹Í…™•½µÁ¥±•É…ÕÍ•Íññmt°(€€€€€™…¥±ÕÉ•}ÍÑ…”é•ÉÈ¹Í…™•MÑ…”ôôô‰MM=9}9Y%I=959Q}	U%1ˆü(€€€€€€€•ÉÈ¹Í…™•MÑ…”é¹Õ±°°(€€€€€Í•…Í½¹}É•ÅÕ•ÍÑ}½‰Í•ÉÙ…Ñ¥½¸é•ÉÈ¹Í•…Í½¹I•ÅÕ•ÍÑ=‰Í•ÉÙ…Ñ¥½¹ññ¹Õ±°°(€€€€€¡ÑÑÁ}ÍÑ…ÑÕÌé9Õµ‰•È¹¥Í%¹Ñ••È¡•ÉÈ¹¡ÑÑÁMÑ…ÑÕÌ¤ý•ÉÈ¹¡ÑÑÁMÑ…ÑÕÌé¹Õ±°°(€€€€€½µÁ¥±•É}µ¥ÍÍ¥¹œé¹Õ±°±½É•}¹Õµ•É¥}½Ý¹•É}ÁÉ•Í•¹Ðé¹Õ±°°(€€€€€•¹Ù¥É½¹µ•¹Ñ}É•…‘äé™…±Í”°(€€€€€¹½Ñ”è‰I•ÅÕ•ÍÐ™…¥±•‰•™½É”ÕÍ…‰±”Í½ÕÉ”•Ù¥‘•¹”ìµ¥ÍÍ¥¹œ¥Ì¹½Ðé•É¼¸ˆ(€€€ô±¹Õ±°°È¤ì(€€€€ ‰Í•…Í½¸µ‘¥…¹½ÍÑ¥Œµ½Áäµ‰Ñ¸ˆ¤¹‘¥Í…‰±•õ™…±Í”ì(€€€½¹ÍÐµÕ±Ñ¥Á±•%¹ÍÑ…±±•‘	Õ‘•ÑÌô(€€€€€•ÉÈ¹µ•ÍÍ…”ôôô‰XÈÄÙ}U9EU1%%}5U1Q%A1}%9MQ11})}YI%9QM}M1Q}aQ}M!ˆì(€€€½¹ÍÐ…ÑÕ…±±…Í­¡½¥”õµÕ±Ñ¥Á±•%¹ÍÑ…±±•‘	Õ‘•ÑÌ˜˜(€€€€€€ …•ÉÈ¹Í…™•¡•­ññ•ÉÈ¹Í…™•¡•¬ôôô‰%MQ%9Q}1M-}!=%Lˆ¤ì(€€€€ ‰Í•…Í½¸µ‰Õ¥±µÍÕµµ…Éäˆ¤¹Ñ•áÑ½¹Ñ•¹Ðõ…ÑÕ…±±…Í­¡½¥”ü(€€€€€€‹ªÂg²v ƒ².s²š3
ß²V²vÓ¶s®‚#®Ê£²^@ƒªÊ²šw®Bpƒ²b²Vô¿®ÎÓ²tƒ²b#²
Ã²vÐƒ²^³®~°ƒªÂpƒ²z#²ZÐƒ²z²vc®†pƒ²ƒ¶w¶Vc²ž ƒ²V+²Vc²*×®.#®.¸€ˆ¬(€€€€€€‹²
³²j§¶V€ƒ²b²V÷²vƒ²ƒ¶w¶Vc²ã²jP¸ƒ®>g²vðƒ²†ÃªÆÓ²v`ƒ²nC®Îàƒ²Ú§®>3²v ƒ®
Ó®Ú ƒ¶fW²vã²vÐƒ¶V²jS¶V§®.#®.¸ˆè(€€€€€µÕ±Ñ¥Á±•%¹ÍÑ…±±•‘	Õ‘•ÑÌü(€€€€€€‹¶b²z°ƒ¶fcªÊ÷²v`ƒ®
Ó®Ú ƒ².“¶Z$ƒªÞóªÆÃ®–ðƒ²zC®>g²ró®†pƒ¶fW²‚W¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ƒ²b²V÷²vÓ®
`ƒ²3²òO²vƒ®.“².pƒ²ƒ¶w¶V€ƒ¶V²jS®*Pƒ²^²*×®.#®.¸ƒªâÃ²†Ðƒ²zC®Ž3®–ðƒ®ÎÓ²†Ó¶Z#²*×®.#®.¸ˆè(€€€€€€‹²jS²Ê´ƒ²Â£®. ƒ®bC®*Pƒ²b“®–`ƒ
Üƒ².“¶Z$ƒ²f®Ž3ªÂ ƒ²V®.g®.#®.¸ƒ²b“®–`ƒ²öS®Ns®–ðƒ¶fW²vã¶Vc²ã²jP¸ˆì(€€€‘¥ÍÁ±…åM•…Í½¹¹Ù¥É½¹µ•¹ÑÑÑ•µÁÐ ‰•ÉÉ½Èˆ°‹².s²š0ƒ¶fcªÊôƒ²jS²Ê´ƒ².“¶2 ˆ°(€€€€€…µ•}‰Õ¥±±Ñ…É•Ñ}¥±•Ù•°±Í…™•ÉÉ½È¤ì(€€€€ ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€¡•ÉÈ¹µ•ÍÍ…”ôôô‰M%5}UII9Q}5}	U%1}5%M5Q ˆü‰M¥µ€ˆ¬¡•ÉÈ¹½‰Í•ÉÙ•‘}Í¥µ}‰Õ¥±‘ñð‹¶fW²vàƒ®Ú#ªÂ ˆ¤¬ˆ€¼ƒ¶b²z°ƒªÊ3²z€ˆ¬¡•ÉÈ¹ÕÉÉ•¹Ñ}…µ•}‰Õ¥±‘ñð‹¶fW²vàƒ®Ú#ªÂ ˆ¤¬ˆƒ
ÜM¥µƒ²zC®>dƒ¶fW®ÎÐƒ¶V²jPƒ
Ü€ˆèˆˆ¤¬(€€€€€€‹².s²š0ƒ¶fcªÊôƒ²jS²Ê´ƒ²Š®Ž0ƒ
Üƒ².“¶2 ƒ
Ü€ˆ­Í…™•ÉÉ½È¬(€€€€€€¡•ÉÈ¹Í…™•MÑ…”üˆƒ
Üƒ®.£ªÎèƒ².s²š0ƒ¶fcªÊôƒªÖ³²ÚTˆèˆˆ¤¬(€€€€€€¡•ÉÈ¹Í…™•-¥¹üˆƒ
Üƒ²rƒ¶bTè€ˆ­•ÉÈ¹Í…™•-¥¹èˆˆ¤¬(€€€€€€¡•ÉÈ¹Í…™•½µÁ¥±•ÉA¡…Í”üˆƒ
Üƒ²Ös²Ò ƒ¶fW²vàƒ®.£ªÎè€ˆ­•ÉÈ¹Í…™•½µÁ¥±•ÉA¡…Í”èˆˆ¤¬(€€€€€€¡•ÉÈ¹Í•…Í½¹I•ÅÕ•ÍÑ=‰Í•ÉÙ…Ñ¥½¸ü¹±…ÍÑ}Á¡…Í”ü(€€€€€€€€ˆƒ
Üƒ®ž#²ž®ž$ƒ®ÎÓªÎ€ƒ®.£ªÎè€ˆ­Í•…Í½¹	Õ¥±‘A¡…Í•1…‰•±Ì ¥m•ÉÈ¹Í•…Í½¹I•ÅÕ•ÍÑ=‰Í•ÉÙ…Ñ¥½¸¹±…ÍÑ}Á¡…Í•tèˆˆ¤¬(€€€€€€¡•ÉÈ¹Í…™•½µÁ¥±•É…ÕÍ•Ìü¹±•¹Ñ üˆƒ
Üƒ²nC²vàè€ˆ­•ÉÈ¹Í…™•½µÁ¥±•É…ÕÍ•Ì¹©½¥¸ ˆƒŠH€ˆ¤èˆˆ¤¬(€€€€€€ˆƒ
Üƒ²ž®. ƒ²b²"c²štƒ®Î×²
°ƒªÂ®*”ˆì(€€€¥˜¡™½ÉUÍ•ÉY…É¥…¹Ð¤ ‰ÕÍ•ÈµÙ…É¥…¹ÐµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€‹²ƒ¶tƒ¶fcªÊôƒªÊ²šw²vÐƒ².“¶2£¶Z#²*×®.#®.¸ƒ²’®æƒ²f®Ž3ªÂ ƒ²V®.g®.#®.¸€ˆ¬(€€€€€€‹Šc²ž®. ƒ²b²"c²štƒ®Î×²
³Šg²^C²pƒ².“¶2 ƒ²öS®Ns
ß²V#²‚¶Vpƒ²b“®–`ƒ²rƒ¶bW²vƒ¶fW²vã¶Vc²ã²jP¸ˆì(€€€€ ‰Í•…Í½¸µ‰Õ¥±µÁ•¹‘¥¹œˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€€€‘¥ÍÁ±…åM•…Í½¹	Õ¥±‘I•½Ù•Éä¡…ÑÕ…±±…Í­¡½¥”ýì(€€€€€­¥¹è‰Í•±•Ñ¥½¸ˆ°(€€€€€Ñ¥Ñ±”è‹².s²š0ƒ¶fcªÊ÷²vƒ²zC®>g²ró®†pƒ²^ÃªÊÃ¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ˆ°(€€€€€‘•Ñ…¥°è‹ªâÃ²†Ðƒ²zC®Ž3®–ðƒ®ÎÓ²†Ó¶VcªÎ€°ƒ²‚W¶fW¶Vpƒ²b²V÷
ß®ÎÓ²w
ßªâÃ®šƒ²†ÃªÆÓ²vƒªÖ³®Ú¶VÓ²Vðƒ¶V§®.#®.¸€ˆ¬(€€€€€€€€‹¶Vc®
c®–ðƒ²z²vc®†pƒ²ƒ¶w¶VcªÆÃ®
`½(½½?®–ðƒ²z³²â‡²‚W¶Vc²ž ƒ²V+²*×®.#®.¸ˆ°(€€€€€…Ñ¥½¸è‰½ÁÑ¥µ¥é•Èˆ±‰ÕÑÑ½¸è‹²b²Vôƒ²ƒ¶tƒ¶fS®¦Ðƒ²^ÓªâÀˆ(€€€ôéÍ•…Í½¹	Õ¥±‘…¥±ÕÉ•I•½Ù•Éä¡•ÉÈ¤¤ì(€€€¥˜¡…ÑÕ…±±…Í­¡½¥”€˜˜É•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”„ôõ¹Õ±°€˜˜(€€€€€€…Ý…¥ÐÉ•½Ù•ÉY•É¥™¥•‘©M•±•Ñ¥½¸ (€€€€€€€€•ÉÈ±Ñ…É•Ñ}¥±•Ù•°±É•ÅÕ•ÍÑ•‘%¹ÁÕÑM½Á”±™½ÉUÍ•ÉY…É¥…¹Ð±½ÁÑ¥µ¥é•É¹ÑÉä¤¥ì(€€€€€‘¥ÍÁ±…åM•…Í½¹¹Ù¥É½¹µ•¹ÑÑÑ•µÁÐ ‰Á•¹‘¥¹œˆ°‹².s²š0ƒ¶fcªÊôƒ¶fW²vàƒ¶V²jPˆ°(€€€€€€€™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”°(€€€€€€€Ñ…É•Ñ}¥±•Ù•°°‹²b²Vôƒ²†ÃªÆÐƒ®bC®*Pƒ®
Ó®Ú ƒ²nC®Îàƒ²‚W¶V§²Ç²vƒ¶fW²vã¶VÓ²Vðƒ¶V§®.#®.¸ˆ¤ì(€€€€€€ ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÊ3²zƒ®æ3®Npƒ¶fW²vàƒ²f®Ž0ƒ
Üƒ¶fcªÊôƒ¶fW²vàƒ¶V²jPƒ
Üƒ²z³²â‡²‚Tƒ²^²v0ˆì(€€€€€É•ÑÕÉ¸¹Õ±°ì(€€€ô(€€€Ñ¡É½Ü•ÉÈì(€ô™¥¹…±±äì(€€€ÍÑ½ÁM•…Í½¹Ñ¥Ù¥Ñä ¤ì(€ô)ô)™Õ¹Ñ¥½¸Í¡½Ý¹Ù¥É½¹µ•¹Ñ	Õ¥±¡‰Õ¥±±Í½Á”ô‰Á±…¸ˆ¤ì(€½¹ÍÐ¹½‘”ô ‰•¹Ù¥É½¹µ•¹Ðµ‰Õ¥±µÍÑ…ÑÕÌˆ¤ì(€¥˜ …¹½‘”¥É•ÑÕÉ¸ì(€¥˜ …‰Õ¥±¤ì(€€€¹½‘”¹Ñ•áÑ½¹Ñ•¹ÐõÍ½Á”ôôô‰•á•ÕÑ¥½¸ˆü(€€€€€€‹².“¶Z$ƒ²ã²`ƒªâÃ²’ ƒ
Üƒ¶fcªÊôƒ²’®æƒ²²àƒªâÃ®†tƒ®¾ã²‚sªÎÔƒ
Üƒ¶b²z°ƒ²“²æ`ƒ²¶s²f ƒ®ÎªÂpˆè(€€€€€€‹¶b²z°ƒªÎ¶j7²v`ƒ¶fcªÊôƒ²’®æƒ²²àƒªâÃ®†tƒ®¾ã²‚sªÎÔƒ
Üƒ²“²æ`ƒ²^³®Ú²f ƒ®ÎªÂpˆì(€€€É•ÑÕÉ¸ì(€ô(€½¹ÍÐ±…‰•±Ìõì(€€€€‰Idˆè‹²’®æƒ²f®Ž0ˆ°(€€€€‰Ie}]%Q!}1%5%QQ%=9Lˆè‹²‚s¶Vpƒ²
³¶V´ƒ¶>³¶V ƒ²’®æƒ²f®Ž0ˆ°(€€€€‰	1=-ˆè‹²Â£®. ˆ(€ôì(€½¹ÍÐ¡…¹”õ‰Õ¥±¹‘•Á•¹‘•¹å}¡…¹•ññíôì(€½¹ÍÐÉ•ÕÍ•õÉÉ…ä¹¥ÍÉÉ…ä¡¡…¹”¹É•ÕÍ•‘}½µÁ½¹•¹ÑÌ¤ý¡…¹”¹É•ÕÍ•‘}½µÁ½¹•¹ÑÌ¹±•¹Ñ èÀì(€½¹ÍÐÉ•‰Õ¥±ÐõÉÉ…ä¹¥ÍÉÉ…ä¡¡…¹”¹É•‰Õ¥±Ñ}½µÁ½¹•¹ÑÌ¤ý¡…¹”¹É•‰Õ¥±Ñ}½µÁ½¹•¹ÑÌ¹±•¹Ñ èÀì(€½¹ÍÐ¡…¹•õÉÉ…ä¹¥ÍÉÉ…ä¡¡…¹”¹¡…¹•‘}¥¹ÁÕÑÌ¤ý¡…¹”¹¡…¹•‘}¥¹ÁÕÑÌ¹±•¹Ñ èÀì(€½¹ÍÐ¡¥ÑÌõ9Õµ‰•È¡‰Õ¥±¹…¡•}É•ÕÍ”ü¹¥¹ÍÑ…±±•‘}ØÈÄÍ}…ÉÑ¥™…Ñ}¡¥ÑÌ¥ñðÀì(€½¹ÍÐ…Õ‘¥Ðõ‰Õ¥±¹É•…‘¥¹•ÍÌü¹Í½ÕÉ•}©½¥¹}…Õ‘¥Ðì(€½¹ÍÐ©½¥¹1…‰•±Ìõì(€€€€‰•…É}¥¹Ù•¹Ñ½Éå}Í±½Ðˆè‹²vó®Â`ƒ²z—®æƒ®Ú²rˆ°(€€€€‰Á•Éµ…¹•¹Ñ}•¹¡…¹Ñ}Í±½Ðˆè‹®²ÓªâÀƒ®ž#®Ú ƒ²C
ß®Ú²rˆ°(€€€€‰•µ‰•±±¥Í¡µ•¹Ñ}•™™•Ñ}¥Ñ•µ}Í±½Ðˆè‹²z—².tƒ²V²vÓ¶s
ß®Ú²rˆ°(€€€€‰Ñ•µÁ½É…Éå}•¹¡…¹Ñ}Ý•…Á½¹}¡…¹ˆè‹²z².pƒ®ž#®Ú ƒ®²ÓªâÀƒ²@ˆ°(€€€€‰•µ}ÁÉ½Á•ÉÑå}¥Ñ•´ˆè‹®ÎÓ²tƒ²V²vÓ¶p%ˆ(€ôì(€½¹ÍÐÁ•¹‘¥¹M½ÕÉ”ô (€€€…Õ‘¥Ðü¹Í¡•µ„ôôô‰ØÈÄÍ}Í½ÕÉ•}©½¥¹}…Õ‘¥Ñ}ØÄˆ€˜˜…Õ‘¥Ð¹™…µ¥±¥•Ì(€€¤ý=‰©•Ð¹•¹ÑÉ¥•Ì¡…Õ‘¥Ð¹™…µ¥±¥•Ì¤(€€€€¹™¥±Ñ•È ¡l±•¹ÑÉåt¤ôù9Õµ‰•È¡•¹ÑÉä¹Á•¹‘¥¹}É½ÝÌ¤øÀ¤(€€€€¹µ…À ¡m­•ä±•¹ÑÉåt¤ôø¡©½¥¹1…‰•±Ím­•åuññ­•ä¤¬ˆ€ˆ­•¹ÑÉä¹Á•¹‘¥¹}É½ÝÌ¤(€€€€¹©½¥¸ ˆƒ
Ü€ˆ¤é¹Õ±°ì(€½¹ÍÐ©½¥¹Q•áÐõÁ•¹‘¥¹M½ÕÉ”ôôõ¹Õ±°ü(€€€€ˆƒ
Ü)½¥¸Õ‘¥Ðƒ²^²v0£ªÖ³¶bTƒ²æÓ¶#®†sªÞà¤ˆè(€€€Á•¹‘¥¹M½ÕÉ”üˆƒ
Üƒ²^ÃªÊÀƒªÞóªÆÀƒ®ÎÓ®–`£²3²*ƒ¶Z$¤€ˆ­Á•¹‘¥¹M½ÕÉ”è(€€€€ˆƒ
Üƒ²^ÃªÊÀƒªÞóªÆÀƒ®¾ã¶VÓªÊÀƒ²^²v0£²†Ã²
°ƒ®ÊS²rƒ¶Vs²‚T¤ˆì(€½¹ÍÐ½Ù•É…”õ‰Õ¥±¹É•…‘¥¹•ÍÌü¹ÁÉ½™¥±•}Á±…¹}ÍÕÁÁ±¥•ÉÌì(€½¹ÍÐ½Ù•É…•Q•áÐõ½Ù•É…”ü(€€€€ˆƒ
ÜƒªÎ¶j4ƒªÎ×ªâ'²n@€ˆ­½Ù•É…”¹½Õ¹Ð¬ˆ¼ˆ­½Ù•É…”¹Ñ½Ñ…°¬(€€€€¡½Ù•É…”¹…‘…ÁÑ¥Ù•}¹…Ñ¥Ù•}•Ù¥‘•¹•}½µÁ±•Ñ”üˆˆèˆ€¡…‘…ÁÑ¥Ù”9…Ñ¥Ù”ƒ®¾ã²f®Ž0¤ˆ¤èˆˆì(€¹½‘”¹Ñ•áÑ½¹Ñ•¹Ðô¡Í½Á”ôôô‰•á•ÕÑ¥½¸ˆü‹².“¶Z$ƒ²ã²c²v`ƒ¶fcªÊôƒ²’®æƒªâÃ®†t€ˆè‹ªÎ¶j7²v`ƒ¶fcªÊôƒ²’®æƒªâÃ®†t€ˆ¤¬¡±…‰•±Ím‰Õ¥±¹ÍÑ…ÑÕÍuññ‰Õ¥±¹ÍÑ…ÑÕÌ¤¬(€€€€ˆƒ
Üƒ²z³²
³²j¤€ˆ­É•ÕÍ•¬ˆƒ
Üƒ²z³ªÖ³²ÚT€ˆ­É•‰Õ¥±Ð¬(€€€€ˆƒ
Üƒ®ÎªÊôƒ²z®‚”€ˆ­¡…¹•¬ˆƒ
ÜØÈÄÌ…ÉÑ¥™…Ðƒ²z³²
³²j¤€ˆ­¡¥ÑÌ¬(€€€½Ù•É…•Q•áÐ­©½¥¹Q•áÐ¬ˆƒ
ÜƒªÎ¶j4ƒ®.£ªÎ9…Ñ¥Ù”€Àƒ
Ü9•ÑÝ½É¬€À€£²‚²ÊÐƒ²’®æƒ®æ²j¤ƒ²V®.`¤ˆì)ô)™Õ¹Ñ¥½¸Í¡½ÝA±…¸¡Á±…¸¤ì(€¥˜ …Á±…¸ü¹Á±…¸¤É•ÑÕÉ¸ì(€½¹ÍÐ¼õ=‰©•Ð¹Ù…±Õ•Ì¡Á±…¸¹Á±…¸¹™¥á•‘}<¤¹É•‘Õ” ¡„±¸¤ôù„­¸°À¤ì(€½¹ÍÐ•¹Ù¥É½¹µ•¹ÐõÁ±…¸¹•¹Ù¥É½¹µ•¹Ñ}µ…¹¥™•ÍÐì(€Í¡½Ý¹Ù¥É½¹µ•¹Ñ	Õ¥±¡Á±…¸¹•¹Ù¥É½¹µ•¹Ñ}‰Õ¥±¤ì(€½¹ÍÐ½Ù•É…”õ•¹Ù¥É½¹µ•¹Ðü¹ÁÉ½™¥±•}ÍÕÁÁ±¥•É}½Ù•É…”ì(€½¹ÍÐÍÕÁÁ±¥•ÉQ•áÐõ½Ù•É…”ü(€€€€ˆƒ
Üƒ¶R®†s¶VƒªÎ×ªâ'²n@€ˆ­½Ù•É…”¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½™¥±•}ÍÕÁÁ±¥•É}½Õ¹Ð¬(€€€€ˆ¼ˆ­½Ù•É…”¹½¹ÑÉ…Ñ}½Õ¹Ð¬ˆ€£ªÎ¶j4ƒªÊ÷®†pìƒ²‚²ÊÐƒ²‚²vG¶bT9…Ñ¥Ù”ƒ®¾ãªÊ²št¤ˆè(€€€€ˆˆì(€½¹ÍÐ•¹Ù¥É½¹µ•¹ÑQ•áÐõ•¹Ù¥É½¹µ•¹Ðü(€€€€ˆƒ
Üƒ¶fcªÊô€ˆ­•¹Ù¥É½¹µ•¹Ð¹ÍÑ…ÑÕÌ¬(€€€€ˆƒ
Üƒ®¾ã¶VÓªÊÀ€ˆ¬¡•¹Ù¥É½¹µ•¹Ð¹Õ¹É•Í½±Ù•‘}‘•Á•¹‘•¹¥•Íññmt¤¹±•¹Ñ ¬(€€€ÍÕÁÁ±¥•ÉQ•áÐè(€€€€ˆˆì(€¥˜ „ ‰µ…¹Õ…°µÐµµ½‘”ˆ¤¹¡•­•€˜˜€…ÍÑ…Ñ”¹‰Õ‘•ÑAÉ•Ù¥•Ý¥ÉÑä¤ì(€€€‘•Í¥¹	Õ‘•ÑQ½Ñ…°¡¹Õµ‰•È¡Á±…¸¹Á±…¸¹™¥¹…±}P¤¬ˆÉ…Ñ¥¹œƒ
ÜƒªÊ²šw®BpƒªÎ¶j4ˆ¤ì(€€€€ ‰‰Õ‘•ÐµÁÉ•Ù¥•Üµ¹½Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹²ƒ¶w¶Vpƒ²†ÃªÆÓ²v`ƒ²s®ÊƒªÎ¶j4ƒªÊÃªÎó²z®.#®.¸ƒ²z®‚”ƒ®ÎªÊôƒ².pƒ®.“².pƒ¶fW²vã¶VÓ²Vðƒ¶V§®.#®.¸ˆì(€ô(€Í•Ñ9½Ñ¥” ‹ªÎ²
Àƒ²’®æƒ¶fW²vàƒ
Ü€ˆ­¹Õµ‰•È¡Á±…¸¹Á±…¸¹‰…Í•}¤¬(€€€€ˆ€¬ƒªÎƒ²‚TƒªâÃ®š<€ˆ­¹Õµ‰•È¡¼¤¬ˆ€ôƒ²Ös²ŠP€ˆ­¹Õµ‰•È¡Á±…¸¹Á±…¸¹™¥¹…±}P¤¬(€€€€ˆƒ
ÜƒªÎ¶j49…Ñ¥Ù”ƒ²Ös®2 €ˆ­Á±…¸¹Á±…¸¹¹…Ñ¥Ù•}±¥µ¥Ð¬‹¶j0€£²žªâ ƒ².“¶Z$€Ã¶j0¤ˆ¬(€€€€¡Á±…¸¹Á±…¸¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÐüˆƒ
Üƒ² ƒ².s²š0ƒ®2¶Fs²z—®æƒ®Î®>ƒ²ã²`ˆèˆˆ¤¬(€€€€¡Á±…¸¹ÍÑ…Ñ¥}…¡•}…ÕÑ½}ÕÍ•üˆƒ
Üƒ²‚²z—®Bpƒ²‚W²‚ƒ²êC².pƒ²zC®>dƒ²‚²j¤ˆèˆˆ¤¬(€€€•¹Ù¥É½¹µ•¹ÑQ•áÐ¤ì)ô(¼¼ÁÉ¥½ÈXÈäÅ}IMU1P¹©Í½¸…¸½ÕÑ±¥Ù”„™…¥±•½È¥¹Ñ•ÉÉÕÁÑ•É•ÍÕµ”¸(¼¼Í…Ù•É•ÍÕ±Ð¥ÌÍÑ¥±°‘ÕÉ…‰±”°‰ÕÐ¥Ð¥Ì¹½ÐÑ¡”ÕÉÉ•¹Ð¥¹Ù½…Ñ¥½¸Ì(¼¼½µÁ±•Ñ•½‰Í•ÉÙ…Ñ¥½¸Ý¡•¸¥ÑÌÝ½É­•È•¹‘•‰±½­•½È¹•Ù•È™¥¹¥Í¡•¸)™Õ¹Ñ¥½¸É•½É‘•‘]½É­•ÉMÑ…ÑÕÌ¡‘…Ñ„¥ì(€É•ÑÕÉ¸‘…Ñ„ü¹ÁÉ½É•ÍÌü¹Ý½É­•Èü¹ÍÑ…ÑÕÍññ‘…Ñ„ü¹ÁÉ½É•ÍÌü¹ÍÑ…ÑÕÍñðˆˆì)ô)™Õ¹Ñ¥½¸±½¹ÉÕ¹M…Ù•‘I•ÍÕ±Ñ¥ÍÁ±…å…‰±”¡‘…Ñ„¤ì(€½¹ÍÐÝ½É­•ÈõÉ•½É‘•‘]½É­•ÉMÑ…ÑÕÌ¡‘…Ñ„¤ì(€É•ÑÕÉ¸l‰	UQ}a!UMQˆ°‰AUM}UMI}90ˆ°‰AUM}1AM}	UPˆ°(€€€€‰AUM}%9Y=Q%=9}9Q%Y}	UPˆ°‰AUM}!}=91dˆ°‰AML‰t¹¥¹±Õ‘•Ì¡Ý½É­•È¤ì)ô)™Õ¹Ñ¥½¸ÕÉÉ•¹ÑI•ÍÕ±Ñ5…Ñ¡•ÍMÑ…ÑÕÌ¡‘…Ñ„±É•ÍÕ±Ð±±½¹ÉÕ¸¥ì(€½¹ÍÐÝ½É­•ÈõÉ•½É‘•‘]½É­•ÉMÑ…ÑÕÌ¡‘…Ñ„¤ì(€¥˜ …É•ÍÕ±Ñññ‘…Ñ„¹…Ñ¥Ù•ñð…‘…Ñ„¹É•ÍÕ±Ñ}É•…‘ä¥É•ÑÕÉ¸™…±Í”ì(€¥˜¡±½¹ÉÕ¸¥É•ÑÕÉ¸±½¹ÉÕ¹M…Ù•‘I•ÍÕ±Ñ¥ÍÁ±…å…‰±”¡‘…Ñ„¤˜˜(€€€É•ÍÕ±Ð¹ÍÑ…ÑÕÌôôõÝ½É­•È˜™9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É•ÍÕ±Ð¹½µÁ±•Ñ•‘}…Í•Ì¤˜˜(€€€É•ÍÕ±Ð¹½µÁ±•Ñ•‘}…Í•ÌøÀ˜™É•ÍÕ±Ð¹½µÁ±•Ñ•‘}…Í•Ìôôõ‘…Ñ„¹ÁÉ½É•ÍÌü¹½µÁ±•Ñ•‘}©½‰Ìì(€É•ÑÕÉ¸Ý½É­•È¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤˜™É•ÍÕ±Ð¹ÍÑ…ÑÕÌü¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤ì)ô)™Õ¹Ñ¥½¸¡¥ÍÑ½É¥…±á•ÕÑ¥½¹1…‰•°¡‘…Ñ„¥ì(€½¹ÍÐÝ½É­•ÈõÉ•½É‘•‘]½É­•ÉMÑ…ÑÕÌ¡‘…Ñ„¤ì(€É•ÑÕÉ¸‘…Ñ„ü¹…Ñ¥Ù”ü‹².“¶Z$ƒ²’Dˆè(€€€l‰	1=-}=I}AIQ%0ˆ°‰AIQ%1}=I}	1=-‰t¹¥¹±Õ‘•Ì¡Ý½É­•È¤ü‹².“¶Z$ƒ²Â£®. ˆè(€€€l‰IU99%9ˆ°‰EUU‰t¹¥¹±Õ‘•Ì¡Ý½É­•È¤ü‹².“¶Z$ƒ²’G®. ˆè(€€€Ý½É­•Èôôô‰	UQ}a!UMQˆü‹¶C²$ƒ²¶Vpƒ®>®.°ˆè(€€€Ý½É­•È¹ÍÑ…ÉÑÍ]¥Ñ  ‰AUM|ˆ¤ü‹¶j3²Â ƒ²’G®. ˆè(€€€Ý½É­•È¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤ü‹²f®Ž0ƒªâÃ®†tˆéÝ½É­•Èôôô‰9=Q}MQIQˆü‹ªÎ²
Àƒ®2ªâÀˆè‹².“¶Z$ƒ²¶pƒ®¾ã¶fW²vàˆì)ô)™Õ¹Ñ¥½¸‘•Í¥¹IÕ¹•Ñ…¥±Ì¡½µÁ…Ð¥ì(€½¹ÍÐ•°ô ‰‘•Í¥¸µÉÕ¸µ‘•Ñ…¥±Ìˆ¤í¥˜ …•°¥É•ÑÕÉ¸ì(€½¹ÍÐµ½‘”õ½µÁ…Ðü‰½µÁ…Ðˆè‰™Õ±°ˆì(€¥˜¡•°¹‘…Ñ…Í•Ð¹µ½‘”„ôõµ½‘”¥í•°¹‘…Ñ…Í•Ð¹µ½‘”õµ½‘”í•°¹½Á•¸ô…½µÁ…Ðíô(€¥˜¡ÑåÁ•½˜‘•Í¥¹UÁ‘…Ñ•IÕ¹½±ôôô‰™Õ¹Ñ¥½¸ˆ¥‘•Í¥¹UÁ‘…Ñ•IÕ¹½± ¤ì)ô(¼¼1…ˆØÈµHÈèÁÉ•Í•¹Ñ…Ñ¥½¸½¹±ä¸Q¡”•á¥ÍÑ¥¹œÙ•É¥™¥•ÕÉÉ•¹ÐµÉ•ÍÕ±Ð‘•Ñ…¥°µ½‘”(¼¼¥ÌÑ¡”½µÁ±•Ñ¥½¸…ÕÑ¡½É¥ÑäìÁ•É•¹Ñ…•Ì½È„¡¥ÍÑ½É¥…°É•ÍÕ±Ð…¹¹½Ð•ÉÑ¥™ä¥Ð¸)™Õ¹Ñ¥½¸‘•Í¥¹UÁ‘…Ñ•IÕ¹½±¡Ñ½±•I•ÅÕ•ÍÑ•õ™…±Í”¥ì(€½¹ÍÐ…Éô ‰±…ˆØÈµÉÕ¸µ…Éˆ¤±‰ÕÑÑ½¸ô ‰±…ˆØÈµÉÕ¸µÑ½±”ˆ¤±Ñ½Àô ‰±…ˆØÈµÉÕ¸µÑ½Àˆ¤±‰½‘äô ‰±…ˆØÈµÉÕ¸µ‰½‘äˆ¤ì(€¥˜ ……É‘ñð…‰ÕÑÑ½¹ñð…Ñ½Áñð…‰½‘ä¥É•ÑÕÉ¸ì(€½¹ÍÐ¹½Ñ¥”ô ‰¹½Ñ¥”ˆ¤±‘•Ñ…¥±Ìô ‰‘•Í¥¸µÉÕ¸µ‘•Ñ…¥±Ìˆ¤±ÍÑ…ÑÕÌô ‰ÉÕ¸µ±…‰•°ˆ¤ì(€½¹ÍÐ½µÁ…Ðõ	½½±•…¸¡ÍÑ…Ñ”¹Í•ÍÍ¥½¸˜™ÍÑ…Ñ”¹ÉÕ¹MÑ…ÑÕÍ-¹½Ý¸˜™ÍÑ…Ñ”¹ÉÕ¹I•ÍÕ±ÑI•…‘ä˜˜(€€€€…ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ˜˜…ÍÑ…Ñ”¹‰ÕÍä˜˜…ÍÑ…Ñ”¹…¹•±A•¹‘¥¹œ˜˜…ÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¸˜˜(€€€€…ÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%˜˜…ÍÑ…Ñ”¹Í…Ù•‘I•ÍÕ±Ñ=¹±ä˜˜…ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸˜˜(€€€€„ ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸˜™‘•Ñ…¥±Ì¹‘…Ñ…Í•Ð¹µ½‘”ôôô‰½µÁ…Ðˆ˜˜(€€€ÍÑ…ÑÕÌ¹‘…Ñ…Í•Ð¹±…ˆØÉ-¥¹ôôô‰½µÁ±•Ñ”ˆ˜˜…¹½Ñ¥”¹±…ÍÍ1¥ÍÐ¹½¹Ñ…¥¹Ì ‰•ÉÉ½Èˆ¤¤ì(€½¹ÍÐµ½‘”õ½µÁ…Ðü‰½µÁ…Ðˆè‰™Õ±°ˆì(€½¹ÍÐ¡…¹•õ…É¹‘…Ñ…Í•Ð¹ÉÕ¹½±‘5½‘”„ôõµ½‘•ññ…É¹‘…Ñ…Í•Ð¹ÉÕ¹½±‘M•ÍÍ¥½¸„ôô¡ÍÑ…Ñ”¹Í•ÍÍ¥½¹ñðˆˆ¤ì(€½¹ÍÐ•áÁ…¹‘•ô…½µÁ…Ññð¡¡…¹•ý™…±Í”éÑ½±•I•ÅÕ•ÍÑ•ý‰ÕÑÑ½¸¹•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ•áÁ…¹‘•ˆ¤„ôô‰ÑÉÕ”ˆé‰ÕÑÑ½¸¹•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ•áÁ…¹‘•ˆ¤ôôô‰ÑÉÕ”ˆ¤ì(€½¹ÍÐ™½ÕÍ]…Í%¹Í¥‘”õÑ½À¹½¹Ñ…¥¹Ì¡‘½Õµ•¹Ð¹…Ñ¥Ù•±•µ•¹Ð¥ññ‰½‘ä¹½¹Ñ…¥¹Ì¡‘½Õµ•¹Ð¹…Ñ¥Ù•±•µ•¹Ð¤ì(€…É¹‘…Ñ…Í•Ð¹ÉÕ¹½±‘5½‘”õµ½‘”í…É¹‘…Ñ…Í•Ð¹ÉÕ¹½±‘M•ÍÍ¥½¸õÍÑ…Ñ”¹Í•ÍÍ¥½¹ñðˆˆì(€…É¹‘…Ñ…Í•Ð¹ÉÕ¹½±‘áÁ…¹‘•õMÑÉ¥¹œ¡•áÁ…¹‘•¤ì(€‰ÕÑÑ½¸¹¡¥‘‘•¸ô…½µÁ…Ðí‰ÕÑÑ½¸¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ•áÁ…¹‘•ˆ±MÑÉ¥¹œ¡•áÁ…¹‘•¤¤ì(€Ñ½À¹¡¥‘‘•¸ô…•áÁ…¹‘•í‰½‘ä¹¡¥‘‘•¸ô…•áÁ…¹‘•ì(€¥˜¡½µÁ…Ð˜™Ñ½±•I•ÅÕ•ÍÑ•¥‘•Ñ…¥±Ì¹½Á•¸õ•áÁ…¹‘•ì(€¥˜¡½µÁ…Ð¥ì(€€€€ ‰±…ˆØÈµÉÕ¸µ½µÁ±•Ñ”µ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðì(€€€€ ‰±…ˆØÈµÉÕ¸µ½Õ¹Ðˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô ‰ÁÉ½É•ÍÌµ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðì(€€€€ ‰±…ˆØÈµÉÕ¸µÑ½±”µ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðõ•áÁ…¹‘•ü‹²²àƒ²‚GªâÀˆè‹²²àƒ®ÎÓªâÀˆì(€ô(€€¼¼=¹±äÉ•‘Õ¹‘…¹Ð°•á…Ð­¹½Ý¸É½ÕÑ¥¹”¹½Ñ¥•Ì…É”™½±‘•Ý¥Ñ Ñ¡”ÉÕ¸¸(€€¼¼=Ñ¡•È¹½Ñ¥•Ì…¹…±°‘¥…¹½ÍÑ¥Œ½É•½Ù•Éä…Ñ¥½¹ÌÉ•µ…¥¸½ÕÑÍ¥‘”Ñ¡”™½±¸(€½¹ÍÐÉ½ÕÑ¥¹”ô…¹½Ñ¥”¹±…ÍÍ1¥ÍÐ¹½¹Ñ…¥¹Ì ‰•ÉÉ½Èˆ¤˜˜ (€€€€½{ªâÃ²†Ðƒ²ã²c
ß²z®‚”ƒ®Î×²n@ƒ²ÇªÎÔƒ
ÜlÀ´å„µ™uìÈÁôƒ
Üƒ² 9…Ñ¥Ù”ƒªÎ²
À€Ã¶j0¼¹Ñ•ÍÐ¡¹½Ñ¥”¹Ñ•áÑ½¹Ñ•¹Ð¥ñð(€€€l‹®†s²î°M¥µƒ²zG²^ƒ².s²zD¸ƒªÎ²
Ã²v ƒ²vÐA²^C²pƒ²"c¶Z'®B§®.#®.¸ˆ°‹²Ös²‚¶fPƒ²’®æƒ²jS²Ê´ƒ²Š®Ž0ƒ
ÜƒªÎ²
Àƒ²¶s®–ðƒ¶fW²vã¶V§®.#®.¸ˆ°‹®>g²vðƒ²ã²`ƒ²z³ªÂpƒ²jS²Ê·®B ¸‰t¹¥¹±Õ‘•Ì¡¹½Ñ¥”¹Ñ•áÑ½¹Ñ•¹Ð¤¤ì(€…É¹‘…Ñ…Í•Ð¹ÉÕ¹½±‘I½ÕÑ¥¹”õMÑÉ¥¹œ¡É½ÕÑ¥¹”¤ì(€¥˜¡½µÁ…Ð˜˜…•áÁ…¹‘•˜™™½ÕÍ]…Í%¹Í¥‘”˜™ÕÉÉ•¹ÑY¥•Üôôô‰É•ÍÕ±ÑÌˆ¥‰ÕÑÑ½¸¹™½ÕÌ¡íÁÉ•Ù•¹ÑMÉ½±°éÑÉÕ•ô¤ì)ô)™Õ¹Ñ¥½¸É•¹‘•ÉAÉ½É•ÍÌ¡‘…Ñ„¤ì(€ÍÑ…Ñ”¹ÉÕ¹MÑ…ÑÕÍ-¹½Ý¸õÑÉÕ”ì(€ÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¸õ™…±Í”ì(€ÍÑ…Ñ”¹ÉÕ¹I•ÍÕ±ÑI•…‘äõ	½½±•…¸¡‘…Ñ„ü¹É•ÍÕ±Ñ}É•…‘ä¤ì(€ÍÑ…Ñ”¹±½¹ÉÕ¹¹…‰±•õ	½½±•…¸¡‘…Ñ„ü¹•¹…‰±•¤ì(€ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘äõ	½½±•…¸¡‘…Ñ„ü¹•¹…‰±•€˜˜‘…Ñ„ü¹É•ÍÕ±Ñ}É•…‘ä¤ì(€€¼¼Q¡”•á¥ÍÑ¥¹œÍ•ÉÙ•ÈµÍ¥‘”90™±…œ¥ÌÑ¡”…ÕÑ¡½É¥Ñä…™Ñ•ÈÉ•™É•Í ¸(€ÍÑ…Ñ”¹…¹•±A•¹‘¥¹œõ	½½±•…¸¡‘…Ñ„ü¹…Ñ¥Ù”€˜˜‘…Ñ„ü¹…¹•±}É•ÅÕ•ÍÑ•¤ì(€½¹ÍÐÀõ‘…Ñ„ü¹ÁÉ½É•ÍÍññíôì(€€¼¼MÑ…ÑÕÌPÉ•…‘Ì‘ÕÉ…‰±”Ý½É­•È™¥±•Ì¸Ù½¥É•Á•…Ñ•‘±äÉ•…‘¥¹œÕ¹¡…¹•(€€¼¼Á…ÕÍ•½‰±½­•É•ÍÕ±ÑÌì­••À…Ñ¥Ù”9…Ñ¥Ù”…ÐÑ¡”½É¥¥¹…°€Ä¸ÑÌ…‘•¹”¸(€€¼¼ÅÕ•Õ•Ý½É­•È¥Ì¡•­•Í½½¹•ÈÍ¼…¸¥µµ¥¹•¹Ð±…Õ¹ É•µ…¥¹ÌÙ¥Í¥‰±”¸(€½¹ÍÐ½‰Í•ÉÙ•‘]½É­•ÈõÀ¹Ý½É­•Èü¹ÍÑ…ÑÕÍññÀ¹ÍÑ…ÑÕÍñð‰9=Q}MQIQˆì(€ÍÑ…Ñ”¹¹•áÑA…ÍÍ¥Ù•A½±±Ðõ‘…Ñ„ü¹…Ñ¥Ù”€ü€À€è…Ñ”¹¹½Ü ¤¬ (€€€l‰IU99%9ˆ°‰EUU‰t¹¥¹±Õ‘•Ì¡½‰Í•ÉÙ•‘]½É­•È¤üÔÀÀÀèÄÔÀÀÀ¤ì(€€¼¼É•ÍÕµ•ØÈäÄÉÕ¸µ…ä±•…Ù”¥ÑÌÁÉ•Ù¥½ÕÌXÈäÅ}IMU1P¹©Í½¸¥¸Á±…”¸(€€¼¼¼¹½ÐÁÉ•Í•¹ÐÑ¡…Ð½±‘•È½‰Í•ÉÙ…Ñ¥½¸…ÌÑ¡”…Ñ¥Ù”ÉÕ¸Ì™¥¹…°É•ÍÕ±Ð¸(€½¹ÍÐÁÉ•Ù¥½ÕÍI•ÍÕ±Ñ=¹±äõ‘…Ñ„ü¹•¹…‰±•ôôõÑÉÕ”€ü(€€€€…±½¹ÉÕ¹M…Ù•‘I•ÍÕ±Ñ¥ÍÁ±…å…‰±”¡‘…Ñ„¤è…É•½É‘•‘]½É­•ÉMÑ…ÑÕÌ¡‘…Ñ„¤¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤ì(€ÍÑ…Ñ”¹Í…Ù•‘I•ÍÕ±Ñ=¹±äõ	½½±•…¸ …‘…Ñ„ü¹…Ñ¥Ù”˜™‘…Ñ„ü¹É•ÍÕ±Ñ}É•…‘ä˜™ÁÉ•Ù¥½ÕÍI•ÍÕ±Ñ=¹±ä¤ì(€¥˜ …ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸€˜˜€¡‘…Ñ„ü¹…Ñ¥Ù”ñð€…‘…Ñ„ü¹É•ÍÕ±Ñ}É•…‘äñðÁÉ•Ù¥½ÕÍI•ÍÕ±Ñ=¹±ä¤¤ì(€€€¥˜¡ÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•åñð„ ‰É•ÍÕ±Ðµ½¹Ñ•áÐˆ¤¹¡¥‘‘•¸¥±•…ÉI•ÍÕ±Ñ½¹Ñ•áÐ ¤ì(€€€€ ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€€€€ ‰•µÁÑäµÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õ™…±Í”ì(€ô(€½¹ÍÐ¸õ9Õµ‰•È¡À¹½µÁ±•Ñ•‘}©½‰Ì¥ñðÀ±±¥µ¥Ðõ9Õµ‰•È¡À¹Á±…¹¹•‘}©½‰Ì¥ñðØì(€½¹ÍÐÁÐõ9Õµ‰•È¡À¹ÁÉ½É•ÍÍ}Á•É•¹Ð¥ñðÀì(€€ ‰ÁÉ½É•ÍÌµ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹¶>'ªÂ €ˆ­¸¬‹¶j0ƒ
Üƒ²Ös®2 €ˆ­±¥µ¥Ð¬‹¶j0ˆì(€€ ‰ÁÉ½É•ÍÌµÁÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ðõ¹Õµ‰•È¡ÁÐ°À¤¬ˆ”ˆì(€€ ‰ÁÉ½É•ÍÌµ‰…Èˆ¤¹ÍÑå±”¹Ý¥‘Ñ õ5…Ñ ¹µ…à À±5…Ñ ¹µ¥¸ ÄÀÀ±ÁÐ¤¤¬ˆ”ˆì(€¥˜¡‘•Í¥¹U¤¹É•…‘ä¥í½¹ÍÐ•°ô ‰‘•Í¥¸µÉÕ¸µµ•ÑÉ¥Ìˆ¤±™…ÑÌõmtì(€€€™½È¡½¹ÍÐm±…‰•°±Ù…±Õ•t½˜ml‹²â‡²‚Tƒ².s®>ˆ±À¹¹…Ñ¥Ù•}…ÑÑ•µÁÑÍt±l‹²vÓ®Ê ƒ¶j3²Â ƒ²z³²
³²j¤ˆ±À¹…¡•}¡¥ÑÍt°(€€€€€l‹®²Û²v0ƒ².“¶Z$ƒ²jS²Ê´ˆ±‘…Ñ„¹…Ñ¥Ù”ý¹Õ±°é‘…Ñ„¹ÁÉ½™¥±•Í•Ñ}•á•ÕÑ¥½¸ü¹É½ÕÁ}ÁÉ½•ÍÍ}±…Õ¹¡}¥¹Ñ•¹ÑÍut¥ì(€€€€€¥˜¡9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Ù…±Õ”¤˜™Ù…±Õ”øôÀ¥™…ÑÌ¹ÁÕÍ ¡‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°ˆˆ±±…‰•°¬ˆ€ˆ­¹Õµ‰•È¡Ù…±Õ”¤¤¤íô(€€€•°¹É•Á±…•¡¥±‘É•¸ ¸¸¹™…ÑÌ¤í•°¹¡¥‘‘•¸ô…™…ÑÌ¹±•¹Ñ ì(€ô(€½¹ÍÐÝ½É­•ÈõÀ¹Ý½É­•Èü¹ÍÑ…ÑÕÍññÀ¹ÍÑ…ÑÕÍñð‰9=Q}MQIQˆì(€€¼¼™…¥±•É•ÍÕµ•Ý½É­•Èµ…äÍÑ½À‰•™½É”ØÀäÐ½Ù•ÉÝÉ¥Ñ•Ì½±ÁÉ½É•ÍÌ¸(€€¼¼M¡½Ü¥ÑÌ9\É•…Í½¸°É…Ñ¡•ÈÑ¡…¸É•Á•…Ñ¥¹œ…¸½±‘•È9…Ñ¥Ù”•ÉÉ½È™½É•Ù•È¸(€½¹ÍÐ…¹•±±•ô…‘…Ñ„¹…Ñ¥Ù”€˜˜€¡Ý½É­•Èôôô‰911}AIQ%0‰ñð(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€Ý½É­•Èôôô‰AUM}UMI}90ˆ¤ì(€€¼¼Í•…±•‰Õ‘•ÐÑ¡…ÐÉ•…¡•Ñ¡”ÕÍ•ÈµÍ•±•Ñ••¥±¥¹œ…¹¹½Ð…‘Ù…¹”¸(€½¹ÍÐ™¥¹¥Í¡•ô…‘…Ñ„¹…Ñ¥Ù”€˜˜ÍÑ…Ñ”¹±½¹ÉÕ¹¹…‰±•€˜˜(€€€Ý½É­•Èôôô‰	UQ}a!UMQˆ€˜˜‘…Ñ„¹É•ÍÕ±Ñ}É•…‘äôôõÑÉÕ”ì(€½¹ÍÐÁ…ÕÍ•ô…‘…Ñ„¹…Ñ¥Ù”€˜˜ÍÑ…Ñ”¹±½¹ÉÕ¹¹…‰±•€˜˜(€€€€¡Ý½É­•Èôôô‰AUM}1AM}	UP‰ñð(€€€€Ý½É­•Èôôô‰AUM}%9Y=Q%=9}9Q%Y}	UP‰ññÝ½É­•Èôôô‰AUM}!}=91dˆ¤ì(€ÍÑ…Ñ”¹±½¹ÉÕ¹½µÁ±•Ñ•õ	½½±•…¸¡™¥¹¥Í¡•¤ì(€€¼¼™Ñ•È…¸¥¹Ñ•ÉÉÕÁÑ•]¥¹‘½ÝÌÍ•ÉÙ•È½Ý½É­•È±¥™•Ñ¥µ”°Ñ¡”Í•…±•Ý½É­•È(€€¼¼™¥±”…¸ÍÑ¥±°Í…äIU99%9½ÈEUUÝ¡¥±”¹¼=LÝ½É­•È¥Ì…Ñ¥Ù”¸(€€¼¼%ÑÌÍÑ½É•8ÔØÍ•ÍÍ¥½¸É•µ…¥¹ÌÉ•ÍÕµ…‰±”ì¹•Ù•È±…‰•°¥Ð…Ì¥‘±”¸(€½¹ÍÐ¥¹Ñ•ÉÉÕÁÑ•ô…‘…Ñ„¹…Ñ¥Ù”€˜˜ÍÑ…Ñ”¹±½¹ÉÕ¹¹…‰±•€˜˜(€€€€¡Ý½É­•Èôôô‰IU99%9‰ññÝ½É­•Èôôô‰EUUˆ¤ì(€½¹ÍÐ‰±½­•õl‰	1=-}=I}AIQ%0ˆ°‰AIQ%1}=I}	1=-‰t¹¥¹±Õ‘•Ì¡Ý½É­•È¤ì(€½¹ÍÐÕ¹­¹½Ý¸ô…‘…Ñ„¹…Ñ¥Ù”˜˜…‰±½­•˜˜……¹•±±•˜˜…Á…ÕÍ•˜˜…¥¹Ñ•ÉÉÕÁÑ•˜˜(€€€Ý½É­•È„ôô‰9=Q}MQIQˆ˜™Ý½É­•È„ôô‰	UQ}a!UMQˆ˜˜…Ý½É­•È¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤ì(€½¹ÍÐÍÑ…ÑÕÌõ‘…Ñ„¹…Ñ¥Ù”ýÝ½É­•Èè(€€€…¹•±±•ü‹²
³²j§²z@ƒ²jS²Ê·²ró®†pƒ²’G®. ƒ
Üƒ²f®Ž3¶Vpƒ¶n®ÎÐƒ®ÎÓ²†Ðƒ
ÜƒªÂg²v ƒ²ã²`ƒ²z³ªÂpƒªÂ®*”ˆè(€€€‰±½­•ü(€€€€€€¡À¹Ý½É­•Èü¹ÍÑ…ÑÕÌü¡À¹Ý½É­•Èü¹É•…Í½¹ññÝ½É­•È¤è¡À¹Ý½É­•Èü¹É•…Í½¹ññÀ¹•ÉÉ½ÉññÝ½É­•È¤¤è(€€€€€€¡À¹•ÉÉ½ÉññÀ¹Ý½É­•Èü¹É•…Í½¹ññÝ½É­•È¤ì(€½¹ÍÐ•¹Ù¥É½¹µ•¹Ðõ‘…Ñ„ü¹•¹Ù¥É½¹µ•¹Ñ}µ…¹¥™•ÍÐì(€½¹ÍÐ•¹Ù¥É½¹µ•¹ÑQ•áÐõ•¹Ù¥É½¹µ•¹Ðüˆƒ
Üƒ¶fcªÊô€ˆ­•¹Ù¥É½¹µ•¹Ð¹ÍÑ…ÑÕÌèˆˆì(€Í¡½Ý¹Ù¥É½¹µ•¹Ñ	Õ¥±¡‘…Ñ„ü¹•¹Ù¥É½¹µ•¹Ñ}‰Õ¥±°‰•á•ÕÑ¥½¸ˆ¤ì(€€ ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÍÑ…Ñ”¹…¹•±A•¹‘¥¹œü(€€€€¡‘…Ñ„¹É•Í•…É¡}ÁÉ½™¥±•Í•Ñ}É½ÕÁ}Í¥é”ü‹²’G®. ƒ²jS²Ê·²vÐƒ²‚G²"c®Bc²^#²*×®.#®.¸ƒ¶b²z°ƒ².“¶Z$ƒ²’G²vàƒ¶n®ÎÐƒ®bC®*Pƒ®²Û²v3²vÐƒ®w®
c®¦Ðƒ²’G®.£¶V§®.#®.¸ƒ²f®Ž3®BpƒªÎ²
Ã²v ƒ®ÎÓ²†Ó®B§®.#®.¸ˆè‹²’G®. ƒ²jS²Ê·²vÐƒ²‚G²"c®Bc²^#²*×®.#®.¸ƒ¶b²z°ƒ¶n®ÎÓ²v`ƒªÎ²
Ã²vÐƒ®w®
c®¦Ðƒ²’G®.£¶V§®.#®.¸ƒ²f®Ž3®BpƒªÎ²
Ã²v ƒ®ÎÓ²†Ó®B§®.#®.¸ˆ¤è(€€€‘…Ñ„¹…Ñ¥Ù”ü‰M¥µ²^C²pƒ¶n®ÎÓ®–ðƒ¶>'ªÂ ƒ²’G²z®.#®.¸ƒ¶b²z°€ˆ­¸¬‹¶j0ƒ²f®Ž0€¼ƒ²ã²`ƒ²¶Vp€ˆ­±¥µ¥Ð¬‹¶j0ƒ
Üƒ¶fW²‚W®BpƒªÒ²â‡®ž0ƒªÊÃªÎó²^@ƒ¶Fs².s¶V§®.#®.¸ˆè(€€€¥¹Ñ•ÉÉÕÁÑ•ü‹²zG²^²zCªÂ ƒ².“¶Z$ƒ²’G²vÓ²ž ƒ²V+²*×®.#®.ƒ
Üƒ²‚²z—®Bpƒ²ã²c²vƒ²z³ªÂs¶V€ƒ²"`ƒ²z#²*×®.#®.ˆè(€€€€¡í	UQ}a!UMQé™¥¹¥Í¡•ü‹¶C²$ƒ²f®Ž0ˆè‹¶C²$ƒ²¶Vpƒ®>®.°ƒ
ÜƒªÊÃªÎðƒ¶fW²vàƒ¶V²jPˆ±AUM}UMI}90è‹²’G®.£®B ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆ±AUM}1AM}	UPè‹².sªÂƒ²‚s¶Vpƒ®>®.°ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆ±AUM}%9Y=Q%=9}9Q%Y}	UPè‹²’G®.£®BpƒªÎ²
Àƒ
Üƒ²z³ªÂpƒªÂ®*”ˆ±AUM}!}=91dè‹²êC².pƒ²†Ã¶j0ƒ²f®Ž0ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆ±9=Q}MQIQè‹ªÎ²
Àƒ®2ªâÀ‰ô¥mÝ½É­•ÉuññÍÑ…ÑÕÌì(€¥˜¡ÍÑ…Ñ”¹±½¹ÉÕ¹¹…‰±•˜˜…‘…Ñ„¹…Ñ¥Ù”˜™¸ôôôÀ˜˜¡…¹•±±•‘ññÁ…ÕÍ•¤¤(€€€€ ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ð¬ôˆƒ
Üƒ²V²žƒ²f®Ž3¶Vpƒ¶n®ÎÓªÂ ƒ²^²*×®.#®.¸ˆì(€½¹ÍÐ‘¥…¹½ÍÑ¥Œõ‘…Ñ„ü¹™…¥±ÕÉ•}‘¥…¹½ÍÑ¥Œì(€¥˜¡ÍÑ…Ñ”¹±½¹ÉÕ¹¹…‰±•˜˜…‘…Ñ„¹…Ñ¥Ù”˜™‘¥…¹½ÍÑ¥Œ¥ì(€€€½¹ÍÐÍÑ…•ÌõíMMM%=9}AIAIè‹²ã²`ƒ²’®æˆ±9Q%Y}=I}IA1dè‹¶n®ÎÐƒ².“¶Z'
ßªâÃ²†ÐƒªÊÃªÎðƒ²z³ªÊ²štˆ±A=IQ	1}%5A=IPè‹ªâÃ²†ÐƒªÊÃªÎðƒªÂ²‚ã²b“ªâÀ‰ôì(€€€½¹ÍÐÕ¥‘…¹”õì(€€€€€]=I-I}1U9 è‹®†s²î°ƒ²zG²^²z@ƒ².“¶Z'²^@ƒ².“¶2£¶Z#²*×®.#®.¸AåÑ¡½¸ƒ².“¶Z$ƒ¶fcªÊ÷ªÎðƒ²zG²^²z@ƒ®†sªÞã®–ðƒ¶fW²vã¶Vc²ã²jP¸ˆ°(€€€€€U9YI%%}QQ5APè‹².“¶Z$ƒªâÃ®†w²v ƒ²z#²ró®
`ƒªÊ²štƒªÂ®*—¶Vpƒ²f®Ž0ƒ²b²"c²šw²vÐƒ®Ú²†Ç¶V§®.#®.¸ƒ¶VÓ®.äƒ¶n®ÎÓ²v`ƒ²nC®Îã²vƒ®ÎÓ²†Ó¶VcªÎ€ƒ¶fW²vã¶Vc²ã²jP¸ƒªÂg²v ƒ².“¶Z'²vƒ²zC®>dƒ®Âc®Î×¶Vc²ž ƒ²V+²*×®.#®.¸ˆ°(€€€€€!}%9QI%Qdè‹ªâÃ²†ÐƒªÎ²
ÀƒªâÃ®†wªÎðƒ²z®‚”ƒ®bC®*PƒªÊÃªÎóªÂ ƒ²vó²æc¶Vc²ž ƒ²V+²*×®.#®.¸ƒ²nC®Îàƒ²ã²c²vƒ®ÎÓ²†Ó¶VcªÎ€ƒ®Ú#²vó²æ`ƒªÞóªÆÃ®–ðƒ¶fW²vã¶Vc²ã²jP¸ˆ°(€€€€€MMM%=9}%9Q%Qdè‹²‚²z—®Bpƒ².“¶Z$ƒ²†ÃªÆÓªÎðƒ¶b²z°ƒ²†ÃªÆÓ²vÐƒ®.“®š®.#®.¸ƒªâÃ²†Ðƒ²ã²c²v`M¥µ
ß¶R®†s¶V
ß²b#²
Ã²vƒ¶fW²vã¶Vc²ã²jP¸ƒ®²Ó²†ÃªÆÐƒ².s²š0ƒ¶fcªÊ÷²vƒ®.“².pƒªÖ³²ÚW¶Vc²ž ƒ®ž#²ã²jP¸ˆ°(€€€€€9Q%Y}a%Pè‰M¥µªÂ ƒ²b“®–`ƒ²öS®Ns®†pƒ²Š®Ž3®BC²*×®.#®.¸ƒ¶VÓ®.äƒ¶n®ÎÐƒ¶>Ó®6S²v`ÍÑ‘•ÉÈ¹ÑáÐƒ®Â<ƒ²zG²^²z@ƒ®†sªÞã²^C²pƒ²nC®²ã²vƒ¶fW²vã¶Vc²ã²jP¸ˆ°(€€€€€9Q%Y}Q%5=UPè‰M¥µƒ¶R®†s²ã²*“ªÂ ƒ².“¶Z$ƒ².sªÂƒ²‚s¶Vs²vƒ®cªÊó²*×®.#®.¸ƒ²zG²^²z@ƒ®†sªÞã²f ƒ®
£²v ƒ¶n®ÎÐƒ¶23²vó²vƒ¶fW²vã¶Vc²ã²jP¸ƒ²f®Ž0ƒ²b²"c²štƒ²^®*Pƒ².“¶Z'²v ƒ²zC®>dƒ®Âc®Î×¶Vc²ž ƒ²V+²*×®.#®.¸ˆ°(€€€€€9Q%Y}=UQAUPè‰M¥µƒ²Ús®‚—²vÐƒªâÃ²†ÐƒªÊ²štƒ²†ÃªÆÓ²vƒ¶×ªÎó¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸)M=8Ë
ß²z®‚—
ß²zG²^²z@ƒ®†sªÞã®–ðƒ¶fW²vã¶Vc²ã²jP¸ˆ°(€€€€€U9-9=]8è‹¶b²z°ƒ²b“®–c®ž3²ró®†pƒ²Ös²Ò ƒ²nC²vã²vƒ¶fW²‚W¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒ²zG²^²z@ƒ®†sªÞã²^C²pƒ²nC®²ã²vƒ¶fW²vã¶Vc²ã²jP¸ˆ(€€€ôì(€€€½¹ÍÐ‘•Ñ…¥°õÕ¥‘…¹•m‘¥…¹½ÍÑ¥Œ¹…Ñ•½ÉåuññÕ¥‘…¹”¹U9-9=]8ì(€€€€ ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ð¬ôˆƒ
Ü€ˆ¬¡ÍÑ…•Ím‘¥…¹½ÍÑ¥Œ¹ÍÑ…•tü‹².“¶2 ƒ®.£ªÎè€ˆ­ÍÑ…•Ím‘¥…¹½ÍÑ¥Œ¹ÍÑ…•t¬ˆƒ
Ü€ˆèˆˆ¤¬(€€€€€‘•Ñ…¥°¬¡‘¥…¹½ÍÑ¥Œ¹½‘”üˆƒ
Üƒ²öS®Npè€ˆ­‘¥…¹½ÍÑ¥Œ¹½‘”èˆˆ¤¬ˆƒ
Üƒ®†s²î°ƒ®†sªÞàèXÈäÍ}]=I-H¹±½œˆì(€ô(€¥˜¡Õ¹­¹½Ý¸¤€ ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ð¬ôˆƒ
Üƒ¶fW²vã®Bc²ž ƒ²V+²v ƒ².“¶Z$ƒ²¶s²z®.#®.¸ˆì(€¥˜¡ÍÑ…Ñ”¹Í…Ù•‘I•ÍÕ±Ñ=¹±ä¤(€€€€ ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ð¬ô(€€€€€€ˆƒ
Üƒ²vÓ²‚ƒªÒ²â„ƒ¶23²vó²v ƒ®ÎÓ²†Ó®Bc²ž®ž0ƒ²vÓ®Ê ƒ²’G®.£
ß²Â£®. ƒ¶j3²Â£²v`ƒ²f®Ž0ƒªÊÃªÎó®*Pƒ²V®.g®.#®.¸ˆì(€€ ‰ÉÕ¸µ±…‰•°ˆ¤¹‘…Ñ…Í•Ð¹±…ˆØÉ-¥¹õ‘…Ñ„¹…Ñ¥Ù”ü‰…Ñ¥Ù”ˆé‰±½­•ü‰‰±½­•ˆéÕ¹­¹½Ý¸ü‰Õ¹­¹½Ý¸ˆé…¹•±±•‘ññÁ…ÕÍ•‘ññ¥¹Ñ•ÉÉÕÁÑ•ü‰Á…ÕÍ•ˆé™¥¹¥Í¡•‘ññÝ½É­•È¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤ü‰½µÁ±•Ñ”ˆè‰½‰Í•ÉÙ•ˆì(€€ ‰ÉÕ¸µ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÍÑ…Ñ”¹…¹•±A•¹‘¥¹œü‹²’G®. ƒ²jS²Ê·®B ˆè(€€€‘…Ñ„¹…Ñ¥Ù”ü‹²ž¶Z$ƒ²’Dˆè(€€€™¥¹¥Í¡•ü‹¶C²$ƒ²¶Vpƒ²f®Ž0ƒ
ÜƒªÊÃªÎðƒ²‚²z”ˆè(€€€…¹•±±•ü‹²Þ£²3®B ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆè(€€€Á…ÕÍ•ü‹¶j3²Â ƒ²’G®. ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆè(€€€¥¹Ñ•ÉÉÕÁÑ•ü‹².“¶Z$ƒ²’G®. ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆè(€€€‰±½­•ü‹².“¶Z$ƒ²Â£®. ˆè(€€€Õ¹­¹½Ý¸ü‹².“¶Z$ƒ²¶pƒ®¾ã¶fW²vàˆè(€€€Ý½É­•Èôôô‰	UQ}a!UMQˆü‹¶C²$ƒ²¶Vpƒ®>®.°ƒ
ÜƒªÊÃªÎðƒ¶fW²vàƒ¶V²jPˆè(€€€ÍÑ…Ñ”¹±½¹ÉÕ¹¹…‰±•˜™‘…Ñ„¹É•ÍÕ±Ñ}É•…‘äü‹ªÒ²â„ƒªÊÃªÎðƒ²‚²z”ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆè(€€€‘…Ñ„¹É•ÍÕ±Ñ}É•…‘ä˜™Ý½É­•È¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤ü‹²f®Ž0ˆè‹®2ªâÀˆì(€¥˜¡‘…Ñ„¹…Ñ¥Ù•ñð…‘…Ñ„¹É•ÍÕ±Ñ}É•…‘åñð„ ¡Ý½É­•Èôôô‰	UQ}a!UMQˆ˜™™¥¹¥Í¡•¥ññÝ½É­•È¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤¥ññ‘¥…¹½ÍÑ¥ññÍÑ…Ñ”¹Í…Ù•‘I•ÍÕ±Ñ=¹±ä¥‘•Í¥¹IÕ¹•Ñ…¥±Ì¡™…±Í”¤ì(€‰ÕÑÑ½¹MÑ…Ñ”¡	½½±•…¸¡‘…Ñ„¹…Ñ¥Ù”¤±	½½±•…¸¡‘…Ñ„¹É•ÍÕ±Ñ}É•…‘ä¤¤ì(€¥˜¡ÁÉ½É•ÍÍ]½É­ÍÁ…”ÄØÀü¹½Ý¹•Èôôô‰½É‘¥¹…Éäˆ˜™ÁÉ½É•ÍÍ]½É­ÍÁ…”ÄØÀ¹¥ôôõÍÑ…Ñ”¹Í•ÍÍ¥½¸¥ì(€€€½¹ÍÐÙ•É¥™¥•õ9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡À¹½µÁ±•Ñ•‘}©½‰Ì¤˜™9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡À¹Á±…¹¹•‘}©½‰Ì¤˜™À¹½µÁ±•Ñ•‘}©½‰ÌøôÀ˜™À¹Á±…¹¹•‘}©½‰ÌøÀ˜™À¹½µÁ±•Ñ•‘}©½‰ÌðõÀ¹Á±…¹¹•‘}©½‰Ìì(€€€½¹ÍÐ™…ÑÌõ‘…Ñ„¹•¹…‰±•ôôõÑÉÕ”ýml‹¶fW²‚Tƒ¶C²$ƒ®Â§².tˆ±‘…Ñ„¹É•Í•…É¡}Õ‰¥ŒÈÐôôõÑÉÕ”ü‰Õ‰¥ŒØÐˆè‹ªâÃ²†Ðƒ²‚²vG¶bT‰t±l‹¶fW²‚Tƒ®²Û²v0ƒ².“¶Z$ˆ±‘…Ñ„¹É•Í•…É¡}ÁÉ½™¥±•Í•Ñ}É½ÕÁ}Í¥é”ü‹²Ös®2 €ˆ­‘…Ñ„¹É•Í•…É¡}ÁÉ½™¥±•Í•Ñ}É½ÕÁ}Í¥é”¬‹ªÂpˆè‹®¾ã²
³²j¤‰t°¸¸¸¡‘…Ñ„¹É•Í•…É¡}ÁÉ½™¥±•Í•Ñ}É½ÕÁ}Í¥é”ýml‹¶fW²‚Tƒ®ÎÓªÎƒ²pˆ°‹ªÊ÷®~$‰uté•á•ÕÑ¥½¹…ÑÌÄØÀ¡ÁÉ½É•ÍÍ]½É­ÍÁ…”ÄØÀ¹½¹ÑÉ½±Ì¤¹™¥±Ñ•È ¡m­t¤ôù¬¹•¹‘Í]¥Ñ  ‹®ÎÓªÎƒ²pˆ¤¤¥té•á•ÕÑ¥½¹…ÑÌÄØÀ¡ÁÉ½É•ÍÍ]½É­ÍÁ…”ÄØÀ¹½¹ÑÉ½±Ì¤ì(€€€¥˜¡‘…Ñ„¹•¹…‰±•ôôõÑÉÕ”˜™9Õµ‰•È¹¥Í%¹Ñ••È¡‘…Ñ„¹É•Í•…É¡}Á…É…±±•±}Ý½É­•ÉÌ¤¥™…ÑÌ¹ÁÕÍ ¡l‹¶fW²‚TATƒ²zG²^²z@£®ó®š°ƒ²öS²ZÐƒ²"`¤ˆ±‘…Ñ„¹É•Í•…É¡}Á…É…±±•±}Ý½É­•ÉÌ¬‹ªÂp‰t¤ì(€€€ÕÁ‘…Ñ•AÉ½É•ÍÌÄØÀ ‰½É‘¥¹…Éäˆ±ÍÑ…Ñ”¹Í•ÍÍ¥½¸±íÙ¥Í¥‰±”è…™¥¹¥Í¡•˜˜„ …‘…Ñ„¹…Ñ¥Ù”˜™Ý½É­•È¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤˜™‘…Ñ„¹É•ÍÕ±Ñ}É•…‘ä¤±…Ñ¥Ù”é	½½±•…¸¡‘…Ñ„¹…Ñ¥Ù”¤±Á…ÕÍ•é…¹•±±•‘ññÁ…ÕÍ•‘ññ¥¹Ñ•ÉÉÕÁÑ•±¡•…‘±¥¹”è ‰ÉÕ¸µ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹Ð±½Õ¹ÐéÙ•É¥™¥•ýÀ¹½µÁ±•Ñ•‘}©½‰Ìé¹Õ±°±±¥µ¥ÐéÙ•É¥™¥•ýÀ¹Á±…¹¹•‘}©½‰Ìé¹Õ±°±…ÑÕ…±Õ‰¥Œé‘…Ñ„¹É•Í•…É¡}Õ‰¥ŒÈÐôôõÑÉÕ”±ÍÑ…”è ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ð±™…ÑÌ±•Ù¥‘•¹”è‹²s®Ê²^C²pƒ¶fW²vã®Bpƒ².“¶Z$ƒ®Â§².wªÎðƒ²jS²Ê´ƒ®ÎÓªÎƒ²s®–ðƒªÖ³®Ú¶VÐƒ¶Fs².s¶V§®.#®.¸ˆ±…¹MÑ½Àè„ ‰…¹•°µ‰Ñ¸ˆ¤¹‘¥Í…‰±•±…¹I•ÍÕµ”è„ ‰É•ÍÕµ”µ‰Ñ¸ˆ¤¹‘¥Í…‰±•‘ô¤ì(€ô)ô)™Õ¹Ñ¥½¸É•ÍÕ±Ñ½¹Ñ•áÑ-•ä¡Á…å±½…¤ì(€½¹ÍÐ‰•ÍÐõÁ…å±½…ü¹ÕÍ•É}É•ÍÕ±Ðü¹½‰Í•ÉÙ•‘}™¥ÉÍÑ}¡½¥”ì(€¥˜ …‰•ÍÑññÑåÁ•½˜Á…å±½…¹Í½ÕÑ}¥Ñ•É…Ñ¥½¹Í}Á•É}!5X„ôô‰¹Õµ‰•È‰ñð(€€€€Á…å±½…¹Í•ÍÍ¥½¹}¥„ôô¡ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¹ññÍÑ…Ñ”¹Í•ÍÍ¥½¸¤¥É•ÑÕÉ¸¹Õ±°ì(€É•ÑÕÉ¸)M=8¹ÍÑÉ¥¹¥™ä¡mÁ…å±½…¹Í•ÍÍ¥½¹}¥±Á…å±½…¹¹…Ñ¥Ù•}…±±Í}ÕµÕ±…Ñ¥Ù”°(€€€‰•ÍÐ¹…‰Í½±ÕÑ•}É…Ñ¥¹}P±‰•ÍÐ¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸±‰•ÍÐ¹Í¥µ}Í•µt¤ì)ô)™Õ¹Ñ¥½¸±•…ÉI•ÍÕ±Ñ½¹Ñ•áÐ ¥ì(€½¹ÍÐ…±±½…Ñ¥½¸ô ‰©½¥¹ÐµÉ•ÍÕ±Ðµ½ÁÑ¥½¹Ìˆ¤ì(€¥˜¡…±±½…Ñ¥½¸¥ì ‰É•ÍÕ±Ðµ½¹Ñ•áÐˆ¤¹‰•™½É”¡…±±½…Ñ¥½¸¤í…±±½…Ñ¥½¸¹É•Á±…•¡¥±‘É•¸ ¤í…±±½…Ñ¥½¸¹¡¥‘‘•¸õÑÉÕ”íô(€ÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•äõ¹Õ±°ì(€ÍÑ…Ñ”¹É•ÍÕ±ÑáÁ½ÉÑM•±•Ñ¥½¸õ¹Õ±°ì(€€ ‰É•ÍÕ±Ðµ‰•ÍÐµ•áÁ½ÉÐˆ¤¹¡¥‘‘•¸õÑÉÕ”ì ‰É•ÍÕ±Ðµ‰•ÍÐµ•áÁ½ÉÐˆ¤¹‘¥Í…‰±•õ™…±Í”ì(€€ ‰É•ÍÕ±Ðµ•áÁ½ÉÐµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðôˆˆì(€ÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑI•ÅÕ•ÍÐô¡ÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑI•ÅÕ•ÍÑñðÀ¤¬Äì(€€ ‰É•ÍÕ±Ðµ½¹Ñ•áÐˆ¤¹¡¥‘‘•¸õÑÉÕ”ì ‰‘•Í¥¸µ½¹Ñ•áÐµ‘•Ñ…¥±Ìˆ¤¹½Á•¸õ™…±Í”ì ‰‘•Í¥¸µ½¹Ñ•áÐµ‘•Ñ…¥±Ìˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€€ ‰‘•Í¥¸µ½¹Ñ•áÐµÍÕµµ…Éäˆ¤¹É•Á±…•¡¥±‘É•¸ ¤ì ‰‘•Í¥¸µ½¹Ñ•áÐµÍÕµµ…Éäˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€€ ‰‘•Í¥¸µ½¹Ñ•áÐµ¥½¹Ìˆ¤¹É•Á±…•¡¥±‘É•¸ ¤ì ‰‘•Í¥¸µ½¹Ñ•áÐµ¥½¹Ìˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€€ ‰É•ÍÕ±Ðµ½¹Ñ•áÐµ±½…ˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€€ ‰‘•Í¥¸µ½¹Ñ•áÐµÕ¹…Ù…¥±…‰±”ˆ¤¹¡¥‘‘•¸õ™…±Í”ì(€€ ‰É•ÍÕ±Ðµ½¹Ñ•áÐµÉ½ÝÌˆ¤¹É•Á±…•¡¥±‘É•¸ ¤ì(€€ ‰É•ÍÕ±Ðµ½¹Ñ•áÐµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðôˆˆì(€€ ‰É•ÍÕ±Ðµ½¹Ñ•áÐµ±½…ˆ¤¹‘¥Í…‰±•õ™…±Í”ì)ô)™Õ¹Ñ¥½¸É•¹‘•ÉI•ÍÕ±Ñ½¹Ñ•áÑMÑ…Ñ”¡Á…å±½…¥ì(€½¹ÍÐ­•äõÉ•ÍÕ±Ñ½¹Ñ•áÑ-•ä¡Á…å±½…¤ì(€¥˜¡ÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•ä„ôõ­•ä¥ì(€€€±•…ÉI•ÍÕ±Ñ½¹Ñ•áÐ ¤íÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•äõ­•äì(€€€ÍÑ…Ñ”¹‘•Í¥¹½¹Ñ•áÑÑÑ•µÁÑ•õ¹Õ±°ì(€ô(€€ ‰É•ÍÕ±Ðµ½¹Ñ•áÐˆ¤¹¡¥‘‘•¸ô…­•äì(€€ ‰‘•Í¥¸µ½¹Ñ•áÐµÕ¹…Ù…¥±…‰±”ˆ¤¹¡¥‘‘•¸õ	½½±•…¸¡­•ä¤ì(€¥˜¡ÕÉÉ•¹ÑY¥•Üôôô‰É•ÍÕ±ÑÌˆ¥‘•Í¥¹¹ÍÕÉ•I•ÍÕ±Ñ½¹Ñ•áÐ ¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹¹ÍÕÉ•I•ÍÕ±Ñ½¹Ñ•áÐ ¥ì(€¥˜¡ÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•ä˜˜„ ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸˜™ÍÑ…Ñ”¹‘•Í¥¹½¹Ñ•áÑÑÑ•µÁÑ•„ôõÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•ä¥ì(€€€ÍÑ…Ñ”¹‘•Í¥¹½¹Ñ•áÑÑÑ•µÁÑ•õÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•äíÙ½¥±½…‘I•ÍÕ±Ñ½¹Ñ•áÐ ¤ì(€ô)ô)™Õ¹Ñ¥½¸…•ÁÑ•‘%¹ÁÕÑ¡½¥•I½ÝÌ¡‘½Œ¥ì(€½¹ÍÐÁÉ½©•Ñ¥½¸õ‘½Œü¹…•ÁÑ•‘}¥¹ÁÕÑ}¡½¥•Ìì(€¥˜¡ÁÉ½©•Ñ¥½¸ü¹Í½ÕÉ”„ôô‰I%AQ}	=U9}9Q%Y}%9AUP‰ñð(€€€€ÁÉ½©•Ñ¥½¸¹¥¹‘•Á•¹‘•¹Ñ}•™™•Ñ}Ù•É¥™¥…Ñ¥½¸„ôõ™…±Í”¥É•ÑÕÉ¸¹Õ±°ì(€É•ÑÕÉ¸‘•Í¥¹M±½Ñ=É‘•È¹µ…À ¡m­•ä±±…‰•±t¤ôùì(€€€½¹ÍÐÉ½ÜõÁÉ½©•Ñ¥½¸¹¡½¥•Ìü¹m­•åtì(€€€½¹ÍÐÑ½­•¸õÑåÁ•½˜É½Üü¹Ñ½­•¸ôôô‰ÍÑÉ¥¹œˆ˜˜½ymµi„µèÀ´å}uìÄ°äÁô¼¹Ñ•ÍÐ¡É½Ü¹Ñ½­•¸¤ýÉ½Ü¹Ñ½­•¸é¹Õ±°ì(€€€½¹ÍÐ¥õ9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Üü¹¥Ñ•µ}¥¤˜™É½Ü¹¥Ñ•µ}¥øÀ˜™É½Ü¹¥Ñ•µ}¥ðôäääääääääýÉ½Ü¹¥Ñ•µ}¥é¹Õ±°ì(€€€±•ÐÙ…±Õ”ô‹²z®‚”ƒªÞóªÆÀƒ®¾ã¶fW²vàˆì(€€€¥˜¡­•äôôô‰™±…Í¬‰ññ­•äôôô‰Á½Ñ¥½¸ˆ¥ì(€€€€€¥˜¡É½Üü¹ÍÑ…Ñ”ôôô‰%9AUQ}%M	1ˆ˜™Ñ½­•¸ôôô‰‘¥Í…‰±•ˆ¥Ù…±Õ”ô‹®¾ã²
³²j¤€¡‘¥Í…‰±•¤ˆì(€€€€€•±Í”¥˜¡É½Üü¹ÍÑ…Ñ”ôôô‰%9AUQ}Q=-8ˆ˜™Ñ½­•¸˜™Ñ½­•¸„ôô‰Í½ÕÉ•}‘•™…Õ±Ðˆ˜™Ñ½­•¸„ôô‰‘¥Í…‰±•ˆ¥Ù…±Õ”õÑ½­•¸ì(€€€õ•±Í”¥˜¡­•ä¹ÍÑ…ÉÑÍ]¥Ñ  ‰ÑÉ¥¹­•Ðˆ¤¥ì(€€€€€¥˜¡É½Üü¹ÍÑ…Ñ”ôôô‰%9AUQ}%Q4ˆ˜™¥¥Ù…±Õ”ô‰%Ñ•µ%€ˆ­¥ì(€€€õ•±Í”¥˜¡É½Üü¹ÍÑ…Ñ”ôôô‰%9AUQ}aA1%%Q}5	11%M!59Pˆ˜™¥˜™Ñ½­•¸˜˜(€€€€€€€€€€€€ÑåÁ•½˜É½Ü¹Í±½Ðôôô‰ÍÑÉ¥¹œˆ˜™=‰©•Ð¹¡…Í=Ý¸¡Í±½Ñ9…µ•Ì±É½Ü¹Í±½Ð¤¥ì(€€€€€Ù…±Õ”õÑ½­•¸¬ˆƒ
Ü€ˆ­Í±½Ñ9…µ•ÍmÉ½Ü¹Í±½Ñt¬ˆƒ
Ü%Ñ•µ%€ˆ­¥ì(€€€õ•±Í”Ù…±Õ”ô‹®ª².pƒ²z—².tƒ®¾ã¶fW²vàƒ
ÜƒªÎƒ²r€ƒ²z—².tƒ²^³®Ú ƒ®¾ã¶fW²vàˆì(€€€É•ÑÕÉ¸m±…‰•°±Ù…±Õ•tì(€ô¤ì)ô)™Õ¹Ñ¥½¸É•¹‘•ÉI•ÍÕ±Ñ½¹Ñ•áÐ¡‘½Œ¥ì(€½¹ÍÐÉ½½Ðô ‰É•ÍÕ±Ðµ½¹Ñ•áÐµÉ½ÝÌˆ¤íÉ½½Ð¹É•Á±…•¡¥±‘É•¸ ¤ì(€½¹ÍÐÍ¡½ÜõØôùØôôõ¹Õ±±ññØôôõÕ¹‘•™¥¹•ü‹ªâÃ®†tƒ²^²v0ˆéØôôôˆˆü‹®æ ƒ²z®‚”ˆè(€€€Øôôô‰‘¥Í…‰±•ˆü‹®¾ã²
³²j¤€¡‘¥Í…‰±•¤ˆéMÑÉ¥¹œ¡Ø¤ì(€½¹ÍÐÍ•Ñ¥½¸ô¡Ñ¥Ñ±”±É½ÝÌ¤ôùì(€€€½¹ÍÐ¡•…‘¥¹œõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ Ìˆ¤í¡•…‘¥¹œ¹Ñ•áÑ½¹Ñ•¹ÐõÑ¥Ñ±”ì(€€€½¹ÍÐ±¥ÍÐõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘°ˆ¤ì(€€€™½È¡½¹ÍÐm±…‰•°±Ù…±Õ•t½˜É½ÝÌ¥ì(€€€€€½¹ÍÐ‘Ðõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘Ðˆ¤±‘õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘ˆ¤ì(€€€€€‘Ð¹Ñ•áÑ½¹Ñ•¹Ðõ±…‰•°í‘¹Ñ•áÑ½¹Ñ•¹ÐõÍ¡½Ü¡Ù…±Õ”¤í±¥ÍÐ¹…ÁÁ•¹¡‘Ð±‘¤ì(€€€ô(€€€É½½Ð¹…ÁÁ•¹¡¡•…‘¥¹œ±±¥ÍÐ¤ì(€ôì(€½¹ÍÐÔõ‘½Œ¹ÕÍ•È± õÔ¹¡…É…Ñ•È±Àõ‘½Œ¹ÁÉ½™¥±•}Í•ÑÑ¥¹Ìì(€€¼¼M…µ”…±É•…‘ä…ÕÑ¡•¹Ñ¥…Ñ•Í…Ù•µ½¹Ñ•áÐÉ•ÍÁ½¹Í”°¹•Ù•ÈÑ¡”‘É…™Ð¸(€½¹ÍÐÍÕµµ…Éäô ‰‘•Í¥¸µ½¹Ñ•áÐµÍÕµµ…Éäˆ¤±‘°õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘°ˆ¤ì(€ÍÕµµ…Éä¹É•Á±…•¡¥±‘É•¸ ¤ì(€™½È¡½¹ÍÐm±…‰•°±Ù…±Õ•t½˜ml‹ªÊ3²zƒ®æ3®Npˆ±‘½Œ¹…µ•}‰Õ¥±‘t±l‹²‚®²ã¶fPˆ±±…ÍÍ1…‰•°¡ ¹±…ÍÌ¤¬ˆƒ
Ü€ˆ­ÍÁ•1…‰•°¡ ¹±…ÍÌ¬ˆ¼ˆ­ ¹ÍÁ•Œ¥t°(€€€€€l‹²Š²†Äˆ±‘¥ÍÁ±…åI…”¡À¹É…”üý ¹É…”¥t±l‹®ª§¶Fp¥±Ù°ˆ±Ô¹Ñ…É•Ð¹¥±•Ù•±t°(€€€€€l‹®2²ƒ²"`ˆ±À¹‘•Í¥É•‘}Ñ…É•ÑÍt±l‹²‚¶"°ƒ².sªÂ£²Ò ¤ˆ±À¹µ…á}Ñ¥µ•ut¥ì(€€€‘°¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰‘Ðˆ°ˆˆ±±…‰•°¤±‘•Í¥¹9½‘” ‰‘ˆ°ˆˆ±Í¡½Ü¡Ù…±Õ”¤¤¤ì(€ô(€½¹ÍÐÑ…±•¹Ðõ‘•Í¥¹9½‘” ‰‘ˆ¤±½Áäõ‘•Í¥¹9½‘” ‰‰ÕÑÑ½¸ˆ°‰‰Ñ¸Í•½¹‘…Éä½¹Ñ•áÐµ½Áäˆ°‹®Î×²
°ˆ¤í½Áä¹ÑåÁ”ô‰‰ÕÑÑ½¸ˆì(€½Áä¹‘¥Í…‰±•õÑåÁ•½˜À¹Ñ…±•¹ÑÌ„ôô‰ÍÑÉ¥¹œ‰ñð…À¹Ñ…±•¹ÑÌí½Áä¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ°‹²‚²z—®Bpƒ².“²‚pƒ¶*ç²Äƒ²öS®Npƒ®Î×²
°ˆ¤ì(€½¹ÍÐ½ÁåMÑ…ÑÕÌõ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰½¹Ñ•áÐµ½ÁäµÍÑ…ÑÕÌˆ¤í½ÁåMÑ…ÑÕÌ¹Í•ÑÑÑÉ¥‰ÕÑ” ‰É½±”ˆ°‰ÍÑ…ÑÕÌˆ¤ì(€½Áä¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±…Íå¹Œ ¤ôùíÑÉåí…Ý…¥Ð¹…Ù¥…Ñ½È¹±¥Á‰½…É¹ÝÉ¥Ñ•Q•áÐ¡À¹Ñ…±•¹ÑÌ¤í½ÁåMÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹®Î×²
°ƒ²f®Ž0ˆíõ…Ñ¡í½¹ÍÐÐõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰Ñ•áÑ…É•„ˆ¤íÐ¹Ù…±Õ”õÀ¹Ñ…±•¹ÑÌíÐ¹±…ÍÍ9…µ”ô‰½¹Ñ•áÐµ½Áäµ‰Õ™™•Èˆí‘½Õµ•¹Ð¹‰½‘ä¹…ÁÁ•¹¡Ð¤íÐ¹Í•±•Ð ¤íÑÉåí½ÁåMÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðõ‘½Õµ•¹Ð¹•á•½µµ…¹ ‰½Áäˆ¤ü‹®Î×²
°ƒ²f®Ž0ˆè‹®Î×²
°ƒ².“¶2 ˆíõ…Ñ¡í½ÁåMÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹®Î×²
°ƒ².“¶2 ˆíõ™¥¹…±±åíÐ¹É•µ½Ù” ¤í½Áä¹™½ÕÌ ¤íõõô¤ì(€Ñ…±•¹Ð¹…ÁÁ•¹¡½Áä±½ÁåMÑ…ÑÕÌ¤í‘°¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰‘Ðˆ°ˆˆ°‹¶*ç²Äƒ²öS®Npˆ¤±Ñ…±•¹Ð¤ì(€ÍÕµµ…Éä¹…ÁÁ•¹¡‘°¤íÍÕµµ…Éä¹¡¥‘‘•¸õ™…±Í”ì ‰‘•Í¥¸µ½¹Ñ•áÐµ‘•Ñ…¥±Ìˆ¤¹¡¥‘‘•¸õ™…±Í”ì(€€¼¼¥ÍÁ±…äÑ¡”…•ÁÑ•É•ÍÕ±ÐÌ…±±½…Ñ¥½¸¹•áÐÑ¼Ñ¡”Í…Ù•½¹‘¥Ñ¥½¸ÍÕµµ…Éä¸(€¥˜  ‰©½¥¹ÐµÉ•ÍÕ±Ðµ½ÁÑ¥½¹Ìˆ¤¥ÍÕµµ…Éä¹…™Ñ•È  ‰©½¥¹ÐµÉ•ÍÕ±Ðµ½ÁÑ¥½¹Ìˆ¤¤ì(€Í•Ñ¥½¸ ‹²êC®š·¶Ã
ß®ª§¶Fpˆ±l(€€€l‹²‚®²ã¶fPˆ±±…ÍÍ1…‰•°¡ ¹±…ÍÌ¤¬ˆƒ
Ü€ˆ­ÍÁ•1…‰•°¡ ¹±…ÍÌ¬ˆ¼ˆ­ ¹ÍÁ•Œ¥t°(€€€l‹²Š²†Äˆ±‘¥ÍÁ±…åI…”¡À¹É…”üý ¹É…”¥t°(€€€l‹®ª§¶Fp¥±Ù°ˆ±Ô¹Ñ…É•Ð¹¥±•Ù•±t±l‹²Ös²Š!5Xƒ²z®‚”ˆ±Ô¹Ñ…É•Ð¹™¥¹…±}Püü‹²zC®>d‰t°(€€€l‹®.£²vðƒ²*“¶¼ƒ²Ös®2 ƒ®æ²’Dˆ±Ô¹µ…á}Í¥¹±•}ÍÑ…Ñ}Á•É•¹Ðôõ¹Õ±°ý¹Õ±°éÔ¹µ…á}Í¥¹±•}ÍÑ…Ñ}Á•É•¹Ð¬ˆ”‰t°(€€€l‹ªÊ3²zƒ®æ3®Npˆ±‘½Œ¹…µ•}‰Õ¥±‘t±l‰M¥µÉ•Ù¥Í¥½¸ˆ±‘½Œ¹É•Ù¥Í¥½¹t°(€€€l‰9…Ñ¥Ù”ƒ®ÎÓªÎ€É•Ù¥Í¥½¸ˆ±‘½Œ¹Í¥µ}É•Á½ÉÑ•‘}É•Ù¥Í¥½¹t(€t¤ì(€½¹ÍÐ¥Ñ•µMÕµµ…ÉäõÉ½ÝÌôùÉÉ…ä¹¥ÍÉÉ…ä¡É½ÝÌ¤ü¡É½ÝÌ¹µ…À¡àôø¡Í±½Ñ9…µ•Ímà¹Í±½Ñuññà¹Í±½Ð¤¬(€€€€ˆ€Œˆ­à¹¥Ñ•µ}¥¬¡à¹¥±•Ù•°üˆƒ
Ü¥±Ù°€ˆ­à¹¥±•Ù•°èˆˆ¤¤¹©½¥¸ ˆ€¼€ˆ¥ñð‹®¾ã²ƒ¶tˆ¤é¹Õ±°ì(€½¹ÍÐ…•ÁÑ•õ…•ÁÑ•‘%¹ÁÕÑ¡½¥•I½ÝÌ¡‘½Œ¤ì(€¥˜¡…•ÁÑ•¥Í•Ñ¥½¸ ‹ªÒ²â„€Ç²"s²r²v`ƒ².“²‚pƒ².“¶Z$ƒ²z®‚”€£®Âs®>dƒ²vã²štƒ²V®.`¤ˆ±l(€€€€¸¸¹…•ÁÑ•±l‹²z—².tƒ®ÊS²rˆ°‹®ª².s²‚ƒ²z—².tƒ²b×²c®ž0ƒ¶fW²vàƒ
ÜƒªÎƒ²r€ƒ²z—².t¿®ÎÓ®#²*ƒ¶j£ªÎðƒ®¾ã®Ú®–`‰t(€t¤ì(€Í•Ñ¥½¸ ‹²
³²j§²z@ƒ²z—®æƒ²ƒ¶t€£²‚²z”ƒ²jS²Ê´¤ˆ±l(€€€l‹¶*ç²"c¶j£ªÎðƒ²z—®æˆ±¥Ñ•µMÕµµ…Éä¡Ô¹ÍÁ•¥…±}¥Ñ•µÌ¥t°(€€€l‹²z—².tƒ²‚s²zG²z—®æˆ±¥Ñ•µMÕµµ…Éä¡Ô¹•µ‰•±±¥Í¡µ•¹ÑÌ¥t°(€€€l‹ªâÃ®šƒ²‚²j¤ƒ²@ˆ±ÉÉ…ä¹¥ÍÉÉ…ä¡Ô¹½¥±}¡…¹‘Ì¤ýÔ¹½¥±}¡…¹‘Ì¹µ…À¡¬ôùÍ±½Ñ9…µ•Ím­uññ¬¤¹©½¥¸ ˆƒ
Ü€ˆ¥ñð‹®¾ã²
³²j¤ˆé¹Õ±±t(€t¤ì(€Í•Ñ¥½¸ ‹².“²‚pM¥µƒ²‚¶"³
ß²3®ª£¶J ƒ²z®‚”ˆ±l(€€€l‹²‚¶"°ƒ²rƒ¶bTˆ±À¹™¥¡Ñ}ÍÑå±•t±l‹®2²ƒ²"`ˆ±À¹‘•Í¥É•‘}Ñ…É•ÑÍt°(€€€l‹²‚¶"°ƒ².sªÂ£²Ò ¤ˆ±À¹µ…á}Ñ¥µ•t±l‹².sªÂƒ®Î®>dˆ±À¹Ù…Éå}½µ‰…Ñ}±•¹Ñ¡t°(€€€l‹².sªÂƒªÎƒ²‚Tˆ±À¹™¥á•‘}Ñ¥µ•t±l‹ªÎ×ªÊ§®2 ƒ®Ê¶Rˆ±À¹½ÁÑ¥µ…±}É…¥‘t°(€€€l‹ªâÃ®ÎàA0ˆ±À¹‘•™…Õ±Ñ}…Ñ¥½¹Ít°(€€€l‹²fã®Ú ƒ®ž#®‚”ƒ²Žó²zƒªÎ×ªâ$ˆ±Ál‰•áÑ•É¹…±}‰Õ™™Ì¹Á½½°‰ut°(€€€l‹²v3².tˆ±À¹™½½‘t±l‹²b²Vôˆ±À¹™±…Í­t°(€€€l‹²‚¶"°ƒ®²ó²Vôˆ±À¹Á½Ñ¥½¹t±l‹²šwªÂTƒ®Ž°ˆ±À¹…Õµ•¹Ñ…Ñ¥½¹t±l‹®²ÓªâÀƒªâÃ®šˆ±À¹Ñ•µÁ½É…Éå}•¹¡…¹Ñt°(€€€€¸¸¸¡‘½Œ¹…ÁÁ±¥•‘}Í•…Í½¹}µ½‘Õ±•Ìü¹±•¹Ñ ýmtéml‹²bÓ®.#²n ƒ²z—²p€£²vÓ²‚ƒ¶bW².t¤ˆ±À¹½µ¹¥Õµ}Ñ…±•¹ÑÍut¤(€t¤ì(€¥˜¡ÉÉ…ä¹¥ÍÉÉ…ä¡‘½Œ¹…ÁÁ±¥•‘}Í•…Í½¹}µ½‘Õ±•Ì¤˜™‘½Œ¹…ÁÁ±¥•‘}Í•…Í½¹}µ½‘Õ±•Ì¹±•¹Ñ ¤(€€€Í•Ñ¥½¸ ‹².s²š0ƒ¶*ç²"`ƒ²öc¶C²â€ƒ
Üƒ².“²‚pƒ².“¶Z$ƒ²z®‚”ˆ±‘½Œ¹…ÁÁ±¥•‘}Í•…Í½¹}µ½‘Õ±•Ì¹™±…Ñ5…À¡´ôø(€€€€€=‰©•Ð¹•¹ÑÉ¥•Ì¡´¹…ÍÍ¥¹µ•¹ÑÍññíô¤¹µ…À ¡m­•ä±Ù…±Õ•t¤ôùm´¹µ½‘Õ±•}­•ä¬ˆƒ
Ü€ˆ­­•ä±Ù…±Õ•t¤¹½¹…Ð (€€€€€€€´¹‘•™¥¹¥Ñ¥½¹}¥ü¹ÍÑ…ÉÑÍ]¥Ñ  ‰±½…±}¥¹ÁÕÑ|ˆ¤ýml‹²
³²j§²z@ƒ²‚W²v`ƒ²z®‚”ƒ
Ü!5Xˆ°‹ªâÃ²†Ðƒ²b#²
Àƒ²fàƒ²‚W²‚É…Ñ¥¹œƒ²ÚSªÂ ƒ²^²v0ƒªÂ²‚T€£®>®šôƒªÊ²štƒ²V®.`¤‰utémt¤¤¤ì(€Í•Ñ¥½¸ ‹².“²‚pƒ²z—®æƒ²z®‚”€£®ÎÓ²w
ß®ž#®Ú
ß²z—².tƒ²b×²`ƒ¶>³¶V ¤ˆ°(€€€ml‹¶.Ã²ZÐƒªÖ³²Äˆ±‘½Œ¹½¹™¥ÕÉ•‘}Ñ¥•É}Á¥••Ìü¹µ…À¡Ðôùì(€€€€€€½¹ÍÐ±¥¹”õ‘½Œ¹•ÅÕ¥Áµ•¹Ðü¹mÐ¹Í±½Ñtì(€€€€€€½¹ÍÐ½É¥¥¹…°õÑåÁ•½˜±¥¹”ôôô‰ÍÑÉ¥¹œˆý±¥¹”¹µ…Ñ  ¼ üéyð°¥É•‘¥É•Ñ•‘}‰…Í•}ÍÑ…ÑÌô¡lÄ´åulÀ´åt¨¤ üè±ð¤¼¤é¹Õ±°ì(€€€€€€É•ÑÕÉ¸€¡Í±½Ñ9…µ•ÍmÐ¹Í±½ÑuññÐ¹Í±½Ð¤¬ˆ€Œˆ­Ð¹¥Ñ•µ}¥¬(€€€€€€€€€¡½É¥¥¹…°üˆ€£²Ò'®žƒ®Î¶f`ƒ
Üƒ²nC®Îà€Œˆ­½É¥¥¹…±lÅt¬ˆ¤ˆèˆˆ¤ì(€€€€ô¤¹©½¥¸ ˆƒ
Ü€ˆ¤üý¹Õ±±t°(€€€€€¸¸¹=‰©•Ð¹•¹ÑÉ¥•Ì¡‘½Œ¹•ÅÕ¥Áµ•¹Ð¤¹µ…À ¡m¬±Ùt¤ôùl(€€€€€€¬ôôô‰ÑÉ¥¹­•ÐÄˆü‹²z—².ƒªÖ°€Äˆé¬ôôô‰ÑÉ¥¹­•ÐÈˆü‹²z—².ƒªÖ°€ÈˆéÍ±½Ñ9…µ•Ím­uññ¬±Ùt¥t¤ì(€½¹ÍÐÈõ‘½Œ¹ÕÍ•É}É•ÍÕ±Ð±‰•ÍÐõÈ¹½‰Í•ÉÙ•‘}™¥ÉÍÑ}¡½¥”ì(€½¹ÍÐ‰Õ‘•Ðõ‘½Œ¹Í…Ù•‘}‰Õ‘•Ñ}½¹Ñ•áÐì(€¥˜¡‰Õ‘•Ðü¹Í½ÕÉ”ôôô‰XÐÌÕ}	=U9}%91}M9I%=}9}AQ}IMU1Pˆ˜˜(€€€€l‰UQ=}%1Y0ˆ°‰59U1}%91}P‰t¹¥¹±Õ‘•Ì¡‰Õ‘•Ð¹µ½‘”¤˜˜(€€€€l‰‰…Í•}ˆ°‰™¥¹…±}Pˆ°‰(ˆ°‰ˆ°‰É•Í¥‘Õ…±}	}µ¥¹ÕÍ})}‰t¹•Ù•Éä¡¬ôø(€€€€€€9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡‰Õ‘•Ñm­t¤˜™‰Õ‘•Ñm­tøôÀ¤˜˜(€€€€‰Õ‘•Ð¹‰…Í•}ôôõÈ¹‰…Í•}˜™‰Õ‘•Ð¹™¥¹…±}PôôõÈ¹™¥¹…±}P˜˜(€€€€‰Õ‘•Ð¹É•Í¥‘Õ…±}	}µ¥¹ÕÍ})}­‰Õ‘•Ð¹(­‰Õ‘•Ð¹ôôõ‰Õ‘•Ð¹‰…Í•}˜˜(€€€€ÍÑ…Ñ=É‘•È¹•Ù•Éä ¡m­t¤ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡‰Õ‘•Ð¹™¥á•‘}<ü¹m­t¤˜˜(€€€€€€‰Õ‘•Ð¹™¥á•‘}=m­tøôÀ˜™‰Õ‘•Ð¹™¥á•‘}=m­tôôõÈ¹™¥á•‘}<ü¹m­t¤˜˜(€€€€‰Õ‘•Ð¹‰…Í•}­ÍÑ…Ñ=É‘•È¹É•‘Õ” ¡ÍÕ´±m­t¤ôùÍÕ´­‰Õ‘•Ð¹™¥á•‘}=m­t°À¤ôôõ‰Õ‘•Ð¹™¥¹…±}P¥ì(€€€½¹ÍÐ…ÕÑ¼õ‰Õ‘•Ð¹µ½‘”ôôô‰UQ=}%1Y0ˆì(€€€Í•Ñ¥½¸ ‹¶fW²‚W®Bpƒ²ã²`ƒ²b#²
ÀƒªÖ³²Äˆ±l(€€€€€l‹²b#²
ÀƒªâÃ²’ ˆ±…ÕÑ¼ü‹®ª§¶Fp¥±Ù°ƒ
Üƒ®2¶Fs²z—®æƒ²Âã²†Àƒ²b#²
Àˆè‹²
³²j§²z@ƒ²ž²‚Tƒ²Ös²ŠP‰t°(€€€€€m…ÕÑ¼ü‹²rƒ¶j ƒ²b#²
À€£®ž#®Ú ƒ¶>³¶V ¤ˆè‰(½ƒ²‚s²fàƒ²zS²^°€£².“²â„ƒ²V®.`¤ˆ±¹Õµ‰•È¡‰Õ‘•Ð¹É•Í¥‘Õ…±}	}µ¥¹ÕÍ})}¥t°(€€€€€l‹®ÎÓ²t(ˆ±¹Õµ‰•È¡‰Õ‘•Ð¹(¥t±l‹²b²Vôˆ±¹Õµ‰•È¡‰Õ‘•Ð¹¥t°(€€€€€l‹ªâÃ®Îàˆ±¹Õµ‰•È¡‰Õ‘•Ð¹‰…Í•}¥t°(€€€€€l‹ªâÃ®š<ˆ±¹Õµ‰•È¡ÍÑ…Ñ=É‘•È¹É•‘Õ” ¡ÍÕ´±m­t¤ôùÍÕ´­‰Õ‘•Ð¹™¥á•‘}=m­t°À¤¥t°(€€€€€l‹²Ös²ŠPˆ±¹Õµ‰•È¡‰Õ‘•Ð¹™¥¹…±}P¥t°(€€€€€l‹ªÞóªÆÀƒ®ÊS²rˆ±…ÕÑ¼ü‹²Âã²†À®*Pƒ®Âc²b³®šó®BpƒªÂK²vðƒ²"`ƒ²z#²v0ƒ
ÜƒªÖC²ÊÐƒ²z—®æ®Îƒ²Â£²vÐƒ®Â<½0ƒªÂs®Îƒ²"c²æ`ƒ®¾ã®Ú®š°ˆè(€€€€€€€€‹²"c®>dS²^C²p?®–ðƒ¶Vpƒ®Ê ƒ²‚s²fã¶Vpƒ
Üƒ².“²â„ƒ®bC®*Pƒ²ÚSªÂ ƒªÂ²
Àƒ²V®.`‰t(€€€t¤ì(€ô(€€¼¼Q¡¥Ì¥ÌÍ…Ù•É••¥ÁÐ•Ù¥‘•¹”°¹½ÐÑ¡”ÕÉÉ•¹Ð‘É…™Ð½È„¹•Ü(€€¼¼‰É½ÝÍ•ÈµÍ¥‘”‰Õ‘•Ð¸-••ÀÁ½±¥äP…¹…ÑÕ…°ÍÑ…Ñ¥Œ¥¹ÁÕÐ‘¥ÍÑ¥¹Ð¸(€½¹ÍÐ•áÑ•É¹…°õ‘½Œ¹•áÑ•É¹…±}ÑÉ¥¹­•ÑÌ±½µ‰¥¹•õ‘½Œ¹¹…Ñ¥Ù•}ÍÑ…Ñ¥}É…Ñ¥¹}¥¹±Õ‘¥¹}­¹½Ý¹}ÑÉ¥¹­•ÑÌì(€¥˜¡•áÑ•É¹…°ü¹½ÕÑÍ¥‘•}PôôõÑÉÕ”˜™ÉÉ…ä¹¥ÍÉÉ…ä¡•áÑ•É¹…°¹Í±½ÑÌ¤˜™•áÑ•É¹…°¹Í±½ÑÌ¹±•¹Ñ ôôôÈ˜˜(€€€€l‰ÑÉ¥¹­•ÐÄˆ°‰ÑÉ¥¹­•ÐÈ‰t¹•Ù•Éä¡Í±½Ðôù•áÑ•É¹…°¹Í±½ÑÌ¹™¥±Ñ•È¡àôùàü¹Í±½ÐôôõÍ±½Ð¤¹±•¹Ñ ôôôÄ¤˜˜(€€€€•áÑ•É¹…°¹Í±½ÑÌ¹•Ù•Éä¡àôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡à¹¥Ñ•µ}¥¤˜™à¹¥Ñ•µ}¥øÀ˜˜(€€€€€€€¡à¹½‰Í•ÉÙ•‘}Ù•Ñ½Èôôõ¹Õ±±ññÍÑ…Ñ=É‘•È¹•Ù•Éä ¡m­t¤ôø(€€€€€€€€9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡à¹½‰Í•ÉÙ•‘}Ù•Ñ½Èü¹m­t¤˜™à¹½‰Í•ÉÙ•‘}Ù•Ñ½Ém­tøôÀ¤¤¤˜˜(€€€€ÉÉ…ä¹¥ÍÉÉ…ä¡•áÑ•É¹…°¹Õ¹­¹½Ý¹}Í±½ÑÌ¤˜˜(€€€€l‰ÑÉ¥¹­•ÐÄˆ°‰ÑÉ¥¹­•ÐÈ‰t¹•Ù•Éä¡Í±½Ðôù•áÑ•É¹…°¹Õ¹­¹½Ý¹}Í±½ÑÌ¹¥¹±Õ‘•Ì¡Í±½Ð¤ôôô(€€€€€€€¡•áÑ•É¹…°¹Í±½ÑÌ¹™¥¹¡àôùà¹Í±½ÐôôõÍ±½Ð¤¹½‰Í•ÉÙ•‘}Ù•Ñ½Èôôõ¹Õ±°¤¤˜˜(€€€€•áÑ•É¹…°¹Õ¹­¹½Ý¹}Í±½ÑÌ¹±•¹Ñ ôôõ•áÑ•É¹…°¹Í±½ÑÌ¹™¥±Ñ•È¡àôùà¹½‰Í•ÉÙ•‘}Ù•Ñ½Èôôõ¹Õ±°¤¹±•¹Ñ ˜˜(€€€€ÍÑ…Ñ=É‘•È¹•Ù•Éä ¡m­t¤ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡•áÑ•É¹…°¹­¹½Ý¹}Ù•Ñ½Èü¹m­t¤˜˜(€€€€€€•áÑ•É¹…°¹­¹½Ý¹}Ù•Ñ½Ém­tøôÀ˜™•áÑ•É¹…°¹­¹½Ý¹}Ù•Ñ½Ém­tôôô(€€€€€€€€•áÑ•É¹…°¹Í±½ÑÌ¹É•‘Õ” ¡ÍÕ´±à¤ôùÍÕ´¬¡à¹½‰Í•ÉÙ•‘}Ù•Ñ½Èü¹m­tüüÀ¤°À¤˜˜(€€€€€€9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡½µ‰¥¹•ü¹m­t¤˜™½µ‰¥¹•‘m­tôôô(€€€€€€€€‰•ÍÐ¹…‰Í½±ÕÑ•}É…Ñ¥¹}Qm­t­•áÑ•É¹…°¹­¹½Ý¹}Ù•Ñ½Ém­t¤¥ì(€€€½¹ÍÐ™½Éµ…ÑY•Ñ½ÈõØôùÍÑ…Ñ=É‘•È¹™¥±Ñ•È ¡m­t¤ôùÙm­tøÀ¤¹µ…À ¡m¬±±…‰•±t¤ôø(€€€€€±…‰•°¬ˆ€ˆ­¹Õµ‰•È¡Ùm­t¤¤¹©½¥¸ ˆƒ
Ü€ˆ¥ñð‹®Ú®–c®Bp!5X€Àˆì(€€€Í•Ñ¥½¸ ‹²z—².ƒªÖ°ƒªÎƒ²‚Tƒ²*“¶¼ƒ
ÜPƒ²fã®Ú ˆ±l(€€€€€€¸¸¹l‰ÑÉ¥¹­•ÐÄˆ°‰ÑÉ¥¹­•ÐÈ‰t¹µ…À ¡Í±½Ð±¤¤ôùì(€€€€€€€½¹ÍÐÉ½Üõ•áÑ•É¹…°¹Í±½ÑÌ¹™¥¹¡àôùà¹Í±½ÐôôõÍ±½Ð¤ì(€€€€€€€É•ÑÕÉ¸l‹²z—².ƒªÖ°€ˆ¬¡¤¬Ä¤¬ˆƒ
Ü€Œˆ­É½Ü¹¥Ñ•µ}¥±É½Ü¹½‰Í•ÉÙ•‘}Ù•Ñ½Èôôõ¹Õ±°ü(€€€€€€€€€€‹²‚W²‚ƒ²*“¶¼ƒ®¾ã¶fW²‚Tƒ
Üƒ²ÚSªÂ ƒ®Âc²bƒ²^²v0ˆé™½Éµ…ÑY•Ñ½È¡É½Ü¹½‰Í•ÉÙ•‘}Ù•Ñ½È¥tì(€€€€€ô¤°(€€€€€l‹¶fW²vã®Bpƒ²fã®Ú ƒªÎƒ²‚W²æ`ˆ±™½Éµ…ÑY•Ñ½È¡•áÑ•É¹…°¹­¹½Ý¹}Ù•Ñ½È¥t°(€€€€€l‹²‚W²‚ƒ²z®‚”ƒ¶V§ªÎ€£¶fW²vã®Úƒ¶>³¶V ¤ˆ±¹Õµ‰•È¡ÍÑ…Ñ=É‘•È¹É•‘Õ” ¡ÍÕ´±m­t¤ôùÍÕ´­½µ‰¥¹•‘m­t°À¤¥t°(€€€€€l‹ªÞóªÆÀƒ®ÊS²rˆ±•áÑ•É¹…°¹Õ¹­¹½Ý¹}Í±½ÑÌ¹±•¹Ñ ü(€€€€€€€€‹®¾ã¶fW²‚Tƒ¶V·®ª§²v ƒ².“²‚p€Ã²vƒ²vc®¾ã¶Vc²ž ƒ²V+²v0ƒ
Üƒ²
³²j§²z@S®*PƒªÞã®2®†pˆè(€€€€€€€€‹²êC².s²^@ƒ®Ú®–c®Bpƒ²‚W²‚É…Ñ¥¹Ÿ®ž0ƒ¶>³¶V ƒ
Üƒ²
³²j§²z@Pƒ®Â<ƒ¶j£ªÎðƒªÎ²
ÃªÎðƒ®ÎªÂp‰t(€€€t¤ì(€ô(€Í•Ñ¥½¸ ‹ªÒ²â„€Ç²"s²rƒ².“¶Z$ƒªâÃ®†tˆ±l(€€€l‹²Ös²Š!5Xˆ±¹Õµ‰•È¡È¹™¥¹…±}P¥t±l‹ªâÃ®Îàˆ±¹Õµ‰•È¡È¹‰…Í•}¥t°(€€€€¸¸¹ÍÑ…Ñ=É‘•È¹µ…À ¡m¬±±…‰•±t¤ôùm±…‰•°±¹Õµ‰•È¡‰•ÍÐ¹…‰Í½±ÕÑ•}É…Ñ¥¹}Qm­t¤¬(€€€€€€ˆ€ ˆ­¹Õµ‰•È¡‰•ÍÐ¹Á•É•¹Ñ}½™}™¥¹…±}Qm­t°È¤¬ˆ”¤‰t¤°(€€€l‰¥Ñ•É…Ñ¥½¹Ìˆ±‘½Œ¹…¹‘¥‘…Ñ”¹¥Ñ•É…Ñ¥½¹Ít±l‹².“²‚pALƒ²c¶R0ˆ±‘½Œ¹…¹‘¥‘…Ñ”¹Í…µÁ±•Ít°(€€€l‹®"²‚AL9…Ñ¥Ù”ƒ¶bã²Úpˆ±‘½Œ¹¹…Ñ¥Ù•}…±±Í}ÕµÕ±…Ñ¥Ù•t°(€€€l‰ALˆ±¹Õµ‰•È¡‰•ÍÐ¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸°Ä¥t±l‰M4ˆ±¹Õµ‰•È¡‰•ÍÐ¹Í¥µ}Í•´°È¥t(€t¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸±½…‘I•ÍÕ±Ñ½¹Ñ•áÐ ¥ì(€½¹ÍÐ­•äõÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•ä±¥õÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¹ññÍÑ…Ñ”¹Í•ÍÍ¥½¸ì(€½¹ÍÐ¡¥ÍÑ½É¥…°õ	½½±•…¸¡ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸¤ì(€¥˜ …­•åñð ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸¥É•ÑÕÉ¸ì(€½¹ÍÐ•Á½ õÍÑ…Ñ”¹Á½±±Á½ ì(€½¹ÍÐ‰ÕÑÑ½¸ô ‰É•ÍÕ±Ðµ½¹Ñ•áÐµ±½…ˆ¤±ÍÑ…ÑÕÌô ‰É•ÍÕ±Ðµ½¹Ñ•áÐµÍÑ…ÑÕÌˆ¤ì(€¥˜¡‰ÕÑÑ½¸¹‘¥Í…‰±•¥É•ÑÕÉ¸ì(€½¹ÍÐÉ•ÅÕ•ÍÐõÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑI•ÅÕ•ÍÐô¡ÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑI•ÅÕ•ÍÑñðÀ¤¬Äì(€½¹ÍÐÍ…µ•I•ÅÕ•ÍÐô ¤ôùÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑI•ÅÕ•ÍÐôôõÉ•ÅÕ•ÍÐ˜˜(€€€€¡ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¹ññÍÑ…Ñ”¹Í•ÍÍ¥½¸¤ôôõ¥˜™ÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•äôôõ­•äì(€½¹ÍÐÕÉÉ•¹Ðô ¤ôùÍ…µ•I•ÅÕ•ÍÐ ¤˜˜¡¡¥ÍÑ½É¥…±ññÍÑ…Ñ”¹Á½±±Á½ ôôõ•Á½ ¤˜˜„ ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸ì(€‰ÕÑÑ½¸¹‘¥Í…‰±•õÑÉÕ”íÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²‚²z—®BpƒªÒ²â„ƒªâÃ®†tƒ¶fW²vàƒ²’GŠ˜ˆì(€ÑÉåì(€€€½¹ÍÐ‘½Œõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­¥¬ˆ½±½¹ÉÕ¸½É•ÍÕ±Ðµ½¹Ñ•áÐˆ¤ì(€€€¥˜ …ÕÉÉ•¹Ð ¤¥É•ÑÕÉ¸ì(€€€¥˜¡‘½Œ¹Í¡•µ„„ôô‰ØäÔå}Í…Ù•‘}É•ÍÕ±Ñ}½¹Ñ•áÑ}ØÄ‰ñð(€€€€€€É•ÍÕ±Ñ½¹Ñ•áÑ-•ä¡‘½Œ¤„ôõ­•ä¤(€€€€€Ñ¡É½ÜÉÉ½È ‰XäÔå}IMU1Q}=9QaQ}!9ˆ¤ì(€€€É•¹‘•ÉI•ÍÕ±Ñ½¹Ñ•áÐ¡‘½Œ¤ì(€€€½¹ÍÐ•áÁ½ÉÑ…‰±”ô½ym„µ˜À´åuìØÑô¼¹Ñ•ÍÐ¡‘½Œ¹…¹‘¥‘…Ñ”ü¹…Í•}­•åñðˆˆ¤˜˜(€€€€€9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡‘½Œ¹¹…Ñ¥Ù•}…±±Í}ÕµÕ±…Ñ¥Ù”¤ì(€€€ÍÑ…Ñ”¹É•ÍÕ±ÑáÁ½ÉÑM•±•Ñ¥½¸õ•áÁ½ÉÑ…‰±”ýí…Í•-•äé‘½Œ¹…¹‘¥‘…Ñ”¹…Í•}­•ä°(€€€€€¹…Ñ¥Ù•…±±Ìé‘½Œ¹¹…Ñ¥Ù•}…±±Í}ÕµÕ±…Ñ¥Ù•ôé¹Õ±°ì(€€€€ ‰É•ÍÕ±Ðµ‰•ÍÐµ•áÁ½ÉÐˆ¤¹¡¥‘‘•¸ô…•áÁ½ÉÑ…‰±”ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðôˆˆí‰ÕÑÑ½¸¹¡¥‘‘•¸õÑÉÕ”ì(€€€Ù½¥‘•Í¥¹M…Ù•‘½¹Ñ•áÑ%½¹Ì¡‘½Œ±¥±ÕÉÉ•¹Ð¤ì(€õ…Ñ ¡•ÉÉ½È¥ì(€€€¥˜ …ÕÉÉ•¹Ð ¤¥É•ÑÕÉ¸ì(€€€€ ‰É•ÍÕ±Ðµ½¹Ñ•áÐµÉ½ÝÌˆ¤¹É•Á±…•¡¥±‘É•¸ ¤ì(€€€€¼¼Q¡”…•ÁÑ•É•ÍÕ±Ð…¸ÍÑ¥±°½¹Ñ…¥¸…±±½…Ñ¥½¸•Ù¥‘•¹”Ý¡•¸Ñ¡”(€€€€¼¼¥¹‘•Á•¹‘•¹Ð‘•Ñ…¥±•µ½¹Ñ•áÐÉ•ÅÕ•ÍÐ™…¥±Ì¸¼¹½Ð¡¥‘”Ñ¡…Ð•Ù¥‘•¹”¸(€€€¥˜  ‰©½¥¹ÐµÉ•ÍÕ±Ðµ½ÁÑ¥½¹Ìˆ¤¤ ‰É•ÍÕ±Ðµ½¹Ñ•áÐˆ¤¹‰•™½É”  ‰©½¥¹ÐµÉ•ÍÕ±Ðµ½ÁÑ¥½¹Ìˆ¤¤ì(€€€€ ‰‘•Í¥¸µ½¹Ñ•áÐµÍÕµµ…Éäˆ¤¹É•Á±…•¡¥±‘É•¸ ¤ì ‰‘•Í¥¸µ½¹Ñ•áÐµÍÕµµ…Éäˆ¤¹¡¥‘‘•¸õÑÉÕ”ì ‰‘•Í¥¸µ½¹Ñ•áÐµ‘•Ñ…¥±Ìˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€€€ÍÑ…Ñ”¹É•ÍÕ±ÑáÁ½ÉÑM•±•Ñ¥½¸õ¹Õ±°ì ‰É•ÍÕ±Ðµ‰•ÍÐµ•áÁ½ÉÐˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹².“¶Z$ƒ²†ÃªÆÓ²vƒ¶fW²vã¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ˆí‰ÕÑÑ½¸¹¡¥‘‘•¸õ™…±Í”ì(€õ™¥¹…±±åí¥˜¡Í…µ•I•ÅÕ•ÍÐ ¤¥í‰ÕÑÑ½¸¹‘¥Í…‰±•õ™…±Í”í¥˜ …ÕÉÉ•¹Ð ¤˜˜ ‰‘•Í¥¸µ½¹Ñ•áÐµÍÕµµ…Éäˆ¤¹¡¥‘‘•¸¥íÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹².“¶Z$ƒ²†ÃªÆÓ²vƒ®.“².pƒ¶fW²vã¶V€ƒ²"`ƒ²z#²*×®.#®.¸ˆí‰ÕÑÑ½¸¹¡¥‘‘•¸õ™…±Í”íõõô)ô)…Íå¹Œ™Õ¹Ñ¥½¸•áÁ½ÉÑ	•ÍÑI•ÍÕ±Ð ¥ì(€½¹ÍÐ­•äõÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•ä±¥õÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¹ññÍÑ…Ñ”¹Í•ÍÍ¥½¸ì(€½¹ÍÐÍ•±•Ñ¥½¸õÍÑ…Ñ”¹É•ÍÕ±ÑáÁ½ÉÑM•±•Ñ¥½¸ì(€½¹ÍÐ‰ÕÑÑ½¸ô ‰É•ÍÕ±Ðµ‰•ÍÐµ•áÁ½ÉÐˆ¤±ÍÑ…ÑÕÌô ‰É•ÍÕ±Ðµ•áÁ½ÉÐµÍÑ…ÑÕÌˆ¤ì(€¥˜ …­•åñð…Í•±•Ñ¥½¹ññ‰ÕÑÑ½¸¹¡¥‘‘•¹ññ‰ÕÑÑ½¸¹‘¥Í…‰±•¥É•ÑÕÉ¸ì(€½¹ÍÐÉ•ÅÕ•ÍÐõÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑI•ÅÕ•ÍÐì(€½¹ÍÐÕÉÉ•¹Ðô ¤ôùÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑI•ÅÕ•ÍÐôôõÉ•ÅÕ•ÍÐ˜™ÍÑ…Ñ”¹É•ÍÕ±Ñ½¹Ñ•áÑ-•äôôõ­•ä˜˜(€€€€¡ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¹ññÍÑ…Ñ”¹Í•ÍÍ¥½¸¤ôôõ¥˜™ÍÑ…Ñ”¹É•ÍÕ±ÑáÁ½ÉÑM•±•Ñ¥½¸ôôõÍ•±•Ñ¥½¸ì(€‰ÕÑÑ½¸¹‘¥Í…‰±•õÑÉÕ”íÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²‚²z—®Bp€Ç²"s²rƒªâÃ®†tƒ¶fW²vàƒ²’GŠ˜ˆì(€ÑÉåì(€€€½¹ÍÐÅÕ•Éäõ¹•ÜUI1M•…É¡A…É…µÌ¡í…Í•}­•äéÍ•±•Ñ¥½¸¹…Í•-•ä±¹…Ñ¥Ù•}…±±ÌéMÑÉ¥¹œ¡Í•±•Ñ¥½¸¹¹…Ñ¥Ù•…±±Ì¥ô¤ì(€€€½¹ÍÐÉ•ÍÁ½¹Í”õ…Ý…¥Ð™•Ñ  ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­¥¬ˆ½±½¹ÉÕ¸½•áÁ½ÉÐµ‰•ÍÐüˆ­ÅÕ•Éä°(€€€€€í¡•…‘•ÉÌéì‰•ÁÐˆè‰…ÁÁ±¥…Ñ¥½¸½é¥Àˆ°‰àµÍ¥µŒµ±½…°µÑ½­•¸ˆéÍÑ…Ñ”¹Ñ½­•¹ô±…¡”è‰¹¼µÍÑ½É”ˆ±É•‘•¹Ñ¥…±Ìè‰Í…µ”µ½É¥¥¸‰ô¤ì(€€€¥˜ …É•ÍÁ½¹Í”¹½¬¥ì(€€€€€±•Ð½‘”ôˆˆíÑÉåí½‘”ô¡…Ý…¥ÐÉ•ÍÁ½¹Í”¹©Í½¸ ¤¤ü¹‘•Ñ…¥°ü¹½‘”íõ…Ñ¡íô(€€€€€Ñ¡É½ÜÉÉ½È¡½‘•ñð‰IMU1Q}aA=IQ}%1ˆ¤ì(€€€ô(€€€¥˜ …É•ÍÁ½¹Í”¹¡•…‘•ÉÌ¹•Ð ‰½¹Ñ•¹ÐµÑåÁ”ˆ¤ü¹ÍÑ…ÉÑÍ]¥Ñ  ‰…ÁÁ±¥…Ñ¥½¸½é¥Àˆ¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‰IMU1Q}aA=IQ}%1ˆ¤ì(€€€½¹ÍÐ‰±½ˆõ…Ý…¥ÐÉ•ÍÁ½¹Í”¹‰±½ˆ ¤ì(€€€¥˜ …ÕÉÉ•¹Ð ¤¥É•ÑÕÉ¸ì(€€€½¹ÍÐÕÉ°õUI0¹É•…Ñ•=‰©•ÑUI0¡‰±½ˆ¤±±¥¹¬õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰„ˆ¤ì(€€€ÑÉåí±¥¹¬¹¡É•˜õÕÉ°í±¥¹¬¹‘½Ý¹±½…ô‰MM™¥¹‘½ÕÐ´ˆ­¥¬ˆµ‰•ÍÐ¹é¥Àˆì(€€€€€‘½Õµ•¹Ð¹‰½‘ä¹…ÁÁ•¹‘¡¥±¡±¥¹¬¤í±¥¹¬¹±¥¬ ¤íô(€€€™¥¹…±±åí±¥¹¬¹É•µ½Ù” ¤íÍ•ÑQ¥µ•½ÕÐ  ¤ôùUI0¹É•Ù½­•=‰©•ÑUI0¡ÕÉ°¤°ÄÀÀÀ¤íô(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹®.“²jÓ®†s®Npƒ²jS²Ê´ƒ²f®Ž0ƒ
Üƒ²nC®Îã²^C®*Pƒ²êC®š·¶Àƒ²‚W®ÎÓ²f ƒ®†s²î°ƒªÊ÷®†sªÂ ƒ¶>³¶V£®B€ƒ²"`ƒ²z#²*×®.#®.¸ˆì(€õ…Ñ ¡•ÉÉ½È¥ì(€€€¥˜ …ÕÉÉ•¹Ð ¤¥É•ÑÕÉ¸ì(€€€½¹ÍÐµ•ÍÍ…•ÌõíIMU1Q}aA=IQ}IU99%9è‹².“¶Z$ƒ²Š®Ž0ƒ¶nƒ®.“².pƒ²‚²z—¶VÐƒ²Žó²ã²jP¸ˆ°(€€€€€XäÔå}IMU1Q}=9QaQ}!9è‹ªÊÃªÎóªÂ ƒ®ÎªÊ÷®Bc²^#²*×®.#®.¸ƒ²Ös².€ƒªÊÃªÎó®–ðƒ®.“².pƒ¶fW²vã¶VÐƒ²Žó²ã²jP¸ˆ°(€€€€€IMU1Q}aA=IQ}9Q%Y}5%MM%9è‹²‚²z—®BpM¥µ)M=8ËªÂ ƒ²^²*×®.#®.¸ˆ°(€€€€€IMU1Q}aA=IQ}9Q%Y}!M!}5%M5Q è‹²‚²z—®Bp)M=8ËªÂ ƒ²nC®z`ƒªâÃ®†wªÎðƒ²vó²æc¶Vc²ž ƒ²V+²*×®.#®.¸ˆ°(€€€€€IMU1Q}aA=IQ}M%i}1%5%Pè‹²‚²z—®Bp)M=8ËªÂ ƒ®
Ó®ÎÓ®
ÓªâÀƒ¶³ªâÀƒ¶Vs®>®–ðƒ²Ò#ªÎó¶V§®.#®.¸‰ôì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðõµ•ÍÍ…•Ím•ÉÉ½È¹µ•ÍÍ…•uñð‹²‚²z—®BpƒªâÃ®†w²vƒ®
Ó®ÎÓ®
ðƒ²"`ƒ²^²*×®.#®.¸ˆì(€õ™¥¹…±±åí¥˜¡ÕÉÉ•¹Ð ¤¥‰ÕÑÑ½¸¹‘¥Í…‰±•õ™…±Í”íô)ô(¼¼I•…µ½¹±äÁÉ•Í•¹Ñ…Ñ¥½¸…¡”è•á…ÐÍ…Ù•¥¹ÍÑ…±°¥‘•¹Ñ¥Ñä°¹½Ð‘É…™Ð¸)½¹ÍÐ‘•Í¥¹½¹Ñ•áÑ5•‘¥……¡”õ¹•Ü5…À ¤ì)…Íå¹Œ™Õ¹Ñ¥½¸‘•Í¥¹M…Ù•‘½¹Ñ•áÑ%½¹Ì¡‘½Œ±¥±ÕÉÉ•¹Ð¥ì(€½¹ÍÐÉ½½Ðô ‰‘•Í¥¸µ½¹Ñ•áÐµ¥½¹Ìˆ¤ì(€½¹ÍÐÀõ‘½Œ¹ÁÉ½™¥±•}Í•ÑÑ¥¹Ì±Ôõ‘½Œ¹ÕÍ•Èì(€½¹ÍÐÉ½ÝÌõmí±…‰•°è‹²b²Vôˆ±Ñ½­•¸éÀ¹™±…Í­ô±í±…‰•°è‹²‚¶"°ƒ®²ó²Vôˆ±Ñ½­•¸éÀ¹Á½Ñ¥½¹ô±í±…‰•°è‹®²ÓªâÀƒªâÃ®šˆ±Ñ½­•¸éÀ¹Ñ•µÁ½É…Éå}•¹¡…¹Ñõtì(€½¹ÍÐ¥Ñ•µ%õàôùì(€€€½¹ÍÐ±¥¹”õ‘½Œ¹•ÅÕ¥Áµ•¹Ðü¹mà¹Í±½Ñtí¥˜¡ÑåÁ•½˜±¥¹”„ôô‰ÍÑÉ¥¹œˆ¥É•ÑÕÉ¸¹Õ±°ì(€€€½¹ÍÐ´õ±¥¹”¹µ…Ñ  ¼ üéyð°¥¥ô¡lÄ´åulÀ´åt¨¤ üè±ð¤¼¤ì(€€€¥˜¡´˜™9Õµ‰•È¡µlÅt¤ôôõà¹¥Ñ•µ}¥¥É•ÑÕÉ¸à¹¥Ñ•µ}¥ì(€€€½¹ÍÐÉ•‘¥É•Ñ•õ±¥¹”¹µ…Ñ  ¼ üéyð°¥É•‘¥É•Ñ•‘}‰…Í•}ÍÑ…ÑÌô¡lÄ´åulÀ´åt¨¤ üè±ð¤¼¤ì(€€€€¼¼UÍ”Ñ¡”Í•±•Ñ•ÍÁ•¥…°Í½ÕÉ”¥½¸½¹±äÝ¡•¸Ñ¡”…•ÁÑ•ÁÉ½™¥±”(€€€€¼¼•áÁ±¥¥Ñ±äÉ•‘¥É•ÑÌÑ¡…Ð¥Ñ•´¥¹Ñ¼Ñ¡”…ÑÕ…°½¹™¥ÕÉ•Ñ¥•ÈÍ±½Ð¸(€€€¥˜¡´˜™É•‘¥É•Ñ•˜™9Õµ‰•È¡É•‘¥É•Ñ•‘lÅt¤ôôõà¹¥Ñ•µ}¥˜˜(€€€€€€‘½Œ¹½¹™¥ÕÉ•‘}Ñ¥•É}Á¥••Ìü¹Í½µ”¡ÐôùÐ¹Í±½Ðôôõà¹Í±½Ð˜™Ð¹¥Ñ•µ}¥ôôõ9Õµ‰•È¡µlÅt¤¤¥É•ÑÕÉ¸à¹¥Ñ•µ}¥ì(€€€É•ÑÕÉ¸¹Õ±°ì(€ôì(€½¹ÍÐÉ½ÕÁÌõmí±…‰•°è‹²3®ª£¶J ˆ±¥Ñ•µÌéÉ½ÝÍô±í±…‰•°è‹²z—².ƒªÖ°ˆ±¥Ñ•µÌè¡Ô¹ÑÉ¥¹­•ÑÍññmt¤¹µ…À¡àôø¡í±…‰•°éÍ±½Ñ9…µ•Ímà¹Í±½Ñuññà¹Í±½Ð±¥é¥Ñ•µ%¡à¥ô¤¥ô±í±…‰•°è‹¶*ç²"c¶j£ªÎðˆ±¥Ñ•µÌè¡Ô¹ÍÁ•¥…±}¥Ñ•µÍññmt¤¹µ…À¡àôø¡í±…‰•°éÍ±½Ñ9…µ•Ímà¹Í±½Ñuññà¹Í±½Ð±¥é¥Ñ•µ%¡à¥ô¤¥õtì(€™Õ¹Ñ¥½¸‘É…Ü¡µ•‘¥„¥í¥˜ …ÕÉÉ•¹Ð ¤¥É•ÑÕÉ¸íÉ½½Ð¹É•Á±…•¡¥±‘É•¸ ¤íÉ½½Ð¹¡¥‘‘•¸õ™…±Í”ì(€€€™½È¡½¹ÍÐÉ½ÕÀ½˜É½ÕÁÌ¥í½¹ÍÐ±¥¹”õ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰½¹Ñ•áÐµ¥½¸µÉ½Üˆ¤±±…‰•°õ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰½¹Ñ•áÐµ¥½¸µ±…‰•°ˆ±É½ÕÀ¹±…‰•°¤±¥Ñ•µÌõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰½¹Ñ•áÐµ¥½¸µ¥Ñ•µÌˆ¤í±¥¹”¹…ÁÁ•¹¡±…‰•°±¥Ñ•µÌ¤ì(€€€€€¥˜ …É½ÕÀ¹¥Ñ•µÌ¹±•¹Ñ ¥¥Ñ•µÌ¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰¡¥¹Ðˆ°‹®¾ã²ƒ¶tˆ¤¤ì(€€€€€™½È¡½¹ÍÐà½˜É½ÕÀ¹¥Ñ•µÌ¥í½¹ÍÐ¹…µ”õµ•‘¥„ü¹¡½¥•}¹…µ•Í}­¼ü¹mà¹¥‘uññµ•‘¥„ü¹¹…µ•Í}­¼ü¹mà¹¥‘uññà¹Ñ½­•¹ñð¡à¹¥ü‰%Ñ•µ%€ˆ­à¹¥è‹ªâÃ®†tƒ²^²v0ˆ¤±ÍÉŒõµ•‘¥„ü¹¥½¹Ìü¹mà¹¥‘uññµ•‘¥„ü¹¡½¥•}¥½¹Ìü¹mà¹¥‘tì(€€€€€€€½¹ÍÐ‰½àõ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰½¹Ñ•áÐµ¥½¸ˆ¤í‰½à¹Ñ¥Ñ±”õà¹±…‰•°¬ˆƒ
Ü€ˆ­¹…µ”í‰½à¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ±‰½à¹Ñ¥Ñ±”¤í‰½à¹Ñ…‰%¹‘•àôÀì(€€€€€€€¥˜¡ÑåÁ•½˜ÍÉŒôôô‰ÍÑÉ¥¹œˆ˜˜½y¡ÑÑÁÌép½p½É•¹‘•Ép¹Ý½É±‘½™Ý…ÉÉ…™Ñp¹½µp½m„µéuìÉõp½¥½¹Íp¼ üèÄáðÌÙðÔÙðØÑðÄÈà¥p½m„µèÀ´å|¼µt­p¸ üé©ÁñÁ¹ñÝ•‰À¤¼¹Ñ•ÍÐ¡ÍÉŒ¤¥í½¹ÍÐ¥µœõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰¥µœˆ¤í¥µœ¹…±Ðõ‰½à¹Ñ¥Ñ±”í¥µœ¹É•™•ÉÉ•ÉA½±¥äô‰¹¼µÉ•™•ÉÉ•Èˆí¥µœ¹ÍÉŒõÍÉŒí¥µœ¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰•ÉÉ½Èˆ° ¤ôùí‰½à¹É•Á±…•¡¥±‘É•¸ ˆüˆ¤íô±í½¹”éÑÉÕ•ô¤í‰½à¹…ÁÁ•¹¡¥µœ¤íõ•±Í”‰½à¹Ñ•áÑ½¹Ñ•¹Ðõà¹Ñ½­•¸ôôô‰‘¥Í…‰±•ˆü‹ŠLˆèˆüˆì(€€€€€€€¥Ñ•µÌ¹…ÁÁ•¹¡‰½à¤ì(€€€€€õÉ½½Ð¹…ÁÁ•¹¡±¥¹”¤ì(€€€ô(€ô(€‘É…Ü¡¹Õ±°¤ì(€ÑÉåì(€€€½¹ÍÐ¥¹ÁÕÑÌõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­¥¬ˆ½¥¹ÁÕÑÌˆ¤ì(€€€¥˜ …ÕÉÉ•¹Ð ¥ññ¥¹ÁÕÑÌ¹Í•ÍÍ¥½¹}¥„ôõ¥‘ññ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}Í•…Í½¹}…µ•}‰Õ¥±„ôõ‘½Œ¹…µ•}‰Õ¥±‘ññ¥¹ÁÕÑÌ¹ÕÍ•Èü¹Ñ…É•Ðü¹¥±•Ù•°„ôõÔ¹Ñ…É•Ð¹¥±•Ù•±ñð„½x¡m„µ˜À´åuìØÑô¤¼¹Ñ•ÍÐ¡¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔÙñðˆˆ¤¥É•ÑÕÉ¸ì(€€€½¹ÍÐÁ…É…µÌõ¹•ÜUI1M•…É¡A…É…µÌ¡í…µ•}‰Õ¥±é‘½Œ¹…µ•}‰Õ¥±±Ñ…É•Ñ}¥±•Ù•°éMÑÉ¥¹œ¡Ô¹Ñ…É•Ð¹¥±•Ù•°¤±¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØé¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔÙô¤ì(€€€½¹ÍÐ­•äõÁ…É…µÌ¹Ñ½MÑÉ¥¹œ ¤í±•Ð…¡•õ‘•Í¥¹½¹Ñ•áÑ5•‘¥……¡”¹•Ð¡­•ä¤ì(€€€¥˜ ……¡•¥í…¡•õAÉ½µ¥Í”¹…±°¡m…Á¤ ˆ½…Á¤½ØÄ½Í•…Í½¸µ¥Ñ•´µ¥½¹Ìüˆ­­•ä¬ˆ™¥¹±Õ‘•}¡½¥•ÌõÑÉÕ”ˆ¤±…Á¤ ˆ½…Á¤½ØÄ½Í•…Í½¸µ½ÁÑ¥½¸µ…Ñ…±½œüˆ­­•ä¤±…Á¤ ˆ½…Á¤½ØÄ½Ù•É¥™¥•µ½¥°µ±½…‘½ÕÑÌý¥±•Ù•°ôˆ­•¹½‘•UI%½µÁ½¹•¹Ð¡Ô¹Ñ…É•Ð¹¥±•Ù•°¤¬ˆ™…µ•}‰Õ¥±ôˆ­•¹½‘•UI%½µÁ½¹•¹Ð¡‘½Œ¹…µ•}‰Õ¥±¤¥t¤í‘•Í¥¹½¹Ñ•áÑ5•‘¥……¡”¹Í•Ð¡­•ä±…¡•¤í¥˜¡‘•Í¥¹½¹Ñ•áÑ5•‘¥……¡”¹Í¥é”øà¥‘•Í¥¹½¹Ñ•áÑ5•‘¥……¡”¹‘•±•Ñ”¡‘•Í¥¹½¹Ñ•áÑ5•‘¥……¡”¹­•åÌ ¤¹¹•áÐ ¤¹Ù…±Õ”¤íô(€€€±•Ðµ•‘¥„±…Ñ…±½œ±½¥±ÌíÑÉåímµ•‘¥„±…Ñ…±½œ±½¥±Ítõ…Ý…¥Ð…¡•íõ…Ñ ¡”¥í‘•Í¥¹½¹Ñ•áÑ5•‘¥……¡”¹‘•±•Ñ”¡­•ä¤íÑ¡É½Ü”íô(€€€¥˜ …ÕÉÉ•¹Ð ¤¥É•ÑÕÉ¸ì(€€€½¹ÍÐ½Øõµ•‘¥„¹ÁÉ•Í•¹Ñ…Ñ¥½¹}½Ù•É…”í¥˜¡µ•‘¥„¹Í¡•µ„„ôô‰ØØØÕ}½™™¥¥…±}‰±¥éé…É‘}¥Ñ•µ}µ•‘¥…}¥½¹Í}ØÄ‰ññ½Øü¹…µ•}‰Õ¥±„ôõ‘½Œ¹…µ•}‰Õ¥±‘ññ½Øü¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ„ôõ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔÙññMÑÉ¥¹œ¡½Øü¹Ñ…É•Ñ}¥±•Ù•°¤„ôõMÑÉ¥¹œ¡Ô¹Ñ…É•Ð¹¥±•Ù•°¤¥É•ÑÕÉ¸ì(€€€½¹ÍÐ™±…Í¬õ½¥±Ì¹…µ•}‰Õ¥±ôôõ‘½Œ¹…µ•}‰Õ¥±˜™MÑÉ¥¹œ¡½¥±Ì¹Ñ…É•Ñ}¥±•Ù•°¤ôôõMÑÉ¥¹œ¡Ô¹Ñ…É•Ð¹¥±•Ù•°¤ý½¥±Ì¹Ù•É¥™¥•‘}™±…Í­Ìü¹™¥¹¡àôùà¹Á¡åÍ¥…±}¥Ñ•µ}¥ôôõ¥¹ÁÕÑÌ¹Ù•É¥™¥•‘}ÕÍ•É}Ù…É¥…¹Ðü¹™±…Í­}¥Ñ•µ}¥˜™à¹Í¥µ}¥¹ÁÕÑ}Ñ½­•¸ôôõÀ¹™±…Í¬¤é¹Õ±°ì(€€€¥˜¡™±…Í¬¥É½ÝÍlÁt¹¥õ™±…Í¬¹Á¡åÍ¥…±}¥Ñ•µ}¥ì(€€€½¹ÍÐÁ½Ðõ…Ñ…±½œ¹Í•…Í½¹}‰Õ¥±ôôõ‘½Œ¹…µ•}‰Õ¥±˜™…Ñ…±½œ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôôõ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ˜™…Ñ…±½œ¹¥¹ÍÑ…±±•‘}½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•}¡½¥•Ìü¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôôõ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØý…Ñ…±½œ¹¥¹ÍÑ…±±•‘}½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•}¡½¥•Ì¹¥Ñ•µÌü¹™¥±Ñ•È¡àôùà¹­¥¹ôôô‰Á½Ñ¥½¸ˆ˜™à¹Í¥µ}Ñ½­•¸ôôõÀ¹Á½Ñ¥½¸¥ññmtémtí¥˜¡Á½Ð¹±•¹Ñ ôôôÄ¥É½ÝÍlÅt¹¥õÁ½ÑlÁt¹¥Ñ•µ}¥ì(€€€½¹ÍÐ½¥±AÉ½½˜õ½¥±Ì¹…µ•}‰Õ¥±ôôõ‘½Œ¹…µ•}‰Õ¥±˜™MÑÉ¥¹œ¡½¥±Ì¹Ñ…É•Ñ}¥±•Ù•°¤ôôõMÑÉ¥¹œ¡Ô¹Ñ…É•Ð¹¥±•Ù•°¤ü(€€€€€€¡½¥±Ì¹¥Ñ•µÍññmt¤¹™¥¹¡àôùà¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôôõ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔÙñð(€€€€€€€à¹Ù•É¥™¥•‘}Ù…É¥…¹ÑÌü¹Í½µ”¡ØôùØ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôôõ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ¤¤é¹Õ±°ì(€€€½¹ÍÐ¡…¹‘Ìõ=‰©•Ð¹•¹ÑÉ¥•Ì¡¥¹ÁÕÑÌ¹Ù•É¥™¥•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹‘ññíô¤¹™¥±Ñ•È ¡m¡…¹±¥Ñ•µt¤ôø(€€€€€½¥±AÉ½½˜ü¹Í•±•Ñ•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹ü¹m¡…¹‘tôôõ¥Ñ•´˜˜(€€€€€ÑåÁ•½˜À¹Ñ•µÁ½É…Éå}•¹¡…¹Ðôôô‰ÍÑÉ¥¹œˆ˜™À¹Ñ•µÁ½É…Éå}•¹¡…¹Ð¹¥¹±Õ‘•Ì¡¡…¹¬ˆèˆ¤¤ì(€€€¥˜¡¡…¹‘Ì¹±•¹Ñ ¥íÉ½ÝÌ¹ÍÁ±¥” È°Ä°¸¸¹¡…¹‘Ì¹µ…À ¡m¡…¹±¥Ñ•µt¤ôø¡í±…‰•°è‹®²ÓªâÀƒªâÃ®šƒ
Ü€ˆ¬¡Í±½Ñ9…µ•Ím¡…¹‘uññ¡…¹¤±¥é¥Ñ•´±Ñ½­•¸éÀ¹Ñ•µÁ½É…Éå}•¹¡…¹Ñô¤¤¤íô(€€€‘É…Ü¡µ•‘¥„¤ì(€õ…Ñ¡ì¼¨5¥ÍÍ¥¹œ•Ù¥‘•¹”ÍÑ…åÌ•áÁ±¥¥Ñ±äÕ¹­¹½Ý¸¸€¨½ô)ô(¼¼AÉ½©•ÐÑ¡”…±É•…‘äÉ•½É‘•½µÁ…É¥Í½¸°¹½Ð„¹•ÜÍÑ…Ñ¥ÍÑ¥…°‘•¥Í¥½¸¸)™Õ¹Ñ¥½¸Í•±•Ñ•‘A…¥ÈäÕAÉ•Í•¹Ñ…Ñ¥½¸¡Á…å±½…¤ì(€½¹ÍÐÈõÁ…å±½…¹ÕÍ•É}É•ÍÕ±Ð±ÀõÁ…å±½…¹½¹™¥Éµ•‘}Í•±•Ñ•‘}Á…¥É|äÔì(€½¹ÍÐ¥¹ÍÕ™™¥¥•¹Ðõí±…‰•°è‹®æªÖ@ƒªÞóªÆÀƒ®Ú²†Äˆ±‘•Ñ…¥°èˆ‰ôì(€¥˜¡È¹Í•±•Ñ•‘}Á…¥É|äÕ}½¹±ä„ôõÑÉÕ”ñð€…Àñð(€€€€À¹Í¡•µ„„ôô‰ØÈäÅ}Í•±•Ñ•‘}½¹™¥Éµ•‘}Á…¥É}…ÁÁÉ½àäÕ}ØÄˆñð(€€€€À¹½µÁ…É¥Í½¹}Í½Á”„ôô‰M1Q}=9%I5}A%I}=91dˆ¤ì(€€€€¼¼1•…äÉ•ÍÕ±ÑÌµ…äÉ•Ñ…¥¸„Ù•É‘¥Ð‰ÕÐ¹½ÐÑ¡”…ÑÕ…°Á…¥È½Í••ÁÉ½½˜¸(€€€É•ÑÕÉ¸ì¸¸¹¥¹ÍÕ™™¥¥•¹Ð±‘•Ñ…¥°éÈ¹½¹™¥Éµ…Ñ¥½¹}Á…¥É}‘¥É•Ñ¥½¹}ÍÕÁÁ½ÉÑ•‘}…Ñ|äÔôôõÑÉÕ”(€€€€€€üˆƒ
Üƒ²‚²z—®Bpƒ®Â§¶Z”ƒ²ž²ž ƒªâÃ®†w²v ƒ²z#²ró®
`ƒ¶fW²vàƒ²27
ÝÍ••ƒªÞóªÆÀƒ®¾ã¶fW²vàˆèˆ‰ôì(€ô(€½¹ÍÐ­•åÌõÍÑ…Ñ=É‘•È¹µ…À ¡m­•åt¤ôù­•ä¤ì(€½¹ÍÐÙ•Ñ½ÈõØôùØ€˜˜­•åÌ¹•Ù•Éä¡¬ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Ùm­t¤˜™Ùm­tøôÀ¤ì(€½¹ÍÐÍÕ´õØôù­•åÌ¹É•‘Õ” ¡¸±¬¤ôù¸­Ùm­t°À¤ì(€½¹ÍÐ™¥ÉÍÐõÀ¹™¥ÉÍÑ}Ñ…É•Ð±Í•½¹õÀ¹Í•½¹‘}Ñ…É•Ð±¼õÈ¹™¥á•‘}<ì(€¥˜ …Ù•Ñ½È¡™¥ÉÍÐ¥ñð…Ù•Ñ½È¡Í•½¹¥ñð…Ù•Ñ½È¡¼¥ñð(€€€€€…9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡È¹‰…Í•}¥ññÈ¹‰…Í•}ðôÁñð(€€€€ÍÕ´¡™¥ÉÍÐ¤„ôõÈ¹‰…Í•}	ññÍÕ´¡Í•½¹¤„ôõÈ¹‰…Í•}	ñð(€€€€È¹‰…Í•}­ÍÕ´¡¼¤„ôõÈ¹™¥¹…±}Qññ­•åÌ¹•Ù•Éä¡¬ôù™¥ÉÍÑm­tôôõÍ•½¹‘m­t¤¤(€€€É•ÑÕÉ¸¥¹ÍÕ™™¥¥•¹Ðì(€€¼¼	½Ñ Á…¥ÈÙ•Ñ½ÉÌ…É”¥¸ìÍ¡½ÜÑ¡”™¥¹…°PÉ…Ñ¥¹ÌÕÍ¥¹œÑ¡”Í…µ”<½¹”¸(€½¹ÍÐÍ¡½ÜõØôù­•åÌ¹µ…À¡¬ôù¹Õµ‰•È¡Ùm­t­½m­t¤¤¹©½¥¸ ˆ¼ˆ¤ì(€½¹ÍÐ‘•Ñ…¥°ôˆƒ
Üƒ¶fW²vàƒ¶n®ÎÐ€£²æc®ª¿ªÂ²4¿¶*ç¶fP¿²rƒ²^À°ƒ²Ös²ŠÉ…Ñ¥¹œ¤è€ˆ¬(€€€Í¡½Ü¡™¥ÉÍÐ¤¬ˆƒŠP€ˆ­Í¡½Ü¡Í•½¹¤ì(€¥˜¡À¹‘¥ÍÑ¥¹Ñ}Í¥µ}Í••‘Í}½‰Í•ÉÙ•„ôõÑÉÕ”ñð(€€€€ÑåÁ•½˜À¹Á…¥ÉÝ¥Í•}‘¥É•Ñ¥½¹}ÍÕÁÁ½ÉÑ•„ôô‰‰½½±•…¸ˆ¤(€€€É•ÑÕÉ¸ì¸¸¹¥¹ÍÕ™™¥¥•¹Ð±‘•Ñ…¥°é‘•Ñ…¥°¬ˆƒ
Üƒ®>®šôÍ••ƒªÞóªÆÀƒ®Ú²†Ä‰ôì(€É•ÑÕÉ¸í±…‰•°éÀ¹Á…¥ÉÝ¥Í•}‘¥É•Ñ¥½¹}ÍÕÁÁ½ÉÑ•(€€€€ü‹²ƒ¶w®Bpƒ®F@ƒ¶n®ÎÓ²v`ƒ®Â§¶Z”ƒ²ž²ž ˆè‹²jÃ²^Ðƒ®¾ã¶fW²‚Tˆ°(€€€‘•Ñ…¥°é‘•Ñ…¥°¬ˆƒ
Üƒ²ƒ¶tƒ²27®ž0€äÔ”ƒªÞó²
°ƒ®æªÖ@€£®.“²’G²ƒ¶tƒ®ÎÓ²‚Tƒ²^²v0¤‰ôì)ô(¼¼AÉ•Í•¹Ñ…Ñ¥½¸½¹±äè•á…Ð•á¥ÍÑ¥¹œµ…Ñ•É¥…°™É…Ñ¥½¸°¹•Ù•È„¹•Ü½ÁÑ¥µ¥é•È(¼¼½È„½¹™¥‘•¹”‘•¥Í¥½¸¸I•ÑÕÉ¸¹Õ±°™½È±•…ä½È¥¹½µÁ±•Ñ”•Ù¥‘•¹”¸)™Õ¹Ñ¥½¸µ…Ñ•É¥…±±Ñ•É¹…Ñ¥Ù•É½ÕÁÌ¡È¥ì(€½¹ÍÐÉ½ÝÌõÈ¹µ…Ñ•É¥…±}¹•…É}…±Ñ•É¹…Ñ¥Ù•Ì°õÈ¹‰…Í•}°PõÈ¹™¥¹…±}P°(€€€™É…Ñ¥½¸õÈ¹µ…Ñ•É¥…±}Ñ¡É•Í¡½±‘}	}™É…Ñ¥½¸°­•åÌõÍÑ…Ñ=É‘•È¹µ…À ¡m­t¤ôù¬¤ì(€¥˜ …ÉÉ…ä¹¥ÍÉÉ…ä¡É½ÝÌ¥ññÉ½ÝÌ¹±•¹Ñ ðÉñð…9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡¥ññðôÁñð(€€€€€…9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡P¥ññPñ	ññÑåÁ•½˜™É…Ñ¥½¸„ôô‰¹Õµ‰•È‰ñð(€€€€€…9Õµ‰•È¹¥Í¥¹¥Ñ”¡™É…Ñ¥½¸¥ññ™É…Ñ¥½¸ðôÁññ™É…Ñ¥½¸øÄ¥É•ÑÕÉ¸¹Õ±°ì(€½¹ÍÐÙ•Ñ½ÈõØôùØ˜™­•åÌ¹•Ù•Éä¡¬ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Ùm­t¤˜™Ùm­tøôÀ¤ì(€½¹ÍÐÍÕ´õØôù­•åÌ¹É•‘Õ” ¡¸±¬¤ôù¸­Ùm­t°À¤ì(€½¹ÍÐ<õÈ¹™¥á•‘}<±‰•ÍÐõÈ¹½‰Í•ÉÙ•‘}™¥ÉÍÑ}¡½¥”ü¹…‰Í½±ÕÑ•}É…Ñ¥¹}Pì(€¥˜ …Ù•Ñ½È¡<¥ñð…Ù•Ñ½È¡‰•ÍÐ¥ññÍÕ´¡<¤„ôõPµ	ññÍÕ´¡‰•ÍÐ¤„ôõQñð(€€€€­•åÌ¹Í½µ”¡¬ôù‰•ÍÑm­tñ=m­t¤¥É•ÑÕÉ¸¹Õ±°ì(€€¼¼Q¡”Í…µ”<¥Ì™¥á•™½È•Ù•Éä…¹‘¥‘…Ñ”°Í¼PµÙ•Ñ½È‘¥™™•É•¹•Ì•ÅÕ…°(€€¼¼µÙ•Ñ½È‘¥™™•É•¹•Ì¸Q¡”‘•¹½µ¥¹…Ñ½È¥Ì…±Ý…åÌ°¹•Ù•ÈP¸(€½¹ÍÐ‘¥ÍÑ…¹”ô¡„±ˆ¤ôù­•åÌ¹É•‘Õ” ¡¸±¬¤ôù¸­5…Ñ ¹…‰Ì¡…m­tµ‰m­t¤°À¤¼Èì(€½¹ÍÐÑ¡É•Í¡½±õ5…Ñ ¹•¥°¡©™É…Ñ¥½¸¤°Í••¸õ¹•ÜM•Ð¡m­•åÌ¹µ…À¡¬ôù‰•ÍÑm­t¤¹©½¥¸ ˆ¼ˆ¥t¤ì(€¥˜¡Ñ¡É•Í¡½±ðôÄ¥É•ÑÕÉ¸¹Õ±°ì(€±•ÐÁÉ•Ù¥½ÕÌõ%¹™¥¹¥Ñäì(€™½È¡½¹ÍÐÉ½Ü½˜É½ÝÌ¥ì(€€€½¹ÍÐØõÉ½Üü¹…‰Í½±ÕÑ•}É…Ñ¥¹}Pì(€€€¥˜ …Ù•Ñ½È¡Ø¥ññÍÕ´¡Ø¤„ôõQññ­•åÌ¹Í½µ”¡¬ôùÙm­tñ=m­t¥ñð(€€€€€€€…9Õµ‰•È¹¥Í¥¹¥Ñ”¡É½Ü¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸¥ññÉ½Ü¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸ðôÁñð(€€€€€€É½Ü¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸ùÁÉ•Ù¥½ÕÍññ‘¥ÍÑ…¹”¡Ø±‰•ÍÐ¤ñÑ¡É•Í¡½±‘ñð(€€€€€€€…l‰=	MIY}9I}	UQ}1=]I}Q|äÔˆ°‰=	MIY}9I}U9IM=1Y}Q|äÔ‰t¹¥¹±Õ‘•Ì¡É½Ü¹Á…¥ÉÝ¥Í•|äÕ}±…‰•°¤¤(€€€€€É•ÑÕÉ¸¹Õ±°ì(€€€½¹ÍÐ­•äõ­•åÌ¹µ…À¡¬ôùÙm­t¤¹©½¥¸ ˆ¼ˆ¤ì(€€€¥˜¡Í••¸¹¡…Ì¡­•ä¤¥É•ÑÕÉ¸¹Õ±°ì(€€€Í••¸¹…‘¡­•ä¤íÁÉ•Ù¥½ÕÌõÉ½Ü¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸ì(€ô(€½¹ÍÐÉ½ÕÁÌõmtì(€™½È¡½¹ÍÐm¥¹‘•à±É½Ýt½˜É½ÝÌ¹•¹ÑÉ¥•Ì ¤¥ì(€€€±•Ð¹•…É•ÍÐõ¹Õ±°±µ¥¹¥µÕ´õÑ¡É•Í¡½±ì(€€€™½È¡½¹ÍÐÉ½ÕÀ½˜É½ÕÁÌ¥ì(€€€€€½¹ÍÐõ‘¥ÍÑ…¹”¡É½Ü¹…‰Í½±ÕÑ•}É…Ñ¥¹}P±É½ÝÍmÉ½ÕÀ¹É•ÁÉ•Í•¹Ñ…Ñ¥Ù•t¹…‰Í½±ÕÑ•}É…Ñ¥¹}P¤ì(€€€€€¥˜¡ñµ¥¹¥µÕ´¥í¹•…É•ÍÐõÉ½ÕÀíµ¥¹¥µÕ´õíô(€€€ô(€€€¥˜¡¹•…É•ÍÐ¥¹•…É•ÍÐ¹µ•µ‰•ÉÌ¹ÁÕÍ ¡í¥¹‘•à±‘¥ÍÑ…¹”éµ¥¹¥µÕµô¤ì(€€€•±Í”É½ÕÁÌ¹ÁÕÍ ¡íÉ•ÁÉ•Í•¹Ñ…Ñ¥Ù”é¥¹‘•à±µ•µ‰•ÉÌémuô¤ì(€ô(€É•ÑÕÉ¸É½ÕÁÌì)ô)±•Ð…±Ñ•É¹…Ñ¥Ù•AÉ•Í•¹Ñ…Ñ¥½¹M•ÍÍ¥½¸õ¹Õ±°±…±Ñ•É¹…Ñ¥Ù•AÉ•Í•¹Ñ…Ñ¥½¹±°õ™…±Í”ì()™Õ¹Ñ¥½¸©½¥¹Ñ±±½…Ñ¥½¹1…‰•±Ì¡…¹‘¥‘…Ñ”¥ì(€½¹ÍÐÜõ…¹‘¥‘…Ñ”ü¹©½¥¹Ðü¹…±±½…Ñ¥½¸ì(€¥˜ …Ýñð…ÉÉ…ä¹¥ÍÉÉ…ä¡Ü¹½ÁÑ¥½¹Ì¤¥É•ÑÕÉ¸mtì(€½¹ÍÐÉ½ÝÌõl¸¸¸¡ÍÑ…Ñ”¹½¥±…Ñ…±½œü¹Ù•É¥™¥•‘}™±…Í­Íññmt¤°¸¸¸¡ÍÑ…Ñ”¹½¥±…Ñ…±½œü¹™±…Í­}ÁÉ•Á…É…Ñ¥½¹}Í½ÕÉ”ü¹¥Ñ•µÍññmt¥tì(€É•ÑÕÉ¸Ü¹½ÁÑ¥½¹Ì¹µ…À¡½ÁÐôùì(€€€½¹ÍÐÉ…Ñ¥¹ÌõÉÉ…ä¹¥ÍÉÉ…ä¡½ÁÐ¹É…Ñ¥¹œ¤ý½ÁÐ¹É…Ñ¥¹œémtì(€€€½¹ÍÐÍÑ…ÑÌõÍÑ…Ñ=É‘•È¹µ…À ¡l±±…‰•±t±¤¤ôùÉ…Ñ¥¹Ím¥tøÀý±…‰•°¬ˆ€¬ˆ­¹Õµ‰•È¡É…Ñ¥¹Ím¥t¤é¹Õ±°¤¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ ˆƒ
Ü€ˆ¤ì(€€€¥˜¡½ÁÐ¹½Ý¹•Èôôô‰™±…Í¬ˆ¥ì(€€€€€½¹ÍÐÍ½ÕÉ”õÉ½ÝÌ¹™¥¹¡ÈôùÈ¹Í¥µ}¥¹ÁÕÑ}Ñ½­•¸ôôõ½ÁÐ¹Ñ½­•¸¤ì(€€€€€½¹ÍÐ¹…µ”õÍ½ÕÉ”ü¹½™™¥¥…±}¹…µ•}­½ññÍ½ÕÉ”ü¹Í½ÕÉ•}¹…µ•ñðˆˆì(€€€€€É•ÑÕÉ¸í±…‰•°è‹²b²Vôˆ±Ù…±Õ”ém¹…µ”±ÍÑ…ÑÍt¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ ˆƒ
Ü€ˆ¥ññ½ÁÐ¹Ñ½­•¸±ÍÑ…ÑÌ±Ñ½­•¸é½ÁÐ¹Ñ½­•¹ôì(€€€ô(€€€É•ÑÕÉ¸í±…‰•°éÍ±½Ñ9…µ•Ím½ÁÐ¹½Ý¹•Éuññ½ÁÐ¹½Ý¹•È±Ù…±Õ”éÍÑ…ÑÌ±ÍÑ…ÑÌ±Ñ½­•¸é½ÁÐ¹Ñ½­•¹ôì(€ô¤ì)ô)™Õ¹Ñ¥½¸É•¹‘•É)½¥¹Ñ±±½…Ñ¥½¸¡…¹‘¥‘…Ñ”±Í½Á”¥ì(€½¹ÍÐÉ½½Ðô ‰©½¥¹ÐµÉ•ÍÕ±Ðµ½ÁÑ¥½¹Ìˆ¤í¥˜ …É½½Ð¥É•ÑÕÉ¸ì(€É½½Ð¹É•Á±…•¡¥±‘É•¸ ¤í½¹ÍÐÉ½ÝÌõ©½¥¹Ñ±±½…Ñ¥½¹1…‰•±Ì¡…¹‘¥‘…Ñ”¤íÉ½½Ð¹¡¥‘‘•¸ô…É½ÝÌ¹±•¹Ñ ì(€¥˜ …É½ÝÌ¹±•¹Ñ ¥É•ÑÕÉ¸ì(€É½½Ð¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ Ðˆ°ˆˆ°‹ªÒ²â„€Ç²"s²rƒ®ÂÃ²‚Tˆ¤¤ì(€½¹ÍÐ±¥ÍÐõ‘•Í¥¹9½‘” ‰‘°ˆ°‰©½¥¹ÐµÉ•ÍÕ±Ðµ±¥ÍÐˆ¤ì(€™½È¡½¹ÍÐ¥Ñ•´½˜É½ÝÌ¥ì(€€€½¹ÍÐ±…‰•°õ‘•Í¥¹9½‘” ‰‘Ðˆ°ˆˆ±¥Ñ•´¹±…‰•°¤ì(€€€½¹ÍÐÙ…±Õ”õ‘•Í¥¹9½‘” ‰‘ˆ°ˆˆ±¥Ñ•´¹ÍÑ…ÑÍñð¡¥Ñ•´¹Ñ½­•¸ôôô‰‘¥Í…‰±•ˆü‹®¾ã²
³²j¤ˆè‹²*“¶¼ƒªâÃ®†tƒ²^²v0ˆ¤¤ì(€€€Ù…±Õ”¹Ñ¥Ñ±”õ¥Ñ•´¹Ñ½­•¸ì(€€€±¥ÍÐ¹…ÁÁ•¹¡±…‰•°±Ù…±Õ”¤ì(€ô(€É½½Ð¹…ÁÁ•¹¡±¥ÍÐ¤ì(€¥˜¡9Õµ‰•È¹¥Í%¹Ñ••È¡Í½Á”ü¹Ù•É¥™¥•‘}ÑÕÁ±•}½Õ¹Ð¤˜™9Õµ‰•È¹¥Í%¹Ñ••È¡Í½Á”ü¹Á•¹‘¥¹}½Õ¹Ð¤¥ì(€€€½¹ÍÐ±…‰•°ô‹ªÊ²šw®Bpƒ®ÂÃ²‚Tƒ²†Ã¶V¤€ˆ­¹Õµ‰•È¡Í½Á”¹Ù•É¥™¥•‘}ÑÕÁ±•}½Õ¹Ð¤¬‹ªÂpˆ¬(€€€€€€¡Í½Á”¹Á•¹‘¥¹}½Õ¹Ðüˆƒ
Üƒ®ÎÓ®–`ƒ²šwªÆÀ€ˆ­¹Õµ‰•È¡Í½Á”¹Á•¹‘¥¹}½Õ¹Ð¤¬‹ªÆÐƒ²‚s²fàˆèˆˆ¤ì(€€€É½½Ð¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Íµ…±°ˆ°‰¡¥¹Ðˆ±±…‰•°¤¤ì(€ô)ô)™Õ¹Ñ¥½¸É•¹‘•ÉI•ÍÕ±Ð¡Á…å±½…±Í½Á”ôˆˆ¤ì(€½¹ÍÐÈõÁ…å±½…¹ÕÍ•É}É•ÍÕ±Ðì(€¥˜¡È¹½¹™¥‘•¹•}±•Ù•°„ôôÀ¸äÕññÈ¹±½‰…±}½ÁÑ¥µÕµ}ÁÉ½Ù•¸„ôõ™…±Í”¤(€€€Ñ¡É½ÜÉÉ½È ‰=91e|äÕ}IMU1Q}11=]ˆ¤ì(€½¹ÍÐ½µÁ…É¥Í½¸õÍ•±•Ñ•‘A…¥ÈäÕAÉ•Í•¹Ñ…Ñ¥½¸¡Á…å±½…¤ì(€½¹ÍÐÝ…É¹¥¹œô ‰É•ÍÕ±ÐµÁ…¹•°ˆ¤¹ÅÕ•ÉåM•±•Ñ½È ˆ¹É•ÍÕ±ÐµÝ…É¹¥¹œˆ¤ì(€¥˜¡Ý…É¹¥¹œ¤Ý…É¹¥¹œ¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÒ²â„€Ç²"s²rƒ
Üƒ²‚²^´ƒ²Ös²‚¶VÐƒ²z²štƒ²V®.`ˆ¬(€€€½µÁ…É¥Í½¸¹‘•Ñ…¥°¬(€€€€¡Í½Á”ôôô‰Í…Ù•ˆüˆƒ
Üƒ²vÓ²‚ƒ²‚²z”ƒªÒ²â„ƒ
Üƒ²vÓ®Ê ƒ².“¶Z$ƒ²f®Ž0ƒªÊÃªÎðƒ²V®.`ˆèˆˆ¤¬(€€€€¡ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸üˆƒ
Üƒ²‚²z—®BpƒªÎóªÆÀƒªÎ²
ÀƒªâÃ²’ ˆè(€€€€€ÍÑ…Ñ”¹‰Õ‘•ÑAÉ•Ù¥•Ý¥ÉÑäüˆƒ
Üƒ¶b²z°ƒ²z®‚—²vÐƒ®ÎªÊ÷®B èƒ²vÐƒªÊÃªÎó®*Pƒ²vÓ²‚ƒ²ã²`ƒªâÃ²’ ˆèˆˆ¤ì(€½¹ÍÐÍ½Á•9½‘”ô ‰‘•Í¥¸µÉ•ÍÕ±ÐµÍ½Á”ˆ¤ì(€¥˜¡Í½Á•9½‘”¥Í½Á•9½‘”¹Ñ•áÑ½¹Ñ•¹Ðõl‹²‚²^´ƒ²Ös²‚²Äƒ®¾ã²z²štˆ°(€€€Í½Á”ôôô‰Í…Ù•ˆü‹²vÓ²‚ƒ²‚²z”ƒªÒ²â„ƒ
Üƒ²vÓ®Ê ƒ².“¶Z$ƒ²f®Ž0ƒªÊÃªÎðƒ²V®.`ˆèˆˆ°(€€€ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸ü‹²‚²z—®BpƒªÎóªÆÀƒªÎ²
ÀƒªâÃ²’ ˆéÍÑ…Ñ”¹‰Õ‘•ÑAÉ•Ù¥•Ý¥ÉÑäü‹¶b²z°ƒ²z®‚—ªÎðƒ®.“®–àƒªÎ²
Àƒ²†ÃªÆÐˆèˆ‰t¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ ˆƒ
Ü€ˆ¤ì(€½¹ÍÐ‰•ÍÐõÈ¹½‰Í•ÉÙ•‘}™¥ÉÍÑ}¡½¥”ì(€½¹ÍÐÑ½Ñ…°õÈ¹™¥¹…±}Pì(€€ ‰‘ÁÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðõ¹Õµ‰•È¡‰•ÍÐ¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸°Ä¤ì(€€ ‰Í•´ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðõ¹Õµ‰•È¡‰•ÍÐ¹Í¥µ}Í•´°È¤ì(€¥˜¡Í½Á”„ôô‰Í…Ù•ˆ€˜˜€…ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸€˜˜€„ ‰µ…¹Õ…°µÐµµ½‘”ˆ¤¹¡•­•€˜˜€…ÍÑ…Ñ”¹‰Õ‘•ÑAÉ•Ù¥•Ý¥ÉÑä¤ì(€€€‘•Í¥¹	Õ‘•ÑQ½Ñ…°¡¹Õµ‰•È¡Ñ½Ñ…°¤¬ˆÉ…Ñ¥¹œƒ
ÜƒªÊ²šw®Bpƒ²ã²`ˆ¤ì(€€€€ ‰‰Õ‘•ÐµÁÉ•Ù¥•Üµ¹½Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹¶b²z°ƒ¶Fs².s®BpƒªÂK²v ƒ²vÐƒ²ã²c²v`ƒ¶fW²‚W®BpS²z®.#®.¸ƒ²z®‚—²vƒ®ÎªÊ÷¶Vc®¦Ðƒ²z³ªÊ²šw¶VÓ²Vðƒ¶V§®.#®.¸ˆì(€ô(€€ ‰‰Õ‘•Ðˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹²Ös²Šƒ®ÎÓ²†Ã®*—®‚—²æ`ƒ¶V§ªÎ€ˆ­¹Õµ‰•È¡Ñ½Ñ…°¤¬ˆÉ…Ñ¥¹œ€£ªâÃ®šƒ¶>³¶V ¤ˆì(€¥˜¡‘•Í¥¹U¤¹É•…‘ä¥í½¹ÍÐ‰…¹ô ‰‘•Í¥¸µÉ•ÍÕ±Ðµ‰…¹ˆ¤í‰…¹¹É•Á±…•¡¥±‘É•¸ ¤í‰…¹¹¡¥‘‘•¸õÑÉÕ”íô(€½¹ÍÐÍÑ…ÑY…±Õ•ÌõÍÑ…Ñ=É‘•È¹µ…À ¡m­•åt¤ôù9Õµ‰•È¡‰•ÍÐ¹…‰Í½±ÕÑ•}É…Ñ¥¹}Qm­•åt¤¤ì(€½¹ÍÐµ…áI…Ñ¥¹œõ5…Ñ ¹µ…à ¸¸¹ÍÑ…ÑY…±Õ•Ì¤±µ¥¹I…Ñ¥¹œõ5…Ñ ¹µ¥¸ ¸¸¹ÍÑ…ÑY…±Õ•Ì¤ì(€½¹ÍÐ…á¥Í5…àõ9Õµ‰•È¹¥Í¥¹¥Ñ”¡µ…áI…Ñ¥¹œ¤˜™µ…áI…Ñ¥¹œøÀý5…Ñ ¹•¥°¡µ…áI…Ñ¥¹œ¼ÄÀÀ¤¨ÄÀÀèÄÀÀì(€€ ‰‘•Í¥¸µÍÑ…Ðµ…á¥Ìˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÎ×¶Ôƒ®"#ªâ €ÃŠLˆ­¹Õµ‰•È¡…á¥Í5…à¤¬ˆÉ…Ñ¥¹œˆì(€½¹ÍÐ‰…ÉÌô ‰ÍÑ…Ðµ‰…ÉÌˆ¤í‰…ÉÌ¹É•Á±…•¡¥±‘É•¸ ¤ì(€™½È¡½¹ÍÐm­•ä±±…‰•°±½±½Ét½˜ÍÑ…Ñ=É‘•È¥ì(€€€½¹ÍÐÙ…±Õ”õ‰•ÍÐ¹…‰Í½±ÕÑ•}É…Ñ¥¹}Qm­•åt±ÁÐõ‰•ÍÐ¹Á•É•¹Ñ}½™}™¥¹…±}Qm­•åtì(€€€½¹ÍÐ½¹Ñ…¥¹•Èõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘¥Øˆ¤ì(€€€½¹ÍÐ¡•…õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘¥Øˆ¤í¡•…¹±…ÍÍ9…µ”ô‰ÍÑ…Ðµ¡•…‘¥¹œˆì(€€€½¹ÍÐ¹…µ”õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ÍÁ…¸ˆ¤í¹…µ”¹±…ÍÍ9…µ”ô‰ÍÑ…Ðµ±…‰•°ˆì(€€€½¹ÍÐ‘½Ðõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ÍÁ…¸ˆ¤í‘½Ð¹±…ÍÍ9…µ”ô‰ÍÑ…Ðµ‘½Ðˆí‘½Ð¹ÍÑå±”¹‰…­É½Õ¹‘½±½Èõ½±½Èì(€€€¹…µ”¹…ÁÁ•¹¡‘½Ð±‘½Õµ•¹Ð¹É•…Ñ•Q•áÑ9½‘”¡±…‰•°¤¤ì(€€€½¹ÍÐÙ…°õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ÍÁ…¸ˆ¤ì(€€€Ù…°¹±…ÍÍ9…µ”ô‰É•ÍÕ±ÐµÍÑ…ÐµÙ…±Õ”ˆì(€€€Ù…°¹Ñ•áÑ½¹Ñ•¹Ðõ¹Õµ‰•È¡Ù…±Õ”¤ì(€€€½¹ÍÐÁ•É•¹Ðõ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰É•ÍÕ±ÐµÍÑ…ÐµÁ•É•¹Ðˆ±¹Õµ‰•È¡ÁÐ°È¤¬ˆ”ˆ¤ì(€€€¡•…¹…ÁÁ•¹¡¹…µ”±Ù…°±Á•É•¹Ð¤ì(€€€½¹ÍÐ¹Õµ•É¥Y…±Õ”õ9Õµ‰•È¡Ù…±Õ”¤ì(€€€½¹Ñ…¥¹•È¹±…ÍÍ9…µ”ô‰É•ÍÕ±ÐµÍÑ…Ðµ½±Õµ¸ˆì(€€€¥˜¡µ…áI…Ñ¥¹œùµ¥¹I…Ñ¥¹œ˜™9Õµ‰•È¹¥Í¥¹¥Ñ”¡¹Õµ•É¥Y…±Õ”¤¥ì(€€€€€½¹ÍÐ•áÑÉ•µ”õ¹Õµ•É¥Y…±Õ”ôôõµ…áI…Ñ¥¹œü‹²ÖsªÎ€ˆé¹Õµ•É¥Y…±Õ”ôôõµ¥¹I…Ñ¥¹œü‹²Ös²‚ ˆèˆˆì(€€€€€¥˜¡•áÑÉ•µ”¥í½¹Ñ…¥¹•È¹‘…Ñ…Í•Ð¹•áÑÉ•µ”õ•áÑÉ•µ”í¹…µ”¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰ÍÑ…Ðµ•áÑÉ•µ”ˆ±•áÑÉ•µ”¤¤íô(€€€ô(€€€½¹ÍÐ±¥¹”õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘¥Øˆ¤í±¥¹”¹±…ÍÍ9…µ”ô‰ÍÑ…Ðµ±¥¹”ˆí±¥¹”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ¡¥‘‘•¸ˆ°‰ÑÉÕ”ˆ¤ì(€€€½¹ÍÐ™¥±°õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘¥Øˆ¤í™¥±°¹±…ÍÍ9…µ”ô‰ÍÑ…Ðµ™¥±°ˆì(€€€™¥±°¹ÍÑå±”¹‰…­É½Õ¹‘½±½Èõ½±½Èí™¥±°¹ÍÑå±”¹¡•¥¡Ðõ5…Ñ ¹µ…à À±5…Ñ ¹µ¥¸ ÄÀÀ±¹Õµ•É¥Y…±Õ”½…á¥Í5…à¨ÄÀÀ¤¤¬ˆ”ˆì(€€€±¥¹”¹…ÁÁ•¹‘¡¥±¡™¥±°¤í½¹Ñ…¥¹•È¹…ÁÁ•¹¡¡•…±±¥¹”¤í‰…ÉÌ¹…ÁÁ•¹‘¡¥±¡½¹Ñ…¥¹•È¤ì(€ô(€€ ‰½¹˜äÔˆ¤¹Ñ•áÑ½¹Ñ•¹Ðõ½µÁ…É¥Í½¸¹±…‰•°ì(€€¼¼I•ÕÍ”Ñ¡”É•ÍÕ±Ð…‘…ÁÑ•ÈÌ•á¥ÍÑ¥¹œ½‰Í•ÉÙ…Ñ¥½¹Ìì¹•Ù•È¥¹™•È¹•Ü(€€¼¼…¹‘¥‘…Ñ•Ì°½¹™¥‘•¹”‘•¥Í¥½¹Ì°½È…ÁÁÉ½á¥µ…Ñ”AL¥¸Ñ¡”‰É½ÝÍ•È¸(€½¹ÍÐ…±ÑÌõÈ¹µ…Ñ•É¥…±}¹•…É}…±Ñ•É¹…Ñ¥Ù•Íññmtì(€€ ‰…±Ðµ½Õ¹Ðˆ¤¹Ñ•áÑ½¹Ñ•¹Ðõ…±ÑÌ¹±•¹Ñ ¬‹ªÂp€¼ƒªÒ²â„€ˆ­¹Õµ‰•È¡È¹½‰Í•ÉÙ•‘}Õ¹¥ÅÕ•}…¹‘¥‘…Ñ•Ì¤¬‹®Ú®ÂÀˆì(€½¹ÍÐ±¥ÍÐô ‰…±Ðµ±¥ÍÐˆ¤í±¥ÍÐ¹É•Á±…•¡¥±‘É•¸ ¤ì(€€¼¼-••ÀÑ¡”ÕÍ•ÈÌ‘¥ÍÁ±…ä¡½¥”Ñ¡É½Õ ½É‘¥¹…ÉäÁ½±±¥¹œ°‰ÕÐÉ•Í•Ð¥Ð(€€¼¼½¸…¹½Ñ¡•ÈÍ•ÍÍ¥½¸¸Q¡¥ÌÍÑ…Ñ”¥Ì¹•Ù•ÈÍÑ½É•½ÈÍ•¹ÐÑ¼Ñ¡”Í•ÉÙ•È¸(€½¹ÍÐ…±ÑM•ÍÍ¥½¸õÑåÁ•½˜Á…å±½…¹Í•ÍÍ¥½¹}¥ôôô‰ÍÑÉ¥¹œˆýÁ…å±½…¹Í•ÍÍ¥½¹}¥é¹Õ±°ì(€¥˜¡…±ÑM•ÍÍ¥½¸ôôõ¹Õ±±ññ…±Ñ•É¹…Ñ¥Ù•AÉ•Í•¹Ñ…Ñ¥½¹M•ÍÍ¥½¸„ôõ…±ÑM•ÍÍ¥½¸¥ì(€€€…±Ñ•É¹…Ñ¥Ù•AÉ•Í•¹Ñ…Ñ¥½¹M•ÍÍ¥½¸õ…±ÑM•ÍÍ¥½¸í…±Ñ•É¹…Ñ¥Ù•AÉ•Í•¹Ñ…Ñ¥½¹±°õ™…±Í”ì(€ô(€¥˜ ……±ÑÌ¹±•¹Ñ ¤ì(€€€½¹ÍÐÉ½Üõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘¥Øˆ¤íÉ½Ü¹±…ÍÍ9…µ”ô‰…±ÐµÉ½Üˆì(€€€É½Ü¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÒ²â‡®Bpƒ®Ú®ÂÀƒ²’Dƒ²†ÃªÆÓ²^@ƒ®ž{®*PƒªÞó²‚Dƒ®2²V#²vÐƒ²^²*×®.#®.¸ƒ®¾ã¶C²$ƒ®Ú®ÂÃ²v`ƒ²Ç®*—²v ƒ²V0ƒ²"`ƒ²^²*×®.#®.¸ˆì(€€€±¥ÍÐ¹…ÁÁ•¹‘¡¥±¡É½Ü¤ì(€ô(€€¼¼€ÔÍè‘¥ÍÁ±…äÑ¡”Í…µ”½‰Í•ÉÙ•…¹‘¥‘…Ñ•Ì¥¸Í¡…É•½µÁ…É¥Í½¸½±Õµ¹Ì¸(€€¼¼I…Ñ¥¹œ‘•±Ñ…Ì…É”…É¥Ñ¡µ•Ñ¥Œ½¹±ä°¹½Ð„ÍÑ…Ñ¥ÍÑ¥…°‘•¥Í¥½¸½È¹•Ü…¹‘¥‘…Ñ”¸(€¥˜¡…±ÑÌ¹±•¹Ñ ¥ì(€€€½¹ÍÐÉ½ÕÁÌõµ…Ñ•É¥…±±Ñ•É¹…Ñ¥Ù•É½ÕÁÌ¡È¤ì(€€€½¹ÍÐÉ½ÕÁ•õÉ½ÕÁÌ˜™É½ÕÁÌ¹±•¹Ñ ñ…±ÑÌ¹±•¹Ñ ì(€€€½¹ÍÐÉ•ÁÉ•Í•¹Ñ…Ñ¥Ù•%¹‘¥•Ìõ¹•ÜM•Ð¡É½ÕÁ•ýÉ½ÕÁÌ¹µ…À¡œôùœ¹É•ÁÉ•Í•¹Ñ…Ñ¥Ù”¤émt¤ì(€€€±•ÐÑ½±”õ¹Õ±°±Ù¥•Ý9½Ñ”õ¹Õ±°ì(€€€¥˜¡É½ÕÁ•¥ì(€€€€€½¹ÍÐ½¹ÑÉ½±Ìõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰…Ñ¥½¹Ìˆ¤ì(€€€€€Ù¥•Ý9½Ñ”õ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰¡¥¹Ðˆ¤ì(€€€€€Ñ½±”õ‘•Í¥¹9½‘” ‰‰ÕÑÑ½¸ˆ°‰‰Ñ¸Í•½¹‘…Éäˆ¤íÑ½±”¹ÑåÁ”ô‰‰ÕÑÑ½¸ˆì(€€€€€Ñ½±”¹¥ô‰…±Ñ•É¹…Ñ¥Ù”µÙ¥•ÜµÑ½±”ˆì(€€€€€Ñ½±”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ½¹ÑÉ½±Ìˆ°‰…±Ñ•É¹…Ñ¥Ù”µ½µÁ…É¥Í½¸µÑ…‰±”ˆ¤ì(€€€€€½¹ÑÉ½±Ì¹…ÁÁ•¹¡Ù¥•Ý9½Ñ”±Ñ½±”¤í±¥ÍÐ¹…ÁÁ•¹¡½¹ÑÉ½±Ì¤ì(€€€€€½¹ÍÐ•áÁ±…¹…Ñ¥½¸õ‘•Í¥¹9½‘” ‰Àˆ°‰¡¥¹Ðˆ°‹®2¶Fs®*PƒªÒ²â„ALƒ²"s²ró®†pƒ®Ú®ÂÀƒ²vÓ®>d€ˆ­¹Õµ‰•È ÄÀÀ©È¹µ…Ñ•É¥…±}Ñ¡É•Í¡½±‘}	}™É…Ñ¥½¸°Ä¤¬ˆ”ƒ®¾ã®ž3²vàƒ²rƒ²
°ƒ¶n®ÎÓ®–ðƒ®²Û²v ƒ¶Fs².s²z®.#®.¸€äÔ”ƒ¶2C²‚W²v ƒªÂƒ¶n®ÎÓ²f ƒªÒ²â„€Ç²"s²r²v`ƒ®æªÖC²vÓ®¦À°ƒªÞã®Žäƒ®
Ðƒ®>g®NÇ²Ç²vƒ®rï¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€±¥ÍÐ¹…ÁÁ•¹¡•áÁ±…¹…Ñ¥½¸¤ì(€€€ô(€€€½¹ÍÐÑ…‰±”õ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰½µÁ…É¥Í½¸µÑ…‰±”ˆ¤íÑ…‰±”¹¥ô‰…±Ñ•É¹…Ñ¥Ù”µ½µÁ…É¥Í½¸µÑ…‰±”ˆíÑ…‰±”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰É½±”ˆ°‰Ñ…‰±”ˆ¤ì(€€€Ñ…‰±”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ°‹ªÒ²â„€Ç²"s²r²f ƒªÞó²‚Dƒ®2²V ƒ®æªÖ@ˆ¤ì(€€€½¹ÍÐ¡•…‘•Èõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰½µÁ…É¥Í½¸µÉ½Ü½µÁ…É¥Í½¸µ¡•…‘•Èˆ¤í¡•…‘•È¹Í•ÑÑÑÉ¥‰ÕÑ” ‰É½±”ˆ°‰É½Üˆ¤ì(€€€½¹ÍÐ½±Õµ¹Ìõl‹¶n®ÎÐˆ°¸¸¹ÍÑ…Ñ=É‘•È¹µ…À ¡l±±…‰•±t¤ôù±…‰•°¤°‹ªÒ²â„ALˆ°‰ALƒ²Â£²vÐˆ°‰M4ˆ°‹®Ú®ÂÀƒ²vÓ®>d€¡¤ˆ°ˆäÔ”ƒ®æªÖ@‰tì(€€€™½È¡½¹ÍÐm¤±±…‰•±t½˜½±Õµ¹Ì¹•¹ÑÉ¥•Ì ¤¥ì(€€€€€½¹ÍÐ•±°õ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰½µÁ…É¥Í½¸µ•±°ˆ±±…‰•°¤í•±°¹Í•ÑÑÑÉ¥‰ÕÑ” ‰É½±”ˆ°‰½±Õµ¹¡•…‘•Èˆ¤ì(€€€€€¥˜¡¤øôÄ˜™¤ðôÐ¥•±°¹ÍÑå±”¹½±½ÈõÍÑ…Ñ=É‘•Ém¤´ÅulÉtí¡•…‘•È¹…ÁÁ•¹¡•±°¤ì(€€€ô(€€€Ñ…‰±”¹…ÁÁ•¹¡¡•…‘•È¤ì(€€€½¹ÍÐ•áÑÉ•µ•ÌõØôùí½¹ÍÐÙ…±Õ•ÌõÍÑ…Ñ=É‘•È¹µ…À ¡m­t¤ôùÙm­t¤í¥˜ …Ù…±Õ•Ì¹•Ù•Éä¡9Õµ‰•È¹¥Í¥¹¥Ñ”¤¥É•ÑÕÉ¸í¡¥ émt±±½Üémuôí½¹ÍÐ¡¤õ5…Ñ ¹µ…à ¸¸¹Ù…±Õ•Ì¤±±¼õ5…Ñ ¹µ¥¸ ¸¸¹Ù…±Õ•Ì¤íÉ•ÑÕÉ¸¡¤ôôõ±¼ýí¡¥ émt±±½Üémuôèí¡¥ éÍÑ…Ñ=É‘•È¹™¥±Ñ•È ¡m­t¤ôùÙm­tôôõ¡¤¤¹µ…À ¡m­t¤ôù¬¤±±½ÜéÍÑ…Ñ=É‘•È¹™¥±Ñ•È ¡m­t¤ôùÙm­tôôõ±¼¤¹µ…À ¡m­t¤ôù¬¥ôíôì(€€€½¹ÍÐÉ•™•É•¹•áÑÉ•µ•Ìõ•áÑÉ•µ•Ì¡‰•ÍÐ¹…‰Í½±ÕÑ•}É…Ñ¥¹}P¤ì(€€€½¹ÍÐ…‘‘I½Üô¡…±Ð±¥¹‘•à±É•™•É•¹”õ™…±Í”¤ôùì(€€€€€½¹ÍÐ•àõ•áÑÉ•µ•Ì¡…±Ð¹…‰Í½±ÕÑ•}É…Ñ¥¹}P¤ì(€€€€€½¹ÍÐÉ½Üõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰½µÁ…É¥Í½¸µÉ½Üˆ¬¡É•™•É•¹”üˆ½µÁ…É¥Í½¸µÉ•™•É•¹”ˆèˆˆ¤¤íÉ½Ü¹Í•ÑÑÑÉ¥‰ÕÑ” ‰É½±”ˆ°‰É½Üˆ¤ì(€€€€€½¹ÍÐ•±°ô¡±Ì±±…‰•°¤ôùí½¹ÍÐ•°õ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰½µÁ…É¥Í½¸µ•±°€ˆ­±Ì¤í•°¹Í•ÑÑÑÉ¥‰ÕÑ” ‰É½±”ˆ°‰•±°ˆ¤ì(€€€€€€€•°¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰½µÁ…É¥Í½¸µµ½‰¥±”µ±…‰•°ˆ±±…‰•°¤¤íÉ½Ü¹…ÁÁ•¹¡•°¤íÉ•ÑÕÉ¸•°íôì(€€€€€½¹ÍÐ¹…µ”õ•±° ‰½µÁ…É¥Í½¸µ¹…µ”ˆ°‹¶n®ÎÐˆ¤í¹…µ”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰É½±”ˆ°‰É½Ý¡•…‘•Èˆ¤ì(€€€€€¹…µ”¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ÍÑÉ½¹œˆ°ˆˆ±É•™•É•¹”ü‹ªÒ²â„€Ç²"s²rˆè‹®2²V €ˆ¬¡¥¹‘•à¬Ä¤¤¤ì(€€€€€½¹ÍÐ…ÁÁ±¥•õ©½¥¹Ñ±±½…Ñ¥½¹1…‰•±Ì¡…±Ð¤ì(€€€€€¥˜ …É•™•É•¹”˜™…ÁÁ±¥•¹±•¹Ñ ¥¹…µ”¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Íµ…±°ˆ°‰¡¥¹Ð©½¥¹Ðµ…±Ðµ½ÁÑ¥½¹Ìˆ±…ÁÁ±¥•¹µ…À¡àôùà¹±…‰•°¬ˆ€ˆ­à¹Ù…±Õ”¤¹©½¥¸ ˆ€¼€ˆ¤¤¤ì(€€€€€¥˜ …É•™•É•¹”˜™É½ÕÁ•˜™É•ÁÉ•Í•¹Ñ…Ñ¥Ù•%¹‘¥•Ì¹¡…Ì¡¥¹‘•à¤¥ì(€€€€€€€½¹ÍÐ½Õ¹ÐõÉ½ÕÁÌ¹™¥¹¡œôùœ¹É•ÁÉ•Í•¹Ñ…Ñ¥Ù”ôôõ¥¹‘•à¤¹µ•µ‰•ÉÌ¹±•¹Ñ ì(€€€€€€€¥˜¡½Õ¹Ð¥¹…µ”¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Íµ…±°ˆ°‰¡¥¹Ðˆ°‹²rƒ²
°ƒ®Ú¶>°€ˆ­½Õ¹Ð¬‹ªÂpˆ¤¤ì(€€€€€ô(€€€€€™½È¡½¹ÍÐm¤±m­•ä±±…‰•°±½±½Éut½˜ÍÑ…Ñ=É‘•È¹•¹ÑÉ¥•Ì ¤¥ì(€€€€€€€½¹ÍÐ•°õ•±° ‰½µÁ…É¥Í½¸µÍÑ…Ð½µÁ…É¥Í½¸µÍÑ…Ð´ˆ­¤±±…‰•°¤ì(€€€€€€€•°¹™¥ÉÍÑ¡¥±¹ÍÑå±”¹½±½Èõ½±½Èì(€€€€€€€½¹ÍÐØõ…±Ð¹…‰Í½±ÕÑ•}É…Ñ¥¹}Qm­•åt±‰…Í”õ‰•ÍÐ¹…‰Í½±ÕÑ•}É…Ñ¥¹}Qm­•åtì(€€€€€€€½¹ÍÐÙ…±Õ•9½‘”õ‘•Í¥¹9½‘” ‰ÍÑÉ½¹œˆ°ˆˆ±¹Õµ‰•È¡Ø¤¤ì(€€€€€€€¥˜ …É•™•É•¹”¥í½¹ÍÐ¡…¹”õ•à¹¡¥ ¹¥¹±Õ‘•Ì¡­•ä¤˜˜…É•™•É•¹•áÑÉ•µ•Ì¹¡¥ ¹¥¹±Õ‘•Ì¡­•ä¤ü‹²ÖsªÎ€ƒ²*“¶¼ƒ®ÎªÊôˆé•à¹±½Ü¹¥¹±Õ‘•Ì¡­•ä¤˜˜…É•™•É•¹•áÑÉ•µ•Ì¹±½Ü¹¥¹±Õ‘•Ì¡­•ä¤ü‹²Ös²‚ ƒ²*“¶¼ƒ®ÎªÊôˆèˆˆì(€€€€€€€€€¥˜¡¡…¹”¥í½¹ÍÐµ…É¬õ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰•áÑÉ•µ”µ¡…¹”ˆ¤íµ…É¬¹Ñ¥Ñ±”õ¡…¹”íµ…É¬¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ±¡…¹”¤íÙ…±Õ•9½‘”¹…ÁÁ•¹¡µ…É¬¤íõô(€€€€€€€•°¹…ÁÁ•¹¡Ù…±Õ•9½‘”¤ì(€€€€€€€½¹ÍÐÍÕˆõ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰½µÁ…É¥Í½¸µÍÑ…ÐµÍÕˆˆ¤ì(€€€€€€€ÍÕˆ¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Íµ…±°ˆ°‰½µÁ…É¥Í½¸µÉ…Ñ¥¼ˆ±¹Õµ‰•È¡…±Ð¹Á•É•¹Ñ}½™}™¥¹…±}Qm­•åt°È¤¬ˆ”ˆ¤¤ì(€€€€€€€¥˜ …É•™•É•¹”˜™9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Ø¤˜™9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡‰…Í”¤¥ì(€€€€€€€€€½¹ÍÐ‘•±Ñ„õØµ‰…Í”ì(€€€€€€€€€ÍÕˆ¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Íµ…±°ˆ°‰½µÁ…É¥Í½¸µ‘•±Ñ„ˆ±‘•±Ñ„øÀüˆ¬ˆ­¹Õµ‰•È¡‘•±Ñ„¤é‘•±Ñ„ðÀü‹Š"Hˆ­¹Õµ‰•È µ‘•±Ñ„¤èˆÀˆ¤¤ì(€€€€€€€ô(€€€€€€€•°¹…ÁÁ•¹¡ÍÕˆ¤ì(€€€€€ô(€€€€€½¹ÍÐµ•ÑÉ¥Œô¡±Ì±±…‰•°±Ù…±Õ”¤ôù•±°¡±Ì±±…‰•°¤¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ÍÑÉ½¹œˆ°ˆˆ±Ù…±Õ”¤¤ì(€€€€€µ•ÑÉ¥Œ ‰½µÁ…É¥Í½¸µ‘ÁÌˆ°‹ªÒ²â„ALˆ±¹Õµ‰•È¡…±Ð¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸°Ä¤¤ì(€€€€€µ•ÑÉ¥Œ ‰½µÁ…É¥Í½¸µ±½ÍÌˆ°‰ALƒ²Â£²vÐˆ±É•™•É•¹”ü‹ŠPˆé¹Õµ‰•È¡…±Ð¹½‰Í•ÉÙ•‘}‘ÁÍ}±½ÍÍ}ÁÐ°Ì¤¬ˆ”ˆ¤ì(€€€€€µ•ÑÉ¥Œ ‰½µÁ…É¥Í½¸µÍ•´ˆ°‰M4ˆ°‹
Äˆ­¹Õµ‰•È¡…±Ð¹Í¥µ}Í•´°È¤¤ì(€€€€€µ•ÑÉ¥Œ ‰½µÁ…É¥Í½¸µµ½Ù”ˆ°‹®Ú®ÂÀƒ²vÓ®>d€¡¤ˆ±É•™•É•¹”ü‹ŠPˆé¹Õµ‰•È ÄÀÀ©…±Ð¹É…Ñ¥¹}µ½Ù•‘}™É…Ñ¥½¹}°Ä¤¬ˆ”ˆ¤ì(€€€€€½¹ÍÐÙ•É‘¥ÐõÉ•™•É•¹”ü‹ªâÃ²’ ƒ¶n®ÎÐˆé…±Ð¹Á…¥ÉÝ¥Í•|äÕ}±…‰•°ôôô‰=	MIY}9I}	UQ}1=]I}Q|äÔˆ(€€€€€€€€üˆäÔ”ƒªâÃ²’ ƒ®
»²v0ˆé…±Ð¹Á…¥ÉÝ¥Í•|äÕ}±…‰•°ôôô‰=	MIY}9I}U9IM=1Y}Q|äÔˆ(€€€€€€€€üˆäÔ”ƒ²jÃ²^Ðƒ®¾ã¶fW²‚TˆèˆäÔ”ƒ®æªÖ@ƒ®¾ã¶fW²vàˆì(€€€€€•±° ‰½µÁ…É¥Í½¸µÙ•É‘¥Ðˆ°ˆäÔ”ƒ®æªÖ@ˆ¤¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ±É•™•É•¹”üˆˆè‰…±ÐµÙ•É‘¥Ðˆ±Ù•É‘¥Ð¤¤ì(€€€€€Ñ…‰±”¹…ÁÁ•¹¡É½Ü¤ì(€€€€€É•ÑÕÉ¸É½Üì(€€€ôì(€€€½¹ÍÐÉ•¹‘•É±Ñ•É¹…Ñ¥Ù•I½ÝÌô ¤ôùì(€€€€€Ñ…‰±”¹É•Á±…•¡¥±‘É•¸¡¡•…‘•È¤ì(€€€€€…‘‘I½Ü¡‰•ÍÐ°À±ÑÉÕ”¤ì(€€€€€™½È¡½¹ÍÐm¥¹‘•à±…±Ñt½˜…±ÑÌ¹•¹ÑÉ¥•Ì ¤¥ì(€€€€€€€¥˜ …É½ÕÁ•‘ññ…±Ñ•É¹…Ñ¥Ù•AÉ•Í•¹Ñ…Ñ¥½¹±±ññÉ•ÁÉ•Í•¹Ñ…Ñ¥Ù•%¹‘¥•Ì¹¡…Ì¡¥¹‘•à¤¤(€€€€€€€€€…‘‘I½Ü¡…±Ð±¥¹‘•à¤ì(€€€€€ô(€€€€€¥˜¡É½ÕÁ•¥ì(€€€€€€€Ù¥•Ý9½Ñ”¹Ñ•áÑ½¹Ñ•¹Ðô‹®2¶Fp€ˆ­É½ÕÁÌ¹±•¹Ñ ¬‹ªÂpƒ
Üƒ²‚²ÊÐ€ˆ­…±ÑÌ¹±•¹Ñ ¬‹ªÂpˆì(€€€€€€€Ñ½±”¹Ñ•áÑ½¹Ñ•¹Ðõ…±Ñ•É¹…Ñ¥Ù•AÉ•Í•¹Ñ…Ñ¥½¹±°ü‹®2¶Fpƒ¶n®ÎÐƒ®ÎÓªâÀˆè‹²‚²ÊÐ€ˆ­…±ÑÌ¹±•¹Ñ ¬‹ªÂpƒ®ÎÓªâÀˆì(€€€€€€€Ñ½±”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ•áÁ…¹‘•ˆ±MÑÉ¥¹œ¡…±Ñ•É¹…Ñ¥Ù•AÉ•Í•¹Ñ…Ñ¥½¹±°¤¤ì(€€€€€ô(€€€ôì(€€€¥˜¡Ñ½±”¥Ñ½±”¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùì(€€€€€…±Ñ•É¹…Ñ¥Ù•AÉ•Í•¹Ñ…Ñ¥½¹±°ô……±Ñ•É¹…Ñ¥Ù•AÉ•Í•¹Ñ…Ñ¥½¹±°ì(€€€€€É•¹‘•É±Ñ•É¹…Ñ¥Ù•I½ÝÌ ¤ì(€€€ô¤ì(€€€É•¹‘•É±Ñ•É¹…Ñ¥Ù•I½ÝÌ ¤ì(€€€±¥ÍÐ¹…ÁÁ•¹¡Ñ…‰±”¤ì(€ô(€€ ‰•µÁÑäµÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õÑÉÕ”ì ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õ™…±Í”ì(€É•¹‘•ÉI•ÍÕ±Ñ½¹Ñ•áÑMÑ…Ñ”¡Á…å±½…¤ì(€É•¹‘•É)½¥¹Ñ±±½…Ñ¥½¸¡‰•ÍÐ±Á…å±½…¹©½¥¹Ñ}Í½Á”¤ì(€¥˜¡ÑåÁ•½˜ÕÁ‘…Ñ•UÍ•ÉÕ¥‘”ôôô‰™Õ¹Ñ¥½¸ˆ¥ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•…‘M•ÍÍ¥½¸¡¥±¥¹±Õ‘•I•ÍÕ±ÐõÑÉÕ”±¡¥ÍÑ½Éäõ™…±Í”¤ì(€€¼¼P½¹±ä¸¼¹½ÐÁ…ÉÍ”„É•ÍÕ±Ð™¥±”‘ÕÉ¥¹œ½É‘¥¹…Éä‰±½­•½…Ñ¥Ù”Á½±±Ì¸(€½¹ÍÐÁÉ•™¥àôˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­¥ì(€½¹ÍÐ±½¹ÉÕ¸õ…Ý…¥Ð…Á¤¡ÁÉ•™¥à¬ˆ½±½¹ÉÕ¸½ÍÑ…ÑÕÌˆ¤ì(€½¹ÍÐ•áÑ•¹‘•õ±½¹ÉÕ¸¹•¹…‰±•ôôõÑÉÕ”ì(€½¹ÍÐÁÉ½É•ÍÌõ•áÑ•¹‘•ý±½¹ÉÕ¸é…Ý…¥Ð…Á¤¡ÁÉ•™¥à¬ˆ½ÍÑ…ÑÕÌˆ¤ì(€½¹ÍÐ•±¥¥‰±”õ•áÑ•¹‘•ý±½¹ÉÕ¹M…Ù•‘I•ÍÕ±Ñ¥ÍÁ±…å…‰±”¡ÁÉ½É•ÍÌ¤è(€€€É•½É‘•‘]½É­•ÉMÑ…ÑÕÌ¡ÁÉ½É•ÍÌ¤¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤ì(€½¹ÍÐÍ¹…ÁÍ¡½ÐõíÁÉ½É•ÍÌ±É•ÍÕ±Ðé¹Õ±°±±½¹ÉÕ¸é•áÑ•¹‘•‘ôì(€¥˜ …¥¹±Õ‘•I•ÍÕ±ÑññÁÉ½É•ÍÌ¹…Ñ¥Ù•ñð…ÁÉ½É•ÍÌ¹É•ÍÕ±Ñ}É•…‘åñð …•±¥¥‰±”˜˜…¡¥ÍÑ½Éä¤¤(€€€É•ÑÕÉ¸Í¹…ÁÍ¡½Ðì(€ÑÉåì(€€€Í¹…ÁÍ¡½Ð¹É•ÍÕ±Ðõ…Ý…¥Ð…Á¤¡ÁÉ•™¥à¬¡•áÑ•¹‘•üˆ½±½¹ÉÕ¸½É•ÍÕ±Ðˆèˆ½É•ÍÕ±Ðˆ¤¤ì(€€€Í¹…ÁÍ¡½Ð¹É•ÍÕ±ÑM½Á”õÕÉÉ•¹ÑI•ÍÕ±Ñ5…Ñ¡•ÍMÑ…ÑÕÌ¡ÁÉ½É•ÍÌ±Í¹…ÁÍ¡½Ð¹É•ÍÕ±Ð±•áÑ•¹‘•¤ü‰ÕÉÉ•¹Ðˆè‰Í…Ù•ˆì(€€€€¼¼ÍÑ…ÑÕÌ½É•ÍÕ±Ðµ¥Íµ…Ñ ¥Ì¹½Ð„™É•Í ÍÕ•ÍÍ™Õ°¥¹Ù½…Ñ¥½¸¸-••À(€€€€¼¼Ñ¡”…ÑÕ…°É•ÍÕ±Ð…Ù…¥±…‰±”½¹±ä…Ì…¸•áÁ±¥¥Ñ±äÍ•±•Ñ•Í…Ù•Ù¥•Ü¸(€€€¥˜¡Í¹…ÁÍ¡½Ð¹É•ÍÕ±ÑM½Á”ôôô‰Í…Ù•ˆ˜˜…¡¥ÍÑ½Éä¥Í¹…ÁÍ¡½Ð¹É•ÍÕ±Ðõ¹Õ±°ì(€õ…Ñ ¡•ÉÉ½È¥ì(€€€Í¹…ÁÍ¡½Ð¹É•ÍÕ±Ðõ¹Õ±°íÍ¹…ÁÍ¡½Ð¹É•ÍÕ±ÑÉÉ½Èõ•ÉÉ½È¹µ•ÍÍ…”ì(€ô(€É•ÑÕÉ¸Í¹…ÁÍ¡½Ðì)ô)™Õ¹Ñ¥½¸É•¹‘•Éá•ÕÑ¥½¹M¹…ÁÍ¡½Ð¡Í¹…ÁÍ¡½Ð¥ì(€É•¹‘•ÉAÉ½É•ÍÌ¡Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌ¤ì(€¥˜¡Í¹…ÁÍ¡½Ð¹É•ÍÕ±ÑM½Á”ôôô‰Í…Ù•‰ññÍ¹…ÁÍ¡½Ð¹É•ÍÕ±ÑÉÉ½È¥ì(€€€‘•Í¥¹IÕ¹•Ñ…¥±Ì¡™…±Í”¤ì(€€€ÍÑ…Ñ”¹Í…Ù•‘I•ÍÕ±Ñ=¹±äõ	½½±•…¸¡Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌü¹É•ÍÕ±Ñ}É•…‘ä˜˜…Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌü¹…Ñ¥Ù”¤ì(€€€¥˜ …ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸¥ì(€€€€€±•…ÉI•ÍÕ±Ñ½¹Ñ•áÐ ¤ì(€€€€€€ ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õÑÉÕ”ì ‰•µÁÑäµÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õ™…±Í”ì(€€€ô(€€€€ ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ð¬õÍ¹…ÁÍ¡½Ð¹É•ÍÕ±ÑÉÉ½Èü(€€€€€€ˆƒ
Üƒ²‚²z”ƒªÊÃªÎðƒ²†Ã¶j0ƒ².“¶2 è€ˆ­Í¹…ÁÍ¡½Ð¹É•ÍÕ±ÑÉÉ½Èè(€€€€€€ˆƒ
Üƒ²‚²z”ƒªÊÃªÎó²f ƒ¶b²z°ƒ².“¶Z$ƒªâÃ®†w²v`ƒ²vó²æ`ƒ®¾ã¶fW²vàˆì(€€€¥˜ …Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌü¹…Ñ¥Ù”€˜˜É•½É‘•‘]½É­•ÉMÑ…ÑÕÌ¡Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌ¤ôôô‰	UQ}a!UMQˆ¤(€€€€€€ ‰ÉÕ¸µ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹¶C²$ƒ²¶Vpƒ®>®.°ƒ
ÜƒªÊÃªÎðƒ¶fW²vàƒ¶V²jPˆì(€€€€¼¼Ù•É¥™¥••¥±¥¹œÍÑ¥±°ÁÉ½¡¥‰¥ÑÌÉ•ÍÕµ”ìÉ•ÍÕ±ÐÉ•…™…¥±ÕÉ”¥Ì(€€€€¼¼¹½ÐÁ•Éµ¥ÍÍ¥½¸Ñ¼ÉÕ¸µ½É”…¹‘¥‘…Ñ•Ì¸(€€€ÍÑ…Ñ”¹±½¹ÉÕ¹½µÁ±•Ñ•õ	½½±•…¸ …Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌü¹…Ñ¥Ù”˜˜(€€€€€É•½É‘•‘]½É­•ÉMÑ…ÑÕÌ¡Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌ¤ôôô‰	UQ}a!UMQˆ¤ì(€€€‰ÕÑÑ½¹MÑ…Ñ”¡	½½±•…¸¡Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌü¹…Ñ¥Ù”¤±™…±Í”¤ì(€ô(€¥˜¡Í¹…ÁÍ¡½Ð¹É•ÍÕ±Ð˜˜…ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸¥ì(€€€É•¹‘•ÉI•ÍÕ±Ð¡Í¹…ÁÍ¡½Ð¹É•ÍÕ±Ð±Í¹…ÁÍ¡½Ð¹É•ÍÕ±ÑM½Á”¤ì(€€€½¹ÍÐÝ½É­•ÈõÉ•½É‘•‘]½É­•ÉMÑ…ÑÕÌ¡Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌ¤ì(€€€‘•Í¥¹IÕ¹•Ñ…¥±Ì¡Í¹…ÁÍ¡½Ð¹É•ÍÕ±ÑM½Á”ôôô‰ÕÉÉ•¹Ðˆ˜˜…Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌ¹…Ñ¥Ù”˜˜(€€€€€€…Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌ¹™…¥±ÕÉ•}‘¥…¹½ÍÑ¥Œ˜˜¡Ý½É­•Èôôô‰	UQ}a!UMQ‰ññÝ½É­•È¹ÍÑ…ÉÑÍ]¥Ñ  ‰AMLˆ¤¤¤ì(€ô)ô)…Íå¹Œ™Õ¹Ñ¥½¸Á½±±=¹”¡…¹¹½Õ¹•9•Ýá•ÕÑ¥½¸õ™…±Í”¤ì(€¥˜ …ÍÑ…Ñ”¹Í•ÍÍ¥½¸¥É•ÑÕÉ¸ì(€½¹ÍÐ¥õÍÑ…Ñ”¹Í•ÍÍ¥½¸±•Á½ õÍÑ…Ñ”¹Á½±±Á½ ì(€€¼¼]¡¥±”¥ÌÙ¥•Ý•°¹••‘Ì½¹±äÍÑ…ÑÕÌì™•Ñ ÌÉ•ÍÕ±Ð½¸É•ÑÕÉ¸¸(€½¹ÍÐÍ¹…ÁÍ¡½Ðõ…Ý…¥ÐÉ•…‘M•ÍÍ¥½¸¡¥°…ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸¤ì(€¥˜¡¥„ôõÍÑ…Ñ”¹Í•ÍÍ¥½¹ññ•Á½ „ôõÍÑ…Ñ”¹Á½±±Á½ ¥É•ÑÕÉ¸ì(€½¹ÍÐ½‰Í•ÉÙ•‘Ñ¥Ù”õÍÑ…Ñ”¹ÉÕ¹¹¥¹œì(€É•¹‘•Éá•ÕÑ¥½¹M¹…ÁÍ¡½Ð¡Í¹…ÁÍ¡½Ð¤ì(€€¼¼¹•Ü…­¹½Ý±•‘•¥¹Ù½…Ñ¥½¸½È½‰Í•ÉÙ•…Ñ¥Ù—ŠIÑ•Éµ¥¹…°™…¥±ÕÉ”¥Ì¹½Ð„¡¥ÍÑ½É¥…°…±•ÉÐ¸(€½¹ÍÐÝ½É­•ÈõÉ•½É‘•‘]½É­•ÉMÑ…ÑÕÌ¡Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌ¤ì(€½¹ÍÐÑ•Éµ¥¹…±…¥±ÕÉ”ô…Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌü¹…Ñ¥Ù”˜™l‰	1=-}=I}AIQ%0ˆ°‰AIQ%1}=I}	1=-‰t¹¥¹±Õ‘•Ì¡Ý½É­•È¤ì(€¥˜ ¡…¹¹½Õ¹•9•Ýá•ÕÑ¥½¹ññ½‰Í•ÉÙ•‘Ñ¥Ù”¤˜™Ñ•Éµ¥¹…±…¥±ÕÉ”˜™ÑåÁ•½˜‘•Í¥¹I•½É‘9½Ñ¥”ôôô‰™Õ¹Ñ¥½¸ˆ¥ì(€€€‘•Í¥¹I•½É‘9½Ñ¥” ‹ªÎ²
Àƒ².“¶Z$ƒ²Â£®. ƒ
Ü€ˆ¬ ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ð±ÑÉÕ”°‰¥µÁ½ÉÑ…¹Ðˆ¤ì(€€€‘•Í¥¹A±…•9½Ñ¥” ¤ì(€ô)ô)™Õ¹Ñ¥½¸¡…¹‘±•A½±±…¥±ÕÉ”¡•ÉÈ±¥¤ì(€¥˜¡¥„ôõÍÑ…Ñ”¹Í•ÍÍ¥½¸¥É•ÑÕÉ¸ì(€‘•Í¥¹IÕ¹•Ñ…¥±Ì¡™…±Í”¤ì(€¥˜¡•ÉÈ¹µ•ÍÍ…”ôôô‰MMM%=9}9=Q}=U9ˆ¤ì(€€€€¼¼É•µ•µ‰•É•%™É½´…¹½Ñ¡•ÈA¥Ì¹½Ð•Ù¥‘•¹”½˜„±½…°Í•ÍÍ¥½¸¸(€€€ÍÑ…Ñ”¹Í•ÍÍ¥½¸ôˆˆì(€€€ÍÑ…Ñ”¹…¹•±A•¹‘¥¹œõ™…±Í”ì(€€€ÍÑ…Ñ”¹ÉÕ¹I•ÍÕ±ÑI•…‘äõ™…±Í”ì(€€€ÍÑ…Ñ”¹ÉÕ¹MÑ…ÑÕÍ-¹½Ý¸õ™…±Í”íÍÑ…Ñ”¹Í…Ù•‘I•ÍÕ±Ñ=¹±äõ™…±Í”ì(€€€ÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¸õ™…±Í”ì(€€€€ ‰Í•ÍÍ¥½¸µ¥ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹²^²v0ˆì(€€€€ ‰ÉÕ¸µ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹ªâÃ®†tƒ²^²v0ˆì(€€€€ ‰ÁÉ½É•ÍÌµ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹¶>'ªÂ ƒªâÃ®†tƒ²^²v0ˆì(€€€€ ‰ÁÉ½É•ÍÌµÁÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹ŠLˆì(€€€€ ‰ÁÉ½É•ÍÌµ‰…Èˆ¤¹ÍÑå±”¹Ý¥‘Ñ ôˆÀ”ˆì(€€€€ ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹¶b²z°A²^@ƒ²ã²`ƒ¶23²vó²vÐƒ²^²*×®.#®.¸ˆì(€€€€ ‰•¹Ù¥É½¹µ•¹Ðµ‰Õ¥±µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹².“¶Z$ƒ²ã²`ƒªâÃ®†tƒ²^²v0ƒ
Üƒ¶b²z°ƒ²“²æ`ƒ²¶s²f ƒ®ÎªÂpˆì(€€€¥˜ …ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸¥ì ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õÑÉÕ”ì ‰•µÁÑäµÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õ™…±Í”íô(€€€É•™É•Í¡I•ÍÕ±Ñ9…Ù¥…Ñ¥½¸ ¤ì(€€€ÑÉåí±½…±MÑ½É…”¹É•µ½Ù•%Ñ•´ ‰Í¥µ}Í•½¹‘…Éå}Í•ÍÍ¥½¹}¥ˆ¤íõ…Ñ¡íô(€€€‰ÕÑÑ½¹MÑ…Ñ”¡™…±Í”±™…±Í”¤ì(€€€Í•Ñ9½Ñ¥” ‹¶b²z°A²^@ƒ¶VÓ®.äƒ²ã²c²vÐƒ²^²*×®.#®.¸ƒ®.“®–àƒ²îÓ¶N£¶Ã²^C²pƒ®ž3®N€ƒ²ã²c²vðƒ²"`ƒ²z#²*×®.#®.¸ˆ±ÑÉÕ”¤ì(€€€É•ÑÕÉ¸ì€¼¼MÑ½ÀÁ½±±¥¹œÑ¡¥Ìµ¥ÍÍ¥¹œ%¸(€ô(€ÍÑ…Ñ”¹ÉÕ¹MÑ…ÑÕÍ-¹½Ý¸õ™…±Í”íÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¸õÑÉÕ”ì(€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±™…±Í”¤ì(€€ ‰ÉÕ¸µ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹².“¶Z$ƒ²¶pƒ®¾ã¶fW²vàˆì(€€ ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹®†s²î°ƒ²s®Êƒ²¶pƒ²†Ã¶j0ƒ².“¶2 ƒ
Üƒ®ž#²ž®ž$ƒªÒ²â‡²v ƒ¶b²z°ƒ².“¶Z$ƒ²¶s®–ðƒ²šw®ª¶Vc²ž ƒ²V+²*×®.#®.¸ˆì(€€ ‰•¹Ù¥É½¹µ•¹Ðµ‰Õ¥±µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹².“¶Z$ƒ²ã²c²v`ƒ¶fcªÊôƒ²’®æƒ²¶pƒ®¾ã¶fW²vàƒ
Üƒ¶b²z°ƒ²“²æ`ƒ²¶s²f ƒ®ÎªÂpˆì(€½¹ÍÐÍ…Ù•ô ‰ÁÉ•Ù¥½ÕÌµÉ•ÍÕ±Ðµ‰Ñ¸ˆ¤í¥˜¡Í…Ù•¥Í…Ù•¹‘¥Í…‰±•õÑÉÕ”ì(€ÍÑ…Ñ”¹Á½±±…¥±ÕÉ•Ìõ5…Ñ ¹µ¥¸¡ÍÑ…Ñ”¹Á½±±…¥±ÕÉ•Ì¬Ä°Ô¤ì(€ÍÑ…Ñ”¹¹•áÑA½±±Ðõ…Ñ”¹¹½Ü ¤­5…Ñ ¹µ¥¸ ÌÀÀÀÀ°ÄÐÀÀ©5…Ñ ¹Á½Ü È±ÍÑ…Ñ”¹Á½±±…¥±ÕÉ•Ì¤¤ì(€Í•Ñ9½Ñ¥” ‹®†s²î°ƒ²s®Êƒ²¶pƒ²†Ã¶j0ƒ²b“®–`ƒ
Üƒ²^ÃªÊÃ²vƒ¶fW²vã¶Vc®*Pƒ®>g²V ƒ²z³².s®>ƒªÂªÊ§²vƒ®*c®š÷®.#®.¸ˆ±ÑÉÕ”¤ì)ô)™Õ¹Ñ¥½¸‰•¥¹A½±±¥¹œ ¤ì(€¥˜¡ÍÑ…Ñ”¹Á½±±Q¥µ•È„ôõ¹Õ±°¥±•…É%¹Ñ•ÉÙ…°¡ÍÑ…Ñ”¹Á½±±Q¥µ•È¤ì(€ÍÑ…Ñ”¹Á½±±Q¥µ•ÈõÍ•Ñ%¹Ñ•ÉÙ…°  ¤ôùì(€€€€¼¼Ù•É¥™¥•™Õ±°µ‰Õ‘•ÐÉ•ÍÕ±Ð…¹¹½Ð…¥¸¹•Ü…Í•Ì‰äÁ…ÍÍ¥Ù”É•…‘Ì¸(€€€€¼¼-••ÀÁ½±±¥¹œ¥˜É•ÍÕ±ÐÉ•¹‘•É¥¹œ™…¥±•ì•áÁ±¥¥ÐÉ•ÍÑ½É”É•µ…¥¹ÌÉ•…‘…‰±”¸(€€€¥˜¡ÍÑ…Ñ”¹ÉÕ¹MÑ…ÑÕÍ-¹½Ý¸˜™ÍÑ…Ñ”¹±½¹ÉÕ¹½µÁ±•Ñ•€˜˜€¡ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¹ñð„ ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸¤¥É•ÑÕÉ¸ì(€€€¥˜¡ÍÑ…Ñ”¹‰ÕÍåññÍÑ…Ñ”¹Á½±±	ÕÍåñð…ÍÑ…Ñ”¹Í•ÍÍ¥½¹ñð(€€€€€€…Ñ”¹¹½Ü ¤ñÍÑ…Ñ”¹¹•áÑA½±±Ñññ…Ñ”¹¹½Ü ¤ñÍÑ…Ñ”¹¹•áÑA…ÍÍ¥Ù•A½±±Ð¥É•ÑÕÉ¸ì(€€€ÍÑ…Ñ”¹Á½±±	ÕÍäõÑÉÕ”ì(€€€½¹ÍÐ¥õÍÑ…Ñ”¹Í•ÍÍ¥½¸±•Á½ õÍÑ…Ñ”¹Á½±±Á½ ì(€€€Á½±±=¹” ¤¹Ñ¡•¸  ¤ôùì(€€€€€¥˜¡¥ôôõÍÑ…Ñ”¹Í•ÍÍ¥½¸˜™•Á½ ôôõÍÑ…Ñ”¹Á½±±Á½ ¥ì(€€€€€€€ÍÑ…Ñ”¹Á½±±…¥±ÕÉ•ÌôÀíÍÑ…Ñ”¹¹•áÑA½±±ÐôÀì(€€€€€ô(€€€ô¤¹…Ñ ¡•ÉÈôùì(€€€€€¥˜¡¥ôôõÍÑ…Ñ”¹Í•ÍÍ¥½¸˜™•Á½ ôôõÍÑ…Ñ”¹Á½±±Á½ ¥¡…¹‘±•A½±±…¥±ÕÉ”¡•ÉÈ±¥¤ì(€€€ô¤¹™¥¹…±±ä  ¤ôùíÍÑ…Ñ”¹Á½±±	ÕÍäõ™…±Í”íô¤ì(€ô°ÄÐÀÀ¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸±½…‘I••¹ÑM•ÍÍ¥½¹Ì¡¥¹±Õ‘•MÕµµ…ÉäõÑÉÕ”¤ì(€€¼¼MÑ…ÉÑÕÀÕÍ•ÌÑ¡”½É¥¥¹…°±¥¡ÑÝ•¥¡Ð¥¹‘•à¸áÁ±¥¥ÐÉ•™É•Í …‘‘¥Ñ¥½¹…±±ä(€€¼¼É•ÅÕ•ÍÑÌ‰½Õ¹‘•Í…Ù•½‰Í•ÉÙ…Ñ¥½¹Ìì¹•¥Ñ¡•ÈÁ…Ñ ÍÑ…ÉÑÌ…¹ä…±Õ±…Ñ¥½¸¸(€½¹ÍÐ‰…Í”ôˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ìˆì(€½¹ÍÐÉ•ÅÕ•ÍÐõ‘•Í¥¹U¤¹É•…‘äü¬­‘•Í¥¹U¤¹¡¥ÍÑ½ÉåI•ÅÕ•ÍÐèÀì(€½¹ÍÐ‘…Ñ„õ…Ý…¥Ð…Á¤¡¥¹±Õ‘•MÕµµ…Éäý‰…Í”¬ˆý¥¹±Õ‘•}ÍÕµµ…ÉäõÑÉÕ”ˆé‰…Í”¤ì(€¥˜¡‘•Í¥¹U¤¹É•…‘ä˜™É•ÅÕ•ÍÐ„ôõ‘•Í¥¹U¤¹¡¥ÍÑ½ÉåI•ÅÕ•ÍÐ¥É•ÑÕÉ¸ì(€¥˜¡‘…Ñ„¹É•…‘}½¹±ä„ôõÑÉÕ•ññ‘…Ñ„¹¹…Ñ¥Ù•}…±±Í}¹½Ü„ôôÁñð(€€€€€…ÉÉ…ä¹¥ÍÉÉ…ä¡‘…Ñ„¹Í•ÍÍ¥½¹Ì¤¥Ñ¡É½ÜÉÉ½È ‰MMM%=9}1%MQ}I}=91e}=9QIPˆ¤ì(€½¹ÍÐ±¥ÍÐô ‰É••¹ÐµÍ•ÍÍ¥½¸µ¥ˆ¤ì(€€¼¼AÉ•Í•ÉÙ”Ñ¡”Í•±•Ñ¥½¸…ÐÉ•ÍÁ½¹Í”Ñ¥µ”°¹½Ð…ÐÉ•ÅÕ•ÍÐÑ¥µ”èÑ¡”ÕÍ•È(€€¼¼µ…äÍ•±•Ð„‘¥™™•É•¹ÐÍ…Ù•É•½ÉÝ¡¥±”Ñ¡¥ÌÉ•…µ½¹±äP¥ÌÁ•¹‘¥¹œ¸(€½¹ÍÐÍ•±•Ñ•õ±¥ÍÐ¹Ù…±Õ”ì(€±¥ÍÐ¹É•Á±…•¡¥±‘É•¸¡½ÁÑ¥½¸ ˆˆ°‹²vÐA²v`ƒ²‚²z—®Bpƒ²ã²`ƒ²ƒ¶tˆ¤¤ì(€™½È¡½¹ÍÐ¥Ñ•´½˜‘…Ñ„¹Í•ÍÍ¥½¹Ì¤ì(€€€¥˜¡ÑåÁ•½˜¥Ñ•´¹Í•ÍÍ¥½¹}¥„ôô‰ÍÑÉ¥¹œ‰ñð(€€€€€€€„½ym„µ˜À´åuìÈÁô¼¹Ñ•ÍÐ¡¥Ñ•´¹Í•ÍÍ¥½¹}¥¤¥½¹Ñ¥¹Õ”ì(€€€½¹ÍÐ±…‰•°ô¡ÍÁ•1…‰•±Ím¥Ñ•´¹±…ÍÌ¬ˆ¼ˆ­¥Ñ•´¹ÍÁ•uñð(€€€€€¥Ñ•´¹±…ÍÌ¬ˆƒ
Ü€ˆ­¥Ñ•´¹ÍÁ•Œ¤¹ÍÁ±¥Ð ˆ€ ˆ¥lÁtì(€€€½¹ÍÐÍÑ…ÑÕÌõ¥Ñ•´¹É•ÍÕ±Ñ}Í…Ù•ü‹ªÊÃªÎðƒ²‚²z”ˆè(€€€€€€¡ì(€€€€€€€9=Q}MQIQè‹ªÎ²
Àƒ®2ªâÀˆ°(€€€€€€€EUUè‹ªÎ²
Àƒ®2ªâÀƒ®bC®*Pƒ²z³ªÂpƒ¶V²jPˆ°(€€€€€€€IU99%9è‹ªÎ²
Àƒ²’Dƒ®bC®*Pƒ²z³ªÂpƒ¶V²jPˆ°(€€€€€€€AUM}UMI}90è‹²
³²j§²z@ƒ²’G®. ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆ°(€€€€€€€AUM}1AM}	UPè‹².sªÂƒ²‚s¶Vpƒ²’G®. ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆ°(€€€€€€€AUM}%9Y=Q%=9}9Q%Y}	UPè‹¶j3²Â ƒ²’G®. ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆ°(€€€€€€€AUM}!}=91dè‹²êC².pƒ²†Ã¶j0ƒ²f®Ž0ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆ°(€€€€€€€	1=-}=I}AIQ%0è‹².“¶Z$ƒ²Â£®. ƒ
ÜƒªÊÃªÎðƒ¶fW²vàƒ¶V²jPˆ°(€€€€€€€AIQ%1}=I}	1=-è‹®Ú®Úƒ².“¶Z$ƒ
ÜƒªÊÃªÎðƒ¶fW²vàƒ¶V²jPˆ°(€€€€€€€	UQ}a!UMQè‹¶C²$ƒ²¶Vpƒ®>®.°ƒ
ÜƒªÊÃªÎðƒ®¾ã¶fW²vàˆ(€€€€€õm¥Ñ•´¹É•½É‘•‘}ÍÑ…ÑÕÍuññ¥Ñ•´¹É•½É‘•‘}ÍÑ…ÑÕÌ¤ì(€€€½¹ÍÐÍÑ…µÀõ9Õµ‰•È¹¥Í¥¹¥Ñ”¡¥Ñ•´¹ÕÁ‘…Ñ•‘}Õ¹¥à¤ü(€€€€€¹•Ü…Ñ”¡¥Ñ•´¹ÕÁ‘…Ñ•‘}Õ¹¥à¨ÄÀÀÀ¤¹Ñ½1½…±•MÑÉ¥¹œ ‰­¼µ-Hˆ¤èˆˆì(€€€€¼¼%¹Ñ•¹Ð™É½´Ñ¡”Í•…±•Í…Ù•ÕÍ•È°¹•Ù•È…¸•ÍÑ¥µ…Ñ•…ÕÑ½µ…Ñ¥ŒP¸(€€€½¹ÍÐÍ½Á”õl‹®ª§¶Fp€ˆ­¥Ñ•´¹Ñ…É•Ñ}¥±•Ù•±tì(€€€¥˜¡¥Ñ•´¹É•ÅÕ•ÍÑ•‘}™¥¹…±}Pôôõ¹Õ±°¥Í½Á”¹ÁÕÍ  ‹²zC®>dƒ²Òw¶V¤ˆ¤ì(€€€•±Í”¥˜¡9Õµ‰•È¹¥Í%¹Ñ••È¡¥Ñ•´¹É•ÅÕ•ÍÑ•‘}™¥¹…±}P¤˜˜(€€€€€¥Ñ•´¹É•ÅÕ•ÍÑ•‘}™¥¹…±}PøôÄ˜™¥Ñ•´¹É•ÅÕ•ÍÑ•‘}™¥¹…±}PðôÄÀÀÀÀÀ¤(€€€€€Í½Á”¹ÁÕÍ  ‹²"c®>dƒ²Òw¶V¤€ˆ­¹Õµ‰•È¡¥Ñ•´¹É•ÅÕ•ÍÑ•‘}™¥¹…±}P¤¤ì(€€€•±Í”Í½Á”¹ÁÕÍ  ‹²Òw¶V¤ƒ²z®‚”ƒ®¾ã¶fW²vàˆ¤ì(€€€¥˜¡9Õµ‰•È¹¥Í%¹Ñ••È¡¥Ñ•´¹½µ‰…Ñ}Ñ…É•ÑÌ¤˜˜(€€€€€¥Ñ•´¹½µ‰…Ñ}Ñ…É•ÑÌøôÄ˜™¥Ñ•´¹½µ‰…Ñ}Ñ…É•ÑÌðôÐÀ¤(€€€€€Í½Á”¹ÁÕÍ  ‹®2²€ˆ­¥Ñ•´¹½µ‰…Ñ}Ñ…É•ÑÌ¬‹®ªˆ¤ì(€€€¥˜¡9Õµ‰•È¹¥Í%¹Ñ••È¡¥Ñ•´¹½µ‰…Ñ}‘ÕÉ…Ñ¥½¹}Í•½¹‘Ì¤˜˜(€€€€€¥Ñ•´¹½µ‰…Ñ}‘ÕÉ…Ñ¥½¹}Í•½¹‘ÌøôÄ˜™¥Ñ•´¹½µ‰…Ñ}‘ÕÉ…Ñ¥½¹}Í•½¹‘ÌðôÌØÀÀ¤(€€€€€Í½Á”¹ÁÕÍ ¡¥Ñ•´¹½µ‰…Ñ}‘ÕÉ…Ñ¥½¹}Í•½¹‘Ì¬‹²Ò ˆ¤ì(€€€½¹ÍÐ½‰Í•ÉÙ…Ñ¥½¸õ¥Ñ•´¹É•ÍÕ±Ñ}ÁÉ•Ù¥•Üì(€€€½¹ÍÐ¡…Í=‰Í•ÉÙ…Ñ¥½¸õl‰5Q!%9}I=I}MQQˆ°‰AIY%=UM}MY}=	MIYQ%=8‰t¹¥¹±Õ‘•Ì¡½‰Í•ÉÙ…Ñ¥½¸ü¹ÍÑ…Ñ”¤˜˜(€€€€€9Õµ‰•È¹¥Í¥¹¥Ñ”¡½‰Í•ÉÙ…Ñ¥½¸¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸¤˜™½‰Í•ÉÙ…Ñ¥½¸¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸øôÀ˜˜(€€€€€9Õµ‰•È¹¥Í%¹Ñ••È¡½‰Í•ÉÙ…Ñ¥½¸¹™¥¹…±}P¤˜™½‰Í•ÉÙ…Ñ¥½¸¹™¥¹…±}PøÀ˜™½‰Í•ÉÙ…Ñ¥½¸¹™¥¹…±}PðôÄÀÀÀÀÀì(€€€¥˜¡¡…Í=‰Í•ÉÙ…Ñ¥½¸¥Í½Á”¹ÁÕÍ  (€€€€€€¡½‰Í•ÉÙ…Ñ¥½¸¹ÍÑ…Ñ”ôôô‰AIY%=UM}MY}=	MIYQ%=8ˆü‹²vÓ²‚ƒ²‚²z”ƒªÒ²â„AL€ˆè‹ªÒ²â„AL€ˆ¤¬(€€€€€¹Õµ‰•È¡½‰Í•ÉÙ…Ñ¥½¸¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸°Ä¤¬ˆ€¼ƒ²Ös²ŠP€ˆ­¹Õµ‰•È¡½‰Í•ÉÙ…Ñ¥½¸¹™¥¹…±}P¤¤ì(€€€±¥ÍÐ¹…ÁÁ•¹‘¡¥±¡½ÁÑ¥½¸¡¥Ñ•´¹Í•ÍÍ¥½¹}¥°(€€€€€m±…‰•°°¸¸¹Í½Á”±ÍÑ…ÑÕÌ±ÍÑ…µÀ°‰%€ˆ­¥Ñ•´¹Í•ÍÍ¥½¹}¥¹Í±¥” ´Ø¥t(€€€€€€€€¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ ˆƒ
Ü€ˆ¤¤¤ì(€ô(€±¥ÍÐ¹Ù…±Õ”õÉÉ…ä¹™É½´¡±¥ÍÐ¹½ÁÑ¥½¹Ì¤¹Í½µ”¡àôùà¹Ù…±Õ”ôôõÍ•±•Ñ•¤ýÍ•±•Ñ•èˆˆì(€€ ‰É••¹Ðµ½Á•¸µ‰Ñ¸ˆ¤¹‘¥Í…‰±•ô…±¥ÍÐ¹Ù…±Õ”ì(€É•™É•Í¡I•ÍÕ±Ñ9…Ù¥…Ñ¥½¸ ¤ì(€¥˜¡‘•Í¥¹U¤¹É•…‘ä¥‘•Í¥¹I••¥Ù•!¥ÍÑ½Éä¡‘…Ñ„¹Í•ÍÍ¥½¹Ì±¥¹±Õ‘•MÕµµ…Éä¤ì(€€ ‰É••¹ÐµÍ•ÍÍ¥½¸µ¹½Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€‹²vÐA²v`ƒªÎ²
ÀƒªâÃ®†t€ˆ¬¡±¥ÍÐ¹½ÁÑ¥½¹Ì¹±•¹Ñ ´Ä¤¬‹ªÂpƒ
Ü€ˆ¬(€€€€‹ªâÃ®†w²vƒ²^Ó²ZÓ®>ƒ² ƒªÎ²
Ã²v ƒ².s²zG®Bc²ž ƒ²V+²*×®.#®.¸ˆì)ô(¼¼É•ÍÑ½É•¹•ÜµÍ•…Í½¸Í•ÍÍ¥½¸¥Ì‰½Õ¹Ñ¼„ÍÁ•¥™¥ŒØÈÄÈ¥¹ÍÑ…±±…Ñ¥½¸¸(¼¼I•™¥±°¥ÑÌ…¹‘¥‘…Ñ”‘É½Á‘½Ý¹Ì	=IÉ•ÍÑ½É¥¹œ¥ÑÌ•á…Ð¥Ñ•´%Ìì‘¼¹½Ð(¼¼µ¥Í±…‰•°ÍÕÁÁ½ÉÑ•¥Ñ•µÌ…Ì¡¥ÍÑ½É¥Œ‰•…ÕÍ”Ñ¡”Á…”±½…‘•½±ØÄØÜÉ½ÝÌ¸)…Íå¹Œ™Õ¹Ñ¥½¸É•ÍÑ½É•%¹ÍÑ…±±•‘M•…Í½¹•…É¡½¥•Ì¡¥¹ÁÕÑÌ¤ì(€¥˜¡¥¹ÁÕÑÌü¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÐ„ôõÑÉÕ”¥É•ÑÕÉ¸ì(€€¼¼9•Ù•È½™™•È„ÁÉ•Ù¥½ÕÌ‰É½ÝÍ•ÈÍ•ÍÍ¥½¸Ì¡½¥•Ì½¸Ñ¡¥ÌÍ•…±•É•ÍÑ½É”¸(€¥¹ÍÑ…±±M•…Í½¹•…É!¥¹ÑÌ¡¹Õ±°¤ì(€½¹ÍÐ‰Õ¥±õ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}Í•…Í½¹}…µ•}‰Õ¥±ì(€½¹ÍÐÍ¡„õ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØì(€½¹ÍÐ±•Ù•°õ¥¹ÁÕÑÌ¹ÕÍ•Èü¹Ñ…É•Ðü¹¥±•Ù•°ì(€½¹ÍÐÕ¹…Ù…¥±…‰±”ô‹²‚²z”ƒ²ã²c²v`ƒªÊ²štƒ²“²æ`ƒ²z—®æƒ¶n®ÎÓ®–ðƒ®Ú#®~³²b°ƒ²"`ƒ²^²*×®.#®.¸€ˆ¬(€€€€‹²vÓ²‚ƒ²ƒ¶w²v ƒ²†Ã¶j3®ž0ƒªÂ®*—¶Vc®¦Àƒ² ƒªÎ¶j7²^@ƒ²zC®>dƒ²*ç²vã¶Vc²ž ƒ²V+²*×®.#®.¸ˆì(€¥˜¡ÑåÁ•½˜‰Õ¥±„ôô‰ÍÑÉ¥¹œ‰ñð„½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡‰Õ¥±¤ñð(€€€€ÑåÁ•½˜Í¡„„ôô‰ÍÑÉ¥¹œ‰ñð„½ym„µ˜À´åuìØÑô¼¹Ñ•ÍÐ¡Í¡„¤ñð(€€€€€…9Õµ‰•È¹¥Í%¹Ñ••È¡±•Ù•°¥ññ±•Ù•°ðÅññ±•Ù•°øÄÀÀÀ¤ì(€€€€ ‰Í•…Í½¸µ•…Èµ¹½Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÕ¹…Ù…¥±…‰±”ì(€€€É•ÑÕÉ¸ì(€ô(€ÑÉåì(€€€½¹ÍÐ•…Èõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•…Í½¸µ•…Èý…µ•}‰Õ¥±ôˆ¬(€€€€€•¹½‘•UI%½µÁ½¹•¹Ð¡‰Õ¥±¤¬ˆ™Ñ…É•Ñ}¥±•Ù•°ôˆ­±•Ù•°¬(€€€€€€ˆ™¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôˆ­Í¡„¤ì(€€€¥˜¡•…È¹ÍÑ…ÑÕÌ„ôô‰UII9Q}MM=9}9%Q}M1Q%=9}=91dˆñð(€€€€€€•…È¹Í½ÕÉ•}Í½Á”„ôô‰YI%%}%9MQ11}XÈÄÉ}M=UI}XÈÄÍ}9%QLˆñð(€€€€€€•…È¹Í•…Í½¹}‰Õ¥±„ôõ‰Õ¥±‘ññ•…È¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ„ôõÍ¡„¤(€€€€€Ñ¡É½ÜÉÉ½È ‰IMQ=I}%9MQ11}MM=9}I}%9Q%Qe}5%M5Q ˆ¤ì(€€€¥¹ÍÑ…±±M•…Í½¹•…É!¥¹ÑÌ¡•…È¤ì(€€€ÍÑ…Ñ”¹Í•…Í½¹•…ÉQ…É•Ñ%±•Ù•°õ±•Ù•°ì(€€€€ ‰Í•…Í½¸µ•…Èµ¹½Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€‹²‚²z”ƒ²ã²c²v`ƒ²“²æ`ƒ²nC®Îà€ˆ­‰Õ¥±¬(€€€€€€ˆƒ
Üƒ²z—®æƒ¶n®ÎÐƒ®Î×²n@€£¶b²z°I•Ñ…¥°ƒ²z³¶fW²vàƒ®bC®*Pƒ² ƒ².s²š0ƒ²*ç²vàƒ²V®.`¤ˆì(€õ…Ñ ¡•ÉÉ½È¥ì(€€€¥¹ÍÑ…±±M•…Í½¹•…É!¥¹ÑÌ¡¹Õ±°¤ì(€€€€ ‰Í•…Í½¸µ•…Èµ¹½Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÕ¹…Ù…¥±…‰±”ì(€ô)ô(¼¼I•ÍÑ½É”¥¹ÍÑ…±±•µÍ•…Í½¸ÉÕ¹”½•¹¡…¹Ð¡½¥•Ì	=IÑ¡”Í…Ù•ÉÕ¹”%Ì¸(¼¼A…­…•ØÄäØ½ÁÑ¥½¹Ì…É”¹½ÐÁÉ½½˜Ñ¡…ÐÑ¡¥ÌÍ…Ù•ØÈÄÈÍ½ÕÉ”…‘µ¥ÑÑ•(¼¼Ñ¡”Í…µ”¡½¥”¸M½ÕÉ”™…¥±ÕÉ”±•…Ù•ÌÉ•…µ½¹±ä¡¥ÍÑ½Éä…¹¹¼¹•Ü…ÁÁÉ½Ù…°¸(¼¼Id•…È½‰Õ‘•Ð¥¹ÍÑ…±°‘½•Ì¹½ÐÁÉ½Ù”Ñ¡…Ð¥ÑÌ½ÁÑ¥½¸…Ñ…±½Õ”Ý…Ì(¼¼ÍÕ•ÍÍ™Õ±±äÉ•…¸I•½Ù•ÈÍ•±•Ñ•½µµ½¸µÍ½ÕÉ”¥¹Ñ•¹Ð…ÐÑ¡”…ÑÕ…°(¼¼MÑ…ÉÐ‰½Õ¹‘…ÉäÕÍ¥¹œÑ¡”•á¥ÍÑ¥¹œ•á…Ð±½…‘•È°¹½Ð…¹½Ñ¡•ÈÍ•…Í½¸	Õ¥±¸)…Íå¹Œ™Õ¹Ñ¥½¸É•ÑÉåM•±•Ñ•‘½µµ½¹=ÁÑ¥½¹…Ñ…±½	•™½É•MÑ…ÉÐ ¥ì(€½¹ÍÐ‰Õ¥±õ™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”ì(€½¹ÍÐ±•Ù•°õ9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤±•…ÈõÍÑ…Ñ”¹Í•…Í½¹•…Èì(€¥˜ …Ù•É¥™¥•‘%¹ÍÑ…±±•‘•…ÉM½Á•5…Ñ¡•ÍIÕ¸¡‰Õ¥±±±•Ù•°¤¥É•ÑÕÉ¸ì(€½¹ÍÐÍ¡„õ•…È¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ±Í½Á”õÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹…Ñ…±½M½Á”ì(€¥˜¡Í½Á”ü¹‰Õ¥±ôôõ‰Õ¥±˜™Í½Á”ü¹±•Ù•°ôôõ±•Ù•°˜™Í½Á”ü¹Í¡„ôôõÍ¡„¥É•ÑÕÉ¸ì(€½¹ÍÐ‘…Ñ„õÍÑ…Ñ”¹½¥±…Ñ…±½œì(€¥˜¡‘…Ñ„ü¹…µ•}‰Õ¥±„ôõ‰Õ¥±¥É•ÑÕÉ¸ì(€½¹ÍÐ½ÁÑ¥½¹…°õ½µµ½¹=ÁÑ¥½¹…±AÉ•Á…É…Ñ¥½¹5•¹Ô¡‘…Ñ„¤ì(€½¹ÍÐÍ•±•Ñ•‘=ÁÑ¥½¹…°õl‰™½½ˆ°‰Á½Ñ¥½¸‰t¹Í½µ”¡¹…µ”ôø(€€€™¥•±¡¹…µ”¤„ôô‰Í½ÕÉ•}‘•™…Õ±Ðˆ˜™½ÁÑ¥½¹…°ü¹m¹…µ•tü¹¥¹±Õ‘•Ì¡™¥•±¡¹…µ”¤¤¤ì(€½¹ÍÐÍ½ÕÉ”õ‘…Ñ„¹•¹¡…¹Ñ}ÁÉ•Á…É…Ñ¥½¹}Í½ÕÉ”ì(€½¹ÍÐÍ•±•Ñ•‘¹¡…¹ÐõÍ½ÕÉ”ü¹…µ•}‰Õ¥±ôôõ‰Õ¥±˜˜(€€€Í½ÕÉ”¹ÍÑ…ÑÕÌôôô‰M=UI}%9Q%%}AIAIQ%=9}=91dˆ˜˜(€€€Í½ÕÉ”¹ÉÕ¹Ñ¥µ•}Í•±•Ñ…‰±”ôôõ™…±Í”˜™ÉÉ…ä¹¥ÍÉÉ…ä¡Í½ÕÉ”¹¥Ñ•µÌ¤˜˜(€€€l‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄˆ°‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈˆ°(€€€€€€‰•¹Øµ•¹¡…¹Ðµ¡•±´ˆ°‰•¹Øµ•¹¡…¹Ðµ¹•¬ˆ°‰•¹Øµ•¹¡…¹ÐµÍ¡½Õ±‘•ÉÌˆ°(€€€€€€‰•¹Øµ•¹¡…¹Ðµ‰…¬ˆ°‰•¹Øµ•¹¡…¹Ðµ¡•ÍÐˆ°‰•¹Øµ•¹¡…¹ÐµÝÉ¥ÍÑÌˆ°(€€€€€€‰•¹Øµ•¹¡…¹Ðµ¡…¹‘Ìˆ°‰•¹Øµ•¹¡…¹ÐµÝ…¥ÍÐˆ°‰•¹Øµ•¹¡…¹Ðµ±•Ìˆ°(€€€€€€‰•¹Øµ•¹¡…¹Ðµ‰½½ÑÌˆ°‰•¹Øµ•¹¡…¹ÐµÝ•…Á½¸ˆ°‰•¹Øµ•¹¡…¹Ðµ½™™¡…¹‰t¹Í½µ”¡¥ôø(€€€€€€€ÉÉ…ä¹™É½´ ¡¥¤¹½ÁÑ¥½¹Ì¤¹Í½µ”¡¼ôù¼¹Ù…±Õ”˜™¼¹Ù…±Õ”ôôõ™¥•±¡¥¤˜˜(€€€€€€€€€€…¼¹‘¥Í…‰±•˜™¼¹‘…Ñ…Í•Ðü¹ÁÉ•Á…É…Ñ¥½¸ôôô‰ÑÉÕ”ˆ¤¤ì(€¥˜ …Í•±•Ñ•‘=ÁÑ¥½¹…°˜˜…Í•±•Ñ•‘¹¡…¹Ð¥É•ÑÕÉ¸ì(€½¹ÍÐÍÑ¥±±5…Ñ¡•Ìô ¤ôùÍÑ…Ñ”¹Í•…Í½¹•…Èôôõ•…È˜˜(€€€€¡™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”¤ôôõ‰Õ¥±˜˜(€€€9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤ôôõ±•Ù•°˜™Ù•É¥™¥•‘%¹ÍÑ…±±•‘•…ÉM½Á•5…Ñ¡•ÍIÕ¸¡‰Õ¥±±±•Ù•°¤ì(€…Ý…¥ÐÉ•ÍÑ½É•%¹ÍÑ…±±•‘M•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡íÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÐéÑÉÕ”°(€€€¥¹ÍÑ…±±•‘}Í•…Í½¹}…µ•}‰Õ¥±é‰Õ¥±±¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØéÍ¡„°(€€€ÕÍ•ÈéíÑ…É•Ðéí¥±•Ù•°é±•Ù•±õõô±ÍÑ¥±±5…Ñ¡•Ì¤ì(€¥˜ …ÍÑ¥±±5…Ñ¡•Ì ¥ññ½ÁÑ¥µ¥é•É9••‘ÍM•…Í½¹AÉ•Á…É…Ñ¥½¸ ¤¤(€€€Ñ¡É½ÜÉÉ½È ‹²ƒ¶tƒ®ª§®†tƒ¶fW²vàƒ²’Dƒ².“¶Z$ƒ²†ÃªÆÓ²vÐƒ®ÎªÊ÷®Bc²^#²*×®.#®.¸ƒ¶b²z°ƒ²†ÃªÆÓ²vƒ®.“².pƒ¶fW²vã¶Vc²ã²jP¸ˆ¤ì(€€¼¼9¼ÉÕ¹Ñ¥µ”Á•Éµ¥ÍÍ¥½¸½¸É•…™…¥±ÕÉ”¸á¥ÍÑ¥¹œ‰Õ¥±‘I•ÅÕ•ÍÐÙ…±¥‘…Ñ•Ì(€€¼¼Ñ¡”ÁÉ•Í•ÉÙ•Í•±•Ñ¥½¸……¥¹ÍÐÑ¡”•á…Ð…‘µ¥ÑÑ•…Ñ…±½Õ”¸)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•Á…¥ÉM•±•Ñ•‘=ÁÑ¥½¹…±	•™½É•MÑ…ÉÐ ¥ì(€½¹ÍÐ•…ÈõÍÑ…Ñ”¹Í•…Í½¹•…È±Í½Á”õÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹…Ñ…±½M½Á”ì(€½¹ÍÐ‰Õ¥±õ™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”ì(€½¹ÍÐ±•Ù•°õ9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤±Í¡„õ•…Èü¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØì(€½¹ÍÐ…ÁÁÉ½Ù•õÍÑ…Ñ”¹½ÁÑ¥½¹Ìü¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÑ}¡½¥•Ìì(€€¼¼Q¡¥Ì¥Ì…¸…ÑÕ…°µ¥ÍÍ¥¹œ½ÁÑ¥½¸¥¸„­¹½Ý¸•á…Ð…Ñ…±½Õ”°¹½Ð„(€€¼¼ÑÉ…¹Í¥•¹ÐÉ•……À¸9•Ù•ÈÑÉ¥•È…¹½Ñ¡•ÈÝ¡½±”¹Ù¥É½¹µ•¹Ð	Õ¥±¸(€¥˜ …Ù•É¥™¥•‘%¹ÍÑ…±±•‘•…ÉM½Á•5…Ñ¡•ÍIÕ¸¡‰Õ¥±±±•Ù•°¥ñð(€€€€Í½Á”ü¹‰Õ¥±„ôõ‰Õ¥±‘ññÍ½Á”ü¹±•Ù•°„ôõ±•Ù•±ññÍ½Á”ü¹Í¡„„ôõÍ¡…ñð(€€€€…ÁÁÉ½Ù•ü¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ„ôõÍ¡„¥É•ÑÕÉ¸ì(€½¹ÍÐ¹…µ•Ìõl‰™½½ˆ°‰Á½Ñ¥½¸ˆ°‰…Õµ•¹Ñ…Ñ¥½¸‰tì(€½¹ÍÐÍ•±•Ñ•õ=‰©•Ð¹™É½µ¹ÑÉ¥•Ì¡¹…µ•Ì¹µ…À¡¹…µ”ôùm¹…µ”±™¥•±¡¹…µ”¥t¤(€€€€¹™¥±Ñ•È ¡m¹…µ”±Ñ½­•¹t¤ôùÑ½­•¸˜™Ñ½­•¸„ôô‰Í½ÕÉ•}‘•™…Õ±Ðˆ˜™Ñ½­•¸„ôô‰‘¥Í…‰±•ˆ˜˜(€€€€€€……ÁÁÉ½Ù•‘m¹…µ•tü¹¥¹±Õ‘•Ì¡Ñ½­•¸¤¤¤ì(€¥˜ …=‰©•Ð¹­•åÌ¡Í•±•Ñ•¤¹±•¹Ñ ¥É•ÑÕÉ¸ì(€€¼¼AÉ•Í•ÉÙ”10½ÁÑ¥½¹…°¡½¥•Ì…¹ÕÍ•È¥¹Ñ•¹ÐÝ¡¥±”Ñ¡”É•Á…¥ÈÉÕ¹Ì¸(€½¹ÍÐÍ¹…ÁÍ¡½Ðõ)M=8¹ÍÑÉ¥¹¥™ä¡¹…µ•Ì¹µ…À¡¹…µ”ôùm™¥•±¡¹…µ”¤±ÍÑ…Ñ”¹½ÁÑ¥½¹…±ÕÑ¼ü¹m¹…µ•ut¤¤ì(€½¹ÍÐÍÁ•Œõ™¥•± ‰ÍÁ•Œˆ¤±•Á½ õÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹I•ÅÕ•ÍÑÁ½ ì(€½¹ÍÐÍÑ¥±±5…Ñ¡•Ìô ¤ôùÍÑ…Ñ”¹Í•…Í½¹•…Èôôõ•…È˜™ÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹…Ñ…±½M½Á”ôôõÍ½Á”˜˜(€€€ÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹I•ÅÕ•ÍÑÁ½ ôôõ•Á½ ˜˜(€€€€¡™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”¤ôôõ‰Õ¥±˜˜(€€€9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤ôôõ±•Ù•°˜™™¥•± ‰ÍÁ•Œˆ¤ôôõÍÁ•Œ˜˜(€€€)M=8¹ÍÑÉ¥¹¥™ä¡¹…µ•Ì¹µ…À¡¹…µ”ôùm™¥•±¡¹…µ”¤±ÍÑ…Ñ”¹½ÁÑ¥½¹…±ÕÑ¼ü¹m¹…µ•ut¤¤ôôõÍ¹…ÁÍ¡½Ð˜˜(€€€Ù•É¥™¥•‘%¹ÍÑ…±±•‘•…ÉM½Á•5…Ñ¡•ÍIÕ¸¡‰Õ¥±±±•Ù•°¤ì(€½¹ÍÐÉ•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•…Í½¸µ½ÁÑ¥½¸µ…Ñ…±½œˆ±íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éì(€€€…µ•}‰Õ¥±é‰Õ¥±±Ñ…É•Ñ}¥±•Ù•°é±•Ù•°±¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØéÍ¡„±Í•±•Ñ•‘}Ñ½­•¹ÌéÍ•±•Ñ•‘õô¤ì(€¥˜ …ÍÑ¥±±5…Ñ¡•Ì ¥ññ½ÁÑ¥µ¥é•É9••‘ÍM•…Í½¹AÉ•Á…É…Ñ¥½¸ ¤¤(€€€Ñ¡É½ÜÉÉ½È ‹²3®ª£¶J ƒ²’®æƒ²’Dƒ².“¶Z$ƒ²†ÃªÆÓ²vÐƒ®ÎªÊ÷®Bc²^#²*×®.#®.¸ƒ¶b²z°ƒ²†ÃªÆÓ²vƒ®.“².pƒ¶fW²vã¶Vc²ã²jP¸ˆ¤ì(€½¹ÍÐ¡½¥•ÌõÉ•ÍÕ±Ðü¹¥¹ÍÑ…±±•‘}½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•}¡½¥•Ìì(€¥˜¡É•ÍÕ±Ðü¹Í¡•µ„„ôô‰ØÄÀØÁ}Í•±•Ñ•‘}½ÁÑ¥½¹…±}É•Á…¥É}ØÄ‰ñð(€€€€É•ÍÕ±Ð¹Í½ÕÉ•}Í½Á”„ôô‰YI%%}%9MQ11}XÈÄÉ}=AQ%=9}Q1=‰ñð(€€€€É•ÍÕ±Ð¹Í•…Í½¹}‰Õ¥±„ôõ‰Õ¥±‘ññÉ•ÍÕ±Ð¹Ñ…É•Ñ}¥±•Ù•°„ôõ±•Ù•±ñð(€€€€É•ÍÕ±Ð¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ„ôõÍ¡…ññ¡½¥•Ìü¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ„ôõÍ¡…ñð(€€€€¡½¥•Ì¹Í¡•µ„„ôô‰ØÄÄÍ}ÕÉÉ•¹Ñ}Í•…Í½¹}½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•Í}ØÄ‰ñð(€€€€¡½¥•Ì¹Í½ÕÉ•}‘•™…Õ±Ñ}Í¥µ}Ñ½­•¸„ôô‰‘¥Í…‰±•‰ñð(€€€€€…=‰©•Ð¹•¹ÑÉ¥•Ì¡Í•±•Ñ•¤¹•Ù•Éä ¡m¹…µ”±Ñ½­•¹t¤ôù¡½¥•Ím¹…µ•tü¹¥¹±Õ‘•Ì¡Ñ½­•¸¤¤¥É•ÑÕÉ¸ì(€€¼¼¼¹½Ð±•…È°‘½Ý¹É…‘”½ÈÉ”µÉ•¹‘•ÈÕ¹É•±…Ñ••…È½•¹¡…¹Ð¡½¥•Ì¸(€€¼¼%˜Ñ¡”•á…ÐÍ½ÕÉ”É•µ…¥¹Ì¥¹½µÁ±•Ñ”°‰Õ¥±‘I•ÅÕ•ÍÐ­••ÁÌ‰±½­¥¹œ(€€¼¼Ñ¡”ÁÉ•Í•ÉÙ••áÁ±¥¥ÐÑ½­•¸¸9•Ù•ÈÁÉ•Ñ•¹…¸…‰Í•¹Ð•™™•Ð¥Ì½™˜¸(€Íå¹%¹ÍÑ…±±•‘=ÁÑ¥½¹…±½¹ÍÕµ…‰±•Ì¡É•ÍÕ±Ð¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•ÍÑ½É•%¹ÍÑ…±±•‘M•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡¥¹ÁÕÑÌ±ÍÑ¥±±5…Ñ¡•Ìô ¤ôùÑÉÕ”¤ì(€¥˜¡¥¹ÁÕÑÌü¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÐ„ôõÑÉÕ•ñð…ÍÑ¥±±5…Ñ¡•Ì ¤¥É•ÑÕÉ¸ì(€€¼¼=¹±äÑ¡”±…Ñ•ÍÐÍ½ÕÉ”µ‰½Õ¹É•ÅÕ•ÍÐ…¸ÁÕ‰±¥Í ½ÁÑ¥½¸…ÁÁÉ½Ù…±Ì¸(€€¼¼ÕÍ•È•‘¥Ð½È…¹½Ñ¡•ÈÉ•ÍÑ½É”¥¹Ù…±¥‘…Ñ•Ì…±°½±‘•È…Íå¹ŒÉ•Á±¥•Ì¸(€½¹ÍÐÉ•ÅÕ•ÍÑÁ½ ô¬­ÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹I•ÅÕ•ÍÑÁ½ ì(€½¹ÍÐ‰Õ¥±õ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}Í•…Í½¹}…µ•}‰Õ¥±ì(€½¹ÍÐÍ¡„õ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØì(€½¹ÍÐ±•Ù•°õ¥¹ÁÕÑÌ¹ÕÍ•Èü¹Ñ…É•Ðü¹¥±•Ù•°ì(€É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡¹Õ±°¤ì(€¥˜¡ÑåÁ•½˜‰Õ¥±„ôô‰ÍÑÉ¥¹œ‰ñð„½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡‰Õ¥±¤ñð(€€€€ÑåÁ•½˜Í¡„„ôô‰ÍÑÉ¥¹œ‰ñð„½ym„µ˜À´åuìØÑô¼¹Ñ•ÍÐ¡Í¡„¤ñð(€€€€€…9Õµ‰•È¹¥Í%¹Ñ••È¡±•Ù•°¥ññ±•Ù•°ðÅññ±•Ù•°øÄÀÀÀ¥É•ÑÕÉ¸ì(€ÑÉåì(€€€½¹ÍÐ…Ñ…±½œõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•…Í½¸µ½ÁÑ¥½¸µ…Ñ…±½œý…µ•}‰Õ¥±ôˆ¬(€€€€€•¹½‘•UI%½µÁ½¹•¹Ð¡‰Õ¥±¤¬ˆ™Ñ…É•Ñ}¥±•Ù•°ôˆ­±•Ù•°¬(€€€€€€ˆ™¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôˆ­Í¡„¤ì(€€€¥˜¡É•ÅÕ•ÍÑÁ½ „ôõÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹I•ÅÕ•ÍÑÁ½¡ñð…ÍÑ¥±±5…Ñ¡•Ì ¤¥É•ÑÕÉ¸ì(€€€½¹ÍÐ™É•Í¡U¹…ÁÁÉ½Ù•ô(€€€€€…Ñ…±½œ¹ÍÑ…ÑÕÌôôô‰IM!}MM=9}9%QM}U9AAI=Y}9=Q}9Y%I=959Q}Idˆ€˜˜(€€€€€…Ñ…±½œ¹¹•Ý}…ÁÁÉ½Ù…±}É…¹Ñ•ôôõ™…±Í”€˜˜(€€€€€…Ñ…±½œ¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõ™…±Í”€˜˜(€€€€€…Ñ…±½œ¹•¹¡…¹Ñ}…¹‘¥‘…Ñ•Ìü¹Í•±•Ñ…‰±•}½Õ¹ÐôôôÀ€˜˜(€€€€€…Ñ…±½œ¹…ÕÑ½µ…Ñ¥}…‘µ¥ÍÍ¥½¸ü¹…ÁÁÉ½Ù•‘}½Õ¹ÐôôôÀì(€€€¥˜¡…Ñ…±½œ¹Í¡•µ„„ôô‰ØÄäÙ}ÕÉÉ•¹Ñ}Í•…Í½¹}Õ¥}…Ñ…±½}ØÄˆñð(€€€€€€€„¡…Ñ…±½œ¹ÍÑ…ÑÕÌôôô‰M=UI}=5	%9}]%Q!}1I}AAI=Y1}	=U9Idˆñð(€€€€€€€€™É•Í¡U¹…ÁÁÉ½Ù•¤ñð(€€€€€€…Ñ…±½œ¹Í½ÕÉ•}Í½Á”„ôô‰YI%%}%9MQ11}XÈÄÉ}=AQ%=9}Q1=ˆñð(€€€€€€…Ñ…±½œ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ„ôõÍ¡…ñð(€€€€€€…Ñ…±½œ¹Í•…Í½¹}‰Õ¥±„ôõ‰Õ¥±¤(€€€€€Ñ¡É½ÜÉÉ½È ‰IMQ=I}MM=9}=AQ%=9}M=UI}9=Q}YI%%ˆ¤ì(€€€ÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹…Ñ…±½M½Á”õí‰Õ¥±±±•Ù•°±Í¡…ôì(€€€É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡…Ñ…±½œ¤ì(€õ…Ñ ¡•ÉÉ½È¥ì(€€€¥˜¡É•ÅÕ•ÍÑÁ½ ôôõÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹I•ÅÕ•ÍÑÁ½ ˜™ÍÑ¥±±5…Ñ¡•Ì ¤¤(€€€€€É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡¹Õ±°¤ì(€ô)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•ÍÑ½É”¡¥¤ì(€¥˜ „½ym„µ˜À´åuìÈÁô¼¹Ñ•ÍÐ¡¥¤¤(€€€Ñ¡É½ÜÉÉ½È ‹²ã²`%®*P€ÈÃ²zC®š°ƒ¶VÓ².s²^³²Vðƒ¶V§®.#®.¸ˆ¤ì(€€¼¼¡•¬•á¥ÍÑ•¹”°É•ÍÕ±Ð…¹ÍÑ½É•¥¹ÁÕÑÌ	=Iµ…É­¥¹œÍÕ•ÍÌ¸(€½¹ÍÐmÍ¹…ÁÍ¡½Ð±¥¹ÁÕÑÍtõ…Ý…¥ÐAÉ½µ¥Í”¹…±°¡l(€€€É•…‘M•ÍÍ¥½¸¡¥¤±…Á¤ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­¥¬ˆ½¥¹ÁÕÑÌˆ¤(€t¤ì(€…Ý…¥Ð…ÁÁ±åMÑ½É•‘É…™Ð¡¥¹ÁÕÑÌ¤ì(€µ…É­M•ÍÍ¥½¸¡¥¤ì(€€¼¼Q¡”±½…°‘É½Á‘½Ý¸Í½Á”™½±±½ÝÌÑ¡”É•ÍÑ½É•Í•…±•‰Õ¥±ì…Ù½¥(€€¼¼Í¡½Ý¥¹œ±½…‘½ÕÑÌ™É½´„ÁÉ•Ù¥½ÕÌÁ…”Í•±•Ñ¥½¸¸(€…Ý…¥ÐÉ•™É•Í¡MÑ½É•‘É…™Ñ=¥° ¤ì(€€¼¼É•ÍÑ½É•É•ÍÕ±Ð…¹¹½Ð•ÉÑ¥™äÑ¡”¹•Ü…±Õ±…Ñ¥½¸ÌÕÉÉ•¹ÐM¥µ(€€¼¼¥¹ÁÕÑÌ¸-••À¥ÑÌÉ•ÍÕ±ÐÙ¥Í¥‰±”°‰ÕÐ¹•Ù•È…‘½ÁÐ¥ÑÌP…Ì„™É•Í ÁÉ•Ù¥•Ü(€€¼¼Ý¡•¸Ñ¡”½¹™¥ÕÉ•‰¥¹…Éä°É•Ù¥Í¥½¸½ÈÍÑ…Ñ¥Œ…¡”‘¥™™•ÉÌ¸(€¥˜¡l‰‰¥¹…Éäˆ°‰É•Ù¥Í¥½¸ˆ°‰ÍÑ…Ñ¥}…¡”‰t¹Í½µ”¡­•äôø(€€€€€€™¥•±¡­•ä¤„ôõMÑÉ¥¹œ¡¥¹ÁÕÑÍm­•åtüüˆˆ¤¹ÑÉ¥´ ¤¤¤(€€€ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€ÍÑ…Ñ”¹Á½±±…¥±ÕÉ•ÌôÀíÍÑ…Ñ”¹¹•áÑA½±±ÐôÀì(€€ ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õÑÉÕ”ì ‰•µÁÑäµÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õ™…±Í”ì(€É•¹‘•Éá•ÕÑ¥½¹M¹…ÁÍ¡½Ð¡Í¹…ÁÍ¡½Ð¤ì(€Í•Ñ9½Ñ¥” ‹ªâÃ²†Ðƒ²ã²c
ß²z®‚”ƒ®Î×²n@ƒ²ÇªÎÔƒ
Ü€ˆ­¥¬ˆƒ
Üƒ² 9…Ñ¥Ù”ƒªÎ²
À€Ã¶j0ˆ¤ì)ô(¼¼¡¥ÍÑ½É¥…°É•ÍÕ±ÐÙ¥•Ü¥Ì¹•¥Ñ¡•È„‘É…™Ð¹½È„Ý½É­•ÈÍ•±•Ñ¥½¸¸)™Õ¹Ñ¥½¸É•™É•Í¡!¥ÍÑ½Éå½¹ÑÉ½±Ì ¥ì(€½¹ÍÐÁ…¹•°ô ‰¡¥ÍÑ½ÉäµÉ•ÍÕ±Ðµ½¹ÑÉ½±Ìˆ¤ì(€¥˜ …Á…¹•°¥É•ÑÕÉ¸ì(€Á…¹•°¹¡¥‘‘•¸ô…ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸ì(€¥˜ …ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸¥É•ÑÕÉ¸ì(€€ ‰¡¥ÍÑ½ÉäµÙ¥•Üµ¹½Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹²^Ó®z0ƒªâÃ®†t€ˆ­ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸¹Í±¥” ´Ø¤¬(€€€€ˆƒ
Ü€ˆ­ÍÑ…Ñ”¹Ù¥•Ý•‘MÑ…ÑÕÌ¬(€€€€¡ÍÑ…Ñ”¹Í•ÍÍ¥½¸üˆƒ
Üƒ².“¶Z$ƒªÒ®š°ƒ®2²€ˆ­ÍÑ…Ñ”¹Í•ÍÍ¥½¸¹Í±¥” ´Ø¤èˆƒ
Üƒ²ƒ¶w®Bpƒ².“¶Z$ƒªÒ®š°ƒ®2²ƒ²^²v0ˆ¤ì(€€ ‰¡¥ÍÑ½ÉäµÉ•ÑÕÉ¸µ‰Ñ¸ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÍÑ…Ñ”¹Í•ÍÍ¥½¸ü‹².“¶Z$ƒªÊÃªÎó®†pƒ®>3²VªÂªâÀˆè‹ªÎ²
ÀƒªâÃ®†w²ró®†pƒ®>3²VªÂªâÀˆì(€€ ‰¡¥ÍÑ½ÉäµÉ•ÑÕÉ¸µ‰Ñ¸ˆ¤¹‘¥Í…‰±•õÍÑ…Ñ”¹‰ÕÍäì(€€ ‰¡¥ÍÑ½Éäµ‘É…™Ðµ‰Ñ¸ˆ¤¹‘¥Í…‰±•õÍÑ…Ñ”¹‰ÕÍåññÍÑ…Ñ”¹ÉÕ¹¹¥¹œì(€É•™É•Í¡M•±•Ñ¥Ù•É…™Ñ½¹ÑÉ½±Ì ¤ì(€€ ‰¡¥ÍÑ½Éäµµ…¹…”µ‰Ñ¸ˆ¤¹‘¥Í…‰±•õÍÑ…Ñ”¹‰ÕÍåññÍÑ…Ñ”¹ÉÕ¹¹¥¹ññ	½½±•…¸¡ÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%¥ññÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¹ññÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸ôôõÍÑ…Ñ”¹Í•ÍÍ¥½¸ì)ô)™Õ¹Ñ¥½¸±•…É!¥ÍÑ½ÉåY¥•Ü ¥ì(€ÍÑ…Ñ”¹¡¥ÍÑ½ÉåÁ½ ¬¬ì(€ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸ôˆˆì(€ÍÑ…Ñ”¹Ù¥•Ý•‘MÑ…ÑÕÌôˆˆì(€É•Í•ÑM•±•Ñ¥Ù•É…™Ñ½¹ÑÉ½±Ì ¤ì(€É•™É•Í¡!¥ÍÑ½Éå½¹ÑÉ½±Ì ¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸½Á•¹!¥ÍÑ½ÉåI•ÍÕ±Ð¡¥±íÍÉ½±±Q½•Ñ…¥°õ™…±Í•ôõíô¥ì(€¥˜¡ÍÑ…Ñ”¹‰ÕÍä¥É•ÑÕÉ¸ì(€½¹ÍÐ•Á½ ô¬­ÍÑ…Ñ”¹¡¥ÍÑ½ÉåÁ½ ì(€ÑÉåì(€€€¥˜ „½ym„µ˜À´åuìÈÁô¼¹Ñ•ÍÐ¡¥¤¥Ñ¡É½ÜÉÉ½È ‹²ã²`%®*P€ÈÃ²zC®š°ƒ¶VÓ².s²^³²Vðƒ¶V§®.#®.¸ˆ¤ì(€€€½¹ÍÐÍ¹…ÁÍ¡½Ðõ…Ý…¥ÐÉ•…‘M•ÍÍ¥½¸¡¥±ÑÉÕ”±ÑÉÕ”¤ì(€€€¥˜¡•Á½ „ôõÍÑ…Ñ”¹¡¥ÍÑ½ÉåÁ½¡ññÍÑ…Ñ”¹‰ÕÍä¥É•ÑÕÉ¸ì(€€€¥˜¡ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸„ôõ¥¥É•Í•ÑM•±•Ñ¥Ù•É…™Ñ½¹ÑÉ½±Ì ¤ì(€€€ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸õ¥ì(€€€ÍÑ…Ñ”¹Ù¥•Ý•‘MÑ…ÑÕÌõ¡¥ÍÑ½É¥…±á•ÕÑ¥½¹1…‰•°¡Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌ¤¬ˆƒ
Ü€ˆ¬(€€€€€€¡Í¹…ÁÍ¡½Ð¹É•ÍÕ±Ðü¡Í¹…ÁÍ¡½Ð¹É•ÍÕ±ÑM½Á”ôôô‰Í…Ù•ˆü‹²vÓ²‚ƒ²‚²z”ƒªÒ²â„ˆè‹²‚²z”ƒªÊÃªÎðˆ¤è(€€€€€€€Í¹…ÁÍ¡½Ð¹É•ÍÕ±ÑÉÉ½Èü‹²‚²z”ƒªÊÃªÎðƒ²†Ã¶j0ƒ².“¶2 è€ˆ­Í¹…ÁÍ¡½Ð¹É•ÍÕ±ÑÉÉ½Èè(€€€€€€€Í¹…ÁÍ¡½Ð¹ÁÉ½É•ÍÌü¹…Ñ¥Ù”ü‹²‚²z”ƒªÊÃªÎðƒ®¾ã¶Fs².pˆè‹²^Ó®z0ƒªÂ®*—¶VpƒªÊÃªÎðƒ²^²v0ˆ¤ì(€€€±•…ÉI•ÍÕ±Ñ½¹Ñ•áÐ ¤ì(€€€€ ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õÑÉÕ”ì ‰•µÁÑäµÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õ™…±Í”ì(€€€¥˜¡Í¹…ÁÍ¡½Ð¹É•ÍÕ±Ð¥É•¹‘•ÉI•ÍÕ±Ð¡Í¹…ÁÍ¡½Ð¹É•ÍÕ±Ð±Í¹…ÁÍ¡½Ð¹É•ÍÕ±ÑM½Á”¤ì(€€€É•™É•Í¡I•ÍÕ±Ñ9…Ù¥…Ñ¥½¸ ¤íÉ•™É•Í¡!¥ÍÑ½Éå½¹ÑÉ½±Ì ¤ì(€€€ÍÝ¥Ñ¡Y¥•Ü ‰É•ÍÕ±ÑÌˆ¤ì(€€€Í•Ñ9½Ñ¥” ‹ªÎ²
ÀƒªâÃ®†tƒ²^Ó®z0ƒ
Üƒ¶b²z°ƒ²z®‚”ƒ®Â<ƒ².“¶Z$ƒ®2²ƒ²rƒ²ž ƒ
Üƒ² 9…Ñ¥Ù”€Ã¶j0ˆ¤ì(€€€¥˜¡ÍÉ½±±Q½•Ñ…¥°˜™Í¹…ÁÍ¡½Ð¹É•ÍÕ±Ð˜˜„ ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸¥ì(€€€€€€¼¼Q¡”É•ÍÕ±ÐÙ¥•ÜÉ•Í•ÑÌÍÉ½±°½¸•¹ÑÉä¸5½Ù”½¹±ä…™Ñ•ÈÑ¡”(€€€€€€¼¼É•ÅÕ•ÍÑ•°¹½¸µÍÑ…±”Í…Ù•É•ÍÕ±Ð¥Ì…ÑÕ…±±äÉ•¹‘•É•¸(€€€€€½¹ÍÐ‘•Ñ…¥°ô ‰É•ÍÕ±ÐµÁ…¹•°ˆ¤±¡•…‘•Èõ‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½È ˆ¹Ñ½Á‰…Èˆ¤ì(€€€€€½¹ÍÐ½™™Í•Ðô¡¡•…‘•Èü¹•Ñ	½Õ¹‘¥¹±¥•¹ÑI•Ð ¤¹‰½ÑÑ½µñðÀ¤¬ÄÈì(€€€€€Ý¥¹‘½Ü¹ÍÉ½±±Q¼¡íÑ½Àé5…Ñ ¹µ…à À±Ý¥¹‘½Ü¹ÍÉ½±±d­‘•Ñ…¥°¹•Ñ	½Õ¹‘¥¹±¥•¹ÑI•Ð ¤¹Ñ½Àµ½™™Í•Ð¤±‰•¡…Ù¥½Èè‰…ÕÑ¼‰ô¤ì(€€€ô(€õ…Ñ ¡•ÉÉ½È¥ì(€€€¥˜¡•Á½ ôôõÍÑ…Ñ”¹¡¥ÍÑ½ÉåÁ½ ¤(€€€€€Í•Ñ9½Ñ¥” ‹ªÎ²
ÀƒªâÃ®†tƒ²†Ã¶j0ƒ².“¶2 è€ˆ­•ÉÉ½È¹µ•ÍÍ…”±ÑÉÕ”°‰¥¹±¥¹”ˆ¤ì(€ô)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•ÑÕÉ¹Q½á•ÕÑ¥½¸ ¥ì(€±•…É!¥ÍÑ½ÉåY¥•Ü ¤í±•…ÉI•ÍÕ±Ñ½¹Ñ•áÐ ¤ì(€€ ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õÑÉÕ”ì ‰•µÁÑäµÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õ™…±Í”ì(€¥˜ …ÍÑ…Ñ”¹Í•ÍÍ¥½¸¥íÉ•™É•Í¡I•ÍÕ±Ñ9…Ù¥…Ñ¥½¸ ¤íÍÝ¥Ñ¡Y¥•Ü ‰¡¥ÍÑ½Éäˆ¤íÉ•ÑÕÉ¸íô(€ÍÝ¥Ñ¡Y¥•Ü ‰É•ÍÕ±ÑÌˆ¤í…Ý…¥ÐÁ½±±=¹” ¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸…ÁÁ±åMÑ½É•‘É…™Ð¡¥¹ÁÕÑÌ¥ì(€…Ý…¥ÐÉ•ÍÑ½É•%¹ÍÑ…±±•‘M•…Í½¹•…É¡½¥•Ì¡¥¹ÁÕÑÌ¤ì(€…Ý…¥ÐÉ•ÍÑ½É•%¹ÍÑ…±±•‘M•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡¥¹ÁÕÑÌ¤ì(€™¥±±M•ÍÍ¥½¹%¹ÁÕÑÌ¡¥¹ÁÕÑÌ¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•™É•Í¡MÑ½É•‘É…™Ñ=¥° ¥ì(€ÑÉåí…Ý…¥ÐÉ•™É•Í¡%¹ÍÑ…±±•‘=¥±1½…‘½ÕÑÌ ¤íô(€…Ñ ¡•ÉÉ½È¥ì ‰½ÁÑ¥µ¥é•Èµ½¥°µ±½…‘½ÕÐµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€‹ªÊ²štƒ²“²æ`ƒªâÃ®šƒ®ª§®†tƒ²†Ã¶j0ƒ².“¶2 ƒ
Üƒ®Î×²nC¶Vpƒ²ã²c²v ƒªÞã®2®†pƒ²rƒ²ž ˆíô)ô(¼¼A…ÉÑ¥…°‘É…™Ð½Áå¥¹œ¡…Ì¹¼…ÕÑ¡½É¥Ñä½Ù•ÈÑ¡”ÍÑ½É•Í•ÍÍ¥½¸½È¥¹ÍÑ…±±•(¼¼Í½ÕÉ”¸=¹±ä•áÁ±¥¥Ñ±äÍ•±•Ñ•°ÁÉ•Í•¹Ð¥¹ÁÕÐ™¥•±‘Ì…¸‰”½Á¥•¸)½¹ÍÐÍ•±•Ñ¥Ù•É…™ÑÉ½ÕÁÌõl‰½µ‰…Ðˆ°‰Ñ…±•¹ÑÌˆ°‰±•Ù•°ˆ°‰Ñ½Ñ…°ˆ°‰…Àˆ°‰ÑÉ¥¹­•ÑÌˆ°‰ÍÁ•¥…°ˆ°‰É…™Ðˆ°‰•µÌˆ°‰™±…Í¬ˆ°‰½¥°ˆ°‰•¹¡…¹ÑÌˆ°‰ÉÕ¹•Ìˆ°‰½¹ÍÕµ…‰±•Ìˆ°‰µ½‘Õ±•Ì‰tì)™Õ¹Ñ¥½¸Á•Éµ…¹•¹Ñ¹¡…¹ÑM±½Ñ½¹ÑÉ½±Ì ¥ì(€É•ÑÕÉ¸ml‰¡•…ˆ°‰•¹Øµ•¹¡…¹Ðµ¡•±´‰t±l‰¹•¬ˆ°‰•¹Øµ•¹¡…¹Ðµ¹•¬‰t°(€€€l‰Í¡½Õ±‘•ÉÌˆ°‰•¹Øµ•¹¡…¹ÐµÍ¡½Õ±‘•ÉÌ‰t±l‰‰…¬ˆ°‰•¹Øµ•¹¡…¹Ðµ‰…¬‰t°(€€€l‰¡•ÍÐˆ°‰•¹Øµ•¹¡…¹Ðµ¡•ÍÐ‰t±l‰ÝÉ¥ÍÑÌˆ°‰•¹Øµ•¹¡…¹ÐµÝÉ¥ÍÑÌ‰t°(€€€l‰¡…¹‘Ìˆ°‰•¹Øµ•¹¡…¹Ðµ¡…¹‘Ì‰t±l‰Ý…¥ÍÐˆ°‰•¹Øµ•¹¡…¹ÐµÝ…¥ÍÐ‰t°(€€€l‰±•Ìˆ°‰•¹Øµ•¹¡…¹Ðµ±•Ì‰t±l‰™••Ðˆ°‰•¹Øµ•¹¡…¹Ðµ‰½½ÑÌ‰t°(€€€l‰µ…¥¹}¡…¹ˆ°‰•¹Øµ•¹¡…¹ÐµÝ•…Á½¸‰t±l‰½™™}¡…¹ˆ°‰•¹Øµ•¹¡…¹Ðµ½™™¡…¹‰utì)ô)™Õ¹Ñ¥½¸Í•±•Ñ¥Ù•¹¡…¹ÑM±½Ñ½¹ÑÉ½±Ì ¥ì(€É•ÑÕÉ¸ml‰™¥¹•ÈÄˆ°‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄ‰t±l‰™¥¹•ÈÈˆ°‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈ‰t°(€€€€¸¸¹Á•Éµ…¹•¹Ñ¹¡…¹ÑM±½Ñ½¹ÑÉ½±Ì ¥tì)ô)™Õ¹Ñ¥½¸Í•±•Ñ¥Ù•IÕ¹•M±½Ñ½¹ÑÉ½±Ì ¥ì(€É•ÑÕÉ¸ml‰µ…¥¹}¡…¹ˆ°‰‘­}ÉÕ¹•}µ…¥¸‰t±l‰½™™}¡…¹ˆ°‰‘­}ÉÕ¹•}½™˜‰utì)ô)™Õ¹Ñ¥½¸Í•±•Ñ•‘É…™ÑÉ½ÕÁÌ ¥ì(€É•ÑÕÉ¸Í•±•Ñ¥Ù•É…™ÑÉ½ÕÁÌ¹™¥±Ñ•È¡­•äôø ‰¡¥ÍÑ½Éäµ½Áä´ˆ­­•ä¤ü¹¡•­•¤ì)ô(¼¼€ÔÍè½ÁÑ¥½¹…°É•…µ½¹±äÁÉ•Ù¥•Ü¸Q¡”•á¥ÍÑ¥¹œ…ÁÁ±äÁ…Ñ ÍÑ¥±°½‰Ñ…¥¹Ì(¼¼™É•Í Í•…±•¥¹ÁÕÑÌ°Ù…±¥‘…Ñ•ÌÑ¡”™Õ±°Í•±•Ñ•Á±…¸°…¹½Ý¹Ì…±°ÝÉ¥Ñ•Ì¸)±•ÐÍ•±•Ñ¥Ù•AÉ•Ù¥•ÝM•ÅÕ•¹”ôÀ±Í•±•Ñ¥Ù•AÉ•Ù¥•ÝA•¹‘¥¹œõ™…±Í”ì)™Õ¹Ñ¥½¸Í•±•Ñ¥Ù•AÉ•Ù¥•ÝY…±Õ”¡­•ä±Ù…±Õ”¥ì(€½¹ÍÐ¹½‘”õ‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½È m‘…Ñ„´œ­­•ålÁt¬œôˆœ­­•ålÅt¬œ‰tœ¤ì(€¥˜¡¹½‘”˜™¹½‘”¹Ñ•áÑ½¹Ñ•¹Ð„ôõÙ…±Õ”¥¹½‘”¹Ñ•áÑ½¹Ñ•¹ÐõÙ…±Õ”üü‹ªâÃ®†tƒ²^²v0ˆì)ô)™Õ¹Ñ¥½¸Í•±•Ñ¥Ù•¡½¥•Q•áÐ¡¥¥ì(€½¹ÍÐ”ô¡¥¤±¼õ”ü¹Í•±•Ñ•‘=ÁÑ¥½¹Ìü¹lÁtì(€É•ÑÕÉ¸”ü¹Ù…±Õ”ü¡¼ü¹Ñ•áÑ½¹Ñ•¹Ñññ”¹Ù…±Õ”¤è‹®¾ã²ƒ¶tˆì)ô)™Õ¹Ñ¥½¸Í•±•Ñ¥Ù•MÑ½É•‘¡½¥”¡¥±Ù…±Õ”¥ì(€¥˜¡Ù…±Õ”ôõ¹Õ±°¥É•ÑÕÉ¸€‹ªâÃ®†tƒ²^²v0ˆì(€¥˜¡Ù…±Õ”ôôô‰‘¥Í…‰±•ˆ¥É•ÑÕÉ¸€‹®¾ã²
³²j¤ˆì(€¥˜¡Ù…±Õ”ôôô‰Í½ÕÉ•}‘•™…Õ±Ðˆ¥É•ÑÕÉ¸€‹²nC®ÎàƒªâÃ®ÎãªÂHˆì(€½¹ÍÐ¼õÉÉ…ä¹™É½´ ¡¥¤ü¹½ÁÑ¥½¹Íññmt¤¹™¥¹¡àôùà¹Ù…±Õ”ôôõMÑÉ¥¹œ¡Ù…±Õ”¤¤ì(€É•ÑÕÉ¸¼ü¹Ñ•áÑ½¹Ñ•¹ÑññMÑÉ¥¹œ¡Ù…±Õ”¤ì)ô)™Õ¹Ñ¥½¸Í•±•Ñ¥Ù•ÕÉÉ•¹Ñ•…È¡¡½ÍÐ±É…™Ð¥ì(€½¹ÍÐÉ½ÝÌõÉÉ…ä¹™É½´ ¡¡½ÍÐ¤¹ÅÕ•ÉåM•±•Ñ½É±° œ¹•…ÈµÉ½Üœ¤¤ì(€½¹ÍÐ±…‰•±ÌõÉ½ÝÌ¹µ…À¡É½Üôùì(€€€½¹ÍÐ•Ðõ¬ôùÉ½Ü¹ÅÕ•ÉåM•±•Ñ½È m‘…Ñ„µ™¥•±ôˆœ­¬¬œ‰tœ¤ì(€€€½¹ÍÐÍ±½Ðõ•Ð Í±½Ðœ¤ü¹Ù…±Õ”±¥Ñ•´õ•Ð ¥Ñ•µ}¥œ¤ü¹Ù…±Õ”±­¥¹õ•Ð •µ‰•±±¥Í¡µ•¹Ðœ¤ü¹Ù…±Õ”ì(€€€¥˜ …Í±½Ð˜˜…¥Ñ•´˜˜…­¥¹¥É•ÑÕÉ¸¹Õ±°ì(€€€½¹ÍÐ”õÉ…™Ðý•Ð •µ‰•±±¥Í¡µ•¹Ðœ¤é•Ð ¥Ñ•µ}¥œ¤ì(€€€½¹ÍÐ±…‰•°õ”ü¹Í•±•Ñ•‘=ÁÑ¥½¹Ìü¹lÁtü¹Ñ•áÑ½¹Ñ•¹Ññð¡É…™Ðý­¥¹é¥Ñ•´¤ì(€€€É•ÑÕÉ¸mÍ±½Ñ9…µ•ÍmÍ±½ÑuññÍ±½Ð±±…‰•±ñð‹²ƒ¶tƒ®¾ã²f®Ž0ˆ±•Ð ¥±•Ù•°œ¤ü¹Ù…±Õ”ü‰¥±Ù°€ˆ­•Ð ¥±•Ù•°œ¤¹Ù…±Õ”èˆ‰t€¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ œƒ
Ü€œ¤ì(€ô¤¹™¥±Ñ•È¡	½½±•…¸¤ì(€É•ÑÕÉ¸±…‰•±Ì¹©½¥¸ q¸œ¥ñð‹®¾ã²ƒ¶tˆì)ô)™Õ¹Ñ¥½¸Í•±•Ñ¥Ù•M…Ù•‘•…È¡É½ÝÌ±É…™Ð¥ì(€¥˜¡É½ÝÌôôõÕ¹‘•™¥¹•¥É•ÑÕÉ¸€‹ªâÃ®†tƒ²^²v0ˆì(€¥˜ …ÉÉ…ä¹¥ÍÉÉ…ä¡É½ÝÌ¤¥É•ÑÕÉ¸€‹ªâÃ®†tƒ¶bW².tƒ¶fW²vàƒ¶V²jPˆì(€¥˜ …É½ÝÌ¹±•¹Ñ ¥É•ÑÕÉ¸€‹®¾ã²ƒ¶tƒ
Üƒ®Î×²n@ƒ².pƒ®æ²n ˆì(€É•ÑÕÉ¸É½ÝÌ¹µ…À¡Èôùì(€€€½¹ÍÐ¥õÈü¹¥Ñ•µ}¥±Í±½ÐõÈü¹Í±½Ðì(€€€½¹ÍÐ”ô¡É…™Ðü‰É…™Ñ•µÉ½ÝÌˆè‰ÍÁ•¥…°µÉ½ÝÌˆ¤¹ÅÕ•ÉåM•±•Ñ½È m‘…Ñ„µ™¥•±ô‰¥Ñ•µ}¥‰tœ¤ì(€€€½¹ÍÐ¼õÉÉ…ä¹™É½´¡”ü¹½ÁÑ¥½¹Íññmt¤¹™¥¹¡àôùà¹Ù…±Õ”ôôõMÑÉ¥¹œ¡¥¤¤ì(€€€É•ÑÕÉ¸mÍ±½Ñ9…µ•ÍmÍ±½ÑuññÍ±½Ññð‹®Ú²rƒ®¾ãªâÃ®†tˆ±¼ü¹Ñ•áÑ½¹Ñ•¹Ññð¡¥üˆŒˆ­¥è‰%ƒ®¾ãªâÃ®†tˆ¤±Èü¹¥±•Ù•°„õ¹Õ±°ü‰¥±Ù°€ˆ­È¹¥±•Ù•°èˆ‰t€¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ œƒ
Ü€œ¤ì(€ô¤¹©½¥¸ q¸œ¤ì)ô)™Õ¹Ñ¥½¸Í•±•Ñ¥Ù•ÕÉÉ•¹Ñ5…À¡Í±½ÑÌ¥ì(€É•ÑÕÉ¸Í±½ÑÌ¹™¥±Ñ•È ¡l±¥‘t¤ôù™¥•±¡¥¤¤¹µ…À ¡mÍ±½Ð±¥‘t¤ôø(€€€€¡Í±½Ñ9…µ•ÍmÍ±½ÑuññÍ±½Ð¤¬ˆƒ
Ü€ˆ­Í•±•Ñ¥Ù•¡½¥•Q•áÐ¡¥¤¤¹©½¥¸ ‰q¸ˆ¥ñð‹®¾ã²ƒ¶tˆì)ô)™Õ¹Ñ¥½¸Í•±•Ñ¥Ù•M…Ù•‘5…À¡É…Ü±Í±½ÑÌ±­¥¹¥ì(€¥˜¡É…ÜôôõÕ¹‘•™¥¹•¥É•ÑÕÉ¸€‹ªâÃ®†tƒ²^²v0ˆì(€¥˜ …É…ÝññÑåÁ•½˜É…Ü„ôô‰½‰©•Ð‰ññÉÉ…ä¹¥ÍÉÉ…ä¡É…Ü¤¥É•ÑÕÉ¸€‹ªâÃ®†tƒ¶bW².tƒ¶fW²vàƒ¶V²jPˆì(€½¹ÍÐ­•åÌõ=‰©•Ð¹­•åÌ¡É…Ü¤ì(€¥˜¡­•åÌ¹Í½µ”¡¬ôø…Í±½ÑÌ¹Í½µ” ¡mÍ±½Ñt¤ôùÍ±½Ðôôõ¬¤¤¥É•ÑÕÉ¸€‹ªâÃ®†tƒ¶bW².tƒ¶fW²vàƒ¶V²jPˆì(€É•ÑÕÉ¸Í±½ÑÌ¹™¥±Ñ•È ¡mÍ±½Ñt¤ôù=‰©•Ð¹¡…Í=Ý¸¡É…Ü±Í±½Ð¤¤¹µ…À ¡mÍ±½Ð±¥‘t¤ôø(€€€€¡Í±½Ñ9…µ•ÍmÍ±½ÑuññÍ±½Ð¤¬ˆƒ
Ü€ˆ­Í•±•Ñ¥Ù•MÑ½É•‘¡½¥”¡¥°(€€€€€­¥¹ôôô‰•¹¡…¹Ðˆ˜˜…Í±½Ð¹ÍÑ…ÉÑÍ]¥Ñ  ‰™¥¹•Èˆ¤ýÍ±½Ð¬ˆèˆ­É…ÝmÍ±½ÑtéÉ…ÝmÍ±½Ñt¤¤¹©½¥¸ ‰q¸ˆ¥ñð‹®¾ã²ƒ¶tƒ
Üƒ®Î×²n@ƒ².pƒ®æ²n ˆì)ô)™Õ¹Ñ¥½¸É•¹‘•ÉM•±•Ñ¥Ù•ÕÉÉ•¹Ð ¥ì(€½¹ÍÐØõ¥ôù™¥•±¡¥¥ñð‹®¾ã²z®‚”ˆì(€½¹ÍÐ•á•ÕÑ¥½¸ô ‰½µ‰…ÐµÙ…É¥…Ñ¥½¸ˆ¤˜˜ ‰½µ‰…Ðµ™¥á•µÑ¥µ”ˆ¤ü(€€€€œƒ
Üƒ².sªÂƒ®Î®>d€œ­Ø ½µ‰…ÐµÙ…É¥…Ñ¥½¸œ¤¬œ”ƒ
Ü€œ¬¡™¥•± ½µ‰…Ðµ™¥á•µÑ¥µ”œ¤ôôôˆÀˆüŸ²w®ª®‚”ƒªâÃ²’ œèŸ².sªÂƒªâÃ²’ œ¤èˆˆì(€½¹ÍÐÙ…±Õ•Ìõí½µ‰…ÐéØ Ñ…É•ÑÌœ¤¬œƒ®2²ƒ
Ü€œ­Ø ‘ÕÉ…Ñ¥½¸œ¤¬Ÿ²Ò œ­•á•ÕÑ¥½¸¬œƒ
ÜƒªÎ×®2 ƒ®Ê¶R€œ¬  É…¥‘}‰Õ™™Ìœ¤¹¡•­•üŸ²
³²j¤œèŸ®¾ã²
³²j¤œ¤¬œƒ
Üƒ®ž#®‚”ƒ²Žó²z€œ¬  ‘•Í¥¸µÁ¤µÁÉ•Ù¥•Üœ¤¹¡•­•üŸ²
³²j¤œèŸ®¾ã²
³²j¤œ¤°(€€€Ñ…±•¹ÑÌé™¥•± Ñ…±•¹ÑÌœ¤üŸ²öS®Npƒ²z®‚—®B ƒ
Ü€œ­ÍÁ•1…‰•°¡™¥•± ÍÁ•Œœ¤¤èŸ®¾ã²z®‚”œ±±•Ù•°éØ ¥±•Ù•°œ¤°(€€€Ñ½Ñ…°è µ…¹Õ…°µÐµµ½‘”œ¤¹¡•­•üŸ²"c®>d€œ­Ø ™¥¹…±}Pœ¤èŸ²zC®>dœ±…ÀéØ µ…àµÍ¥¹±”µÍÑ…ÐµÁ•É•¹Ðœ¤¬œ”œ°(€€€ÑÉ¥¹­•ÑÌélÑÉ¥¹­•ÐÄœ°ÑÉ¥¹­•ÐÈt¹µ…À¡Í•±•Ñ¥Ù•¡½¥•Q•áÐ¤¹©½¥¸ q¸œ¤°(€€€ÍÁ•¥…°éÍ•±•Ñ¥Ù•ÕÉÉ•¹Ñ•…È ÍÁ•¥…°µÉ½ÝÌœ±™…±Í”¤±É…™ÐéÍ•±•Ñ¥Ù•ÕÉÉ•¹Ñ•…È É…™Ñ•µÉ½ÝÌœ±ÑÉÕ”¤°(€€€•µÌèŸ²3²òL€œ­Ø Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðœ¤¬ŸªÂpƒ
Ü€œ¬¡™¥•± Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥œ¤ýÍ•±•Ñ¥Ù•MÑ½É•‘¡½¥” Í•…Í½¸µÙ•É¥™¥•µÍÁ•¥…°µ•´œ°•´èœ­™¥•± Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥œ¤¤èŸ¶*ç²"c®ÎÓ²tƒ®¾ã²ƒ¶tœ¤°(€€€™±…Í¬é™¥•± ‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ¤ýÍ•±•Ñ¥Ù•MÑ½É•‘¡½¥” ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ±™¥•± ‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ¤¤è‹²zC®>dƒ²ƒ¶t€¼ƒ¶fW²vàƒ¶V²jPˆ°(€€€½¥°é½¥±UÍ•%¹Ñ•¹Ðýml‰µ…¥¸ˆ°‰µ…¥¹}¡…¹‰t±l‰½™˜ˆ°‰½™™}¡…¹‰ut¹™¥±Ñ•È ¡m¡…¹‘t¤ôù¡…¹ôôô‰µ…¥¸‰ññ½¥±9••‘Í=™™¡…¹ ¤¤¹µ…À ¡m¡…¹±Í±½Ñt¤ôø(€€€€€€¡Í±½Ñ9…µ•ÍmÍ±½ÑuññÍ±½Ð¤¬ˆƒ
Ü€ˆ¬¡™¥•± ‰½ÁÑ¥µ¥é•Èµ½¥°´ˆ­¡…¹¬ˆµ¥ˆ¤ýÍ•±•Ñ¥Ù•MÑ½É•‘¡½¥” ‰½¥°µÁÉ•Á…É…Ñ¥½¸´ˆ­¡…¹±™¥•± ‰½ÁÑ¥µ¥é•Èµ½¥°´ˆ­¡…¹¬ˆµ¥ˆ¤¤è‹²ƒ¶tƒ¶fW²vàƒ¶V²jPˆ¤¤¹©½¥¸ ‰q¸ˆ¤è‹®¾ã²
³²j¤ˆ°(€€€•¹¡…¹ÑÌéÍ•±•Ñ¥Ù•ÕÉÉ•¹Ñ5…À¡Í•±•Ñ¥Ù•¹¡…¹ÑM±½Ñ½¹ÑÉ½±Ì ¤¤±ÉÕ¹•ÌéÍ•±•Ñ¥Ù•ÕÉÉ•¹Ñ5…À¡Í•±•Ñ¥Ù•IÕ¹•M±½Ñ½¹ÑÉ½±Ì ¤¤°(€€€½¹ÍÕµ…‰±•Ìél™½½œ°Á½Ñ¥½¸œ°…Õµ•¹Ñ…Ñ¥½¸t¹µ…À ¡¬±¤¤ôùlŸ²v3².tœ°Ÿ®²ó²Vôœ°Ÿ®Ž°um¥t¬œƒ
Ü€œ­Í•±•Ñ¥Ù•¡½¥•Q•áÐ¡¬¤¤¹©½¥¸ q¸œ¤±µ½‘Õ±•ÌéÍ•…Í½¹5½‘Õ±••ÍÉ¥ÁÑ¥½¸¡Í•…Í½¹5½‘Õ±•É…™Ð ¤¥ôì(€™½È¡½¹ÍÐ­•ä½˜Í•±•Ñ¥Ù•É…™ÑÉ½ÕÁÌ¥Í•±•Ñ¥Ù•AÉ•Ù¥•ÝY…±Õ”¡lÕÉÉ•¹Ðœ±­•åt±Ù…±Õ•Ím­•åt¤ì)ô)™Õ¹Ñ¥½¸É•¹‘•ÉM•±•Ñ¥Ù•M…Ù•¡¥¹ÁÕÑÌ¥ì(€½¹ÍÐÔõ¥¹ÁÕÑÌü¹ÕÍ•Èí¥˜ …ÕññÑåÁ•½˜Ô„ôô‰½‰©•Ðˆ¥Ñ¡É½ÜÉÉ½È ‹²‚²z”ƒªÎ²
Àƒ²†ÃªÆÓ²vƒ¶fW²vã¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ¤ì(€½¹ÍÐ¡…Ìô¡¼±¬¤ôù¼„õ¹Õ±°˜™=‰©•Ð¹¡…Í=Ý¸¡¼±¬¤ì(€½¹ÍÐÁÉ•Í•¹Ðô¡¼±¬±™µÐõMÑÉ¥¹œ¤ôù¡…Ì¡¼±¬¤ý™µÐ¡½m­t¤è‹ªâÃ®†tƒ²^²v0ˆì(€½¹ÍÐ½µ‰…ÐõÔ¹½µ‰…Ð± õÔ¹¡…É…Ñ•È±ÐõÔ¹Ñ…É•Ðì(€½¹ÍÐ¡¥ÍÑ½É¥…°õÔ¹Í¡•µ„ôôô‰ØÀäá}Ñ…É•Ñ}¥±•Ù•±}ÕÍ•É}Í•¹…É¥½}ØÄˆ˜™¡…Ì¡½µ‰…Ð°‰‘ÕÉ…Ñ¥½¹}Í•½¹‘Ìˆ¤ì(€½¹ÍÐ•á•ÕÑ¥½¸õ¡…Ì¡½µ‰…Ð°‰Ù…Éå}½µ‰…Ñ}±•¹Ñ¡}ÁÐˆ¤ü‹².sªÂƒ®Î®>d€ˆ­½µ‰…Ð¹Ù…Éå}½µ‰…Ñ}±•¹Ñ¡}ÁÐ¬ˆ”ˆé¡¥ÍÑ½É¥…°ü‹².sªÂƒ®Î®>d€À”ˆè‹².sªÂƒ®Î®>dƒªâÃ®†tƒ²^²v0ˆì(€½¹ÍÐ•¹‘¥¹œõ¡…Ì¡½µ‰…Ð°‰™¥á•‘}Ñ¥µ”ˆ¤ü¡½µ‰…Ð¹™¥á•‘}Ñ¥µ”ôôõ™…±Í”ü‹²w®ª®‚”ƒªâÃ²’ ˆè‹².sªÂƒªâÃ²’ ˆ¤é¡¥ÍÑ½É¥…°ü‹².sªÂƒªâÃ²’ ˆè‹²Š®Ž0ƒ²†ÃªÆÐƒªâÃ®†tƒ²^²v0ˆì(€½¹ÍÐÙ…±Õ•Ìõí½µ‰…ÐémÁÉ•Í•¹Ð¡½µ‰…Ð°Ñ…É•ÑÌœ±ØôùØ¬œƒ®2²œ¤±ÁÉ•Í•¹Ð¡½µ‰…Ð°‘ÕÉ…Ñ¥½¹}Í•½¹‘Ìœ±ØôùØ¬Ÿ²Ò œ¤±•á•ÕÑ¥½¸±•¹‘¥¹œ±ÁÉ•Í•¹Ð¡½µ‰…Ð°É…¥‘}‰Õ™™Ìœ±ØôùÑåÁ•½˜Øôôô‰½½±•…¸œüŸªÎ×®2 ƒ®Ê¶R€œ¬¡ØüŸ²
³²j¤œèŸ®¾ã²
³²j¤œ¤èŸ®Ê¶RƒªâÃ®†tƒ¶fW²vàƒ¶V²jPœ¤°(€€€=‰©•Ð¹¡…Í=Ý¸¡½µ‰…Ñññíô°‰Á½Ý•É}¥¹™ÕÍ¥½¸ˆ¤ü(€€€€€€¡ÑåÁ•½˜½µ‰…Ð¹Á½Ý•É}¥¹™ÕÍ¥½¸ôôô‰‰½½±•…¸ˆü‹®ž#®‚”ƒ²Žó²z€ˆ¬¡½µ‰…Ð¹Á½Ý•É}¥¹™ÕÍ¥½¸ü‹²
³²j¤ˆè‹®¾ã²
³²j¤ˆ¤è‹®ž#®‚”ƒ²Žó²zƒªâÃ®†tƒ¶fW²vàƒ¶V²jPˆ¤è(€€€€€Ô¹Í¡•µ„ôôô‰ØÀäá}Ñ…É•Ñ}¥±•Ù•±}ÕÍ•É}Í•¹…É¥½}ØÄˆü‹®ž#®‚”ƒ²Žó²zƒ®¾ã²
³²j¤ˆè‹®ž#®‚”ƒ²Žó²zƒªâÃ®†tƒ²^²v0‰t¹©½¥¸ œƒ
Ü€œ¤°(€€€Ñ…±•¹ÑÌéÁÉ•Í•¹Ð¡ °Ñ…±•¹ÑÌœ±Øôø¡ÑåÁ•½˜ØôôôÍÑÉ¥¹œœü¡ØüŸ²öS®Npƒ²‚²z—®B œèŸ®æ ƒ²öS®Npœ¤èŸ²öS®Npƒ¶fW²vàƒ¶V²jPœ¤¬œƒ
Ü€œ¬¡ ¹±…ÍÌ˜™ ¹ÍÁ•ŒýÍÁ•1…‰•°¡ ¹±…ÍÌ¬œ¼œ­ ¹ÍÁ•Œ¤èŸ²‚®²ã¶fPƒ®¾ãªâÃ®†tœ¤¤°(€€€±•Ù•°éÁÉ•Í•¹Ð¡Ð°¥±•Ù•°œ¤±Ñ½Ñ…°éÁÉ•Í•¹Ð¡Ð°™¥¹…±}Pœ±ØôùØôôõ¹Õ±°üŸ²zC®>dœèŸ²"c®>d€œ­Ø¤±…ÀéÁÉ•Í•¹Ð¡Ô°µ…á}Í¥¹±•}ÍÑ…Ñ}Á•É•¹Ðœ±ØôùØ¬œ”œ¤°(€€€ÑÉ¥¹­•ÑÌéÁÉ•Í•¹Ð¡Ô°ÑÉ¥¹­•ÑÌœ±ØôùÉÉ…ä¹¥ÍÉÉ…ä¡Ø¤ýØ¹µ…À ¡È±¤¤ôùÍ•±•Ñ¥Ù•MÑ½É•‘¡½¥” ÑÉ¥¹­•Ðœ¬¡¤¬Ä¤±Èü¹¥Ñ•µ}¥¤¤¹©½¥¸ q¸œ¥ñðŸ®æ ƒªâÃ®†tœèŸªâÃ®†tƒ¶bW².tƒ¶fW²vàƒ¶V²jPœ¤°(€€€ÍÁ•¥…°éÍ•±•Ñ¥Ù•M…Ù•‘•…È¡Ô¹ÍÁ•¥…±}¥Ñ•µÌ±™…±Í”¤±É…™ÐéÍ•±•Ñ¥Ù•M…Ù•‘•…È¡Ô¹•µ‰•±±¥Í¡µ•¹ÑÌ±ÑÉÕ”¤°(€€€•µÌéÁÉ•Í•¹Ð¡¥¹ÁÕÑÌ¹Ù•É¥™¥•‘}ÕÍ•É}Ù…É¥…¹Ð°Í½­•Ñ}Ñ½Ñ…°œ±ØôøŸ²3²òL€œ­Ø¬ŸªÂpœ¤¬œƒ
Ü€œ­ÁÉ•Í•¹Ð¡¥¹ÁÕÑÌ¹Ù•É¥™¥•‘}ÕÍ•É}Ù…É¥…¹Ð°ÍÁ•¥…±}•µ}¥œ±ØôùØôôõ¹Õ±°üŸ¶*ç²"c®ÎÓ²tƒ®¾ã²
³²j¤œéÍ•±•Ñ¥Ù•MÑ½É•‘¡½¥” Í•…Í½¸µÙ•É¥™¥•µÍÁ•¥…°µ•´œ°•´èœ­Ø¤¤°(€€€™±…Í¬éÁÉ•Í•¹Ð¡¥¹ÁÕÑÌ¹Ù•É¥™¥•‘}ÕÍ•É}Ù…É¥…¹Ð°‰™±…Í­}¥Ñ•µ}¥ˆ±ØôùØôôõ¹Õ±°ü‹ªâÃ®†tƒ²^²v0ˆéÍ•±•Ñ¥Ù•MÑ½É•‘¡½¥” ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ±Ø¤¤°(€€€½¥°éÁÉ•Í•¹Ð¡Ô°‰½¥±}¡…¹‘Ìˆ±¡…¹‘ÌôùÉÉ…ä¹¥ÍÉÉ…ä¡¡…¹‘Ì¤ý¡…¹‘Ì¹µ…À¡¡…¹ôùì(€€€€€½¹ÍÐ¥õ¥¹ÁÕÑÌ¹Ù•É¥™¥•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹ü¹m¡…¹‘tì(€€€€€É•ÑÕÉ¸€¡Í±½Ñ9…µ•Ím¡…¹‘uññ¡…¹¤¬ˆƒ
Ü€ˆ¬¡¥ýÍ•±•Ñ¥Ù•MÑ½É•‘¡½¥” ‰½¥°µÁÉ•Á…É…Ñ¥½¸´ˆ¬¡¡…¹ôôô‰µ…¥¹}¡…¹ˆü‰µ…¥¸ˆè‰½™˜ˆ¤±¥¤è‹²‚W¶fW¶Vpƒ¶J#®ª¤ƒªâÃ®†tƒ²^²v0ˆ¤ì(€€€ô¤¹©½¥¸ ‰q¸ˆ¥ñð‹®¾ã²
³²j¤ˆè‹ªâÃ®†tƒ¶bW².tƒ¶fW²vàƒ¶V²jPˆ¤°(€€€•¹¡…¹ÑÌéÍ•±•Ñ¥Ù•M…Ù•‘5…À¡Ô¹Í•±•Ñ•‘}Í•…Í½¹}•¹¡…¹ÑÌ±Í•±•Ñ¥Ù•¹¡…¹ÑM±½Ñ½¹ÑÉ½±Ì ¤°‰•¹¡…¹Ðˆ¤°(€€€ÉÕ¹•ÌéÍ•±•Ñ¥Ù•M…Ù•‘5…À¡Ô¹ÉÕ¹•™½É•}‰å}¡…¹±Í•±•Ñ¥Ù•IÕ¹•M±½Ñ½¹ÑÉ½±Ì ¤°‰ÉÕ¹”ˆ¤°(€€€½¹ÍÕµ…‰±•Ìél™½½œ°Á½Ñ¥½¸œ°…Õµ•¹Ñ…Ñ¥½¸t¹µ…À ¡¬±¤¤ôùlŸ²v3².tœ°Ÿ®²ó²Vôœ°Ÿ®Ž°um¥t¬œƒ
Ü€œ­ÁÉ•Í•¹Ð¡Ô¹½¹ÍÕµ…‰±•}¡½¥•Ì±¬±ØôùÍ•±•Ñ¥Ù•MÑ½É•‘¡½¥”¡¬±Ø¤¤¤¹©½¥¸ q¸œ¤±µ½‘Õ±•Ìé¡…Ì¡Ô°Í•…Í½¹}µ½‘Õ±•Ìœ¤ýÍ•…Í½¹5½‘Õ±••ÍÉ¥ÁÑ¥½¸¡Í•…Í½¹5½‘Õ±•I•™•É•¹•Ì¡Ô¹Í•…Í½¹}µ½‘Õ±•Ì¤¤éÔ¹Í¡•µ„ôôôØÀäá}Ñ…É•Ñ}¥±•Ù•±}ÕÍ•É}Í•¹…É¥½}ØÄœüŸ².ƒªÞpƒ®ª£®N ƒ®¾ã²
³²j¤œèŸªâÃ®†tƒ²^²v0ôì(€™½È¡½¹ÍÐ­•ä½˜Í•±•Ñ¥Ù•É…™ÑÉ½ÕÁÌ¥Í•±•Ñ¥Ù•AÉ•Ù¥•ÝY…±Õ”¡lÍ…Ù•œ±­•åt±Ù…±Õ•Ím­•åt¤ì)ô)™Õ¹Ñ¥½¸É•Í•ÑM•±•Ñ¥Ù•AÉ•Ù¥•Ü ¥ì(€Í•±•Ñ¥Ù•AÉ•Ù¥•ÝM•ÅÕ•¹”¬¬íÍ•±•Ñ¥Ù•AÉ•Ù¥•ÝA•¹‘¥¹œõ™…±Í”ì(€™½È¡½¹ÍÐ­•ä½˜Í•±•Ñ¥Ù•É…™ÑÉ½ÕÁÌ¥Í•±•Ñ¥Ù•AÉ•Ù¥•ÝY…±Õ”¡lÍ…Ù•œ±­•åt°Ÿ²†Ã¶j0ƒ²‚œ¤ì(€€ ¡¥ÍÑ½Éäµ½ÁäµÁÉ•Ù¥•ÜµÍÑ…ÑÕÌœ¤¹Ñ•áÑ½¹Ñ•¹ÐôŸ²‚²z”ƒ²†ÃªÆÓ²vƒ²†Ã¶j3¶Vc®¦Ðƒ¶b²z°ƒ²z®‚—ªÎðƒ®
c®z¶z ƒ®Îðƒ²"`ƒ²z#²*×®.#®.¸œì)ô)…Íå¹Œ™Õ¹Ñ¥½¸ÁÉ•Ù¥•ÝM•±•Ñ¥Ù•É…™Ð ¥ì(€½¹ÍÐ¥õÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸±•Á½ õÍÑ…Ñ”¹¡¥ÍÑ½ÉåÁ½ ì(€¥˜ …¥‘ññÍÑ…Ñ”¹‰ÕÍåññÍÑ…Ñ”¹ÉÕ¹¹¥¹ññÍ•±•Ñ¥Ù•AÉ•Ù¥•ÝA•¹‘¥¹œ¥É•ÑÕÉ¸ì(€½¹ÍÐÉ•ÅÕ•ÍÐô¬­Í•±•Ñ¥Ù•AÉ•Ù¥•ÝM•ÅÕ•¹”ì(€Í•±•Ñ¥Ù•AÉ•Ù¥•ÝA•¹‘¥¹œõÑÉÕ”íÉ•™É•Í¡M•±•Ñ¥Ù•É…™Ñ½¹ÑÉ½±Ì ¤ì(€½¹ÍÐÍÑ…ÑÕÌô ¡¥ÍÑ½Éäµ½ÁäµÁÉ•Ù¥•ÜµÍÑ…ÑÕÌœ¤íÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹ÐôŸ²‚²z”ƒ²†ÃªÆÐƒ¶fW²vàƒ²’GŠ˜œì(€½¹ÍÐÕÉÉ•¹Ðô ¤ôùÉ•ÅÕ•ÍÐôôõÍ•±•Ñ¥Ù•AÉ•Ù¥•ÝM•ÅÕ•¹”˜™¥ôôõÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸˜™•Á½ ôôõÍÑ…Ñ”¹¡¥ÍÑ½ÉåÁ½ ì(€ÑÉåì(€€€½¹ÍÐ¥¹ÁÕÑÌõ…Ý…¥Ð…Á¤ œ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼œ­¥¬œ½¥¹ÁÕÑÌœ¤ì(€€€¥˜ …ÕÉÉ•¹Ð ¤¥É•ÑÕÉ¸ì(€€€É•¹‘•ÉM•±•Ñ¥Ù•ÕÉÉ•¹Ð ¤íÉ•¹‘•ÉM•±•Ñ¥Ù•M…Ù•¡¥¹ÁÕÑÌ¤ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹ÐôŸ²‚²z”ƒ²
³²j§²z@ƒ²z®‚”ƒ²jS²Vôƒ
Üƒ®Âc²bƒ²ž²‚²^@ƒªâÃ®†tƒ®Â<ƒ¶b²z°ƒ²†ÃªÆÓ²vƒ®.“².pƒ¶fW²vã¶V§®.#®.¸œì(€õ…Ñ ¡•ÉÉ½È¥ì(€€€¥˜ …ÕÉÉ•¹Ð ¤¥É•ÑÕÉ¸ì(€€€™½È¡½¹ÍÐ­•ä½˜Í•±•Ñ¥Ù•É…™ÑÉ½ÕÁÌ¥Í•±•Ñ¥Ù•AÉ•Ù¥•ÝY…±Õ”¡lÍ…Ù•œ±­•åt°Ÿ®¾ã¶fW²vàœ¤ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹ÐôŸ²‚²z”ƒ²†ÃªÆÐƒ²†Ã¶j0ƒ².“¶2 è€œ­•ÉÉ½È¹µ•ÍÍ…”¬œƒ
Üƒ¶b²z°ƒ²z®‚—²v ƒ²rƒ²ž®B§®.#®.¸œì(€õ™¥¹…±±åì(€€€¥˜¡É•ÅÕ•ÍÐôôõÍ•±•Ñ¥Ù•AÉ•Ù¥•ÝM•ÅÕ•¹”¥ì(€€€€€Í•±•Ñ¥Ù•AÉ•Ù¥•ÝA•¹‘¥¹œõ™…±Í”ì(€€€€€¥˜ …ÕÉÉ•¹Ð ¤˜™ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹ÐôôôŸ²‚²z”ƒ²†ÃªÆÐƒ¶fW²vàƒ²’GŠ˜œ¥ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹ÐôŸ²†Ã¶j3ªÂ ƒ²’G®.£®Bc²^#²*×®.#®.¸ƒ¶V²jS¶Vc®¦Ðƒ®.“².pƒ¶fW²vã¶Vc²ã²jP¸œì(€€€€€É•™É•Í¡M•±•Ñ¥Ù•É…™Ñ½¹ÑÉ½±Ì ¤ì(€€€ô(€ô)ô)™Õ¹Ñ¥½¸É•™É•Í¡M•±•Ñ¥Ù•É…™Ñ½¹ÑÉ½±Ì ¥ì(€½¹ÍÐ…ÁÁ±äô ‰¡¥ÍÑ½ÉäµÍ•±•Ñ¥Ù”µ…ÁÁ±äˆ¤ì(€¥˜ ……ÁÁ±ä¥É•ÑÕÉ¸ì(€½¹ÍÐ‘¥Í…‰±•ô…ÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¹ññÍÑ…Ñ”¹‰ÕÍåññÍÑ…Ñ”¹ÉÕ¹¹¥¹œì(€™½È¡½¹ÍÐ­•ä½˜Í•±•Ñ¥Ù•É…™ÑÉ½ÕÁÌ¥ì(€€€½¹ÍÐ¥¹ÁÕÐô ‰¡¥ÍÑ½Éäµ½Áä´ˆ­­•ä¤ì(€€€¥˜¡¥¹ÁÕÐ¥¥¹ÁÕÐ¹‘¥Í…‰±•õ‘¥Í…‰±•ì(€ô(€½¹ÍÐ½Õ¹ÐõÍ•±•Ñ•‘É…™ÑÉ½ÕÁÌ ¤¹±•¹Ñ ì(€…ÁÁ±ä¹‘¥Í…‰±•õ‘¥Í…‰±•‘ñð…½Õ¹Ðì(€½¹ÍÐÁÉ•Ù¥•Üô ‰¡¥ÍÑ½Éäµ½ÁäµÁÉ•Ù¥•Üˆ¤í¥˜¡ÁÉ•Ù¥•Ü¥ÁÉ•Ù¥•Ü¹‘¥Í…‰±•õ‘¥Í…‰±•‘ññÍ•±•Ñ¥Ù•AÉ•Ù¥•ÝA•¹‘¥¹œì(€½¹ÍÐ½Õ¹ÑQ•áÐô‹²ƒ¶t€ˆ­½Õ¹Ð¬ˆ¼ˆ­Í•±•Ñ¥Ù•É…™ÑÉ½ÕÁÌ¹±•¹Ñ ì(€½¹ÍÐÍÕµµ…Éäô ‰¡¥ÍÑ½Éäµ½Áäµ½Õ¹Ðˆ¤í¥˜¡ÍÕµµ…Éä˜™ÍÕµµ…Éä¹Ñ•áÑ½¹Ñ•¹Ð„ôõ½Õ¹ÑQ•áÐ¥ÍÕµµ…Éä¹Ñ•áÑ½¹Ñ•¹Ðõ½Õ¹ÑQ•áÐì(€½¹ÍÐ¹½Ñ”ô ‰¡¥ÍÑ½Éäµ½ÁäµÍ•±•Ñ¥½¸µ¹½Ñ”ˆ¤±µ•ÍÍ…”õ½Õ¹Ðý½Õ¹Ð¬‹ªÂpƒ²†ÃªÆÐƒªÞã®Žäƒ²ƒ¶tƒ
Üƒ²ƒ¶w¶Vc²ž ƒ²V+²v ƒ²z®‚”ƒ²rƒ²ž ˆè‹²V²žƒ²ƒ¶w¶Vpƒ²†ÃªÆÓ²vÐƒ²^²*×®.#®.¸ˆì(€¥˜¡¹½Ñ”˜™¹½Ñ”¹Ñ•áÑ½¹Ñ•¹Ð„ôõµ•ÍÍ…”¥¹½Ñ”¹Ñ•áÑ½¹Ñ•¹Ðõµ•ÍÍ…”ì(€½¹ÍÐ±…‰•°õ½Õ¹Ðý½Õ¹Ð¬‹ªÂpƒ²†ÃªÆÐƒ®Ú#®~³²b“ªâÀˆè‹²ƒ¶tƒ²†ÃªÆÐƒ®Ú#®~³²b“ªâÀˆì(€¥˜¡…ÁÁ±ä¹Ñ•áÑ½¹Ñ•¹Ð„ôõ±…‰•°¥…ÁÁ±ä¹Ñ•áÑ½¹Ñ•¹Ðõ±…‰•°ì)ô)™Õ¹Ñ¥½¸É•Í•ÑM•±•Ñ¥Ù•É…™Ñ½¹ÑÉ½±Ì ¥ì(€É•Í•ÑM•±•Ñ¥Ù•AÉ•Ù¥•Ü ¤ì(€™½È¡½¹ÍÐ­•ä½˜Í•±•Ñ¥Ù•É…™ÑÉ½ÕÁÌ¥ì(€€€½¹ÍÐ¥¹ÁÕÐô ‰¡¥ÍÑ½Éäµ½Áä´ˆ­­•ä¤ì(€€€¥˜¡¥¹ÁÕÐ¥¥¹ÁÕÐ¹¡•­•õ™…±Í”ì(€ô(€½¹ÍÐ‘•Ñ…¥±Ìô ‰¡¥ÍÑ½ÉäµÍ•±•Ñ¥Ù”µ‘É…™Ðˆ¤ì(€¥˜¡‘•Ñ…¥±Ì¥‘•Ñ…¥±Ì¹½Á•¸õ™…±Í”ì(€É•™É•Í¡M•±•Ñ¥Ù•É…™Ñ½¹ÑÉ½±Ì ¤ì)ô)™Õ¹Ñ¥½¸Á±…¹M•±•Ñ¥Ù•É…™Ð¡¥¹ÁÕÑÌ±É½ÕÁÌ±ÕÉÉ•¹ÑMÁ•Œ¥ì(€½¹ÍÐÔõ¥¹ÁÕÑÌü¹ÕÍ•Èì(€¥˜ …ÕññÑåÁ•½˜Ô„ôô‰½‰©•Ðˆ¥Ñ¡É½ÜÉÉ½È ‹²‚²z”ƒªÎ²
Àƒ²†ÃªÆÓ²vƒ¶fW²vã¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ¤ì(€½¹ÍÐÍ•±•Ñ•õ¹•ÜM•Ð¡É½ÕÁÌ¤ì(€½¹ÍÐÁ±…¸õíô±¡…Ìô¡½‰¨±­•ä¤ôù½‰¨„õ¹Õ±°˜™=‰©•Ð¹ÁÉ½Ñ½ÑåÁ”¹¡…Í=Ý¹AÉ½Á•ÉÑä¹…±°¡½‰¨±­•ä¤ì(€½¹ÍÐ¥¹Ñ••Èô¡Ù…±Õ”±µ¥¸±µ…à±±…‰•°¤ôùì(€€€¥˜ …9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Ù…±Õ”¥ññÙ…±Õ”ñµ¥¹ññÙ…±Õ”ùµ…à¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bp€ˆ­±…‰•°¬ˆƒªÂK²vÐƒ²rƒ¶j£¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€É•ÑÕÉ¸Ù…±Õ”ì(€ôì(€¥˜¡Í•±•Ñ•¹¡…Ì ‰½µ‰…Ðˆ¤¥ì(€€€½¹ÍÐˆõÔ¹½µ‰…Ðì(€€€¥˜¡¡…Ì¡ˆ°‰Ñ…É•ÑÌˆ¤¥Á±…¸¹Ñ…É•ÑÌõ¥¹Ñ••È¡ˆ¹Ñ…É•ÑÌ°Ä°ÐÀ°‹®2²ƒ²"`ˆ¤ì(€€€¥˜¡¡…Ì¡ˆ°‰‘ÕÉ…Ñ¥½¹}Í•½¹‘Ìˆ¤¥Á±…¸¹‘ÕÉ…Ñ¥½¸õ¥¹Ñ••È¡ˆ¹‘ÕÉ…Ñ¥½¹}Í•½¹‘Ì°Ä°ÌØÀÀ°‹²‚¶"°ƒ².sªÂˆ¤ì(€€€¥˜¡¡…Ì¡ˆ°‰Ù…Éå}½µ‰…Ñ}±•¹Ñ¡}ÁÐˆ¤¥ì(€€€€€½¹ÍÐØõˆ¹Ù…Éå}½µ‰…Ñ}±•¹Ñ¡}ÁÐì(€€€€€¥˜¡ÑåÁ•½˜Ø„ôô‰¹Õµ‰•È‰ñð…9Õµ‰•È¹¥Í¥¹¥Ñ”¡Ø¥ññØðÁññØøÄÀÀ¥Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ².sªÂƒ®Î®>g®–ƒ²vÐƒ²rƒ¶j£¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€Á±…¸¹Ù…Éå}½µ‰…Ñ}±•¹Ñ¡}ÁÐõØì(€€€õ•±Í”¥˜¡Ô¹Í¡•µ„ôôô‰ØÀäá}Ñ…É•Ñ}¥±•Ù•±}ÕÍ•É}Í•¹…É¥½}ØÄˆ˜™¡…Ì¡ˆ°‰‘ÕÉ…Ñ¥½¹}Í•½¹‘Ìˆ¤¥Á±…¸¹Ù…Éå}½µ‰…Ñ}±•¹Ñ¡}ÁÐôÀì(€€€¥˜¡¡…Ì¡ˆ°‰™¥á•‘}Ñ¥µ”ˆ¤¥ì(€€€€€¥˜¡ÑåÁ•½˜ˆ¹™¥á•‘}Ñ¥µ”„ôô‰‰½½±•…¸ˆ¥Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ²‚¶"°ƒ²Š®Ž0ƒ²†ÃªÆÓ²vÐƒ²rƒ¶j£¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€Á±…¸¹™¥á•‘}Ñ¥µ”õˆ¹™¥á•‘}Ñ¥µ”ì(€€€õ•±Í”¥˜¡Ô¹Í¡•µ„ôôô‰ØÀäá}Ñ…É•Ñ}¥±•Ù•±}ÕÍ•É}Í•¹…É¥½}ØÄˆ˜™¡…Ì¡ˆ°‰‘ÕÉ…Ñ¥½¹}Í•½¹‘Ìˆ¤¥Á±…¸¹™¥á•‘}Ñ¥µ”õÑÉÕ”ì(€€€¥˜¡¡…Ì¡ˆ°‰É…¥‘}‰Õ™™Ìˆ¤¥ì(€€€€€¥˜¡ÑåÁ•½˜ˆ¹É…¥‘}‰Õ™™Ì„ôô‰‰½½±•…¸ˆ¥Ñ¡É½ÜÉÉ½È ‹²‚²z—®BpƒªÎ×®2 ƒ®Ê¶RƒªÂK²vÐƒ²rƒ¶j£¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€Á±…¸¹É…¥‘}‰Õ™™Ìõˆ¹É…¥‘}‰Õ™™Ìì(€€€ô(€€€¥˜¡¡…Ì¡ˆ°‰Á½Ý•É}¥¹™ÕÍ¥½¸ˆ¤¥ì(€€€€€¥˜¡ÑåÁ•½˜ˆ¹Á½Ý•É}¥¹™ÕÍ¥½¸„ôô‰‰½½±•…¸ˆ¥Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ®ž#®‚”ƒ²Žó²zƒªÂK²vÐƒ²rƒ¶j£¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€Á±…¸¹Á½Ý•É}¥¹™ÕÍ¥½¸õˆ¹Á½Ý•É}¥¹™ÕÍ¥½¸ì(€€€õ•±Í”¥˜¡Ô¹Í¡•µ„ôôô‰ØÀäá}Ñ…É•Ñ}¥±•Ù•±}ÕÍ•É}Í•¹…É¥½}ØÄˆ˜™ˆ˜˜(€€€€€¡…Ì¡ˆ°‰Ñ…É•ÑÌˆ¤˜™¡…Ì¡ˆ°‰‘ÕÉ…Ñ¥½¹}Í•½¹‘Ìˆ¤˜™¡…Ì¡ˆ°‰É…¥‘}‰Õ™™Ìˆ¤¥ì(€€€€€€¼¼Q¡”½±¹½Éµ…±¥é•ÁÉ½‘ÕÐÍ¡•µ„…±Ý…åÌ¡…•áÑ•É¹…°A$½™˜¸(€€€€€€¼¼…¹½¹¥…°…‰Í•¹”¥Ì¥ÑÌ­¹½Ý¸=‘•™…Õ±Ð°¹½Ð…¸Õ¹­¹½Ý¸¡½¥”¸(€€€€€Á±…¸¹Á½Ý•É}¥¹™ÕÍ¥½¸õ™…±Í”ì(€€€ô(€ô(€¥˜¡Í•±•Ñ•¹¡…Ì ‰Ñ…±•¹ÑÌˆ¤˜™¡…Ì¡Ô¹¡…É…Ñ•È°‰Ñ…±•¹ÑÌˆ¤¥ì(€€€½¹ÍÐŒõÔ¹¡…É…Ñ•Èì(€€€¥˜¡Œ¹±…ÍÌ¬ˆ¼ˆ­Œ¹ÍÁ•Œ„ôõÕÉÉ•¹ÑMÁ•Œ¥Ñ¡É½ÜÉÉ½È ‹¶*ç²Äƒ²öS®Ns®*PƒªÂg²v ƒ²‚®²ã¶fS²v`ƒªâÃ®†w²^C²s®ž0ƒªÂ²‚ã²b°ƒ²"`ƒ²z#²*×®.#®.¸ˆ¤ì(€€€¥˜¡ÑåÁ•½˜Œ¹Ñ…±•¹ÑÌ„ôô‰ÍÑÉ¥¹œˆ¥Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ¶*ç²Äƒ²öS®NsªÂ ƒ²rƒ¶j£¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€Á±…¸¹Ñ…±•¹ÑÌõŒ¹Ñ…±•¹ÑÌì(€ô(€¥˜¡Í•±•Ñ•¹¡…Ì ‰±•Ù•°ˆ¤˜™¡…Ì¡Ô¹Ñ…É•Ð°‰¥±•Ù•°ˆ¤¤(€€€Á±…¸¹¥±•Ù•°õ¥¹Ñ••È¡Ô¹Ñ…É•Ð¹¥±•Ù•°°Ä°ÄÀÀÀ°‹®ª§¶Fp¥±Ù°ˆ¤ì(€¥˜¡Í•±•Ñ•¹¡…Ì ‰Ñ½Ñ…°ˆ¤˜™¡…Ì¡Ô¹Ñ…É•Ð°‰™¥¹…±}Pˆ¤¥ì(€€€½¹ÍÐÐõÔ¹Ñ…É•Ð¹™¥¹…±}Pì(€€€Á±…¸¹™¥¹…±}PõÐôôõ¹Õ±°ý¹Õ±°é¥¹Ñ••È¡Ð°Ä°ÄÀÀÀÀÀ°‹²Ös²ŠPˆ¤ì(€ô(€¥˜¡Í•±•Ñ•¹¡…Ì ‰…Àˆ¤˜™¡…Ì¡Ô°‰µ…á}Í¥¹±•}ÍÑ…Ñ}Á•É•¹Ðˆ¤¤(€€€Á±…¸¹…Àõ¥¹Ñ••È¡Ô¹µ…á}Í¥¹±•}ÍÑ…Ñ}Á•É•¹Ð°ÈÔ°ÄÀÀ°‹ªÂs®Îƒ²*“¶¼ƒ²¶Vpˆ¤ì(€€¼¼½ÁäÁ¡åÍ¥…°¡½¥”¥¹Ñ•¹Ð½¹±ä……¥¹ÍÐÑ¡”ÕÉÉ•¹ÐÙ•É¥™¥•µ•¹Ô¸(€€¼¼9•Ù•È¥µÁ½ÉÐÑ¡”ÁÉ•Ù¥½ÕÌ¥¹ÍÑ…±±•M!°¹Õµ•É¥Œ‰Õ‘•Ð½È‰Õ¥±¸(€½¹ÍÐÉ•ÅÕ¥É•M…µ•	Õ¥±ô ¤ôùì(€€€½¹ÍÐ‰Õ¥±õ™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”ì(€€€¥˜ „½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡‰Õ¥±‘ñðˆˆ¥ñð(€€€€€€¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}Í•…Í½¹}…µ•}‰Õ¥±„ôõ‰Õ¥±‘ñð(€€€€€€ÍÑ…Ñ”¹Í•…Í½¹•…Èü¹Í•…Í½¹}‰Õ¥±„ôõ‰Õ¥±‘ñð(€€€€€€ÍÑ…Ñ”¹Í•…Í½¹•…Èü¹Í½ÕÉ•}Í½Á”„ôô‰YI%%}%9MQ11}XÈÄÉ}M=UI}XÈÄÍ}9%QL‰ñð(€€€€€€Í•±•Ñ•‘M¥µ	Õ¥±‘5¥Íµ…Ñ ¡‰Õ¥±¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²z—®æ
ß²3®ª£¶J#²v ƒ¶b²z°ƒ¶fW²vã®BpƒªÂg²v ƒ².s²š3²v`ƒªâÃ®†w²^C²s®ž0ƒªÂ²‚ã²b°ƒ²"`ƒ²z#²*×®.#®.¸ˆ¤ì(€€€É•ÑÕÉ¸‰Õ¥±ì(€ôì(€½¹ÍÐ•¹…‰±•‘¡½¥”ô¡¥±Ù…±Õ”¤ôùÉÉ…ä¹™É½´ ¡¥¤¹½ÁÑ¥½¹Ì¤¹Í½µ”¡¼ôø(€€€¼¹Ù…±Õ”ôôõMÑÉ¥¹œ¡Ù…±Õ”¤˜˜…¼¹‘¥Í…‰±•˜™¼¹‘…Ñ…Í•Ðü¹¡¥ÍÑ½É¥Œ„ôô‰ÑÉÕ”ˆ¤ì(€½¹ÍÐÍ…µ•¹¡…¹•µ•¹Ñ	Õ¥±ô ¤ôùì(€€€½¹ÍÐ‰Õ¥±õ™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…•ñð(€€€€€ÍÑ…Ñ”¹™±…Í­AÉ•Á…É…Ñ¥½¹	Õ¥±‘É½µQ¡¥ÍA…”ì(€€€É•ÑÕÉ¸€½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡‰Õ¥±‘ñðˆˆ¤˜˜(€€€€€¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}Í•…Í½¹}…µ•}‰Õ¥±ôôõ‰Õ¥±˜˜…Í•±•Ñ•‘M¥µ	Õ¥±‘5¥Íµ…Ñ ¡‰Õ¥±¤ì(€ôì(€¥˜¡Í•±•Ñ•¹¡…Ì ‰ÑÉ¥¹­•ÑÌˆ¤˜™¡…Ì¡Ô°‰ÑÉ¥¹­•ÑÌˆ¤¥ì(€€€É•ÅÕ¥É•M…µ•	Õ¥± ¤ì(€€€¥˜ …ÉÉ…ä¹¥ÍÉÉ…ä¡Ô¹ÑÉ¥¹­•ÑÌ¥ññÔ¹ÑÉ¥¹­•ÑÌ¹±•¹Ñ „ôôÈ¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ²z—².ƒªÖ°€ËªÂs®–ðƒ¶fW²vã¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ¤ì(€€€½¹ÍÐ¥‘ÌõÔ¹ÑÉ¥¹­•ÑÌ¹µ…À¡É½Üôù¥¹Ñ••È¡É½Üü¹¥Ñ•µ}¥°Ä°äääääääää°‹²z—².ƒªÖ°%ˆ¤¤ì(€€€¥˜¡¥‘ÍlÁtôôõ¥‘ÍlÅuññ¥‘Ì¹Í½µ” ¡¥±¤¤ôø…Í•…Í½¹¡½¥” ‰ÑÉ¥¹­•Ðˆ±¥¥ñð(€€€€€€€…•¹…‰±•‘¡½¥” ‰ÑÉ¥¹­•Ðˆ¬¡¤¬Ä¤±¥¤¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ²z—².ƒªÖ³®–ðƒ¶b²z°ƒ²‚®²ã¶fS²^C²pƒ²ƒ¶w¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ²rƒ²ž¶V§®.#®.¸ˆ¤ì(€€€€¼¼ÕÉÉ•¹ÐÁÉ½‘ÕÐ¥¹ÁÕÐ½Ý¹ÌÑ¡”Á…¥È°¹½Ð¡¥ÍÑ½É¥…°ÑÉ¥¹­•Ð¥±Ù°½½ÁÑ¥½¹Ì¸(€€€Á±…¸¹ÑÉ¥¹­•ÑÌõ¥‘Ìì(€ô(€€¼¼AÉ•Á…É”Ñ¡”½µÁ±•Ñ”É•Á±…•µ•¹ÐÉ½ÕÁÌ‰•™½É”Ñ½Õ¡¥¹œ•¥Ñ¡•È=4(€€¼¼½Ý¹•È¸µÁÑäÉ•½É‘•É½ÕÁÌ•áÁ±¥¥Ñ±ä±•…Èìµ¥ÍÍ¥¹œÉ½ÕÁÌ‘¼¹½Ð¸(€™½È¡½¹ÍÐmÉ½ÕÀ±­•ä±¡½ÍÐ±±¥µ¥Ñt½˜l(€€€l‰ÍÁ•¥…°ˆ°‰ÍÁ•¥…±}¥Ñ•µÌˆ°‰ÍÁ•¥…°µÉ½ÝÌˆ°át±l‰É…™Ðˆ°‰•µ‰•±±¥Í¡µ•¹ÑÌˆ°‰É…™Ñ•µÉ½ÝÌˆ°Éut¥ì(€€€¥˜ …Í•±•Ñ•¹¡…Ì¡É½ÕÀ¥ñð…¡…Ì¡Ô±­•ä¤¥½¹Ñ¥¹Õ”ì(€€€½¹ÍÐ•¹ÑÉ¥•ÌõÕm­•åtì(€€€½¹ÍÐ½¹ÑÉ½±ÌõÉÉ…ä¹™É½´ ¡¡½ÍÐ¤¹ÅÕ•ÉåM•±•Ñ½É±° ˆ¹•…ÈµÉ½Üˆ¤¤ì(€€€¥˜ …ÉÉ…ä¹¥ÍÉÉ…ä¡•¹ÑÉ¥•Ì¥ññ•¹ÑÉ¥•Ì¹±•¹Ñ ù5…Ñ ¹µ¥¸¡±¥µ¥Ð±½¹ÑÉ½±Ì¹±•¹Ñ ¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ²z—®æƒ²"`ƒ®bC®*Pƒ²z®‚”ƒªÖ³²†ÃªÂ ƒ²rƒ¶j£¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€½¹ÍÐ‰Õ¥±õ•¹ÑÉ¥•Ì¹±•¹Ñ ýÉ•ÅÕ¥É•M…µ•	Õ¥± ¤é¹Õ±°ì(€€€½¹ÍÐÑ…É•ÐõÁ±…¸¹¥±•Ù•°üý9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤ì(€€€½¹ÍÐ¥ÍÉ…™ÐõÉ½ÕÀôôô‰É…™Ðˆì(€€€½¹ÍÐ…±±½Ý•‘=ÁÑ¥½¹Ìõ¥ÍÉ…™Ðýl‰É…™Ñ•‘}ÍÑ…ÑÌˆ°‰•µ‰•±±¥Í¡µ•¹Ðˆ°‰‰½¹ÕÍ}¥‰tè(€€€€€l‰‰½¹ÕÍ}¥ˆ°‰É•‘¥É•Ñ•‘}‰…Í•}ÍÑ…ÑÌ‰tì(€€€½¹ÍÐµ•Ñ…‘…Ñ„õ¥ÍÉ…™ÐýÉ…™Ñ5•Ñ…‘…Ñ„ ¤é¹Õ±°ì(€€€½¹ÍÐµ…ÑÉ¥àõ¥ÍÉ…™ÐýÉ…™Ñ¡½¥•5…ÑÉ¥à ¤é¹Õ±°ì(€€€½¹ÍÐ¥‘Ìõ¹•ÜM•Ð ¤ì(€€€Á±…¹mÉ½ÕÁtõ•¹ÑÉ¥•Ì¹µ…À ¡•¹ÑÉä±¤¤ôùì(€€€€€½¹ÍÐ¥õ¥¹Ñ••È¡•¹ÑÉäü¹¥Ñ•µ}¥°Ä°äääääääää°‹²z—®æ%ˆ¤ì(€€€€€½¹ÍÐÍ±½Ðõ•¹ÑÉä¹Í±½Ðì(€€€€€¥˜¡ÑåÁ•½˜Í±½Ð„ôô‰ÍÑÉ¥¹œ‰ñð…=‰©•Ð¹¡…Í=Ý¸¡Í±½Ñ9…µ•Ì±Í±½Ð¤¤(€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ²z—®æƒ®Ú²rªÂ ƒ²rƒ¶j£¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€½¹ÍÐ±•Ù•°õ¡…Ì¡•¹ÑÉä°‰¥±•Ù•°ˆ¤˜™•¹ÑÉä¹¥±•Ù•°„ôõ¹Õ±°ü(€€€€€€€¥¹Ñ••È¡•¹ÑÉä¹¥±•Ù•°°Ä°ÄÀÀÀ°‹²z—®æ¥±Ù°ˆ¤é¹Õ±°ì(€€€€€½¹ÍÐÉ…Üõ•¹ÑÉä¹½ÁÑ¥½¹Ìüýíôì(€€€€€¥˜¡ÑåÁ•½˜É…Ü„ôô‰½‰©•Ð‰ññÉÉ…ä¹¥ÍÉÉ…ä¡É…Ü¥ñð(€€€€€€€€=‰©•Ð¹•¹ÑÉ¥•Ì¡É…Ü¤¹Í½µ” ¡m¬±Ùt¤ôø……±±½Ý•‘=ÁÑ¥½¹Ì¹¥¹±Õ‘•Ì¡¬¥ñð(€€€€€€€€€€€ÑåÁ•½˜Ø„ôô‰ÍÑÉ¥¹œ‰ññØ¹±•¹Ñ øÄÀÈÐ¤¤(€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z”ƒ²z—®æ²v`ƒ²b×²c²vƒ²‚W¶fW¶z ƒ®Î×²nC¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ¤ì(€€€€€½¹ÍÐ½ÁÑ¥½¹Ìõì¸¸¹É…Ýôì(€€€€€¥˜¡¥ÍÉ…™Ð¥ì(€€€€€€€½¹ÍÐÍÑ…ÑÌõ½ÁÑ¥½¹Ì¹É…™Ñ•‘}ÍÑ…ÑÌü¹ÍÁ±¥Ð ˆ¼ˆ¥ññmtì(€€€€€€€½¹ÍÐÑ½­•¸õ½ÁÑ¥½¹Ì¹•µ‰•±±¥Í¡µ•¹Ññð‰¥¹¡•É•¹Ñ}É…™Ñ|ˆ­¥ì(€€€€€€€½¹ÍÐµ•Ñ„õµ•Ñ…‘…Ñ…mÑ½­•¹tì(€€€€€€€¥˜¡ÍÑ…ÑÌ¹±•¹Ñ „ôôÉññÍÑ…ÑÍlÁtôôõÍÑ…ÑÍlÅuñð(€€€€€€€€€€ÍÑ…ÑÌ¹Í½µ”¡Øôø…=‰©•Ð¹Ù…±Õ•Ì¡É…™ÑMÑ…ÑÌ¤¹µ…À¡MÑÉ¥¹œ¤¹¥¹±Õ‘•Ì¡Ø¤¥ñð(€€€€€€€€€€€…µ•Ñ…ñð…µ…ÑÉ¥à¹•Ð¡Í±½Ð¤ü¹Í½µ” ¡m­•åt¤ôù­•äôôõÑ½­•¸¥ñð(€€€€€€€€€€€…¡½Í•¹É…™Ð¡Í±½Ð±¥±Ñ½­•¸±µ•Ñ…‘…Ñ„¤¤(€€€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ²‚s²zG²z—®æ
ß²z—².w
ß²*“¶¿²vƒ¶b²z°ƒ²‚®²ã¶fS²^C²pƒ²ƒ¶w¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ¤ì(€€€€€€€¥˜¡±•Ù•°ôôõ¹Õ±°˜˜…ÕÉÉ•¹ÑÉ…™Ñ•‘•™…Õ±Ñ%±•Ù•° ¤¤(€€€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ²‚s²zG²z—®æƒ®‚#®Ê£²vƒ¶fW²vã¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒ²ž²‚Dƒ²ž²‚W¶Vc²ã²jP¸ˆ¤ì(€€€€€õ•±Í•ì(€€€€€€€½¹ÍÐ¥Ñ•´õÍÑ…Ñ”¹Í•…Í½¹•…È¹¡½¥•Ìü¹ÍÁ•¥…±}•™™•Ñ}•…É}…¹‘¥‘…Ñ”ü¹™¥¹¡àôùà¹¥Ñ•µ}¥ôôõ¥¤ì(€€€€€€€½¹ÍÐÍ•±•Ðõ½¹ÑÉ½±Ím¥t¹ÅÕ•ÉåM•±•Ñ½È m‘…Ñ„µ™¥•±ô‰¥Ñ•µ}¥‰tœ¤ì(€€€€€€€¥˜¡¥‘Ì¹¡…Ì¡¥¥ñð…¥Ñ•µñð…Í•…Í½¹¡½¥” ‰ÍÁ•¥…±}•™™•Ñ}•…É}…¹‘¥‘…Ñ”ˆ±¥¥ñð(€€€€€€€€€€€…ÍÁ•¥…±±±½Ý•‘M±½ÑÌ¡¥Ñ•´±ÕÉÉ•¹ÑMÁ•Œ¤¹¥¹±Õ‘•Ì¡Í±½Ð¥ñð(€€€€€€€€€€€…ÉÉ…ä¹™É½´¡Í•±•Ð¹½ÁÑ¥½¹Ì¤¹Í½µ”¡¼ôù¼¹Ù…±Õ”ôôõMÑÉ¥¹œ¡¥¤˜™¼¹‘…Ñ…Í•Ðü¹¡¥ÍÑ½É¥Œ„ôô‰ÑÉÕ”ˆ¤¤(€€€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ¶*ç²"c¶j£ªÎðƒ²z—®æ
ß®Ú²r®–ðƒ¶b²z°ƒ²‚®²ã¶fS²^C²pƒ²ƒ¶w¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ¤ì(€€€€€€€¥‘Ì¹…‘¡¥¤ì(€€€€€ô(€€€€€€¼¼¡¥ÍÑ½É¥…°¡¥‘‘•¸½ÁÑ¥½¸¥Ì½Ý¹•‰ä¥ÑÌÍ•…±•½É¥¥¹…°¥Ñ•´(€€€€€€¼¼…¹±•Ù•°°¹½Ð‰äÑ½‘…äÌ…Ñ¥Ù”½(½<¥¹ÍÑ…±±…Ñ¥½¸¸(€€€€€½¹ÍÐÍ½ÕÉ•1•Ù•°õ•¹ÑÉä¹½ÁÑ¥½¹}Í½ÕÉ•}±•Ù•°üü¡±•Ù•°üýÔ¹Ñ…É•Ðü¹¥±•Ù•°¤ì(€€€€€½¹ÍÐÍ½ÕÉ•	Õ¥±õ•¹ÑÉä¹½ÁÑ¥½¹}Í½ÕÉ•}‰Õ¥±üý‰Õ¥±ì(€€€€€¥˜¡½ÁÑ¥½¹Ì¹‰½¹ÕÍ}¥‘ññ½ÁÑ¥½¹Ì¹É•‘¥É•Ñ•‘}‰…Í•}ÍÑ…ÑÌ¥ì(€€€€€€€½¹ÍÐ•™™•Ñ¥Ù”õ±•Ù•°üü¡¥ÍÉ…™ÐýÕÉÉ•¹ÑÉ…™Ñ•‘•™…Õ±Ñ%±•Ù•° ¤éÑ…É•Ð¤ì(€€€€€€€¥˜¡¥¹ÁÕÑÌ¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÐ„ôõÑÉÕ•ñð(€€€€€€€€€€€„½ym„µ˜À´åuìØÑô¼¹Ñ•ÍÐ¡¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔÙñðˆˆ¥ñð(€€€€€€€€€€Í½ÕÉ•	Õ¥±„ôõ‰Õ¥±‘ñð(€€€€€€€€€€€¡½ÁÑ¥½¹Ì¹‰½¹ÕÍ}¥˜˜ …9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡9Õµ‰•È¡Í½ÕÉ•1•Ù•°¤¥ñð(€€€€€€€€€€€€9Õµ‰•È¡Í½ÕÉ•1•Ù•°¤„ôõ•™™•Ñ¥Ù”¤¤¤(€€€€€€€€€Ñ¡É½ÜÉÉ½È ‹²vÓ²‚ƒ²z—®æƒ²b×²c²v`ƒ².s²š3
ß®‚#®Ê ƒªÞóªÆÃªÂ ƒ¶b²z°ƒ²z®‚—ªÎðƒ²vó²æc¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€ô(€€€€€É•ÑÕÉ¸íÍ±½Ð±¥Ñ•µ}¥é¥°¸¸¸¡±•Ù•°ôôõ¹Õ±°ýíôéí¥±•Ù•°é±•Ù•±ô¤±½ÁÑ¥½¹Ì°(€€€€€€€½ÁÑ¥½¹}Í½ÕÉ•}‰Õ¥±éÍ½ÕÉ•	Õ¥±±½ÁÑ¥½¹}Í½ÕÉ•}±•Ù•°éMÑÉ¥¹œ¡Í½ÕÉ•1•Ù•°üüˆˆ¥ôì(€€€ô¤ì(€ô(€¥˜¡¡…Ì¡Á±…¸°‰ÍÁ•¥…°ˆ¥ññ¡…Ì¡Á±…¸°‰É…™Ðˆ¥ññ¡…Ì¡Á±…¸°‰ÑÉ¥¹­•ÑÌˆ¤¥ì(€€€½¹ÍÐÍ±½ÑÌõÍ•±•Ñ•‘A¡åÍ¥…±M±½ÑI½ÝÌ ¤¹™¥±Ñ•È¡É½ÜôùÉ½Ü¹É…™Ðü…¡…Ì¡Á±…¸°‰É…™Ðˆ¤è…¡…Ì¡Á±…¸°‰ÍÁ•¥…°ˆ¤¤¹µ…À¡É½ÜôùÉ½Ü¹Í±½Ð¤ì(€€€Í±½ÑÌ¹ÁÕÍ  ¸¸¸¡Á±…¸¹ÍÁ•¥…±ññmt¤¹µ…À¡É½ÜôùÉ½Ü¹Í±½Ð¤°¸¸¸¡Á±…¸¹É…™Ñññmt¤¹µ…À¡É½ÜôùÉ½Ü¹Í±½Ð¤¤ì(€€€¥˜¡¹•ÜM•Ð¡Í±½ÑÌ¤¹Í¥é”„ôõÍ±½ÑÌ¹±•¹Ñ ¤(€€€€€Ñ¡É½ÜÉÉ½È ‹¶b²z°ƒ²ƒ¶wªÎðƒ²‚²z”ƒ²z—®æ²v`ƒ²z—²Â¤ƒ®Ú²rªÂ ƒ²’G®Î×®B§®.#®.¸ƒ¶VÓ®.äƒ²z—®æƒªÞã®Žç²vƒ¶V£ªî`ƒ²ƒ¶w¶VcªÆÃ®
`ƒªâÃ²†Ðƒ²z—®æ®–ðƒ¶VÓ²‚s¶Vc²ã²jP¸ˆ¤ì(€€€½¹ÍÐÍ¹…ÁÍ¡½Ðõ•ÅÕ¥Áµ•¹Ñ1¥µ¥ÑM•±•Ñ¥½¸ ¤ì(€€€½¹ÍÐÁÉ½©•Ñ•õÁÉ½©•Ñ•‘ÅÕ¥Áµ•¹Ñ1¥µ¥ÑÌ¡Í¹…ÁÍ¡½Ð±ì(€€€€€ÍÁ•¥…±%‘Ìé¡…Ì¡Á±…¸°‰ÍÁ•¥…°ˆ¤ýÁ±…¸¹ÍÁ•¥…°¹µ…À¡É½ÜôùMÑÉ¥¹œ¡É½Ü¹¥Ñ•µ}¥¤¤éÍ¹…ÁÍ¡½Ð¹ÍÁ•¥…±%‘Ì°(€€€€€É…™ÑQ½­•¹Ìé¡…Ì¡Á±…¸°‰É…™Ðˆ¤ýÁ±…¸¹É…™Ð¹µ…À¡É½ÜôùÉ½Ü¹½ÁÑ¥½¹Ì¹•µ‰•±±¥Í¡µ•¹Ññð‰¥¹¡•É•¹Ñ}É…™Ñ|ˆ­É½Ü¹¥Ñ•µ}¥¤éÍ¹…ÁÍ¡½Ð¹É…™ÑQ½­•¹Ì°(€€€€€ÑÉ¥¹­•Ñ%‘Ìé¡…Ì¡Á±…¸°‰ÑÉ¥¹­•ÑÌˆ¤ýÁ±…¸¹ÑÉ¥¹­•ÑÌ¹µ…À¡MÑÉ¥¹œ¤éÍ¹…ÁÍ¡½Ð¹ÑÉ¥¹­•Ñ%‘Íô¤ì(€€€¥˜¡ÁÉ½©•Ñ•¹‰±½­•¥Ñ¡É½ÜÉÉ½È¡ÁÉ½©•Ñ•¹É•…Í½¸¤ì(€ô(€¥˜¡Í•±•Ñ•¹¡…Ì ‰•µÌˆ¤¥ì(€€€€¼¼Q¡¥Ì½ÁÑ¥½¹…°É•…µ½¹±äA$ÁÉ½©•Ñ¥½¸¥Ì™É½´Ñ¡”Í…Ù•Ù•É¥™¥•(€€€€¼¼Á¡åÍ¥…°±…å½ÕÐ¸5¥ÍÍ¥¹œ•Ù¥‘•¹”µÕÍÐ¹½Ð‰•½µ”€ÐÍ½­•ÑÌ½¹¼•´¸(€€€½¹ÍÐÙ…É¥…¹Ðõ¥¹ÁÕÑÌ¹Ù•É¥™¥•‘}ÕÍ•É}Ù…É¥…¹Ðì(€€€½¹ÍÐ½Áäõíôì(€€€¥˜¡¡…Ì¡Ù…É¥…¹Ð°‰Í½­•Ñ}Ñ½Ñ…°ˆ¤¤(€€€€€½Áä¹Í½­•Ñ}Ñ½Ñ…°õ¥¹Ñ••È¡Ù…É¥…¹Ð¹Í½­•Ñ}Ñ½Ñ…°°Ð°ØÐ°‹²‚²ÊÐƒ²3²òLƒ²"`ˆ¤ì(€€€¥˜¡¡…Ì¡Ù…É¥…¹Ð°‰ÍÁ•¥…±}•µ}¥ˆ¤¥ì(€€€€€½¹ÍÐ¥õÙ…É¥…¹Ð¹ÍÁ•¥…±}•µ}¥ì(€€€€€½Áä¹ÍÁ•¥…±}•µ}¥õ¥ôôõ¹Õ±°ý¹Õ±°é¥¹Ñ••È¡¥°Ä°äääääääää°‹¶*ç²"c®ÎÓ²t%ˆ¤ì(€€€€€¥˜¡¥„ôõ¹Õ±°¥ì(€€€€€€€¥˜ …Í…µ•¹¡…¹•µ•¹Ñ	Õ¥± ¥ñð…ÍÁ•¥…±•µ%¹Ñ•¹ÑÙ…¥±…‰±”¡¥¤¤(€€€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ¶*ç²"c®ÎÓ²w²vƒ¶b²z°ƒ².s²š3²^C²pƒ²ƒ¶w¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ²rƒ²ž¶V§®.#®.¸ˆ¤ì(€€€€€ô(€€€ô(€€€¥˜¡=‰©•Ð¹­•åÌ¡½Áä¤¹±•¹Ñ ¥ì(€€€€€½¹ÍÐÍ½­•ÑÌõ¡…Ì¡½Áä°‰Í½­•Ñ}Ñ½Ñ…°ˆ¤ý½Áä¹Í½­•Ñ}Ñ½Ñ…°è(€€€€€€€¥¹Ñ••È¡9Õµ‰•È¡™¥•± ‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ¤¤°Ð°ØÐ°‹¶b²z°ƒ²‚²ÊÐƒ²3²òLƒ²"`ˆ¤ì(€€€€€½¹ÍÐÍÁ•¥…°õ¡…Ì¡½Áä°‰ÍÁ•¥…±}•µ}¥ˆ¤ý½Áä¹ÍÁ•¥…±}•µ}¥è(€€€€€€€™¥•± ‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ¤ì(€€€€€¥˜¡ÍÁ•¥…°˜™Í½­•ÑÌðÔ¤(€€€€€€€Ñ¡É½ÜÉÉ½È ‹¶*ç²"c®ÎÓ²tƒ²
³²j¤ƒ².pƒ²‚²ÊÐƒ²3²òO²v €×ªÂpƒ²vÓ²²vÓ²ZÓ²Vðƒ¶V§®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ²rƒ²ž¶V§®.#®.¸ˆ¤ì(€€€€€Á±…¸¹•µÌõ½Áäì(€€€ô(€ô(€¥˜¡Í•±•Ñ•¹¡…Ì ‰™±…Í¬ˆ¤˜™¡…Ì¡¥¹ÁÕÑÌ¹Ù•É¥™¥•‘}ÕÍ•É}Ù…É¥…¹Ð°‰™±…Í­}¥Ñ•µ}¥ˆ¤¥ì(€€€½¹ÍÐ¥õ¥¹ÁÕÑÌ¹Ù•É¥™¥•‘}ÕÍ•É}Ù…É¥…¹Ð¹™±…Í­}¥Ñ•µ}¥ì(€€€€¼¼5¥ÍÍ¥¹œ½¹Õ±°¡¥ÍÑ½É¥…°¥Ì¹½Ð…¸¥¹ÍÑÉÕÑ¥½¸Ñ¼‘¥Í…‰±”™±…Í¬¸(€€€€¼¼Q¡”Í•…±•…ÁÁ±¥•Á¡åÍ¥…°%‘½•Ì¹½Ð•¹½‘”Ñ¡”½±…ÕÑ½µ…Ñ¥Œµ½‘”¸(€€€¥˜¡¥„ôõ¹Õ±°¥ì(€€€€€¥¹Ñ••È¡¥°Ä°äääääääää°‹²b²Vô%ˆ¤ì(€€€€€¥˜ …Í…µ•¹¡…¹•µ•¹Ñ	Õ¥± ¥ñð…™±…Í­%¹Ñ•¹Ñ¡½¥•Ì¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¤¹¡½¥•Ì¹¡…Ì¡¥¥ñð(€€€€€€€€€…•¹…‰±•‘¡½¥” ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ±¥¤¤(€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ²b²V÷²vƒ¶b²z°ƒ².s²š3²^C²pƒ²ƒ¶w¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ²rƒ²ž¶V§®.#®.¸ˆ¤ì(€€€€€Á±…¸¹™±…Í¬õMÑÉ¥¹œ¡¥¤ì(€€€ô(€ô(€¥˜¡Í•±•Ñ•¹¡…Ì ‰½¥°ˆ¤˜™¡…Ì¡Ô°‰½¥±}¡…¹‘Ìˆ¤¥ì(€€€½¹ÍÐ¡…¹‘ÌõÔ¹½¥±}¡…¹‘Ìì(€€€¥˜ …ÉÉ…ä¹¥ÍÉÉ…ä¡¡…¹‘Ì¥ññ¡…¹‘Ì¹±•¹Ñ øÉñð(€€€€€€¹•ÜM•Ð¡¡…¹‘Ì¤¹Í¥é”„ôõ¡…¹‘Ì¹±•¹Ñ¡ñð(€€€€€€¡…¹‘Ì¹Í½µ”¡ ôø…l‰µ…¥¹}¡…¹ˆ°‰½™™}¡…¹‰t¹¥¹±Õ‘•Ì¡ ¤¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ®²ÓªâÀƒªâÃ®šƒ²‚²j¤ƒ²C²vÐƒ²rƒ¶j£¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€¥˜ …¡…¹‘Ì¹±•¹Ñ ¥Á±…¸¹½¥°õíôì(€€€•±Í”ì(€€€€€½¹ÍÐ™½É´õÍÑ…Ñ”¹Í•…Í½¹•…Èü¹Ý•…Á½¹}™½ÉµÌü¹mÕÉÉ•¹ÑMÁ•tì(€€€€€½¹ÍÐ¥‘Ìõ¥¹ÁÕÑÌ¹Ù•É¥™¥•‘}½¥±}¥Ñ•µ}¥‘Í}‰å}¡…¹ì(€€€€€¥˜ …Í…µ•¹¡…¹•µ•¹Ñ	Õ¥± ¥ñð…™½Éµñð(€€€€€€€€ÍÑ…Ñ”¹Í•…Í½¹•…Èü¹Í•…Í½¹}‰Õ¥±„ôõ¥¹ÁÕÑÌ¹¥¹ÍÑ…±±•‘}Í•…Í½¹}…µ•}‰Õ¥±‘ñð(€€€€€€€€€…¡…¹‘Ì¹¥¹±Õ‘•Ì ‰µ…¥¹}¡…¹ˆ¥ññ¡…¹‘Ì¹¥¹±Õ‘•Ì ‰½™™}¡…¹ˆ¤„ôõ½¥±9••‘Í=™™¡…¹ ¤¤(€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®BpƒªâÃ®š²v`ƒ².s²š0ƒ®bC®*Pƒ²‚²j¤ƒ®²ÓªâÃªÂ ƒ¶b²z°ƒ²ƒ¶wªÎðƒ²vó²æc¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€¥˜ …¥‘ÍññÑåÁ•½˜¥‘Ì„ôô‰½‰©•Ð‰ññÉÉ…ä¹¥ÍÉÉ…ä¡¥‘Ì¥ñð(€€€€€€€€=‰©•Ð¹­•åÌ¡¥‘Ì¤¹±•¹Ñ „ôõ¡…¹‘Ì¹±•¹Ñ¡ññ¡…¹‘Ì¹Í½µ”¡ ôø…¡…Ì¡¥‘Ì± ¤¤¤(€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®BpƒªâÃ®š²v`ƒ²‚W¶fW¶Vpƒ¶J#®ª¤%®–ðƒ¶fW²vã¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ²rƒ²ž¶V§®.#®.¸ˆ¤ì(€€€€€½¹ÍÐ½Áäõíôì(€€€€€™½È¡½¹ÍÐ ½˜¡…¹‘Ì¥ì(€€€€€€€½¹ÍÐ¥õ¥¹Ñ••È¡¥‘Ím¡t°Ä°äääääääää°‹ªâÃ®š%ˆ¤ì(€€€€€€€¥˜ …½¥±%¹Ñ•¹ÑM½ÕÉ•I½Ü¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ± ôôô‰µ…¥¹}¡…¹ˆü‰µ…¥¸ˆè‰½™˜ˆ±MÑÉ¥¹œ¡¥¤¤¤(€€€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®BpƒªâÃ®š²vƒ¶b²z°ƒ².s²š3²^C²pƒ²ƒ¶w¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ²rƒ²ž¶V§®.#®.¸ˆ¤ì(€€€€€€€½Áåm¡tõ¥ì(€€€€€ô(€€€€€Á±…¸¹½¥°õ½Áäì(€€€ô(€ô(€€¼¼Q¡”Í…Ù•Á¡åÍ¥…°µ…À¥ÌÉ•Á±…•µ•¹Ð¥¹Ñ•¹Ð™½ÈÑ¡…ÐÉ½ÕÀ½¹±ä¸(€€¼¼µ¥ÍÍ¥¹œµ…À¥Ì¹½Ð„É•½É‘•€‰¹½¹”ˆ¸ÕÉÉ•¹Ð…Ñ…±½Õ”ÁÉ½½˜¥Ì(€€¼¼¡•­•¥¹‘•Á•¹‘•¹Ñ±äì„¡¥ÍÑ½É¥…°•á…ÐµÍ½Á”É••¥ÁÐÉ…¹ÑÌ¹½Ñ¡¥¹œ¸(€½¹ÍÐ•¹¡…¹ÑM±½ÑÌõÍ•±•Ñ¥Ù•¹¡…¹ÑM±½Ñ½¹ÑÉ½±Ì ¤±ÉÕ¹•M±½ÑÌõÍ•±•Ñ¥Ù•IÕ¹•M±½Ñ½¹ÑÉ½±Ì ¤ì(€½¹ÍÐÕÉÉ•¹Ñ	Õ¥±õ™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…•ñð(€€€ÍÑ…Ñ”¹™±…Í­AÉ•Á…É…Ñ¥½¹	Õ¥±‘É½µQ¡¥ÍA…”ì(€½¹ÍÐÍ½Á”õÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹…Ñ…±½M½Á”ì(€½¹ÍÐ•á…Ñ=ÁÑ¥½¹Ìõ	½½±•…¸¡Í…µ•¹¡…¹•µ•¹Ñ	Õ¥± ¤˜™Í½Á”ü¹‰Õ¥±ôôõÕÉÉ•¹Ñ	Õ¥±˜˜(€€€Í½Á”ü¹±•Ù•°ôôõ9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤˜˜(€€€€½ym„µ˜À´åuìØÑô¼¹Ñ•ÍÐ¡Í½Á”ü¹Í¡…ñðˆˆ¤˜˜(€€€Í½Á”¹Í¡„ôôõÍÑ…Ñ”¹Í•…Í½¹•…Èü¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ˜˜(€€€Ù•É¥™¥•‘%¹ÍÑ…±±•‘•…ÉM½Á•5…Ñ¡•ÍIÕ¸¡ÕÉÉ•¹Ñ	Õ¥±±9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤¤¤ì(€½¹ÍÐ™½É´õÍÑ…Ñ”¹Í•…Í½¹•…Èü¹Í•…Í½¹}‰Õ¥±ôôõÕÉÉ•¹Ñ	Õ¥±ü(€€€ÍÑ…Ñ”¹Í•…Í½¹•…Èü¹Ý•…Á½¹}™½ÉµÌü¹mÕÉÉ•¹ÑMÁ•té¹Õ±°ì(€½¹ÍÐÍ½ÕÉ”õÍÑ…Ñ”¹½¥±…Ñ…±½œü¹•¹¡…¹Ñ}ÁÉ•Á…É…Ñ¥½¹}Í½ÕÉ”ì(€½¹ÍÐÍ½ÕÉ•=ÁÑ¥½¹Ìõ	½½±•…¸¡Í…µ•¹¡…¹•µ•¹Ñ	Õ¥± ¤˜™ÍÑ…Ñ”¹½µµ½¹¹¡…¹ÑAÉ•Á…É…Ñ¥½¹M¡½Ý¸˜˜(€€€ÍÑ…Ñ”¹½¥±…Ñ…±½œü¹Í¡•µ„ôôô‰ØÄÄÍ}Ù•É¥™¥•‘}¥¹ÍÑ…±±•‘}½¥±}±½…‘½ÕÑÍ}ØÄˆ˜˜(€€€ÍÑ…Ñ”¹½¥±…Ñ…±½œ¹…µ•}‰Õ¥±ôôõÕÉÉ•¹Ñ	Õ¥±˜™Í½ÕÉ”ü¹…µ•}‰Õ¥±ôôõÕÉÉ•¹Ñ	Õ¥±˜˜(€€€Í½ÕÉ”¹ÍÑ…ÑÕÌôôô‰M=UI}%9Q%%}AIAIQ%=9}=91dˆ˜™Í½ÕÉ”¹ÉÕ¹Ñ¥µ•}Í•±•Ñ…‰±”ôôõ™…±Í”¤ì(€½¹ÍÐÉ•…‘5…Àô¡É…Ü±Í±½ÑÌ±±…‰•°¤ôùì(€€€¥˜ …É…ÝññÑåÁ•½˜É…Ü„ôô‰½‰©•Ð‰ññÉÉ…ä¹¥ÍÉÉ…ä¡É…Ü¥ñð(€€€€€€=‰©•Ð¹­•åÌ¡É…Ü¤¹Í½µ”¡¬ôø…Í±½ÑÌ¹Í½µ” ¡mÍ±½Ñt¤ôùÍ±½Ðôôõ¬¤¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bp€ˆ­±…‰•°¬ˆƒ®Ú²rªÂ ƒ²rƒ¶j£¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€É•ÑÕÉ¸=‰©•Ð¹™É½µ¹ÑÉ¥•Ì¡=‰©•Ð¹•¹ÑÉ¥•Ì¡É…Ü¤¹µ…À ¡mÍ±½Ð±¥‘t¤ôø(€€€€€mÍ±½Ð±¥¹Ñ••È¡¥°Ä°äääääääää±±…‰•°¬ˆ%ˆ¥t¤¤ì(€ôì(€¥˜¡Í•±•Ñ•¹¡…Ì ‰•¹¡…¹ÑÌˆ¤˜™¡…Ì¡Ô°‰Í•±•Ñ•‘}Í•…Í½¹}•¹¡…¹ÑÌˆ¤¥ì(€€€½¹ÍÐ½ÁäõÉ•…‘5…À¡Ô¹Í•±•Ñ•‘}Í•…Í½¹}•¹¡…¹ÑÌ±•¹¡…¹ÑM±½ÑÌ°‹²bªÖ°ƒ®ž#®Ú ˆ¤ì(€€€™½È¡½¹ÍÐmÍ±½Ð±¥‘t½˜=‰©•Ð¹•¹ÑÉ¥•Ì¡½Áä¤¥ì(€€€€€½¹ÍÐ¹½‘”ô¡•¹¡…¹ÑM±½ÑÌ¹™¥¹ ¡m­•åt¤ôù­•äôôõÍ±½Ð¥lÅt¤ì(€€€€€½¹ÍÐÉ¥¹œõÍ±½Ð¹ÍÑ…ÉÑÍ]¥Ñ  ‰™¥¹•Èˆ¤±Ù…±Õ”õÉ¥¹œýMÑÉ¥¹œ¡¥¤éÍ±½Ð¬ˆèˆ­¥ì(€€€€€½¹ÍÐ½ÁÐõÉÉ…ä¹™É½´¡¹½‘”¹½ÁÑ¥½¹Ì¤¹™¥¹¡¼ôù¼¹Ù…±Õ”ôôõÙ…±Õ”˜˜…¼¹‘¥Í…‰±•˜™¼¹‘…Ñ…Í•Ðü¹¡¥ÍÑ½É¥Œ„ôô‰ÑÉÕ”ˆ¤ì(€€€€€½¹ÍÐ¥¹ÍÑ…±±•õ•á…Ñ=ÁÑ¥½¹Ì˜˜¡É¥¹œýÍÑ…Ñ”¹¥¹ÍÑ…±±•‘Á%‘Ìü¹¡…Ì¡¥¤éÍÑ…Ñ”¹¥¹ÍÑ…±±•‘=Ñ¡•ÉÁ¡½¥•Ìü¹¡…Ì¡Ù…±Õ”¤¤ì(€€€€€½¹ÍÐÁÉ•Á…É…Ñ¥½¸õÍ½ÕÉ•=ÁÑ¥½¹Ì˜™½ÁÐü¹‘…Ñ…Í•Ðü¹ÁÉ•Á…É…Ñ¥½¸ôôô‰ÑÉÕ”ˆì(€€€€€¥˜ …½ÁÑñð …¥¹ÍÑ…±±•˜˜…ÁÉ•Á…É…Ñ¥½¸¥ñð(€€€€€€€€€¡Í±½Ðôôô‰½™™}¡…¹ˆ˜˜…l‰‘Õ…±}½¹•}¡…¹ˆ°‰‘Õ…±}ÑÝ½}¡…¹‰t¹¥¹±Õ‘•Ì¡™½É´¤¥ñð(€€€€€€€€€¡Í±½Ðôôô‰µ…¥¹}¡…¹ˆ˜˜…™½É´¤¤(€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ²bªÖ°ƒ®ž#®Ú®–ðƒ¶b²z°ƒ².s²š3
ß²z—®æƒ®Ú²r²^C²pƒ²ƒ¶w¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ²rƒ²ž¶V§®.#®.¸ˆ¤ì(€€€ô(€€€Á±…¸¹•¹¡…¹ÑÌõ½Áäì(€ô(€¥˜¡Í•±•Ñ•¹¡…Ì ‰ÉÕ¹•Ìˆ¤˜™¡…Ì¡Ô°‰ÉÕ¹•™½É•}‰å}¡…¹ˆ¤¥ì(€€€½¹ÍÐ½ÁäõÉ•…‘5…À¡Ô¹ÉÕ¹•™½É•}‰å}¡…¹±ÉÕ¹•M±½ÑÌ°‹®Ž³®Êó®š³ªâÀˆ¤ì(€€€™½È¡½¹ÍÐm¡…¹±¥‘t½˜=‰©•Ð¹•¹ÑÉ¥•Ì¡½Áä¤¥ì(€€€€€½¹ÍÐ¹½‘”õÉÕ¹•M±½ÑÌ¹™¥¹ ¡m­•åt¤ôù­•äôôõ¡…¹¥lÅtì(€€€€€¥˜ …•á…Ñ=ÁÑ¥½¹Íñð…ÕÉÉ•¹ÑMÁ•Œ¹ÍÑ…ÉÑÍ]¥Ñ  ‰‘•…Ñ¡­¹¥¡Ð¼ˆ¥ñð…™½Éµñð(€€€€€€€€€¡¡…¹ôôô‰½™™}¡…¹ˆ˜™™½É´„ôô‰‘Õ…±}½¹•}¡…¹ˆ¥ñð(€€€€€€€€€…ÍÑ…Ñ”¹‘­IÕ¹•%‘Ì¹¡…Ì¡¥¥ñð…•¹…‰±•‘¡½¥”¡¹½‘”±¥¤¤(€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ®Ž³®Êó®š³ªâÃ®–ðƒ¶b²z°ƒ²Ž÷²v3²v`ƒªâÃ²
³
ß®²ÓªâÃ²^@ƒ²‚²j§¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ²rƒ²ž¶V§®.#®.¸ˆ¤ì(€€€ô(€€€Á±…¸¹ÉÕ¹•Ìõ½Áäì(€ô(€¥˜¡¡…Ì¡Á±…¸°‰•¹¡…¹ÑÌˆ¥ññ¡…Ì¡Á±…¸°‰ÉÕ¹•Ìˆ¤¥ì(€€€€¼¼½µÁ…É”ÁÉ½©•Ñ•½Ý¹•ÉÌ°¥¹±Õ‘¥¹œÑ¡”±•…äÍ¥¹±”µÍ±½Ðµ¥ÉÉ½È°(€€€€¼¼‰•™½É”µ½‘¥™å¥¹œ•¥Ñ¡•ÈÉ½ÕÀ¸9•Ù•È…ÕÑ¼µÉ•µ½Ù”…¸Õ¹Í•±•Ñ•É½ÕÀ¸(€€€™½È¡½¹ÍÐm¡…¹±ÉÕ¹•9½‘•t½˜ÉÕ¹•M±½ÑÌ¥ì(€€€€€½¹ÍÐ•¹¡…¹Ñ9½‘”õ•¹¡…¹ÑM±½ÑÌ¹™¥¹ ¡mÍ±½Ñt¤ôùÍ±½Ðôôõ¡…¹¥lÅtì(€€€€€½¹ÍÐ•¹¡…¹Ðõ¡…Ì¡Á±…¸°‰•¹¡…¹ÑÌˆ¤ýÁ±…¸¹•¹¡…¹ÑÍm¡…¹‘tè(€€€€€€€€¡™¥•±¡•¹¡…¹Ñ9½‘”¥ññ™¥•± ‰Í•…Í½¹}•¹¡…¹Ñ}½Ñ¡•Èˆ¤¹ÍÑ…ÉÑÍ]¥Ñ ¡¡…¹¬ˆèˆ¤¤ì(€€€€€½¹ÍÐÉÕ¹”õ¡…Ì¡Á±…¸°‰ÉÕ¹•Ìˆ¤ýÁ±…¸¹ÉÕ¹•Ím¡…¹‘té™¥•±¡ÉÕ¹•9½‘”¤ì(€€€€€¥˜¡•¹¡…¹Ð˜™ÉÕ¹”¤(€€€€€€€Ñ¡É½ÜÉÉ½È ‹ªÂg²v ƒ®²ÓªâÃ²^@ƒ®Ž³®Êó®š³ªâÃ²f ƒ²bªÖ°ƒ®ž#®Ú®–ðƒ®>g².s²^@ƒ²‚²j§¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒ®F@ƒªÞã®Žç²vƒ¶V£ªî`ƒ²ƒ¶w¶VcªÆÃ®
`ƒªâÃ²†Ðƒ²ƒ¶w²vƒ¶VÓ²‚s¶Vc²ã²jP¸ˆ¤ì(€€€ô(€ô(€¥˜¡Í•±•Ñ•¹¡…Ì ‰½¹ÍÕµ…‰±•Ìˆ¤¥ì(€€€½¹ÍÐ¡½¥•ÌõÔ¹½¹ÍÕµ…‰±•}¡½¥•Ìì(€€€½¹ÍÐ­•åÌõl‰™½½ˆ°‰Á½Ñ¥½¸ˆ°‰…Õµ•¹Ñ…Ñ¥½¸‰t¹™¥±Ñ•È¡­•äôù¡…Ì¡¡½¥•Ì±­•ä¤¤ì(€€€¥˜¡­•åÌ¹±•¹Ñ ¥ì(€€€€€½¹ÍÐ‰Õ¥±õÉ•ÅÕ¥É•M…µ•	Õ¥± ¤ì(€€€€€½¹ÍÐ…ÁÁÉ½Ù•õÍÑ…Ñ”¹½ÁÑ¥½¹Ìü¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÑ}¡½¥•Ìì(€€€€€½¹ÍÐÍ½Á”õÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹…Ñ…±½M½Á”ì(€€€€€½¹ÍÐ½Áäõíôì(€€€€€™½È¡½¹ÍÐ­•ä½˜­•åÌ¥ì(€€€€€€€½¹ÍÐÙ…±Õ”õ¡½¥•Ím­•åtì(€€€€€€€€¼¼=¹±äÕÉÉ•¹Ð…‘µ¥ÑÑ•Ñ½­•¹Ì°½È•áÁ±¥¥Ð‘¥Í…‰±•¸Q¡”½±(€€€€€€€€¼¼Ñ½­•¸‰ä¥ÑÍ•±˜…¹¹½Ð…ÁÁÉ½Ù”„Í•…Í½¹…°•™™•Ð¸(€€€€€€€¥˜¡ÑåÁ•½˜Ù…±Õ”„ôô‰ÍÑÉ¥¹œ‰ñð…ÉÉ…ä¹¥ÍÉÉ…ä¡…ÁÁÉ½Ù•ü¹m­•åt¥ñð(€€€€€€€€€€€……ÁÁÉ½Ù•‘m­•åt¹¥¹±Õ‘•Ì¡Ù…±Õ”¥ñð…•¹…‰±•‘¡½¥”¡­•ä±Ù…±Õ”¥ñð(€€€€€€€€€€€¡Ù…±Õ”„ôô‰Í½ÕÉ•}‘•™…Õ±Ðˆ˜˜¡Í½Á”ü¹‰Õ¥±„ôõ‰Õ¥±‘ñð(€€€€€€€€€€€€€Í½Á”ü¹±•Ù•°„ôõ9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¥ñð(€€€€€€€€€€€€€Í½Á”ü¹Í¡„„ôõÍÑ…Ñ”¹Í•…Í½¹•…È¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ¤¤¤(€€€€€€€€€Ñ¡É½ÜÉÉ½È ‹²‚²z—®Bpƒ²v3².w
ß®²ó²V÷
ß²šwªÂTƒ®Ž°ƒ²’Dƒ¶b²z°ƒªÊ²štƒ®ª§®†w²^@ƒ²^®*Pƒ²ƒ¶w²vÐƒ²z#²*×®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ²rƒ²ž¶V§®.#®.¸ˆ¤ì(€€€€€€€½Áåm­•åtõÙ…±Õ”ì(€€€€€ô(€€€€€Á±…¸¹½¹ÍÕµ…‰±•Ìõ½Áäì(€€€ô(€ô(€¥˜¡Í•±•Ñ•¹¡…Ì ‰µ½‘Õ±•Ìˆ¤¥ì(€€€¥˜¡¡…Ì¡Ô°‰Í•…Í½¹}µ½‘Õ±•Ìˆ¤¥Á±…¸¹µ½‘Õ±•ÌõÉ•ÅÕ¥É•M•…Í½¹5½‘Õ±•¡½¥•Ì¡Í•…Í½¹5½‘Õ±•I•™•É•¹•Ì¡Ô¹Í•…Í½¹}µ½‘Õ±•Ì¤¤ì(€€€•±Í”¥˜¡Ô¹Í¡•µ„ôôô‰ØÀäá}Ñ…É•Ñ}¥±•Ù•±}ÕÍ•É}Í•¹…É¥½}ØÄˆ¥Á±…¸¹µ½‘Õ±•Ìõmtì(€ô(€É•ÑÕÉ¸Á±…¸ì)ô)™Õ¹Ñ¥½¸…ÁÁ±åM•±•Ñ¥Ù•É…™Ð¡Á±…¸¥ì(€½¹ÍÐ¡…Ìõ­•äôù=‰©•Ð¹ÁÉ½Ñ½ÑåÁ”¹¡…Í=Ý¹AÉ½Á•ÉÑä¹…±°¡Á±…¸±­•ä¤ì(€™½È¡½¹ÍÐ­•ä½˜l‰Ñ…É•ÑÌˆ°‰‘ÕÉ…Ñ¥½¸ˆ°‰Ñ…±•¹ÑÌ‰t¥¥˜¡¡…Ì¡­•ä¤¤¡­•ä¤¹Ù…±Õ”õMÑÉ¥¹œ¡Á±…¹m­•åt¤ì(€½¹ÍÐ±•Ù•±¡…¹•õ¡…Ì ‰¥±•Ù•°ˆ¤˜™9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤„ôõÁ±…¸¹¥±•Ù•°ì(€±•Ð±…å½ÕÑ¡…¹•õ™…±Í”ì(€¥˜¡¡…Ì ‰¥±•Ù•°ˆ¤¥ì(€€€€ ‰¥±•Ù•°ˆ¤¹Ù…±Õ”õMÑÉ¥¹œ¡Á±…¸¹¥±•Ù•°¤ì(€€€ÍÑ…Ñ”¹ÕÍ•ÉQ…É•Ñ%±•Ù•±5…¹Õ…±=Ù•ÉÉ¥‘”õÑÉÕ”ì(€€€ÍÑ…Ñ”¹±…ÍÑY•É¥™¥•‘M•…Í½¹Q…É•Ðõ¹Õ±°ì(€€€Íå¹M•…Í½¹Q…É•Ñ%±•Ù•° ¤ì(€€€¥˜¡±•Ù•±¡…¹•¥ì(€€€€€ÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹I•ÅÕ•ÍÑÁ½ ¬¬ì(€€€€€€¼¼É½À½¹±ä½±•á…Ðµ‰Õ‘•Ð…ÕÑ¡½É¥Ñä¸-••ÀÕÉÉ•¹ÐÕÍ•ÈÌÁ¡åÍ¥…°(€€€€€€¼¼½(½<…¹•…È¡½¥•ÌìÑ¡”•á¥ÍÑ¥¹œMÑ…ÉÐÉ•Í½±Ù•ÈÉ•¡•­ÌÑ¡•´¸(€€€€€ÍÑ…Ñ”¹Ù•É¥™¥•‘á¥ÍÑ¥¹	Õ‘•Ðõ¹Õ±°ì(€€€€€€ ‰Í•…Í½¸µÙ•É¥™¥•µ‰Õ‘•Ðˆ¤¹Ù…±Õ”ôˆˆì(€€€ô(€€€Í¡½ÝI•ÁÉ•Í•¹Ñ…Ñ¥Ù•M½Á” ¤ì(€ô(€¥˜¡¡…Ì ‰ÑÉ¥¹­•ÑÌˆ¤¥ì(€€€™½È¡½¹ÍÐm¤±¥‘t½˜Á±…¸¹ÑÉ¥¹­•ÑÌ¹•¹ÑÉ¥•Ì ¤¤ ‰ÑÉ¥¹­•Ðˆ¬¡¤¬Ä¤¤¹Ù…±Õ”õMÑÉ¥¹œ¡¥¤ì(€€€Íå¹QÉ¥¹­•ÑM•±•Ñ¥½¹=É‘•È¡ÑÉÕ”¤ì(€ô(€€¼¼É…™ÐÉ•Í•ÉÙ…Ñ¥½¹ÌµÕÍÐ‰”ÁÉ•Í•¹Ð‰•™½É”…ÍÍ¥¹¥¹œÍÁ•¥…°Í±½ÑÌ¸(€€¼¼	½Ñ É½ÕÁÌÝ•É”Ù…±¥‘…Ñ•Ñ½•Ñ¡•Èì‘¼¹½ÐÁ…¥¹Ð¥¹Ñ•Éµ•‘¥…Ñ”¡½¥•Ì¸(€¥˜¡¡…Ì ‰É…™Ðˆ¤¥™¥±±•…ÉI½ÝÌ ‰É…™Ñ•µÉ½ÝÌˆ±Á±…¸¹É…™Ð±íÉ•™É•Í é™…±Í•ô¤ì(€¥˜¡¡…Ì ‰ÍÁ•¥…°ˆ¤¥™¥±±•…ÉI½ÝÌ ‰ÍÁ•¥…°µÉ½ÝÌˆ±Á±…¸¹ÍÁ•¥…°±íÉ•™É•Í é™…±Í•ô¤ì(€¥˜¡¡…Ì ‰ÑÉ¥¹­•ÑÌˆ¥ññ¡…Ì ‰É…™Ðˆ¥ññ¡…Ì ‰ÍÁ•¥…°ˆ¤¥É•™É•Í¡ÅÕ¥Áµ•¹ÑM•±•Ñ¥½¹U$ ¤ì(€¥˜¡¡…Ì ‰½¹ÍÕµ…‰±•Ìˆ¤¥ì(€€€™½È¡½¹ÍÐm­•ä±Ù…±Õ•t½˜=‰©•Ð¹•¹ÑÉ¥•Ì¡Á±…¸¹½¹ÍÕµ…‰±•Ì¤¥ì(€€€€€€¡­•ä¤¹Ù…±Õ”õÙ…±Õ”ì(€€€€€¥˜¡­•äôôô‰™½½‰ññ­•äôôô‰Á½Ñ¥½¸ˆ¥ÍÑ…Ñ”¹½ÁÑ¥½¹…±ÕÑ½m­•åtõ™…±Í”ì(€€€ô(€ô(€¥˜¡¡…Ì ‰•µÌˆ¤¥ì(€€€½¹ÍÐœõÁ±…¸¹•µÌì(€€€½¹ÍÐÍ½­•Ñ¥•±ô ‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ¤±•µ¥•±ô ‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ¤ì(€€€½¹ÍÐ½±‘M½­•ÑÌõMÑÉ¥¹œ¡Í½­•Ñ¥•±¹Ù…±Õ”¤±½±‘•´õMÑÉ¥¹œ¡•µ¥•±¹Ù…±Õ”¤ì(€€€¥˜¡=‰©•Ð¹¡…Í=Ý¸¡œ°‰Í½­•Ñ}Ñ½Ñ…°ˆ¤¥Í½­•Ñ¥•±¹Ù…±Õ”õMÑÉ¥¹œ¡œ¹Í½­•Ñ}Ñ½Ñ…°¤ì(€€€¥˜¡=‰©•Ð¹¡…Í=Ý¸¡œ°‰ÍÁ•¥…±}•µ}¥ˆ¤¥•µ¥•±¹Ù…±Õ”õMÑÉ¥¹œ¡œ¹ÍÁ•¥…±}•µ}¥üüˆˆ¤ì(€€€±…å½ÕÑ¡…¹•õMÑÉ¥¹œ¡Í½­•Ñ¥•±¹Ù…±Õ”¤„ôõ½±‘M½­•ÑÍññMÑÉ¥¹œ¡•µ¥•±¹Ù…±Õ”¤„ôõ½±‘•´ì(€€€ÕÁ‘…Ñ•M•…Í½¹M½­•Ñ	É•…­‘½Ý¸ ¤ì(€ô(€¥˜¡¡…Ì ‰™±…Í¬ˆ¤¥ì(€€€±…å½ÕÑ¡…¹•õ±…å½ÕÑ¡…¹•‘ññ™¥•± ‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ¤„ôõÁ±…¸¹™±…Í¬ì(€€€ÍÑ…Ñ”¹…ÕÑ½Ñ¥Ù•±…Í­%õ¹Õ±°íÍÑ…Ñ”¹…ÕÑ½Ñ¥Ù•±…Í­M½Á”õ¹Õ±°ì(€€€€ ‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ¤¹Ù…±Õ”õÁ±…¸¹™±…Í¬ì(€€€€ ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ¤¹Ù…±Õ”õÁ±…¸¹™±…Í¬ì(€ô(€¥˜¡¡…Ì ‰½¥°ˆ¤¥ì(€€€½¹ÍÐ¥‘ÌõÁ±…¸¹½¥°±•¹…‰±•õ=‰©•Ð¹­•åÌ¡¥‘Ì¤¹±•¹Ñ øÀì(€€€±…å½ÕÑ¡…¹•õ±…å½ÕÑ¡…¹•‘ññ½¥±UÍ•%¹Ñ•¹Ð„ôõ•¹…‰±•ì(€€€½¥±UÍ•%¹Ñ•¹Ðõ•¹…‰±•íÍÑ…Ñ”¹½¥±M•±•Ñ¥½¹Q½Õ¡•õÑÉÕ”ì(€€€™½È¡½¹ÍÐm¡…¹±­•åt½˜ml‰µ…¥¸ˆ°‰µ…¥¹}¡…¹‰t±l‰½™˜ˆ°‰½™™}¡…¹‰ut¥ì(€€€€€½¹ÍÐÙ…±Õ”õMÑÉ¥¹œ¡¥‘Ím­•åtüüˆˆ¤ì(€€€€€½¹ÍÐÉÕ¹Ñ¥µ”ô ‰½ÁÑ¥µ¥é•Èµ½¥°´ˆ­¡…¹¬ˆµ¥ˆ¤±…‘Ù…¹•ô ‰Í•…Í½¸µ½¥°´ˆ­¡…¹¬ˆµ¥ˆ¤ì(€€€€€½¹ÍÐ¡•¬ô ‰½¥±|ˆ­¡…¹¤ì(€€€€€±…å½ÕÑ¡…¹•õ±…å½ÕÑ¡…¹•‘ññMÑÉ¥¹œ¡ÉÕ¹Ñ¥µ”¹Ù…±Õ”¤„ôõÙ…±Õ•ñð(€€€€€€€€¡	½½±•…¸¡…‘Ù…¹•¹Ù…±Õ”¤˜™MÑÉ¥¹œ¡…‘Ù…¹•¹Ù…±Õ”¤„ôõÙ…±Õ”¥ññ¡•¬¹¡•­•„ôõ	½½±•…¸¡Ù…±Õ”¤ì(€€€€€ÉÕ¹Ñ¥µ”¹Ù…±Õ”õÙ…±Õ”í…‘Ù…¹•¹Ù…±Õ”ôˆˆí¡•¬¹¡•­•õ	½½±•…¸¡Ù…±Õ”¤ì(€€€ô(€€€€¼¼Q¡”•á¥ÍÑ¥¹œÁ¡åÍ¥…°%Ì½Ý¸¥¹Ñ•¹Ð¸9•Ù•È½Áä„¡¥ÍÑ½É¥…°µ•¹ÔM!¸(€€€½¹ÍÐÕÉÉ•¹Ðõ•¹…‰±•ýÍ•±•Ñ•‘Õ±±Y•É¥™¥•‘=¥° ¤é¹Õ±°ì(€€€€ ‰½ÁÑ¥µ¥é•Èµ½¥°µ±½…‘½ÕÐˆ¤¹Ù…±Õ”õÕÉÉ•¹Ðü¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔÙñðˆˆì(€€€½¥±½µÁ…Ñ¥‰¥±¥Ñä ¤ì(€€€É•¹‘•É=¥±AÉ•Á…É…Ñ¥½¹¡½¥•Ì¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¤ì(€ô(€¥˜¡¡…Ì ‰•¹¡…¹ÑÌˆ¤¥ì(€€€™½È¡½¹ÍÐmÍ±½Ð±¥‘t½˜Í•±•Ñ¥Ù•¹¡…¹ÑM±½Ñ½¹ÑÉ½±Ì ¤¥ì(€€€€€½¹ÍÐ•¥õÁ±…¸¹•¹¡…¹ÑÍmÍ±½Ñtì(€€€€€€¡¥¤¹Ù…±Õ”õ•¥ü¡Í±½Ð¹ÍÑ…ÉÑÍ]¥Ñ  ‰™¥¹•Èˆ¤ýMÑÉ¥¹œ¡•¥¤éÍ±½Ð¬ˆèˆ­•¥¤èˆˆì(€€€ô(€€€€¼¼I•ÕÍ”Ñ¡”¹½Éµ…°Á¡åÍ¥…°µÍ±½Ðµ¥ÉÉ½È½Ý¹•È°Ý¥Ñ¡½ÕÐ„Í•Á…É…Ñ”Á…¥¹Ð¸(€€€Íå¹¡É½¹¥é•%¹ÍÑ…±±•‘¹¡…¹Ñ¡½¥” ‰•¹Øµ•¹¡…¹Ðµ¡•±´ˆ±íÉ•™É•Í é™…±Í•ô¤ì(€ô(€¥˜¡¡…Ì ‰ÉÕ¹•Ìˆ¤¥ì(€€€™½È¡½¹ÍÐm¡…¹±¥‘t½˜Í•±•Ñ¥Ù•IÕ¹•M±½Ñ½¹ÑÉ½±Ì ¤¤(€€€€€€¡¥¤¹Ù…±Õ”õMÑÉ¥¹œ¡Á±…¸¹ÉÕ¹•Ím¡…¹‘tüüˆˆ¤ì(€€€ÉÕ¹•½µÁ…Ñ¥‰¥±¥Ñä ¤ì(€ô(€¥˜¡¡…Ì ‰µ½‘Õ±•Ìˆ¤¥Í•ÑM•…Í½¹5½‘Õ±•É…™Ð¡Á±…¸¹µ½‘Õ±•Ì¤ì(€¥˜¡¡…Ì ‰Ù…Éå}½µ‰…Ñ}±•¹Ñ¡}ÁÐˆ¤˜˜ ‰½µ‰…ÐµÙ…É¥…Ñ¥½¸ˆ¤¤ ‰½µ‰…ÐµÙ…É¥…Ñ¥½¸ˆ¤¹Ù…±Õ”õMÑÉ¥¹œ¡Á±…¸¹Ù…Éå}½µ‰…Ñ}±•¹Ñ¡}ÁÐ¤ì(€¥˜¡¡…Ì ‰™¥á•‘}Ñ¥µ”ˆ¤˜˜ ‰½µ‰…Ðµ™¥á•µÑ¥µ”ˆ¤¤ ‰½µ‰…Ðµ™¥á•µÑ¥µ”ˆ¤¹Ù…±Õ”õÁ±…¸¹™¥á•‘}Ñ¥µ”üˆÄˆèˆÀˆì(€¥˜¡¡…Ì ‰É…¥‘}‰Õ™™Ìˆ¤¤ ‰É…¥‘}‰Õ™™Ìˆ¤¹¡•­•õÁ±…¸¹É…¥‘}‰Õ™™Ìì(€¥˜¡¡…Ì ‰Á½Ý•É}¥¹™ÕÍ¥½¸ˆ¤¤ ‰‘•Í¥¸µÁ¤µÁÉ•Ù¥•Üˆ¤¹¡•­•õÁ±…¸¹Á½Ý•É}¥¹™ÕÍ¥½¸ì(€¥˜¡¡…Ì ‰…Àˆ¤¤ ‰µ…àµÍ¥¹±”µÍÑ…ÐµÁ•É•¹Ðˆ¤¹Ù…±Õ”õMÑÉ¥¹œ¡Á±…¸¹…À¤ì(€¥˜¡¡…Ì ‰™¥¹…±}Pˆ¤¥ì(€€€½¹ÍÐµ…¹Õ…°õÁ±…¸¹™¥¹…±}P„ôõ¹Õ±°ì(€€€½¹ÍÐ¡…¹•ô ‰µ…¹Õ…°µÐµµ½‘”ˆ¤¹¡•­•„ôõµ…¹Õ…°ì(€€€€¼¼Í…Ù•…ÕÑ½µ…Ñ¥Œµ½‘”¥Ì•áÁ±¥¥Ð°‰ÕÐ½Ý¹Ì¹¼‘½Éµ…¹Ðµ…¹Õ…°‘É…™Ð¸(€€€¥˜¡µ…¹Õ…°¤ ‰™¥¹…±}Pˆ¤¹Ù…±Õ”õMÑÉ¥¹œ¡Á±…¸¹™¥¹…±}P¤ì(€€€€ ‰µ…¹Õ…°µÐµµ½‘”ˆ¤¹¡•­•õµ…¹Õ…°ì(€€€¥˜¡¡…¹•˜˜…±•Ù•±¡…¹•˜™™¥•± ‰ÍÁ•Œˆ¤ôôô‰Ý…ÉÉ¥½È½™ÕÉäˆ˜™ÍÑ…Ñ”¹½¥±…Ñ…±½œ¤(€€€€€É•¹‘•É%¹ÍÑ…±±•‘±…Í­¡½¥•Ì¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¤ì(€ô(€€¼¼I•½¹¥±”½(½<½¹”°…™Ñ•È…±°Í•±•Ñ•¥¹ÁÕÑÌ…¹Pµ½‘”¡…Ù”¡…¹•¸(€€¼¼Q¡”•á¥ÍÑ¥¹œMÑ…ÉÐÉ•Í½±Ù•Èµ…äÉ•ÕÍ”…¸•á…Ð¥¹ÍÑ…±°½ÈÁÉ•Á…É”Ñ¡”…À¸(€¥˜¡±…å½ÕÑ¡…¹•¥ì(€€€€ ‰Í•…Í½¸µÙ•É¥™¥•µ‰Õ‘•Ðˆ¤¹Ù…±Õ”ôˆˆì(€€€ÍÑ…Ñ”¹Ù•É¥™¥•‘á¥ÍÑ¥¹	Õ‘•Ðõ¹Õ±°ì(€€€½¹ÍÐÍÁ•¥…°õ™¥•± ‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ¤ì(€€€¥˜ …µ…Ñ¡¥¹%¹ÍÑ…±±•‘•µY…É¥…¹ÑÌ¡í…±±½ÝA•¹‘¥¹=¥°éÑÉÕ•ô¤¹Í½µ”¡Øôø(€€€€€Ø¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôôõÍÑ…Ñ”¹Í•…Í½¹•…Èü¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ˜˜(€€€€€Ø¹Í½­•Ñ}Ñ½Ñ…°ôôõ9Õµ‰•È¡™¥•± ‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ¤¤˜˜(€€€€€Ø¹ÍÁ•¥…±}•µ}¥ôôô¡ÍÁ•¥…°ý9Õµ‰•È¡ÍÁ•¥…°¤é¹Õ±°¤¤¤(€€€€€ÍÑ…Ñ”¹Í•…Í½¹•…ÉQ…É•Ñ%±•Ù•°õ¹Õ±°ì(€ô(€¥˜¡¡…Ì ‰™¥¹…±}Pˆ¤¥ÕÁ‘…Ñ•5…¹Õ…±Q5½‘” ¤í•±Í”ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€¥˜¡¡…Ì ‰½¹ÍÕµ…‰±•Ìˆ¥ññ¡…Ì ‰™±…Í¬ˆ¥ññ¡…Ì ‰½¥°ˆ¤¥ì(€€€É•™É•Í¡•™…Õ±Ñ½¹ÍÕµ…‰±•MÕµµ…É¥•Ì¡í…ÁÁ±åÕÑ¼é™…±Í•ô¤íÍå¹M•…É¡¡½¥•Ì ¤ì(€õ•±Í”¥˜¡±•Ù•±¡…¹•‘ññ¡…Ì ‰•µÌˆ¤¥É•¹‘•ÉY•É¥™¥•‘•µ¡½¥•Ì ¤ì(€¥˜ ¡¡…Ì ‰•¹¡…¹ÑÌˆ¥ññ¡…Ì ‰ÉÕ¹•Ìˆ¤¤˜˜…¡…Ì ‰½¹ÍÕµ…‰±•Ìˆ¤˜˜…¡…Ì ‰™±…Í¬ˆ¤˜˜…¡…Ì ‰½¥°ˆ¤¤(€€€Íå¹M•…É¡¡½¥•Ì ¤ì(€¥˜¡ÍÑ…Ñ”¹±…ÍÑUÍ•É	±½­•È¥±•…ÉUÍ•É	±½­•È ¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸±½…‘M•±•Ñ•‘Y¥•Ý•‘É…™Ð ¥ì(€½¹ÍÐ¥õÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸±•Á½ õÍÑ…Ñ”¹¡¥ÍÑ½ÉåÁ½ ±É½ÕÁÌõÍ•±•Ñ•‘É…™ÑÉ½ÕÁÌ ¤ì(€¥˜ …¥‘ññÍÑ…Ñ”¹ÉÕ¹¹¥¹ñð…É½ÕÁÌ¹±•¹Ñ ¥É•ÑÕÉ¸ì(€½¹ÍÐ¥¹ÁÕÑÌõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­¥¬ˆ½¥¹ÁÕÑÌˆ¤ì(€¥˜¡¥„ôõÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¹ññ•Á½ „ôõÍÑ…Ñ”¹¡¥ÍÑ½ÉåÁ½¡ññÍÑ…Ñ”¹ÉÕ¹¹¥¹œ¥É•ÑÕÉ¸ì(€½¹ÍÐÁ±…¸õÁ±…¹M•±•Ñ¥Ù•É…™Ð¡¥¹ÁÕÑÌ±É½ÕÁÌ±™¥•± ‰ÍÁ•Œˆ¤¤ì(€¥˜ …=‰©•Ð¹­•åÌ¡Á±…¸¤¹±•¹Ñ ¥ì(€€€Í•Ñ9½Ñ¥” ‹²ƒ¶w¶Vpƒ²†ÃªÆÓ²vÐƒ²‚²z”ƒªâÃ®†w²^@ƒ²^²*×®.#®.¸ƒ¶b²z°ƒ²z®‚—²vƒ²rƒ²ž¶V§®.#®.¸ˆ¤íÉ•ÑÕÉ¸ì(€ô(€…ÁÁ±åM•±•Ñ¥Ù•É…™Ð¡Á±…¸¤ì(€É•Í•ÑM•±•Ñ¥Ù•É…™Ñ½¹ÑÉ½±Ì ¤ì(€ÍÝ¥Ñ¡Y¥•Ü ‰½ÁÑ¥µ¥é•Èˆ¤ì(€¥˜¡‘•Í¥¹U¤¹É•…‘ä¥‘•Í¥¹M•ÑQ…Í¬¡=‰©•Ð¹­•åÌ¡Á±…¸¤¹•Ù•Éä¡­•äôø(€€€l‰•µÌˆ°‰™±…Í¬ˆ°‰½¥°ˆ°‰•¹¡…¹ÑÌˆ°‰ÉÕ¹•Ìˆ°‰½¹ÍÕµ…‰±•Ìˆ°‰µ½‘Õ±•Ì‰t¹¥¹±Õ‘•Ì¡­•ä¤¤ü‰•¹¡…¹”ˆè‰¡…É…Ñ•Èˆ¤ì(€Í•Ñ9½Ñ¥” ‹²ƒ¶w¶Vpƒ²vÓ²‚ƒ²†ÃªÆÓ®ž0ƒ®Âc²b¶Z#²*×®.#®.¸ƒªâÃ®†w²^@ƒ²^®*PƒªÂKªÎðƒ®
c®¢ã²ž ƒ²z®‚—
ß².“¶Z$ƒ®2²²v ƒ²rƒ²ž®B§®.#®.¸ˆ¬(€€€€¡=‰©•Ð¹¡…Í=Ý¸¡Á±…¸°‰¥±•Ù•°ˆ¤üˆƒ
Üƒ®ª§¶Fpƒ®‚#®Ê£²v`ƒ¶fcªÊ÷²v ƒ².“¶Z$ƒ²‚ƒ¶fW²vàˆèˆˆ¤¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸±½…‘Y¥•Ý•‘É…™Ð ¥ì(€½¹ÍÐ¥õÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸ì(€¥˜ …¥‘ññÍÑ…Ñ”¹ÉÕ¹¹¥¹œ¥É•ÑÕÉ¸ì(€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹²vÓ²‚ƒªÎ²
Àƒ²†ÃªÆÓ²ró®†pƒ¶b²z°ƒ¶:ã²žGªÂK²vƒ®ÂSªþªæ3²jPüƒ².“¶Z$ƒ®2²ªÎðƒªâÃ²†ÐƒªÊÃªÎó®*Pƒ²rƒ²ž®B§®.#®.¸ˆ¤¥É•ÑÕÉ¸ì(€½¹ÍÐ¥¹ÁÕÑÌõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­¥¬ˆ½¥¹ÁÕÑÌˆ¤ì(€¥˜¡¥„ôõÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸¥É•ÑÕÉ¸ì(€…Ý…¥Ð…ÁÁ±åMÑ½É•‘É…™Ð¡¥¹ÁÕÑÌ¤í…Ý…¥ÐÉ•™É•Í¡MÑ½É•‘É…™Ñ=¥° ¤ì(€ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€ÍÝ¥Ñ¡Y¥•Ü ‰½ÁÑ¥µ¥é•Èˆ¤ì(€Í•Ñ9½Ñ¥” ‹²vÓ²‚ƒ²†ÃªÆÓ²vƒ¶:ã²žDƒ²Ò#²V#²ró®†pƒ®Ú#®~³²fS²*×®.#®.¸ƒ² ƒªÎ²
Ã²v ƒ®Î®>®†pƒ².s²zG¶VÓ²Vðƒ¶V§®.#®.¸ˆ¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸Í•±•ÑY¥•Ý•‘½Éá•ÕÑ¥½¸ ¥ì(€½¹ÍÐ¥õÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¸±ÁÉ¥½ÈõÍÑ…Ñ”¹Í•ÍÍ¥½¸ì(€¥˜ …¥‘ññ¥ôôõÁÉ¥½ÉññÍÑ…Ñ”¹ÉÕ¹¹¥¹ññÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%‘ññÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¸¥É•ÑÕÉ¸ì(€€¼¼M•±•Ñ¥¹œ„µ…¹…•µ•¹ÐÑ…É•Ð¥Ì¹½ÐÍÑ…ÉÑ¥¹œ½ÈÉ•ÍÕµ¥¹œ„Ý½É­•È¸(€¥˜¡ÁÉ¥½È¥ì(€€€±•Ð•á¥ÍÑ¥¹œì(€€€ÑÉåí•á¥ÍÑ¥¹œõ…Ý…¥ÐÉ•…‘M•ÍÍ¥½¸¡ÁÉ¥½È±™…±Í”¤íô(€€€…Ñ ¡•ÉÉ½È¥ì(€€€€€€¼¼É•µ½Ù•¡¥ÍÑ½É¥…°É•½É‘½•Ì¹½ÐÁÉ½Ù”…¸…Ñ¥Ù”Ý½É­•È¸(€€€€€€¼¼=Ñ¡•ÈÍÑ…ÑÕÌ™…¥±ÕÉ•Ì…¹¹½ÐÍ…™•±ä…ÕÑ¡½É¥é”„¡…¹”½˜Ñ…É•Ð¸(€€€€€¥˜¡•ÉÉ½È¹µ•ÍÍ…”„ôô‰MMM%=9}9=Q}=U9ˆ¥Ñ¡É½Ü•ÉÉ½Èì(€€€ô(€€€¥˜¡•á¥ÍÑ¥¹œü¹ÁÉ½É•ÍÌü¹…Ñ¥Ù”¥ì(€€€€€É•¹‘•ÉAÉ½É•ÍÌ¡•á¥ÍÑ¥¹œ¹ÁÉ½É•ÍÌ¤ì(€€€€€Ñ¡É½ÜÉÉ½È ‹ªâÃ²†ÐƒªÎ²
Ã²vÐƒ².“¶Z$ƒ²’G²z®.#®.¸ƒ²f®Ž0ƒ®bC®*Pƒ²’G®. ƒ¶nƒ².“¶Z$ƒ®2²²vƒ®ÎªÊ÷¶Vc²ã²jP¸ˆ¤ì(€€€ô(€ô(€½¹ÍÐÍ¹…ÁÍ¡½Ðõ…Ý…¥ÐÉ•…‘M•ÍÍ¥½¸¡¥¤ì(€¥˜¡¥„ôõÍÑ…Ñ”¹Ù¥•Ý•‘M•ÍÍ¥½¹ññÁÉ¥½È„ôõÍÑ…Ñ”¹Í•ÍÍ¥½¸¥É•ÑÕÉ¸ì(€µ…É­M•ÍÍ¥½¸¡¥¤ì(€€¼¼Q¡”ÕÉÉ•¹Ð‘É…™ÐÝ…Ì¹½ÐÉ•ÍÑ½É•™É½´Ñ¡¥ÌÍ•ÍÍ¥½¸¸(€ÍÑ…Ñ”¹‰Õ‘•ÑAÉ•Ù¥•Ý¥ÉÑäõÑÉÕ”ì(€É•¹‘•Éá•ÕÑ¥½¹M¹…ÁÍ¡½Ð¡Í¹…ÁÍ¡½Ð¤ì(€Í•Ñ9½Ñ¥” ‹².“¶Z$ƒªÒ®š°ƒ®2²ƒ®ÎªÊôƒ
Üƒ¶:ã²žGªÂHƒ²rƒ²ž ƒ
Üƒ² 9…Ñ¥Ù”€Ã¶j0ˆ¤ì)ô)™Õ¹Ñ¥½¸•á…ÑUÍ•É¹¡…¹Ñ%¹ÁÕÑÍ5…Ñ  ¤ì(€€¼¼U$¥Ì…‘Ù¥Í½Éä¸AåÑ¡½¸É•¡•­Ì™Õ±°Í½ÕÉ”M!°…ÑÕ…°M¥µÁÉ½™¥±”°(€€¼¼™¥á•µ‰Õ‘•Ð°‰¥¹…Éä¥‘•¹Ñ¥Ñä°•…È…¹É…”‰•™½É”9d9…Ñ¥Ù”¸(€½¹ÍÐÍ½Á”õÍÑ…Ñ”¹•á…ÑUÍ•É¹¡…¹ÑM½Á”ì(€¥˜ …Í½Á”¥É•ÑÕÉ¸™…±Í”ì(€½¹ÍÐÍ•±•Ñ•õÍÑ…Ñ”¹‘•™…Õ±ÑÌ¹™¥¹¡ôù¹±…ÍÌ¬ˆ¼ˆ­¹ÍÁ•Œôôõ™¥•± ‰ÍÁ•Œˆ¤¤ì(€½¹ÍÐÕÉÉ•¹ÑI…”õÍ¥µI…”¡™¥•± ‰É…”ˆ¤¤ì(€½¹ÍÐ½¥±Ìõl‰µ…¥¹}¡…¹ˆ°‰½™™}¡…¹‰t¹™¥±Ñ•È¡¡…¹ôø(€€€€¡¡…¹ôôô‰µ…¥¹}¡…¹ˆü‰½¥±}µ…¥¸ˆè‰½¥±}½™˜ˆ¤¹¡•­•¤ì(€±•ÐÍÁ•¥…±Ì±É…™Ñ•ì(€ÑÉäì(€€€ÍÁ•¥…±ÌõÍ•±•Ñ•‘•…È ‰ÍÁ•¥…°µÉ½ÝÌˆ°‰ÍÁ•¥…±}¥Ñ•µÌˆ¤ì(€€€É…™Ñ•õÍ•±•Ñ•‘•…È ‰É…™Ñ•µÉ½ÝÌˆ°‰•µ‰•±±¥Í¡µ•¹ÑÌˆ¤ì(€ô…Ñ ì(€€€€¼¼A…ÉÑ¥…±±ä•‘¥Ñ••…ÈÉ½ÝÌ…É”¹½ÐÁÉ½½˜½˜…¸•á…Ð±½…‘½ÕÐ¸(€€€É•ÑÕÉ¸™…±Í”ì(€ô(€É•ÑÕÉ¸Í•±•Ñ•ü¹±…ÍÌôôõÍ½Á”¹±…ÍÌ€˜˜Í•±•Ñ•ü¹ÍÁ•ŒôôõÍ½Á”¹ÍÁ•Œ€˜˜(€€€ÕÉÉ•¹ÑI…”ôôõÍ½Á”¹É…”€˜˜9Õµ‰•È¡™¥•± ‰¥±•Ù•°ˆ¤¤ôôôÌÌÐ€˜˜(€€€9Õµ‰•È¡™¥•± ‰ÑÉ¥¹­•ÐÄˆ¤¤ôôõÍ½Á”¹ÑÉ¥¹­•Ñ}¥‘ÍlÁt€˜˜(€€€9Õµ‰•È¡™¥•± ‰ÑÉ¥¹­•ÐÈˆ¤¤ôôõÍ½Á”¹ÑÉ¥¹­•Ñ}¥‘ÍlÅt€˜˜(€€€½¥±Ì¹±•¹Ñ ôôôÀ€˜˜ÍÁ•¥…±Ì¹±•¹Ñ ôôôÀ€˜˜É…™Ñ•¹±•¹Ñ ôôôÀ€˜˜(€€€€…™¥•± ‰Ñ…±•¹ÑÌˆ¤€˜˜€…™¥•± ‰½ÁÑ¥µ¥é•Èµ½¥°µµ…¥¸µ¥ˆ¤€˜˜(€€€€…™¥•± ‰½ÁÑ¥µ¥é•Èµ½¥°µ½™˜µ¥ˆ¤ì)ô)™Õ¹Ñ¥½¸É•™É•Í¡á…Ñ¹¡…¹ÑÙ…¥±…‰¥±¥Ñä ¤ì(€½¹ÍÐ¡…ÍÀô„…ÍÑ…Ñ”¹¥¹ÍÑ…±±•‘Á%‘Ìü¹Í¥é”ì(€¥˜ …ÍÑ…Ñ”¹•á…ÑUÍ•É¹¡…¹Ñ%‘Ì¹Í¥é”˜˜…¡…ÍÀ¥É•ÑÕÉ¸ì(€½¹ÍÐÍ•±•Ñ½Èô ‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄˆ¤ì(€½¹ÍÐÍ•½¹ô ‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈˆ¤ì(€Í•½¹¹‘¥Í…‰±•ô…¡…ÍÀ˜˜…Í•½¹¹Ù…±Õ”ì(€½¹ÍÐÁ•Éµ¥ÑÑ•õÍÑ…Ñ”¹•á…ÑUÍ•É¹¡…¹Ñ%‘Ì¹Í¥é”€˜˜(€€€•á…ÑUÍ•É¹¡…¹Ñ%¹ÁÕÑÍ5…Ñ  ¤ì(€Í•±•Ñ½È¹‘¥Í…‰±•ô…Á•Éµ¥ÑÑ•˜˜…¡…ÍÀ˜˜…Í•±•Ñ½È¹Ù…±Õ”ì(€™½È¡½¹ÍÐ½ÁÐ½˜Í•±•Ñ½È¹½ÁÑ¥½¹Ì¤ì(€€€½¹ÍÐ¥õ9Õµ‰•È¡½ÁÐ¹Ù…±Õ”¤ì(€€€¥˜¡ÍÑ…Ñ”¹•á…ÑUÍ•É¹¡…¹Ñ%‘Ì¹¡…Ì¡¥¤˜˜(€€€€€€€…ÍÑ…Ñ”¹¥¹ÍÑ…±±•‘Á%‘Ìü¹¡…Ì¡¥¤¥½ÁÐ¹‘¥Í…‰±•ô…Á•Éµ¥ÑÑ•ì(€ô)ô((¼¨ØØØÔèÕÍ”Í½ÕÉ”µ¥‘•¹Ñ¥™¥••¹¡…¹Ð¹…µ•Ì°¹•Ù•ÈÑ¡”É…ÜÑ•¡¹¥…°%…Ì(€€Ñ¡”½¹±äÙ¥Í¥‰±”¹…µ”¸MÑÉ½¹•ÈÉ¥¹œÍÑ…ÑÌÉ•ÅÕ¥É”¥¹‘•Á•¹‘•¹Ñ±äÉ•½É‘•(€€Í…µ”µ•™™•Ð™…µ¥±ä9Í¥¹•Ù•Ñ½ÉÌ™½È‰½Ñ Ù…É¥…¹ÑÌ¸€¨¼)™Õ¹Ñ¥½¸•¹¡…¹ÑM½ÕÉ•9…µ”¡É½Ü¥ì(€½¹ÍÐÑ½­•¸õÉ½Üü¹Í¥µ}Ñ½­•¸ì(€¥˜¡ÑåÁ•½˜É½Üü¹½™™¥¥…±}¹…µ•}­¼ôôô‰ÍÑÉ¥¹œˆ˜™É½Ü¹½™™¥¥…±}¹…µ•}­¼¹ÑÉ¥´ ¤¤(€€€É•ÑÕÉ¸É½Ü¹½™™¥¥…±}¹…µ•}­¼¹ÑÉ¥´ ¤¹É•Á±…” ½x üè üë®²ÓªâÁó²Žó®²ÓªâÁó®ÎÓ²†Ã®²ÓªâÁó®Âc²žóªÂ²*Ó®ÎÓ¶bãªÖ±óªÂ²*Ñó®.“®š³®ÎÓ¶bãªÖ±ó®.“®š±ó¶"³ªÖ±ó®¢ã®š³®ÎÓ¶bãªÖ±ó®¢ã®š±ó²ZÓªæ£®ÎÓ¶bãªÖ±ó²ZÓªæ¡ó®NÅó®žw¶ó®Âqó²z—¶fQó¶^#®š±ó²Aó²z—ªÂEó²C®ª§®ÎÓ¶bãªÖ±ó²C®ª¥ó®ª¤¥qÌ¨¤ÿ®ž#®ÊW®Ú²^±qÌ©l·ŠOŠPéuqÌ¨½Ô°ˆˆ¤ì(€¥˜¡ÑåÁ•½˜Ñ½­•¸„ôô‰ÍÑÉ¥¹œ‰ñð„½y•¹¡…¹Ñ}m„µèÀ´å}t­}}m„µèÀ´å}t¬¼¹Ñ•ÍÐ¡Ñ½­•¸¤¤(€€€É•ÑÕÉ¸€‹²vÓ®šƒ®¾ã¶fW²vàˆì(€½¹ÍÐÝ½É‘ÌõÑ½­•¸¹ÍÁ±¥Ð ‰}|ˆ¥lÅt¹ÍÁ±¥Ð ‰|ˆ¤ì(€É•ÑÕÉ¸Ý½É‘Ì¹µ…À¡ÜôùÝlÁt¹Ñ½UÁÁ•É…Í” ¤­Ü¹Í±¥” Ä¤¤¹©½¥¸ ˆ€ˆ¤ì)ô)™Õ¹Ñ¥½¸Ù•É¥™¥•‘¹¡…¹ÑMÑ…ÑÌ¡É½Ü¥ì(€½¹ÍÐõÉ½Üü¹Ù•É¥™¥•‘}™¥á•‘}ì(€½¹ÍÐÍÑ…ÑÌõl‰É¥Ñ}É…Ñ¥¹œˆ°‰¡…ÍÑ•}É…Ñ¥¹œˆ°‰µ…ÍÑ•Éå}É…Ñ¥¹œˆ°‰Ù•ÉÍ…Ñ¥±¥Ñå}É…Ñ¥¹œ‰tì(€¥˜ …ññÑåÁ•½˜„ôô‰½‰©•Ð‰ñð(€€€€…ÍÑ…ÑÌ¹•Ù•Éä¡¬ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡m­t¤˜™m­tøôÀ˜™m­tðôÄÀÀÀÀÀ¤¤(€€€É•ÑÕÉ¸¹Õ±°ì(€É•ÑÕÉ¸ì)ô)™Õ¹Ñ¥½¸•¹¡…¹ÑI…Ñ¥¹1…‰•°¡É½Ü¥ì(€½¹ÍÐõÙ•É¥™¥•‘¹¡…¹ÑMÑ…ÑÌ¡É½Ü¤±¹…µ•Ìõì(€€€É¥Ñ}É…Ñ¥¹œè‹²æc®ªˆ±¡…ÍÑ•}É…Ñ¥¹œè‹ªÂ²4ˆ±µ…ÍÑ•Éå}É…Ñ¥¹œè‹¶*ç¶fPˆ°(€€€Ù•ÉÍ…Ñ¥±¥Ñå}É…Ñ¥¹œè‹²rƒ²^À‰ôì(€É•ÑÕÉ¸ý=‰©•Ð¹•¹ÑÉ¥•Ì¡¤¹™¥±Ñ•È ¡l±…µ½Õ¹Ñt¤ôù…µ½Õ¹ÐøÀ¤(€€€€¹µ…À ¡m¹…µ”±…µ½Õ¹Ñt¤ôù¹…µ•Ím¹…µ•t¬ˆ€¬ˆ­…µ½Õ¹Ð¤¹©½¥¸ ˆƒ
Ü€ˆ¤èˆˆì)ô)™Õ¹Ñ¥½¸•¹¡…¹ÑY¥Í¥‰±•1…‰•°¡É½Ü±…¹‘¥‘…Ñ”õ¹Õ±°¥ì(€½¹ÍÐ¹…µ”õ•¹¡…¹ÑM½ÕÉ•9…µ”¡É½Ü¤°ÍÑ…Ðõ•¹¡…¹ÑI…Ñ¥¹1…‰•°¡É½Ü¤ì(€¥˜¡ÍÑ…Ð¥É•ÑÕÉ¸¹…µ”¬ˆƒ
Ü€ˆ­ÍÑ…Ðì(€€¼¼-••À•á…ÐÍÑ…Ñ¥Œ!5X¥¸Ñ¡”É½Üì…±°½Ñ¡•È•™™•ÑÌ±¥Ù”¥¸Ñ¡”Ñ½½±Ñ¥À¸(€É•ÑÕÉ¸¹…µ”ì)ô)™Õ¹Ñ¥½¸Í½ÕÉ•MÕÁÁ½ÉÑ•‘MÑÉ½¹I¥¹¹¡…¹ÑÌ¡É½ÝÌ±…Ñ…±½œ¥ì(€½¹ÍÐÉ…Üõ…Ñ…±½œü¹•¹¡…¹Ñ}…¹‘¥‘…Ñ•Ìü¹¥Ñ•µÍññmtì(€½¹ÍÐÍ½ÕÉ•Ìõ¹•Ü5…À¡É…Ü¹™¥±Ñ•È¡àôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡à¹•¹¡…¹Ñ}¥¤¤(€€€€¹µ…À¡àôùmà¹•¹¡…¹Ñ}¥±át¤¤ì(€½¹ÍÐÍ¥¹±”ô¡É½Ü¤ôùì(€€€¥˜¡É½Ü¹Í±½Ð„ôô‰™¥¹•ÈÄ½™¥¹•ÈÈˆ¥É•ÑÕÉ¸¹Õ±°ì(€€€½¹ÍÐÍÉŒõÍ½ÕÉ•Ì¹•Ð¡É½Ü¹•¹¡…¹Ñ}¥¤±õÙ•É¥™¥•‘¹¡…¹ÑMÑ…ÑÌ¡É½Ü¤ì(€€€¥˜ …ÍÉññÍÉŒ¹Ñ½­•¸„ôõÉ½Ü¹Í¥µ}Ñ½­•¹ñð…ñð(€€€€€€€…l‰MQI=9I}YI%9Q}IA=IQˆ°‰]-I}YI%9Q}IA=IQ‰t(€€€€€€€€€¹¥¹±Õ‘•Ì¡ÍÉŒ¹ÁÉ•™•ÉÉ•‘}¥™}Í…µ•}•™™•Ñ}Í½ÕÉ”¤¥É•ÑÕÉ¸¹Õ±°ì(€€€½¹ÍÐÍÑ…ÐõÍÉŒ¹•™™•Ñ}™…µ¥±äì(€€€¥˜ …l‰É¥Ñ}É…Ñ¥¹œˆ°‰¡…ÍÑ•}É…Ñ¥¹œˆ°‰µ…ÍÑ•Éå}É…Ñ¥¹œˆ°(€€€€€€€€€€‰Ù•ÉÍ…Ñ¥±¥Ñå}É…Ñ¥¹œ‰t¹¥¹±Õ‘•Ì¡ÍÑ…Ð¥ññmÍÑ…ÑtôôôÁñð(€€€€€€=‰©•Ð¹•¹ÑÉ¥•Ì¡¤¹Í½µ” ¡m¬±Ùt¤ôù¬„ôõÍÑ…Ð˜™Ø„ôôÀ¤¤(€€€€€É•ÑÕÉ¸¹Õ±°ì(€€€€¼¼™…µ¥±äÍ½ÕÉ”¥Ì…‘Ù¥Í½Éäì½¹±ä„Í¥¹•Á½Í¥Ñ¥Ù”Í…±…È…¸(€€€€¼¼Á…ÉÑ¥¥Á…Ñ”°…¹Ñ¡”ÍÑÉ½¹•È…¹‘¥‘…Ñ”µÕÍÐ¡…Ù”ÍÑÉ¥Ñ±äµ½É”¸(€€€É•ÑÕÉ¸í™…µ¥±äéÍÑ…Ð±Ù…±Õ”émÍÑ…Ñt±­¥¹éÍÉŒ¹ÁÉ•™•ÉÉ•‘}¥™}Í…µ•}•™™•Ñ}Í½ÕÉ•ôì(€ôì(€É•ÑÕÉ¸É½ÝÌ¹™¥±Ñ•È¡É½Üôùì(€€€½¹ÍÐ¥¹™¼õÍ¥¹±”¡É½Ü¤ì(€€€¥˜ …¥¹™½ññ¥¹™¼¹­¥¹„ôô‰]-I}YI%9Q}IA=IQˆ¥É•ÑÕÉ¸ÑÉÕ”ì(€€€É•ÑÕÉ¸€…É½ÝÌ¹Í½µ”¡½Ñ¡•Èôùì(€€€€€½¹ÍÐÍÑÉ½¹œõÍ¥¹±”¡½Ñ¡•È¤ì(€€€€€É•ÑÕÉ¸ÍÑÉ½¹œ˜™ÍÑÉ½¹œ¹­¥¹ôôô‰MQI=9I}YI%9Q}IA=IQˆ˜˜(€€€€€€€ÍÑÉ½¹œ¹™…µ¥±äôôõ¥¹™¼¹™…µ¥±ä˜™ÍÑÉ½¹œ¹Ù…±Õ”ù¥¹™¼¹Ù…±Õ”˜˜(€€€€€€€½Ñ¡•È¹Í±½ÐôôõÉ½Ü¹Í±½Ðì(€€€ô¤ì(€ô¤ì)ô((¼¼Q¡”¥¹ÍÑ…±±•Í•…Í½¸¥ÌÑ¡”½¹±ä½ÁÑ¥½¹…°µ½¹ÍÕµ…‰±”½ÁÑ¥½¸½Ý¹•È¸)™Õ¹Ñ¥½¸Íå¹%¹ÍÑ…±±•‘=ÁÑ¥½¹…±½¹ÍÕµ…‰±•Ì¡…Ñ…±½œ¥ì(€¥˜ …ÍÑ…Ñ”¹½ÁÑ¥½¹Ì¥É•ÑÕÉ¸ì(€½¹ÍÐÁ…å±½…õ…Ñ…±½œü¹¥¹ÍÑ…±±•‘}½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•}¡½¥•Ìì(€½¹ÍÐ•á…Ðõ…Ñ…±½œü¹Í½ÕÉ•}Í½Á”ôôô(€€€€€€€‰YI%%}%9MQ11}XÈÄÉ}=AQ%=9}Q1=ˆ€˜˜(€€€€½ym„µ˜À´åuìØÑô¼¹Ñ•ÍÐ¡…Ñ…±½œ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔÙñðˆˆ¤€˜˜(€€€Á…å±½…ü¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôôô(€€€€€…Ñ…±½œ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ€˜˜(€€€Á…å±½…ü¹Í¡•µ„ôôô‰ØÄÄÍ}ÕÉÉ•¹Ñ}Í•…Í½¹}½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•Í}ØÄˆ€˜˜(€€€Á…å±½…ü¹Í½ÕÉ•}‘•™…Õ±Ñ}Í¥µ}Ñ½­•¸ôôô‰‘¥Í…‰±•ˆì(€½¹ÍÐ½É¥¥¹…°õÍÑ…Ñ”¹‘•™…Õ±Ñ=ÁÑ¥½¹…±¡½¥•Íñð(€€€í™½½él‰Í½ÕÉ•}‘•™…Õ±Ð‰t±Á½Ñ¥½¸él‰Í½ÕÉ•}‘•™…Õ±Ð‰t°(€€€€…Õµ•¹Ñ…Ñ¥½¸él‰Í½ÕÉ•}‘•™…Õ±Ð‰uôì(€½¹ÍÐ…ÁÁÉ½Ù•ô¡•á…ÐýÁ…å±½…é½É¥¥¹…°¤ì(€½¹ÍÐ¹•áÐõì¸¸¹…ÁÁÉ½Ù•°(€€€Í¡•µ„è‰ØÄÄÍ}ÕÉÉ•¹Ñ}Í•…Í½¹}½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•Í}ØÄˆ°(€€€Í½ÕÉ•}‘•™…Õ±Ñ}Í¥µ}Ñ½­•¸è‰‘¥Í…‰±•ˆ°(€€€‘¥…µ½¹‘}¥élÁt±½µ¹¥Õµ}Ñ…±•¹ÑÌél‰Í½ÕÉ•}‘•™…Õ±Ð‰uôì(€ÍÑ…Ñ”¹½ÁÑ¥½¹Ì¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÑ}¡½¥•Ìõ¹•áÐì(€€¼¼AÉ•Á…É…Ñ¥½¸¡½¥•Ì…É”U$¥¹Ñ•¹Ð½¹±ä¸‰Õ¥±‘I•ÅÕ•ÍÐ½¹Ñ¥¹Õ•ÌÑ¼(€€¼¼½¹ÍÕµ”¹•áÐ€¡Ñ¡”•á…Ð¥¹ÍÑ…±±•É•¥ÍÑÉä¤°¹•Ù•ÈÑ¡¥Ì‘¥ÍÁ±…äµ•¹Ô¸(€ÍÑ…Ñ”¹½ÁÑ¥½¹…±AÉ•Á…É…Ñ¥½¹5•¹Ôõ•á…Ðý¹Õ±°é½µµ½¹=ÁÑ¥½¹…±AÉ•Á…É…Ñ¥½¹5•¹Ô¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¤ì(€½¹ÍÐµ•¹ÔõÍÑ…Ñ”¹½ÁÑ¥½¹…±AÉ•Á…É…Ñ¥½¹5•¹Õññ¹•áÐì(€™½È¡½¹ÍÐ¹…µ”½˜l‰™½½ˆ°‰Á½Ñ¥½¸ˆ°‰…Õµ•¹Ñ…Ñ¥½¸‰t¥ì(€€€½¹ÍÐ…±±½Ý•õÉÉ…ä¹¥ÍÉÉ…ä¡µ•¹Õm¹…µ•t¤˜˜(€€€€€µ•¹Õm¹…µ•t¹¥¹±Õ‘•Ì ‰Í½ÕÉ•}‘•™…Õ±Ðˆ¤ü(€€€€€€€µ•¹Õm¹…µ•tél‰Í½ÕÉ•}‘•™…Õ±Ð‰tì(€€€½¹ÍÐ‘¥ÍÁ±…åI½ÝÌô¡ÉÉ…ä¹¥ÍÉÉ…ä¡µ•¹Ô¹¥Ñ•µÌ¤ü(€€€€€µ•¹Ô¹¥Ñ•µÌémt¤¹™¥±Ñ•È¡¥Ñ•´ôù¥Ñ•´¹­¥¹ôôõ¹…µ”˜™…±±½Ý•¹¥¹±Õ‘•Ì¡¥Ñ•´¹Í¥µ}Ñ½­•¸¤¤(€€€€€€¹µ…À¡¥Ñ•´ôø¡íÑ½­•¸é¥Ñ•´¹Í¥µ}Ñ½­•¸±ÅÕ…±¥Ñäé¥Ñ•´¹ÅÕ…±¥Ñä°(€€€€€€€±…‰•°è¡ÑåÁ•½˜¥Ñ•´¹½™™¥¥…±}¹…µ•}­¼ôôô‰ÍÑÉ¥¹œˆ˜˜(€€€€€€€€€€¥Ñ•´¹½™™¥¥…±}¹…µ•}­¼¹ÑÉ¥´ ¤ôôõ¥Ñ•´¹½™™¥¥…±}¹…µ•}­¼˜˜(€€€€€€€€€€¥Ñ•´¹½™™¥¥…±}¹…µ•}­¼¹±•¹Ñ øÀ˜™¥Ñ•´¹½™™¥¥…±}¹…µ•}­¼¹±•¹Ñ ðôÈÀÀü(€€€€€€€€€€¥Ñ•´¹½™™¥¥…±}¹…µ•}­¼é¥Ñ•´¹±…‰•°¤°(€€€€€€€¥Ñ•µ%é¥Ñ•´¹¥Ñ•µ}¥°(€€€€€€€•™™•ÐéÑåÁ•½˜¥Ñ•´¹½™™¥¥…±}•™™•Ñ}­¼ôôô‰ÍÑÉ¥¹œˆ˜˜(€€€€€€€€€¥Ñ•´¹½™™¥¥…±}•™™•Ñ}­¼¹±•¹Ñ ðôØÀÀý¥Ñ•´¹½™™¥¥…±}•™™•Ñ}­¼èˆ‰ô¤¤ì(€€€½¹ÍÐ±…‰•±½Õ¹ÑÌõ¹•Ü5…À ¤ì(€€€™½È¡½¹ÍÐÉ½Ü½˜‘¥ÍÁ±…åI½ÝÌ¤(€€€€€±…‰•±½Õ¹ÑÌ¹Í•Ð¡É½Ü¹±…‰•°°¡±…‰•±½Õ¹ÑÌ¹•Ð¡É½Ü¹±…‰•°¥ñðÀ¤¬Ä¤ì(€€€€¼¼ÅÕ…±¥ÑäÑÉ…‘•½™˜¥Ì„É•…°…µ•Á±…ä¡½¥”°¹½Ð„‘ÕÁ±¥…Ñ”¸(€€€€¼¼‘ÅÕ…±¥Ñä½¹±äÝ¡•¸¹…µ•Ì½±±¥‘”ì„Í½±”Ù•É¥™¥•É…¹¬ÍÑ…åÌÍ¥µÁ±”¸(€€€½¹ÍÐ¹…µ•Ìõ¹•Ü5…À¡‘¥ÍÁ±…åI½ÝÌ¹µ…À¡É½ÜôùmÉ½Ü¹Ñ½­•¸±É½Ü¹±…‰•°¬(€€€€€€¡±…‰•±½Õ¹ÑÌ¹•Ð¡É½Ü¹±…‰•°¤øÄ˜™9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Ü¹ÅÕ…±¥Ñä¤˜™É½Ü¹ÅÕ…±¥ÑäøÀü(€€€€€€€€ˆƒ
Üƒ¶J#²ž €ˆ­É½Ü¹ÅÕ…±¥Ñäèˆˆ¥t¤¤ì(€€€½¹ÍÐ¹½‘”ô¡¹…µ”¤±ÁÉ•Ù¥½ÕÍ±äõ™¥•±¡¹…µ”¤ì(€€€½¹ÍÐÁÉ¥½Èõ¹½‘”¹Í•±•Ñ•‘=ÁÑ¥½¹Ìü¹lÁtì(€€€½¹ÍÐ•áÁ±¥¥ÐõÍÑ…Ñ”¹½ÁÑ¥½¹…±ÕÑ¼ü¹m¹…µ•t„ôõÑÉÕ”ì(€€€½¹ÍÐÁÉ¥½É1…‰•°õÁÉ¥½Èü¹‘…Ñ…Í•Ðü¹Õ¹Ù•É¥™¥•‘1…‰•±ññÁÉ¥½Èü¹Ñ•áÑ½¹Ñ•¹ÑññÁÉ•Ù¥½ÕÍ±äì(€€€Á½ÁÕ±…Ñ•M•±•Ð¡¹…µ”±…±±½Ý•±Ñ½­•¸ôø(€€€€€€Ñ½­•¸ôôô‰Í½ÕÉ•}‘•™…Õ±Ðˆü¡¹…µ”ôôô‰…Õµ•¹Ñ…Ñ¥½¸ˆü(€€€€€€€€€‹®¾ã²
³²j¤€£²vÓ®Ê ƒ².s²š0ƒªâÃ®Îà¤ˆè‹®¾ã²
³²j¤ˆ¤è(€€€€€€€¡¹…µ•Ì¹•Ð¡Ñ½­•¸¥ññÑ½­•¸¹É•Á±…” ½|½œ°ˆ€ˆ¤¤¤ì(€€€™½È¡½¹ÍÐ½ÁÐ½˜¹½‘”¹½ÁÑ¥½¹Ì¥ì(€€€€€½¹ÍÐÉ½Üõ‘¥ÍÁ±…åI½ÝÌ¹™¥¹¡ÈôùÈ¹Ñ½­•¸ôôõ½ÁÐ¹Ù…±Õ”¤ì(€€€€€¥˜ …É½Ü¥½¹Ñ¥¹Õ”ì(€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•	…Í•9…µ”õÉ½Ü¹±…‰•°í½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•EÕ…±¥ÑäõMÑÉ¥¹œ¡É½Ü¹ÅÕ…±¥Ñäüüˆˆ¤ì(€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥••Ñ…¥°õÉ½Ü¹•™™•Ðì(€€€€€¥˜¡9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Ü¹¥Ñ•µ%¤˜™É½Ü¹¥Ñ•µ%øÀ¤(€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•%Ñ•µ%õMÑÉ¥¹œ¡É½Ü¹¥Ñ•µ%¤ì(€€€ô(€€€€¼¼¹Ù¥É½¹µ•¹ÐÉ•‰¥¹‘¥¹œ‘•±¥‰•É…Ñ•±ä±•…ÉÌ…ÁÁÉ½Ù…°‰•™½É”Ñ¡”¹•Ü(€€€€¼¼…Ñ…±½Õ”…ÉÉ¥Ù•Ì¸¼¹½ÐÑÕÉ¸Ñ¡…ÐÑÉ…¹Í¥•¹Ð…À¥¹Ñ¼…¸•áÁ±¥¥Ð(€€€€¼¼€‰½™˜ˆ¡½¥”¸-••ÀÕ¹…ÁÁÉ½Ù•¥¹Ñ•¹Ð‘¥ÍÁ±…äµ½¹±ä°¹•Ù•È¥¸¹•áÑ€¸(€€€¥˜¡•áÁ±¥¥Ð˜™ÁÉ•Ù¥½ÕÍ±ä˜™ÁÉ•Ù¥½ÕÍ±ä„ôô‰Í½ÕÉ•}‘•™…Õ±Ðˆ˜˜……±±½Ý•¹¥¹±Õ‘•Ì¡ÁÉ•Ù¥½ÕÍ±ä¤¥ì(€€€€€½¹ÍÐ½±õ½ÁÑ¥½¸¡ÁÉ•Ù¥½ÕÍ±ä±ÁÉ¥½É1…‰•°¬ˆƒ
Üƒ¶fcªÊôƒ²z³¶fW²vàƒ¶V²jPˆ¤ì(€€€€€½±¹‘…Ñ…Í•Ð¹¡¥ÍÑ½É¥Œô‰ÑÉÕ”ˆì(€€€€€½±¹‘…Ñ…Í•Ð¹Õ¹Ù•É¥™¥•‘1…‰•°õÁÉ¥½É1…‰•°ì(€€€€€½±¹‘¥Í…‰±•õÑÉÕ”ì(€€€€€¹½‘”¹…ÁÁ•¹‘¡¥±¡½±¤ì(€€€ô(€€€¹½‘”¹Ù…±Õ”ô¡…±±½Ý•¹¥¹±Õ‘•Ì¡ÁÉ•Ù¥½ÕÍ±ä¥ñð(€€€€€€¡•áÁ±¥¥Ð˜™ÁÉ•Ù¥½ÕÍ±ä˜™ÁÉ•Ù¥½ÕÍ±ä„ôô‰Í½ÕÉ•}‘•™…Õ±Ðˆ¤¤ýÁÉ•Ù¥½ÕÍ±äè‰Í½ÕÉ•}‘•™…Õ±Ðˆì(€ô(€É•™É•Í¡•™…Õ±Ñ½¹ÍÕµ…‰±•MÕµµ…É¥•Ì ¤ì)ô)™Õ¹Ñ¥½¸É•ÍÑ½É•…Ñ…±½Õ•M•±•Ñ¥½¸¡¹½‘”±ÁÉ¥½È¥ì(€¥˜ …ÁÉ¥½Èü¹Ù…±Õ”¥É•ÑÕÉ¸ì(€½¹ÍÐÕÉÉ•¹ÐõÉÉ…ä¹™É½´¡¹½‘”¹½ÁÑ¥½¹Ì¤¹™¥¹¡¼ôù¼¹Ù…±Õ”ôôõÁÉ¥½È¹Ù…±Õ”¤ì(€¥˜ …ÕÉÉ•¹Ð¥ì(€€€½¹ÍÐ½±õ½ÁÑ¥½¸¡ÁÉ¥½È¹Ù…±Õ”±ÁÉ¥½È¹±…‰•°¬ˆƒ
Üƒ¶fcªÊôƒ²z³¶fW²vàƒ¶V²jPˆ¤ì(€€€½±¹‘…Ñ…Í•Ð¹¡¥ÍÑ½É¥Œô‰ÑÉÕ”ˆì(€€€½±¹‘…Ñ…Í•Ð¹Õ¹Ù•É¥™¥•‘1…‰•°õÁÉ¥½È¹±…‰•°ì(€€€½±¹‘¥Í…‰±•õÑÉÕ”ì(€€€¹½‘”¹…ÁÁ•¹‘¡¥±¡½±¤ì(€ô(€¹½‘”¹Ù…±Õ”õÁÉ¥½È¹Ù…±Õ”ì(€€¼¼-••ÀÑ¡”•µÁÑä¡½¥”…Ù…¥±…‰±”•Ù•¸Ý¡•¸Ñ¡”½¹±äÍ…Ù•Í•±•Ñ¥½¸(€€¼¼¥ÌÕ¹…ÁÁÉ½Ù•¸Q¡”½ÁÑ¥½¸¥ÑÍ•±˜ÍÑ…åÌ‘¥Í…‰±•ì…ÁÁÉ½Ù…°¥ÌÕ¹¡…¹•¸(€¹½‘”¹‘¥Í…‰±•õ™…±Í”ì)ô)™Õ¹Ñ¥½¸É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡…Ñ…±½œ±ÁÉ•Í•ÉÙ•á…Ñ=ÁÑ¥½¹…°õ™…±Í”¤ì(€¥˜ ……Ñ…±½ññ…Ñ…±½œ¹Í½ÕÉ•}Í½Á”„ôô‰YI%%}%9MQ11}XÈÄÉ}=AQ%=9}Q1=‰ñð(€€€€…Ñ…±½œ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ„ôõÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹…Ñ…±½M½Á”ü¹Í¡„¤(€€€ÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹…Ñ…±½M½Á”õ¹Õ±°ì(€½¹ÍÐ‘¥É•ÑM±½ÑM•±•Ñ½ÉÌõ=‰©•Ð¹™É½µ¹ÑÉ¥•Ì¡ml‰¡•…ˆ°‰•¹Øµ•¹¡…¹Ðµ¡•±´‰t±l‰¹•¬ˆ°‰•¹Øµ•¹¡…¹Ðµ¹•¬‰t°(€€€l‰Í¡½Õ±‘•ÉÌˆ°‰•¹Øµ•¹¡…¹ÐµÍ¡½Õ±‘•ÉÌ‰t±l‰‰…¬ˆ°‰•¹Øµ•¹¡…¹Ðµ‰…¬‰t°(€€€l‰¡•ÍÐˆ°‰•¹Øµ•¹¡…¹Ðµ¡•ÍÐ‰t±l‰ÝÉ¥ÍÑÌˆ°‰•¹Øµ•¹¡…¹ÐµÝÉ¥ÍÑÌ‰t°(€€€l‰¡…¹‘Ìˆ°‰•¹Øµ•¹¡…¹Ðµ¡…¹‘Ì‰t±l‰Ý…¥ÍÐˆ°‰•¹Øµ•¹¡…¹ÐµÝ…¥ÍÐ‰t°(€€€l‰±•Ìˆ°‰•¹Øµ•¹¡…¹Ðµ±•Ì‰t±l‰™••Ðˆ°‰•¹Øµ•¹¡…¹Ðµ‰½½ÑÌ‰t°(€€€l‰µ…¥¹}¡…¹ˆ°‰•¹Øµ•¹¡…¹ÐµÝ•…Á½¸‰t±l‰½™™}¡…¹ˆ°‰•¹Øµ•¹¡…¹Ðµ½™™¡…¹‰ut¤ì(€½¹ÍÐ¥‘Ìõl‰‘­}ÉÕ¹•}µ…¥¸ˆ°‰‘­}ÉÕ¹•}½™˜ˆ°‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄˆ°(€€€€‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈˆ°¸¸¹=‰©•Ð¹Ù…±Õ•Ì¡‘¥É•ÑM±½ÑM•±•Ñ½ÉÌ¥tì(€½¹ÍÐÍ¹…ÁÍ¡½Ðõ¥ôùì(€€€½¹ÍÐ¹½‘”ô¡¥¤±Ù…±Õ”õ¹½‘”¹Ù…±Õ”ì(€€€¥˜ …Ù…±Õ”¥É•ÑÕÉ¸¹Õ±°ì(€€€½¹ÍÐÍ•±•Ñ•õÉÉ…ä¹™É½´¡¹½‘”¹½ÁÑ¥½¹Ì¤¹™¥¹¡¼ôù¼¹Ù…±Õ”ôôõÙ…±Õ”¤ì(€€€É•ÑÕÉ¸íÙ…±Õ”±±…‰•°éÍ•±•Ñ•ü¹‘…Ñ…Í•Ðü¹Õ¹Ù•É¥™¥•‘1…‰•±ññÍ•±•Ñ•ü¹Ñ•áÑ½¹Ñ•¹ÑññÙ…±Õ•ôì(€ôì(€½¹ÍÐÁÉ¥½Èõ¹•Ü5…À¡¥‘Ì¹µ…À¡¥ôùm¥±Í¹…ÁÍ¡½Ð¡¥¥t¤¤ì(€€¼¼=±‘•ÈÍ•ÍÍ¥½¹Ìµ…äÕÍ”½¹±äÑ¡”¡¥‘‘•¸Í¥¹±”µÍ±½Ðµ¥ÉÉ½È¸I•½Ù•È(€€¼¼Ñ¡…Ð¥¹Ñ•¹Ð¥¹Ñ¼Ñ¡”Ù¥Í¥‰±”Á¡åÍ¥…°Í±½Ð°¹½Ð„Í•½¹•¹¡…¹Ð¸(€½¹ÍÐ±•…äõÍ¹…ÁÍ¡½Ð ‰Í•…Í½¹}•¹¡…¹Ñ}½Ñ¡•Èˆ¤ì(€½¹ÍÐ±•…åM±½Ðõ±•…ä˜™‘¥É•ÑM±½ÑM•±•Ñ½ÉÍm±•…ä¹Ù…±Õ”¹ÍÁ±¥Ð ˆèˆ¥lÁutì(€¥˜¡±•…åM±½Ð˜˜…ÁÉ¥½È¹•Ð¡±•…åM±½Ð¤¥ÁÉ¥½È¹Í•Ð¡±•…åM±½Ð±±•…ä¤ì(€É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½¡½¥•Ì¡…Ñ…±½œ±‘¥É•ÑM±½ÑM•±•Ñ½ÉÌ±ÁÉ•Í•ÉÙ•á…Ñ=ÁÑ¥½¹…°¤ì(€€¼¼M½ÕÉ”µ½¹±ä¥¹Ñ•¹Ð¥Ì…Ù…¥±…‰±”½¹±ä‰•™½É”…¸•á…Ð•¹Ù¥É½¹µ•¹Ð¥Ì(€€¼¼‰½Õ¹¸9½Éµ…°ÁÉ•Á…É…Ñ¥½¸É•ÍÑ½É•ÌÑ¡”•á…Ð…Ñ…±½Õ”‰•™½É”MÑ…ÉÐ¸(€€¼¼9¼‘É…™Ð%•¹Ñ•ÉÌ¥¹ÍÑ…±±•‘Á%‘Ì½¥¹ÍÑ…±±•‘=Ñ¡•ÉÁ¡½¥•Ì¸(€…ÁÁ•¹‘½µµ½¹¹¡…¹ÑAÉ•Á…É…Ñ¥½¸¡…Ñ…±½œ±‘¥É•ÑM±½ÑM•±•Ñ½ÉÌ¤ì(€™½È¡½¹ÍÐ¥½˜¥‘Ì¥ì(€€€½¹ÍÐÍ…Ù•õÁÉ¥½È¹•Ð¡¥¤ì(€€€¥˜ …Í…Ù•¥½¹Ñ¥¹Õ”ì(€€€¥˜¡¥¹ÍÑ…ÉÑÍ]¥Ñ  ‰‘­}ÉÕ¹•|ˆ¤¥ì(€€€€€½¹ÍÐÍÁ•Œõ™¥•± ‰ÍÁ•Œˆ¤ì(€€€€€½¹ÍÐ™½É´õÍÑ…Ñ”¹Í•…Í½¹•…Èü¹Ý•…Á½¹}™½ÉµÌü¹mÍÁ•tì(€€€€€¥˜ …ÍÁ•Œ¹ÍÑ…ÉÑÍ]¥Ñ  ‰‘•…Ñ¡­¹¥¡Ð¼ˆ¥ñð(€€€€€€€€€¡¥ôôô‰‘­}ÉÕ¹•}½™˜ˆ˜™™½É´˜™™½É´„ôô‰‘Õ…±}½¹•}¡…¹ˆ¤¥½¹Ñ¥¹Õ”ì(€€€ô(€€€É•ÍÑ½É•…Ñ…±½Õ•M•±•Ñ¥½¸ ¡¥¤±Í…Ù•¤ì(€ô(€€¼¼¼¹½Ð½¹™±…Ñ”‘•±¥‰•É…Ñ”¹½¸µÕÍ”Ý¥Ñ …¸Õ¹…Ù…¥±…‰±”Í½ÕÉ”¸(€™½È¡½¹ÍÐ¥½˜l‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄˆ°‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈˆ°¸¸¹=‰©•Ð¹Ù…±Õ•Ì¡‘¥É•ÑM±½ÑM•±•Ñ½ÉÌ¥t¥ì(€€€½¹ÍÐ¹½‘”ô¡¥¤±½ÁÑ¥½¹ÌõÉÉ…ä¹™É½´¡¹½‘”¹½ÁÑ¥½¹Ì¤ì(€€€½¹ÍÐ•µÁÑäõ½ÁÑ¥½¹Ì¹™¥¹¡¼ôø…¼¹Ù…±Õ”¤ì(€€€¥˜¡•µÁÑä¥•µÁÑä¹Ñ•áÑ½¹Ñ•¹Ðõ½ÁÑ¥½¹Ì¹Í½µ”¡¼ôù¼¹Ù…±Õ”˜˜…¼¹‘¥Í…‰±•˜™¼¹‘…Ñ…Í•Ðü¹¡¥ÍÑ½É¥Œ„ôô‰ÑÉÕ”ˆ¤ü(€€€€€€‹®ž#®ÊW®Ú²^°ƒ®¾ã²
³²j¤ˆé¹½‘”¹Ù…±Õ”ü‹²ƒ¶tƒ¶VÓ²‚pˆè‹®ž#®ÊW®Ú²^°ƒ¶fW²vàƒ¶V²jPˆì(€ô(€¥˜¡ÑåÁ•½˜Íå¹=™™¡…¹‘¹¡…¹ÑÙ…¥±…‰¥±¥Ñäôôô‰™Õ¹Ñ¥½¸ˆ¥Íå¹=™™¡…¹‘¹¡…¹ÑÙ…¥±…‰¥±¥Ñä ¤ì(€½¹ÍÐ…Ñ¥Ù”õ=‰©•Ð¹Ù…±Õ•Ì¡‘¥É•ÑM±½ÑM•±•Ñ½ÉÌ¤¹µ…À¡¥ôø¡¥¤¹Ù…±Õ”¤¹™¥±Ñ•È¡	½½±•…¸¤ì(€½¹ÍÐµ¥ÉÉ½Èô ‰Í•…Í½¹}•¹¡…¹Ñ}½Ñ¡•Èˆ¤ì(€€¼¼=¹±äµ¥ÉÉ½È„Í¥¹±”ÕÉÉ•¹Ñ±ä½™™•É•Í±½Ð¸¸Õ¹…ÁÁÉ½Ù•Ù¥Í¥‰±”(€€¼¼Í•±•Ñ¥½¸¥Ì…±É•…‘ä‰±½­•‰äÑ¡”•á¥ÍÑ¥¹œÁ¡åÍ¥…°µÍ±½ÐÕ…É¸(€µ¥ÉÉ½È¹Ù…±Õ”õ…Ñ¥Ù”¹±•¹Ñ ôôôÄ˜™ÉÉ…ä¹™É½´¡µ¥ÉÉ½È¹½ÁÑ¥½¹Ì¤¹Í½µ”¡¼ôø(€€€¼¹Ù…±Õ”ôôõ…Ñ¥Ù•lÁt˜˜…¼¹‘¥Í…‰±•¤ý…Ñ¥Ù•lÁtèˆˆì)ô)™Õ¹Ñ¥½¸…ÁÁ•¹‘½µµ½¹¹¡…¹ÑAÉ•Á…É…Ñ¥½¸¡…Ñ…±½œ±‘¥É•ÑM±½ÑM•±•Ñ½ÉÌ¥ì(€ÍÑ…Ñ”¹½µµ½¹¹¡…¹ÑAÉ•Á…É…Ñ¥½¹M¡½Ý¸õ™…±Í”ì(€½¹ÍÐ‘…Ñ„õÍÑ…Ñ”¹½¥±…Ñ…±½œ±Í½ÕÉ”õ‘…Ñ„ü¹•¹¡…¹Ñ}ÁÉ•Á…É…Ñ¥½¹}Í½ÕÉ”ì(€¥˜¡…Ñ…±½ñð…Í½ÕÉ”¥É•ÑÕÉ¸ì(€½¹ÍÐ‰Õ¥±õ™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…•ñð(€€€ÍÑ…Ñ”¹™±…Í­AÉ•Á…É…Ñ¥½¹	Õ¥±‘É½µQ¡¥ÍA…”ì(€¥˜ …‰Õ¥±‘ññ‘…Ñ„¹Í¡•µ„„ôô‰ØÄÄÍ}Ù•É¥™¥•‘}¥¹ÍÑ…±±•‘}½¥±}±½…‘½ÕÑÍ}ØÄ‰ñð(€€€€‘…Ñ„¹…µ•}‰Õ¥±„ôõ‰Õ¥±‘ññÍ½ÕÉ”¹…µ•}‰Õ¥±„ôõ‰Õ¥±‘ñð(€€€€Í½ÕÉ”¹ÍÑ…ÑÕÌ„ôô‰M=UI}%9Q%%}AIAIQ%=9}=91d‰ñð(€€€€Í½ÕÉ”¹ÉÕ¹Ñ¥µ•}Í•±•Ñ…‰±”„ôõ™…±Í•ñð…ÉÉ…ä¹¥ÍÉÉ…ä¡Í½ÕÉ”¹¥Ñ•µÌ¤¥É•ÑÕÉ¸ì(€½¹ÍÐ™½É´õÍÑ…Ñ”¹Í•…Í½¹•…Èü¹Ý•…Á½¹}™½ÉµÌü¹m™¥•± ‰ÍÁ•Œˆ¥tì(€½¹ÍÐÍ±½ÑÌõì¸¸¹‘¥É•ÑM±½ÑM•±•Ñ½ÉÌ±™¥¹•ÈÄè‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄˆ°(€€€™¥¹•ÈÈè‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈ‰ôì(€±•Ð½Õ¹ÐôÀì(€™½È¡½¹ÍÐÉ½Ü½˜Í½ÕÉ”¹¥Ñ•µÌ¥ì(€€€¥˜ …9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Ü¹•¹¡…¹Ñ}¥¥ññÉ½Ü¹•¹¡…¹Ñ}¥ðôÁñð(€€€€€€€…9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Ü¹Á¡åÍ¥…±}ÍÉ½±±}¥Ñ•µ}¥¥ññÉ½Ü¹Á¡åÍ¥…±}ÍÉ½±±}¥Ñ•µ}¥ðôÁñð(€€€€€€€…9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Ü¹¡¥¡•ÍÑ}Ù•É¥™¥•‘}ÅÕ…±¥Ñå}É…¹¬¥ññÉ½Ü¹¡¥¡•ÍÑ}Ù•É¥™¥•‘}ÅÕ…±¥Ñå}É…¹¬ðôÁñð(€€€€€€€„½y•¹¡…¹Ñ}m„µèÀ´å}t­}}m„µèÀ´å}t¬¼¹Ñ•ÍÐ¡É½Ü¹Í¥µ}Ñ½­•¹ñðˆˆ¥ñð(€€€€€€É½Ü¹ÍÑ…ÑÕÌ„ôô‰M=UI}%9Q%%}AIAIQ%=9}=91d‰ññÉ½Ü¹ÕÍ•É}Í•±•Ñ…‰±”„ôõ™…±Í”¥½¹Ñ¥¹Õ”ì(€€€½¹ÍÐ…ÁÁ±¥…‰±”õÉ½Ü¹Í±½Ðôôô‰™¥¹•ÈÄ½™¥¹•ÈÈˆýl‰™¥¹•ÈÄˆ°‰™¥¹•ÈÈ‰tè(€€€€€É½Ü¹Í±½Ðôôô‰]A=9}MU	1MM}9=Q}eQ}UMI}M1=Q}IQ%%ˆü(€€€€€€€€¡l‰‘Õ…±}½¹•}¡…¹ˆ°‰‘Õ…±}ÑÝ½}¡…¹‰t¹¥¹±Õ‘•Ì¡™½É´¤ýl‰µ…¥¹}¡…¹ˆ°‰½™™}¡…¹‰tél‰µ…¥¹}¡…¹‰t¤è(€€€€€€€mÉ½Ü¹Í±½Ñtì(€€€™½È¡½¹ÍÐÍ±½Ð½˜…ÁÁ±¥…‰±”¥ì(€€€€€¥˜ …=‰©•Ð¹¡…Í=Ý¸¡Í±½ÑÌ±Í±½Ð¤¥½¹Ñ¥¹Õ”ì(€€€€€½¹ÍÐ¹½‘”ô¡Í±½ÑÍmÍ±½Ñt¤±Ù…±Õ”õÍ±½Ð¹ÍÑ…ÉÑÍ]¥Ñ  ‰™¥¹•Èˆ¤ü(€€€€€€€MÑÉ¥¹œ¡É½Ü¹•¹¡…¹Ñ}¥¤éÍ±½Ð¬ˆèˆ­É½Ü¹•¹¡…¹Ñ}¥ì(€€€€€¥˜¡ÉÉ…ä¹™É½´¡¹½‘”¹½ÁÑ¥½¹Ì¤¹Í½µ”¡¼ôù¼¹Ù…±Õ”ôôõÙ…±Õ”¤¥½¹Ñ¥¹Õ”ì(€€€€€½¹ÍÐ¹…µ”õ•¹¡…¹ÑM½ÕÉ•9…µ”¡É½Ü¤±½ÁÐõ½ÁÑ¥½¸¡Ù…±Õ”±¹…µ”¬ˆƒ
Üƒ²‚²j¤ƒ¶fW²vàƒ¶V²jPˆ¤ì(€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•	…Í•9…µ”õ¹…µ”í½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•9…µ•-¥¹ô‰•¹¡…¹Ðˆì(€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•MÕ™™¥àôˆƒ
Üƒ²‚²j¤ƒ¶fW²vàƒ¶V²jPˆì(€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•%Ñ•µ%õMÑÉ¥¹œ¡É½Ü¹Á¡åÍ¥…±}ÍÉ½±±}¥Ñ•µ}¥¤ì(€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥••Ñ…¥°õÉ½Ü¹½™™¥¥…±}•™™•Ñ}­½ññÉ½Ü¹Í½ÕÉ•}•™™•Ñ}‘¥ÍÁ±…åñðˆˆì(€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹ÁÉ•Á…É…Ñ¥½¸ô‰ÑÉÕ”ˆì(€€€€€¹½‘”¹…ÁÁ•¹‘¡¥±¡½ÁÐ¤í¹½‘”¹‘¥Í…‰±•õ™…±Í”í½Õ¹Ð¬¬ì(€€€ô(€ô(€ÍÑ…Ñ”¹½µµ½¹¹¡…¹ÑAÉ•Á…É…Ñ¥½¹M¡½Ý¸õ½Õ¹ÐøÀì(€¥˜¡½Õ¹Ð¤€ ‰Í•…Í½¸µ½ÁÑ¥½¸µ…Ñ…±½œµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€‹².s²š0ƒ²nC®Îã²v`ƒ®ž#®ÊW®Ú²^°ƒ²ƒ¶tƒªÂ®*”ƒ
Üƒ¶b²z°ƒ²z—®æ²v`ƒ²‚²j¤ƒ²†ÃªÆÓ²v ƒ¶fcªÊôƒ²’®æƒ¶nƒ¶fW²vã¶V§®.#®.¸ˆì)ô)™Õ¹Ñ¥½¸É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½¡½¥•Ì¡…Ñ…±½œ±‘¥É•ÑM±½ÑM•±•Ñ½ÉÌ±ÁÉ•Í•ÉÙ•á…Ñ=ÁÑ¥½¹…°õ™…±Í”¤ì(€¥˜ …ÁÉ•Í•ÉÙ•á…Ñ=ÁÑ¥½¹…°˜™ÑåÁ•½˜Íå¹%¹ÍÑ…±±•‘=ÁÑ¥½¹…±½¹ÍÕµ…‰±•Ìôôô‰™Õ¹Ñ¥½¸ˆ¤(€€€Íå¹%¹ÍÑ…±±•‘=ÁÑ¥½¹…±½¹ÍÕµ…‰±•Ì¡…Ñ…±½œ¤ì(€½¹ÍÐÉÕ¹•M½ÕÉ”õ…Ñ…±½œü¹Ù•É¥™¥•‘}Ý•…Á½¹}•¹¡…¹•µ•¹ÑÌü¹‘­}ÉÕ¹•™½É•Ìì(€½¹ÍÐÉÕ¹•Ìô¡ÉÕ¹•M½ÕÉ”ü¹ÍÑ…ÑÕÌôôô‰A%99}-}IU9M}%9MQ11ˆ€˜˜(€€€€€€ÉÉ…ä¹¥ÍÉÉ…ä¡ÉÕ¹•M½ÕÉ”¹¥Ñ•µÌ¤¤ýÉÕ¹•M½ÕÉ”¹¥Ñ•µÌémtì(€ÍÑ…Ñ”¹‘­IÕ¹•%‘Ìõ¹•ÜM•Ð ¤ì(€™½È¡½¹ÍÐ¹…µ”½˜l‰‘­}ÉÕ¹•}µ…¥¸ˆ°‰‘­}ÉÕ¹•}½™˜‰t¤ì(€€€½¹ÍÐ¹½‘”ô¡¹…µ”¤ì(€€€¹½‘”¹É•Á±…•¡¥±‘É•¸¡½ÁÑ¥½¸ ˆˆ°‹²
³²j§²z@ƒ²ƒ¶tƒ²^²v0€£ªâÃ²†ÐM¥µƒ²z®‚”¤ˆ¤¤ì(€€€™½È¡½¹ÍÐÉ½Ü½˜ÉÕ¹•Ì¤ì(€€€€€¥˜ …9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Ü¹•¹¡…¹Ñ}¥¥ññÉ½Ü¹•¹¡…¹Ñ}¥ðôÁñð(€€€€€€€€É½Ü¹±…ÍÌ„ôô‰‘•…Ñ¡­¹¥¡Ð‰ñð(€€€€€€€€€…ÉÉ…ä¹¥ÍÉÉ…ä¡É½Ü¹Ý•…Á½¹}¡…¹‘Ì¥ñð(€€€€€€€€€…É½Ü¹Ý•…Á½¹}¡…¹‘Ì¹¥¹±Õ‘•Ì¡¹…µ”ôôô‰‘­}ÉÕ¹•}µ…¥¸ˆü‰µ…¥¹}¡…¹ˆè‰½™™}¡…¹ˆ¤¤(€€€€€€€½¹Ñ¥¹Õ”ì(€€€€€ÍÑ…Ñ”¹‘­IÕ¹•%‘Ì¹…‘¡É½Ü¹•¹¡…¹Ñ}¥¤ì(€€€€€¹½‘”¹…ÁÁ•¹‘¡¥±¡½ÁÑ¥½¸¡É½Ü¹•¹¡…¹Ñ}¥°(€€€€€€€É½Ü¹‘¥ÍÁ±…å}¹…µ”¬ˆƒ
Ü€Œˆ­É½Ü¹•¹¡…¹Ñ}¥¤¤ì(€€€ô(€ô(€€ ‰‘¬µÉÕ¹•™½É”µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÍÑ…Ñ”¹‘­IÕ¹•%‘Ì¹Í¥é”ü(€€€€‹²“²æc®BpM¥µƒ²nC®Îàƒ¶fW²vàƒ®Ž°€ˆ­ÍÑ…Ñ”¹‘­IÕ¹•%‘Ì¹Í¥é”¬‹²Šƒ²ƒ¶tƒªÂ®*”ˆè(€€€€‰M¥µƒ®Ž°ƒ²nC®Îã²vÐƒ²“²æc®Bc²ž ƒ²V+²Vƒ².ƒªÞpƒ²ƒ¶tƒ²zƒªâ ˆì(€ÉÕ¹•½µÁ…Ñ¥‰¥±¥Ñä ¤ì(€½¹ÍÐÍÑ…ÑÕÌô ‰Í•…Í½¸µ½ÁÑ¥½¸µ…Ñ…±½œµÍÑ…ÑÕÌˆ¤ì(€½¹ÍÐ¡½ÍÐô ‰Í•…Í½¸µ•¹¡…¹ÐµÉ½ÕÁÌˆ¤ì(€½¹ÍÐÍ•±•Ñ½Èô ‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄˆ¤ì(€½¹ÍÐÍ•½¹ô ‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈˆ¤ì(€½¹ÍÐ½Ñ¡•Èô ‰Í•…Í½¹}•¹¡…¹Ñ}½Ñ¡•Èˆ¤ì(€ÍÑ…Ñ”¹¥¹ÍÑ…±±•‘=Ñ¡•ÉÁ¡½¥•Ìõ¹•ÜM•Ð ¤ì(€ÍÑ…Ñ”¹•…±•ÁÁÉ½Ù•õ™…±Í”ì(€ÍÑ…Ñ”¹•á…ÑUÍ•É¹¡…¹Ñ%‘Ìõ¹•ÜM•Ð ¤ì(€ÍÑ…Ñ”¹¥¹ÍÑ…±±•‘Á%‘Ìõ¹•ÜM•Ð ¤ì(€ÍÑ…Ñ”¹•á…ÑUÍ•É¹¡…¹ÑM½Á”õ¹Õ±°ì(€Í•±•Ñ½È¹É•Á±…•¡¥±‘É•¸¡½ÁÑ¥½¸ ˆˆ°‹®ž#®ÊW®Ú²^°ƒ²^²v0€£ªâÃ²†Ðƒ²“²‚T¤ˆ¤¤ì(€Í•±•Ñ½È¹‘¥Í…‰±•õÑÉÕ”ì(€Í•½¹¹É•Á±…•¡¥±‘É•¸¡½ÁÑ¥½¸ ˆˆ°‹®ž#®ÊW®Ú²^°ƒ²^²v0€£ªÊ²štƒ®2ªâÀ¤ˆ¤¤ì(€Í•½¹¹‘¥Í…‰±•õÑÉÕ”ì(€½Ñ¡•È¹É•Á±…•¡¥±‘É•¸¡½ÁÑ¥½¸ ˆˆ°‹®ž#®ÊW®Ú²^°ƒ²^²v0€£ªÊ²štƒ®2ªâÀ¤ˆ¤¤ì(€½Ñ¡•È¹‘¥Í…‰±•õÑÉÕ”ì(€€¼¼Q¡”Ù¥Í¥‰±”½¹ÑÉ½±Ì…É”Ñ¡”Á¡åÍ¥…°µÍ±½Ð½Ý¹•ÉÌ¸Q¡”±•…ä(€€¼¼Í¥¹±”µÍ•±•Ð¥Ì½¹±ä„½µÁ…Ñ¥‰¥±¥Ñäµ¥ÉÉ½È¸(€™½È¡½¹ÍÐ¥½˜=‰©•Ð¹Ù…±Õ•Ì¡‘¥É•ÑM±½ÑM•±•Ñ½ÉÌ¤¤ì(€€€½¹ÍÐ¹½‘”ô¡¥¤ì(€€€¹½‘”¹É•Á±…•¡¥±‘É•¸¡½ÁÑ¥½¸ ˆˆ°‹²ƒ¶tƒ²^²v0€£ªÊ²štƒ®2ªâÀ¤ˆ¤¤ì(€€€¹½‘”¹‘¥Í…‰±•õÑÉÕ”ì(€ô(€¡½ÍÐ¹É•Á±…•¡¥±‘É•¸ ¤ì(€¥˜¡…Ñ…±½œü¹Í¡•µ„ôôô‰ØÄäÙ}ÕÉÉ•¹Ñ}Í•…Í½¹}Õ¥}…Ñ…±½}ØÄˆ€˜˜(€€€€…Ñ…±½œ¹ÍÑ…ÑÕÌôôô‰IM!}MM=9}9%QM}U9AAI=Y}9=Q}9Y%I=959Q}Idˆ¤ì(€€€€¼¼É•Í ØÈÄÌÉ½ÝÌÉ•µ…¥¸…¹‘¥‘…Ñ•Ì¸Ù•¸„Ù•É¥™¥•¥¹ÍÑ…±±•ØÈÄÈ(€€€€¼¼½ÁÑ¥½¸Ý¥Ñ !5Xµ½Ý¹•¥Ì¹½Ð…¸•á•ÕÑ…‰±”ÕÍ•ÈM¥µÁÉ½™¥±”å•Ð¸(€€€½¹ÍÐÉ•¥ÍÑÉ…Ñ¥½¸õ…Ñ…±½œ¹Ù•É¥™¥•‘}¥¹ÍÑ…±±•‘}•¹¡…¹Ñ}É•¥ÍÑÉ…Ñ¥½¹Ìì(€€€½¹ÍÐÉ½ÝÌõÉ•¥ÍÑÉ…Ñ¥½¸ü¹ÍÑ…ÑÕÌôôô(€€€€€€‰%9MQ11}A=1%e}}I%MQIQ%=9M}IU9Q%5}	%9%9}A9%9ˆ€˜˜(€€€€€É•¥ÍÑÉ…Ñ¥½¸¹ÉÕ¹Ñ¥µ•}Í•±•Ñ…‰±”ôôõ™…±Í”€˜˜(€€€€€É•¥ÍÑÉ…Ñ¥½¸¹¹•Ý}…ÁÁÉ½Ù…±}É…¹Ñ•ôôõ™…±Í”€˜˜(€€€€€É•¥ÍÑÉ…Ñ¥½¸¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôôõ…Ñ…±½œ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ€˜˜(€€€€€…Ñ…±½œ¹Í½ÕÉ•}Í½Á”ôôô‰YI%%}%9MQ11}XÈÄÉ}=AQ%=9}Q1=ˆ€˜˜(€€€€€ÉÉ…ä¹¥ÍÉÉ…ä¡É•¥ÍÑÉ…Ñ¥½¸¹¥Ñ•µÌ¤ýÉ•¥ÍÑÉ…Ñ¥½¸¹¥Ñ•µÌémtì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²vÓ®Ê ƒ².s²š0ƒ®ž#®ÊW®Ú²^°ƒ²nC®Îàƒ¶n®ÎÓ®*Pƒ®¾ã²*ç²vàƒ²¶s²z®.#®.¸€ˆ¬(€€€€€€‹ªÊ²šw®Bpƒ²ž²^ƒ®Ž³®ž0ƒ²ƒ¶w¶V€ƒ²"`ƒ²z#²ró®¦Àƒ²vó®Â`ƒ®ž#®Ú®*Pƒ²zƒªâ ƒ²rƒ²ž ¸ˆ¬(€€€€€€¡É½ÝÌ¹±•¹Ñ üˆƒ
Üƒ²“²æc²^@ƒ®NÇ®†w®Bpƒ²bªÖ°ƒ®ž#®Ú €ˆ¬(€€€€€€É½ÝÌ¹±•¹Ñ ¬‹²Š²v ƒ²
³²j§²z@ƒ²Ös²Šƒ¶R®†s¶Vƒ²^ÃªÊÀƒ²‚ªæ3²ž ƒ².“¶Z$ƒ²ƒ¶tƒ®Ú#ªÂ ˆèˆˆ¤ì(€€€€¼¼Q¡¥ÌÍ½ÕÉ”µ½¹±ä…Ñ…±½Õ”É•µ…¥¹Ì±½‰…±±äÕ¹…ÁÁÉ½Ù•¸á…Ð(€€€€¼¼ØÔÈà½ØÔÌÀ½ØÔÌÈ½ØÔÌÌ9…Ñ¥Ù”µÝ¥Ñ¹•ÍÍ•¡½¥•Ì±¥Ù”¥¸„Í•Á…É…Ñ”(€€€€¼¼É•…µ½¹±ä¥¹ÍÑ…±±•M!Í½Á”…¹µÕÍÐ…±Í¼µ…Ñ ÕÉÉ•¹ÐÕÍ•È¥¹ÁÕÐ¸(€€€€¼¼Q¡”Í•Á…É…Ñ•±äÍ¥¹•ØÈÄÈ½A½±¥äÀÍÕ‰Í•Ð¥ÌÍÑ…Ðµ…½Õ¹Ñ¥¹œ(€€€€¼¼É•…‘ä¸ØÀäà½ØÀäØ¥¹‘•Á•¹‘•¹Ñ±ä¡•¬™¥¹…°É•ÁÉ•Í•¹Ñ…Ñ¥Ù”É¥¹œ°(€€€€¼¼M¥µ•¹¡…¹Ñ}¥°…ÑÕ…°¥Ñ•´…¹…¡”¥‘•¹Ñ¥Ñä‰•™½É”•á•ÕÑ¥½¸¸(€€€€¼¼AÉ¥½È•á…ÐØÔÈà%ÌÉ•Ñ…¥¸Ñ¡•¥È¡¥ÍÑ½É¥…°Í½Á••¹ÑÉä¥¹ÍÑ•…¸(€€€½¹ÍÐÍ½ÕÉ•9…µ•õ¹•Ü5…À ¡…Ñ…±½œ¹•¹¡…¹Ñ}…¹‘¥‘…Ñ•Ìü¹¥Ñ•µÍññmt¤(€€€€€€¹™¥±Ñ•È¡àôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡à¹•¹¡…¹Ñ}¥¤¤¹µ…À¡àôùmà¹•¹¡…¹Ñ}¥±át¤¤ì(€€€½¹ÍÐ…ÁÁÉ½Ù•‘Y¥Í¥‰±”õÍ½ÕÉ•MÕÁÁ½ÉÑ•‘MÑÉ½¹I¥¹¹¡…¹ÑÌ¡É½ÝÌ±…Ñ…±½œ¤ì(€€€½¹ÍÐÙ¥Í¥‰±•%‘Ìõ¹•ÜM•Ð¡…ÁÁÉ½Ù•‘Y¥Í¥‰±”¹µ…À¡àôùà¹•¹¡…¹Ñ}¥¤¤ì(€€€½¹ÍÐ”Á…¹‘¥‘…Ñ•Ìô¡ÉÉ…ä¹¥ÍÉÉ…ä (€€€€€É•¥ÍÑÉ…Ñ¥½¸ü¹¥¹ÍÑ…±±•‘}Á}™¥¹…±}™¥¹•É}…¹‘¥‘…Ñ•Ì¤ü(€€€€€É•¥ÍÑÉ…Ñ¥½¸¹¥¹ÍÑ…±±•‘}Á}™¥¹…±}™¥¹•É}…¹‘¥‘…Ñ•Ìémt¤¹™¥±Ñ•È (€€€€€€€¥Ñ•´ôùÙ¥Í¥‰±•%‘Ì¹¡…Ì¡¥Ñ•´¹•¹¡…¹Ñ}¥¤¤ì(€€€™½È¡½¹ÍÐ¥Ñ•´½˜”Á…¹‘¥‘…Ñ•Ì¤ì(€€€€€¥˜ …9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡¥Ñ•´¹•¹¡…¹Ñ}¥¥ñð(€€€€€€€€¥Ñ•´¹•¹¡…¹Ñ}¥ðôÀñð¥Ñ•´¹Í±½Ð„ôô‰™¥¹•ÈÄ½™¥¹•ÈÈˆñð(€€€€€€€€€…É½ÝÌ¹Í½µ”¡É½ÜôùÉ½Ü¹•¹¡…¹Ñ}¥ôôõ¥Ñ•´¹•¹¡…¹Ñ}¥€˜˜(€€€€€€€€€€É½Ü¹Í±½Ðôôõ¥Ñ•´¹Í±½Ð€˜˜(€€€€€€€€€€É½Ü¹¡µÙ}‰Õ‘•Ñ}É••¥ÁÑ}Í¡„ÈÔØôôô(€€€€€€€€€€€€€¥Ñ•´¹¡µÙ}‰Õ‘•Ñ}É••¥ÁÑ}Í¡„ÈÔØ€˜˜(€€€€€€€€€€€„…É½Ü¹Ù•É¥™¥•‘}™¥á•‘}€˜˜(€€€€€€€€€€l‰É¥Ñ}É…Ñ¥¹œˆ°‰¡…ÍÑ•}É…Ñ¥¹œˆ°‰µ…ÍÑ•Éå}É…Ñ¥¹œˆ°(€€€€€€€€€€€€€‰Ù•ÉÍ…Ñ¥±¥Ñå}É…Ñ¥¹œ‰t¹•Ù•Éä¡¬ôø(€€€€€€€€€€€€€€9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Ü¹Ù•É¥™¥•‘}™¥á•‘}m­t¤€˜˜(€€€€€€€€€€€€€€É½Ü¹Ù•É¥™¥•‘}™¥á•‘}m­tøôÀ˜™É½Ü¹Ù•É¥™¥•‘}™¥á•‘}m­tðôÄÀÀÀÀÀ¤¤¤(€€€€€€€½¹Ñ¥¹Õ”ì(€€€€€ÍÑ…Ñ”¹¥¹ÍÑ…±±•‘Á%‘Ì¹…‘¡¥Ñ•´¹•¹¡…¹Ñ}¥¤ì(€€€€€½¹ÍÐ•ÉÑ¥™¥•õÉ½ÝÌ¹™¥¹¡É½ÜôùÉ½Ü¹•¹¡…¹Ñ}¥ôôõ¥Ñ•´¹•¹¡…¹Ñ}¥¤ì(€€€€€½¹ÍÐ±…‰•°õ•¹¡…¹ÑY¥Í¥‰±•1…‰•°¡•ÉÑ¥™¥•±Í½ÕÉ•9…µ•¹•Ð¡¥Ñ•´¹•¹¡…¹Ñ}¥¤¤ì(€€€€€™½È¡½¹ÍÐÑ…É•Ð½˜mÍ•±•Ñ½È±Í•½¹‘t¥ì(€€€€€€€½¹ÍÐ½ÁÐõ½ÁÑ¥½¸¡MÑÉ¥¹œ¡¥Ñ•´¹•¹¡…¹Ñ}¥¤±±…‰•°¤ì(€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•	…Í•9…µ”õ•¹¡…¹ÑM½ÕÉ•9…µ”¡•ÉÑ¥™¥•¤í½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•9…µ•-¥¹ô‰•¹¡…¹Ðˆì(€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•MÕ™™¥àõ±…‰•°¹Í±¥”¡½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•	…Í•9…µ”¹±•¹Ñ ¤ì(€€€€€€€¥˜¡9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡•ÉÑ¥™¥•¹Á¡åÍ¥…±}ÍÉ½±±}¥Ñ•µ}¥¤¤(€€€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•%Ñ•µ%õMÑÉ¥¹œ¡•ÉÑ¥™¥•¹Á¡åÍ¥…±}ÍÉ½±±}¥Ñ•µ}¥¤ì(€€€€€€€½¹ÍÐÍ½ÕÉ”õÍ½ÕÉ•9…µ•¹•Ð¡¥Ñ•´¹•¹¡…¹Ñ}¥¤ì(€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥••Ñ…¥°õ•ÉÑ¥™¥•¹½™™¥¥…±}•™™•Ñ}­½ññÍ½ÕÉ”ü¹•™™•Ñ}‘•ÍÉ¥ÁÑ¥½¹ñðˆˆì(€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•…±±‰…­•Ñ…¥°õÍ½ÕÉ”ü¹•™™•Ñ}‘•ÍÉ¥ÁÑ¥½¹ññ•¹¡…¹ÑI…Ñ¥¹1…‰•°¡•ÉÑ¥™¥•¤ì(€€€€€€€Ñ…É•Ð¹…ÁÁ•¹‘¡¥±¡½ÁÐ¤ì(€€€€€ô(€€€ô(€€€€¼¼=¹±äÍ¥¹•¥¹ÍÑ…±±•ØÈÄÈÀ¸ØÀäàµÕÍÐÍÑ¥±°µ…Ñ …ÑÕ…°(€€€€¼¼É•ÁÉ•Í•¹Ñ…Ñ¥Ù”¥Ñ•´…¹M¥µ¥¹ÁÕÐ‰•™½É”ÉÕ¹¹¥¹œ¸(€€€½¹ÍÐ½É‘¥¹…ÉåM±½ÑÌõ¹•ÜM•Ð¡l‰¡•…ˆ°‰¹•¬ˆ°‰Í¡½Õ±‘•ÉÌˆ°‰‰…¬ˆ°(€€€€€€‰¡•ÍÐˆ°‰ÝÉ¥ÍÑÌˆ°‰¡…¹‘Ìˆ°‰Ý…¥ÍÐˆ°‰±•Ìˆ°‰™••Ð‰t¤ì(€€€½¹ÍÐ¹…µ•Ìõí¡•…è‹®¢ã®š°ˆ±¹•¬è‹®ª¤ˆ±Í¡½Õ±‘•ÉÌè‹²ZÓªæ ˆ±‰…¬è‹®NÄˆ°(€€€€€¡•ÍÐè‹ªÂ²*Ðˆ±ÝÉ¥ÍÑÌè‹²C®ª¤ˆ±¡…¹‘Ìè‹²@ˆ±Ý…¥ÍÐè‹¶^#®š°ˆ±±•Ìè‹®.“®š°ˆ°(€€€€€™••Ðè‹®Âpˆ±µ…¥¹}¡…¹è‹²Žó®²ÓªâÀˆ±½™™}¡…¹è‹®ÎÓ²†Ã®²ÓªâÀ‰ôì(€€€™½È¡½¹ÍÐ¥Ñ•´½˜…ÁÁÉ½Ù•‘Y¥Í¥‰±”¤ì(€€€€€¥˜ …9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡¥Ñ•´¹•¹¡…¹Ñ}¥¥ññ¥Ñ•´¹•¹¡…¹Ñ}¥ðôÀñð(€€€€€€€ÑåÁ•½˜¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}„ôô‰½‰©•Ð‰ñð(€€€€€€€¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}ôôõ¹Õ±°ñð(€€€€€€€=‰©•Ð¹­•åÌ¡¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}¤¹±•¹Ñ „ôôÐñð(€€€€€€€€…l‰É¥Ñ}É…Ñ¥¹œˆ°‰¡…ÍÑ•}É…Ñ¥¹œˆ°‰µ…ÍÑ•Éå}É…Ñ¥¹œˆ°(€€€€€€€€€€‰Ù•ÉÍ…Ñ¥±¥Ñå}É…Ñ¥¹œ‰t¹•Ù•Éä¡¬ôø(€€€€€€€€€€€9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}m­t¤€˜˜(€€€€€€€€€€€¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}m­tøôÀ€˜˜(€€€€€€€€€€€¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}m­tðôÄÀÀÀÀÀ¤ñð(€€€€€€€€„½ylÀ´å„µ™uìØÑô¼¹Ñ•ÍÐ¡¥Ñ•´¹¡µÙ}‰Õ‘•Ñ}É••¥ÁÑ}Í¡„ÈÔÙñðˆˆ¤¤(€€€€€€€½¹Ñ¥¹Õ”ì(€€€€€€¼¼Í¥¹•Ý•…Á½¸™…µ¥±ä…¸‰”M!=]8½¸•… ¡…¹ì½¹±äØÈÄØ(€€€€€€¼¼µ…ä…•ÁÐÑ¡”…ÑÕ…°™¥¹…°Á¡åÍ¥…°¡…¹½ÍÕ‰±…ÍÌ…ÐMÑ…ÉÐ¸(€€€€€½¹ÍÐÍ±½ÑÌõ½É‘¥¹…ÉåM±½ÑÌ¹¡…Ì¡¥Ñ•´¹Í±½Ð¤ým¥Ñ•´¹Í±½Ñtè(€€€€€€€¥Ñ•´¹Í±½Ðôôô‰]A=9}MU	1MM}9=Q}eQ}UMI}M1=Q}IQ%%ˆü(€€€€€€€€€l‰µ…¥¹}¡…¹ˆ°‰½™™}¡…¹‰témtì(€€€€€½¹ÍÐ±…‰•°õ•¹¡…¹ÑY¥Í¥‰±•1…‰•°¡¥Ñ•´±Í½ÕÉ•9…µ•¹•Ð¡¥Ñ•´¹•¹¡…¹Ñ}¥¤¤ì(€€€€€™½È¡½¹ÍÐÍ±½Ð½˜Í±½ÑÌ¤ì(€€€€€€€½¹ÍÐ­•äõÍ±½Ð¬ˆèˆ­¥Ñ•´¹•¹¡…¹Ñ}¥ì(€€€€€€€ÍÑ…Ñ”¹¥¹ÍÑ…±±•‘=Ñ¡•ÉÁ¡½¥•Ì¹…‘¡­•ä¤ì(€€€€€€€½Ñ¡•È¹…ÁÁ•¹‘¡¥±¡½ÁÑ¥½¸¡­•ä±¹…µ•ÍmÍ±½Ñt¬ˆƒ
Ü€ˆ­±…‰•°¤¤ì(€€€€€€€½¹ÍÐ‘¥É•Ñ%õ‘¥É•ÑM±½ÑM•±•Ñ½ÉÍmÍ±½Ñtì(€€€€€€€¥˜¡‘¥É•Ñ%¤ì(€€€€€€€€€½¹ÍÐÝ¥‘•Ðô¡‘¥É•Ñ%¤ì(€€€€€€€€€½¹ÍÐ½ÁÐõ½ÁÑ¥½¸¡­•ä±±…‰•°¤ì(€€€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•	…Í•9…µ”õ•¹¡…¹ÑM½ÕÉ•9…µ”¡¥Ñ•´¤í½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•9…µ•-¥¹ô‰•¹¡…¹Ðˆì(€€€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•MÕ™™¥àõ±…‰•°¹Í±¥”¡½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•	…Í•9…µ”¹±•¹Ñ ¤ì(€€€€€€€€€¥˜¡9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡¥Ñ•´¹Á¡åÍ¥…±}ÍÉ½±±}¥Ñ•µ}¥¤¤(€€€€€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•%Ñ•µ%õMÑÉ¥¹œ¡¥Ñ•´¹Á¡åÍ¥…±}ÍÉ½±±}¥Ñ•µ}¥¤ì(€€€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥••Ñ…¥°õ¥Ñ•´¹½™™¥¥…±}•™™•Ñ}­½ññÍ½ÕÉ•9…µ•¹•Ð¡¥Ñ•´¹•¹¡…¹Ñ}¥¤ü¹•™™•Ñ}‘•ÍÉ¥ÁÑ¥½¹ñðˆˆì(€€€€€€€€€½ÁÐ¹‘…Ñ…Í•Ð¹¡½¥•…±±‰…­•Ñ…¥°õÍ½ÕÉ•9…µ•¹•Ð¡¥Ñ•´¹•¹¡…¹Ñ}¥¤ü¹•™™•Ñ}‘•ÍÉ¥ÁÑ¥½¹ññ•¹¡…¹ÑI…Ñ¥¹1…‰•°¡¥Ñ•´¤ì(€€€€€€€€€Ý¥‘•Ð¹…ÁÁ•¹‘¡¥±¡½ÁÐ¤ì(€€€€€€€€€Ý¥‘•Ð¹‘¥Í…‰±•õ™…±Í”ì(€€€€€€€ô(€€€€€ô(€€€ô(€€€½Ñ¡•È¹‘¥Í…‰±•õÍÑ…Ñ”¹¥¹ÍÑ…±±•‘=Ñ¡•ÉÁ¡½¥•Ì¹Í¥é”ôôôÀì(€€€½¹ÍÐÍ¥¹•‘I¥¹½Õ¹ÐõÍÑ…Ñ”¹¥¹ÍÑ…±±•‘Á%‘Ì¹Í¥é”ì(€€€½¹ÍÐÍ¥¹•‘=É‘¥¹…Éå½Õ¹ÐõÍÑ…Ñ”¹¥¹ÍÑ…±±•‘=Ñ¡•ÉÁ¡½¥•Ì¹Í¥é”ì(€€€¥˜¡Í¥¹•‘I¥¹½Õ¹ÑññÍ¥¹•‘=É‘¥¹…Éå½Õ¹Ð¤ì(€€€€€¥˜¡Í¥¹•‘I¥¹½Õ¹Ð¥É•™É•Í¡á…Ñ¹¡…¹ÑÙ…¥±…‰¥±¥Ñä ¤ì(€€€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²“²æ`ƒªÊ²štƒ²nC®Îã²^C²pƒ®ž#®Ú®Îƒ²‚W²‚!5Xƒ¶fW²vàƒ
Ü€ˆ¬(€€€€€€€€¡Í¥¹•‘I¥¹½Õ¹Ðü‹®Âc²ž ƒ®ž#®Ú €ˆ­Í¥¹•‘I¥¹½Õ¹Ð¬‹²Šˆèˆˆ¤¬(€€€€€€€€¡Í¥¹•‘I¥¹½Õ¹Ð˜™Í¥¹•‘=É‘¥¹…Éå½Õ¹Ðüˆƒ
Ü€ˆèˆˆ¤¬(€€€€€€€€¡Í¥¹•‘=É‘¥¹…Éå½Õ¹Ðü‹ªâÃ¶ ƒ²vó®Â`ƒ²z—®æƒ®ž#®Ú €ˆ­Í¥¹•‘=É‘¥¹…Éå½Õ¹Ð¬‹²Šˆèˆˆ¤¬(€€€€€€€€ˆƒ²ƒ¶tƒªÂ®*”ƒ
ÜƒªÊ²šw®Bpƒ®ª£®N€ƒ®Ú²r²v`ƒ®ž#®Ú®*PƒªÂƒ®Ú²r®ž#®.ƒ¶Vc®
c²R¤ƒ®>g².pƒ²ƒ¶tƒªÂ®*”ƒ
Ü€ˆ¬(€€€€€€€€‹²Ös²Šƒ².“®²ð%²f M¥µƒ²z®‚—²v ƒ².“¶Z$ƒ²‚²^@ƒ®.“².pƒªÊ²št¸€ˆ¬(€€€€€€€€‹²nC®Îàƒ®¾ã²*ç²vã
ßªÎƒ²‚Tƒ®¾ã¶fW²‚Tƒ®ž#®Ú®*Pƒ²zƒªâ ƒ²rƒ²ž ¸ƒ²‚W²‚ƒ²ZG²"c®*Pƒ²b#²
Ã²^@ƒ¶Vpƒ®Ê#®ž0ƒ®Âc²b¸ˆì(€€€ô(€€€½¹ÍÐ•á…Ðõ…Ñ…±½œ¹Ù•É¥™¥•‘}•á…Ñ}ÕÍ•É}•¹¡…¹Ñ}ÉÕ¹Ñ¥µ”ì(€€€¥˜¡•á…Ðü¹ÍÑ…ÑÕÌôôô‰aQ}XÔÈá}XÔÌÁ}XÔÌÉ}XÔÌÍ}UMI}=91dˆ€˜˜(€€€€€€•á…Ð¹•¹•É…±}Í•±•Ñ…‰±”ôôõ™…±Í”€˜˜(€€€€€€•á…Ð¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôôõ…Ñ…±½œ¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØ€˜˜(€€€€€€•á…Ð¹…µ•}‰Õ¥±ôôõ…Ñ…±½œ¹Í•…Í½¹}‰Õ¥±€˜˜(€€€€€€•á…Ð¹Ñ…É•Ñ}¥±•Ù•°ôôôÌÌÐ€˜˜(€€€€€€•á…Ð¹Í½Á”ü¹±…ÍÌôôô‰¡Õ¹Ñ•Èˆ€˜˜(€€€€€€•á…Ð¹Í½Á”ü¹ÍÁ•Œôôô‰ÍÕÉÙ¥Ù…°ˆ€˜˜(€€€€€€•á…Ð¹Í½Á”ü¹É…”ôôô‰¡Õµ…¸ˆ€˜˜(€€€€€€•á…Ð¹Í½Á”ü¹™¥¹•ÈÅ}¥Ñ•µ}¥ôôôÈØàÈØØ€˜˜(€€€€€€ÉÉ…ä¹¥ÍÉÉ…ä¡•á…Ð¹Í½Á”ü¹ÑÉ¥¹­•Ñ}¥‘Ì¤€˜˜(€€€€€€•á…Ð¹Í½Á”¹ÑÉ¥¹­•Ñ}¥‘Ì¹©½¥¸ ˆ°ˆ¤ôôôˆÈÜÀÄÜÔ°ÈÜÀÄÜÌˆ€˜˜(€€€€€€ÉÉ…ä¹¥ÍÉÉ…ä¡•á…Ð¹¥Ñ•µÌ¤€˜˜•á…Ð¹¥Ñ•µÌ¹±•¹Ñ ôôôÌ€˜˜(€€€€€€•á…Ð¹¥Ñ•µÌ¹µ…À¡àôùà¹•¹¡…¹Ñ}¥¤¹Í½ÉÐ ¡„±ˆ¤ôù„µˆ¤¹©½¥¸ ˆ°ˆ¤ôôô(€€€€€€€€€€ˆÜäØÔ°ÜäØÜ°àÀÈÔˆ€˜˜(€€€€€€•á…Ð¹¥Ñ•µÌ¹•Ù•Éä¡àôùà¹ÍÑ…ÑÕÌôôô‰aQ}IU9Q%5}9Q%Y}]%Q9MMˆ¤¤ì(€€€€€ÍÑ…Ñ”¹•á…ÑUÍ•É¹¡…¹ÑM½Á”õ•á…Ð¹Í½Á”ì(€€€€€™½È¡½¹ÍÐÉ½Ü½˜•á…Ð¹¥Ñ•µÌ¤ì(€€€€€€€ÍÑ…Ñ”¹•á…ÑUÍ•É¹¡…¹Ñ%‘Ì¹…‘¡É½Ü¹•¹¡…¹Ñ}¥¤ì(€€€€€€€¥˜ …ÍÑ…Ñ”¹¥¹ÍÑ…±±•‘Á%‘Ì¹¡…Ì¡É½Ü¹•¹¡…¹Ñ}¥¤¤(€€€€€€€€€Í•±•Ñ½È¹…ÁÁ•¹‘¡¥±¡½ÁÑ¥½¸¡MÑÉ¥¹œ¡É½Ü¹•¹¡…¹Ñ}¥¤°(€€€€€€€€€€€É½Ü¹¹…µ”¬ˆƒ
Ü€Œˆ­É½Ü¹•¹¡…¹Ñ}¥¬ˆƒ
Üƒ¶*ç²‚Tƒ²
³²j§²z@9…Ñ¥Ù”ƒªÊ²štˆ¤¤ì(€€€€€ô(€€€€€É•™É•Í¡á…Ñ¹¡…¹ÑÙ…¥±…‰¥±¥Ñä ¤ì(€€€€€½¹ÍÐ½±‘M½Á”ô‹®Âc²ž €Ç²v`ƒªâÃ²†Ð€Ï²Š²v ƒ²w²†Ðƒ²
³®—ªúð€ÌÌÓ
ßªÊ²štƒ²z—®æƒ²†ÃªÆÓ²^C²s®ž0ƒ²
³²j¤ƒªÂ®*—¶Vc®¦À€ˆ¬(€€€€€€€€‹²†ÃªÆÓ²vÐƒ®.“®–Ó®¦Ðƒ².“¶Z$ƒ²‚ƒ²Â£®.£®B§®.#®.¸ˆì(€€€€€¥˜¡Í¥¹•‘I¥¹½Õ¹ÑññÍ¥¹•‘=É‘¥¹…Éå½Õ¹Ð¤(€€€€€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ð¬ôˆ€ˆ­½±‘M½Á”ì(€€€€€•±Í”(€€€€€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²vÓ®Ê ƒ².s²š0ƒ²vó®Â`ƒ²nC®Îàƒ®ž#®Ú ƒ¶n®ÎÓ®*Pƒ®¾ã²*ç²vã²z®.#®.¸€ˆ­½±‘M½Á”ì(€€€ô(€€€¥˜¡É½ÝÌ¹±•¹Ñ ¤ì(€€€€€½¹ÍÐ‘•Ñ…¥±Ìõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘•Ñ…¥±Ìˆ¤ì(€€€€€‘•Ñ…¥±Ì¹±…ÍÍ9…µ”ô‰…Ñ…±½œµÍ½ÕÉ”µÉ½ÕÀˆì(€€€€€½¹ÍÐÍÕµµ…Éäõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ÍÕµµ…Éäˆ¤ì(€€€€€ÍÕµµ…Éä¹Ñ•áÑ½¹Ñ•¹Ðô‹²“²æ`ƒªÊ²štƒ®NÇ®†t€ˆ­É½ÝÌ¹±•¹Ñ ¬(€€€€€€€€‹²Šƒ
Üƒ²‚W¶fW¶Vpƒ²‚W²‚ƒ¶fW²‚Tƒ¶V·®ª§®ž0ƒ²z®‚”ƒªÂ®*”°ƒ®
c®¢ã²ž®*Pƒ²‚²j¤ƒ®2ªâÀˆì(€€€€€‘•Ñ…¥±Ì¹…ÁÁ•¹‘¡¥±¡ÍÕµµ…Éä¤ì(€€€€€½¹ÍÐ±¥ÍÐõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰Õ°ˆ¤ì(€€€€€™½È¡½¹ÍÐ¥Ñ•´½˜É½ÝÌ¤ì(€€€€€€€½¹ÍÐ±¤õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰±¤ˆ¤ì(€€€€€€€½¹ÍÐÍÑ…ÑÌõl‰É¥Ñ}É…Ñ¥¹œˆ°‰¡…ÍÑ•}É…Ñ¥¹œˆ°‰µ…ÍÑ•Éå}É…Ñ¥¹œˆ°(€€€€€€€€€€‰Ù•ÉÍ…Ñ¥±¥Ñå}É…Ñ¥¹œ‰tì(€€€€€€€½¹ÍÐ¡…Íô„…¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}€˜˜(€€€€€€€€€ÑåÁ•½˜¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}ôôô‰½‰©•Ðˆ€˜˜(€€€€€€€€€ÍÑ…ÑÌ¹•Ù•Éä¡¬ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}m­t¤€˜˜(€€€€€€€€€€€¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}m­tøôÀ¤ì(€€€€€€€±¤¹Ñ•áÑ½¹Ñ•¹Ðô‹®ž#®Ú €Œˆ­¥Ñ•´¹•¹¡…¹Ñ}¥¬ˆƒ
Ü€ˆ¬(€€€€€€€€€¥Ñ•´¹Í±½Ð¬ˆƒ
Üƒ²ÖsªÎ€ƒªÊ²štƒ®NÇªâ$€ˆ­¥Ñ•´¹¡¥¡•ÍÑ}Ù•É¥™¥•‘}ÅÕ…±¥Ñå}É…¹¬¬(€€€€€€€€€€¡¡…Íü¡ÍÑ…ÑÌ¹•Ù•Éä¡¬ôù¥Ñ•´¹Ù•É¥™¥•‘}™¥á•‘}m­tôôôÀ¤(€€€€€€€€€€€€üˆƒ
Üƒ²‚W²‚!5XôÀ€£²‚W²°ƒ¶j£ªÎó®*PM¥µƒ²Êc®š°¤ˆ(€€€€€€€€€€€€èˆƒ
ÜƒªÎƒ²‚Tƒ²nC®Îàƒ¶fW²vàˆ¤èˆƒ
ÜƒªÎƒ²‚Tƒ®¾ã¶fW²‚Tˆ¤¬(€€€€€€€€€€¡ÍÑ…Ñ”¹¥¹ÍÑ…±±•‘Á%‘Ì¹¡…Ì¡¥Ñ•´¹•¹¡…¹Ñ}¥¤€˜˜(€€€€€€€€€€€€¥Ñ•´¹Í±½Ðôôô‰™¥¹•ÈÄ½™¥¹•ÈÈˆ(€€€€€€€€€€€€üˆƒ
Üƒ®Âc²ž €Ç
ÜÈƒ²’Dƒ¶VpƒªÎÌƒ²ƒ¶tƒªÂ®*”°ƒ².“¶Z$ƒ²‚ƒ²z—®æ½M¥µƒ¶fW²vàˆ(€€€€€€€€€€€€éÍÑ…Ñ”¹¥¹ÍÑ…±±•‘=Ñ¡•ÉÁ¡½¥•Ì¹¡…Ì (€€€€€€€€€€€€€€€¥Ñ•´¹Í±½Ð¬ˆèˆ­¥Ñ•´¹•¹¡…¹Ñ}¥¤(€€€€€€€€€€€€üˆƒ
ÜƒªâÃ¶ ƒ²vó®Â`ƒ²z—®æƒ²ƒ¶tƒªÂ®*”°ƒ².“¶Z$ƒ²‚ƒ²z—®æ½M¥µƒ¶fW²vàˆ(€€€€€€€€€€€€èˆƒ
Üƒ²Ös²ŠM¥µƒ¶R®†s¶Vƒ²^ÃªÊÀƒ®2ªâÀ€£²ƒ¶tƒ®Ú#ªÂ ¤ˆ¤ì(€€€€€€€±¥ÍÐ¹…ÁÁ•¹‘¡¥±¡±¤¤ì(€€€€€ô(€€€€€‘•Ñ…¥±Ì¹…ÁÁ•¹‘¡¥±¡±¥ÍÐ¤ì(€€€€€¡½ÍÐ¹…ÁÁ•¹‘¡¥±¡‘•Ñ…¥±Ì¤ì(€€€ô(€€€É•ÑÕÉ¸ì(€ô(€¥˜¡…Ñ…±½œü¹Í¡•µ„„ôô‰ØÄäÙ}ÕÉÉ•¹Ñ}Í•…Í½¹}Õ¥}…Ñ…±½}ØÄˆñð(€€€€…Ñ…±½œü¹ÍÑ…ÑÕÌ„ôô‰M=UI}=5	%9}]%Q!}1I}AAI=Y1}	=U9Idˆ¤ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²vÓ®Ê ƒ®æ3®Ns
Ý¥±Ù³²v`ƒ®Ž³
ß®ž#®Ú ƒªÊ²štƒ®ª§®†w²vÐƒ²^²*×®.#®.¸ƒ² ƒ².“¶Z$ƒ²ƒ¶w²v ƒ²zƒªâ ƒ²¶s²vÓ®¦Àƒ²‚²z”ƒ²ã²`ƒªÊÃªÎó®*Pƒ²rƒ²ž®B§®.#®.¸ˆì(€€€É•ÑÕÉ¸ì(€ô(€½¹ÍÐ•¹¡…¹ÑÌõ…Ñ…±½œ¹•¹¡…¹Ñ}…¹‘¥‘…Ñ•Íññíôì(€½¹ÍÐÍ•±•Ñ…‰±”ô¡•¹¡…¹ÑÌ¹¥Ñ•µÍññmt¤¹™¥±Ñ•È¡àôùà¹Õ¥}Í•±•Ñ…‰±”ôôõÑÉÕ”¤ì(€¥˜¡•¹¡…¹ÑÌ¹Ñ½Ñ…°„ôô¡•¹¡…¹ÑÌ¹¥Ñ•µÍññmt¤¹±•¹Ñ ñð(€€€€Í•±•Ñ…‰±”¹±•¹Ñ „ôõ•¹¡…¹ÑÌ¹Í•±•Ñ…‰±•}½Õ¹Ðñð(€€€€Í•±•Ñ…‰±”¹±•¹Ñ øÄñð(€€€€Í•±•Ñ…‰±”¹Í½µ”¡àôùà¹•¹¡…¹Ñ}¥„ôôÜäØÜñð(€€€€€€à¹•™™•Ñ}™…µ¥±ä„ôô‰É¥Ñ}•™™•Ñ¥Ù•¹•ÍÌˆñð(€€€€€€à¹ÍÑ…Ñ¥}!5Y}‰Õ‘•Ñ}¥µÁ…Ð„ôô‰9=}%9I59Q}I=5}9=9!5Y}Pˆ¤¤ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹®ž#®ÊW®Ú²^°ƒ²ƒ¶tƒ²*ç²vàƒ²¶sªÂ ƒ²vó²æc¶Vc²ž ƒ²V+²Vƒ®ª§®†w²vƒ²Â£®.£¶Z#²*×®.#®.¸ˆì(€€€É•ÑÕÉ¸ì(€ô(€ÍÑ…Ñ”¹•…±•ÁÁÉ½Ù•õÍ•±•Ñ…‰±”¹±•¹Ñ ôôôÄì(€¥˜¡ÍÑ…Ñ”¹•…±•ÁÁÉ½Ù•¤ì(€€€Í•±•Ñ½È¹…ÁÁ•¹‘¡¥±¡½ÁÑ¥½¸ ˆÜäØÜˆ°‹®>²"c®š³²v`ƒ®" ƒ
Üƒ²æc®ª¶ ƒ¶j£ªÎðƒ²šwªÂ €¡!5Xƒ®Î®>dƒ²^²v0¤ˆ¤¤ì(€€€Í•±•Ñ½È¹‘¥Í…‰±•õ™…±Í”ì(€ô(€½¹ÍÐÉ…Üõ…Ñ…±½œ¹É•±…Ñ•‘}Í½ÕÉ•}½Õ¹ÑÍññíôì(€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÊ3²zƒ®æ3®Np€ˆ­…Ñ…±½œ¹Í•…Í½¹}‰Õ¥±¬(€€€€ˆƒ
ÜM¥µ€ˆ­…Ñ…±½œ¹Í¥µ}É•Ù¥Í¥½¸¹Í±¥” À°ÄÀ¤¬(€€€€ˆƒ
Üƒ²vó®Âc²z—®æƒ¶n®ÎÐ€ˆ¬¡É…Ü¹•…É}¥Ñ•µ}…¹‘¥‘…Ñ•Ìüüˆüˆ¤¬(€€€€ˆƒ
Üƒ¶.Ã²ZÐ%€ˆ¬¡É…Ü¹Ñ¥•É}Á¥••}¥‘Ìüüˆüˆ¤¬(€€€€ˆƒ
Üƒ²v3².tƒ²nC².pƒ¶n®ÎÐ€ˆ¬¡É…Ü¹™½½‘}É…Ý}¥Ñ•µ}…¹‘¥‘…Ñ•Ìüüˆüˆ¤¬(€€€€ˆƒ
Üƒ®²ó²Vôƒ²nC².pƒ¶n®ÎÐ€ˆ¬¡É…Ü¹Á½Ñ¥½¹}É…Ý}¥Ñ•µ}…¹‘¥‘…Ñ•Ìüüˆüˆ¤¬(€€€€ˆƒ
ÜM¥µƒ²z—².t¿®.“¶³®²àƒ¶j£ªÎðƒ®NÇ®†t€ˆ¬¡É…Ü¹•µ‰•±±¥Í¡µ•¹Ñ}‘…É­µ½½¹}É•¥ÍÑÉ…Ñ¥½¹Ìüüˆüˆ¤¬(€€€€ˆƒ
Üƒ®ÎÓ²tƒ²7²ÄƒªâÃ®†t€ˆ¬¡É…Ü¹•µ}ÁÉ½Á•ÉÑå}É•½É‘Ìüüˆüˆ¤¬(€€€€ˆƒ
Üƒ²ÖsªÎ€ƒ¶J#²ž ƒ®ž#®Ú ƒ¶n®ÎÐ€ˆ­•¹¡…¹ÑÌ¹Ñ½Ñ…°¬(€€€€‹ªÂp€£®>²"c®š³²v`ƒ®" €ˆ¬¡ÍÑ…Ñ”¹•…±•ÁÁÉ½Ù•üˆÇ²Šƒ²ƒ¶tƒªÂ®*”ˆè‹®¾ãªÊ²štƒ²zƒªâ ˆ¤¬(€€€€ˆƒ
Üƒ®
c®¢ã²ž ƒ®ž#®Ú®*Pƒ²zƒªâ ¤ˆ¬(€€€€¡…Ñ…±½œ¹½¹•}•¹¡…¹Ñ}¹…Ñ¥Ù•}•Ù¥‘•¹•}ÍÑ…ÑÕÌôôô‰aQ}M=A}=	MIY}I}=91dˆü(€€€€€€ˆƒ
Üƒ²†ÃªÆÓ®Ú ƒ®ž#®Ú 9…Ñ¥Ù”ƒ²šwªÆÀ€ÇªÆÐƒªÒ²â„ˆè(€€€€€€ˆƒ
Üƒ²†ÃªÆÓ®Ú ƒ®ž#®Ú 9…Ñ¥Ù”ƒ²šwªÆÀƒ¶fW²vàƒ®Ú#ªÂ °ƒ²"c²æ`ƒ¶Fs².pƒ²w®zÔˆ¤ì(€½¹ÍÐ¹…µ•Ìõí‰½½ÑÌè‹²z—¶fPˆ±¡•ÍÐè‹ªÂ²*Ðˆ±¡•±´è‹®¢ã®š°ˆ±É¥¹œè‹®Âc²ž ˆ°(€€€€€€€€€€€€€€Í¡½Õ±‘•ÉÌè‹²ZÓªæ ˆ±Ý•…Á½¸è‹®²ÓªâÀ‰ôì(€™½È¡½¹ÍÐ­¥¹½˜l‰¡•±´ˆ°‰Í¡½Õ±‘•ÉÌˆ°‰¡•ÍÐˆ°‰‰½½ÑÌˆ°‰É¥¹œˆ°‰Ý•…Á½¸‰t¤ì(€€€½¹ÍÐÉ½ÝÌõ•¹¡…¹ÑÌ¹¥Ñ•µÌ¹™¥±Ñ•È¡àôùà¹­¥¹ôôõ­¥¹¤ì(€€€¥˜ …É½ÝÌ¹±•¹Ñ ¥½¹Ñ¥¹Õ”ì(€€€½¹ÍÐ‘•Ñ…¥°õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰‘•Ñ…¥±Ìˆ¤ì(€€€‘•Ñ…¥°¹±…ÍÍ9…µ”ô‰…Ñ…±½œµÍ½ÕÉ”µÉ½ÕÀˆì(€€€½¹ÍÐ¡•…õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰ÍÕµµ…Éäˆ¤ì(€€€¡•…¹Ñ•áÑ½¹Ñ•¹Ðô¡¹…µ•Ím­¥¹‘uññ­¥¹¤¬ˆƒ
Ü€ˆ­É½ÝÌ¹±•¹Ñ ¬(€€€€€€‹²Šƒ
ÜƒªÂ²z”ƒ®K²v ƒ®NÇ®†tƒ¶J#²ž ƒ
Üƒ²ƒ¶tƒªâÃ®*”ƒ²’®æƒ²’Dˆì(€€€‘•Ñ…¥°¹…ÁÁ•¹‘¡¥±¡¡•…¤ì(€€€½¹ÍÐ±¥ÍÐõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰Õ°ˆ¤ì(€€€™½È¡½¹ÍÐ•¹ÑÉä½˜É½ÝÌ¤ì(€€€€€½¹ÍÐ±¤õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰±¤ˆ¤ì(€€€€€½¹ÍÐ­¥¹õ•¹ÑÉä¹ÁÉ•™•ÉÉ•‘}¥™}Í…µ•}•™™•Ñ}Í½ÕÉ”ì(€€€€€½¹ÍÐÅÕ…±¥™¥•Èõ­¥¹ôôô‰MQI=9I}YI%9Q}IA=IQˆü(€€€€€€€€ˆƒ
Üƒ®>g²vðƒ¶j£ªÎðƒ²²r¶bTƒ¶n®ÎÐˆè(€€€€€€€­¥¹ôôô‰]-I}YI%9Q}IA=IQˆü(€€€€€€€€ˆƒ
ÜƒªÂg²v ƒ¶j£ªÎó²v`ƒ®6PƒªÂW¶Vpƒ¶n®ÎÐƒ²†Ó²z°ˆè(€€€€€€€­¥¹ôôô‰%MQ%9Q}Q}9=}=5%99ˆü(€€€€€€€€ˆƒ
Üƒ®ÎªÂs²v`ƒ¶j£ªÎó²vÓ®¾®†pƒ²rƒ²ž ˆèˆˆì(€€€€€½¹ÍÐÁÉ½½˜õ•¹ÑÉä¹µ•…ÍÕÉ•‘}}¥¹}½¹•}Í¥µ}¹…Ñ¥Ù•}Í½Á”ì(€€€€€½¹ÍÐ½‰Í•ÉÙ•õÁÉ½½˜ü(€€€€€€€€ˆƒ
Ü9…Ñ¥Ù”ƒªÒ²â„èƒªÂ²4€¬ˆ­ÁÉ½½˜¹¡…ÍÑ•}É…Ñ¥¹œ¬(€€€€€€€€ˆ€£®'®ÊT€ÌÌÓ
Ý1¥¹ÕàM¥µƒ¶Vs²‚T°•…É|¨ƒ²’G®ÎÔƒªÂ²
Àƒ²^²v0¤ˆèˆˆì(€€€€€±¤¹Ñ•áÑ½¹Ñ•¹Ðô¡•¹ÑÉä¹‘¥ÍÁ±…å}¹…µ•ññ•¹ÑÉä¹Ñ½­•¸¤¬(€€€€€€€€ˆƒ
Ü€ˆ¬¡•¹ÑÉä¹•™™•Ñ}‘•ÍÉ¥ÁÑ¥½¹ñð‹¶j£ªÎðƒ²nC®Îàƒ²^ÃªÊÀƒ¶V²jPˆ¤¬(€€€€€€€ÅÕ…±¥™¥•È¬ˆƒ
Ü•¹¡…¹Ð%€ˆ­•¹ÑÉä¹•¹¡…¹Ñ}¥¬(€€€€€€€€ˆƒ
Üƒ²ÖsªÎ€ƒªÒ²â„ƒ®NÇªâ$€ˆ­•¹ÑÉä¹¡¥¡•ÍÑ}Í½ÕÉ•}ÅÕ…±¥Ñå}É…¹¬¬(€€€€€€€½‰Í•ÉÙ•¬¡•¹ÑÉä¹Õ¥}Í•±•Ñ…‰±”üˆƒ
Üƒ²
³²j§²z@ƒ²ƒ¶tƒªÂ®*”€£ªÎƒ²‚T!5X½Pƒ®Ú#®Î ¤ˆè(€€€€€€€€€€€€€€€€€€ˆƒ
Üƒ²
³²j§²z@ƒ²ƒ¶w²v ƒ²V²žƒ®æ¶fs²Äˆ¤ì(€€€€€±¥ÍÐ¹…ÁÁ•¹‘¡¥±¡±¤¤ì(€€€ô(€€€‘•Ñ…¥°¹…ÁÁ•¹‘¡¥±¡±¥ÍÐ¤ì(€€€¡½ÍÐ¹…ÁÁ•¹‘¡¥±¡‘•Ñ…¥°¤ì(€ô)ô)™Õ¹Ñ¥½¸¥¹ÍÑ…±±=ÁÑ¥½¹Ì¡½ÁÑ¥½¹Ì¤ì(€ÍÑ…Ñ”¹½ÁÑ¥½¹Ìõ½ÁÑ¥½¹Ìì(€ÍÑ…Ñ”¹‘•™…Õ±Ñ=ÁÑ¥½¹…±¡½¥•Ìõ½ÁÑ¥½¹Ì¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÑ}¡½¥•Ìì(€½¹ÍÐ±…‰•°ô¡­•ä±Ù…±Õ”¤ôù½ÁÑ¥½¹Ì¹‘¥ÍÁ±…å}±…‰•±Ìü¹m­•åtü¹mMÑÉ¥¹œ¡Ù…±Õ”¥tüü(€€€MÑÉ¥¹œ¡Ù…±Õ”¤ì(€€¼¼€½½ÁÑ¥½¹Ì…±Í¼½¹Ñ…¥¹ÌÍ½ÕÉ”µ­¹½Ý¸¡¥ÍÑ½É¥…°ØÄÀàÑ½­•¹Ì™½ÈÍ…Ù•(€€¼¼Í•ÍÍ¥½¹ÌìÑ¡”…ÑÕ…°ÁÉ½‘ÕÐ…±Ý…åÌÕÍ•ÌÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÐõÑÉÕ”¸(€€¼¼I•¹‘•È=91d¥ÑÌ•áÁ±¥¥Ð…ÁÁÉ½Ù•ÍÕ‰Í•Ð¸µ¥ÍÍ¥¹œ½µ…±™½Éµ•ÍÕ‰Í•Ð(€€¼¼™…¥±Ì±½Í•Ñ¼„¹¼µ½ÁÑ¥½¹…°µ•™™•ÐÍ½ÕÉ•}‘•™…Õ±Ð€¡M¥µ‘¥Í…‰±•¤¸(€½¹ÍÐ…ÁÁÉ½Ù•õ½ÁÑ¥½¹Ì¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÑ}¡½¥•Ìì(€™½È¡½¹ÍÐ¹…µ”½˜l‰™½½ˆ°‰Á½Ñ¥½¸ˆ°‰…Õµ•¹Ñ…Ñ¥½¸‰t¤ì(€€€½¹ÍÐ½™™•É•õ½ÁÑ¥½¹Ím¹…µ•uññmtì(€€€½¹ÍÐÁ•Éµ¥ÑÑ•õ…ÁÁÉ½Ù•ü¹Í¡•µ„ôôô‰ØÄÄÍ}ÕÉÉ•¹Ñ}Í•…Í½¹}½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•Í}ØÄˆ€˜˜(€€€€€…ÁÁÉ½Ù•ü¹Í½ÕÉ•}‘•™…Õ±Ñ}Í¥µ}Ñ½­•¸ôôô‰‘¥Í…‰±•ˆ€˜˜(€€€€€ÉÉ…ä¹¥ÍÉÉ…ä¡…ÁÁÉ½Ù•‘m¹…µ•t¤˜™…ÁÁÉ½Ù•‘m¹…µ•t¹¥¹±Õ‘•Ì ‰Í½ÕÉ•}‘•™…Õ±Ðˆ¤€˜˜(€€€€€…ÁÁÉ½Ù•‘m¹…µ•t¹•Ù•Éä¡Ñ½­•¸ôù½™™•É•¹¥¹±Õ‘•Ì¡Ñ½­•¸¤¤€ü(€€€€€…ÁÁÉ½Ù•‘m¹…µ•tél‰Í½ÕÉ•}‘•™…Õ±Ð‰tì(€€€Á½ÁÕ±…Ñ•M•±•Ð¡¹…µ”±Á•Éµ¥ÑÑ•±ØôùØôôô‰Í½ÕÉ•}‘•™…Õ±Ðˆü(€€€€€€¡¹…µ”ôôô‰…Õµ•¹Ñ…Ñ¥½¸ˆü‹®¾ã²
³²j¤€£²vÓ®Ê ƒ².s²š0ƒªâÃ®Îà¤ˆè‹®¾ã²
³²j¤ˆ¤é±…‰•°¡¹…µ”±Ø¤¤ì(€ô(€€¼¼AÉ•Í•ÉÙ”¡¥ÍÑ½É¥…°…Ñ…±½Õ•Ì¥¸€½½ÁÑ¥½¹Ì°‰ÕÐ¹•Ù•È…‘Ù•ÉÑ¥Í”„(€€¼¼‘¥…µ½¹½ÈÍ•…Í½¸µ½‘Õ±”Í•±•Ñ¥½¸Ñ¡…ÐØÈÄà…¹¹½Ð…‘µ¥Ð…ÐÉÕ¹Ñ¥µ”¸(€½¹ÍÐÍ•…Í½¹M½Á”õ…ÁÁÉ½Ù•ü¹Í¡•µ„ôôô‰ØÄÄÍ}ÕÉÉ•¹Ñ}Í•…Í½¹}½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•Í}ØÄˆì(€½¹ÍÐ‘¥…µ½¹‘ÌõÍ•…Í½¹M½Á”€˜˜ÉÉ…ä¹¥ÍÉÉ…ä¡…ÁÁÉ½Ù•¹‘¥…µ½¹‘}¥¤€˜˜(€€€…ÁÁÉ½Ù•¹‘¥…µ½¹‘}¥¹¥¹±Õ‘•Ì À¤€˜˜(€€€…ÁÁÉ½Ù•¹‘¥…µ½¹‘}¥¹•Ù•Éä¡¥ôø¡½ÁÑ¥½¹Ì¹‘¥…µ½¹‘}¥‘ññmt¤¹¥¹±Õ‘•Ì¡¥¤¤€ü(€€€…ÁÁÉ½Ù•¹‘¥…µ½¹‘}¥élÁtì(€Á½ÁÕ±…Ñ•M•±•Ð ‰‘¥…µ½¹ˆ±‘¥…µ½¹‘Ì±ØôùØôôôÀü(€€€€‹²ƒ¶tƒ²^²v0€£²vÓ®Ê ƒ².s²š0ƒªâÃ®Îà¤ˆé±…‰•° ‰‘¥…µ½¹‘}¥ˆ±Ø¤¤ì(€½¹ÍÐ½µ¹¥Õ´õÍ•…Í½¹M½Á”€˜˜ÉÉ…ä¹¥ÍÉÉ…ä¡…ÁÁÉ½Ù•¹½µ¹¥Õµ}Ñ…±•¹ÑÌ¤€˜˜(€€€…ÁÁÉ½Ù•¹½µ¹¥Õµ}Ñ…±•¹ÑÌ¹¥¹±Õ‘•Ì ‰Í½ÕÉ•}‘•™…Õ±Ðˆ¤€˜˜(€€€…ÁÁÉ½Ù•¹½µ¹¥Õµ}Ñ…±•¹ÑÌ¹•Ù•Éä¡Ñ½­•¸ôø¡½ÁÑ¥½¹Ì¹½µ¹¥Õµ}Ñ…±•¹ÑÍññmt¤¹¥¹±Õ‘•Ì¡Ñ½­•¸¤¤€ü(€€€…ÁÁÉ½Ù•¹½µ¹¥Õµ}Ñ…±•¹ÑÌél‰Í½ÕÉ•}‘•™…Õ±Ð‰tì(€Á½ÁÕ±…Ñ•M•±•Ð ‰½µ¹¥Õ´ˆ±½µ¹¥Õ´±Øôø¡ì(€€€€Í½ÕÉ•}‘•™…Õ±Ðè‹²‚®²ã¶fPƒªâÃ®ÎãªÂHƒ²rƒ²ž €£²ÚSªÂ ƒ²ƒ¶tƒ®¾ãªÊ²št¤ˆ°(€€€€É½ÜÑ}É¥Ðè‹²æc®ªˆ±É½ÜÑ}¡…ÍÑ”è‹ªÂ²4ˆ°(€€€€É½ÜÑ}µ…ÍÑ•Éäè‹¶*ç¶fPˆ±É½ÜÑ}Ù•ÉÌè‹²rƒ²^Àˆ(€ô¥mÙuññ±…‰•° ‰½µ¹¥Õµ}Ñ…±•¹ÑÌˆ±Ø¤¤ì(€É•™É•Í¡•™…Õ±Ñ½¹ÍÕµ…‰±•MÕµµ…É¥•Ì ¤ì(€É•™É•Í¡É…™Ñ¡½¥•Ì ¤ì)ô()™Õ¹Ñ¥½¸‘¥ÍÁ±…åM¥µ½¹¹•Ñ¥½¹…ÑÌ¡É•ÍÕ±Ð±É•ÍÑ½É•õ™…±Í”¥ì(€½¹ÍÐÍ…Ù•õÉ•ÍÕ±Ðü¹Í…Ù•ì(€¥˜ …Í…Ù•¥ì(€€€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌµ™…ÑÌˆ°‰Á•¹‘¥¹œˆ°(€€€€€€‰M¥µƒ²^ÃªÊÀƒ²‚W®ÎÐƒ²^²v0ˆ±l(€€€€€€€í±…‰•°è‹².“¶Z'¶23²vðƒ²¶pˆ±Ù…±Õ”è‹¶fW²vã
ß²‚²z”ƒ¶V²jPˆ±Ñ½¹”è‰Á•¹‘¥¹œ‰ô°(€€€€€€€í±…‰•°è‹ªÊ3²zƒ®6Ã²vÓ¶Àƒ®æ3®Npˆ±Ù…±Õ”è‹¶fW²vàƒ²‚ˆ±Ñ½¹”è‰Á•¹‘¥¹œ‰ô(€€€€€t°‹ªÊ÷®†s
ÝÉ•Ù¥Í¥½»²vƒ²z®‚—¶VcªÎ€ƒ²^ÃªÊÀƒ¶fW²vã²vƒ².“¶Z'¶VÓ²Vðƒ¶V§®.#®.¸ˆ¤ì(€€€É•ÑÕÉ¸ì(€ô(€½¹ÍÐ©ÕÍÑY•É¥™¥•õÉ•ÍÕ±Ð¹Ù•É¥™¥•‘}¹½ÜôôõÑÉÕ”˜˜…É•ÍÑ½É•ì(€½¹ÍÐ‰Õ¥±õÑåÁ•½˜Í…Ù•¹½‰Í•ÉÙ•‘}…µ•}‰Õ¥±ôôô‰ÍÑÉ¥¹œˆ˜˜(€€€€½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡Í…Ù•¹½‰Í•ÉÙ•‘}…µ•}‰Õ¥±¤ü(€€€€€Í…Ù•¹½‰Í•ÉÙ•‘}…µ•}‰Õ¥±è‹²Ús®‚—²^C²pƒ¶fW²vã®Bc²ž ƒ²V+²v0ˆì(€½¹ÍÐÉ•Ù¥Í¥½¸õÑåÁ•½˜Í…Ù•¹É•Ù¥Í¥½¸ôôô‰ÍÑÉ¥¹œˆ˜˜(€€€€½x üém„µ˜À´åuìÜ°ÄÉõñm„µ˜À´åuìÐÁô¤¼¹Ñ•ÍÐ¡Í…Ù•¹É•Ù¥Í¥½¸¤ü(€€€€€Í…Ù•¹É•Ù¥Í¥½¸è‹¶fW²vàƒ¶V²jPˆì(€½¹ÍÐÁÉ¥¹Ñ•õÍ…Ù•¹É•Ù¥Í¥½¹}¥‘•¹Ñ¥Ñäôôô‰M%5}1%}AI%9Q}IY%M%=9}YI%%ˆì(€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌµ™…ÑÌˆ°(€€€©ÕÍÑY•É¥™¥•ü‰½¬ˆè‰Á•¹‘¥¹œˆ°(€€€©ÕÍÑY•É¥™¥•ü‰M¥µ1$ƒ².“¶Z$ƒ¶fW²vàƒ
Üƒ²“²‚Tƒ²‚²z”ƒ²f®Ž0ˆè(€€€€€€‹²‚²z—®BpM¥µƒ²“²‚Tƒ®Ú#®~³²bÐƒ
Üƒ¶b²z°ƒ².“¶Z$ƒªÊ²štƒ²‚ˆ±l(€€€€€í±…‰•°é©ÕÍÑY•É¥™¥•ü‰M¥µƒ²Ús®‚”ƒªÊ3²zƒ®æ3®Npˆè‹²‚²z”ƒ®.ç².pƒªÊ3²zƒ®æ3®Npˆ°(€€€€€€Ù…±Õ”é‰Õ¥±±Ñ½¹”é‰Õ¥±ôôô‹²Ús®‚—²^C²pƒ¶fW²vã®Bc²ž ƒ²V+²v0ˆü‰Á•¹‘¥¹œˆè‰¹•ÕÑÉ…°‰ô°(€€€€€í±…‰•°è‹²z®‚—®Bp¥ÐÉ•Ù¥Í¥½¸ˆ±Ù…±Õ”éÉ•Ù¥Í¥½¹ô°(€€€€€í±…‰•°è‰É•Ù¥Í¥½¸ƒ¶fW²vàƒ²"c²’ ˆ°(€€€€€€Ù…±Õ”éÁÉ¥¹Ñ•ü‹®.ç².p1$ƒ²Ús®‚—ªÎðƒ²vó²æ`ˆè(€€€€€€€€€€€€€‹²z®‚—ªÂK
ß¶23²vó®ªƒ¶fW²vàƒ²"c²’ €£®>®šôƒ²vã²štƒ²‚¤ˆ°(€€€€€€Ñ½¹”éÁÉ¥¹Ñ•ü‰½¬ˆè‰Á•¹‘¥¹œ‰ô°(€€€€€í±…‰•°è‹¶b²z°ƒªÊ3²z
ß².s²š0ƒ²vó²æ`ˆ±Ù…±Õ”è‹®Î®>ƒ²nC®ÎàƒªÊ²štƒ¶V²jPˆ°(€€€€€€Ñ½¹”è‰Á•¹‘¥¹œ‰ô(€€€t±©ÕÍÑY•É¥™¥•ü(€€€€‰M¥µ1$ƒ²^ÃªÊÀƒªÊ²
³®*PALƒªÎ²
Ã²vÐƒ²V®.g®.#®.¸ƒ²vÐƒ®æ3®NsªÂ ƒ¶b²z°ƒªÊ3²zƒ².s²š3ªÎðƒ¶bã¶fc®Bc®*S²ž®*Pƒ¶fcªÊôƒªÖ³²ÚW²^C²pƒ®Î®>®†pƒ¶fW²vã¶V§®.#®.¸ˆè(€€€€‹²vÓ²‚ƒ²^ÃªÊÀƒ²“²‚W²vƒ²v÷²^#²vƒ®þ@ƒ¶b²z°Í¥µŒ¹•á—®–ðƒ®.“².pƒ².“¶Z'¶VÐƒªÊ²
³¶VpƒªÊ²v ƒ²V®.g®.#®.¸ƒ²^ÃªÊÀƒ¶fW²vã
ß²‚²z—²ró®†pƒ²z³ªÊ²šw¶V€ƒ²"`ƒ²z#²*×®.#®.¸ˆ¤ì)ô(¼¼½¹™¥É´„µ…¹Õ…°M¥µ±¥¹¬•áÁ±¥¥Ñ±äìÑ¡”Á•ÉÍ¥ÍÑ•±½…°Á…Ñ ¥Ì¹½Ð(¼¼„Í•…Í½¸ÁÉ½Ù•¹…¹”É••¥ÁÐ½ÈÁÉ½½˜½˜Ñ¡”ÕÍ•ÈÌ‘•±…É•¥ÐÉ•Ù¥Í¥½¸¸)™Õ¹Ñ¥½¸‘¥ÍÁ±…åM¥µ½¹¹•Ñ¥½¹I••¥ÁÐ¡É•ÍÕ±Ð±É•ÍÑ½É•õ™…±Í”¤ì(€½¹ÍÐÍ…Ù•õÉ•ÍÕ±Ðü¹Í…Ù•ì(€½¹ÍÐ¡½µ”õ‘½Õµ•¹Ð¹•Ñ±•µ•¹Ñ	å% ‰¡½µ”µÍ¥µŒµ¥¹™¼ˆ¤ì(€½¹ÍÐ…µ•%¹™¼õ‘½Õµ•¹Ð¹•Ñ±•µ•¹Ñ	å% ‰¡½µ”µ…µ”µ¥¹™¼ˆ¤ì(€¥˜¡¡½µ”¥¡½µ”¹Ñ•áÑ½¹Ñ•¹ÐõÍ…Ù•ü¹É•Ù¥Í¥½¸ü(€€€€‰M¥µÉ•Ù¥Í¥½¸€ˆ­Í…Ù•¹É•Ù¥Í¥½¸¹Í±¥” À°ÄÈ¤¬ˆƒ
Üƒ²^®6Ã²vÓ¶*àƒ®
ƒ²žpƒ®¾ãªâÃ®†tˆè‰M¥µƒ²^ÃªÊÀƒ²‚W®ÎÐƒ²^²v0ˆì(€¥˜¡…µ•%¹™¼¥…µ•%¹™¼¹Ñ•áÑ½¹Ñ•¹ÐõÍ…Ù•ü¹½‰Í•ÉÙ•‘}…µ•}‰Õ¥±ü(€€€€‹²‚²z—®BpM¥µƒªÊ3²zƒ®æ3®Np€ˆ­Í…Ù•¹½‰Í•ÉÙ•‘}…µ•}‰Õ¥±è‹ªÊ3²zƒ®æ3®Npƒ¶fW²vàƒ²‚ˆì(€½¹ÍÐ±¥¹”ô ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌˆ¤ì(€¥˜ …Í…Ù•¥ì(€€€‘¥ÍÁ±…åM¥µ½¹¹•Ñ¥½¹…ÑÌ¡É•ÍÕ±Ð±É•ÍÑ½É•¤ì(€€€±¥¹”¹Ñ•áÑ½¹Ñ•¹Ðô‹¶fW²vã
ß²‚²z—¶VpM¥µƒ²“²‚W²vÐƒ²^²*×®.#®.¸ƒªÊ÷®†s²f ¥ÐÉ•Ù¥Í¥½»²vƒ²z®‚—¶Vpƒ®Jƒ¶fW²vã¶VÐƒ²Žó²ã²jP¸ˆì(€€€É•ÑÕÉ¸ì(€ô(€‘¥ÍÁ±…åM¥µ½¹¹•Ñ¥½¹…ÑÌ¡É•ÍÕ±Ð±É•ÍÑ½É•¤ì(€½¹ÍÐ…µ”õÍ…Ù•¹½‰Í•ÉÙ•‘}…µ•}‰Õ¥±ü(€€€€ˆƒ
ÜM¥µƒ²Ús®‚”ƒªÊ3²zƒ®6Ã²vÓ¶Àƒ®æ3®Np€ˆ­Í…Ù•¹½‰Í•ÉÙ•‘}…µ•}‰Õ¥±è(€€€€ˆƒ
Üƒ®
Ó²z”ƒªÊ3²zƒ®æ3®Ns®*Pƒ²Ús®‚—²^C²pƒ¶2C®>®Bc²ž ƒ²V+²v0ˆì(€½¹ÍÐÉ•Ù¥Í¥½¹Y•É¥™¥•õÍ…Ù•¹É•Ù¥Í¥½¹}¥‘•¹Ñ¥Ñäôôô‰M%5}1%}AI%9Q}IY%M%=9}YI%%ˆü(€€€€ˆƒ
Ü1'ªÂ ƒ²Ús®‚—¶Vp¥ÐÉ•Ù¥Í¥½»ªÎðƒ²z®‚—ªÂHƒ²vó²æ`ˆè(€€€€ˆƒ
Ü¥ÐÉ•Ù¥Í¥½»²v ƒ²z®‚—ªÂK
ß¶23²vó®ªƒ¶fW²vàƒ²"c²’ £®>®šôƒ²vã²štƒ²V®.`¤ˆì(€±¥¹”¹Ñ•áÑ½¹Ñ•¹Ðô¡É•ÍÑ½É•ü(€€€€‹²‚²z—®BpM¥µƒ²“²‚W²vƒ®Ú#®~³²fS²*×®.#®.¸ƒ¶b²z°ƒ².“¶Z'¶23²vó²v`ƒ²z³ªÊ²šw²v ƒ²V²žƒ²"c¶Z'¶Vc²ž ƒ²V+²Vc²*×®.#®.¸ˆè(€€€€‰M¥µ1$ƒªâÃ®>dƒ¶fW²vàƒ®Â<ƒ²“²‚Tƒ²‚²z”ƒ²f®Ž0€¡ALƒªÎ²
À€Ã¶j0¤¸ˆ¤¬(€€€…µ”­É•Ù¥Í¥½¹Y•É¥™¥•¬(€€€€ˆƒ
Üƒ¶b²z°ƒªÊ3²z
ß².s²š0ƒ²nC®Îàƒ²vó²æc®*Pƒ¶fcªÊôƒªÖ³²ÚW²^C²pƒ®Î®>ƒ¶fW²vã¶V§®.#®.¸ˆì)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•™É•Í¡M…Ù•‘M¥µ½¹¹•Ñ¥½¸ ¤ì(€½¹ÍÐÉ•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµ½¹¹•Ñ¥½¸½ÍÑ…ÑÕÌˆ¤ì(€¥˜¡É•ÍÕ±Ð¹Í…Ù•¥ì(€€€™½È¡½¹ÍÐm¥±­•åt½˜ml‰‰¥¹…Éäˆ°‰‰¥¹…Éä‰t±l‰É•Ù¥Í¥½¸ˆ°‰É•Ù¥Í¥½¸‰t°(€€€€€€€€€€€€€€€€€€€€€€€€€€l‰ÍÑ…Ñ¥}…¡”ˆ°‰ÍÑ…Ñ¥}…¡”‰ut¥ì(€€€€€¥˜ …™¥•±¡¥¤¤¡¥¤¹Ù…±Õ”õÉ•ÍÕ±Ð¹Í…Ù•‘m­•åuñðˆˆì(€€€ô(€ô(€‘¥ÍÁ±…åM¥µ½¹¹•Ñ¥½¹I••¥ÁÐ¡É•ÍÕ±Ð±ÑÉÕ”¤ì(€É•ÑÕÉ¸É•ÍÕ±Ðì)ô)…Íå¹Œ™Õ¹Ñ¥½¸½¹™¥ÉµM¥µ½¹¹•Ñ¥½¸ ¤ì(€½¹ÍÐ‰ÕÑÑ½¸ô ‰Í¥µŒµ½¹¹•Ñ¥½¸µ½¹™¥É´µ‰Ñ¸ˆ¤ì(€½¹ÍÐµ•ÍÍ…”ô ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌˆ¤ì(€½¹ÍÐ‰¥¹…Éäõ™¥•± ‰‰¥¹…Éäˆ¤±É…ÝI•Ù¥Í¥½¸õ™¥•± ‰É•Ù¥Í¥½¸ˆ¤°(€€€€€€€É•Ù¥Í¥½¸õÉ…ÝI•Ù¥Í¥½¸¹Ñ½1½Ý•É…Í” ¤ì(€½¹ÍÐÍÑ…Ñ¥}…¡”õ™¥•± ‰ÍÑ…Ñ¥}…¡”ˆ¤ì(€ÍÑ…Ñ”¹Í¥µ½¹¹•Ñ¥½¹=‰Í•ÉÙ…Ñ¥½¸õ¹Õ±°ì(€¥˜ …‰¥¹…Éåñð„ €‰‰¥¹…Éäˆ€¤¹¡•­Y…±¥‘¥Ñä ¥ñð(€€€€€…É•Ù¥Í¥½¹ñð„½x üém„µ˜À´åuìÜ°ÄÉõñm„µ˜À´åuìÐÁô¤¼¹Ñ•ÍÐ¡É•Ù¥Í¥½¸¤¥ì(€€€µ•ÍÍ…”¹Ñ•áÑ½¹Ñ•¹Ðô‹².“¶Z'¶23²vðƒªÊ÷®†s²f ƒ²‚W¶fW¶Vp¥ÐÉ•Ù¥Í¥½¸ ÝøÄÈƒ®bC®*P€ÐÃ²zC®š°§²vƒ¶fW²vã¶VÐƒ²Žó²ã²jP¸ˆì(€€€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌµ™…ÑÌˆ°‰•ÉÉ½Èˆ°(€€€€€€‰M¥µƒ²z®‚—ªÂHƒ¶fW²vàƒ¶V²jPˆ±l(€€€€€€€í±…‰•°è‹²^ÃªÊÀƒ²¶pˆ±Ù…±Õ”è‹²jS²Ê´ƒ²‚ƒ²Â£®. ˆ±Ñ½¹”è‰•ÉÉ½È‰ô°(€€€€€€€í±…‰•°è‹²z®‚”ƒ²†ÃªÆÐˆ±Ù…±Õ”è‹².“¶Z'¶23²vðƒªÊ÷®†s
Ý¥ÐÉ•Ù¥Í¥½¸ƒ¶fW²và‰ô(€€€€€t°‹²vÓ²‚²^@ƒ²‚²z—¶VpM¥µƒ²“²‚W²v ƒ®ÎªÊ÷®Bc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€€ ‰Í¥µŒµÑ•¡¹¥…°µÁ…¹•°ˆ¤¹½Á•¸õÑÉÕ”ì(€€€Ñ¡É½ÜÉÉ½È ‰M%5}=99Q%=9}%9AUQM}%9Y1%ˆ¤ì(€ô(€‰ÕÑÑ½¸¹‘¥Í…‰±•õÑÉÕ”ì(€‰ÕÑÑ½¸¹Ñ•áÑ½¹Ñ•¹Ðô‰M¥µƒ²^ÃªÊÀƒ¶fW²vàƒ²’GŠ˜ˆì(€µ•ÍÍ…”¹Ñ•áÑ½¹Ñ•¹Ðô‹²ƒ¶w¶VpÍ¥µŒ¹•á—®–ð‘¥ÍÁ±…å}‰Õ¥±ôË®†pƒªâÃ®>dƒ¶fW²vàƒ²’G²z®.#®.¸ALƒªÎ²
Ã²v ƒ².“¶Z'¶Vc²ž ƒ²V+²*×®.#®.¸ˆì(€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌµ™…ÑÌˆ°‰Á•¹‘¥¹œˆ°(€€€€‰M¥µ1$ƒ²^ÃªÊÀƒ¶fW²vàƒ²’Dˆ±l(€€€€€í±…‰•°è‹².“¶Z'¶23²vðƒªÊ²
°ˆ±Ù…±Õ”è‹²ž¶Z$ƒ²’Dˆ±Ñ½¹”è‰Á•¹‘¥¹œ‰ô°(€€€€€í±…‰•°è‹ªÊ3²zƒ®6Ã²vÓ¶Àƒ®æ3®Npˆ±Ù…±Õ”è‰1$ƒ²vG®.Ôƒ®2ªâÀˆ±Ñ½¹”è‰Á•¹‘¥¹œ‰ô(€€€t°‹¶b²z°ƒ²^ÃªÊÀƒªÊ²šw®ž0ƒ²ž¶Z'¶V§®.#®.¸ALƒ²Ös²‚¶fS®*Pƒ².s²zG¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€ÑÉåì(€€€½¹ÍÐÉ•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµ½¹¹•Ñ¥½¸½½¹™¥É´ˆ±ì(€€€€€µ•Ñ¡½è‰A=MPˆ±Á…å±½…éí‰¥¹…Éä±É•Ù¥Í¥½¸±ÍÑ…Ñ¥}…¡•õô¤ì(€€€¥˜¡™¥•± ‰‰¥¹…Éäˆ¤„ôõ‰¥¹…Éåññ™¥•± ‰É•Ù¥Í¥½¸ˆ¤„ôõÉ…ÝI•Ù¥Í¥½¹ñð(€€€€€€™¥•± ‰ÍÑ…Ñ¥}…¡”ˆ¤„ôõÍÑ…Ñ¥}…¡”¤(€€€€€Ñ¡É½ÜÉÉ½È ‰M%5}=99Q%=9}%9AUQM}!9ˆ¤ì(€€€¥˜¡É•ÍÕ±Ð¹Ù•É¥™¥•‘}¹½Ü„ôõÑÉÕ•ñð…É•ÍÕ±Ð¹Í…Ù•¤(€€€€€Ñ¡É½ÜÉÉ½È ‰M%5}=99Q%=9}=9%I5Q%=9}9=Q}YI%%ˆ¤ì(€€€€ ‰É•Ù¥Í¥½¸ˆ¤¹Ù…±Õ”õÉ•Ù¥Í¥½¸ì(€€€‘¥ÍÁ±…åM¥µ½¹¹•Ñ¥½¹I••¥ÁÐ¡É•ÍÕ±Ð±™…±Í”¤ì(€€€É•µ•µ‰•ÉM•±•Ñ•‘M¥µ	Õ¥±¡É•ÍÕ±Ð¹Í…Ù•¹½‰Í•ÉÙ•‘}…µ•}‰Õ¥±¤ì(€€€É•µ•µ‰•ÉÕ¥‘•M¥µ½¹¹•Ñ¥½¸ ¤ì(€€€€ ‰Í¥µŒµ…ÕÑ¼µÁÉ•Á…É”µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹ªâÃ²†ÐM¥µ1$ƒ²^ÃªÊÀƒ¶fW²vã
ß²‚²z”ƒ²f®Ž0ƒ
Üƒ¶b²z°1¥Ù”ƒ®æ3®Npƒ²vó²æc®*Pƒ®Î®>ƒ¶fW²vã¶V§®.#®.¸ˆì(€€€Í•Ñ9½Ñ¥” ‰M¥µƒ²^ÃªÊÀƒ¶fW²vã
ß²‚²z”ƒ²f®Ž0ƒ
Üƒ².s²š0ƒ²nC®ÎàƒªÊ²šw²v ƒ®Î®>²z®.#®.¸ˆ¤ì(€õ…Ñ ¡•ÉÈ¥ì(€€€µ•ÍÍ…”¹Ñ•áÑ½¹Ñ•¹Ðô‰M¥µƒ²“²‚Tƒ¶fW²vã
ß²‚²z”ƒ².“¶2 € ˆ­•ÉÈ¹µ•ÍÍ…”¬(€€€€€€ˆ¤¸ƒ².“¶Z'¶23²vó
Ý¥ÐÉ•Ù¥Í¥½»
ß²ƒ¶tƒ²êC².pƒªÊ÷®†s®–ðƒ¶fW²vã¶Vc²ã²jP¸ƒªâÃ²†Ðƒ²‚²z”ƒ²“²‚W²v ƒ²rƒ²ž®B§®.#®.¸ˆì(€€€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌµ™…ÑÌˆ°‰•ÉÉ½Èˆ°(€€€€€€‰M¥µƒ²^ÃªÊÀƒ¶fW²vàƒ².“¶2 ˆ±l(€€€€€€€í±…‰•°è‹¶b²z°ƒ².s®>ˆ±Ù…±Õ”è‹²^ÃªÊÃ
ß²‚²z”ƒ².“¶2 ˆ±Ñ½¹”è‰•ÉÉ½È‰ô°(€€€€€€€í±…‰•°è‹²b“®–`ƒ²öS®Npˆ±Ù…±Õ”è½ymµiumµhÀ´å}uìÀ°ÄÄåô¼¹Ñ•ÍÐ¡•ÉÈ¹µ•ÍÍ…”¤ü(€€€€€€€€€•ÉÈ¹µ•ÍÍ…”è‹²²àƒ¶fW²vàƒ¶V²jPˆ±Ñ½¹”è‰•ÉÉ½È‰ô(€€€€€t°‹ªâÃ²†Ðƒ²‚²z”ƒ²“²‚W²v ƒ²rƒ²ž®B§®.#®.¸ƒ²vÓ®Ê ƒ²^ÃªÊÀƒªÊ²šw²vƒ²ÇªÎ×²ró®†pƒ¶Fs².s¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€Ñ¡É½Ü•ÉÈì(€õ™¥¹…±±åì(€€€‰ÕÑÑ½¸¹‘¥Í…‰±•õ™…±Í”ì(€€€‰ÕÑÑ½¸¹Ñ•áÑ½¹Ñ•¹Ðô‰M¥µƒ²^ÃªÊÀƒ¶fW²vã
ß²‚²z”ˆì(€ô)ô((¼¼M•ÑÑ¥¹ÌèÕÍ•ÈµÑÉ¥•É•½™™¥¥…°M¥µ‘½Ý¹±½…°Í•Á…É…Ñ”™É½´Í•…Í½¸¸(¼¼Q¡”•á¥ÍÑ¥¹œµ…¹Õ…±±äÍÕÁÁ±¥•‰¥¹…ÉäÉ•µ…¥¹ÌÕÍ…‰±”…¹¥Ì¹•Ù•È½Ù•ÉÝÉ¥ÑÑ•¸¸)±•ÐÍ¥µ=™™•Èõ¹Õ±°ì)±•Ðµ…¹Õ…±M¥µ	•™½É•UÁ‘…Ñ”õ¹Õ±°ì)™Õ¹Ñ¥½¸É•µ•µ‰•ÉAÉ•5…¹…•‘	¥¹…Éä ¤ì(€¥˜¡µ…¹Õ…±M¥µ	•™½É•UÁ‘…Ñ•ñð…™¥•± ‰‰¥¹…Éäˆ¤¥É•ÑÕÉ¸ì(€µ…¹Õ…±M¥µ	•™½É•UÁ‘…Ñ”õí‰¥¹…Éäé™¥•± ‰‰¥¹…Éäˆ¤±É•Ù¥Í¥½¸é™¥•± ‰É•Ù¥Í¥½¸ˆ¥ôì(€ÑÉåí±½…±MÑ½É…”¹Í•Ñ%Ñ•´ ‰Í¥µ}Í•½¹‘…Éå}µ…¹Õ…±}Í¥µ}‰•™½É•}ÕÁ‘…Ñ”ˆ°(€€€€€€€€€€€€€€€€€€€€€€€€€€)M=8¹ÍÑÉ¥¹¥™ä¡µ…¹Õ…±M¥µ	•™½É•UÁ‘…Ñ”¤¤íõ…Ñ¡íô)ô)™Õ¹Ñ¥½¸Í…Ù•‘AÉ•5…¹…•‘	¥¹…Éä ¤ì(€¥˜¡µ…¹Õ…±M¥µ	•™½É•UÁ‘…Ñ”¥É•ÑÕÉ¸µ…¹Õ…±M¥µ	•™½É•UÁ‘…Ñ”ì(€ÑÉåì(€€€½¹ÍÐÁ…ÉÍ•õ)M=8¹Á…ÉÍ”¡±½…±MÑ½É…”¹•Ñ%Ñ•´ ‰Í¥µ}Í•½¹‘…Éå}µ…¹Õ…±}Í¥µ}‰•™½É•}ÕÁ‘…Ñ”ˆ¤¤ì(€€€¥˜¡Á…ÉÍ•˜™ÑåÁ•½˜Á…ÉÍ•¹‰¥¹…Éäôôô‰ÍÑÉ¥¹œˆ˜™ÑåÁ•½˜Á…ÉÍ•¹É•Ù¥Í¥½¸ôôô‰ÍÑÉ¥¹œˆ(€€€€€€€˜™Á…ÉÍ•¹‰¥¹…Éä¹±•¹Ñ ðôÐÀäØ˜˜½ym„µ˜À´åuìÜ°ÐÁô½¤¹Ñ•ÍÐ¡Á…ÉÍ•¹É•Ù¥Í¥½¸¤¤(€€€€€É•ÑÕÉ¸Á…ÉÍ•ì(€õ…Ñ¡íô(€É•ÑÕÉ¸¹Õ±°ì)ô)™Õ¹Ñ¥½¸µ…¹…•‘Õ±±M¥µM½ÕÉ•I•Ù¥Í¥½¸¡‘…Ñ„¤ì(€€¼¼ØØØÐèÍ½ÕÉ”µ‰Õ¥±Ðµ…¹…••á•ÕÑ…‰±”…±É•…‘ä¡…Ì„€ÐÀµ¡…ÈÍ½ÕÉ”(€€¼¼½µµ¥Ð¥¸¥ÑÌ¥¹ÍÑ…±±•É••¥ÁÐ¸I•ÕÍ”Ñ¡…Ð%É…Ñ¡•ÈÑ¡…¸Á•É™½Éµ¥¹œ(€€¼¼¥Ñ!ÕˆÌ¡Õ”€½½µµ¥ÑÌ¼ñÍ¡½ÉÐø±½½­ÕÀ…ÐÍ•…Í½¸µ‰Õ¥±Ñ¥µ”¸(€€¼¼Q¡¥Ì¥Ì„É••¥ÁÐµ‰…­•¥‘•¹Ñ¥Ñä°¹½Ð…¸ÕÁÍÑÉ•…´Í¥¹…ÑÕÉ”½ÈId¸(€½¹ÍÐ¥¹ÍÑ…±±•õ‘…Ñ„ü¹¥¹ÍÑ…±±•‘ññíôì(€½¹ÍÐ™Õ±°õ¥¹ÍÑ…±±•¹Í½ÕÉ•}É•Ù¥Í¥½¹}™Õ±°±Í¡½ÉÐõ¥¹ÍÑ…±±•¹É•Ù¥Í¥½¹}Í¡½ÉÐì(€É•ÑÕÉ¸ÑåÁ•½˜™Õ±°ôôô‰ÍÑÉ¥¹œˆ˜˜½ym„µ˜À´åuìÐÁô¼¹Ñ•ÍÐ¡™Õ±°¤˜˜(€€€ÑåÁ•½˜Í¡½ÉÐôôô‰ÍÑÉ¥¹œˆ˜˜½ym„µ˜À´åuìÜ°ÄÉô¼¹Ñ•ÍÐ¡Í¡½ÉÐ¤˜˜(€€€™Õ±°¹ÍÑ…ÉÑÍ]¥Ñ ¡Í¡½ÉÐ¤ý™Õ±°é¹Õ±°ì)ô)™Õ¹Ñ¥½¸É•¹‘•É!½µ•5…¹…•‘M¥µŒ¡‘…Ñ„¥ì(€½¹ÍÐ¥¹ÍÑ…±±•õ‘…Ñ„ü¹¥¹ÍÑ…±±•ì(€½¹ÍÐ¡½µ”õ‘½Õµ•¹Ð¹•Ñ±•µ•¹Ñ	å% ‰¡½µ”µÍ¥µŒµ¥¹™¼ˆ¤ì(€¥˜ …¡½µ•ñð…¥¹ÍÑ…±±•‘ññ‘…Ñ„¹…Ñ¥Ù•}‰¥¹…Éä„ôõ™¥•± ‰‰¥¹…Éäˆ¤¥É•ÑÕÉ¸ì(€½¹ÍÐ‘…Ñ”õÑåÁ•½˜¥¹ÍÑ…±±•¹…Ñ¥Ù…Ñ•‘}…Ñ}ÕÑŒôôô‰ÍÑÉ¥¹œˆ˜˜½yq‘ìÑôµq‘ìÉôµq‘ìÉõP¼¹Ñ•ÍÐ¡¥¹ÍÑ…±±•¹…Ñ¥Ù…Ñ•‘}…Ñ}ÕÑŒ¤ü(€€€¥¹ÍÑ…±±•¹…Ñ¥Ù…Ñ•‘}…Ñ}ÕÑŒ¹Í±¥” À°ÄÀ¤¬ˆ€¡UQƒ²“²æ`¿²^®6Ã²vÓ¶*à¤ˆè‹²^®6Ã²vÓ¶*àƒ®
ƒ²žpƒ®¾ãªâÃ®†tˆì(€¡½µ”¹Ñ•áÑ½¹Ñ•¹Ðô‰M¥µ€ˆ­¥¹ÍÑ…±±•¹™¥±•¹…µ”¬ˆƒ
Ü€ˆ­‘…Ñ”ì(€½¹ÍÐ…µ”õ‘½Õµ•¹Ð¹•Ñ±•µ•¹Ñ	å% ‰¡½µ”µ…µ”µ¥¹™¼ˆ¤ì(€¥˜¡…µ”¥…µ”¹Ñ•áÑ½¹Ñ•¹Ðõ¥¹ÍÑ…±±•¹Í½ÕÉ•}…µ•}‰Õ¥±ü(€€€€‰M¥µƒ²nC®ÎàƒªÊ3²zƒ®æ3®Np€ˆ­¥¹ÍÑ…±±•¹Í½ÕÉ•}…µ•}‰Õ¥±è‰M¥µƒªÊ3²zƒ®æ3®Npƒ¶fW²vàƒ²‚ˆì)ô)™Õ¹Ñ¥½¸…ÁÁ±å5…¹…•‘M¥µŒ¡‘…Ñ„¤ì(€¥˜ …‘…Ñ„ü¹…Ñ¥Ù•}‰¥¹…Éåñð…‘…Ñ„ü¹¥¹ÍÑ…±±•¥É•ÑÕÉ¸™…±Í”ì(€ÍÑ…Ñ”¹Í¥µ½¹¹•Ñ¥½¹=‰Í•ÉÙ…Ñ¥½¸õ¹Õ±°ì(€€ ‰‰¥¹…Éäˆ¤¹Ù…±Õ”õ‘…Ñ„¹…Ñ¥Ù•}‰¥¹…Éäì(€€ ‰É•Ù¥Í¥½¸ˆ¤¹Ù…±Õ”õµ…¹…•‘Õ±±M¥µM½ÕÉ•I•Ù¥Í¥½¸¡‘…Ñ„¥ñð(€€€‘…Ñ„¹¥¹ÍÑ…±±•¹É•Ù¥Í¥½¹}Í¡½ÉÐì(€€¼¼ØäÜÜÌ½™™¥¥…°…¹•á¥ÍÑ¥¹œÍ•±˜µ‰Õ¥±ÐÉ••¥ÁÑÌ…É”‰½Õ¹Ñ¼Ñ¡”(€€¼¼•á…Ð¥¹ÍÑ…±±•‰¥¹…Éä¸9¼É•µ½Ñ”¡•¬½È¹•Ü1$…±°¡•É”¸(€É•µ•µ‰•ÉM•±•Ñ•‘M¥µ	Õ¥±¡‘…Ñ„¹¥¹ÍÑ…±±•¹Í½ÕÉ•}…µ•}‰Õ¥±‘ñð(€€€€¡l‰1Ie}=5AQ%	1}59ˆ°‰=%%1}	%9Ie}%9MQ11ˆ°(€€€€€€‰AU	1%}M1}	U%1Q}	%9Ie}%9MQ11ˆ°‰1=1}M=UI}	U%1Q}%9MQ11‰t¹¥¹±Õ‘•Ì¡‘…Ñ„¹ÍÑ…ÑÕÌ¤ý‘…Ñ„¹…µ•}‰Õ¥±é¹Õ±°¤¤ì(€½¹ÍÐÙ•É¥™¥•‘9½Üõ‘…Ñ„¹½¹¹•Ñ¥½¹}ÁÉ•™•É•¹•}Í…Ù•ôôõÑÉÕ”˜˜(€€€l‰1Ie}=5AQ%	1}59ˆ°‰=%%1}	%9Ie}%9MQ11ˆ°(€€€€€€‰AU	1%}M1}	U%1Q}	%9Ie}%9MQ11ˆ°‰1=1}M=UI}	U%1Q}%9MQ11‰t¹¥¹±Õ‘•Ì¡‘…Ñ„¹ÍÑ…ÑÕÌ¤ì(€¥˜¡Ù•É¥™¥•‘9½Ü¥É•µ•µ‰•ÉÕ¥‘•M¥µ½¹¹•Ñ¥½¸ ¤ì(€É•¹‘•É!½µ•5…¹…•‘M¥µŒ¡‘…Ñ„¤ì(€€ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðõ‘…Ñ„¹½¹¹•Ñ¥½¹}ÁÉ•™•É•¹•}Í…Ù•ôôõ™…±Í”ü(€€€€‹ªÒ®š°M¥µƒ²‚²j¤ƒ²f®Ž0ƒ
Üƒ²ƒ¶tƒ²‚²z”ƒ².“¶2 ¸ƒ®.“²v0ƒ².“¶Z$ƒ²‚²^@ƒªâÃ²†Ðƒ²^ÃªÊÃ²vƒ¶fW²vã¶Vc²ã²jP¸ˆè(€€€Ù•É¥™¥•‘9½Üü‹ªÒ®š°M¥µƒ²^ÃªÊÀƒ¶fW²vã
ß²‚²z”ƒ²f®Ž0ƒ
Üƒ².s²š0ƒ¶fcªÊôƒ¶fW²vã²ró®†pƒ²ž¶Z'¶Vc²ã²jP¸ˆè(€€€€‹ªÒ®š°M¥µƒªÊ÷®†pƒ²ƒ¶w®B ƒ
Üƒ²^ÃªÊÀƒ¶fW²vã
ß²‚²z—²vƒ².“¶Z'¶V€ƒ²"`ƒ²z#²*×®.#®.¸ˆì(€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌµ™…ÑÌˆ±Ù•É¥™¥•‘9½Üü‰½¬ˆè‰Á•¹‘¥¹œˆ°(€€€Ù•É¥™¥•‘9½Üü‹ªÒ®š°M¥µƒ²^ÃªÊÀƒ¶fW²vã
ß²‚²z”ƒ²f®Ž0ˆè‹ªÒ®š°M¥µƒªÊ÷®†pƒ²ƒ¶w®B ˆ±l(€€€€€í±…‰•°è‹ªÊ3²zƒ®6Ã²vÓ¶Àƒ®æ3®Npˆ±Ù…±Õ”éÙ•É¥™¥•‘9½Üü¡‘…Ñ„¹…µ•}‰Õ¥±‘ññ‘…Ñ„¹¥¹ÍÑ…±±•¹Í½ÕÉ•}…µ•}‰Õ¥±‘ñð‹¶fW²vã®B ˆ¤è‹¶b²z°1$ƒªÊ²štƒ²‚ˆ±Ñ½¹”éÙ•É¥™¥•‘9½Üü‰½¬ˆè‰Á•¹‘¥¹œ‰ô°(€€€€€í±…‰•°è‰¥ÐÉ•Ù¥Í¥½¸ƒ²z®‚—ªÂHˆ±Ù…±Õ”é™¥•± ‰É•Ù¥Í¥½¸ˆ¥ô(€€€t±Ù•É¥™¥•‘9½Üü‹¶bã¶f`M¥µƒ¶fW®ÎÓ
ß²^ÃªÊÀƒ²f®Ž0¸ƒ².s²š0ƒ¶fcªÊôƒ²’®æƒ²¶s®*Pƒ®Î®>®†pƒ¶fW²vã¶V§®.#®.¸ˆè(€€€€€€‹²‚²z—®BpƒªÒ®š°ƒ²“²æc®Îã²vƒ²ƒ¶w¶Z#²*×®.#®.¸ƒ¶b²z°1$ƒ²z³ªÊ²šw²vÓ®
`ƒ².s²š0ƒ¶fcªÊôƒ²f®Ž3®–ðƒ²vc®¾ã¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€É•ÑÕÉ¸ÑÉÕ”ì)ô)™Õ¹Ñ¥½¸‘¥ÍÁ±…åM¥µUÁ‘…Ñ•È¡‘…Ñ„¤ì(€½¹ÍÐÍÕÁÁ½ÉÑ•õ	½½±•…¸¡‘…Ñ„¹Ý¥¹‘½ÝÍ}ÍÕÁÁ½ÉÑ•¤ì(€€ ‰Í¥µŒµ¡•¬µ‰Ñ¸ˆ¤¹‘¥Í…‰±•ô…ÍÕÁÁ½ÉÑ•ì(€€ ‰Í¥µŒµÉ½±±‰…¬µ‰Ñ¸ˆ¤¹‘¥Í…‰±•ô…ÍÕÁÁ½ÉÑ•‘ñð…‘…Ñ„¹¥¹ÍÑ…±±•ì(€½¹ÍÐÕÉÉ•¹Ðõ‘…Ñ„¹¥¹ÍÑ…±±•ì(€É•¹‘•É!½µ•5…¹…•‘M¥µŒ¡‘…Ñ„¤ì(€€ ‰Í¥µŒµÕÁ‘…Ñ”µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô…ÍÕÁÁ½ÉÑ•ü(€€€€‰M¥µƒ²^®6Ã²vÓ¶*àƒªÒ®š³®*P]¥¹‘½ÝÌàØÓ²^C²pƒ²ž²nC¶V§®.#®.¸ƒ²ž²‚Dƒ²ž²‚W¶VpƒªÊ÷®†s®*Pƒ²rƒ²ž®B§®.#®.¸ˆè(€€€ÕÉÉ•¹Ðü‹ªÒ®š°ƒ²’Dè€ˆ­ÕÉÉ•¹Ð¹™¥±•¹…µ”¬ˆƒ
Ü€ˆ­ÕÉÉ•¹Ð¹É•Ù¥Í¥½¹}Í¡½ÉÐ¬(€€€€€€ˆƒ
ÜM!ÈÔØ€ˆ­ÕÉÉ•¹Ð¹Í¡„ÈÔØ¹Í±¥” À°ÄØ¤¬‹Š˜ˆè(€€€€‹²VÄƒªÒ®š°M¥µƒ²^²v0ƒ
Üƒ²ž²‚Dƒ²ž²‚W¶Vpƒ².“¶Z$ƒ¶23²vó²v ƒ®ÎªÊ÷¶Vc²ž ƒ²V+²*×®.#®.¸ˆì(€¥˜¡ÍÕÁÁ½ÉÑ•˜˜…‘…Ñ„¹…É¡¥Ù•}•áÑÉ…Ñ½É}…Ù…¥±…‰±”¤(€€€€ ‰Í¥µŒµÕÁ‘…Ñ”µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ð¬ôˆƒ
Ü€Ýèƒ²VW²ÚTƒ¶VÓ²‚pƒªâÃ®*—²vÐƒ¶V²jS¶V§®.#®.¸ˆì(€€ ‰Í¥µŒµ±½…°µ¥¹ÍÑ…±°µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô…ÍÕÁÁ½ÉÑ•ü(€€€€‰M¥µƒ²“²æ`ƒªÒ®š³®*P]¥¹‘½ÝÌàØÓ²^C²s®ž0ƒ²ž²nC¶V§®.#®.¸ˆè(€€€€…‘…Ñ„¹…É¡¥Ù•}•áÑÉ…Ñ½É}…Ù…¥±…‰±”ü(€€€€ˆÜµi¥Àƒ².“¶Z'¶23²vóªÎðAåÑ¡½¸€Ýèƒ¶VÓ²‚pƒªâÃ®*—²vƒ®ª£®F@ƒ²Âû²ž ƒ®ªï¶Z#²*×®.#®.¸ƒ¶R®†sªÞã®z ƒ²“²æ`ƒ¶fcªÊ÷²vƒ®Î×ªÖ³¶VcªÆÃ®
`ƒ²V®z`€Üµi¥Àƒ²V#®
Ó®–ðƒ²vÓ²j§¶Vc²ã²jP¸ˆè(€€€€ˆÝèƒ²VW²ÚTƒ¶VÓ²‚pƒªâÃ®*”ƒ²’®æ®B €£²“²æc®Bp€Üµi¥Àƒ®bC®*Pƒ¶R®†sªÞã®z AåÑ¡½¸¤ƒ
ÜƒªÎ×².t]¥¹‘½ÝÌàØÐ€¸Ýèƒ²“²æcªÂ ƒªÂ®*—¶V§®.#®.¸ˆì)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•™É•Í¡M¥µUÁ‘…Ñ•È¡ÁÉ•™•É5…¹…•õ™…±Í”±Í…Ù•‘½¹¹•Ñ¥½¸õ¹Õ±°¤ì(€½¹ÍÐÍÑ…ÑÕÌõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½ÍÑ…ÑÕÌˆ¤ì(€‘¥ÍÁ±…åM¥µUÁ‘…Ñ•È¡ÍÑ…ÑÕÌ¤ì(€¥˜¡ÍÑ…ÑÕÌ¹…Ñ¥Ù•}‰¥¹…Éä˜˜¡ÁÉ•™•É5…¹…•‘ñð…™¥•± ‰‰¥¹…Éäˆ¤¤¥…ÁÁ±å5…¹…•‘M¥µŒ¡ÍÑ…ÑÕÌ¤ì(€•±Í”¥˜¡ÁÉ•™•É5…¹…•˜˜…ÍÑ…ÑÕÌ¹…Ñ¥Ù•}‰¥¹…Éä˜™ÍÑ…ÑÕÌ¹ÁÉ•Ù¥½ÕÌü¹Í¡„ÈÔØ˜˜(€€€€€€€€€Í…Ù•‘½¹¹•Ñ¥½¸ü¹‰¥¹…Éå}Í¡„ÈÔØôôõÍÑ…ÑÕÌ¹ÁÉ•Ù¥½ÕÌ¹Í¡„ÈÔØ¥ì(€€€€¼¼Q¡”½¹±äÍ…Ù•½¹¹•Ñ¥½¸Ý…ÌÑ¡”¹½Üµ‘•…Ñ¥Ù…Ñ•µ…¹…•‰¥¹…Éä¸(€€€€¼¼¼¹½ÐÍ¥±•¹Ñ±äÉ•ÍÕÉÉ•Ð¥Ð…™Ñ•ÈÉ½±±‰…¬¸(€€€€ ‰‰¥¹…Éäˆ¤¹Ù…±Õ”ôˆˆì ‰É•Ù¥Í¥½¸ˆ¤¹Ù…±Õ”ôˆˆì(€€€ÍÑ…Ñ”¹Í¥µ	Õ¥±‘=‰Í•ÉÙ…Ñ¥½¸õ¹Õ±°ì(€€€ÍÑ…Ñ”¹Í¥µ½¹¹•Ñ¥½¹=‰Í•ÉÙ…Ñ¥½¸õ¹Õ±°ì(€€€€ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÒ®š°M¥µªÂ ƒ¶VÓ²‚s®Bc²^#²*×®.#®.¸ƒ²zC®>dƒ²“²æ`ƒ®bC®*PƒªâÃ²†Ðƒ²“²æ`ƒ²ž²‚Dƒ²^ÃªÊÃ²vƒ²vÓ²j§¶Vc²ã²jP¸ˆì(€ô•±Í”ì(€€€€¼¼AÉ•Í•ÉÙ”…¸¥¹‘•Á•¹‘•¹Ñ±äÍ•±•Ñ••á•ÕÑ…‰±”¸=¹±äÕÁÉ…‘”„Í…Ù•(€€€€¼¼Í¡½ÉÐÉ•Ù¥Í¥½¸¥˜Ñ¡¥Ì¥ÌÑ¡”M5µ…¹…••á•ÕÑ…‰±”°Ñ¡”Í¡½ÉÐ%¥Ì(€€€€¼¼•á…Ñ±ä¥ÑÌÍ…Ù•µ…¹…•ÁÉ•™¥à°…¹„€ÐÀµ¡…ÈÍ½ÕÉ”É••¥ÁÐ•á¥ÍÑÌ¸(€€€€¼¼¼¹½ÐÍ¥±•¹Ñ±äÉ•ÝÉ¥Ñ”Ñ¡”‘ÕÉ…‰±”ÕÍ•ÈÍ•ÑÑ¥¹œè•áÁ±¥¥Ð½¹™¥Éµ…Ñ¥½¸(€€€€¼¼É•µ…¥¹Ì¹••ÍÍ…ÉäÑ¼Í…Ù”Ñ¡”¹•Ý±ä‘¥ÍÁ±…å•™Õ±°É•Ù¥Í¥½¸¸(€€€½¹ÍÐ™Õ±°õµ…¹…•‘Õ±±M¥µM½ÕÉ•I•Ù¥Í¥½¸¡ÍÑ…ÑÕÌ¤ì(€€€¥˜¡™Õ±°˜™™¥•± ‰‰¥¹…Éäˆ¤ôôõÍÑ…ÑÕÌ¹…Ñ¥Ù•}‰¥¹…Éä˜˜(€€€€€€™¥•± ‰É•Ù¥Í¥½¸ˆ¤ôôõÍÑ…ÑÕÌ¹¥¹ÍÑ…±±•¹É•Ù¥Í¥½¹}Í¡½ÉÐ¤ì(€€€€€€ ‰É•Ù¥Í¥½¸ˆ¤¹Ù…±Õ”õ™Õ±°ì(€€€€€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌµ™…ÑÌˆ°‰Á•¹‘¥¹œˆ°(€€€€€€€€‹ªÒ®š°M¥µƒ²‚²ÊÐƒ²nC®ÎàM!ƒ²z®‚—®B ƒ
Üƒ®.“².pƒ²‚²z”ƒ¶V²jPˆ±l(€€€€€€€€€í±…‰•°è‰¥Ðƒ²nC®ÎàM!ƒ²z®‚—ªÂHˆ±Ù…±Õ”é™Õ±±ô°(€€€€€€€€€í±…‰•°è‰1$ƒ²^ÃªÊÀƒ²¶pˆ±Ù…±Õ”è‹²‚²ÊÐM!ƒ®Âc²bƒ¶nƒªÊ²štƒ²‚ˆ±Ñ½¹”è‰Á•¹‘¥¹œ‰ô(€€€€€€€t°‹¶fS®¦Ðƒ²z®‚—ªÂK®ž0ƒ®ÎªÊ÷¶Z#²*×®.#®.¸ƒªâÃ²†Ðƒ²‚²z—ªÂKªÎðƒ².“¶Z'¶23²vðƒªÊ²štƒªÊÃªÎó®*PƒªÞã®2®†s²vÓ®¦Àƒ²zC®>g²ró®†pƒ²vã²šw®Bc²ž®*Pƒ²V+²*×®.#®.¸ˆ¤ì(€€€€€€ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹ªÒ®š°ƒ²zC²ÊÐƒ®æ3®Ns²v`ƒ²‚²ÊÐƒ²3²*¥ÐM!®–ðƒ¶b²z°ƒ²z®‚—²æã²^@ƒ²‚²j§¶Z#²*×®.#®.¸€ˆ¬(€€€€€€€€‰¥Ñ!Õˆƒ®.£²ÚTÉ•Ù¥Í¥½¸ƒ²†Ã¶j0ƒ²^²vÐƒ².s²š0ƒ²nC®Îã²vƒ¶fW²vã¶V€ƒ²"`ƒ²z#²*×®.#®.¸€ˆ¬(€€€€€€€€‹®.“²v0ƒ².“¶Z'²^C®>ƒ²‚²z—¶Vc®‚“®¦ÐƒŠaM¥µƒ²^ÃªÊÀƒ¶fW²vã
ß²‚²z—Šg²vƒ®"3®~³²Žó²ã²jP¸ˆì(€€€ô(€ô(€É•ÑÕÉ¸ÍÑ…ÑÕÌì)ô)½¹ÍÐM%5}1=1}	U%1}A!MLõ=‰©•Ð¹™É••é”¡ì(€!-}a%MQ%9él‹ªâÃ²†Ðƒ²“²æ`ƒ¶fW²vàˆ°‹ªâÃ²†ÐƒªÒ®š°ƒ²“²æ`ƒ²¶s®–ðƒ¶fW²vã¶Vc²ã²jP¸‰t°(€YI%e}a%MQ%9él‹ªâÃ²†Ðƒ².“¶Z'¶23²vðƒªÊ²štˆ°‹ªâÃ²†Ðƒ².“¶Z'¶23²vóªÎðƒ¶b²z°ƒªÊ3²zƒ®æ3®Ns®–ðƒ¶fW²vã¶Vc²ã²jP¸‰t°(€Q==1Lél‹®æ3®Npƒ®>ªÖ°ƒ¶fW²vàˆ°‰¥Ð°Y¥ÍÕ…°MÑÕ‘¥¼¬¬	Õ¥±Q½½±Ì°]¥¹‘½ÝÌM,°5…­”°9¥¹©„ƒ²“²æ`ƒ²¶s®–ðƒ¶fW²vã¶Vc²ã²jP¸‰t°(€AIAI}1=él‹®æ3®Npƒ²zG²^ƒ¶>Ó®6Pƒ²’®æˆ°‹ªÒ®š°ƒ¶>Ó®6Pƒ²‚GªÞðƒªÚ3¶VsªÎðƒ®RS²*“¶°ƒ²^³²r€ƒªÎ×ªÂ²vƒ¶fW²vã¶Vc²ã²jP¸‰t°(€%9MQ11}Q==1Lél‹®æ3®Npƒ®>ªÖ°ƒ²“²æ`ˆ°‹²“²æ`ƒ¶R®†sªÞã®z£²v`ƒ²b“®–`°ƒªÒ®š³²z@ƒ²*ç²vàƒ®Â<ƒ®RS²*“¶°ƒ²^³²r€ƒªÎ×ªÂ²vƒ¶fW²vã¶Vc²ã²jP¸‰t°(€!-}1%Yél‹¶b²z°ƒªÊ3²zƒ®æ3®Npƒ²z³¶fW²vàˆ°‹®“¶*ã²n3¶³²f ƒ¶b²z°ƒªÊ3²zƒ®æ3®Ns®–ðƒ¶fW²vã¶Vpƒ®Jƒ²zC®>dƒ¶fW®ÎÓ®–ðƒ®.“².pƒ².“¶Z'¶Vc²ã²jP¸‰t°(€M=UIél‹ªÎ×².tƒ²3²*ƒ®.“²jÓ®†s®Ns
ßªÊ²štˆ°‰¥Ðƒ²^ÃªÊÀ°ƒ®RS²*“¶°ƒªÎ×ªÂƒ®Â<ƒ²3²*ƒªÊ²štƒ²b“®–c®–ðƒ¶fW²vã¶Vc²ã²jP¸‰t°(€=9%UIél‰1$ƒ®æ3®Npƒ²“²‚Tˆ°‰5…­”ƒ²“²‚Tƒ®Â<¬¬ƒ²îÓ¶23²vó®~³
Ý]¥¹‘½ÝÌM,ƒªÖ³²Ç²vƒ¶fW²vã¶Vc²ã²jP¸‰t°(€=5A%1él‰M¥µ1$ƒ²îÓ¶23²vðˆ°‹²îÓ¶23²vðƒ²b“®–`ƒ®Â<ƒ®RS²*“¶³
ß®¦S®ª£®š°ƒ²^³²rƒ®–ðƒ²V®z`ƒ®†sªÞã²^C²pƒ¶fW²vã¶Vc²ã²jP¸‰t°(€YI%dél‹² ƒ².“¶Z'¶23²vó
ß®
Ó²z”ƒªÊ3²zƒ®æ3®NpƒªÊ²štˆ°‹².“¶Z'¶23²vðƒªÊ²štƒ²b“®–c®–ðƒ¶fW²vã¶Vc²ã²jP¸ƒªâÃ²†Ðƒ²“²æc®–ðƒªÂW²‚s®†pƒªÖC²ÊÓ¶Vc²ž ƒ²V+²*×®.#®.¸‰t)ô¤ì)™Õ¹Ñ¥½¸Í¥µ1½…±	Õ¥±‘…¥±ÕÉ•5•ÍÍ…”¡•ÉÈ¥ì(€¥˜¡•ÉÈ¹Í…™•MÑ…”„ôô‰M%5}1=1}	U%1ˆ¥É•ÑÕÉ¸¹Õ±°ì(€½¹ÍÐ¥¹™¼õ=‰©•Ð¹¡…Í=Ý¸¡M%5}1=1}	U%1}A!ML±•ÉÈ¹Í…™•	Õ¥±‘A¡…Í”¤ü(€€€M%5}1=1}	U%1}A!MMm•ÉÈ¹Í…™•	Õ¥±‘A¡…Í•tél‹®†s²î°ƒ®æ3®Npˆ°‹².“¶2 ƒ²nC²vã²vƒ¶fW²vã¶Vc²ã²jP¸‰tì(€½¹ÍÐ½‘”ô½ymµiumµhÀ´å}uìÄ°ÄÄåô¼¹Ñ•ÍÐ¡•ÉÈ¹µ•ÍÍ…•ñðˆˆ¤ý•ÉÈ¹µ•ÍÍ…”è‰M%5}1=1}	U%1}%1ˆì(€½¹ÍÐ¹•áÐõ½‘”ôôô‰M%5}1=1}1%Y}	U%1}!9ˆü(€€€€‹®æ3®Npƒ²’®æƒ®bC®*Pƒ².“¶Z$ƒ²’DƒªÊ3²zƒ®æ3®NsªÂ ƒ®ÎªÊ÷®Bc²^#²*×®.#®.¸ƒ¶b²z°ƒªÊ3²z²^@ƒ®ž{®*Pƒ²3²*“®–ðƒ¶fW²vã¶Vc®>®†tƒ²zC®>dƒ¶fW®ÎÓ®–ðƒ®.“².pƒ².“¶Z'¶Vc²ã²jP¸ˆè(€€€½‘”ôôô‰M%5}1=1}]%9Q}U9Y%1	1ˆü(€€€€‰]¥¹‘½ÝÌƒ²VÄƒ²“²æ`ƒªÒ®š³²z@¡Ý¥¹•Ð¤ƒ®bC®*Pƒ¶V²jS¶Vpƒ®æ3®Npƒ®>ªÖ°ƒ²“²æ`ƒ²¶s®–ðƒ¶fW²vã¶Vc²ã²jP¸ˆé¥¹™½lÅtì(€½¹ÍÐÁ…Ñ õ•ÉÈ¹±½…±	Õ¥±‘1½A…Ñ ì(€½¹ÍÐ±½œõÑåÁ•½˜Á…Ñ ôôô‰ÍÑÉ¥¹œˆ˜™Á…Ñ ¹±•¹Ñ ðôÈÀÐà˜˜„½mqàÀÀµqàÅ™qàÝ™t¼¹Ñ•ÍÐ¡Á…Ñ ¤ü(€€€€ˆƒ
Üƒ²vÓ®Ê ƒ².s®>²v`ƒ®†s²î°ƒ®†sªÞàè€ˆ­Á…Ñ ¬ˆ€£®.“²v0ƒ®æ3®Ns²^C²pƒ®6»²ZÓ²NÃ®¾®†pƒ¶V²jS¶Vc®¦Ðƒ®¢ó²‚ ƒ®Î×²
³¶Vc²ã²jP¸ƒªÎ×²r€ƒ²‚ƒªÂs²vã²‚W®ÎÓ®–ðƒ¶fW²vã¶Vc²ã²jP¸¤ˆè(€€€€ˆƒ
Üƒ²vÓ®Ê ƒ².s®>²v`ƒ®†sªÞàƒ¶23²vðƒ²r²æcªÂ ƒªâÃ®†w®Bc²ž ƒ²V+²Vc²*×®.#®.¸ˆì(€É•ÑÕÉ¸¥¹™½lÁt¬ˆƒ².“¶2 € ˆ­½‘”¬ˆ¤ƒ
Ü€ˆ­¹•áÐ­±½œ¬ˆƒªâÃ²†Ðƒ²“²æc
ßªÎ²
ÀƒªâÃ®†w²v ƒ²rƒ²ž®B§®.#®.¸ˆì)ô)™Õ¹Ñ¥½¸‰•¥¹M¥µAÉ•Á…É•Ñ¥Ù¥Ñä ¥ì(€½¹ÍÐÍ•Ñ¥½¸ô ‰Í¥µŒµÁÉ•Á…É”µÉÕ¹¹¥¹œˆ¤±•±…ÁÍ•ô ‰Í¥µŒµÁÉ•Á…É”µ•±…ÁÍ•ˆ¤ì(€½¹ÍÐÍÑ…ÉÑ•õ…Ñ”¹¹½Ü ¤ì(€½¹ÍÐÁÉ½É•ÍÍ%õÝ¥¹‘½Ü¹ÉåÁÑ¼ü¹•ÑI…¹‘½µY…±Õ•Ìü(€€€ÉÉ…ä¹™É½´¡Ý¥¹‘½Ü¹ÉåÁÑ¼¹•ÑI…¹‘½µY…±Õ•Ì¡¹•ÜU¥¹ÐáÉÉ…ä ÄØ¤¤±ØôùØ¹Ñ½MÑÉ¥¹œ ÄØ¤¹Á…‘MÑ…ÉÐ È°ˆÀˆ¤¤¹©½¥¸ ˆˆ¤é¹Õ±°ì(€½¹ÍÐ±…‰•±Ìõì(€€€!-}1%Yè‹¶b²z°-H1¥Ù”ƒªÊ3²zƒ®æ3®Npƒ¶fW²vàˆ±!-}a%MQ%9è‹ªâÃ²†ÐM¥µƒ²“²æ`ƒ¶fW²vàˆ°(€€€YI%e}MYè‹ªâÃ²†Ðƒ²^ÃªÊÀƒªÊ²štˆ±!-}=%%0è‹ªÎ×².tƒ®ÂÃ¶>³®Îã
ß²3²*ƒ¶bã¶f`ƒ¶fW²vàˆ°(€€€=]91=}=%%0è‹ªÎ×².tƒ².“¶Z'¶23²vðƒ®.“²jÓ®†s®Npˆ±!-}AU	1%}!è‹ªâÃ²†ÐƒªÎ×ªÂpƒ²zC²ÊÐƒ®æ3®Npƒ¶fW²vàˆ°(€€€YI%e}AU	1%}M=UIè‹ªÎ×ªÂpƒ²zC²ÊÐƒ®æ3®Npƒ²nC®Îàƒ¶fW²vàˆ±=]91=}AU	1%è‹ªÎ×ªÂpƒ²zC²ÊÐƒ®æ3®Npƒ®.“²jÓ®†s®Npˆ°(€€€YI%e}I!%Yè‹®.“²jÓ®†s®Npƒ¶23²vó
ß²b²"c²štƒªÊ²štˆ±aQIQ}%9MQ10è‹²VW²ÚTƒ¶VÓ²‚s
ß²“²æ`ˆ°(€€€YI%e}1$è‹².“¶Z'¶23²vó
ß®
Ó²z”ƒªÊ3²zƒ®æ3®NpƒªÊ²štˆ±MY}=99Q%=8è‹²^ÃªÊÀƒ²“²‚Tƒ²‚²z”ˆ°(€€€!-}M=UI}11	,è‹ªÎ×².tƒ²3²*ƒ®æ3®NpƒªÂ®*”ƒ²^³®Ú ƒ¶fW²vàˆ±1=1}	U%1è‹®†s²î°ƒ®æ3®Npƒ²’®æˆ°(€€€Q==1Lè‹®æ3®Npƒ®>ªÖ°ƒ¶fW²vàˆ±YI%e}a%MQ%9è‹ªâÃ²†Ðƒ².“¶Z'¶23²vðƒªÊ²štˆ±AIAI}1=è‹®æ3®Npƒ²zG²^ƒ¶>Ó®6Pƒ²’®æˆ°(€€€%9MQ11}Q==1Lè‹²Ös²Ò ƒ®æ3®Npƒ®>ªÖ°ƒ²“²æ`ˆ±M=UIè‹ªÎ×².tƒ²3²*ƒ®.“²jÓ®†s®Ns
ßªÊ²štˆ°(€€€=9%UIè‰1$ƒ®æ3®Npƒ²“²‚Tˆ±=5A%1è‰M¥µ1$ƒ²îÓ¶23²vðˆ±YI%dè‹ªÊ3²zƒ®æ3®Ns
ß².“¶Z'¶23²vðƒªÊ²štˆ°(€€€=9M9Pè‹®æ3®Npƒ®>ªÖ°ƒ²“²æ`ƒ®>g²v`ƒ¶fW²vàˆ(€ôì(€±•ÐÁ¡…Í”ô‰!-}1%Yˆ±ÍÑ½ÁÁ•õ™…±Í”±É•…‘¥¹œõ™…±Í”±Á…ÕÍ•õ™…±Í”±¹•áÑA½±°õÍÑ…ÉÑ•¬ÄÀÀÀ±•Á½ ôÀì(€ÍÑ…Ñ”¹Í¥µAÉ•Á…É•Ñ¥Ù¥ÑäõÑÉÕ”ì(€Í•Ñ¥½¸¹¡¥‘‘•¸õ™…±Í”ì(€½¹ÍÐÉ•¹‘•Èô ¤ôùì(€€€•±…ÁÍ•¹Ñ•áÑ½¹Ñ•¹Ðõ5…Ñ ¹™±½½È ¡…Ñ”¹¹½Ü ¤µÍÑ…ÉÑ•¤¼ÄÀÀÀ¤¬‹²Ò ƒªÊ÷ªÎðƒ
Ü€ˆ¬¡±…‰•±ÍmÁ¡…Í•uñð‹²s®Êƒ²zG²^ƒ¶fW²vàƒ²’Dˆ¤ì(€€€ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤ì(€ôì(€½¹ÍÐÑ¥¬ô ¤ôùì(€€€É•¹‘•È ¤ì(€€€¥˜ …ÁÉ½É•ÍÍ%‘ññÍÑ½ÁÁ•‘ññÉ•…‘¥¹ññÁ…ÕÍ•‘ññ…Ñ”¹¹½Ü ¤ñ¹•áÑA½±°¥É•ÑÕÉ¸ì(€€€É•…‘¥¹œõÑÉÕ”í¹•áÑA½±°õ…Ñ”¹¹½Ü ¤¬ÈÀÀÀí½¹ÍÐ½‰Í•ÉÙ•‘Á½ õ•Á½ ì(€€€…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½ÁÉ•Á…É”µÁÉ½É•ÍÌýÉ•ÅÕ•ÍÑ}¥ôˆ­ÁÉ½É•ÍÍ%¤¹Ñ¡•¸¡‘…Ñ„ôùì(€€€€€¥˜ …ÍÑ½ÁÁ•˜™½‰Í•ÉÙ•‘Á½ ôôõ•Á½ ˜™=‰©•Ð¹¡…Í=Ý¸¡±…‰•±Ì±‘…Ñ„ü¹Á¡…Í”¤¥íÁ¡…Í”õ‘…Ñ„¹Á¡…Í”íÉ•¹‘•È ¤íô(€€€ô¤¹…Ñ   ¤ôùí¥˜ …ÍÑ½ÁÁ•˜™½‰Í•ÉÙ•‘Á½ ôôõ•Á½ ¥íÁ¡…Í”õ¹Õ±°íÉ•¹‘•È ¤íõô¤(€€€€€€¹™¥¹…±±ä  ¤ôùíÉ•…‘¥¹œõ™…±Í”íô¤ì(€ôì(€É•¹‘•È ¤ì(€½¹ÍÐ±½¬õÝ¥¹‘½Ü¹Í•Ñ%¹Ñ•ÉÙ…°¡Ñ¥¬°ÄÀÀÀ¤ì(€½¹ÍÐÍÑ½Àô ¤ôùíÍÑ½ÁÁ•õÑÉÕ”í•Á½ ¬¬íÝ¥¹‘½Ü¹±•…É%¹Ñ•ÉÙ…°¡±½¬¤íÍ•Ñ¥½¸¹¡¥‘‘•¸õÑÉÕ”íÍÑ…Ñ”¹Í¥µAÉ•Á…É•Ñ¥Ù¥Ñäõ™…±Í”íÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤íôì(€ÍÑ½À¹ÁÉ½É•ÍÍ%õÁÉ½É•ÍÍ%ì(€ÍÑ½À¹½¹Í•¹Ðô ¤ôùíÁ…ÕÍ•õÑÉÕ”í•Á½ ¬¬íÁ¡…Í”ô‰=9M9PˆíÉ•¹‘•È ¤íôì(€ÍÑ½À¹É•ÍÕµ”ô ¤ôùíÁ…ÕÍ•õ™…±Í”í•Á½ ¬¬íÁ¡…Í”ô‰!-}1%Yˆí¹•áÑA½±°õ…Ñ”¹¹½Ü ¤íÉ•¹‘•È ¤íôì(€É•ÑÕÉ¸ÍÑ½Àì)ô)™Õ¹Ñ¥½¸Í¥µAÉ½Ù¥Í¥½¹…¥±ÕÉ•5•ÍÍ…”¡É•ÍÕ±Ð¤ì(€½¹ÍÐ‘¥…œõÉ•ÍÕ±Ð¹Í½ÕÉ•}‘¥…¹½ÍÑ¥Íññíôì(€½¹ÍÐ¡•…õ‘¥…œ¹¡•…‘}Í½ÕÉ•ññíôì(€½¹ÍÐ‰Õ¥±õØôùÑåÁ•½˜Øôôô‰ÍÑÉ¥¹œˆ˜˜½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡Ø¤ýØé¹Õ±°ì(€½¹ÍÐ½‘”õØôùÑåÁ•½˜Øôôô‰ÍÑÉ¥¹œˆ˜˜½ymµiumµhÀ´å}uìÄ°ÄÀÁô¼¹Ñ•ÍÐ¡Ø¤ýØé¹Õ±°ì(€±•ÐÉ•…Í½¸ì(€¥˜¡É•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰1%Y}UAQ}M=UI}AAI=Y1}IEU%Iˆ¤(€€€É•…Í½¸ô‹¶b²z°1¥Ù—²^@ƒ®ž{®*PƒªÎ×².tƒªÂÇ².€ƒ®â3®zs²æcªÂ ƒ²z#²*×®.#®.¸ƒ®¾ã®ÎG¶V¤ƒ²nC®Îã²vÓ®¾®†pƒ®Î®>ƒ®>g²vcªÂ ƒ¶V²jS¶V§®.#®.¸ˆì(€•±Í”¥˜¡É•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰1=1}	U%1}Q==1M}IEU%Iˆ¤(€€€É•…Í½¸ô‹¶bã¶f`ƒªÎ×².tƒ²3²*“®–ðƒ¶fW²vã¶Z#²*×®.#®.¸ƒ®†s²î°ƒ®æ3®Npƒ®>ªÖ°ƒ²“²æ`ƒ®>g²vcªÂ ƒ¶V²jS¶V§®.#®.¸ˆì(€•±Í”¥˜¡É•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰1=1}	U%1}IMQIQ}IEU%Iˆ¤(€€€É•…Í½¸ô‹®æ3®Npƒ®>ªÖ°ƒ²“²æ`ƒ¶n]¥¹‘½ÝÏ®–ðƒ²z³².s²zG¶VcªÎ€M¥µƒ²zC®>dƒ¶fW®ÎÓ
ß²“²æc®–ðƒ².“¶Z'¶Vc²ã²jP¸ˆì(€•±Í”¥˜¡É•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰M=UI}	U%1}IEU%IM}I5=Q}	U%1Hˆ¤(€€€É•…Í½¸ô‹¶b²z°ƒªÊ3²zªÎðƒ²vó²æc¶Vc®*PƒªÎ×².tƒ²3²*“®*Pƒ¶fW²vã¶Z#²ž®ž0ƒ¶bã¶f`ƒ².“¶Z'¶23²vó²vƒ¶fW®ÎÓ¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ƒ²zC®>dƒ¶fW®ÎÓ²^C²pƒ®†s²î°ƒ®æ3®NpƒªÂ®*”ƒ²^³®Ú®–ðƒ®.“².pƒ¶fW²vã¶Vc²ã²jP¸ˆì(€•±Í”¥˜¡¡•…¹ÍÑ…ÑÕÌôôô‰	U%1}5%M5Q ˆ˜™‰Õ¥±¡¡•…¹Í½ÕÉ•}‰Õ¥±¤˜™‰Õ¥±¡É•ÍÕ±Ð¹…µ•}‰Õ¥±¤˜™¡•…¹Í½ÕÉ•}‰Õ¥±„ôõÉ•ÍÕ±Ð¹…µ•}‰Õ¥±¤(€€€É•…Í½¸ô‹²Ös².€ƒªÎ×².tM¥µƒ²3²*“²v`ƒªÊ3²zƒ®æ3®Ns®*P€ˆ­¡•…¹Í½ÕÉ•}‰Õ¥±¬‹²z®.#®.¸ƒ¶b²z°-H1¥Ù”€ˆ­É•ÍÕ±Ð¹…µ•}‰Õ¥±¬‹²f ƒ®.“®–Ó®¾®†pƒ²vÐƒ²3²*“®–ðƒ²îÓ¶23²vó¶VÓ®>ƒ¶VÓªÊÃ®Bc²ž ƒ²V+²*×®.#®.¸ƒªÎ×².tƒ²3²*ƒªÂÇ².€ƒ¶nƒ²zC®>dƒ¶fW®ÎÓ
ß²“²æc®–ðƒ®.“².pƒ².“¶Z'¶Vc²ã²jP¸ˆì(€•±Í”¥˜¡¡•…¹ÍÑ…ÑÕÌôôô‰U9YI%%ˆ¤(€€€É•…Í½¸ô‹²Ös².€ƒªÎ×².tM¥µƒ²3²*“²v`ƒªÊ3²zƒ®æ3®Ns®–ðƒ¶fW²vã¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ƒ²3²*ƒ²†Ã¶j3
ßªÊ²štƒ².“¶2£²vÓ®¦Àƒ².“²‚pƒ®æ3®Npƒ®Ú#²vó²æ`ƒ²^³®Ú®*Pƒ®¾ã¶fW²‚W²z®.#®.¸ƒ®“¶*ã²n3¶°ƒ²^ÃªÊÃ²vƒ¶fW²vã¶VcªÎ€ƒ²zC®>dƒ¶fW®ÎÓ
ß²“²æc®–ðƒ®.“².pƒ².“¶Z'¶Vc²ã²jP¸ˆì(€•±Í”(€€€É•…Í½¸ô‹¶b²z°1¥Ù”ƒ®æ3®Ns²^@ƒ²vó²æc¶Vc®*Pƒ®.“²jÓ®†s®NpƒªÂ®*—¶Vpƒ².“¶Z'¶23²vó²vƒ¶fW®ÎÓ¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ƒªÎ×².tƒ²3²*ƒ¶bã¶f`ƒ²^³®Ú®*Pƒ¶fW²vã®Bc²ž ƒ²V+²Vc²*×®.#®.¸ˆì(€½¹ÍÐ‘•Ñ…¥±Ìõmtì(€¥˜¡½‘”¡¡•…¹ÁÉ½‰±•´¤¥‘•Ñ…¥±Ì¹ÁÕÍ  ‹ªÎ×².tƒ²3²*è€ˆ­¡•…¹ÁÉ½‰±•´¤ì(€½¹ÍÐ±¥Ù•UÁ‘…Ñ”õ‘¥…œ¹±¥Ù•}ÕÁ‘…Ñ•}Í½ÕÉ•ññíôì(€¥˜¡±¥Ù•UÁ‘…Ñ”¹ÍÑ…ÑÕÌôôô‰9=Q}=U9ˆ¥‘•Ñ…¥±Ì¹ÁÕÍ  ‹¶VÓ®.ä1¥Ù”ƒªÂÇ².€ƒ®â3®zs²æ`ƒ®¾ã®ÂsªÊ°ˆ¤ì(€¥˜¡½‘”¡±¥Ù•UÁ‘…Ñ”¹ÁÉ½‰±•´¤¥‘•Ñ…¥±Ì¹ÁÕÍ  ‰1¥Ù”ƒªÂÇ².€ƒ²nC®Îàè€ˆ­±¥Ù•UÁ‘…Ñ”¹ÁÉ½‰±•´¤ì(€¥˜¡½‘”¡‘¥…œ¹½™™¥¥…±}¥¹‘•á}ÁÉ½‰±•´¤¥‘•Ñ…¥±Ì¹ÁÕÍ  ‹ªÎ×².tƒ®ÂÃ¶>°ƒ²†Ã¶j0è€ˆ­‘¥…œ¹½™™¥¥…±}¥¹‘•á}ÁÉ½‰±•´¤ì(€¥˜¡½‘”¡‘¥…œ¹½™™¥¥…±}¥¹ÍÑ…±±}•ÉÉ½È¤¥‘•Ñ…¥±Ì¹ÁÕÍ  ‹ªÎ×².tƒ®ÂÃ¶>°ƒ²“²æ`è€ˆ­‘¥…œ¹½™™¥¥…±}¥¹ÍÑ…±±}•ÉÉ½È¤ì(€¥˜ ¡‘¥…œ¹ÁÕ‰±¥}É•±•…Í•}•ÉÉ½ÉÌüýÉ•ÍÕ±Ð¹ÁÕ‰±¥}É•±•…Í•}•ÉÉ½ÉÌ¤øÀ¥‘•Ñ…¥±Ì¹ÁÕÍ  ‹ªÎ×ªÂpƒ²zC²ÊÐƒ®æ3®Npƒ²†Ã¶j0ƒ®bC®*PƒªÊ²šw
ß²“²æ`ƒ².“¶2 ˆ¤ì(€É•ÑÕÉ¸É•…Í½¸¬¡‘•Ñ…¥±Ì¹±•¹Ñ üˆƒ
Ü€ˆ­‘•Ñ…¥±Ì¹©½¥¸ ˆƒ
Ü€ˆ¤¬ˆ¸ˆèˆˆ¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸…ÕÑ½AÉ•Á…É•M¥µŒ¡í½µ‰¥¹•õ™…±Í•ôõíô¤ì(€½¹ÍÐÍÑ…ÑÕÌô ‰Í¥µŒµ…ÕÑ¼µÁÉ•Á…É”µÍÑ…ÑÕÌˆ¤ì(€½¹ÍÐ‰ÕÑÑ½¸ô ‰Í¥µŒµ…ÕÑ¼µÁÉ•Á…É”µ‰Ñ¸ˆ¤ì(€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹¶b²z°ƒ¶VsªÖ´1¥Ù”ƒ®æ3®Ns²^@ƒ®ž{®*PƒªâÃ²†ÐM¥µ®–ðƒ¶fW²vã¶VcªÎ€°ƒ²^²ró®¦ÐƒªÎ×².tƒ®ÂÃ¶>³®Îàƒ®bC®*PƒªâÃ²†Ðƒ²zC²ÊÐƒ®æ3®Ns®–ðƒ®.“²jÓ®†s®Ns¶V§®.#®.¸ƒ®ª£®F@ƒ²^²ró®¦ÐƒªÎ×².tƒ²3²*“®–ðƒ²vÐA²^C²pƒ²îÓ¶23²vó¶V§®.#®.¸ƒ²^ÃªÊÀƒ¶fW²vãªÎðƒ²‚²z—ªæ3²ž ƒ²zC®>g²ró®†pƒ²Êc®š³¶Vƒªæ3²jPüˆ¬¡½µ‰¥¹•ü‰q¹q»²vÓ²ZÓ²pƒ².s²š0ƒ¶fcªÊ÷²vƒ¶fW²vã
ß²’®æ¶V§®.#®.¸ƒªâÃ²†ÐƒªÊ²štƒ²zC®Ž3®–ðƒ²jÃ²€ƒ²
³²j§¶Vc®¦Àƒ¶V²jS¶Vpƒ²nC®Îàƒ²"c²žDƒ®Â<ƒ²‚W²‚M¥µƒ¶fW²vã²vÐƒ®Âs²w¶V€ƒ²"`ƒ²z#²*×®.#®.¸ALƒªÎ²
Ã²v ƒ².s²zG¶Vc²ž ƒ²V+²*×®.#®.¸ˆèˆˆ¤¤¥É•ÑÕÉ¸™…±Í”ì(€‰ÕÑÑ½¸¹‘¥Í…‰±•õÑÉÕ”ì(€É•µ•µ‰•ÉAÉ•5…¹…•‘	¥¹…Éä ¤ì(€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹¶b²z°ƒªÊ3²zƒ®æ3®Npƒ®Â<ƒ¶bã¶f`M¥µƒ¶fW®ÎÐƒªÊ÷®†pƒ¶fW²vàƒ²’GŠ˜ˆì(€€ ‰Í¥µŒµÑ•¡¹¥…°µÁ…¹•°ˆ¤¹½Á•¸õ™…±Í”ì(€€ ‰Í¥µŒµ…ÕÑ¼µÁÉ•Á…É”µ™…ÑÌˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€½¹ÍÐ…Ñ¥Ù¥Ñäõ‰•¥¹M¥µAÉ•Á…É•Ñ¥Ù¥Ñä ¤ì(€ÑÉåì(€€€±•ÐÉ•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½ÁÉ•Á…É”µ…ÕÑ¼ˆ°(€€€€€íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éí…±±½Ý}±½…±}‰Õ¥±éÑÉÕ•ô±ÁÉ½É•ÍÍ%é…Ñ¥Ù¥Ñä¹ÁÉ½É•ÍÍ%‘ô¤ì(€€€±•Ð…ÁÁÉ½Ù•‘1¥Ù•UÁ‘…Ñ•M¡„õ¹Õ±°ì(€€€€¼¼	¥¹…ÁÁÉ½Ù…°Ñ¼Ñ¡”•á…ÐÍ½ÕÉ”°¹•Ù•ÈÑ¼„™±½…Ñ¥¹œ‰É…¹ ¸(€€€€¼¼Í•½¹½™™•È€¡‰É…¹ µ½Ù•¤¥Ì‘¥ÍÁ±…å•Ý¥Ñ¡½ÕÐ…ÕÑ¼…ÁÁÉ½Ù…°¸(€€€¥˜¡É•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰1%Y}UAQ}M=UI}AAI=Y1}IEU%Iˆ¥ì(€€€€€½¹ÍÐÍ½ÕÉ”õÉ•ÍÕ±Ð¹Í½ÕÉ•}½¹±å}…¹‘¥‘…Ñ•ññíôì(€€€€€¥˜¡ÑåÁ•½˜Í½ÕÉ”¹É•Ù¥Í¥½¹}™Õ±°ôôô‰ÍÑÉ¥¹œˆ˜˜½ym„µ˜À´åuìÐÁô¼¹Ñ•ÍÐ¡Í½ÕÉ”¹É•Ù¥Í¥½¹}™Õ±°¤¥ì(€€€€€€€…Ñ¥Ù¥Ñä¹½¹Í•¹Ð ¤ì(€€€€€€€¥˜¡Ý¥¹‘½Ü¹½¹™¥É´ ‹¶b²z°-H1¥Ù”€ˆ­É•ÍÕ±Ð¹…µ•}‰Õ¥±¬‹²^@ƒ®ž{®*PƒªÎ×².tM¥µƒªÊ3²zƒ®6Ã²vÓ¶ÀƒªÂÇ².€ƒ®â3®zs²æcªÂ ƒ²z#²*×®.#®.¸ƒ²V²žƒªâÃ®Îàƒ®â3®zs²æc²^@ƒ®ÎG¶V§®Bc²ž ƒ²V+²Vc²vƒ²"`ƒ²z#²ró®¦ÀƒªÎ×².tƒ²V#²‚Tƒ®ÂÃ¶>³¶2C²vÐƒ²V®.g®.#®.¹q¹q¸ˆ­Í½ÕÉ”¹Í½ÕÉ•}‰É…¹ ¬‰q¸ˆ­Í½ÕÉ”¹É•Ù¥Í¥½¹}™Õ±°¬‰q¹q»²vÐƒ²‚W¶fW¶Vpƒ²î“®Â/²ró®†pƒ®†s²î°ƒ²îÓ¶23²vó¶VcªÎ€ƒ².“²‚pƒ².“¶Z'¶23²vðƒªÊ²štƒ¶nƒ²^ÃªÊÃ¶Vƒªæ3²jPüˆ¤¥ì(€€€€€€€€€…ÁÁÉ½Ù•‘1¥Ù•UÁ‘…Ñ•M¡„õÍ½ÕÉ”¹É•Ù¥Í¥½¹}™Õ±°ì(€€€€€€€€€…Ñ¥Ù¥Ñä¹É•ÍÕµ” ¤ì(€€€€€€€€€É•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½ÁÉ•Á…É”µ…ÕÑ¼ˆ°(€€€€€€€€€€€íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éí…±±½Ý}±½…±}‰Õ¥±éÑÉÕ”±…ÁÁÉ½Ù•‘}±¥Ù•}ÕÁ‘…Ñ•}Í¡„é…ÁÁÉ½Ù•‘1¥Ù•UÁ‘…Ñ•M¡…ô±ÁÉ½É•ÍÍ%é…Ñ¥Ù¥Ñä¹ÁÉ½É•ÍÍ%‘ô¤ì(€€€€€€€ô(€€€€€ô(€€€ô(€€€¥˜¡É•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰1=1}	U%1}Q==1M}IEU%Iˆ¥ì(€€€€€…Ñ¥Ù¥Ñä¹½¹Í•¹Ð ¤ì(€€€€€¥˜¡Ý¥¹‘½Ü¹½¹™¥É´ ‹¶bã¶f`ƒ².“¶Z'¶23²vó²vÐƒ²^²ZÐƒ²vÐA²^C²pƒªÎ×².tM¥µƒ²3²*“®–ðƒ®æ3®Ns¶VÓ²Vðƒ¶V§®.#®.¸ƒ¶V²jS¶VpƒªÊ÷²jÀ5¥É½Í½™Ð¬¬	Õ¥±Q½½±Ï
Ý]¥¹‘½ÝÌM/
Ý5…­—
Ý9¥¹©‡
Ý¥Ó²vƒ²“²æc¶V§®.#®.¸ƒ²"`²v`ƒ®RS²*“¶°ƒªÎ×ªÂƒ®Â<ƒªÒ®š³²z@ƒ²*ç²vã²vÐƒ¶V²jS¶V€ƒ²"`ƒ²z#²*×®.#®.¸5¥É½Í½™Ð½¥Ðƒ²“²æ`ƒ®Â<ƒ¶2£¶
“²ž ƒ®vó²vÓ²ƒ²*“
ß²3²*ƒ²V÷ªÒ²^@ƒ®>g²vc¶VcªÎ€ƒªÎ²7¶Vƒªæ3²jPüˆ¤¥ì(€€€€€€€…Ñ¥Ù¥Ñä¹É•ÍÕµ” ¤ì(€€€€€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹¶V²jS¶Vpƒ®æ3®Npƒ®>ªÖ°ƒ²“²æ`ƒ®Â<ƒ®†s²î°ƒ²îÓ¶23²vðƒ²’GŠ˜ˆì(€€€€€€€É•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½ÁÉ•Á…É”µ…ÕÑ¼ˆ°(€€€€€€€€€íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éí…±±½Ý}±½…±}‰Õ¥±éÑÉÕ”±…±±½Ý}Ñ½½±}¥¹ÍÑ…±°éÑÉÕ”°¸¸¸¡…ÁÁÉ½Ù•‘1¥Ù•UÁ‘…Ñ•M¡„ýí…ÁÁÉ½Ù•‘}±¥Ù•}ÕÁ‘…Ñ•}Í¡„é…ÁÁÉ½Ù•‘1¥Ù•UÁ‘…Ñ•M¡…ôéíô¥ô±ÁÉ½É•ÍÍ%é…Ñ¥Ù¥Ñä¹ÁÉ½É•ÍÍ%‘ô¤ì(€€€€€ô(€€€ô(€€€½¹ÍÐÉ•…‘äõÉ•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰1Ie}=5AQ%	1}MY}=99Q%=8ˆýÉ•ÍÕ±Ð¹½¹¹•Ñ¥½¸ü¹Ù•É¥™¥•‘}¹½ÜôôõÑÉÕ”è(€€€€€l‰1Ie}=5AQ%	1}59ˆ°‰=%%1}	%9Ie}%9MQ11ˆ°‰AU	1%}M1}	U%1Q}	%9Ie}%9MQ11ˆ°‰1=1}M=UI}	U%1Q}%9MQ11‰t¹¥¹±Õ‘•Ì¡É•ÍÕ±Ð¹ÍÑ…ÑÕÌ¤˜™É•ÍÕ±Ð¹½¹¹•Ñ¥½¹}ÁÉ•™•É•¹•}Í…Ù•ôôõÑÉÕ”ì(€€€½¹ÍÐ½±õÉ•ÍÕ±Ð¹ÁÉ•Ù¥½ÕÍ}Í¥µ}…µ•}‰Õ¥±‘ññÍ•±•Ñ•‘=‰Í•ÉÙ•‘M¥µ	Õ¥± ¤ì(€€€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í¥µŒµ…ÕÑ¼µÁÉ•Á…É”µ™…ÑÌˆ±É•…‘äü‰½¬ˆè‰Á•¹‘¥¹œˆ°(€€€€€É•…‘äü‹¶b²z°ƒªÊ3²zªÎðƒ¶bã¶fc®Bc®*PM¥µƒ²
³²j¤ƒ²’Dˆè‰M¥µƒ¶fW®ÎÐƒ²¶pˆ±l(€€€€€€€í±…‰•°è‹¶b²z°-H1¥Ù”ˆ±Ù…±Õ”éÉ•ÍÕ±Ð¹…µ•}‰Õ¥±‘ñð‹¶fW²vàƒ®Ú#ªÂ ‰ô°(€€€€€€€í±…‰•°è‰M¥µƒªÊ3²zƒ®æ3®Npˆ±Ù…±Õ”éÉ•…‘äýÉ•ÍÕ±Ð¹…µ•}‰Õ¥±é½±‘ñð‹¶fW²vàƒ²‚‰ô°(€€€€€€€í±…‰•°è‹®ÂÃ¶>°ƒ²Ús²Ê`ˆ±Ù…±Õ”éÉ•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰1=1}M=UI}	U%1Q}%9MQ11ˆü¡É•ÍÕ±Ð¹Í½ÕÉ•}½¹±å}…¹‘¥‘…Ñ”ü¹Í½ÕÉ•}½É¥¥¸ôôô‰=%%1}1%Y}UAQ}U95I}A=MM%	1ˆü‹²vÐA²^C²pƒªÎ×².t1¥Ù”ƒªÂÇ².€ƒ®â3®zs²æ`ƒ®æ3®Npˆè‹²vÐA²^C²pƒªÎ×².tƒ²3²*ƒ®æ3®Npˆ¤éÉ•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰AU	1%}M1}	U%1Q}	%9Ie}%9MQ11ˆü‹ªÎ×².tƒ²3²*ƒªâÃ®Â`ƒ²zC²ÊÐƒ®æ3®NpˆéÉ•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰=%%1}	%9Ie}%9MQ11ˆü‹ªÎ×².tƒ®ÂÃ¶>³®ÎàˆéÉ•…‘äü‹ªâÃ²†Ðƒ²“²æc®Îàˆè‹¶bã¶f`ƒ².“¶Z'¶23²vðƒ®¾ã¶fW®ÎÐ‰ô(€€€€€t±É•…‘äü‹²^ÃªÊÀƒ¶fW²vã
ß²‚²z”ƒ²f®Ž0ˆè‹ªâÃ²†Ðƒ²“²æ`ƒ®Â<ƒªÎ²
ÀƒªâÃ®†tƒ®ÎÓ²†Ðˆ¤ì(€€€¥˜¡É•…‘ä¥‰ÕÑÑ½¸¹Ñ•áÑ½¹Ñ•¹Ðô‹²^®6Ã²vÓ¶*àƒ¶fW²vàˆì(€€€¥˜¡É•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰1Ie}=5AQ%	1}MY}=99Q%=8ˆ˜™É•ÍÕ±Ð¹½¹¹•Ñ¥½¸ü¹Ù•É¥™¥•‘}¹½Ü˜™É•ÍÕ±Ð¹½¹¹•Ñ¥½¸¹Í…Ù•¥ì(€€€€€½¹ÍÐÍ…Ù•õÉ•ÍÕ±Ð¹½¹¹•Ñ¥½¸¹Í…Ù•ì(€€€€€€ ‰‰¥¹…Éäˆ¤¹Ù…±Õ”õÍ…Ù•¹‰¥¹…Éäì ‰É•Ù¥Í¥½¸ˆ¤¹Ù…±Õ”õÍ…Ù•¹É•Ù¥Í¥½¸ì(€€€€€€ ‰ÍÑ…Ñ¥}…¡”ˆ¤¹Ù…±Õ”õÍ…Ù•¹ÍÑ…Ñ¥}…¡•ñðˆˆì(€€€€€‘¥ÍÁ±…åM¥µ½¹¹•Ñ¥½¹I••¥ÁÐ¡É•ÍÕ±Ð¹½¹¹•Ñ¥½¸±™…±Í”¤ì(€€€€€É•µ•µ‰•ÉM•±•Ñ•‘M¥µ	Õ¥±¡É•ÍÕ±Ð¹…µ•}‰Õ¥±¤íÉ•µ•µ‰•ÉÕ¥‘•M¥µ½¹¹•Ñ¥½¸ ¤ì(€€€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹ªâÃ²†ÐM¥µƒ²^ÃªÊÀƒ²f®Ž0ƒ
Üƒ¶b²z°-H1¥Ù”€ˆ­É•ÍÕ±Ð¹…µ•}‰Õ¥±¬ˆƒ²vó²æ`ƒ
Üƒ®.“²jÓ®†s®Npƒ²^²v0ˆì(€€€€€Í•Ñ9½Ñ¥” ‹ªâÃ²†Ðƒ¶bã¶f`M¥µƒ²^ÃªÊÃ
ß²‚²z”ƒ²f®Ž0ƒ
Üƒ².s²š0ƒ¶fcªÊôƒ¶fW²vã²ró®†pƒ²ž¶Z'¶Vc²ã²jP¸ˆ¤ì(€€€õ•±Í”¥˜¡l‰1Ie}=5AQ%	1}59ˆ°‰=%%1}	%9Ie}%9MQ11ˆ°(€€€€€€€€‰AU	1%}M1}	U%1Q}	%9Ie}%9MQ11ˆ°‰1=1}M=UI}	U%1Q}%9MQ11‰t¹¥¹±Õ‘•Ì¡É•ÍÕ±Ð¹ÍÑ…ÑÕÌ¤˜˜(€€€€€€É•ÍÕ±Ð¹…Ñ¥Ù•}‰¥¹…Éä˜™É•ÍÕ±Ð¹¥¹ÍÑ…±±•¥ì(€€€€€€¼¼-••ÀÑ¡”•á¥ÍÑ¥¹œ±½…°ÍÑ…ÑÕÌÉ•™É•Í ™½ÈÕÁ‘…Ñ•È½¹ÑÉ½±Ì¸(€€€€€€¼¼M•±•Ñ¥½¸¥ÑÍ•±˜¥Ì…±É•…‘ä•ÍÑ…‰±¥Í¡•‰äÑ¡”ÍÕ•ÍÍ™Õ°É•ÍÁ½¹Í”¸(€€€€€ÑÉåí‘¥ÍÁ±…åM¥µUÁ‘…Ñ•È¡…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½ÍÑ…ÑÕÌˆ¤¤íõ…Ñ ¡•ÉÈ¥ì(€€€€€€€€ ‰Í¥µŒµÕÁ‘…Ñ”µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÒ®š°ƒ²¶pƒ²ÚSªÂ ƒ²†Ã¶j0ƒ².“¶2 ƒ
Üƒ²“²æ`ƒ²vG®.×²v ƒ²‚W²€ ˆ­•ÉÈ¹µ•ÍÍ…”¬ˆ¤ˆì(€€€€€ô(€€€€€…ÁÁ±å5…¹…•‘M¥µŒ¡É•ÍÕ±Ð¤ì(€€€€€Í¥µ=™™•Èõ¹Õ±°ì ‰Í¥µŒµ¥¹ÍÑ…±°µ‰Ñ¸ˆ¤¹‘¥Í…‰±•õÑÉÕ”ì(€€€€€½¹ÍÐÍ•±•Ñ•õÉ•ÍÕ±Ð¹¥¹ÍÑ…±±•ì(€€€€€½¹ÍÐ±…‰•°õÉ•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰1=1}M=UI}	U%1Q}%9MQ11ˆü‹®†s²î³²^C²pƒ®æ3®Ns¶VpM¥µˆéÉ•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰=%%1}	%9Ie}%9MQ11ˆü‹ªÎ×².tM¥µˆè(€€€€€€€É•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰AU	1%}M1}	U%1Q}	%9Ie}%9MQ11ˆü‹ªÊ²šw®BpƒªÎ×ªÂpƒ²zC²ÊÐƒ®æ3®NpM¥µˆè(€€€€€€€€‹ªâÃ²†Ðƒ¶bã¶f`M¥µˆì(€€€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðõ±…‰•°¬ˆƒ²‚²j¤ƒ
ÜƒªÊ3²zƒ®æ3®Np€ˆ­É•ÍÕ±Ð¹…µ•}‰Õ¥±¬(€€€€€€€€ˆƒ
ÜÉ•Ù¥Í¥½¸€ˆ­Í•±•Ñ•¹É•Ù¥Í¥½¹}Í¡½ÉÐ¬(€€€€€€€€¡É•ÍÕ±Ð¹½¹¹•Ñ¥½¹}ÁÉ•™•É•¹•}Í…Ù•ôôõ™…±Í”ü(€€€€€€€€€€ˆƒ
Üƒ²^ÃªÊÀƒ²ƒ¶tƒ²‚²z”ƒ².“¶2 ¸ƒ²z³².“¶Z$ƒ²‚ƒ¶fW²vàƒ¶V²jPˆèˆƒ
Üƒ®.“²v0ƒ².“¶Z'²^C®>ƒªÒ®š°ƒ²“²æc®Îã²vƒ²
³²j§¶V§®.#®.¸ˆ¤ì(€€€€€Í•Ñ9½Ñ¥”¡É•ÍÕ±Ð¹½¹¹•Ñ¥½¹}ÁÉ•™•É•¹•}Í…Ù•ôôõ™…±Í”ü(€€€€€€€€‰M¥µƒ²“²æ`ƒ²ÇªÎÔƒ
Üƒ²^ÃªÊÀƒ²ƒ¶tƒ²‚²z”ƒ².“¶2 ˆè‰M¥µƒ¶fW®ÎÓ
ß²“²æ`ƒ®Â<ƒ²^ÃªÊÀƒ²ÇªÎÔƒ
ÜƒªâÃ²†Ðƒ²
³²j§²z@ƒ¶23²vó
ß²ã²c²v ƒ²rƒ²ž®B§®.#®.¸ˆ¤ì(€€€õ•±Í•ì(€€€€€½¹ÍÐÁÉ½‰±•´õÍ¥µAÉ½Ù¥Í¥½¹…¥±ÕÉ•5•ÍÍ…”¡É•ÍÕ±Ð¤ì(€€€€€‰ÕÑÑ½¸¹Ñ•áÑ½¹Ñ•¹Ðô‰M¥µƒ²zC®>dƒ¶fW®ÎÓ
ß²“²æ`ˆì(€€€€€ÍÑ…Ñ”¹Í¥µ½¹¹•Ñ¥½¹=‰Í•ÉÙ…Ñ¥½¸õ¹Õ±°ì(€€€€€½¹ÍÐ½µÁ…É¥Í½¸ô½yq¬ üép¹q¬¥ìÍô¼¹Ñ•ÍÐ¡É•ÍÕ±Ð¹…µ•}‰Õ¥±‘ñðˆˆ¤ü(€€€€€€€€‹¶b²z°-H1¥Ù”€ˆ­É•ÍÕ±Ð¹…µ•}‰Õ¥±¬¡½±üˆƒ
ÜƒªâÃ²†ÐM¥µ€ˆ­½±¬¡½±„ôõÉ•ÍÕ±Ð¹…µ•}‰Õ¥±üˆ€£®Ú#²vó²æ`¤ˆèˆ€£²‚²z—®Bpƒ®æ3®Npƒ²vó²æ`¤ˆ¤èˆˆ¤¬ˆƒ
Ü€ˆèˆˆì(€€€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðõ½µÁ…É¥Í½¸­ÁÉ½‰±•´¬(€€€€€€€€¡É•ÍÕ±Ð¹Í…Ù•‘}½¹¹•Ñ¥½¹}É•ÕÍ•}•ÉÉ½ÈüˆƒªâÃ²†Ðƒ²^ÃªÊÀƒ¶fW²vàè€ˆ­É•ÍÕ±Ð¹Í…Ù•‘}½¹¹•Ñ¥½¹}É•ÕÍ•}•ÉÉ½È¬ˆ¸ˆèˆˆ¤¬(€€€€€€€€ˆƒªâÃ²†ÐM¥µƒªÊ÷®†s®–ðƒ®ÎªÊ÷¶Vc²ž ƒ²V+²Vc²ró®¦ÀƒªÎ²
ÀƒªâÃ®†w²v ƒ²rƒ²ž®B§®.#®.¸ˆì(€€€ô(€€€É•ÑÕÉ¸É•…‘ä˜™Õ¥‘•M¥µ½¹¹•Ñ¥½¹½¹™¥Éµ• ¤˜™Í•±•Ñ•‘=‰Í•ÉÙ•‘M¥µ	Õ¥± ¤ôôõÉ•ÍÕ±Ð¹…µ•}‰Õ¥±ì(€õ…Ñ ¡•ÉÈ¥ì(€€€‰ÕÑÑ½¸¹Ñ•áÑ½¹Ñ•¹Ðô‰M¥µƒ²zC®>dƒ¶fW®ÎÓ
ß²“²æ`ˆì(€€€ÍÑ…Ñ”¹Í¥µ½¹¹•Ñ¥½¹=‰Í•ÉÙ…Ñ¥½¸õ¹Õ±°ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹ÐõÍ¥µ1½…±	Õ¥±‘…¥±ÕÉ•5•ÍÍ…”¡•ÉÈ¥ñð ‰M¥µƒ²zC®>dƒ¶fW®ÎÐƒ².“¶2 € ˆ­•ÉÈ¹µ•ÍÍ…”¬(€€€€€€ˆ¤ƒ
ÜƒªâÃ²†Ðƒ²“²æc
ß²ã²`ƒ²rƒ²ž ¸ƒ²s®Ê
ÜÝèƒ¶VÓ²‚pƒªâÃ®*”ƒ®bC®*PƒªÎ×ªÂpƒ®ÂÃ¶>°ƒ²¶s®–ðƒ¶fW²vã¶VÐƒ²Žó²ã²jP¸ˆ¤ì(€€€Ñ¡É½Ü•ÉÈì(€õ™¥¹…±±åì(€€€…Ñ¥Ù¥Ñä ¤í‰ÕÑÑ½¸¹‘¥Í…‰±•õ™…±Í”ì(€ô)ô(¼¼1…ˆÄäÈIY%\èÍÑ…ÉÑÕÀ‘¥ÍÁ±…äÕÍ•Ì•á¥ÍÑ¥¹œ±½…°½‰Í•ÉÙ…Ñ¥½¹Ì½¹±ä¸)±•Ð±…ˆÄäÉMÑ…ÉÑÕÁ¡•­•õ™…±Í”±±…ˆÄäÉM•ÑÕÁÑ¥Ù”õ™…±Í”ì)™Õ¹Ñ¥½¸±…ˆÄäÉ…¹AÉ•Á…É•±° ¥ì(€½¹ÍÐ‰±½­•õÍÑ…Ñ”¹‰ÕÍåññÍÑ…Ñ”¹ÉÕ¹¹¥¹ññÁÉ½É•ÍÍ]½É­ÍÁ…”ÄØÀü¹…Ñ¥Ù•ññ‘•Í¥¹‘‘½¹½¹Ñ•áÐ ¤ü¹…Ñ¥Ù•ññÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%‘ññÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¹ññÍÑ…Ñ”¹•¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”ü¹É•ÍÑ…ÉÑ}É•ÅÕ¥É•ì(€É•ÑÕÉ¸	½½±•…¸¡ÕÉÉ•¹ÑY¥•Üôôô‰Í•ÑÑ¥¹Ìˆ˜™±…ˆÄäÉMÑ…ÉÑÕÁ¡•­•˜™ÍÑ…Ñ”¹Ñ½­•¸˜˜…‰±½­•˜˜…±…ˆÄäÉM•ÑÕÁÑ¥Ù”¤ì)ô)™Õ¹Ñ¥½¸±…ˆÄäÉMå¹¹Ù¥É½¹µ•¹Ð ¥ì(€½¹ÍÐÕ¥‘”ô ‰ÕÍ•ÈµÕ¥‘”µ…Ñ¥½¸ˆ¤í¥˜¡Õ¥‘”ü¹‘…Ñ…Í•Ð¹¹•áÐôôô‰ÁÉ•Á…É”µ…±°ˆ¥Õ¥‘”¹‘¥Í…‰±•ô…±…ˆÄäÉ…¹AÉ•Á…É•±° ¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸±…ˆÄäÉAÉ•Á…É•±° ¥ì(€¥˜ …±…ˆÄäÉ…¹AÉ•Á…É•±° ¤¥É•ÑÕÉ¸ì(€±…ˆÄäÉM•ÑÕÁÑ¥Ù”õÑÉÕ”ì(€ÑÉåì(€€€…Ý…¥ÐÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì((€€€€€¥˜ ……Ý…¥Ð…ÕÑ½AÉ•Á…É•M¥µŒ¡í½µ‰¥¹•éÑÉÕ•ô¤¥É•ÑÕÉ¸ì((€€€€€±•ÐÉ•Á½ÉÐõ¹Õ±°ì(€€€€€…Ý…¥ÐÁÉ•Á…É•M•…Í½¹É½µM•ÑÑ¥¹Ì¡Ù…±Õ”ôùíÉ•Á½ÉÐõÙ…±Õ”íô¤ì(€€€€€½¹ÍÐÍ½Á”õÉ•Á½ÉÐü¹Ý•‰}•¹Ù¥É½¹µ•¹Ñ}Í½Á”ì(€€€€€¥˜¡Í½Á”ü¹•¹Ù¥É½¹µ•¹Ñ}É•…‘äôôõÑÉÕ”˜™Í½Á”ü¹•¹Ù¥É½¹µ•¹Ñ}¥¹ÍÑ…±±•ôôõÑÉÕ”˜™Í½Á”¹…µ•}‰Õ¥±ôôõÍ•±•Ñ•‘=‰Í•ÉÙ•‘M¥µ	Õ¥± ¤¤(€€€€€€€Í•Ñ9½Ñ¥” ‹².s²š0ƒ¶fcªÊôƒ¶fW²vàƒ²f®Ž0ƒ
ÜƒªÂs®ÎƒªÎ²
Àƒ²†ÃªÆÓ²v ƒ².“¶Z$ƒ²‚²^@ƒ¶fW²vã¶V§®.#®.¸ˆ¤ì(€€€ô±¹Õ±°±íÁÉ½Á……Ñ”éÑÉÕ•ô¤ì(€õ…Ñ ¡”¥íÍ•Ñ9½Ñ¥” ‹¶fcªÊôƒ²’®æƒ².“¶2 ƒ
Üƒ®.£ªÎ®Îƒ²ž®.£²vƒ¶fW²vã¶Vc²ã²jP¸ˆ±ÑÉÕ”¤íô(€™¥¹…±±åí±…ˆÄäÉM•ÑÕÁÑ¥Ù”õ™…±Í”í±…ˆÄäÉMå¹¹Ù¥É½¹µ•¹Ð ¤íÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤íô)ô)…Íå¹Œ™Õ¹Ñ¥½¸¡•­M¥µUÁ‘…Ñ•È ¤ì(€½¹ÍÐ‰ÕÑÑ½¸ô ‰Í¥µŒµ¡•¬µ‰Ñ¸ˆ¤ì(€½¹ÍÐ±¥¹”ô ‰Í¥µŒµÕÁ‘…Ñ”µ…¹‘¥‘…Ñ”ˆ¤ì(€Í¥µ=™™•Èõ¹Õ±°ì(€€ ‰Í¥µŒµ¥¹ÍÑ…±°µ‰Ñ¸ˆ¤¹‘¥Í…‰±•õÑÉÕ”ì(€€¼¼UÁÍÑÉ•…´¹¥¡Ñ±ä…¹™…±±‰…¬µ•Ñ…‘…Ñ„…¸Ñ…­”Ñ¥µ”¸M¡½Ü™••‘‰…¬(€€¼¼¹•áÐÑ¼Ñ¡”½¹ÑÉ½°€©‰•™½É”¨…Ý…¥Ñ¥¹œ!QQ@°¹½Ð½¹±ä¥¸Ñ¡”Á…”¹½Ñ¥”¸(€‰ÕÑÑ½¸¹‘¥Í…‰±•õÑÉÕ”ì(€‰ÕÑÑ½¸¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÎ×².tƒ²^®6Ã²vÓ¶*àƒ²†Ã¶j0ƒ²’GŠ˜ˆì(€±¥¹”¹Ñ•áÑ½¹Ñ•¹Ðô‰M¥µƒªÎ×².tƒ®ÂÃ¶>°ƒ®ª§®†tƒ¶fW²vàƒ²’G²z®.#®.¸ƒ²s®Êƒ²^ÃªÊÀƒ²¶s²^@ƒ®RÃ®vðƒ².sªÂ²vÐƒªÆã®šÐƒ²"`ƒ²z#²*×®.#®.¸ˆì(€ÑÉäì(€€€½¹ÍÐÉ•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½¡•¬µ½µÁ…Ñ¥‰±”ˆ°(€€€€€íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éíõô¤ì(€€€½¹ÍÐµ…Ñ õÉ•ÍÕ±Ð¹É•Ñ…¥±}½µÁ…Ñ¥‰¥±¥Ñåññíôì(€€€Í¥µ=™™•ÈõÉ•ÍÕ±Ð¹…¹‘¥‘…Ñ”ü¹™¥±•¹…µ•ññ¹Õ±°ì(€€€½¹ÍÐ±¥Ù”õµ…Ñ ¹­É}…µ•}‰Õ¥±‘ñð‹¶fW²vàƒ®Ú#ªÂ ˆì(€€€½¹ÍÐ¥¹ÍÑ…±±•õµ…Ñ ¹Í…Ù•‘}Í¥µ}½‰Í•ÉÙ•‘}‰Õ¥±ì(€€€½¹ÍÐ½‰Í•ÉÙ•õ¥¹ÍÑ…±±•ü(€€€€€€ˆƒ
Üƒ²vÓ²‚ƒ²‚²z”M¥µƒªÒ²â„ƒ®æ3®Np€ˆ­¥¹ÍÑ…±±•¬(€€€€€€¡µ…Ñ ¹Í…Ù•‘}Í¥µ}µ…Ñ¡•Í}­É}‰Õ¥±ôôõ™…±Í”üˆ€£®Ú#²vó²æ`¤ˆè(€€€€€€µ…Ñ ¹Í…Ù•‘}Í¥µ}µ…Ñ¡•Í}­É}‰Õ¥±ôôõÑÉÕ”üˆ€£²vó²æ`¤ˆèˆ€£®æªÖ@ƒ®Ú#ªÂ ¤ˆ¤¬(€€€€€€ˆƒ
Üƒ¶b²z°ƒ²z³ªÊ²šw²v ƒ®Î®>ˆèˆˆì(€¥˜¡Í¥µ=™™•È€˜˜µ…Ñ ¹ÍÑ…ÑÕÌôôô‰M=UI}	U%1}5Q!}	%9Ie}U9YI%%ˆ¤ì(€€€±¥¹”¹É•Á±…•¡¥±‘É•¸¡‘½Õµ•¹Ð¹É•…Ñ•Q•áÑ9½‘” (€€€€€€‰-H1¥Ù”€ˆ­±¥Ù”¬ˆƒ
ÜM¥µƒ¶n®ÎÐƒ²nC®Îàƒ®6Ã²vÓ¶À€ˆ¬(€€€€€µ…Ñ ¹Í¥µ}•¹•É…Ñ•‘}‰Õ¥±¬ˆ€ Ï²Šƒ¶^“®6Pƒ²vó²æ`¤ƒ
ÜÉ•Ù¥Í¥½¸€ˆ¬(€€€€€É•ÍÕ±Ð¹…¹‘¥‘…Ñ”¹É•Ù¥Í¥½¹}Í¡½ÉÐ¬ˆƒ
Üƒ².“²‚pƒ².“¶Z'¶23²vðƒ®
Ó²z”ƒ®æ3®Npƒ®Â<ƒ²
³²j¤ƒªÂ®*”ƒ²^³®Ú®*Pƒ²“²æ`ƒ¶nƒªÊ²štƒ¶V²jPˆ¬(€€€€€½‰Í•ÉÙ•¬¡É•ÍÕ±Ð¹…É¡¥Ù•}•áÑÉ…Ñ½É}…Ù…¥±…‰±”üˆˆèˆƒ
Üƒ²“²æc²^C®*P€Ýèƒ¶VÓ²‚pƒªâÃ®*”ƒ¶V²jPˆ¤¬ˆ¸€ˆ¤¤ì(€€€¥˜ ½y¡ÑÑÁÌép½p½‘½Ý¹±½…‘Íp¹Í¥µÕ±…Ñ¥½¹É…™Ñp¹½Ép½¹¥¡Ñ±åp½Í¥µŒµm„µèÀ´ä¹pµt¬µÝ¥¸ØÐ üèµm„µ˜À´åuìÜ°ÄÉô¤ýp¸Ýè½¤¹Ñ•ÍÐ¡É•ÍÕ±Ð¹µ…Ñ¡¥¹}‘½Ý¹±½…‘}ÕÉ±ñðˆˆ¤¥ì(€€€€€½¹ÍÐ±¥¹¬õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰„ˆ¤ì(€€€€€±¥¹¬¹¡É•˜õÉ•ÍÕ±Ð¹µ…Ñ¡¥¹}‘½Ý¹±½…‘}ÕÉ°ì(€€€€€±¥¹¬¹Ñ…É•Ðô‰}‰±…¹¬ˆí±¥¹¬¹É•°ô‰¹½½Á•¹•È¹½É•™•ÉÉ•Èˆì(€€€€€±¥¹¬¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÂg²v ƒ²3²*ƒ®æ3®Npƒ¶n®ÎÐ€¸Ýèƒ®.“²jÓ®†s®Npˆì(€€€€€±¥¹”¹…ÁÁ•¹‘¡¥±¡±¥¹¬¤ì(€€€ô(€õ•±Í•ì(€€€½¹ÍÐÉ•…Í½¹Ìõì(€€€€€=%%1}9%!Q1e}Q1M}IQ%%Q}%9Y1%è‹ªÎ×².t¹¥¡Ñ±äƒ®.“²jÓ®†s®Npƒ²s®Ê²v`!QQALƒ²vã²šw²s®–ðƒªÊ²šw¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ°(€€€€€=%%1}9%!Q1e}=99Q%=9}Q%5=UPè‹ªÎ×².t¹¥¡Ñ±äƒ®.“²jÓ®†s®Npƒ²s®Êƒ²^ÃªÊÀƒ².sªÂ²vÐƒ²Ò#ªÎó®BC²*×®.#®.¸ˆ°(€€€€€=%%1}9%!Q1e}=99Q%=9}U9Y%1	1è‹ªÎ×².t¹¥¡Ñ±äƒ®.“²jÓ®†s®Npƒ²s®Ê²^@ƒ²^ÃªÊÃ¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ°(€€€€€9=}=%%1}]%8ØÑ}9%!Q1e}=U9è‹ªÎ×².t¹¥¡Ñ±äƒ®ª§®†w²^C²p]¥¹‘½ÝÌàØÐƒ¶2£¶
“²ž®–ðƒ²Âû²ž ƒ®ªï¶Z#²*×®.#®.¸ˆ(€€€ôì(€€€½¹ÍÐ‰Õ¥±‘I•…Í½¸õµ…Ñ ¹ÍÑ…ÑÕÌôôô‰M%5}M=UI}	U%1}5%M5Q ˆü(€€€€€€‹ªÎ×².tƒ¶n®ÎÐ€ˆ¬¡µ…Ñ ¹½™™¥¥…±}…¹‘¥‘…Ñ•Í}¡•­•‘ñðÀ¤¬‹ªÂs®–ðƒªÊ²
³¶Z#²ró®
`-H1¥Ù”€ˆ­±¥Ù”¬(€€€€€€‹²f ƒ²3²*ƒ®æ3®NsªÂ ƒ²vó²æc¶Vc²ž ƒ²V+²Vc²*×®.#®.¸ƒ²zC®>dƒ²“²æc®*Pƒ²Â£®.£¶Z#²*×®.#®.¸€ˆè(€€€€€µ…Ñ ¹ÍÑ…ÑÕÌôôô‰M%5}M=UI}	U%1}U9YI%%ˆü(€€€€€€‹ªÎ×².tƒ®ÂÃ¶>°ƒ¶n®ÎÐƒ²vó®Ú²v`ƒ²nC®Îàƒ®6Ã²vÓ¶Àƒ®æ3®Ns®–ðƒªÊ²šw¶V€ƒ²"`ƒ²^²ZÐƒ²zC®>dƒ²“²æc®–ðƒ²Â£®.£¶Z#²*×®.#®.¸€ˆè(€€€€€µ…Ñ ¹ÍÑ…ÑÕÌôôô‰1%Y}	U%1}U9-9=]8ˆü(€€€€€€‹¶b²z°-H1¥Ù”ƒªÊ3²zƒ®æ3®Ns®–ðƒªÎ×²vàƒ²nC®Îã²^C²pƒ¶fW²vã¶V€ƒ²"`ƒ²^²ZÐƒ²vó²æ`ƒ®.“²jÓ®†s®Ns®–ðƒ¶2C²‚W¶Vc²ž ƒ²V+²*×®.#®.¸€ˆè(€€€€€µ…Ñ ¹ÍÑ…ÑÕÌôôô‰5Q!%9}M=UI}IEU%IM}	U%1ˆü(€€€€€€‰-H1¥Ù”€ˆ­±¥Ù”¬‹²^@ƒ®ž{®*PƒªÎ×².tM¥µƒ²3²*“®*Pƒ®ÂsªÊ³¶Z#²ró®
`°ƒ¶VÓ®.äƒ².“¶Z'¶23²vó²v`ƒ®ÂÃ¶>³®Îã²v ƒ¶fW²vã®Bc²ž ƒ²V+²Vc²*×®.#®.¸ƒŠaM¥µƒ²zC®>dƒ¶fW®ÎÓ
ß²“²æcŠg²^C²pƒ®†s²î°ƒ®æ3®Ns®–ðƒ².s®>¶V€ƒ²"`ƒ²z#²*×®.#®.¸€ˆè(€€€€€€‹¶b²z°-H1¥Ù”€ˆ­±¥Ù”¬‹²^@ƒ®ž{®*P]¥¹‘½ÝÌƒ®ÂÃ¶>³®Îã²v ƒ²V²žƒ¶fW²vã®Bc²ž ƒ²V+²Vc²*×®.#®.¸€ˆì(€€€±¥¹”¹É•Á±…•¡¥±‘É•¸¡‘½Õµ•¹Ð¹É•…Ñ•Q•áÑ9½‘” (€€€€€‰Õ¥±‘I•…Í½¸­½‰Í•ÉÙ•¬ˆƒ
Ü€ˆ¬(€€€€€€¡É•…Í½¹ÍmÉ•ÍÕ±Ð¹½™™¥¥…±}¥¹‘•á}ÁÉ½‰±•µuñð(€€€€€€€¡É•ÍÕ±Ð¹½™™¥¥…±}¥¹‘•á}ÁÉ½‰±•´ü(€€€€€€€€‹ªÎ×².t¹¥¡Ñ±äƒ²†Ã¶j0è€ˆ­É•ÍÕ±Ð¹½™™¥¥…±}¥¹‘•á}ÁÉ½‰±•´¬ˆ¸€ˆèˆˆ¤¤¬(€€€€€€ˆƒ²vã²šw²pƒªÊ²šw²v ƒ²jÃ¶j3¶Vc²ž ƒ²V+²*×®.#®.¸€ˆ¤¤ì(€€€½¹ÍÐÍ½ÕÉ•=¹±äõµ…Ñ ¹Í½ÕÉ•}½¹±å}…¹‘¥‘…Ñ”ì(€€€¥˜¡Í½ÕÉ•=¹±äü¹É•ÅÕ¥É•Í}Í•Á…É…Ñ•}‰Õ¥±˜˜(€€€€€€€½ym„µ˜À´åuìÐÁô¼¹Ñ•ÍÐ¡Í½ÕÉ•=¹±ä¹É•Ù¥Í¥½¹}™Õ±±ñðˆˆ¤¤ì(€€€€€½¹ÍÐÍ½ÕÉ•1¥¹¬õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰„ˆ¤ì(€€€€€Í½ÕÉ•1¥¹¬¹¡É•˜ô‰¡ÑÑÁÌè¼½¥Ñ¡Õˆ¹½´½Í¥µÕ±…Ñ¥½¹É…™Ð½Í¥µŒ½½µµ¥Ð¼ˆ¬(€€€€€€€Í½ÕÉ•=¹±ä¹É•Ù¥Í¥½¹}™Õ±°ì(€€€€€Í½ÕÉ•1¥¹¬¹Ñ…É•Ðô‰}‰±…¹¬ˆíÍ½ÕÉ•1¥¹¬¹É•°ô‰¹½½Á•¹•È¹½É•™•ÉÉ•Èˆì(€€€€€Í½ÕÉ•1¥¹¬¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÎ×².tM¥µƒ²3²*ƒ²î“®Â,ƒ¶fW²và€£².“¶Z'¶23²vðƒ²V®.`¤ˆì(€€€€€±¥¹”¹…ÁÁ•¹‘¡¥±¡Í½ÕÉ•1¥¹¬¤ì(€€€€€±¥¹”¹…ÁÁ•¹‘¡¥±¡‘½Õµ•¹Ð¹É•…Ñ•Q•áÑ9½‘” ˆƒ
Ü€ˆ¤¤ì(€€€ô(€€€½¹ÍÐ…±ÐõÉ•ÍÕ±Ð¹¥Ñ¡Õ‰}…±Ñ•É¹…Ñ¥Ù”ì(€€€¥˜¡…±Ðü¹Í½ÕÉ”ôôô‰=%%1}M%5}%Q!U	}Q%=9Lˆ˜˜(€€€€€€€½y¡ÑÑÁÌép½p½¥Ñ¡Õ‰p¹½µp½Í¥µÕ±…Ñ¥½¹É…™Ñp½Í¥µŒµÁÕ‰±¥Í¡p½…Ñ¥½¹Íp½ÉÕ¹Íp½q¬¼¹Ñ•ÍÐ¡…±Ð¹ÉÕ¹}ÕÉ°¤¥ì(€€€€€½¹ÍÐ±¥¹¬õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰„ˆ¤ì(€€€€€±¥¹¬¹¡É•˜õ…±Ð¹ÉÕ¹}ÕÉ°ì(€€€€€±¥¹¬¹Ñ…É•Ðô‰}‰±…¹¬ˆí±¥¹¬¹É•°ô‰¹½½Á•¹•È¹½É•™•ÉÉ•Èˆì(€€€€€±¥¹¬¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÎ×².t¥Ñ!Õˆ]¥¹‘½ÝÌàØÐƒ®ÂÃ¶>°ƒ².“¶Z$ƒªâÃ®†tˆì(€€€€€±¥¹”¹…ÁÁ•¹‘¡¥±¡±¥¹¬¤ì(€€€€€±¥¹”¹…ÁÁ•¹‘¡¥±¡‘½Õµ•¹Ð¹É•…Ñ•Q•áÑ9½‘” (€€€€€€€€ˆƒ
Üƒ®ÂÃ¶>°ƒªâÃ®†t€ˆ¬ ½x üèÈÁq‘ìÉô¤µq‘ìÉôµq‘ìÉô¼¹Ñ•ÍÐ¡MÑÉ¥¹œ¡…±Ð¹É•…Ñ•‘}…Ññðˆˆ¤¹Í±¥” À°ÄÀ¤¤ü(€€€€€€€€€MÑÉ¥¹œ¡…±Ð¹É•…Ñ•‘}…Ð¤¹Í±¥” À°ÄÀ¤è‹®
ƒ²žpƒ®¾ã¶fW²‚Tˆ¤¬(€€€€€€€€ˆƒ
Ü¥Ñ!Õ‹²^@ƒ®†sªÞã²vã¶Vpƒ®Jƒ¶VÓ®.äƒ².“¶Z'²v`ÉÑ¥™…ÑÏ²^C²p€ˆ­…±Ð¹¹…µ”¬(€€€€€€€€‹²vƒ®.“²jÓ®†s®Ns¶Vc²ã²jP¸ƒ²‚²ÊÐÝ½É­™±½Üƒ².“¶2£²^³®>àØÐ…ÉÑ¥™…Ó®*Pƒ²†Ó²z³¶V€ƒ²"`ƒ²z#²*×®.#®.¸ƒ²Ös².€ƒ²3²*¿¶b²z°-H1¥Ù”ƒ®æ3®Ns²f ƒ²vó²æc¶Vs®.“®*Pƒ®rï²v ƒ²V®.g®.#®.¸i%C²^C²p€¸Ýë®–ðƒªêó®
Ðƒ²V®z`ƒ²"c®>dƒ²“²æc®–ðƒ²
³²j§¶Vc²ã²jP¸ˆ¤¤ì(€€€õ•±Í•ì(€€€€€½¹ÍÐ±¥¹¬õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰„ˆ¤ì(€€€€€±¥¹¬¹¡É•˜ô‰¡ÑÑÁÌè¼½¥Ñ¡Õˆ¹½´½Í¥µÕ±…Ñ¥½¹É…™Ð½Í¥µŒµÁÕ‰±¥Í ½…Ñ¥½¹Ìˆì(€€€€€±¥¹¬¹Ñ…É•Ðô‰}‰±…¹¬ˆí±¥¹¬¹É•°ô‰¹½½Á•¹•È¹½É•™•ÉÉ•Èˆì(€€€€€±¥¹¬¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÎ×².t¥Ñ!Õˆ¹¥¡Ñ±äƒªâÃ®†tƒ²^ÓªâÀˆì(€€€€€±¥¹”¹…ÁÁ•¹‘¡¥±¡±¥¹¬¤ì(€€€€€±¥¹”¹…ÁÁ•¹‘¡¥±¡‘½Õµ•¹Ð¹É•…Ñ•Q•áÑ9½‘” (€€€€€€€€ˆƒ
Ü]¥¹‘½ÝÌàØÐ…ÉÑ¥™…Ó²^C²p€¸Ýë®–ðƒ²Âû²Vƒ²V®zc²^C²pƒ²“²æc¶Vc²ã²jP¸ˆ¤¤ì(€€€ô(€ô(€€€€ ‰Í¥µŒµ¥¹ÍÑ…±°µ‰Ñ¸ˆ¤¹‘¥Í…‰±•ô…Í¥µ=™™•Éñð…É•ÍÕ±Ð¹…É¡¥Ù•}•áÑÉ…Ñ½É}…Ù…¥±…‰±”ì(€õ…Ñ ¡•ÉÈ¥ì(€€€±¥¹”¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÎ×².tƒ²^®6Ã²vÓ¶*àƒ²†Ã¶j0ƒ².“¶2 € ˆ­•ÉÈ¹µ•ÍÍ…”¬(€€€€€€ˆ¤¸ƒ²vã¶Ã®ß
ß®†s²î°ƒ²s®Ê®–ðƒ¶fW²vã¶VcªÆÃ®
`ƒ²V®z`ƒªÎ×².t€¸Ýèƒ²"c®>dƒ²“²æ`ƒªÊ÷®†s®–ðƒ²vÓ²j§¶Vc²ã²jP¸ˆì(€€€Ñ¡É½Ü•ÉÈì(€õ™¥¹…±±åì(€€€‰ÕÑÑ½¸¹‘¥Í…‰±•õ™…±Í”ì(€€€‰ÕÑÑ½¸¹Ñ•áÑ½¹Ñ•¹Ðô‹ªÎ×².tƒ²^®6Ã²vÓ¶*àƒ¶fW²vàˆì(€ô)ô)…Íå¹Œ™Õ¹Ñ¥½¸¥¹ÍÑ…±±M¥µUÁ‘…Ñ•È ¤ì(€¥˜ …Í¥µ=™™•È¥Ñ¡É½ÜÉÉ½È ‹®¢ó²‚ ƒªÎ×².tƒ²^®6Ã²vÓ¶*ã®–ðƒ¶fW²vã¶VÐƒ²Žó²ã²jP¸ˆ¤ì(€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹ªÎ×².tM¥µÕ±…Ñ¥½¹É…™Ð]¥¹‘½ÝÌàØÐƒ¶2£¶
“²ž®–ðƒ®.“²jÓ®†s®Ns¶VcªÎ€ƒ²VÄƒ²‚²j¤ƒ¶>Ó®6S²^@ƒ²“²æc¶Vƒªæ3²jPüƒªâÃ²†Ðƒ².“¶Z$ƒ¶23²vóªÎðƒ²ã²c²v ƒ®ÎªÊ÷¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤¥É•ÑÕÉ¸ì(€É•µ•µ‰•ÉAÉ•5…¹…•‘	¥¹…Éä ¤ì(€½¹ÍÐ…¹‘¥‘…Ñ”õÍ¥µ=™™•Èì(€€ ‰Í¥µŒµ¥¹ÍÑ…±°µ‰Ñ¸ˆ¤¹‘¥Í…‰±•õÑÉÕ”ì(€ÑÉåì(€€€½¹ÍÐÉ•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½¥¹ÍÑ…±°ˆ°(€€€€€€íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éí™¥±•¹…µ”é…¹‘¥‘…Ñ•õô¤ì(€€€Í¥µ=™™•Èõ¹Õ±°ì(€€€‘¥ÍÁ±…åM¥µUÁ‘…Ñ•È¡É•ÍÕ±Ð¤ì(€€€…ÁÁ±å5…¹…•‘M¥µŒ¡É•ÍÕ±Ð¤ì(€€€½¹ÍÐ…±É•…‘åÕÉÉ•¹ÐõÉ•ÍÕ±Ð¹ÍÑ…ÑÕÌôôô‰59}M%5}1Ie}UII9Pˆì(€€€€ ‰Í¥µŒµÕÁ‘…Ñ”µ…¹‘¥‘…Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðõ…±É•…‘åÕÉÉ•¹Ðü(€€€€€€‹²vÓ®¾àƒ²“²æc®Bpƒ®>g²vðƒªÎ×².tM¥µ²z®.#®.¸ƒ®.“²jÓ®†s®Ns
ß²VW²ÚTƒ¶VÓ²‚s®–ðƒ®Âc®Î×¶Vc²ž ƒ²V+²Vc²*×®.#®.¸ˆè(€€€€€€‹²“²æ`ƒ²f®Ž0ƒ
Üƒ².ƒªÞpƒ²Ös²‚¶fS²^C®ž0ƒ² M¥µªÂ ƒ²‚²j§®B§®.#®.¸ƒ².s²š0²f ƒªÎóªÆÀƒ²êC².s®*PƒªÞã®2®†s²z®.#®.¸ˆì(€€€Í•Ñ9½Ñ¥”¡…±É•…‘åÕÉÉ•¹Ðü(€€€€€€‹®>g²vðƒªÎ×².tM¥µƒ²
³²j¤ƒ²’Dƒ
ÜƒªâÃ²†Ðƒ²ã²cªÎðƒ²êC².s®–ðƒ²rƒ²ž¶V§®.#®.¸ˆè(€€€€€€‰M¥µƒ²“²æ`ƒ²f®Ž0ƒ
Üƒ®ÂS²vÓ®#®š°M!²^@ƒ®RÃ®vðƒ² ƒ²Ös²‚¶fPƒ²ã²c²vÐƒ®Ú®š³®B§®.#®.¸ˆ¤ì(€õ…Ñ ¡•ÉÈ¥ì(€€€€ ‰Í¥µŒµ¥¹ÍÑ…±°µ‰Ñ¸ˆ¤¹‘¥Í…‰±•õ™…±Í”ì(€€€Ñ¡É½Ü•ÉÈì(€ô)ô)…Íå¹Œ™Õ¹Ñ¥½¸¥¹ÍÑ…±±1½…±M¥µUÁ‘…Ñ•È ¤ì(€½¹ÍÐÁ…Ñ õ™¥•± ‰Í¥µŒµ±½…°µ…É¡¥Ù”ˆ¤ì(€½¹ÍÐÍÑ…ÑÕÌô ‰Í¥µŒµ±½…°µ¥¹ÍÑ…±°µÍÑ…ÑÕÌˆ¤ì(€¥˜ …Á…Ñ ¹Ñ½1½Ý•É…Í” ¤¹•¹‘Í]¥Ñ  ˆ¸Ýèˆ¤¥ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²“²æc¶V€ƒªÎ×².t]¥¹‘½ÝÌàØÐ€¸Ýèƒ¶23²vó²v`ƒ²‚²ÊÐƒªÊ÷®†s®–ðƒ²z®‚—¶Vc²ã²jP¸ˆì(€€€Ñ¡É½ÜÉÉ½È ‹ªÎ×².t]¥¹‘½ÝÌàØÐM¥µ€¸Ýèƒ¶23²vó²v`ƒ®†s²î°ƒªÊ÷®†s®–ðƒ²z®‚—¶VÐƒ²Žó²ã²jP¸ˆ¤ì(€ô(€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹²vÐA²v`ƒ¶23²vó²vM¥µƒªÒ®š°ƒ¶>Ó®6S²^@ƒ²“²æc¶Vƒªæ3²jPüƒ²
³²j§²zCªÂ ƒ²ž²‚Dƒ®
Ó®‚“®Âo²v ƒ¶23²vó²v ƒªÎ×².tƒ²s®ª²vƒ®>®šôƒ¶fW²vã¶V€ƒ²"`ƒ²^²*×®.#®.¸ˆ¤¥É•ÑÕÉ¸ì(€É•µ•µ‰•ÉAÉ•5…¹…•‘	¥¹…Éä ¤ì(€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹®†s²î°€¸Ýèƒ¶23²vðƒ¶fW²vàƒ®Â<ƒ²VW²ÚTƒ¶VÓ²‚s
ÝM¥µƒªâÃ®>dƒªÊ²štƒ²’GŠ˜ˆì(€ÑÉåì(€€€½¹ÍÐÉ•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½¥¹ÍÑ…±°µ±½…°ˆ°(€€€€€íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éí…É¡¥Ù•}Á…Ñ éÁ…Ñ¡õô¤ì(€€€‘¥ÍÁ±…åM¥µUÁ‘…Ñ•È¡É•ÍÕ±Ð¤ì(€€€…ÁÁ±å5…¹…•‘M¥µŒ¡É•ÍÕ±Ð¤ì(€€€Í¥µ=™™•Èõ¹Õ±°ì ‰Í¥µŒµ¥¹ÍÑ…±°µ‰Ñ¸ˆ¤¹‘¥Í…‰±•õÑÉÕ”ì(€€€€ ‰Í¥µŒµÕÁ‘…Ñ”µ…¹‘¥‘…Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹®†s²î°ƒ¶23²vðƒ²“²æ`ƒ²f®Ž0¸ƒ²Ús²Êc®*Pƒ®>®šôƒ²vã²šw®Bc²ž ƒ²V+²Vc²ró®¦ÀƒªâÃ²†Ðƒ²
³²j§²z@ƒ².“¶Z$ƒ¶23²vóªÎðƒ²ã²c²v ƒ²rƒ²ž®B§®.#®.¸ˆì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²"c®>dM¥µƒ²“²æ`ƒ®Â<ƒªâÃ®>dƒªÊ²štƒ²f®Ž0ƒ
Üƒ² ƒ².“¶Z'¶23²vóªÎðÉ•Ù¥Í¥½»²vÐƒ®Âc²b®BC²*×®.#®.¸ˆì(€€€Í•Ñ9½Ñ¥” ‹®†s²î°M¥µƒ²“²æ`ƒ²f®Ž0ƒ
Üƒ².ƒªÞpƒªÎ²
Ã²v ƒ®.“®–àƒ®ÂS²vÓ®#®š°M!²v`ƒ²ã²c²ró®†pƒ®Ú®š³®B§®.#®.¸ˆ¤ì(€õ…Ñ ¡•ÉÈ¥ì(€€€¥˜¡•ÉÈ¹µ•ÍÍ…”ôôô‰MY9}i%A}IEU%Iˆ¥ì(€€€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹ÐôˆÜµi¥Àƒ².“¶Z'¶23²vð Ýè¹•á”§²vƒ²Âû²ž ƒ®ªï¶Z#²*×®.#®.¸]¥¹‘½ÝÏ²v`ƒ²vó®Â`ƒ²“²æ`ƒ¶>Ó®6P¡AÉ½É…´¥±•ÍqpÜµi¥À¤ƒ®bC®*PAQ#²^@€Ýè¹•á—ªÂ ƒ²z#²ZÓ²Vðƒ¶V§®.#®.¸ƒ²V®z`ƒªÎ×².tƒ²“²æ`ƒ²V#®
Ó®–ðƒ¶fW²vã¶Vc²ã²jP¸ˆì(€€€€€Ñ¡É½ÜÉÉ½È ‰MY9}i%A}IEU%Iƒ
Üƒ²VW²ÚW¶23²vð€¸ÝëªÂ ƒ²V®.#®vðƒ².“¶Z$ƒ®>ªÖ°€Ýè¹•á—ªÂ ƒ¶V²jS¶V§®.#®.¸ˆ¤ì(€€€ô(€€€½¹ÍÐ…É¡¥Ù•I•…Í½¹Ìõì(€€€€€I!%Y}1%9-}=I}9IeAQ%=9}IUMè(€€€€€€€€‹²VW²ÚTƒ®
Ó®Ú²^@ƒ®ž¶³
ß²z³®Ú²tƒ²ž²‚@ƒ®bC®*Pƒ¶*ç²"`ƒ¶23²vó²vÐƒªÂC²ž®Bc²ZÐƒ²“²æc®–ðƒ²’G®.£¶Z#²*×®.#®.¸ƒ¶23²vó²vÓ®
`ƒªÊ²štƒªÞs²æg²vƒ²jÃ¶j3¶Vc²ž ƒ®ž#²ã²jP¸ˆ°(€€€€€I!%Y}9IeAQ%=9}IUMè(€€€€€€€€‹²VS¶bã¶fS®Bpƒ¶V·®ª§²vÐƒªÂC²ž®Bc²ZÐƒ²“²æc¶Vc²ž ƒ²V+²Vc²*×®.#®.¸ƒªÎ×².tƒ®ÂÃ¶>°ƒ¶23²vó²vƒ®.“².pƒ¶fW²vã¶Vc²ã²jP¸ˆ°(€€€€€I!%Y}QQI%	UQM}U9I=9%iè(€€€€€€€€‹²VW²ÚTƒ®
Ó®Ú ƒ¶23²vðƒ²7²Ç²vƒ²V#²‚¶VcªÊ0ƒ¶2C®Î¶V€ƒ²"`ƒ²^²ZÐƒ²“²æc¶Vc²ž ƒ²V+²Vc²*×®.#®.¸ƒ²‚W¶fW¶Vpƒ²b“®–`ƒ²öS®Ns®–ðƒ²‚®.³¶VÐƒ²Žó²ã²jP¸ˆ(€€€ôì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðõ…É¡¥Ù•I•…Í½¹Ím•ÉÈ¹µ•ÍÍ…•tü(€€€€€•ÉÈ¹µ•ÍÍ…”¬ˆƒ
Ü€ˆ­…É¡¥Ù•I•…Í½¹Ím•ÉÈ¹µ•ÍÍ…•tè(€€€€€€‹²"c®>dM¥µƒ²“²æ`ƒ².“¶2 € ˆ­•ÉÈ¹µ•ÍÍ…”¬ˆ¤¸ƒ¶23²vó
ß²VW²ÚTƒ¶VÓ²‚pƒ®>ªÖ³
ßªâÃ®>dƒ²†ÃªÆÓ²vƒ¶fW²vã¶Vc²ã²jP¸ˆì(€€€Ñ¡É½Ü•ÉÈì(€ô)ô)…Íå¹Œ™Õ¹Ñ¥½¸¥¹ÍÑ…±±M•±™	Õ¥±ÑM¥µUÁ‘…Ñ•È ¤ì(€½¹ÍÐÁ…Ñ õ™¥•± ‰Í¥µŒµÍ•±˜µ‰Õ¥±Ðµ…ÉÑ¥™…Ðˆ¤ì(€½¹ÍÐÍÑ…ÑÕÌô ‰Í¥µŒµÍ•±˜µ‰Õ¥±ÐµÍÑ…ÑÕÌˆ¤ì(€¥˜ …Á…Ñ ¹Ñ½1½Ý•É…Í” ¤¹•¹‘Í]¥Ñ  ˆ¹é¥Àˆ¤¥ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹®æ3®Npƒ²b²"c²šw²vÐƒ¶>³¶V£®Bp]¥¹‘½ÝÌ1$¥Ñ!ÕˆÑ¥½¹Ìi%@ƒªÊ÷®†s®–ðƒ²z®‚—¶Vc²ã²jP¸ˆì(€€€Ñ¡É½ÜÉÉ½È ‰M1}	U%1Q}IQ%Q}i%A}AQ!}IEU%Iˆ¤ì(€ô(€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹²vÐi%C²v ƒªÎ×².tM¥µÕ±…Ñ¥½¹É…™Ðƒ®ÂÃ¶>³®Îã²vÐƒ²V®.0ƒ²zC²ÊÐƒ®æ3®Npƒ¶23²vó²z®.#®.¸ƒ²nC®ÎàM!°ƒ®
Ó®Ú €¸Ýè°ƒ².“¶Z'¶23²vðM!²f ƒªÊ3²zƒ®æ3®Ns®–ðƒªÊ²
³¶Vpƒ®Jƒ²VÄƒ²‚²j¤ƒ¶>Ó®6S²^@ƒ²“²æc¶Vƒªæ3²jPüi%@ƒ²b²"c²štƒ²zC²ÊÓ®*PƒªÎ×².tƒ²s®ª²vÐƒ²V®.g®.#®.¸ˆ¤¥É•ÑÕÉ¸ì(€É•µ•µ‰•ÉAÉ•5…¹…•‘	¥¹…Éä ¤ì(€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²zC²ÊÐƒ®æ3®Npi%@ƒ²b²"c²šw
Ü¸Ýë
ß².“¶Z'¶23²vðM!ƒ®Â<M¥µƒªâÃ®>dƒªÊ²štƒ²’GŠ˜ˆì(€ÑÉåì(€€€½¹ÍÐÉ•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½¥¹ÍÑ…±°µÍ•±˜µ‰Õ¥±Ðˆ°(€€€€€íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éí…ÉÑ¥™…Ñ}Á…Ñ éÁ…Ñ¡õô¤ì(€€€‘¥ÍÁ±…åM¥µUÁ‘…Ñ•È¡É•ÍÕ±Ð¤ì(€€€…ÁÁ±å5…¹…•‘M¥µŒ¡É•ÍÕ±Ð¤ì(€€€Í¥µ=™™•Èõ¹Õ±°ì ‰Í¥µŒµ¥¹ÍÑ…±°µ‰Ñ¸ˆ¤¹‘¥Í…‰±•õÑÉÕ”ì(€€€½¹ÍÐÕÉÉ•¹ÐõÉ•ÍÕ±Ð¹¥¹ÍÑ…±±•‘ññíôì(€€€½¹ÍÐ‰Õ¥±õÕÉÉ•¹Ð¹Í½ÕÉ•}…µ•}‰Õ¥±‘ñð‹¶fW²vàƒ®Ú#ªÂ ˆì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²zC²ÊÐƒ®æ3®NpM¥µƒ²“²æ`ƒ²f®Ž0ƒ
Üƒ².“¶Z'¶23²vðƒ®
Ó²z”ƒªÊ3²zƒ®æ3®Np€ˆ­‰Õ¥±¬(€€€€€€ˆƒ¶fW²vàƒ
Üƒ²3²*É•Ù¥Í¥½¸€ˆ¬¡ÕÉÉ•¹Ð¹Í½ÕÉ•}É•Ù¥Í¥½¹}™Õ±±ñð‹¶fW²vàƒ®Ú#ªÂ ˆ¤¬(€€€€€€ˆƒ
Üƒ²nC®Îã²v`ƒªÎ×².tƒ®ÂÃ¶>°ƒ²s®ª²v ƒ®Î®>®†pƒ²vã²šw®Bc²ž ƒ²V+²Vc²*×®.#®.¸ˆì(€€€€ ‰Í¥µŒµÕÁ‘…Ñ”µ…¹‘¥‘…Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹²zC²ÊÐƒ®æ3®NpM¥µ®–ðƒ²VÄƒ²‚²j¤ƒªÒ®š°ƒ¶>Ó®6S²^@ƒ²“²æc¶Z#²*×®.#®.¸ƒªâÃ²†Ðƒ²
³²j§²z@ƒ¶23²vó
ß².s²š0
ß²ã²c²v ƒ®ÎªÊ÷¶Vc²ž ƒ²V+²Vc²*×®.#®.¸ˆì(€€€Í•Ñ9½Ñ¥” ‹²zC²ÊÐƒ®æ3®NpM¥µƒ²“²æ`ƒ²f®Ž0ƒ
ÜƒªâÃ²†Ðƒ²ã²cªÎðƒ®.“®–àƒ®ÂS²vÓ®#®š°M!®†pƒ®Ú®š³®B§®.#®.¸ˆ¤ì(€õ…Ñ ¡•ÉÈ¥ì(€€€ÍÑ…ÑÕÌ¹Ñ•áÑ½¹Ñ•¹Ðô‹²zC²ÊÐƒ®æ3®Npi%@ƒ²“²æ`ƒ².“¶2 € ˆ­•ÉÈ¹µ•ÍÍ…”¬ˆ¤¸i%@ƒ²b²"c²št°€Ýèƒ¶VÓ²‚pƒªâÃ®*”°ƒ².“¶Z'¶23²vó²vƒ¶fW²vã¶Vc²ã²jP¸ƒªâÃ²†ÐƒªÒ®š°ƒ®Ê²‚²v ƒ²rƒ²ž®B§®.#®.¸ˆì(€€€Ñ¡É½Ü•ÉÈì(€ô)ô)…Íå¹Œ™Õ¹Ñ¥½¸É½±±‰…­M¥µUÁ‘…Ñ•È ¤ì(€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹ªÒ®š°ƒ²’G²vàM¥µ®–ðƒ²vÓ²‚ƒ®Ê²‚²ró®†pƒ®Bc®>3®šÓªæ3²jPüƒªâÃ²†Ðƒ²
³²j§²z@ƒ¶23²vó²v ƒ®ÎªÊ÷¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤¥É•ÑÕÉ¸ì(€½¹ÍÐÉ•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í¥µŒµÕÁ‘…Ñ•Ì½É½±±‰…¬ˆ°(€€€€€€íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éíõô¤ì(€‘¥ÍÁ±…åM¥µUÁ‘…Ñ•È¡É•ÍÕ±Ð¤ì(€¥˜¡É•ÍÕ±Ð¹…Ñ¥Ù•}‰¥¹…Éä¥…ÁÁ±å5…¹…•‘M¥µŒ¡É•ÍÕ±Ð¤ì(€•±Í”¥˜¡Í…Ù•‘AÉ•5…¹…•‘	¥¹…Éä ¤¤ì(€€€½¹ÍÐÁÉ•Ù¥½ÕÌõÍ…Ù•‘AÉ•5…¹…•‘	¥¹…Éä ¤ì(€€€€ ‰‰¥¹…Éäˆ¤¹Ù…±Õ”õÁÉ•Ù¥½ÕÌ¹‰¥¹…Éäì(€€€€ ‰É•Ù¥Í¥½¸ˆ¤¹Ù…±Õ”õÁÉ•Ù¥½ÕÌ¹É•Ù¥Í¥½¸ì(€õ•±Í”ì(€€€€ ‰‰¥¹…Éäˆ¤¹Ù…±Õ”ôˆˆì ‰É•Ù¥Í¥½¸ˆ¤¹Ù…±Õ”ôˆˆì(€ô(€¥˜ …É•ÍÕ±Ð¹…Ñ¥Ù•}‰¥¹…Éä¥ì(€€€ÍÑ…Ñ”¹Í¥µ	Õ¥±‘=‰Í•ÉÙ…Ñ¥½¸õ¹Õ±°íÍÑ…Ñ”¹Í¥µ½¹¹•Ñ¥½¹=‰Í•ÉÙ…Ñ¥½¸õ¹Õ±°ì(€ô(€€ ‰Í¥µŒµÕÁ‘…Ñ”µ…¹‘¥‘…Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹®Î×²n@ƒ²f®Ž0¸ƒªâÃ²†Ðƒ²ã²cªÎðƒªÎ²
ÀƒªÊÃªÎó®*PƒªÞã®2®†pƒ®ÎÓ²†Ó®B§®.#®.¸ˆì(€Í•Ñ9½Ñ¥” ‰M¥µƒªÒ®š°ƒ®Ê²‚ƒ®Î×²n@ƒ²f®Ž0ƒ
Üƒ²
³²j§²z@ƒ²nC®Îàƒ²“²æc®*Pƒ²rƒ²ž®B§®.#®.¸ˆ¤ì)ô(¼¼ØØÈÀè¥¹‘•Á•¹‘•¹ÐÙ¥Í¥‰±”…Éµ½ÈµÍ±½Ð½¹ÑÉ½±Ì™••Ñ¡”M5•á¥ÍÑ¥¹œ(¼¼Í•…Í½¹}•¹¡…¹Ñ}½Ñ¡•È™¥•±…¹Í•ÉÙ•ÈµÍ¥‘”ØÄÀØ½ØÀäà½ØÀäØÀ½¹ÑÉ…Ð¸(¼¼=¹”Á¡åÍ¥…°•¹¡…¹Ð…Ð„Ñ¥µ”Õ¹Ñ¥°µÕ±Ñ¤µÍ±½Ð½PÁÉ½½˜¥Ì¥µÁ±•µ•¹Ñ•¸)™Õ¹Ñ¥½¸Íå¹¡É½¹¥é•%¹ÍÑ…±±•‘¹¡…¹Ñ¡½¥”¡Í½ÕÉ•%±íÉ•™É•Í õÑÉÕ•ôõíô¤ì(€½¹ÍÐÍ±½Ñ½¹ÑÉ½±ÌõÁ•Éµ…¹•¹Ñ¹¡…¹ÑM±½Ñ½¹ÑÉ½±Ì ¤ì(€½¹ÍÐ‘¥É•Ñ%‘ÌõÍ±½Ñ½¹ÑÉ½±Ì¹µ…À ¡l±¥‘t¤ôù¥¤ì(€½¹ÍÐÙ…±Õ”õ™¥•±¡Í½ÕÉ•%¤ì(€¥˜¡‘¥É•Ñ%‘Ì¹¥¹±Õ‘•Ì¡Í½ÕÉ•%¤¤ì(€€€½¹ÍÐ¹½‘”ô¡Í½ÕÉ•%¤ì(€€€½¹ÍÐÍ•±•Ñ•õÉÉ…ä¹™É½´¡¹½‘”¹½ÁÑ¥½¹Ì¤¹™¥¹¡àôùà¹Ù…±Õ”ôôõÙ…±Õ”˜˜…à¹‘¥Í…‰±•¤ì(€€€¥˜¡Ù…±Õ”€˜˜€ …Í•±•Ñ•‘ñð …ÍÑ…Ñ”¹¥¹ÍÑ…±±•‘=Ñ¡•ÉÁ¡½¥•Ìü¹¡…Ì¡Ù…±Õ”¤˜˜(€€€€€€Í•±•Ñ•¹‘…Ñ…Í•Ðü¹ÁÉ•Á…É…Ñ¥½¸„ôô‰ÑÉÕ”ˆ¤¤¤(€€€€€¹½‘”¹Ù…±Õ”ôˆˆì(€€€½¹ÍÐ…Ñ¥Ù”õ‘¥É•Ñ%‘Ì¹µ…À¡¥ôù™¥•±¡¥¤¤¹™¥±Ñ•È¡	½½±•…¸¤ì(€€€€¼¼É…™Ð¡½¥•ÌµÕÍÐ¹•Ù•È•¹Ñ•ÈÑ¡”±•…ä¥¹ÍÑ…±±•µ½¹±äµ¥ÉÉ½È¸(€€€€ ‰Í•…Í½¹}•¹¡…¹Ñ}½Ñ¡•Èˆ¤¹Ù…±Õ”õ…Ñ¥Ù”¹±•¹Ñ ôôôÄ˜˜(€€€€€ÍÑ…Ñ”¹¥¹ÍÑ…±±•‘=Ñ¡•ÉÁ¡½¥•Ìü¹¡…Ì¡…Ñ¥Ù•lÁt¤ý…Ñ¥Ù•lÁtèˆˆì(€ô•±Í”¥˜¡Í½ÕÉ•%ôôô‰Í•…Í½¹}•¹¡…¹Ñ}½Ñ¡•Èˆ€˜˜Ù…±Õ”¤ì(€€€½¹ÍÐµ…Ñ ô½x¡m„µéum„µèÀ´å}t¨¤è¡lÄ´åulÀ´åt¨¤¼¹•á•Œ¡Ù…±Õ”¤ì(€€€½¹ÍÐ™½Õ¹õµ…Ñ €˜˜Í±½Ñ½¹ÑÉ½±Ì¹™¥¹ ¡mÍ±½Ñt¤ôùÍ±½Ðôôõµ…Ñ¡lÅt¤ì(€€€¥˜¡™½Õ¹¤ì(€€€€€½¹ÍÐ¹½‘”ô¡™½Õ¹‘lÅt¤ì(€€€€€¹½‘”¹Ù…±Õ”õÉÉ…ä¹™É½´¡¹½‘”¹½ÁÑ¥½¹Ì¤¹Í½µ”¡àôø(€€€€€€€à¹Ù…±Õ”ôôõÙ…±Õ”˜˜…à¹‘¥Í…‰±•¤ýÙ…±Õ”èˆˆì(€€€ô(€ô(€€¼¼I¥¹Ì…¹…±°½Ñ¡•ÈÁ¡åÍ¥…°Í±½ÑÌ…É”¥¹‘•Á•¹‘•¹ÐÍ•±•Ñ¥½¹Ì¸(€¥˜¡É•™É•Í ¥ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì)ô(¼¼	½Ñ •á¥ÍÑ¥¹œÍÑ½À½¹ÑÉ½±ÌÕÍ”Ñ¡”Í…µ”…­¹½Ý±•‘•Í•ÉÙ•È…Ñ¥½¸¸(¼¼9¼É•ÑÉä°¹•ÜÝ½É­•È°…¡”µÕÑ…Ñ¥½¸½È…¹•±±…Ñ¥½¸½¸¹…Ù¥…Ñ¥½¸¸(¼¼Q¡”•á¥ÍÑ¥¹œÁÉ½É•ÍÌ%‰•½µ•Ì„‰½Õ¹‘•ÍÑ…ÉÐÉ••¥ÁÐ±½½­ÕÀ­•ä¸)™Õ¹Ñ¥½¸É•µ•µ‰•ÉA•¹‘¥¹MÑ…ÉÐ¡¥¥ì(€ÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%õ¥ì(€ÑÉåí¥˜¡¥¥Ý¥¹‘½Ü¹Í•ÍÍ¥½¹MÑ½É…”ü¹Í•Ñ%Ñ•´ ‰Í¥µ}Á•¹‘¥¹}ÍÑ…ÉÐˆ±¥¤ì(€€€€€•±Í”Ý¥¹‘½Ü¹Í•ÍÍ¥½¹MÑ½É…”ü¹É•µ½Ù•%Ñ•´ ‰Í¥µ}Á•¹‘¥¹}ÍÑ…ÉÐˆ¤íõ…Ñ¡íô)ô)™Õ¹Ñ¥½¸Ù…±¥‘MÑ…ÉÑ%¡¥¥íÉ•ÑÕÉ¸ÑåÁ•½˜¥ôôô‰ÍÑÉ¥¹œˆ˜˜½ym„µ˜À´åuìÌÉô¼¹Ñ•ÍÐ¡¥¤íô)™Õ¹Ñ¥½¸ÍÑ…ÉÑI•ÅÕ•ÍÑ% ¥ì(€É•ÑÕÉ¸Ý¥¹‘½Ü¹ÉåÁÑ¼ü¹•ÑI…¹‘½µY…±Õ•Ìü(€€€ÉÉ…ä¹™É½´¡Ý¥¹‘½Ü¹ÉåÁÑ¼¹•ÑI…¹‘½µY…±Õ•Ì¡¹•ÜU¥¹ÐáÉÉ…ä ÄØ¤¤±ØôùØ¹Ñ½MÑÉ¥¹œ ÄØ¤¹Á…‘MÑ…ÉÐ È°ˆÀˆ¤¤¹©½¥¸ ˆˆ¤é¹Õ±°ì)ô)™Õ¹Ñ¥½¸É•½Ù•É•‘MÑ…ÉÑÉÉ½È¡É••¥ÁÐ¥ì(€½¹ÍÐÍ…™•½‘”õÙ…±Õ”ôùÑåÁ•½˜Ù…±Õ”ôôô‰ÍÑÉ¥¹œˆ˜˜½ymµiumµhÀ´å}uìÀ°ÄÄåô¼¹Ñ•ÍÐ¡Ù…±Õ”¤ì(€½¹ÍÐ•ÉÉ½ÈõÉÉ½È¡Í…™•½‘”¡É••¥ÁÐü¹½‘”¤ýÉ••¥ÁÐ¹½‘”è‰MQIQ}I)Qˆ¤ì(€½¹ÍÐõÉ••¥ÁÐü¹‘¥…¹½ÍÑ¥Œì(€¥˜¡9Õµ‰•È¹¥Í%¹Ñ••È¡ü¹¡ÑÑÁ}ÍÑ…ÑÕÌ¤˜™¹¡ÑÑÁ}ÍÑ…ÑÕÌøôÐÀÀ˜™¹¡ÑÑÁ}ÍÑ…ÑÕÌðÔÀÀ¤(€€€•ÉÉ½È¹¡ÑÑÁMÑ…ÑÕÌõ¹¡ÑÑÁ}ÍÑ…ÑÕÌì(€¥˜¡ÑåÁ•½˜ü¹¡•¬ôôô‰ÍÑÉ¥¹œˆ˜˜½ymµiumµhÀ´å}uìÈ°ØÁô¼¹Ñ•ÍÐ¡¹¡•¬¤¤(€€€•ÉÉ½È¹Í…™•¡•¬õ¹¡•¬ì(€¥˜¡ÑåÁ•½˜ü¹­¥¹ôôô‰ÍÑÉ¥¹œˆ˜˜½ymµi„µéumµi„µèÀ´å}uìÄ°äÁô¼¹Ñ•ÍÐ¡¹­¥¹¤¤(€€€•ÉÉ½È¹Í…™•-¥¹õ¹­¥¹ì(€¥˜¡l‰=AQ%5%iI}%9AUPˆ°‰=AQ%5%iI}MQQ%ˆ°‰=AQ%5%iI}AI=%1ˆ°‰=AQ%5%iI}MMM%=8ˆ°(€€€€€€‰=AQ%5%iI}1U9 ‰t¹¥¹±Õ‘•Ì¡ü¹±…ÍÑ}Á¡…Í”¤¥•ÉÉ½È¹Í…™•MÑ…ÉÑA¡…Í”õ¹±…ÍÑ}Á¡…Í”ì(€É•ÑÕÉ¸•ÉÉ½Èì)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•½Ù•ÉA•¹‘¥¹MÑ…ÉÐ ¥ì(€½¹ÍÐ¥õÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%ì(€¥˜ …¥‘ññÍÑ…Ñ”¹ÍÑ…ÉÑI•½Ù•Éå	ÕÍä¥É•ÑÕÉ¸¹Õ±°ì(€ÍÑ…Ñ”¹ÍÑ…ÉÑI•½Ù•Éå	ÕÍäõÑÉÕ”ì(€ÑÉåì(€€€½¹ÍÐÉ••¥ÁÐõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½±½¹ÉÕ¸½ÍÑ…ÉÐµÉ••¥ÁÐýÉ•ÅÕ•ÍÑ}¥ôˆ­¥¤ì(€€€¥˜¡ÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%„ôõ¥¥É•ÑÕÉ¸¹Õ±°ì(€€€¥˜¡É••¥ÁÐü¹ÍÑ…Ñ”ôôô‰AQˆ˜˜½ym„µ˜À´åuìÈÁô¼¹Ñ•ÍÐ¡É••¥ÁÐ¹Í•ÍÍ¥½¹}¥‘ñðˆˆ¤¥ì(€€€€€É•µ•µ‰•ÉA•¹‘¥¹MÑ…ÉÐ¡¹Õ±°¤ì(€€€€€µ…É­M•ÍÍ¥½¸¡É••¥ÁÐ¹Í•ÍÍ¥½¹}¥¤ì(€€€€€€¼¼I•½Ù•Éäµ…ä½ÕÈ…™Ñ•ÈÉ•™É•Í ½È‘É…™Ð•‘¥ÑÌ°¹•Ù•È•ÉÑ¥™äÑ¡”‘É…™Ð¸(€€€€€ÍÑ…Ñ”¹‰Õ‘•ÑAÉ•Ù¥•Ý¥ÉÑäõÑÉÕ”ì(€€€€€Í•Ñ9½Ñ¥” ‹²vÓ²‚ƒ².“¶Z$ƒ²jS²Ê´ƒ²‚G²"`ƒ¶fW²vàƒ
Üƒ²s®Ê²v`ƒ².“²‚pƒ²ã²`ƒ²¶s®–ðƒ²†Ã¶j3¶V§®.#®.¸ˆ¤ì(€€€€€ÑÉåí…Ý…¥ÐÁ½±±=¹”¡ÑÉÕ”¤íõ…Ñ ¡•ÉÉ½È¥í¡…¹‘±•A½±±…¥±ÕÉ”¡•ÉÉ½È±ÍÑ…Ñ”¹Í•ÍÍ¥½¸¤íô(€€€€€É•ÑÕÉ¸É••¥ÁÐì(€€€ô(€€€¥˜¡É••¥ÁÐü¹ÍÑ…Ñ”ôôô‰I)Qˆ¥ì(€€€€€É•µ•µ‰•ÉA•¹‘¥¹MÑ…ÉÐ¡¹Õ±°¤ì(€€€€€½¹ÍÐ•ÉÉ½ÈõÉ•½Ù•É•‘MÑ…ÉÑÉÉ½È¡É••¥ÁÐ¤ì(€€€€€½¹ÍÐÑ•¡¹¥…°õm•ÉÉ½È¹µ•ÍÍ…”±•ÉÉ½È¹Í…™•¡•¬±•ÉÉ½È¹Í…™•-¥¹±•ÉÉ½È¹Í…™•MÑ…ÉÑA¡…Í”°(€€€€€€€•ÉÉ½È¹¡ÑÑÁMÑ…ÑÕÌü‰!QQ@€ˆ­•ÉÉ½È¹¡ÑÑÁMÑ…ÑÕÌé¹Õ±±t¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ ˆƒ
Ü€ˆ¤ì(€€€€€Í•Ñ9½Ñ¥” ‹²vÓ²‚ƒ².“¶Z$ƒ²jS²Ê´ƒªÆÃ²‚ ƒ¶fW²vàƒ
Ü€ˆ­Ñ•¡¹¥…°¬(€€€€€€€€ˆƒ
Üƒ¶b²z°ƒ¶:ã²žDƒ²†ÃªÆÓªÎðƒ®ÎªÂs²vàƒ²vÓ²‚ƒ²jS²Ê´ƒªâÃ®†w²z®.#®.¸ƒªâÃ²†Ðƒ¶fcªÊ÷²v ƒ²rƒ²ž¶VcªÎ€ƒªÆÃ²‚ ƒ²nC²vã²vƒ¶fW²vã¶Vc²ã²jP¸ˆ±ÑÉÕ”¤ì(€€€€€É•ÑÕÉ¸É••¥ÁÐì(€€€ô(€€€Í•Ñ9½Ñ¥”¡É••¥ÁÐü¹ÍÑ…Ñ”ôôô‰A9%9ˆü‹²vÓ²‚ƒ².“¶Z$ƒ²jS²Ê´ƒ²Êc®š°ƒ²’Dƒ
Üƒ² ƒ².“¶Z$ƒ²jS²Ê·²vƒ®ÎÓ®
Ó²ž ƒ²V+²*×®.#®.¸ˆè(€€€€€€‹²vÓ²‚ƒ².“¶Z$ƒ²jS²Ê·²v`ƒ²‚G²"`ƒ²^³®Ú ƒ®¾ã¶fW²vàƒ
Üƒ²s®Êƒ²z³².s²zDƒ®bC®*PƒªâÃ®†tƒ®ž3®Ž0ƒªÂ®*”ƒ
ÜƒªÎ²
ÀƒªâÃ®†tƒ¶fW²vàƒ¶V²jPˆ±ÑÉÕ”±É••¥ÁÐü¹ÍÑ…Ñ”ôôô‰A9%9ˆü‰¥¹±¥¹”ˆè‰¥µÁ½ÉÑ…¹Ðˆ¤ì(€€€É•ÑÕÉ¸É••¥ÁÐì(€õ…Ñ ¡•ÉÉ½È¥ì(€€€Í•Ñ9½Ñ¥” ‹²vÓ²‚ƒ².“¶Z$ƒ²jS²Ê´ƒ²†Ã¶j0ƒ².“¶2 ƒ
Üƒ² ƒ².“¶Z'²vƒ®ÎÓ®
Ó²ž ƒ²V+²*×®.#®.¸ˆ±ÑÉÕ”¤ì(€€€É•ÑÕÉ¸¹Õ±°ì(€õ™¥¹…±±åíÍÑ…Ñ”¹ÍÑ…ÉÑI•½Ù•Éå	ÕÍäõ™…±Í”í‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤íô)ô)…Íå¹Œ™Õ¹Ñ¥½¸ÍÕ‰µ¥ÑQÉ…­•‘MÑ…ÉÐ¡Á…å±½…±ÁÉ½É•ÍÍ%õ¹Õ±°¥ì(€¥˜¡ÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%‘ññÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¸¥Ñ¡É½ÜÉÉ½È ‰AIY%=UM}aUQ%=9}U9IM=1Yˆ¤ì(€½¹ÍÐ¥õÙ…±¥‘MÑ…ÉÑ%¡ÁÉ½É•ÍÍ%¤ýÁÉ½É•ÍÍ%éÍÑ…ÉÑI•ÅÕ•ÍÑ% ¤ì(€¥˜¡¥¥É•µ•µ‰•ÉA•¹‘¥¹MÑ…ÉÐ¡¥¤ì(€ÑÉåì(€€€½¹ÍÐÉ•ÍÁ½¹Í”õ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½±½¹ÉÕ¸½ÍÑ…ÉÐˆ±íµ•Ñ¡½è‰A=MPˆ±Á…å±½…±ÁÉ½É•ÍÍ%é¥‘ô¤ì(€€€¥˜ „½ym„µ˜À´åuìÈÁô¼¹Ñ•ÍÐ¡É•ÍÁ½¹Í”ü¹Í•ÍÍ¥½¹}¥‘ñðˆˆ¤¥Ñ¡É½ÜÉÉ½È ‰MQIQ}IMA=9M}U9=9%I5ˆ¤ì(€€€É•µ•µ‰•ÉA•¹‘¥¹MÑ…ÉÐ¡¹Õ±°¤ì(€€€É•ÑÕÉ¸É•ÍÁ½¹Í”ì(€õ…Ñ ¡•ÉÉ½È¥ì(€€€€¼¼ÍÑÉÕÑÕÉ•€Ñáà¥Ì…¸•áÁ±¥¥ÐÉ•©•Ñ¥½¸°•á•ÁÐ„‘ÕÁ±¥…Ñ”É•ÅÕ•ÍÐ(€€€€¼¼%Ý¡¥ µÕÍÐ‰”É•½¹¥±•Ñ¼¥ÑÌ½É¥¥¹…°É••¥ÁÐ¸(€€€¥˜¡•ÉÉ½È¹¡ÑÑÁMÑ…ÑÕÌøôÐÀÀ˜™•ÉÉ½È¹¡ÑÑÁMÑ…ÑÕÌðÔÀÀ˜™•ÉÉ½È¹µ•ÍÍ…”„ôô‰MQIQ}IEUMQ}1Ie}I=Iˆ¥ì(€€€€€É•µ•µ‰•ÉA•¹‘¥¹MÑ…ÉÐ¡¹Õ±°¤íÑ¡É½Ü•ÉÉ½Èì(€€€ô(€€€¥˜¡¥¥ì(€€€€€½¹ÍÐÉ••¥ÁÐõ…Ý…¥ÐÉ•½Ù•ÉA•¹‘¥¹MÑ…ÉÐ ¤ì(€€€€€€¼¼¸•áÁ±¥¥Ñ±äÉ•©•Ñ•½É¥¥¹…°A=MPµÕÍÐÉ•… Ñ¡”¹½Éµ…°½ÁÑ¥µ¥é•È(€€€€€€¼¼™…¥±ÕÉ”¡…¹‘±•È°¹½Ð‰”µ¥ÍÑ…­•¸™½È„ÍÕ•ÍÍ™Õ°¹Õ±°É•ÑÕÉ¸¸(€€€€€¥˜¡É••¥ÁÐü¹ÍÑ…Ñ”ôôô‰I)Qˆ¥Ñ¡É½ÜÉ•½Ù•É•‘MÑ…ÉÑÉÉ½È¡É••¥ÁÐ¤ì(€€€€€É•ÑÕÉ¸¹Õ±°ì(€€€ô(€€€€¼¼=±‘•È•¹Ù¥É½¹µ•¹ÑÌÝ¥Ñ¡½ÕÐÍ•ÕÉ”É•ÅÕ•ÍÐ%Ì…¹¹½Ð½ÉÉ•±…Ñ”„±½ÍÐÉ•ÍÁ½¹Í”¸(€€€ÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¸õÑÉÕ”ì(€€€Í•Ñ9½Ñ¥” ‹².“¶Z$ƒ²vG®.Ôƒ®¾ã¶fW²vàƒ
ÜƒªÎ²
ÀƒªâÃ®†tƒ®Â<ƒ²s®Êƒ²¶pƒ¶fW²vàƒ¶V²jPˆ±ÑÉÕ”¤ì(€€€É•ÑÕÉ¸¹Õ±°ì(€ô)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•™É•Í¡­¹½Ý±•‘•‘á•ÕÑ¥½¸¡¥¥ì(€ÑÉåí…Ý…¥ÐÁ½±±=¹”¡ÑÉÕ”¤íÉ•ÑÕÉ¸ÑÉÕ”íô(€…Ñ ¡•ÉÉ½È¥ì(€€€¥˜¡ÍÑ…Ñ”¹Í•ÍÍ¥½¸ôôõ¥¥ì(€€€€€¡…¹‘±•A½±±…¥±ÕÉ”¡•ÉÉ½È±¥¤ì(€€€€€Í•Ñ9½Ñ¥” ‹².“¶Z$ƒ²jS²Ê´ƒ²‚G²"`ƒ¶fW²vàƒ
Üƒ¶b²z°ƒ²¶pƒ²†Ã¶j0ƒ².“¶2 ƒ
Üƒ² ƒ².“¶Z'²vƒ®Âc®Î×¶Vc²ž ƒ®ž#²ã²jP¸ˆ±ÑÉÕ”¤ì(€€€ô(€€€É•ÑÕÉ¸™…±Í”ì(€ô)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•ÍÕµ•-¹½Ý¹M•ÍÍ¥½¸¡Á…Ñ ±Á…å±½…¥ì(€¥˜¡ÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%‘ññÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¸¥É•ÑÕÉ¸ì(€½¹ÍÐ¥õÍÑ…Ñ”¹Í•ÍÍ¥½¸ì(€ÑÉåí…Ý…¥Ð…Á¤¡Á…Ñ ±íµ•Ñ¡½è‰A=MPˆ±Á…å±½…‘ô¤íô(€…Ñ ¡•ÉÉ½È¥ì(€€€¥˜¡•ÉÉ½È¹¡ÑÑÁMÑ…ÑÕÌøôÐÀÀ˜™•ÉÉ½È¹¡ÑÑÁMÑ…ÑÕÌðÔÀÀ˜™•ÉÉ½È¹µ•ÍÍ…”„ôô‰MMM%=9}1Ie}IU99%9ˆ¥Ñ¡É½Ü•ÉÉ½Èì(€€€€¼¼9•Ù•ÈÉ•Á±…ä„µÕÑ…Ñ¥¹œÉ•ÅÕ•ÍÐ¸=‰Í•ÉÙ”¥ÑÌ­¹½Ý¸Í•ÍÍ¥½¸¥¹ÍÑ•…¸(€€€ÑÉåí…Ý…¥ÐÁ½±±=¹” ¤íô(€€€…Ñ ¡ÍÑ…ÑÕÍÉÉ½È¥í¡…¹‘±•A½±±…¥±ÕÉ”¡ÍÑ…ÑÕÍÉÉ½È±¥¤íÑ¡É½Ü•ÉÉ½Èíô(€€€Í•Ñ9½Ñ¥” ‹²z³ªÂpƒ²vG®.Ôƒ®¾ã¶fW²vàƒ
Üƒ²s®Ê²^C²pƒ²†Ã¶j3¶Vpƒ¶b²z°ƒ².“¶Z$ƒ²¶s®–ðƒ¶Fs².s¶V§®.#®.¸ˆ±ÑÉÕ”¤ì(€€€É•ÑÕÉ¸ì(€ô(€Í•Ñ9½Ñ¥” ‹®>g²vðƒ²ã²`ƒ²z³ªÂpƒ²jS²Ê·®B ¸ˆ¤í…Ý…¥ÐÉ•™É•Í¡­¹½Ý±•‘•‘á•ÕÑ¥½¸¡¥¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•ÅÕ•ÍÑM•ÍÍ¥½¹…¹•° ¤ì(€¥˜¡ÍÑ…Ñ”¹…¹•±A•¹‘¥¹œ¥É•ÑÕÉ¸ì(€½¹ÍÐ¥õÍÑ…Ñ”¹Í•ÍÍ¥½¸ì(€½¹ÍÐÁ…Ñ ôˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­¥¬¡ÍÑ…Ñ”¹±½¹ÉÕ¹¹…‰±•üˆ½±½¹ÉÕ¸½…¹•°ˆèˆ½…¹•°ˆ¤ì(€±•Ð…­¹½Ý±•‘•µ•¹Ðì(€ÑÉåì(€€€…­¹½Ý±•‘•µ•¹Ðõ…Ý…¥Ð…Á¤¡Á…Ñ ±íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éíõô¤ì(€õ…Ñ ¡•ÉÈ¥ì(€€€€¼¼Ý½É­•Èµ…ä¡…Ù”™¥¹¥Í¡•‰•ÑÝ••¸Ñ¡”±…ÍÐÍÑ…ÑÕÌ…¹Ñ¡”±¥¬¸(€€€€¼¼I”µÉ•…½¹”ì¹•Ù•ÈÉ•ÑÉäÑ¡”…¹•±±…Ñ¥½¸½È±…¥´¥ÐÝ…Ì…•ÁÑ•¸(€€€¥˜ …l‰1=9IU9}9=Q}IU99%9ˆ°‰MMM%=9}9=Q}IU99%9‰t¹¥¹±Õ‘•Ì¡•ÉÈ¹µ•ÍÍ…”¤¥ì(€€€€€¥˜¡•ÉÈ¹¡ÑÑÁMÑ…ÑÕÌøôÐÀÀ˜™•ÉÈ¹¡ÑÑÁMÑ…ÑÕÌðÔÀÀ¥Ñ¡É½Ü•ÉÈì(€€€€€ÑÉåí…Ý…¥ÐÁ½±±=¹” ¤íõ…Ñ ¡ÍÑ…ÑÕÍÉÉ½È¥í¡…¹‘±•A½±±…¥±ÕÉ”¡ÍÑ…ÑÕÍÉÉ½È±¥¤íÑ¡É½Ü•ÉÈíô(€€€€€Í•Ñ9½Ñ¥” ‹²’G®. ƒ²vG®.Ôƒ®¾ã¶fW²vàƒ
Üƒ²s®Ê²v`ƒ¶b²z°ƒ²¶s®–ðƒ¶Fs².s¶V§®.#®.¸ˆ±ÑÉÕ”¤íÉ•ÑÕÉ¸ì(€€€ô(€€€…Ý…¥ÐÁ½±±=¹” ¤ì(€€€¥˜¡ÍÑ…Ñ”¹Í•ÍÍ¥½¸ôôõ¥˜˜…ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ¥ì(€€€€€Í•Ñ9½Ñ¥” ‹ªÎ²
Ã²vÐƒ²vÓ®¾àƒ²Š®Ž3®Bc²^#²*×®.#®.¸ƒ¶b²z°ƒ²‚²z—®Bpƒ².“¶Z$ƒ²¶s®–ðƒ¶fW²vã¶Vc²ã²jP¸ˆ¤ì(€€€€€É•ÑÕÉ¸ì(€€€ô(€€€Ñ¡É½Ü•ÉÈì(€ô(€¥˜¡ÍÑ…Ñ”¹Í•ÍÍ¥½¸„ôõ¥¥É•ÑÕÉ¸ì(€ÍÑ…Ñ”¹…¹•±A•¹‘¥¹œõÑÉÕ”ì(€€ ‰ÉÕ¸µ±…‰•°ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹²’G®. ƒ²jS²Ê·®B ˆì(€½¹ÍÐ‰½Õ¹‘…Éäõ…­¹½Ý±•‘•µ•¹Ðü¹…¹•±}‰½Õ¹‘…Éäôôô‰…¹‘¥‘…Ñ•}½É}É½ÕÀˆü‹¶b²z°ƒ¶n®ÎÐƒ®bC®*Pƒ®²Û²v0ˆè‹¶b²z°ƒ¶n®ÎÐˆì(€€ ‰ÍÑ…”µÑ•áÐˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹²’G®. ƒ²jS²Ê·²vÐƒ²‚G²"c®Bc²^#²*×®.#®.¸€ˆ­‰½Õ¹‘…Éä¬‹²v`ƒªÎ²
Ã²vÐƒ®w®
c®¦Ðƒ²’G®.£¶V§®.#®.¸ƒ²f®Ž3®BpƒªÎ²
Ã²v ƒ®ÎÓ²†Ó®B§®.#®.¸ˆì(€Í•Ñ9½Ñ¥” ‹²’G®. ƒ²jS²Ê·®B ƒ
Ü€ˆ­‰½Õ¹‘…Éä¬ˆƒ²f®Ž0ƒ¶nƒ²’G®. ˆ¤ì(€ÑÉåí…Ý…¥ÐÁ½±±=¹” ¤íõ…Ñ ¡•ÉÉ½È¥í¡…¹‘±•A½±±…¥±ÕÉ”¡•ÉÉ½È±¥¤íÑ¡É½Ü•ÉÉ½Èíô)ô)™Õ¹Ñ¥½¸É•¹‘•É¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”¡Ý½É­ÍÁ…”¥ì(€ÍÑ…Ñ”¹•¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”õÝ½É­ÍÁ…•ññ¹Õ±°ì(€‘•Í¥¹¹Ù¥É½¹µ•¹ÑMÕµµ…Éä ¤ì(€½¹ÍÐÁ…¹•°ô ‰•¹Ù¥É½¹µ•¹ÐµÝ½É­ÍÁ…”µÁ…¹•°ˆ¤ì(€¥˜ …Á…¹•°¥É•ÑÕÉ¸ì(€Á…¹•°¹¡¥‘‘•¸ô…Ý½É­ÍÁ…”ì(€¥˜ …Ý½É­ÍÁ…”¥É•ÑÕÉ¸ì(€€ ‰•¹Ù¥É½¹µ•¹ÐµÝ½É­ÍÁ…”µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÝ½É­ÍÁ…”¹É•ÍÑ…ÉÑ}É•ÅÕ¥É•ü(€€€€¡Ý½É­ÍÁ…”¹…ÕÑ½µ…Ñ¥}É•ÍÑ…ÉÐü‹² ƒ¶fcªÊ÷²ró®†pƒ²zC®>dƒ²‚¶f`ƒ²’G²z®.#®.¸ˆè‹®ÎªÊ÷²vÐƒ²’®æ®BC²*×®.#®.¸ƒ²s®Ê5ƒ²Â÷²vƒ²Š®Ž3¶VcªÎ€ƒ®.“².pƒ².“¶Z'¶Vc²ã²jP¸ˆ¤è(€€€€¡Ý½É­ÍÁ…”¹…¹}É•ÍÑ½É”ü‹²vÓ²‚ƒ¶fcªÊ÷²vƒ®Î×²nC¶V€ƒ²"`ƒ²z#²*×®.#®.¸ˆèˆˆ¤ì)ô)™Õ¹Ñ¥½¸±•…É]½É­ÍÁ…•	É½ÝÍ•ÉMÑ…Ñ” ¥ì(€ÑÉåì(€€€±½…±MÑ½É…”¹É•µ½Ù•%Ñ•´ ‰Í¥µ}Í•½¹‘…Éå}Í•ÍÍ¥½¹}¥ˆ¤ì(€€€±½…±MÑ½É…”¹É•µ½Ù•%Ñ•´ ‰Í¥µ}Í•½¹‘…Éå}µ…¹Õ…±}Í¥µ}‰•™½É•}ÕÁ‘…Ñ”ˆ¤ì(€õ…Ñ¡íô)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•½¹¹•Ñ¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”¡Í•±•Ñ•¥ì(€€¼¼™É•Í ‰½½ÑÍÑÉ…À½¹™¥ÉµÌÑ¡”É•ÅÕ•ÍÑ•Ý½É­ÍÁ…”°¹½Ð©ÕÍÐÑ¡…Ð…¸(€€¼¼!QQ@±¥ÍÑ•¹•ÈÉ•ÍÁ½¹‘Ì¸9•Ù•È¥ÍÍÕ”…¹½Ñ¡•ÈÉ•Í•Ð½È•á•ÕÑ”…±Õ±…Ñ¥½¹Ì¸(€™½È¡±•Ð…ÑÑ•µÁÐôÀí…ÑÑ•µÁÐðØÀí…ÑÑ•µÁÐ¬¬¥ì(€€€ÑÉåì(€€€€€½¹ÍÐ‰½½Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½‰½½ÑÍÑÉ…Àˆ±íÁÕ‰±¥I½ÕÑ”éÑÉÕ•ô¤ì(€€€€€¥˜¡‰½½Ðü¹•¹Ù¥É½¹µ•¹Ñ}Ý½É­ÍÁ…”ü¹¹…µ”ôôõÍ•±•Ñ•˜˜(€€€€€€€€‰½½Ð¹•¹Ù¥É½¹µ•¹Ñ}Ý½É­ÍÁ…”¹É•ÍÑ…ÉÑ}É•ÅÕ¥É•ôôõ™…±Í”˜™‰½½Ð¹Í•ÍÍ¥½¹}Ñ½­•¸¥ì(€€€€€€€Ý¥¹‘½Ü¹±½…Ñ¥½¸¹É•±½… ¤ì(€€€€€€€É•ÑÕÉ¸ÑÉÕ”ì(€€€€€ô(€€€õ…Ñ¡ì€¼¨•áÁ•Ñ•‰É¥•™±ä‘ÕÉ¥¹œÉ…•™Õ°±½…°Í•ÉÙ•ÈÉ•ÍÑ…ÉÐ€¨¼ô(€€€…Ý…¥Ð¹•ÜAÉ½µ¥Í”¡É•Í½±Ù”ôùÍ•ÑQ¥µ•½ÕÐ¡É•Í½±Ù”°ÔÀÀ¤¤ì(€ô(€Í•Ñ9½Ñ¥” ‹²zC®>dƒ¶fcªÊôƒ²‚¶fc²vƒ²V²žƒ¶fW²vã¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ƒ®â3®vó²jÃ²‚®–ðƒ²#®†sªÎƒ²æ£¶Vc²^°ƒ¶fW²vã¶Vc²ã²jP¸ƒªâÃ²†Ðƒ²zC®Ž3®*Pƒ®ÎÓ²†Ó®B§®.#®.¸ˆ±ÑÉÕ”¤ì(€É•ÑÕÉ¸™…±Í”ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸É•ÅÕ•ÍÑ¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…•¡…¹”¡…Ñ¥½¸¥ì(€¥˜ …l‰É•Í•Ðˆ°‰É•ÍÑ½É”‰t¹¥¹±Õ‘•Ì¡…Ñ¥½¸¥ñð…ÍÑ…Ñ”¹•¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…•ñð(€€€€ÍÑ…Ñ”¹•¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”¹É•ÍÑ…ÉÑ}É•ÅÕ¥É•‘ññÍÑ…Ñ”¹ÉÕ¹¹¥¹œ¥É•ÑÕÉ¸ì(€¥˜¡…Ñ¥½¸ôôô‰É•ÍÑ½É”ˆ˜˜…ÍÑ…Ñ”¹•¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”¹…¹}É•ÍÑ½É”¥É•ÑÕÉ¸ì(€½¹ÍÐÁÉ½µÁÐõ…Ñ¥½¸ôôô‰É•Í•Ðˆü(€€€€‹² ƒ².s²š0ƒ¶fcªÊ÷²ró®†pƒ²Ò#ªâÃ¶fS¶Vƒªæ3²jPüƒªâÃ²†Ðƒ².s²š0ƒ²zC®Ž3²f ƒªÎ²
ÀƒªâÃ®†w²v ƒ®ÎÓ²†Ó®Bc®¦Àƒ² ƒ¶fcªÊ÷²^C²s®*Pƒ®ÎÓ²vÓ²ž ƒ²V+²*×®.#®.¸M¥µƒ²“²æc
ß²^ÃªÊÀ°A$ƒ²vã²šw²‚W®ÎÓ²f AåÑ¡½»²v ƒ²rƒ²ž®B§®.#®.¸ˆè(€€€€‹²vÓ²‚ƒ².s²š0ƒ¶fcªÊ÷²ró®†pƒ®Î×²nC¶Vƒªæ3²jPüƒ¶b²z°ƒ²zC®Ž3²f M¥µƒ²“²æc
ß²^ÃªÊÃ®>ƒ®ÎÓ²†Ó®B§®.#®.¸ˆì(€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´¡ÁÉ½µÁÐ¤¥É•ÑÕÉ¸ì(€ÑÉåì(€€€½¹ÍÐÉ•ÍÕ±Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½•¹Ù¥É½¹µ•¹Ð½Ý½É­ÍÁ…”µ¡…¹”ˆ°(€€€€€íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éí…Ñ¥½¸±½¹™¥É´éÑÉÕ•õô¤ì(€€€¥˜¡É•ÍÕ±Ðü¹É•ÍÑ…ÉÑ}É•ÅÕ¥É•„ôõÑÉÕ”¥Ñ¡É½ÜÉÉ½È ‰]=I-MA}!9}IMA=9M}%9Y1%ˆ¤ì(€€€±•…É]½É­ÍÁ…•	É½ÝÍ•ÉMÑ…Ñ” ¤ì(€€€É•¹‘•É¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”¡ì¸¸¹ÍÑ…Ñ”¹•¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”±É•ÍÑ…ÉÑ}É•ÅÕ¥É•éÑÉÕ”±…¹}É•ÍÑ½É”é™…±Í”°(€€€€€…ÕÑ½µ…Ñ¥}É•ÍÑ…ÉÐéÉ•ÍÕ±Ð¹…ÕÑ½µ…Ñ¥}É•ÍÑ…ÉÐôôõÑÉÕ•ô¤ì(€€€ÍÑ…Ñ”¹Á½±±Á½ ô¡ÍÑ…Ñ”¹Á½±±Á½¡ñðÀ¤¬Äì(€€€¥˜¡ÍÑ…Ñ”¹Á½±±Q¥µ•È„ôõ¹Õ±°¥í±•…É%¹Ñ•ÉÙ…°¡ÍÑ…Ñ”¹Á½±±Q¥µ•È¤íÍÑ…Ñ”¹Á½±±Q¥µ•Èõ¹Õ±°íô(€€€¥˜¡É•ÍÕ±Ð¹…ÕÑ½µ…Ñ¥}É•ÍÑ…ÉÐôôõÑÉÕ”˜™ÑåÁ•½˜É•ÍÕ±Ð¹Í•±•Ñ•ôôô‰ÍÑÉ¥¹œˆ¥ì(€€€€€Í•Ñ9½Ñ¥” ‹² ƒ¶fcªÊ÷²ró®†pƒ²zC®>dƒ²‚¶f`ƒ²’Dƒ
Üƒ²zƒ².pƒ¶nƒ¶fS®¦Ó²vÐƒ®.“².pƒ²^Ó®š÷®.#®.¸ˆ¤ì(€€€€€…Ý…¥ÐÉ•½¹¹•Ñ¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”¡É•ÍÕ±Ð¹Í•±•Ñ•¤ì(€€€õ•±Í•ì(€€€€€Í•Ñ9½Ñ¥” ‹¶fcªÊôƒ²‚¶f`ƒ²’®æƒ²f®Ž0ƒ
Üƒ²s®Ê5ƒ²Â÷²vƒ®.¯ªÎ€MQIQ}!I}UQ=}MQUA}9}IU8¹‰…Ó®–ðƒ®.“².pƒ².“¶Z'¶Vc²ã²jP¸ˆ¤ì(€€€ô(€õ…Ñ ¡•ÉÈ¥ì(€€€½¹ÍÐÉ•…Í½¹Ìõì(€€€€€]=I-MA}Q%Y}1U1Q%=8è‹².“¶Z$ƒ²’G²vàƒªÎ²
Ã²vƒ®¢ó²‚ ƒ²’G®.£¶VcªÆÃ®
`ƒ²f®Ž3¶Vc²ã²jP¸ˆ°(€€€€€]=I-MA}!9}	UMdè‹®.“®–àƒ²zG²^²vÐƒ²ž¶Z$ƒ²’G²z®.#®.¸ƒ²f®Ž0ƒ¶nƒ®.“².pƒ².s®>¶Vc²ã²jP¸ˆ°(€€€€€]=I-MA}IMQIQ}IEU%Iè‹²s®Ê5ƒ²Â÷²vƒ²Š®Ž3¶VcªÎ€ƒ¶R®†sªÞã®z£²vƒ®.“².pƒ².“¶Z'¶Vc²ã²jP¸ˆ°(€€€€€]=I-MA}AIY%=UM}9=Q}Y%1	1è‹®Î×²nC¶V€ƒ²vÓ²‚ƒ¶fcªÊ÷²vÐƒ²^²*×®.#®.¸ˆ°(€€€€€]=I-MA}!9}%=}%1è‹¶fcªÊôƒ²‚¶f`ƒ¶23²vó²vƒ²‚²z—¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ƒªâÃ²†Ðƒ²zC®Ž3®*Pƒ²rƒ²ž®B§®.#®.¸ˆ(€€€ôì(€€€Í•Ñ9½Ñ¥”¡É•…Í½¹Ím•ÉÈ¹µ•ÍÍ…•uñð‹¶fcªÊôƒ²‚¶f`ƒ².“¶2 ƒ
Ü€ˆ­•ÉÈ¹µ•ÍÍ…”±ÑÉÕ”¤ì(€ô)ô)™Õ¹Ñ¥½¸É•¥ÍÑ•É!…¹‘±•ÉÌ ¤ì(€‰¥¹‘AÉ½É•ÍÍ]½É­ÍÁ…”ÄØÀ ¤ì(€‰¥¹‘á•ÕÑ¥½¹M•ÑÑ¥¹ÌÄäÄ ¤ì(€€ ‰•á•ÕÑ¥½¸µÉ•Á½ÉÐµµ½‘”ˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±Íå¹á•ÕÑ¥½¹I•Ù¥•Ý½¹ÑÉ½±Ì¤ì(€€ ‰•á•ÕÑ¥½¸µÁÉ½™¥±•Í•ÐµÍ¥é”ˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±Íå¹á•ÕÑ¥½¹I•Ù¥•Ý½¹ÑÉ½±Ì¤ì(€€ ‰•á•ÕÑ¥½¸µÍ•…É µµ•Ñ¡½ˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±Íå¹á•ÕÑ¥½¹I•Ù¥•Ý½¹ÑÉ½±Ì¤ì(€€ ‰•á•ÕÑ¥½¸µÁ…É…±±•°µÝ½É­•ÉÌˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±Íå¹á•ÕÑ¥½¹I•Ù¥•Ý½¹ÑÉ½±Ì¤ì(€Íå¹á•ÕÑ¥½¹I•Ù¥•Ý½¹ÑÉ½±Ì ¤ì(€€ ‰Í•…Í½¸µµ½‘Õ±”µÉ•™É•Í ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±ÁÉ•Á…É•M•…Í½¹5½‘Õ±•5½‘•±Ì¤ì(€€ ‰Í•…Í½¸µµ½‘Õ±”µ‘¥Í½Ù•Èˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±‘¥Í½Ù•ÉM•…Í½¹%¹ÁÕÑÌ¤ì(€€ ‰Í•…Í½¸µ±½…°µÉ•…Ñ”ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±É•…Ñ•5…¹Õ…±M•…Í½¹%¹ÁÕÑ5½‘•°¤ì(€€ ‰Í•…Í½¸µµ½‘Õ±”µ±•…Èˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùì(€€€€ ‰½µ¹¥Õ´ˆ¤¹Ù…±Õ”ô‰Í½ÕÉ•}‘•™…Õ±Ðˆì(€€€¥˜¡Í•…Í½¹5½‘Õ±•M½Á•5…Ñ¡•Ì ¤¥™½È¡½¹ÍÐ‘½Œ½˜Í•…Í½¹5½‘Õ±•…Ñ…±½œ¹µ½‘Õ±•Ì¥Í•…Í½¹¥Í…‰±•‘5½‘Õ±•Ì¹…‘¡‘½Œ¹‘•™¥¹¥Ñ¥½¹}¥¤ì(€€€Í•ÑM•…Í½¹5½‘Õ±•É…™Ð¡mt±í•‘¥Ñ•éÑÉÕ•ô¤ì(€ô¤ì(€€ ‰•¹Ù¥É½¹µ•¹ÐµÉ•Í•Ðµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä  ¤ôùÉ•ÅÕ•ÍÑ¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…•¡…¹” ‰É•Í•Ðˆ¤¤¤ì(€€ ‰•¹Ù¥É½¹µ•¹ÐµÉ•ÍÑ½É”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä  ¤ôùÉ•ÅÕ•ÍÑ¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…•¡…¹” ‰É•ÍÑ½É”ˆ¤¤¤ì(€€ ‰É•ÍÕ±Ðµ½¹Ñ•áÐµ±½…ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±±½…‘I•ÍÕ±Ñ½¹Ñ•áÐ¤ì(€€ ‰É•ÍÕ±Ðµ‰•ÍÐµ•áÁ½ÉÐˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±•áÁ½ÉÑ	•ÍÑI•ÍÕ±Ð¤ì(€€¼¼Q¡”•á¥ÍÑ¥¹œÉ•ÍÕ±Ð½¹Ñ¥¹Õ•ÌÑ¼‰•±½¹œÑ¼¥ÑÌÍ•…±•Í•ÍÍ¥½¸¸(€€¼¼%¹½É”Í•…É Ñ•áÐ…¹Õ¹…ÁÁ±¥•ÁÉ½™¥±”‘É…™ÑÌìÑÉ…¬…ÑÕ…°ÕÍ•È¡½¥•Ì¸(€½¹ÍÐÉ•ÍÕ±Ñ	½Õ¹‘%¹ÁÕÑ%‘Ìõ¹•ÜM•Ð¡l(€€€€‰±…ÍÌµ¡½¥”ˆ°‰ÍÁ•Œˆ°‰É…”ˆ°‰Ñ…±•¹ÑÌˆ°‰¥±•Ù•°ˆ°‰µ…¹Õ…°µÐµµ½‘”ˆ°‰™¥¹…±}Pˆ°(€€€€‰µ…àµÍ¥¹±”µÍÑ…ÐµÁ•É•¹Ðˆ°‰ÑÉ¥¹­•ÐÄˆ°‰ÑÉ¥¹­•ÐÈˆ°‰Ñ…É•ÑÌˆ°‰‘ÕÉ…Ñ¥½¸ˆ°(€€€€‰½µ‰…ÐµÙ…É¥…Ñ¥½¸ˆ°‰½µ‰…Ðµ™¥á•µÑ¥µ”ˆ°‰•á•ÕÑ¥½¸µÉ•Á½ÉÐµµ½‘”ˆ°‰•á•ÕÑ¥½¸µÁÉ½™¥±•Í•ÐµÍ¥é”ˆ°‰•á•ÕÑ¥½¸µÍ•…É µµ•Ñ¡½ˆ°‰•á•ÕÑ¥½¸µÁ…É…±±•°µÝ½É­•ÉÌˆ°‰É…¥‘}‰Õ™™Ìˆ°‰‘•Í¥¸µÁ¤µÁÉ•Ù¥•Üˆ°‰™½½ˆ°‰Á½Ñ¥½¸ˆ°‰…Õµ•¹Ñ…Ñ¥½¸ˆ°‰‘¥…µ½¹ˆ°‰½µ¹¥Õ´ˆ°(€€€€‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ°‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ°(€€€€‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ°‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ°(€€€€‰½ÁÑ¥µ¥é•Èµ½¥°µ•¹…‰±•ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µÕÍ”µµ½‘”ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µ±½…‘½ÕÐˆ°(€€€€‰½ÁÑ¥µ¥é•Èµ½¥°µµ…¥¸µ¥ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µ½™˜µ¥ˆ°‰½¥±}µ…¥¸ˆ°‰½¥±}½™˜ˆ°(€€€€‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄˆ°‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈˆ°(€€€€‰Í•…Í½¹}•¹¡…¹Ñ}½Ñ¡•Èˆ°¸¸¹l‰•¹Øµ•¹¡…¹Ðµ¡•±´ˆ°‰•¹Øµ•¹¡…¹Ðµ¹•¬ˆ°‰•¹Øµ•¹¡…¹ÐµÍ¡½Õ±‘•ÉÌˆ°(€€€€€€‰•¹Øµ•¹¡…¹Ðµ‰…¬ˆ°‰•¹Øµ•¹¡…¹Ðµ¡•ÍÐˆ°‰•¹Øµ•¹¡…¹ÐµÝÉ¥ÍÑÌˆ°(€€€€€€‰•¹Øµ•¹¡…¹Ðµ¡…¹‘Ìˆ°‰•¹Øµ•¹¡…¹ÐµÝ…¥ÍÐˆ°‰•¹Øµ•¹¡…¹Ðµ±•Ìˆ°(€€€€€€‰•¹Øµ•¹¡…¹Ðµ‰½½ÑÌˆ°‰•¹Øµ•¹¡…¹ÐµÝ•…Á½¸ˆ°‰•¹Øµ•¹¡…¹Ðµ½™™¡…¹‰t°(€€€€‰‘­}ÉÕ¹•}µ…¥¸ˆ°‰‘­}ÉÕ¹•}½™˜ˆ(€t¤ì(€½¹ÍÐ•‘¥Ñ•‘UÍ•É¡½¥”õ•Ù•¹Ðôùì(€€€½¹ÍÐÑ…É•Ðõ•Ù•¹Ð¹Ñ…É•Ðì(€€€¥˜¡É•ÍÕ±Ñ	½Õ¹‘%¹ÁÕÑ%‘Ì¹¡…Ì¡Ñ…É•Ðü¹¥¤ñð(€€€€€€Ñ…É•Ðü¹±½Í•ÍÐü¸ ˆ¹•…ÈµÉ½Üˆ¤¥É•™É•Í¡á…Ñ¹¡…¹ÑÙ…¥±…‰¥±¥Ñä ¤ì(€€€¥˜¡ÍÑ…Ñ”¹Í•ÍÍ¥½¸€˜˜€¡É•ÍÕ±Ñ	½Õ¹‘%¹ÁÕÑ%‘Ì¹¡…Ì¡Ñ…É•Ðü¹¥¤ñð(€€€€€€Ñ…É•Ðü¹±½Í•ÍÐü¸ ˆ¹•…ÈµÉ½Üˆ¤¤¥ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€€€¥˜¡ÍÑ…Ñ”¹±…ÍÑUÍ•É	±½­•È€˜˜€¡É•ÍÕ±Ñ	½Õ¹‘%¹ÁÕÑ%‘Ì¹¡…Ì¡Ñ…É•Ðü¹¥¥ñð(€€€€€€Ñ…É•Ðü¹±½Í•ÍÐü¸ ˆ¹•…ÈµÉ½Üˆ¤¤¥ì(€€€€€±•…ÉUÍ•É	±½­•È ¤í‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€€€ô(€ôì(€™½È¡½¹ÍÐ¹…µ”½˜l‰¥¹ÁÕÐˆ°‰¡…¹”‰t¤(€€€€ ‰½ÁÑ¥µ¥é•Èµ™½É´ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È¡¹…µ”±•‘¥Ñ•‘UÍ•É¡½¥”¤ì(€™½È¡½¹ÍÐ¥½˜l‰‰¥¹…Éäˆ°‰É•Ù¥Í¥½¸ˆ°‰ÍÑ…Ñ¥}…¡”ˆ°‰Í•…Í½¸µ…µ”µ‰Õ¥±‰t¤(€€€€¡¥¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôùì(€€€€€¥˜¡ÍÑ…Ñ”¹±…ÍÑUÍ•É	±½­•È¥í±•…ÉUÍ•É	±½­•È ¤í‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤íô(€€€€€¥˜¡¥ôôô‰‰¥¹…Éä‰ññ¥ôôô‰É•Ù¥Í¥½¸ˆ¥ÍÑ…Ñ”¹Í¥µ	Õ¥±‘=‰Í•ÉÙ…Ñ¥½¸õ¹Õ±°ì(€€€€€¥˜¡¥ôôô‰É•Ù¥Í¥½¸ˆ¥Íå¹A…É…±±•±I•Ù¥Í¥½¹Ù…¥±…‰¥±¥Ñä ¤ì(€€€€€¥˜¡¥ôôô‰É•Ù¥Í¥½¸‰ññ¥ôôô‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥íÍ•…Í½¹5½‘Õ±•I•…‘M•ÅÕ•¹”¬¬íÉ•¹‘•ÉM•…Í½¹5½‘Õ±•Ì ¤íô(€€€€€¥˜¡¥„ôô‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ÍÑ…Ñ”¹Í¥µ½¹¹•Ñ¥½¹=‰Í•ÉÙ…Ñ¥½¸õ¹Õ±°ì(€€€€€¥˜¡¥„ôô‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¤(€€€€€€€€ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€€€‰M¥µƒ²“²‚W²vÐƒ®ÎªÊ÷®BC²*×®.#®.¸ƒ²‚²z—®BpƒªâÃ²†Ðƒ²“²‚W²v ƒ²rƒ²ž®Bc®¦Àƒ² ƒªÂK²v ƒ¶fW²vã
ß²‚²z”ƒ²‚²z®.#®.¸ˆì(€€€€€¥˜¡ÍÑ…Ñ”¹Í•ÍÍ¥½¸¥ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€€€€€ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤ì(€€€ô¤ì(€€ ‰Í¥µŒµ½¹¹•Ñ¥½¸µ½¹™¥É´µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ°(€€€€ ¤ôùÝ¥Ñ¡	ÕÍä¡½¹™¥ÉµM¥µ½¹¹•Ñ¥½¸¤¤ì(€€ ‰Í•…Í½¸µ‰Õ¥±µÉ•µ•‘äµ…Ñ¥½¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±Á•É™½ÉµM•…Í½¹	Õ¥±‘I•½Ù•Éä¤ì(€€ ‰½ÁÑ¥µ¥é•Èµ½¥°µ•¹…‰±•ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…ÁÁ±å=¥±UÍ•Q½±”¤¤ì(€€ ‰½ÁÑ¥µ¥é•Èµ½¥°µÕÍ”µµ½‘”ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€¥˜¡ÍÑ…Ñ”¹‰ÕÍåññÍÑ…Ñ”¹ÉÕ¹¹¥¹œ¥íÍå¹=¥±UÍ•Q½±” ¤íÉ•ÑÕÉ¸íô(€€€½¹ÍÐÍ•±•Ñ¥½¸ô ‰½ÁÑ¥µ¥é•Èµ½¥°µÕÍ”µµ½‘”ˆ¤¹Ù…±Õ”ì(€€€¥˜¡Í•±•Ñ¥½¸„ôô‰ÕÍ”ˆ˜™Í•±•Ñ¥½¸„ôô‰½™˜ˆ¥ì(€€€€€Íå¹=¥±UÍ•Q½±” ¤íÉ•ÑÕÉ¸ì(€€€ô(€€€€ ‰½ÁÑ¥µ¥é•Èµ½¥°µ•¹…‰±•ˆ¤¹¡•­•õÍ•±•Ñ¥½¸ôôô‰ÕÍ”ˆì(€€€€¼¼á¥ÍÑ¥¹œ½¥°½Ý¹•ÉÍ¡¥À½Í•±•Ñ¥½¸½¥¹ÍÑ…±±…Ñ¥½¸¡•­ÌÉ•µ…¥¸…ÕÑ¡½É¥Ñ…Ñ¥Ù”¸(€€€Ý¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€€€ÑÉåí…Ý…¥Ð…ÁÁ±å=¥±UÍ•Q½±” ¤íõ™¥¹…±±åì(€€€€€€€É•¹‘•É=¥±AÉ•Á…É…Ñ¥½¹¡½¥•Ì¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¤íÉ•¹‘•ÉY•É¥™¥•‘•µ¡½¥•Ì ¤ì(€€€€€ô(€€€ô¤ì(€ô¤ì(€€ ‰•ÅÕ¥Áµ•¹ÐµÉ•™É•Í µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡ÕÁ‘…Ñ•Y¥Í¥‰±•ÅÕ¥Áµ•¹Ñ¡½¥•Ì¤¤ì(€€ ‰•ÅÕ¥Áµ•¹Ðµ‘¥…¹½ÍÑ¥Œµ½Áäˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±½ÁåÅÕ¥Áµ•¹Ñ¥…¹½ÍÑ¥Œ¤ì(€€ ‰•ÅÕ¥Áµ•¹ÐµÁÉ•Á…É”µ‰Ñ¸ˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÁÉ•Á…É•ÅÕ¥Áµ•¹ÑÉ½µMÑ•À ¤¤ì(€€ ‰ÕÍ•ÈµÕ¥‘”µ…Ñ¥½¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±™½±±½ÝUÍ•ÉÕ¥‘”¤ì(€€ ‰•ÅÕ¥Áµ•¹ÐµÑÉ¥¹­•ÐµÍ•…É ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôù‘É…Ý%¹±¥¹•ÅÕ¥Áµ•¹Ð ‰ÑÉ¥¹­•Ðˆ¤¤ì(€€ ‰•ÅÕ¥Áµ•¹ÐµÍÁ•¥…°µÍ•…É ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôù‘É…Ý%¹±¥¹•ÅÕ¥Áµ•¹Ð ‰ÍÁ•¥…°ˆ¤¤ì(€™½È¡½¹ÍÐ­¥¹½˜l‰ÑÉ¥¹­•Ðˆ°‰ÍÁ•¥…°‰t¥ì(€€€€ ‰•ÅÕ¥Áµ•¹Ð´ˆ­­¥¹¬ˆµ…Ù…¥±…‰±”ˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±•Ù•¹Ðôùì(€€€€€½¹ÍÐˆõ•Ù•¹Ð¹ÕÉÉ•¹ÑQ…É•Ðíˆ¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µÁÉ•ÍÍ•ˆ±MÑÉ¥¹œ¡ˆ¹•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µÁÉ•ÍÍ•ˆ¤„ôô‰ÑÉÕ”ˆ¤¤ì(€€€€€¥˜¡•ÅÕ¥Áµ•¹ÑAÉ•Ù¥•ÝÑ¥Ù”¥±½Í•ÅÕ¥Áµ•¹ÑAÉ•Ù¥•Ü¡•ÅÕ¥Áµ•¹ÑAÉ•Ù¥•ÝÑ¥Ù”¹…É¤ì(€€€€€‘•Í¥¹¥±Ñ•ÉÅÕ¥Áµ•¹ÑÙ…¥±…‰¥±¥Ñä¡­¥¹¤ì(€€€ô¤ì(€ô(€™½È¡½¹ÍÐ±…Õ¹ ½˜‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½É±° ‰m‘…Ñ„µ•ÅÕ¥ÀµÍ•±•Ñtˆ¤¤(€€€±…Õ¹ ¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôù½Á•¹ÅÕ¥Áµ•¹ÑA¥­•È (€€€€€€¡±…Õ¹ ¹‘…Ñ…Í•Ð¹•ÅÕ¥ÁM•±•Ð¤±±…Õ¹ ¤¤ì(€€ ‰•ÅÕ¥Áµ•¹Ðµ‘¥…±½œµ±½Í”ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±±½Í•ÅÕ¥Áµ•¹Ñ¥…±½œ¤ì(€€ ‰•ÅÕ¥Áµ•¹Ðµ‘¥…±½œµ±•…Èˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùì(€€€¥˜ …•ÅÕ¥Áµ•¹Ñ¥…±½Q…É•Ð¥É•ÑÕÉ¸ì(€€€•ÅÕ¥Áµ•¹Ñ¥…±½Q…É•Ð¹Ù…±Õ”ôˆˆì(€€€•ÅÕ¥Áµ•¹Ñ¥…±½Q…É•Ð¹‘¥ÍÁ…Ñ¡Ù•¹Ð¡¹•ÜÙ•¹Ð ‰¡…¹”ˆ±í‰Õ‰‰±•ÌéÑÉÕ•ô¤¤ì(€€€É•™É•Í¡ÅÕ¥Áµ•¹ÑM•±•Ñ¥½¹U$ ¤íÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€€€±½Í•ÅÕ¥Áµ•¹Ñ¥…±½œ ¤ì(€ô¤ì(€€ ‰•ÅÕ¥Áµ•¹ÐµÍ•…É ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôùÉ•¹‘•ÉÅÕ¥Áµ•¹Ñ…±±•Éä¡™¥•± ‰•ÅÕ¥Áµ•¹ÐµÍ•…É ˆ¤¤¤ì(€€ ‰•ÅÕ¥Áµ•¹Ðµ‘¥…±½œˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±½Í”ˆ° ¤ôùì(€€€•ÅÕ¥Áµ•¹Ñ¥…±½Q…É•Ðõ¹Õ±°í•ÅÕ¥Áµ•¹Ñ¥…±½=Á•¹•Èõ¹Õ±°ì(€ô¤ì(€™½È¡½¹ÍÐ¥½˜l‰ÑÉ¥¹­•ÐÄˆ°‰ÑÉ¥¹­•ÐÈ‰t¤(€€€€¡¥¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€€€É•™É•Í¡ÅÕ¥Áµ•¹ÑM•±•Ñ¥½¹U$ ¤ì(€€€€€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€€€ô¤ì(€™½È¡½¹ÍÐ‰ÕÑÑ½¸½˜‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½É±° ‰m‘…Ñ„µÙ¥•Ýtˆ¤¤(€€€‰ÕÑÑ½¸¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùì(€€€€€¥˜¡‰ÕÑÑ½¸¹‘…Ñ…Í•Ð¹Ù¥•Üôôô‰Í•ÑÑ¥¹Ìˆ¥Õ¥‘•M•ÑÑ¥¹Í%¹Ñ•¹Ðô‰Í•…Í½¸ˆì(€€€€€ÍÝ¥Ñ¡Y¥•Ü¡‰ÕÑÑ½¸¹‘…Ñ…Í•Ð¹Ù¥•Ü¤ì(€€€ô¤ì(€€ ‰É••¹ÐµÍ•ÍÍ¥½¸µ¥ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤¤ì(€€ ‰µ…¹Õ…°µÐµµ½‘”ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€ÕÁ‘…Ñ•5…¹Õ…±Q5½‘” ¤ì(€€€€¼¼Q¡”±½…°±¥ÍÐ…±É•…‘ä½Ý¹Ì‰½Ñ ÑÉ…­Ì¸I•™¥±Ñ•ÈÝ¥Ñ¡½ÕÐ…¹½Ñ¡•ÈP¸(€€€¥˜¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¥É•¹‘•É%¹ÍÑ…±±•‘±…Í­¡½¥•Ì¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¤ì(€ô¤ì(€™½È¡½¹ÍÐ¥½˜l‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄˆ°‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈˆ°(€€€€€€€€€€€€€€€€€€€‰Í•…Í½¹}•¹¡…¹Ñ}½Ñ¡•Èˆ°¸¸¹l‰•¹Øµ•¹¡…¹Ðµ¡•±´ˆ°‰•¹Øµ•¹¡…¹Ðµ¹•¬ˆ°‰•¹Øµ•¹¡…¹ÐµÍ¡½Õ±‘•ÉÌˆ°(€€€€€€‰•¹Øµ•¹¡…¹Ðµ‰…¬ˆ°‰•¹Øµ•¹¡…¹Ðµ¡•ÍÐˆ°‰•¹Øµ•¹¡…¹ÐµÝÉ¥ÍÑÌˆ°(€€€€€€‰•¹Øµ•¹¡…¹Ðµ¡…¹‘Ìˆ°‰•¹Øµ•¹¡…¹ÐµÝ…¥ÍÐˆ°‰•¹Øµ•¹¡…¹Ðµ±•Ìˆ°(€€€€€€‰•¹Øµ•¹¡…¹Ðµ‰½½ÑÌˆ°‰•¹Øµ•¹¡…¹ÐµÝ•…Á½¸ˆ°‰•¹Øµ•¹¡…¹Ðµ½™™¡…¹‰ut¤(€€€€¡¥¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôø(€€€€€Íå¹¡É½¹¥é•%¹ÍÑ…±±•‘¹¡…¹Ñ¡½¥”¡¥¤¤ì(€€ ‰™¥¹…±}Pˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ±ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü¤ì(€€¼¼Ù•É¥™¥•P¥ÌÍ½Á•Ñ¼Ñ¡”•á…ÐÕÍ•È¡½¥•Ì¸¹ä!5X½Ý¹•ÉÍ¡¥À(€€¼¼¡…¹”¥¹Ù…±¥‘…Ñ•Ì¥ÑÌÙ¥ÍÕ…°ÁÉ•Ù¥•Ü°¹•Ù•È©ÕÍÐÑ¡”‰…­•¹…¡”­•ä¸(€™½È¡½¹ÍÐ¥½˜l‰¥±•Ù•°ˆ°‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ°‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ°(€€€€‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ°‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µ±½…‘½ÕÐˆ°(€€€€‰½ÁÑ¥µ¥é•Èµ½¥°µµ…¥¸µ¥ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µ½™˜µ¥ˆ°‰½¥±}µ…¥¸ˆ°‰½¥±}½™˜ˆ°(€€€€‰ÍÁ•Œˆ°‰ÑÉ¥¹­•ÐÄˆ°‰ÑÉ¥¹­•ÐÈˆ°‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄˆ°(€€€€‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈˆ°‰Í•…Í½¹}•¹¡…¹Ñ}½Ñ¡•Èˆ°‰‘¥…µ½¹ˆ°‰½µ¹¥Õ´‰t¤(€€€€¡¥¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü¤ì(€™½È¡½¹ÍÐÉ½ÕÀ½˜l‰ÍÁ•¥…°µÉ½ÝÌˆ°‰É…™Ñ•µÉ½ÝÌ‰t¤(€€€€¡É½ÕÀ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€€€ÕÁ‘…Ñ•	Õ‘•ÑAÉ•Ù¥•Ü ¤ì(€€€€€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€€€ô¤ì(((€€ ‰Í¥µŒµ…ÕÑ¼µÁÉ•Á…É”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…ÕÑ½AÉ•Á…É•M¥µŒ¤¤ì(€€ ‰Í¥µŒµ¡•¬µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùì(€€€€¼¼Ý¥Ñ¡	ÕÍä½Ñ¡•ÉÝ¥Í”Í¥±•¹Ñ±ä‘É½ÁÌ„±¥¬Ý¡¥±”…¹½Ñ¡•È½Á•É…Ñ¥½¸ÉÕ¹Ì¸(€€€¥˜¡ÍÑ…Ñ”¹‰ÕÍä¥ì(€€€€€€ ‰Í¥µŒµÕÁ‘…Ñ”µ…¹‘¥‘…Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹®.“®–àƒ²jS²Ê·²vƒ²Êc®š°ƒ²’G²z®.#®.¸ƒ²f®Ž3®Bpƒ®JƒªÎ×².tƒ²^®6Ã²vÓ¶*àƒ¶fW²vã²vƒ®.“².pƒ®"3®~³²Žó²ã²jP¸ˆì(€€€€€É•ÑÕÉ¸ì(€€€ô(€€€É•ÑÕÉ¸Ý¥Ñ¡	ÕÍä¡¡•­M¥µUÁ‘…Ñ•È¤ì(€ô¤ì(€€ ‰Í¥µŒµ¥¹ÍÑ…±°µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡¥¹ÍÑ…±±M¥µUÁ‘…Ñ•È¤¤ì(€€ ‰Í¥µŒµ¥¹ÍÑ…±°µ±½…°µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡¥¹ÍÑ…±±1½…±M¥µUÁ‘…Ñ•È¤¤ì(€€ ‰Í¥µŒµ¥¹ÍÑ…±°µÍ•±˜µ‰Õ¥±Ðµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡¥¹ÍÑ…±±M•±™	Õ¥±ÑM¥µUÁ‘…Ñ•È¤¤ì(€€ ‰Í¥µŒµÉ½±±‰…¬µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡É½±±‰…­M¥µUÁ‘…Ñ•È¤¤ì(€‰¥¹‘Q…±•¹ÑAÉ½™¥±”ÄäÌ ¤ì(€€ ‰Í•…Í½¸µ‰Õ¥±µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡ÁÉ•Á…É•M•…Í½¹É½µM•ÑÑ¥¹Ì¤¤ì(€€ ‰Í•…Í½¸µ‘¥…¹½ÍÑ¥Œµ½Áäµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±½ÁåM•…Í½¹	Õ¥±‘¥…¹½ÍÑ¥Œ¤ì(€€ ‰½ÁÑ¥µ¥é•Èµ‘¥…¹½ÍÑ¥Œµ½Áäµ‰Ñ¸ˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±½Áå=ÁÑ¥µ¥é•É¥…¹½ÍÑ¥Œ¤ì(€€ ‰ÕÍ•ÈµÙ…É¥…¹ÐµÁÉ•Á…É”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡ÁÉ•Á…É•M•±•Ñ•‘¹Ù¥É½¹µ•¹ÑÉ½µM•ÑÑ¥¹Ì°‰•¹Ù¥É½¹µ•¹Ðˆ¤¤ì(€™½È¡½¹ÍÐ¥½˜l‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ°‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥‰t¤(€€€€¡¥¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôùì(€€€€€ÕÁ‘…Ñ•M•…Í½¹M½­•Ñ	É•…­‘½Ý¸ ¤ì(€€€€€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€€€ô¤ì(€€ ‰Í•…Í½¸µÙ•É¥™¥•µÍÁ•¥…°µ•´ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡¡½½Í•Y•É¥™¥•‘•´¤¤ì(€™½È¡½¹ÍÐ¥½˜l‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ°‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ°(€€€€‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µ±½…‘½ÕÐˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µÕÍ”µµ½‘”ˆ°‰ÍÁ•Œ‰t¤(€€€€¡¥¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±É•¹‘•ÉY•É¥™¥•‘•µ¡½¥•Ì¤ì(€ÕÁ‘…Ñ•M•…Í½¹M½­•Ñ	É•…­‘½Ý¸ ¤ì(€€ ‰Í½ÕÉ”µÉ•‘•¹Ñ¥…±ÌµÍ…Ù”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡Í…Ù•M½ÕÉ•É•‘•¹Ñ¥…±Ì¤¤ì(€€ ‰Í½ÕÉ”µÉ•‘•¹Ñ¥…±Ìµ±•…Èµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡±•…ÉM½ÕÉ•É•‘•¹Ñ¥…±Ì¤¤ì(€€ ‰Í•…Í½¸µÙ•É¥™¥•µ™¨µ‘¥…¹½ÍÑ¥Œµ½Áäˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±½ÁåY•É¥™¥•‘©½±±¥Í¥½¹¥…¹½ÍÑ¥Œ¤ì(€€ ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€€ ‰Í•…Í½¸µÙ•É¥™¥•µ‰Õ‘•Ðˆ¤¹Ù…±Õ”ôˆˆì(€€€…Ý…¥Ð¡½½Í•%¹ÍÑ…±±•‘±…Í¬ ¤ì(€ô¤¤ì(€€ ‰Í•…Í½¸µÙ•É¥™¥•µ‰Õ‘•Ðˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€½¹ÍÐÍ¡„õ™¥•± ‰Í•…Í½¸µÙ•É¥™¥•µ‰Õ‘•Ðˆ¤ì(€€€½¹ÍÐ•á…ÐõÍÑ…Ñ”¹Ù•É¥™¥•‘	…Í•±…Í­%¹ÍÑ…±±Ì¹™¥¹¡¥Ñ•´ôø(€€€€€¥Ñ•´¹¥¹ÍÑ…±±•‘}µ…¹¥™•ÍÑ}Í¡„ÈÔØôôõÍ¡„¤ì(€€€¥˜ …•á…Ð¥É•ÑÕÉ¸ì(€€€€ ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ¤¹Ù…±Õ”õMÑÉ¥¹œ¡•á…Ð¹™±…Í­}¥Ñ•µ}¥¤ì(€€€…Ý…¥Ð¡½½Í•%¹ÍÑ…±±•‘±…Í¬ ¤ì(€ô¤¤ì(€€ ‰…Õµ•¹Ñ…Ñ¥½¸µÑ½±”ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€½¹ÍÐ¹½‘”ô ‰…Õµ•¹Ñ…Ñ¥½¸ˆ¤ì(€€€¥˜ „ ‰…Õµ•¹Ñ…Ñ¥½¸µÑ½±”ˆ¤¹¡•­•¥¹½‘”¹Ù…±Õ”ô‰Í½ÕÉ•}‘•™…Õ±Ðˆì(€€€•±Í”ì(€€€€€½¹ÍÐ½ÁÑ¥½¹ÌõÉÉ…ä¹™É½´¡¹½‘”¹½ÁÑ¥½¹Ì¤¹™¥±Ñ•È¡¼ôù¼¹Ù…±Õ”˜™¼¹Ù…±Õ”„ôô‰Í½ÕÉ•}‘•™…Õ±Ðˆ˜˜…¼¹‘¥Í…‰±•˜™¼¹‘…Ñ…Í•Ðü¹¡¥ÍÑ½É¥Œ„ôô‰ÑÉÕ”ˆ¤ì(€€€€€¥˜¡½ÁÑ¥½¹Ì¹±•¹Ñ ôôôÄ¥¹½‘”¹Ù…±Õ”õ½ÁÑ¥½¹ÍlÁt¹Ù…±Õ”ì(€€€€€•±Í”¥˜¡½ÁÑ¥½¹Ì¹±•¹Ñ øÄ¥ì ‰…Õµ•¹Ñ…Ñ¥½¸µ¡½¥”µ™¥•±ˆ¤¹¡¥‘‘•¸õ™…±Í”í¹½‘”¹™½ÕÌ ¤íô(€€€ô(€€€¹½‘”¹‘¥ÍÁ…Ñ¡Ù•¹Ð¡¹•ÜÙ•¹Ð ‰¡…¹”ˆ±í‰Õ‰‰±•ÌéÑÉÕ•ô¤¤ì(€€€Íå¹Õµ•¹Ñ…Ñ¥½¹Q½±” ¤ì(€ô¤ì(€€ ‰…Õµ•¹Ñ…Ñ¥½¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±Íå¹Õµ•¹Ñ…Ñ¥½¹Q½±”¤ì(€™½È¡½¹ÍÐ¹…µ”½˜l‰™½½ˆ°‰Á½Ñ¥½¸‰t¤(€€€€¡¹…µ”¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€€€ÍÑ…Ñ”¹½ÁÑ¥½¹…±ÕÑ½m¹…µ•tõ™…±Í”ì(€€€€€É•™É•Í¡•™…Õ±Ñ½¹ÍÕµ…‰±•MÕµµ…É¥•Ì ¤ì(€€€ô¤ì(€€ ‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôùì(€€€ÍÑ…Ñ”¹…ÕÑ½Ñ¥Ù•±…Í­%õ¹Õ±°ì(€€€€ ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ¤¹Ù…±Õ”ôˆˆì(€€€€ ‰Í•…Í½¸µÙ•É¥™¥•µ‰Õ‘•Ðˆ¤¹Ù…±Õ”ôˆˆì(€€€ÍÑ…Ñ”¹Ù•É¥™¥•‘á¥ÍÑ¥¹	Õ‘•Ðõ¹Õ±°ì(€€€É•™É•Í¡•™…Õ±Ñ½¹ÍÕµ…‰±•MÕµµ…É¥•Ì ¤ì(€€€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€ô¤ì(€™½È¡½¹ÍÐ¡…¹½˜l‰µ…¥¸ˆ°‰½™˜‰t¤(€€€€ ‰½¥°µÁÉ•Á…É…Ñ¥½¸´ˆ­¡…¹¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€€€¥˜ …ÍÑ…Ñ”¹‰ÕÍä˜˜…ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ¥ì(€€€€€€€¥˜¡¡…¹ôôô‰µ…¥¸ˆ˜™™¥•± ‰½¥°µÁÉ•Á…É…Ñ¥½¸µµ…¥¸ˆ¤ôôô‰½™˜ˆ¥ì(€€€€€€€€€€ ‰½ÁÑ¥µ¥é•Èµ½¥°µ•¹…‰±•ˆ¤¹¡•­•õ™…±Í”ì(€€€€€€€€€Ý¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€€€€€€€€€ÑÉåí…Ý…¥Ð…ÁÁ±å=¥±UÍ•Q½±” ¤íõ™¥¹…±±åì(€€€€€€€€€€€€€É•¹‘•É=¥±AÉ•Á…É…Ñ¥½¹¡½¥•Ì¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¤íÉ•¹‘•ÉY•É¥™¥•‘•µ¡½¥•Ì ¤ì(€€€€€€€€€€€ô(€€€€€€€€€ô¤ì(€€€€€€€€€É•ÑÕÉ¸ì(€€€€€€€ô(€€€€€€€¡½½Í•=¥±AÉ•Á…É…Ñ¥½¹…¹‘¥‘…Ñ”¡¡…¹¤íÉ•¹‘•É=¥±AÉ•Á…É…Ñ¥½¹¡½¥•Ì¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¤ì(€€€€€€€É•¹‘•ÉY•É¥™¥•‘•µ¡½¥•Ì ¤ì(€€€€€ô(€€€ô¤ì(€€ ‰½ÁÑ¥µ¥é•Èµ½¥°µ±½…‘½ÕÐˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€ÍÑ…Ñ”¹½¥±M•±•Ñ¥½¹Q½Õ¡•õÑÉÕ”ì(€€€¡½½Í•%¹ÍÑ…±±•‘=¥±1½…‘½ÕÐ ¤ì(€€€ÑÉåí…Ý…¥Ð‰¥¹‘U¹¥ÅÕ•%¹ÍÑ…±±•‘=¥±Y…É¥…¹Ð ¤íõ™¥¹…±±åíÉ•¹‘•ÉY•É¥™¥•‘•µ¡½¥•Ì ¤íô(€ô¤¤ì(€€¼¼Q¡”½¹”Ù•É¥™¥•½¥°±½…‘½ÕÐµ…ä…±É•…‘ä‰”ÁÉ•Í•±•Ñ•‰äÑ¡”‘•™…Õ±Ð(€€¼¼½¥°¥¹Ñ•¹Ð°¥¸Ý¡¥ …Í”Ñ¡”M1P¡…¹”¡…¹‘±•ÈÝ¥±°¹•Ù•È™¥É”¸(€€ ‰½ÁÑ¥µ¥é•Èµ½¥°µ…ÁÁ±äµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€ÍÑ…Ñ”¹½¥±M•±•Ñ¥½¹Q½Õ¡•õÑÉÕ”ì(€€€¡½½Í•%¹ÍÑ…±±•‘=¥±1½…‘½ÕÐ ¤ì(€€€ÑÉåí…Ý…¥Ð‰¥¹‘U¹¥ÅÕ•%¹ÍÑ…±±•‘=¥±Y…É¥…¹Ð ¤íõ™¥¹…±±åíÉ•¹‘•ÉY•É¥™¥•‘•µ¡½¥•Ì ¤íô(€ô¤¤ì(€™½È¡½¹ÍÐm¡•¬±¥‘t½˜ml‰½¥±}µ…¥¸ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µµ…¥¸µ¥‰t°(€€€€€€€€€€€€€€€€€€€€€€€€€€l‰½¥±}½™˜ˆ°‰½ÁÑ¥µ¥é•Èµ½¥°µ½™˜µ¥‰ut¤ì(€€€€¡¡•¬¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€€€ÍÑ…Ñ”¹½¥±M•±•Ñ¥½¹Q½Õ¡•õÑÉÕ”ì(€€€€€½¥±UÍ•%¹Ñ•¹Ðô ‰½¥±}µ…¥¸ˆ¤¹¡•­•‘ñð ‰½¥±}½™˜ˆ¤¹¡•­•ì(€€€€€Íå¹=¥±UÍ•Q½±” ¤ì(€€€€€€ ‰½ÁÑ¥µ¥é•Èµ½¥°µ±½…‘½ÕÐˆ¤¹Ù…±Õ”ôˆˆì(€€€€€¥˜ „¡¡•¬¤¹¡•­•¤¡¥¤¹Ù…±Õ”ôˆˆì(€€€€€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€€€ô¤ì(€€€€¡¥¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôùì(€€€€€ÍÑ…Ñ”¹½¥±M•±•Ñ¥½¹Q½Õ¡•õÑÉÕ”ì(€€€€€€ ‰½ÁÑ¥µ¥é•Èµ½¥°µ±½…‘½ÕÐˆ¤¹Ù…±Õ”ôˆˆì(€€€€€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€€€ô¤ì(€ô(€€ ‰±…ÍÌµ¡½¥”ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€Á½ÁÕ±…Ñ•MÁ•¥…±¥é…Ñ¥½¹Í½É±…ÍÌ¡™¥•± ‰±…ÍÌµ¡½¥”ˆ¤¤ì(€€€½¹ÍÐÍ•±•Ñ•õÍÑ…Ñ”¹‘•™…Õ±ÑÌ¹™¥¹¡ôù¹±…ÍÌ¬ˆ¼ˆ­¹ÍÁ•Œôôõ™¥•± ‰ÍÁ•Œˆ¤¤ì(€€€½¹ÍÐ‘•™…Õ±Ñ=¥±¡½Í•¸õÍ•±•Ñ•ý™¥±±•™…Õ±Ð¡Í•±•Ñ•±íÁÉ•Í•ÉÙ•M•¹…É¥¼éÑÉÕ•ô¤é™…±Í”ì(€€€‘É…Ý±…ÍÍMÁ•Q¥±•Ì ¤ì(€€€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€€€¥˜¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¥É•ÑÕÉ¸Ý¥Ñ¡	ÕÍä  ¤ôùÉ•™É•Í¡¡…É…Ñ•É½¹ÍÕµ…‰±•Ì¡‘•™…Õ±Ñ=¥±¡½Í•¸¤¤ì(€ô¤ì(€€ ‰ÍÁ•Œˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€½¹ÍÐÍ•±•Ñ•õÍÑ…Ñ”¹‘•™…Õ±ÑÌ¹™¥¹¡ôù¹±…ÍÌ¬ˆ¼ˆ­¹ÍÁ•Œôôõ™¥•± ‰ÍÁ•Œˆ¤¤ì(€€€½¹ÍÐ‘•™…Õ±Ñ=¥±¡½Í•¸õÍ•±•Ñ•ý™¥±±•™…Õ±Ð¡Í•±•Ñ•±íÁÉ•Í•ÉÙ•M•¹…É¥¼éÑÉÕ•ô¤é™…±Í”ì(€€€‘É…Ý±…ÍÍMÁ•Q¥±•Ì ¤ì(€€€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€€€¥˜¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¥É•ÑÕÉ¸Ý¥Ñ¡	ÕÍä  ¤ôùÉ•™É•Í¡¡…É…Ñ•É½¹ÍÕµ…‰±•Ì¡‘•™…Õ±Ñ=¥±¡½Í•¸¤¤ì(€ô¤ì(€€ ‰É…”ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôù‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤¤ì(€€ ‰¥±•Ù•°ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôùì(€€€ÍÑ…Ñ”¹ÕÍ•ÉQ…É•Ñ%±•Ù•±5…¹Õ…±=Ù•ÉÉ¥‘”õÑÉÕ”ì(€€€Íå¹M•…Í½¹Q…É•Ñ%±•Ù•° ¤ì(€€€€¼¼‘¥Ñ¥¹œ„Ñ…É•Ð‘½•Ì¹½Ð‘•±•Ñ”Ñ¡”ÕÍ•ÈÌÍ…µ”µ‰Õ¥±¡½¥•Ì¸(€€€€¼¼Q¡•Í”…É”Í•±•Ñ¥½¸‘É…™ÑÌÕ¹Ñ¥°Ñ¡”•á…Ð¹•ÜÁÉ½™¥±”½…Ñ…±½Õ”¥Ì(€€€€¼¼‰½Õ¹‰äÁÉ•Á…É…Ñ¥½¸¸¸½±±•Ù•°ÍÑ¥±°…¹¹½Ð…ÕÑ¡½É¥é”‰Õ¥±‘I•ÅÕ•ÍÐ¸(€€€ÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹I•ÅÕ•ÍÑÁ½ ¬¬ì(€€€½¹ÍÐ‰Õ¥±õ™¥•± ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¥ññÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”ì(€€€¥˜ …‰Õ¥±‘ññÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹…Ñ…±½M½Á”ü¹‰Õ¥±„ôõ‰Õ¥±¤(€€€€€É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡¹Õ±°¤ì(€€€•±Í”É•™É•Í¡•™…Õ±Ñ½¹ÍÕµ…‰±•MÕµµ…É¥•Ì ¤ì(€€€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€ô¤ì(€€ ‰¥±•Ù•°ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±Í¡½ÝI•ÁÉ•Í•¹Ñ…Ñ¥Ù•M½Á”¤ì(€€ ‰¥±•Ù•°ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡É•™É•Í¡%¹ÍÑ…±±•‘=¥±1½…‘½ÕÑÌ¤¤ì(€€ ‰Í•…Í½¸µÑ…É•Ðµ¥±•Ù•°ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôùì(€€€€¼¼¸•áÁ±¥¥Ð½µµ½¸µ±•Ù•°½Ù•ÉÉ¥‘”É•µ…¥¹Ì¥¹‘•Á•¹‘•¹Ð½˜Ñ¡”ÕÍ•ÈÉÕ¸¸(€€€ÍÑ…Ñ”¹Í•…Í½¹	Õ¥±‘Q…É•Ñ5…¹Õ…±=Ù•ÉÉ¥‘”õÑÉÕ”ì(€ô¤ì(€€ ‰Í•…Í½¸µÑ…É•Ðµ¥±•Ù•°ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€€¼¼‘Ù…¹•½µµ½¸±•Ù•°¥Ì¥¹‘•Á•¹‘•¹Ð½˜Ñ¡”ÕÍ•ÈÌ…ÑÕ…°ÉÕ¸±•Ù•°¸(€€€€¼¼¼¹½ÐÉ”µÉ•…Ñ¡…ÐÕ¹¡…¹•ÕÍ•ÈÌ½(½<±¥ÍÐ½ÈÉ•‰¥¹¥ÑÌ•…È¸(€€€ÍÑ…Ñ”¹Í•…Í½¹	Õ¥±‘Q…É•Ñ5…¹Õ…±=Ù•ÉÉ¥‘”õÑÉÕ”ì(€ô¤ì(€€ ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôùì(€€€€¼¼µ…¹Õ…°•‘¥ÐÍÕÁ•ÉÍ•‘•ÌÑ¡”•…É±¥•È…ÕÑ¼µ‘¥Í½Ù•É•Í•…Í½¸‰¥¹‘¥¹œ¸(€€€ÍÑ…Ñ”¹Ù•É¥™¥•‘%¹ÍÑ…±±•‘	Õ¥±‘É½µQ¡¥ÍA…”õ¹Õ±°ì(€€€ÍÑ…Ñ”¹™±…Í­AÉ•Á…É…Ñ¥½¹	Õ¥±‘É½µQ¡¥ÍA…”õ¹Õ±°ì(€€€ÍÑ…Ñ”¹±…ÍÑY•É¥™¥•‘M•…Í½¹Q…É•Ðõ¹Õ±°ì(€€€€¼¼¸¥¸µ™±¥¡Ð¥¹ÍÑ…±±•½ÁÑ¥½¸…Ñ…±½Õ”…¹¹½ÐÉ”µ…ÁÁÉ½Ù”Ñ¡”½±‰Õ¥±¸(€€€ÍÑ…Ñ”¹Í•…Í½¹=ÁÑ¥½¹I•ÅÕ•ÍÑÁ½ ¬¬ì(€€€€¼¼‘¥™™•É•¹Ð‰Õ¥±…¹¹½Ð­••À…¸½±‘•ÈÉÕ¹”½ÈÁ•Éµ…¹•¹Ðµ•¹¡…¹Ð(€€€€¼¼Í•±•Ñ¥½¸…ÁÁÉ½Ù•‰•™½É”Ñ¡”¹•Ü¥¹ÍÑ…±±•Í½ÕÉ”¥ÌÉ•ÍÑ½É•¸(€€€É•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡¹Õ±°¤ì(€€€‰ÕÑÑ½¹MÑ…Ñ”¡ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ±ÍÑ…Ñ”¹±½¹ÉÕ¹I•ÍÕ±ÑI•…‘ä¤ì(€ô¤ì(€€ ‰Í•…Í½¸µ…µ”µ‰Õ¥±ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôø(€€€Ý¥Ñ¡	ÕÍä¡É•™É•Í¡%¹ÍÑ…±±•‘=¥±1½…‘½ÕÑÌ¤¤ì(€€ ‰Á±…¸µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€½¹ÍÐÀõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì½Á±…¸ˆ±íµ•Ñ¡½è‰A=MPˆ±Á…å±½…é‰Õ¥±‘I•ÅÕ•ÍÐ ¥ô¤ì(€€€µ…É­M•ÍÍ¥½¸¡À¹Í•ÍÍ¥½¹}¥¤íÍ¡½ÝA±…¸¡À¤í…Ý…¥ÐÁ½±±=¹” ¤ì(€ô¤¤ì(€€ ‰±½¹ÉÕ¸µÁÉ•Á…É”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€½¹ÍÐ‰Õ‘•ÐõÙ…±Õ•%¹Ð ‰±½¹ÉÕ¸µ‰Õ‘•Ðˆ¤ì(€€€¥˜¡‰Õ‘•ÐðÄÉññ‰Õ‘•ÐøÈÀÀÀ¥Ñ¡É½ÜÉÉ½È ‰9…Ñ¥Ù”ƒ²b#²
Ã²v €ÄÉøÈ°ÀÀÃ¶j3²^³²Vðƒ¶V§®.#®.¸ˆ¤ì(€€€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹²z—ªâÀƒ²ã²c®ž0ƒ²’®æ¶Vƒªæ3²jPüAL9…Ñ¥Ù”€Ã¶j3²vÓ®¦À°ƒ®¾ã¶fW²‚Tƒ¶*ç²"c²z—®æ3²v ƒªâÃ²†Ðƒ²‚W²‚9…Ñ¥Ù—®†pƒ¶fW²vã¶V€ƒ²"`ƒ²z#²*×®.#®.¸ˆ¤¥É•ÑÕÉ¸ì(€€€½¹ÍÐÉ•ÍÁ½¹Í”õ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½±½¹ÉÕ¸½ÁÉ•Á…É”ˆ±ì(€€€€€µ•Ñ¡½è‰A=MPˆ±Á…å±½…éì¸¸¹‰Õ¥±‘I•ÅÕ•ÍÐ ¤±µ…á}¹…Ñ¥Ù•}…±±Ìé‰Õ‘•Ñõô¤ì(€€€µ…É­M•ÍÍ¥½¸¡É•ÍÁ½¹Í”¹Í•ÍÍ¥½¹}¥¤ì(€€€Í•Ñ9½Ñ¥” ‹²z—ªâÀƒ²ã²`ƒ¶R®†s¶V
ß²b#²
Àƒ®Ò'²vàƒ²f®Ž0ƒ
Üƒ² AL9…Ñ¥Ù”€Ã¶j0ƒ
Ü€ˆ¬(€€€€€€¡É•ÍÁ½¹Í”¹ÍÑ…Ñ¥}1}¹…Ñ¥Ù•}…±±Í}Ñ¡¥Í}ÍÑ…ÉÑñðÀ¤¬‹¶j0ƒ²‚W²‚09…Ñ¥Ù”ˆ¤ì(€€€…Ý…¥ÐÁ½±±=¹” ¤ì(€ô¤¤ì(€€ ‰±½¹ÉÕ¸µÍÑ…ÉÐµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€½¹ÍÐ‰Õ‘•ÐõÙ…±Õ•%¹Ð ‰±½¹ÉÕ¸µ‰Õ‘•Ðˆ¤ì(€€€½¹ÍÐ‰…Ñ õÙ…±Õ•%¹Ð ‰±½¹ÉÕ¸µ‰…Ñ ˆ¤ì(€€€¥˜¡‰Õ‘•ÐðÄÉññ‰Õ‘•ÐøÈÀÀÁññ‰…Ñ ðÅññ‰…Ñ øÌÈ¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²z—ªâÀƒ¶C²$9…Ñ¥Ù”ƒ²b#²
Ã²v €ÄÉøÈÀÀÀ°ƒ¶j3²Â ƒ²¶Vs²v €ÅøÌË²^³²Vðƒ¶V§®.#®.¸ˆ¤ì(€€€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹¶b²z°A²^C²pƒ²‚²vG¶bTƒ²z—ªâÀƒ¶C²'²vƒ².s²zG¶Vƒªæ3²jPüƒ²Òt9…Ñ¥Ù”ƒ²¶Vp€ˆ­‰Õ‘•Ð¬‹¶j0°ƒ²vÓ®Ê ƒ¶j3²Â ƒ²Ös®2 €ˆ­‰…Ñ ¬‹¶j3²z®.#®.¸ˆ¤¥É•ÑÕÉ¸ì(€€€½¹ÍÐÁ…å±½…õì¸¸¹‰Õ¥±‘I•ÅÕ•ÍÐ ¤±µ…á}¹…Ñ¥Ù•}…±±Ìé‰Õ‘•Ð°(€€€€€€€€€€€€€€€€€€µ…á}¹•Ý}¹…Ñ¥Ù•}Ñ¡¥Í}¥¹Ù½…Ñ¥½¸é‰…Ñ¡ôì(€€€½¹ÍÐÉ•ÍÁ½¹Í”õ…Ý…¥ÐÍÕ‰µ¥ÑQÉ…­•‘MÑ…ÉÐ¡Á…å±½…¤ì(€€€¥˜ …É•ÍÁ½¹Í”¥É•ÑÕÉ¸ì(€€€µ…É­M•ÍÍ¥½¸¡É•ÍÁ½¹Í”¹Í•ÍÍ¥½¹}¥¤ì(€€€Í•Ñ9½Ñ¥” ‹²z—ªâÀƒ²‚²vG¶bTƒ¶C²$ƒ².s²zDƒ
Üƒ²vÓ®Ê ƒ¶j3²Â 9…Ñ¥Ù”ƒ²Ös®2 €ˆ­‰…Ñ ¬‹¶j0ˆ¤ì(€€€…Ý…¥ÐÉ•™É•Í¡­¹½Ý±•‘•‘á•ÕÑ¥½¸¡É•ÍÁ½¹Í”¹Í•ÍÍ¥½¹}¥¤ì(€ô¤¤ì(€€ ‰±½¹ÉÕ¸µÉ•ÍÕµ”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€½¹ÍÐ‰…Ñ õÙ…±Õ•%¹Ð ‰±½¹ÉÕ¸µ‰…Ñ ˆ¤ì(€€€¥˜¡‰…Ñ ðÅññ‰…Ñ øÌÈ¥Ñ¡É½ÜÉÉ½È ‹¶j3²Â 9…Ñ¥Ù”ƒ²¶Vs²v €ÅøÌË¶j3²^³²Vðƒ¶V§®.#®.¸ˆ¤ì(€€€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹®>g²vó¶Vpƒ²z—ªâÀƒ²ã²c²vƒ²Ös®2 €ˆ­‰…Ñ ¬‹¶j0ƒ².ƒªÞpM¥µ®†pƒ²z³ªÂs¶Vƒªæ3²jPüˆ¤¥É•ÑÕÉ¸ì(€€€…Ý…¥ÐÉ•ÍÕµ•-¹½Ý¹M•ÍÍ¥½¸ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­ÍÑ…Ñ”¹Í•ÍÍ¥½¸¬ˆ½±½¹ÉÕ¸½É•ÍÕµ”ˆ°(€€€€€íµ…á}¹•Ý}¹…Ñ¥Ù•}Ñ¡¥Í}¥¹Ù½…Ñ¥½¸é‰…Ñ¡ô¤ì(€ô¤¤ì(€€ ‰±½¹ÉÕ¸µ…¡”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­ÍÑ…Ñ”¹Í•ÍÍ¥½¸¬ˆ½±½¹ÉÕ¸½…¡”µ½¹±äˆ±ì(€€€€€µ•Ñ¡½è‰A=MPˆ±Á…å±½…éíõô¤ì(€€€Í•Ñ9½Ñ¥” ‹ªâÃ²†Ðƒ²z—ªâÀ9…Ñ¥Ù”ƒªÊÃªÎðM!ƒ²z³ªÊ²štƒ
Üƒ².ƒªÞpƒ².“¶Z$€Ã¶j0ˆ¤ì(€€€…Ý…¥ÐÁ½±±=¹” ¤ì(€ô¤¤ì(€€ ‰±½¹ÉÕ¸µ…¹•°µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡É•ÅÕ•ÍÑM•ÍÍ¥½¹…¹•°¤¤ì(€€ ‰±½¹ÉÕ¸µ¥µÁ½ÉÐµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€½¹ÍÐ…É¡¥Ù”õ™¥•± ‰±½¹ÉÕ¸µ…É¡¥Ù”µÁ…Ñ ˆ¤ì(€€€½¹ÍÐÍ¡„õ™¥•± ‰±½¹ÉÕ¸µ…É¡¥Ù”µÍ¡„ˆ¤ì(€€€¥˜ ……É¡¥Ù•ñð„½ylÀ´å„µ™uìØÑô¼¹Ñ•ÍÐ¡Í¡„¤¤(€€€€€Ñ¡É½ÜÉÉ½È ‹²‚W¶fW¶Vpƒ®†s²î°i%@ƒªÊ÷®†s²f ƒ²nC®ÎàM!ÈÔÛ²vƒ²z®‚—¶VÐƒ²Žó²ã²jP¸ˆ¤ì(€€€¥˜ …Ý¥¹‘½Ü¹½¹™¥É´ ‹ªâÃ²†Ð9…Ñ¥Ù”i%C²vƒ²nC®Îã
ß¶b²z°ƒ²†ÃªÆÓ²ró®†pƒªÊ²šw¶Vpƒ®J°ƒ².ƒªÞp9…Ñ¥Ù”€Ã¶j3®†pƒªÂ²‚ã²b³ªæ3²jPüˆ¤¥É•ÑÕÉ¸ì(€€€…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­ÍÑ…Ñ”¹Í•ÍÍ¥½¸¬ˆ½±½¹ÉÕ¸½¥µÁ½ÉÐˆ±ì(€€€€€µ•Ñ¡½è‰A=MPˆ±Á…å±½…éí…É¡¥Ù•}Á…Ñ é…É¡¥Ù”±…É¡¥Ù•}Í¡„ÈÔØéÍ¡…õô¤ì(€€€Í•Ñ9½Ñ¥” ‹²nC®Îài%@ƒ®Â<ƒ¶b²z°ƒ¶R®†s¶VƒªÊ²šw²vƒ².s²zG¶Z#²*×®.#®.¸ƒ².ƒªÞpAL9…Ñ¥Ù”€Ã¶j0ˆ¤ì(€€€…Ý…¥ÐÁ½±±=¹” ¤ì(€ô¤¤ì(€€ ‰ÍÑ…ÉÐµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ¡µ…É­A¡…Í”ô ¤ôùíô¤ôùì(€€€µ…É­A¡…Í” ‰%9%Q%1}%9AUPˆ¤ì(€€€½¹ÍÐ•ÅÕ¥Áµ•¹Ñ=¹±äõÑåÁ•½˜ÍÑ…Ñ”„ôô‰Õ¹‘•™¥¹•ˆ˜™ÍÑ…Ñ”¹•ÅÕ¥Áµ•¹ÑAÉ•Á…É…Ñ¥½¹=¹±äôôõÑÉÕ”ì(€€€Ù…±¥‘…Ñ•=ÁÑ¥µ¥é•ÉAÉ•Á…É…Ñ¥½¹%¹ÁÕÐ¡í•ÅÕ¥Áµ•¹Ñ=¹±åô¤ì(€€€€¼¼M…µ”•áÁ±¥¥Ð±¥¬½¹Ñ¥¹Õ•Ì…™Ñ•È•á…ÐÉ•…‘¥¹•ÍÌ°½¹±äÝ¡•¸Ñ¡”(€€€€¼¼½É¥¥¹…±±äÍ•±•Ñ•ÑÉ¥¹­•ÑÌÉ•µ…¥¸…Ù…¥±…‰±”¸Q¡”•ÅÕ¥Áµ•¹Ðµ½¹±ä(€€€€¼¼…Ñ¥½¸…¹¥¹½µÁ±•Ñ”½ÍÑ…±”½…¹•±±•ÁÉ•Á…É…Ñ¥½¸¹•Ù•ÈÍÑ…ÉÐAL¸(€€€µ…É­A¡…Í” ‰9Y%I=959Q}AIAIQ%=8ˆ¤ì(€€€€¼¼ÅÕ¥Áµ•¹Ðµ½¹±äÍ•ÑÕÀÉ•Ñ…¥¹Ì¥ÑÌ½É¥¥¹…°Í•Á…É…Ñ”…Ñ¥½¸¸É•…°(€€€€¼¼MÑ…ÉÐ½Ý¹Ì½¹”•±…ÁÍ•…Ñ¥Ù¥Ñä™É½´Ñ¡”™¥ÉÍÐÁÉ•Á…É…Ñ¥½¸É•ÅÕ•ÍÐ(€€€€¼¼Ñ¡É½Õ Ñ¡”Í•ÉÙ•ÈÌ…ÑÕ…°MÑ…ÉÐÁ¡…Í•Ì¸(€€€¥˜¡•ÅÕ¥Áµ•¹Ñ=¹±ä¥í…Ý…¥ÐÁÉ•Á…É•M•…Í½¹	•™½É•=ÁÑ¥µ¥é•ÉMÑ…ÉÐ¡™…±Í”¤íÉ•ÑÕÉ¸íô(€€€½¹ÍÐ…Ñ¥Ù¥Ñäõ‰•¥¹=ÁÑ¥µ¥é•ÉMÑ…ÉÑÑ¥Ù¥Ñä¡ÑÉÕ”¤ì(€€€ÑÉåì(€€€€¼¼Y…±¥‘…Ñ”½¹”‰•™½É”…Í­¥¹œ½¹Í•¹Ð¸ÁÉ•Á…É…Ñ¥½¸µ½¹±äÉ•ÍÕ±Ð¹•Ù•ÈÍÑ…ÉÑÌAL¸(€€€½¹ÍÐÉ•ÅÕ•ÍÐõ…Ý…¥ÐÁÉ•Á…É•½µµ½¹=ÁÑ¥µ¥é•ÉI•ÅÕ•ÍÐ¡íô°íµ…É­A¡…Í”±½¹=ÁÑ¥½¹Ìè ¤ôù…Ñ¥Ù¥Ñä¹Á¡…Í” ‰=AQ%=9Lˆ¥ô¤ì(€€€¥˜ …É•ÅÕ•ÍÐ¥É•ÑÕÉ¸ì(€€€€¼¼Q¡¥Ì¥ÌÑ¡”½¹±ä¹•Üµ©½ˆ…Ñ¥½¸¸9•Ù•ÈÍÑ…ÉÐM¥µ½¸Á…”±½…½ÈÉ•™É•Í ¸(€€€€¼¼ÍÕ•ÍÍ™Õ°	MÉÕ¸µ…ä‘•±¥‰•É…Ñ•±ä½µ¥Ð½ÁÑ¥½¹…°½¹ÍÕµ…‰±•Ì¸(€€€€¼¼5…­”Ñ¡…ÐAL½¹‘¥Ñ¥½¸Ù¥Í¥‰±”…ÐÑ¡”™¥¹…°ÕÍ•È½¹™¥Éµ…Ñ¥½¸¸(€€€½¹ÍÐ…ÁÁÉ½Ù•õÑåÁ•½˜ÍÑ…Ñ”ôôô‰Õ¹‘•™¥¹•ˆý¹Õ±°è(€€€€€ÍÑ…Ñ”¹½ÁÑ¥½¹Ìü¹ÕÉÉ•¹Ñ}Í•…Í½¹}ÁÉ½‘ÕÑ}¡½¥•Ìì(€€€½¹ÍÐ‘¥Í…‰±•‘=ÁÑ¥½¹…°õ…ÁÁÉ½Ù•ü¹Í¡•µ„ôôô‰ØÄÄÍ}ÕÉÉ•¹Ñ}Í•…Í½¹}½ÁÑ¥½¹…±}½¹ÍÕµ…‰±•Í}ØÄˆ€˜˜(€€€€€…ÁÁÉ½Ù•¹Í½ÕÉ•}‘•™…Õ±Ñ}Í¥µ}Ñ½­•¸ôôô‰‘¥Í…‰±•ˆü(€€€€€l‰™½½ˆ°‰Á½Ñ¥½¸‰t¹™¥±Ñ•È¡¹…µ”ôù™¥•±¡¹…µ”¤ôôô‰Í½ÕÉ•}‘•™…Õ±Ðˆ¤émtì(€€€½¹ÍÐ½µ¥ÑÑ•õ‘¥Í…‰±•‘=ÁÑ¥½¹…°¹µ…À¡¹…µ”ôù¹…µ”ôôô‰™½½ˆü‹²v3².tˆè‹®²ó²Vôˆ¤¹©½¥¸ ‹
Üˆ¤ì(€€€½¹ÍÐÝ…É¹¥¹œõ½µ¥ÑÑ•ü(€€€€€½µ¥ÑÑ•¬‹²v ƒ¶b²z°ƒ².s²š0M¥µƒ®¾ã²
³²j§²z®.#®.¸ƒ²vÐƒ¶j£ªÎó®–ðƒ²‚s²fã¶VpALƒ²†ÃªÆÓ²ró®†pƒªÎ²
Ã¶V§®.#®.¹q¹q¸ˆèˆˆì(€€€…Ñ¥Ù¥Ñä¹Á¡…Í” ‰=9%I4ˆ¤ì(€€€¥˜ ……Ý…¥ÐÉ•ÅÕ•ÍÑ…±Õ±…Ñ¥½¹½¹Í•¹ÐÄÄà¡íÑ¥Ñ±”èŸ²Ös²‚ƒ²*“¶¼ƒ²ÂûªâÀœ±™…ÑÌé•á•ÕÑ¥½¹…ÑÌÄØÀ¡É•ÅÕ•ÍÐ¹½¹ÑÉ½±Ì¤±¹½Ñ•ÌémÝ…É¹¥¹œ¹ÑÉ¥´ ¤°Ÿ¶b²z°ƒ²“²‚W²ró®†pƒ²vÐA²^C²pƒªÎ²
Ã¶V§®.#®.¸ƒ²’G®. ƒ¶nƒ²z³ªÂs¶V€ƒ²"`ƒ²z#²*×®.#®.¸uô¥ññÍÑ…Ñ”¹ÉÕ¹¹¥¹ññÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%‘ññÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¸¥ì(€€€€€Í•Ñ9½Ñ¥” ‹²Ös²‚¶fPƒ².“¶Z$ƒ²Þ£²0ƒ
Üƒ¶b²z°ƒ²ƒ¶tƒ²rƒ²ž ˆ¤íÉ•ÑÕÉ¸ì(€€€ô(€€€µ…É­A¡…Í” ‰MMM%=9}MQIPˆ¤ì(€€€…Ñ¥Ù¥Ñä¹ÍÑ…ÉÑM•ÉÙ•È ¤ì(€€€½¹ÍÐÀõ…Ý…¥ÐÍÕ‰µ¥ÑQÉ…­•‘MÑ…ÉÐ¡ì¸¸¹É•ÅÕ•ÍÐ±µ…á}¹…Ñ¥Ù•}…±±ÌèØÐ±½¹Ñ¥¹Õ½ÕÌéÑÉÕ•ô±…Ñ¥Ù¥Ñä¹ÁÉ½É•ÍÍ%¤ì(€€€…Ñ¥Ù¥Ñä ¤ì(€€€¥˜ …À¥É•ÑÕÉ¸ì(€€€µ…É­A¡…Í” ‰%9%Q%1}MQQULˆ¤ì(€€€ÁÉ½É•ÍÍ]½É­ÍÁ…”ÄØÀõí½Ý¹•Èè‰½É‘¥¹…Éäˆ±¥éÀ¹Í•ÍÍ¥½¹}¥±Ù¥Í¥‰±”éÑÉÕ”±½¹ÑÉ½±ÌéÉ•ÅÕ•ÍÐ¹½¹ÑÉ½±Ì±¡•…‘±¥¹”è‹².“¶Z$ƒ².s²zDƒ¶fW²vàƒ²’Dˆ±…Ñ¥Ù”éÑÉÕ•ôì(€€€µ…É­M•ÍÍ¥½¸¡À¹Í•ÍÍ¥½¹}¥¤ì ‰™¥±±•µÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õÑÉÕ”ì(€€€€ ‰•µÁÑäµÉ•ÍÕ±Ðˆ¤¹¡¥‘‘•¸õ™…±Í”ì(€€€Í•Ñ9½Ñ¥” ‹®†s²î°M¥µƒ²zG²^ƒ².s²zD¸ƒªÎ²
Ã²v ƒ²vÐA²^C²pƒ²"c¶Z'®B§®.#®.¸ˆ¤ì(€€€…Ý…¥ÐÉ•™É•Í¡­¹½Ý±•‘•‘á•ÕÑ¥½¸¡À¹Í•ÍÍ¥½¹}¥¤ì(€€€õ™¥¹…±±åí…Ñ¥Ù¥Ñä ¤íô(€ô°‰½ÁÑ¥µ¥é•Èˆ¤¤ì(€€ ‰É•ÍÕµ”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€½¹ÍÐ½™™•É•õÍÑ…Ñ”¹Í•ÍÍ¥½¸ì(€€€¥˜ ……Ý…¥ÐÉ•ÅÕ•ÍÑ…±Õ±…Ñ¥½¹½¹Í•¹ÐÄÄà¡íÑ¥Ñ±”è‹ªÎ²
Àƒ²z³ªÂpˆ±ÁÉ¥µ…Éäè‹ªÎ²
Àƒ²z³ªÂpˆ±¹½Ñ•Ìél‹²‚²z—®Bpƒ®>g²vðƒ²ã²c²vƒ²z³ªÂs¶V§®.#®.¸ƒ²f®Ž3¶Vpƒ¶n®ÎÓ®*Pƒ®ÎÓ²†Ó®B§®.#®.¸‰uô¥ññ½™™•É•„ôõÍÑ…Ñ”¹Í•ÍÍ¥½¹ññÍÑ…Ñ”¹ÉÕ¹¹¥¹ññÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%‘ññÍÑ…Ñ”¹•á•ÕÑ¥½¹MÑ…ÑÕÍU¹•ÉÑ…¥¸¥É•ÑÕÉ¸ì(€€€¥˜ …ÁÉ½É•ÍÍ]½É­ÍÁ…”ÄØÁññÁÉ½É•ÍÍ]½É­ÍÁ…”ÄØÀ¹½Ý¹•È„ôô‰½É‘¥¹…Éä‰ññÁÉ½É•ÍÍ]½É­ÍÁ…”ÄØÀ¹¥„ôõ½™™•É•¤(€€€€€ÁÉ½É•ÍÍ]½É­ÍÁ…”ÄØÀõí½Ý¹•Èè‰½É‘¥¹…Éäˆ±¥é½™™•É•±Ù¥Í¥‰±”éÑÉÕ”±½¹ÑÉ½±Ìé¹Õ±°±¡•…‘±¥¹”è‹²z³ªÂpƒ¶fW²vàƒ²’Dˆ±…Ñ¥Ù”éÑÉÕ•ôì(€€€…Ý…¥ÐÉ•ÍÕµ•-¹½Ý¹M•ÍÍ¥½¸ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­ÍÑ…Ñ”¹Í•ÍÍ¥½¸¬¡ÍÑ…Ñ”¹±½¹ÉÕ¹¹…‰±•üˆ½±½¹ÉÕ¸½É•ÍÕµ”ˆèˆ½É•ÍÕµ”ˆ¤°(€€€€€€€€€€€€€ÍÑ…Ñ”¹±½¹ÉÕ¹¹…‰±•ýí½¹Ñ¥¹Õ½ÕÌéÑÉÕ•ôéíô¤ì(€ô¤¤ì(€€ ‰…¡”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•ÍÍ¥½¹Ì¼ˆ­ÍÑ…Ñ”¹Í•ÍÍ¥½¸¬ˆ½…¡”µ½¹±äˆ°(€€€€€€€€€€€€€íµ•Ñ¡½è‰A=MPˆ±Á…å±½…éíõô¤ì(€€€Í•Ñ9½Ñ¥” ‹ªâÃ²†Ð9…Ñ¥Ù”€Ø¼Øƒ²êC².pƒªÊ²štƒ².s²zDƒ
Üƒ²ÚSªÂ 9…Ñ¥Ù”ƒ¶bã²Úp€Ã¶j0ˆ¤ì(€€€…Ý…¥ÐÁ½±±=¹” ¤ì(€ô¤¤ì(€€ ‰…¹•°µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡É•ÅÕ•ÍÑM•ÍÍ¥½¹…¹•°¤¤ì(€€ ‰É••¹ÐµÍ•ÍÍ¥½¸µ¥ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùì(€€€€ ‰É••¹Ðµ½Á•¸µ‰Ñ¸ˆ¤¹‘¥Í…‰±•ô…™¥•± ‰É••¹ÐµÍ•ÍÍ¥½¸µ¥ˆ¤ì(€ô¤ì(€€ ‰É••¹Ðµ½Á•¸µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôù½Á•¹!¥ÍÑ½ÉåI•ÍÕ±Ð¡™¥•± ‰É••¹ÐµÍ•ÍÍ¥½¸µ¥ˆ¤¤¤ì(€€ ‰É••¹ÐµÉ•™É•Í µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±É•™É•Í¡!¥ÍÑ½Éå1¥ÍÐ¤ì(€€ ‰É•ÍÑ½É”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôù½Á•¹!¥ÍÑ½ÉåI•ÍÕ±Ð¡™¥•± ‰É•ÍÑ½É”µ¥ˆ¤¤¤ì(€€ ‰ÍÑ…ÉÐµÉ•½Ù•Éäµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡É•½Ù•ÉA•¹‘¥¹MÑ…ÉÐ¤¤ì(€€ ‰ÍÑ…ÉÐµÉ•½Ù•Éäµ‘¥Íµ¥ÍÌˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡…Íå¹Œ ¤ôùì(€€€½¹ÍÐ¥õÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%í¥˜ …¥¥É•ÑÕÉ¸ì(€€€½¹ÍÐÉ••¥ÁÐõ…Ý…¥ÐÉ•½Ù•ÉA•¹‘¥¹MÑ…ÉÐ ¤ì(€€€¥˜¡ÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%„ôõ¥‘ññÉ••¥ÁÐü¹ÍÑ…Ñ”„ôô‰U9-9=]8ˆ¥É•ÑÕÉ¸ì(€€€¥˜¡Ý¥¹‘½Ü¹½¹™¥É´ ‹²jS²Ê´ƒªâÃ®†w²vƒ¶fW²vã¶V€ƒ²"`ƒ²^²*×®.#®.¸ƒªÎ²
ÀƒªâÃ®†wªÎðƒ².“¶Z$ƒ²’G²vàƒ²zG²^²vƒ²ž²‚Dƒ¶fW²vã¶Z#²*×®.#ªæ0üƒ²vÐƒ¶fW²vã²v ƒ²vÓ²‚ƒ²jS²Ê·²vƒ²Þ£²3¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤¥ì(€€€€€É•µ•µ‰•ÉA•¹‘¥¹MÑ…ÉÐ¡¹Õ±°¤íÍ•Ñ9½Ñ¥” ‹®¾ã¶fW²vàƒ²jS²Ê´ƒ²ÚS²‚ƒ¶VÓ²‚pƒ
Üƒ²vÓ²‚ƒ².“¶Z'²v`ƒ²Š®Ž3®–ðƒ²vc®¾ã¶Vc²ž ƒ²V+²*×®.#®.¸ˆ±ÑÉÕ”°‰¥¹±¥¹”ˆ¤ì(€€€ô(€ô¤¤ì(€€ ‰ÁÉ•Ù¥½ÕÌµÉ•ÍÕ±Ðµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôù½Á•¹!¥ÍÑ½ÉåI•ÍÕ±Ð¡ÍÑ…Ñ”¹Í•ÍÍ¥½¸¤¤ì(€€ ‰¡¥ÍÑ½ÉäµÉ•ÑÕÉ¸µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡É•ÑÕÉ¹Q½á•ÕÑ¥½¸¤¤ì(€€ ‰¡¥ÍÑ½Éäµ‘É…™Ðµ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡±½…‘Y¥•Ý•‘É…™Ð¤¤ì(€™½È¡½¹ÍÐ­•ä½˜Í•±•Ñ¥Ù•É…™ÑÉ½ÕÁÌ¤ ‰¡¥ÍÑ½Éäµ½Áä´ˆ­­•ä¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±É•™É•Í¡M•±•Ñ¥Ù•É…™Ñ½¹ÑÉ½±Ì¤ì(€€ ‰¡¥ÍÑ½Éäµ½ÁäµÁÉ•Ù¥•Üˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±ÁÉ•Ù¥•ÝM•±•Ñ¥Ù•É…™Ð¤ì(€€ ‰¡¥ÍÑ½ÉäµÍ•±•Ñ¥Ù”µ‘É…™Ðˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰Ñ½±”ˆ° ¤ôùí¥˜  ‰¡¥ÍÑ½ÉäµÍ•±•Ñ¥Ù”µ‘É…™Ðˆ¤¹½Á•¸¥É•¹‘•ÉM•±•Ñ¥Ù•ÕÉÉ•¹Ð ¤íô¤ì(€€ ‰¡¥ÍÑ½ÉäµÍ•±•Ñ¥Ù”µ…ÁÁ±äˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡±½…‘M•±•Ñ•‘Y¥•Ý•‘É…™Ð¤¤ì(€€ ‰¡¥ÍÑ½Éäµµ…¹…”µ‰Ñ¸ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùÝ¥Ñ¡	ÕÍä¡Í•±•ÑY¥•Ý•‘½Éá•ÕÑ¥½¸¤¤ì)ô)…Íå¹Œ™Õ¹Ñ¥½¸¥¹¥Ñ¥…±¥é” ¤ì(€‘•Í¥¹%¹¥Ñ¥…±¥é” ¤ì(€™½È¡½¹ÍÐm¥±½¹™¥t½˜=‰©•Ð¹•¹ÑÉ¥•Ì¡•…ÉÉ½ÕÁÌ¤¥•…É%¹ÁÕÑÌ¡¥±½¹™¥œ¤ì(€É•¥ÍÑ•É!…¹‘±•ÉÌ ¤ì(€¥¹¥Ñ¥…±¥é•M•…É¡¡½¥•Ì ¤ì(€ÑÉäì(€€€½¹ÍÐ‰½½Ðõ…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½‰½½ÑÍÑÉ…Àˆ±íÁÕ‰±¥I½ÕÑ”éÑÉÕ•ô¤ì(€€€ÍÑ…Ñ”¹Ñ½­•¸õ‰½½Ð¹Í•ÍÍ¥½¹}Ñ½­•¸ì(€€€ÍÑ…Ñ”¹Á…É…±±•±ÁÕ…Á…¥Ñäõ9Õµ‰•È¹¥Í%¹Ñ••È¡‰½½Ð¹Á…É…±±•±}ÁÕ}…Á…¥Ñä¤˜™‰½½Ð¹Á…É…±±•±}ÁÕ}…Á…¥ÑäøôÄý‰½½Ð¹Á…É…±±•±}ÁÕ}…Á…¥ÑäèÄì(€€€ÍÑ…Ñ”¹Á…É…±±•±ÁÕQ½Á½±½äõ‰½½Ð¹Á…É…±±•±}ÁÕ}Ñ½Á½±½äì(€€€ÍÑ…Ñ”¹Á…É…±±•±½¹ÑÉ…Ðõ‰½½Ð¹Á…É…±±•±}½¹ÑÉ…Ðì(€€€ÍÑ…Ñ”¹Á…É…±±•±MÕÁÁ½ÉÑ•‘]½É­•ÉÌõ‰½½Ð¹Á…É…±±•±}ÍÕÁÁ½ÉÑ•‘}Ý½É­•ÉÌì(€€€Íå¹á•ÕÑ¥½¹I•Ù¥•Ý½¹ÑÉ½±Ì ¤ì(€€€½¹ÍÐÝ½É­ÍÁ…”õ‰½½Ð¹•¹Ù¥É½¹µ•¹Ñ}Ý½É­ÍÁ…”ì(€€€É•¹‘•É¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”¡Ý½É­ÍÁ…”¤ì(€€€¥˜¡Ý½É­ÍÁ…”¥ì(€€€€€ÑÉåì(€€€€€€€½¹ÍÐÁÉ¥½Èõ±½…±MÑ½É…”¹•Ñ%Ñ•´ ‰Í¥µ}Í•½¹‘…Éå}Ý½É­ÍÁ…”ˆ¤ì(€€€€€€€¥˜ ¡ÁÉ¥½È„ôõ¹Õ±°˜™ÁÉ¥½È„ôõÝ½É­ÍÁ…”¹¹…µ”¥ñð(€€€€€€€€€€€¡ÁÉ¥½Èôôõ¹Õ±°˜™Ý½É­ÍÁ…”¹¹…µ”„ôô‰M%5}M•½¹‘…Éå}=ÁÑ¥µ¥é•Èˆ¥ñð(€€€€€€€€€€Ý½É­ÍÁ…”¹É•ÍÑ…ÉÑ}É•ÅÕ¥É•¥±•…É]½É­ÍÁ…•	É½ÝÍ•ÉMÑ…Ñ” ¤ì(€€€€€€€±½…±MÑ½É…”¹Í•Ñ%Ñ•´ ‰Í¥µ}Í•½¹‘…Éå}Ý½É­ÍÁ…”ˆ±Ý½É­ÍÁ…”¹¹…µ”¤ì(€€€€€õ…Ñ¡íô(€€€ô(€€€½¹ÍÐm±½ÁÐ±•…Étõ…Ý…¥ÐAÉ½µ¥Í”¹…±°¡m…Á¤ ˆ½…Á¤½ØÄ½‘•™…Õ±ÑÌˆ¤±…Á¤ ˆ½…Á¤½ØÄ½½ÁÑ¥½¹Ìˆ¤°(€€€€€…Á¤ ˆ½…Á¤½ØÄ½Í•…Í½¸µ•…Èˆ¤¹…Ñ   ¤ôù¹Õ±°¥t¤ì(€€€ÍÑ…Ñ”¹‘•™…Õ±ÑÌõ¹…É¡•ÑåÁ•Ìì(€€€ÍÑ…Ñ”¹…±±½Ý•‘I…•Í	åMÁ•Œõ¹…±±½Ý•‘}É…•Í}‰å}ÍÁ•ññíôì(€€€¥¹ÍÑ…±±±…ÍÍMÁ•¡½¥•Ì ¤ì(€€€¥¹ÍÑ…±±=ÁÑ¥½¹Ì¡½ÁÐ¤ì(€€€¥¹ÍÑ…±±M•…Í½¹•…É!¥¹ÑÌ¡•…È¤ì(€€€ÑÉåí…Ý…¥ÐÉ•™É•Í¡M½ÕÉ•É•‘•¹Ñ¥…±MÑ…ÑÕÌ ¤íõ…Ñ ¡•ÉÈ¥ì(€€€€€€ ‰Í½ÕÉ”µÉ•‘•¹Ñ¥…±ÌµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹®†s²î°ƒ²vã²šw²‚W®ÎÐƒ²¶pƒ²†Ã¶j0ƒ²b“®–`è€ˆ­•ÉÈ¹µ•ÍÍ…”íô(€€€ÑÉåíÉ•¹‘•ÉM•…Í½¹=ÁÑ¥½¹…Ñ…±½œ¡…Ý…¥Ð…Á¤ ˆ½…Á¤½ØÄ½Í•…Í½¸µ½ÁÑ¥½¸µ…Ñ…±½œˆ¤¤íô(€€€…Ñ ¡•ÉÈ¥ì(€€€€€€ ‰Í•…Í½¸µ½ÁÑ¥½¸µ…Ñ…±½œµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹².s²š0ƒ®ž#®ÊW®Ú²^°ƒ®6Ã²vÓ¶Àƒ²†Ã¶j0ƒ².“¶2 ƒ
ÜƒªâÃ²†Ðƒ²*ç²vàƒ²ƒ¶w²vƒ²rƒ²ž¶V§®.#®.è€ˆ­•ÉÈ¹µ•ÍÍ…”ì(€€€ô(€€€€¼¼Í…Ù•±½…°M¥µ±¥¹¬¥Ì„ÕÍ•È¡½¥”°¹½Ð„¹•Ü…ÕÑ½µ…Ñ¥…±±ä(€€€€¼¼Ù…±¥‘…Ñ•ÁÉ½Ù•¹…¹”¸1½…¥Ð‰•™½É”µ…¹…•µÙ•ÉÍ¥½¸‘•™…Õ±Ñ¥¹œ¸(€€€±•ÐÍ…Ù•‘M¥µ½¹¹•Ñ¥½¸õ¹Õ±°ì(€€€ÑÉåíÍ…Ù•‘M¥µ½¹¹•Ñ¥½¸õ…Ý…¥ÐÉ•™É•Í¡M…Ù•‘M¥µ½¹¹•Ñ¥½¸ ¤íõ…Ñ ¡•ÉÈ¥ì(€€€€€€ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹²‚²z—®BpM¥µƒ²“²‚Tƒ²†Ã¶j0ƒ²b“®–`è€ˆ­•ÉÈ¹µ•ÍÍ…”ì(€€€€€É•¹‘•ÉM•ÑÑ¥¹ÍMÑ…ÑÕÍ…ÑÌ ‰Í¥µŒµ½¹¹•Ñ¥½¸µÍÑ…ÑÕÌµ™…ÑÌˆ°‰•ÉÉ½Èˆ°(€€€€€€€€‹²‚²z—®BpM¥µƒ²“²‚Tƒ²†Ã¶j0ƒ².“¶2 ˆ±l(€€€€€€€€€í±…‰•°è‹¶b²z°ƒ².“¶Z$ƒ¶fW²vàˆ±Ù…±Õ”è‹®¾ã¶fW²vàˆ±Ñ½¹”è‰•ÉÉ½È‰ô°(€€€€€€€€€í±…‰•°è‹²b“®–`ƒ²öS®Npˆ±Ù…±Õ”è½ymµiumµhÀ´å}uìÀ°ÄÄåô¼¹Ñ•ÍÐ¡•ÉÈ¹µ•ÍÍ…”¤ü(€€€€€€€€€€€•ÉÈ¹µ•ÍÍ…”è‹²“²‚Tƒ²†Ã¶j0ƒ².“¶2 ‰ô(€€€€€€€t°‹²vÓ²‚ƒ²‚²z”ƒ¶23²vó²vƒ¶fW²vã¶Vc²ž ƒ®ªï¶Z#²*×®.#®.¸ƒ¶b²z°ƒ²^ÃªÊÀƒ²f®Ž3®†pƒ¶Fs².s¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤ì(€€€ô(€€€€¼¼I•…µ½¹±ä±½…°ÍÑ…ÑÕÌ¸9¼É•µ½Ñ”É•±•…Í”±½½­ÕÀ½¸Á…”±½…¸(€€€ÑÉåí…Ý…¥ÐÉ•™É•Í¡M¥µUÁ‘…Ñ•È¡Í…Ù•‘M¥µ½¹¹•Ñ¥½¸ü¹ÁÉ•™•É}µ…¹…•ôôõÑÉÕ”°(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€Í…Ù•‘M¥µ½¹¹•Ñ¥½¸ü¹Í…Ù•¤íõ…Ñ ¡•ÉÈ¥ì(€€€€€€ ‰Í¥µŒµÕÁ‘…Ñ”µÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‰M¥µƒªÒ®š°ƒ²¶pƒ²†Ã¶j0ƒ²b“®–`è€ˆ­•ÉÈ¹µ•ÍÍ…”ì(€€€ô(€€€€¼¼9½Éµ…°Í•ÑÕÀ¥ÌÑ¡”Ù¥Í¥‰±”…ÕÑ½µ…Ñ¥Œ¥¹ÍÑ…±°…Ñ¥½¸ìµ…¹Õ…°±¥¹­…”É•µ…¥¹Ì½ÁÑ¥½¹…°¸(€€€€ ‰Í¥µŒµÑ•¡¹¥…°µÁ…¹•°ˆ¤¹½Á•¸õ™…±Í”ì(€€€ÑÉåí…Ý…¥Ð±½…‘I••¹ÑM•ÍÍ¥½¹Ì¡™…±Í”¤íô(€€€…Ñ ¡•ÉÈ¥ì ‰É••¹ÐµÍ•ÍÍ¥½¸µ¹½Ñ”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô‹²ã²`ƒ®ª§®†tƒ²†Ã¶j0ƒ²b“®–`è€ˆ­•ÉÈ¹µ•ÍÍ…”íô(€€€½¹ÍÐÁ…±…‘¥¸õÍÑ…Ñ”¹‘•™…Õ±ÑÌ¹™¥¹¡ØôùØ¹±…ÍÌôôô‰Á…±…‘¥¸ˆ˜™Ø¹ÍÁ•Œôôô‰É•ÑÉ¥‰ÕÑ¥½¸ˆ¤ì(€€€¥˜¡Á…±…‘¥¸¤ì(€€€€€€ ‰±…ÍÌµ¡½¥”ˆ¤¹Ù…±Õ”õÁ…±…‘¥¸¹±…ÍÌì(€€€€€Á½ÁÕ±…Ñ•MÁ•¥…±¥é…Ñ¥½¹Í½É±…ÍÌ¡Á…±…‘¥¸¹±…ÍÌ±Á…±…‘¥¸¹±…ÍÌ¬ˆ¼ˆ­Á…±…‘¥¸¹ÍÁ•Œ¤ì(€€€€€™¥±±•™…Õ±Ð¡Á…±…‘¥¸¤ì(€€€õ•±Í”¥˜¡ÍÑ…Ñ”¹‘•™…Õ±ÑÌ¹±•¹Ñ ¤ì(€€€€€½¹ÍÐ™¥ÉÍÐõÍÑ…Ñ”¹‘•™…Õ±ÑÍlÁtì(€€€€€€ ‰±…ÍÌµ¡½¥”ˆ¤¹Ù…±Õ”õ™¥ÉÍÐ¹±…ÍÌì(€€€€€Á½ÁÕ±…Ñ•MÁ•¥…±¥é…Ñ¥½¹Í½É±…ÍÌ¡™¥ÉÍÐ¹±…ÍÌ±™¥ÉÍÐ¹±…ÍÌ¬ˆ¼ˆ­™¥ÉÍÐ¹ÍÁ•Œ¤ì(€€€€€™¥±±•™…Õ±Ð¡™¥ÉÍÐ¤ì(€€€ô(€€€€¼¼ØÔÜäèÍ•±•ÐÑ¡”É•…°ÍÁ•¥…±¥é…Ñ¥½¸½Ý•…Á½¸™½É´	=IÑ¡”±½…°(€€€€¼¼Ù•É¥™¥•µ<±½½­ÕÀ¸Q¡”Í½±”‘•™…Õ±Ðµ½¸½¥°…¸Ñ¡•¸‰¥¹½¹”•á…Ð(€€€€¼¼¥¹ÍÑ…±±•½(½<M!°¹½Ð©ÕÍÐÁ½ÁÕ±…Ñ”Ñ¡”Á¡åÍ¥…°%Ñ•µ%™¥•±‘Ì¸(€€€€¼¼=¹”•á¥ÍÑ¥¹œÉ•…µ½¹±ä!QQ@Pì¹¼	Õ¥±½È…‘‘¥Ñ¥½¹…°9…Ñ¥Ù”¸(€€€€¼¼I•…µ½¹±ä±½…°¡½¥•Ì¸9¼M¥µ°¹•Ü…ÁÁÉ½Ù…°½ÈÍ½ÕÉ”‘½Ý¹±½…‘Ì¸(€€€ÑÉåí…Ý…¥ÐÉ•™É•Í¡%¹ÍÑ…±±•‘=¥±1½…‘½ÕÑÌ ¤íô(€€€…Ñ ¡•ÉÈ¥ì ‰½ÁÑ¥µ¥é•Èµ½¥°µ±½…‘½ÕÐµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€‹ªÊ²štƒ²“²æ`ƒªâÃ®šƒ®ª§®†tƒ²†Ã¶j0ƒ².“¶2 è€ˆ­•ÉÈ¹µ•ÍÍ…”íô(€€€€¼¼1½…Í…Ù••á…ÐµÍ½Á”µ½‘Õ±”¡½¥•Ì…ÕÑ½µ…Ñ¥…±±ä¸M½ÕÉ”½±±•Ñ¥½¸(€€€€¼¼¥Ì½Ý¹•‰ä•¹Ù¥É½¹µ•¹ÐÁÉ•Á…É…Ñ¥½¸°¹½Ð½É‘¥¹…ÉäÍÑ…ÉÑÕÀ¸(€€€¥˜¡ÍÑ…Ñ”¹½¥±…Ñ…±½œü¹…µ•}‰Õ¥±˜™ÍÑ…Ñ”¹½¥±…Ñ…±½œ¹…µ•}‰Õ¥±ôôõÍ•±•Ñ•‘=‰Í•ÉÙ•‘M¥µ	Õ¥± ¤¤(€€€€€…Ý…¥ÐÁÉ•Á…É•M•…Í½¹5½‘Õ±•5½‘•±Ì ¤ì(€€€•±Í”…Ý…¥ÐÉ•™É•Í¡M•…Í½¹5½‘Õ±•Ì ¤ì(€€€€¼¼1½…°Ù•É¥™¥•Í•…Í½¸½¹±äèé•É¼•áÑ•É¹…°A$…±±Ì½¸Ý•ˆÍÑ…ÉÑÕÀ¸(€€€¥˜¡ÍÑ…Ñ”¹½¥±…Ñ…±½œü¹…µ•}‰Õ¥±¤ì(€€€€€ÑÉåí…Ý…¥ÐÉ•™É•Í¡=™™¥¥…±…µ•Q•ÉµÌ¡ÍÑ…Ñ”¹½¥±…Ñ…±½œ¹…µ•}‰Õ¥±¤íô(€€€€€…Ñ ¡•ÉÈ¥ì ‰Í•…Í½¸µÑ•ÉµÌµÍÑ…ÑÕÌˆ¤¹Ñ•áÑ½¹Ñ•¹Ðô(€€€€€€€€‹ªÎ×².tƒ¶VsªÖ·²ZÐƒ²j§²ZÐƒ²†Ã¶j0ƒ²b“®–`ƒ
ÜƒªâÃ²†Ðƒ¶FsªâÀƒ²rƒ²ž ˆíô(€€€ô(€€€ÑÉåí½¹ÍÐÁ•¹‘¥¹œõÝ¥¹‘½Ü¹Í•ÍÍ¥½¹MÑ½É…”ü¹•Ñ%Ñ•´ ‰Í¥µ}Á•¹‘¥¹}ÍÑ…ÉÐˆ¤ì(€€€€€¥˜¡Ù…±¥‘MÑ…ÉÑ%¡Á•¹‘¥¹œ¤¥ÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%õÁ•¹‘¥¹œíõ…Ñ¡íô(€€€‰ÕÑÑ½¹MÑ…Ñ” ¤ì(€€€‰•¥¹A½±±¥¹œ ¤ì(€€€±•ÐÁÉ•Ù¥½ÕÌõ¹Õ±°ì(€€€ÑÉåíÁÉ•Ù¥½ÕÌõ±½…±MÑ½É…”¹•Ñ%Ñ•´ ‰Í¥µ}Í•½¹‘…Éå}Í•ÍÍ¥½¹}¥ˆ¤íõ…Ñ¡íô(€€€¥˜¡ÍÑ…Ñ”¹Á•¹‘¥¹MÑ…ÉÑ%¥í…Ý…¥ÐÉ•½Ù•ÉA•¹‘¥¹MÑ…ÉÐ ¤íô(€€€•±Í”¥˜¡ÁÉ•Ù¥½ÕÌ˜˜½ym„µ˜À´åuìÈÁô¼¹Ñ•ÍÐ¡ÁÉ•Ù¥½ÕÌ¤¥ì(€€€€€ÑÉåí…Ý…¥ÐÉ•ÍÑ½É”¡ÁÉ•Ù¥½ÕÌ¤íõ…Ñ ¡•ÉÈ¥ì(€€€€€€€¥˜¡•ÉÈ¹µ•ÍÍ…”ôôô‰MMM%=9}9=Q}=U9ˆ¤ì(€€€€€€€€€ÑÉåí±½…±MÑ½É…”¹É•µ½Ù•%Ñ•´ ‰Í¥µ}Í•½¹‘…Éå}Í•ÍÍ¥½¹}¥ˆ¤íõ…Ñ¡íô(€€€€€€€€€Í•Ñ9½Ñ¥” ‹¶b²z°A²^@ƒ²vÓ²‚ƒ²ã²c²vÐƒ²^²*×®.#®.¸ƒ®.“®–àƒ²îÓ¶N£¶Ã²^@ƒ²‚²z—®BpƒªâÃ®†w²vðƒ²"`ƒ²z#²*×®.#®.¸ˆ±ÑÉÕ”°‰¥¹±¥¹”ˆ¤ì(€€€€€€€ô•±Í”ì(€€€€€€€€€Í•Ñ9½Ñ¥” ‹²vÓ²‚ƒ²ã²`ƒ²†Ã¶j0ƒ²b“®–`è€ˆ­•ÉÈ¹µ•ÍÍ…”±ÑÉÕ”¤ì(€€€€€€€ô(€€€€€ô(€€€õ•±Í”Í•Ñ9½Ñ¥” ˆˆ¤ì(€€€±…ˆÄäÉMÑ…ÉÑÕÁ¡•­•õÑÉÕ”í±…ˆÄäÉMå¹¹Ù¥É½¹µ•¹Ð ¤ì(€€€¥˜¡Ý½É­ÍÁ…”ü¹É•ÍÑ…ÉÑ}É•ÅÕ¥É•¥ì(€€€€€Í•Ñ9½Ñ¥” ‹¶fcªÊôƒ²‚¶f`ƒ²’®æƒ²f®Ž0ƒ
Üƒ²s®Ê5ƒ²Â÷²vƒ®.¯ªÎ€ƒ¶R®†sªÞã®z£²vƒ®.“².pƒ².“¶Z'¶Vc²ã²jP¸ˆ¤ì(€€€€€ÍÝ¥Ñ¡Y¥•Ü ‰Í•ÑÑ¥¹Ìˆ¤ì(€€€õ•±Í”ÍÝ¥Ñ¡Y¥•Ü ‰½ÁÑ¥µ¥é•Èˆ¤ì(€õ…Ñ ¡”¥ì(€€€Í•Ñ9½Ñ¥” ‹®†s²î°ƒ²s®Ê¿²
³²j§²z@ƒ²z®‚”ƒ²‚W®ÎÐƒ²^ÃªÊÀƒ².“¶2 è€ˆ­”¹µ•ÍÍ…”±ÑÉÕ”¤ì(€€€‰ÕÑÑ½¹MÑ…Ñ” ¤ì(€ô)ô(¼¨XÄÀàÔ1…ˆÔÁ<ÁÉ½‘ÕÑ¥½¸ÁÉ•Í•¹Ñ…Ñ¥½¸¸9¼Í•½¹‘É…™Ð°•á•ÕÑ¥½¸½Ý¹•È°(€€Í½±Ù•È°É•µ½Ñ”‘…Ñ„ÁÉ½Ù¥‘•È°Ñ¥µ•È½ÈÁ•ÉÍ¥ÍÑ•…±Õ±…Ñ¥½¸¥‘•¹Ñ¥Ñä¸€¨¼)½¹ÍÐ‘•Í¥¹U¤õíÉ•…‘äé™…±Í”±Ñ…Í¬è‰¡…É…Ñ•Èˆ±¡¥ÍÑ½Éäémt±Í•±•Ñ•émt±‘•Ñ…¥±%é¹Õ±°±¡¥ÍÑ½Éå¥±Ñ•Èè‰…±°ˆ±¡å‘É…Ñ•é™…±Í”±Á•¹‘¥¹œé¹Õ±°±Í•ÑÑ¥¹Ìé¹Õ±°±¥¹‘•áI•…‘äé™…±Í”±¡¥ÍÑ½ÉåI•ÅÕ•ÍÐèÁôì)½¹ÍÐ‘•Í¥¹AÉ•™Í-•äô‰ÍÍ™¥¹‘½ÕÑ}‘•Í¥¹}ØÄˆì)½¹ÍÐ‘•Í¥¹Q¡•µ•Ìõl‰¡…É½…°ˆ°‰¥¹‘¥¼ˆ°‰½‰Í¥‘¥…¸ˆ°‰ÍÑ••°ˆ°‰Ñ•…°ˆ°‰Í±…Ñ”ˆ°‰Á•ÑÉ½°ˆ°‰É…Á¡¥Ñ”‰tì)½¹ÍÐ‘•Í¥¹Q…‰MÑå±•Ìõl‰˜Ðˆ°‰”àˆ°‰”ÄÀˆ°‰”ÄÄ‰tì)½¹ÍÐ‘•Í¥¹•™…Õ±ÐõíÑ¡•µ”è‰¥¹‘¥¼ˆ±Í•¹”è‰ˆˆ±„èäÈ±ˆèÄÄÀ±¥½¹ÌéÑÉÕ”±Ñ…‰MÑå±”è‰˜Ðˆ±•…É1…å½ÕÐè‰±¥ÍÐ‰ôì((¼¼€ÔÍÁÉ•Í•¹Ñ…Ñ¥½¸½¹±ä¸I•Á…É•¹Ð•á¥ÍÑ¥¹œÕ¥‘”…¹É••¥ÁÐ°¹•Ù•È‘ÕÁ±¥…Ñ”½Ý¹•ÉÌ¸)™Õ¹Ñ¥½¸‘•Í¥¹A±…•Õ¥‘”¡¹•áÐ±¡…ÍÉÉ½È±Ñ½¹”¥ì(€½¹ÍÐÁ…¹•°ô ‰ÕÍ•ÈµÕ¥‘”ˆ¤±±½…°ô ‰‘•Í¥¸µ±½…°µÕ¥‘”ˆ¤±±½‰…°ô ‰‘•Í¥¸µ±½‰…°µÕ¥‘”ˆ¤ì(€¥˜ …Á…¹•±ñð…±½…±ñð…±½‰…°¥É•ÑÕÉ¸ì(€½¹ÍÐÍ•ÑÑ¥¹ÍI…¥°ô ‰‘•Í¥¸µÍ•ÑÑ¥¹ÌµÕ¥‘”ˆ¤±Í•ÑÑ¥¹Í9…ÉÉ½Üô ‰‘•Í¥¸µÍ•ÑÑ¥¹ÌµÕ¥‘”µ¹…ÉÉ½Üˆ¤ì(€½¹ÍÐÍ•ÑÑ¥¹ÌõÝ¥¹‘½Ü¹µ…Ñ¡5•‘¥„ü¸ ˆ¡µ…àµÝ¥‘Ñ èäØÁÁà¤ˆ¤ü¹µ…Ñ¡•Ì˜™Í•ÑÑ¥¹Í9…ÉÉ½ÜýÍ•ÑÑ¥¹Í9…ÉÉ½ÜéÍ•ÑÑ¥¹ÍI…¥°ì(€½¹ÍÐ½Ñ¡•Èô ‰±…ˆØÄµÕ¥‘”´ˆ­ÕÉÉ•¹ÑY¥•Ü¤ì(€½¹ÍÐÑ…É•ÐõÕÉÉ•¹ÑY¥•Üôôô‰½ÁÑ¥µ¥é•Èˆý±½…°éÕÉÉ•¹ÑY¥•Üôôô‰Í•ÑÑ¥¹Ìˆ˜™Í•ÑÑ¥¹ÌýÍ•ÑÑ¥¹Ìé½Ñ¡•Éññ±½‰…°ì(€¥˜¡Á…¹•°¹Á…É•¹Ñ9½‘”„ôõÑ…É•Ð¥Ñ…É•Ð¹…ÁÁ•¹¡Á…¹•°¤ì(€½¹ÍÐ½ÁäõÁ…¹•°¹ÅÕ•ÉåM•±•Ñ½È ˆ¹ÕÍ•ÈµÕ¥‘”µ½Áäˆ¤±‘¥Í±½ÍÕÉ”Ääàô ‰‘•Í¥¸µÕ¥‘”µ¡•­±¥ÍÐˆ¤±…Ñ¥½¸Ääàô ‰ÕÍ•ÈµÕ¥‘”µ…Ñ¥½¸ˆ¤ì(€½¹ÍÐÉ…¥±Y¥•Üõl‰½ÁÑ¥µ¥é•Èˆ°‰Í•ÑÑ¥¹Ìˆ°‰…‘‘½¸µˆ‰t¹¥¹±Õ‘•Ì¡ÕÉÉ•¹ÑY¥•Ü¤ì(€Á…¹•°¹‘…Ñ…Í•Ð¹±…ˆÄäáI…¥°õMÑÉ¥¹œ¡É…¥±Y¥•Ü¤ì(€¥˜¡É…¥±Y¥•Ü˜™‘¥Í±½ÍÕÉ”Ääàü¹Á…É•¹Ñ9½‘”„ôõÁ…¹•°¥Á…¹•°¹…ÁÁ•¹¡‘¥Í±½ÍÕÉ”Ääà¤ì(€•±Í”¥˜ …É…¥±Y¥•Ü˜™‘¥Í±½ÍÕÉ”Ääàü¹Á…É•¹Ñ9½‘”„ôõ½Áä¥½Áä¹…ÁÁ•¹¡‘¥Í±½ÍÕÉ”Ääà¤ì(€¥˜¡…Ñ¥½¸Ääà¥…Ñ¥½¸Ääà¹±…ÍÍ1¥ÍÐ¹Ñ½±” ‰±…ˆÄäàµÁÉ¥µ…Éäˆ±É…¥±Y¥•Ü˜˜……Ñ¥½¸Ääà¹¡¥‘‘•¸¤ì(€½¹ÍÐÍÕÁÁÉ•ÍÍ•õÕÉÉ•¹ÑY¥•Üôôô‰Í•ÑÑ¥¹Ìˆ˜˜…ÍÑ…Ñ”¹‰ÕÍä˜˜…ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ˜˜…¡…ÍÉÉ½È˜™Ñ½¹”„ôô‰•ÉÉ½Èˆ˜™l‰•ÅÕ¥Áµ•¹Ðˆ°‰¡…É…Ñ•Èˆ°‰½¹‘¥Ñ¥½¹Ìˆ°‰ÍÑ…ÉÐ‰t¹¥¹±Õ‘•Ì¡¹•áÐ¤ì(€¥˜¡ÕÉÉ•¹ÑY¥•Üôôô‰Í•ÑÑ¥¹Ìˆ¥ì(€€€Á…¹•°¹‘…Ñ…Í•Ð¹±…ˆÄäÑ9•áÐõ¹•áÑñðˆˆì(€€€½¹ÍÐ…Ñ¥Ù”ô ‰ÕÍ•ÈµÕ¥‘”µ…Ñ¥½¸ˆ¤í¥˜¡…Ñ¥Ù”¥…Ñ¥Ù”¹±…ÍÍ1¥ÍÐ¹Ñ½±” ‰±…ˆÄäÐµ¹•áÐµ…Ñ¥½¸ˆ°……Ñ¥Ù”¹¡¥‘‘•¸¤ì(€õ•±Í•ì(€€€‘•±•Ñ”Á…¹•°¹‘…Ñ…Í•Ð¹±…ˆÄäÑ9•áÐì(€€€€ ‰ÕÍ•ÈµÕ¥‘”µ…Ñ¥½¸ˆ¤ü¹±…ÍÍ1¥ÍÐ¹É•µ½Ù” ‰±…ˆÄäÐµ¹•áÐµ…Ñ¥½¸ˆ¤ì(€ô(€±½‰…°¹‘…Ñ…Í•Ð¹ÍÕÁÁÉ•ÍÍ•õMÑÉ¥¹œ¡ÍÕÁÁÉ•ÍÍ•¤ì(€™½È¡½¹ÍÐ‘½¬½˜mÍ•ÑÑ¥¹ÍI…¥°±Í•ÑÑ¥¹Í9…ÉÉ½Ýt¥¥˜¡‘½¬¥‘½¬¹‘…Ñ…Í•Ð¹ÍÕÁÁÉ•ÍÍ•õMÑÉ¥¹œ¡ÍÕÁÁÉ•ÍÍ•¤ì(€€¼¼%¸Ñ¡”½ÁÑ¥µ¥é•È°­••ÀÕ¥‘…¹”½µÁ…Ðì…Ñ¥Ù”Ý½É¬…¹™…¥±ÕÉ•ÌÉ•µ…¥¸•áÁ…¹‘•¸(€½¹ÍÐ‘¥Í±½ÍÕÉ”ô ‰‘•Í¥¸µÕ¥‘”µ¡•­±¥ÍÐˆ¤ì(€¥˜¡‘¥Í±½ÍÕÉ”˜˜¡Ñ…É•Ðôôõ±½…±ññÑ…É•ÐôôõÍ•ÑÑ¥¹Ì¤¥ì(€€€½¹ÍÐÕÉ•¹ÐõÍÑ…Ñ”¹‰ÕÍåññÍÑ…Ñ”¹ÉÕ¹¹¥¹ññ¡…ÍÉÉ½ÉññÑ½¹”ôôô‰•ÉÉ½Èˆì(€€€½¹ÍÐµ½‘”õÑ…É•ÐôôõÍ•ÑÑ¥¹Ìý€‘íÑ…É•Ð¹¥‘ôè‘íÕÉ•¹Ðü‰ÕÉ•¹Ðˆè‰½µÁ…Ð‰ôè‘í‘¥Í±½ÍÕÉ”¹‘…Ñ…Í•Ð¹µ½‘•ñðˆ‰õ€éÕÉ•¹Ðü‰ÕÉ•¹Ðˆè‰½µÁ…Ðˆì(€€€¥˜¡‘¥Í±½ÍÕÉ”¹‘…Ñ…Í•Ð¹±½…±5½‘”„ôõµ½‘”¥í‘¥Í±½ÍÕÉ”¹‘…Ñ…Í•Ð¹±½…±5½‘”õµ½‘”í‘¥Í±½ÍÕÉ”¹½Á•¸õÕÉ•¹Ðíô(€õ•±Í”¥˜¡‘¥Í±½ÍÕÉ”˜™‘¥Í±½ÍÕÉ”¹‘…Ñ…Í•Ð¹±½…±5½‘”¥ì(€€€‘•±•Ñ”‘¥Í±½ÍÕÉ”¹‘…Ñ…Í•Ð¹±½…±5½‘”í‘¥Í±½ÍÕÉ”¹½Á•¸õ‘¥Í±½ÍÕÉ”¹‘…Ñ…Í•Ð¹µ½‘”„ôô‰É½ÕÑ¥¹”ˆì(€ô(€¥˜¡‘¥Í±½ÍÕÉ”˜™ÕÉÉ•¹ÑY¥•Üôôô‰É•ÍÕ±ÑÌˆ˜™Á…¹•°¹‘…Ñ…Í•Ð¹±…ˆØÉI•ÍÕ±ÑÑÑ•¹Ñ¥½¸ôôô‰ÑÉÕ”ˆ¥ì(€€€½¹ÍÐµ½‘”ô‰É•ÍÕ±Ðµ…ÑÑ•¹Ñ¥½¸èˆ­Ñ½¹”¬ˆèˆ­¹•áÐì(€€€¥˜¡‘¥Í±½ÍÕÉ”¹‘…Ñ…Í•Ð¹±…ˆØÉ5½‘”„ôõµ½‘”¥í‘¥Í±½ÍÕÉ”¹‘…Ñ…Í•Ð¹±…ˆØÉ5½‘”õµ½‘”í‘¥Í±½ÍÕÉ”¹½Á•¸õÑÉÕ”íô(€õ•±Í”¥˜¡‘¥Í±½ÍÕÉ”¥‘•±•Ñ”‘¥Í±½ÍÕÉ”¹‘…Ñ…Í•Ð¹±…ˆØÉ5½‘”ì(€€¼¼Ñ¥Ù”É•ÍÕ±ÐÁÉ½É•ÍÌ…±É•…‘ä¡…Ì¥ÑÌ½Ý¸Ù¥Í¥‰±”ÉÕ¸µ…É¸(€¥˜¡½Ñ¡•È¥½Ñ¡•È¹‘…Ñ…Í•Ð¹ÍÕÁÁÉ•ÍÍ•õMÑÉ¥¹œ¡ÕÉÉ•¹ÑY¥•Üôôô‰É•ÍÕ±ÑÌˆ˜™ÍÑ…Ñ”¹ÉÕ¹¹¥¹œ˜™¹•áÐôôô‰É•ÍÕ±ÑÌˆ˜˜…¡…ÍÉÉ½È¤ì(€‘•Í¥¹A±…•9½Ñ¥” ¤ì)ô(¼¼1…ˆØÄèÁÉ•Í•¹Ñ…Ñ¥½¸½¹±ä¸á¥ÍÑ¥¹œ¹½Ñ¥”Ñ•áÐ½±…ÍÌ…¹…±°…‘µ¥ÍÍ¥½¸±½¥ŒÉ•µ…¥¸…ÕÑ¡½É¥Ñ…Ñ¥Ù”¸(¼¼-••À„‰½Õ¹‘•ÁÉ•Í•¹Ñ…Ñ¥½¸µ½¹±äÅÕ•Õ”ìÉ½ÕÑ¥¹”ÕÁ‘…Ñ•Ì¹•Ù•È‘¥Íµ¥ÍÌ„Á•¹‘¥¹œ…±•ÉÐ¸)½¹ÍÐ±…ˆØÅA•¹‘¥¹ÉÉ½ÉÌõmtí±•Ð±…ˆØÅ­¹½Ý±•‘•‘ÉÉ½Èôˆˆ±±…ˆØÅ=µ¥ÑÑ•‘ÉÉ½ÉÌôÀì)™Õ¹Ñ¥½¸‘•Í¥¹I•½É‘9½Ñ¥”¡µ•ÍÍ…”±•ÉÉ½È±ÁÉ•Í•¹Ñ…Ñ¥½¸¥ì(€¥˜ …•ÉÉ½È¥í±…ˆØÅ­¹½Ý±•‘•‘ÉÉ½ÈôˆˆíÉ•ÑÕÉ¸íô(€¥˜¡ÁÉ•Í•¹Ñ…Ñ¥½¸ôôô‰¥¹±¥¹”‰ñð…µ•ÍÍ…•ññµ•ÍÍ…”ôôõ±…ˆØÅ­¹½Ý±•‘•‘ÉÉ½È¥É•ÑÕÉ¸ì(€¥˜¡±…ˆØÅA•¹‘¥¹ÉÉ½ÉÌ¹¥¹±Õ‘•Ì¡MÑÉ¥¹œ¡µ•ÍÍ…”¤¤¥É•ÑÕÉ¸ì(€¥˜¡±…ˆØÅA•¹‘¥¹ÉÉ½ÉÌ¹±•¹Ñ øôÔ¥í±…ˆØÅ=µ¥ÑÑ•‘ÉÉ½ÉÌ¬¬íÉ•ÑÕÉ¸íô(€±…ˆØÅA•¹‘¥¹ÉÉ½ÉÌ¹ÁÕÍ ¡MÑÉ¥¹œ¡µ•ÍÍ…”¤¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹A±…•9½Ñ¥” ¥ì(€½¹ÍÐ¹½Ñ¥”ô ‰¹½Ñ¥”ˆ¤±¡½µ”ô ‰‘•Í¥¸µ¹½Ñ¥”µ¡½µ”ˆ¤±É••¥ÁÐô ‰‘•Í¥¸µÉ•ÍÑ½É”µÉ••¥ÁÐˆ¤±…±•ÉÐô ‰±…ˆØÄµÉ¥Ñ¥…°µ…±•ÉÐˆ¤±…±•ÉÑ5•ÍÍ…”ô ‰±…ˆØÄµ…±•ÉÐµµ•ÍÍ…”ˆ¤ì(€¥˜ …¹½Ñ¥•ñð…¡½µ•ñð…É••¥ÁÑñð……±•ÉÑñð……±•ÉÑ5•ÍÍ…”¥É•ÑÕÉ¸ì(€É••¥ÁÐ¹¡¥‘‘•¸õÑÉÕ”í¡½µ”¹¡¥‘‘•¸õÑÉÕ”ì(€½¹ÍÐ­•äõÕÉÉ•¹ÑY¥•Üôôô‰Í•ÑÑ¥¹Ìˆ˜™Ý¥¹‘½Ü¹µ…Ñ¡5•‘¥„ü¸ ˆ¡µ…àµÝ¥‘Ñ èäØÁÁà¤ˆ¤ü¹µ…Ñ¡•Ìü‰Í•ÑÑ¥¹Ìµ¹…ÉÉ½ÜˆéÕÉÉ•¹ÑY¥•Üì(€½¹ÍÐÑ…É•Ðô ‰±…ˆØÄµ¹½Ñ¥”´ˆ­­•ä¥ñð ‰±…ˆØÄµ¹½Ñ¥”µ½ÁÑ¥µ¥é•Èˆ¤ì(€¥˜¡Ñ…É•Ð˜™¹½Ñ¥”¹Á…É•¹Ñ9½‘”„ôõÑ…É•Ð¥Ñ…É•Ð¹…ÁÁ•¹¡¹½Ñ¥”¤ì(€½¹ÍÐ…Ñ¥½¹Ìô ‰±…ˆØÄµ¹½Ñ¥”µ…Ñ¥½¹Ìˆ¤í¥˜¡Ñ…É•Ð˜™…Ñ¥½¹Ì˜™…Ñ¥½¹Ì¹Á…É•¹Ñ9½‘”„ôõÑ…É•Ð¥Ñ…É•Ð¹…ÁÁ•¹¡…Ñ¥½¹Ì¤ì(€½¹ÍÐÁ•¹‘¥¹œõ±…ˆØÅA•¹‘¥¹ÉÉ½ÉÍlÁuñðˆˆì(€¥˜¡…±•ÉÑ5•ÍÍ…”¹Ñ•áÑ½¹Ñ•¹Ð„ôõÁ•¹‘¥¹œ¥…±•ÉÑ5•ÍÍ…”¹Ñ•áÑ½¹Ñ•¹ÐõÁ•¹‘¥¹œì(€½¹ÍÐÑ¥Ñ±”ô‹¶fW²vã²vÐƒ¶V²jS¶Vpƒ²b“®–`ˆ¬¡±…ˆØÅA•¹‘¥¹ÉÉ½ÉÌ¹±•¹Ñ øÄüˆƒ
Ü€ˆ­±…ˆØÅA•¹‘¥¹ÉÉ½ÉÌ¹±•¹Ñ ¬‹ªÆÐˆèˆˆ¤¬¡±…ˆØÅ=µ¥ÑÑ•‘ÉÉ½ÉÌüˆƒ
Üƒ²ÚSªÂ ƒªâÃ®†t€ˆ­±…ˆØÅ=µ¥ÑÑ•‘ÉÉ½ÉÌ¬‹ªÆÓ²v ƒ¶fS®¦Ðƒ²ž®. ƒ¶fW²vàˆèˆˆ¤ì(€¥˜  ‰±…ˆØÄµ…±•ÉÐµÑ¥Ñ±”ˆ¤¹Ñ•áÑ½¹Ñ•¹Ð„ôõÑ¥Ñ±”¤ ‰±…ˆØÄµ…±•ÉÐµÑ¥Ñ±”ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÑ¥Ñ±”ì(€…±•ÉÐ¹¡¥‘‘•¸ô…Á•¹‘¥¹œì(€½¹ÍÐµ•ÍÍ…”õ¹½Ñ¥”¹Ñ•áÑ½¹Ñ•¹Ð±¡•…‘¥¹œô ‰ÕÍ•ÈµÕ¥‘”µÑ¥Ñ±”ˆ¤ü¹Ñ•áÑ½¹Ñ•¹Ð±‘•Ñ…¥°ô ‰ÕÍ•ÈµÕ¥‘”µ‘•Ñ…¥°ˆ¤ü¹Ñ•áÑ½¹Ñ•¹Ð±Õ¥‘”ô ‰ÕÍ•ÈµÕ¥‘”ˆ¤ì(€½¹ÍÐÕ¥‘•Y¥Í¥‰±”õÕ¥‘”˜™Õ¥‘”¹•Ñ±¥•¹ÑI•ÑÌ ¤¹±•¹Ñ øÀì(€€¼¼-••À•á…ÐÍ½ÕÉ”Ñ•áÐ…Ù…¥±…‰±”ì…Ù½¥Í¡½Ý¥¹œ¥ÐÑÝ¥”Ý¡•¸Ñ¡”Í…µ”™…¥±ÕÉ”½È…Ñ¥Ù”Á¡…Í”¥ÌÙ¥Í¥‰±”¸(€½¹ÍÐ‘ÕÁ±¥…Ñ”õ	½½±•…¸¡µ•ÍÍ…”˜˜ ¡Á•¹‘¥¹œ˜™µ•ÍÍ…”ôôõÁ•¹‘¥¹œ˜™¹½Ñ¥”¹±…ÍÍ1¥ÍÐ¹½¹Ñ…¥¹Ì ‰•ÉÉ½Èˆ¤¥ñð(€€€€¡Õ¥‘•Y¥Í¥‰±”˜˜¡µ•ÍÍ…”ôôõ‘•Ñ…¥±ññµ•ÍÍ…”ôôõ¡•…‘¥¹œ¬ˆƒ
Ü€ˆ­‘•Ñ…¥°¤¤¤¤ì(€½¹ÍÐÉ•ÍÑ½É”ô…¹½Ñ¥”¹±…ÍÍ1¥ÍÐ¹½¹Ñ…¥¹Ì ‰•ÉÉ½Èˆ¤˜˜½{ªâÃ²†Ðƒ²ã²c
ß²z®‚”ƒ®Î×²n@ƒ²ÇªÎÔƒ
ÜlÀ´å„µ™uìÈÁôƒ
Üƒ² 9…Ñ¥Ù”ƒªÎ²
À€Ã¶j0¼¹Ñ•ÍÐ¡µ•ÍÍ…”¤ì(€¹½Ñ¥”¹‘…Ñ…Í•Ð¹±…ˆØÅI•ÍÑ½É”õMÑÉ¥¹œ¡É•ÍÑ½É”¤ì(€¥˜¡É•ÍÑ½É”¥¹½Ñ¥”¹Ñ¥Ñ±”õµ•ÍÍ…”í•±Í”¹½Ñ¥”¹É•µ½Ù•ÑÑÉ¥‰ÕÑ” ‰Ñ¥Ñ±”ˆ¤ì(€¹½Ñ¥”¹¡¥‘‘•¸õ‘ÕÁ±¥…Ñ•ñð…µ•ÍÍ…”ì(€‘•Í¥¹UÁ‘…Ñ•IÕ¹½± ¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹­¹½Ý±•‘•9½Ñ¥” ¥ì(€±…ˆØÅ­¹½Ý±•‘•‘ÉÉ½Èõ±…ˆØÅA•¹‘¥¹ÉÉ½ÉÌ¹Í¡¥™Ð ¥ñðˆˆì(€¥˜ …±…ˆØÅA•¹‘¥¹ÉÉ½ÉÌ¹±•¹Ñ ¥±…ˆØÅ=µ¥ÑÑ•‘ÉÉ½ÉÌôÀì(€‘•Í¥¹A±…•9½Ñ¥” ¤ì(€½¹ÍÐ¹½Ñ¥”ô ‰¹½Ñ¥”ˆ¤í¥˜ …±…ˆØÅA•¹‘¥¹ÉÉ½ÉÌ¹±•¹Ñ ˜™¹½Ñ¥”˜˜…¹½Ñ¥”¹¡¥‘‘•¸¥¹½Ñ¥”¹™½ÕÌü¸¡íÁÉ•Ù•¹ÑMÉ½±°éÑÉÕ•ô¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹½µÁ…Ñ½¹ÍÕµ…‰±•MÑ…ÑÕÌ¡¹½‘”¥ì(€¥˜ …¹½‘•ñð…¹½‘”¹‘…Ñ…Í•Ð¥É•ÑÕÉ¸ì(€€¼¼AÉ•Í•ÉÙ”…±°Í½ÕÉ”ÍÑÉ¥¹Ì°¥¹±Õ‘¥¹œÕ¹­¹½Ý¸…¹™…¥±ÕÉ”½¹‘¥Ñ¥½¹Ì¸(€½¹ÍÐÉ½ÕÑ¥¹”õl‹¶V²jS¶Vpƒ¶fW²vã²v ƒªÎ²
Àƒ².s²zDƒ².pƒ²ž¶Z'¶V§®.#®.¸ˆ°‹²ƒ¶w¶Vpƒ²v3².w²ró®†pƒªÎ²
Ã¶V§®.#®.¸M¥µÕ±…Ñ¥½¹É…™Ó²^C²pƒ²ž²nC¶Vc²ž ƒ²V+²ró®¦Ðƒ².“¶Z$ƒ².pƒ²V#®
Ó¶V§®.#®.¸ˆ°‹²ƒ¶w¶Vpƒ®²ó²V÷²ró®†pƒªÎ²
Ã¶V§®.#®.¸M¥µÕ±…Ñ¥½¹É…™Ó²^C²pƒ²ž²nC¶Vc²ž ƒ²V+²ró®¦Ðƒ².“¶Z$ƒ².pƒ²V#®
Ó¶V§®.#®.¸‰tì(€¹½‘”¹‘…Ñ…Í•Ð¹‘•Í¥¹I½ÕÑ¥¹”õMÑÉ¥¹œ¡É½ÕÑ¥¹”¹¥¹±Õ‘•Ì¡¹½‘”¹Ñ•áÑ½¹Ñ•¹Ð¤¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹Må¹5•‘¥…•Ñ…¥±Ì ¥ì(€½¹ÍÐµ•‘¥„ô ‰Í•…Í½¸µÁÉ•Í•¹Ñ…Ñ¥½¸µÍÑ…ÑÕÌµ™…ÑÌˆ¤±‘•Ñ…¥±Ìô ‰‘•Í¥¸µµ•‘¥„µ‘•Ñ…¥±Ìˆ¤ì(€¥˜ …µ•‘¥…ñð…‘•Ñ…¥±Ì¥É•ÑÕÉ¸ì(€‘•Ñ…¥±Ì¹¡¥‘‘•¸õµ•‘¥„¹¡¥‘‘•¸ì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µµ•‘¥„µÑ¥Ñ±”ˆ±µ•‘¥„¹ÅÕ•ÉåM•±•Ñ½È ˆ¹Í•ÑÑ¥¹ÌµÍÑ…ÑÕÌµ¡•…ˆ¤ü¹Ñ•áÑ½¹Ñ•¹Ññð‹²
³²j§²zC²j¤ƒ¶Fs².pƒ²zC®Ž0ˆ¤ì(€‘•Ñ…¥±Ì¹‘…Ñ…Í•Ð¹ÍÑ…Ñ”õµ•‘¥„¹‘…Ñ…Í•Ð¹ÍÑ…Ñ•ñðˆˆì)ô)™Õ¹Ñ¥½¸‘•Í¥¹ÁÁ±å•…É1…å½ÕÐ¡µ½‘”¥ì(€¥˜ …‘½Õµ•¹Ð¹‰½‘äü¹‘…Ñ…Í•Ð¥É•ÑÕÉ¸ì(€‘½Õµ•¹Ð¹‰½‘ä¹‘…Ñ…Í•Ð¹•…É1…å½ÕÐõµ½‘”ì(€½¹ÍÐ½¹ÑÉ½°ô ‰‘•Í¥¸µ•…Èµ±…å½ÕÐˆ¤í¥˜¡½¹ÑÉ½°¥½¹ÑÉ½°¹Ù…±Õ”õµ½‘”ì(€™½È¡½¹ÍÐ¥½˜l‰‘•Í¥¸µÍ•±•Ñ•µÑÉ¥¹­•ÑÌˆ°‰•ÅÕ¥Áµ•¹ÐµÍ•±•Ñ•µÍÁ•¥…±Ì‰t¥ì(€€€½¹ÍÐÍÕµµ…Éäô¡¥¤±¡½ÍÐõÍÕµµ…Éäü¹Á…É•¹Ñ9½‘”±™¥±Ñ•Èõ¡½ÍÐü¹ÅÕ•ÉåM•±•Ñ½Èü¸ ˆ¹•ÅÕ¥Áµ•¹Ðµ™¥±Ñ•Èˆ¤ì(€€€¥˜ …ÍÕµµ…Éåñð…™¥±Ñ•È¥½¹Ñ¥¹Õ”ì(€€€¥˜¡µ½‘”ôôô‰Í•±•Ñ•ˆ¥í¥˜¡ÍÕµµ…Éä¹¹•áÑ±•µ•¹ÑM¥‰±¥¹œ„ôõ™¥±Ñ•È¥¡½ÍÐ¹¥¹Í•ÉÑ	•™½É”¡ÍÕµµ…Éä±™¥±Ñ•È¤íô(€€€•±Í”¥˜¡™¥±Ñ•È¹¹•áÑ±•µ•¹ÑM¥‰±¥¹œ„ôõÍÕµµ…Éä¥¡½ÍÐ¹¥¹Í•ÉÑ	•™½É”¡™¥±Ñ•È±ÍÕµµ…Éä¤ì(€ô)ô()™Õ¹Ñ¥½¸‘•Í¥¹AÉ•™Ì¡É…Ü¥ì(€½¹ÍÐàõÉ…Ü˜™ÑåÁ•½˜É…Üôôô‰½‰©•ÐˆýÉ…Üéíôì(€½¹ÍÐ‰½Õ¹ô¡Ø±µ¥¸±µ…à±™…±±‰…¬¤ôù9Õµ‰•È¹¥Í%¹Ñ••È¡Ø¤˜™Øøõµ¥¸˜™Øðõµ…àýØé™…±±‰…¬ì(€É•ÑÕÉ¸íÑ¡•µ”é‘•Í¥¹Q¡•µ•Ì¹¥¹±Õ‘•Ì¡à¹Ñ¡•µ”¤ýà¹Ñ¡•µ”é‘•Í¥¹•™…Õ±Ð¹Ñ¡•µ”°(€€€Í•¹”él‰„ˆ°‰ˆ‰t¹¥¹±Õ‘•Ì¡à¹Í•¹”¤ýà¹Í•¹”é‘•Í¥¹•™…Õ±Ð¹Í•¹”°(€€€„é‰½Õ¹¡à¹„°ÌÔ°ÄÀÀ°äÈ¤±ˆé‰½Õ¹¡à¹ˆ°Ô°ÄÐÀ°ÄÄÀ¤±ÍÕÉ™…”é‰½Õ¹¡à¹ÍÕÉ™…”°À°ÄÀÀ°ÔÀ¤±¥½¹ÌéÑåÁ•½˜à¹¥½¹Ìôôô‰‰½½±•…¸ˆýà¹¥½¹ÌéÑÉÕ”°(€€€Ñ…‰MÑå±”é‘•Í¥¹Q…‰MÑå±•Ì¹¥¹±Õ‘•Ì¡à¹Ñ…‰MÑå±”¤ýà¹Ñ…‰MÑå±”é‘•Í¥¹•™…Õ±Ð¹Ñ…‰MÑå±”±•…É1…å½ÕÐéà¹•…É1…å½ÕÐôôô‰Í•±•Ñ•ˆü‰Í•±•Ñ•ˆè‰±¥ÍÐ‰ôì)ô)™Õ¹Ñ¥½¸‘•Í¥¹ÁÁ±åAÉ•™Ì¡Í…Ù”õ™…±Í”¥ì(€¥˜ …‘•Í¥¹U¤¹É•…‘ä¥É•ÑÕÉ¸ì(€½¹ÍÐÀõ‘•Í¥¹U¤¹Í•ÑÑ¥¹Ìõ‘•Í¥¹AÉ•™Ì¡‘•Í¥¹U¤¹Í•ÑÑ¥¹Ì¤ì(€‘½Õµ•¹Ð¹‰½‘ä¹‘…Ñ…Í•Ð¹Ñ¡•µ”õÀ¹Ñ¡•µ”í‘½Õµ•¹Ð¹‰½‘ä¹‘…Ñ…Í•Ð¹Í•¹”õÀ¹Í•¹”ì(€‘½Õµ•¹Ð¹‰½‘ä¹‘…Ñ…Í•Ð¹¡•…‘¥¹%½¹ÌõMÑÉ¥¹œ¡À¹¥½¹Ì¤ì(€‘½Õµ•¹Ð¹‰½‘ä¹‘…Ñ…Í•Ð¹Ñ…‰MÑå±”õÀ¹Ñ…‰MÑå±”ì(€‘•Í¥¹ÁÁ±å•…É1…å½ÕÐ¡À¹•…É1…å½ÕÐ¤ì(€½¹ÍÐÑ…‰MÑå±•½¹ÑÉ½°ô ‰‘•Í¥¸µÑ…ˆµÍÑå±”ˆ¤í¥˜¡Ñ…‰MÑå±•½¹ÑÉ½°¥Ñ…‰MÑå±•½¹ÑÉ½°¹Ù…±Õ”õÀ¹Ñ…‰MÑå±”ì(€‘½Õµ•¹Ð¹‘½Õµ•¹Ñ±•µ•¹Ð¹ÍÑå±”¹Í•ÑAÉ½Á•ÉÑä ˆ´µ„µÍÑÉ•¹Ñ ˆ±MÑÉ¥¹œ¡À¹„¼ÄÀÀ¤¤ì(€‘½Õµ•¹Ð¹‘½Õµ•¹Ñ±•µ•¹Ð¹ÍÑå±”¹Í•ÑAÉ½Á•ÉÑä ˆ´µˆµÍÑÉ•¹Ñ ˆ±MÑÉ¥¹œ¡À¹ˆ¼ÄÀÀ¤¤ì(€€¼¼A±…Ñ”½Á…¥Ñä½¹±äì™¥•±Ñ¥¹Ð…¹‰…­‘É½ÀÍÑÉ•¹Ñ¡ÌÉ•µ…¥¸¥¹‘•Á•¹‘•¹Ð¸(€‘½Õµ•¹Ð¹‰½‘ä¹ÍÑå±”¹Í•ÑAÉ½Á•ÉÑä ˆ´µÁ±…Ñ”µ…±Á¡„ˆ±MÑÉ¥¹œ¡À¹ÍÕÉ™…”ðôÔÀüÄÀÀµÀ¹ÍÕÉ™…”¨¸äÈèÔÐ´¡À¹ÍÕÉ™…”´ÔÀ¤¨Ä¸Àà¤¬ˆ”ˆ¤ì(€‘½Õµ•¹Ð¹‰½‘ä¹ÍÑå±”¹Í•ÑAÉ½Á•ÉÑä ˆ´µÉ…¥°µ…±Á¡„ˆ±MÑÉ¥¹œ¡À¹ÍÕÉ™…”ðôÔÀüÄÀÀµÀ¹ÍÕÉ™…”¨Ä¸ÄèÐÔ´¡À¹ÍÕÉ™…”´ÔÀ¤¨¸ä¤¬ˆ”ˆ¤ì(€‘½Õµ•¹Ð¹‰½‘ä¹ÍÑå±”¹Í•ÑAÉ½Á•ÉÑä ˆ´µÁ±…Ñ”µ‰±ÕÈˆ±MÑÉ¥¹œ¡À¹ÍÕÉ™…”ðôÔÀüÜè ÄÀÀµÀ¹ÍÕÉ™…”¤¨¸ÄÐ¤¬‰Áàˆ¤ì(€‘½Õµ•¹Ð¹‰½‘ä¹ÍÑå±”¹Í•ÑAÉ½Á•ÉÑä ˆ´µÉ…¥°µ‰±ÕÈˆ±MÑÉ¥¹œ¡À¹ÍÕÉ™…”ðôÔÀüàè ÄÀÀµÀ¹ÍÕÉ™…”¤¨¸ÄØ¤¬‰Áàˆ¤ì(€€ ‰‘•Í¥¸µÍÕÉ™…”µ¥¹Ñ•¹Í¥Ñäˆ¤¹Ù…±Õ”õMÑÉ¥¹œ¡À¹ÍÕÉ™…”¤ì ‰‘•Í¥¸µÍÕÉ™…”µÙ…±Õ”ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõMÑÉ¥¹œ¡À¹ÍÕÉ™…”¤ì(€€ ‰‘•Í¥¸µÑ¡•µ”ˆ¤¹Ù…±Õ”õÀ¹Ñ¡•µ”ì ‰‘•Í¥¸µ„µ¥¹Ñ•¹Í¥Ñäˆ¤¹Ù…±Õ”õMÑÉ¥¹œ¡À¹„¤ì(€€ ‰‘•Í¥¸µˆµ¥¹Ñ•¹Í¥Ñäˆ¤¹Ù…±Õ”õMÑÉ¥¹œ¡À¹ˆ¤ì ‰‘•Í¥¸µ¡•…‘¥¹œµ¥½¹Ìˆ¤¹¡•­•õÀ¹¥½¹Ìì(€€ ‰‘•Í¥¸µ„µÙ…±Õ”ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõMÑÉ¥¹œ¡À¹„¤ì ‰‘•Í¥¸µˆµÙ…±Õ”ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõMÑÉ¥¹œ¡À¹ˆ¤ì(€€ ‰‘•Í¥¸µÍ•¹”µ¹…µ”ˆ¤¹Ñ•áÑ½¹Ñ•¹ÐõÀ¹Í•¹”ôôô‰„ˆü‹ªÞã®vó®6Ã²vÓ²`ƒ®ÂÃªÊôˆè‹²vÓ®¾ã²ž ƒ®ÂÃªÊôˆì(€™½È¡½¹ÍÐˆ½˜‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½É±° ‰m‘…Ñ„µ‘•Í¥¸µÍ•¹•tˆ¤¥ˆ¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µÁÉ•ÍÍ•ˆ±MÑÉ¥¹œ¡ˆ¹‘…Ñ…Í•Ð¹‘•Í¥¹M•¹”ôôõÀ¹Í•¹”¤¤ì(€¥˜¡Í…Ù”¥ÑÉåí±½…±MÑ½É…”¹Í•Ñ%Ñ•´¡‘•Í¥¹AÉ•™Í-•ä±)M=8¹ÍÑÉ¥¹¥™ä¡À¤¤íõ…Ñ¡íô)ô(¼¼1…ˆÔàè¹…Ù¥…Ñ¥½¸•½µ•ÑÉä½¹±äì¹•Ù•È¡…¹•Ì¥¹ÁÕÐ½Í•ÍÍ¥½¸½Ý¹•ÉÍ¡¥À¸)™Õ¹Ñ¥½¸‘•Í¥¹MÉ½±±¡É½µ” ¥ì(€½¹ÍÐ¡•…‘•Èõ‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½È ˆ¹Ñ½Á‰…Èˆ¤±Ñ…‰Ìõ‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½È ˆ¹Ñ…Í¬µÑ…‰Ìˆ¤ì(€½¹ÍÐ¡•…‘•É	½ÑÑ½´õ¡•…‘•Èü¹•Ñ	½Õ¹‘¥¹±¥•¹ÑI•Ð ¤¹‰½ÑÑ½µñðÀì(€½¹ÍÐÍÑ¥­äõ	½½±•…¸¡Ñ…‰Ìü¹•Ñ±¥•¹ÑI•ÑÌ ¤¹±•¹Ñ ˜™•Ñ½µÁÕÑ•‘MÑå±”¡Ñ…‰Ì¤¹Á½Í¥Ñ¥½¸ôôô‰ÍÑ¥­äˆ¤ì(€É•ÑÕÉ¸í¡•…‘•È±Ñ…‰Ì±¡•…‘•É	½ÑÑ½´±ÍÑ¥­åôì)ô)™Õ¹Ñ¥½¸‘•Í¥¹%¹¥ÑMÉ½±±M…™•Ñä ¥ì(€½¹ÍÐí¡•…‘•È±Ñ…‰Íôõ‘•Í¥¹MÉ½±±¡É½µ” ¤ì(€½¹ÍÐÕÁ‘…Ñ”ô ¤ôùì(€€€½¹ÍÐí¡•…‘•É	½ÑÑ½´±Ñ…‰Ì±ÍÑ¥­åôõ‘•Í¥¹MÉ½±±¡É½µ” ¤ì(€€€½¹ÍÐÑ…‰¹õÍÑ¥­äü¡Á…ÉÍ•±½…Ð¡•Ñ½µÁÕÑ•‘MÑå±”¡Ñ…‰Ì¤¹Ñ½À¥ññ¡•…‘•É	½ÑÑ½´¤­Ñ…‰Ì¹½™™Í•Ñ!•¥¡ÐèÀì(€€€‘½Õµ•¹Ð¹‘½Õµ•¹Ñ±•µ•¹Ð¹ÍÑå±”¹Í•ÑAÉ½Á•ÉÑä ˆ´µ‘•Í¥¸µÍÉ½±°µÍ…™”µÑ½Àˆ±5…Ñ ¹•¥°¡5…Ñ ¹µ…à¡¡•…‘•É	½ÑÑ½´±Ñ…‰¹¤¬à¤¬‰Áàˆ¤ì(€ôì(€¥˜¡ÑåÁ•½˜I•Í¥é•=‰Í•ÉÙ•È„ôô‰Õ¹‘•™¥¹•ˆ¥ì(€€€½¹ÍÐ½‰Í•ÉÙ•Èõ¹•ÜI•Í¥é•=‰Í•ÉÙ•È¡ÕÁ‘…Ñ”¤ì(€€€¥˜¡¡•…‘•È¥½‰Í•ÉÙ•È¹½‰Í•ÉÙ”¡¡•…‘•È¤í¥˜¡Ñ…‰Ì¥½‰Í•ÉÙ•È¹½‰Í•ÉÙ”¡Ñ…‰Ì¤ì(€ô(€Ý¥¹‘½Ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰É•Í¥é”ˆ±ÕÁ‘…Ñ”¤íÕÁ‘…Ñ” ¤ì(€€¼¼9…Ñ¥Ù”™½ÕÌµ…äÍÑ…äÕ¹‘•ÈÍÑ¥­ä¡É½µ”•Ù•¸Ý¡•¸Ñ•¡¹¥…±±ä¥¸Ñ¡”Ù¥•ÝÁ½ÉÐ¸(€‘½Õµ•¹Ð¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰™½ÕÍ¥¸ˆ±•Ù•¹Ðôùì(€€€½¹ÍÐÑ…É•Ðõ•Ù•¹Ð¹Ñ…É•Ðì(€€€¥˜ „¡Ñ…É•Ð¥¹ÍÑ…¹•½˜!Q51±•µ•¹Ð¥ññÑ…É•Ð¹±½Í•ÍÐ ˆ¹Ñ½Á‰…È±‘¥…±½œ±mÉ½±”õ‘¥…±½tˆ¥ññÑ…É•Ð¹±…ÍÍ1¥ÍÐ¹½¹Ñ…¥¹Ì ‰¡½¥”µ¹…Ñ¥Ù”µÍ•±•Ðˆ¤¥É•ÑÕÉ¸ì(€€€É•ÅÕ•ÍÑ¹¥µ…Ñ¥½¹É…µ”  ¤ôùì(€€€€€¥˜¡‘½Õµ•¹Ð¹…Ñ¥Ù•±•µ•¹Ð„ôõÑ…É•Ññð…Ñ…É•Ð¹•Ñ±¥•¹ÑI•ÑÌ ¤¹±•¹Ñ ¥É•ÑÕÉ¸ì(€€€€€½¹ÍÐí¡•…‘•É	½ÑÑ½´±Ñ…‰Ì±ÍÑ¥­åôõ‘•Í¥¹MÉ½±±¡É½µ” ¤±ÈõÑ…É•Ð¹•Ñ	½Õ¹‘¥¹±¥•¹ÑI•Ð ¤ì(€€€€€¥˜¡ÍÑ¥­ä˜™Ñ…‰Ì¹½¹Ñ…¥¹Ì¡Ñ…É•Ð¤¥É•ÑÕÉ¸ì(€€€€€±•ÐÍ…™”õ¡•…‘•É	½ÑÑ½´¬àì(€€€€€¥˜¡ÍÑ¥­ä¥í½¹ÍÐÐõÑ…‰Ì¹•Ñ	½Õ¹‘¥¹±¥•¹ÑI•Ð ¤í¥˜¡È¹±•™ÐñÐ¹É¥¡Ð˜™È¹É¥¡ÐùÐ¹±•™Ð˜™Ð¹Ñ½Àñ¡•…‘•É	½ÑÑ½´¬ÌÈ¥Í…™”õ5…Ñ ¹µ…à¡Í…™”±Ð¹‰½ÑÑ½´¬à¤íô(€€€€€¥˜¡È¹Ñ½ÀñÍ…™”˜™È¹‰½ÑÑ½´øÀ˜™È¹¡•¥¡Ððõ¥¹¹•É!•¥¡ÐµÍ…™”¥Ý¥¹‘½Ü¹ÍÉ½±±	ä¡íÑ½ÀéÈ¹Ñ½ÀµÍ…™”±‰•¡…Ù¥½Èè‰¥¹ÍÑ…¹Ð‰ô¤ì(€€€ô¤ì(€ô¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹¡½½Í•Q…Í¬¡­•ä¥ì(€¥˜¡‘•Í¥¹U¤¹Ñ…Í¬ôôõ­•ä¥É•ÑÕÉ¸ì(€½¹ÍÐµ…¥¸õ‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½È ˆ¹…Ñ•±¥•Èµµ…¥¸ˆ¤±í¡•…‘•É	½ÑÑ½µôõ‘•Í¥¹MÉ½±±¡É½µ” ¤ì(€½¹ÍÐÉ•ÑÕÉ¹Q½MÑ…ÉÐõµ…¥¸˜™µ…¥¸¹•Ñ	½Õ¹‘¥¹±¥•¹ÑI•Ð ¤¹Ñ½Àñ¡•…‘•É	½ÑÑ½´¬ÈÀì(€‘•Í¥¹M•ÑQ…Í¬¡­•ä¤ì(€¥˜¡É•ÑÕÉ¹Q½MÑ…ÉÐ¥Ý¥¹‘½Ü¹ÍÉ½±±Q¼¡íÑ½Àé5…Ñ ¹µ…à À±ÍÉ½±±d­µ…¥¸¹•Ñ	½Õ¹‘¥¹±¥•¹ÑI•Ð ¤¹Ñ½Àµ¡•…‘•É	½ÑÑ½´´ÈÀ¤±‰•¡…Ù¥½Èè‰¥¹ÍÑ…¹Ð‰ô¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹M•ÑQ…Í¬¡­•ä¥ì(€¥˜ …‘•Í¥¹U¤¹É•…‘åñð…l‰¡…É…Ñ•Èˆ°‰•¹¡…¹”‰t¹¥¹±Õ‘•Ì¡­•ä¤¥É•ÑÕÉ¸ì(€¥˜¡‘•Í¥¹U¤¹Ñ…Í¬„ôõ­•ä¥ì(€€€¥˜¡•ÅÕ¥Áµ•¹ÑAÉ•Ù¥•ÝÑ¥Ù”¥±½Í•ÅÕ¥Áµ•¹ÑAÉ•Ù¥•Ü¡•ÅÕ¥Áµ•¹ÑAÉ•Ù¥•ÝÑ¥Ù”¹…É¤í‘•Í¥¹U¤¹Ñ…Í¬õ­•äì(€ô(€™½È¡½¹ÍÐ•°½˜‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½É±° ‰m‘…Ñ„µÑ…Í¬µÁ…¹•tˆ¤¥•°¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µÁÉ•ÍÍ•ˆ±MÑÉ¥¹œ¡•°¹‘…Ñ…Í•Ð¹Ñ…Í­A…¹”ôôõ­•ä¤¤ì(€™½È¡½¹ÍÐ¹…µ”½˜l‰¡…É…Ñ•Èˆ°‰•¹¡…¹”‰t¤ ‰‘•Í¥¸µÑ…Í¬´ˆ­¹…µ”¤¹¡¥‘‘•¸õ¹…µ”„ôõ­•äì)ô(¼¼¥ÍÁ±…ä½¹±ä¸±°…±±•ÉÌÉ•Ñ…¥¸Ñ¡•¥È½É¥¥¹…°‰Õ‘•Ð…ÕÑ¡½É¥Ñä…¹•á…ÐÑ•áÐ¸)™Õ¹Ñ¥½¸‘•Í¥¹	Õ‘•ÑQ½Ñ…°¡Ù…±Õ”¥ì(€½¹ÍÐ¹½‘”ô ‰‰Õ‘•ÐµÁÉ•Ù¥•ÜµÑ½Ñ…°ˆ¤í¥˜ …¹½‘”¥É•ÑÕÉ¸ì(€½¹ÍÐµ…Ñ ô½x¡mq±t¬¤ É…Ñ¥¹œ¸¨¤¼¹•á•Œ¡Ù…±Õ”¤ì(€½¹ÍÐ•µÁÑäô ‰‘•Í¥¸µ‰Õ‘•Ðµ•µÁÑäˆ¤ì(€¥˜¡•µÁÑä¥í•µÁÑä¹¡¥‘‘•¸õ	½½±•…¸¡µ…Ñ ¤í•µÁÑä¹Ñ•áÑ½¹Ñ•¹ÐõÙ…±Õ”ôôô‹²"c®>dPƒ²z®‚”ƒ®2ªâÀˆü‹²z®‚”ƒ¶fW²vàƒ¶V²jPˆèˆˆíô(€½¹ÍÐ¡¥¹Ðô ‰±…ˆÈÀÄµµ…¹Õ…°µ¡¥¹Ðˆ¤±µ…¹Õ…°ô ‰µ…¹Õ…°µÐµµ½‘”ˆ¤ü¹¡•­•±¥¹ÁÕÐô ‰™¥¹…±}Pˆ¤ì(€¥˜¡¡¥¹Ð˜™µ…¹Õ…°˜™¥¹ÁÕÐ¥ì(€€€½¹ÍÐ¥¹Ù…±¥õ	½½±•…¸¡¥¹ÁÕÐ¹Ù…±Õ”˜˜…¥¹ÁÕÐ¹Ù…±¥‘¥Ñä¹Ù…±¥¤ì(€€€¡¥¹Ð¹Ñ•áÑ½¹Ñ•¹Ðõ¥¹Ù…±¥üˆÅøÄÀÀ°ÀÀÀƒ®ÊS²r²v`ƒ²‚W²"c®–ðƒ²z®‚—¶Vc²ã²jP¸ˆè‹ªâÃ®š²v`ƒ²*“¶¼ƒ¶>³¶V ƒ
Üƒ².“¶Z$ƒ²‚ƒªÎƒ²‚W²æ`ƒªÊ²štˆì(€€€¡¥¹Ð¹±…ÍÍ1¥ÍÐ¹Ñ½±” ‰±…ˆÈÀÄµ¥¹ÁÕÐµÝ…É¹¥¹œˆ±¥¹Ù…±¥¤ì(€ô(€¥˜¡¹½‘”¹‘…Ñ…Í•Ð¥¹½‘”¹‘…Ñ…Í•Ð¹¹Õµ•É¥ŒõMÑÉ¥¹œ¡	½½±•…¸¡µ…Ñ ¤¤ì(€¥˜¡¹½‘”¹Ñ•áÑ½¹Ñ•¹ÐôôõÙ…±Õ”˜˜ …µ…Ñ¡ññ¹½‘”¹ÅÕ•ÉåM•±•Ñ½Èü¸ ˆ¹‰Õ‘•Ðµ¹Õµ‰•Èˆ¤¤¥É•ÑÕÉ¸ì(€¥˜¡µ…Ñ ˜™¹½‘”¹É•Á±…•¡¥±‘É•¸˜™‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð¥ì(€€€¹½‘”¹É•Á±…•¡¥±‘É•¸¡‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰‰Õ‘•Ðµ¹Õµ‰•Èˆ±µ…Ñ¡lÅt¤±‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰‰Õ‘•ÐµÍ½ÕÉ”ˆ±µ…Ñ¡lÉt¤¤ì(€õ•±Í”¹½‘”¹Ñ•áÑ½¹Ñ•¹ÐõÙ…±Õ”ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹Q•áÐ¡¥±Ù…±Õ”¥í½¹ÍÐ”ô¡¥¤í¥˜¡”˜™”¹Ñ•áÑ½¹Ñ•¹Ð„ôõÙ…±Õ”¥”¹Ñ•áÑ½¹Ñ•¹ÐõÙ…±Õ”íô)™Õ¹Ñ¥½¸‘•Í¥¹9½‘”¡Ñ…œ±±Ì±Ñ•áÐ¥í½¹ÍÐ”õ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð¡Ñ…œ¤í¥˜¡±Ì¥”¹±…ÍÍ9…µ”õ±Ìí¥˜¡Ñ•áÐ„ôõÕ¹‘•™¥¹•¥”¹Ñ•áÑ½¹Ñ•¹ÐõÑ•áÐíÉ•ÑÕÉ¸”íô)™Õ¹Ñ¥½¸‘•Í¥¹¹Ù¥É½¹µ•¹ÑMÕµµ…Éä ¥ì(€¥˜¡ÑåÁ•½˜‘½Õµ•¹Ðôôô‰Õ¹‘•™¥¹•‰ñð…‘½Õµ•¹Ð¹•Ñ±•µ•¹Ñ	å%ü¸ ‰‘•Í¥¸µ•¹Ù¥É½¹µ•¹ÐµÍ¥µŒˆ¤¥É•ÑÕÉ¸ì(€½¹ÍÐÍ¥µŒõÍÑ…Ñ”¹Í¥µAÉ•Á…É•Ñ¥Ù¥Ñäü‹¶fW®ÎÓ
ß²“²æ`ƒ²’Dˆè(€€€Õ¥‘•M¥µ½¹¹•Ñ¥½¹½¹™¥Éµ• ¤ü‹¶b²z°ƒ²z®‚”ƒ²^ÃªÊÀƒ¶fW²vàˆè(€€€™¥•± ‰‰¥¹…Éäˆ¤˜™™¥•± ‰É•Ù¥Í¥½¸ˆ¤ü‹²z³¶fW²vàƒªÂ®*”ˆè‹¶fW²vàƒ¶V²jPˆì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ•¹Ù¥É½¹µ•¹ÐµÍ¥µŒˆ±Í¥µŒ¤ì(€‘•Í¥¹Må¹5•‘¥…•Ñ…¥±Ì ¤ì(€½¹ÍÐ™…ÑÌô ‰Í•…Í½¸µ•¹Ù¥É½¹µ•¹ÐµÍÑ…ÑÕÌµ™…ÑÌˆ¤ì(€½¹ÍÐ‰Õ¥±‘¥¹œõÍÑ…Ñ”¹‰ÕÍä˜˜„ ‰Í•…Í½¸µ‰Õ¥±µÉÕ¹¹¥¹œˆ¤¹¡¥‘‘•¸ì(€½¹ÍÐÍ½Á”õ™…ÑÌü¹‘…Ñ…Í•Ð¹‘•Í¥¹I••¥ÁÑM½Á•ñð‹¶fcªÊôƒ²jS²Ê´ˆì(€½¹ÍÐÙ•É‘¥Ðõ™…ÑÌü¹‘…Ñ…Í•Ð¹ÍÑ…Ñ”ì(€½¹ÍÐ¡•­±¥ÍÐô ‰Í•…Í½¸µ‰Õ¥±µ¡•­±¥ÍÐµÁ…¹•°ˆ¤ì(€¥˜¡¡•­±¥ÍÐ˜˜…¡•­±¥ÍÐ¹¡¥‘‘•¸¥ì(€€€½¹ÍÐµ½‘”õ‰Õ¥±‘¥¹ññÙ•É‘¥Ð„ôô‰½¬ˆü‰…ÑÑ•¹Ñ¥½¸ˆè‰É•½Éˆì(€€€¥˜¡¡•­±¥ÍÐ¹‘…Ñ…Í•Ð¹‘•Í¥¹5½‘”„ôõµ½‘”¥í¡•­±¥ÍÐ¹‘…Ñ…Í•Ð¹‘•Í¥¹5½‘”õµ½‘”í¡•­±¥ÍÐ¹½Á•¸õµ½‘”ôôô‰…ÑÑ•¹Ñ¥½¸ˆíô(€ô(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ•¹Ù¥É½¹µ•¹ÐµÉ••¥ÁÐµ±…‰•°ˆ±‰Õ¥±‘¥¹œü(€€€€‹¶fcªÊôƒ¶fW²vàƒªâÃ®†tƒ
Üƒ²V®z`ƒ²ž¶Z$ƒ®.£ªÎ®*Pƒ¶b²z°ƒ²jS²Ê´ƒªâÃ²’ ˆè(€€€€‹²ÖsªÞð€ˆ­Í½Á”¬ˆƒ¶fW²vàƒªâÃ®†tˆ¤ì(€€ ‰‘•Í¥¸µ•¹Ù¥É½¹µ•¹ÐµÉ••¥ÁÐµ±…‰•°ˆ¤¹¡¥‘‘•¸ô…™…ÑÍññ™…ÑÌ¹¡¥‘‘•¸ì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ•¹Ù¥É½¹µ•¹ÐµÉ••¥ÁÐˆ±‰Õ¥±‘¥¹œü¡ÍÑ…Ñ”¹Í•…Í½¹Y…É¥…¹ÑÑ¥Ù¥Ñäü‹²ƒ¶tƒªÖ³²Äƒ²’®æƒ²’Dˆè‹¶fcªÊôƒ²’®æƒ²’Dˆ¤è(€€€€…™…ÑÍññ™…ÑÌ¹¡¥‘‘•¸ü‹ªâÃ®†tƒ¶fW²vàƒ²‚ˆéÍ½Á”¬ˆƒ
Ü€ˆ¬¡Ù•É‘¥Ðôôô‰½¬ˆü‹¶fW²vàƒªâÃ®†tˆéÙ•É‘¥Ðôôô‰•ÉÉ½Èˆü‹².“¶2 ƒªâÃ®†tˆéÙ•É‘¥Ðôôô‰Á•¹‘¥¹œˆü‹®¾ã²f®Ž0ƒªâÃ®†tˆè‹²¶pƒ¶fW²vàˆ¤¤ì(€½¹ÍÐ±…‰•°ô ‰‘•Í¥¸µ•¹Ù¥É½¹µ•¹ÐµÕÉÉ•¹Ðˆ¤ì(€¥˜¡±…‰•°¥í½¹ÍÐ¡•­¥¹œõ	½½±•…¸¡ÍÑ…Ñ”¹½ÁÑ¥µ¥é•ÉMÑ…ÉÑÑ¥Ù¥Ñåññ‰Õ¥±‘¥¹œ˜™ÍÑ…Ñ”¹Í•…Í½¹Y…É¥…¹ÑÑ¥Ù¥Ñä¤ì(€€€½¹ÍÐÉ½Üô ‰±…ˆÈÀÄµÕÉÉ•¹Ðµ¡•¬ˆ¤í¥˜¡É½Ü¥É½Ü¹¡¥‘‘•¸ô…¡•­¥¹œì(€€€‘•Í¥¹Q•áÐ¡±…‰•°¹¥°‹¶fW²vàƒ²’Dˆ¤ì(€ô(€½¹ÍÐÝ½É­ÍÁ…”õÍÑ…Ñ”¹•¹Ù¥É½¹µ•¹Ñ]½É­ÍÁ…”ì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ•¹Ù¥É½¹µ•¹ÐµÝ½É­ÍÁ…”ˆ°…Ý½É­ÍÁ…”ü‹¶fW²vàƒ²‚ˆéÝ½É­ÍÁ…”¹É•ÍÑ…ÉÑ}É•ÅÕ¥É•ü‹²‚¶f`ƒ²V#®
Ðƒ¶fW²vàˆéÝ½É­ÍÁ…”¹…¹}É•ÍÑ½É”ü‹²vÓ²‚ƒ¶fcªÊôƒ®Î×²n@ƒªÂ®*”ˆè‹¶b²z°ƒ¶fcªÊôƒ²
³²j¤ˆ¤ì)ô)±•Ð‘•Í¥¹I•…‘å1¥µ¥Ñ…¡”õí•…Èé¹Õ±°±­•äé¹Õ±°±ÍÑ…ÑÕÌé¹Õ±±ôì)™Õ¹Ñ¥½¸‘•Í¥¹MÕµµ…Éä¡¹••‘Ì¥ì(€¥˜ …‘•Í¥¹U¤¹É•…‘ä¥É•ÑÕÉ¸ì(€½¹ÍÐÍÁ•Œõ™¥•± ‰ÍÁ•Œˆ¤±É…”õ™¥•± ‰É…”ˆ¤±±•Ù•°õ™¥•± ‰¥±•Ù•°ˆ¤ì(€½¹ÍÐ±…‰•°õÍÁ•Œý±…ÍÍ1…‰•°¡™¥•± ‰±…ÍÌµ¡½¥”ˆ¤¤¬ˆƒ
Ü€ˆ­ÍÁ•1…‰•°¡ÍÁ•Œ¤è‹²‚®²ã¶fPƒ²ƒ¶tƒ¶V²jPˆì(€½¹ÍÐ…‘‘½¸õ‘•Í¥¹‘‘½¹½¹Ñ•áÐ ¤ì(€½¹ÍÐÑÉ¥¹­•ÑÌõm™¥•± ‰ÑÉ¥¹­•ÐÄˆ¤±™¥•± ‰ÑÉ¥¹­•ÐÈˆ¥t¹™¥±Ñ•È¡	½½±•…¸¤¹±•¹Ñ ì(€½¹ÍÐÍÁ•¥…±Ìõl¸¸¸ ‰ÍÁ•¥…°µÉ½ÝÌˆ¤¹ÅÕ•ÉåM•±•Ñ½É±° m‘…Ñ„µ™¥•±ô‰¥Ñ•µ}¥‰tœ¥t¹™¥±Ñ•È¡àôùà¹Ù…±Õ”¤¹±•¹Ñ ì(€½¹ÍÐÉ…™ÑÌõl¸¸¸ ‰É…™Ñ•µÉ½ÝÌˆ¤¹ÅÕ•ÉåM•±•Ñ½É±° m‘…Ñ„µ™¥•±ô‰•µ‰•±±¥Í¡µ•¹Ð‰tœ¥t¹™¥±Ñ•È¡àôùà¹Ù…±Õ”¤¹±•¹Ñ ì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µÍÕµµ…Éäµ¡…É…Ñ•Èˆ±±…‰•°¤ì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µÍÕµµ…Éäµ½µ‰…Ðˆ±mÉ…”ý‘¥ÍÁ±…åI…”¡Í¥µI…”¡É…”¤¤è‹²Š²†Äƒ®¾ã²ƒ¶tˆ±±•Ù•°ü‰¥±Ù°€ˆ­±•Ù•°è‹®ª§¶Fpƒ®¾ã²z®‚”ˆ±™¥•± ‰Ñ…É•ÑÌˆ¤ý™¥•± ‰Ñ…É•ÑÌˆ¤¬ˆƒ®2²ˆè‹®2²ƒ®¾ã²z®‚”ˆ±™¥•± ‰‘ÕÉ…Ñ¥½¸ˆ¤ý™¥•± ‰‘ÕÉ…Ñ¥½¸ˆ¤¬‹²Ò ˆè‹².sªÂƒ®¾ã²z®‚”‰t¹©½¥¸ ˆƒ
Ü€ˆ¤¤ì(€½¹ÍÐÙ…É¥…Ñ¥½¸õ™¥•± ‰½µ‰…ÐµÙ…É¥…Ñ¥½¸ˆ¤±•¹õ™¥•± ‰½µ‰…Ðµ™¥á•µÑ¥µ”ˆ¤ì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µÍÕµµ…Éäµ½µ‰…Ðµ•áÑÉ„ˆ°¡Ù…É¥…Ñ¥½¸„ôôˆˆü‹².sªÂƒ®Î®>d€ˆ­Ù…É¥…Ñ¥½¸¬ˆ”ˆè‹².sªÂƒ®Î®>dƒ¶fW²vàƒ¶V²jPˆ¤¬ˆƒ
Ü€ˆ¬¡•¹ôôôˆÄˆü‹².sªÂƒªâÃ²’ ˆé•¹ôôôˆÀˆü‹²w®ª®‚”ƒªâÃ²’ ˆè‹²Š®Ž0ƒ²†ÃªÆÐƒ¶fW²vàƒ¶V²jPˆ¤¤ì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µÍÕµµ…Éäµ•…Èˆ°¡…‘‘½¸ü¹Í•…É¡QÉ¥¹­•ÑÌü‹²z—².ƒªÖ°ƒ¶n®ÎÐ€ˆ­…‘‘½¸¹ÑÉ¥¹­•Ñ½Õ¹Ð¬‹ªÂpˆè‹²z—².ƒªÖ°€ˆ­ÑÉ¥¹­•ÑÌ¬ˆ¼Èˆ¤¬ˆƒ
Üƒ¶*ç²"c¶j£ªÎð€ˆ­ÍÁ•¥…±Ì¬¡…‘‘½¸ü¹Í•…É¡É…™ÑÌüˆƒ
Üƒ²z—².tƒ¶C²$ˆèˆƒ
Üƒ²‚s²zDƒ²z—².t€ˆ­É…™ÑÌ¤¤ì(€½¹ÍÐ•´õ	½½±•…¸¡9Õµ‰•È¡™¥•± ‰Í•…Í½¸µ•á¥ÍÑ¥¹œµÍÁ•¥…°µ•´µ¥ˆ¤¤¤ì(€½¹ÍÐÙ…±¥‘QÉ¥¹­•ÑÌõÑÉ¥¹­•ÑÌôôôÈ˜™™¥•± ‰ÑÉ¥¹­•ÐÄˆ¤ôôõ™¥•± ‰ÑÉ¥¹­•ÐÈˆ¤üÄéÑÉ¥¹­•ÑÌì(€½¹ÍÐÍ±½ÑI½½Ðô ‰‘•Í¥¸µÉ•…‘äµÍ±½ÑÌˆ¤ì(€€¼¼M…µ”•á¥ÍÑ¥¹œÍ¡…É•µ±¥µ¥Ð…±Õ±…Ñ¥½¸°½¹±äÝ¡•¸…ÑÕ…°•…ÈÍ•±•Ñ¥½¸½…Ñ…±½œ¡…¹•Ì¸(€½¹ÍÐ…¹‘¥‘…Ñ••Á•¹‘•¹Ðõ	½½±•…¸¡…‘‘½¸ü¹Í•…É¡QÉ¥¹­•ÑÍññ…‘‘½¸ü¹Í•…É¡É…™ÑÌ¤ì(€½¹ÍÐ±¥µ¥Ñ-•äõ…¹‘¥‘…Ñ••Á•¹‘•¹Ðý¹Õ±°é)M=8¹ÍÑÉ¥¹¥™ä¡m™¥•± ‰ÑÉ¥¹­•ÐÄˆ¤±™¥•± ‰ÑÉ¥¹­•ÐÈˆ¤±l¸¸¸ ‰ÍÁ•¥…°µÉ½ÝÌˆ¤¹ÅÕ•ÉåM•±•Ñ½É±° m‘…Ñ„µ™¥•±ô‰¥Ñ•µ}¥‰tœ¥t¹µ…À¡”ôù”¹Ù…±Õ”¤±l¸¸¸ ‰É…™Ñ•µÉ½ÝÌˆ¤¹ÅÕ•ÉåM•±•Ñ½É±° m‘…Ñ„µ™¥•±ô‰•µ‰•±±¥Í¡µ•¹Ð‰tœ¥t¹µ…À¡”ôù”¹Ù…±Õ”¥t¤ì(€¥˜ ……¹‘¥‘…Ñ••Á•¹‘•¹Ð˜˜¡‘•Í¥¹I•…‘å1¥µ¥Ñ…¡”¹•…È„ôõÍÑ…Ñ”¹Í•…Í½¹•…Éññ‘•Í¥¹I•…‘å1¥µ¥Ñ…¡”¹­•ä„ôõ±¥µ¥Ñ-•ä¤¥ì(€€€½¹ÍÐÍ•±•Ñ¥½¸õ•ÅÕ¥Áµ•¹Ñ1¥µ¥ÑM•±•Ñ¥½¸ ¤±±¥µ¥ÐõÁÉ½©•Ñ•‘ÅÕ¥Áµ•¹Ñ1¥µ¥ÑÌ¡Í•±•Ñ¥½¸¤ì(€€€½¹ÍÐÁ•¹‘¥¹œõÍ•±•Ñ¥½¸¹ÑÉ¥¹­•Ñ%‘Ì¹™¥±Ñ•È¡	½½±•…¸¤¹Í½µ”¡àôø…Í•±•Ñ¥½¸¹‰åQÉ¥¹­•Ð¹¡…Ì¡à¥ññÍ•±•Ñ¥½¸¹‰åQÉ¥¹­•Ð¹•Ð¡à¤ü¹Í½ÕÉ•}É…™Ñ•‘}•ÅÕ¥Áµ•¹Ð˜˜…Í•±•Ñ¥½¸¹‰åQÉ¥¹­•Ð¹•Ð¡à¤ü¹•ÅÕ¥Áµ•¹Ñ}±¥µ¥Ð¥ññÍ•±•Ñ¥½¸¹ÍÁ•¥…±%‘Ì¹Í½µ”¡àôø…Í•±•Ñ¥½¸¹‰åMÁ•¥…°¹¡…Ì¡à¤¥ññÍ•±•Ñ¥½¸¹É…™ÑQ½­•¹Ì¹Í½µ”¡àôø½y¥¹¡•É•¹Ñ}É…™Ñ|¼¹Ñ•ÍÐ¡à¤˜˜…Í•±•Ñ¥½¸¹‰åÉ…™Ð¹¡…Ì¡à¤¤ì(€€€‘•Í¥¹I•…‘å1¥µ¥Ñ…¡”õí•…ÈéÍÑ…Ñ”¹Í•…Í½¹•…È±­•äé±¥µ¥Ñ-•ä±ÍÑ…ÑÕÌéì¸¸¹±¥µ¥Ð±Á•¹‘¥¹õôì(€ô(€½¹ÍÐ±¥µ¥Ðõ‘•Í¥¹I•…‘å1¥µ¥Ñ…¡”¹ÍÑ…ÑÕÌì(€€¼¼1…ˆÈÀÔèÍ•±•Ñ•…¹‘¥‘…Ñ”½Õ¹Ð¥Ì¹½ÐÑ¡”Á¡åÍ¥…°ÑÝ¼µ¥Ñ•´±¥µ¥Ð¸(€½¹ÍÐÁ½½±MÑ…ÑÕÌô¡±…‰•°±¸¤ôùm±…‰•°±9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡¸¤˜™¸øôÀý¸è‹¶fW²vàƒ¶V²jPˆ±¹Õ±°°ˆˆ±…‘‘½¸¹ÍÑ…±”ü‹²†ÃªÆÐƒ®ÎªÊôƒ
Üƒ¶n®ÎÐƒ®.“².pƒ²ƒ¶tˆè‹²†Ã¶V¤ƒ¶C²$ƒ¶n®ÎÐƒ²"`ƒ
Üƒ².“²‚pƒ²†Ã¶V§²v ƒªÎ¶j7²^C²pƒ¶fW²vàˆ±ÑÉÕ•tì(€½¹ÍÐÍÑ…ÑÕÍ•Ìõm…‘‘½¸ü¹Í•…É¡QÉ¥¹­•ÑÌýÁ½½±MÑ…ÑÕÌ ‹²z—².ƒªÖ°ƒ¶n®ÎÐˆ±…‘‘½¸¹ÑÉ¥¹­•Ñ½Õ¹Ð¤él‹²z—².ƒªÖ°ˆ±Ù…±¥‘QÉ¥¹­•ÑÌ°Ét±…‘‘½¸ü¹Í•…É¡É…™ÑÌýÁ½½±MÑ…ÑÕÌ ‹²z—².tƒ¶n®ÎÐˆ±…‘‘½¸¹É…™Ñ½Õ¹Ð¤é…¹‘¥‘…Ñ••Á•¹‘•¹Ðýl‹²z—².tˆ°‹²†Ã¶V§®Îƒ¶fW²vàˆ±¹Õ±±tél‹²z—².tˆ±±¥µ¥Ð¹Ñ½Ñ…°±±¥µ¥Ð¹…À±±¥µ¥Ð¹Á•¹‘¥¹œü‹¶fW²vàƒ¶V²jPˆé±¥µ¥Ð¹•µ‰•±±¥Í¡µ•¹Ñ	±½­•ü‹¶Vs®>ƒ²Ò#ªÎðˆèˆ‰t±l‹¶*ç²"c®ÎÓ²tˆ±9Õµ‰•È¡•´¤°Åt±l‹¶*ç²"c¶j£ªÎðƒ²z—®æˆ±ÍÁ•¥…±Ì±¹Õ±±utì(€½¹ÍÐÍ½­•Ñ½Õ¹Ðõ9Õµ‰•È¡™¥•± ‰Í•…Í½¸µÑ…É•ÐµÍ½­•Ðµ½Õ¹Ðˆ¤¤ì(€½¹ÍÐ™±…Í­%õ™¥•± ‰Í•…Í½¸µÍ•±•Ñ•µ™±…Í¬µ¥ˆ¥ññ™¥•± ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ¤ì(€½¹ÍÐµ…¥¹=¥°õ™¥•± ‰½ÁÑ¥µ¥é•Èµ½¥°µµ…¥¸µ¥ˆ¥ññ™¥•± ‰Í•…Í½¸µ½¥°µµ…¥¸µ¥ˆ¤ì(€½¹ÍÐ½™™=¥°õ™¥•± ‰½ÁÑ¥µ¥é•Èµ½¥°µ½™˜µ¥ˆ¥ññ™¥•± ‰Í•…Í½¸µ½¥°µ½™˜µ¥ˆ¤ì(€½¹ÍÐ™½É´õÍÑ…Ñ”¹Í•…Í½¹•…Èü¹Ý•…Á½¹}™½ÉµÌü¹mÍÁ•tì(€½¹ÍÐ½¥±…Àõ™½É´ü¡½¥±9••‘Í=™™¡…¹ ¤üÈèÄ¤é¹Õ±°ì(€½¹ÍÐ½¥±8õ½¥±UÍ•%¹Ñ•¹Ðý9Õµ‰•È¡	½½±•…¸¡µ…¥¹=¥°¤¤­9Õµ‰•È¡½¥±…ÀôôôÈ˜™	½½±•…¸¡½™™=¥°¤¤èÀì(€½¹ÍÐÍ•±•Ñ•‘=ÁÑ¥½¸õ¥ôø¡¥¤¹Í•±•Ñ•‘=ÁÑ¥½¹Ìü¹lÁtì(€½¹ÍÐ¥ÍM•±•Ñ…‰±”õ¼ôù	½½±•…¸¡¼ü¹Ù…±Õ”˜˜…¼¹‘¥Í…‰±•˜™¼¹‘…Ñ…Í•Ðü¹¡¥ÍÑ½É¥Œ„ôô‰ÑÉÕ”ˆ¤ì(€½¹ÍÐ™½½õ™¥•± ‰™½½ˆ¤±Á½Ñ¥½¸õ™¥•± ‰Á½Ñ¥½¸ˆ¤ì(€½¹ÍÐ™½½‘¡½Í•¸õ	½½±•…¸¡™½½˜˜…l‰Í½ÕÉ•}‘•™…Õ±Ðˆ°‰‘¥Í…‰±•‰t¹¥¹±Õ‘•Ì¡™½½¤¤ì(€½¹ÍÐÁ½Ñ¥½¹¡½Í•¸õ	½½±•…¸¡Á½Ñ¥½¸˜˜…l‰Í½ÕÉ•}‘•™…Õ±Ðˆ°‰‘¥Í…‰±•‰t¹¥¹±Õ‘•Ì¡Á½Ñ¥½¸¤¤ì(€½¹ÍÐ•¹¡…¹Ñ½¹ÑÉ½±Ìõl‰•¹Øµ•¹¡…¹ÐµÝ•…Á½¸ˆ°‰•¹Øµ•¹¡…¹Ðµ½™™¡…¹ˆ°‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÄˆ°‰Í•…Í½¹}•¹¡…¹Ñ}™¥¹•ÈÈˆ°‰•¹Øµ•¹¡…¹Ðµ¡•ÍÐˆ°‰•¹Øµ•¹¡…¹Ðµ±•Ìˆ°‰•¹Øµ•¹¡…¹Ðµ¡•±´ˆ°‰•¹Øµ•¹¡…¹ÐµÍ¡½Õ±‘•ÉÌˆ°‰•¹Øµ•¹¡…¹Ðµ‰…¬ˆ°‰•¹Øµ•¹¡…¹Ðµ‰½½ÑÌˆ°‰•¹Øµ•¹¡…¹ÐµÝ…¥ÍÐˆ°‰•¹Øµ•¹¡…¹Ðµ¡…¹‘Ìˆ°‰•¹Øµ•¹¡…¹ÐµÝÉ¥ÍÑÌˆ°‰•¹Øµ•¹¡…¹Ðµ¹•¬‰tì(€±•Ð•¹¡…¹Ñ…ÀôÀ±•¹¡…¹Ñ8ôÀ±•¹¡…¹ÑA•¹‘¥¹œôÀì(€™½È¡½¹ÍÐ¥½˜•¹¡…¹Ñ½¹ÑÉ½±Ì¥í½¹ÍÐ”ô¡¥¤±¡½Í•¸õÍ•±•Ñ•‘=ÁÑ¥½¸¡¥¤±…Ù…¥±…‰±”ô…”¹‘¥Í…‰±•˜™ÉÉ…ä¹™É½´¡”¹½ÁÑ¥½¹Ì¤¹Í½µ”¡¥ÍM•±•Ñ…‰±”¤ì(€€€¥˜¡…Ù…¥±…‰±”¥í•¹¡…¹Ñ…À¬¬í¥˜¡¥ÍM•±•Ñ…‰±”¡¡½Í•¸¤¥•¹¡…¹Ñ8¬¬íô(€€€¥˜¡”¹Ù…±Õ”˜˜ ……Ù…¥±…‰±•ñð…¥ÍM•±•Ñ…‰±”¡¡½Í•¸¤¤¥•¹¡…¹ÑA•¹‘¥¹œ¬¬ì(€ô(€€¼¼1…ˆÈÀÈè…±°½¹‘¥Ñ¥½¹ÌÙ¥Í¥‰±”ì™¥±±•Í•µ•¹ÑÌÉ•ÁÉ•Í•¹ÐÍ•±•Ñ•Í±½ÑÌ°(€€¼¼¹½Ð½¹™¥Éµ•M¥µ…ÁÁ±¥…Ñ¥½¸¸U¹­¹½Ý¸…Á…¥Ñ¥•Ì¹•Ù•È¥µÁ±äé•É¼¸(€½¹ÍÐÉ½ÝÌõmt±…‘ô¡±…‰•°±¸±µ…àõ¹Õ±°±Ý…É¹¥¹œôˆˆ±‘•Ñ…¥°ôˆˆ±Á½½°õ™…±Í”¤ôùÉ½ÝÌ¹ÁÕÍ ¡í±…‰•°±¸±µ…à±Ý…É¹¥¹œ±‘•Ñ…¥°±Á½½±ô¤ì(€™½È¡½¹ÍÐm±…‰•°±¸±µ…à±Ý…É¹¥¹œ±‘•Ñ…¥°±Á½½±t½˜ÍÑ…ÑÕÍ•Ì¥…‘¡±…‰•°±¸±µ…à±Ý…É¹¥¹ñðˆˆ±‘•Ñ…¥±ñðˆˆ±	½½±•…¸¡Á½½°¤¤ì(€½¹ÍÐÍ½­•Ñ%ÍÍÕ”õÍ•±•Ñ•‘M½­•Ñ%¹ÁÕÑ%ÍÍÕ” ¤ì(€…‘ ‹²‚²ÊÐƒ²3²òLˆ±9Õµ‰•È¹¥Í%¹Ñ••È¡Í½­•Ñ½Õ¹Ð¤˜™Í½­•Ñ½Õ¹ÐøôÐ˜™Í½­•Ñ½Õ¹ÐðôØÐýÍ½­•Ñ½Õ¹Ð¬‹ªÂpˆè‹¶fW²vàƒ¶V²jPˆ±¹Õ±°±Í½­•Ñ%ÍÍÕ”ü‹¶fW²vàƒ¶V²jPˆèˆˆ±Í½­•Ñ%ÍÍÕ”ü¹µ•ÍÍ…•ñðˆˆ¤ì(€½¹ÍÐ™±…Í­=ÁÑ¥½¸õl¸¸¸ ‰Í•…Í½¸µÙ•É¥™¥•µ™±…Í¬ˆ¤¹½ÁÑ¥½¹Ít¹™¥¹¡¼ôù¼¹Ù…±Õ”ôôõ™±…Í­%¤ì(€…‘  ‰©½¥¹Ðµ™±…Í¬µ…ÕÑ¼ˆ¤ü¹¡•­•ü‹²b²Vôƒ
Üƒ²zC®>dˆè‹²b²Vôˆ±9Õµ‰•È¡™±…Í­%¤øÀüÄèÀ°Ä±9Õµ‰•È¡™±…Í­%¤øÀ˜˜…¥ÍM•±•Ñ…‰±”¡™±…Í­=ÁÑ¥½¸¤ü‹¶fW²vàƒ¶V²jPˆèˆˆ±9Õµ‰•È¡™±…Í­%¤øÀüˆˆè‹².s²š0ƒªâÃ®ÎãªÂHƒ²’®æƒ²‚ˆ¤ì(€½¹ÍÐ½¥±]…É¹¥¹œõ½¥±UÍ•%¹Ñ•¹Ðü¡½¥±…Àôôõ¹Õ±°ü‹®²ÓªâÀƒ²@ƒ¶fW²vàƒ¶V²jPˆéÍ•±•Ñ•‘=¥±%¹ÁÕÑ%ÍÍÕ” ¤ü‹¶fW²vàƒ¶V²jPˆèˆˆ¤èˆˆì(€…‘ ‹®²ÓªâÀƒªâÃ®šˆ±½¥±…Àôôõ¹Õ±°ü¡½¥±UÍ•%¹Ñ•¹Ðü‹¶fW²vàƒ¶V²jPˆè‹®¾ã²
³²j¤ˆ¤é½¥±8±½¥±…À±½¥±]…É¹¥¹œ°…½¥±UÍ•%¹Ñ•¹Ðü‹®¾ã²
³²j¤ˆèˆˆ¤ì(€™½È¡½¹ÍÐm¥±±…‰•°±¡½Í•¹t½˜ml‰™½½ˆ°‹²v3².tˆ±™½½‘¡½Í•¹t±l‰Á½Ñ¥½¸ˆ°‹®Rpƒ®²ó²Vôˆ±Á½Ñ¥½¹¡½Í•¹ut¥ì(€€€…‘¡±…‰•°±9Õµ‰•È¡¡½Í•¸¤°Ä±¡½Í•¸˜˜…¥ÍM•±•Ñ…‰±”¡Í•±•Ñ•‘=ÁÑ¥½¸¡¥¤¤ü‹¶fW²vàƒ¶V²jPˆèˆˆ±™¥•±¡¥¤ôôô‰‘¥Í…‰±•ˆü‹®¾ã²
³²j¤ˆé™¥•±¡¥¤ôôô‰Í½ÕÉ•}‘•™…Õ±Ðˆü‹².s²š0ƒªâÃ®ÎãªÂHˆèˆˆ¤ì(€ô(€½¹ÍÐÉÕ¹”õ™¥•± ‰…Õµ•¹Ñ…Ñ¥½¸ˆ¤±ÉÕ¹•¡½Í•¸õ	½½±•…¸¡ÉÕ¹”˜˜…lÍ½ÕÉ•}‘•™…Õ±Ðœ°‘¥Í…‰±•t¹¥¹±Õ‘•Ì¡ÉÕ¹”¤¤ì(€…‘ ‹²šwªÂTƒ®Ž°ˆ±9Õµ‰•È¡ÉÕ¹•¡½Í•¸¤°Ä±ÉÕ¹•¡½Í•¸˜˜…¥ÍM•±•Ñ…‰±”¡Í•±•Ñ•‘=ÁÑ¥½¸ ‰…Õµ•¹Ñ…Ñ¥½¸ˆ¤¤ü‹¶fW²vàƒ¶V²jPˆèˆˆ¤ì(€…‘ ‹ªÎ×®2 ƒ®Ê¶Rˆ±9Õµ‰•È  ‰É…¥‘}‰Õ™™Ìˆ¤¹¡•­•¤°Ä¤ì(€…‘ ‹®ž#®‚”ƒ²Žó²zˆ±9Õµ‰•È  ‰‘•Í¥¸µÁ¤µÁÉ•Ù¥•Üˆ¤¹¡•­•¤°Ä¤ì(€½¹ÍÐµ½‘Õ±•I•™ÌõÍ•…Í½¹5½‘Õ±•É…™Ð ¤ì(€…‘ ‹².s²š0ƒ¶*ç²"`ƒ²öc¶C²â€ˆ±µ½‘Õ±•I•™Ì¹±•¹Ñ ±¹Õ±°±µ½‘Õ±•I•™Ì¹Í½µ”¡Èôø…Í•…Í½¹5½‘Õ±••™¥¹¥Ñ¥½¸¡È¤¤ü‹¶fW²vàƒ¶V²jPˆèˆˆ¤ì(€¥˜¡™¥•± ‰±…ÍÌµ¡½¥”ˆ¤ôôô‰‘•…Ñ¡­¹¥¡Ðˆ¥ì(€€€½¹ÍÐ¸õm™¥•± ‰‘­}ÉÕ¹•}µ…¥¸ˆ¤±™¥•± ‰‘­}ÉÕ¹•}½™˜ˆ¥t¹™¥±Ñ•È¡	½½±•…¸¤¹±•¹Ñ ì(€€€…‘ ‹®Ž³®Êó®š³ªâÀˆ±¸±½¥±…À¤ì(€ô(€½¹ÍÐ±•…å¥…µ½¹õ™¥•± ‰‘¥…µ½¹ˆ¤±±•…å=µ¹¥Õ´õ™¥•± ‰½µ¹¥Õ´ˆ¤ì(€¥˜¡9Õµ‰•È¡±•…å¥…µ½¹¤øÀ¥…‘ ‹²vÓ²‚ƒ¶*ç²"c®ÎÓ²tˆ°Ä°Ä¤ì(€¥˜¡±•…å=µ¹¥Õ´˜˜…lÍ½ÕÉ•}‘•™…Õ±Ðœ°‘¥Í…‰±•t¹¥¹±Õ‘•Ì¡±•…å=µ¹¥Õ´¤¥…‘ ‹²vÓ²‚ƒ².s²š0ƒ²öc¶C²â€ˆ°Ä°Ä¤ì(€¥˜¡•¹¡…¹Ñ…ÀøÀ¥…‘ ‹®ž#®ÊW®Ú²^°ˆ±•¹¡…¹Ñ8±•¹¡…¹Ñ…À±•¹¡…¹ÑA•¹‘¥¹œü‹¶fW²vàƒ¶V²jPˆèˆˆ±•¹¡…¹ÑA•¹‘¥¹œýƒ®¾ã¶fW²vàƒ²ƒ¶t€‘í•¹¡…¹ÑA•¹‘¥¹÷ªÂq€èˆˆ¤ì(€•±Í”…‘ ‹®ž#®ÊW®Ú²^°ˆ°‹®ª§®†tƒ¶fW²vàƒ²‚ˆ±¹Õ±°±•¹¡…¹ÑA•¹‘¥¹œü‹¶fW²vàƒ¶V²jPˆèˆˆ±•¹¡…¹ÑA•¹‘¥¹œýƒ®¾ã¶fW²vàƒ²ƒ¶t€‘í•¹¡…¹ÑA•¹‘¥¹÷ªÂq€èˆˆ¤ì(€½¹ÍÐ­•äõ)M=8¹ÍÑÉ¥¹¥™ä¡É½ÝÌ¤ì(€¥˜¡Í±½ÑI½½Ð¹‘…Ñ…Í•Ð¹­•ä„ôõ­•ä¥ì(€€€Í±½ÑI½½Ð¹‘…Ñ…Í•Ð¹­•äõ­•äíÍ±½ÑI½½Ð¹É•Á±…•¡¥±‘É•¸ ¤ì(€€€½¹ÍÐ…ÁÁ•¹ô¡¡½ÍÐ±È¤ôùì(€€€€€½¹ÍÐÉ½Üõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰É•…‘äµÍ±½ÐµÉ½Ü±…ˆÈÀÈµ½¹‘¥Ñ¥½¸µÉ½Üˆ¤ì(€€€€€É½Ü¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°ˆˆ±È¹±…‰•°¤¤ì(€€€€€½¹ÍÐµ•Ñ•Èõ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰É•…‘äµÍ±½Ðµµ•Ñ•Èˆ¤ì(€€€€€½¹ÍÐ½Õ¹Ñ•õ9Õµ‰•È¹¥Í%¹Ñ••È¡È¹µ…à¤˜™È¹µ…àøÀ˜™9Õµ‰•È¹¥Í%¹Ñ••È¡È¹¸¤˜™È¹¸øôÀì(€€€€€½¹ÍÐÙ…±Õ”õ½Õ¹Ñ•ý€‘íÈ¹¹ô¼‘íÈ¹µ…áõ€éÑåÁ•½˜È¹¸ôôô‰¹Õµ‰•Èˆý€‘íÈ¹¹÷ªÂq€éMÑÉ¥¹œ¡È¹¸¤ì(€€€€€µ•Ñ•È¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ±mÈ¹±…‰•°±Ù…±Õ”±È¹Ý…É¹¥¹œ±È¹‘•Ñ…¥±t¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ ˆƒ
Ü€ˆ¤¤ì(€€€€€¥˜¡½Õ¹Ñ•¥ì(€€€€€€€¥˜¡È¹µ…àøÐ¥µ•Ñ•È¹±…ÍÍ1¥ÍÐ¹…‘ ‰±…ˆÈÀÈµ‘•¹Í”µµ•Ñ•Èˆ¤ì(€€€€€€€™½È¡±•Ð¤ôÀí¤ñÈ¹µ…àí¤¬¬¥ì(€€€€€€€€€½¹ÍÐ‰…Èõ‘•Í¥¹9½‘” ‰¤ˆ±¤ñÈ¹¸ü‰™¥±±•ˆèˆˆ¤í‰…È¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ¡¥‘‘•¸ˆ°‰ÑÉÕ”ˆ¤íµ•Ñ•È¹…ÁÁ•¹¡‰…È¤ì(€€€€€€€ô(€€€€€ô(€€€€€¥˜¡È¹Á½½°˜™9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡È¹¸¤˜™È¹¸øÀ¥ì(€€€€€€€€¼¼9¼…ÉÑ¥™¥¥…°…Á…¥Ñäè½¹”Í•µ•¹ÐÁ•È…¹‘¥‘…Ñ”ÕÀÑ¼Ñ¡”‘¥ÍÁ±…ä(€€€€€€€€¼¼‰Õ‘•Ð°Ñ¡•¸•±±¥ÁÍ¥Ì…¹Ñ¡”™Õ±°½Õ¹Ð¸9¼Õ¹Í•±•Ñ•Á±…•¡½±‘•ÉÌ¸(€€€€€€€½¹ÍÐÍ¡½Ý¸õ5…Ñ ¹µ¥¸¡È¹¸°ÄÐ¤ì(€€€€€€€¥˜¡Í¡½Ý¸øÐ¥µ•Ñ•È¹±…ÍÍ1¥ÍÐ¹…‘ ‰±…ˆÈÀÈµ‘•¹Í”µµ•Ñ•Èˆ¤ì(€€€€€€€™½È¡±•Ð¤ôÀí¤ñÍ¡½Ý¸í¤¬¬¥í½¹ÍÐ‰…Èõ‘•Í¥¹9½‘” ‰¤ˆ°‰™¥±±•ˆ¤í‰…È¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ¡¥‘‘•¸ˆ°‰ÑÉÕ”ˆ¤íµ•Ñ•È¹…ÁÁ•¹¡‰…È¤íô(€€€€€€€¥˜¡È¹¸ùÍ¡½Ý¸¥í½¹ÍÐµ½É”õ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰±…ˆÈÀÔµÁ½½°µµ½É”ˆ°‹Š˜ˆ¤íµ½É”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ¡¥‘‘•¸ˆ°‰ÑÉÕ”ˆ¤íµ•Ñ•È¹…ÁÁ•¹¡µ½É”¤íô(€€€€€€€µ•Ñ•È¹Ñ¥Ñ±”õmÙ…±Õ”±È¹‘•Ñ…¥°±È¹¸ùÍ¡½Ý¸ü‹®ž'®2 ƒ²vó®Ú ƒ²w®zÔˆèˆ‰t¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ ˆƒ
Ü€ˆ¤ì(€€€€€ô(€€€€€½¹ÍÐÑ•áÐõ‘•Í¥¹9½‘” ‰ÍÑÉ½¹œˆ±È¹Ý…É¹¥¹œü‰É•…‘äµÍ±½ÐµÝ…É¹¥¹œˆèˆˆ±È¹Ý…É¹¥¹ññÙ…±Õ”¤ì(€€€€€¥˜¡È¹Ý…É¹¥¹ññÈ¹‘•Ñ…¥°¥Ñ•áÐ¹Ñ¥Ñ±”õmÙ…±Õ”±È¹Ý…É¹¥¹œ±È¹‘•Ñ…¥±t¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ ˆƒ
Ü€ˆ¤ì(€€€€€µ•Ñ•È¹…ÁÁ•¹¡Ñ•áÐ¤íÉ½Ü¹…ÁÁ•¹¡µ•Ñ•È¤í¡½ÍÐ¹…ÁÁ•¹¡É½Ü¤ì(€€€ôì(€€€½¹ÍÐÉ½ÕÀõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰É•…‘äµ½¹‘¥Ñ¥½¸µÉ½ÕÀ±…ˆÈÀÈµ½¹‘¥Ñ¥½¹Ìˆ¤ì(€€€É½ÕÀ¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ°‹¶b²z°ƒ²ƒ¶tƒ²†ÃªÆÐƒ
Üƒ².“²‚pƒ²‚²j§²v ƒªÎ²
Àƒ²’®æ²^C²pƒ¶fW²vàˆ¤ì(€€€É½ÝÌ¹™½É… ¡Èôù…ÁÁ•¹¡É½ÕÀ±È¤¤íÍ±½ÑI½½Ð¹…ÁÁ•¹¡É½ÕÀ¤ì(€ô((€½¹ÍÐ¥¹ÁÕÑÌõ	½½±•…¸¡ÍÁ•Œ˜™É…”˜™Ù…±¥‘Q…É•Ñ%±•Ù•° ¤˜˜¡…‘‘½¸ü¹Í•…É¡QÉ¥¹­•ÑÌý…‘‘½¸¹ÑÉ¥¹­•Ñ½Õ¹ÐøôÈ˜˜……‘‘½¸¹ÍÑ…±”éÑÉ¥¹­•ÑÌôôôÈ˜™™¥•± ‰ÑÉ¥¹­•ÐÄˆ¤„ôõ™¥•± ‰ÑÉ¥¹­•ÐÈˆ¤¤¤ì(€½¹ÍÐ•¹Øõ¹••‘Ìüü¡ÍÑ…Ñ”¹Ñ½­•¸ý½ÁÑ¥µ¥é•É9••‘ÍM•…Í½¹AÉ•Á…É…Ñ¥½¸ ¤é¹Õ±°¤ì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ¥¹ÁÕÐµÍÑ…Ñ”ˆ±¥¹ÁÕÑÌü‹²êC®š·¶Ã
ß²z—².ƒªÖ°ƒ²ž²‚Tˆè‹²ƒ¶tƒ¶fW²vàƒ¶V²jPˆ¤ì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ•¹ØµÍÑ…Ñ”ˆ°…ÍÑ…Ñ”¹Ñ½­•¸ü‹²^ÃªÊÀƒ¶fW²vàƒ²’Dˆé•¹Øü‹²’®æƒ¶V²jPˆè‹ªâÃ²†Ðƒ¶fcªÊôƒ¶fW²vàˆ¤ì(€½¹ÍÐ…Ñ¥Ù¥ÑäõÍÑ…Ñ”¹½ÁÑ¥µ¥é•ÉMÑ…ÉÑÑ¥Ù¥Ñäì(€½¹ÍÐ‰Õ¥±‘¥¹œô ‰Í•…Í½¸µ‰Õ¥±µÉÕ¹¹¥¹œˆ¤ì(€½¹ÍÐÍ•…Í½¸õÍÑ…Ñ”¹‰ÕÍä˜™‰Õ¥±‘¥¹œ˜˜…‰Õ¥±‘¥¹œ¹¡¥‘‘•¸ì(€½¹ÍÐÉÕ¹¹¥¹œõÍÑ…Ñ”¹ÉÕ¹¹¥¹œì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µÉÕ¸µÍÑ…Ñ”ˆ±ÉÕ¹¹¥¹œü‹¶n®ÎÐƒ¶>'ªÂ ƒ²’Dˆé…Ñ¥Ù¥ÑåññÍ•…Í½¸ü‹²’®æƒ²’Dˆè‹².“¶Z$ƒ²‚ƒ¶fW²vàˆ¤ì(€€ ‰‘•Í¥¸µÁÉ•Á…É…Ñ¥½¸µ…Ñ¥Ù¥Ñäˆ¤¹¡¥‘‘•¸ô……Ñ¥Ù¥Ñä˜˜…Í•…Í½¸ì(€¥˜¡…Ñ¥Ù¥ÑåññÍ•…Í½¸¥‘•Í¥¹Q•áÐ ‰‘•Í¥¸µÁÉ•Á…É…Ñ¥½¸µÑ•áÐˆ±Í•…Í½¸ü ‰Í•…Í½¸µ‰Õ¥±µ•±…ÁÍ•ˆ¤¹Ñ•áÑ½¹Ñ•¹Ðé½ÁÑ¥µ¥é•ÉMÑ…ÉÑÑ¥Ù¥ÑåQ•áÐ¡…Ñ¥Ù¥Ñä¤¤ì(€€¼¼¼¹½ÐÑÕÉ¸Ñ¡”ÁÉ•Ù¥½ÕÌÉ•ÍÕ±Ð½È„ÕÉÉ•¹Ñ±ä¥¹ÍÑ…±±••¹Ù¥É½¹µ•¹Ð(€€¼¼¥¹Ñ¼ÁÉ½½˜½˜Ñ¡”‘É…™ÐÌ™¥¹…°•á•ÕÑ¥½¸É•…‘¥¹•ÍÌ¸)ô)™Õ¹Ñ¥½¸‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¥ì(€½¹ÍÐÈõÉ½Üü¹É•ÍÕ±Ñ}ÁÉ•Ù¥•Üì(€¥˜ …Éñð…l‰5Q!%9}I=I}MQQˆ°‰AIY%=UM}MY}=	MIYQ%=8‰t¹¥¹±Õ‘•Ì¡È¹ÍÑ…Ñ”¥ñð(€€€€€…9Õµ‰•È¹¥Í¥¹¥Ñ”¡È¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸¥ññÈ¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸ðÁñð…9Õµ‰•È¹¥Í¥¹¥Ñ”¡È¹Í¥µ}Í•´¥ññÈ¹Í¥µ}Í•´ðÁñð(€€€€€…9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡È¹™¥¹…±}P¥ññÈ¹™¥¹…±}PðÅññÈ¹™¥¹…±}PøÄÀÀÀÀÁñð(€€€€€…ÍÑ…Ñ=É‘•È¹•Ù•Éä ¡m­•åt¤ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡È¹…‰Í½±ÕÑ•}É…Ñ¥¹}Pü¹m­•åt¤˜™È¹…‰Í½±ÕÑ•}É…Ñ¥¹}Qm­•åtøôÀ¥ñð(€€€€ÍÑ…Ñ=É‘•È¹É•‘Õ” ¡ÍÕ´±m­•åt¤ôùÍÕ´­È¹…‰Í½±ÕÑ•}É…Ñ¥¹}Qm­•åt°À¤„ôõÈ¹™¥¹…±}P¥É•ÑÕÉ¸¹Õ±°ì(€É•ÑÕÉ¸Èì)ô)™Õ¹Ñ¥½¸‘•Í¥¹I…Ñ¥¹	…¹¡É…Ñ¥¹Ì±Ñ½Ñ…°¥ì(€½¹ÍÐ‰…¹õ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰É…Ñ¥¹œµ‰…¹ˆ¤ì(€¥˜ …É…Ñ¥¹Íñð…9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡Ñ½Ñ…°¥ññÑ½Ñ…°ðÅñð…ÍÑ…Ñ=É‘•È¹•Ù•Éä ¡m­t¤ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É…Ñ¥¹Ím­t¤˜™É…Ñ¥¹Ím­tøôÀ¥ññÍÑ…Ñ=É‘•È¹É•‘Õ” ¡¸±m­t¤ôù¸­É…Ñ¥¹Ím­t°À¤„ôõÑ½Ñ…°¥É•ÑÕÉ¸‰…¹ì(€™½È¡½¹ÍÐm­•ä±±…‰•°±½±½Ét½˜ÍÑ…Ñ=É‘•È¥í½¹ÍÐ”õ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ¤í”¹ÍÑå±”¹™±•áÉ½ÜõMÑÉ¥¹œ¡É…Ñ¥¹Ím­•åt¤í”¹ÍÑå±”¹‰…­É½Õ¹‘½±½Èõ½±½Èí”¹Ñ¥Ñ±”õ±…‰•°¬ˆ€ˆ­¹Õµ‰•È¡É…Ñ¥¹Ím­•åt¤í‰…¹¹…ÁÁ•¹¡”¤íô(€É•ÑÕÉ¸‰…¹ì)ô)½¹ÍÐ‘•Í¥¹M±½Ñ=É‘•Èõml‰™±…Í¬ˆ°‹²b²Vôˆ°‹Šfœ‰t±l‰Á½Ñ¥½¸ˆ°‹®Rpƒ®²ó²Vôˆ°‹Šfˆ‰t±l‰•µ‰•±±¥Í¡µ•¹ÐÄˆ°‹²z—².t€Äˆ°‹Š^‰t±l‰•µ‰•±±¥Í¡µ•¹ÐÈˆ°‹²z—².t€Èˆ°‹Š^‰t±l‰ÑÉ¥¹­•ÐÄˆ°‹²z—².ƒªÖ°€Äˆ°‹Š^‰t±l‰ÑÉ¥¹­•ÐÈˆ°‹²z—².ƒªÖ°€Èˆ°‹Š^‰utì)™Õ¹Ñ¥½¸‘•Í¥¹¡½¥”¡É½Ü±­•ä¥ì(€½¹ÍÐÀõÉ½Üü¹Í•±•Ñ¥½¹}ÁÉ•Ù¥•Üì(€¥˜¡Àü¹Í½ÕÉ”„ôô‰M1}UMI}%9Q9Pˆ¥É•ÑÕÉ¸¹Õ±°ì(€½¹ÍÐàõÀ¹¡½¥•Ìü¹m­•åtì(€¥˜ …áñð…l‰IEUMQˆ°‰IEUMQ}U1Pˆ°‰IEUMQ}%M	1ˆ°‰9=}IEUMQ}IQ}I=\‰t¹¥¹±Õ‘•Ì¡à¹ÍÑ…Ñ”¤¥É•ÑÕÉ¸¹Õ±°ì(€¥˜¡à¹ÍÑ…Ñ”ôôô‰IEUMQ}%M	1ˆ¥É•ÑÕÉ¸íÙ…±Õ”è‹®¾ã²
³²j¤ƒ²jS²Ê´ˆ±ÍÑ…Ñ”è‰½™˜ˆ±­¹½Ý¸éÑÉÕ•ôì(€¥˜¡à¹ÍÑ…Ñ”ôôô‰IEUMQ}U1Pˆ¥É•ÑÕÉ¸íÙ…±Õ”è‹²nC®ÎàƒªâÃ®ÎãªÂHƒ²jS²Ê´ƒ
Üƒ²‚²j§ªÂHƒ®¾ã¶fW²vàˆ±ÍÑ…Ñ”è‰Õ¹­¹½Ý¸ˆ±­¹½Ý¸é™…±Í•ôì(€€¼¼9¼•áÁ±¥¥ÐÉ…™Ñ•É½Ü‘½•Ì¹½ÐÁÉ½Ù”…¸…‰Í•¹Ð¥¹¡•É•¹Ð•µ‰•±±¥Í¡µ•¹Ð¸(€¥˜¡à¹ÍÑ…Ñ”ôôô‰9=}IEUMQ}IQ}I=\ˆ¥É•ÑÕÉ¸íÙ…±Õ”è‹²‚s²zDƒ¶Z$ƒ²^²v0ƒ
ÜƒªÎƒ²r€ƒ²z—².tƒ®¾ã¶fW²vàˆ±ÍÑ…Ñ”è‰Õ¹­¹½Ý¸ˆ±­¹½Ý¸é™…±Í•ôì(€¥˜¡9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡à¹¥Ñ•µ}¥¤˜™à¹¥Ñ•µ}¥øÀ¥É•ÑÕÉ¸íÙ…±Õ”è‰%Ñ•µ%€ˆ­à¹¥Ñ•µ}¥±ÍÑ…Ñ”è‰¥ˆ±¥éà¹¥Ñ•µ}¥±­¹½Ý¸éÑÉÕ•ôì(€¥˜¡ÑåÁ•½˜à¹Ñ½­•¸ôôô‰ÍÑÉ¥¹œˆ˜˜½ymµi„µèÀ´å}uìÄ°äÁô¼¹Ñ•ÍÐ¡à¹Ñ½­•¸¤¥É•ÑÕÉ¸íÙ…±Õ”éà¹Ñ½­•¸±ÍÑ…Ñ”è‰¥ˆ±­¹½Ý¸éÑÉÕ•ôì(€É•ÑÕÉ¸¹Õ±°ì)ô(¼¼1…ˆÈÄÈèÍ…Ù•½‰Í•ÉÙ•½ÁÑ¥½¹ÌÑ…­”ÁÉ••‘•¹”½Ù•ÈÑ¡”É•ÅÕ•ÍÑ•™±…Í¬Ñ¥±”¸)™Õ¹Ñ¥½¸¡¥ÍÑ½ÉåMÑ…ÑQ¥±”¡¥¹‘•à±É…Ñ¥¹œ±Ñ¥Ñ±”¥ì(€½¹ÍÐm­•ä±±…‰•°±½±½ÉtõÍÑ…Ñ=É‘•Ém¥¹‘•átì(€½¹ÍÐÑ¥±”õ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰¡¥ÍÑ½Éäµ¥½¸¡¥ÍÑ½ÉäµÍÑ…ÐµÑ¥±”ˆ±±…‰•±lÁt¤ì(€Ñ¥±”¹ÍÑå±”¹Í•ÑAÉ½Á•ÉÑä ˆ´µ¡¥ÍÑ½ÉäµÍÑ…Ðµ½±½Èˆ±½±½È¤íÑ¥±”¹‘…Ñ…Í•Ð¹ÍÑ…Ðõ­•äì(€Ñ¥±”¹Ñ¥Ñ±”õÑ¥Ñ±•ññ±…‰•°¬ˆ€¬ˆ­¹Õµ‰•È¡É…Ñ¥¹œ¤íÑ¥±”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ±Ñ¥±”¹Ñ¥Ñ±”¤íÑ¥±”¹Ñ…‰%¹‘•àôÀíÉ•ÑÕÉ¸Ñ¥±”ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹!¥ÍÑ½Éå=‰Í•ÉÙ•‘±…Í¬¡É½Ü±½ÁÐ¥ì(€½¹ÍÐÑ¥Ñ±”ô‹²b²Vôƒ
Ü€ˆ­½ÁÐ¹ÍÑ…ÑÌ¬ˆƒ
Üƒ²‚²z”ƒªÒ²â„ƒ®ÂÃ²‚Tˆì(€½¹ÍÐ…Ñ¥Ù”õ½ÁÐ¹É…Ñ¥¹œ¹µ…À ¡¸±¤¤ôù¸øÀý¤è´Ä¤¹™¥±Ñ•È¡¤ôù¤øôÀ¤ì(€½¹ÍÐ”õ…Ñ¥Ù”¹±•¹Ñ ôôôÄý¡¥ÍÑ½ÉåMÑ…ÑQ¥±”¡…Ñ¥Ù•lÁt±½ÁÐ¹É…Ñ¥¹m…Ñ¥Ù•lÁut±Ñ¥Ñ±”¤é‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰¡¥ÍÑ½Éäµ¥½¸ˆ±½ÁÐ¹‘¥Í…‰±•ü‹ŠLˆèˆüˆ¤ì(€”¹Ñ¥Ñ±”õÑ¥Ñ±”í”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ±Ñ¥Ñ±”¤í”¹Ñ…‰%¹‘•àôÀí”¹‘…Ñ…Í•Ð¹½‰Í•ÉÙ•‘=Ý¹•Èô‰™±…Í¬ˆì(€¥˜¡½ÁÐ¹‘¥Í…‰±•¥”¹‘…Ñ…Í•Ð¹ÍÑ…Ñ”ô‰½™˜ˆì(€½¹ÍÐŒõÍÑ…Ñ”¹½¥±…Ñ…±½œì(€½¹ÍÐµ…Ñ¡•Ìõ½ÁÐ¹Ñ½­•¸˜™Œü¹…µ•}‰Õ¥±ôôõÉ½Ü¹…µ•}‰Õ¥±˜™MÑÉ¥¹œ¡Œ¹Ñ…É•Ñ}¥±•Ù•°¤ôôõMÑÉ¥¹œ¡É½Ü¹Ñ…É•Ñ}¥±•Ù•°¤ü¡Œ¹Ù•É¥™¥•‘}™±…Í­Íññmt¤¹™¥±Ñ•È¡àôùà¹Í¥µ}¥¹ÁÕÑ}Ñ½­•¸ôôõ½ÁÐ¹Ñ½­•¸˜™9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡à¹Á¡åÍ¥…±}¥Ñ•µ}¥¤¤émtì(€½¹ÍÐ¥‘Ìõl¸¸¹¹•ÜM•Ð¡µ…Ñ¡•Ì¹µ…À¡àôùà¹Á¡åÍ¥…±}¥Ñ•µ}¥¤¥tì(€½¹ÍÐÕÉ°õ¥‘Ì¹±•¹Ñ ôôôÄ˜™ÍÑ…Ñ”¹•ÅÕ¥Áµ•¹Ñ¥ÍÁ±…å	Õ¥±ôôõÉ½Ü¹…µ•}‰Õ¥±ýÍÑ…Ñ”¹•ÅÕ¥Áµ•¹Ñ%½¹UÉ±Ì¹•Ð¡¥‘ÍlÁt¤é¹Õ±°ì(€¥˜¡ÑåÁ•½˜ÕÉ°ôôô‰ÍÑÉ¥¹œˆ˜˜½y¡ÑÑÁÌép½p½É•¹‘•Ép¹Ý½É±‘½™Ý…ÉÉ…™Ñp¹½µp½m„µéuìÉõp½¥½¹Íp¼ üèÄáðÌÙðÔÙðØÑðÄÈà¥p½m„µèÀ´å|¼µt­p¸ üé©ÁñÁ¹ñÝ•‰À¤¼¹Ñ•ÍÐ¡ÕÉ°¤¥ì(€€€½¹ÍÐ™…±±‰…¬õ”¹Ñ•áÑ½¹Ñ•¹Ð±¥µœõ‘•Í¥¹9½‘” ‰¥µœˆ¤í¥µœ¹ÍÉŒõÕÉ°í¥µœ¹…±Ðôˆˆí¥µœ¹±½…‘¥¹œô‰±…éäˆí¥µœ¹É•™•ÉÉ•ÉA½±¥äô‰¹¼µÉ•™•ÉÉ•Èˆí¥µœ¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰•ÉÉ½Èˆ° ¤ôù”¹É•Á±…•¡¥±‘É•¸¡™…±±‰…¬¤±í½¹”éÑÉÕ•ô¤í”¹É•Á±…•¡¥±‘É•¸¡¥µœ¤ì(€ô(€É•ÑÕÉ¸”ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹!¥ÍÑ½Éå%½¹Ì¡É½Ü¥ì(€½¹ÍÐ…±±½…Ñ¥½¸õ‘•Í¥¹!¥ÍÑ½Éå±±½…Ñ¥½¸¡É½Ü¤±™±…Í¬õ…±±½…Ñ¥½¸¹™¥¹¡¼ôù¼¹½Ý¹•Èôôô‰™±…Í¬ˆ¤ì(€½¹ÍÐ¥½¹Ìõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰¡¥ÍÑ½Éäµ¥½¹Ìˆ¤í¥½¹Ì¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ±…±±½…Ñ¥½¸¹±•¹Ñ ü‹²‚²z”ƒ²jS²Ê´ƒ²V²vÓ²ö`ƒ®Â<ƒ²‚²z”ƒªÒ²â„ƒ®ÂÃ²‚Tˆè‹²‚²z”ƒ²jS²Ê´ƒ²ƒ¶tƒ
Üƒ²‚²j¤ƒªÊÃªÎðƒ®¾ã¶fW²vàˆ¤ì(€™½È¡½¹ÍÐm­•ä±±…‰•°±±åÁ¡t½˜‘•Í¥¹M±½Ñ=É‘•È¥ì(€€€¥˜¡­•äôôô‰™±…Í¬ˆ˜™™±…Í¬¥í¥½¹Ì¹…ÁÁ•¹¡‘•Í¥¹!¥ÍÑ½Éå=‰Í•ÉÙ•‘±…Í¬¡É½Ü±™±…Í¬¤¤í½¹Ñ¥¹Õ”íô(€€€½¹ÍÐØõ‘•Í¥¹¡½¥”¡É½Ü±­•ä¤±”õ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰¡¥ÍÑ½Éäµ¥½¸ˆ±Øü¹ÍÑ…Ñ”ôôô‰½™˜ˆü‹ŠLˆéØü¹ÍÑ…Ñ”ôôô‰¥ˆý±åÁ èˆüˆ¤ì(€€€”¹‘…Ñ…Í•Ð¹ÍÑ…Ñ”õØü¹ÍÑ…Ñ•ñð‰Õ¹­¹½Ý¸ˆí”¹Ñ¥Ñ±”õ±…‰•°¬ˆƒ
Ü€ˆ¬¡ØýØ¹Ù…±Õ”è‹®¾ã²‚sªÎÔˆ¤¬ˆƒ
Üƒ²‚²z”ƒ²jS²Ê´ƒªâÃ²’ ˆí”¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ±”¹Ñ¥Ñ±”¤ì(€€€½¹ÍÐÕÉ°õØü¹¥˜™É½Ü¹…µ•}‰Õ¥±˜™É½Ü¹…µ•}‰Õ¥±ôôõÍÑ…Ñ”¹•ÅÕ¥Áµ•¹Ñ¥ÍÁ±…å	Õ¥±ýÍÑ…Ñ”¹•ÅÕ¥Áµ•¹Ñ%½¹UÉ±Ì¹•Ð¡Ø¹¥¤é¹Õ±°ì(€€€¥˜¡ÑåÁ•½˜ÕÉ°ôôô‰ÍÑÉ¥¹œˆ˜˜½y¡ÑÑÁÌép½p½É•¹‘•Ép¹Ý½É±‘½™Ý…ÉÉ…™Ñp¹½µp½m„µéuìÉõp½¥½¹Íp¼ üèÄáðÌÙðÔÙðØÑðÄÈà¥p½m„µèÀ´å|¼µt­p¸ üé©ÁñÁ¹ñÝ•‰À¤¼¹Ñ•ÍÐ¡ÕÉ°¤¥ì(€€€€€½¹ÍÐ¥µœõ‘•Í¥¹9½‘” ‰¥µœˆ¤í¥µœ¹ÍÉŒõÕÉ°í¥µœ¹…±Ðôˆˆí¥µœ¹±½…‘¥¹œô‰±…éäˆí¥µœ¹É•™•ÉÉ•ÉA½±¥äô‰¹¼µÉ•™•ÉÉ•Èˆí¥µœ¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰•ÉÉ½Èˆ° ¤ôù”¹É•Á±…•¡¥±‘É•¸¡±åÁ ¤±í½¹”éÑÉÕ•ô¤í”¹É•Á±…•¡¥±‘É•¸¡¥µœ¤ì(€€€ô(€€€¥½¹Ì¹…ÁÁ•¹¡”¤ì(€ô(€™½È¡½¹ÍÐ½ÁÐ½˜…±±½…Ñ¥½¸¹™¥±Ñ•È¡¼ôù¼¹½Ý¹•È„ôô‰™±…Í¬ˆ¤¥ì(€€€½¹ÍÐÉ½ÕÀõ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰¡¥ÍÑ½ÉäµÉ…™ÐµÁ…¥Èˆ¤íÉ½ÕÀ¹‘…Ñ…Í•Ð¹½Ý¹•Èõ½ÁÐ¹½Ý¹•Èì(€€€½¹ÍÐÑ¥Ñ±”õ½ÁÐ¹±…‰•°¬ˆƒ
Ü€ˆ­½ÁÐ¹ÍÑ…ÑÌ¬ˆƒ
Üƒ²‚²z”ƒªÒ²â„ƒ®ÂÃ²‚Tˆì(€€€É½ÕÀ¹Ñ¥Ñ±”õÑ¥Ñ±”íÉ½ÕÀ¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ±Ñ¥Ñ±”¤ì(€€€½ÁÐ¹É…Ñ¥¹œ¹™½É…  ¡¸±¤¤ôùí¥˜¡¸øÀ¥É½ÕÀ¹…ÁÁ•¹¡¡¥ÍÑ½ÉåMÑ…ÑQ¥±”¡¤±¸±Ñ¥Ñ±”¤¤íô¤ì(€€€¥˜ …½ÁÐ¹É…Ñ¥¹œ¹Í½µ”¡¸ôù¸øÀ¤¥í½¹ÍÐÑ¥±”õ‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°‰¡¥ÍÑ½Éäµ¥½¸ˆ°‹ŠLˆ¤íÑ¥±”¹Ñ¥Ñ±”õÑ¥Ñ±”íÉ½ÕÀ¹…ÁÁ•¹¡Ñ¥±”¤íô(€€€¥½¹Ì¹…ÁÁ•¹¡É½ÕÀ¤ì(€ô(€É•ÑÕÉ¸¥½¹Ìì)ô)™Õ¹Ñ¥½¸‘•Í¥¹I•½É‘Q¥Ñ±”¡É½Ü¥íÉ•ÑÕÉ¸ÍÁ•1…‰•±ÍmÉ½Ü¹±…ÍÌ¬ˆ¼ˆ­É½Ü¹ÍÁ•uññÉ½Ü¹±…ÍÌ¬ˆƒ
Ü€ˆ­É½Ü¹ÍÁ•Œíô)™Õ¹Ñ¥½¸‘•Í¥¹I•½É‘M½Á”¡É½Ü¥íÉ•ÑÕÉ¸l‰¥±Ù°€ˆ­É½Ü¹Ñ…É•Ñ}¥±•Ù•°±9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Ü¹½µ‰…Ñ}Ñ…É•ÑÌ¤ýÉ½Ü¹½µ‰…Ñ}Ñ…É•ÑÌ¬ˆƒ®2²ˆè‹®2²ƒ®¾ã¶fW²vàˆ±9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡É½Ü¹½µ‰…Ñ}‘ÕÉ…Ñ¥½¹}Í•½¹‘Ì¤ýÉ½Ü¹½µ‰…Ñ}‘ÕÉ…Ñ¥½¹}Í•½¹‘Ì¬‹²Ò ˆè‹².sªÂƒ®¾ã¶fW²và‰t¹©½¥¸ ˆƒ
Ü€ˆ¤íô)™Õ¹Ñ¥½¸‘•Í¥¹!¥ÍÑ½ÉåMÑ…ÑÕÌ¡É½Ü¥í½¹ÍÐÀõ‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¤í¥˜¡Àü¹ÍÑ…Ñ”ôôô‰AIY%=UM}MY}=	MIYQ%=8ˆ¥É•ÑÕÉ¸€‹²vÓ²‚ƒ²‚²z”ƒªÒ²â„ˆì(€¥˜¡Àü¹ÍÑ…Ñ”ôôô‰5Q!%9}I=I}MQQˆ¥É•ÑÕÉ¸É½Ü¹É•½É‘•‘}ÍÑ…ÑÕÌü¹ÍÑ…ÉÑÍ]¥Ñ  ‰AUM|ˆ¤ü‹²’G®. ƒ
Üƒ²‚²z”ƒªÒ²â„ˆè‹²‚²z”ƒªÒ²â„ˆì(€É•ÑÕÉ¸€¡í9=Q}MQIQè‹ªÎ²
Àƒ®2ªâÀˆ±IU99%9è‹².“¶Z$ƒ²’Dƒ®bC®*Pƒ²z³ªÂpˆ±EUUè‹².“¶Z$ƒ®2ªâÀˆ±AUM}UMI}90è‹²’G®. ƒ
Üƒ²z³ªÂpƒªÂ®*”ˆ±AUM}1AM}	UPè‹².sªÂƒ²‚s¶Vpƒ²’G®. ˆ±AUM}%9Y=Q%=9}9Q%Y}	UPè‹¶j3²Â ƒ²’G®. ˆ±AUM}!}=91dè‹²êC².pƒ²†Ã¶j0ƒ²f®Ž0ˆ±	1=-}=I}AIQ%0è‹².“¶Z$ƒ²Â£®. ˆ±AIQ%1}=I}	1=-è‹®Ú®Úƒ².“¶Z$ˆ±	UQ}a!UMQè‹²¶Vpƒ®>®.°ˆ±AMLè‹²‚²z”ƒªâÃ®†t‰ô¥mÉ½Ü¹É•½É‘•‘}ÍÑ…ÑÕÍuñð‹²¶pƒ®¾ã¶fW²vàˆì)ô)™Õ¹Ñ¥½¸‘•Í¥¹!¥ÍÑ½ÉåÁÌ¡É½Ü¥í½¹ÍÐÀõ‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¤±¸õ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰¡¥ÍÑ½Éäµ‘ÁÌˆ¤í¸¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Íµ…±°ˆ°ˆˆ±Àü¹ÍÑ…Ñ”ôôô‰AIY%=UM}MY}=	MIYQ%=8ˆü‹²vÓ²‚ƒªÒ²â„ALˆè‹ªÒ²â„ALˆ¤±‘•Í¥¹9½‘” ‰ÍÑÉ½¹œˆ°ˆˆ±Àý¹Õµ‰•È¡À¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸°Ä¤è‹ŠLˆ¤¤íÉ•ÑÕÉ¸¸íô)™Õ¹Ñ¥½¸‘•Í¥¹!¥ÍÑ½ÉåMÑ…ÑÌ¡É½Ü¥í½¹ÍÐÀõ‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¤±É¥õ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰¡¥ÍÑ½ÉäµÍÑ…ÑÌˆ¤í™½È¡½¹ÍÐm­•ä±±…‰•±t½˜ÍÑ…Ñ=É‘•È¥í½¹ÍÐØõ‘•Í¥¹9½‘” ‰‘¥Øˆ¤íØ¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Íµ…±°ˆ°ˆˆ±±…‰•°¤±‘•Í¥¹9½‘” ‰ÍÑÉ½¹œˆ°ˆˆ±Àý¹Õµ‰•È¡À¹…‰Í½±ÕÑ•}É…Ñ¥¹}Qm­•åt¤è‹ŠLˆ¤¤íÉ¥¹…ÁÁ•¹¡Ø¤íõÉ•ÑÕÉ¸É¥íô)™Õ¹Ñ¥½¸‘•Í¥¹=Á•¹I•½É¡¥¥í¥˜ …‘•Í¥¹U¤¹É•…‘åññÍÑ…Ñ”¹‰ÕÍä¥É•ÑÕÉ¸ì ‰É••¹ÐµÍ•ÍÍ¥½¸µ¥ˆ¤¹Ù…±Õ”õ¥ì ‰É••¹Ðµ½Á•¸µ‰Ñ¸ˆ¤¹‘¥Í…‰±•õ™…±Í”íÉ•ÑÕÉ¸½Á•¹!¥ÍÑ½ÉåI•ÍÕ±Ð¡¥¤íô(¼¼1…ˆÈÄÄè½µÁ…Ð°Í…Ù•½‰Í•ÉÙ…Ñ¥½¸½¹±äì¹•Ù•ÈÍÕ‰ÍÑ¥ÑÕÑ”É•ÅÕ•ÍÑ•½ÈÕÉÉ•¹Ð½ÁÑ¥½¹Ì¸)™Õ¹Ñ¥½¸‘•Í¥¹!¥ÍÑ½Éå±±½…Ñ¥½¸¡É½Ü¥ì(€½¹ÍÐ„õ‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¤ü¹…±±½…Ñ¥½¹}ÁÉ•Ù¥•Üì(€¥˜¡„ü¹Í½ÕÉ”„ôô‰I=I})=%9Q}=AQ%=9L‰ñð…ÉÉ…ä¹¥ÍÉÉ…ä¡„¹½ÁÑ¥½¹Ì¥ññ„¹½ÁÑ¥½¹Ì¹±•¹Ñ ðÅññ„¹½ÁÑ¥½¹Ì¹±•¹Ñ øÌ¥É•ÑÕÉ¸mtì(€½¹ÍÐÍ••¸õ¹•ÜM•Ð ¤±É•ÍÕ±Ðõmtì(€™½È¡½¹ÍÐ¼½˜„¹½ÁÑ¥½¹Ì¥ì(€€€¥˜ …½ñð„¡¼¹½Ý¹•Èôôô‰™±…Í¬‰ññ=‰©•Ð¹¡…Í=Ý¸¡Í±½Ñ9…µ•Ì±¼¹½Ý¹•È¤¥ññÍ••¸¹¡…Ì¡¼¹½Ý¹•È¥ñð…ÉÉ…ä¹¥ÍÉÉ…ä¡¼¹É…Ñ¥¹œ¥ññ¼¹É…Ñ¥¹œ¹±•¹Ñ „ôôÑñð…¼¹É…Ñ¥¹œ¹•Ù•Éä¡¸ôù9Õµ‰•È¹¥ÍM…™•%¹Ñ••È¡¸¤˜™¸øôÀ¤¥É•ÑÕÉ¸mtì(€€€Í••¸¹…‘¡¼¹½Ý¹•È¤ì(€€€½¹ÍÐ±…‰•°õ¼¹½Ý¹•Èôôô‰™±…Í¬ˆü‹²b²VôˆéÍ±½Ñ9…µ•Ím¼¹½Ý¹•Étì(€€€½¹ÍÐÍÑ…ÑÌõÍÑ…Ñ=É‘•È¹µ…À ¡l±¹…µ•t±¤¤ôù¼¹É…Ñ¥¹m¥tøÀý¹…µ”¬ˆ€¬ˆ­¹Õµ‰•È¡¼¹É…Ñ¥¹m¥t¤é¹Õ±°¤¹™¥±Ñ•È¡	½½±•…¸¤¹©½¥¸ ˆƒ
Ü€ˆ¤ì(€€€É•ÍÕ±Ð¹ÁÕÍ ¡í½Ý¹•Èé¼¹½Ý¹•È±±…‰•°±ÍÑ…ÑÌéÍÑ…ÑÍñð¡¼¹½Ý¹•Èôôô‰™±…Í¬ˆ˜™¼¹‘¥Í…‰±•ôôõÑÉÕ”ü‹®¾ã²
³²j¤ˆè‹ªÎƒ²‚TÉ…Ñ¥¹œ€Àˆ¤±É…Ñ¥¹œé¼¹É…Ñ¥¹œ±‘¥Í…‰±•é¼¹‘¥Í…‰±•ôôõÑÉÕ”±Ñ½­•¸é¼¹½Ý¹•Èôôô‰™±…Í¬ˆ˜™ÑåÁ•½˜¼¹Ñ½­•¸ôôô‰ÍÑÉ¥¹œˆ˜˜½ymµi„µèÀ´å}uìÄ°äÁô¼¹Ñ•ÍÐ¡¼¹Ñ½­•¸¤ý¼¹Ñ½­•¸é¹Õ±±ô¤ì(€ô(€¥˜ …Í••¸¹¡…Ì ‰™±…Í¬ˆ¤¥É•ÑÕÉ¸mtì(€É•ÑÕÉ¸É•ÍÕ±Ð¹Í½ÉÐ ¡„±ˆ¤ôù„¹½Ý¹•Èôôô‰™±…Í¬ˆü´Äéˆ¹½Ý¹•Èôôô‰™±…Í¬ˆüÄéÍÑ…Ñ=ÁÑ¥½¹Ì¹¥¹‘•á=˜¡„¹½Ý¹•È¤µÍÑ…Ñ=ÁÑ¥½¹Ì¹¥¹‘•á=˜¡ˆ¹½Ý¹•È¤¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹I•½É‘…É¡É½Ü¥ì(€½¹ÍÐ…Éõ‘•Í¥¹9½‘” ‰…ÉÑ¥±”ˆ°‰¡¥ÍÑ½Éäµ…Éˆ¤±¡•…õ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰¡¥ÍÑ½Éäµ…Éµ¡•…ˆ¤±¥‘•¹Ñ¥Ñäõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰¡¥ÍÑ½Éäµ…Éµ¥‘•¹Ñ¥Ñäˆ¤ì(€…É¹‘…Ñ…Í•Ð¹É•½É‘%õÉ½Ü¹Í•ÍÍ¥½¹}¥ì(€¥‘•¹Ñ¥Ñä¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ÍÑÉ½¹œˆ°ˆˆ±‘•Í¥¹I•½É‘Q¥Ñ±”¡É½Ü¤¤±‘•Í¥¹9½‘” ‰Íµ…±°ˆ°ˆˆ±‘•Í¥¹I•½É‘M½Á”¡É½Ü¤¤¤ì(€½¹ÍÐÉ¥¡Ðõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰¡¥ÍÑ½Éäµ…ÉµÍÑ…ÑÕÌˆ¤±Àõ‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¤ì(€É¥¡Ð¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ÍÁ…¸ˆ°ˆˆ±‘•Í¥¹!¥ÍÑ½ÉåMÑ…ÑÕÌ¡É½Ü¤¤±‘•Í¥¹9½‘” ‰Íµ…±°ˆ°ˆˆ±9Õµ‰•È¹¥Í¥¹¥Ñ”¡É½Ü¹ÕÁ‘…Ñ•‘}Õ¹¥à¤ý¹•Ü…Ñ”¡É½Ü¹ÕÁ‘…Ñ•‘}Õ¹¥à¨ÄÀÀÀ¤¹Ñ½1½…±•…Ñ•MÑÉ¥¹œ ‰­¼µ-Hˆ¤è‹®
ƒ²žpƒ®¾ã¶fW²vàˆ¤¤ì(€É¥¡Ð¹‘…Ñ…Í•Ð¹½‰Í•ÉÙ•õÀü¹ÍÑ…Ñ•ñð‰¹½¹”ˆì(€¡•…¹…ÁÁ•¹¡¥‘•¹Ñ¥Ñä±‘•Í¥¹!¥ÍÑ½Éå%½¹Ì¡É½Ü¤±‘•Í¥¹!¥ÍÑ½ÉåÁÌ¡É½Ü¤±É¥¡Ð¤í…É¹…ÁÁ•¹¡¡•…¤ì(€¥˜¡À¥…É¹…ÁÁ•¹¡‘•Í¥¹!¥ÍÑ½ÉåMÑ…ÑÌ¡É½Ü¤±‘•Í¥¹I…Ñ¥¹	…¹¡À¹…‰Í½±ÕÑ•}É…Ñ¥¹}P±À¹™¥¹…±}P¤¤ì(€•±Í”…É¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Àˆ°‰¡¥¹Ð¡¥ÍÑ½Éäµ¹¼µ½‰Í•ÉÙ…Ñ¥½¸ˆ°‹²‚²z—®BpƒªÒ²â„ƒ²"c²æ`ƒ²^²v0ƒ
Ü€ˆ­‘•Í¥¹!¥ÍÑ½ÉåMÑ…ÑÕÌ¡É½Ü¤¤¤ì(€½¹ÍÐ™½½Ðõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰¡¥ÍÑ½Éäµ…Éµ™½½Ðˆ¤±Í½Á”õ‘•Í¥¹9½‘” ‰Íµ…±°ˆ°ˆˆ°¡Àü‹²Ös²ŠP€ˆ­¹Õµ‰•È¡À¹™¥¹…±}P¤¬ˆƒ
ÜM4€ˆ­¹Õµ‰•È¡À¹Í¥µ}Í•´°È¤¬ˆƒ
Ü€ˆèˆˆ¤¬‰%€ˆ­É½Ü¹Í•ÍÍ¥½¹}¥¹Í±¥” ´Ø¤¤ì(€½¹ÍÐ±…‰•°õ‘•Í¥¹9½‘” ‰±…‰•°ˆ°‰¡¥ÍÑ½Éäµ½µÁ…É”µ¡•¬ˆ¤±¡•¬õ‘•Í¥¹9½‘” ‰¥¹ÁÕÐˆ¤í¡•¬¹ÑåÁ”ô‰¡•­‰½àˆí¡•¬¹‘…Ñ…Í•Ð¹½µÁ…É•I•½ÉõÉ½Ü¹Í•ÍÍ¥½¹}¥í¡•¬¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ±…‰•°ˆ±‘•Í¥¹I•½É‘Q¥Ñ±”¡É½Ü¤¬ˆƒ®æªÖ@ƒ²ƒ¶tˆ¤ì(€¡•¬¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùí¥˜¡¡•¬¹¡•­•¥í¥˜¡‘•Í¥¹U¤¹Í•±•Ñ•¹±•¹Ñ ðÈ¥‘•Í¥¹U¤¹Í•±•Ñ•¹ÁÕÍ ¡É½Ü¹Í•ÍÍ¥½¹}¥¤íõ•±Í”‘•Í¥¹U¤¹Í•±•Ñ•õ‘•Í¥¹U¤¹Í•±•Ñ•¹™¥±Ñ•È¡¥ôù¥„ôõÉ½Ü¹Í•ÍÍ¥½¹}¥¤í‘•Í¥¹UÁ‘…Ñ•!¥ÍÑ½ÉåM•±•Ñ¥½¸ ¤íô¤í±…‰•°¹…ÁÁ•¹¡¡•¬±‘½Õµ•¹Ð¹É•…Ñ•Q•áÑ9½‘” ‹²†ÃªÆÐƒ®æªÖ@ˆ¤¤ì(€½¹ÍÐ…Ñ¥½¹Ìõ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰…Ñ¥½¹Ìˆ¤±‘•Ñ…¥°õ‘•Í¥¹9½‘” ‰‰ÕÑÑ½¸ˆ°‰‰Ñ¸Í•½¹‘…Éä¡¥ÍÑ½Éäµ‘•Ñ…¥°µ…Ñ¥½¸ˆ°‹ªâÃ®†tƒ²²àˆ¤í‘•Ñ…¥°¹ÑåÁ”ô‰‰ÕÑÑ½¸ˆí‘•Ñ…¥°¹‘…Ñ…Í•Ð¹‘•Ñ…¥±I•½ÉõÉ½Ü¹Í•ÍÍ¥½¹}¥í‘•Ñ…¥°¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ•áÁ…¹‘•ˆ°‰™…±Í”ˆ¤í‘•Ñ…¥°¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ½¹ÑÉ½±Ìˆ°‰±…ˆÈÄÈµ¡¥ÍÑ½Éäµ‘•Ñ…¥°ˆ¤í‘•Ñ…¥°¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùí½¹ÍÐ½Á•¹¥¹œõ‘•Í¥¹U¤¹‘•Ñ…¥±%„ôõÉ½Ü¹Í•ÍÍ¥½¹}¥í‘•Í¥¹U¤¹‘•Ñ…¥±%õ½Á•¹¥¹œýÉ½Ü¹Í•ÍÍ¥½¹}¥é¹Õ±°í‘•Í¥¹UÁ‘…Ñ•!¥ÍÑ½Éå•Ñ…¥° ¤í¥˜¡ÕÉÉ•¹ÑY¥•Üôôô‰¡¥ÍÑ½Éäˆ¥ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤í¥˜¡½Á•¹¥¹œ¥í½¹ÍÐÑ¥Ñ±”ô ‰‘•Í¥¸µ¡¥ÍÑ½Éäµ‘•Ñ…¥°µÑ¥Ñ±”ˆ¤íÑ¥Ñ±”¹™½ÕÌ¡íÁÉ•Ù•¹ÑMÉ½±°éÑÉÕ•ô¤íÑ¥Ñ±”¹ÍÉ½±±%¹Ñ½Y¥•Ü¡í‰±½¬è‰¹•…É•ÍÐ‰ô¤íõ•±Í”‘•Ñ…¥°¹™½ÕÌ ¤íô¤ì(€½¹ÍÐ½Á•¸õ‘•Í¥¹9½‘” ‰‰ÕÑÑ½¸ˆ°‰‰Ñ¸Í•½¹‘…Éä¡¥ÍÑ½Éäµ½Á•¸µ…Ñ¥½¸ˆ±Àü‹ªÊÃªÎðƒ®ÎÓªâÀƒŠHˆè‹ªâÃ®†tƒ²^ÓªâÀƒŠHˆ¤í½Á•¸¹ÑåÁ”ô‰‰ÕÑÑ½¸ˆí½Á•¸¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôù‘•Í¥¹=Á•¹I•½É¡É½Ü¹Í•ÍÍ¥½¹}¥¤¤í…Ñ¥½¹Ì¹…ÁÁ•¹¡‘•Ñ…¥°±½Á•¸¤í™½½Ð¹…ÁÁ•¹¡±…‰•°±Í½Á”±…Ñ¥½¹Ì¤í…É¹…ÁÁ•¹¡™½½Ð¤íÉ•ÑÕÉ¸…Éì)ô)™Õ¹Ñ¥½¸‘•Í¥¹UÁ‘…Ñ•!¥ÍÑ½ÉåM•±•Ñ¥½¸ ¥ì(€™½È¡½¹ÍÐ”½˜€ ‰‘•Í¥¸µ¡¥ÍÑ½Éäµ±¥ÍÐˆ¤¹ÅÕ•ÉåM•±•Ñ½É±° ‰m‘…Ñ„µ½µÁ…É”µÉ•½É‘tˆ¤¥í”¹¡•­•õ‘•Í¥¹U¤¹Í•±•Ñ•¹¥¹±Õ‘•Ì¡”¹‘…Ñ…Í•Ð¹½µÁ…É•I•½É¤í”¹‘¥Í…‰±•ô…”¹¡•­•˜™‘•Í¥¹U¤¹Í•±•Ñ•¹±•¹Ñ øôÈíô(€½¹ÍÐ©ÕµÀô ‰‘•Í¥¸µ½µÁ…É”µ©ÕµÀˆ¤í©ÕµÀ¹¡¥‘‘•¸ô…‘•Í¥¹U¤¹Í•±•Ñ•¹±•¹Ñ í©ÕµÀ¹Ñ•áÑ½¹Ñ•¹Ðô‹²ƒ¶tƒ®æªÖ@ƒ®ÎÓªâÀ€ ˆ­‘•Í¥¹U¤¹Í•±•Ñ•¹±•¹Ñ ¬ˆ¼È¤ˆì(€‘•Í¥¹I•¹‘•É½µÁ…É” ¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹UÁ‘…Ñ•!¥ÍÑ½Éå•Ñ…¥° ¥ì(€½¹ÍÐÁ…¹•°ô ‰‘•Í¥¸µ¡¥ÍÑ½Éäµ‘•Ñ…¥°ˆ¤±¥¹±¥¹”ô ‰±…ˆÈÄÈµ¡¥ÍÑ½Éäµ‘•Ñ…¥°ˆ¤±Á…É­¥¹œô ‰±…ˆÈÄÈµ¡¥ÍÑ½Éäµ‘•Ñ…¥°µÁ…É­¥¹œˆ¤í¥˜ …Á…¹•±ñð…¥¹±¥¹•ñð…Á…É­¥¹œ¥É•ÑÕÉ¸ì(€±•ÐÍ•±•Ñ•‘…Éõ¹Õ±°ì(€™½È¡½¹ÍÐ…É½˜€ ‰‘•Í¥¸µ¡¥ÍÑ½Éäµ±¥ÍÐˆ¤¹ÅÕ•ÉåM•±•Ñ½É±° ‰m‘…Ñ„µÉ•½Éµ¥‘tˆ¤¥í½¹ÍÐ½¸õ…É¹‘…Ñ…Í•Ð¹É•½É‘%ôôõ‘•Í¥¹U¤¹‘•Ñ…¥±%í…É¹‘…Ñ…Í•Ð¹‘•Ñ…¥±M•±•Ñ•õMÑÉ¥¹œ¡½¸¤í½¹ÍÐ‰ÕÑÑ½¸õ…É¹ÅÕ•ÉåM•±•Ñ½È ‰m‘…Ñ„µ‘•Ñ…¥°µÉ•½É‘tˆ¤í‰ÕÑÑ½¸ü¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µÁÉ•ÍÍ•ˆ±MÑÉ¥¹œ¡½¸¤¤í‰ÕÑÑ½¸ü¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µ•áÁ…¹‘•ˆ±MÑÉ¥¹œ¡½¸¤¤í¥˜¡‰ÕÑÑ½¸¥‰ÕÑÑ½¸¹Ñ•áÑ½¹Ñ•¹Ðõ½¸ü‹²²àƒ®.¯ªâÀˆè‹ªâÃ®†tƒ²²àˆí¥˜¡½¸¥Í•±•Ñ•‘…Éõ…Éíô(€Á…¹•°¹É•Á±…•¡¥±‘É•¸ ¤í½¹ÍÐÉ½Üõ‘•Í¥¹U¤¹¡¥ÍÑ½Éä¹™¥¹¡àôùà¹Í•ÍÍ¥½¹}¥ôôõ‘•Í¥¹U¤¹‘•Ñ…¥±%¤ì(€¥˜ …É½Ýñð…Í•±•Ñ•‘…É¥í¥¹±¥¹”¹¡¥‘‘•¸õÑÉÕ”íÁ…É­¥¹œ¹…ÁÁ•¹¡¥¹±¥¹”¤íÉ•ÑÕÉ¸íô(€Í•±•Ñ•‘…É¹…ÁÁ•¹¡¥¹±¥¹”¤í¥¹±¥¹”¹¡¥‘‘•¸õ™…±Í”ì(€½¹ÍÐÀõ‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¤±ÍÑ…ÑÕÌõ‘•Í¥¹9½‘” ‰Àˆ°‰¡¥ÍÑ½Éäµ‘•Ñ…¥°µÍÑ…ÑÕÌˆ±‘•Í¥¹!¥ÍÑ½ÉåMÑ…ÑÕÌ¡É½Ü¤¤íÍÑ…ÑÕÌ¹‘…Ñ…Í•Ð¹½‰Í•ÉÙ•õÀü¹ÍÑ…Ñ•ñð‰¹½¹”ˆì(€Á…¹•°¹…ÁÁ•¹¡ÍÑ…ÑÕÌ±‘•Í¥¹9½‘” ‰ Ìˆ°ˆˆ±‘•Í¥¹I•½É‘Q¥Ñ±”¡É½Ü¤¤±‘•Í¥¹9½‘” ‰Àˆ°‰¡¥¹Ðˆ±‘•Í¥¹I•½É‘M½Á”¡É½Ü¤¤±‘•Í¥¹!¥ÍÑ½Éå%½¹Ì¡É½Ü¤¤ì(€½¹ÍÐ™…ÑÌõ‘•Í¥¹9½‘” ‰‘°ˆ°‰¡¥ÍÑ½Éäµ‘•Ñ…¥°µ™…ÑÌˆ¤±…‘ô¡±…‰•°±Ù…±Õ”¤ôùí™…ÑÌ¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰‘Ðˆ°ˆˆ±±…‰•°¤±‘•Í¥¹9½‘” ‰‘ˆ°ˆˆ±Ù…±Õ”¤¤íôì(€…‘ ‹ªâÃ®†tƒªÂÇ².€ˆ±9Õµ‰•È¹¥Í¥¹¥Ñ”¡É½Ü¹ÕÁ‘…Ñ•‘}Õ¹¥à¤ý¹•Ü…Ñ”¡É½Ü¹ÕÁ‘…Ñ•‘}Õ¹¥à¨ÄÀÀÀ¤¹Ñ½1½…±•…Ñ•MÑÉ¥¹œ ‰­¼µ-Hˆ¤è‹®¾ã²‚sªÎÔˆ¤ì(€…‘ ‹ªÊ3²zƒ®æ3®Npˆ±É½Ü¹…µ•}‰Õ¥±‘ñð‹®¾ã²‚sªÎÔˆ¤í…‘ ‰M¥µÉ•Ù¥Í¥½¸ˆ±É½Ü¹Í¥µ}É•Ù¥Í¥½¹ñð‹®¾ã²‚sªÎÔˆ¤ì(€…‘ ‹²Òw®~$ƒ²z®‚”ˆ±=‰©•Ð¹¡…Í=Ý¸¡É½Ü°‰É•ÅÕ•ÍÑ•‘}™¥¹…±}Pˆ¤ü¡É½Ü¹É•ÅÕ•ÍÑ•‘}™¥¹…±}Pôôõ¹Õ±°ü‹²zC®>dˆéMÑÉ¥¹œ¡É½Ü¹É•ÅÕ•ÍÑ•‘}™¥¹…±}P¤¤è‹®¾ã²‚sªÎÔˆ¤ì(€…‘ ‹²Ös²ŠPˆ±Àý¹Õµ‰•È¡À¹™¥¹…±}P¤è‹ªÒ²â„ƒ²^²v0ˆ¤í…‘¡Àü¹ÍÑ…Ñ”ôôô‰AIY%=UM}MY}=	MIYQ%=8ˆü‹²vÓ²‚ƒªÒ²â„ALˆè‹ªÒ²â„ALˆ±Àý¹Õµ‰•È¡À¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸°Ä¤è‹ªÒ²â„ƒ²^²v0ˆ¤í…‘ ‰M4ˆ±Àý¹Õµ‰•È¡À¹Í¥µ}Í•´°È¤è‹®¾ã²‚sªÎÔˆ¤íÁ…¹•°¹…ÁÁ•¹¡™…ÑÌ¤ì(€¥˜¡À¥Á…¹•°¹…ÁÁ•¹¡‘•Í¥¹!¥ÍÑ½ÉåMÑ…ÑÌ¡É½Ü¤±‘•Í¥¹I…Ñ¥¹	…¹¡À¹…‰Í½±ÕÑ•}É…Ñ¥¹}P±À¹™¥¹…±}P¤¤ì(€½¹ÍÐ…±±½…Ñ¥½¸õ‘•Í¥¹!¥ÍÑ½Éå±±½…Ñ¥½¸¡É½Ü¤ì(€Á…¹•°¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Àˆ°‰¡¥¹Ðˆ±…±±½…Ñ¥½¸¹±•¹Ñ ü‹²b²V÷
ß²‚s²zDƒ²*“¶¼ƒ²V²vÓ²öc²v ƒ²‚²z”ƒªÒ²â„ƒ®ÂÃ²‚W²z®.#®.¸ƒ²"c²æc®*Pƒ²V²vÓ²öc²^@ƒ®ž#²jÃ²*“®–ðƒ²b³®š³ªÆÃ®
`ƒ²ƒ¶w¶VÐƒ¶fW²vã¶Vc²ã²jP¸ˆè‹²‚²z”ƒ²jS²Ê´ƒªâÃ²’ ƒ
Üƒ².“²‚pƒ²‚²j¤ƒ®¾ã¶fW²và¸ƒªÊÃªÎðƒ®ÎÓªâÃ²^C²pƒ².“¶Z$ƒ²z®‚—²vƒ¶fW²vã¶V€ƒ²"`ƒ²z#²*×®.#®.¸ˆ¤¤ì(€½¹ÍÐ¡½¥•Ìõ‘•Í¥¹9½‘” ‰‘°ˆ°‰¡¥ÍÑ½Éäµ‘•Ñ…¥°µ™…ÑÌˆ¤í™½È¡½¹ÍÐm­•ä±±…‰•±t½˜‘•Í¥¹M±½Ñ=É‘•È¥í¡½¥•Ì¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰‘Ðˆ°ˆˆ±±…‰•°¤±‘•Í¥¹9½‘” ‰‘ˆ°ˆˆ±‘•Í¥¹¡½¥”¡É½Ü±­•ä¤ü¹Ù…±Õ•ñð‹®¾ã²‚sªÎÔˆ¤¤íõ½¹ÍÐ‘•Ñ…¥°õ‘•Í¥¹9½‘” ‰‘•Ñ…¥±Ìˆ°‰¡¥ÍÑ½ÉäµÉ•ÅÕ•ÍÐµ‘•Ñ…¥°ˆ¤±ÍÕµµ…Éäõ‘•Í¥¹9½‘” ‰ÍÕµµ…Éäˆ°ˆˆ°‹²jS²Ê·¶Vpƒ²z—®æ
ß²3®ª£¶J ƒ²ã®ÚªÂHˆ¤í‘•Ñ…¥°¹…ÁÁ•¹¡ÍÕµµ…Éä±¡½¥•Ì¤ì(€½¹ÍÐ½Á•¸õ‘•Í¥¹9½‘” ‰‰ÕÑÑ½¸ˆ°‰‰Ñ¸ˆ±Àü‹ªÊÃªÎðƒ®ÎÓªâÀƒŠHˆè‹ªâÃ®†tƒ²^ÓªâÀƒŠHˆ¤í½Á•¸¹ÑåÁ”ô‰‰ÕÑÑ½¸ˆí½Á•¸¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôù‘•Í¥¹=Á•¹I•½É¡É½Ü¹Í•ÍÍ¥½¹}¥¤¤íÁ…¹•°¹…ÁÁ•¹¡½Á•¸±‘•Ñ…¥°±‘•Í¥¹9½‘” ‰Àˆ°‰¡¥¹Ðˆ°‹²^Ó®z3²v ƒ¶b²z°ƒ¶:ã²žDƒ®Â<ƒ².“¶Z$ƒ®2²²vƒ®ÎªÊ÷¶Vc²ž ƒ²V+²*×®.#®.¸ˆ¤¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹½µÁ…É•Y…±Õ•Ì¡É½Ü¥ì(€½¹ÍÐÀõ‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¤±¡½¥”õ­•äôùí½¹ÍÐØõ‘•Í¥¹¡½¥”¡É½Ü±­•ä¤íÉ•ÑÕÉ¸ØýíÙ…±Õ”éØ¹Ù…±Õ”±­¹½Ý¸éØ¹­¹½Ý¹ôé¹Õ±°íôì(€½¹ÍÐÙ…°ô¡à±‘¥ÍÁ±…äõà¤ôùàôôõÕ¹‘•™¥¹•‘ññàôôõ¹Õ±°ý¹Õ±°éíÙ…±Õ”éMÑÉ¥¹œ¡‘¥ÍÁ±…ä¤±­•äéà±­¹½Ý¸éÑÉÕ•ôì(€½¹ÍÐ½ÁÑ¥½¹Ìõ‘•Í¥¹!¥ÍÑ½Éå±±½…Ñ¥½¸¡É½Ü¤ì(€½¹ÍÐ…±±½…Ñ•õ½ÁÑ¥½¹Ì¹±•¹Ñ ýíÙ…±Õ”é½ÁÑ¥½¹Ì¹µ…À¡¼ôù¼¹±…‰•°¬ˆ€ˆ­¼¹ÍÑ…ÑÌ¤¹©½¥¸ ˆ€¼€ˆ¤±­•äé)M=8¹ÍÑÉ¥¹¥™ä¡½ÁÑ¥½¹Ì¹µ…À¡¼ôùm¼¹½Ý¹•È±¼¹É…Ñ¥¹œ±¼¹‘¥Í…‰±•‘t¤¤±­¹½Ý¸éÑÉÕ•ôé¹Õ±°ì(€É•ÑÕÉ¸ml‹²‚®²ã¶fPˆ±Ù…°¡‘•Í¥¹I•½É‘Q¥Ñ±”¡É½Ü¤¥t±l‹®ª§¶Fp¥±Ù°ˆ±Ù…°¡É½Ü¹Ñ…É•Ñ}¥±•Ù•°¥t±l‰M¥µÉ•Ù¥Í¥½¸ˆ±Ù…°¡É½Ü¹Í¥µ}É•Ù¥Í¥½¸¥t°l‹ªÊ3²zƒ®æ3®Npˆ±Ù…°¡É½Ü¹…µ•}‰Õ¥±¥t°l‹®2²ƒ²"`ˆ±Ù…°¡É½Ü¹½µ‰…Ñ}Ñ…É•ÑÌ¥t±l‹²‚¶"°ƒ².sªÂ€£²Ò ¤ˆ±Ù…°¡É½Ü¹½µ‰…Ñ}‘ÕÉ…Ñ¥½¹}Í•½¹‘Ì¥t±l‹²Òw¶V¤ƒ²z®‚”ˆ±=‰©•Ð¹¡…Í=Ý¸¡É½Ü°‰É•ÅÕ•ÍÑ•‘}™¥¹…±}Pˆ¤ýÙ…°¡É½Ü¹É•ÅÕ•ÍÑ•‘}™¥¹…±}Pôôõ¹Õ±°ü‹²zC®>dˆéÉ½Ü¹É•ÅÕ•ÍÑ•‘}™¥¹…±}P¤é¹Õ±±t±l‹².“²‚pƒ²Ös²ŠPˆ±Ù…°¡Àü¹™¥¹…±}P¥t±l‹ªÒ²â„ALˆ±Ù…°¡Àü¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸±Àý¹Õµ‰•È¡À¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸°Ä¤é¹Õ±°¥t±l‰M4ˆ±Ù…°¡Àü¹Í¥µ}Í•´±Àý¹Õµ‰•È¡À¹Í¥µ}Í•´°È¤é¹Õ±°¥t°¸¸¹ÍÑ…Ñ=É‘•È¹µ…À ¡m­•ä±±…‰•±t¤ôùm±…‰•°±Ù…°¡Àü¹…‰Í½±ÕÑ•}É…Ñ¥¹}Qm­•åt¥t¤±l‹²‚²z”ƒªÒ²â„ƒ®ÂÃ²‚Tˆ±…±±½…Ñ•‘t°¸¸¹‘•Í¥¹M±½Ñ=É‘•È¹µ…À ¡m­•ä±±…‰•±t¤ôùm±…‰•°¬ˆ€£²jS²Ê´¤ˆ±¡½¥”¡­•ä¥t¥tì)ô)™Õ¹Ñ¥½¸‘•Í¥¹I•¹‘•É½µÁ…É” ¥ì(€½¹ÍÐÁ…¹•°ô ‰‘•Í¥¸µ¡¥ÍÑ½Éäµ½µÁ…É”ˆ¤±Á…¥Èô ‰‘•Í¥¸µ½µÁ…É”µÁ…¥Èˆ¤í¥˜ …Á…¹•±ñð…Á…¥È¥É•ÑÕÉ¸ì(€½¹ÍÐÍ•±•Ñ•õ‘•Í¥¹U¤¹Í•±•Ñ•¹µ…À¡¥ôù‘•Í¥¹U¤¹¡¥ÍÑ½Éä¹™¥¹¡àôùà¹Í•ÍÍ¥½¹}¥ôôõ¥¤¤¹™¥±Ñ•È¡	½½±•…¸¤íÁ…¹•°¹¡¥‘‘•¸ô…Í•±•Ñ•¹±•¹Ñ íÁ…¥È¹É•Á±…•¡¥±‘É•¸ ¤í¥˜ …Í•±•Ñ•¹±•¹Ñ ¥É•ÑÕÉ¸ì(€½¹ÍÐ„õÍ•±•Ñ•‘lÁt±ˆõÍ•±•Ñ•‘lÅtí™½È¡½¹ÍÐÉ½Ü½˜m„±‰t¥ì(€€€½¹ÍÐ•±°õ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰¡¥ÍÑ½Éäµ½µÁ…É”µ¡•É¼ˆ¤í¥˜¡É½Ü¥í•±°¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰ÍÑÉ½¹œˆ°ˆˆ±‘•Í¥¹I•½É‘Q¥Ñ±”¡É½Ü¤¤±‘•Í¥¹9½‘” ‰Íµ…±°ˆ°ˆˆ±‘•Í¥¹I•½É‘M½Á”¡É½Ü¤¤±‘•Í¥¹!¥ÍÑ½ÉåÁÌ¡É½Ü¤±‘•Í¥¹!¥ÍÑ½Éå%½¹Ì¡É½Ü¤±‘•Í¥¹!¥ÍÑ½ÉåMÑ…ÑÌ¡É½Ü¤¤í½¹ÍÐÀõ‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¤í¥˜¡À¥•±°¹…ÁÁ•¹¡‘•Í¥¹I…Ñ¥¹	…¹¡À¹…‰Í½±ÕÑ•}É…Ñ¥¹}P±À¹™¥¹…±}P¤¤í½¹ÍÐÉ•µ½Ù”õ‘•Í¥¹9½‘” ‰‰ÕÑÑ½¸ˆ°‰‰Ñ¸Í•½¹‘…Éäˆ°‹²ƒ¶tƒ¶VÓ²‚pˆ¤íÉ•µ½Ù”¹ÑåÁ”ô‰‰ÕÑÑ½¸ˆíÉ•µ½Ù”¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùí‘•Í¥¹U¤¹Í•±•Ñ•õ‘•Í¥¹U¤¹Í•±•Ñ•¹™¥±Ñ•È¡àôùà„ôõÉ½Ü¹Í•ÍÍ¥½¹}¥¤í‘•Í¥¹UÁ‘…Ñ•!¥ÍÑ½ÉåM•±•Ñ¥½¸ ¤ì¡‘•Í¥¹U¤¹Í•±•Ñ•¹±•¹Ñ ü‰‘•Í¥¸µ½µÁ…É”µ±•…Èˆè‰‘•Í¥¸µ¡¥ÍÑ½ÉäµÍ•…É ˆ¤¹™½ÕÌ ¤íô¤í•±°¹…ÁÁ•¹¡É•µ½Ù”¤íõ•±Í”•±°¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Àˆ°‰¡¥¹Ðˆ°‹®æªÖC¶V€ƒ®F@ƒ®Ê#²žàƒªâÃ®†w²vƒ²ƒ¶w¶Vc²ã²jP¸ˆ¤¤íÁ…¥È¹…ÁÁ•¹¡•±°¤ì(€ô(€½¹ÍÐ…Øõ‘•Í¥¹½µÁ…É•Y…±Õ•Ì¡„¤±‰Øõˆý‘•Í¥¹½µÁ…É•Y…±Õ•Ì¡ˆ¤émtì(€™½È¡±•Ð¤ôÀí¤ñ…Ø¹±•¹Ñ í¤¬¬¥í½¹ÍÐm±…‰•°±átõ…Ùm¥t±äõ‰Ùm¥tü¹lÅtí½¹ÍÐÍ…µ”õ	½½±•…¸¡àü¹­¹½Ý¸˜™äü¹­¹½Ý¸˜˜¡à¹­•äüýà¹Ù…±Õ”¤ôôô¡ä¹­•äüýä¹Ù…±Õ”¤¤í¥˜  ‰‘•Í¥¸µ½µÁ…É”µ‘¥™˜ˆ¤¹¡•­•˜™Í…µ”¥½¹Ñ¥¹Õ”ì(€€€™½È¡½¹ÍÐØ½˜mà±åt¥í½¹ÍÐ•±°õ‘•Í¥¹9½‘” ‰‘¥Øˆ°‰¡¥ÍÑ½Éäµ½µÁ…É”µ™¥•±ˆ¤í•±°¹‘…Ñ…Í•Ð¹½µÁ…É”ô…Øü¹­¹½Ý¹ñð…àü¹­¹½Ý¹ñð…äü¹­¹½Ý¸ü‰Õ¹­¹½Ý¸ˆéÍ…µ”ü‰Í…µ”ˆè‰‘¥™™•É•¹Ðˆí•±°¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Íµ…±°ˆ°ˆˆ±±…‰•°¤±‘•Í¥¹9½‘” ‰ÍÑÉ½¹œˆ°ˆˆ±Øü¹Ù…±Õ•ñð‹®¾ã²‚sªÎÔˆ¤¤íÁ…¥È¹…ÁÁ•¹¡•±°¤íõô)ô)™Õ¹Ñ¥½¸‘•Í¥¹!¥ÍÑ½Éå5…Ñ¡•Ì¡É½Ü±™¥±Ñ•È¥ì(€¥˜¡™¥±Ñ•Èôôô‰½‰Í•ÉÙ•ˆ¥É•ÑÕÉ¸	½½±•…¸¡‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¤¤ì(€¥˜¡™¥±Ñ•Èôôô‰Õ¹½‰Í•ÉÙ•ˆ¥É•ÑÕÉ¸€…‘•Í¥¹=‰Í•ÉÙ•¡É½Ü¤ì(€¥˜¡™¥±Ñ•Èôôô‰Á…ÕÍ•ˆ¥É•ÑÕÉ¸	½½±•…¸¡É½Ü¹É•½É‘•‘}ÍÑ…ÑÕÌü¹ÍÑ…ÉÑÍ]¥Ñ  ‰AUM|ˆ¤¤ì(€É•ÑÕÉ¸ÑÉÕ”ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹I•¹‘•É!¥ÍÑ½Éä ¥ì(€¥˜ …‘•Í¥¹U¤¹É•…‘ä¥É•ÑÕÉ¸ì(€½¹ÍÐ±¥ÍÐô ‰‘•Í¥¸µ¡¥ÍÑ½Éäµ±¥ÍÐˆ¤±ÅÕ•Éäô ‰‘•Í¥¸µ¡¥ÍÑ½ÉäµÍ•…É ˆ¤¹Ù…±Õ”¹ÑÉ¥´ ¤¹¹½Éµ…±¥é” ‰9-ˆ¤¹Ñ½1½…±•1½Ý•É…Í” ‰­¼µ-Hˆ¤ì(€½¹ÍÐÍ•…É¡•õ‘•Í¥¹U¤¹¡¥ÍÑ½Éä¹™¥±Ñ•È¡Èôø…ÅÕ•Éåññm‘•Í¥¹I•½É‘Q¥Ñ±”¡È¤±È¹Í•ÍÍ¥½¹}¥±MÑÉ¥¹œ¡È¹Ñ…É•Ñ}¥±•Ù•°¤±È¹Í¥µ}É•Ù¥Í¥½¹ñðˆ‰t¹©½¥¸ ˆ€ˆ¤¹¹½Éµ…±¥é” ‰9-ˆ¤¹Ñ½1½…±•1½Ý•É…Í” ‰­¼µ-Hˆ¤¹¥¹±Õ‘•Ì¡ÅÕ•Éä¤¤ì(€™½È¡½¹ÍÐˆ½˜€ ‰‘•Í¥¸µ¡¥ÍÑ½Éäµ™¥±Ñ•ÉÌˆ¤¹ÅÕ•ÉåM•±•Ñ½É±° ‰m‘…Ñ„µ¡¥ÍÑ½Éäµ™¥±Ñ•Étˆ¤¥í½¹ÍÐ˜õˆ¹‘…Ñ…Í•Ð¹¡¥ÍÑ½Éå¥±Ñ•Èíˆ¹Í•ÑÑÑÉ¥‰ÕÑ” ‰…É¥„µÁÉ•ÍÍ•ˆ±MÑÉ¥¹œ¡˜ôôõ‘•Í¥¹U¤¹¡¥ÍÑ½Éå¥±Ñ•È¤¤íˆ¹Ñ•áÑ½¹Ñ•¹Ðô¡í…±°è‹²‚²ÊÐˆ±½‰Í•ÉÙ•è‹ªÊÃªÎðƒªâÃ®†tˆ±Õ¹½‰Í•ÉÙ•è‹ªÒ²â„ƒ²^²v0ˆ±Á…ÕÍ•è‹²’G®. ƒªâÃ®†t‰ô¥m™t¬ˆ€ˆ­Í•…É¡•¹™¥±Ñ•È¡Èôù‘•Í¥¹!¥ÍÑ½Éå5…Ñ¡•Ì¡È±˜¤¤¹±•¹Ñ íô(€½¹ÍÐÉ½ÝÌõÍ•…É¡•¹™¥±Ñ•È¡Èôù‘•Í¥¹!¥ÍÑ½Éå5…Ñ¡•Ì¡È±‘•Í¥¹U¤¹¡¥ÍÑ½Éå¥±Ñ•È¤¤ì(€¥˜  ‰‘•Í¥¸µ¡¥ÍÑ½ÉäµÍ½ÉÐˆ¤¹Ù…±Õ”ôôô‰‘ÁÌˆ¥É½ÝÌ¹Í½ÉÐ ¡„±ˆ¤ôø¡‘•Í¥¹=‰Í•ÉÙ•¡ˆ¤ü¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸üü´Ä¤´¡‘•Í¥¹=‰Í•ÉÙ•¡„¤ü¹½‰Í•ÉÙ•‘}‘ÁÍ}µ•…¸üü´Ä¤¤ì(€½¹ÍÐ¥¹±¥¹”ô ‰±…ˆÈÄÈµ¡¥ÍÑ½Éäµ‘•Ñ…¥°ˆ¤í¥˜¡¥¹±¥¹”¥í¥¹±¥¹”¹¡¥‘‘•¸õÑÉÕ”ì ‰±…ˆÈÄÈµ¡¥ÍÑ½Éäµ‘•Ñ…¥°µÁ…É­¥¹œˆ¤¹…ÁÁ•¹¡¥¹±¥¹”¤íô(€±¥ÍÐ¹É•Á±…•¡¥±‘É•¸ ¸¸¹É½ÝÌ¹µ…À¡‘•Í¥¹I•½É‘…É¤¤í¥˜ …É½ÝÌ¹±•¹Ñ ¥±¥ÍÐ¹…ÁÁ•¹¡‘•Í¥¹9½‘” ‰Àˆ°‰¡¥¹Ð¡¥ÍÑ½Éäµ•µÁÑäˆ±ÅÕ•Éåññ‘•Í¥¹U¤¹¡¥ÍÑ½Éå¥±Ñ•È„ôô‰…±°ˆü‹¶VÓ®.äƒ²†ÃªÆÓ²v`ƒªâÃ®†w²vÐƒ²^²*×®.#®.¸ˆè‹²‚²z—®BpƒªÎ²
ÀƒªâÃ®†w²vÐƒ²^²*×®.#®.¸ˆ¤¤ì(€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ¡¥ÍÑ½Éäµµ•ÍÍ…”ˆ±É½ÝÌ¹±•¹Ñ ¬ˆ€¼€ˆ­‘•Í¥¹U¤¹¡¥ÍÑ½Éä¹±•¹Ñ ¬‹ªÂpƒ
Üƒ¶b²z°ƒ²‚²z”ƒ¶fcªÊôƒ
Üƒ²Ös®2 €ÐãªÂpƒ
Üƒ²V²vÓ²öc²^@ƒ®ž#²jÃ²*“®–ðƒ²b³®‚ƒ²ƒ¶tƒ®Â<ƒ®ÂÃ²‚Tƒ¶fW²vàˆ¤ì(€‘•Í¥¹UÁ‘…Ñ•!¥ÍÑ½ÉåM•±•Ñ¥½¸ ¤í‘•Í¥¹UÁ‘…Ñ•!¥ÍÑ½Éå•Ñ…¥° ¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹I••¥Ù•!¥ÍÑ½Éä¡É½ÝÌ±ÍÕµµ…Éä¥ì(€¥˜ …‘•Í¥¹U¤¹É•…‘ä¥É•ÑÕÉ¸í‘•Í¥¹U¤¹¥¹‘•áI•…‘äõÑÉÕ”í‘•Í¥¹U¤¹¡¥ÍÑ½ÉäõÉ½ÝÌ¹™¥±Ñ•È¡àôùÑåÁ•½˜à¹Í•ÍÍ¥½¹}¥ôôô‰ÍÑÉ¥¹œˆ˜˜½ym„µ˜À´åuìÈÁô¼¹Ñ•ÍÐ¡à¹Í•ÍÍ¥½¹}¥¤¤¹Í±¥” À°Ðà¤í‘•Í¥¹U¤¹Í•±•Ñ•õ‘•Í¥¹U¤¹Í•±•Ñ•¹™¥±Ñ•È¡¥ôù‘•Í¥¹U¤¹¡¥ÍÑ½Éä¹Í½µ”¡àôùà¹Í•ÍÍ¥½¹}¥ôôõ¥¤¤í¥˜ …‘•Í¥¹U¤¹¡¥ÍÑ½Éä¹Í½µ”¡àôùà¹Í•ÍÍ¥½¹}¥ôôõ‘•Í¥¹U¤¹‘•Ñ…¥±%¤¥‘•Í¥¹U¤¹‘•Ñ…¥±%õ¹Õ±°í‘•Í¥¹U¤¹¡å‘É…Ñ•õÍÕµµ…ÉäôôõÑÉÕ”í‘•Í¥¹I•¹‘•É!¥ÍÑ½Éä ¤í¥˜¡ÕÉÉ•¹ÑY¥•Üôôô‰¡¥ÍÑ½Éäˆ¥ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤ì)ô(¼¼!¥ÍÑ½Éä¥Ì„É•…µ½¹±äÁÉ½©•Ñ¥½¸°¹½Ð…¸•á•ÕÑ¥½¸½•‘¥Ñ¥¹œÑÉ…¹Í…Ñ¥½¸¸(¼¼	½Ñ …ÕÑ½µ…Ñ¥Œ¡å‘É…Ñ¥½¸…¹•áÁ±¥¥ÐÉ•™É•Í Í¡…É”Ñ¡¥Ì±½…°¥¸µ™±¥¡Ð(¼¼É•ÅÕ•ÍÐ¸9•Ù•È¥¹Ù…±¥‘…Ñ”Ý½É­•ÈÁ½±±¥¹œ½È¡¥ÍÑ½ÉäµÉ•ÍÕ±ÐÉ•…‘Ì™½È¥Ð¸)™Õ¹Ñ¥½¸É•™É•Í¡!¥ÍÑ½Éå1¥ÍÐ ¥ì(€¥˜¡‘•Í¥¹U¤¹Á•¹‘¥¹œ¥É•ÑÕÉ¸‘•Í¥¹U¤¹Á•¹‘¥¹œì(€¥˜ …ÍÑ…Ñ”¹Ñ½­•¸¥É•ÑÕÉ¸ì(€½¹ÍÐ‰ÕÑÑ½¸ô ‰É••¹ÐµÉ•™É•Í µ‰Ñ¸ˆ¤±¹½Ñ”ô ‰É••¹ÐµÍ•ÍÍ¥½¸µ¹½Ñ”ˆ¤ì(€‰ÕÑÑ½¸¹‘¥Í…‰±•õÑÉÕ”ì(€½¹ÍÐµ•ÍÍ…”ô‹²‚²z—®BpƒªÎ²
ÀƒªâÃ®†tƒ¶fW²vàƒ²’GŠ˜ˆì(€¹½Ñ”¹Ñ•áÑ½¹Ñ•¹Ðõµ•ÍÍ…”ì(€¥˜¡‘•Í¥¹U¤¹É•…‘ä¥‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ¡¥ÍÑ½Éäµµ•ÍÍ…”ˆ±µ•ÍÍ…”¤ì(€‘•Í¥¹U¤¹Á•¹‘¥¹œõ±½…‘I••¹ÑM•ÍÍ¥½¹Ì¡ÑÉÕ”¤¹…Ñ   ¤ôùì(€€€½¹ÍÐ™…¥±ÕÉ”ô‹²‚²z”ƒ²jS²Vôƒ²†Ã¶j0ƒ².“¶2 ƒ
ÜƒªâÃ²†ÐƒªâÃ®†tƒ²rƒ²ž ƒ
Üƒ²#®†sªÎƒ²æ£²ró®†pƒ®.“².pƒ¶fW²vã¶Vc²ã²jP¸ˆì(€€€¹½Ñ”¹Ñ•áÑ½¹Ñ•¹Ðõ™…¥±ÕÉ”ì(€€€¥˜¡‘•Í¥¹U¤¹É•…‘ä¥‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ¡¥ÍÑ½Éäµµ•ÍÍ…”ˆ±™…¥±ÕÉ”¤ì(€ô¤¹™¥¹…±±ä  ¤ôùì(€€€‘•Í¥¹U¤¹Á•¹‘¥¹œõ¹Õ±°í‰ÕÑÑ½¸¹‘¥Í…‰±•õ™…±Í”í¥˜¡ÕÉÉ•¹ÑY¥•Üôôô‰¡¥ÍÑ½Éäˆ¥ÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤ì(€ô¤ì(€É•ÑÕÉ¸‘•Í¥¹U¤¹Á•¹‘¥¹œì)ô)™Õ¹Ñ¥½¸‘•Í¥¹!¥ÍÑ½Éå¹Ñ•È ¥ì(€¥˜ …‘•Í¥¹U¤¹É•…‘åñð…ÍÑ…Ñ”¹Ñ½­•¹ñð…‘•Í¥¹U¤¹¥¹‘•áI•…‘åññ‘•Í¥¹U¤¹¡å‘É…Ñ•¥É•ÑÕÉ¸ì(€É•ÑÕÉ¸É•™É•Í¡!¥ÍÑ½Éå1¥ÍÐ ¤ì)ô)½¹ÍÐ‘•Í¥¹	…­É½Õ¹‘-•äô‰ÍÍ™¥¹‘½ÕÑ}‘•Í¥¹}‰…­É½Õ¹‘}ØÄˆì)±•Ð‘•Í¥¹	…­É½Õ¹‘Á½ ôÀì)½¹ÍÐ‘•Í¥¹	…­É½Õ¹‘A…ÑÑ•É¸ô½y‘…Ñ„é¥µ…•p½©Á•œí‰…Í”ØÐ±mµi„µèÀ´ä¬¼õt¬¼ì)™Õ¹Ñ¥½¸‘•Í¥¹M¡½Ý	…­É½Õ¹¡‘…Ñ„¥ì(€¥˜¡ÑåÁ•½˜‘…Ñ„ôôô‰ÍÑÉ¥¹œˆ˜™‘…Ñ„¹±•¹Ñ ðôÄÐÀÀÀÀÀ˜™‘•Í¥¹	…­É½Õ¹‘A…ÑÑ•É¸¹Ñ•ÍÐ¡‘…Ñ„¤¥ì(€€€‘½Õµ•¹Ð¹‰½‘ä¹ÍÑå±”¹Í•ÑAÉ½Á•ÉÑä ˆ´µ‘•Í¥¸µ‰…­É½Õ¹µ¥µ…”ˆ±ÕÉ° ˆ‘í‘…Ñ…ôˆ¥€¤ì(€€€‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ‰…­É½Õ¹µÍÑ…ÑÕÌˆ°‹²
³²j§²z@ƒ®ÂÃªÊôƒ²
³²j¤ˆ¤íÉ•ÑÕÉ¸ÑÉÕ”ì(€ô(€‘½Õµ•¹Ð¹‰½‘ä¹ÍÑå±”¹É•µ½Ù•AÉ½Á•ÉÑä ˆ´µ‘•Í¥¸µ‰…­É½Õ¹µ¥µ…”ˆ¤í‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ‰…­É½Õ¹µÍÑ…ÑÕÌˆ°‹ªâÃ®Îàƒ®ÂÃªÊôƒ²
³²j¤ˆ¤íÉ•ÑÕÉ¸™…±Í”ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹%¹¥Ñ	…­É½Õ¹ ¥ì(€½¹ÍÐ™¥±”ô ‰‘•Í¥¸µ‰…­É½Õ¹µ™¥±”ˆ¤±É•Í•Ðô ‰‘•Í¥¸µ‰…­É½Õ¹µÉ•Í•Ðˆ¤ì(€ÑÉåí‘•Í¥¹M¡½Ý	…­É½Õ¹¡±½…±MÑ½É…”¹•Ñ%Ñ•´¡‘•Í¥¹	…­É½Õ¹‘-•ä¤¤íõ…Ñ¡í‘•Í¥¹M¡½Ý	…­É½Õ¹¡¹Õ±°¤íô(€É•Í•Ð¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùí‘•Í¥¹	…­É½Õ¹‘Á½ ¬¬í™¥±”¹Ù…±Õ”ôˆˆí‘•Í¥¹M¡½Ý	…­É½Õ¹¡¹Õ±°¤íÑÉåí±½…±MÑ½É…”¹É•µ½Ù•%Ñ•´¡‘•Í¥¹	…­É½Õ¹‘-•ä¤íõ…Ñ¡íõô¤ì(€™¥±”¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±…Íå¹Œ ¤ôùì(€€€½¹ÍÐ¡½Í•¸õ™¥±”¹™¥±•Ìü¹lÁt±•Á½ ô¬­‘•Í¥¹	…­É½Õ¹‘Á½ í™¥±”¹Ù…±Õ”ôˆˆí¥˜ …¡½Í•¸¥É•ÑÕÉ¸ì(€€€¥˜ …l‰¥µ…”½Á¹œˆ°‰¥µ…”½©Á•œˆ°‰¥µ…”½Ý•‰À‰t¹¥¹±Õ‘•Ì¡¡½Í•¸¹ÑåÁ”¥ññ¡½Í•¸¹Í¥é”øÄÈ¨ÄÀÈÐ¨ÄÀÈÐ¥í‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ‰…­É½Õ¹µÍÑ…ÑÕÌˆ°‰)A
ÝA9
Ý]•‰@°€ÄÉ5ƒ²vÓ¶Vc®ž0ƒ²ƒ¶tƒªÂ®*”ˆ¤íÉ•ÑÕÉ¸íô(€€€±•Ð‰¥Ñµ…Àì(€€€ÑÉåì(€€€€€‰¥Ñµ…Àõ…Ý…¥ÐÉ•…Ñ•%µ…•	¥Ñµ…À¡¡½Í•¸¤ì(€€€€€¥˜¡•Á½ „ôõ‘•Í¥¹	…­É½Õ¹‘Á½ ¥É•ÑÕÉ¸ì(€€€€€½¹ÍÐÉ…Ñ¥¼õ5…Ñ ¹µ¥¸ Ä°ÄäÈÀ½5…Ñ ¹µ…à¡‰¥Ñµ…À¹Ý¥‘Ñ ±‰¥Ñµ…À¹¡•¥¡Ð¤¤±…¹Ù…Ìõ‘½Õµ•¹Ð¹É•…Ñ•±•µ•¹Ð ‰…¹Ù…Ìˆ¤ì(€€€€€…¹Ù…Ì¹Ý¥‘Ñ õ5…Ñ ¹µ…à Ä±5…Ñ ¹É½Õ¹¡‰¥Ñµ…À¹Ý¥‘Ñ ©É…Ñ¥¼¤¤í…¹Ù…Ì¹¡•¥¡Ðõ5…Ñ ¹µ…à Ä±5…Ñ ¹É½Õ¹¡‰¥Ñµ…À¹¡•¥¡Ð©É…Ñ¥¼¤¤ì(€€€€€½¹ÍÐÑàõ…¹Ù…Ì¹•Ñ½¹Ñ•áÐ ˆÉˆ±í…±Á¡„é™…±Í•ô¤íÑà¹™¥±±MÑå±”ôˆŒÄÔÄäÈÈˆíÑà¹™¥±±I•Ð À°À±…¹Ù…Ì¹Ý¥‘Ñ ±…¹Ù…Ì¹¡•¥¡Ð¤íÑà¹‘É…Ý%µ…”¡‰¥Ñµ…À°À°À±…¹Ù…Ì¹Ý¥‘Ñ ±…¹Ù…Ì¹¡•¥¡Ð¤ì(€€€€€±•Ð‘…Ñ„õ…¹Ù…Ì¹Ñ½…Ñ…UI0 ‰¥µ…”½©Á•œˆ°¸àÐ¤í¥˜¡‘…Ñ„¹±•¹Ñ øÄÐÀÀÀÀÀ¥‘…Ñ„õ…¹Ù…Ì¹Ñ½…Ñ…UI0 ‰¥µ…”½©Á•œˆ°¸ØÀ¤ì(€€€€€¥˜¡‘…Ñ„¹±•¹Ñ øÄÐÀÀÀÀÁñð…‘•Í¥¹	…­É½Õ¹‘A…ÑÑ•É¸¹Ñ•ÍÐ¡‘…Ñ„¤¥Ñ¡É½ÜÉÉ½È ‰¥µ…”Í¥é”ˆ¤ì(€€€€€‘•Í¥¹M¡½Ý	…­É½Õ¹¡‘…Ñ„¤í‘•Í¥¹U¤¹Í•ÑÑ¥¹Ì¹Í•¹”ô‰ˆˆí‘•Í¥¹ÁÁ±åAÉ•™Ì¡ÑÉÕ”¤ì(€€€€€ÑÉåí±½…±MÑ½É…”¹Í•Ñ%Ñ•´¡‘•Í¥¹	…­É½Õ¹‘-•ä±‘…Ñ„¤íõ…Ñ¡í‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ‰…­É½Õ¹µÍÑ…ÑÕÌˆ°‹²
³²j§²z@ƒ®ÂÃªÊôƒ²
³²j¤ƒ
Üƒ²vÓ®Ê ƒ²Â÷²^C®ž0ƒ²‚²j¤ˆ¤íô(€€€õ…Ñ¡í¥˜¡•Á½ ôôõ‘•Í¥¹	…­É½Õ¹‘Á½ ¥‘•Í¥¹Q•áÐ ‰‘•Í¥¸µ‰…­É½Õ¹µÍÑ…ÑÕÌˆ°‹²vÓ®¾ã²ž®–ðƒ²v÷²ž ƒ®ªï¶Z#²*×®.#®.¸ƒªâÃ²†Ðƒ®ÂÃªÊôƒ²rƒ²ž ˆ¤íõ™¥¹…±±åí‰¥Ñµ…Àü¹±½Í” ¤íô(€ô¤ì)ô(¼¼1…ˆØÀèÁÉ•Í•¹Ñ…Ñ¥½¸½˜Ñ¡”•á¥ÍÑ¥¹œÉ••¥ÁÐ½¹±ä¸9•Ù•È¥¹™•ÈId½È¡…¹”É•ÅÕ•ÍÐÍÑ…Ñ”¸)™Õ¹Ñ¥½¸‘•Í¥¹%¹¥Ñ¹Ù¥É½¹µ•¹ÑI••¥ÁÐ ¥ì(€½¹ÍÐ™…ÑÌô ‰Í•…Í½¸µ•¹Ù¥É½¹µ•¹ÐµÍÑ…ÑÕÌµ™…ÑÌˆ¤±ÍÕµµ…Éäô ‰Í•…Í½¸µ‰Õ¥±µÍÕµµ…Éäˆ¤±ÍÑ…”ô ‰Í•…Í½¸µ‰Õ¥±µÍÑ…”ˆ¤±‘•Ñ…¥±Ìô ‰±…ˆØÀµÉ••¥ÁÐµ‘•Ñ…¥±Ìˆ¤±‰½‘äô ‰±…ˆØÀµÉ••¥ÁÐµ‰½‘äˆ¤±¹½Ñ”ô ‰±…ˆØÀµÉ••¥ÁÐµ¹½Ñ”ˆ¤±ÉÕ¹¹¥¹œô ‰Í•…Í½¸µ‰Õ¥±µÉÕ¹¹¥¹œˆ¤±É•µ•‘äô ‰Í•…Í½¸µ‰Õ¥±µÉ•µ•‘äˆ¤ì(€¥˜ …™…ÑÍñð…ÍÕµµ…Éåñð…ÍÑ…•ñð…‘•Ñ…¥±Íñð…‰½‘åñð…¹½Ñ•ñð…ÉÕ¹¹¥¹ñð…É•µ•‘ä¥É•ÑÕÉ¸ì(€½¹ÍÐÉ••¥ÁÐõ¹½Ñ”¹Á…É•¹Ñ9½‘”ì(€½¹ÍÐÉ•…‘åMÕµµ…Éäô‹².s²š0½(½½<ƒªÊ²štƒ¶fcªÊôƒ²“²æ`ƒ²f®Ž0ƒ
Üƒ² ƒ²Ös²‚¶fPƒ².“¶Z$ƒ¶R®†s¶V²v ƒ¶VÓ®.äƒ²3²òLƒªÖ³²ÇªÎðƒ²vó²æc¶VÓ²Vðƒ¶V§®.#®.¸ˆì(€½¹ÍÐÉ•…‘åMÑ…”ô‹².s²š0½(½½<ƒªÊ²štƒ¶fcªÊôƒ²“²æ`ƒ²f®Ž0ƒ
Üƒ² ƒ²ã²c²v`ƒ²3²òO
ß²b²V÷
ßªâÃ®šƒªÖ³²Ç²v ƒ®Î®>®†pƒ¶fW²vã¶V§®.#®.¸ˆì(€½¹ÍÐÉ•ÕÍ•‘MÑ…”ô½{ªâÃ²†ÐƒªÊ²štƒ².s²š0ƒ¶fcªÊôƒ²z³²
³²j¤ƒ²f®Ž0ƒ
Üƒ²‚²z—®Bpƒ²nC®Îàƒ®æ3®Npq¬ üép¹q¬¥ìÍô üèƒ
Üƒ²b²Vô%Ñ•µ%q¬p£²nC®ÎàM¥µ9…Ñ¥Ù”ƒ¶fW²váp¤¤üƒ
Üõq¬(õq¬õq¬ üèƒ
Üƒ¶fW²vã®BpƒªâÃ®š€ üéµ…¥¹}¡…¹‘ñ½™™}¡…¹¤€q¬ üè°€ üéµ…¥¹}¡…¹‘ñ½™™}¡…¹¤€q¬¤ü¤üp¼õq¬Põq¬ƒ
Üƒ².ƒªÞpƒ²"c²žEp½9…Ñ¥Ù”€Ã¶j0ƒ
Üƒ²Ös².€ƒ²s®Êƒ².s²š0ƒ²z³²vã²štƒ²^²v0ƒ
ÜM¥µALƒ²êC².s®*Pƒ²
³²j§¶Vpƒ².“¶Z$ƒ®ÂS²vÓ®#®š³®Îƒ®Ú®š°¼ì(€™Õ¹Ñ¥½¸Íå¹Œ ¥ì(€€€½¹ÍÐÉ•ÕÍ•õÉ•ÕÍ•‘MÑ…”¹Ñ•ÍÐ¡ÍÑ…”¹Ñ•áÑ½¹Ñ•¹Ð¤ì(€€€€¼¼á…ÐÉ•½¹¥é•ÍÕ•ÍÍ™Õ°Ñ•áÐ½¹±äì…±°½Ñ¡•Èµ•ÍÍ…•ÌÉ•µ…¥¸¥¸Ñ¡”¹½Éµ…°™±½Ü¸(€€€½¹ÍÐ½µÁ…Ðô…™…ÑÌ¹¡¥‘‘•¸˜™™…ÑÌ¹‘…Ñ…Í•Ð¹ÍÑ…Ñ”ôôô‰½¬ˆ˜™ÉÕ¹¹¥¹œ¹¡¥‘‘•¸˜™É•µ•‘ä¹¡¥‘‘•¸˜™ÍÕµµ…Éä¹Ñ•áÑ½¹Ñ•¹ÐôôõÉ•…‘åMÕµµ…Éä˜˜¡É•ÕÍ•‘ññÍÑ…”¹Ñ•áÑ½¹Ñ•¹ÐôôõÉ•…‘åMÑ…”¤ì(€€€¥˜¡½µÁ…Ð¥ì(€€€€€¥˜¡ÍÕµµ…Éä¹Á…É•¹Ñ9½‘”„ôõ‰½‘ä¥í‰½‘ä¹…ÁÁ•¹¡ÍÕµµ…Éä±ÍÑ…”¤í‘•Ñ…¥±Ì¹½Á•¸õ™…±Í”íô(€€€€€‘•Ñ…¥±Ì¹¡¥‘‘•¸õ™…±Í”ì(€€€€€½¹ÍÐµ•ÍÍ…”õÉ•ÕÍ•ü‹²‚²z”ƒ²nC®ÎàƒªâÃ²’ ƒ
Üƒ²Ös².€ƒ²s®Êƒ².s²š0ƒ²z³²vã²štƒ²^²v0ˆèˆˆì(€€€€€¥˜¡¹½Ñ”¹Ñ•áÑ½¹Ñ•¹Ð„ôõµ•ÍÍ…”¥¹½Ñ”¹Ñ•áÑ½¹Ñ•¹Ðõµ•ÍÍ…”ì(€€€€€¹½Ñ”¹¡¥‘‘•¸ô…µ•ÍÍ…”ì(€€€õ•±Í•ì(€€€€€¥˜¡ÍÕµµ…Éä¹Á…É•¹Ñ9½‘”„ôõÉ••¥ÁÐ¥íÉ••¥ÁÐ¹¥¹Í•ÉÑ	•™½É”¡ÍÕµµ…Éä±¹½Ñ”¤íÉ••¥ÁÐ¹¥¹Í•ÉÑ	•™½É”¡ÍÑ…”±¹½Ñ”¤íô(€€€€€‘•Ñ…¥±Ì¹¡¥‘‘•¸õÑÉÕ”í‘•Ñ…¥±Ì¹½Á•¸õ™…±Í”í¹½Ñ”¹¡¥‘‘•¸õÑÉÕ”ì(€€€ô(€ô(€€¼¼½…±•Í”‰É½ÝÍ•È=4µÕÑ…Ñ¥½¹Ìì¹¼Á½±±¥¹œ°¹¼A$É•…‘Ì°¹¼•áÑÉ„ÍÑ…Ñ”½Ý¹•È¸(€¥˜¡ÑåÁ•½˜5ÕÑ…Ñ¥½¹=‰Í•ÉÙ•È„ôô‰Õ¹‘•™¥¹•ˆ¥ì(€€€½¹ÍÐ½‰Í•ÉÙ•Èõ¹•Ü5ÕÑ…Ñ¥½¹=‰Í•ÉÙ•È¡Íå¹Œ¤ì(€€€™½È¡½¹ÍÐ•°½˜m™…ÑÌ±ÍÕµµ…Éä±ÍÑ…•t¥½‰Í•ÉÙ•È¹½‰Í•ÉÙ”¡•°±í…ÑÑÉ¥‰ÕÑ•ÌéÑÉÕ”±…ÑÑÉ¥‰ÕÑ•¥±Ñ•Èél‰¡¥‘‘•¸ˆ°‰‘…Ñ„µÍÑ…Ñ”‰t±¡¥±‘1¥ÍÐéÑÉÕ”±¡…É…Ñ•É…Ñ„éÑÉÕ”±ÍÕ‰ÑÉ•”éÑÉÕ•ô¤ì(€€€™½È¡½¹ÍÐ•°½˜mÉÕ¹¹¥¹œ±É•µ•‘åt¥½‰Í•ÉÙ•È¹½‰Í•ÉÙ”¡•°±í…ÑÑÉ¥‰ÕÑ•ÌéÑÉÕ”±…ÑÑÉ¥‰ÕÑ•¥±Ñ•Èél‰¡¥‘‘•¸‰uô¤ì(€ô(€Íå¹Œ ¤ì)ô)™Õ¹Ñ¥½¸‘•Í¥¹%¹¥Ñ¥…±¥é” ¥ì(€¥˜ …‘½Õµ•¹Ð¹‰½‘äü¹‘…Ñ…Í•Ññð…‘½Õµ•¹Ð¹‘½Õµ•¹Ñ±•µ•¹Ðü¹ÍÑå±•ñð„ ‰‘•Í¥¸µÑ¡•µ”ˆ¤¥É•ÑÕÉ¸í‘•Í¥¹U¤¹É•…‘äõÑÉÕ”ì(€Ý¥¹‘½Ü¹µ…Ñ¡5•‘¥„ü¸ ˆ¡µ…àµÝ¥‘Ñ èäØÁÁà¤ˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•Èü¸ ‰¡…¹”ˆ° ¤ôùì(€€€¥˜¡ÕÉÉ•¹ÑY¥•Üôôô‰Í•ÑÑ¥¹Ìˆ¥‘•Í¥¹A±…•Õ¥‘”  ‰ÕÍ•ÈµÕ¥‘”µ…Ñ¥½¸ˆ¤ü¹‘…Ñ…Í•Ð¹¹•áÐ° ‰¹½Ñ¥”ˆ¤ü¹±…ÍÍ1¥ÍÐ¹½¹Ñ…¥¹Ì ‰•ÉÉ½Èˆ¤° ‰ÕÍ•ÈµÕ¥‘”ˆ¤ü¹‘…Ñ…Í•Ð¹Ñ½¹”¤ì(€€€‘•Í¥¹A±…•9½Ñ¥” ¤ì(€ô¤ì(€ÑÉåí‘•Í¥¹U¤¹Í•ÑÑ¥¹Ìõ‘•Í¥¹AÉ•™Ì¡)M=8¹Á…ÉÍ”¡±½…±MÑ½É…”¹•Ñ%Ñ•´¡‘•Í¥¹AÉ•™Í-•ä¥ñð‰¹Õ±°ˆ¤¤íõ…Ñ¡í‘•Í¥¹U¤¹Í•ÑÑ¥¹Ìõ‘•Í¥¹AÉ•™Ì¡¹Õ±°¤íô(€‘•Í¥¹ÁÁ±åAÉ•™Ì ¤ì(€‘•Í¥¹%¹¥Ñ	…­É½Õ¹ ¤ì(€™½È¡½¹ÍÐˆ½˜‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½É±° ‰m‘…Ñ„µ‘•Í¥¸µÍ•¹•tˆ¤¥ˆ¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùí‘•Í¥¹U¤¹Í•ÑÑ¥¹Ì¹Í•¹”õˆ¹‘…Ñ…Í•Ð¹‘•Í¥¹M•¹”í‘•Í¥¹ÁÁ±åAÉ•™Ì¡ÑÉÕ”¤íô¤ì(€€ ‰‘•Í¥¸µÑ¡•µ”ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùí‘•Í¥¹U¤¹Í•ÑÑ¥¹Ì¹Ñ¡•µ”ô ‰‘•Í¥¸µÑ¡•µ”ˆ¤¹Ù…±Õ”í‘•Í¥¹ÁÁ±åAÉ•™Ì¡ÑÉÕ”¤íô¤ì(€½¹ÍÐ•…É1…å½ÕÑ½¹ÑÉ½°ô ‰‘•Í¥¸µ•…Èµ±…å½ÕÐˆ¤ì(€¥˜¡•…É1…å½ÕÑ½¹ÑÉ½°¥•…É1…å½ÕÑ½¹ÑÉ½°¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùí‘•Í¥¹U¤¹Í•ÑÑ¥¹Ì¹•…É1…å½ÕÐõ•…É1…å½ÕÑ½¹ÑÉ½°¹Ù…±Õ”í‘•Í¥¹ÁÁ±åAÉ•™Ì¡ÑÉÕ”¤íô¤ì(€½¹ÍÐÑ…‰MÑå±•½¹ÑÉ½°ô ‰‘•Í¥¸µÑ…ˆµÍÑå±”ˆ¤ì(€¥˜¡Ñ…‰MÑå±•½¹ÑÉ½°¥Ñ…‰MÑå±•½¹ÑÉ½°¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùí‘•Í¥¹U¤¹Í•ÑÑ¥¹Ì¹Ñ…‰MÑå±”õÑ…‰MÑå±•½¹ÑÉ½°¹Ù…±Õ”í‘•Í¥¹ÁÁ±åAÉ•™Ì¡ÑÉÕ”¤íô¤ì(€™½È¡½¹ÍÐ­•ä½˜l‰„ˆ°‰ˆˆ°‰ÍÕÉ™…”‰t¤ ‰‘•Í¥¸´ˆ­­•ä¬ˆµ¥¹Ñ•¹Í¥Ñäˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôùí‘•Í¥¹U¤¹Í•ÑÑ¥¹Ím­•åtõ9Õµ‰•È  ‰‘•Í¥¸´ˆ­­•ä¬ˆµ¥¹Ñ•¹Í¥Ñäˆ¤¹Ù…±Õ”¤í‘•Í¥¹ÁÁ±åAÉ•™Ì¡ÑÉÕ”¤íô¤ì(€€ ‰‘•Í¥¸µ¡•…‘¥¹œµ¥½¹Ìˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùí‘•Í¥¹U¤¹Í•ÑÑ¥¹Ì¹¥½¹Ìô ‰‘•Í¥¸µ¡•…‘¥¹œµ¥½¹Ìˆ¤¹¡•­•í‘•Í¥¹ÁÁ±åAÉ•™Ì¡ÑÉÕ”¤íô¤ì(€‘•Í¥¹%¹¥ÑMÉ½±±M…™•Ñä ¤ì(€‘•Í¥¹%¹¥Ñ¹Ù¥É½¹µ•¹ÑI••¥ÁÐ ¤ì(€€ ‰±…ˆØÄµ…±•ÉÐµ…¬ˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±‘•Í¥¹­¹½Ý±•‘•9½Ñ¥”¤ì(€€ ‰±…ˆØÈµÉÕ¸µÑ½±”ˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôù‘•Í¥¹UÁ‘…Ñ•IÕ¹½±¡ÑÉÕ”¤¤ì(€€ ‰¹½Ñ¥”ˆ¤ü¹Í•ÑÑÑÉ¥‰ÕÑ” ‰Ñ…‰¥¹‘•àˆ°ˆ´Äˆ¤ì(€‘•Í¥¹A±…•9½Ñ¥” ¤ì(€™½È¡½¹ÍÐˆ½˜‘½Õµ•¹Ð¹ÅÕ•ÉåM•±•Ñ½É±° ‰m‘…Ñ„µÑ…Í¬µÁ…¹•tˆ¤¥ˆ¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôù‘•Í¥¹¡½½Í•Q…Í¬¡ˆ¹‘…Ñ…Í•Ð¹Ñ…Í­A…¹”¤¤ì(€€¼¼!¥‘‘•¸É•ÅÕ¥É•¥¹ÁÕÑÌµÕÍÐ‰•½µ”Ù¥Í¥‰±”‰•™½É”¹…Ñ¥Ù”Ù…±¥‘…Ñ¥½¸™½ÕÌ¸(€±•Ð¥¹Ù…±¥‘M¡½Ý¸õ™…±Í”ì(€€ ‰½ÁÑ¥µ¥é•Èµ™½É´ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹Ù…±¥ˆ±•Ù•¹Ðôùí¥˜¡¥¹Ù…±¥‘M¡½Ý¸¥É•ÑÕÉ¸í¥¹Ù…±¥‘M¡½Ý¸õÑÉÕ”íÅÕ•Õ•5¥É½Ñ…Í¬  ¤ôùí¥¹Ù…±¥‘M¡½Ý¸õ™…±Í”íô¤í½¹ÍÐÁ…¹”õ•Ù•¹Ð¹Ñ…É•Ð¹±½Í•ÍÐ ˆ¹Ñ…Í¬µÁ…¹”ˆ¤í¥˜¡Á…¹”¥‘•Í¥¹M•ÑQ…Í¬¡Á…¹”¹¥¹•¹‘Í]¥Ñ  ‰•¹¡…¹”ˆ¤ü‰•¹¡…¹”ˆè‰¡…É…Ñ•Èˆ¤íô±ÑÉÕ”¤ì(€€ ‰½ÁÑ¥µ¥é•Èµ™½É´ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ° ¤ôùí¥˜ …ÍÑ…Ñ”¹‰ÕÍä¥‘•Í¥¹MÕµµ…Éä ¤íô¤ì(€€ ‰½ÁÑ¥µ¥é•Èµ™½É´ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùÅÕ•Õ•5¥É½Ñ…Í¬  ¤ôùí¥˜ …ÍÑ…Ñ”¹‰ÕÍä¥‘•Í¥¹MÕµµ…Éä ¤íô¤¤ì(€€ ‰‘•Í¥¸µ¡¥ÍÑ½ÉäµÍ•…É ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¥¹ÁÕÐˆ±‘•Í¥¹I•¹‘•É!¥ÍÑ½Éä¤ì ‰‘•Í¥¸µ¡¥ÍÑ½ÉäµÍ½ÉÐˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±‘•Í¥¹I•¹‘•É!¥ÍÑ½Éä¤ì(€€ ‰‘•Í¥¸µ½µÁ…É”µ©ÕµÀˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùí½¹ÍÐÑ¥Ñ±”ô ‰‘•Í¥¸µ½µÁ…É”µÑ¥Ñ±”ˆ¤íÑ¥Ñ±”¹™½ÕÌ¡íÁÉ•Ù•¹ÑMÉ½±°éÑÉÕ•ô¤ì ‰‘•Í¥¸µ¡¥ÍÑ½Éäµ½µÁ…É”ˆ¤¹ÍÉ½±±%¹Ñ½Y¥•Ü¡í‰±½¬è‰ÍÑ…ÉÐ‰ô¤íô¤ì(€€ ‰‘•Í¥¸µ¡¥ÍÑ½Éäµ™¥±Ñ•ÉÌˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ±•Ù•¹Ðôùí½¹ÍÐˆõ•Ù•¹Ð¹Ñ…É•Ð¹±½Í•ÍÐ ‰m‘…Ñ„µ¡¥ÍÑ½Éäµ™¥±Ñ•Étˆ¤í¥˜¡ˆ¥í‘•Í¥¹U¤¹¡¥ÍÑ½Éå¥±Ñ•Èõˆ¹‘…Ñ…Í•Ð¹¡¥ÍÑ½Éå¥±Ñ•Èí‘•Í¥¹I•¹‘•É!¥ÍÑ½Éä ¤íõô¤ì(€€ ‰‘•Í¥¸µ½µÁ…É”µ‘¥™˜ˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ±‘•Í¥¹I•¹‘•É½µÁ…É”¤ì ‰‘•Í¥¸µ½µÁ…É”µ±•…Èˆ¤¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰±¥¬ˆ° ¤ôùí‘•Í¥¹U¤¹Í•±•Ñ•õmtí‘•Í¥¹UÁ‘…Ñ•!¥ÍÑ½ÉåM•±•Ñ¥½¸ ¤ì ‰‘•Í¥¸µ¡¥ÍÑ½ÉäµÍ•…É ˆ¤¹™½ÕÌ ¤íô¤ì(€‘•Í¥¹M•ÑQ…Í¬ ‰¡…É…Ñ•Èˆ¤ì)ô()‘½Õµ•¹Ð¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰=5½¹Ñ•¹Ñ1½…‘•ˆ±¥¹¥Ñ¥…±¥é”¤ì((¼¼1…ˆÈÀà‘¥ÍÁ±…äµ½¹±äèÉ•™±•Ð•áÁ±¥¥Ð™±…Í¬…ÕÑ½µ…Ñ¥½¸¥¸Ñ¡”Í•±•Ñ¥½¸ÍÕµµ…Éä¸)‘½Õµ•¹Ð¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰=5½¹Ñ•¹Ñ1½…‘•ˆ° ¤ôùì ‰©½¥¹Ðµ™±…Í¬µ…ÕÑ¼ˆ¤ü¹…‘‘Ù•¹Ñ1¥ÍÑ•¹•È ‰¡…¹”ˆ° ¤ôùÕÁ‘…Ñ•UÍ•ÉÕ¥‘” ¤¤íô¤ì(
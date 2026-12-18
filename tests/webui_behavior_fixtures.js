// Shared offline input fixtures. Only unrelated rendering and service
// boundaries are replaced; the request builders, admission and async guards
// under test always execute the entire unmodified production app.js.
// Simulate all direct element listeners in registration order. The browser
// does not await asynchronous event listeners; invoke them first, then await
// their results so a test can observe completion without guessing index 0.
// This fake DOM helper does not model bubbling, layout or default actions.
async function emitControlEvent(id,type){
  const target=node(id),handlers=target.listeners[type]||[];
  assert(handlers.length>0,"missing "+type+" handler for "+id);
  const pending=handlers.map(fn=>fn({target,preventDefault(){}}));
  await Promise.all(pending);
}
function setFields(values) {
  for(const [id,value] of Object.entries(values))node(id).value=value;
}
function setupSeasonBuildFixture() {
  const build="12.1.5.70961",sha="a".repeat(64),oldBuild="12.1.5.70575";
  const calls=[],gearInstalls=[],optionRenders=[],preservedGear=[],trinkets=[];
  const timers=new Set();
  let clock=0;
  state.autoSeasonTargetEnabled=false;
  state.seasonGear={season_build:oldBuild};state.seasonGearTargetIlevel=334;
  state.verifiedInstalledBuildFromThisPage=oldBuild;
  setFields({"season-game-build":build,"season-target-ilevel":"334",ilevel:"334",
    spec:"hunter/survival",binary:"C:/local/simc.exe",revision:"abcdef0",
    "season-target-socket-count":"4",trinket1:"270175",trinket2:"270173"});
  for(const id of ["oil_main","oil_off","optimizer-oil-enabled","season-auto-core",
    "season-native-g","season-native-f","season-native-o","season-auto-f-no-oil"])
    node(id).type="checkbox";
  node("season-auto-core").checked=true;
  oilUseIntent=false;
  window.confirm=()=>true;
  window.setInterval=()=>{timers.add(++clock);return clock;};
  window.clearInterval=id=>timers.delete(id);
  // Observe the renderer handoff without rebuilding unrelated equipment
  // card/search widgets. Exact scope checks run before each handoff.
  installSeasonGearHints=(gear,options)=>{
    gearInstalls.push({gear,options});
    state.seasonGear=gear;state.seasonGearTargetIlevel=null;
  };
  setTrinketSelection=(id,value,restored)=>{
    trinkets.push({id,value:String(value),restored});node(id).value=value;
  };
  fillGearRows=(id,rows)=>preservedGear.push({id,rows});
  renderSeasonOptionCatalog=value=>optionRenders.push(value);
  refreshOfficialGameTerms=async()=>{};
  refreshInstalledOilLoadouts=async()=>{};
  refreshExistingSeasonTrinkets=async()=>{};
  refreshOfficialEquipmentIcons=async()=>null;
  const gear={status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
    source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
    season_build:build,installed_manifest_sha256:sha};
  const catalog={schema:"v196_current_season_ui_catalog_v1",
    status:"FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY",
    source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
    season_build:build,installed_manifest_sha256:sha,
    environment_ready:false,new_approval_granted:false,
    enchant_candidates:{selectable_count:0,items:[]},
    automatic_admission:{approved_count:0}};
  const ready={status:"VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED",
    installed_manifest_sha256:sha,installed_source_game_build:build,
    G:2850,J:92,F:165,O:0,B:3107,T:3107,native_calls:0,
    web_environment_scope:{game_build:build,target_ilevel:334,
      environment_ready:true,environment_installed:true,
      active_season_reverified_in_this_lookup:true}};
  const pending={status:"SOURCE_PENDING",native_calls:0,
    web_environment_scope:{game_build:build,target_ilevel:334,
      environment_ready:false,environment_installed:false},
    source_compilation:{missing:["TIER_V168"]}};
  const fixture={build,sha,oldBuild,calls,gearInstalls,optionRenders,
    preservedGear,trinkets,timers,gear,catalog,ready,pending,
    report:pending,onPost:null,onGear:null,onCatalog:null};
  api=async (path,options)=>{
    calls.push({path,method:options?.method||"GET",payload:options?.payload});
    if(path==="/api/v1/environment/season-build"){
      assert.equal(node("season-build-running").hidden,false);
      if(fixture.onPost)await fixture.onPost();
      return fixture.report;
    }
    if(path.startsWith("/api/v1/season-gear?")){
      if(fixture.onGear)await fixture.onGear();
      return fixture.gear;
    }
    if(path.startsWith("/api/v1/season-option-catalog?")){
      if(fixture.onCatalog)await fixture.onCatalog();
      return fixture.catalog;
    }
    throw Error("UNEXPECTED_API "+path);
  };
  return fixture;
}

function setupOptimizerRequestFixture() {
  const build="12.1.5.70961",sha="b".repeat(64),spec="hunter/survival";
  state.defaults=[{class:"hunter",spec:"survival",race:"human"}];
  state.seasonGear={status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
    source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
    season_build:build,installed_manifest_sha256:sha,
    weapon_forms:{[spec]:"two_hand"},
    choices:{trinket:[{item_id:270175},{item_id:270173}]}};
  state.seasonGearTargetIlevel=334;
  state.options={current_season_product_choices:{
    schema:"v113_current_season_optional_consumables_v1",
    source_default_simc_token:"disabled",
    food:["source_default","verified_food"],potion:["source_default","verified_potion"],
    augmentation:["source_default"],diamond_id:[0],omnium_talents:["source_default"]}};
  setFields({spec,race:"human",ilevel:"334",trinket1:"270175",trinket2:"270173",
    food:"verified_food",potion:"verified_potion",augmentation:"source_default",
    diamond:"0",omnium:"source_default","max-single-stat-percent":"60",
    targets:"1",duration:"300","season-target-socket-count":"4",
    "season-game-build":build,binary:"C:/local/simc.exe",revision:"abcdef0",
    "longrun-budget":"64","longrun-batch":"8"});
  state.oilCatalog={schema:"v113_verified_installed_oil_loadouts_v1",
    game_build:build,target_ilevel:334};
  state.oilLoadouts=[];oilUseIntent=false;
  // This historical source fixture uses a short revision and exercises
  // independent legacy request contracts, not the ordinary startup defaults.
  setFields({"execution-report-mode":"legacy","execution-profileset-size":"0",
    "execution-search-method":"legacy","execution-parallel-workers":"1"});
  return {build,sha,spec};
}

function setupHistoryFixture(){
  state.defaults=[{class:"hunter",spec:"survival",race:"human"}];
  const special=[{slot:"neck",item_id:111111,ilevel:334}];
  const crafted=[{slot:"feet",item_id:222222}];
  const input={binary:"C:/old/simc.exe",revision:"1234567",static_cache:"old.json",
    installed_season_game_build:"12.1.5.70961",
    verified_user_variant:{socket_total:5,special_gem_id:12345,flask_item_id:241324},
    verified_oil_item_ids_by_hand:{main_hand:241123},
    user:{character:{class:"hunter",spec:"survival",race:"human",talents:"ABCDEFGHIJK"},
      target:{ilevel:334,final_T:null},
      trinkets:[{item_id:270175},{item_id:270173}],
      combat:{targets:5,duration_seconds:180,raid_buffs:true},oil_hands:["main_hand"],
      special_items:special,embellishments:crafted}};
  // Keep actual restoration assignments; substitute only separate card/gear
  // renderers, which have their own tests. These handoffs are recorded.
  const gearRows=[];
  fillGearRows=(id,rows)=>gearRows.push({id,rows});
  refreshEquipmentSelectionUI=()=>{};
  renderInstalledOilLoadouts=()=>{};
  refreshInstalledOilLoadouts=async()=>{};
  refreshDefaultConsumableSummaries=()=>{};
  node("class-choice-tiles").hidden=true;node("spec-choice-tiles").hidden=true;
  return {input,special,crafted,gearRows};
}

// Local gear-control DOM adapter: only selectors/actions used by actual
// gearInputs/fillGearRows are supported. No layout or event bubbling claim.
function setupGearRowsFixture(){
  const create=document.createElement;
  const descendants=el=>Array.from(el.children||[]).flatMap(c=>[c,...descendants(c)]);
  function adapt(el){
    el.querySelectorAll=selector=>{
      const matches=x=>{
        if(selector==="[data-field]")return Boolean(x.dataset?.field);
        if(selector===".gear-group > button")return x.tagName==="BUTTON"&&x.parentNode?.className==="gear-group";
        if(selector.startsWith("."))return (x.className||"").split(" ").includes(selector.slice(1));
        const m=/^(select)?\[data-field="([^"]+)"\]$/.exec(selector);
        if(m)return (!m[1]||x.tagName==="SELECT")&&x.dataset?.field===m[2];
        throw Error("UNSUPPORTED_GEAR_SELECTOR "+selector);
      };
      return descendants(el).filter(matches);
    };
    el.querySelector=selector=>el.querySelectorAll(selector)[0]||null;
    el.before=other=>{
      const p=el.parentNode;other.parentNode=p;
      p.children.splice(p.children.indexOf(el),0,other);
    };
    const replace=el.replaceChildren;
    el.replaceChildren=function(...items){
      replace.apply(this,items);
      if(this.tagName==="SELECT")this.value=this.options[0]?.value||"";
    };
    if(el.tagName==="SELECT")Object.defineProperty(el,"selectedOptions",{
      get(){return this.options.filter(o=>o.value===this.value);}
    });
    el.dispatchEvent=event=>{
      for(const fn of el.listeners[event.type]||[])fn(event);
      return true;
    };
    el.click=()=>el.dispatchEvent({type:"click",target:el});
    return el;
  }
  globalThis.Event=class{constructor(type,options){this.type=type;this.bubbles=options?.bubbles;}};
  // The top-level trinket buttons/labels are outside this gear-row fixture.
  document.querySelector=selector=>{
    if(/^\[data-equip-(select|label)="trinket[12]"\]$/.test(selector))return null;
    if(/^\[data-(saved|current)="[a-z_]+"\]$/.test(selector))return null;
    throw Error("UNSUPPORTED_DOCUMENT_SELECTOR "+selector);
  };
  for(const id of ["trinket1","trinket2"]){
    const el=node(id);el.tagName="SELECT";adapt(el);
  }
  document.createElement=tag=>adapt(create(tag));
  try{
    for(const [id,config] of Object.entries(gearGroups)){
      const host=adapt(node(id));host.replaceChildren();
      gearInputs(id,config);
    }
  }finally{document.createElement=create;}
  const rows=id=>Array.from(node(id).querySelectorAll(".gear-row"));
  const fieldOf=(row,name)=>row.querySelector('[data-field="'+name+'"]');
  const edit=(row,name,value)=>{
    const el=fieldOf(row,name);el.value=value;
    el.dispatchEvent({type:el.tagName==="SELECT"?"change":"input",target:el});
  };
  const assign=(row,values)=>{for(const [name,value] of Object.entries(values))fieldOf(row,name).value=value;};
  return {rows,fieldOf,edit,assign};
}

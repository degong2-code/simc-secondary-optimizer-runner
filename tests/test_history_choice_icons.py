"""History media is a presentation of sealed requests and saved observations."""
import pathlib
import sys
import unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
from v113_local_web_api import LocalJobs
from tests.webui_behavior import run_web_behavior


class HistoryChoiceIcons(unittest.TestCase):
    def test_bounded_sealed_special_items(self):
        request={"special_items":[{"slot":"head","item_id":11,"options":{"private":"opaque"}},
                                  {"slot":"off_hand","item_id":12}],
                 "embellishments":[{"slot":"back","options":{"embellishment":"lining"}}]}
        p=LocalJobs.history_selection_preview(request)
        self.assertEqual(p["special_items"],[{"slot":"head","item_id":11},
                                             {"slot":"off_hand","item_id":12}])
        self.assertEqual(p["choices"]["embellishment1"]["slot"],"back")
        self.assertNotIn("special_items",LocalJobs.history_selection_preview({}))
        self.assertEqual(LocalJobs.history_selection_preview({"special_items":[]})["special_items"],[])
        for invalid in ([{"slot":"neck","item_id":True}],[{"slot":[],"item_id":12}],
                        [{"slot":"head","item_id":1},{"slot":"head","item_id":2}]):
            self.assertNotIn("special_items",LocalJobs.history_selection_preview({"special_items":invalid}))

    def test_exact_saved_icon_mapping_and_fallback(self):
        run_web_behavior(self,r"""
const build="12.1.7.70000",sha="a".repeat(64);
const url=id=>"https://render.worldofwarcraft.com/us/icons/56/icon_"+id+".jpg";
state.equipmentDisplayBuild=build;
state.equipmentIconUrls=new Map(Array.from({length:12},(_,i)=>[i+1,url(i+1)]));
state.choiceItemNames=new Map([[1,"Flask A"],[2,"Potion B"],[4,"Lining"]]);
state.oilCatalog={schema:"v113_verified_installed_oil_loadouts_v1",game_build:build,target_ilevel:333,
  verified_flasks:[{physical_item_id:7,simc_input_token:"different_flask"}],
  flask_preparation_source:{status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",items:[
    {status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false,physical_item_id:1,simc_input_token:"flask_a"}]},
  optional_preparation_source:{schema:"v113_common_optional_preparation_v1",game_build:build,
    status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false,
    items:[{kind:"potion",item_id:2,simc_token:"potion_b"}]}};
state.options={current_season_product_choices:{schema:"v113_current_season_optional_consumables_v1",
  installed_manifest_sha256:sha,items:[{kind:"potion",item_id:2,simc_token:"potion_b"}]}};
state.seasonOptionCatalogScope={build,sha,level:333};
state.seasonGear={season_build:build,embellishments:{lining:{material_item_id:4}},choices:{}};
const pick=token=>({state:"REQUESTED",token}), item=item_id=>({state:"REQUESTED",item_id});
const row={game_build:build,target_ilevel:334,selection_preview:{source:"SEALED_USER_INTENT",
  choices:{flask:{state:"REQUESTED_DEFAULT"},potion:pick("potion_b"),
  embellishment1:{...pick("lining"),slot:"back"},embellishment2:{...pick("lining"),slot:"wrists"},
  trinket1:item(5),trinket2:item(6)},
  special_items:[{slot:"head",item_id:8},{slot:"off_hand",item_id:9}]}};
const images=group=>group.children.flatMap(x=>x.tagName==="IMG"?[x.src]:images(x));
let group=designHistoryIcons(row);
assert.deepEqual(Array.from(images(group)),[2,4,4,5,6,8,9].map(url));
assert.equal(group.children[0].textContent,"?");
assert(group.children[2].title.includes("등"));
assert(group.children[6].children[0].title.includes("머리"));
row.result_preview={state:"MATCHING_RECORDED_STATE",observed_dps_mean:100,simc_sem:1,final_T:100,
  absolute_rating_T:Object.fromEntries(statOrder.map(([key])=>[key,25])),
  allocation_preview:{source:"RECORDED_JOINT_OPTIONS",options:[
  {owner:"flask",token:"flask_a",rating:[0,10,0,0]},
  {owner:"back",rating:[4,5,0,0]},{owner:"wrists",rating:[0,4,5,0]}]}};
group=designHistoryIcons(row);
assert.deepEqual(Array.from(images(group)),[1,2,4,4,5,6,8,9].map(url));
assert(group.children[0].title.includes("저장 관측 배정"));
assert.equal(group.children.filter(x=>x.className==="history-craft-pair").length,2);
assert.equal(group.children[0].children[0].tagName,"IMG");
group.children[0].children[0].listeners.error[0]();
assert.equal(group.children[0].textContent,"가");
state.oilCatalog.flask_preparation_source.items.push({status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",
  user_selectable:false,physical_item_id:3,simc_input_token:"flask_a"});
assert.equal(designHistoryTokenItem(row,"flask","flask_a"),null);
state.options.current_season_product_choices.items[0].item_id=3;
assert.equal(designHistoryTokenItem(row,"potion","potion_b"),null);
state.options.current_season_product_choices.items[0].item_id=2;
state.equipmentDisplayBuild="12.1.7.70001";
assert.equal(images(designHistoryIcons(row)).length,0);
state.equipmentDisplayBuild=build;
row.game_build="12.1.7.70001";
assert.equal(designHistoryTokenItem(row,"potion","potion_b"),null);
assert.equal(designHistoryTokenItem(row,"embellishment1","lining"),null);
assert.equal(images(designHistoryIcons(row)).length,0);
row.game_build=build;
row.selection_preview.choices.potion={state:"REQUESTED_DISABLED"};
assert.equal(designHistoryIcons(row).children[1].textContent,"–");
""")


if __name__=="__main__":
    unittest.main()

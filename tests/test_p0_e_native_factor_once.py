"""Focused offline tests of public QA transitions; no fake Native PASS."""
import unittest
from integration_probes import p0_e_native_factor_once as p

def public_fixture():
    lines=["mage=\"fixture\"","source=default","spec=fire","level=90","race=dwarf",
           "talents=fixture","flask=flask_of_thalassian_resistance_2",
           "augmentation=void_touched_augment_rune","temporary_enchant=main_hand:oil",
           "actions=fireball"]
    for i,s in enumerate(sorted(p.items.SLOTS)):
        iid=p.ITEM if s=="neck" else 1000+i
        extra=",bonus_id=13668/13987,gem_id=240894/240916" if s=="neck" else ""
        lines.append(s+"=public_name,id="+str(iid)+",ilevel=344"+extra)
    return "\n".join(lines)+"\n"

class PublicFactorIsolation(unittest.TestCase):
    def test_four_single_factor_transitions(self):
        rows,settings=p.rows_and_settings(public_fixture())
        old,new=p.name_pair(rows,settings)
        self.assertEqual(len(p.differences(old,new)),16)
        self.assertFalse(any(line.startswith("actions") for line in new.splitlines()))
        self.assertNotIn("temporary_enchant=",new)
        self.assertIn("default_actions=1",new)
        ext={"known_vector":{**p.ZERO,"haste_rating":143},"slots":[],
             "unknown_slots":[],"outside_T":True}
        r,target=p.external_case(new,ext,"b"*64)
        self.assertEqual(p.differences(new,r),[("gear_haste_rating=700","gear_haste_rating=843")])
        self.assertEqual(target["haste_rating"],843)
        c=p.effect_case(r,{"effect":{"item_id":p.ITEM},"socket":{"bonus_id":p.SOCKET}})
        self.assertIn("bonus_id=13668/13987,gem_id=240894/240916",c)
        self.assertEqual(len(p.differences(r,c)),1)
        d=p.set_assignment(c,"vary_combat_length","0.2")
        self.assertEqual(p.differences(c,d),[("vary_combat_length=0","vary_combat_length=0.2")])
        self.assertEqual(p.numeric.input_parts(d)["gear_override"],p.numeric.input_parts(c)["gear_override"])
        z,_=p.external_case(new,{**ext,"known_vector":p.ZERO},"b"*64)
        self.assertEqual(z,new)
        with self.assertRaisesRegex(ValueError,"COMPOSITION_PROOF_SCOPE"):
            p.effect_case(r,{"effect":{"item_id":42},"socket":{"bonus_id":p.SOCKET}})
    def test_actual_source_projection_contract_rejects_wrong_relation(self):
        projection={"context_free_effect_bonus_candidates":[{"item_id":p.ITEM,
            "bonus_ids":[p.EFFECT],"variant_source_conditions_resolved":True}],
            "socket_bonus_source_only":{"items":[{"item_id":p.ITEM,"candidate_bonus_list_ids":[p.SOCKET]}],
              "bonus_lists":[{"bonus_id":p.SOCKET,"source_bonus_ids":[p.SOCKET],
                "bonus_types":[6,26],"socket_rows":[{"source_bonus_id":p.SOCKET,"Type":"6","Value_0":"1"}]}]}}
        self.assertEqual(p.source_proofs(projection)["socket"]["bonus_id"],p.SOCKET)
        projection["socket_bonus_source_only"]["bonus_lists"][0]["bonus_types"]=[6,9,26]
        with self.assertRaisesRegex(ValueError,"SOCKET_SOURCE_DRIFT"):p.source_proofs(projection)

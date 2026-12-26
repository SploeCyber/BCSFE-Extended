from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from bcsfe import core
from bcsfe.cli.edits import max_all as m
from bcsfe.core.max_value_helper import MaxValueHelper


class RiskTests(TestCase):
    def setUp(self):
        self.state = Mock(max_value_manager=MaxValueHelper.default())
        self.save = core.SaveFile(cc=core.CountryCode("en"), gv=core.GameVersion(160000))
        for mock in [patch.object(core, "core_data", self.state),
                     patch.object(core, "localize", side_effect=lambda k, **kw: k),
                     patch.object(core, "localize_no_alias", side_effect=lambda k: k),
                     patch.object(m, "color")]:
            mock.start()
            self.addCleanup(mock.stop)

    def choose(self, group, keys, answers):
        with patch.object(m.dialog_creator, "basic_pick_key_index",
                          return_value=list(m.GROUPS).index(group)), patch.object(
            m.dialog_creator, "multi_select_indexes_key",
            return_value=[m.GROUPS[group].index(k) for k in keys]
        ), patch.object(m.dialog_creator, "yes_no_key", side_effect=answers) as prompts:
            m.max_all(self.save)
            return prompts.call_count

    def test_unique_groups(self):
        keys = [k for group in m.GROUPS.values() for k in group]
        self.assertCountEqual(keys, [o[0] for o in m.MAX_ALL_OPTIONS])
        self.assertEqual(len(keys), len(set(keys)))

    def test_targets(self):
        s = self.save
        s.catfruit = [0, 110]
        s.catseyes = [0, 1001]
        s.treasure_chests = [1, 2, 3]
        s.event_capsules, s.lucky_tickets, s.event_capsules_2 = [0], [1], [2]
        s.ototo.base_materials = core.BaseMaterials.deserialize([0, 1])
        self.choose("max_lower", ["xp", "catseyes", "treasure_chests", "event_tickets",
                                  "base_materials", "normal_tickets", "np", "leadership"], [True])
        self.assertEqual((s.xp, s.np, s.leadership), (99999999, 9999, 9999))
        self.assertEqual(s.catseyes, [999, 1001])
        self.assertEqual(s.treasure_chests, [99]*3)
        self.assertEqual(s.ototo.base_materials.serialize(), [9999]*2)
        self.assertEqual([s.normal_tickets] + m._event_ticket_values(s), [999]*4)
        self.assertEqual(s.catfruit, [0, 110])
        self.choose("max_caution", ["catfruit", "platinum_shards"], [True])
        self.assertEqual(s.catfruit, [99, 110])
        self.assertEqual(s.platinum_shards, 99)

    def test_individual_and_final_confirmation(self):
        self.state.max_value_manager.catfood = 90000
        self.assertEqual(self.choose("max_high", ["catfood", "rare_tickets", "catfood"],
                                     [True, False, True]), 3)
        self.assertEqual(self.save.catfood, 45000)
        self.assertEqual(self.save.rare_tickets, 0)
        original = bytes(self.save.to_data())
        self.choose("max_high", ["legend_tickets"], [True, False])
        self.choose("max_high", ["platinum_tickets", "catfood"], [True, None])
        self.assertEqual(bytes(self.save.to_data()), original)

    def test_helpers_and_slots(self):
        s = self.save
        s.wildcat_slots.completed[1] = True
        s.cat_scratcher.completed[1] = True
        self.state.get_gamatoto_levels.return_value.get_total_helpers.return_value = 10
        members = self.state.get_gamatoto_members_name.return_value
        members.get_all_rarity.return_value = [SimpleNamespace(member_id=i) for i in range(129,139)]
        self.choose("max_lower", ["max_legend_helpers", "max_reset_slots", "battle_items_endless"],
                    [True, True, False, True])
        self.assertEqual(s.gamatoto.helpers.serialize(), list(range(129,139)))
        self.assertFalse(s.wildcat_slots.completed)
        self.assertTrue(s.cat_scratcher.completed)
        self.assertFalse(any(i.endless_item.active for i in s.battle_items.items))
        members.get_all_rarity.assert_called_once_with(4)

from __future__ import annotations

import datetime
from typing import Any, Callable

from bcsfe import core
from bcsfe.cli import color, dialog_creator
from bcsfe.cli.edits import basic_items, clear_stages


def max_catfood(save_file: core.SaveFile):
    orig = save_file.catfood
    save_file.catfood = core.core_data.max_value_manager.catfood
    core.BackupMetaData(save_file).add_managed_item(
        core.ManagedItem.from_change(
            save_file.catfood - orig, core.ManagedItemType.CATFOOD
        )
    )


def max_rare_tickets(save_file: core.SaveFile):
    orig = save_file.rare_tickets
    save_file.rare_tickets = core.core_data.max_value_manager.rare_tickets
    core.BackupMetaData(save_file).add_managed_item(
        core.ManagedItem.from_change(
            save_file.rare_tickets - orig, core.ManagedItemType.RARE_TICKET
        )
    )


def max_plat_tickets(save_file: core.SaveFile):
    orig = save_file.platinum_tickets
    save_file.platinum_tickets = core.core_data.max_value_manager.platinum_tickets
    core.BackupMetaData(save_file).add_managed_item(
        core.ManagedItem.from_change(
            save_file.platinum_tickets - orig, core.ManagedItemType.PLATINUM_TICKET
        )
    )


def max_plat_shards(save_file: core.SaveFile):
    save_file.platinum_shards = 10 * core.core_data.max_value_manager.platinum_tickets


def max_legend_tickets(save_file: core.SaveFile):
    orig = save_file.legend_tickets
    save_file.legend_tickets = core.core_data.max_value_manager.legend_tickets
    core.BackupMetaData(save_file).add_managed_item(
        core.ManagedItem.from_change(
            save_file.legend_tickets - orig, core.ManagedItemType.LEGEND_TICKET
        )
    )


def max_xp(save_file: core.SaveFile):
    save_file.xp = core.core_data.max_value_manager.xp


def max_np(save_file: core.SaveFile):
    save_file.np = core.core_data.max_value_manager.np


def max_100_million_ticket(save_file: core.SaveFile):
    save_file.hundred_million_ticket = (
        core.core_data.max_value_manager.hundred_million_tickets
    )


def max_leadership(save_file: core.SaveFile):
    save_file.leadership = core.core_data.max_value_manager.leadership


def max_energy(save_file: core.SaveFile):
    original = save_file.current_energy
    save_file.current_energy = basic_items.MAX_ENERGY
    if save_file.current_energy != original:
        save_file.energy_penalty_timestamp = datetime.datetime.now().timestamp()


def max_battle_items(save_file: core.SaveFile):
    for item in save_file.battle_items.items:
        item.amount = core.core_data.max_value_manager.battle_items


def max_catseyes(save_file: core.SaveFile):
    for id in range(len(save_file.catseyes)):
        save_file.catseyes[id] = core.core_data.max_value_manager.catseyes


def max_treasure_chests(save_file: core.SaveFile):
    for id in range(len(save_file.treasure_chests)):
        save_file.treasure_chests[id] = core.core_data.max_value_manager.treasure_chests


def max_catamins(save_file: core.SaveFile):
    for id in range(len(save_file.catamins)):
        save_file.catamins[id] = core.core_data.max_value_manager.catamins


def max_labyrinth_medals(save_file: core.SaveFile):
    for id in range(len(save_file.labyrinth_medals)):
        save_file.labyrinth_medals[id] = (
            core.core_data.max_value_manager.labyrinth_medals
        )


def max_normal_tickets(save_file: core.SaveFile):
    save_file.normal_tickets = core.core_data.max_value_manager.normal_tickets


def max_catfruit(save_file: core.SaveFile):
    if save_file.game_version < 110400:
        return

    max_catfruit = core.core_data.max_value_manager.catfruit_new
    for id in range(len(save_file.catfruit)):
        save_file.catfruit[id] = max_catfruit


def max_talent_orbs(save_file: core.SaveFile):
    talent_orbs = getattr(save_file, "talent_orbs", None)
    if talent_orbs is None:
        return
    max_orbs = core.core_data.max_value_manager.talent_orbs
    if save_file.game_version < 110400:
        max_orbs = min(max_orbs, 127)
    for orb in talent_orbs.orbs.values():
        orb.value = max_orbs


def _talent_orb_values(save_file: core.SaveFile) -> list[int]:
    talent_orbs = getattr(save_file, "talent_orbs", None)
    if talent_orbs is None:
        return []
    return [orb.value for orb in talent_orbs.orbs.values()]


def _event_ticket_lists(save_file: core.SaveFile) -> list[list[int]]:
    return [
        getattr(save_file, "event_capsules", []),
        getattr(save_file, "lucky_tickets", []),
        getattr(save_file, "event_capsules_2", []),
    ]


def _event_ticket_values(save_file: core.SaveFile) -> list[int]:
    return [
        value
        for ticket_list in _event_ticket_lists(save_file)
        for value in ticket_list
    ]


def max_event_tickets(save_file: core.SaveFile):
    max_tickets = core.core_data.max_value_manager.event_tickets
    for ticket_list in _event_ticket_lists(save_file):
        for i in range(len(ticket_list)):
            ticket_list[i] = max_tickets


def max_scheme_items(save_file: core.SaveFile):
    scheme_items = getattr(save_file, "scheme_items", None)
    if scheme_items is None:
        return
    data = core.core_data.get_game_data_getter(save_file).download(
        "DataLocal", "schemeItemData.tsv"
    )
    if data is None:
        return
    csv = core.CSV(data, "\t")
    for line in csv.lines[1:]:
        scheme_id = line[0].to_int()
        if scheme_id not in scheme_items.to_obtain:
            scheme_items.to_obtain.append(scheme_id)
        if scheme_id in scheme_items.received:
            scheme_items.received.remove(scheme_id)


def _scheme_item_count(save_file: core.SaveFile) -> str:
    scheme_items = getattr(save_file, "scheme_items", None)
    if scheme_items is None:
        return "0"
    return str(len(scheme_items.to_obtain))


def _value_range(values: list[int]) -> str:
    if not values:
        return "0"
    low, high = min(values), max(values)
    if low == high:
        return str(low)
    return f"{low}..{high}"


def _run_clear_all_stages(save_file: core.SaveFile, clear_amount: int):
    clear_stages.clear_all_stages(save_file, clear_amount)
    cleared, total = clear_stages.count_all_stages(save_file)
    color.color_print(
        localize_or(
            "clear_all_stages_success",
            "Successfully cleared {cleared} of {total} stages ({amount} clear(s) each)",
            cleared=cleared,
            total=total,
            amount=clear_amount,
        )
    )


def clear_all_stages(save_file: core.SaveFile):
    """Clear every stage in every chapter, used as a Max All entry."""
    clear_amount = core.EventChapters.ask_clear_amount()
    if clear_amount is None:
        return

    _run_clear_all_stages(save_file, clear_amount)


def clear_all_stages_one_click(save_file: core.SaveFile):
    """Clear every stage in every chapter immediately with 1 clear each."""
    _run_clear_all_stages(save_file, 1)


def _stage_summary(save_file: core.SaveFile) -> str:
    cleared, total = clear_stages.count_all_stages(save_file)
    return f"{cleared}/{total}"


MAX_ALL_OPTIONS: list[
    tuple[str, Callable[[core.SaveFile], None], Callable[[core.SaveFile], str]]
] = [
    ("catfood", max_catfood, lambda sf: str(sf.catfood)),
    ("xp", max_xp, lambda sf: str(sf.xp)),
    ("normal_tickets", max_normal_tickets, lambda sf: str(sf.normal_tickets)),
    ("rare_tickets", max_rare_tickets, lambda sf: str(sf.rare_tickets)),
    ("platinum_tickets", max_plat_tickets, lambda sf: str(sf.platinum_tickets)),
    ("legend_tickets", max_legend_tickets, lambda sf: str(sf.legend_tickets)),
    ("platinum_shards", max_plat_shards, lambda sf: str(sf.platinum_shards)),
    ("np", max_np, lambda sf: str(sf.np)),
    ("leadership", max_leadership, lambda sf: str(sf.leadership)),
    ("energy", max_energy, lambda sf: str(sf.current_energy)),
    (
        "battle_items",
        max_battle_items,
        lambda sf: _value_range([item.amount for item in sf.battle_items.items]),
    ),
    ("catfruit", max_catfruit, lambda sf: _value_range(list(sf.catfruit))),
    (
        "talent_orbs",
        max_talent_orbs,
        lambda sf: _value_range(_talent_orb_values(sf)),
    ),
    ("catseyes", max_catseyes, lambda sf: _value_range(list(sf.catseyes))),
    ("catamins", max_catamins, lambda sf: _value_range(list(sf.catamins))),
    (
        "labyrinth_medals",
        max_labyrinth_medals,
        lambda sf: _value_range(list(sf.labyrinth_medals)),
    ),
    (
        "100_million_tickets",
        max_100_million_ticket,
        lambda sf: str(sf.hundred_million_ticket),
    ),
    (
        "event_tickets",
        max_event_tickets,
        lambda sf: _value_range(_event_ticket_values(sf)),
    ),
    (
        "scheme_items",
        max_scheme_items,
        _scheme_item_count,
    ),
    (
        "treasure_chests",
        max_treasure_chests,
        lambda sf: _value_range(list(sf.treasure_chests)),
    ),
    ("clear_all_stages", clear_all_stages, _stage_summary),
]


def localize_or(key: str, fallback: str, **kwargs: Any) -> str:
    text = core.localize(key, **kwargs)
    if text != key:
        return text
    if kwargs:
        return fallback.format(**kwargs)
    return fallback


def max_all(save_file: core.SaveFile):
    names = [core.localize(key) for key, _, _ in MAX_ALL_OPTIONS]
    selected = dialog_creator.multi_select_indexes_key(
        names, localize_or("max_all_dialog", "Select the items to max out:")
    )
    if not selected:
        return

    before = [MAX_ALL_OPTIONS[id][2](save_file) for id in selected]
    for id in selected:
        MAX_ALL_OPTIONS[id][1](save_file)
    after = [MAX_ALL_OPTIONS[id][2](save_file) for id in selected]

    color.color_print(
        localize_or("max_all_success", "Successfully maxed the selected items")
    )
    color.color_print(localize_or("max_all_summary", "Change summary:"))
    for id, old, new in zip(selected, before, after):
        color.color_print(
            localize_or(
                "max_all_summary_line",
                "  {name}: {before} to {after}",
                name=names[id],
                before=old,
                after=new,
            )
        )

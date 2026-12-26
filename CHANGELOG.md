# Changelog

This changelog starts with the BCSFE-Extended fork. History for upstream releases (3.5.x and
earlier) is kept in
[upstream BCSFE](https://codeberg.org/fieryhenry/BCSFE-Python/src/branch/main/CHANGELOG.md).

## [3.8.1] - 2026-12-26

- Grouped Max All by suggested risk level. Each group has its own selection and confirmation.
- Added targets for tickets, shards, Catseyes, evolution materials, Orb Chests and Ototo materials.
- Added separate prompts for endless battle items, Wildcat Slots, 10 Legend helpers, stage clearing and each high-risk edit.

## [3.8.0] - 2026-12-26

- Added local undo, redo, change review, crash recovery and pre-bulk backups.
- Replaced automatic version pruning with an interactive storage cleanup menu.
- Added indexed cat search, multiple terms, approximate matching and compact EN language packs.
- Reduced repeated reads and parsing, bounded parallel work and deferred network imports.
- Updated the startup screen to show the editor version, active theme and data selection mode.

## [3.7.3] - 2026-12-16

### Added

- Max All now also covers energy, event/lucky tickets, talent orbs, and scheme items.
- Unit tests for the cat selectors, locale files and Max All helpers, plus a GitHub Actions
test workflow.

### Fixed

- The updater now checks the fork's GitHub source and installs from the fork repository instead of
checking and installing the upstream PyPI package.
- Added missing English locale strings for stage editing, unknown maps, and theme errors.
- Forced game data versions are validated for the save's region; unavailable versions now fall back
to automatic matching with a warning. The config menu uses a version picker instead of free text.
- Removed a duplicate "Unlock equip menu" entry and the duplicate `game_data_version` locale key.

## [3.7.2] - 2026-12-16

### Changed

- Merged the adb/root push "rerun" and "do not rerun" options into one option each. After a
successful push, the editor now asks whether to rerun the game.

### Added

- **Select collab cats** option in the cat selector, grouped by collaboration.
- **Select limited cats** option in the cat selector using the game data's limited flag.

### Fixed

- Ported upstream fixes for JP 16.1.0 save parsing and adb devices without a port when detecting
Waydroid.

## [3.7.1] - 2026-11-25

### Changed

- Removed the multi-language locale system; the editor is now English only. The language config
option, external locale support and the bundled Traditional Chinese and Vietnamese locales were
removed.

### Added

- Game data version picker in `Editor` -> `Game data version`, listing the versions published by
the configured data repository (plus `Auto` to match the save file). A 15.7.0 save can be edited
with 15.7.1 data even when 15.7.0 data is already downloaded.

## [3.7.0] - 2026-11-25

First release of BCSFE-Extended, based on upstream BCSFE 3.6.0.

### Added

- **Max All** menu: pick any combination of items and max them all at once (catfood, XP, rare and
normal tickets, platinum shards, NP, leadership, battle items, catfruit, catseyes, catamins,
labyrinth medals and more), with a before/after summary of what changed.

- **Clear All Stages**: clears every stage in every chapter type (story, SoL, events, collab,
Uncanny Legends, Catamin stages, Legend Quest, towers, gauntlets, Enigma, Behemoth Culling, Zero
Legends, Dojo and Aku Realms). Existing clear counts are kept and the next chapters are unlocked.

- **Energy editor**: sets the current energy up to the game's maximum and resets the energy penalty
timestamp so energy regenerates again.

- Catfruit maxing, which upstream had left disabled.

### Changed

- Game data now comes from [BCData-Auto](https://github.com/SploeCyber/BCData-Auto) by default, a
self-updating repo that publishes new game versions. Existing configs are migrated automatically and
the URL can still be overridden in the config.

- The fork is now named BCSFE-Extended and installs as the `bcsfe-extended` distribution. The
`bcsfe` command and `python -m bcsfe` are unchanged.

### Fixed

- Event tickets being written to the wrong item when some entries were not editable.

- The special skills storage check counting the wrong list.

- Gamatoto helpers crashing the editor with too many helpers.

- The ITF timed score editor recursing until it hit Python's recursion limit on bad input.

- Treasure editing aborting when a chapter had no treasure group data.

- Crashes on saves with unreadable or out of range dates.

- `all` in range inputs skipping the maximum value.

- `python -m bcsfe` running the editor twice on import.

- The game not being relaunched when `monkey` is missing, falling back to `am start`.

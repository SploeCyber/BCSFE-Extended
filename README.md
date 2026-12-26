# BCSFE-Extended

A command-line save editor for **The Battle Cats**. Edit items, select cats by
collaboration, and manage stage progress. This fork builds on
[fieryhenry’s BCSFE](https://codeberg.org/fieryhenry/BCSFE-Python) 3.6.1.

[Install](#install) · [First edit](#first-edit) · [Features](#features) · [Game data](#game-data) · [Update](#update) · [Troubleshooting](#troubleshooting)

> [!WARNING]
> Keep an untouched backup before editing. Modified saves can cause data loss
> or account restrictions. **Max All** and **Clear All Stages** can change many
> values at once. Review your selections before saving.

## Install

You need **Python 3.9+** and **Git**. Use the GitHub URL below to install this
fork. The `bcsfe` package on PyPI installs the upstream editor.

Choose one setup below. To reopen the editor later, run the last command
from the `BCSFE-Extended` directory.

### Windows · PowerShell

```powershell
git clone https://github.com/SploeCyber/BCSFE-Extended.git
cd BCSFE-Extended
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m bcsfe
```

### Linux and macOS

```sh
git clone https://github.com/SploeCyber/BCSFE-Extended.git
cd BCSFE-Extended
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m bcsfe
```

On Linux, install `python3-tk` if you want a graphical file picker.

### Android · Termux

```sh
pkg install python git
git clone https://github.com/SploeCyber/BCSFE-Extended.git
cd BCSFE-Extended
python -m pip install -e .
python -m bcsfe
```

If the file picker is unavailable, enter the full path to a readable save
file, such as `/storage/emulated/0/Download/SAVE_DATA`.

<details>
<summary>Install directly from Git without keeping a clone</summary>

In an active virtual environment, run the following commands.

```sh
python -m pip install -U git+https://github.com/SploeCyber/BCSFE-Extended.git
python -m bcsfe
```

</details>

## First edit

1. **Get your codes.** In the game, open **Settings → Change Account / Device
   → Change Device → Retrieve Data from Old Device → Save Data to Server**.
   Keep the transfer and confirmation codes private.
2. **Load the save.** In the editor, choose **Download save file using transfer
   and confirmation code**. Enter both codes and choose `en`, `jp`, `kr`, or
   `tw`. Use `en` for German, Spanish, French, Italian, and Thai.
3. **Back up the original.** Keep a separate copy before making changes.
   Start with one edit. Press `q` to go back at most prompts.
4. **Save your changes.** Choose **Save Management → Upload save file to
   server and get transfer and confirmation code**. Write down the **new** codes.
5. **Restore in the game.** Choose **Close Game → Cancel Data Transfer**, then
   **Resume Data Transfer → Transfer Data to New Device**. Enter the new codes.

If you already have access to your save on a rooted device, you can also
load and write it through ADB or root storage.

## Features

| Goal | What to use |
| --- | --- |
| Edit several resources together | **Items → Max All** lets you choose a risk group, review targets and confirm before editing. |
| Change stage progress | **Levels → Clear All Stages** covers star and crown tiers. Use **Max All** for a custom clear count. Higher existing counts are preserved. |
| Find cats from an event | **Select collab cats** accepts multiple groups. You can also filter by rarity, availability, limited status, or gacha banner. |
| Search across cat forms | Separate names with `;` or prefix a spelling with `~` for close matches. Try `Mohawk;~Giraffe`. |
| Review local edits | **Save Management → Review save changes** lists changed fields. Common counters show before and after values. |
| Correct an edit | **Save Management → Undo last edit** or **Redo last edit** steps through up to 20 changes. |
| Adjust energy | The energy editor caps the value at the game maximum and resets the penalty timestamp. |
| Reopen the game after writing a save | A successful ADB or root push offers to restart the game. |

See the [changelog](CHANGELOG.md) for release details and bug fixes.

### Max All

Choose one group, then select items. **All** only selects items in that group.
High-risk edits, clearing stages, resetting Wildcat Slots and replacing the
GAMATOTO team each require a separate decision before final confirmation.

| Group | Suggested targets or actions |
| --- | --- |
| Lower risk | XP 99,999,999 · NP, Leadership and Ototo materials 9,999 · Catseyes and Normal, Event, Lucky and Lucky G tickets 999 · Talent Orb Chests 99 |
| Lower risk, other actions | Battle item quantities use the configured maximum. Confirm endless timers, resetting Wildcat Slots progress or replacing the team with 10 Legend helpers separately. |
| Use caution | Platinum Shards, Catfruit and Behemoth Stones 99 each · Clear All Stages |
| High risk — avoid | Direct Cat Food edits (target capped at 45,000) and Rare, Platinum or Legend Ticket edits |
| Unrated | Energy, Catamins, Labyrinth Medals, 100 Million Downloads tickets, Talent Orbs and scheme items |

These are user-supplied guidelines. No amount guarantees protection from bans.
Avoid Gold Pass edits, invalid content, unavailable cats and unreleased units.
Use caution with early True Forms, Talents, Ultra Talents and stage progression.
Keep a separate original backup.

### Backups and recovery

History is local to the current editing session. Loading a save, converting it,
or using account and upload actions starts a new history. Undo cannot reverse
server requests or changes already written to a device.

The editor writes a checkpoint after each changed action. After an interrupted
session, it offers to open the previous checkpoint from `saves/recovery/`.
It also saves a copy in `saves/before-bulk/` before **Max All** or **Clear All
Stages**. These folders contain private save data. Keep them off public shares.

## Game data

Use **Editor → Clean up unused game data** to compare installed versions by
size, select older downloads and confirm removal. The newest download in each
region, the active and pinned versions, the save version and offline fallback
are protected. Other saves can need those older downloads again. Startup no
longer deletes versions automatically.

**Editor → Config → Compact language packs** stores extra language files
in `languages.zip` for new EN downloads from the default repository. Turn it
off before downloading if you need separate folders for every language.
Existing installations keep their current layout.

The editor uses [BCData-Auto](https://github.com/SploeCyber/BCData-Auto)
by default. You only need the editor installed.

- **Version selection.** By default, **Editor → Game data version → Auto**
  picks the latest patch for your save’s region and version series.
  A 16.0.0 save can use 16.0.1. A 15.6.0 save never switches to 15.7.x.
  If no matching series exists, Auto leaves game data unavailable.
  Disable **Editor → Config → Use latest game data patch** to require an
  exact match. A manually selected version takes priority over Auto.
- **Downloads.** The editor streams each archive to disk and checks its size,
  SHA-256, and file count before marking it ready. Custom repositories can
  still work without a checksum index.
- **Offline use.** Previously downloaded game data stays on your device.
  The editor caches metadata for 15 minutes and can reuse it offline. You
  need a connection to download a version for the first time.
- **Collab groups.** Opening the selector checks the cached group list.
  Successful downloads are cached for 24 hours. A bundled list is available
  on first launch offline. Only cats present in your save can be selected.

## Update

For a cloned installation, close the editor and run this inside the project folder.

```sh
git pull --ff-only
```

Restart using the last command in your installation section. If dependencies
changed, repeat the `pip install -e .` step first. For a direct Git installation,
rerun the `pip install -U git+...` command above.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Python cannot find `bcsfe` | Use the same Python executable for installation and launch. If you moved the clone, repeat the editable install. |
| A version is missing | Check the [published versions](https://github.com/SploeCyber/BCData-Auto/blob/main/metadata.json) for your region or switch back to **Auto**. |
| A download fails verification | Retry with a stable connection. If it still fails, report the region, version, and error in [Issues](https://github.com/SploeCyber/BCSFE-Extended/issues). Keep save files and transfer codes private. |
| A collaboration is missing | Check the [collab index](https://github.com/SploeCyber/BCData-Auto/blob/main/collabs.json). The selector can use a cached list for up to a day. |

## Credits and license

[fieryhenry](https://codeberg.org/fieryhenry/BCSFE-Python) created BCSFE
([Ko-fi](https://ko-fi.com/fieryhenry) · [Liberapay](https://liberapay.com/fieryhenry)).
[SploeCyber](https://github.com/SploeCyber) maintains this fork.

Thanks to Lethal for the original editor and save research,
[Beeven](https://github.com/beeven/battlecats) and
[csehydrogen](https://github.com/csehydrogen/BattleCatsHacker) for their
open-source work, HungJoesifer for the Discord theme, and everyone who
contributed test saves. Collaboration data draws on
[Cat Release Order](https://battlecats.miraheze.org/wiki/Cat_Release_Order)
by Battle Cats Wiki contributors.

Licensed under [GPL-3.0-or-later](LICENSE).

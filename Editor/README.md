# Chaos Gate Asset Editor

Edit classes, skill trees, abilities, upgrades, weapons, levels, and game constants for Warhammer 40,000: Chaos Gate – Daemonhunters, and add new perks to the knight skill trees. The editor runs locally in your browser and reads game data and English localization from your installation. See [docs/game-internals.md](docs/game-internals.md) for how the game stores this data.

## Quick start

Download the archive for your system from [GitHub Releases](https://github.com/Madcliff/chaos-gate-editor/releases). Extract the entire archive to a folder you can write to. Keep the bundled runtime and vendor folders together with the editor.

| Platform | Archive | Start the editor |
|---|---|---|
| Windows x64 | `windows-x64-standalone.zip` | Double-click `Editor/Start-Editor.cmd`. |
| Linux x86-64 | `linux-x86_64-standalone.zip` | Run `sh Editor/start-editor.sh --add-to-menu` once, then click **Chaos Gate Asset Editor** in your application menu. |

The standalone ZIPs include Python, UnityPy, and their required packages. You need the installed game and a browser. The older v0.1.0 Linux ZIP uses system CPython 3.14.

On Linux, the menu entry starts the editor without a terminal and opens it in your browser. Clicking it again reopens the running editor. Choose **Quit editor** in the page when you're done, because closing the tab leaves it running. If it can't start, a dialog shows the error, and the log is at `~/.local/state/chaos-gate-editor.log`. Run `--add-to-menu` again if you move the folder, or `--remove-from-menu` to delete the entry. You can still run `sh Editor/start-editor.sh` in a terminal.

If you started the editor in a terminal or with the Windows launcher, keep that window open while editing. Open the printed loopback URL if your browser does not open automatically. For a custom Steam library, choose the ChaosGate folder in the dialog, or launch with `--game-dir "path to ChaosGate" --save-settings`. Add `--browse` to pick a different folder. The **Paths** section shows the active game and output folders.

```bat
Editor\Start-Editor.cmd --game-dir "D:\SteamLibrary\steamapps\common\ChaosGate" --save-settings
```

```sh
sh Editor/start-editor.sh --game-dir "/games/SteamLibrary/steamapps/common/ChaosGate" --save-settings
```

Linux folder selection uses Zenity or KDialog when available. A typed path works without a picker. **Open output folder** uses Explorer on Windows and the default file manager on Linux.

## Edit a perk or ability

1. Choose **Skill trees** and pick a class. Select a perk to see its prerequisites, granted abilities, and upgrades. A perk with several prerequisites needs only one of them. A perk with none costs no perk point.
2. Use the dropdowns to make changes. Perk prerequisites come from the owner class. Related fields display localized names where available.
3. Choose **Stage edit** to edit the selected perk. To make a new perk, enter a unique ID such as `MyMod_TechMarine_ExtraPerk`, then choose **Stage clone**.
4. To edit an ability, choose the corresponding ability or upgrade view. Change its fields and stage the edit or clone. To grant a staged clone, select it in the perk's ability or upgrade list.
5. Choose **Save to output folder** or **Download**. Staging lasts until you reload the tab. Saving again builds from the selected game source and the edits currently staged.

Saving writes `data_assets`, plus `manifest.dat` whenever you clone an asset. The game looks up assets through `manifest.dat`, so a clone missing from it fails to load. The editor adds the entry for you.

**Pending output**, under the asset form, updates as you stage changes. It lists the asset changes, the exact `manifest.dat` paths that will be added, and the tree buttons that will be added to `level5`. It also lists assets already in your installed `data_assets` that the manifest lacks, such as clones made with v0.2.0. Saving fixes those too, even with nothing else staged. After saving, the status line repeats the manifest entries that were added.

**Raw JSON** exposes custom values and empty lists with no known example. Unity PathIDs are stored as strings in that view. Select an asset to see available English text, or choose **Download localization JSON** to inspect the tables. Localization preview is read-only.

## Add a perk to a skill tree

Each knight tree has a 7×7 grid of button positions, and 36 of them are used. The **Tree layout** panel above the perk list shows the selected class's grid, with existing buttons coloured by branch.

1. Clone an existing perk of the class with **Stage clone**. Set its prerequisites, granted abilities and upgrades.
2. In **Tree layout**, click an empty **+** cell.
3. Choose the perk, the **Branch panel** it should be listed in, and which existing button to copy the style from. The defaults are the nearest branch and the perk you cloned.
4. Choose **Stage placement**. Click a dashed staged button to remove it.
5. Choose **Save to output folder**. The editor also writes the promotion scene `level5`, adding the button to both copies of the class tree.

Only knight classes have tree grids. The class's default perk is granted automatically and never gets a button. Added perks show in the tree and their branch panel. Unlocking them and keeping them after a reload haven't been confirmed in-game yet, so test on a spare campaign save.

### Compact skill trees

Tick **Compact skill trees** in **Tree layout** to make room for more perks. Every class tree is shrunk (75% by default), and a ring of cells opens around the old grid, making it 9×9. This adds 32 places per class, for up to 80 perks. The tree's background plate keeps its size. The setting applies to all classes and is saved in `level5`. You can combine it with placements, and ring cells can only be used while it's on. Smaller trees also mean smaller perk names, so try a larger scale such as 0.8 if the text is hard to read. Compact trees haven't been tested in-game yet.

### Install and undo

Close the game, then choose **Install to game**. It copies each saved file (`data_assets`, `manifest.dat`, `level5`, and any patched `GameAssembly.dll` or `resources.assets`) into the game. The first time each file is installed, its current version is kept in `Editor/backups/`. To undo, close the game and choose **Paths → Restore originals**. **Install to game** lists the files it will copy and when each was saved, so check for old ones first. Reload the page after installing or restoring so it reads the installed files.

To install by hand instead, back up and replace `ChaosGate_Data/StreamingAssets/bundles/data_assets`, `ChaosGate_Data/StreamingAssets/bundles/manifest.dat`, and `ChaosGate_Data/level5` with the files from `Editor/out/`. Steam's **Verify integrity of game files** also restores the originals, along with any patched DLL.

## Raise the level cap

Choose **Levels**, set **Highest level** to a number from 10 to 20, then press the **Stage** button under it. This adds every missing level up to that number for the nine knight classes and the Dreadnought, continuing each class's XP, health and resilience pattern. Select a new level to change its numbers, then save and install as usual.

Level 9 needs 1,700 XP. Following the game's pattern, a knight needs 2,150 for level 10, 3,200 for level 12, 5,150 for level 15 and 9,400 for level 20, so lower the XP values if you want to reach the top in one campaign. At 2 perk points per level, level 18 pays for a whole 36-perk tree. Later levels only add health and resilience. Recruits and reward knights still arrive at level 9 or lower.

Assassins stay at level 9, because their skill screen has exactly nine level slots. Higher levels haven't been tested in-game yet, so use a spare campaign save. Once a knight reaches level 10, keep the new levels installed for that save.

## Constants

**Constants** lists the game's `Constants` table. The 17 values the game's code reads come first. The other 72 are folded away under **72 settings that do nothing**, because changing them has no effect.

## Game code patches

**Patches** builds a copy of `GameAssembly.dll` with exactly the ticked patches. When the panel opens, the boxes show what the installed game already has, so you can add or remove one patch and keep the others.

- **Shared special equipment.** Multiple knights can equip the same special weapon or armour. *Confirmed in-game.*
- **Skip the equipment transfer prompt.** Assigns the item without the confirmation. Needs shared equipment. Not yet confirmed in-game.
- **Two-row combat ability bar.** The battle bar has room for 14 ability buttons. This patch adds 14 more buttons to both battle HUDs in `resources.assets`, and changes the layout code so buttons after the 14th wrap into a centred row above. Units with 14 or fewer abilities look the same as before. Not yet confirmed in-game.
- **Perk points per level.** Set how many points each level gives, from 1 to 10. The game gives 2. It applies to knights and Dreadnoughts, and counts the levels they already have. A normal tree has 36 perks to buy, so 4 points fill it by level 9. Assassins keep their own numbers, because their screen works out the level from the perks they own. Not yet confirmed in-game.

1. Open **Patches**, tick the patches you want, and click **Build patched files**. The editor checks for Steam build `0706ef9` and writes `Editor/out/GameAssembly.dll`, plus `Editor/out/resources.assets` (about 470 MB) for the two-row bar.
2. Close the game and choose **Install to game**. The first install keeps a backup of each original in `Editor/backups/`.
3. To test the two-row bar, select a knight with more than 14 abilities in battle. Check that the second row doesn't cover other HUD elements and that a controller can move between rows.

To undo, close the game and choose **Paths → Restore originals**, or build again with the patch unticked and install. Removing only the DLL patch leaves the extra buttons unused unless a unit has more than 14 abilities. Steam's **Verify integrity of game files** or a game update also replaces the patched files.

## Troubleshooting

- **Blank editor or missing assets.** Start through the launcher and open the printed HTTP address. Opening `index.html` directly cannot load the local catalog.
- **Game folder rejected.** Choose the folder containing `ChaosGate_Data`, or point directly to its `StreamingAssets/bundles` folder. Check that `data_assets` and `localization/english` are present.
- **Browser address changed.** If another program uses port 8765, the editor picks an available port. Use the address printed in the launcher window.
- **Unsupported DLL build.** The patch generator expects build `0706ef9` with the known DLL contents, either unpatched or with patches from this editor. Asset editing uses the installed bundles independently of DLL patch generation.
- **A staged edit disappeared.** Save or download the bundle before closing or refreshing the tab.
- **A cloned asset doesn't load in-game.** Check that `manifest.dat` was installed along with `data_assets`. `Player.log` reports `no asset path info found` for missing entries.
- **Tree layout is missing.** The panel needs `ChaosGate_Data/level5` from build `0706ef9`. **Paths** shows the scene the editor found, or the reason it couldn't read one.

## License

The editor source is licensed under [GNU GPL version 2.0 only](LICENSE). Bundled dependencies and runtimes retain their upstream licenses. The archive contains the tool and runtime. It reads the game files from your installation.

## Build the release archives

From a development copy with the Linux UnityPy vendor directory, run the packaging script with the Windows x64 CPython 3.14 embeddable ZIP, the matching Windows x64 UnityPy dependency wheels, and the x86-64 GNU/Linux CPython 3.14 install-only runtime tarball. The release uses CPython 3.14.10.

```sh
python3 Editor/build_release.py --windows-runtime /path/to/python-embed.zip \
  --windows-wheels /path/to/wheels --linux-runtime /path/to/python-install-only.tar.gz
```

The Windows runtime comes from [Python.org](https://www.python.org/downloads/release/python-31410/). The Linux runtime comes from [python-build-standalone](https://github.com/astral-sh/python-build-standalone/releases/tag/20261110). Keep the upstream license files in both packages. The build script writes ZIPs and SHA-256 checksums under `dist/`.

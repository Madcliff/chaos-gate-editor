# Chaos Gate Asset Editor

A local modding editor for Warhammer 40,000: Chaos Gate – Daemonhunters.

Download a standalone ZIP for Windows x64 or Linux x86-64 from [Releases](../../releases). Both bundles include Python and UnityPy.

- **Windows:** Extract the ZIP and double-click `Editor/Start-Editor.cmd`.
- **Linux:** Extract the ZIP and run `sh Editor/start-editor.sh --add-to-menu` once, then click **Chaos Gate Asset Editor** in your application menu. You can also run `sh Editor/start-editor.sh` in a terminal.

See [the user guide](Editor/README.md) for choosing a game folder, editing perks and abilities, adding perks to the knight skill trees, compacting the trees, raising the level cap, installing and reverting changes, and the game code patches (shared equipment, the two-row combat ability bar and perk points per level). [Game internals](Editor/docs/game-internals.md) documents how the game stores this data.

The editor source is licensed under [GPL-2.0-only](LICENSE).

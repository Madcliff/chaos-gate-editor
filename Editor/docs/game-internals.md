# Chaos Gate – Daemonhunters internals

Notes on how the game stores classes, skill trees, abilities and weapons, gathered while building the editor. Everything here applies to Steam build `0706ef9` (`version.txt`), a Unity 2021.3.6f1 IL2CPP build.

Each fact is marked:

- **Confirmed in-game** – tested by launching the game.
- **Verified in files** – checked against the game files, but not observed in-game.
- **Inferred** – a reasonable reading that hasn't been tested.

## Files

All paths are relative to the `ChaosGate` install folder.

| File | What it holds |
|---|---|
| `ChaosGate_Data/StreamingAssets/bundles/data_assets` | Gameplay data: classes, perks, abilities, upgrades, weapons, status effects and more. About 5,500 MonoBehaviour assets. |
| `ChaosGate_Data/StreamingAssets/bundles/manifest.dat` | JSON index that maps asset paths to bundles. |
| `ChaosGate_Data/StreamingAssets/bundles/localization/english` | English text tables. |
| `ChaosGate_Data/level5` | Scene with the promotion and Commune screens, including every knight skill-tree button. |
| `GameAssembly.dll` | Compiled game code (IL2CPP). |
| `ChaosGate_Data/il2cpp_data/Metadata/global-metadata.dat` | Class, field and method names for the compiled code (metadata version 29). |

The Unity log is at `…/compatdata/1611910/pfx/drive_c/users/steamuser/AppData/LocalLow/Complex Games Inc_/GreyKnights/Player.log` on Linux/Proton. On Windows, it's in `%USERPROFILE%\AppData\LocalLow\Complex Games Inc_\GreyKnights\`. Asset lookup failures and exceptions appear there.

## data_assets bundle

*Verified in files.* `data_assets` is an uncompressed UnityFS bundle with type trees, so UnityPy can read and write every asset field by name. Bundle container paths are lowercase, such as `assets/assetbundles/dataassets/classperks/librarian_psychicshriek.asset`. Each asset's `m_Name` and `id` match its file name.

*Confirmed in-game.* A bundle re-saved by UnityPy with `packer="original"` loads correctly. The editor's v0.2.0 output was installed when the extra Librarian perk appeared.

### PathIDs are 64-bit

Asset references use 64-bit PathIDs such as `-1562094628324899010`, which exceed what a JavaScript number or a double can store exactly. The online Unity editor rounded `-1562094628324899010` to `…012` in `ForceStrike_Stun_2`, which broke that asset's script reference. Keep PathIDs as integers or decimal strings in any tooling.

### Main asset types

| Script | Count | Key fields and links |
|---|---|---|
| `ClassData` | 89 | `perks` (PPtrs to default perks), `abilities`, `archetype`, `OtherData` (`isBaseClass`) |
| `ClassPerksData` | 462 | `id`, `ownerClass` (PPtr to ClassData), `prerequisites` (perk ID keys), `abilities` and `upgrades` (ID keys granted), `allowedWeaponClasses`, `allowedArmourClasses` |
| `ActiveAbilityData` | 402 | Costs, range, damage, `instantEffects`, `statusEffects`, `psyAbility`, localisation keys |
| `PassiveAbilityData` / `AutoAbilityData` | 408 / 104 | Like active abilities, without activation |
| `AbilityUpgradeData` | 442 | `baseAbilities` (keys of abilities it modifies), added effects, damage bonuses |
| `WeaponData` | 406 | `equipmentClass` (PPtr to WeaponClassData), `tier`, `purchaseCost`, `equipmentSlots` (granted attack abilities), stats, `OtherData` (`RequiredPurchaseUnlock`) |
| `WeaponClassData` | 118 | Weapon family, such as `WC_PowerFist` |

Most cross-references are by ID string (`{"key": "SomeId"}`), not PPtr. *Verified in files:* no master list of weapons, perks or abilities exists in `data_assets`. *Inferred:* the game finds assets by path.

### Knight skill trees

*Verified in files.* Each of the 10 knight classes has 37 `ClassPerksData` entries: one default perk with no prerequisites, listed in `ClassData.perks` and granted automatically, plus 36 perks that each have a tree button. The tree is the graph formed by `prerequisites`. Assassins have 18–21 perks and use a separate system (`AssassinLevelPerkConfig`), which hasn't been investigated.

## manifest.dat and asset lookup

*Verified in files.* `manifest.dat` is compact JSON: `{"bundleInfos": [...], "defaultVariant": "", "version": "1.…"}`. The `data_assets` row lists every asset path in original case, such as `Assets/AssetBundles/DataAssets/ClassPerks/Librarian_PsychicShriek.asset`, along with `hash`, `crc` and `fileSize`.

*Confirmed in-game.* The game builds a lookup path from an asset's ID, for example `AssetBundles/DataAssets/ClassPerks/<id>.asset`, and resolves it through `manifest.dat`. An asset that exists in `data_assets` but is missing from the manifest fails. `Player.log` shows `no asset path info found for path: …` and `missing bundle for: …`, followed by a `NullReferenceException` in `KnightClassPerkQuadrant.OnPerkDisplaySelected`. **Every cloned asset needs a manifest entry.** Since v0.3.0, the editor adds one for each cloned asset, and for any earlier clone that lacks one. Its **Pending output** panel lists the entries before you save.

*Verified in files.* A new entry is the asset's ID plus `.asset`, under the folder spelling the manifest already uses for that asset type, such as `Assets/AssetBundles/DataAssets/ClassPerks/TechMarine_MyPerk.asset`. Bundle container paths are lowercase, but manifest paths keep the original case. *Confirmed in-game* for one perk (`Librarian_PsychicShriek_01`), inserted next to another `ClassPerks` path. The editor inserts after the first path in the same folder. *Inferred:* the position in the list doesn't matter, because the game looks paths up by name.

*Confirmed in-game.* The `hash`, `crc` and `fileSize` values aren't checked. A modified `data_assets` loads with the original values.

## Skill-tree scene (level5)

*Verified in files* unless marked. The scene MonoBehaviours here have no type trees. The layouts below come from `global-metadata.dat` field lists and were checked against all 180 branch panels and 20 trees in the scene.

### Two copies of every tree

Each knight class tree exists twice, once under `ConfigureUnitUI_Flat` and once under `ConfigureDreadnoughtUI_Flat`, both reached through `…/AbilitiesUI_Flat/Anim_Root/2D_Assets/MOUNT_AbilityPlates/AbilityTree_<Class>`. A change must be made in both copies.

### Hierarchy

```
AbilityTree_<Class>            UnitAbilityTree (script 1:1695)
├── SPT_AbilityPlate, UnitButton
└── Mounts_TopL … Mounts_BotR  9 branch groups, each with KnightClassPerkQuadrant (script 1:3225)
    ├── XX_MountN              Transform with the button position
    │   └── <perk id>          button GameObject with KnightClassPerkDisplay (script 1:302)
    │       └── 4 children     frames and icons (SpriteRenderers, Animations, collider)
    └── QuadrantSelect_NN      branch selector
```

Script references are PPtrs into external file 1, `globalgamemanagers.assets`. A button subtree has about 141 objects: Transforms, GameObjects, SpriteRenderers, 4 MonoBehaviours, Animations, a Rigidbody and a BoxCollider. Only three objects outside a subtree point into it: the parent group's `m_Children`, the branch panel's entry, and the tree's `perkDisplays` list.

### Positions

Positions are local to the parent, in world units. Branch groups sit at x ∈ {−2.9, 0, 2.9} and y ∈ {2.89, 0, −2.92}. Buttons sit about 0.96–1.0 apart (1.125 in the centre diamond). Relative to the tree root, buttons fall on a 7×7 grid: x ∈ {−2.9, −1.94, −0.98, 0, 0.98, 1.94, 2.9} and y ∈ {2.89, 1.93, 1.0, 0, −1.0, −1.92, −2.92}. Each class uses 36 of the 49 cells. The centre cell holds the middle branch selector, so 12 cells are free.

*Confirmed in-game.* A button placed off its branch's area still belongs to that branch's panel. A test Librarian perk placed at (1.01, −1.92) was parented to `Mounts_BotR` and showed in the Shriek Discipline panel. A button placed almost on top of another one wasn't visible.

### MonoBehaviour layouts

Every MonoBehaviour starts with `m_GameObject` (PPtr, 12 bytes), `m_Enabled` (4), `m_Script` (PPtr, 12) and `m_Name` (string, empty here), so fields begin at byte 32. Strings are a uint32 length followed by UTF-8 bytes, padded to 4 bytes. Booleans take 4 bytes each.

**UnitAbilityTree**: `perkDisplays` (array of PPtr<KnightClassPerkDisplay>, 36 per vanilla tree), `classButton` (PPtr). `perkToPerkDisplay` is a runtime dictionary and isn't serialised. *Confirmed in-game:* a button missing from `perkDisplays` doesn't appear.

**KnightClassPerkQuadrant** (branch panel): `title` (string, a localisation key such as `ABILITIESUI_Librarian_PerkGroupTitle_ShriekDiscipline`), `perkEntries` (array of KnightClassPerkQuadrantEntry). `selectedPerk` and `quadSelectBacker` aren't serialised.

**KnightClassPerkQuadrantEntry**, 76 bytes when all strings are empty:

| Field | Type |
|---|---|
| `displayType` | string, such as `Melee`, `ForceStrike`, `Ranged` or empty |
| `detailDisplayType` | string |
| `headerKey` | string, a section header such as `ABILITIESUI_PassiveAbility` |
| `baseEquipmentClassRef` | `{key: string}` |
| `baseAbility` | PPtr, usually to an external asset |
| `basePerk` | PPtr<KnightClassPerkDisplay>; 0 for header-only entries |
| `useAbilityAsDetail`, `doNotUseAppends` | bool, bool |
| `basePerkDisplayIcon`, `basePerkDisplayIconBacker` | PPtr, PPtr (external files) |
| `useAllLargeFrame` | bool |

**KnightClassPerkDisplay** (button): the first field `perk` is a `{key: string}` holding the perk ID. The remaining fields cover detail panels, the unowned, owned, locked and proposed-gain object lists, icons, button, knight and main UI.

## Adding a skill-tree perk

*Confirmed in-game* for display only, from the Librarian test on 2026-11-20. An extra perk appears in a tree when all of these are in place:

1. A `ClassPerksData` asset in `data_assets` with `ownerClass` set to the class and `prerequisites` linking it into the tree.
2. Its path in the `data_assets` row of `manifest.dat`.
3. In **both** scene copies: a cloned button subtree (perk ID string replaced, all internal PPtrs remapped), parented under a branch group at a free position. The button also needs an entry in that group's `perkEntries` and a place in the tree's `perkDisplays`.

The editor's **Tree layout** panel does steps 2 and 3 for you. Still not tested: spending a point to unlock an added perk, keeping it after saving and reloading, and whether the screens cope with more points than usual. Perk rules are under **Levels and perk points** below.

## Levels and perk points

*Verified in files* (code read from `GameAssembly.dll`, not observed in-game).

- **Level cap.** The game loads `KnightLevels/<Class>_<level + 1>`, and a character is at the maximum when that asset doesn't exist. *Inferred:* adding the asset and its manifest entry raises the cap. The editor's **Levels** view does both. New recruits are generated at level 9 at most, because `KnightSeriesGenerator.MakeKnightAtRank` rejects anything higher.
- **How far the cap can go.** *Read in the code, not tested in-game.* No limit was found for knights or Dreadnoughts. The XP methods step through levels until an asset is missing, the level texts seen are plain numbers, and health is drawn as a proportion of the maximum. Level checks in deeds, events and salvage are minimums or "above 8" tests, so high levels pass them. Nothing found creates a recruit from the player's own level. Reward knights roll levels 2 to 7. The game's own files hold `GarranCrowe_20` and `KaldorDraigo_66`. The editor stops at 20. With 2 points per level, level 18 pays for all 36 perks. The knight XP pattern gives 2150 at level 10, 3200 at 12, 5150 at 15, 7550 at 18 and 9400 at 20.
- **Assassins stop at level 9.** `AssassinAbilitiesUI` in `level5` has a list of exactly 9 `AssassinLevelPerkConfig` entries and looks up entry `level − 1`, so level 10 would be out of range.
- **Perk points.** Every character earns 2 points per level, set in code. `TroopState.GetNumAbilityPointsToGain` (VA `0x180e3de30`) adds them up. The method that returns 2 (VA `0x180540990`) is shared by 84 methods, so it must not be patched. Only the assassin screen asks for the display version of the count.
- **Buying a perk.** The perk's `ownerClass` must match and any one prerequisite must be owned. A perk with no prerequisites can always be bought and doesn't count as a spent point. There is no level requirement: `GetPerksForClassAtLevel` ignores its level argument.
- **Finding perks.** The game loads the whole `ClassPerks` folder and filters by `ownerClass`.

## Armour

Worked out from the code, the game's help text and the data. Not tested in-game.

- Each point stops 1 damage before health is lost. No percentage, no cap.
- Armour lost to ordinary hits returns at the start of the unit's turn. Armour Break lowers it for the rest of the battle. Armour Pierce skips it.
- Values: `armour` on `Enemies` and `KnightLevels`; `ARMOUR=n` in `statModifiersStr` on abilities, status effects and upgrades. Armour items have no number of their own: their slots point at `WeaponBonuses` entries such as `armour_1`.
- Armour Break is the first number of an `ArmourBreak` instant effect. Armour Pierce is `ignoreArmour` on a weapon, ability or upgrade, or `IGNORE_ARMOUR=1` / `RANGED_IGNORE_ARMOUR=1`.
- `ArmourManager.TakeDamage` is inside the copy protection, so changing the rule itself is not a simple patch. Changing values is safe.

## Constants asset

*Verified in files.* Only 17 of the 89 values in `Constants` have any effect. Cover percentages, starting currencies and recruit cost are among the 72 that do nothing.

## Localisation keys

*Verified in files.* The text tables in `localization/english` map keys to strings.

| Asset | Keys |
|---|---|
| Perk | `CLASS_PERK_<id>_Title`, `_SubTitle`, `_Description` |
| Ability | `ABILITY_NAME_<id>`, `ABILITY_DESC_<id>`, `ABILITY_SUBTITLE_*` |
| Ability upgrade | `ABILITY_UPGRADE_DESC_<id>` |
| Weapon | `EQUIPMENT_<id>` |
| Branch panel | `ABILITIESUI_<Class>_PerkGroupTitle_<Branch>` |

*Confirmed in-game.* A cloned perk with no `CLASS_PERK_<id>_SubTitle` row shows the raw key in the details panel.

### Tree scale

*Verified in files.* Every transform from `AbilityTree_<Class>` up to `ConfigureUnitUI_Flat` has scale 1, apart from `MOUNT_AbilityPlates` (1.06). The groups (`Mounts_*`) also have scale 1. Each perk mount has scale (1.2, 1.2, 1), and the button below it has scale 1. Grid cells are about 0.96 apart. A button's children are `SPT_AbilityUI_Backer`, `Base`, `Select` and `Touch`. The tree root's children are `SPT_AbilityPlate` (the background plate), `UnitButton` (the class button in the centre) and the nine groups. There are no separate line objects between perks. *Not yet known:* whether the plate artwork shows the 7×7 layout.

*Verified in files, not yet tested in-game.* A 0.75 compact `level5` was installed on 2026-12-07. The backup of the previous `level5`, the Codex Librarian expansion, is in `Editor/backups/`. The editor's **Compact skill trees** option sets the scale of every `AbilityTree_<Class>` root (all 20 trees) to `s`, 0.75 by default, in x and y. It then multiplies each `SPT_AbilityPlate` scale by `old / s`, so the plate stays the same size on screen. The root's local position is (0, 0, 0), so the tree shrinks about its centre. A ring one cell outside the grid (x ±3.86, y 3.85 / −3.88 in tree space) then sits inside the area of the old 7×7 grid. Ring cells use the nearest branch group, like other placements. The editor reads the installed scale back from the root transform.

## Combat ability bar

*Verified in files* (code read from `GameAssembly.dll`, not observed in-game). The battle HUD's row of ability buttons belongs to `CombatHUDAbilitiesPanel` (MonoScript 6040 in `globalgamemanagers.assets`). Each button is a `CombatHUDAbilityDisplay` (MonoScript 5720) with `iconSetters`, `myAbility`, `myButton` and `litanyDisplay`.

Relevant serialised fields of `CombatHUDAbilitiesPanel`:

| Field | Object offset | Meaning |
|---|---|---|
| `abilityButtonMount` | 0xb0 | Transform at the centre of the row |
| `spaceBetweenEntries` | 0xb8 | float, horizontal distance between buttons |
| `abilityEntries` | 0xc0 | list of pre-made `CombatHUDAbilityDisplay` buttons |

`CombatHUDAbilitiesPanel.SetCharacter` (VA 0x1804c1d20, file offset 0x4c0b20) lays out the buttons for the selected unit's `n` abilities:

1. `offset = (n / 2) × space`, minus `space × 0.5` when `n` is even (integer division, constant 0.5 at VA 0x182c46520).
2. `start = abilityButtonMount.position − (offset, 0, 0)`.
3. For each entry `i` in `abilityEntries`: if `i < n`, activate it, set its world position to `(start.x + i × space, start.y, start.z)` and call `SetAbility(abilities[i])`. Otherwise, deactivate it.

The bar is a single centred row, and the game never creates buttons. *Inferred:* a unit with more abilities than `abilityEntries` has buttons doesn't show the extras.

*Verified in files.* The panel is in `ChaosGate_Data/resources.assets`, in two prefabs: `CombatUI_Flat` (PathID 338464) and the Khorne-themed `CombatUI_Khorne_Flat` (337111). In both, the path to the panel is `…/BotM/AnimOffset/DoubleAnimOffset/TripleAnimOffset`. Each has 14 `CombatUI_AbilityItem` buttons under `MOUNT_AbilityItems`, with `spaceBetweenEntries = 0.7`. Each knight class gains 6–8 visible active abilities from perks (8 for the Chaplain), on top of its weapon attacks and wargear.

*Verified in files.* Other details of the bar:

- **Panel layout.** Serialised `CombatHUDAbilitiesPanel` data is 556 bytes. After the 32-byte MonoBehaviour header come 16 PPtrs (`hudAnimator` … `tripleStatRoot`), the three cost-display lists, `abilityButtonMount`, `spaceBetweenEntries` and the `abilityEntries` list (at byte 324). Five PPtrs follow (`characterDisplay`, `warpSurgeDisplay`, `confirmStratagemButton`, `confirmStratagemButtonText` and `stratagemDescriptionText`). `currentStratagem` and `dontReselectTarget` aren't serialised.
- **Buttons.** Each `CombatUI_AbilityItem` is a hierarchy of 88 objects (GameObjects, Transforms, MonoBehaviours, a BoxCollider and a Rigidbody). Every button starts inactive, and `SetCharacter` activates it.
- **Controller navigation.** The panel's `navigationMap` is a `UIAutoButtonNavigationMap` (MonoScript 2192). After `tolerance`, `defaultButton`, `actionClickButton` and two bools, its `navigationButtons` list (at byte 68) holds each button's Button component (script 1142), followed by `useCycleActions`. *Inferred:* it picks the next button by position (`GetClosestButton`), so buttons in a second row should be reachable with up and down.
- **Layout code.** `SetCharacter` is the only panel method that reads `abilityButtonMount` or `spaceBetweenEntries`.

### Two-row bar patch

*Verified in files, not yet tested in-game.* The editor's **Two-row combat ability bar** patch was installed on 2026-12-06, along with shared equipment and the skipped prompt. The backups are in `Editor/backups/`. The patch has two parts:

1. **`resources.assets`:** in both prefabs, it clones the first button's 88-object hierarchy 14 times (named `CombatUI_AbilityItem (14)` … `(27)`). Each clone gets new PathIDs above the file's maximum, with internal pointers remapped. Each is added to `MOUNT_AbilityItems.m_Children`, `abilityEntries` and `navigationButtons`, which adds 2,464 objects.
2. **`GameAssembly.dll`:** the per-button position code at VA `0x1804c20c1`–`0x1804c20e4` (file `0x4c0ec1`) becomes a jump to a 134-byte code cave at VA `0x181838780` (file `0x1837580`). The cave is int3 padding between jump stubs in the main code section. The cave computes `row = i / 14` and `col = i % 14`, plus `rowCount = min(14, n − row × 14)`, then sets:
   - `x = start.x + ((n − rowCount) / 2 + col) × space`
   - `y = start.y + row × space × 1.0`

   It then jumps back. With 14 or fewer abilities, this gives the original positions. The row width (14) and the row-spacing factor (1.0) are stored at cave offsets `0x7a` and `0x82`.

`resources.assets` (467 MB, SerializedFile v22, no type trees for MonoBehaviours) is rewritten by appending. The header is 48 bytes, with big-endian `metadata_size` at 20, `file_size` at 24 and `data_offset` at 32. The object table is sorted by PathID, and its 24-byte rows hold `path_id`, a `byte_start` relative to `data_offset`, `byte_size` and the type index. The original data region is kept byte for byte. Edited and new objects go at the end, aligned to 8 bytes, and only the object table grows. A plain UnityPy `save()` reorders every object and changes about 246 MB of the file.

*Not yet known:* whether objects that the `ResourceManager` dependency list doesn't name load correctly when the prefab is instantiated. Unity normally loads objects from the same file on demand through their PPtrs.

## Code patches

*Verified in files.* The editor builds `GameAssembly.dll` from a list of patch sites, each with its original and patched bytes. It checks the build by hashing the DLL with every known site set back to its original bytes. So any mix of the editor's patches is accepted, and features can be switched on and off independently.

*Verified in files.* The method `KnightState.HandleEquipmentStealing` (token `0x0600b66b`) sits at file offset `0xfdbac0` in `GameAssembly.dll`, and patching it to return immediately allows shared special equipment. The equipment-transfer prompt branch is at `0x56b798`. `editor.py` checks the DLL hash before patching. *Confirmed in-game:* with the patch, the other knight keeps the item. The prompt bypass is untested.

*Verified in files, and the machine code was run on its own outside the game. Not tested in-game.* **Perk points per level** replaces the 47 bytes at VA `0x180e3dec0` (file `0xe3ccc0`) inside `TroopState.GetNumAbilityPointsToGain`, which no other method shares. The original asks a virtual method for the points of each level. The new code compares the class's display method (vtable `0x388`) with `TroopState.get_AbilityPointsToDisplayPerLevel` (VA `0x180e3feb0`), which only assassins override. Knights and Dreadnoughts get the new number, and assassins keep 2, or 1 for display. Assassins must be left alone because `AssassinAbilitiesUI.get_PerksLevel` works out the level by subtracting each level's points from the number of owned perks.

Useful code addresses (virtual address / file offset): `UnitAbilityTree.Initialize` 0x180556420 / 0x555220; `UnitAbilitiesUI.DisplayPerkQuadrant` 0x180552f10 / 0x551d10; `ClassPerksData.GetPerksForClass` 0x180b46740 / 0xb45540; `ClassPerksData.GetPerksForClassAtLevel` 0x180b465e0 / 0xb453e0.

## Save files

*Verified in files* by decoding a real save. A `.gksave` file has three lines: a plain JSON header (version, timestamp, location, difficulty and more), the campaign state, and the battle state, which is empty outside a battle. Lines 2 and 3 are JSON whose UTF-16 bytes have their two halves swapped, written out as UTF-8. To decode one, read the line as UTF-8, encode it as UTF-16 LE, swap the halves of each byte, and decode it as UTF-16 LE. The `0xC3` and `0xC2` bytes that `translate.pl` treats as markers are UTF-8 lead bytes. Saves store a typed record tree (`typeName` such as `GreyKnights.PlayerState`).

## Tooling notes

- Decimal fields are 32-bit floats. A value such as 0.1 reads back as 0.10000000149, so round to 32 bits before comparing.
- UnityPy's `ObjectReader.get_raw_data()` and `read_typetree()` return the original file contents even after `set_raw_data()` or `save_typetree()`. Read edited objects from `obj.data` or your own cache.
- Each scene button is identified by its perk ID string, so clone IDs must use only letters, digits and underscores, and match `m_Name`.

## Settings outside the bundles

*Verified in files, not tested in-game.*

- **`resources.assets` holds settings too.** Mission rules (`MissionConfig`), seed counts, Warp Surge lists and starting states are there, without type descriptions.
- **It also holds unused copies of 967 bundle assets.** Editing a copy does nothing if the game loads that asset from a bundle.
- **Enemy AI is in the `units` bundles**, as `AIBrain` and `BrainWeights` assets with plain number weights.
- **Icons are found by name.** Talents, augmetics, weapons, armour, wargear and status effects load `UI/IconSets/...` plus their ID, so a new ID needs a picture with that name. Abilities hold a direct link instead.
- **Skill tree buttons are placed by hand.** Each holds its perk ID. Talents and augmetics are lists that grow by themselves.
- **The turn limits in `MissionConfig` belong to the speed Glorious Deed.** They don't end the mission.

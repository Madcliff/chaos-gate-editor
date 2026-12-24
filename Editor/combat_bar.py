# SPDX-License-Identifier: GPL-2.0-only
"""Two-row combat ability bar for Steam build 0706ef9.

The battle HUD's CombatHUDAbilitiesPanel lays out pre-made ability buttons
(abilityEntries) in one centred row and never creates new ones. Both HUD
prefabs in resources.assets (CombatUI_Flat and CombatUI_Khorne_Flat) have 14.

This module
* clones the first button's hierarchy until the panel has ``SLOTS`` buttons,
  adding each clone to the panel and to the controller navigation map, and
* provides a GameAssembly.dll patch that wraps SetCharacter's layout after
  ``ROW_WIDTH`` buttons into a centred row above.

resources.assets is rewritten by appending: every original byte of the data
region stays where it was, new and edited objects go at the end, and only the
object table grows. MonoBehaviours here have no type trees, so their layouts
come from the IL2CPP field metadata and are validated on load.
"""
import struct

import UnityPy

PANEL_SCRIPT = 6040    # CombatHUDAbilitiesPanel, MonoScript PathID in globalgamemanagers.assets
DISPLAY_SCRIPT = 5720  # CombatHUDAbilityDisplay
NAV_SCRIPT = 2192      # UIAutoButtonNavigationMap
FIELDS_OFFSET = 32     # after m_GameObject, m_Enabled, m_Script, empty m_Name
ROW_WIDTH = 14
SLOTS = 28
HEADER_SIZE = 48       # SerializedFile v22 header
TABLE_ENTRY = 24       # path_id i64, byte_start i64, byte_size u32, type index i32

# ----- GameAssembly.dll patch ------------------------------------------------
# CombatHUDAbilitiesPanel.SetCharacter computes each button's position at
# VA 0x1804c20c1..0x1804c20e4: x = start.x + i * space, y = start.y, z = start.z.
# The patch jumps to a code cave that uses row = i / 14, col = i % 14 and centres
# each row: x = start.x + ((n - rowCount) / 2 + col) * space,
# y = start.y + row * space * ROW_SCALE. With n <= 14 this equals the original.
LAYOUT_OFFSET = 0x4C0EC1
LAYOUT_ORIGINAL = bytes.fromhex(
    "660f6ec3" "0f28ce" "0f5bc0" "410f28d1" "f30f58cf" "f30f5987b8000000" "f30f58d7" "f3410f58c0")
CAVE_OFFSET = 0x1837580  # int3 padding between jump stubs in the main code section
CAVE_VA = 0x181838780
LAYOUT_VA = 0x1804C20C1
RESUME_VA = 0x1804C20E4
_CAVE = bytearray.fromhex(
    "4989c0"                # mov r8, rax          ; keep the Transform
    "8b4d18"                # mov ecx, [rbp+0x18]  ; n = abilities.Count
    "89d8"                  # mov eax, ebx         ; i
    "31d2"                  # xor edx, edx
    "448b0d69000000"        # mov r9d, [width]
    "41f7f1"                # div r9d              ; eax = row, edx = col
    "4189c2" "4189d3"       # mov r10d, eax ; mov r11d, edx
    "410fafc1"              # imul eax, r9d
    "89ca" "29c2"           # edx = n - row * width
    "4439ca" "410f4fd1"     # rowCount = min(edx, width)
    "29d1"                  # ecx = n - rowCount
    "f30f2ac1"              # cvtsi2ss xmm0, ecx
    "f30f590547000000"      # mulss xmm0, [half]
    "f3410f2adb"            # cvtsi2ss xmm3, r11d
    "f30f58c3"              # addss xmm0, xmm3
    "f30f5987b8000000"      # mulss xmm0, [rdi+0xb8]  ; spaceBetweenEntries
    "f3410f58c0"            # addss xmm0, xmm8        ; start.x
    "f3410f2aca"            # cvtsi2ss xmm1, r10d
    "f30f598fb8000000"      # mulss xmm1, [rdi+0xb8]
    "f30f590d20000000"      # mulss xmm1, [rowscale]
    "f30f58ce" "f30f58cf"   # xmm1 += start.y, + 0
    "410f28d1" "f30f58d7"   # xmm2 = start.z + 0
    "4c89c0"                # mov rax, r8
    "e900000000"            # jmp back
    "0e000000"              # width = 14
    "0000003f"              # half = 0.5
    "0000803f"              # rowscale = 1.0
)
struct.pack_into("<i", _CAVE, 0x76, RESUME_VA - (CAVE_VA + 0x7A))
CAVE = bytes(_CAVE)
_JUMP = b"\xe9" + struct.pack("<i", CAVE_VA - (LAYOUT_VA + 5))
LAYOUT_PATCHED = _JUMP + b"\x90" * (len(LAYOUT_ORIGINAL) - len(_JUMP))

# (file offset, original bytes, patched bytes)
DLL_SITES = (
    (LAYOUT_OFFSET, LAYOUT_ORIGINAL, LAYOUT_PATCHED),
    (CAVE_OFFSET, b"\xcc" * len(CAVE), CAVE),
)


# ----- resources.assets -------------------------------------------------------

def _pointer(pid):
    return struct.pack("<iq", 0, pid)


def _pointer_list(raw, offset):
    count, = struct.unpack_from("<I", raw, offset)
    if count > (len(raw) - offset - 4) // 12:
        raise ValueError("Unexpected HUD layout")
    items = [struct.unpack_from("<iq", raw, offset + 4 + 12 * k) for k in range(count)]
    return items, offset + 4 + 12 * count


def parse_panel(raw):
    """Return (entries offset, entry PathIDs, navigationMap PathID) for a CombatHUDAbilitiesPanel."""
    offset = FIELDS_OFFSET + 16 * 12  # hudAnimator … tripleStatRoot
    for _ in range(3):                # first/second/thirdCostDisplays
        _, offset = _pointer_list(raw, offset)
    offset += 12 + 4                  # abilityButtonMount, spaceBetweenEntries
    entries, end = _pointer_list(raw, offset)
    # characterDisplay, warpSurgeDisplay, confirmStratagemButton(+Text), stratagemDescriptionText
    if end + 5 * 12 != len(raw) or any(f for f, _ in entries):
        raise ValueError("Ability bar layout does not match build 0706ef9")
    nav_file, nav = struct.unpack_from("<iq", raw, FIELDS_OFFSET + 12)
    if nav_file:
        raise ValueError("Unexpected navigation map reference")
    return offset, [pid for _, pid in entries], nav


def parse_nav(raw):
    """Return (navigationButtons offset, button PathIDs) for a UIAutoButtonNavigationMap."""
    offset = FIELDS_OFFSET + 4 + 12 + 12 + 4 + 4  # tolerance, two buttons, two bools
    buttons, end = _pointer_list(raw, offset)
    if end + 4 != len(raw) or any(f for f, _ in buttons):
        raise ValueError("Navigation map layout does not match build 0706ef9")
    return offset, [pid for _, pid in buttons]


def _append_pointers(raw, offset, pids):
    count, = struct.unpack_from("<I", raw, offset)
    end = offset + 4 + 12 * count
    return (raw[:offset] + struct.pack("<I", count + len(pids)) + raw[offset + 4:end]
            + b"".join(_pointer(p) for p in pids) + raw[end:])


def _rename_game_object(raw, name):
    count, = struct.unpack_from("<I", raw, 0)
    offset = 4 + 12 * count + 4  # m_Component, m_Layer
    length, = struct.unpack_from("<I", raw, offset)
    end = offset + 4 + length + (-length % 4)
    data = name.encode()
    return raw[:offset] + struct.pack("<I", len(data)) + data + b"\0" * (-len(data) % 4) + raw[end:]


class ResourceFile:
    def __init__(self, source):
        self.source = source if isinstance(source, bytes) else source.read_bytes()
        self.env = UnityPy.load(self.source)
        self.file = next(iter(self.env.files.values()))
        self.objects = self.file.objects
        externals = [e.path.lower() for e in self.file.externals]
        self.scripts_file = next((i + 1 for i, path in enumerate(externals)
                                  if path.endswith("globalgamemanagers.assets")), None)
        if self.scripts_file is None or self.file.header.version != 22:
            raise ValueError("resources.assets does not match build 0706ef9")
        self.edited = {}  # PathID -> raw bytes (existing objects)
        self.added = {}   # PathID -> (template PathID, raw bytes)
        self.panels = []
        for pid, obj in self.objects.items():
            if obj.type.name == "MonoBehaviour" and self._script(pid) == PANEL_SCRIPT:
                self.panels.append(pid)
        if not self.panels:
            raise ValueError("No combat ability bar was found in resources.assets")

    def _raw(self, pid):
        if pid in self.edited:
            return self.edited[pid]
        if pid in self.added:
            return self.added[pid][1]
        return self.objects[pid].get_raw_data()

    def _script(self, pid):
        raw = self._raw(pid)
        if len(raw) < 28:
            return None
        file_id, script = struct.unpack_from("<iq", raw, 16)
        return script if file_id == self.scripts_file else None

    def _typetree(self, pid):
        return self.objects[pid].read_typetree()

    def slot_counts(self):
        return {pid: len(parse_panel(self._raw(pid))[1]) for pid in self.panels}

    def _collect(self, transform, ids):
        data = self._typetree(transform)
        game_object = data["m_GameObject"]["m_PathID"]
        ids.update((transform, game_object))
        ids.update(c["component"]["m_PathID"] for c in self._typetree(game_object)["m_Component"])
        for child in data["m_Children"]:
            if child["m_FileID"]:
                raise ValueError("Unexpected external child transform")
            self._collect(child["m_PathID"], ids)

    def expand(self, slots=SLOTS):
        """Clone ability buttons until every bar has ``slots`` of them."""
        next_id = max(self.objects) + 1
        for panel in self.panels:
            panel_raw = self._raw(panel)
            entries_offset, entries, nav = parse_panel(panel_raw)
            if len(entries) >= slots:
                continue
            if self._script(nav) != NAV_SCRIPT:
                raise ValueError("Unexpected ability bar navigation map")
            nav_raw = self._raw(nav)
            nav_offset, nav_buttons = parse_nav(nav_raw)
            template = entries[0]
            if self._script(template) != DISPLAY_SCRIPT:
                raise ValueError("Unexpected ability button script")
            root_object = struct.unpack_from("<q", self._raw(template), 4)[0]
            root = self._typetree(root_object)["m_Component"][0]["component"]["m_PathID"]
            base_name = self._typetree(root_object)["m_Name"]
            ids = set()
            self._collect(root, ids)
            nav_button = [b for b in nav_buttons if b in ids]
            if len(nav_button) != 1:
                raise ValueError("Could not match the ability button to its navigation entry")
            mount = self._typetree(root)["m_Father"]["m_PathID"]
            new_entries, new_buttons, new_roots = [], [], []
            for index in range(len(entries), slots):
                mapping = {old: next_id + k for k, old in enumerate(sorted(ids))}
                next_id += len(ids)
                for old, new in mapping.items():
                    raw = bytearray(self._raw(old))
                    for offset in range(0, len(raw) - 11, 4):
                        file_id, pid = struct.unpack_from("<iq", raw, offset)
                        if file_id == 0 and pid in mapping:
                            raw[offset:offset + 12] = _pointer(mapping[pid])
                    if old == root_object:
                        raw = bytearray(_rename_game_object(bytes(raw), f"{base_name} ({index})"))
                    self.added[new] = (old, bytes(raw))
                new_entries.append(mapping[template])
                new_buttons.append(mapping[nav_button[0]])
                new_roots.append(mapping[root])
            self.edited[panel] = _append_pointers(panel_raw, entries_offset, new_entries)
            self.edited[nav] = _append_pointers(nav_raw, nav_offset, new_buttons)
            mount_raw = self._raw(mount)
            children, _ = _pointer_list(mount_raw, 12 + 16 + 12 + 12)
            if [p for _, p in children] != [c["m_PathID"] for c in self._typetree(mount)["m_Children"]]:
                raise ValueError("Unexpected ability button mount layout")
            self.edited[mount] = _append_pointers(mount_raw, 12 + 16 + 12 + 12, new_roots)
        return len(self.added)

    def save(self):
        """Return the file with edited and added objects appended to the data region."""
        if not self.edited and not self.added:
            return self.source
        src = self.source
        metadata_size, = struct.unpack_from(">I", src, 20)
        file_size, data_offset = struct.unpack_from(">QQ", src, 24)
        if file_size != len(src):
            raise ValueError("resources.assets size does not match its header")
        metadata = src[HEADER_SIZE:HEADER_SIZE + metadata_size]
        order = list(self.objects)
        first = self.objects[order[0]]
        needle = struct.pack("<qqIi", first.path_id, first.byte_start - data_offset, first.byte_size, first.type_id)
        start = metadata.find(needle)
        if start < 4 or metadata.count(needle) != 1:
            raise ValueError("Could not locate the object table")
        count_at = start - 4
        while count_at > 0 and struct.unpack_from("<i", metadata, count_at)[0] != len(order):
            count_at -= 1  # skip alignment padding
            if start - count_at > 8:
                raise ValueError("Could not locate the object table")
        table_end = start + TABLE_ENTRY * len(order)
        rows = {}
        for k, pid in enumerate(order):
            row = struct.unpack_from("<qqIi", metadata, start + TABLE_ENTRY * k)
            obj = self.objects[pid]
            if row != (pid, obj.byte_start - data_offset, obj.byte_size, obj.type_id):
                raise ValueError("Object table does not match UnityPy's reading")
            rows[pid] = list(row)
        tail = bytearray()
        data_end = len(src) - data_offset

        def place(raw):
            padding = -(data_end + len(tail)) % 8
            tail.extend(b"\0" * padding)
            position = data_end + len(tail)
            tail.extend(raw)
            return position

        for pid, raw in self.edited.items():
            rows[pid][1], rows[pid][2] = place(raw), len(raw)
        if self.added and min(self.added) <= max(rows):
            raise ValueError("New objects must use unused PathIDs")
        for pid in sorted(self.added):
            template, raw = self.added[pid]
            rows[pid] = [pid, place(raw), len(raw), rows[template][3]]
        table = b"".join(struct.pack("<qqIi", *rows[pid]) for pid in sorted(rows))
        new_metadata = (metadata[:count_at] + struct.pack("<i", len(rows)) + metadata[count_at + 4:start]
                        + table + metadata[table_end:])
        new_data_offset = HEADER_SIZE + len(new_metadata)
        new_data_offset += -new_data_offset % 16
        result = bytearray(src[:HEADER_SIZE])
        result += new_metadata
        result += b"\0" * (new_data_offset - len(result))
        result += src[data_offset:]
        result += tail
        struct.pack_into(">I", result, 20, len(new_metadata))
        struct.pack_into(">QQ", result, 24, len(result), new_data_offset)
        result = bytes(result)
        self._verify(result)
        return result

    def _verify(self, result):
        reopened = next(iter(UnityPy.load(result).files.values())).objects
        expected = set(self.objects) | set(self.added)
        if set(reopened) != expected:
            raise ValueError("resources.assets object table failed verification")
        for pid in expected:
            obj = reopened[pid]
            want = self._raw(pid)
            if pid not in self.edited and pid not in self.added:
                if obj.byte_size != self.objects[pid].byte_size:
                    raise ValueError(f"Object {pid} failed verification")
                continue
            if obj.get_raw_data() != want:
                raise ValueError(f"Object {pid} failed round-trip verification")
            if obj.type.name in ("GameObject", "Transform", "RectTransform"):
                obj.read_typetree()  # must parse cleanly


def expand_resources(path, slots=SLOTS):
    """Return (bytes or None if already expanded, summary text)."""
    resources = ResourceFile(path)
    before = resources.slot_counts()
    added = resources.expand(slots)
    if not added:
        return None, f"The ability bars already have {min(before.values())} slots."
    return resources.save(), (f"Added {sum(slots - n for n in before.values() if n < slots)} ability buttons "
                              f"({added} objects) to {len(before)} HUD prefabs.")

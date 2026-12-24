#!/bin/sh
# Start the editor. --add-to-menu creates an application menu entry that
# launches it without a terminal; --remove-from-menu deletes that entry.
set -eu
editor_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
entry="${XDG_DATA_HOME:-${HOME:-}/.local/share}/applications/chaos-gate-editor.desktop"

find_python() {
    # Release ZIPs bundle a runtime. A source checkout uses system CPython 3.14.
    if [ -x "$editor_dir/runtime/bin/python3.14" ]; then
        python="$editor_dir/runtime/bin/python3.14"
    else
        python=$(command -v python3.14 || command -v python3) || {
            echo "Python 3.14 was not found. Use the standalone release ZIP or install Python 3.14." >&2
            return 1
        }
    fi
}

show_error() {
    if command -v zenity >/dev/null; then
        zenity --error --no-markup --title="Chaos Gate Asset Editor" --text="$1"
    elif command -v kdialog >/dev/null; then
        kdialog --title "Chaos Gate Asset Editor" --error "$1"
    elif command -v notify-send >/dev/null; then
        notify-send "Chaos Gate Asset Editor" "$1"
    fi
}

case "${1:-}" in
--add-to-menu)
    # Quote the path for a desktop entry: escape for Exec, then for the file's string rules.
    path=$(printf '%s' "$editor_dir/start-editor.sh" |
        sed -e 's/[\\"`$]/\\&/g' -e 's/\\/\\\\/g' -e 's/%/%%/g')
    icon=applications-games
    for file in "${XDG_DATA_HOME:-$HOME/.local/share}"/icons/hicolor/*/apps/steam_icon_1611910.png; do
        if [ -f "$file" ]; then icon=steam_icon_1611910; fi
    done
    mkdir -p "$(dirname -- "$entry")"
    cat > "$entry" <<ENTRY
[Desktop Entry]
Type=Application
Name=Chaos Gate Asset Editor
Comment=Edit Chaos Gate - Daemonhunters classes, perks, abilities and weapons
Exec=sh "$path" --desktop
Icon=$icon
Terminal=false
Categories=Game;
Keywords=mod;modding;daemonhunters;
ENTRY
    chmod +x "$entry"
    echo "Added Chaos Gate Asset Editor to the application menu: $entry"
    ;;
--remove-from-menu)
    rm -f "$entry"
    echo "Removed $entry"
    ;;
--desktop)
    # No terminal is attached, so keep a log and report failures in a dialog.
    shift
    log="${XDG_STATE_HOME:-$HOME/.local/state}/chaos-gate-editor.log"
    mkdir -p "$(dirname -- "$log")"
    : > "$log"
    if ! { find_python && "$python" -IB "$editor_dir/editor.py" "$@"; } >> "$log" 2>&1; then
        show_error "The editor could not run.

$(tail -n 4 "$log")

Full log: $log"
        exit 1
    fi
    ;;
*)
    find_python
    exec "$python" -IB "$editor_dir/editor.py" "$@"
    ;;
esac

#!/usr/bin/env bash
# Switches Nuclear Option between Vagabond dev mode and normal play with friends.
#
#   ./mode.sh dev      add Blueprinter and the latest built Vagabond
#   ./mode.sh play     take out every mod the manifest marks as not multiplayer safe
#   ./mode.sh status   show which mode is set (default)
#
# Only links are added or removed, never mod files. Restart the game after switching.
# GAME_DIR overrides the Steam install.
set -euo pipefail

mod_dir=$(cd "$(dirname "$0")" && pwd)
game_root=$(cd "$mod_dir/../../.." && pwd)
build_dir="$HOME/.local/share/unity/nuclear-option/build"

game_dir=${GAME_DIR:-}
if [[ -z $game_dir ]]; then
    for candidate in "/mnt/gaming/SteamLibrary/steamapps/common/Nuclear Option" \
        "$HOME/.local/share/Steam/steamapps/common/Nuclear Option"; do
        if [[ -d $candidate ]]; then
            game_dir=$candidate
            break
        fi
    done
fi
plugins="$game_dir/BepInEx/plugins"
[[ -n $game_dir && -d $plugins ]] || { echo "no BepInEx plugins folder; set GAME_DIR" >&2; exit 1; }
dev_dir="$plugins/vagabond-dev"

# folder names modr would use for the mods that others in a lobby would also need
unsafe_ids() {
    yq -r '.mods[] | select(.multiplayer_safe == false) | .package_id' "$game_root/manifests/mods.yaml"
}

# removes the dev folder, which holds only links made here
clear_dev() {
    [[ -d $dev_dir ]] || return 0
    find "$dev_dir" -maxdepth 1 -type l -delete
    rmdir "$dev_dir"
}

status() {
    if [[ -d $dev_dir ]]; then
        echo "mode: dev"
    else
        echo "mode: play"
    fi
    echo "plugins:"
    find "$plugins" -mindepth 1 -maxdepth 2 \( -type l -o -type d -o -name '*.dll' -o -name '*.nobp' \) -printf '  %P\n' | sort
}

case ${1:-status} in
dev)
    blueprinter=$(find "$game_root/mods/vendor/blueprinter" -name 'Blueprinter*.dll' | sort -V | tail -n 1)
    model=$(find "$build_dir" -name '*Vagabond*.nobp' 2>/dev/null | sort -V | tail -n 1)
    [[ -n $blueprinter ]] || { echo "Blueprinter is not in mods/vendor/blueprinter" >&2; exit 1; }
    [[ -n $model ]] || { echo "no built Vagabond in $build_dir" >&2; exit 1; }
    clear_dev
    mkdir "$dev_dir"
    ln -s "$blueprinter" "$model" "$dev_dir/"
    probe="$mod_dir/tools/probe/bin/VagabondProbe.dll"     # logs live nozzle data, if built
    [[ ! -f $probe ]] || ln -s "$probe" "$dev_dir/"
    hud="$mod_dir/tools/hud/bin/VagabondHud.dll"          # hides the nozzle gauge at 0 degrees, if built
    [[ ! -f $hud ]] || ln -s "$hud" "$dev_dir/"
    gear="$mod_dir/tools/gear/bin/VagabondGear.dll"        # plays the gear and door motion, if built
    [[ ! -f $gear ]] || ln -s "$gear" "$dev_dir/"
    status
    ;;
play)
    clear_dev
    ids=$(unsafe_ids)
    while IFS= read -r id; do
        if [[ -L $plugins/$id ]]; then
            rm "$plugins/$id"
        elif [[ -e $plugins/$id ]]; then
            echo "warning: $plugins/$id is not a link, left in place" >&2
        fi
    done <<<"$ids"
    status
    ;;
status) status ;;
*)
    echo "usage: $0 [dev|play|status]" >&2
    exit 2
    ;;
esac

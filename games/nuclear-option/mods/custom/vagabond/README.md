# FS-53 Vagabond

A rank 4 VTOL aircraft mod for [Nuclear Option](https://store.steampowered.com/app/2168680/), in progress.
The model is built in Blender and unfinished. In game it is its own aircraft that still uses the VT-7
Vagrant's gear, weapon positions and cockpit, with its flight model scaled up and no VTOL animation yet (see `STATE.md`).

![overview](docs/overview.jpg)

```sh
./build.sh        # needs Blender, Python 3 and your own copy of the game
```

Unofficial, not affiliated with Shockfront. No game files are stored in this repo;
the build reads them from your own install. See [STATE.md](STATE.md) to pick the work back up.

## Playing

`./mode.sh dev` adds Blueprinter and the latest build; `./mode.sh play` takes them out again, with any other mod the
manifest marks as not multiplayer safe, before playing with friends. Restart the game after switching. `modr apply`
may put unsafe mods back, so run `./mode.sh play` after it.

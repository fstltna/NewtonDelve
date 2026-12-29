# NewtonDelve

Version 1.0.4. See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

A dungeon delve for the MessagePad 2000/2100 (Newton OS 2.1): the Newton version of [HollyDelve](https://github.com/fstltna/HollyDelve). A town on top, a mine underneath, and one life to get to the bottom of it.

![Upright and sideways, from the test simulator](screenshots.png)

## What is in it

Everything in HollyDelve, using the same numbers: 5 peoples and 5 callings, 16 spells, a town with six shops, 20 random levels, 40 creatures and 90 kinds of item, hidden doors, traps, vaults, digging and gold veins, light and food that run out, permanent death and a hall of delvers.

## What is different

- The tiles are redrawn at 20 x 20 in 16 grays, on a light floor. Places you remember but can't see now are darker.
- The board shows 15 x 13 cells instead of 24 x 17, so you, and the creatures, see a little less far.
- Explore keeps going from place to place, picking things up, until something happens.
- Shots and spells show their whole path at once instead of flying.

## Installing

Install `NewtonDelve.pkg` (about 255 KB) like any other package, in Einstein or on the 2100.

Einstein's **Install Package** makes a temporary copy on the internal store first, so it needs about 510 KB free there during installation. If you get "Sorry, a problem has occurred (-10061)", free some space (remove old packages), restart the Newton and try again.

## Playing

Tap **New**, choose your people and calling, and give a name.

| Tap | What it does |
|---|---|
| A cell | Walks there. Beside you: steps, opens, fights |
| A creature further off | Says what it is |
| Stairs | Walks there and takes them, also when you stand on them |
| Yourself | Waits a turn |
| Anything during a walk or rest | Stops it |

| Button | What it does |
|---|---|
| Explore, Rest, Search | Go on until something happens. In town, Explore heads for the mine |
| Stairs | Walks to stairs down that you've seen, and takes them |
| Pack, Worn | Use, drop, put on, take off |
| Cast, Fire | Then tap a target, or tap the button again for the framed one |
| Dig | Then tap the side to dig |
| Look, Map | What's in view; the whole level (tap it to walk there) |
| Me, Log, Hall | Your delver, past messages, best scores |
| i | Help, About and Prefs (sound) |

Walk into a shop's door to trade. The game is saved when you change level and when you close it.

## Files

| File | What it is |
|---|---|
| `NewtonDelve.pkg` | The ready-to-install package |
| `NewtonDelve.f` | The whole program as one NTK text file, with Mac (CR) line endings |
| `NewtonDelve.ns` | The same source with Unix line endings |
| `src/` | The parts these are joined from: change things here |
| `icon/` | Extras icon: Mac resource file for NTK, plus PICT and PNG |
| `pkg/` | `join.py`, which makes the two files above, and what's needed to build without NTK (`shrink.py` merges identical objects) |
| `tests/` | A simulated Newton and a robot player (Python 3 with Pillow) |
| `tools/` | Scripts that make the tiles and data from a copy of HollyDelve, the sounds and the icon |

After changing anything in `src/`, run `python3 pkg/join.py`. To bring over new creatures, items or balance from HollyDelve (Pillow and numpy needed):

    python3 tools/make_tiles.py ../HollyDelve
    python3 tools/make_data.py ../HollyDelve

## Building with NTK 1.6.4

1. **File > New Project**, then **Project > Settings**: Application Name `NewtonDelve`, Application Symbol `NewtonDelve:fstltna`, Platform `Newton 2.1`.
2. Add `NewtonDelve.f` to the project.
3. **File > New Layout**, draw one plain **clView**, save it as `NewtonDelve.lyt`, add it and mark it as the main layout. Keep `NewtonDelve.f` above it.
4. Give the clView an **afterScript** slot:

   ```
   foreach slot, val in kHvBase do thisView.(slot) := val;
   ```

5. For the icon, copy `icon/NewtonDelve Icons` with its `.rsrc` and `.finf` entries into the BasiliskII shared folder and add it to the project.
6. **Project > Build Package**.

The source is about 410 KB, mostly pictures, so NTK may need more memory than usual.

## Building without NTK

Build [tntk](https://github.com/ekoeppen/tntk) with `pkg/newt0-fixes.patch` applied, exactly as in NewtonGammon's README, then:

    python3 pkg/build.py ../tntk/build/tntk ../tntk/examples/native

## What's been tested

`python3 tests/test_game.py` runs in a simulated Newton. It tries every item, every creature, all six shops, saving, winning and both screen directions, then has a robot play delvers of each calling, checking the game's state after every move. With `-p` it runs the compiled package instead.

In Einstein, installing it, the pictures, making a delver, the town, shopping, the stairs and exploring the mine have been seen to work. New levels appear fairly quickly and exploring moves well.

**Not tested yet:** a whole game in Einstein, a real Newton (including how fast it is there), and building in NTK.

## License

GPL v3, see `LICENSE`. (C) 2026 Marisa Giancarla

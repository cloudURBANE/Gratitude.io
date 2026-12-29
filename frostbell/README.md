# Frostbell: The Last Winter

A first-person survival game set in the snowed-in courtyard of Blackwood Academy. Static site: serve `public/` with any web server and open `index.html`. It has nothing to do with the rest of this repository.

## What is in it

- One playable space: the courtyard, both cloisters, the entrance terrace and the climb to the bell tower.
- Thermal katana (light it with F: more damage, shatters the infected, raises your heat trace), wire grapple, burning kunai that lure heat-hunters.
- Rounds: 1 and 2 are flyovers and one dive, 3 to 5 bring the Sky-Shatterer to the tower, 6 onwards adds the Glacial Dreadnought on the lake.
- Rime-walkers and wall-climbing stalkers, one Cryo-Stim vendor with five upgrades, a bell that pulls the dragons away.
- Mouse and keyboard, or touch.

Not built: the interiors, basement and cavern, Frost Hounds, Hazmat Breachers, Field Forges, the gunship extraction, multiplayer.

## How the picture is made

`tools/` holds the whole asset pipeline (Blender's `bpy`, numpy, scikit-image). The courtyard is modelled in `level.py`, path traced in Cycles, and shipped as a lightmap plus a visibility mask for the moon and floodlights. `shaders.js` adds those three lights live in the same units, so characters cast and receive shadows that match the bake. The dragons are signed-distance sculpts (`dragon.py`), the infected are posed MakeHuman bodies (`infected.py`). There is no downloaded game model in the project.

| File | Role |
| --- | --- |
| `public/js/shaders.js` | Surface, sky, snow, particle and grading shaders |
| `public/js/gfx.js` | Loading, materials, shadow map, post chain, adaptive resolution |
| `public/js/world.js` | Collision, light probes, bone rig |
| `public/js/actors.js` | Dragons, walkers, stalkers |
| `public/js/game.js` | Player, rounds, dragon behaviour, HUD |
| `public/js/audio.js` | Synthesised sound |

## Licences

Surface and sky scans: Poly Haven and ambientCG (CC0). Human base mesh, clothes and skins: MakeHuman (CC0). `public/js/babylon.js`: Babylon.js 9.40.0 (Apache-2.0).

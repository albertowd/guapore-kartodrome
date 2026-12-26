# Contributing to Guaporé Kartodrome

How the track is made, for anyone changing it.

The track is made from its sources in [source/](source) and [tools/reference](tools/reference). The
[Top Race Editor](https://github.com/albertowd/top-race-editor) edits the track and builds every game from them. The
project is laid out as Techspeed Farroupilha's, Techspeed Tarumã's and Techspeed Velopark's, its sibling tracks: their
tools, release script and Release action come here as the track needs them, made to fit Guaporé's names.

What changed in each version is in the [CHANGELOG](CHANGELOG.md): note each change under the next version's section at
its top, one line per change, written for the players: what they will see or feel, not how it was made. What is still to
be done is in the [TODO](TODO.md), in the same format: move an item to the changelog when it is done.

The track's data is in the editor's format, the same for every game: the editor's
[TRACK_FORMAT.md](https://github.com/albertowd/top-race-editor/blob/main/TRACK_FORMAT.md) describes it, as the editor
reads and writes it.

## What is here

| Path | What it is |
|---|---|
| `tools/reference/track.json` | The editor's track file: the roads, the layout (`guapore`: its grid, pits, timing and lines), objects and terrain. |
| `tools/reference/elevation/location.json` | Where the track is: its origin in the middle of the kart track, at 28°50'40.9"S 51°51'14.7"W (-28.844706, -51.854079), x west, z north. |
| `tools/reference/elevation/heights_*.json` | The ground's heights over the area round the origin, as the editor's new-track wizard fetched them (10 m apart over 2.2 km square); for the far land round it, 30 m apart out to 4 km and 100 m apart out to 16.5 km (`_30m`, `_100m`). |
| `tools/reference/surroundings/picture.jpg` | The satellite picture of the area, north up, and its `.json`. |
| `tools/reference/surroundings/far_*.jpg` | The far land's photos, north up: Google's (zoom 17) 4 km square at 1 m a pixel (`far_middle`), Esri World Imagery's (zoom 14) 32.8 km square at 8 m (`far_outer`). The build paints the far ground's pictures from them; the photos themselves are not shipped. |
| `tools/reference/terrain/` | The terrain made from them: `terrain.json` and the heights filtered of trees and roofs, and its layers; its edits `east_bank.npz` (`tools/east_bank.py`), `tree_bed.npz` (`tools/tree_bed.py`), `track_banks.npz` (`tools/track_banks.py`) and `dirt_road.npz` (`tools/dirt_road.py`), applied in that order; `road_profile.json`, the lap road's height and camber every 2.5 m, measured from the videos and smoothed; the tree bed's place `tree_bed_top.json`. |
| `tools/reference/video/` | Onboard laps for reference, kept locally only (see its README). |
| `source/textures/satellite.jpg` | The editor's map: the middle 1 km of the picture. |
| `source/textures/ground_covers.png` | Where the build reads what is grass and what is earth (the track file's `ground.covers`), made by `tools/ground_covers.py`. The game's ground is painted from it; the editor shows the map. |
| `source/materials.json`, `source/textures/` | The track's own materials and their pictures, over the editor's library: Techspeed Farroupilha's asphalt, pavers, concrete, kerbs and painted lines to start from. |
| `source/textures/models/` | The track's own look of some catalogue models' materials, by their names: none now. The pit building, the race control and what stands round them are the editor's own models, made for this track (`scripts/guapore.ts` there: `pit_hall_*` with `pit_hall_bay_gap` the bay open at its back and `pit_hall_bay_end` its last, `race_control_guapore`, `pit_box_numbers`, `stone_wall` along the pit exit and behind the east corner's tyres, `apron_wall` round the pit entry, `guapore_scale_shelter` at the pit entry, `guapore_east_house`, `guapore_east_shed` and `guapore_wire_fence` behind the east corner, `guapore_low_fence` past the dirt road, `guapore_board` behind the west straights' tyres). |
| `source/surfaces.json`, `source/lights.json` | What each kind of ground is like to drive on, and the track's own lights: as Techspeed Farroupilha's. |
| `source/track/` | The rest of the track as it ships in Assetto Corsa: the layout's map, ui (its icon and logo, `tools/brand.py`), the Custom Shaders Patch's own settings and README. The build copies it into the track. |
| `docs/` | The README's renders in `renders` and its screenshots from the games in `screens` (used on the overtake.gg page too), the track and objects maps, and the repository's picture on GitHub, `social_preview.jpg`. |
| `overtake/OVERTAKE.md` | The overtake.gg description, to paste into its page. |
| `tools/` | The tools beside the editor: the maps, the README's renders, and the matching of the track to the onboard videos. See [The tools](#the-tools). |
| `video/` | The race video's settings (`race.toml`) and the camera app the recorder puts in Assetto Corsa. See [The race video](#the-race-video). |
| `.github/workflows/` | The Release action: lints the tools, then builds Assetto Corsa and BeamNG.drive with a release of the editor. |
| `pyproject.toml`, `.pre-commit-config.yaml` | The tools' lint, Ruff, and the hook that runs it before every commit. See [Linting and SonarQube](#linting-and-sonarqube). |
| `docker-compose.yml`, `sonar-project.properties` | A SonarQube server on this machine, to scan the tools' code. |

## How the track was started

The editor's new-track wizard (**New Track**, the globe in its toolbar) made this folder, as it made Techspeed
Farroupilha's, with:

| | |
|---|---|
| Place | -28.844706, -51.854079: the middle of the kart track, the track's origin |
| Area | 2000 by 2000 m |
| Picture | Google, 0.25 m a pixel (zoom 20) |
| Heights | Google Elevation, 10 m apart: 263.6 to 506.7 m over the sea, the track's y 0 at 471.17 m |
| Buildings | none: OpenStreetMap's Overpass didn't answer that day, so the terrain's filter has no roofs to leave out |
| Map | 1000 m square |
| Far land | 32.8 km square: Google Elevation 30 m apart to 4 km and 100 m apart to 16.5 km; Google's picture to 2 km, Esri's past it |
| Woods | 5052 trees, out to 450 m from the track's roads, where the satellite picture has a canopy |
| Name | Guaporé Kartodrome |

The folder was empty, so the wizard made the track here.

## Opening it

```sh
npm run desktop -- --project "D:/projects/guapore-kartodrome"
```

from the editor's folder, or pick it from the track's name at the top left of the editor.

## Building

The editor builds the track: its Build dialog, or from the command line with no window:

```
"Top Race Editor.exe" --build --project <this folder> --games ac,beamng [--install] [--install-beamng]
```

(from the editor's project, `npm run build-track -- --project <this folder> ...`). It makes each game's build in
`build/ac` and `build/beamng`, and the archives in `build/dist`. A track builds only once every layout is whole: its
racing lines, grid, pits, timing and hotlap start.

## The tools

Most read the Assetto Corsa build in `build/ac`, so build the track first. They need Python 3.13 and the packages in
`tools/requirements.txt`:

```
py -3.13 -m venv .venv
.venv/Scripts/python -m pip install -r tools/requirements.txt
```

| Tool | What it does |
|---|---|
| `python tools/track_map.py` | Draws `docs/track_map.png`: every road and kerb by name, to point at one when talking about a change. Roads are the `1ROAD_` meshes of `track.kn5` (`NEW 2` is `1ROAD_NEW_2`); kerbs the `1KERB_KERB_` meshes of `track_kerbs.kn5`, by their road and number (`NEW_2.3` is `1KERB_KERB_E_NEW_2_3`). |
| `python tools/objects_map.py` | Draws `docs/objects_map.png`: what stands round the track, each object by its name in the editor; trees and grass as background colours. Both are drawn north up, as the track lies on the ground (`tools/compass.py`, which every picture of the track from above shares). |
| `python tools/grid_marks.py` | Paints the grid's boxes into the track file's marks (`MARK_GRID_`, `MARK_GRID_NO_`, `MARK_GRID_YELLOW`): before each slot a white bar across with two short legs back, its number just ahead of it, and the yellow line across between the sixth row and the seventh, as the real grid's. Run it again whenever the grid moves, then build. |
| `python tools/road_marks.py` | Paints the real asphalt's marks into the track file's marks: its cracks and open seams (`MARK_CRACK_`), the concrete in its holes (`MARK_PATCH_`), what is left of its old dashes (`MARK_DASH_`), and the line into the pits with its word BOX (`MARK_PIT_IN_`). Its tables give them in metres along the lap and to its left, traced from the 2024 onboard laid flat on the road. Run it again when the lap's road moves, then build. |
| `python tools/kerb_blocks.py` | Makes the kerbs' picture, `source/textures/kerb_ramp.png` and its normal map, from `tools/kerb_ramp_1m.png` and `kerb_ramp_1m_nm.png` (blocks a metre long): six blue and white blocks as long as the real ones, 2.3 to 3 m, for kerbs 0.6 m wide (a wider kerb has longer blocks). |
| `python tools/plant_woods.py [--dry] [--picture out.jpg]` | Plants the woods where the satellite picture has a canopy, out to 450 m from the track's roads, into the track file's trees. Build first: it keeps the trunks off the roads and what stands round the track. Its docstring says how. |
| `python tools/far_land.py heights\|google\|esri ...` | Fetches the far land's heights (Google Elevation) or a photo of it (Google's satellite, Esri World Imagery) over a square round the origin, as the editor's terrain reads them (its `far` in `terrain.json`); Google's need a Google Maps API key in `GOOGLE_API_KEY`. |
| `python tools/east_bank.py <track.kn5>` | Makes the terrain's edit `east_bank.npz`, the made ground the onboard videos show along the stone wall (`STONE_WALL`, laid first) from the pit exit round the east corner: an even grass verge up to the wall and the tyre walls before it, and the ground behind the wall at its top. It reads the ground from a build made without the edit: its docstring says how. |
| `python tools/tree_bed.py <track.kn5>` | Makes the terrain's edit `tree_bed.npz`, the round grass bed a 2013 video shows round the big tree inside the long left before the last corner, held up on the track's side by its low stone wall (`TREE_BED_WALL`, laid first). It reads the ground from a build made without the edit. It also writes where the bed's top lies, `tree_bed_top.json` (its middle, radius, height, the wall's ends and the metres the ground's picture covers), from which the editor's `scripts/guapore-tree-bed.ts` makes the bed's model (`guapore_tree_bed`): its top in the generated ground's own material, the same grass as the ground round it. |
| `python tools/track_banks.py <track.kn5> [<fast_lane.ai>]` | Makes the terrain's edit `track_banks.npz`, the last but `dirt_road.npz`: the lap's road set to its measured heights and camber (`road_profile.json`, made level by hand from the pit exit to the east corner: its `_about` says why), each road's own plane carried on 0.85 m past its edge (the build reads the edit linearly between cells half a metre apart: a cell at another height beside the road shows as a small step in the road's outermost row), the ground beside it carried along as one smooth sheet, the ground under every row of the tyre walls level with the road's edge (its tables say where it isn't, by places along the walls: each wall is one curve in the editor, its nodes saying its stacks' colour and height from each on, so it can be renamed or its nodes moved; a wall too near the road for a bank between them has none of its difference; the wall along the island between the start straight and the pit exit lane on the even slope from one road to the other), the pit exit lane at its own measured heights (`PIT_EXIT`), the big tree's infield level with its bed's top, and the yard behind the stone wall no higher than the wall's top. It reads the ground and the AI line from a build made without the edit and the dirt road's (`"off": true` on both in `terrain.json`): its docstring says how. The track's roughness (`surface` in `track.json`) is built into the floor it reads: take that out for the build it reads, then put it back. |
| `python tools/dirt_road.py <track.kn5>` | Makes the terrain's edit `dirt_road.npz`, after `track_banks.npz`: the dirt road behind the pit building and round the pit entry's apron brought down to the foot of their low walls, and on along the stone wall flat at its foot by the pit exit, then evenly up to its top at the east corner, as the videos show it; the ground past it eased back over 60 m. It reads the ground from a build made without the edit. |
| `python tools/ground_covers.py` | Makes `source/textures/ground_covers.png`: the satellite picture with the circuit's grass painted over the worn ground, the kerbs' edges and the pit roof's shadow. Run it again when the circuit's outline (its `LAWN`) changes, then build. |
| `node tools/readme_renders/render.mjs` | Renders `docs/renders` again with the editor's own renderer, in its Electron, with the editor beside this repository (`../top-race-editor`, its packages installed), after a build (`build/ac`). As Techspeed Tarumã's. With `TRACK_VIEWS` set to a JSON file of views (`{"out", "layout", "views": [{"name", "eye", "target", "fov"}]}`, in the track's metres) it renders those instead, to check a part of the track against a photo; `"backs": true` in it paints magenta every face seen from behind, where the games draw nothing: a hole in a model, a face turned the wrong way. |
| `python tools/ac_map.py` | Draws the map Assetto Corsa shows in its track map app, for each layout, into `source/track/<layout>` (`map.png` and `data/map.ini`), from the layout's fast and pit lines and its timing gates in `track.json`. Run it again when one of those changes, then build. It needs no build. |
| `python tools/brand.py` | Draws the track's icon and logo (`source/track/ui/icon.png`, `logo.png`) from its lap, in the colours and lettering of the circuit's website, without its emblem. Run it again when the lap changes, then build. |
| `python tools/social_preview.py [<picture>] [--x 0.5]` | Draws `docs/social_preview.jpg`, the repository's picture on GitHub, from the overview render (or the picture named) with the logo over it. |
| `python tools/race_video.py` | Films the track's race video in Assetto Corsa and cuts it together: see [The race video](#the-race-video). |
| `python tools/video_match/match.py`, `node tools/video_match/render.mjs` | The track rendered from an onboard video's own camera, in its own fisheye, beside the video's frame: to check the rises and falls, the kerbs and what stands round the track against the real one. Its docstring has the steps. |

`tools/kn5io.py` reads the build's kn5 models. The map tools are Techspeed Farroupilha's (and, before it, Techspeed
Velopark's), made to fit Guaporé's names.

## The race video

A video of about two minutes for the track's page: a grid of 10 karts racing from the afternoon into the night, filmed in
Assetto Corsa in 4K HDR at 60 frames per second, with the track's name and version over the start.
`python tools/race_video.py` makes all of it, in four steps that also run on their own (`plan`, `record`, `compose`, `check`):

- `video/race.toml` is what is the track's own: the kart and how many race, the words over the film, the hours, and where
  the cameras stand along the lap. `plan` draws them on the lap, `build/video/race/plan.png`.
- `record` films every shot in one race, with OBS (about 8 minutes: leave the computer alone), then draws a sheet of
  them, `build/video/race/takes/<take>.jpg`. `--only late,night` films just those again. It names any shot
  that was too much for the graphics card (a low sun over many trees): film that one again a step lower,
  `record --only dusk --dlss 0.5`.
- Look at the sheet. `build/video/race/edit.toml` says which take of each shot is used, and which part of it: change it
  where a kart comes late or a post is in the way, then run `compose` again.
- `check` prints the film's length, loudness and any repeated frames, and draws a sheet of it, `film.jpg`.

It needs the Techspeed Kart repository beside this one (`../techspeed-kart`, or `KART_REPO`: its tools drive OBS and the
game), the track and the kart installed in Assetto Corsa with Custom Shaders Patch, and OBS open with its WebSocket server
on and a scene showing the whole 4K HDR screen. The game's and OBS's settings are put back after. The version in the
film is the changelog's newest: film it after building and installing the release. The script is the same in every
Techspeed track and Guaporé Kartodrome: a change to it goes into all four.

## Linting and SonarQube

The tools' Python is linted with [Ruff](https://docs.astral.sh/ruff/), set up in `pyproject.toml` as in Techspeed
Farroupilha. Lines are 120 columns and may run to 140. Ruff runs before every commit, and a commit with findings stops;
set it up once per clone:

```
.venv/Scripts/python -m pip install -r tools/requirements-dev.txt
.venv/Scripts/pre-commit install    # the hook (.pre-commit-config.yaml), beside Git LFS's own
.venv/Scripts/ruff check            # by hand, any time; --fix for what it can mend itself
```

On GitHub it runs as the first job of the Release action. `docker-compose.yml` runs a SonarQube on this machine
(http://localhost:9004, beside Techspeed Kart's on 9000, Techspeed Tarumã's on 9001, Techspeed Velopark's on 9002 and
Techspeed Farroupilha's on 9003): `docker compose up -d --wait`, then `docker compose run --rm scanner`, with a token
in `.env` as `SONAR_TOKEN=<token>`.

## Making a release

Each follows Techspeed Farroupilha's steps:

1. **Consolidate the changelog.** The `## Unreleased` section at the top of [CHANGELOG.md](CHANGELOG.md) becomes
   `## <version>`: only finished work, one short line per change for the players, within 160 columns.
2. Run `.\release.ps1 -Version <version>`: it sets the version in `source/track` (the README, the layout's
   `ui_track.json`, the Custom Shaders Patch config), builds Assetto Corsa and BeamNG.drive with the editor, and packs
   `build\dist\guapore_kartodrome_ac.7z` and `build\dist\guapore_kartodrome_beamng.zip`. `-SkipBuild` only sets
   the version, `-DryRun` shows what it would change.
3. **Bring every picture up to date** from that build, and look at each one: `node tools/readme_renders/render.mjs`,
   `python tools/track_map.py`, `python tools/objects_map.py`, `python tools/ac_map.py`, `python tools/social_preview.py`;
   then the new renders to overtake.gg and the social preview to GitHub (Settings, Social preview). The screenshots in
   `docs/screens` are taken in the games with the new version installed, the same views in both, with HDR off in both
   (a screenshot of an HDR picture comes out burnt or pale); Assetto Corsa's night ones are brightened a little
   afterwards.
4. **Revise every document** against the release: `README.md`, `CONTRIBUTING.md`, `TODO.md`,
   `source/track/README.md` and `overtake/OVERTAKE.md` (its `Version:` line too).
5. Commit, then `git tag v<version>` and `git push origin main v<version>`: the Release action builds the archives
   with a release of the editor (the workflow's `EDITOR_VERSION`) and publishes them.

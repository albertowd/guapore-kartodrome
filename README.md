# Guaporé Kartodrome

<img src="source/track/ui/logo.png" alt="Guaporé Kartodrome" width="300">

The kart track beside the motor-racing circuit in Guaporé, Brazil, made with the Top Race Editor for Assetto Corsa and
BeamNG.drive: the road's rises, falls and lean measured from videos of the real one, with the long pit building, the race
control and the tyre walls where they stand.

## Video

[![A Christmas race at Guaporé Kartodrome 0.1.0, in Assetto Corsa](https://img.youtube.com/vi/1e6Dz82hI8w/hqdefault.jpg)](https://youtu.be/1e6Dz82hI8w)

A Christmas race of 10 Techspeed Karts at Guaporé Kartodrome 0.1.0, in Assetto Corsa, [on YouTube](https://youtu.be/1e6Dz82hI8w).

## Renders

The track as the Top Race Editor renders it from the Assetto Corsa build, the same in every game.

[![The whole track from above](docs/renders/1-overview.jpg)](docs/renders/1-overview.jpg)

| | |
|---|---|
| [![The grid from behind](docs/renders/2-grid.jpg)](docs/renders/2-grid.jpg) | [![The race control and the pit building](docs/renders/3-pits.jpg)](docs/renders/3-pits.jpg) |
| The grid, its 30 numbered slots | The race control and the pit building beside the start |

### Screenshots

In the games, from 0.1.0, with Techspeed's rental karts:

| Assetto Corsa | BeamNG.drive |
|---|---|
| ![The start and the race control in Assetto Corsa](docs/screens/ac/1-start.jpg) | ![The start and the race control in BeamNG.drive](docs/screens/beamng/1-start.jpg) |
| ![The track from above in Assetto Corsa](docs/screens/ac/2-overview.jpg) | ![The track from above in BeamNG.drive](docs/screens/beamng/2-overview.jpg) |
| ![A kart through the long right in Assetto Corsa](docs/screens/ac/3-corner.jpg) | ![A kart through the long right in BeamNG.drive](docs/screens/beamng/3-corner.jpg) |
| ![The pits at night in Assetto Corsa](docs/screens/ac/4-night.jpg) | ![The pits at night in BeamNG.drive](docs/screens/beamng/4-night.jpg) |

## Layouts

| Layout | Length | Direction | Max karts |
|---|---|---|---|
| Guaporé Kartodrome | 750 m | Anticlockwise | 30 |

The whole track, from a grid of 30 down the straight beside the pit building.

## Download

Download the latest version from [GitHub's releases](https://github.com/albertowd/guapore-kartodrome/releases):

- `guapore_kartodrome_ac.7z` for Assetto Corsa;
- `guapore_kartodrome_beamng.zip` for BeamNG.drive.

They have the same names in every version, so a new download replaces the old one. See the [changelog](CHANGELOG.md)
for what is new in each version.

## Installing

### Assetto Corsa

Unpack the 7z and copy its `guapore_kartodrome` folder into `assettocorsa/content/tracks`. When updating, delete the old
folder first rather than unpacking over it.

Custom Shaders Patch is recommended. It adds the grass, the leaves moving in the wind, rain effects and night lights. The
track still loads without it, but those features are missing. Replays have TV cameras round the whole lap, one of them
from the race control.

Servers need this same version of the track.

### BeamNG.drive

Drop the zip in BeamNG's `mods` folder as it is, without unzipping it. The track has its start, a time trial and an AI
race.

## Known limits

- The road's rises and falls are measured from videos, not surveyed: good to a few tenths of a metre. From the pit exit to the east corner it is set level, as the video from the race control shows it.
- The big circuit beside the track is only its asphalt: its pits, kerbs and buildings are still missing.
- The light poles are made up, for night racing: the videos of the real track show none.
- The AI lines are generated from the track geometry, not recorded from a driven lap, so AI pace may need tuning.

What is still to be done is in the [TODO](TODO.md).

## Track map

Every road and kerb of the track by name (`NEW 2` is the road `1ROAD_NEW_2`, and `NEW_2.3` is its kerb number 3), to
point at one when reporting a problem. North is up.

[![Track map](docs/track_map.png)](docs/track_map.png)

## Objects map

What stands round the track, by the name the editor gives it.

[![Objects map](docs/objects_map.png)](docs/objects_map.png)

## Credits

Barrier tyre: ["Tire"](https://sketchfab.com/3d-models/tire-44168cfdb8044ea8b242c1734d9cb3f9) by
[TahirNilin](https://sketchfab.com/TahirNilin), licensed under [CC Attribution 4.0](http://creativecommons.org/licenses/by/4.0/).
Changes made to the model: reduced to fewer sides with hidden faces removed, rescaled, textures reduced in size, and the
colour texture cleaned of dirt and stains.

Asphalt: ["Aerial Asphalt 01"](https://polyhaven.com/a/aerial_asphalt_01) by Rob Tuytel, and concrete pavers:
["Brick Pavement 03"](https://polyhaven.com/a/brick_pavement_03) by Charlotte Baglioni, both from Poly Haven, licensed
under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The ground's grass, dirt and mud up close and the
trees' leaves and bark: scans from [ambientCG](https://ambientcg.com) and [Poly Haven](https://polyhaven.com), also CC0.

Ground heights: Google's Elevation API, and the track's own measured from videos. The editor's map in this repository
(`source/textures/satellite.jpg`), the ground's covers made over it (`source/textures/ground_covers.png`) and the picture
of the area round it: Google's satellite imagery, (c) Google and its providers. The land further out: Esri World Imagery.

The logo's lettering: [Montserrat](https://fonts.google.com/specimen/Montserrat), under the
[SIL Open Font License](tools/fonts/OFL-Montserrat.txt). Its colours are those of the
[circuit's website](https://autodromodeguapore.com.br/). This is a fan-made track, not a product of the circuit.

## Contributing

The track is edited and built with the [Top Race Editor](https://github.com/albertowd/top-race-editor), which makes every
game's files from its sources. How the sources are laid out, the tools beside them and how a release is made: see
[CONTRIBUTING.md](CONTRIBUTING.md).

# Onboard video

Onboard laps of Guaporé's kart track, for reference while the track is drawn and dressed: the kerbs, the ground's rises
and falls, the banking, the tyre walls, the grid, the pit entries, the paint, the rubber, and the buildings round it.
Kept locally only (see `.gitignore`): it is someone else's footage.

| File | What it is |
|---|---|
| `2025-04-01__DdJXnFZCfw.webm` | "Primeira vez andando no Kartodromo Guapore!", by Gustavo Titello, 1 April 2025: <https://www.youtube.com/watch?v=_DdJXnFZCfw>. 0:41, 1920 by 1440 at 60 frames a second, picture only (VP9), 0.05 GB. The newest: the track as it is now. |
| `2025-01-06_ry7TcDYB-Cs.mp4` | "Kart - Kartódromo Guaporé - 06/01/25", by Patrique Pereira, 6 January 2025: <https://www.youtube.com/watch?v=ry7TcDYB-Cs>. 34:56, 1920 by 1080 at 30, picture only (H.264), 1.1 GB. 45 laps from a camera on the helmet, with a logger's overlay: the lap and its time, the speed in km/h, the g-forces and the kart's dot on a little map of the track. No height. Best lap 0:40.8. |
| `2024-07-02_wk0CQbLpx74.mp4` | "Bateria 1 - Etapa 2 - Campeonato Gaúcho de Kart 2024 - Guaporé", by Bussolotto Racing, 2 July 2024: <https://www.youtube.com/watch?v=wk0CQbLpx74>. 12:22, 1920 by 1080 at 30, picture only (H.264), 0.4 GB. A race from a camera fixed low on the kart's nose, a little tilted: a smooth view, laps of about 36 s, mostly alone from 1:00 to 8:40. |
| `2023-08-11_vkpuym7MMBw.mp4` | "Kart onboard - Guaporé-RS - Agosto 2023", by Peterson D Castro, 11 August 2023: <https://www.youtube.com/watch?v=vkpuym7MMBw>. 32:27, 1920 by 1080 at 29.97, picture only (H.264), 1.1 GB. Its start goes out of the pits by the pit exit; its end comes in by the pit entry to the pit boxes. |
| `2019-04-15_3J98_wUx56Y.mp4` | "Kartódromo de Guaporé 2 13/04/2019", by Gustavo_R, 15 April 2019: <https://www.youtube.com/watch?v=3J98_wUx56Y>. 10:04, 1920 by 1080 at 59.94, picture only (H.264), 0.4 GB. From the kart, low behind the driver: its first 40 s and last 30 s inside the pit building and out of it (the roof, the posts, the low walls, the start tower with its red cross, the paving round them), the pit entry past the boards. |
| `2021-05-17_wSLZd5qqWuw.mp4` | "Franciscco primeiro treino de kart no Kartodromo de Guaporé.", by KiccoGuerra, 17 May 2021: <https://www.youtube.com/watch?v=wSLZd5qqWuw>. 8:07, 1920 by 1080 at 29.97, picture only (H.264), 0.2 GB. A family's video, by hand: the first two minutes inside the pit building (its roof, walls, benches and paint); then the track from the side, the grid from its front (6:00), the tyre walls, the boards, and from 6:40 the buildings and shelters round it. Its people are not for the track. |
| `2021-07-27_SGwxoBMO_XE.webm` | "Etapa 4 - Kmkzy TEAM - Guaporé - Piloto Felipe Leite", by Felipe Leite, 27 July 2021: <https://www.youtube.com/watch?v=SGwxoBMO_XE>. 20:41, 3840 by 2160 at 29.97, picture only (VP9), 3.2 GB. A race, from the kart: many laps, the grid and the start. |
| `2017-02-19_pL8itrblrVY.mp4` | "Kart Guaporé kamikaze", by Motolife, 19 February 2017: <https://www.youtube.com/watch?v=pL8itrblrVY>. 5:49, 1920 by 1080 at 30, picture only (H.264), 0.2 GB. From the race control's stair, at its landing's edge, turning round: the pit exit and its stone wall with the yard above it, the grid, the infield falling away to the back of the track. Its people are not for the track. |
| `2013-03-30_jnqWF2SWY10.mp4` | "volta de kart em guapore e derrapada", by Victor Backes, 30 March 2013: <https://www.youtube.com/watch?v=jnqWF2SWY10>. 1:20, 640 by 480 at 25, picture only (H.264), 0.01 GB. From beside the track, before the buildings outside the last two corners: the big tree inside the long left before the last corner on its round bed, held up by a low curved stone wall. |

`2025-01-06_ry7TcDYB-Cs_lap43_speed.json` is the speed read off that video's overlay over its best lap (lap 43, 0:40.814,
from 31:26.0 in), ten times a second: it comes to 716 m round, the kart's line, against the track's 750 m along its middle.

Fetched with `yt-dlp` 2026.12.06, with `--js-runtimes node` so YouTube does not cut it off part way, each at its
sharpest (`313`, 4K; `308`, 1440 lines at 60; `137`, 1080 lines, where there is no VP9 one):

```sh
yt-dlp --js-runtimes node -f "313" -o "%(upload_date>%Y-%m-%d)s_%(id)s.%(ext)s" "https://www.youtube.com/watch?v=<id>"
```

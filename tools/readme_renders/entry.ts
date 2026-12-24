// The README's and overtake.gg's renders (docs/renders): the track as the Top Race Editor renders it (its src/engine-window/render.ts, the AC build's
// models, sun, shadows, sky and grass), from the Assetto Corsa build in build/ac: the whole track from above, the grid from behind and the pit building
// with its race control seen across the straight from the infield, the last two placed from the layout's AI line.
// North up. Run by render.mjs, in Electron.
import { resolve } from "node:path";
import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { readAiFile } from "../../../top-race-editor/src/engine/acai";
import { northOf } from "../../../top-race-editor/src/engine/compass";
import { layoutViews, overview, type Shot, trackScene, type V3, type View } from "../../../top-race-editor/src/engine/trackrender";
import { render } from "../../../top-race-editor/src/engine-window/render";

const ROOT = resolve(__dirname, "../..");
const AC = `${ROOT}/build/ac/content/tracks/guapore_kartodrome`;
const OUT = `${ROOT}/docs/renders`;
const SIZE: [number, number] = [1920, 1080];
/** metres: the grid's camera behind the start, to the side and up; the pit building's back from the start, out over the infield and up, looking at the
 * building's front that far back and across */
const SIDE = { back: 70, across: -14, up: 8 };
const PITS = { back: -6, across: -5.5, up: 4.5, look: 14, lookAcross: 8 };
const files = {
	read: async (p: string) => new Uint8Array(readFileSync(p)),
	list: async (d: string) => readdirSync(d),
	size: async (p: string) => statSync(p).size,
	exists: async (p: string) => existsSync(p),
	write: async (p: string, b: Uint8Array) => writeFileSync(p, b),
};
const lineOf = (l: string, file = "fast_lane"): V3[] => {
	const ai = readAiFile(new Uint8Array(readFileSync(`${AC}/${l}/ai/${file}.ai`)));
	const out: V3[] = [];
	for (let i = 0; i + 2 < ai.points.length; i += 3) out.push([ai.points[i] as number, ai.points[i + 1] as number, ai.points[i + 2] as number]);
	return out;
};

async function main() {
	const layouts = ["guapore"];
	const north = await northOf(files as never, ROOT);
	const { scene, drawn } = await trackScene(files as never, AC, layouts);
	const lines = new Map(layouts.map((l) => [l, lineOf(l)]));
	const light = layoutViews(scene, drawn, lines, SIZE, north).get("guapore") as View;
	const add = (a: V3, b: V3, k = 1): V3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
	const along = (line: V3[], i: number, j: number): V3 => {
		const [a, b] = [line.at(i) as V3, line.at(j) as V3];
		const d = Math.hypot(b[0] - a[0], b[2] - a[2]);
		return [(b[0] - a[0]) / d, 0, (b[2] - a[2]) / d];
	};
	const look = (eye: V3, target: V3, fov: number): View => ({ ...light, eye, target, fov });
	// (or the views of a file instead, TRACK_VIEWS: {"out": folder, "layout": "guapore", "views": [{"name", "eye": [x, y, z], "target", "fov"}]}, in the
	// track's metres: to check a part of the track by eye against a photo; "backs": true paints magenta every face seen from behind, where the games draw
	// nothing: a hole in a model, a face turned the wrong way)
	const asked = process.env.TRACK_VIEWS;
	if (asked) {
		const job = JSON.parse(readFileSync(asked, "utf8")) as { out: string; layout?: string; backs?: boolean; views: { name: string; eye: V3; target: V3; fov: number }[] };
		const models = drawn[job.layout ?? "guapore"] as string[];
		const made = await render(
			scene,
			job.views.map((v): Shot => ({ ...look(v.eye, v.target, v.fov), models, size: SIZE, format: "jpeg", backs: job.backs })),
		);
		made.forEach((b, i) => writeFileSync(`${job.out}/${job.views[i]?.name}.jpg`, b));
		console.log(`rendered ${made.length}`);
		return;
	}
	// (the grid: from behind its last rows, a little to the side and up, down the straight to the start)
	const fast = lines.get("guapore") as V3[];
	const ahead = along(fast, -12, 0);
	const side: V3 = [-ahead[2], 0, ahead[0]];
	const start = fast[0] as V3;
	const grid = look(add(add(add(start, ahead, -SIDE.back), side, SIDE.across), [0, 1, 0], SIDE.up), add(start, ahead, -14), 50);
	// (the pit building and its race control, from the infield across the straight)
	const pits = look(
		add(add(add(start, ahead, -PITS.back), side, PITS.across), [0, 1, 0], PITS.up),
		add(add(start, ahead, -PITS.look), side, PITS.lookAcross),
		55,
	);
	const shots: [string, View, string][] = [
		["1-overview", overview(lines.get("guapore") as V3[], { size: SIZE, north, pitch: 38, margin: 0.06 }), "guapore"],
		["2-grid", grid, "guapore"],
		["3-pits", pits, "guapore"],
	];
	const made = await render(
		scene,
		shots.map(([, v, l]): Shot => ({ ...v, models: drawn[l] as string[], size: SIZE, format: "jpeg" })),
	);
	made.forEach((b, i) => writeFileSync(`${OUT}/${shots[i]?.[0]}.jpg`, b));
	console.log(`rendered ${made.length}`);
}

main().then(
	() => require("electron").ipcRenderer.send("done", 0),
	(e) => {
		console.log(`failed: ${e?.stack ?? e}`);
		require("electron").ipcRenderer.send("done", 1);
	},
);

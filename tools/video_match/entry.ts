// The track rendered as the Top Race Editor renders it (its src/engine-window/render.ts: the AC build's models, sun, shadows, sky and grass) from the views
// of a file (TRACK_VIEWS), each its own size: {"layout", "out", "views": [{"name", "eye": [x, y, z], "target", "fov", "size": [w, h]}]}, in the track's
// metres, written as PNG. Run by render.mjs, in Electron.
import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { type Shot, trackScene, type V3 } from "../../../top-race-editor/src/engine/trackrender";
import { render } from "../../../top-race-editor/src/engine-window/render";

const ROOT = resolve(__dirname, "../..");
const track = JSON.parse(readFileSync(`${ROOT}/tools/reference/track.json`, "utf8")) as { layouts?: Record<string, unknown> };
const layouts = Object.keys(track.layouts ?? {});
const files = {
	read: async (p: string) => new Uint8Array(readFileSync(p)),
	list: async (d: string) => readdirSync(d),
	size: async (p: string) => statSync(p).size,
	exists: async (p: string) => existsSync(p),
	write: async (p: string, b: Uint8Array) => writeFileSync(p, b),
};

async function main() {
	const job = JSON.parse(readFileSync(process.env.TRACK_VIEWS as string, "utf8")) as {
		out: string;
		layout?: string;
		views: { name: string; eye: V3; target: V3; fov: number; size: [number, number] }[];
	};
	const ac = `${ROOT}/build/ac/content/tracks/${readdirSync(`${ROOT}/build/ac/content/tracks`)[0]}`;
	const layout = job.layout ?? (layouts[0] as string);
	const { scene, drawn } = await trackScene(files as never, ac, layouts);
	const models = drawn[layout] as string[];
	// (a high sun, as the overcast morning of the newer lap has no hard shadows; shadows cast within 140 m)
	const light = { sun: [0.25, 0.94, 0.22] as V3, shadow: 140 };
	// (a few at a time: each is a whole frame's worth of pictures)
	const step = 12;
	for (let i = 0; i < job.views.length; i += step) {
		const some = job.views.slice(i, i + step);
		const made = await render(
			scene,
			some.map((v): Shot => ({ ...light, eye: v.eye, target: v.target, fov: v.fov, models, size: v.size, format: "png" }) as Shot),
		);
		made.forEach((b, k) => writeFileSync(`${job.out}/${some[k]?.name}.png`, b));
	}
	console.log(`rendered ${job.views.length}`);
}

main().then(
	() => require("electron").ipcRenderer.send("done", 0),
	(e) => {
		console.log(`failed: ${e?.stack ?? e}`);
		require("electron").ipcRenderer.send("done", 1);
	},
);

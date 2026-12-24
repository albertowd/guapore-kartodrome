let node_path = require("node:path");
let node_fs = require("node:fs");
// ../../../top-race-editor/src/engine/acai.ts
/** An AI file read. */
function readAiFile(b) {
	const dv = new DataView(b.buffer, b.byteOffset, b.byteLength);
	const version = dv.getInt32(0, true);
	const n = dv.getInt32(4, true);
	if (n < 0 || 16 + n * 20 > b.length) throw new Error(`not an AI line (${n} points in ${b.length} bytes)`);
	const points = new Float32Array(n * 3);
	const along = new Float32Array(n);
	for (let i = 0; i < n; i++) {
		const at = 16 + i * 20;
		for (let c = 0; c < 3; c++) points[i * 3 + c] = dv.getFloat32(at + c * 4, true);
		along[i] = dv.getFloat32(at + 12, true);
	}
	let p = 16 + n * 20;
	let extra = null;
	if (b.length >= p + 4 && dv.getInt32(p, true) === n) {
		extra = new Float32Array(n * 18);
		for (let i = 0; i < n * 18; i++) extra[i] = dv.getFloat32(p + 4 + i * 4, true);
		p += 4 + n * 72;
	}
	const grid = b.length >= p + 4 && dv.getInt32(p, true) ? readGrid(dv, p) : null;
	return {
		version,
		points,
		along,
		extra,
		grid
	};
}
/** A lap's line's grid, as an AI file has it from p. */
function readGrid(dv, p) {
	const fl = (k) => dv.getFloat32(p + 4 + k * 4, true);
	const near = dv.getInt32(p + 28, true);
	const cell = dv.getFloat32(p + 32, true);
	const nx = dv.getInt32(p + 36, true);
	let q = p + 40;
	const nz = dv.getInt32(q, true);
	const cells = new Int32Array(nx * nz * near);
	for (let i = 0; i < nx; i++) {
		q += 4;
		for (let j = 0; j < nz; j++) {
			q += 4;
			for (let k = 0; k < near; k++, q += 4) cells[(i * nz + j) * near + k] = dv.getInt32(q, true);
		}
	}
	return {
		hi: [
			fl(0),
			fl(1),
			fl(2)
		],
		lo: [
			fl(3),
			fl(4),
			fl(5)
		],
		near,
		cell,
		nx,
		nz,
		cells
	};
}
// ../../../top-race-editor/src/engine/compass.ts
/** The way to a track's true north, its x and z: +z, turned as its location.json says (its theta: east, north = R(theta) (-x, z)); no location: +z. */
async function northOf(files, project) {
	const p = `${project}/tools/reference/elevation/location.json`;
	if (!await files.exists(p)) return [0, 1];
	const { theta } = JSON.parse(new TextDecoder().decode(await files.read(p)).replace(/^﻿/, ""));
	return theta ? [-Math.sin(theta), Math.cos(theta)] : [0, 1];
}
// ../../../top-race-editor/src/engine/bin.ts
const latin1 = {
	decode(b) {
		let s = "";
		for (let i = 0; i < b.length; i += 8192) s += String.fromCodePoint(...b.subarray(i, i + 8192));
		return s;
	},
	encode(s) {
		const out = new Uint8Array(s.length);
		for (let i = 0; i < s.length; i++) out[i] = (s.codePointAt(i) ?? 0) & 255;
		return out;
	}
};
/** Reads numbers and strings one after another. */
var Reader = class {
	b;
	view;
	p = 0;
	constructor(b) {
		this.b = b;
		this.view = new DataView(b.buffer, b.byteOffset, b.byteLength);
	}
	i32() {
		const v = this.view.getInt32(this.p, true);
		this.p += 4;
		return v;
	}
	u8() {
		return this.b[this.p++];
	}
	f32() {
		const v = this.view.getFloat32(this.p, true);
		this.p += 4;
		return v;
	}
	f32s(n) {
		const out = [];
		for (let i = 0; i < n; i++) out.push(this.f32());
		return out;
	}
	raw(n) {
		if (this.p + n > this.b.length) throw new Error(`read past the end (${this.p + n} of ${this.b.length} bytes)`);
		const out = this.b.slice(this.p, this.p + n);
		this.p += n;
		return out;
	}
	/** A string: its length (int32), then its bytes, latin-1. */
	str() {
		return latin1.decode(this.raw(this.i32()));
	}
};
const CRC_TABLE = (() => {
	const t = /* @__PURE__ */ new Uint32Array(256);
	for (let n = 0; n < 256; n++) {
		let c = n;
		for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ c >>> 1 : c >>> 1;
		t[n] = c >>> 0;
	}
	return t;
})();
/** CRC-32 (zip's and PNG's) of some bytes, on from a CRC before. */
function crc32(b, crc = 0) {
	let c = ~crc >>> 0;
	for (const x of b) c = CRC_TABLE[(c ^ x) & 255] ^ c >>> 8;
	return ~c >>> 0;
}
/** Bytes deflated by the platform (a CompressionStream): raw (zip's), or with zlib's frame (PNG's). */
async function deflate(b, format) {
	const s = new Blob([b]).stream().pipeThrough(new CompressionStream(format));
	return new Uint8Array(await new Response(s).arrayBuffer());
}
function parse(b) {
	const r = new Reader(b);
	if (latin1.decode(r.raw(6)) !== "sc6969") throw new Error("not a kn5");
	const version = r.i32();
	const extra = version > 5 ? r.i32() : null;
	const textures = [];
	for (let n = r.i32(); n > 0; n--) {
		const active = r.i32();
		const name = r.str();
		textures.push({
			name,
			active,
			data: r.raw(r.i32())
		});
	}
	const materials = [];
	for (let n = r.i32(); n > 0; n--) {
		const name = r.str();
		const shader = r.str();
		const blend = r.u8();
		const alpha_tested = r.u8();
		const depth_mode = version > 4 ? r.i32() : null;
		const props = [];
		for (let k = r.i32(); k > 0; k--) {
			const pname = r.str();
			props.push({
				name: pname,
				value: r.f32(),
				rest: r.raw(36)
			});
		}
		const slots = [];
		for (let k = r.i32(); k > 0; k--) {
			const sampler = r.str();
			slots.push({
				sampler,
				slot: r.i32(),
				name: r.str()
			});
		}
		materials.push({
			name,
			shader,
			blend,
			alpha_tested,
			depth_mode,
			props,
			textures: slots
		});
	}
	const root = node(r);
	if (r.p !== b.length) throw new Error(`kn5 has ${b.length - r.p} bytes past its node tree`);
	return {
		version,
		extra,
		textures,
		materials,
		root
	};
}
function node(r) {
	const kind = r.i32();
	const name = r.str();
	const kids = r.i32();
	const active = r.u8();
	let n;
	if (kind === 1) n = {
		kind,
		name,
		active,
		matrix: r.f32s(16),
		children: []
	};
	else if (kind === 2) {
		const cast_shadows = r.u8();
		const visible = r.u8();
		const transparent = r.u8();
		const vc = r.i32();
		const verts = new Float32Array(r.raw(vc * 11 * 4).buffer);
		const ic = r.i32();
		n = {
			kind,
			name,
			active,
			cast_shadows,
			visible,
			transparent,
			verts,
			faces: new Uint16Array(r.raw(ic * 2).buffer),
			material: r.i32(),
			layer: r.i32(),
			lod_in: r.f32(),
			lod_out: r.f32(),
			sphere: r.f32s(4),
			renderable: r.u8(),
			children: []
		};
	} else throw new Error(`kn5 node ${JSON.stringify(name)} is of kind ${kind}, which is not read`);
	for (let k = 0; k < kids; k++) n.children.push(node(r));
	return n;
}
const identity = () => new Float64Array([
	1,
	0,
	0,
	0,
	0,
	1,
	0,
	0,
	0,
	0,
	1,
	0,
	0,
	0,
	0,
	1
]);
/** a b: a first, then b (row vectors). */
function mul(a, b) {
	const out = /* @__PURE__ */ new Float64Array(16);
	for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
		let s = 0;
		for (let k = 0; k < 4; k++) s += a[i * 4 + k] * b[k * 4 + j];
		out[i * 4 + j] = s;
	}
	return out;
}
/** Every node with the matrix taking its vertices to the model's space (row vectors). */
function* walk(n, parent) {
	let m = parent ?? identity();
	if (n.kind === 1) m = mul(n.matrix, m);
	yield [n, m];
	for (const c of n.children) yield* walk(c, m);
}
// ../../../top-race-editor/src/engine/order.ts
/** a before b (-1), after it (1), or the same (0), by their code units */
const byCodePoint = (a, b) => Number(a > b) - Number(a < b);
// ../../../top-race-editor/src/engine/dds.ts
/** zlib's inflate (the platform's: a DecompressionStream). */
async function inflate(b) {
	const s = new Blob([b]).stream().pipeThrough(new DecompressionStream("deflate"));
	return new Uint8Array(await new Response(s).arrayBuffer());
}
/** Whether bytes are a PNG (its signature's first four). */
const isPng = (b) => b.length > 8 && b[0] === 137 && b[1] === 80 && b[2] === 78 && b[3] === 71;
/** A PNG's chunks read up to IEND: its size and colour type (IHDR's, checked to be a kind the track's textures are) and its IDAT chunks' bytes, joined. */
function pngChunks(b, dv) {
	let p = 8;
	let width = 0;
	let height = 0;
	let type = 0;
	const idat = [];
	while (p + 8 <= b.length) {
		const len = dv.getUint32(p);
		const kind = String.fromCodePoint(...b.subarray(p + 4, p + 8));
		const body = b.subarray(p + 8, p + 8 + len);
		if (kind === "IHDR") {
			width = dv.getUint32(p + 8);
			height = dv.getUint32(p + 12);
			const depth = body[8];
			type = body[9];
			if (depth !== 8 || ![
				0,
				2,
				4,
				6
			].includes(type) || body[12] !== 0) throw new Error(`a PNG of a kind the track's textures are not (depth ${depth}, type ${type}, interlace ${body[12]})`);
		} else if (kind === "IDAT") idat.push(body);
		else if (kind === "IEND") break;
		p += 12 + len;
	}
	const all = new Uint8Array(idat.reduce((n, c) => n + c.length, 0));
	let o = 0;
	for (const c of idat) {
		all.set(c, o);
		o += c.length;
	}
	return {
		width,
		height,
		type,
		idat: all
	};
}
/** Paeth's predictor (PNG's filter 4): of the bytes left (a), up (u) and up-left (c), the one nearest a + u - c. */
function paeth(a, u, c) {
	const pp = a + u - c;
	const pa = Math.abs(pp - a);
	const pb = Math.abs(pp - u);
	const pc = Math.abs(pp - c);
	if (pa <= pb && pa <= pc) return a;
	return pb <= pc ? u : c;
}
/** A PNG byte v unfiltered by its row's filter f, from the bytes left (a), up (u) and up-left (c) of it (before it is taken to 0-255). */
function unfiltered(f, v, a, u, c) {
	if (f === 0) return v;
	if (f === 1) return v + a;
	if (f === 2) return v + u;
	if (f === 3) return v + (a + u >> 1);
	if (f === 4) return v + paeth(a, u, c);
	throw new Error(`a PNG row of filter ${f}`);
}
/** A PNG's inflated rows unfiltered: each row's filter byte, then its bytes, bpp to a pixel. */
function unfilterRows(raw, width, height, bpp) {
	const stride = width * bpp;
	const data = new Uint8Array(height * stride);
	for (let y = 0; y < height; y++) {
		const f = raw[y * (stride + 1)];
		const src = y * (stride + 1) + 1;
		const row = y * stride;
		for (let x = 0; x < stride; x++) {
			const v = raw[src + x];
			const a = x >= bpp ? data[row + x - bpp] : 0;
			const u = y > 0 ? data[row - stride + x] : 0;
			const c = y > 0 && x >= bpp ? data[row - stride + x - bpp] : 0;
			data[row + x] = unfiltered(f, v, a, u, c) & 255;
		}
	}
	return data;
}
/** A PNG of 8-bit RGB, RGBA, grey or grey with alpha, not interlaced (as a track keeps its textures), read as Pillow reads it (grey as RGB, grey with alpha as
* RGBA). */
async function readPng(b) {
	const dv = new DataView(b.buffer, b.byteOffset, b.byteLength);
	if (dv.getUint32(0) !== 0x89504e47) throw new Error("not a PNG");
	const { width, height, type, idat } = pngChunks(b, dv);
	const raw = await inflate(idat);
	const bpp = {
		0: 1,
		2: 3,
		4: 2,
		6: 4
	}[type];
	const data = unfilterRows(raw, width, height, bpp);
	if (type === 2 || type === 6) return {
		width,
		height,
		mode: type === 6 ? "RGBA" : "RGB",
		data
	};
	const n = width * height;
	const so = type === 4 ? 4 : 3;
	const wide = new Uint8Array(n * so);
	for (let i = 0; i < n; i++) {
		const g = data[i * bpp];
		wide[i * so] = g;
		wide[i * so + 1] = g;
		wide[i * so + 2] = g;
		if (so === 4) wide[i * so + 3] = data[i * bpp + 1];
	}
	return {
		width,
		height,
		mode: so === 4 ? "RGBA" : "RGB",
		data: wide
	};
}
/** Image.convert(mode): RGB to RGBA its alpha 255; RGBA to RGB its alpha dropped. */
function convert(im, mode) {
	if (im.mode === mode) return im;
	const n = im.width * im.height;
	const out = new Uint8Array(n * (mode === "RGBA" ? 4 : 3));
	const si = im.mode === "RGBA" ? 4 : 3;
	const so = mode === "RGBA" ? 4 : 3;
	for (let i = 0; i < n; i++) {
		out[i * so] = im.data[i * si];
		out[i * so + 1] = im.data[i * si + 1];
		out[i * so + 2] = im.data[i * si + 2];
		if (so === 4) out[i * so + 3] = 255;
	}
	return {
		width: im.width,
		height: im.height,
		mode,
		data: out
	};
}
// ../../../top-race-editor/src/engine/beamng/images.ts
/** The PNG colour type of each channel count: grey, RGB, RGBA. */
const COLOUR_TYPE = {
	1: 0,
	3: 2,
	4: 6
};
/** An 8-bit PNG: rows of width pixels of channels bytes (1 grey, 3 RGB, 4 RGBA), row after row. */
async function writePng(data, width, height, channels) {
	const stride = width * channels;
	const raw = new Uint8Array(height * (1 + stride));
	for (let r = 0; r < height; r++) raw.set(data.subarray(r * stride, (r + 1) * stride), r * (1 + stride) + 1);
	const chunk = (type, body) => {
		const td = new Uint8Array(4 + body.length);
		td.set(new TextEncoder().encode(type));
		td.set(body, 4);
		const w = new Uint8Array(12 + body.length);
		const dv = new DataView(w.buffer);
		dv.setUint32(0, body.length);
		w.set(td, 4);
		dv.setUint32(8 + body.length, crc32(td));
		return w;
	};
	const head = /* @__PURE__ */ new Uint8Array(13);
	const hv = new DataView(head.buffer);
	hv.setUint32(0, width);
	hv.setUint32(4, height);
	head[8] = 8;
	head[9] = COLOUR_TYPE[channels];
	const parts = [
		Uint8Array.from([
			137,
			80,
			78,
			71,
			13,
			10,
			26,
			10
		]),
		chunk("IHDR", head),
		chunk("IDAT", await deflate(raw, "deflate")),
		chunk("IEND", /* @__PURE__ */ new Uint8Array(0))
	];
	const out = new Uint8Array(parts.reduce((a, p) => a + p.length, 0));
	let at = 0;
	for (const p of parts) {
		out.set(p, at);
		at += p.length;
	}
	return out;
}
// ../../../top-race-editor/src/engine/grassblades.ts
const SEED = 7;
/** A seeded random stream (mulberry32): uniform in [0, 1). */
function seeded(seed) {
	let a = seed >>> 0;
	return () => {
		a = a + 0x6d2b79f5 >>> 0;
		let t = a;
		t = Math.imul(t ^ t >>> 15, t | 1);
		t ^= t + Math.imul(t ^ t >>> 7, t | 61);
		return ((t ^ t >>> 14) >>> 0) / 4294967296;
	};
}
const uniform = (r, lo, hi) => lo + (hi - lo) * r();
const normal = (r, mu, sd) => mu + sd * Math.sqrt(-2 * Math.log(Math.max(r(), 1e-12))) * Math.cos(2 * Math.PI * r());
/** A convex polygon filled into an RGBA picture (w by h), its pixels' centres inside it. */
function fill(px, w, h, poly, col) {
	const ys = poly.map((p) => p[1]);
	for (let y = Math.max(0, Math.floor(Math.min(...ys))); y <= Math.min(h - 1, Math.ceil(Math.max(...ys))); y++) {
		const cy = y + .5;
		const xs = [];
		poly.forEach((a, i) => {
			const b = poly[(i + 1) % poly.length];
			if (a[1] <= cy && b[1] > cy || b[1] <= cy && a[1] > cy) xs.push(a[0] + (cy - a[1]) * (b[0] - a[0]) / (b[1] - a[1]));
		});
		if (xs.length < 2) continue;
		const x0 = Math.max(0, Math.ceil(Math.min(...xs) - .5));
		const x1 = Math.min(w - 1, Math.floor(Math.max(...xs) - .5));
		for (let x = x0; x <= x1; x++) px.set(col, (y * w + x) * 4);
	}
}
/** The blades: a clump of thin tapered blades in the photo's grass greens, clear round them (what shows through the blades' own colour at its edges, not
* black); and what shows of it, a grey map. */
async function bladesTexture() {
	const r = seeded(SEED);
	const w = 256;
	const h = 256;
	const px = new Uint8Array(w * h * 4);
	for (let i = 0; i < w * h; i++) px.set([
		70,
		90,
		45,
		0
	], i * 4);
	for (let k = 0; k < 70; k++) {
		const x = uniform(r, .1, .9) * w;
		const top = uniform(r, 0, .45) * h;
		const lean = normal(r, 0, .12) * w;
		const half = uniform(r, 1.5, 3.5);
		const g = uniform(r, .75, 1.15);
		const col = [
			72,
			98,
			44
		].map((c) => Math.min(255, Math.floor(c * g)));
		fill(px, w, h, [
			[x - half, h],
			[x + half, h],
			[x + lean + .4, top],
			[x + lean - .4, top]
		], [...col, 255]);
	}
	const alpha = new Uint8Array(w * h);
	for (let i = 0; i < w * h; i++) alpha[i] = px[i * 4 + 3];
	return {
		png: await writePng(px, w, h, 4),
		opacity: await writePng(alpha, w, h, 1)
	};
}
// ../../../top-race-editor/src/engine/rendergrass.ts
/** a clump's height and width, metres */
const GRASS_HEIGHT = [.22, .42];
const GRASS_WIDTH = .55;
/** the cells of what lies over the ground, metres a side */
const CELL = .3;
/** A line of an ini with its comment out: from the first ; that no line break follows. */
function uncommented(l) {
	const from = Math.max(l.lastIndexOf("\r"), l.lastIndexOf("\u2028"), l.lastIndexOf("\u2029")) + 1;
	const at = l.indexOf(";", from);
	return at < 0 ? l : l.slice(0, at);
}
/** A line of an ini as its key (capitals and _, before its =) and its value (trimmed, all on one line), or null. */
function keyValue(l) {
	const t = l.trimStart();
	const key = /^[A-Z_]+/.exec(t)?.[0];
	if (!key) return null;
	const after = t.slice(key.length).trimStart();
	if (!after.startsWith("=")) return null;
	const value = after.slice(1).trim();
	return /[\n\r\u2028\u2029]/.test(value) ? null : [key, value];
}
/** [GRASS_FX]'s meshes and occluding materials, out an ext_config.ini (none: null). */
function grassConfig(ini) {
	const lines = ini.split(/\r?\n/);
	const at = lines.findIndex((l) => l.trim().toUpperCase() === "[GRASS_FX]");
	if (at < 0) return null;
	const body = lines.slice(at + 1);
	const end = body.findIndex((l) => /^\s*\[/.test(l));
	const keys = /* @__PURE__ */ new Map();
	for (const l of end < 0 ? body : body.slice(0, end)) {
		const m = keyValue(uncommented(l));
		if (m) keys.set(m[0], m[1]);
	}
	const list = (k) => (keys.get(k) ?? "").split(",").map((s) => s.trim()).filter(Boolean);
	const meshes = list("GRASS_MESHES");
	return meshes.length ? {
		meshes,
		occluding: list("OCCLUDING_MATERIALS")
	} : null;
}
/** Whether the ground's colour (linear RGB, 0..1) is one grass grows on: green over its red and blue, not black. */
function isGreen(c) {
	const [r, g, b] = c;
	return g > .004 && (g - Math.max(r, b)) / g > .08;
}
/** The clumps within radius of centre (x, z): as kn5 vertices (11 floats: position, normal up, uv, and its tint, the ground's colour, where a kn5 has its
* tangent) and their faces. Each ground its triangles and its colour at a uv (linear RGB). */
function grassAround(ground, over, centre, radius, density = 5) {
	const [cx, cz] = centre;
	const x0 = cx - radius;
	const z0 = cz - radius;
	const n = Math.ceil(2 * radius / CELL);
	const top = new Float32Array(n * n).fill(-1e400);
	for (const t of over) rasterise(t.P, x0, z0, n, top);
	const f = {
		cx,
		cz,
		radius,
		x0,
		z0,
		n,
		top,
		r: seeded(11),
		verts: [],
		faces: []
	};
	let clumps = 0;
	for (const { tris, colourAt } of ground) {
		const { P, UV } = tris;
		if (!UV) continue;
		for (let i = 0; i + 8 < P.length; i += 9) clumps += growOn(f, P, UV, i, density, colourAt);
	}
	return {
		verts: new Float32Array(f.verts),
		faces: new Uint32Array(f.faces),
		clumps
	};
}
/** The clumps on a ground's triangle (at i in P, its uv at i / 9 * 6 in UV): as many as its area at density, by chance, of those the ones that grow; how many
* did (none off the square round the centre). */
function growOn(f, P, UV, i, density, colourAt) {
	const { x0, z0, radius, r } = f;
	const ax = P[i];
	const az = P[i + 2];
	const bx = P[i + 3];
	const bz = P[i + 5];
	const qx = P[i + 6];
	const qz = P[i + 8];
	if (Math.max(ax, bx, qx) < x0 || Math.min(ax, bx, qx) > x0 + 2 * radius) return 0;
	if (Math.max(az, bz, qz) < z0 || Math.min(az, bz, qz) > z0 + 2 * radius) return 0;
	const want = Math.abs((bx - ax) * (qz - az) - (qx - ax) * (bz - az)) / 2 * density;
	let k = Math.floor(want) + (r() < want - Math.floor(want) ? 1 : 0);
	let grown = 0;
	for (; k > 0; k--) if (clumpOn(f, P, UV, i, colourAt)) grown++;
	return grown;
}
/** A clump at a point at random on a ground's triangle, where it grows: within the radius, nothing over it, the ground green there. Whether it grew. */
function clumpOn(f, P, UV, i, colourAt) {
	const { cx, cz, radius, x0, z0, n, top, r } = f;
	let s = r();
	let w = r();
	if (s + w > 1) [s, w] = [1 - s, 1 - w];
	const at = (o) => P[i + o] + s * (P[i + 3 + o] - P[i + o]) + w * (P[i + 6 + o] - P[i + o]);
	const x = at(0);
	const y = at(1);
	const z = at(2);
	if (Math.hypot(x - cx, z - cz) > radius) return false;
	if (top[Math.floor((x - x0) / CELL) + Math.floor((z - z0) / CELL) * n] > y - .12) return false;
	const j = i / 9 * 6;
	const c = colourAt(UV[j] + s * (UV[j + 2] - UV[j]) + w * (UV[j + 4] - UV[j]), UV[j + 1] + s * (UV[j + 3] - UV[j + 1]) + w * (UV[j + 5] - UV[j + 1]));
	if (!isGreen(c)) return false;
	clump(f.verts, f.faces, [
		x,
		y,
		z
	], c, r);
	return true;
}
/** A clump's two quads (the texture's v down from its top, as a kn5's). */
function clump(verts, faces, p, c, r) {
	const h = GRASS_HEIGHT[0] + r() * (GRASS_HEIGHT[1] - GRASS_HEIGHT[0]);
	const w = GRASS_WIDTH * (.8 + r() * .4);
	const turn = r() * Math.PI;
	const tilt = [(r() - .5) * .25, (r() - .5) * .25];
	const shade = .85 + r() * .3;
	const tint = c.map((v) => v * shade);
	for (let q = 0; q < 2; q++) {
		const a = turn + q * Math.PI / 2;
		const dx = Math.cos(a) * w / 2;
		const dz = Math.sin(a) * w / 2;
		const base = verts.length / 11;
		const corners = [
			[
				p[0] - dx,
				p[1] - .03,
				p[2] - dz,
				0,
				1
			],
			[
				p[0] + dx,
				p[1] - .03,
				p[2] + dz,
				1,
				1
			],
			[
				p[0] + dx + tilt[0] * h,
				p[1] + h,
				p[2] + dz + tilt[1] * h,
				1,
				0
			],
			[
				p[0] - dx + tilt[0] * h,
				p[1] + h,
				p[2] - dz + tilt[1] * h,
				0,
				0
			]
		];
		for (const [x, y, z, u, v] of corners) verts.push(x, y, z, 0, 1, 0, u, v, ...tint);
		faces.push(base, base + 1, base + 2, base, base + 2, base + 3);
	}
}
/** The highest point of each cell a triangle covers (its centre inside it), into top. */
function rasterise(P, x0, z0, n, top) {
	for (let i = 0; i + 8 < P.length; i += 9) rasteriseOne(P, i, x0, z0, n, top);
}
/** The highest point of each cell one triangle (at i in P) covers, into top. */
function rasteriseOne(P, i, x0, z0, n, top) {
	const ax = P[i];
	const ay = P[i + 1];
	const az = P[i + 2];
	const bx = P[i + 3];
	const by = P[i + 4];
	const bz = P[i + 5];
	const qx = P[i + 6];
	const qy = P[i + 7];
	const qz = P[i + 8];
	const i0 = Math.max(0, Math.floor((Math.min(ax, bx, qx) - x0) / CELL));
	const i1 = Math.min(n - 1, Math.floor((Math.max(ax, bx, qx) - x0) / CELL));
	const k0 = Math.max(0, Math.floor((Math.min(az, bz, qz) - z0) / CELL));
	const k1 = Math.min(n - 1, Math.floor((Math.max(az, bz, qz) - z0) / CELL));
	if (i0 > i1 || k0 > k1) return;
	const d = (bz - qz) * (ax - qx) + (qx - bx) * (az - qz);
	if (Math.abs(d) < 1e-6) return;
	const e = -.5 * (CELL / Math.max(Math.sqrt(Math.abs(d)), CELL));
	for (let k = k0; k <= k1; k++) for (let j = i0; j <= i1; j++) {
		const x = x0 + (j + .5) * CELL;
		const z = z0 + (k + .5) * CELL;
		const l1 = ((bz - qz) * (x - qx) + (qx - bx) * (z - qz)) / d;
		const l2 = ((qz - az) * (x - qx) + (ax - qx) * (z - qz)) / d;
		const l3 = 1 - l1 - l2;
		if (l1 < e || l2 < e || l3 < e) continue;
		const y = l1 * ay + l2 * by + l3 * qy;
		const c = j + k * n;
		if (y > top[c]) top[c] = y;
	}
}
// ../../../top-race-editor/src/engine/trackrender.ts
const sub$1 = (a, b) => [
	a[0] - b[0],
	a[1] - b[1],
	a[2] - b[2]
];
const add = (a, b, k = 1) => [
	a[0] + b[0] * k,
	a[1] + b[1] * k,
	a[2] + b[2] * k
];
const dot$1 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross$1 = (a, b) => [
	a[1] * b[2] - a[2] * b[1],
	a[2] * b[0] - a[0] * b[2],
	a[0] * b[1] - a[1] * b[0]
];
const unit$1 = (a) => {
	const l = Math.hypot(...a) || 1;
	return [
		a[0] / l,
		a[1] / l,
		a[2] / l
	];
};
const rad = (deg) => deg * Math.PI / 180;
/** The way to the sun: so many degrees up, its bearing so many degrees round from behind the eye (the place lit from a side, its shadows falling across the
* picture). */
function sunFor(look, round = 50, up = 40) {
	const back = unit$1([
		-look[0],
		0,
		-look[2]
	]);
	const a = rad(round);
	const h = [
		back[0] * Math.cos(a) - back[2] * Math.sin(a),
		0,
		back[0] * Math.sin(a) + back[2] * Math.cos(a)
	];
	return unit$1([
		h[0] * Math.cos(rad(up)),
		Math.sin(rad(up)),
		h[2] * Math.cos(rad(up))
	]);
}
/** Where a point is in a view's picture (x, y each -1..1; null: behind the eye). */
function projected(p, eye, fwd, right, up, t, aspect) {
	const d = sub$1(p, eye);
	const z = dot$1(d, fwd);
	if (z <= 0) return null;
	return [dot$1(d, right) / (z * t * aspect), dot$1(d, up) / (z * t)];
}
/** A line's middle: the mean of its points (none: the origin). */
function middleOf(line) {
	const n = line.length || 1;
	const c = [
		0,
		0,
		0
	];
	for (const p of line) for (let k = 0; k < 3; k++) c[k] = c[k] + p[k] / n;
	return c;
}
/** AC's preview of a layout: its lap (its line, AC's axes) seen from above at a slant (pitch degrees down) from its south, north up in the picture (north: the
* way there, x and z; +z where not given), as near as has all of it in the picture (margin its share left round it). */
function overview(line, o) {
	const fov = o.fov ?? 36;
	const pitch = rad(o.pitch ?? 45);
	const margin = o.margin ?? .1;
	const c = middleOf(line);
	const [nx, nz] = o.north ?? [0, 1];
	const d = unit$1([
		nx,
		0,
		nz
	]);
	const fwd = unit$1([
		d[0] * Math.cos(pitch),
		-Math.sin(pitch),
		d[2] * Math.cos(pitch)
	]);
	const right = unit$1(cross$1(fwd, [
		0,
		1,
		0
	]));
	const up = cross$1(right, fwd);
	const t = Math.tan(rad(fov) / 2);
	const aspect = o.size[0] / o.size[1];
	const fits = (dist, shift) => {
		const eye = add(add(add(c, fwd, -dist), right, shift[0]), up, shift[1]);
		let lo = [1e400, 1e400];
		let hi = [-1e400, -1e400];
		for (const p of line) {
			const q = projected(p, eye, fwd, right, up, t, aspect);
			if (!q) return null;
			lo = [Math.min(lo[0], q[0]), Math.min(lo[1], q[1])];
			hi = [Math.max(hi[0], q[0]), Math.max(hi[1], q[1])];
		}
		return {
			lo,
			hi,
			eye
		};
	};
	let lo = 1;
	let hi = 1e5;
	let shift = [0, 0];
	for (let i = 0; i < 3; i++) {
		lo = 1;
		hi = 1e5;
		for (let k = 0; k < 50; k++) {
			const mid = Math.sqrt(lo * hi);
			const f = fits(mid, shift);
			if (f && Math.max(-f.lo[0], f.hi[0], -f.lo[1], f.hi[1]) <= 1 - margin) hi = mid;
			else lo = mid;
		}
		const f = fits(hi, shift);
		if (!f) break;
		const off = [(f.lo[0] + f.hi[0]) / 2, (f.lo[1] + f.hi[1]) / 2];
		shift = [shift[0] + off[0] * hi * t * aspect, shift[1] + off[1] * hi * t];
	}
	const eye = add(add(add(c, fwd, -hi), right, shift[0]), up, shift[1]);
	let reach = 0;
	for (const p of line) reach = Math.max(reach, Math.hypot(p[0] - c[0], p[2] - c[2]));
	return {
		eye,
		target: add(eye, fwd, hi),
		fov,
		sun: sunFor(fwd, 70, 42),
		shadow: reach * 1.3 + 30
	};
}
/** the grass of a view from near the ground: round between its eye and target, and some way past */
const grassFor = (eye, target) => ({
	at: [(eye[0] + target[0]) / 2, (eye[2] + target[2]) / 2],
	radius: Math.hypot(target[0] - eye[0], target[2] - eye[2]) / 2 + 45
});
/** A model's box (its seen meshes' corners where they stand); none seen: null. */
function modelBox(kn5) {
	const lo = [
		1e400,
		1e400,
		1e400
	];
	const hi = [
		-1e400,
		-1e400,
		-1e400
	];
	for (const [n, m] of walk(kn5.root)) {
		if (n.kind !== 2 || !n.visible || !n.active) continue;
		for (let i = 0; i + 2 < n.verts.length; i += 11) for (let j = 0; j < 3; j++) {
			const v = n.verts[i] * m[j] + n.verts[i + 1] * m[4 + j] + n.verts[i + 2] * m[8 + j] + m[12 + j];
			lo[j] = Math.min(lo[j], v);
			hi[j] = Math.max(hi[j], v);
		}
	}
	return lo[0] <= hi[0] ? [lo, hi] : null;
}
/** a gantry's own mesh: a start lamp of it, working or still, or its board */
const GANTRY_MESH = /^((KS|NO)_START_LIGHT_\d+|GANTRY_BOARD)$/;
/** The gantries' models among a track's: those with a gantry's own mesh among theirs (the models given: a gantry working in every layout has no still twin),
* and those the build stands still where a layout has it so (<model>_still: it and the one working of its name). */
function gantryModels(files, models = {}) {
	const all = new Set(files);
	const out = /* @__PURE__ */ new Set();
	for (const [f, k] of Object.entries(models)) if (all.has(f) && [...walk(k.root)].some(([n]) => GANTRY_MESH.test(n.name))) out.add(f);
	for (const f of all) {
		const still = /^(.*)_still\.kn5$/i.exec(f);
		if (!still) continue;
		out.add(f);
		const working = `${still[1]}.kn5`;
		if (all.has(working)) out.add(working);
	}
	return [...out].sort(byCodePoint);
}
/** A gantry's picture: seen from the track before it (its lap's line, AC's axes), a little to a side and a driver's height up, all its width in the picture;
* the lap running under it nowhere: null. */
function gantryView(box, line, size, fov = 50) {
	const [lo, hi] = box;
	const c = [
		(lo[0] + hi[0]) / 2,
		(lo[1] + hi[1]) / 2,
		(lo[2] + hi[2]) / 2
	];
	let k = -1;
	let best = 20;
	line.forEach((p, i) => {
		const d = Math.hypot(p[0] - c[0], p[2] - c[2]);
		if (d < best) {
			best = d;
			k = i;
		}
	});
	if (k < 0) return null;
	const n = line.length;
	const a = line[(k - 3 + n) % n];
	const b = line[(k + 3) % n];
	const f = unit$1([
		b[0] - a[0],
		0,
		b[2] - a[2]
	]);
	const side = [
		-f[2],
		0,
		f[0]
	];
	const ground = line[k][1];
	const width = Math.hypot(hi[0] - lo[0], hi[2] - lo[2]);
	const across = Math.tan(rad(fov) / 2) * (size[0] / size[1]);
	const far = Math.max(8, width / 2 / (across * .66));
	const at = [
		c[0],
		ground + (hi[1] - ground) * .55,
		c[2]
	];
	const eye = add(add(add([
		c[0],
		ground,
		c[2]
	], f, -far), side, far * .18), [
		0,
		1,
		0
	], 1.7);
	return {
		eye,
		target: at,
		fov,
		sun: sunFor(sub$1(at, eye), 65, 35),
		shadow: 140,
		grass: grassFor(eye, at)
	};
}
/** A layout's picture's view: the gantry its lap runs under (the nearest its line of those given), else its lap from above at a slant. */
function layoutView(line, gantries, size, north) {
	const under = gantries.map((g) => ({
		g,
		d: Math.min(...line.map((p) => Math.hypot(p[0] - (g[0][0] + g[1][0]) / 2, p[2] - (g[0][2] + g[1][2]) / 2)))
	})).filter((x) => x.d < 20).sort((a, b) => a.d - b.d);
	for (const { g } of under) {
		const v = gantryView(g, line, size);
		if (v) return v;
	}
	return overview(line, {
		size,
		north
	});
}
/** The file a models list's FILE line names (FILE = name, the spaces round it off); one with only spaces after its = to the list's end names the last of
* them on a line (as the list has always been read), one with none of those names nothing. */
function listedFile(m) {
	if (m[1] !== void 0) return m[1].trimEnd();
	return [...m[0].slice(m[0].lastIndexOf("=") + 1)].findLast((c) => /./.test(c)) ?? null;
}
/** The files a models list (models.ini, models_<layout>.ini) names, in its order. */
const listedFiles = (text) => [...text.matchAll(/^[\t\v\f \u00a0\u1680\u2000-\u200a\u202f\u205f\u3000\ufeff]*FILE\s*=\s*(\S.*)?/gim)].flatMap((m) => {
	const f = listedFile(m);
	return f === null ? [] : [f];
});
/** The models each layout draws (its models_<layout>.ini's files, else models.ini's) and the scene of all of them, out the AC build's track; a layout with
* none: left out. */
async function trackScene(files, out, layouts) {
	const dec = (b) => new TextDecoder().decode(b);
	const listed = async (p) => await files.exists(p) ? listedFiles(dec(await files.read(p))) : null;
	const drawn = {};
	const all = await listed(`${out}/models.ini`);
	for (const lay of layouts) {
		const own = await listed(`${out}/models_${lay}.ini`) ?? all;
		if (own?.length) drawn[lay] = own;
	}
	const models = {};
	for (const f of new Set(Object.values(drawn).flat())) {
		const p = `${out}/${f}`;
		if (await files.exists(p)) models[f] = parse(await files.read(p));
	}
	for (const lay of Object.keys(drawn)) drawn[lay] = drawn[lay].filter((f) => models[f]);
	const ext = `${out}/extension/ext_config.ini`;
	return {
		scene: {
			models,
			grass: await files.exists(ext) ? grassConfig(dec(await files.read(ext))) : null
		},
		drawn
	};
}
/** Each layout's picture's view (layoutView), its lap's line given (AC's axes) and the way to north: the gantries among the models it draws. */
function layoutViews(scene, drawn, lines, size, north) {
	const gantries = gantryModels(Object.keys(scene.models), scene.models);
	const boxes = /* @__PURE__ */ new Map();
	const boxOf = (f) => {
		if (!boxes.has(f)) boxes.set(f, scene.models[f] ? modelBox(scene.models[f]) : null);
		return boxes.get(f) ?? null;
	};
	const out = /* @__PURE__ */ new Map();
	for (const [lay, line] of lines) {
		const own = (drawn[lay] ?? []).filter((f) => gantries.includes(f));
		out.set(lay, layoutView(line, own.map(boxOf).filter((b) => !!b), size, north));
	}
	return out;
}
// ../../../top-race-editor/src/engine/ddsread.ts
const FOURCC = 4;
const DXT = {
	DXT1: 1,
	DXT2: 2,
	DXT3: 2,
	DXT4: 3,
	DXT5: 3
};
/** The 565 colour as RGB. */
function rgb565(c) {
	const r = c >> 11 & 31;
	const g = c >> 5 & 63;
	const b = c & 31;
	return [
		r << 3 | r >> 2,
		g << 2 | g >> 4,
		b << 3 | b >> 2
	];
}
/** A DXT block's bytes: DXT1's 8, the others' 16. */
function blockSize(kind) {
	return kind === 1 ? 8 : 16;
}
/** A DXT3 block's explicit 4-bit alphas. */
function explicitAlpha(b, o, alpha) {
	for (let i = 0; i < 16; i++) {
		const v = b[o + (i >> 1)] >> (i & 1) * 4 & 15;
		alpha[i] = v * 17;
	}
}
/** A DXT5 block's alphas, from its two ends and their 3-bit indices. */
function interpolatedAlpha(b, o, alpha) {
	const a0 = b[o];
	const a1 = b[o + 1];
	const a = [
		a0,
		a1,
		0,
		0,
		0,
		0,
		0,
		0
	];
	if (a0 > a1) for (let i = 1; i < 7; i++) a[i + 1] = Math.round(((7 - i) * a0 + i * a1) / 7);
	else {
		for (let i = 1; i < 5; i++) a[i + 1] = Math.round(((5 - i) * a0 + i * a1) / 5);
		a[6] = 0;
		a[7] = 255;
	}
	let bits = 0;
	for (let i = 5; i >= 0; i--) bits = bits * 256 + b[o + 2 + i];
	for (let i = 0; i < 16; i++) alpha[i] = a[Math.floor(bits / 2 ** (3 * i)) & 7];
}
/** A block's four colours (RGBA each) from its two 565 ends; DXT1's with the first end not over the second: their middle and a clear black. */
function palette(pal, c0, c1, kind) {
	const [r0, g0, b0] = rgb565(c0);
	const [r1, g1, b1] = rgb565(c1);
	pal.set([
		r0,
		g0,
		b0,
		255,
		r1,
		g1,
		b1,
		255
	]);
	if (c0 > c1 || kind !== 1) {
		pal.set([
			(2 * r0 + r1) / 3,
			(2 * g0 + g1) / 3,
			(2 * b0 + b1) / 3,
			255
		], 8);
		pal.set([
			(r0 + 2 * r1) / 3,
			(g0 + 2 * g1) / 3,
			(b0 + 2 * b1) / 3,
			255
		], 12);
	} else {
		pal.set([
			(r0 + r1) / 2,
			(g0 + g1) / 2,
			(b0 + b1) / 2,
			255
		], 8);
		pal.set([
			0,
			0,
			0,
			0
		], 12);
	}
}
/** A block's 16 pixels written at (bx, by), those past the level's sides left out. */
function putBlock(level, bx, by, idx, pal, alpha) {
	const { out, w, h } = level;
	for (let i = 0; i < 16; i++) {
		const x = bx + (i & 3);
		const y = by + (i >> 2);
		if (x >= w || y >= h) continue;
		const k = (idx >>> 2 * i & 3) * 4;
		const p = (y * w + x) * 4;
		out[p] = pal[k];
		out[p + 1] = pal[k + 1];
		out[p + 2] = pal[k + 2];
		out[p + 3] = Math.min(pal[k + 3], alpha[i]);
	}
}
/** A DXT level's blocks as RGBA. */
function blocks(b, at, w, h, kind) {
	const out = new Uint8Array(w * h * 4);
	const size = blockSize(kind);
	const dv = new DataView(b.buffer, b.byteOffset, b.byteLength);
	const pal = /* @__PURE__ */ new Uint8Array(16);
	const alpha = /* @__PURE__ */ new Uint8Array(16);
	const level = {
		out,
		w,
		h
	};
	let o = at;
	for (let by = 0; by < h; by += 4) for (let bx = 0; bx < w; bx += 4, o += size) {
		if (o + size > b.length) return out;
		alpha.fill(255);
		if (kind === 2) explicitAlpha(b, o, alpha);
		else if (kind === 3) interpolatedAlpha(b, o, alpha);
		const c = kind === 1 ? o : o + 8;
		palette(pal, dv.getUint16(c, true), dv.getUint16(c + 2, true), kind);
		putBlock(level, bx, by, dv.getUint32(c + 4, true), pal, alpha);
	}
	return out;
}
/** A channel's mask's shift and width. */
function maskOf(m) {
	if (!m) return [0, 0];
	let s = 0;
	while (!(m >>> s & 1)) s++;
	let n = 0;
	while (m >>> s + n & 1) n++;
	return [s, n];
}
/** A DDS's pixels (RGBA), its largest level no side of which is over max; not one this reads: null. */
function readDds(b, max = 1e400) {
	if (b.length < 128 || b[0] !== 68 || b[1] !== 68 || b[2] !== 83 || b[3] !== 32) return null;
	const dv = new DataView(b.buffer, b.byteOffset, b.byteLength);
	let h = dv.getUint32(12, true);
	let w = dv.getUint32(16, true);
	const mips = Math.max(1, dv.getUint32(28, true));
	const pf = dv.getUint32(80, true);
	const four = String.fromCodePoint(b[84], b[85], b[86], b[87]);
	const bits = dv.getUint32(88, true);
	const kind = pf & FOURCC ? DXT[four] : void 0;
	if (pf & FOURCC && !kind) return null;
	if (!kind && bits !== 32 && bits !== 24) return null;
	const levelSize = (lw, lh) => kind ? Math.ceil(lw / 4) * Math.ceil(lh / 4) * blockSize(kind) : lw * lh * (bits / 8);
	let at = 128;
	for (let level = 0; level < mips - 1 && (w > max || h > max); level++) {
		at += levelSize(w, h);
		w = Math.max(1, w >> 1);
		h = Math.max(1, h >> 1);
	}
	if (at + levelSize(w, h) > b.length) return null;
	if (kind) return {
		width: w,
		height: h,
		mode: "RGBA",
		data: blocks(b, at, w, h, kind)
	};
	const masks = [
		92,
		96,
		100,
		104
	].map((o) => maskOf(dv.getUint32(o, true)));
	const step = bits / 8;
	const out = new Uint8Array(w * h * 4);
	for (let i = 0; i < w * h; i++) {
		let v = 0;
		for (let k = step - 1; k >= 0; k--) v = v * 256 + b[at + i * step + k];
		masks.forEach(([s, n], c) => {
			out[i * 4 + c] = n ? Math.round((Math.floor(v / 2 ** s) & 2 ** n - 1) * 255 / (2 ** n - 1)) : 255;
		});
	}
	return {
		width: w,
		height: h,
		mode: "RGBA",
		data: out
	};
}
// ../../../top-race-editor/src/engine-window/mappreview.ts
/** A big canvas made small, as the format asked. */
async function finished(big, size, format) {
	const small = new OffscreenCanvas(size[0], size[1]);
	const sg = small.getContext("2d");
	sg.imageSmoothingEnabled = true;
	sg.imageSmoothingQuality = "high";
	sg.drawImage(big, 0, 0, size[0], size[1]);
	const blob = await small.convertToBlob(format === "png" ? { type: "image/png" } : {
		type: "image/jpeg",
		quality: .92
	});
	return new Uint8Array(await blob.arrayBuffer());
}
// ../../../top-race-editor/src/engine-window/render.ts
/** drawn this many times larger, then made smaller */
const K = 2;
/** a picture's largest side on the GPU */
const MAX_TEXTURE = 2048;
/** the shadows' map's side */
const SHADOW = 4096;
const SKY_TOP = [
	.24,
	.42,
	.72
];
const SKY_LOW = [
	.68,
	.78,
	.88
];
const SUN = [
	1,
	.95,
	.86
];
const AMBIENT = [
	.58,
	.66,
	.78
];
const MAIN_VS = `#version 300 es
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;
layout(location = 2) in vec2 aUv;
layout(location = 3) in vec3 aTint;
uniform mat4 uModel, uView, uLight;
out vec3 vWorld, vNormal, vTint;
out vec2 vUv;
out vec4 vLight;
void main() {
  vec4 w = uModel * vec4(aPos, 1.0);
  vWorld = w.xyz;
  vTint = aTint;
  vNormal = mat3(uModel) * aNormal;
  vUv = aUv;
  vLight = uLight * w;
  gl_Position = uView * w;
}`;
const MAIN_FS = `#version 300 es
precision highp float;
precision highp sampler2DShadow;
in vec3 vWorld, vNormal, vTint;
in vec2 vUv;
in vec4 vLight;
uniform bool uTinted, uBacks;
uniform sampler2D tDiffuse, tMask, tDetail0, tDetail1, tDetail2, tDetail3;
uniform sampler2DShadow tShadow;
uniform int uDetail; // 0 none, 1 one detail, 2 four by a mask
uniform vec4 uMult;
uniform vec3 uMean0, uMean1, uMean2, uMean3;
uniform float uCut, uBlend, uKa, uKd, uKs, uExp, uHaze, uTexel, uBias;
uniform vec3 uEye, uSun, uSunColour, uAmbient, uSkyLow;
out vec4 colour;

float lit() {
  vec3 p = vLight.xyz / vLight.w * 0.5 + 0.5;
  if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0 || p.z > 1.0) return 1.0;
  float s = 0.0;
  for (int i = -1; i <= 1; i++)
    for (int j = -1; j <= 1; j++) s += texture(tShadow, vec3(p.xy + vec2(i, j) * uTexel, p.z - uBias));
  return s / 9.0;
}

vec3 aces(vec3 x) {
  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

void main() {
  vec4 d = texture(tDiffuse, vUv);
  if (uCut > 0.0 && d.a < uCut) discard;
  vec3 base = d.rgb;
  // (grass: its blades the colour of the ground under it)
  if (uTinted) base *= vTint;
  if (uDetail == 1) base *= texture(tDetail0, vUv * uMult.x).rgb / uMean0;
  else if (uDetail == 2) {
    // (ksMultilayer lays its four details by the world's x and z, each mult how many a metre; its mask by the UV)
    vec4 m = texture(tMask, vUv);
    float sum = m.r + m.g + m.b + m.a;
    if (sum > 0.01) {
      vec2 xz = vWorld.xz;
      vec3 mix4 = m.r * texture(tDetail0, xz * uMult.x).rgb / uMean0
        + m.g * texture(tDetail1, xz * uMult.y).rgb / uMean1
        + m.b * texture(tDetail2, xz * uMult.z).rgb / uMean2
        + m.a * texture(tDetail3, xz * uMult.w).rgb / uMean3;
      base *= mix4 / sum;
    }
  }
  vec3 v = normalize(uEye - vWorld);
  // (the face's own normal toward the eye; the smooth one turned to agree: leaves and walls lit from either side)
  vec3 g = normalize(cross(dFdx(vWorld), dFdy(vWorld)));
  if (dot(g, v) < 0.0) g = -g;
  vec3 n = normalize(vNormal);
  if (!uTinted && dot(n, g) < 0.0) n = -n;
  float sh = lit();
  float ndl = max(dot(n, uSun), 0.0);
  vec3 light = uAmbient * uKa * (0.75 + 0.25 * n.y) + uSunColour * uKd * ndl * sh;
  vec3 h = normalize(uSun + v);
  vec3 c = base * light + uSunColour * uKs * pow(max(dot(n, h), 0.0), max(uExp, 1.0)) * sh * ndl;
  float far = length(uEye - vWorld);
  c = mix(c, uSkyLow, 1.0 - exp(-far * uHaze));
  colour = vec4(pow(aces(c), vec3(1.0 / 2.2)), uBlend > 0.0 ? d.a : 1.0);
  // (a check's shot: what is seen from behind, where the games draw nothing; not the leaves and blades cut out of a picture, nor glass)
  if (uBacks && !gl_FrontFacing && uCut <= 0.0 && uBlend <= 0.0 && !uTinted) colour = vec4(1.0, 0.0, 1.0, 1.0);
}`;
const SHADOW_VS = `#version 300 es
layout(location = 0) in vec3 aPos;
layout(location = 2) in vec2 aUv;
uniform mat4 uModel, uLight;
out vec2 vUv;
void main() {
  vUv = aUv;
  gl_Position = uLight * uModel * vec4(aPos, 1.0);
}`;
const SHADOW_FS = `#version 300 es
precision mediump float;
in vec2 vUv;
uniform sampler2D tDiffuse;
uniform float uCut;
out vec4 colour;
void main() {
  if (uCut > 0.0 && texture(tDiffuse, vUv).a < uCut) discard;
  colour = vec4(1.0);
}`;
const SKY_VS = `#version 300 es
const vec2 P[3] = vec2[3](vec2(-1.0, -1.0), vec2(3.0, -1.0), vec2(-1.0, 3.0));
out vec2 vP;
void main() {
  vP = P[gl_VertexID];
  gl_Position = vec4(vP, 0.0, 1.0);
}`;
const SKY_FS = `#version 300 es
precision highp float;
in vec2 vP;
uniform mat4 uInverse;
uniform vec3 uTop, uLow;
out vec4 colour;
vec3 aces(vec3 x) {
  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}
void main() {
  vec4 a = uInverse * vec4(vP, -1.0, 1.0);
  vec4 b = uInverse * vec4(vP, 1.0, 1.0);
  vec3 ray = normalize(b.xyz / b.w - a.xyz / a.w);
  float up = clamp(ray.y, 0.0, 1.0);
  colour = vec4(pow(aces(mix(uLow, uTop, pow(up, 0.6))), vec3(1.0 / 2.2)), 1.0);
}`;
const sub = (a, b) => [
	a[0] - b[0],
	a[1] - b[1],
	a[2] - b[2]
];
const cross = (a, b) => [
	a[1] * b[2] - a[2] * b[1],
	a[2] * b[0] - a[0] * b[2],
	a[0] * b[1] - a[1] * b[0]
];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit = (a) => {
	const l = Math.hypot(...a) || 1;
	return [
		a[0] / l,
		a[1] / l,
		a[2] / l
	];
};
function lookAt(eye, target) {
	const f = unit(sub(target, eye));
	const r = unit(cross(f, Math.abs(f[1]) > .999 ? [
		0,
		0,
		-1
	] : [
		0,
		1,
		0
	]));
	const u = cross(r, f);
	return new Float32Array([
		r[0],
		u[0],
		-f[0],
		0,
		r[1],
		u[1],
		-f[1],
		0,
		r[2],
		u[2],
		-f[2],
		0,
		-dot(r, eye),
		-dot(u, eye),
		dot(f, eye),
		1
	]);
}
function perspective(fov, aspect, near, far) {
	const t = 1 / Math.tan(fov * Math.PI / 360);
	return new Float32Array([
		t / aspect,
		0,
		0,
		0,
		0,
		t,
		0,
		0,
		0,
		0,
		(far + near) / (near - far),
		-1,
		0,
		0,
		2 * far * near / (near - far),
		0
	]);
}
function ortho(r, near, far) {
	return new Float32Array([
		1 / r,
		0,
		0,
		0,
		0,
		1 / r,
		0,
		0,
		0,
		0,
		-2 / (far - near),
		0,
		0,
		0,
		-(far + near) / (far - near),
		1
	]);
}
function times(a, b) {
	const o = /* @__PURE__ */ new Float32Array(16);
	for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
		let s = 0;
		for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k];
		o[c * 4 + r] = s;
	}
	return o;
}
/** A matrix's inverse (Gauss and Jordan's, pivoting). */
function inverse(m) {
	const a = Array.from({ length: 4 }, (_, r) => Array.from({ length: 8 }, (_, c) => c < 4 ? m[c * 4 + r] : +(c - 4 === r)));
	for (let c = 0; c < 4; c++) {
		const p = pivotRow(a, c);
		[a[c], a[p]] = [a[p], a[c]];
		const row = a[c];
		const d = row[c] || 1e-12;
		for (let k = 0; k < 8; k++) row[k] = row[k] / d;
		eliminate(a, c, row);
	}
	const out = /* @__PURE__ */ new Float32Array(16);
	for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) out[c * 4 + r] = a[r][4 + c];
	return out;
}
/** The row, from c down, of the largest value (by its size) in column c: the first of them where two are as large. */
function pivotRow(a, c) {
	let p = c;
	for (let r = c + 1; r < 4; r++) if (Math.abs(a[r][c]) > Math.abs(a[p][c])) p = r;
	return p;
}
/** Column c of every other row made 0 by taking row c (its value there 1) from it. */
function eliminate(a, c, row) {
	for (let r = 0; r < 4; r++) {
		if (r === c) continue;
		const o = a[r];
		const f = o[c];
		for (let k = 0; k < 8; k++) o[k] = o[k] - f * row[k];
	}
}
const srgbToLinear = (v) => (v / 255) ** 2.2;
/** A picture's pixels (RGBA, no side over MAX_TEXTURE): a DDS or PNG read here (a PNG's colour kept where it is see-through, so its smaller copies keep their
* colour at its edges), anything else by the browser's decoder. */
async function decode(data) {
	const dds = readDds(data, MAX_TEXTURE);
	if (dds) return {
		rgba: dds.data,
		w: dds.width,
		h: dds.height
	};
	if (isPng(data)) try {
		return await pngPixels(data);
	} catch {}
	let bmp;
	try {
		bmp = await createImageBitmap(new Blob([data]), {
			premultiplyAlpha: "none",
			colorSpaceConversion: "none"
		});
	} catch {
		return null;
	}
	const s = Math.min(1, MAX_TEXTURE / Math.max(bmp.width, bmp.height));
	const w = Math.max(1, Math.round(bmp.width * s));
	const h = Math.max(1, Math.round(bmp.height * s));
	const g = new OffscreenCanvas(w, h).getContext("2d", { willReadFrequently: true });
	g.drawImage(bmp, 0, 0, w, h);
	bmp.close();
	return {
		rgba: new Uint8Array(g.getImageData(0, 0, w, h).data.buffer),
		w,
		h
	};
}
/** A PNG's pixels (RGBA), its colour kept where it is see-through, made half as large until no side is over MAX_TEXTURE. */
async function pngPixels(data) {
	const p = convert(await readPng(data), "RGBA");
	let rgba = p.data;
	let [w, h] = [p.width, p.height];
	while (Math.max(w, h) > MAX_TEXTURE) {
		rgba = halved(rgba, w, h);
		[w, h] = [Math.max(1, w >> 1), Math.max(1, h >> 1)];
	}
	return {
		rgba,
		w,
		h
	};
}
/** Pixels (RGBA, w by h) half as large each way (a side of one kept), each the mean of the four it covers. */
function halved(rgba, w, h) {
	const nw = Math.max(1, w >> 1);
	const nh = Math.max(1, h >> 1);
	const half = new Uint8Array(nw * nh * 4);
	for (let y = 0; y < nh; y++) for (let x = 0; x < nw; x++) for (let c = 0; c < 4; c++) {
		const at = (yy, xx) => rgba[(Math.min(yy, h - 1) * w + Math.min(xx, w - 1)) * 4 + c];
		half[(y * nw + x) * 4 + c] = at(2 * y, 2 * x) + at(2 * y, 2 * x + 1) + at(2 * y + 1, 2 * x) + at(2 * y + 1, 2 * x + 1) >> 2;
	}
	return half;
}
/** A texture of a picture's bytes, and the mean colour of a few of its pixels. */
async function upload(gl, data, anisotropy) {
	const pic = await decode(data);
	if (!pic) return null;
	const { rgba, w, h } = pic;
	const t = gl.createTexture();
	if (!t) return null;
	gl.bindTexture(gl.TEXTURE_2D, t);
	gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
	gl.texImage2D(gl.TEXTURE_2D, 0, gl.SRGB8_ALPHA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, rgba);
	gl.generateMipmap(gl.TEXTURE_2D);
	gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
	gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
	gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
	gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
	if (anisotropy) gl.texParameterf(gl.TEXTURE_2D, 34046, anisotropy);
	const mean = [
		0,
		0,
		0
	];
	const n = w * h;
	const step = Math.max(1, Math.floor(n / 4096));
	let k = 0;
	for (let i = 0; i < n; i += step, k++) for (let c = 0; c < 3; c++) mean[c] = mean[c] + srgbToLinear(rgba[i * 4 + c]);
	return {
		t,
		mean: mean.map((v) => Math.max(v / Math.max(k, 1), .02))
	};
}
const prop = (m, name, or) => m.props.find((p) => p.name === name)?.value ?? or;
/** The GPU's copies of the scene's models (its parts, its textures), made once for every shot. */
async function uploadScene(gl, scene) {
	const anisoExt = gl.getExtension("EXT_texture_filter_anisotropic");
	const anisotropy = anisoExt ? Math.min(8, gl.getParameter(anisoExt.MAX_TEXTURE_MAX_ANISOTROPY_EXT)) : 0;
	const textures = [];
	const parts = /* @__PURE__ */ new Map();
	for (const [file, kn5] of Object.entries(scene.models)) {
		const own = /* @__PURE__ */ new Map();
		const tex = (name) => {
			if (!name) return Promise.resolve(null);
			let p = own.get(name);
			if (!p) {
				const data = kn5.textures.find((t) => t.name === name)?.data;
				p = data ? upload(gl, data, anisotropy).then((t) => {
					if (t) textures.push(t.t);
					return t;
				}) : Promise.resolve(null);
				own.set(name, p);
			}
			return p;
		};
		const looks = await Promise.all(kn5.materials.map((m) => lookOf(m, tex)));
		parts.set(file, modelParts(gl, kn5, looks));
	}
	return {
		parts,
		free: () => {
			for (const list of parts.values()) for (const p of list) {
				gl.deleteVertexArray(p.vao);
				for (const b of p.buffers) gl.deleteBuffer(b);
			}
			for (const t of textures) gl.deleteTexture(t);
		}
	};
}
/** A material as it is drawn. */
async function lookOf(m, tex) {
	const slot = (s) => m.textures.find((t) => t.sampler === s)?.name;
	const diffuse = await tex(slot("txDiffuse"));
	let detail = 0;
	let mask = null;
	let details = [];
	let mult = [
		1,
		1,
		1,
		1
	];
	if (m.shader.startsWith("ksMultilayer") && slot("txMask")) {
		mask = await tex(slot("txMask"));
		details = await Promise.all([
			"R",
			"G",
			"B",
			"A"
		].map((c) => tex(slot(`txDetail${c}`))));
		mult = [
			"multR",
			"multG",
			"multB",
			"multA"
		].map((p) => prop(m, p, 1));
		if (mask && details.every(Boolean)) detail = 2;
	} else if (prop(m, "useDetail", 0) > 0 && slot("txDetail")) {
		details = [await tex(slot("txDetail"))];
		mult = [
			prop(m, "detailUVMultiplier", 1),
			1,
			1,
			1
		];
		if (details[0]) detail = 1;
	}
	const at = m.alpha_tested > 0 || /AT(_|$)/.test(m.shader);
	return {
		diffuse,
		detail,
		mask,
		details,
		mult,
		ka: Math.min(prop(m, "ksAmbient", .5), .45) / .2,
		kd: Math.min(prop(m, "ksDiffuse", .5), .45) / .2,
		ks: Math.min(prop(m, "ksSpecular", 0), .6) * .35,
		exp: prop(m, "ksSpecularEXP", 1),
		cut: at ? .5 : 0,
		blend: m.blend === 1
	};
}
/** Corners (VERT floats each: a kn5's; the fourth three a tint where it has one) and faces on the GPU. */
function arrays(gl, verts, faces) {
	const vao = gl.createVertexArray();
	const vb = gl.createBuffer();
	const ib = gl.createBuffer();
	if (!vao || !vb || !ib) return null;
	gl.bindVertexArray(vao);
	gl.bindBuffer(gl.ARRAY_BUFFER, vb);
	gl.bufferData(gl.ARRAY_BUFFER, verts, gl.STATIC_DRAW);
	const stride = 44;
	for (const [at, n, offset] of [
		[
			0,
			3,
			0
		],
		[
			1,
			3,
			12
		],
		[
			2,
			2,
			24
		],
		[
			3,
			3,
			32
		]
	]) {
		gl.enableVertexAttribArray(at);
		gl.vertexAttribPointer(at, n, gl.FLOAT, false, stride, offset);
	}
	gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
	gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, faces, gl.STATIC_DRAW);
	gl.bindVertexArray(null);
	return {
		vao,
		buffers: [vb, ib],
		count: faces.length,
		wide: faces instanceof Uint32Array
	};
}
/** A model's meshes as the GPU draws them (those seen), each its vertices and faces, its matrix, its look. */
function modelParts(gl, kn5, looks) {
	const parts = [];
	for (const [n, m] of walk(kn5.root)) {
		if (n.kind !== 2 || !n.active || !n.visible || !n.renderable || !n.faces.length) continue;
		const look = looks[n.material];
		const material = kn5.materials[n.material];
		if (!look || !material) continue;
		const gpu = arrays(gl, n.verts, n.faces);
		if (!gpu) continue;
		const s = n.sphere;
		const c = [
			s[0] ?? 0,
			s[1] ?? 0,
			s[2] ?? 0
		];
		const centre = [
			0,
			1,
			2
		].map((j) => c[0] * m[j] + c[1] * m[4 + j] + c[2] * m[8 + j] + m[12 + j]);
		const colour = material.textures.find((t) => t.sampler === "txDiffuse")?.name;
		parts.push({
			...gpu,
			model: new Float32Array(m),
			look,
			centre,
			radius: s[3] ?? 0,
			lod: [n.lod_in, n.lod_out],
			from: {
				name: n.name,
				material: material.name,
				verts: n.verts,
				faces: n.faces,
				m,
				...colour ? { picture: kn5.textures.find((t) => t.name === colour)?.data } : {}
			}
		});
	}
	return parts;
}
/** A part's triangles where they stand, those reaching into a square (x0, z0, its side), with their uv (uv: asked). */
function trisOf(p, x0, z0, side, uv) {
	const { verts: v, faces: f, m } = p;
	const P = [];
	const U = [];
	const at = (i, j) => v[i * 11] * m[j] + v[i * 11 + 1] * m[4 + j] + v[i * 11 + 2] * m[8 + j] + m[12 + j];
	for (let k = 0; k + 2 < f.length; k += 3) {
		const c = [
			f[k],
			f[k + 1],
			f[k + 2]
		];
		const xs = c.map((i) => at(i, 0));
		const zs = c.map((i) => at(i, 2));
		if (Math.max(...xs) < x0 || Math.min(...xs) > x0 + side || Math.max(...zs) < z0 || Math.min(...zs) > z0 + side) continue;
		c.forEach((i, q) => {
			P.push(xs[q], at(i, 1), zs[q]);
			if (uv) U.push(v[i * 11 + 6], v[i * 11 + 7]);
		});
	}
	return {
		P: new Float32Array(P),
		...uv ? { UV: new Float32Array(U) } : {}
	};
}
/** The grass of a shot (rendergrass.ts) on the GPU, of the parts it draws: none where it asks for none, the track grows none or none grows there. */
async function grassOf(gl, scene, seen, shot, blades, pictures) {
	const cfg = scene.grass;
	if (!cfg || !shot.grass) return null;
	const { at, radius } = shot.grass;
	const { ground, over } = await groundOf(cfg, seen, pictures, at, radius);
	if (!ground.length) return null;
	const made = grassAround(ground, over, at, radius);
	if (!made.clumps) return null;
	for (let i = 0; i < made.verts.length; i += 11) for (let c = 0; c < 3; c++) made.verts[i + 8 + c] = made.verts[i + 8 + c] / blades.mean[c];
	const gpu = arrays(gl, made.verts, made.faces);
	if (!gpu) return null;
	return {
		...gpu,
		model: new Float32Array([
			1,
			0,
			0,
			0,
			0,
			1,
			0,
			0,
			0,
			0,
			1,
			0,
			0,
			0,
			0,
			1
		]),
		look: {
			diffuse: blades,
			detail: 0,
			mask: null,
			details: [],
			mult: [
				1,
				1,
				1,
				1
			],
			ka: 1,
			kd: 1,
			ks: 0,
			exp: 1,
			cut: .5,
			blend: false,
			tinted: true
		},
		centre: [
			at[0],
			0,
			at[1]
		],
		radius,
		lod: [0, 0]
	};
}
/** What the grass of a shot grows on, of the parts it draws near enough (round at, so many metres): the meshes it grows on, each with its colour picture's
* colour, and those that keep it off. */
async function groundOf(cfg, seen, pictures, at, radius) {
	const x0 = at[0] - radius;
	const z0 = at[1] - radius;
	const near = (p) => Math.hypot(p.centre[0] - at[0], p.centre[2] - at[1]) < radius + p.radius;
	const ground = [];
	const over = [];
	for (const p of seen) {
		if (!p.from || !near(p)) continue;
		if (cfg.meshes.includes(p.from.name) && p.from.picture) {
			const pic = await pictureOf(pictures, p.from.picture);
			if (!pic) continue;
			ground.push({
				tris: trisOf(p.from, x0, z0, 2 * radius, true),
				colourAt: colourIn(pic)
			});
		} else if (cfg.occluding.includes(p.from.material)) over.push(trisOf(p.from, x0, z0, 2 * radius, false));
	}
	return {
		ground,
		over
	};
}
/** A picture's pixels, read once for every shot. */
function pictureOf(pictures, bytes) {
	if (!pictures.has(bytes)) pictures.set(bytes, decode(bytes));
	return pictures.get(bytes);
}
/** A picture's colour (linear) at a point of it (u, v), the picture repeated. */
function colourIn(pic) {
	return (u, v) => {
		const x = Math.min(pic.w - 1, Math.floor((u - Math.floor(u)) * pic.w));
		const i = (Math.min(pic.h - 1, Math.floor((v - Math.floor(v)) * pic.h)) * pic.w + x) * 4;
		return [
			srgbToLinear(pic.rgba[i]),
			srgbToLinear(pic.rgba[i + 1]),
			srgbToLinear(pic.rgba[i + 2])
		];
	};
}
/** A program drawn with from now on (GL's useProgram, which is no React hook). */
function bindProgram(gl, p) {
	gl.useProgram(p);
}
function program(gl, vs, fs) {
	const p = gl.createProgram();
	for (const [kind, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
		const s = gl.createShader(kind);
		gl.shaderSource(s, src);
		gl.compileShader(s);
		if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(`a render's shader: ${gl.getShaderInfoLog(s)}`);
		gl.attachShader(p, s);
	}
	gl.linkProgram(p);
	if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(`a render's shaders: ${gl.getProgramInfoLog(p)}`);
	return p;
}
/** What the shots are drawn with: the GL, its programs (the models', the shadows', the sky's), a white picture for a material's missing one, and the shadows'
* map (depth, compared as it is read) with its framebuffer. */
function drawingOf(gl) {
	const main = program(gl, MAIN_VS, MAIN_FS);
	const shade = program(gl, SHADOW_VS, SHADOW_FS);
	const sky = program(gl, SKY_VS, SKY_FS);
	const white = gl.createTexture();
	gl.bindTexture(gl.TEXTURE_2D, white);
	gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([
		255,
		255,
		255,
		255
	]));
	const depth = gl.createTexture();
	gl.bindTexture(gl.TEXTURE_2D, depth);
	gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SHADOW, SHADOW);
	gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
	gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
	gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
	gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
	gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
	gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
	const fb = gl.createFramebuffer();
	gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
	gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, depth, 0);
	gl.drawBuffers([gl.NONE]);
	gl.bindFramebuffer(gl.FRAMEBUFFER, null);
	return {
		gl,
		main,
		shade,
		sky,
		white,
		depth,
		fb
	};
}
const loc = (d, p, n) => d.gl.getUniformLocation(p, n);
/** A texture bound to a unit: the white one where there is none. */
function bindTex(d, unit, t) {
	d.gl.activeTexture(d.gl.TEXTURE0 + unit);
	d.gl.bindTexture(d.gl.TEXTURE_2D, t?.t ?? d.white);
}
/** The parts drawn where AC would draw them from this far (from eye), by their distances. */
const seenFrom = (drawn, eye) => drawn.filter((p) => {
	const d = Math.hypot(...sub(p.centre, eye));
	return d + p.radius >= p.lod[0] && (!p.lod[1] || d - p.radius <= p.lod[1]);
});
/** The shadows' map of a shot: the solid parts as the sun sees them (light). */
function drawShadows(d, seen, light) {
	const { gl, shade } = d;
	gl.bindFramebuffer(gl.FRAMEBUFFER, d.fb);
	gl.viewport(0, 0, SHADOW, SHADOW);
	gl.enable(gl.DEPTH_TEST);
	gl.depthMask(true);
	gl.disable(gl.CULL_FACE);
	gl.clear(gl.DEPTH_BUFFER_BIT);
	gl.enable(gl.POLYGON_OFFSET_FILL);
	gl.polygonOffset(1.5, 3);
	bindProgram(gl, shade);
	gl.uniformMatrix4fv(loc(d, shade, "uLight"), false, light);
	gl.uniform1i(loc(d, shade, "tDiffuse"), 0);
	for (const p of seen) {
		if (p.look.blend) continue;
		gl.uniformMatrix4fv(loc(d, shade, "uModel"), false, p.model);
		gl.uniform1f(loc(d, shade, "uCut"), p.look.cut);
		bindTex(d, 0, p.look.diffuse);
		gl.bindVertexArray(p.vao);
		gl.drawElements(gl.TRIANGLES, p.count, p.wide ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, 0);
	}
	gl.disable(gl.POLYGON_OFFSET_FILL);
}
/** The sky of a shot, over the whole picture (view its camera's). */
function drawSky(d, view) {
	const { gl, sky } = d;
	gl.disable(gl.DEPTH_TEST);
	bindProgram(gl, sky);
	gl.uniformMatrix4fv(loc(d, sky, "uInverse"), false, inverse(view));
	gl.uniform3fv(loc(d, sky, "uTop"), SKY_TOP);
	gl.uniform3fv(loc(d, sky, "uLow"), SKY_LOW);
	gl.bindVertexArray(null);
	gl.drawArrays(gl.TRIANGLES, 0, 3);
}
/** The models' program made ready for a shot: its camera (view), its sun and its shadows' map (light, round the target r metres), its light and haze. */
function readyMain(d, shot, view, light, r) {
	const { gl, main } = d;
	gl.enable(gl.DEPTH_TEST);
	bindProgram(gl, main);
	gl.uniformMatrix4fv(loc(d, main, "uView"), false, view);
	gl.uniformMatrix4fv(loc(d, main, "uLight"), false, light);
	gl.uniform3fv(loc(d, main, "uEye"), shot.eye);
	gl.uniform3fv(loc(d, main, "uSun"), shot.sun);
	gl.uniform3fv(loc(d, main, "uSunColour"), SUN.map((c) => c * 1.15));
	gl.uniform3fv(loc(d, main, "uAmbient"), AMBIENT.map((c) => c * .3));
	gl.uniform3fv(loc(d, main, "uSkyLow"), SKY_LOW);
	gl.uniform1f(loc(d, main, "uHaze"), 1 / 9e3);
	gl.uniform1f(loc(d, main, "uTexel"), 1 / SHADOW);
	gl.uniform1i(loc(d, main, "uBacks"), 0);
	gl.uniform1f(loc(d, main, "uBias"), 2 * r / SHADOW * 1.5 / (r * 6 - 1));
	[
		"tDiffuse",
		"tMask",
		"tDetail0",
		"tDetail1",
		"tDetail2",
		"tDetail3"
	].forEach((n, i) => {
		gl.uniform1i(loc(d, main, n), i);
	});
	gl.uniform1i(loc(d, main, "tShadow"), 6);
	gl.activeTexture(gl.TEXTURE6);
	gl.bindTexture(gl.TEXTURE_2D, d.depth);
}
/** A part drawn with the models' program, as its material looks. */
function drawPart(d, p) {
	const { gl, main } = d;
	const l = p.look;
	gl.uniformMatrix4fv(loc(d, main, "uModel"), false, p.model);
	bindTex(d, 0, l.diffuse);
	bindTex(d, 1, l.mask);
	for (let i = 0; i < 4; i++) bindTex(d, 2 + i, l.details[i]);
	gl.uniform1i(loc(d, main, "uDetail"), l.detail);
	gl.uniform4fv(loc(d, main, "uMult"), l.mult);
	for (let i = 0; i < 4; i++) gl.uniform3fv(loc(d, main, `uMean${i}`), l.details[i]?.mean ?? [
		1,
		1,
		1
	]);
	gl.uniform1f(loc(d, main, "uCut"), l.cut);
	gl.uniform1f(loc(d, main, "uBlend"), l.blend ? 1 : 0);
	gl.uniform1f(loc(d, main, "uKa"), l.ka);
	gl.uniform1f(loc(d, main, "uKd"), l.kd);
	gl.uniform1f(loc(d, main, "uKs"), l.ks);
	gl.uniform1f(loc(d, main, "uExp"), l.exp);
	gl.uniform1i(loc(d, main, "uTinted"), l.tinted ? 1 : 0);
	gl.bindVertexArray(p.vao);
	gl.drawElements(gl.TRIANGLES, p.count, p.wide ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, 0);
}
/** A shot's grass drawn (where the track grows it, blades its blades' picture), and let go of. */
async function drawGrass(d, scene, seen, shot, blades, grounds) {
	const grass = blades ? await grassOf(d.gl, scene, seen, shot, blades, grounds) : null;
	if (!grass) return;
	drawPart(d, grass);
	d.gl.deleteVertexArray(grass.vao);
	for (const b of grass.buffers) d.gl.deleteBuffer(b);
}
/** A shot's blended parts drawn over the rest, far to near. */
function drawBlended(d, seen, eye) {
	const { gl } = d;
	gl.enable(gl.BLEND);
	gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
	gl.depthMask(false);
	gl.enable(gl.POLYGON_OFFSET_FILL);
	gl.polygonOffset(-1, -2);
	const far = (p) => Math.hypot(...sub(p.centre, eye));
	for (const p of seen.filter((q) => q.look.blend).sort((a, b) => far(b) - far(a))) drawPart(d, p);
	gl.disable(gl.POLYGON_OFFSET_FILL);
	gl.depthMask(true);
	gl.disable(gl.BLEND);
	gl.bindVertexArray(null);
}
/** The shots of a scene, each its picture's bytes (PNG or JPEG as it asks). */
async function render(scene, shots) {
	if (!shots.length) return [];
	const big = Math.max(...shots.map((s) => Math.max(s.size[0], s.size[1]))) * K;
	const canvas = new OffscreenCanvas(big, big);
	const gl = canvas.getContext("webgl2", {
		antialias: true,
		preserveDrawingBuffer: true,
		alpha: false
	});
	if (!gl) throw new Error("no WebGL 2 here to render the track with");
	const d = drawingOf(gl);
	const { parts, free } = await uploadScene(gl, scene);
	const blades = scene.grass ? await upload(gl, (await bladesTexture()).png, 0) : null;
	const grounds = /* @__PURE__ */ new Map();
	const out = [];
	try {
		for (const shot of shots) {
			const w = shot.size[0] * K;
			const h = shot.size[1] * K;
			const reach = Math.hypot(...sub(shot.target, shot.eye));
			const seen = seenFrom(shot.models.flatMap((f) => parts.get(f) ?? []), shot.eye);
			const r = shot.shadow;
			const sunAt = [
				shot.target[0] + shot.sun[0] * r * 3,
				shot.target[1] + shot.sun[1] * r * 3,
				shot.target[2] + shot.sun[2] * r * 3
			];
			const light = times(ortho(r, 1, r * 6), lookAt(sunAt, shot.target));
			drawShadows(d, seen, light);
			gl.bindFramebuffer(gl.FRAMEBUFFER, null);
			gl.viewport(0, 0, w, h);
			gl.clearColor(SKY_LOW[0], SKY_LOW[1], SKY_LOW[2], 1);
			gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
			const near = Math.max(.3, reach * .02);
			const view = times(perspective(shot.fov, w / h, near, Math.max(8e3, reach * 20)), lookAt(shot.eye, shot.target));
			drawSky(d, view);
			readyMain(d, shot, view, light, r);
			gl.disable(gl.BLEND);
			if (shot.backs) {
				gl.enable(gl.CULL_FACE);
				for (const [cull, backs] of [[gl.BACK, 0], [gl.FRONT, 1]]) {
					gl.cullFace(cull);
					gl.uniform1i(loc(d, d.main, "uBacks"), backs);
					for (const p of seen) if (!p.look.blend) drawPart(d, p);
				}
				gl.disable(gl.CULL_FACE);
				gl.uniform1i(loc(d, d.main, "uBacks"), 0);
			} else for (const p of seen) if (!p.look.blend) drawPart(d, p);
			await drawGrass(d, scene, seen, shot, blades, grounds);
			drawBlended(d, seen, shot.eye);
			const cut = new OffscreenCanvas(w, h);
			cut.getContext("2d").drawImage(canvas, 0, big - h, w, h, 0, 0, w, h);
			out.push(await finished(cut, shot.size, shot.format));
		}
	} finally {
		free();
		if (blades) gl.deleteTexture(blades.t);
		gl.getExtension("WEBGL_lose_context")?.loseContext();
	}
	return out;
}
// entry.ts
const ROOT = (0, node_path.resolve)(__dirname, "../..");
const AC = `${ROOT}/build/ac/content/tracks/guapore_kartodrome`;
const OUT = `${ROOT}/docs/renders`;
const SIZE = [1920, 1080];
/** metres: the grid's camera behind the start, to the side and up; the pit building's back from the start, out over the infield and up, looking at the
* building's front that far back and across */
const SIDE = {
	back: 70,
	across: -14,
	up: 8
};
const PITS = {
	back: -6,
	across: -5.5,
	up: 4.5,
	look: 14,
	lookAcross: 8
};
const files = {
	read: async (p) => new Uint8Array((0, node_fs.readFileSync)(p)),
	list: async (d) => (0, node_fs.readdirSync)(d),
	size: async (p) => (0, node_fs.statSync)(p).size,
	exists: async (p) => (0, node_fs.existsSync)(p),
	write: async (p, b) => (0, node_fs.writeFileSync)(p, b)
};
const lineOf = (l, file = "fast_lane") => {
	const ai = readAiFile(new Uint8Array((0, node_fs.readFileSync)(`${AC}/${l}/ai/${file}.ai`)));
	const out = [];
	for (let i = 0; i + 2 < ai.points.length; i += 3) out.push([
		ai.points[i],
		ai.points[i + 1],
		ai.points[i + 2]
	]);
	return out;
};
async function main() {
	const layouts = ["guapore"];
	const north = await northOf(files, ROOT);
	const { scene, drawn } = await trackScene(files, AC, layouts);
	const lines = new Map(layouts.map((l) => [l, lineOf(l)]));
	const light = layoutViews(scene, drawn, lines, SIZE, north).get("guapore");
	const add = (a, b, k = 1) => [
		a[0] + b[0] * k,
		a[1] + b[1] * k,
		a[2] + b[2] * k
	];
	const along = (line, i, j) => {
		const [a, b] = [line.at(i), line.at(j)];
		const d = Math.hypot(b[0] - a[0], b[2] - a[2]);
		return [
			(b[0] - a[0]) / d,
			0,
			(b[2] - a[2]) / d
		];
	};
	const look = (eye, target, fov) => ({
		...light,
		eye,
		target,
		fov
	});
	const asked = process.env.TRACK_VIEWS;
	if (asked) {
		const job = JSON.parse((0, node_fs.readFileSync)(asked, "utf8"));
		const models = drawn[job.layout ?? "guapore"];
		const made = await render(scene, job.views.map((v) => ({
			...look(v.eye, v.target, v.fov),
			models,
			size: SIZE,
			format: "jpeg",
			backs: job.backs
		})));
		made.forEach((b, i) => (0, node_fs.writeFileSync)(`${job.out}/${job.views[i]?.name}.jpg`, b));
		console.log(`rendered ${made.length}`);
		return;
	}
	const fast = lines.get("guapore");
	const ahead = along(fast, -12, 0);
	const side = [
		-ahead[2],
		0,
		ahead[0]
	];
	const start = fast[0];
	const grid = look(add(add(add(start, ahead, -SIDE.back), side, SIDE.across), [
		0,
		1,
		0
	], SIDE.up), add(start, ahead, -14), 50);
	const pits = look(add(add(add(start, ahead, -PITS.back), side, PITS.across), [
		0,
		1,
		0
	], PITS.up), add(add(start, ahead, -PITS.look), side, PITS.lookAcross), 55);
	const shots = [
		[
			"1-overview",
			overview(lines.get("guapore"), {
				size: SIZE,
				north,
				pitch: 38,
				margin: .06
			}),
			"guapore"
		],
		[
			"2-grid",
			grid,
			"guapore"
		],
		[
			"3-pits",
			pits,
			"guapore"
		]
	];
	const made = await render(scene, shots.map(([, v, l]) => ({
		...v,
		models: drawn[l],
		size: SIZE,
		format: "jpeg"
	})));
	made.forEach((b, i) => (0, node_fs.writeFileSync)(`${OUT}/${shots[i]?.[0]}.jpg`, b));
	console.log(`rendered ${made.length}`);
}
main().then(() => require("electron").ipcRenderer.send("done", 0), (e) => {
	console.log(`failed: ${e?.stack ?? e}`);
	require("electron").ipcRenderer.send("done", 1);
});

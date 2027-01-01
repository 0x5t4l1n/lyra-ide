// Take screenshots of a packaged build in one theme. Run it through test/run.py.
// usage: node test/screenshots.mjs <app folder> <work dir> <dark|light>
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const root = path.resolve(import.meta.dirname, '..');
const { _electron } = createRequire(path.join(process.env.LYRA_SRC ?? path.join(root, 'vscode'), 'package.json'))('playwright-core');
const [appDir, workRoot, kind] = process.argv.slice(2);
const work = path.resolve(workRoot, `shots-${kind}`), project = path.join(work, 'hello-lyra'), out = path.join(root, 'screenshots');
fs.mkdirSync(path.join(project, 'src'), { recursive: true });
fs.mkdirSync(path.join(work, 'home'));
fs.mkdirSync(path.join(work, 'data/User'), { recursive: true });
// Dialogs are drawn by the system by default, and a page screenshot cannot show those.
fs.writeFileSync(path.join(work, 'data/User/settings.json'), JSON.stringify({ 'window.dialogStyle': 'custom', ...(kind === 'light' ? { 'workbench.colorTheme': 'Lyra Light' } : {}) }));
if (process.env.LYRA_EXT) { fs.cpSync(process.env.LYRA_EXT, path.join(work, 'ext'), { recursive: true }); }
const code = `/** One string of the harp. */
export interface LyraString {
	readonly note: string;
	readonly frequency: number;
}

const A4 = 440; // Hz

export class Lyra {
	private readonly strings = new Map<string, LyraString>();

	constructor(private readonly name = 'lyra') { }

	tune(note: string, semitones: number): LyraString {
		const frequency = A4 * 2 ** (semitones / 12);
		const string = { note, frequency };
		this.strings.set(note, string);
		return string;
	}

	async load(file: string): Promise<number> {
		const lines = (await (await fetch(file)).text()).split(/\\r?\\n/);
		for (const line of lines.filter(Boolean)) {
			const [note, semitones] = line.split(',');
			this.tune(note, Number(semitones));
		}
		console.log(\`\${this.name}: \${this.strings.size} strings\`);
		return this.strings.size;
	}
}
`;
fs.writeFileSync(path.join(project, 'src/lyra.ts'), code);
fs.writeFileSync(path.join(project, 'README.md'), '# Hello\n');
fs.writeFileSync(path.join(project, 'tsconfig.json'), '{ "compilerOptions": { "strict": true, "target": "es2022", "module": "nodenext", "types": [] } }\n');
fs.writeFileSync(path.join(work, 'home/.gitconfig'), '[user]\n\tname = test\n\temail = test@localhost\n');
fs.writeFileSync(path.join(work, 'home/.bashrc'), "PS1='$ '\n"); // no user or computer name in the pictures
const pass = ['LANG', 'WAYLAND_DISPLAY', 'XDG_RUNTIME_DIR', 'XDG_SESSION_TYPE', 'XDG_CURRENT_DESKTOP', 'DBUS_SESSION_BUS_ADDRESS'];
const env = { ...Object.fromEntries(pass.filter(k => process.env[k]).map(k => [k, process.env[k]])), PATH: '/usr/local/bin:/usr/bin', HOME: path.join(work, 'home'), SHELL: '/bin/bash' };
for (const a of [['init', '-qb', 'main'], ['add', '.'], ['commit', '-qm', 'first']]) { execFileSync('git', ['-C', project, ...a], { env }); }
fs.writeFileSync(path.join(project, 'src/lyra.ts'), code.replace("'lyra'", "'Lyra'"));
fs.writeFileSync(path.join(project, 'src/new.ts'), 'export {};\n');

const product = JSON.parse(fs.readFileSync(path.join(appDir, 'resources/app/product.json'), 'utf8'));
const app = await _electron.launch({
	executablePath: path.resolve(appDir, product.applicationName), env,
	args: [`--user-data-dir=${work}/data`, `--extensions-dir=${work}/ext`, `--shared-data-dir=${work}/shared`, '--password-store=basic', '--disable-workspace-trust', '--ozone-platform=wayland', project]
});
const main = app.process();
const page = app.windows()[0] ?? await app.waitForEvent('window');
page.setDefaultTimeout(20000);
const wait = ms => new Promise(r => setTimeout(r, ms));
const shot = async name => { await page.mouse.move(900, 940); await wait(1200); await page.screenshot({ path: path.join(out, `${name}-${kind}.png`) }); console.log('saved', name, kind); };
const pick = async (key, text, row) => {
	await page.keyboard.press(key);
	const input = page.locator('.quick-input-widget input.input');
	await input.waitFor(); await input.fill(text);
	await page.locator('.quick-input-list .monaco-list-row', { hasText: row }).first().click();
};
await page.locator('.explorer-folders-view .monaco-list-row').first().waitFor();
await wait(6000);
if (process.env.LYRA_EXT) {
	await pick('Control+Shift+P', '>Claude Code: Open in Side Bar', 'Open in Side Bar');
	const trust = page.locator('.monaco-dialog-box .monaco-button', { hasText: 'Trust folder' });
	await trust.waitFor({ timeout: 15000 }).then(() => trust.click(), () => { });
	for (let i = 0; i < 60; i++) {
		const t = await Promise.all(page.frames().map(f => f.evaluate(() => innerWidth < 700 ? document.body?.innerText ?? '' : '').catch(() => '')));
		if (t.some(x => /sign in/i.test(x))) { break; }
		await wait(500);
	}
	await wait(2000);
	// contrast of every visible text in Claude's own page
	for (const f of page.frames()) {
		const r = await f.evaluate(() => {
			const cv = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
			const rgba = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
			const mix = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
			const lum = c => [0.2126, 0.7152, 0.0722].reduce((s, w, i) => { const v = c[i] / 255; return s + w * (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); }, 0);
			const res = [];
			for (const e of document.querySelectorAll('body *')) {
				const own = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join(' ').trim();
				if (!own || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) { continue; }
				const layers = []; for (let p = e; p; p = p.parentElement) { layers.unshift(rgba(getComputedStyle(p).backgroundColor)); }
				const page = rgba(getComputedStyle(document.documentElement).getPropertyValue('--vscode-editor-background') || '#fff');
				const bg = layers.reduce((b, l) => mix(l, b), page), fg = mix(rgba(getComputedStyle(e).color), bg);
				const [hi, lo] = [lum(bg), lum(fg)].sort((a, b) => b - a);
				res.push([+((hi + 0.05) / (lo + 0.05)).toFixed(2), own.slice(0, 40)]);
			}
			return /sign in/i.test(document.body?.innerText ?? '') ? res.sort((a, b) => a[0] - b[0]).slice(0, 5) : null;
		}).catch(() => null);
		if (r) { console.log('CLAUDE lowest contrast', kind, JSON.stringify(r)); }
	}
}
await shot('2-empty-editor');
await pick('Control+P', 'lyra.ts', 'lyra.ts');
await page.locator('.tab.active', { hasText: 'lyra.ts' }).waitFor();
await wait(6000); // syntax colors, language server and Git marks
await page.keyboard.press('Control+G');
await page.locator('.quick-input-widget input.input').fill(':18'); await page.keyboard.press('Enter');
await pick('Control+Shift+P', '>Terminal: Create New Terminal', 'Terminal: Create New Terminal');
await wait(2500); await page.keyboard.type('git status --short\n');
await shot('1-main-window');
await pick('Control+Shift+P', '>Help: About', 'About');
await page.locator('.monaco-dialog-box').waitFor();
console.log('ABOUT', JSON.stringify(await page.locator('.monaco-dialog-box').innerText()));
await shot('4-about');
await page.keyboard.press('Escape');
await Promise.race([app.close(), wait(15000)]);
main.kill('SIGKILL');
process.exit(0);

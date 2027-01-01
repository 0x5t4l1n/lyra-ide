// Feature test of a packaged build: folder, search, Git, terminal, debugger, Claude Code.
// usage: node test/features.mjs <app folder> <work dir> <files|run|claude|normal|edit|code|tools>
// Runs on whatever display the environment points to, with a throwaway HOME and profile.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const root = path.resolve(import.meta.dirname, '..');
const { _electron } = createRequire(path.join(process.env.LYRA_SRC ?? path.join(root, 'vscode'), 'package.json'))('playwright-core');
const [appDir, workRoot, group] = process.argv.slice(2);
const work = path.resolve(workRoot, group);
const project = path.join(work, 'project');
fs.mkdirSync(project, { recursive: true });
fs.mkdirSync(path.join(work, 'home'));
fs.mkdirSync(path.join(work, 'data/User'), { recursive: true });

const write = (f, t) => { fs.mkdirSync(path.dirname(path.join(project, f)), { recursive: true }); fs.writeFileSync(path.join(project, f), t); };
write('main.js', 'const fs = require("fs");\nconst answer = 6 * 7;\nfs.writeFileSync(__dirname + "/debugged.txt", String(answer));\n');
write('src/needle.ts', 'export const lyraNeedle = 1;\n');
write('.vscode/launch.json', JSON.stringify({ version: '0.2.0', configurations: [{ type: 'node', request: 'launch', name: 'main', program: '${workspaceFolder}/main.js' }] }));
fs.writeFileSync(path.join(work, 'home/.gitconfig'), '[user]\n\tname = test\n\temail = test@localhost\n');
// Only these variables: others, such as CLAUDE_CONFIG_DIR, would point the test at your real settings.
const pass = ['LANG', 'WAYLAND_DISPLAY', 'XDG_RUNTIME_DIR', 'XDG_SESSION_TYPE', 'XDG_CURRENT_DESKTOP', 'DBUS_SESSION_BUS_ADDRESS'];
const env = { ...Object.fromEntries(pass.filter(k => process.env[k]).map(k => [k, process.env[k]])), PATH: '/usr/local/bin:/usr/bin', HOME: path.join(work, 'home'), SHELL: '/bin/bash' };
if (group === 'normal') {
	write('notebook.ipynb', JSON.stringify({ nbformat: 4, nbformat_minor: 5, metadata: { language_info: { name: 'python' } }, cells: [
		{ id: 'a', cell_type: 'markdown', metadata: {}, source: ['# Saved notebook'] },
		{ id: 'b', cell_type: 'code', execution_count: 1, metadata: {}, source: ['print(6 * 7)'], outputs: [{ output_type: 'stream', name: 'stdout', text: ['lyra-saved-output 42\n'] }] },
		{ id: 'c', cell_type: 'code', execution_count: 2, metadata: {}, source: ['table'], outputs: [{ output_type: 'execute_result', execution_count: 2, metadata: {}, data: { 'text/html': ['<b>lyra-html-output</b>'], 'text/plain': ['x'] } }] }
	] }));
	write('diagram.md', '# Diagram\n\n```mermaid\ngraph TD; LyraStart-->LyraEnd;\n```\n');
	write('hint.js', 'const list = [1, 2, 3];\nlist.\n');
	write('hint.php', '<?php\narray_ma\n');
}
if (group === 'code') {
	write('tsconfig.json', '{ "compilerOptions": { "strict": true, "module": "nodenext", "target": "es2022", "types": [] } }\n');
	write('package.json', '{\n\t\n}\n');
	write('src/use.ts', "import { lyraNeedle } from './needle.js';\nexport const double = lyraNeedle * 2;\n");
	write('src/bad.ts', 'export const wrong: number = "text";\n');
	write('ugly.js', 'function  f( a,b ){return a+b}\n');
	write('style.css', 'body {\n\tcol\n}\n');
	write('page.html', '<body>\n<sect\n</body>\n');
	write('a.py', 'import os\ndef f(x: int) -> str:\n    return "a" + str(x)  # note\n');
	write('a.rs', 'fn main() {\n    let x = 5; // note\n    println!("a {}", x);\n}\n');
	write('a.go', 'package main\nfunc main() {\n\tx := "a" // note\n\tprintln(x)\n}\n');
	write('a.sh', 'for i in 1 2; do echo "a $i"; done # note\n');
	write('a.yaml', 'name: "a"\nlist: [1, 2] # note\n');
}
if (group === 'tools') {
	write('.vscode/tasks.json', JSON.stringify({ version: '2.0.0', tasks: [{ label: 'make it', type: 'shell', command: 'echo built > built.txt', group: { kind: 'build', isDefault: true }, problemMatcher: [] }] }));
	fs.copyFileSync(path.join(root, 'branding/logo.png'), path.join(project, 'picture.png'));
}
// Claude's own question about trusting the folder must be clickable, which system dialogs are not.
if (group === 'claude') { fs.writeFileSync(path.join(work, 'data/User/settings.json'), '{ "window.dialogStyle": "custom" }'); }
const git = (...a) => execFileSync('git', ['-C', project, ...a], { env, encoding: 'utf8' });
git('init', '-qb', 'main'); git('add', '.'); git('commit', '-qm', 'first');

const product = JSON.parse(fs.readFileSync(path.join(appDir, 'resources/app/product.json'), 'utf8'));
let app, page;
const start = async () => {
app = await _electron.launch({
	executablePath: path.resolve(appDir, product.applicationName), env,
	args: [`--user-data-dir=${work}/data`, `--extensions-dir=${work}/ext`, `--shared-data-dir=${work}/shared`,
		'--password-store=basic', '--disable-workspace-trust', '--ozone-platform=wayland', project]
});
page = app.windows()[0] ?? await app.waitForEvent('window');
page.setDefaultTimeout(15000);
await page.locator('.monaco-workbench .explorer-viewlet, .monaco-workbench .activitybar').first().waitFor({ timeout: 30000 });
await new Promise(r => setTimeout(r, 4000)); // commands register a little after the window appears
};
const stop = async () => {
	const main = app.process();
	const closed = await Promise.race([app.close().then(() => true), new Promise(r => setTimeout(() => r(false), 15000))]);
	main.kill('SIGKILL');
	return closed;
};

const command = async name => {
	await page.keyboard.press('Control+Shift+P');
	const input = page.locator('.quick-input-widget input.input');
	await input.waitFor();
	await input.fill('>' + name);
	await page.locator('.quick-input-list .monaco-list-row', { hasText: name }).first().click();
};
const open = async (file, line) => {
	await page.keyboard.press('Control+P');
	const input = page.locator('.quick-input-widget input.input');
	await input.waitFor();
	await input.fill(file);
	await page.locator('.quick-input-list .monaco-list-row', { hasText: path.basename(file) }).first().click();
	await page.locator('.editor-group-container.active .tab.active', { hasText: path.basename(file) }).waitFor();
	if (line) { await page.keyboard.press('Control+G'); await input.waitFor(); await input.fill(`:${line}`); await page.keyboard.press('Enter'); }
};
const until = async (check, what, ms = 15000) => {
	for (const end = Date.now() + ms; Date.now() < end;) { try { if (await check()) { return; } } catch { } await new Promise(r => setTimeout(r, 250)); }
	throw new Error(`timed out: ${what}`);
};
const suggests = async (file, column, word, line = 2) => {
	await open(file);
	await page.keyboard.press('Control+G');
	const input = page.locator('.quick-input-widget input.input');
	await input.waitFor(); await input.fill(`:${line}:${column}`); await page.keyboard.press('Enter');
	await until(async () => {
		await page.keyboard.press('Escape'); await page.keyboard.press('Control+Space');
		await new Promise(r => setTimeout(r, 1500));
		return await page.locator('.suggest-widget.visible .monaco-list-row', { hasText: word }).count() > 0;
	}, `${word} suggested`, 30000);
};
let failed = 0;
const test = async (name, fn) => {
	try { console.log(`PASS  ${name}  ${await fn() ?? ''}`); } catch (e) { failed++; console.log(`FAIL  ${name}  ${String(e.message).split('\n')[0]}`); }
	await page.screenshot({ path: path.join(work, `${name.replace(/\W+/g, '-')}.png`) }).catch(() => { });
};

await start();
if (group === 'files') {
	await test('open folder', async () => { await page.locator('.explorer-folders-view .monaco-list-row', { hasText: 'main.js' }).waitFor(); });
	await test('no chat or welcome page', async () => {
		if (await page.locator('.tab', { hasText: 'Welcome' }).count()) { throw new Error('welcome page is open'); }
		if (await page.locator('.interactive-session').count()) { throw new Error('chat is visible'); }
	});
	await test('search', async () => {
		await page.keyboard.press('Control+Shift+F');
		await page.locator('.search-view .search-widget .search-container textarea, .search-view .search-widget .search-container .native-edit-context').first().focus();
		await page.keyboard.type('lyraNeedle');
		await page.keyboard.press('Enter');
		await page.locator('.search-view .monaco-list-row', { hasText: 'needle.ts' }).waitFor();
	});
	await test('git change, stage and commit', async () => {
		await open('needle.ts');
		await page.keyboard.press('Control+End');
		await page.keyboard.type('// edited');
		await page.keyboard.press('Control+S');
		await until(() => git('status', '--short').includes('needle.ts'), 'file saved');
		await page.keyboard.press('Control+Shift+G');
		await page.locator('.scm-view .monaco-list-row', { hasText: 'needle.ts' }).waitFor();
		await command('Git: Stage All Changes');
		await until(() => git('diff', '--cached', '--name-only').includes('needle.ts'), 'staged');
		await page.locator('.scm-view .scm-editor').first().click();
		await page.keyboard.type('second');
		await page.keyboard.press('Control+Enter');
		await until(() => git('log', '-1', '--format=%s').trim() === 'second', 'committed');
	});
}
if (group === 'run') {
	await test('terminal', async () => {
		await command('Terminal: Create New Terminal');
		await page.locator('.terminal-wrapper.active .xterm').waitFor();
		await until(async () => { await page.locator('.terminal-wrapper.active .xterm').click(); await page.keyboard.type('echo works > term.txt\n'); await new Promise(r => setTimeout(r, 1500)); return fs.readFileSync(path.join(project, 'term.txt'), 'utf8') === 'works\n'; }, 'command output');
	});
	await test('debugger stops at a breakpoint and continues', async () => {
		await open('main.js', 3);
		await page.keyboard.press('F9');
		await page.keyboard.press('F5');
		await page.locator('.debug-toolbar').waitFor({ timeout: 30000 });
		await page.locator('.debug-top-stack-frame-column, .debug-top-stack-frame-line').first().waitFor({ timeout: 30000 });
		const local = page.locator('.debug-variables .monaco-list-row', { hasText: 'Local' }).first();
		await local.waitFor();
		if (await local.getAttribute('aria-expanded') !== 'true') { await local.click(); }
		await page.locator('.debug-variables .monaco-list-row', { hasText: 'answer' }).filter({ hasText: '42' }).first().waitFor();
		if (fs.existsSync(path.join(project, 'debugged.txt'))) { throw new Error('did not stop'); }
		await page.keyboard.press('F5');
		await until(() => fs.readFileSync(path.join(project, 'debugged.txt'), 'utf8') === '42', 'program finished');
	});
}
if (group === 'normal') {
	const inFrames = async test => { for (const f of page.frames()) { if (f !== page.mainFrame() && await f.evaluate(test).catch(() => false)) { return true; } } return false; };
	await test('notebook opens with its saved output', async () => {
		await open('notebook.ipynb');
		await page.locator('.notebookOverlay .cell-list-container').first().waitFor();
		await until(() => inFrames(() => document.body.innerText.includes('lyra-saved-output 42')), 'saved text output', 25000);
		await until(() => inFrames(() => document.body.innerText.includes('lyra-html-output')), 'saved HTML output');
	});
	await test('mermaid diagram in markdown preview', async () => {
		await open('diagram.md');
		await command('Markdown: Open Preview');
		await until(() => inFrames(() => [...document.querySelectorAll('svg')].some(s => s.textContent.includes('LyraStart') && s.getBoundingClientRect().width > 20)), 'drawn diagram', 25000);
	});
	await test('javascript suggestions', () => suggests('hint.js', 6, 'concat'));
	await test('php suggestions', () => suggests('hint.php', 9, 'array_map'));
}
const text = f => fs.readFileSync(path.join(project, f), 'utf8');
const shown = () => page.locator('.editor-group-container.active .view-lines').first().innerText().then(t => t.replace(/\u00a0/g, ' '));
const save = () => page.keyboard.press('Control+S');
const visible = async selector => { if (!await page.locator(selector).first().isVisible()) { throw new Error(`${selector} is not visible`); } };
if (group === 'edit') {
	await test('default layout', async () => {
		await visible('.part.auxiliarybar');
		await visible('.part.titlebar .menubar');
		await visible('.part.titlebar a.action-label[aria-label*="Secondary Side Bar"]');
		await visible('.monaco-workbench.vs-dark');
	});
	await test('type, save, undo and redo', async () => {
		const before = text('main.js');
		await open('main.js'); await page.keyboard.press('Control+End'); await page.keyboard.type('// extra'); await save();
		await until(() => text('main.js') === before + '// extra', 'typed text saved');
		// Undo goes one word at a time.
		await page.keyboard.press('Control+Z'); await page.keyboard.press('Control+Z'); await save();
		await until(() => text('main.js') === before, 'undone');
		await page.keyboard.press('Control+Y'); await page.keyboard.press('Control+Y'); await save();
		await until(() => text('main.js') === before + '// extra', 'redone');
	});
	await test('find and replace', async () => {
		await page.keyboard.press('Control+H');
		await page.locator('.find-widget.visible.replaceToggled').waitFor();
		await page.locator('.find-widget .find-part textarea').fill('answer');
		await page.locator('.find-widget .replace-part textarea').fill('result');
		await page.keyboard.press('Control+Alt+Enter'); await page.keyboard.press('Escape'); await save();
		await until(() => (text('main.js').match(/result/g) ?? []).length === 2 && !/answer/.test(text('main.js')), 'both replaced');
	});
	await test('changes made by other programs appear', async () => {
		write('main.js', 'const outside = true;\n'); write('outside.txt', 'x');
		await until(async () => (await shown()).includes('outside'), 'open file reloaded');
		await page.locator('.explorer-folders-view .monaco-list-row', { hasText: 'outside.txt' }).waitFor();
	});
	await test('split editor and second window', async () => {
		await page.keyboard.press('Control+\\');
		await until(async () => await page.locator('.editor-group-container').count() === 2, 'two groups');
		const opened = app.waitForEvent('window');
		await page.keyboard.press('Control+Shift+N');
		const second = await opened;
		await second.locator('.monaco-workbench .activitybar').waitFor();
		await new Promise(r => setTimeout(r, 2000));
		await second.keyboard.press('Control+Shift+W').catch(() => { }); // it may close before the key press returns
		await until(() => app.windows().length === 1, 'second window closed');
	});
	await test('switch to Lyra Light', async () => {
		await command('Preferences: Color Theme');
		await page.locator('.quick-input-widget input.input').fill('Lyra Light');
		await page.locator('.quick-input-list .monaco-list-row', { hasText: 'Lyra Light' }).first().click();
		await page.locator('.monaco-workbench.vs').waitFor();
		await until(() => fs.readFileSync(path.join(work, 'data/User/settings.json'), 'utf8').includes('Lyra Light'), 'saved in settings');
	});
	await test('restart keeps unsaved work, tabs and theme', async () => {
		await open('main.js'); await page.keyboard.press('Control+End'); await page.keyboard.type('// not saved yet');
		await page.keyboard.press('Control+N'); await new Promise(r => setTimeout(r, 1000)); await page.keyboard.type('scratch note');
		await new Promise(r => setTimeout(r, 2500));
		if (!await stop()) { throw new Error('did not close'); }
		if (text('main.js').includes('not saved')) { throw new Error('was saved without asking'); }
		await start();
		await page.locator('.monaco-workbench.vs').waitFor();
		await page.locator('.tab', { hasText: 'scratch note' }).first().waitFor();
		await open('main.js');
		await until(async () => (await shown()).includes('not saved yet'), 'unsaved text restored');
	});
}
if (group === 'code') {
	const colors = async f => { await open(f); await until(async () => new Set(await page.locator('.editor-group-container.active .view-line span[class*="mtk"]').evaluateAll(e => e.map(x => getComputedStyle(x).color))).size >= 3, `${f} colored`); };
	await test('type error is shown', async () => {
		await open('bad.ts');
		await page.keyboard.press('Control+Shift+M');
		await page.locator('.markers-panel .monaco-list-row', { hasText: 'not assignable' }).first().waitFor({ timeout: 30000 });
		await page.keyboard.press('Control+Shift+M');
	});
	await test('go to definition', async () => {
		await open('use.ts'); await page.keyboard.press('Control+G');
		const input = page.locator('.quick-input-widget input.input'); await input.waitFor(); await input.fill(':2:25'); await page.keyboard.press('Enter');
		await until(async () => { await page.keyboard.press('F12'); await new Promise(r => setTimeout(r, 1000)); return await page.locator('.tab.active', { hasText: 'needle.ts' }).count() > 0; }, 'definition opened', 20000);
	});
	await test('rename a symbol in two files', async () => {
		await open('needle.ts'); await page.keyboard.press('Control+G');
		const input = page.locator('.quick-input-widget input.input'); await input.waitFor(); await input.fill(':1:16'); await page.keyboard.press('Enter');
		await page.keyboard.press('F2');
		await page.locator('.rename-box input').waitFor(); await page.locator('.rename-box input').fill('lyraThread'); await page.keyboard.press('Enter');
		await new Promise(r => setTimeout(r, 1500)); await command('File: Save All');
		await until(() => text('src/needle.ts').includes('lyraThread') && (text('src/use.ts').match(/lyraThread/g) ?? []).length === 2, 'both files renamed');
	});
	await test('format document', async () => {
		await open('ugly.js'); await command('Format Document'); await new Promise(r => setTimeout(r, 1500)); await save();
		await until(() => text('ugly.js').includes('function f(a, b) { return a + b }'), 'formatted');
	});
	await test('css suggestions', () => suggests('style.css', 5, 'color'));
	await test('html suggestions', () => suggests('page.html', 6, 'section'));
	await test('package.json suggestions', () => suggests('package.json', 2, 'scripts'));
	await test('colors for python, rust, go, shell and yaml', async () => { for (const f of ['a.py', 'a.rs', 'a.go', 'a.sh', 'a.yaml']) { await colors(f); } });
}
if (group === 'tools') {
	const remote = path.join(work, 'remote.git'), other = path.join(work, 'other');
	execFileSync('git', ['init', '-q', '--bare', '-b', 'main', remote], { env });
	git('remote', 'add', 'origin', remote); git('push', '-qu', 'origin', 'main');
	const at = (d, ...a) => execFileSync('git', ['-C', d, ...a], { env, encoding: 'utf8' }).trim();
	await test('git diff view', async () => {
		write('src/needle.ts', 'export const lyraNeedle = 2;\n');
		await page.keyboard.press('Control+Shift+G');
		await page.locator('.scm-view .monaco-list-row', { hasText: 'needle.ts' }).first().click();
		await page.locator('.monaco-diff-editor .line-insert, .monaco-diff-editor .char-insert').first().waitFor();
	});
	await test('git push and pull', async () => {
		git('commit', '-qam', 'from lyra'); await command('Git: Push');
		await until(() => at(remote, 'log', '-1', '--format=%s', 'main') === 'from lyra', 'pushed');
		execFileSync('git', ['clone', '-q', remote, other], { env });
		fs.writeFileSync(path.join(other, 'pulled.txt'), 'x'); at(other, 'add', '.'); at(other, 'commit', '-qm', 'from other'); at(other, 'push', '-q');
		await command('Git: Pull');
		await until(() => fs.existsSync(path.join(project, 'pulled.txt')), 'pulled');
	});
	await test('git new branch', async () => {
		await command('Git: Create Branch...');
		const input = page.locator('.quick-input-widget input.input'); await input.waitFor(); await new Promise(r => setTimeout(r, 800));
		await input.fill('feature'); await page.keyboard.press('Enter');
		await until(() => git('branch', '--show-current').trim() === 'feature', 'branch created');
	});
	await test('build task', async () => { await page.keyboard.press('Control+Shift+B'); await until(() => text('built.txt') === 'built\n', 'task ran'); });
	await test('image preview', async () => {
		await open('picture.png');
		await until(async () => { for (const f of page.frames()) { if (await f.evaluate(() => [...document.images].some(i => i.naturalWidth > 10)).catch(() => false)) { return true; } } }, 'picture drawn');
	});
}
if (group === 'claude') {
	// The side bar page is narrow; the one in a tab is wide.
	const inSideBar = async () => { for (const f of page.frames()) { if (f !== page.mainFrame() && await f.evaluate(() => innerWidth < 700 && /sign in/i.test(document.body?.innerText ?? '')).catch(() => false)) { return true; } } };
	await test('install Claude Code from Open VSX', async () => {
		await page.keyboard.press('Control+Shift+X');
		await page.locator('.extensions-viewlet .search-box, .extensions-viewlet .header .monaco-editor').first().click();
		await page.keyboard.type('@id:anthropic.claude-code');
		const row = page.locator('.extensions-viewlet .monaco-list-row', { hasText: 'Claude Code' }).first();
		await row.waitFor({ timeout: 30000 });
		await row.locator('.extension-action.install:not(.hide)', { hasText: 'Install' }).first().click();
		const trust = page.locator('.monaco-dialog-box .monaco-button', { hasText: 'Trust Publisher' });
		await trust.waitFor({ timeout: 10000 }).then(() => trust.first().click(), () => { });
		await until(() => fs.readdirSync(path.join(work, 'ext')).some(f => f.startsWith('anthropic.claude-code-')), 'installed', 150000);
		return fs.readdirSync(path.join(work, 'ext')).find(f => f.startsWith('anthropic.'));
	});
	await test('open Claude Code', async () => {
		await new Promise(r => setTimeout(r, 4000));
		// The default place is the side bar, so no tab may open.
		await page.locator('.statusbar-item', { hasText: 'Claude Code' }).first().click();
		let text = '';
		// Its own first screen, not the extension's description page. Nobody is signed in here.
		await until(async () => {
			for (const f of page.frames()) { const t = await f.evaluate(() => document.body?.innerText ?? '').catch(() => ''); if (/log ?in|sign ?in|subscription/i.test(t) && /claude/i.test(t) && !/Changelog/.test(t)) { text = t; return true; } }
		}, 'Claude sign-in screen', 40000);
		if (!await inSideBar() || await page.locator('.tab', { hasText: /^Claude Code/ }).count()) { throw new Error('opened in a tab, not in the side bar'); }
		return JSON.stringify(text.replace(/\s+/g, ' ').slice(0, 160));
	});
	await test('Claude Code in a tab', async () => {
		const trust = page.locator('.monaco-dialog-box .monaco-button', { hasText: 'Trust folder' });
		await trust.waitFor({ timeout: 8000 }).then(() => trust.click(), () => { });
		await command('Claude Code: Open in New Tab');
		await page.locator('.tab', { hasText: /^Claude Code/ }).first().waitFor();
	});
	await test('Claude Code side bar after a restart', async () => {
		if (!await stop()) { throw new Error('did not close'); }
		await start();
		await until(inSideBar, 'Claude in the side bar', 25000);
	});
}
if (!await stop()) { failed++; console.log('FAIL  close within 15 seconds'); }
process.exit(failed ? 1 : 0);

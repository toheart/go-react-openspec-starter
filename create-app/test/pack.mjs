// 从真实发布包启动 CLI。测试不依赖仓库中的 node_modules，不写入目标业务仓库。
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));
const base = process.env.STARTER_TEST_ROOT || (process.platform === 'win32' && existsSync('D:/dsh-scratch')
  ? 'D:/dsh-scratch/starter-test' : tmpdir());
mkdirSync(base, { recursive: true });
const work = mkdtempSync(join(base, 'starter-'));
const out = resolve(process.env.STARTER_PACK_DIR || work);
mkdirSync(out, { recursive: true });
const target = join(work, 'generated-project');
const pkg = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));
const env = { ...process.env, TEMP: work, TMP: work, TMPDIR: work, PYTHONUTF8: '1' };
const run = (cwd, bin, ...args) => execFileSync(bin, args, { cwd, stdio: 'inherit', env });
const npm = (cwd, ...args) => run(cwd, process.execPath, process.env.npm_execpath, ...args);
const read = path => readFileSync(join(target, path), 'utf8');
const json = path => JSON.parse(read(path));

console.log('Smoke directory:', work);
const [packed] = JSON.parse(execFileSync(process.execPath, [
  process.env.npm_execpath, 'pack', '--json', '--ignore-scripts', '--pack-destination', out,
], { cwd: root, env, encoding: 'utf8' }));
const tarball = join(out, packed.filename);
npm(work, 'install', '--prefix', work, '--ignore-scripts', '--no-package-lock', '--no-audit', '--no-fund', tarball);
const cli = join(work, 'node_modules', pkg.name, pkg.bin['create-go-react-app']);
const shim = process.platform === 'win32' ? 'create-go-react-app.cmd' : 'create-go-react-app';
assert.ok(existsSync(join(work, 'node_modules/.bin', shim)), 'Missing installed CLI entrypoint');
const moduleBase = 'github.com/example/order-center';
const args = [target, '--yes', '--module', moduleBase, '--slug', 'order-center', '--skip-git'];
function rejects(argv) {
  const result = spawnSync(process.execPath, [cli, ...argv], { cwd: work, env, timeout: 15000 });
  assert.ifError(result.error);
  assert.notEqual(result.status, 0, argv.join(' '));
}
rejects([target, '--yes']);
rejects([target, '--yes', '--module', '../invalid']);
rejects([target, '--yes', '--module', moduleBase, '--slug', 'Invalid Slug']);
assert.ok(!existsSync(target));
run(work, process.execPath, cli, ...args);
assert.ok(!existsSync(join(target, '.git')));
assert.ok(existsSync(join(target, '.gitignore')));
assert.ok(!existsSync(join(target, 'gitignore')));
assert.ok(read('frontend/.gitignore').includes('e2e/artifacts/'));
assert.ok(!existsSync(join(target, 'frontend/gitignore')));
const manifest = json('.starter.json');
// 在目录名与显式 slug 不同的情况下，分别核对显式参数和目录推导。
const derived = join(work, 'Derived Name');
run(work, process.execPath, cli, derived, '-y', '--module', 'github.com/example/derived-name',
  '--skip-git', '--skip-go-mod-tidy');
assert.equal(JSON.parse(readFileSync(join(derived, 'frontend/package.json'))).name, 'derived-name-frontend');
assert.deepEqual(JSON.parse(readFileSync(join(derived, '.starter.json'))), manifest);
rejects(args);
assert.deepEqual(json('.starter.json'), manifest);
assert.equal(manifest.package, pkg.name);
assert.equal(manifest.version, pkg.version);
assert.equal(manifest.schemaVersion, 1);
const moduleName = moduleBase + '/backend';
for (const [path, values] of Object.entries({
  'backend/go.mod': ['module ' + moduleName],
  'backend/.golangci.yml': ['module-path: ' + moduleName, '- ' + moduleName],
  'backend/Makefile': ['APP_NAME := order-center'],
  'backend/cmd/main.go': ['"order-center"', '"Order Center backend service"'],
  'backend/conf/conf.go': ['SetEnvPrefix("ORDER_CENTER")', 'SetDefault("app.name", "order-center")'],
  'backend/etc/config.dev.yaml': ['name: order-center'],
  'backend/etc/config.prod.yaml': ['name: order-center'],
  'frontend/index.html': ['<title>Order Center</title>'],
  'openspec/config.yaml': ['schema: spec-driven-custom', 'Project: Order Center', 'Module: ' + moduleName],
  'README.md': ['# Order Center'],
})) {
  for (const value of values) assert.ok(read(path).includes(value), path + ' missing ' + value);
}
for (const meta of [json('frontend/package.json'), json('frontend/package-lock.json'),
  json('frontend/package-lock.json').packages['']]) assert.equal(meta.name, 'order-center-frontend');

// 对照仓库源目录，捕获打包忽略规则误删隐藏文件或嵌套锁文件的问题。
const source = execFileSync('git', ['ls-files', '-z', '--cached', '--others', '--exclude-standard', 'templates'],
  { cwd: root, encoding: 'utf8' }).split('\0').filter(Boolean);
for (const file of source) {
  if (!existsSync(join(root, file))) continue;
  const rel = file.slice('templates/'.length);
  assert.ok(existsSync(join(target, rel.replace(/(^|\/)gitignore$/, '$1.gitignore'))), 'Missing ' + rel);
  if (rel.endsWith('.go')) {
    assert.ok(!read(rel).includes('github.com/toheart/go-react-openspec-starter/backend'), rel);
    assert.ok(!read(rel).includes('\r\n'), rel);
  }
}
for (const [path, hash] of Object.entries(manifest.files)) {
  assert.match(path, /^(?:\.agents\/skills\/|\.(?:codex|claude)\/agents\/|scripts\/|openspec\/(?:docs|schemas)\/|(?:backend\/)?AGENTS\.md$|CLAUDE\.md$)/);
  if (path.endsWith('.md')) {
    for (const [, ref] of read(path).matchAll(/\]\(([^ )]+\.md)(?:#[^)]*)?\)/g)) {
      if (!ref.includes('://')) assert.ok(existsSync(join(target, dirname(path), ref)), path + ' -> ' + ref);
    }
  }
  assert.equal(createHash('sha256').update(readFileSync(join(target, path))).digest('hex'), hash, path);
}
const skills = readdirSync(join(target, '.agents/skills'));
for (const name of ['feature-design', 'feature-exec', 'design-review', 'test-design', 'bugfix', 'system-e2e']) {
  assert.ok(skills.includes(name), name);
}
for (const name of skills) {
  const file = `.agents/skills/${name}/SKILL.md`;
  assert.ok(manifest.files[file], file);
  assert.ok(read(file).startsWith(`---\nname: ${name}\n`), file);
}
for (const file of ['scripts/orchestrator-state.py', 'openspec/schemas/spec-driven-custom/schema.yaml',
  '.codex/agents/frontend-implementer.toml', '.claude/agents/backend-reviewer.md']) assert.ok(manifest.files[file], file);
const roles = (dir) => readdirSync(join(target, dir)).map(f => f.split('.')[0]).sort();
assert.deepEqual(roles('.codex/agents'), roles('.claude/agents'));
run(target, 'python', '-B', '-c', [
  'import tomllib, pathlib',
  'for file in pathlib.Path(".codex/agents").glob("*.toml"):',
  '    config = tomllib.loads(file.read_text(encoding="utf8"))',
  '    assert config["name"] == file.stem and config["developer_instructions"].strip(), file',
].join('\n'));
console.log('Verified metadata and workflow files:', Object.keys(manifest.files).length);

run(target, 'python', '-B', 'scripts/orchestrator-state.py', 'validate-structure');
run(target, 'python', '-B', '-m', 'unittest', 'discover', '-s', 'scripts', '-p', 'test_*.py');
run(join(target, 'backend'), 'make', 'lint', 'test', 'build');
const frontend = join(target, 'frontend');
npm(frontend, 'ci', '--no-audit', '--no-fund');
for (const name of ['lint', 'test', 'build']) npm(frontend, 'run', name);
console.log('Verified package:', tarball);
if (process.env.npm_lifecycle_event === 'publish:verified') npm(root, 'publish', tarball);

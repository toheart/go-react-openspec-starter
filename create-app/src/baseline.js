import { createHash } from 'node:crypto';
import { readFile, readdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

// 只跟踪工作流源文件。业务实现、历史 change、运行状态和 IDE 镜像由项目自己维护。
const directories = [
  '.agents/skills', '.claude/agents', '.codex/agents',
  'openspec/docs', 'openspec/schemas', 'scripts',
];

export async function writeBaseline(target) {
  const pkg = JSON.parse(await readFile(new URL('../package.json', import.meta.url), 'utf8'));
  const paths = ['AGENTS.md', 'CLAUDE.md', 'backend/AGENTS.md'];
  async function collect(dir) {
    for (const entry of await readdir(join(target, dir), { withFileTypes: true })) {
      const path = `${dir}/${entry.name}`;
      if (entry.isDirectory()) await collect(path);
      else if (entry.isFile()) paths.push(path);
    }
  }
  for (const dir of directories) await collect(dir);
  const files = {};
  for (const path of paths.sort()) {
    files[path] = createHash('sha256').update(await readFile(join(target, path))).digest('hex');
  }
  const baseline = { schemaVersion: 1, package: pkg.name, version: pkg.version, files };
  await writeFile(join(target, '.starter.json'), JSON.stringify(baseline, null, 2) + '\n');
}

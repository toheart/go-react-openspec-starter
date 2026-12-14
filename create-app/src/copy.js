import { cp, rename, mkdir, readFile, writeFile, readdir } from 'node:fs/promises';
import { resolve, dirname, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { existsSync } from 'node:fs';

const __dirname = dirname(fileURLToPath(import.meta.url));

const SKIP_PATTERNS = ['node_modules', 'npm-cache', '.tmpbin', 'dist', 'dist-ssr', '__pycache__'];

function shouldSkip(src) {
  const parts = src.split(sep);
  return SKIP_PATTERNS.some((p) => parts.includes(p))
    || parts.slice(0, 3).join('/') === 'frontend/e2e/artifacts'
    || parts.slice(0, 2).join('/') === 'backend/bin'
    || /\.(local|pyc)$/.test(src);
}

/**
 * 将内嵌的 templates/ 目录复制到目标路径，
 * 并将 gitignore 重命名为 .gitignore（npm publish 会吞掉 .gitignore）
 */
export async function copyTemplate(targetDir) {
  const templatesDir = resolve(__dirname, '..', 'templates');

  if (existsSync(targetDir)) {
    throw new Error(`目标目录已存在: ${targetDir}`);
  }

  await mkdir(targetDir, { recursive: true });

  await cp(templatesDir, targetDir, {
    recursive: true,
    filter: (src) => !shouldSkip(relative(templatesDir, src)),
  });

  // 按模板的 .gitattributes 生成 LF 文本，避免 Windows 上首次 lint 和基线哈希漂移。
  for (const name of await readdir(targetDir, { recursive: true })) {
    if (!/\.(go|mod|sum|sh|ps1|toml|md|py|yaml|yml|json|ts|tsx|js|css|html)$|(^|[\\/])Makefile$/.test(name)) continue;
    const file = resolve(targetDir, name);
    const content = await readFile(file, 'utf8');
    if (content.includes('\r\n')) await writeFile(file, content.replaceAll('\r\n', '\n'));
  }

  // npm 不打包 .gitignore，两个模板目录均在生成后恢复文件名。
  for (const dir of [targetDir, resolve(targetDir, 'frontend')]) {
    await rename(resolve(dir, 'gitignore'), resolve(dir, '.gitignore'));
  }
}

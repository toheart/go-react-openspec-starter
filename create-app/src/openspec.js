import { writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';

/**
 * 注入生成项目的 OpenSpec 上下文。
 *
 * 只写 schema 与项目事实。写作约束由
 * `openspec/schemas/spec-driven-custom/schema.yaml` 的 artifact instruction
 * 和 templates 承载，避免同一约束在 config.rules 里再声明一遍。
 */
export async function injectOpenSpecContext(targetDir, inputs) {
  const configPath = resolve(targetDir, 'openspec/config.yaml');

  const content = `schema: spec-driven-custom

context: |
  Project: ${inputs.displayName}
  Module: ${inputs.backendModule}
  Tech stack: Go (Gin + Cobra + Viper + slog), React 19 (TypeScript + Vite)
  Architecture: DDD (domain / application / interfaces / infrastructure)
  API style: RESTful JSON, /api/v1/ prefix, unified {code, message, data} envelope
  Conventional commits required
  Backend port: 8080, Frontend dev port: 3000
`;

  await writeFile(configPath, content, 'utf-8');
}

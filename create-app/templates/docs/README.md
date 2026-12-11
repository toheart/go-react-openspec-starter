# Project conventions

本目录是生成项目的约定文档入口。

## 工程规范真相源

- Go 编码、日志、错误处理：`openspec/specs/backend-go-style/spec.md`（编码硬约束与范例索引见 `backend/AGENTS.md`，快速导览见 `docs/go-style.md`）
- HTTP API 契约：`openspec/specs/api-conventions/spec.md`（快速导览见 `docs/api-conventions.md`）
- TypeScript/React：`openspec/specs/frontend-typescript-style/spec.md`（导览见 `docs/typescript-style.md`）
- 测试规范：`openspec/specs/testing-standards/spec.md` 与 `docs/testing.md`

## 领域与流程

- [ubiquitous-language.md](./ubiquitous-language.md)：领域统一语言词汇表；新增领域概念先在此定义
- [quickstart.md](./quickstart.md)：5 分钟上手与 feature 工作流的完整走法

## Starter 自述

- [starter-metadata.md](./starter-metadata.md)：生成时会被重写的文件清单
- [starter-release-checklist.md](./starter-release-checklist.md)：发布脚手架基线前的核对项

## 相关目录

- `openspec/specs/`：OpenSpec 形式的工程规范（唯一真相源）
- `openspec/docs/`：编排状态约定与 test-guides 约定
- `.agents/skills/`：Skill 源目录
- `frontend/e2e/README.md`：系统 E2E 的按需运行入口与环境配置

# create-go-react-app

Go + React 全栈项目脚手架 CLI，集成 DDD 分层架构、OpenSpec 规范驱动和 AI feature 工作流。

## 使用方式

首次使用前，配置 GitHub Packages registry（一次性操作）：

```bash
npm config set @toheart:registry https://npm.pkg.github.com
```

然后创建项目：

```bash
npx @toheart/create-go-react-app my-project
cd my-project
make dev
```

交互式 CLI 只询问两个必填项：

1. **项目名称**（slug）
2. **Go module 路径**

其余配置（显示名、前端包名、环境变量前缀、后端 module）自动推导，确认后一步到位。

## 无人值守生成

```bash
npx @toheart/create-go-react-app order-center --yes --module github.com/acme/order-center
```

`--yes` 必须指定新目录和 `--module`，生成器自动追加 `/backend`。项目名默认取目录名，也可传 `--slug`。
`--skip-git` 跳过仓库初始化，`--skip-go-mod-tidy` 跳过依赖整理。已有目录不会被覆盖。

新项目根目录的 `.starter.json` 记录生成包名、实际版本和工作流源文件的 SHA-256。
它为后续比较本地定制保留生成时的基准，当前版本不自动更新存量项目。

## 生成的项目包含

- **Go 后端**：Cobra CLI + Gin HTTP + Viper 配置 + `log/slog` 日志，DDD 四层分层
- **React 前端**：TypeScript + Vite，共享 API Service 层
- **OpenSpec**：`spec-driven-custom` schema（capability spec + L1/L2/L3 任务分级 + 必填反模式与 Review Checklist）+ 4 套工程规范
- **AI feature 工作流**：`$feature-design` / `$feature-exec` 编排 Skill + Python 状态机 + 跨 IDE 共享状态
- **CI/CD**：GitHub Actions 流水线
- **容器化**：Dockerfile + docker-compose

## 生成的项目结构

```
my-project/
├── Makefile                          # make dev / check
├── docker-compose.yml
├── AGENTS.md                         # 项目规则与 AI 工作流入口
├── CLAUDE.md
├── .agents/skills/                   # Skill 源目录
├── .claude/agents/                   # Claude Code subagent 定义
├── .codex/agents/                    # Codex subagent 定义
├── scripts/
│   ├── orchestrator-state.py         # 设计/执行共享状态机
│   ├── check-test-env.py             # 测试环境检查
│   └── sync-ide-skills.*             # Skill 镜像同步
├── backend/
│   ├── Dockerfile
│   ├── Makefile
│   ├── cmd/                          # Cobra 入口
│   ├── conf/                         # Viper 配置
│   ├── etc/                          # YAML 配置文件
│   └── internal/
│       ├── domain/sample/            # 领域层
│       ├── application/sample/       # 应用层
│       ├── infrastructure/storage/   # 基础设施层
│       ├── interfaces/http/          # 接口层
│       ├── logging/
│       └── wire/                     # 依赖装配
├── frontend/
│   ├── Dockerfile
│   └── src/
│       ├── components/
│       ├── hooks/
│       ├── services/                 # API 调用层
│       └── types/
├── openspec/
│   ├── config.yaml                   # 项目上下文
│   ├── schemas/spec-driven-custom/   # 定制 artifact 模板
│   ├── specs/                        # 工程规范
│   ├── docs/                         # 编排状态与 test-guides 约定
│   └── changes/_example/             # 格式示例
└── .github/workflows/ci.yml
```

## Feature 工作流

Codex 子任务默认使用独立上下文。主模型由当前会话选择，生成项目中的 `.codex/agents/*.toml` 为各角色指定模型和推理强度。

| 任务 | 模型 | 推理强度 |
|---|---|---|
| React 前端编码、复杂后端实现 | GPT-6.3-Astra | High |
| 普通后端实现、测试设计、代码和架构审查 | GPT-6.2-Sol | High |
| 需求探索、测试编写、独立浏览器体验评审 | GPT-6.2-Sol | Medium |
| 交付必测项执行（`qa-tester`） | GPT-5.6-Luna | Medium |

后端按[任务风险](create-app/templates/.agents/skills/feature-exec/references/subagent-dispatch.md)分配。核心状态机、分布式事务、幂等补偿和跨模块架构重构直接使用复杂后端角色。前端由 Codex 前端角色直接实现。如需手动使用 Cursor，可在生成项目中运行 `python scripts/cursor-frontend.py --probe` 查看可用模型。

```mermaid
flowchart TD
  D["方案与验收场景 · 涉及规模时约定上限和验证办法"] --> G["设计确认与交接"]
  G --> T{"逐场景核对业务预期、风险和覆盖"}
  T -->|预期不清| D
  T -->|可直接规划或复用| I["主流程定稿 · 按端实现并写测试"]
  T -->|命中风险且缺直接覆盖| R["独立只读反例审阅"]
  R -->|契约存在歧义| D
  R -->|合并审阅结论| I
  I -->|有用户可见影响| U["现有开发入口独立试用"]
  I -->|无用户可见影响| C["按端代码审查 · 按风险派架构、性能等专项"]
  U -->|适用场景已复验| C
  C --> V["运行必跑测试，归集证据"]
  V -->|缺陷已定位| I
  V -->|证据齐全| A["确认交付并归档"]
```

新功能按设计和执行两步推进，缺陷修复单独记录诊断。Cursor、Claude Code 和 Codex 共用项目工件。

```text
$feature-design <change-name>
  explore（按需）→ propose → design-review → gate-design → write-handoff

$feature-exec <change-name>
  test-design → implement → experience-review → code-review → test-run → gate-delivery → archive

$bugfix <change-name>
  复现与诊断 → 确认根因 → 回归测试 → 最小修复 → 审查与实测 → 交付确认
```

- 设计侧与执行侧共享 `openspec/changes/<change-name>/.orchestrator/`，契约见生成项目的 `openspec/docs/orchestrator-state-convention.md`。
- 测试分层（7 层，含 Required / Optional 与按需执行通道）见 `openspec/docs/test-guides-convention.md`。
- 交付测试契约（分层、Required 判定、失败四分类、Gate 计算）见 `.agents/skills/feature-exec/references/delivery-contract.md`。
- 状态只能由 `scripts/orchestrator-state.py` 写入；编排定义变更后运行 `validate-structure` 自检。

## 开发此 CLI

```bash
# 克隆仓库
git clone https://github.com/toheart/go-react-openspec-starter.git
cd go-react-openspec-starter

# 安装依赖
cd create-app && npm install && cd ..

# 本地测试
make dev          # 交互式生成 test-project/
make test         # 打包、安装 CLI、生成项目并执行验收

# 发布（打 tag 后 GitHub Actions 自动发布到 GitHub Packages）
git tag v1.0.0
git push origin v1.0.0
```

### 发布前验收

PR、main 分支和 v 开头的版本标签会运行 `make test`。建议使用 Node 22、Python 3.12、Go 1.25+、Git 和 Make。
使用 `STARTER_TEST_ROOT` 指定临时产物父目录。验收从实际 npm 包生成新项目，核对元数据、工作流文件、
引用和 Agent，执行编排器测试、Go 与 React 的 lint、测试和构建。标签构建通过后发布同一个 tarball。
本地 `make publish` 也会先执行同样的验收，再发布通过的包。

## License

MIT

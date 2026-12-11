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

Codex 的前端实现角色只调用当前系统的原生 Cursor CLI 写前端代码。用 `python scripts/cursor-frontend.py --probe` 在生成的项目根目录查看选择结果。精确命中 `gemini4-neon` 时指定该模型，未命中时使用 Cursor 的默认模型；CLI 无法执行时由原 Codex 前端角色接手。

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

功能开发统一走两个编排 Skill，状态跨 Cursor / Claude Code / Codex 共享：

```text
$feature-design <change-name>
  explore（按需）→ propose → design-review → gate-design → write-handoff

$feature-exec <change-name>
  test-design → implement → code-review → test-run → gate-delivery → archive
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
make dev          # 创建 test-project/ 进行测试

# 发布（打 tag 后 GitHub Actions 自动发布到 GitHub Packages）
git tag v1.0.0
git push origin v1.0.0
```

## License

MIT

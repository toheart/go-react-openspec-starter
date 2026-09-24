.PHONY: dev test publish clean

# 本地开发测试：创建一个临时项目（交互式，需要终端）
dev:
	@cd create-app && node bin/create.js ../test-project

# 生成一个 smoke 项目。CLI 是交互式的，缺少 TTY 时会直接取消，
# 因此这里显式检查产物，避免「没生成任何东西但退出码为 0」的假通过。
test:
	@rm -rf .tmpbin/smoke-test
	@cd create-app && node bin/create.js ../.tmpbin/smoke-test
	@test -d .tmpbin/smoke-test || { \
		echo "smoke test 失败：未生成 .tmpbin/smoke-test。"; \
		echo "create-go-react-app 需要交互式终端；请在真实终端里执行 make test，"; \
		echo "或直接运行 cd create-app/templates && python scripts/orchestrator-state.py validate-structure"; \
		exit 1; \
	}

# 发布到 npm
publish:
	@cd create-app && npm publish

# 清理测试产物
clean:
	@rm -rf test-project .tmpbin

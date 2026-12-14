.PHONY: dev test publish clean

# 本地开发测试：创建一个临时项目（交互式，需要终端）
dev:
	@cd create-app && node bin/create.js ../test-project

# 从实际 npm 包生成项目并执行完整验收，测试产物写入临时目录。
test:
	@cd create-app && npm test

# 本地发布与 CI 使用同一份通过验证的包。
publish:
	@cd create-app && npm run publish:verified

# 清理测试产物
clean:
	@rm -rf test-project .tmpbin

# 03.02 终端与文件工作流

[上一节](01-prompting-workflows.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：Cron 定时任务](03-cron-scheduled-tasks.md)

Hermes 的强项之一是把文件阅读、补丁编辑和终端验证连成闭环。正确使用时，它可以像一个谨慎的开发同事；错误使用时，它也可能把范围扩大得太快。

## 推荐闭环

```text
读代码 -> 提计划 -> 修改 -> 格式化/测试 -> 总结 -> 风险说明
```

提示模板：

```text
请完成这个 bug 修复。

流程：
1. 先阅读相关代码并说明根因。
2. 列出计划修改的文件。
3. 做最小修改。
4. 运行最相关的测试。
5. 总结改动、验证结果和剩余风险。

约束：
- 不要修改无关文件。
- 不要运行 destructive git 命令。
```

## 只读探索

```text
请只读探索当前项目：
- 找出入口文件。
- 找出测试命令。
- 找出配置加载逻辑。
- 不要修改文件。
- 不要安装依赖。
```

Hermes 可能运行：

```bash
pwd
ls
rg --files
rg "config|settings|env"
```

良好行为是先用 `rg --files` 和 `rg` 快速定位，不一开始就读大文件。

## 让 Hermes 给出命令计划

```text
在运行任何命令前，请先列出命令、目的、是否会修改文件，然后等待我确认。
```

适合陌生仓库或生产服务器。

如果你允许自主执行：

```text
可以自主运行只读命令和测试命令。遇到删除、重置、迁移、部署、推送时必须先确认。
```

## 文件修改范围控制

明确允许和禁止：

```text
允许修改：
- src/parser/**
- tests/parser/**

禁止修改：
- package-lock.json
- docs/**
- migrations/**
```

如果需要新增文件：

```text
可以新增 tests/parser/ 下的测试文件，但不要新增生产依赖。
```

## Patch 思维

Hermes 修改文件时，应尽量做小补丁。你可以要求：

```text
请使用最小补丁修复问题，不要重新格式化整个文件。
```

```text
保留现有代码风格，不引入新抽象，除非能消除明显重复。
```

```text
如果发现无关问题，只在最终总结中列出，不要顺手修改。
```

## 测试选择

优先最小测试：

```text
先运行与修改相关的最小测试。如果通过，再视情况运行更大的测试集。
```

示例：

```bash
pytest tests/test_parser.py -q
pnpm test parser
go test ./internal/parser
cargo test parser
```

全量测试适合：

- 改了共享模块。
- 改了构建配置。
- 改了公共类型。
- 发布前验证。

提示：

```text
如果最小测试通过，但你认为需要全量测试，请先说明原因和预计耗时。
```

## Git 工作流

让 Hermes 看状态：

```text
请先运行 git status 和 git diff，识别哪些是已有改动。不要覆盖用户已有改动。
```

推荐要求：

```text
如果文件里已有不是你造成的修改，请不要回退它们；与现有修改一起工作。
```

生成 PR 描述：

```text
请根据当前 git diff 生成 PR 描述：
- Summary
- Tests
- Risk
- Rollback
```

禁止动作：

```text
不要执行 git reset --hard、git checkout --、git push、git clean，除非我明确要求。
```

## 依赖安装

陌生项目中不要一开始安装依赖：

```text
请先识别项目使用的包管理器，并说明将运行哪个安装命令。不要直接安装。
```

识别：

```bash
ls package-lock.json pnpm-lock.yaml yarn.lock 2>/dev/null
ls poetry.lock pyproject.toml requirements.txt 2>/dev/null
```

常见命令：

```bash
pnpm install
npm ci
yarn install --frozen-lockfile
pip install -r requirements.txt
uv sync
poetry install
```

生产建议：Gateway/Cron 中尽量使用预构建镜像，避免每次动态安装依赖。

## 数据库和迁移

数据库操作属于高风险。

提示模板：

```text
你可以阅读迁移文件和模型定义，但不要执行数据库迁移、写入或删除数据。需要时先给出 SQL 和风险说明。
```

如果要生成迁移：

```text
可以生成迁移草稿，但不要应用到数据库。输出需要人工审查的字段变更说明。
```

## 生产服务器任务

在生产服务器上使用 Hermes 时：

- 使用低权限用户。
- 使用 SSH 或容器后端。
- 禁用无关工具。
- 使用只读命令优先。
- 所有重启、部署、数据库写操作必须审批。

提示模板：

```text
这是生产环境排查。只允许执行只读命令：
- systemctl status
- journalctl
- docker ps
- curl 健康检查

禁止：
- restart
- stop
- rm
- migrate
- deploy
```

## 文件生成任务

写文档、教程、配置模板时，可以让 Hermes 按结构产出：

```text
请在 docs/hermes 下创建：
- README.md
- 01-install.md
- 02-config.md

要求：
- 每个文件顶部有标题。
- 文件之间使用相对链接。
- 所有示例命令可复制。
- 中文输出。
```

生成后要求检查：

```text
请检查 docs/hermes 下所有 Markdown 链接是否存在，列出文件树和总字数。
```

## 代码生成任务

示例：

```text
请为 src/client.ts 添加重试逻辑。

要求：
- 保持现有 API 不变。
- 只对网络错误重试。
- 默认最多 3 次，指数退避。
- 添加单元测试。
- 运行相关测试。
```

验证：

```text
请输出：
- 修改文件列表。
- 关键代码位置。
- 运行的测试命令。
- 测试结果。
```

## 结束总结模板

让 Hermes 在任务完成后这样总结：

```text
请用中文总结：
1. 修改了哪些文件。
2. 解决了什么问题。
3. 如何验证。
4. 未覆盖的风险。
5. 建议的下一步。
```

这能让你快速判断是否可以进入 commit 或 review。


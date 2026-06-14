# Agent读取SKILL.md并执行程序的演示项目

这个目录演示一个简化版Agent Runtime，用来说明真实Skills使用场景里的核心链路：

1. 扫描 `Skills/skills` 目录。
2. 只读取每个 `SKILL.md` 顶部的 `name` 和 `description`。
3. 根据用户请求选择一个Skill。
4. 触发后读取该Skill的完整 `SKILL.md`。
5. 根据 `SKILL.md` 中的资源说明，读取 `references/` 或执行 `scripts/`。
6. 把执行轨迹交给LLM生成最终回答；没有LLM密钥时使用离线演示逻辑。

## 目录结构

```text
Skills/
├── SkillsAgent/
│   ├── agent_runtime.py
│   ├── README.md
│   └── examples/
│       ├── code-change-request.txt
│       ├── data-research-request.txt
│       ├── incident-request.txt
│       └── requirement-request.txt
└── skills/
    ├── llm-code-change-strategist/
    ├── llm-data-researcher/
    ├── llm-incident-commander/
    └── llm-requirement-planner/
```

## 核心机制

实际Agent通常不会一开始读取所有Skill正文，而是先使用轻量元数据：

```text
Skills/skills/llm-data-researcher/SKILL.md
---
name: llm-data-researcher
description: 面向复杂业务问题的数据研究技能...
---
```

当用户请求命中这个Skill后，Agent才读取完整 `SKILL.md`，并继续按正文中的指引读取或执行：

```text
references/complex-scenario.md
scripts/research_plan.py
```

## 默认运行

直接运行会读取 `Skills/SkillsAgent/.env` 并默认尝试调用LLM：

```powershell
python .\Skills\SkillsAgent\agent_runtime.py "使用llm-data-researcher，为高级会员留存下降设计数据研究计划"
```

如果需要离线演示，不调用LLM，添加 `--offline`：

```powershell
python .\Skills\SkillsAgent\agent_runtime.py "使用llm-data-researcher，为高级会员留存下降设计数据研究计划" --offline
```

如果在PyCharm里直接运行 `agent_runtime.py`，没有填写参数时会使用默认演示请求，并默认尝试调用 `.env` 中配置的大模型。若只想调试本地流程，建议在 Run Configuration 的 Parameters 中填写：

```text
"使用llm-data-researcher，为高级会员留存下降设计数据研究计划" --offline
```

如果只想看机器可读轨迹：

```powershell
python .\Skills\SkillsAgent\agent_runtime.py "使用llm-code-change-strategist，规划订单结算异步改造" --offline --trace-json
```

输出会展示：

- Agent发现了哪个Skill。
- 为什么选择它。
- 读取了哪个 `SKILL.md`。
- 读取了哪个参考文档。
- 执行了哪个脚本。
- 脚本输出预览。

## 接入真实LLM

`SkillsAgent` 会自动读取同目录下的 `.env` 文件。当前变量名使用演示代码中的命名：

```text
LLM_MODEL=qwen3-max
LLM_API_URL=https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions
LLM_API_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_API_KEY=your-api-key
```

也可以在PowerShell中临时设置兼容Chat Completions格式的接口环境变量：

```powershell
$env:LLM_API_KEY="你的密钥"
$env:LLM_API_URL="https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
$env:LLM_MODEL="qwen3-max"
python .\Skills\SkillsAgent\agent_runtime.py "帮我规划一次支付成功率下降的故障排查"
```

默认接入LLM后，Agent会让LLM参与两个决策：

- Skill选择：基于所有Skill的 `name` 和 `description` 选择最合适的Skill。
- 执行规划：读取完整 `SKILL.md` 后，决定读取哪些参考文档、执行哪些脚本。

`--online` 是兼容参数；当前不加 `--offline` 时就会默认启用真实LLM调用：

```powershell
python .\Skills\SkillsAgent\agent_runtime.py "帮我规划一次支付成功率下降的故障排查"
```

如果SSL证书或网络环境异常，程序会自动回退到离线逻辑，并把错误写入标准错误输出。

## 安全边界

演示代码做了两个基本限制：

- 只能读取被选中Skill目录内的资源。
- 只能执行被选中Skill目录内的 `scripts/*.py` 脚本。

这对应真实Agent Runtime里的一个重要原则：Skill可以指导Agent行动，但Runtime仍要负责路径校验、执行权限、超时和结果采集。

## 流程图

```mermaid
flowchart TD
    A["用户请求"] --> B["扫描 Skills/skills/*/SKILL.md"]
    B --> C["读取 frontmatter: name + description"]
    C --> D["选择 Skill"]
    D --> E["读取完整 SKILL.md"]
    E --> F["规划资源动作"]
    F --> G["读取 references"]
    F --> H["执行 scripts"]
    G --> I["汇总执行轨迹"]
    H --> I
    I --> J["LLM生成最终回答或离线输出"]
```

# 04-YAML 配置模板

## development.yaml

```yaml
environment: development

runtime:
  max_steps: 12
  max_tool_calls: 30
  max_run_seconds: 600
  checkpoint_enabled: true

model:
  default: fake
  providers:
    fake:
      type: fake
    fast:
      type: open_compatible
      model_name: example-fast-model
    strong:
      type: open_compatible
      model_name: example-strong-model
  routes:
    summarize: fast
    coding: strong
    default: strong

workspace:
  root: ./workspace
  max_file_size_bytes: 1048576
  writable_paths:
    - src/
    - tests/

tools:
  read_file:
    enabled: true
    risk: read
  search_code:
    enabled: true
    risk: read
  write_file:
    enabled: true
    risk: write
    require_approval: false
  run_tests:
    enabled: true
    risk: execute
    require_approval: false

policy:
  default_deny_unknown_tools: true
  require_approval_for:
    - send_email
    - deploy_prod
    - delete_file
  blocked_path_patterns:
    - .env
    - id_rsa
    - secrets/

observability:
  trace_enabled: true
  log_level: DEBUG
  redact_sensitive: true
```

## production.yaml

```yaml
environment: production

runtime:
  max_steps: 16
  max_tool_calls: 40
  max_run_seconds: 900
  checkpoint_enabled: true

model:
  default: strong
  providers:
    fast:
      type: open_compatible
      model_name: example-fast-model
    strong:
      type: open_compatible
      model_name: example-strong-model
  routes:
    classify: fast
    summarize: fast
    coding: strong
    default: strong

workspace:
  root: /srv/agent/workspaces
  max_file_size_bytes: 524288
  writable_paths:
    - src/
    - tests/
  allow_network: false

tools:
  read_file:
    enabled: true
    risk: read
  search_code:
    enabled: true
    risk: read
  write_file:
    enabled: true
    risk: write
    require_approval: true
  run_tests:
    enabled: true
    risk: execute
    require_approval: false
  run_shell:
    enabled: false
    risk: execute
    require_approval: true

policy:
  default_deny_unknown_tools: true
  require_approval_for:
    - write_file
    - run_shell
    - send_email
    - deploy_prod
  max_cost_usd_per_run: 3.0
  max_runs_per_user_per_hour: 20
  blocked_path_patterns:
    - .env
    - "*.pem"
    - id_rsa
    - secrets/

observability:
  trace_enabled: true
  log_level: INFO
  redact_sensitive: true
  retention_days: 30
```

## 配置校验

```python
def validate_config(config):
    assert config["runtime"]["max_steps"] > 0
    assert config["runtime"]["max_tool_calls"] >= config["runtime"]["max_steps"]
    assert config["policy"]["default_deny_unknown_tools"] is True

    if config["environment"] == "production":
        assert config["observability"]["redact_sensitive"] is True
        assert config["runtime"]["checkpoint_enabled"] is True
```

下一篇：[05-评测集模板](./05-评测集模板.md)

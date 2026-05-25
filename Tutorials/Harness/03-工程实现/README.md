# 03-工程实现

本章用 Python 实现一个轻量 Harness。代码示例强调结构和边界，真实项目中可以替换模型适配器、工具实现和存储层。

## 本章目录

- [01-Python 最小 Harness](./01-Python最小Harness.md)
- [02-工具注册与 Schema](./02-工具注册与Schema.md)
- [03-任务计划与执行循环](./03-任务计划与执行循环.md)
- [04-错误处理、重试与恢复](./04-错误处理重试与恢复.md)
- [05-配置、目录与工程组织](./05-配置目录与工程组织.md)

## 本章最终结构

```text
harness_demo/
  harness/
    models.py
    tools.py
    runtime.py
    policy.py
    trace.py
  app.py
  tests/
    test_runtime.py
```

上一章：[02-核心架构](../02-核心架构/README.md)

下一章：[04-高级能力](../04-高级能力/README.md)

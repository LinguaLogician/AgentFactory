# 复杂场景：会员流失率异常上升

## 用户请求

增长团队说：“过去两周高级会员30日留存明显下降，但同期广告投放、价格策略和推荐算法都发生过变化。请帮我们规划一次数据研究，找出最可能的原因和下一步实验。”

## Agent需要规划的内容

- 明确指标口径：30日留存、会员等级、首购时间、续费状态、退款和取消订阅。
- 设计假设树：获客质量、价格变化、推荐质量、客服体验、履约时效、埋点问题。
- 规划查询路线：先校验数据质量，再分渠道、地区、价格、会员等级和版本分析。
- 识别混杂因素：节假日、促销周期、投放人群变化、算法灰度重叠、样本截断。
- 输出行动建议：短期止损、补充实验、长期指标体系。

## LLM参与方式

LLM用于生成假设树、SQL草案、偏差检查清单和报告结构。Agent必须把任何数值结论留给真实查询，不允许LLM编造百分比。

## 示例输入

```json
{
  "研究问题": "高级会员30日留存下降",
  "时间窗口": "最近14天与前一周期对比",
  "核心指标": ["30日留存率", "续费率", "取消订阅率", "退款率", "推荐点击率"],
  "已知变更": [
    "渠道A广告预算提升40%",
    "高级会员首月折扣从8折调整为7折",
    "推荐算法v12灰度到30%用户"
  ],
  "可用表": {
    "users": ["user_id", "signup_channel", "region", "created_at"],
    "subscriptions": ["user_id", "tier", "started_at", "cancelled_at", "price_plan"],
    "events": ["user_id", "event_name", "event_time", "app_version"],
    "experiments": ["user_id", "experiment_name", "variant", "assigned_at"]
  }
}
```

## 期望输出

Agent最终应输出研究问题定义、假设树、查询计划、SQL草案、偏差检查、分析路线、报告模板和下一步实验建议。

## 示例命令

```powershell
python .\Skills\skills\llm-data-researcher\scripts\research_plan.py --dry-run
```

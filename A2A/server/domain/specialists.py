from __future__ import annotations

import json

from abc import ABC, abstractmethod
from typing import Any

from common.protocol import try_parse_json
from server.domain.knowledge import CatalogItem, KnowledgeBase
from server.llm import LLMClient


class Specialist(ABC):
    name: str
    title: str
    description: str

    @abstractmethod
    async def run(self, input_text: str) -> dict[str, Any]:
        raise NotImplementedError

    def payload(self, input_text: str) -> dict[str, Any]:
        parsed = try_parse_json(input_text)
        if isinstance(parsed, dict):
            return parsed
        return {"user_request": input_text, "task": input_text, "previous_findings": {}}


class IntakeSpecialist(Specialist):
    name = "intake"
    title = "Intake Agent"
    description = "Extracts objectives, constraints, regions, and success criteria."

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    async def run(self, input_text: str) -> dict[str, Any]:
        payload = self.payload(input_text)
        result = await self.llm.complete_json(
            system=(
                "You are an enterprise product launch intake agent. Extract only facts "
                "and reasonable assumptions. Return valid JSON."
            ),
            user=(
                "Return JSON with keys: product_summary, target_segments, regions, "
                "launch_window, constraints, success_metrics, assumptions.\n\n"
                f"Request:\n{payload.get('user_request', input_text)}"
            ),
        )
        return {
            "agent": self.name,
            "summary": result.get("product_summary", "Launch intake completed."),
            "details": result,
            "next_actions": ["Validate assumptions with product owner."],
        }


class MarketSpecialist(Specialist):
    name = "market"
    title = "Market Agent"
    description = "Uses the LLM to reason about segments, positioning, and competitors."

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    async def run(self, input_text: str) -> dict[str, Any]:
        payload = self.payload(input_text)
        result = await self.llm.complete_json(
            system=(
                "You are a B2B market strategy agent. Use the provided context; do not "
                "invent named statistics. Return valid JSON."
            ),
            user=(
                "Return JSON with keys: target_segments, positioning, competitor_archetypes, "
                "differentiators, demand_signals, open_questions.\n\n"
                f"Context:\n{json.dumps(payload, ensure_ascii=False, indent=2)}"
            ),
            temperature=0.2,
        )
        return {
            "agent": self.name,
            "summary": result.get("positioning", "Market positioning completed."),
            "details": result,
            "next_actions": result.get("open_questions", []),
        }


class InventorySpecialist(Specialist):
    name = "inventory"
    title = "Inventory Agent"
    description = "Matches the request to real local catalog data and checks readiness."

    def __init__(self, kb: KnowledgeBase) -> None:
        self.kb = kb

    async def run(self, input_text: str) -> dict[str, Any]:
        payload = self.payload(input_text)
        search_text = _combined_text(payload)
        items = self.kb.match_catalog(search_text)
        rows = [_item_row(item) for item in items]
        bottlenecks = [
            f"{item.sku} has {item.quality_hold_units} units on quality hold."
            for item in items
            if item.quality_hold_units
        ]
        min_sellable = min((item.sellable_units for item in items), default=0)
        return {
            "agent": self.name,
            "summary": f"Matched {len(rows)} catalog items; sellable launch capacity is {min_sellable} units.",
            "details": {
                "matched_items": rows,
                "sellable_launch_capacity": min_sellable,
                "bottlenecks": bottlenecks,
            },
            "next_actions": ["Confirm forecast volume against sellable launch capacity."],
        }


class PricingSpecialist(Specialist):
    name = "pricing"
    title = "Pricing Agent"
    description = "Computes bundle pricing, margin, and launch guardrails."

    async def run(self, input_text: str) -> dict[str, Any]:
        payload = self.payload(input_text)
        inventory = payload.get("previous_findings", {}).get("inventory", {})
        items = inventory.get("details", {}).get("matched_items", [])
        unit_cost = sum(float(item["unit_cost"]) for item in items)
        suggested_price = sum(float(item["suggested_price"]) for item in items)
        margin = ((suggested_price - unit_cost) / suggested_price) if suggested_price else 0.0
        launch_discount = 0.12 if margin > 0.55 else 0.05
        discounted_price = suggested_price * (1 - launch_discount)
        return {
            "agent": self.name,
            "summary": f"Suggested bundle price ${suggested_price:.2f}; launch price ${discounted_price:.2f}.",
            "details": {
                "unit_cost": round(unit_cost, 2),
                "suggested_bundle_price": round(suggested_price, 2),
                "gross_margin_pct": round(margin * 100, 1),
                "launch_discount_pct": round(launch_discount * 100, 1),
                "launch_price": round(discounted_price, 2),
                "guardrail": "Do not discount below 40% gross margin.",
            },
            "next_actions": ["Review discount guardrail with finance owner."],
        }


class LogisticsSpecialist(Specialist):
    name = "logistics"
    title = "Logistics Agent"
    description = "Plans fulfillment nodes and shipping readiness from warehouse data."

    def __init__(self, kb: KnowledgeBase) -> None:
        self.kb = kb

    async def run(self, input_text: str) -> dict[str, Any]:
        payload = self.payload(input_text)
        regions = _regions_from_payload(payload)
        warehouses = self.kb.closest_warehouses(regions)
        total_capacity = sum(int(warehouse["daily_capacity"]) for warehouse in warehouses)
        handling_cost = sum(float(warehouse["handling_cost"]) for warehouse in warehouses) / max(len(warehouses), 1)
        return {
            "agent": self.name,
            "summary": f"Primary fulfillment capacity is {total_capacity} units/day across {len(warehouses)} nodes.",
            "details": {
                "target_regions": regions or ["global"],
                "recommended_nodes": warehouses,
                "average_handling_cost": round(handling_cost, 2),
                "readiness": "ready" if total_capacity >= 1000 else "capacity review required",
            },
            "next_actions": ["Reserve launch-week pick-pack capacity at the primary nodes."],
        }


class ComplianceSpecialist(Specialist):
    name = "compliance"
    title = "Compliance Agent"
    description = "Runs policy checks against local compliance rules."

    def __init__(self, kb: KnowledgeBase) -> None:
        self.kb = kb

    async def run(self, input_text: str) -> dict[str, Any]:
        payload = self.payload(input_text)
        regions = _regions_from_payload(payload)
        findings = self.kb.policy_findings(_combined_text(payload), regions)
        severity_order = {"high": 3, "medium": 2, "low": 1}
        highest = max((severity_order.get(row["severity"], 0) for row in findings), default=0)
        status = "blocked pending compliance review" if highest >= 3 else "conditional approval"
        if not findings:
            status = "no matching policy blockers"
        return {
            "agent": self.name,
            "summary": f"Compliance status: {status}.",
            "details": {
                "status": status,
                "findings": findings,
            },
            "next_actions": [finding["requirement"] for finding in findings],
        }


class RiskSpecialist(Specialist):
    name = "risk"
    title = "Risk Agent"
    description = "Aggregates specialist output into launch risks and mitigations."

    async def run(self, input_text: str) -> dict[str, Any]:
        payload = self.payload(input_text)
        findings = payload.get("previous_findings", {})
        risks: list[dict[str, Any]] = []

        compliance = findings.get("compliance", {}).get("details", {})
        for finding in compliance.get("findings", []):
            score = {"high": 80, "medium": 55, "low": 30}.get(finding.get("severity"), 25)
            risks.append(
                {
                    "name": finding["title"],
                    "score": score,
                    "mitigation": finding["requirement"],
                }
            )

        inventory = findings.get("inventory", {}).get("details", {})
        if inventory.get("bottlenecks"):
            risks.append(
                {
                    "name": "Inventory quality hold",
                    "score": 60,
                    "mitigation": "Clear quality hold or lower launch-week forecast.",
                }
            )

        logistics = findings.get("logistics", {}).get("details", {})
        if logistics.get("readiness") != "ready":
            risks.append(
                {
                    "name": "Fulfillment capacity",
                    "score": 50,
                    "mitigation": "Add overflow node or stage launch by region.",
                }
            )

        risks.sort(key=lambda row: row["score"], reverse=True)
        decision = "go with controls" if not risks or risks[0]["score"] < 75 else "hold until blockers close"
        return {
            "agent": self.name,
            "summary": f"Risk decision: {decision}.",
            "details": {
                "decision": decision,
                "risks": risks,
                "overall_score": max((risk["score"] for risk in risks), default=20),
            },
            "next_actions": [risk["mitigation"] for risk in risks[:3]],
        }


class ContentSpecialist(Specialist):
    name = "content"
    title = "Content Agent"
    description = "Uses the LLM to produce the final launch brief from A2A results."

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    async def run(self, input_text: str) -> dict[str, Any]:
        payload = self.payload(input_text)
        report = await self.llm.complete_text(
            system=(
                "You are a senior go-to-market program manager. Write concise, "
                "decision-ready launch briefs. Ground every recommendation in the "
                "provided specialist outputs."
            ),
            user=(
                "Write a final launch brief in markdown with sections: Decision, "
                "Plan, Commercials, Operations, Compliance, Risks, Next Actions.\n\n"
                f"Context:\n{json.dumps(payload, ensure_ascii=False, indent=2)}"
            ),
            temperature=0.2,
        )
        return {
            "agent": self.name,
            "summary": "Final launch brief completed.",
            "details": {"report_markdown": report},
            "next_actions": ["Send the brief to product, finance, legal, and operations owners."],
        }


def _combined_text(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False).lower()


def _regions_from_payload(payload: dict[str, Any]) -> list[str]:
    findings = payload.get("previous_findings", {})
    intake = findings.get("intake", {}).get("details", {})
    regions = intake.get("regions") or payload.get("regions") or []
    if isinstance(regions, str):
        regions = [regions]
    return [str(region).lower() for region in regions]


def _item_row(item: CatalogItem) -> dict[str, Any]:
    return {
        "sku": item.sku,
        "name": item.name,
        "tags": item.tags,
        "unit_cost": item.unit_cost,
        "suggested_price": item.suggested_price,
        "available_units": item.available_units,
        "quality_hold_units": item.quality_hold_units,
        "sellable_units": item.sellable_units,
        "supplier_lead_days": item.supplier_lead_days,
    }

from __future__ import annotations

import json
import math

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from server.config import DATA_DIR


@dataclass(frozen=True)
class CatalogItem:
    sku: str
    name: str
    tags: list[str]
    unit_cost: float
    suggested_price: float
    available_units: int
    supplier_lead_days: int
    quality_hold_units: int

    @property
    def sellable_units(self) -> int:
        return max(self.available_units - self.quality_hold_units, 0)


class KnowledgeBase:
    def __init__(self, data_dir: Path = DATA_DIR) -> None:
        self.data_dir = data_dir
        self.catalog = [CatalogItem(**row) for row in self._load_json("product_catalog.json")]
        warehouse_data = self._load_json("warehouses.json")
        self.region_centers: dict[str, dict[str, float]] = warehouse_data["region_centers"]
        self.warehouses: list[dict[str, Any]] = warehouse_data["warehouses"]
        self.policies: list[dict[str, Any]] = self._load_json("policies.json")

    def _load_json(self, filename: str) -> Any:
        return json.loads((self.data_dir / filename).read_text(encoding="utf-8"))

    def match_catalog(self, text: str, limit: int = 4) -> list[CatalogItem]:
        query = text.lower()
        scored: list[tuple[int, CatalogItem]] = []
        for item in self.catalog:
            score = 0
            haystack = " ".join([item.name, *item.tags]).lower()
            for token in _tokens(query):
                if token in haystack:
                    score += 2 if token in item.tags else 1
            if score:
                scored.append((score, item))
        if not scored:
            scored = [(1, item) for item in self.catalog[:limit]]
        scored.sort(key=lambda row: (row[0], row[1].sellable_units), reverse=True)
        return [item for _, item in scored[:limit]]

    def policy_findings(self, text: str, regions: list[str]) -> list[dict[str, Any]]:
        query = text.lower()
        normalized_regions = {region.lower() for region in regions} or {"global"}
        findings: list[dict[str, Any]] = []
        for policy in self.policies:
            policy_regions = {region.lower() for region in policy["regions"]}
            region_match = "global" in policy_regions or bool(policy_regions & normalized_regions)
            keyword_hits = [word for word in policy["keywords"] if word.lower() in query]
            if region_match and keyword_hits:
                findings.append(
                    {
                        "policy_id": policy["id"],
                        "title": policy["title"],
                        "severity": policy["severity"],
                        "matched_keywords": keyword_hits,
                        "requirement": policy["requirement"],
                    }
                )
        return findings

    def closest_warehouses(self, regions: list[str], limit: int = 3) -> list[dict[str, Any]]:
        target_region = _first_known_region(regions, self.region_centers)
        center = self.region_centers[target_region]
        scored = []
        for warehouse in self.warehouses:
            distance = haversine_km(center["lat"], center["lon"], warehouse["lat"], warehouse["lon"])
            region_bonus = 0 if warehouse["region"] == target_region else 1000
            scored.append((distance + region_bonus, distance, warehouse))
        scored.sort(key=lambda row: row[0])
        return [
            {
                **warehouse,
                "distance_to_region_center_km": round(distance, 1),
            }
            for _, distance, warehouse in scored[:limit]
        ]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _tokens(text: str) -> set[str]:
    return {token.strip(".,:;!?()[]{}").lower() for token in text.split() if len(token.strip()) >= 3}


def _first_known_region(regions: list[str], centers: dict[str, Any]) -> str:
    for region in regions:
        normalized = region.lower()
        if normalized in centers:
            return normalized
    return "global"

"""Run settings: build plan, cost assumptions and risk thresholds."""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import date
from pathlib import Path


@dataclass
class Settings:
    build_name: str = "Prototype build P1"
    build_qty: int = 20                      # converters to build
    need_date: date = date(2027, 2, 15)      # date parts must be on the line
    target_unit_cost_inr: float = 18000.0    # target material cost per converter
    long_lead_weeks: int = 12                # lead time at or above this is "long lead"
    low_stock_multiple: float = 3.0          # market stock below this x requirement is "low stock"
    receiving_buffer_days: int = 7           # inspection + kitting time before need date
    # Overage added to the requirement, by category, to cover pick-and-place loss
    attrition_pct: dict = field(default_factory=lambda: {"Resistor": 0.10, "Capacitor": 0.10})
    # Landed-cost assumptions per supplier (fractions of unit price)
    freight_pct: dict = field(default_factory=lambda: {"DigiKey": 0.04, "Mouser": 0.04, "LCSC": 0.06, "Element14": 0.02})
    duty_pct: dict = field(default_factory=lambda: {"DigiKey": 0.10, "Mouser": 0.10, "LCSC": 0.10, "Element14": 0.0})
    default_freight_pct: float = 0.02
    default_duty_pct: float = 0.0
    today: date | None = None                # override "today" for reproducible runs

    def freight(self, supplier: str) -> float:
        return float(self.freight_pct.get(supplier, self.default_freight_pct))

    def duty(self, supplier: str) -> float:
        return float(self.duty_pct.get(supplier, self.default_duty_pct))

    def attrition(self, category: str) -> float:
        return float(self.attrition_pct.get(category, 0.0))

    def as_of(self) -> date:
        return self.today or date.today()

    def validate(self) -> None:
        if self.build_qty <= 0:
            raise ValueError("build_qty must be a positive integer")
        if self.target_unit_cost_inr <= 0:
            raise ValueError("target_unit_cost_inr must be positive")
        if self.long_lead_weeks <= 0:
            raise ValueError("long_lead_weeks must be positive")
        for name, table in (("freight_pct", self.freight_pct), ("duty_pct", self.duty_pct), ("attrition_pct", self.attrition_pct)):
            for key, value in table.items():
                if not 0 <= float(value) < 1:
                    raise ValueError(f"{name}[{key}] must be between 0 and 1, got {value}")

    def to_dict(self) -> dict:
        d = asdict(self)
        d["need_date"] = self.need_date.isoformat()
        d["today"] = self.today.isoformat() if self.today else None
        return d


def load_settings(path: str | Path) -> Settings:
    """Read settings from JSON; missing keys keep their defaults."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    for key in ("need_date", "today"):
        if raw.get(key):
            raw[key] = date.fromisoformat(raw[key])
    known = Settings.__dataclass_fields__.keys()
    unknown = set(raw) - set(known)
    if unknown:
        raise ValueError(f"Unknown settings keys: {sorted(unknown)}")
    s = Settings(**raw)
    s.validate()
    return s

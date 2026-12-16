"""The module Pricing: room types and recommended prices (docs/09, "Modules")."""

from hotel_pricing.demand import Level


def recommended_price(base_price: int, max_price: int, level: Level) -> int:
    raise NotImplementedError("phase 3: the recommended price")

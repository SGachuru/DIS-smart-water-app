from decimal import Decimal, ROUND_HALF_UP

from app.models import Tariff


def calculate_charge(usage_m3: float, tariff: Tariff) -> Decimal:
    return (
        Decimal(str(usage_m3)) * Decimal(str(tariff.rate_per_m3)) + Decimal(str(tariff.fixed_charge))
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

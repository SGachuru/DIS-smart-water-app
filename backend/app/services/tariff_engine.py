from decimal import Decimal, ROUND_HALF_UP

from app.models import Tariff


def calculate_charge(usage_m3: float, tariff: Tariff) -> Decimal:
    usage = Decimal(str(usage_m3))
    charge = Decimal(str(tariff.fixed_charge))

    if tariff.blocks:
        previous_limit = Decimal("0")
        for block in tariff.blocks:
            limit = Decimal(str(block.up_to_m3)) if block.up_to_m3 is not None else usage
            volume_in_block = min(max(usage - previous_limit, Decimal("0")), limit - previous_limit)
            charge += volume_in_block * Decimal(str(block.rate_per_m3))
            if block.up_to_m3 is None or usage <= limit:
                break
            previous_limit = limit
    else:
        charge += usage * Decimal(str(tariff.rate_per_m3))

    return charge.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

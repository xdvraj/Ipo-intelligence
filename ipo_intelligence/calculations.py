"""Deterministic scenario arithmetic; inputs are assumptions, not forecasts."""

from decimal import Decimal, ROUND_FLOOR, localcontext

from .domain import ValidationError, decimal_input, iso, positive_integer, timestamp


def _positive(value, name):
    number = decimal_input(value, name)
    if number <= 0:
        raise ValidationError(f"{name} must be positive")
    return number


def _fraction(value, name, *, allow_one=False):
    number = _positive(value, name)
    if number > 1 or (number == 1 and not allow_one):
        raise ValidationError(f"{name} must be between zero and one")
    return number


def _cost(value):
    number = decimal_input(value, "estimated_round_trip_cost")
    if number < 0:
        raise ValidationError("estimated_round_trip_cost cannot be negative")
    return number


def _amount(number: Decimal) -> str:
    # Preserve exact calculation precision; presentation rounding is not a fill.
    return format(number, "f")


def size_position(
    *, capital: str, entry_price: str, stop_price: str, lot_size: int,
    allocation_fraction: str, risk_fraction: str,
    estimated_round_trip_cost: str,
) -> dict:
    capital = _positive(capital, "capital")
    entry = _positive(entry_price, "entry_price")
    stop = _positive(stop_price, "stop_price")
    lot = positive_integer(lot_size, "lot_size")
    allocation = _fraction(allocation_fraction, "allocation_fraction", allow_one=True)
    risk = _fraction(risk_fraction, "risk_fraction", allow_one=True)
    cost = _cost(estimated_round_trip_cost)
    if stop >= entry:
        raise ValidationError("stop_price must be below entry_price")
    with localcontext() as context:
        context.prec = 60
        cash_budget, loss_budget = capital * allocation, capital * risk
        cash_lots = max(
            0, int(((cash_budget - cost) / (entry * lot)).to_integral_value(rounding=ROUND_FLOOR))
        )
        risk_lots = max(
            0, int(((loss_budget - cost) / ((entry - stop) * lot)).to_integral_value(
                rounding=ROUND_FLOOR
            ))
        )
        lots = min(cash_lots, risk_lots)
        quantity = lots * lot
        gross = entry * quantity
        reserved = cost if quantity else Decimal(0)
        return {
            "classification": "ASSUMPTION_SCENARIO",
            "status": "SCENARIO_SIZED" if lots else "NO_AFFORDABLE_LOT",
            "lots": lots, "quantity": quantity,
            "capital": _amount(capital), "entry_price": _amount(entry),
            "stop_price": _amount(stop), "lot_size": lot,
            "allocation_fraction": _amount(allocation), "risk_fraction": _amount(risk),
            "gross_entry_value": _amount(gross),
            "cost_reserve": _amount(reserved),
            "cash_required_with_cost_reserve": _amount(gross + reserved),
            "cash_remaining_after_reserve": _amount(capital - gross - reserved),
            "hypothetical_loss_at_stop_with_cost": _amount((entry - stop) * quantity + reserved),
            "cash_budget": _amount(cash_budget), "loss_budget": _amount(loss_budget),
            "notice": (
                "Sizing scenario only, not an investment allocation recommendation. "
                "Stop execution is not guaranteed; gaps/illiquidity can exceed the loss budget. "
                "IPO allotments are uncertain; lot/application rules require separate review."
            ),
        }


def compare_exits(
    *, entry_price: str, entry_at: str, quantity: int, observations: list,
    target_fraction: str, stop_fraction: str, trailing_fraction: str,
    estimated_round_trip_cost: str,
) -> dict:
    entry = _positive(entry_price, "entry_price")
    entry_time = timestamp(entry_at, "entry_at")
    quantity = positive_integer(quantity, "quantity")
    target = _positive(target_fraction, "target_fraction")
    if target > 10:
        raise ValidationError("target_fraction must not exceed 10")
    stop = _fraction(stop_fraction, "stop_fraction")
    trailing = _fraction(trailing_fraction, "trailing_fraction")
    cost = _cost(estimated_round_trip_cost)
    if not isinstance(observations, list) or not 1 <= len(observations) <= 100000:
        raise ValidationError("Supply 1 to 100000 strictly time-ordered observations")
    path = []
    previous = entry_time
    for observation in observations:
        if not isinstance(observation, dict) or set(observation) != {"at", "price"}:
            raise ValidationError("Each observation must have only at and price")
        at = timestamp(observation["at"], "observation.at")
        if at <= previous:
            raise ValidationError("Observations must be strictly ordered and after entry")
        price = _positive(observation["price"], "observation.price")
        path.append((at, price))
        previous = at
    with localcontext() as context:
        context.prec = 60
        target_price = entry * (1 + target)
        stop_price = entry * (1 - stop)
        target_exit = (*path[-1], "END_OF_WINDOW")
        trailing_exit = (*path[-1], "END_OF_WINDOW")
        for at, price in path:
            if price <= stop_price:
                target_exit = (at, price, "STOP_OBSERVED")
                break
            if price >= target_price:
                target_exit = (at, price, "TARGET_OBSERVED")
                break
        peak = entry
        for at, price in path:
            peak = max(peak, price)
            if price <= peak * (1 - trailing):
                trailing_exit = (at, price, "TRAILING_STOP_OBSERVED")
                break
        choices = {
            "FIRST_OBSERVATION": (*path[0], "FIRST_OBSERVATION"),
            "END_OF_WINDOW": (*path[-1], "END_OF_WINDOW"),
            "TARGET_AND_STOP": target_exit,
            "TRAILING_STOP": trailing_exit,
        }
        results = {}
        for name, (at, price, reason) in choices.items():
            gross = (price - entry) * quantity
            net = gross - cost
            results[name] = {
                "exit_at": iso(at), "observed_exit_price": _amount(price),
                "reason": reason, "gross_pnl": _amount(gross),
                "assumed_round_trip_cost": _amount(cost), "net_pnl": _amount(net),
                "net_return_fraction_on_entry_notional": _amount(net / (entry * quantity)),
            }
        return {
            "classification": "ASSUMPTION_SCENARIO",
            "entry_price": _amount(entry), "entry_at": iso(entry_time), "quantity": quantity,
            "target_fraction": _amount(target), "stop_fraction": _amount(stop),
            "trailing_fraction": _amount(trailing),
            "target_price": _amount(target_price), "stop_price": _amount(stop_price),
            "observation_count": len(path), "strategies": results,
            "notice": (
                "Supplied-price scenarios, not verified historical results or executable fills. "
                "Exit at the observed price, never the ideal trigger. No intrabar, liquidity, "
                "slippage or tax inference. Targets are caller assumptions, not predictions. "
                "No best-strategy recommendation is made using hindsight."
            ),
        }

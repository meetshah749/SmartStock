"""Complete-case current-weight historical scenarios; never actual portfolio performance."""

import math
import statistics


def returns(prices):
    if len(prices) < 2 or any(not math.isfinite(value) or value <= 0 for value in prices):
        raise ValueError("Positive finite aligned prices are required")
    return [current / previous - 1 for previous, current in zip(prices, prices[1:])]


def scenario(series, weights, benchmark=None, *, annual_sessions=252, minimum_returns=30):
    if not series or set(series) != set(weights):
        raise ValueError("Weights and instrument histories must match")
    if (
        any(not math.isfinite(weight) or weight < 0 for weight in weights.values())
        or sum(weights.values()) > 1 + 1e-8
    ):
        raise ValueError("Long-only weights must sum to at most one; remainder is cash")
    if annual_sessions < 1 or minimum_returns < 2:
        raise ValueError("Positive annualization and at least two returns required")
    if any(
        not math.isfinite(value) or value <= 0
        for values in series.values()
        for value in values.values()
    ):
        raise ValueError("Positive finite prices required")
    calendar = sorted(set.union(*(set(values) for values in series.values())))
    pairs = [
        (left, right)
        for left, right in zip(calendar, calendar[1:])
        if all(left in values and right in values for values in series.values())
    ]
    if len(pairs) < minimum_returns:
        raise ValueError(f"At least {minimum_returns} complete-case daily returns are required")
    asset_returns = {
        key: [values[right] / values[left] - 1 for left, right in pairs]
        for key, values in series.items()
    }
    portfolio = [
        sum(weights[key] * asset_returns[key][index] for key in weights)
        for index in range(len(pairs))
    ]
    mean = statistics.mean(portfolio)
    deviation = statistics.stdev(portfolio)
    if deviation < 1e-12:
        deviation = 0.0
    downside = math.sqrt(sum(min(value, 0) ** 2 for value in portfolio) / len(portfolio))
    wealth, peak, drawdown = 1.0, 1.0, 0.0
    for value in portfolio:
        wealth *= 1 + value
        peak = max(peak, wealth)
        drawdown = min(drawdown, wealth / peak - 1)
    losses = sorted((-value for value in portfolio), reverse=True)
    tail_size = max(1, math.ceil(len(losses) * 0.05))
    value_at_risk = max(0.0, losses[tail_size - 1])
    conditional_var = max(0.0, statistics.mean(losses[:tail_size]))
    correlation = {}
    for first, values in asset_returns.items():
        correlation[first] = {}
        for second, other in asset_returns.items():
            denominator = statistics.stdev(values) * statistics.stdev(other)
            correlation[first][second] = (
                statistics.covariance(values, other) / denominator if denominator > 1e-24 else None
            )
    beta, benchmark_correlation, aligned_benchmark = None, None, 0
    if benchmark:
        # Compute portfolio and benchmark returns on the SAME consecutive shared dates.
        shared_pairs = [
            (left, right) for left, right in pairs if left in benchmark and right in benchmark
        ]
        if len(shared_pairs) >= minimum_returns:
            compare_portfolio = [
                sum(weights[key] * (series[key][right] / series[key][left] - 1) for key in series)
                for left, right in shared_pairs
            ]
            if any(
                not math.isfinite(benchmark[day]) or benchmark[day] <= 0
                for pair in shared_pairs
                for day in pair
            ):
                raise ValueError("Invalid benchmark price")
            benchmark_returns = [
                benchmark[right] / benchmark[left] - 1 for left, right in shared_pairs
            ]
            variance = statistics.variance(benchmark_returns)
            covariance = statistics.covariance(compare_portfolio, benchmark_returns)
            beta = covariance / variance if variance > 1e-24 else None
            denominator = statistics.stdev(compare_portfolio) * statistics.stdev(benchmark_returns)
            benchmark_correlation = (
                max(-1.0, min(1.0, covariance / denominator)) if denominator > 1e-24 else None
            )
            aligned_benchmark = len(shared_pairs)
    return {
        "daily_observations": len(portfolio),
        "start": pairs[0][0],
        "end": pairs[-1][1],
        "scenario_total_return_percent": (wealth - 1) * 100,
        "annualized_volatility_percent": deviation * math.sqrt(annual_sessions) * 100,
        "max_drawdown_percent": drawdown * 100,
        "sharpe": mean / deviation * math.sqrt(annual_sessions) if deviation > 0 else None,
        "sortino": mean / downside * math.sqrt(annual_sessions) if downside > 0 else None,
        "historical_var_95_percent": value_at_risk * 100,
        "historical_cvar_95_percent": conditional_var * 100,
        "beta": beta,
        "benchmark_correlation": benchmark_correlation,
        "benchmark_observations": aligned_benchmark,
        "correlation": correlation,
        "cash_weight": max(0.0, 1 - sum(weights.values())),
        "methodology": f"Current weights held constant with daily rebalancing; cash earns 0%; no costs/cash flows. Complete-case consecutive session intervals only; missing sessions are never bridged. Cumulative scenario return compounds observed intervals only. Sample standard deviation/covariance, {annual_sessions} sessions/year, 0% risk-free rate. Historical one-session 95% VaR/CVaR: worst ceil(5%*N) losses, floored at zero. Not actual account performance or a forecast.",
    }

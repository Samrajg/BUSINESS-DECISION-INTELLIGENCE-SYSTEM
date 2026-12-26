from typing import Any
import numpy as np


def run_monte_carlo_simulation(
    strategies: list[dict[str, Any]],
    baseline_revenue: float,
    budget_cap: float | None = None,
    n_iterations: int = 1000,
) -> list[dict[str, Any]]:
    """Run Monte Carlo simulation (1,000 iterations) for each candidate strategy."""
    rng = np.random.default_rng(42)
    results = []

    for idx, strat in enumerate(strategies):
        name = strat.get("name", f"Strategy {idx + 1}")
        expected_lift_pct = float(strat.get("expected_lift_pct", 5.0))
        lift_std_pct = float(strat.get("lift_std_pct", 2.0))
        estimated_cost = float(strat.get("estimated_cost", 15000.0))
        risk_level = strat.get("risk_level", "Medium")

        simulated_lifts = rng.normal(loc=expected_lift_pct, scale=max(lift_std_pct, 0.5), size=n_iterations)
        simulated_revenues = baseline_revenue * (simulated_lifts / 100.0) - estimated_cost

        mean_lift_pct = float(np.mean(simulated_lifts))
        mean_net_impact = float(np.mean(simulated_revenues))
        p10_impact = float(np.percentile(simulated_revenues, 10))
        p90_impact = float(np.percentile(simulated_revenues, 90))
        prob_positive = float(np.mean(simulated_revenues > 0) * 100.0)

        within_budget = True
        if budget_cap is not None and budget_cap > 0:
            within_budget = estimated_cost <= budget_cap

        results.append(
            {
                "strategy_name": name,
                "description": strat.get("description", ""),
                "iterations": n_iterations,
                "projected_revenue_lift_pct": round(mean_lift_pct, 2),
                "projected_net_impact": round(mean_net_impact, 2),
                "p10_net_impact": round(p10_impact, 2),
                "p90_net_impact": round(p90_impact, 2),
                "prob_positive_roi_pct": round(prob_positive, 1),
                "estimated_cost": round(estimated_cost, 2),
                "within_budget": within_budget,
                "risk_level": risk_level,
                "critic_status": "Pending Verification",
            }
        )

    return results

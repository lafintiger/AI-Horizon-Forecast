"""
Cost tracking API blueprint - API cost monitoring and analysis.

This module provides API endpoints for:
- Resetting session costs
- Adding manual cost entries
- Getting cost analysis data
"""

from datetime import datetime
from flask import Blueprint, jsonify, request

from app.services.status_tracker import get_status_tracker
from aih.utils.cost_tracker import cost_tracker

# Create blueprint
cost_api_bp = Blueprint('cost_api', __name__, url_prefix='/api')

# Status instance
_status_instance = None


def get_status():
    """Get status tracker instance."""
    global _status_instance
    if _status_instance is None:
        _status_instance = get_status_tracker()
    return _status_instance


@cost_api_bp.route('/reset_session_cost', methods=['POST'])
def reset_session_cost():
    """Reset session cost tracking."""
    try:
        status = get_status()
        status.reset_session_cost()
        return jsonify({"message": "Session cost tracking reset successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@cost_api_bp.route('/add_cost', methods=['POST'])
def add_cost():
    """Manually add API cost (for testing/adjustment)."""
    try:
        data = request.get_json()
        api_name = data.get('api_name', 'manual')
        cost = float(data.get('cost', 0))
        call_count = int(data.get('call_count', 1))
        
        status = get_status()
        status.add_api_cost(api_name, cost, call_count)
        return jsonify({"message": f"Added ${cost:.4f} cost for {api_name}"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@cost_api_bp.route('/cost_analysis')
def api_cost_analysis():
    """Get comprehensive cost analysis data."""
    try:
        budget = float(request.args.get('budget', 100.0))
        
        # Get current costs
        today = datetime.now()
        today_cost = cost_tracker.get_daily_cost()
        monthly_cost = cost_tracker.get_monthly_cost(today.year, today.month)
        total_cost = cost_tracker.costs.get("total_cost", 0.0)
        
        # Get session cost from status tracker
        status = get_status()
        session_cost = status.api_costs.get("session_cost", 0.0)
        
        # Budget analysis
        budget_analysis = cost_tracker.get_budget_analysis(budget)
        
        # Collection cost estimates
        perplexity_estimate = cost_tracker.estimate_collection_cost().get("perplexity", {})
        cost_per_full_run = perplexity_estimate.get("cost", 0.24)
        collections_per_month = int(budget / cost_per_full_run) if cost_per_full_run > 0 else 0
        
        # Calculate frequency
        if collections_per_month > 365:
            frequency = "Multiple Daily"
        elif collections_per_month > 30:
            frequency = "Daily"
        elif collections_per_month > 4:
            frequency = f"Every {30/collections_per_month:.1f} days"
        elif collections_per_month > 0:
            frequency = f"Every {30/collections_per_month:.0f} days"
        else:
            frequency = "Not feasible"
        
        # Budget scenarios
        budget_scenarios = []
        scenario_budgets = [25, 50, 100, 200, 500]
        for scenario_budget in scenario_budgets:
            scenario_collections = int(scenario_budget / cost_per_full_run) if cost_per_full_run > 0 else 0
            if scenario_collections > 365:
                scenario_freq = "Multiple Daily"
            elif scenario_collections > 30:
                scenario_freq = "Daily" 
            elif scenario_collections > 4:
                scenario_freq = f"Every {30/scenario_collections:.1f} days"
            elif scenario_collections > 0:
                scenario_freq = f"Every {30/scenario_collections:.0f} days"
            else:
                scenario_freq = "Not feasible"
                
            budget_scenarios.append({
                "budget": scenario_budget,
                "collections": scenario_collections,
                "frequency": scenario_freq
            })
        
        # Recommendations
        recommendations = [
            "Use targeted collections for specific research needs",
            "Monitor cost per article to optimize query efficiency", 
            "Reset session costs between major collection runs",
            "Consider running larger collections less frequently",
            "Review duplicate detection to avoid redundant API calls"
        ]
        
        # Add budget-specific recommendations
        if budget_analysis["budget_utilization"] > 80:
            recommendations.insert(0, "⚠️ High budget usage - consider reducing collection frequency")
        elif budget_analysis["budget_utilization"] < 20:
            recommendations.insert(0, "✅ Low budget usage - opportunity to increase collection frequency")
        
        response_data = {
            "current_costs": {
                "today_cost": today_cost,
                "monthly_cost": monthly_cost,
                "total_cost": total_cost,
                "session_cost": session_cost
            },
            "budget_analysis": budget_analysis,
            "collection_estimates": {
                "cost_per_article": cost_per_full_run / 80 if cost_per_full_run > 0 else 0.003,
                "full_run_cost": cost_per_full_run,
                "collections_per_month": collections_per_month,
                "frequency": frequency
            },
            "api_usage": cost_tracker.costs.get("api_usage", {}),
            "budget_scenarios": budget_scenarios,
            "recommendations": recommendations
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

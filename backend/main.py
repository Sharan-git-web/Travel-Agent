import os
import sys
import subprocess

# Auto-re-execute using the local virtual environment if dependencies are missing globally
try:
    import groq
    import dotenv
except ImportError:
    current_dir = os.path.dirname(os.path.abspath(__file__))
    venv_python = os.path.join(current_dir, "venv", "bin", "python")
    if os.path.exists(venv_python) and sys.executable != venv_python:
        result = subprocess.run([venv_python] + sys.argv)
        sys.exit(result.returncode)

import json
from pprint import pprint

from agents.supervisor_agent import parse_intent
from agents.planner_agent import generate_plan
from agents.weather_agent import get_weather
from agents.budget_agent import calculate_budget
from agents.critic_agent import review_plan
from agents.local_guide_agent import get_local_recommendations

# Read input query from CLI arguments or use default
query = sys.argv[1] if len(sys.argv) > 1 else "trip to Kerala under 20000 for 5 travelers for 3 days"

intent = parse_intent(query)

# Ensure fallback values if parsing fails
destination = intent["destination"] or "Kerala"
budget = intent["budget"] or 20000
days = intent["days"] or 3
travelers = intent.get("travelers") or 2

plan = generate_plan(
    destination=destination,
    budget=budget,
    days=days,
    travelers=travelers
)

if plan.get("budget_feasibility") == "impossible":
    print(json.dumps(plan, indent=2))
    sys.exit(0)

# Ensure travelers is part of the plan dictionary
plan["travelers"] = travelers

weather_data = {}
for city in plan.get("cities", []):
    try:
        weather_data[city] = get_weather(city)
    except Exception:
        weather_data[city] = {"error": "Weather service unavailable"}

budget_report = calculate_budget(
    destination=destination,
    budget=budget,
    travelers=travelers,
    days=days,
    plan=plan
)

# Merge programmatic daily cost allocations into the planner's daily itineraries
for i, day_plan in enumerate(plan.get("days", [])):
    if i < len(budget_report["daily_cost_breakdown"]):
        db = budget_report["daily_cost_breakdown"][i]
        day_plan["cost_breakdown"] = {
            "hotel": db["hotel"],
            "food": db["food"],
            "transport": db["transport"],
            "activities": db["activities"],
            "miscellaneous": db["miscellaneous"],
            "total": db["total"]
        }
        day_plan["insight"] = db["insight"]

# Update the plan with the programmatically calculated budget report
plan["trip_cost_summary"] = budget_report

# Run critic and local guide silently/optionally to maintain background agent execution
try:
    critic_report = review_plan(
        plan,
        weather_data,
        budget_report
    )
except Exception:
    pass

try:
    local_guide = get_local_recommendations(plan)
    plan["local_recommendations"] = local_guide
except Exception:
    pass

# Output only the valid JSON of the plan
print(json.dumps(plan, indent=2))
import os
import json
import re
import math
from groq import Groq
from dotenv import load_dotenv
from pathlib import Path

# Load .env
env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(env_path, override=True)

# Create Groq client
client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

def programmatic_optimize(plan, destination, budget, travelers, days):
    """
    Fallback programmatic optimization in Python.
    Ensures budget compliance when LLM limits or rate limits are reached.
    """
    from agents.budget_agent import calculate_budget

    # Step 1: Downgrade all daily transport to Bus
    for day in plan.get("days", []):
        day["transport"] = "Bus"
        
    budget_report = calculate_budget(destination, budget, travelers, days, plan=plan)
    if budget_report["total_estimated_cost"] <= budget:
        return plan

    # Step 2: Downgrade all daily accommodation to Hostel / Homestay
    for day in plan.get("days", []):
        places = day.get("places", [])
        if not any(k in "".join(places).lower() for k in ["hostel", "homestay", "dorm", "guesthouse"]):
            day["places"] = ["Budget Backpacker Hostel / Homestay"] + places
            
    budget_report = calculate_budget(destination, budget, travelers, days, plan=plan)
    if budget_report["total_estimated_cost"] <= budget:
        return plan

    # Step 3: Limit activities (keep only the first 2 places to reduce activity costs)
    for day in plan.get("days", []):
        places = day.get("places", [])
        if len(places) > 2:
            day["places"] = places[:2]
            
    return plan

def generate_plan(destination, budget, days, travelers=2):
    # 1. Check feasibility: absolute minimum cost for budget tier
    # Hostel rate: ₹500 * travelers per night.
    # Food: ₹150 * 3 * travelers = ₹450 per day.
    # Transport (bus): ₹50 * travelers (average ₹100/day).
    # Activities (basic): ₹20 * travelers (average ₹100/day).
    min_hotel = 500 * travelers * days
    min_food = 450 * travelers * days
    min_transport = 100 * travelers * days
    min_activities = 20 * travelers * days
    min_total = int((min_hotel + min_food + min_transport + min_activities) * 1.08)
    
    if budget < min_total:
        return {
            "budget_feasibility": "impossible",
            "reason": "Budget too low for destination, duration, and traveler count."
        }

    # 2. Calculate daily budget per person to classify the trip
    daily_budget_per_person = budget / travelers / days
    
    if daily_budget_per_person <= 1500:
        trip_type = "budget"
        strategy_reason = f"Budget is ₹{budget} for {travelers} travelers over {days} days (₹{int(daily_budget_per_person)}/person/day). Budget hostels, homestays, and shared public transportation were selected to stay within budget."
        guidelines = """
- Trip classification: BUDGET.
- Accommodation: Suggest hostels, homestays, or low-cost budget hotels.
- Transportation: Suggest Bus, Train, Shared Auto-rickshaw, Shared Ferry, or Walking.
- Activities: Suggest free attractions, public beaches, local markets, or self-guided walking tours.
- Restrictions: Never suggest luxury resorts, premium houseboats, private cabs, or expensive private tours.
"""
    elif daily_budget_per_person <= 4000:
        trip_type = "mid_range"
        strategy_reason = f"Budget is ₹{budget} for {travelers} travelers over {days} days (₹{int(daily_budget_per_person)}/person/day). Standard 3-star hotels, taxis, and entry-ticket attractions were selected."
        guidelines = """
- Trip classification: MID-RANGE.
- Accommodation: Suggest standard 3-star hotels, guest houses, or good quality homestays.
- Transportation: Suggest Taxi, Rental Scooter, Private Cab, or Auto-rickshaw.
- Activities: Suggest entry-ticket attractions, standard guided tours, or group boat rides.
"""
    else:
        trip_type = "premium"
        strategy_reason = f"Budget is ₹{budget} for {travelers} travelers over {days} days (₹{int(daily_budget_per_person)}/person/day). Luxury resorts/hotels, private transfers, and exclusive private experiences were selected."
        guidelines = """
- Trip classification: PREMIUM / LUXURY.
- Accommodation: Suggest high-end resorts, boutique villas, 4-star or 5-star hotels.
- Transportation: Suggest private transfers, luxury vehicles, or premium cabs.
- Activities: Suggest private houseboats, luxury cruises, safaris, or exclusive private experiences.
"""

    prompt = f"""
You are an expert AI Travel Planner.

Generate a detailed, realistic travel itinerary in valid JSON format only.

Requirements:
- Destination: {destination}
- Number of days: {days}
- Total budget: ₹{budget}
- Number of travelers: {travelers}

Based on the total budget and travelers, this trip is classified as a "{trip_type}" trip.
Follow these budget-specific guidelines:
{guidelines}

Planning Constraint:
Ensure the estimated trip cost fits within the user budget of ₹{budget}. Choose transport, hotel and activities whose realistic daily rates sum up to less than or equal to the budget. If the sum exceeds the budget, you must downgrade accommodation, choose cheaper transport, or replace expensive activities with cheaper ones until it fits.

For each day, you MUST include:
- day number (integer)
- places: list of specific, real places to visit
- food: list of realistic food/restaurant recommendations
- transport: main mode of transportation used
- cost_breakdown:
  - hotel: estimated hotel cost for this day
  - food: estimated food cost for this day
  - transport: estimated transport cost for this day
  - activities: estimated activity/attraction costs for this day
  - total: sum of hotel, food, transport, and activities for this day

Also include a "trip_cost_summary" at the root with:
- hotel_cost: sum of hotel costs across all days
- food_cost: sum of food costs across all days
- transport_cost: sum of transport costs across all days
- activity_cost: sum of activity costs across all days
- total_estimated_cost: sum of all estimated costs
- remaining_budget: total budget minus total estimated cost
- budget_status: "within_budget" or "over_budget"

Include a "budget_strategy" object at the root with:
- trip_type: "{trip_type}"
- reason: "{strategy_reason}"

Output format:
{{
  "destination": "{destination}",
  "budget": {budget},
  "travelers": {travelers},
  "cities": [],
  "budget_strategy": {{
    "trip_type": "{trip_type}",
    "reason": "{strategy_reason}"
  }},
  "days": [
    {{
      "day": 1,
      "places": [],
      "food": [],
      "transport": "",
      "cost_breakdown": {{
        "hotel": 0,
        "food": 0,
        "transport": 0,
        "activities": 0,
        "total": 0
      }}
    }}
  ],
  "trip_cost_summary": {{
    "hotel_cost": 0,
    "food_cost": 0,
    "transport_cost": 0,
    "activity_cost": 0,
    "total_estimated_cost": 0,
    "remaining_budget": 0,
    "budget_status": "within_budget"
  }}
}}

Return valid JSON ONLY. Do not wrap the JSON in markdown code blocks. Do not write markdown. Do not include any explanations.
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            response_format={"type": "json_object"}
        )
        content = response.choices[0].message.content
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if not match:
            raise Exception("No JSON found in model response")
        plan = json.loads(match.group().strip())
    except Exception as e:
        # Programmatic static itinerary fallback if Groq API is completely blocked/rate-limited
        print(f"Groq generation failed: {e}. Generating budget-appropriate fallback plan programmatically.")
        plan_days = []
        for d in range(1, days + 1):
            if trip_type == "budget":
                places = [f"Explore {destination} City Center", "Public Beach / Park", "Local Heritage Market"]
                food = ["Local Tiffin House", "Street Food Stalls"]
                transport = "Bus"
            elif trip_type == "mid_range":
                places = [f"Sightseeing Tour of {destination}", "Botanical Gardens", "Cultural Arts Village"]
                food = ["Traditional Diner", "Scenic Café"]
                transport = "Taxi"
            else:
                places = [f"Exclusive Private Tour of {destination}", "Premium Wellness Spa & Resort", "Sunset Yacht Cruise"]
                food = ["Fine Dining Restaurant", "Gourmet Bistro"]
                transport = "Private Transfers"
            
            plan_days.append({
                "day": d,
                "places": places,
                "food": food,
                "transport": transport,
                "cost_breakdown": {
                    "hotel": 0,
                    "food": 0,
                    "transport": 0,
                    "activities": 0,
                    "total": 0
                }
            })
            
        plan = {
            "destination": destination,
            "budget": budget,
            "travelers": travelers,
            "cities": [destination],
            "budget_strategy": {
                "trip_type": trip_type,
                "reason": strategy_reason
            },
            "days": plan_days,
            "trip_cost_summary": {
                "hotel_cost": 0,
                "food_cost": 0,
                "transport_cost": 0,
                "activities_cost": 0,
                "miscellaneous_cost": 0,
                "total_estimated_cost": 0,
                "remaining_budget": 0,
                "budget_status": "within_budget"
            }
        }

    # Import calculate_budget dynamically to avoid circular imports
    from agents.budget_agent import calculate_budget

    # 3. Iterative budget optimization
    budget_report = calculate_budget(destination, budget, travelers, days, plan=plan)
    total_cost = budget_report["total_estimated_cost"]
    initial_cost = total_cost
    iterations = 0

    while total_cost > budget and iterations < 3:
        iterations += 1
        if iterations == 1:
            level_instruction = "Level 1: Replace premium/costly restaurants with budget/local restaurants, and replace paid attractions with free attractions or public spots."
        elif iterations == 2:
            level_instruction = "Level 2: Replace taxis/private cabs with public transport (buses/trains/shared auto-rickshaws), and replace expensive activities with cheaper alternatives."
        else:
            level_instruction = "Level 3: Downgrade accommodation: Resort -> Hotel -> Homestay -> Hostel."

        prompt_opt = f"""
You are an expert AI Travel Planner.
The travel plan you generated is over budget.
Current total cost: ₹{total_cost}
User budget: ₹{budget}

You must optimize the following plan to reduce costs, applying:
{level_instruction}

CURRENT PLAN:
{json.dumps(plan, indent=2)}

Output the fully optimized plan in the exact same JSON format.
Ensure all daily activities, foods, and transportations reflect these budget cuts.
Return valid JSON only. Do not wrap in markdown or add explanations.
"""
        try:
            response_opt = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "user", "content": prompt_opt}
                ],
                response_format={"type": "json_object"}
            )
            content_opt = response_opt.choices[0].message.content
            match_opt = re.search(r"\{.*\}", content_opt, re.DOTALL)
            if match_opt:
                try:
                    plan = json.loads(match_opt.group().strip())
                except Exception:
                    break
        except Exception as e:
            print(f"Error during optimization iteration {iterations}: {e}")
            break

        # Recalculate cost
        budget_report = calculate_budget(destination, budget, travelers, days, plan=plan)
        total_cost = budget_report["total_estimated_cost"]

    # 4. Fallback programmatic optimization if still over budget
    if total_cost > budget:
        plan = programmatic_optimize(plan, destination, budget, travelers, days)
        # Recalculate cost
        budget_report = calculate_budget(destination, budget, travelers, days, plan=plan)
        total_cost = budget_report["total_estimated_cost"]

    # 5. Final validation: if still over budget and budget is mathematically too low
    if total_cost > budget and budget < min_total:
        return {
            "budget_feasibility": "impossible",
            "reason": "Budget too low for destination, duration, and traveler count."
        }

    # Add optimization metadata to the final plan
    plan["optimization_iterations"] = iterations
    plan["cost_reduction"] = max(0, initial_cost - total_cost)

    return plan
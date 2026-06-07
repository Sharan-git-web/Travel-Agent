import math
import json

def calculate_budget(destination, budget, travelers, days, plan=None):
    # 1. Calculate budget_per_person_per_day
    budget_per_person_per_day = budget / travelers / days

    # 2. Classify trip
    if budget_per_person_per_day <= 1500:
        budget_type = "budget"
    elif budget_per_person_per_day <= 4000:
        budget_type = "mid_range"
    else:
        budget_type = "luxury"

    # Define cities list
    plan_cities = []
    if plan:
        plan_cities = plan.get("cities", [])
    if not plan_cities:
        plan_cities = [destination]

    # Helper to map each day to a city for intercity travel detection
    def get_day_city(day_index, plan_days, plan_cities):
        if not plan_cities:
            return ""
        day_text = json.dumps(plan_days[day_index]).lower()
        for city in plan_cities:
            if city.lower() in day_text:
                return city
        idx = min(day_index, len(plan_cities) - 1)
        return plan_cities[idx]

    day_cities = []
    if plan and "days" in plan:
        day_cities = [get_day_city(i, plan["days"], plan_cities) for i in range(days)]
    else:
        day_cities = [destination for _ in range(days)]

    daily_cost_breakdown = []
    hotel_cost = 0
    food_cost = 0
    transport_cost = 0
    activities_cost = 0
    miscellaneous_cost = 0
    total_estimated_cost = 0

    rooms_needed = math.ceil(travelers / 2.0)

    # First pass: calculate day-wise costs
    raw_daily_totals = []
    for i in range(days):
        day_num = i + 1
        t_mode = ""
        places = []
        
        if plan and "days" in plan and i < len(plan["days"]):
            day_plan = plan["days"][i]
            t_mode = day_plan.get("transport", "").lower()
            places = day_plan.get("places", [])

        # Check if houseboat day
        is_houseboat = any("houseboat" in p.lower() for p in places) or "houseboat" in t_mode
        is_hostel = any(any(k in p.lower() for k in ["hostel", "dorm", "backpacker", "dormitory"]) for p in places)
        is_homestay = any(any(k in p.lower() for k in ["homestay", "guesthouse", "camp", "tent"]) for p in places)

        # 1. Hotel Cost
        if is_houseboat:
            if budget_type == "budget":
                hotel = 3500 * rooms_needed
            elif budget_type == "mid_range":
                hotel = 6000 * rooms_needed
            else:
                hotel = 14000 * rooms_needed
        else:
            if budget_type == "budget":
                if is_hostel:
                    hotel = 500 * travelers
                elif is_homestay:
                    hotel = 800 * rooms_needed
                else:
                    hotel = 1200 * rooms_needed
            elif budget_type == "mid_range":
                if is_hostel:
                    hotel = 700 * travelers
                elif is_homestay:
                    hotel = 1500 * rooms_needed
                else:
                    hotel = 2500 * rooms_needed
            else:
                hotel = 6000 * rooms_needed

        # 2. Food Cost
        if is_houseboat:
            food = 100 * travelers
        else:
            if budget_type == "budget":
                meal_rate = 150
            elif budget_type == "mid_range":
                meal_rate = 300
            else:
                meal_rate = 700
            food = meal_rate * 3 * travelers

        # 3. Transport Cost
        is_intercity = (i > 0 and day_cities[i] != day_cities[i-1])
        if "taxi" in t_mode or "cab" in t_mode:
            if is_intercity:
                if budget_type == "budget":
                    transport = 2500
                elif budget_type == "mid_range":
                    transport = 3500
                else:
                    transport = 5000
            else:
                if budget_type == "budget":
                    transport = 1500
                elif budget_type == "mid_range":
                    transport = 1800
                else:
                    transport = 2500
        elif "scooter" in t_mode or "bike" in t_mode:
            scooters_needed = math.ceil(travelers / 2.0)
            if budget_type == "budget":
                rate = 350
            elif budget_type == "mid_range":
                rate = 450
            else:
                rate = 700
            transport = scooters_needed * rate + int(scooters_needed * 150)
        elif "auto" in t_mode or "rickshaw" in t_mode:
            autos_needed = math.ceil(travelers / 3.0)
            if budget_type == "budget":
                rate = 500
            elif budget_type == "mid_range":
                rate = 700
            else:
                rate = 1200
            transport = autos_needed * rate
        elif any(k in t_mode for k in ["bus", "train", "metro", "public"]):
            if budget_type == "budget":
                rate = 50
            elif budget_type == "mid_range":
                rate = 100
            else:
                rate = 200
            transport = travelers * rate
        elif is_houseboat:
            transport = 1000
        else:
            transport = 500

        # 4. Activities Cost
        day_act_cost = 0
        for place in places:
            p_lower = place.lower()
            if any(k in p_lower for k in ["houseboat", "safari", "cruise", "boat ride", "amusement", "theme park"]):
                if budget_type == "budget":
                    rate = 600
                elif budget_type == "mid_range":
                    rate = 1200
                else:
                    rate = 2500
            elif any(k in p_lower for k in ["trekking", "plantation", "museum", "palace", "entry", "park", "garden"]):
                if budget_type == "budget":
                    rate = 100
                elif budget_type == "mid_range":
                    rate = 200
                else:
                    rate = 500
            elif any(k in p_lower for k in ["beach", "lake", "sunset", "fishing net", "falls", "hills", "viewpoint", "church", "temple"]):
                if budget_type == "budget":
                    rate = 20
                elif budget_type == "mid_range":
                    rate = 30
                else:
                    rate = 50
            else:
                if budget_type == "budget":
                    rate = 100
                elif budget_type == "mid_range":
                    rate = 150
                else:
                    rate = 300
            day_act_cost += rate * travelers

        if not day_act_cost and not places:
            day_act_cost = 150 * travelers

        # 5. Miscellaneous Cost (8% contingency)
        subtotal = hotel + food + transport + day_act_cost
        miscellaneous = int(subtotal * 0.08)
        total = subtotal + miscellaneous

        hotel_cost += hotel
        food_cost += food
        transport_cost += transport
        activities_cost += day_act_cost
        miscellaneous_cost += miscellaneous
        total_estimated_cost += total

        raw_daily_totals.append({
            "day": day_num,
            "hotel": hotel,
            "food": food,
            "transport": transport,
            "activities": day_act_cost,
            "miscellaneous": miscellaneous,
            "total": total,
            "city": day_cities[i],
            "is_houseboat": is_houseboat
        })

    # Find the most expensive day index
    max_day_val = -1
    max_day_idx = 0
    for idx, day_info in enumerate(raw_daily_totals):
        if day_info["total"] > max_day_val:
            max_day_val = day_info["total"]
            max_day_idx = idx

    # Second pass: format daily breakdowns and set insights
    for idx, day_info in enumerate(raw_daily_totals):
        city = day_info["city"]
        is_hb = day_info["is_houseboat"]
        
        if is_hb:
            insight = f"Day {day_info['day']} is the most expensive day because of the houseboat experience."
        elif idx == max_day_idx:
            insight = f"Day {day_info['day']} is the most expensive day of the trip."
        else:
            if "kochi" in city.lower() or "cochin" in city.lower():
                insight = f"Day {day_info['day']} sightseeing in Kochi is relatively budget-friendly."
            elif "munnar" in city.lower():
                insight = f"Day {day_info['day']} in Munnar has moderate travel and sightseeing expenses."
            elif "alleppey" in city.lower():
                insight = f"Day {day_info['day']} in Alleppey is budget-friendly for local exploration."
            else:
                insight = f"Day {day_info['day']} in {city} has moderate expenses."

        daily_cost_breakdown.append({
            "day": day_info["day"],
            "hotel": day_info["hotel"],
            "food": day_info["food"],
            "transport": day_info["transport"],
            "activities": day_info["activities"],
            "miscellaneous": day_info["miscellaneous"],
            "total": day_info["total"],
            "insight": insight
        })

    # Calculations for summary
    remaining_budget = budget - total_estimated_cost
    budget_status = "within_budget" if remaining_budget >= 0 else "over_budget"

    # 2. Budget Utilization
    budget_utilization_percentage = int(round((total_estimated_cost / budget) * 100))

    summary_report = {
        "budget_type": budget_type,
        "hotel_cost": hotel_cost,
        "food_cost": food_cost,
        "transport_cost": transport_cost,
        "activities_cost": activities_cost,
        "miscellaneous_cost": miscellaneous_cost,
        "total_estimated_cost": total_estimated_cost,
        "remaining_budget": remaining_budget,
        "budget_status": budget_status,
        "budget_utilization_percentage": budget_utilization_percentage,
    }

    # 3. Budget Deficit / Savings & Recommendations
    if budget_status == "over_budget":
        budget_deficit = abs(remaining_budget)
        summary_report["budget_deficit"] = budget_deficit
        summary_report["recommendations"] = [
            "Choose budget hotels instead of premium hotels",
            "Use buses or trains instead of taxis",
            "Replace private houseboats with shared cruises",
            "Reduce restaurant spending",
            "Limit paid attractions"
        ]
        
        hotel_pct = int(round((hotel_cost / total_estimated_cost) * 100))
        summary_report["budget_analysis"] = (
            f"The trip exceeds the budget by ₹{budget_deficit} primarily due to expensive accommodation "
            f"and activities. Transportation costs are reasonable, but hotel expenses account for "
            f"more than {hotel_pct}% of the total budget."
        )
    else:
        budget_savings = remaining_budget
        summary_report["budget_savings"] = budget_savings
        summary_report["recommendations"] = [
            "Budget allocation looks reasonable",
            "You still have room for additional activities",
            "Consider upgrading accommodation"
        ]
        hotel_pct = int(round((hotel_cost / total_estimated_cost) * 100)) if total_estimated_cost else 0
        summary_report["budget_analysis"] = (
            f"The trip is well within the budget with a total savings of ₹{budget_savings}. "
            f"Hotel expenses account for {hotel_pct}% of the budget, leaving comfortable margins for other activities."
        )

    # 5. Affordability Score
    if budget_utilization_percentage <= 100:
        affordability_score = round(10.0 - 3.0 * (budget_utilization_percentage / 100.0), 1)
    else:
        affordability_score = max(0.5, round(7.0 - 4.5 * (budget_utilization_percentage - 100.0) / 208.0, 1))

    summary_report["affordability_score"] = affordability_score
    summary_report["daily_cost_breakdown"] = daily_cost_breakdown

    return summary_report
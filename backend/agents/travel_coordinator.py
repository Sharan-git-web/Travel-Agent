from agents.planner_agent import generate_plan
from agents.weather_agent import get_weather


def create_travel_plan(destination, budget, days):

    itinerary = generate_plan(
        destination=destination,
        budget=budget,
        days=days
    )

    weather = get_weather(destination)

    weather_note = ""

    if weather["condition"] in ["Rain", "Thunderstorm"]:
        weather_note = (
            "Rain expected. Consider indoor attractions "
            "and carry an umbrella."
        )

    elif weather["condition"] == "Clouds":
        weather_note = (
            "Cloudy weather expected. Outdoor activities "
            "should still be comfortable."
        )

    elif weather["condition"] == "Clear":
        weather_note = (
            "Clear skies expected. Perfect for beaches "
            "and sightseeing."
        )

    final_plan = {
        "destination": destination,
        "weather": weather,
        "weather_advice": weather_note,
        "itinerary": itinerary
    }

    return final_plan
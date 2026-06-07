import re

def parse_intent(user_query: str):

    result = {
        "destination": None,
        "budget": None,
        "days": None,
        "travelers": 2
    }

    # Extract days (e.g. "3 days", "3-day")
    day_match = re.search(r'(\d+)\s*(?:day|night)', user_query, re.IGNORECASE)
    if day_match:
        result["days"] = int(day_match.group(1))

    # Extract budget (match numbers following ₹, Rs., INR, or "under"/"budget" keywords, or just numbers)
    budget_match = re.search(r'(?:₹|Rs\.?|INR|under|budget)?\s*(\d+)\b', user_query, re.IGNORECASE)
    if budget_match:
        # Avoid catching days or travelers as budget
        matches = re.findall(r'(?:₹|Rs\.?|INR|under|budget\s+of)?\s*(\d{4,10})\b', user_query, re.IGNORECASE)
        if matches:
            result["budget"] = int(matches[0])
        else:
            # Fallback if no 4+ digit number, just use the first match
            result["budget"] = int(budget_match.group(1))

    # Extract travelers (e.g. "3 travelers", "3 people", "3 adults", "3 person")
    travelers_match = re.search(r'(\d+)\s*(?:traveler|people|adult|person)', user_query, re.IGNORECASE)
    if travelers_match:
        result["travelers"] = int(travelers_match.group(1))

    # Extract destination
    destination_match = re.search(
        r'(?:trip to|travel to|go to|itinerary for)\s+(.*?)(?:\s+(?:under|for|budget|with)\b|$)',
        user_query,
        re.IGNORECASE
    )
    if destination_match:
        result["destination"] = destination_match.group(1).strip()
    else:
        # Fallback to look for word following "to"
        dest_fallback = re.search(r'\bto\s+([a-zA-Z\s]+)', user_query, re.IGNORECASE)
        if dest_fallback:
            result["destination"] = dest_fallback.group(1).strip()

    return result
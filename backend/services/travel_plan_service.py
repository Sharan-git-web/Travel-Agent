from db.supabase_client import supabase


def save_plan(
    destination,
    final_plan,
    session_id="test-session"
):

    response = (
        supabase.table("travel_plans")
        .insert({
            "session_id": session_id,
            "destination": destination,
            "itinerary": final_plan
        })
        .execute()
    )

    return response.data
from db.supabase_client import supabase

def create_trip(destination, budget):
    response = (
        supabase
        .table("trips")
        .insert({
            "destination": destination,
            "budget": budget
        })
        .execute()
    )

    return response.data


def get_all_trips():
    response = supabase.table("trips").select("*").execute()
    return response.data
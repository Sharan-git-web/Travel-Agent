import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("MAKCORPS_API_KEY")

def get_hotels(city):

    url = "https://api.makcorps.com/"

    params = {
        "city": city,
        "api_key": API_KEY
    }

    response = requests.get(url, params=params)

    print("STATUS:", response.status_code)
    print("TEXT:", response.text)

    return response.text
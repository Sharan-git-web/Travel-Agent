import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("MAKCORPS_API_KEY")

url = "https://api.makcorps.com/mapping"

params = {
    "api_key": API_KEY,
    "name": "Munnar"
}

response = requests.get(url, params=params)

print("STATUS:", response.status_code)
print(response.json())
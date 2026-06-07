import requests
from dotenv import load_dotenv
import os

load_dotenv()

API_KEY = os.getenv("MAKCORPS_API_KEY")

url = "https://api.makcorps.com/city"

params = {
    "api_key": API_KEY,
    "cityid": 297633,
    "pagination": 0,
    "cur": "USD",
    "rooms": 1,
    "adults": 2,
    "checkin": "2026-12-15",
    "checkout": "2026-12-16",
    "tax": "true",
    "children": 0
}

response = requests.get(url, params=params)
print("API KEY:", API_KEY[:10] if API_KEY else "NOT FOUND")
print("STATUS:", response.status_code)
response = requests.get(url, params=params)

print("URL:", response.url)

print("TEXT:", response.text)
print(response.text[:3000])  # first chunk
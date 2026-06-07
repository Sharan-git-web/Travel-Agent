import os
import json
from groq import Groq
from dotenv import load_dotenv
from pathlib import Path

env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(env_path, override=True)

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

def review_plan(plan, weather, budget_report):

    prompt = f"""
You are a professional travel planning critic.

Review the following travel plan.

ITINERARY:
{json.dumps(plan, indent=2)}

WEATHER:
{json.dumps(weather, indent=2)}

BUDGET:
{json.dumps(budget_report, indent=2)}

Check:
1. Budget feasibility
2. Attraction variety
3. Weather suitability
4. Travel efficiency
5. Missing activities
6. Overall trip quality

Return ONLY valid JSON.

Format:

{{
    "quality_score": 0.0,
    "status": "PASS",
    "issues": []
}}
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    content = response.choices[0].message.content

    content = content.replace("```json", "")
    content = content.replace("```", "")
    content = content.strip()

    return json.loads(content)
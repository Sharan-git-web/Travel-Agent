import os
import json
import concurrent.futures
from tavily import TavilyClient
from groq import Groq
from dotenv import load_dotenv
from pathlib import Path

# Load .env file
env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(env_path, override=True)

# Initialize Clients
tavily_client = None
if os.getenv("TAVILY_API_KEY"):
    try:
        tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    except Exception as e:
        print(f"Error initializing Tavily Client: {e}")

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def get_city_recommendations(city: str) -> dict:
    """
    Gathers local travel recommendations for a specific city using targeted Tavily Searches
    in parallel, and structures them into a clean JSON output using Groq LLM in JSON mode.
    """
    # 1. Normalize city names
    if not city:
        return {
            "restaurants": [],
            "must_try_foods": [],
            "hidden_gems": [],
            "travel_tips": [],
            "cultural_experiences": [],
            "avoid": [],
            "confidence_score": 0.0
        }
    
    city = city.strip().title()
    
    # 3. Targeted Tavily search queries
    queries = [
        f"best restaurants in {city}",
        f"must try local food in {city}",
        f"hidden gems in {city}",
        f"cultural experiences in {city}",
        f"travel tips for tourists in {city}",
        f"tourist scams and things to avoid in {city}"
    ]
    
    search_results = []
    
    # Run targeted searches concurrently using ThreadPoolExecutor to prevent long blocking times
    if tavily_client:
        def run_search(q):
            try:
                response = tavily_client.search(
                    query=q,
                    max_results=3,
                    search_depth="basic"
                )
                return response.get("results", [])
            except Exception as e:
                # Handle rate limits / Tavily failures gracefully for individual queries
                print(f"Tavily search failed for query '{q}': {e}")
                return []
                
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(queries)) as executor:
                futures = [executor.submit(run_search, q) for q in queries]
                for f in concurrent.futures.as_completed(futures):
                    search_results.extend(f.result())
        except Exception as e:
            print(f"ThreadPoolExecutor execution failed for {city}: {e}")

    # Remove duplicates from search results based on URL
    seen_urls = set()
    unique_search_results = []
    for r in search_results:
        url = r.get("url", "")
        if url not in seen_urls:
            seen_urls.add(url)
            unique_search_results.append(r)

    # Compile search context for Groq
    search_context = "\n".join([
        f"Result {idx+1}: {result.get('title', '')}\nContent: {result.get('content', '')}"
        for idx, result in enumerate(unique_search_results)
    ])

    # Enforce constraints in LLM prompt: top 5 items, relevance filtering, deduplication, confidence scoring
    prompt = f"""
You are a local travel guide expert and financial travel analyst.
Generate local recommendations for the city: {city}.

Use the following real-time search context to construct your recommendations:
---
{search_context}
---

Your response MUST be valid JSON format only.

Required JSON Structure:
{{
  "restaurants": [],
  "must_try_foods": [],
  "hidden_gems": [],
  "travel_tips": [],
  "cultural_experiences": [],
  "avoid": [],
  "confidence_score": 0.0
}}

JSON Constraints:
1. Limit: List at most 5 items per category list.
2. Relevance Filtering:
   - Verify every item is directly related to the city: {city}.
   - Reject/remove recommendations belonging to other cities, states, or countries.
   - Remove generic travel tips (e.g., 'pack clothes', 'bring money') that are not specific to {city}.
3. Deduplicate: Ensure all items within each list are unique.
4. Confidence Score (float between 0.0 and 1.0):
   - Assess the number of valid search results, quality, and consistency of the sources.
   - Assign 0.8 to 1.0 if search results are rich, consistent, and highly relevant.
   - Assign 0.5 to 0.7 if search results are sparse or partially relevant.
   - Assign 0.3 to 0.5 if no search results were found/provided and you are relying entirely on base knowledge.

Do not write explanations, comments, or markdown tag wraps. Return valid JSON only.
"""

    try:
        response = groq_client.chat.completions.create(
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
        return json.loads(content)
    except Exception as e:
        print(f"Groq recommendation generation failed for {city}: {e}")
        # Safe error fallback structure
        return {
            "restaurants": [],
            "must_try_foods": [],
            "hidden_gems": [],
            "travel_tips": [],
            "cultural_experiences": [],
            "avoid": [],
            "confidence_score": 0.0
        }

def get_local_recommendations(plan: dict) -> dict:
    """
    Loops through all cities in the plan and fetches dynamic local recommendations.
    Normalizes city names and functions generically for any destination.
    """
    recommendations_report = {}
    
    if not plan or not isinstance(plan, dict):
        return recommendations_report
        
    cities = plan.get("cities", [])
    if isinstance(cities, str):
        cities = [cities]
        
    for city in cities:
        if city:
            # Normalize key
            normalized_key = city.strip().title()
            recommendations_report[normalized_key] = get_city_recommendations(city)
            
    return recommendations_report
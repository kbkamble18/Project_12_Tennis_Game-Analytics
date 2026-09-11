import time
import requests
import pandas as pd
from sqlalchemy import create_engine, text

# ============== CONFIG ==============
API_KEY = "92aDwnlVA6HrdEFi05asq1SqCvxicgBKYlbLbvQ2"
ACCESS_LEVEL = "trial"
LANGUAGE = "en"
DB_URL = "postgresql+psycopg2://postgres:admin@localhost:5432/Game_Analytics"
# ====================================

BASE_URL = f"https://api.sportradar.com/tennis/{ACCESS_LEVEL}/v3/{LANGUAGE}"
HEADERS = {"x-api-key": API_KEY}
engine = create_engine(DB_URL)

def api_get(endpoint: str) -> dict:
    url = f"{BASE_URL}/{endpoint}.json"
    print(f"Calling: {url}")
    for attempt in range(3):
        resp = requests.get(url, headers=HEADERS, timeout=45)
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code == 429:
            wait = 2 ** attempt
            print(f"Rate limited. Waiting {wait}s...")
            time.sleep(wait)
            continue
        print(f"HTTP {resp.status_code}: {resp.text[:300]}")
        resp.raise_for_status()
    raise RuntimeError(f"Failed to fetch {endpoint}")

def clean_schema():
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS tennis.competitor_rankings CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS tennis.competitors CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS tennis.venues CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS tennis.complexes CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS tennis.competitions CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS tennis.categories CASCADE"))
    print("Old tables dropped.")

def process_competitions():
    data = api_get("competitions")
    competitions = data.get("competitions", [])
    cats, comps = {}, []
    for c in competitions:
        cat = c.get("category", {}) or {}
        cat_id = cat.get("id")
        if cat_id and cat_id not in cats:
            cats[cat_id] = cat.get("name")
        comps.append({
            "competition_id": c.get("id"),
            "competition_name": c.get("name"),
            "parent_id": c.get("parent_id"),
            "type": c.get("type"),
            "gender": c.get("gender"),
            "category_id": cat_id,
        })
    pd.DataFrame(list(cats.items()), columns=["category_id", "category_name"]).to_sql(
        "categories", engine, schema="tennis", if_exists="replace", index=False
    )
    pd.DataFrame(comps).to_sql(
        "competitions", engine, schema="tennis", if_exists="replace", index=False
    )
    print(f"Loaded {len(cats)} categories and {len(comps)} competitions")

def process_complexes():
    data = api_get("complexes")
    complexes = data.get("complexes", [])
    cplx_list, venues_list = [], []
    for cx in complexes:
        cplx_list.append({"complex_id": cx.get("id"), "complex_name": cx.get("name")})
        for v in cx.get("venues", []) or []:
            venues_list.append({
                "venue_id": v.get("id"),
                "venue_name": v.get("name"),
                "city_name": v.get("city_name"),
                "country_name": v.get("country_name"),
                "country_code": v.get("country_code"),
                "timezone": v.get("timezone"),
                "complex_id": cx.get("id"),
            })
    pd.DataFrame(cplx_list).to_sql("complexes", engine, schema="tennis", if_exists="replace", index=False)
    pd.DataFrame(venues_list).to_sql("venues", engine, schema="tennis", if_exists="replace", index=False)
    print(f"Loaded {len(cplx_list)} complexes and {len(venues_list)} venues")

def process_rankings():
    data = api_get("double_competitors_rankings")
    rankings_groups = data.get("rankings", [])
    competitors, rankings = {}, []
    for group in rankings_groups:
        for item in group.get("competitor_rankings", []) or []:
            comp = item.get("competitor", {}) or {}
            cid = comp.get("id")
            if cid and cid not in competitors:
                competitors[cid] = {
                    "competitor_id": cid,
                    "name": comp.get("name"),
                    "country": comp.get("country"),
                    "country_code": comp.get("country_code"),
                    "abbreviation": comp.get("abbreviation"),
                }
            rankings.append({
                "rank": item.get("rank"),
                "movement": item.get("movement"),
                "points": item.get("points"),
                "competitions_played": item.get("competitions_played"),
                "competitor_id": cid,
            })
    pd.DataFrame(list(competitors.values())).to_sql(
        "competitors", engine, schema="tennis", if_exists="replace", index=False
    )
    pd.DataFrame(rankings).to_sql(
        "competitor_rankings", engine, schema="tennis", if_exists="replace", index=False
    )
    print(f"Loaded {len(competitors)} competitors and {len(rankings)} ranking records")

if __name__ == "__main__":
    print("Starting LIVE API ETL (3 calls only)...")
    clean_schema()
    process_competitions()
    time.sleep(1.2)
    process_complexes()
    time.sleep(1.2)
    process_rankings()
    print("Live API ETL completed.")
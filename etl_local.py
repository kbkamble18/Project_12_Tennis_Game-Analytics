import json
import os
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

# ============== CONFIG ==============
DATA_DIR = Path("data/raw")
DB_URL = "postgresql+psycopg2://postgres:admin@localhost:5432/Game_Analytics"
# ====================================

engine = create_engine(DB_URL)

def clean_schema():
    """Drop all tables with CASCADE so we can reload cleanly"""
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS tennis.competitor_rankings CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS tennis.competitors CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS tennis.venues CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS tennis.complexes CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS tennis.competitions CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS tennis.categories CASCADE"))
        print("All tables dropped successfully")

def load_json(filename):
    with open(DATA_DIR / filename, encoding="utf-8") as f:
        return json.load(f)

def process_competitions():
    data = load_json("competitions.json")
    competitions = data.get("competitions", [])

    cats = {}
    comps = []

    for c in competitions:
        cat = c.get("category", {})
        cat_id = cat.get("id")
        if cat_id and cat_id not in cats:
            cats[cat_id] = cat.get("name")

        comps.append({
            "competition_id": c.get("id"),
            "competition_name": c.get("name"),
            "parent_id": c.get("parent_id"),
            "type": c.get("type"),
            "gender": c.get("gender"),
            "category_id": cat_id
        })

    df_cats = pd.DataFrame(list(cats.items()), columns=["category_id", "category_name"])
    df_comps = pd.DataFrame(comps)

    df_cats.to_sql("categories", engine, schema="tennis", if_exists="replace", index=False)
    df_comps.to_sql("competitions", engine, schema="tennis", if_exists="replace", index=False)
    print(f"Loaded {len(df_cats)} categories and {len(df_comps)} competitions")

def process_complexes():
    data = load_json("complexes.json")
    complexes = data.get("complexes", [])

    cplx_list = []
    venues_list = []

    for cx in complexes:
        cplx_list.append({
            "complex_id": cx.get("id"),
            "complex_name": cx.get("name")
        })
        for v in cx.get("venues", []):
            venues_list.append({
                "venue_id": v.get("id"),
                "venue_name": v.get("name"),
                "city_name": v.get("city_name"),
                "country_name": v.get("country_name"),
                "country_code": v.get("country_code"),
                "timezone": v.get("timezone"),
                "complex_id": cx.get("id")
            })

    df_cplx = pd.DataFrame(cplx_list)
    df_venues = pd.DataFrame(venues_list)

    df_cplx.to_sql("complexes", engine, schema="tennis", if_exists="replace", index=False)
    df_venues.to_sql("venues", engine, schema="tennis", if_exists="replace", index=False)
    print(f"Loaded {len(df_cplx)} complexes and {len(df_venues)} venues")

def process_rankings():
    data = load_json("double_competitors_rankings.json")
    
    rankings_groups = data.get("rankings", [])
    
    competitors = {}
    rankings = []

    for group in rankings_groups:
        for item in group.get("competitor_rankings", []):
            comp = item.get("competitor", {})
            cid = comp.get("id")
            
            if cid and cid not in competitors:
                competitors[cid] = {
                    "competitor_id": cid,
                    "name": comp.get("name"),
                    "country": comp.get("country"),
                    "country_code": comp.get("country_code"),
                    "abbreviation": comp.get("abbreviation")
                }
            
            rankings.append({
                "rank": item.get("rank"),
                "movement": item.get("movement"),
                "points": item.get("points"),
                "competitions_played": item.get("competitions_played"),
                "competitor_id": cid
            })

    df_comp = pd.DataFrame(list(competitors.values()))
    df_rank = pd.DataFrame(rankings)

    df_comp.to_sql("competitors", engine, schema="tennis", if_exists="replace", index=False)
    df_rank.to_sql("competitor_rankings", engine, schema="tennis", if_exists="replace", index=False)
    
    print(f"Loaded {len(df_comp)} competitors and {len(df_rank)} ranking records")

    df_comp = pd.DataFrame(list(competitors.values()))
    df_rank = pd.DataFrame(rankings)

    df_comp.to_sql("competitors", engine, schema="tennis", if_exists="replace", index=False)
    df_rank.to_sql("competitor_rankings", engine, schema="tennis", if_exists="replace", index=False)
    print(f"Loaded {len(df_comp)} competitors and {len(df_rank)} ranking records")

if __name__ == "__main__":
    print("Starting local ETL...")
    clean_schema()
    process_competitions()
    process_complexes()
    process_rankings()
    print("ETL completed successfully.")
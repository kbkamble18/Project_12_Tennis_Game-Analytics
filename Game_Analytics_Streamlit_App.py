import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text
import plotly.express as px

# ================== CONFIG ==================
DB_URL = "postgresql+psycopg2://postgres:admin@localhost:5432/Game_Analytics"
# ============================================

engine = create_engine(DB_URL)

st.set_page_config(page_title="Tennis Analytics Dashboard", page_icon="🎾", layout="wide")

@st.cache_data(ttl=300)
def run_query(query, params=None):
    return pd.read_sql(text(query), engine, params=params or {})

# ================== SIDEBAR FILTERS ==================
st.sidebar.title("Filters")
rank_range = st.sidebar.slider("Rank Range", 1, 500, (1, 100))
min_points = st.sidebar.number_input("Minimum Points", 0, value=0, step=500)

countries = ["All"] + sorted(run_query(
    "SELECT DISTINCT country FROM tennis.competitors WHERE country IS NOT NULL ORDER BY 1"
)["country"].tolist())
selected_country = st.sidebar.selectbox("Country", countries)

st.sidebar.markdown("---")
st.sidebar.caption("Data is live from the database. Insights are generated dynamically.")

# ================== MAIN TITLE ==================
st.title("🎾 Tennis Data Analytics Dashboard")
st.caption("Live data from SportRadar • Insights generated from current data")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Overview", "Competition Analysis", "Venue & Complex",
    "Rankings Deep Dive", "Country Insights", "Conclusions & Recommendations"
])

# ================== TAB 1: OVERVIEW ==================
with tab1:
    st.header("Executive Overview")

    total_comp = run_query("SELECT COUNT(*) FROM tennis.competitions").iloc[0,0]
    total_venues = run_query("SELECT COUNT(*) FROM tennis.venues").iloc[0,0]
    total_players = run_query("SELECT COUNT(*) FROM tennis.competitors").iloc[0,0]
    total_countries = run_query("SELECT COUNT(DISTINCT country) FROM tennis.competitors").iloc[0,0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Competitions", f"{total_comp:,}")
    c2.metric("Total Venues", f"{total_venues:,}")
    c3.metric("Ranked Competitors", f"{total_players:,}")
    c4.metric("Countries", total_countries)

    col1, col2 = st.columns(2)

    with col1:
        df_type = run_query("SELECT type, COUNT(*) as count FROM tennis.competitions GROUP BY type ORDER BY count DESC")
        fig = px.pie(df_type, names="type", values="count", title="Competitions by Type", hole=0.4)
        st.plotly_chart(fig, use_container_width=True)

        top_type = df_type.iloc[0]
        st.info(f"**Insight:** The most common competition type is **{top_type['type']}** with {top_type['count']:,} events "
                f"({top_type['count']/total_comp*100:.1f}% of all competitions).")

    with col2:
        df_gender = run_query("SELECT gender, COUNT(*) as count FROM tennis.competitions GROUP BY gender ORDER BY count DESC")
        fig = px.pie(df_gender, names="gender", values="count", title="Competitions by Gender", hole=0.4)
        st.plotly_chart(fig, use_container_width=True)

        top_gender = df_gender.iloc[0]
        st.info(f"**Insight:** **{top_gender['gender'].title()}** competitions lead with {top_gender['count']:,} events.")

# ================== TAB 2: COMPETITION ANALYSIS ==================
with tab2:
    st.header("Competition Analysis")

    # 1. By Category
    st.subheader("1. Competitions by Category")
    df_cat = run_query("""
        SELECT cat.category_name, COUNT(*) as total
        FROM tennis.competitions c
        JOIN tennis.categories cat ON cat.category_id = c.category_id
        GROUP BY cat.category_name ORDER BY total DESC
    """)
    fig = px.bar(df_cat, x="category_name", y="total", title="Competitions per Category")
    st.plotly_chart(fig, use_container_width=True)

    top_cat = df_cat.iloc[0]
    st.info(f"**Insight:** **{top_cat['category_name']}** is the largest category with {top_cat['total']:,} competitions, "
            f"representing {top_cat['total']/total_comp*100:.1f}% of the entire catalogue.")

    # 2. Hierarchy
    st.subheader("2. Top-Level vs Sub-Competitions")
    df_hier = run_query("""
        SELECT CASE WHEN parent_id IS NULL THEN 'Top-Level' ELSE 'Sub-Competition' END as level,
               COUNT(*) as count
        FROM tennis.competitions GROUP BY 1
    """)
    fig = px.pie(df_hier, names="level", values="count", title="Competition Hierarchy", hole=0.4)
    st.plotly_chart(fig, use_container_width=True)

    sub = df_hier[df_hier['level']=='Sub-Competition']['count'].values[0]
    st.info(f"**Insight:** {sub/total_comp*100:.1f}% of competitions are sub-competitions. "
            f"Only a small minority are true top-level events. Hierarchy must be respected in any aggregation.")

# ================== TAB 3: VENUE & COMPLEX ==================
with tab3:
    st.header("Venue & Complex Analysis")

    st.subheader("1. Top Complexes by Venue Count")
    df_cplx = run_query("""
        SELECT cx.complex_name, COUNT(v.venue_id) as venue_count
        FROM tennis.complexes cx
        LEFT JOIN tennis.venues v ON v.complex_id = cx.complex_id
        GROUP BY cx.complex_name
        HAVING COUNT(v.venue_id) > 1
        ORDER BY venue_count DESC LIMIT 12
    """)
    fig = px.bar(df_cplx, x="complex_name", y="venue_count", title="Complexes with Most Venues")
    st.plotly_chart(fig, use_container_width=True)

    top_cplx = df_cplx.iloc[0]
    st.info(f"**Insight:** **{top_cplx['complex_name']}** hosts the highest number of venues ({top_cplx['venue_count']}). "
            f"These multi-venue complexes are critical for large tournaments.")

    st.subheader("2. Venues by Country")
    df_ven_country = run_query("""
        SELECT country_name, COUNT(*) as venue_count
        FROM tennis.venues WHERE country_name IS NOT NULL
        GROUP BY country_name ORDER BY venue_count DESC LIMIT 15
    """)
    fig = px.bar(df_ven_country, x="country_name", y="venue_count", title="Top Countries by Venue Count")
    st.plotly_chart(fig, use_container_width=True)

    top_ven = df_ven_country.iloc[0]
    st.info(f"**Insight:** **{top_ven['country_name']}** has the highest number of recorded venues ({top_ven['venue_count']:,}). "
            f"Venue infrastructure is highly concentrated.")

# ================== TAB 4: RANKINGS ==================
with tab4:
    st.header("Rankings Deep Dive")

    params = {"rmin": rank_range[0], "rmax": rank_range[1], "min_pts": min_points}
    country_filter = ""
    if selected_country != "All":
        country_filter = "AND co.country = :country"
        params["country"] = selected_country

    st.subheader("1. Filtered Rankings")
    df_rank = run_query(f"""
        SELECT r.rank, co.name, r.points, r.movement, co.country
        FROM tennis.competitor_rankings r
        JOIN tennis.competitors co ON co.competitor_id = r.competitor_id
        WHERE r.rank BETWEEN :rmin AND :rmax AND r.points >= :min_pts {country_filter}
        ORDER BY r.rank LIMIT 30
    """, params)
    st.dataframe(df_rank, use_container_width=True)

    if not df_rank.empty:
        st.info(f"**Insight:** Showing {len(df_rank)} competitors in the selected rank range. "
                f"Highest points in this view: {df_rank['points'].max():,}.")

    st.subheader("2. Points Distribution")
    df_points = run_query("SELECT points FROM tennis.competitor_rankings")
    fig = px.histogram(df_points, x="points", nbins=40, title="Distribution of Ranking Points")
    st.plotly_chart(fig, use_container_width=True)

    median_pts = df_points['points'].median()
    st.info(f"**Insight:** Ranking points are heavily skewed. Median points = {median_pts:,.0f}. "
            f"A small number of players hold significantly higher points than the rest.")

# ================== TAB 5: COUNTRY INSIGHTS ==================
with tab5:
    st.header("Country Insights")

    st.subheader("1. Country Performance Landscape")
    df_country = run_query("""
        SELECT co.country,
               COUNT(*) as competitors,
               ROUND(AVG(r.points)::numeric,1) as avg_points,
               MAX(r.points) as max_points
        FROM tennis.competitor_rankings r
        JOIN tennis.competitors co ON co.competitor_id = r.competitor_id
        WHERE co.country IS NOT NULL
        GROUP BY co.country
        ORDER BY competitors DESC LIMIT 25
    """)
    fig = px.scatter(df_country, x="competitors", y="avg_points", size="max_points",
                     hover_name="country", title="Competitors vs Average Points")
    st.plotly_chart(fig, use_container_width=True)

    top_vol = df_country.iloc[0]
    st.info(f"**Insight:** **{top_vol['country']}** has the highest number of ranked competitors ({top_vol['competitors']}). "
            f"Countries with high volume but lower average points represent development opportunities.")

    st.subheader("2. Total Points by Country")
    df_total = run_query("""
        SELECT co.country, SUM(r.points) as total_points
        FROM tennis.competitor_rankings r
        JOIN tennis.competitors co ON co.competitor_id = r.competitor_id
        WHERE co.country IS NOT NULL
        GROUP BY co.country ORDER BY total_points DESC LIMIT 12
    """)
    fig = px.bar(df_total, x="country", y="total_points", title="Total Ranking Points by Country")
    st.plotly_chart(fig, use_container_width=True)

    top_pts = df_total.iloc[0]
    st.info(f"**Insight:** **{top_pts['country']}** currently holds the highest total ranking points ({top_pts['total_points']:,}).")

# ================== TAB 6: DYNAMIC CONCLUSIONS ==================
with tab6:
    st.header("Conclusions & Business Recommendations")

    # Dynamic metrics
    top_category = run_query("""
        SELECT cat.category_name, COUNT(*) as total
        FROM tennis.competitions c
        JOIN tennis.categories cat ON cat.category_id = c.category_id
        GROUP BY cat.category_name ORDER BY total DESC LIMIT 1
    """).iloc[0]

    sub_pct = run_query("""
        SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE parent_id IS NOT NULL) / COUNT(*), 1) as pct
        FROM tennis.competitions
    """).iloc[0,0]

    top_country_vol = run_query("""
        SELECT co.country, COUNT(*) as cnt
        FROM tennis.competitor_rankings r
        JOIN tennis.competitors co ON co.competitor_id = r.competitor_id
        GROUP BY co.country ORDER BY cnt DESC LIMIT 1
    """).iloc[0]

    st.markdown("### Key Findings (Generated from Current Data)")

    st.markdown(f"""
    - The largest competition category is **{top_category['category_name']}** with **{top_category['total']:,}** events.
    - **{sub_pct}%** of all competitions are sub-competitions under a parent event.
    - **{top_country_vol['country']}** currently has the highest number of ranked competitors (**{top_country_vol['cnt']}**).
    - Ranking points remain heavily concentrated at the top of the list.
    """)

    st.subheader("Business Recommendations")

    st.markdown(f"""
    **1. Tournament & Infrastructure Planning**  
    Prioritize multi-venue complexes. The data shows strong concentration of courts in a limited number of locations — these should be preferred for larger events.

    **2. Player Development Focus**  
    **{top_country_vol['country']}** leads in volume. Federations in countries with high competitor counts but lower average points should be targeted for development programs.

    **3. Data Modelling Rule**  
    Always respect the parent–child competition hierarchy. {sub_pct}% of records are sub-competitions; ignoring this structure will produce incorrect aggregates.

    **4. Ranking Monitoring**  
    Because points are highly skewed, tracking movement inside the top 50–100 delivers more actionable insight than monitoring the entire list.

    **5. Next Data Priority**  
    Add historical ranking weeks so that trend and momentum analysis becomes possible.
    """)

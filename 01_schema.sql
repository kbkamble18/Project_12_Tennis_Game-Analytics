
-- DROP TABLE IF EXISTS tennis.competitor_rankings CASCADE;
-- DROP TABLE IF EXISTS tennis.competitors CASCADE;
-- DROP TABLE IF EXISTS tennis.venues CASCADE;
-- DROP TABLE IF EXISTS tennis.complexes CASCADE;
-- DROP TABLE IF EXISTS tennis.competitions CASCADE;
-- DROP TABLE IF EXISTS tennis.categories CASCADE;

-- -- Create schema
-- CREATE SCHEMA IF NOT EXISTS tennis;

-- -- 1. Categories
-- CREATE TABLE tennis.categories (
--     category_id   VARCHAR(50) PRIMARY KEY,
--     category_name VARCHAR(100) NOT NULL
-- );

-- -- 2. Competitions
-- CREATE TABLE tennis.competitions (
--     competition_id   VARCHAR(50) PRIMARY KEY,
--     competition_name VARCHAR(150) NOT NULL,
--     parent_id        VARCHAR(50),
--     type             VARCHAR(30) NOT NULL,
--     gender           VARCHAR(20) NOT NULL,
--     category_id      VARCHAR(50) NOT NULL REFERENCES tennis.categories(category_id)
-- );

-- CREATE INDEX idx_comp_category ON tennis.competitions(category_id);
-- CREATE INDEX idx_comp_parent   ON tennis.competitions(parent_id);
-- CREATE INDEX idx_comp_type     ON tennis.competitions(type);

-- -- 3. Complexes
-- CREATE TABLE tennis.complexes (
--     complex_id   VARCHAR(50) PRIMARY KEY,
--     complex_name VARCHAR(150) NOT NULL
-- );

-- -- 4. Venues
-- CREATE TABLE tennis.venues (
--     venue_id      VARCHAR(50) PRIMARY KEY,
--     venue_name    VARCHAR(150) NOT NULL,
--     city_name     VARCHAR(100),
--     country_name  VARCHAR(100),
--     country_code  CHAR(3),
--     timezone      VARCHAR(100),
--     complex_id    VARCHAR(50) REFERENCES tennis.complexes(complex_id)
-- );

-- CREATE INDEX idx_venues_complex ON tennis.venues(complex_id);
-- CREATE INDEX idx_venues_country ON tennis.venues(country_code);

-- -- 5. Competitors
-- CREATE TABLE tennis.competitors (
--     competitor_id  VARCHAR(50) PRIMARY KEY,
--     name           VARCHAR(150) NOT NULL,
--     country        VARCHAR(100),
--     country_code   CHAR(3),
--     abbreviation   VARCHAR(20)
-- );

-- -- 6. Competitor Rankings
-- CREATE TABLE tennis.competitor_rankings (
--     rank_id              SERIAL PRIMARY KEY,
--     rank                 INTEGER NOT NULL,
--     movement             INTEGER,
--     points               INTEGER,
--     competitions_played  INTEGER,
--     competitor_id        VARCHAR(50) NOT NULL REFERENCES tennis.competitors(competitor_id)
-- );

-- CREATE INDEX idx_rankings_rank       ON tennis.competitor_rankings(rank);
-- CREATE INDEX idx_rankings_competitor ON tennis.competitor_rankings(competitor_id);
-- CREATE INDEX idx_rankings_points     ON tennis.competitor_rankings(points);

-- -- 1. Basic counts
-- SELECT 'categories' AS table_name, COUNT(*) FROM tennis.categories
-- UNION ALL
-- SELECT 'competitions', COUNT(*) FROM tennis.competitions
-- UNION ALL
-- SELECT 'complexes', COUNT(*) FROM tennis.complexes
-- UNION ALL
-- SELECT 'venues', COUNT(*) FROM tennis.venues
-- UNION ALL
-- SELECT 'competitors', COUNT(*) FROM tennis.competitors
-- UNION ALL
-- SELECT 'competitor_rankings', COUNT(*) FROM tennis.competitor_rankings;

-- -- 2. Sample competitions with category
-- SELECT c.competition_name, cat.category_name, c.type, c.gender
-- FROM tennis.competitions c
-- JOIN tennis.categories cat ON cat.category_id = c.category_id
-- LIMIT 10;

-- 3. Top 10 ranked competitors
SELECT co.name, r.rank, r.points, r.movement, co.country
FROM tennis.competitor_rankings r
JOIN tennis.competitors co ON co.competitor_id = r.competitor_id
ORDER BY r.rank
LIMIT 10;
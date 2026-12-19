-- CareLedger BigQuery GIS + Vector Search DDL
-- Dataset: `${PROJECT_ID}.${DATASET}` (default: careledger)
-- Joins USAspending.gov federal child welfare awards + HHS AFCARS outcomes +
-- CDC SVI / SAMHSA spatial health gaps + HHS FFPSA Clearinghouse Vector Index.

CREATE TABLE IF NOT EXISTS `${PROJECT_ID}.${DATASET}.state_child_welfare_audit` (
  state_code STRING NOT NULL,
  state_name STRING NOT NULL,
  region STRING NOT NULL,
  lat FLOAT64 NOT NULL,
  lon FLOAT64 NOT NULL,
  centroid GEOGRAPHY,
  foster_care_population INT64 NOT NULL,
  rate_per_1000_children FLOAT64 NOT NULL,
  title_ive_foster_usd FLOAT64 NOT NULL,
  title_ivb_prevention_usd FLOAT64 NOT NULL,
  chafee_etv_usd FLOAT64 NOT NULL,
  kingap_usd FLOAT64 NOT NULL,
  total_federal_usd FLOAT64 NOT NULL,
  est_state_local_usd FLOAT64 NOT NULL,
  total_system_spend_usd FLOAT64 NOT NULL,
  spend_per_child_usd FLOAT64 NOT NULL,
  congregate_care_pct FLOAT64 NOT NULL,
  kinship_placement_pct FLOAT64 NOT NULL,
  placement_moves_per_1000_days FLOAT64 NOT NULL,
  aging_out_annual INT64 NOT NULL,
  ffpsa_prevention_claim_pct FLOAT64 NOT NULL,
  unclaimed_ffpsa_est_usd FLOAT64 NOT NULL,
  dollar_to_stability_gap_score FLOAT64 NOT NULL,
  court_oversight_case STRING,
  data_quality_note STRING,
  data_source STRING NOT NULL,
  fiscal_year INT64 NOT NULL
);

CREATE TABLE IF NOT EXISTS `${PROJECT_ID}.${DATASET}.county_gis_hotspots` (
  county_fips STRING NOT NULL,
  county_name STRING NOT NULL,
  state_code STRING NOT NULL,
  region STRING NOT NULL,
  lat FLOAT64 NOT NULL,
  lon FLOAT64 NOT NULL,
  location GEOGRAPHY,
  foster_care_children INT64 NOT NULL,
  cdc_svi_score FLOAT64 NOT NULL,
  samhsa_clinics_per_100k FLOAT64 NOT NULL,
  foster_bed_deficit INT64 NOT NULL,
  congregate_care_pct FLOAT64 NOT NULL,
  kinship_pct FLOAT64 NOT NULL,
  school_disruption_pct FLOAT64 NOT NULL,
  hotel_office_stays_risk STRING NOT NULL,
  rural_flag BOOL NOT NULL,
  priority_score FLOAT64 NOT NULL,
  key_gap_summary STRING NOT NULL
);

CREATE TABLE IF NOT EXISTS `${PROJECT_ID}.${DATASET}.care_providers_gis` (
  provider_id STRING NOT NULL,
  name STRING NOT NULL,
  category STRING NOT NULL, -- kinship_navigator | behavioral_health | hud_fyi_housing | ilp_youth
  state_code STRING NOT NULL,
  county_name STRING NOT NULL,
  city STRING NOT NULL,
  lat FLOAT64 NOT NULL,
  lon FLOAT64 NOT NULL,
  location GEOGRAPHY,
  funding_streams STRING NOT NULL,
  accepts_medicaid BOOL NOT NULL,
  phone STRING NOT NULL,
  services_summary STRING NOT NULL
);

CREATE TABLE IF NOT EXISTS `${PROJECT_ID}.${DATASET}.ffpsa_clearinghouse_and_policies` (
  doc_id STRING NOT NULL,
  title STRING NOT NULL,
  doc_type STRING NOT NULL, -- ffpsa_program | federal_funding_stream | state_policy
  domain STRING NOT NULL,   -- mental_health | substance_use | in_home_parenting | kinship | aging_out | housing | court_reform
  clearinghouse_rating STRING NOT NULL, -- Well-Supported | Supported | Promising | Federal Statute | State Policy
  federal_match_pct FLOAT64 NOT NULL,
  est_annual_cost_per_child_usd FLOAT64 NOT NULL,
  assistance_listing STRING,
  state_scope STRING NOT NULL, -- US or 2-letter state code
  summary STRING NOT NULL,
  eligibility_rules STRING NOT NULL,
  citation STRING NOT NULL,
  embedding ARRAY<FLOAT64>
);

-- Example BigQuery GIS spatial join: counties with severe behavioral-health & kinship deficits
-- paired with nearest SAMHSA / Kinship Navigator providers within 80 km.
CREATE OR REPLACE VIEW `${PROJECT_ID}.${DATASET}.v_county_provider_proximity` AS
SELECT
  c.county_fips,
  c.county_name,
  c.state_code,
  c.priority_score,
  c.cdc_svi_score,
  c.foster_bed_deficit,
  p.name AS nearest_provider_name,
  p.category AS provider_category,
  ROUND(ST_DISTANCE(c.location, p.location) / 1000.0, 1) AS distance_km
FROM `${PROJECT_ID}.${DATASET}.county_gis_hotspots` c
LEFT JOIN `${PROJECT_ID}.${DATASET}.care_providers_gis` p
  ON ST_DWITHIN(c.location, p.location, 80000);

-- Example BigQuery Vector Search index (create once embeddings are populated via ML.GENERATE_EMBEDDING):
-- CREATE VECTOR INDEX IF NOT EXISTS ffpsa_policy_vec_idx
-- ON `${PROJECT_ID}.${DATASET}.ffpsa_clearinghouse_and_policies`(embedding)
-- OPTIONS(index_type = 'IVF', distance_type = 'COSINE');

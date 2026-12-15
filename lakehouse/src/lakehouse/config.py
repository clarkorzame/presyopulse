"""Names used across notebooks. Change CATALOG/SCHEMA to match your workspace."""
CATALOG = "workspace"
SCHEMA = "ph_economic"

BRONZE = f"{CATALOG}.{SCHEMA}.bronze_food_prices"
SILVER = f"{CATALOG}.{SCHEMA}.silver_food_prices"
QUARANTINE = f"{CATALOG}.{SCHEMA}.silver_food_prices_rejected"
GOLD_MONTHLY = f"{CATALOG}.{SCHEMA}.gold_monthly_prices"
GOLD_GAP = f"{CATALOG}.{SCHEMA}.gold_regional_price_gap"

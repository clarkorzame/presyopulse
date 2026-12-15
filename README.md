# PresyoPulse: Philippine Food Price Data Platform
![CI](https://github.com/clarkorzame/presyopulse/actions/workflows/ci.yml/badge.svg)

An end-to-end data platform on public Philippine food price data (WFP / Humanitarian Data Exchange).

Part | What it is | Stack |


| [lakehouse/](lakehouse/) | Palengke Lakehouse: incremental bronze/silver/gold pipeline | Databricks, PySpark, Delta Lake, Auto Loader |

| [warehouse/](warehouse/) | Sari-Sari Star Schema: star schema with SCD Type 2 | Snowflake, dbt, SQL |

Each folder has its own README with architecture, design decisions and run steps.

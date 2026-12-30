# Rock County housing pipeline

Install: `pip install -r requirements.txt`

Add your API keys to `local_secrets.py`, or set the `CENSUS_API_KEY` and `HUD_API_TOKEN` environment variables. `.env` is not loaded automatically.

Run from this folder:

| Command | Does | Log file |
|---|---|---|
| `python run_pipeline.py` | ingest, then report | `pipeline.log` |
| `python run_ingest.py` | ingest only (accepts the original flags) | `ingestion.log` |
| `python run_report.py` or `python build_report.py` | report only | `report_generation.log` |
| `python run_schema_dump.py` | schema dump | none |

Logs are written to the project data folder set in `pipeline_config.py`.

`legacy_tables/` holds the original table code, one file per table. `table_construction/` is empty, ready for your own modules.

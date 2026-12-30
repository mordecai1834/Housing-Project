from ingest.main import main as run_ingest_main
from report.main import main as run_report_main
from logging_setup import configure_logging
from pipeline_config import PROJECT_DIR


def run():
    configure_logging(PROJECT_DIR / "pipeline.log")
    run_ingest_main()
    run_report_main()


if __name__ == "__main__":
    run()

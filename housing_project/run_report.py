from report.main import main
from logging_setup import configure_logging
from pipeline_config import PROJECT_DIR


def run():
    configure_logging(PROJECT_DIR / "report_generation.log")
    main()


if __name__ == "__main__":
    run()

import logging


def setup_logging() -> None:
    # TODO(M2): structured JSON logging
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

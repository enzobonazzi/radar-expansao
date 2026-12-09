"""CLI principal para rodar o pipeline completo do Radar de Expansão."""

from __future__ import annotations

import argparse
import logging
import sys

from src.config import get_settings
from src.db import get_engine, init_database
from src.ingestao.run_bronze import run_bronze_ingestion
from src.transformacao.run_gold import run_gold_transformation
from src.transformacao.run_silver import run_silver_transformation


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Pipeline Medallion (Bronze -> Silver -> Gold) do Radar de Expansão PetViva."
    )
    parser.add_argument(
        "--init-db",
        action="store_true",
        help="Cria os schemas e tabelas (sql/*.sql) no Supabase antes de rodar o pipeline.",
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Busca apenas períodos/datas novos ainda não presentes na camada Bronze.",
    )
    parser.add_argument(
        "--only",
        choices=["all", "bronze", "silver", "gold"],
        default="all",
        help="Executa todas as camadas ou apenas uma camada específica.",
    )
    return parser.parse_args()


def main() -> int:
    configure_logging()
    args = parse_args()
    settings = get_settings()
    engine = get_engine(settings.database_url)

    if args.init_db:
        init_database(engine)

    if args.only in ("all", "bronze"):
        run_bronze_ingestion(engine, settings, incremental=args.incremental)

    if args.only in ("all", "silver"):
        run_silver_transformation(engine)

    if args.only in ("all", "gold"):
        run_gold_transformation(engine)

    logging.getLogger(__name__).info("Pipeline finalizado com sucesso.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

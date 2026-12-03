"""Catálogo Iceberg (SQLite local) con los datos en s3://datalake/lakehouse/."""
import os
from pathlib import Path

from dotenv import load_dotenv
from pyiceberg.catalog.sql import SqlCatalog

load_dotenv()

catalogo = SqlCatalog(
    "itaca_catalog",
    **{
        "uri": f"sqlite:///{Path(__file__).resolve().parent / 'catalogo.db'}",
        "warehouse": "s3://datalake/lakehouse/",
        "s3.endpoint": "http://localhost:9000",
        "s3.access-key-id": "admin",
        "s3.secret-access-key": os.getenv("MINIO_PASSWORD"),
    },
)

catalogo.create_namespace_if_not_exists("itaca")

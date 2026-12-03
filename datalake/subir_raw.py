"""Sube la zona raw de P1 (ITACA) al Data Lake: data/raw/<AAAA-AA>/<tabla>_<fecha>.json
-> s3://datalake/raw/itaca/<tabla>/anyo=<AAAA-AA>/<tabla>_<fecha>.json"""
import os
from pathlib import Path

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from dotenv import load_dotenv

BUCKET = "datalake"
PREFIJO = "raw/itaca"
DATA_RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

load_dotenv()
s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="admin",
    aws_secret_access_key=os.getenv("MINIO_PASSWORD"),
    config=Config(signature_version="s3v4"),
    region_name="us-east-1",
)


def existe(clave):
    try:
        s3.head_object(Bucket=BUCKET, Key=clave)
        return True
    except ClientError:
        return False


subidos = omitidos = 0
for fichero in sorted(DATA_RAW.glob("*/*.json")):
    anyo = fichero.parent.name                  # 2025-26
    tabla = fichero.stem.rsplit("_", 1)[0]      # alumnos_2026-10-28 -> alumnos
    clave = f"{PREFIJO}/{tabla}/anyo={anyo}/{fichero.name}"
    if existe(clave):                           # raw no se sobrescribe
        omitidos += 1
        continue
    s3.upload_file(str(fichero), BUCKET, clave)
    print("subido", clave)
    subidos += 1

print(f"Subidos: {subidos} · ya existían: {omitidos}")

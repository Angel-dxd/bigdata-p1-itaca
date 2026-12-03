"""Genera la zona trusted de P1: JSON de raw -> Parquet, sin limpieza (eso es del Bloque 4).
s3://datalake/raw/itaca/<tabla>/anyo=X/<tabla>_<fecha>.json  (la más reciente)
-> s3://datalake/trusted/itaca/<tabla>/anyo=X/<tabla>.parquet"""
import io
import json
import os

import boto3
import pandas as pd
from botocore.client import Config
from dotenv import load_dotenv

BUCKET = "datalake"
RAW = "raw/itaca/"
TRUSTED = "trusted/itaca"

load_dotenv()
s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="admin",
    aws_secret_access_key=os.getenv("MINIO_PASSWORD"),
    config=Config(signature_version="s3v4"),
    region_name="us-east-1",
)

# Agrupar los JSON de raw por (tabla, anyo) y quedarse con el de fecha más reciente
ultimos = {}
for pagina in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=RAW):
    for obj in pagina.get("Contents", []):
        tabla, particion, nombre = obj["Key"][len(RAW):].split("/")
        clave = (tabla, particion)              # ("alumnos", "anyo=2025-26")
        if clave not in ultimos or nombre > ultimos[clave][1]:
            ultimos[clave] = (obj["Key"], nombre, obj["Size"])

total_json = total_parquet = 0
for (tabla, particion), (clave_raw, nombre, tam_json) in sorted(ultimos.items()):
    registros = json.loads(s3.get_object(Bucket=BUCKET, Key=clave_raw)["Body"].read())
    df = pd.DataFrame(registros)               # sin tipar ni limpiar: todo se queda como texto

    buffer = io.BytesIO()
    df.to_parquet(buffer, index=False)         # pyarrow, compresión snappy por defecto
    clave_trusted = f"{TRUSTED}/{tabla}/{particion}/{tabla}.parquet"
    s3.put_object(Bucket=BUCKET, Key=clave_trusted, Body=buffer.getvalue())

    total_json += tam_json
    total_parquet += buffer.tell()
    print(f"{clave_trusted}: {len(df)} filas · {tam_json/1024:.0f} KB JSON -> {buffer.tell()/1024:.0f} KB Parquet")

print(f"\nTOTAL: {total_json/1024**2:.1f} MB JSON -> {total_parquet/1024**2:.1f} MB Parquet "
      f"({100*total_parquet/total_json:.0f} %)")

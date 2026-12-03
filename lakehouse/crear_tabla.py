"""Crea itaca.calificaciones (Iceberg) desde trusted/itaca/calificaciones/anyo=2025-26."""
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from pyarrow import fs

from catalogo import catalogo

if catalogo.table_exists("itaca.calificaciones"):
    raise SystemExit("La tabla ya existe: no se vuelve a cargar para no duplicar filas.")

# Leer el Parquet de trusted directamente de MinIO
props = catalogo.properties
s3 = fs.S3FileSystem(endpoint_override=props["s3.endpoint"], access_key=props["s3.access-key-id"],
                     secret_key=props["s3.secret-access-key"], scheme="http")
datos = pq.read_table("datalake/trusted/itaca/calificaciones/anyo=2025-26/calificaciones.parquet", filesystem=s3)

# Única transformación: Nota de texto a número
i = datos.schema.get_field_index("Nota")
datos = datos.set_column(i, "Nota", pc.cast(datos["Nota"], pa.float64()))

tabla = catalogo.create_table("itaca.calificaciones", schema=datos.schema)
tabla.append(datos)
print(f"Tabla creada con {len(datos)} registros. Snapshot inicial: {tabla.current_snapshot().snapshot_id}")

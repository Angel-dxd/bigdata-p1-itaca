"""Añade la columna 'revisada' a itaca.calificaciones sin reescribir los datos."""
import time

from pyiceberg.types import BooleanType

from catalogo import catalogo

tabla = catalogo.load_table("itaca.calificaciones")

inicio = time.perf_counter()
with tabla.update_schema() as actualizacion:
    actualizacion.add_column("revisada", field_type=BooleanType(), required=False)
print(f"Esquema actualizado en {time.perf_counter() - inicio:.2f} s:")
print(tabla.schema())

# Los registros existentes tienen 'revisada' a null
df = tabla.scan(limit=3).to_pandas()
print(df)

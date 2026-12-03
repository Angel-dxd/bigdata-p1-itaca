"""Simula la corrección de una nota tras una reclamación (upsert): 8 -> 9."""
import pyarrow as pa

from catalogo import catalogo

tabla = catalogo.load_table("itaca.calificaciones")

# Alumno real (NIA anonimizado) con un 8 en la 1ª evaluación de 2025-26
correccion = pa.table({
    "Anyo": ["2025"],
    "NIA": ["867dc5ba44"],
    "Curso": ["3306170521"],
    "Modulo": ["028100"],
    "Nota": [9.0],          # nota corregida (antes 8.0)
    "Evaluacion": ["01"],
})

# upsert: actualiza si existe una fila con la misma combinación de claves, inserta si no
resultado = tabla.upsert(correccion, join_cols=["Anyo", "NIA", "Curso", "Modulo", "Evaluacion"])

print(f"Filas actualizadas: {resultado.rows_updated} · insertadas: {resultado.rows_inserted}")
print("Corrección aplicada. Nuevo snapshot:", tabla.current_snapshot().snapshot_id)

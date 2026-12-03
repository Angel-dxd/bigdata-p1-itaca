"""Lista los snapshots de itaca.calificaciones y compara la nota antes/después (time travel)."""
from catalogo import catalogo

NIA, MODULO, EVALUACION = "867dc5ba44", "028100", "01"
COLS = ["NIA", "Modulo", "Evaluacion", "Nota"]


def nota(df):
    return df[(df["NIA"] == NIA) & (df["Modulo"] == MODULO) & (df["Evaluacion"] == EVALUACION)][COLS]


tabla = catalogo.load_table("itaca.calificaciones")

# Listar todos los snapshots de la tabla
for snap in tabla.history():
    print(snap)

# Consultar el estado de la tabla ANTES de la corrección
snapshot_inicial = tabla.history()[0].snapshot_id
df_antes = tabla.scan(snapshot_id=snapshot_inicial).to_pandas()
print("\nNota antes de la corrección:")
print(nota(df_antes).to_string(index=False))

# Consultar el estado ACTUAL (tras la corrección)
df_ahora = tabla.scan().to_pandas()
print("\nNota actual:")
print(nota(df_ahora).to_string(index=False))

# Proyecto 1 · Analítica académica ITACA (origen XML)

## Descripción y objetivo

Construir un dashboard de análisis académico en Power BI a partir de datos reales de la plataforma ITACA de la Conselleria de Educación, extraídos como ficheros XML.

## Arquitectura

```mermaid
graph LR
    A[ITACA - exportación XML] --> B[Ingesta - ingesta_itaca_xml.py]
    B --> C[Zona raw - data/raw/]
    C --> D[Almacenamiento]
    D --> E[Procesamiento]
    E --> F[Visualización - Power BI]
```

## Fuentes de datos

**Origen:** exportación XML de ITACA (CIPFP Mislata, código 46019660), un directorio por curso
escolar en `data/exportaciones/Analisis_Academico/<AAAA-AA>/` (2021-22 a 2025-26).

**Mecanismo de acceso:** ficheros XML exportados manualmente desde ITACA. Cada fichero tiene un
nodo raíz `<centro curso="AAAA">` (de donde sale el `Anyo`), un nodo contenedor y un elemento por
registro con los datos como atributos. No requiere credenciales.

| Tabla | Fichero | Campos disponibles |
|---|---|---|
| Alumnos | `alumnos.xml` | NIA, curso, grupo, turno, ensenanza, linea, modalidad, repite, estado_matricula |
| Cursos | `cursos.xml` | codigo, nombre_cas, nombre_val, abreviatura, padre |
| Calificaciones | `calificaciones.xml` | alumno (NIA), curso, contenido (módulo), nota_numerica, evaluacion, tipo_nota |
| Contenidos | `contenidos.xml` | codigo, nombre_cas, nombre_val, curso |

**Frecuencia de actualización esperada:** una exportación completa por curso escolar, con
reexportaciones al cierre de cada evaluación para actualizar las calificaciones.

## Bitácora de prácticas

### Bloque 1

#### P1 — Ingesta de datos ITACA (XML)

**Proceso seguido**

1. Lectura de los XML de cada curso escolar con `xml.etree.ElementTree`.
2. Extracción de los campos del modelo; el `Anyo` se toma del nodo raíz.
3. Anonimización del NIA en Alumnos y Calificaciones antes de guardar.
4. Guardado en `data/raw/<AAAA-AA>/<tabla>_<fecha>.json`.
5. Verificación manual de los JSON: ausencia de NIA reales y coherencia de claves entre tablas.

**Resultado**

![Log de ejecución](docs/img/p1_log.png)
![Contenido de data/raw](docs/img/p1_raw.png)

**Decisiones tomadas**

- **Anonimización del NIA:** hash SHA-256 truncado a 10 caracteres. Se calcula una sola vez por
  NIA y se reutiliza en todas las tablas, para poder seguir cruzando Alumnos y Calificaciones.
- **Campos vacíos:** ITACA los marca con un espacio; se guardan como `null`.
- **Datos fuera de Git:** `data/exportaciones/` y `data/raw/` están en `.gitignore`.

### Bloque 3

#### P6 — Despliegue de MinIO (Data Lake)

El Data Lake ya está desplegado: el servicio `minio` está en `docker-compose.yml` (API en el
puerto 9000, consola web en el 9001) con el volumen persistente `minio-data`, y el bucket
`datalake` está creado. La contraseña (`MINIO_PASSWORD`) está en `.env`, fuera de Git.
El acceso desde Python se comprueba con `datalake/verificar_conexion.py` (boto3).

![Consola de MinIO con el bucket datalake](docs/img/minio_datalake.png)

**Decisiones tomadas**

- **Imagen `pgsty/minio` en lugar de `minio/minio`:** la imagen oficial ya no está en Docker Hub
  ni en quay. `pgsty/minio` es un fork comunitario que se sigue manteniendo, compatible con `mc`
  y con boto3, y conserva la consola completa (buckets, usuarios y políticas).
- **Un único MinIO para P1 y P4:** el servicio se levanta desde este compose y los dos
  proyectos usan el mismo bucket `datalake`, cada uno con su propio prefijo.

#### P7 — Data Lake del Proyecto 1

**Zona raw.** `datalake/subir_raw.py` sube los JSON de `data/raw/` a
`raw/itaca/<tabla>/anyo=<AAAA-AA>/` sin sobrescribir: si la clave ya existe se omite.
Se conservan las dos ingestas (22/10 y 28/10), es decir, 2 JSON por tabla y curso: 40 objetos.

**Zona trusted.** `datalake/generar_trusted.py` toma, por cada tabla y curso, el JSON más
reciente de raw y lo guarda en `trusted/itaca/<tabla>/anyo=<AAAA-AA>/<tabla>.parquet`
(20 objetos). Solo cambia el formato: no se limpian duplicados ni nulos ni se tipan
columnas, que es trabajo de Spark en el Bloque 4.

**Árbol de zonas y particiones**

```
datalake/
├─ raw/
│  ├─ itaca/{alumnos,calificaciones,contenidos,cursos}/anyo={2021-22..2025-26}/<tabla>_AAAA-MM-DD.json
│  └─ urbano/...                                     ← Proyecto 4
└─ trusted/
   └─ itaca/{alumnos,calificaciones,contenidos,cursos}/anyo={2021-22..2025-26}/<tabla>.parquet
```

![mc tree del Data Lake](docs/img/Captura%20de%20pantalla%202026-12-03%20a%20las%2018.27.58.png)
![Final de trusted y particiones por fecha de espiras](docs/img/Captura%20de%20pantalla%202026-12-03%20a%20las%2018.28.18.png)

**Clave de particionado: `anyo` (no `fecha`).** Los datos de ITACA se organizan y consultan
por curso académico: matrícula, notas y contenidos de un curso. Con `anyo=`, cada curso es
una partición y Spark lee solo los cursos que se piden. Una partición por fecha de ingesta
no tendría sentido aquí: se ingesta pocas veces y cada ingesta trae cursos completos. En P4,
en cambio, llegan capturas continuas varias veces al día, y por eso se particiona por `fecha=`.

**Tamaño raw (JSON) frente a trusted (Parquet).** Se compara cada Parquet con el JSON del
que se generó (la ingesta del 28/10):

| Tabla | JSON (raw) | Parquet (trusted) | Reducción |
|---|---|---|---|
| alumnos | 847,5 KiB | 112,1 KiB | −86,8 % (7,6×) |
| calificaciones | 14,6 MiB | 330,4 KiB | −97,8 % (45,3×) |
| contenidos | 224,3 KiB | 39,1 KiB | −82,6 % (5,7×) |
| cursos | 64,9 KiB | 29,2 KiB | −55,1 % (2,2×) |
| **Total** | **15,7 MiB** | **510,8 KiB** | **−96,8 % (31,5×)** |

Parquet guarda los datos por columnas y comprimidos (snappy), y en JSON cada registro
repite los nombres de todos los campos. La diferencia crece con el número de filas, por
eso `calificaciones`, la tabla más grande, es la que más se reduce. Con las dos ingestas,
raw ocupa 32 MiB en total.

#### P8 — Lakehouse con Iceberg

La tabla `calificaciones` de 2025-26 (zona trusted) se ha convertido en la tabla Iceberg
`itaca.calificaciones` con `pyiceberg`: catálogo SQL en SQLite (`lakehouse/catalogo.db`, fuera
de Git) y datos en `s3://datalake/lakehouse/`. Scripts en `lakehouse/`.

**Historial de snapshots**

| Snapshot | Operación |
|---|---|
| `415741144291632434` | Carga inicial: 25 944 registros (`crear_tabla.py`) |
| `9128660291639675880` | Upsert, paso 1: borra la fila con la nota antigua |
| `861328853292849891` | Upsert, paso 2: escribe la fila con la nota corregida |

La corrección (alumno `867dc5ba44`, módulo `028100`, 1ª evaluación) pasa de **8.0 a 9.0**, y el
time travel al snapshot inicial sigue devolviendo el 8.0:

![Time travel antes/después](docs/img/p8_time_travel.png)

Después se añadió la columna `revisada` (booleana) en 0,05 s sin reescribir los datos; los
registros existentes la tienen a `null`.

**Decisiones tomadas**

- `Nota` pasa de texto a `double` al crear la tabla; el resto de columnas se mantiene como en trusted.
- Clave del upsert: `Anyo`, `NIA`, `Curso`, `Modulo`, `Evaluacion`.

**Reflexión: ¿y solo con Parquet?**

Parquet es inmutable: para cambiar una nota habría que leer el fichero entero (25 944 filas),
modificarlo y reescribirlo. La versión anterior se perdería, salvo que se guardaran copias a mano
(`calificaciones_v1.parquet`, `_v2`…) y un registro propio de quién cambió qué y cuándo. Tampoco
habría protección si dos procesos escriben a la vez, y añadir una columna obligaría a reescribir
todos los ficheros. Iceberg resuelve las tres cosas con metadatos: cada cambio es un snapshot
consultable, el upsert solo toca los ficheros afectados y el esquema evoluciona sin mover los datos.

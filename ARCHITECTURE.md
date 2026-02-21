# Arquitectura — Carga Datos OPT

Pipeline de validación e ingesta de archivos ASC (pedimentos aduanales) hacia Supabase/PostgreSQL.  
Repositorio: [github.com/guzmandam/aduana-carga-datos](https://github.com/guzmandam/aduana-carga-datos)

---

## Stack Tecnológico

| Capa | Tecnología | Versión mínima |
|------|-----------|----------------|
| Lenguaje principal | Python | 3.13 |
| Gestor de paquetes | uv | latest |
| Procesamiento de datos | pandas | 3.0.0 |
| Configuración | PyYAML | 6.0.3 |
| Variables de entorno | python-dotenv | 1.2.1 |
| CLI / salida en consola | rich | 14.3.2 |
| Base de datos destino | Supabase (PostgreSQL) | 2.28.0 |
| Web viewer de reportes | Flask | 3.1.3 |
| Configuración declarativa | JSON + YAML | — |

---

## Estructura del Proyecto

```
carga-datos-opt/
├── config/
│   ├── pipeline_config.yaml        # Modos de error, salida, carga
│   └── validation_rules.yaml       # Reglas de negocio habilitadas/deshabilitadas
├── db/
│   ├── schema.sql                  # DDL PostgreSQL (25 tablas asc_*)
│   ├── migrations/
│   │   └── 001_initial_schema.sql
│   ├── schemas/
│   │   ├── registry.json           # Registry declarativo (tablas, columnas, FKs, catálogos)
│   │   ├── registry_loader.py
│   │   └── registry_models.py
│   └── supabase_conn.py            # Cliente Supabase
├── parsers/
│   └── asc_parser.py               # Parser ASC (encoding: latin-1 → utf-8 fallback)
├── validators/
│   ├── structural.py               # Validación de columnas, tipos, nulabilidad
│   ├── referential.py              # Validación de FKs entre tablas
│   ├── business.py                 # Reglas de negocio
│   ├── normalizers.py              # Normalización de datos
│   └── models.py                   # Modelos de reporte de validación
├── orchestrator/
│   ├── pipeline.py                 # Orquestación principal (fases 1–6)
│   └── models.py                   # PipelineResult, PipelineMetrics
├── loaders/
│   ├── supabase_loader.py          # Carga a Supabase con orden topológico por FKs
│   ├── table_mapper.py             # Mapeo file_id → nombre de tabla
│   └── models.py
├── reports/
│   ├── report_generator.py         # Reporte consolidado (JSON + HTML)
│   ├── business_report.py          # Reporte de negocio
│   └── referential_report.py       # Reporte referencial
├── utils/
│   └── cleaners.py                 # Limpieza de datos
├── webapp/
│   ├── app.py                      # Flask — visualizador de reportes
│   ├── templates/
│   └── static/
├── tests/
├── data/
│   ├── example/                    # Archivos ASC de ejemplo
│   └── ingestion/                  # Directorio de ingesta activa
├── logs/
├── run_pipeline.py                 # Entry point CLI principal
├── run_report_viewer.py            # Entry point Flask viewer
├── clear_supabase.py               # Utilidad de limpieza en Supabase
├── exceptions.py                   # Excepciones personalizadas
└── pyproject.toml                  # Dependencias del proyecto
```

---

## Base de Datos

**Motor:** PostgreSQL a través de Supabase  
**Schema:** `public`  
**Total de tablas:** 25 tablas `asc_*` + 1 tabla de log

| Tabla raíz | Descripción |
|------------|-------------|
| `asc_501` | Pedimento general (Patente, Pedimento, SeccionAduanera) — tabla raíz |
| `asc_502–512` | Datos complementarios del pedimento |
| `asc_520` | Destinatario |
| `asc_551–558` | Fracciones arancelarias y detalle |
| `asc_701–702` | Operaciones adicionales |
| `carga_log` | Log de ejecuciones del pipeline |

**Características del esquema:**
- Llaves primarias compuestas en la mayoría de tablas
- Relaciones de FK padre→hijo declaradas en `db/schemas/registry.json`
- El orden de carga se determina por sort topológico del grafo de FKs

**Variables de entorno requeridas:**

| Variable | Descripción |
|----------|-------------|
| `SUPABASE_URL` | URL del proyecto Supabase |
| `SUPABASE_SERVICE_ROLE_KEY` | Clave de servicio |
| `SUPABASE_SCHEMA` | Schema destino (default: `public`) |
| `SUPABASE_LOAD_MODE` | `insert` o `upsert` |
| `SUPABASE_BATCH_SIZE` | Tamaño del lote (default: 1000) |
| `SUPABASE_DRY_RUN` | `true`/`false` — simulación sin escritura |
| `SUPABASE_TIMEOUT_SECONDS` | Timeout de conexión |

---

## Flujo del Pipeline (6 Fases)

```mermaid
flowchart TD
    A[🗂️ Archivos ASC\ndata/example/] --> B

    subgraph Pipeline["Pipeline de Validación (6 Fases)"]
        B[Fase 1\nRegistry Declarativo\ndb/schemas/registry.json] --> C
        C[Fase 2\nParser + Validación\nEstructural\nparsers/] --> D
        D[Fase 3\nValidación\nReferencial\nvalidators/referential.py] --> E
        E[Fase 4\nValidación de\nNegocio\nvalidators/business.py] --> F
        F[Fase 5\nOrquestador + CLI +\nReporte Consolidado\norchestrator/ + run_pipeline.py]
    end

    F -->|success=true| G[Fase 6\nLoader → Supabase\nasc_FILE_ID\nloaders/]
    F -->|success=false ❌| H[🚫 Ingesta\nAbortada]

    G --> I[(Supabase\nPostgreSQL)]

    F --> J[📄 Reporte JSON\nreports/validation_report_consolidated.json]
    F --> K[🌐 Reporte HTML\nreports/validation_report_consolidated.html]

    style H fill:#ff4444,color:#fff
    style G fill:#22c55e,color:#fff
    style I fill:#3b82f6,color:#fff
```

| Fase | Módulo | Descripción |
|------|--------|-------------|
| 1 — Registry | `db/schemas/registry.json` | Schema declarativo: tablas, columnas, tipos, FKs, catálogos |
| 2 — Structural | `parsers/asc_parser.py`, `validators/structural.py` | Parsing ASC, validación de columnas, tipos y nulabilidad |
| 3 — Referential | `validators/referential.py` | Validación de integridad referencial entre archivos |
| 4 — Business | `validators/business.py` | Reglas de negocio configurables (ver sección de reglas) |
| 5 — Orchestrator | `orchestrator/pipeline.py`, `run_pipeline.py` | Orquestación, CLI, generación de reportes |
| 6 — Loader | `loaders/supabase_loader.py` | Carga a Supabase (solo si fases 2–4 pasan sin errores) |

> La Fase 6 se ejecuta únicamente si `success=true`. Con `stop_on_business_error: true`, cualquier error de negocio bloquea la carga.

---

## Configuración

### `config/pipeline_config.yaml`

```yaml
error_handling:
  mode: strict                      # strict: falla rápido | permissive: acumula errores
  stop_on_structural_error: true
  stop_on_referential_error: true
  stop_on_business_error: true      # ← bloquea la ingesta si hay errores de negocio

output:
  report_format: both               # json | html | both
  report_dir: reports
  log_dir: logs

parsing:
  expected_root_file_id: "501"      # El archivo 501 es la raíz obligatoria

load:
  enabled: false                    # Habilitar para activar la Fase 6
  mode: upsert                      # insert | upsert
  batch_size: 1000
  dry_run: false
  schema: public
```

### `config/validation_rules.yaml`

```yaml
rules:
  non_negative:
    enabled: true
    severity: error         # Columnas Valor*, Cantidad*, Importe*, Total*, PesoBruto* ≥ 0

  sequence_min_one:
    enabled: true
    severity: error         # Columnas Secuencia* ≥ 1

  catalog_values:
    enabled: false
    severity: warning       # Validación contra catálogos del registry (deshabilitada)

  date_consistency:
    enabled: true
    severity: error         # Fechas parseables como date/datetime

  date_future:
    enabled: true
    severity: warning       # Alerta si la fecha es futura

  duplicates_pk:
    enabled: true
    severity: error         # Detecta PKs duplicadas por tabla

  duplicates_505_factura:
    enabled: true
    severity: warning       # Duplicados específicos en tabla 505

  patente_format:
    enabled: true
    severity: error         # Patente debe ser numérico de 4 dígitos

  sat_import_requires_valor_dolares:
    enabled: true
    severity: warning       # Documentos de importación requieren ValorDolares

  normalization:
    enabled: true
    severity: warning       # Normalización de nombres de contribuyentes y entidades

  normalize_special_characters:
    enabled: true
    severity: warning       # Normalización de caracteres especiales
```

---

## Reglas de Negocio (validators/business.py)

| Regla | Columnas afectadas | Severidad | Descripción |
|-------|--------------------|-----------|-------------|
| `non_negative` | `Valor*`, `Cantidad*`, `Importe*`, `Total*`, `PesoBruto*` | error | Valores numéricos no negativos |
| `sequence_min_one` | `Secuencia*` | error | Secuencias deben ser ≥ 1 |
| `catalog_values` | Columnas con catálogo en registry | warning | Valor dentro del catálogo permitido |
| `date_consistency` | Columnas tipo date/datetime | error | Fecha parseable |
| `date_future` | Columnas tipo date/datetime | warning | Alerta en fechas futuras |
| `duplicates_pk` | PK compuesta por tabla | error | Sin duplicados de PK |
| `duplicates_505_factura` | `asc_505.NumeroFactura` | warning | Duplicados de factura |
| `patente_format` | `Patente` | error | 4 dígitos numéricos |
| `sat_import_requires_valor_dolares` | `ValorDolares` | warning | Requerido en importaciones |
| `normalization` | `NombreContribuyente`, entidades | warning | Forma canónica (p. ej. S.A. DE C.V.) |
| `normalize_special_characters` | Campos de texto | warning | Caracteres especiales estándar |

---

## CLI — Opciones del Pipeline

```bash
uv run python run_pipeline.py [opciones]

Opciones:
  --input-dir PATH          Directorio con archivos ASC (default: data/example)
  --config PATH             Ruta a pipeline_config.yaml
  --business-config PATH    Ruta a validation_rules.yaml
  --no-business-rules       Omite la fase de validación de negocio
  --output-dir PATH         Directorio de salida para reportes
  --mode {strict,permissive} Sobreescribe el modo de manejo de errores
  --load-to-db              Activa la Fase 6 (carga a Supabase)
  --load-mode {insert,upsert} Modo de carga
  --batch-size INT          Tamaño del lote de inserción
  --dry-run-load            Simula la carga sin escribir en BD
  --json                    Salida JSON cruda (sin formato rich)
```

**Ejemplos:**

```bash
# Validación básica
uv run python run_pipeline.py --input-dir data/example

# Validación + carga en modo dry-run
uv run python run_pipeline.py \
  --input-dir data/example \
  --load-to-db --dry-run-load \
  --load-mode upsert --batch-size 500

# Modo permissive — acumula todos los errores sin detener
uv run python run_pipeline.py --input-dir data/example --mode permissive

# Visualizador web de reportes
uv run python run_report_viewer.py
```

---

## Excepciones Personalizadas

| Excepción | Fase que la lanza |
|-----------|-------------------|
| `SchemaNotFoundError` | Fase 1 — Registry |
| `ParseError` | Fase 2 — Parser |
| `StructuralValidationError` | Fase 2 — Structural |
| `ReferentialIntegrityError` | Fase 3 — Referential |
| `BusinessValidationError` | Fase 4 — Business |

---

## Salidas del Pipeline

| Salida | Ruta | Descripción |
|--------|------|-------------|
| Reporte JSON | `reports/validation_report_consolidated.json` | Datos completos para integración programática |
| Reporte HTML | `reports/validation_report_consolidated.html` | Reporte visual con tablas de violaciones |
| Log de ejecución | `logs/` | Logs del pipeline |
| Web viewer | `http://localhost:5000` | Flask app para explorar reportes |

---

## Dashboard — Último Run del Pipeline

> Run ejecutado el **2026-02-20 23:54:58** — modo `permissive`

### Resumen Ejecutivo

| Métrica | Valor | Estado |
|---------|-------|--------|
| Resultado | FAILED | ✖ |
| Duración | 1.57 s | — |
| Archivos procesados | 23 | ✔ |
| Total de filas procesadas | 3,088 | — |
| Errores estructurales | 0 | ✔ |
| Errores referenciales | 0 | ✔ |
| **Errores de negocio** | **119** | **✖** |
| Warnings de negocio | 126 | ⚠ |
| Ingesta a Supabase | No ejecutada | ✖ |

### Archivos Procesados

`501` `502` `503` `504` `505` `506` `507` `508` `509` `510` `511` `512` `520` `551` `552` `553` `554` `555` `556` `557` `558` `701` `702`

### Filas Procesadas por Archivo

| Archivo | Tabla | Filas |
|---------|-------|------:|
| 501 | `asc_501` | 29 |
| 502 | `asc_502` | 25 |
| 503 | `asc_503` | 15 |
| 504 | `asc_504` | 23 |
| 505 | `asc_505` | 97 |
| 506 | `asc_506` | 58 |
| 507 | `asc_507` | 91 |
| 508 | `asc_508` | 0 |
| 509 | `asc_509` | 87 |
| 510 | `asc_510` | 87 |
| 511 | `asc_511` | 192 |
| 512 | `asc_512` | 0 |
| 520 | `asc_520` | 4 |
| 551 | `asc_551` | 626 |
| 552 | `asc_552` | 0 |
| 553 | `asc_553` | 30 |
| 554 | `asc_554` | 273 |
| 555 | `asc_555` | 0 |
| 556 | `asc_556` | 129 |
| 557 | `asc_557` | 129 |
| 558 | `asc_558` | 1,207 |
| 701 | `asc_701` | 3 |
| 702 | `asc_702` | 3 |
| **Total** | | **3,088** |

### Distribución de Errores

```
asc_554  ████████████████████████████████████████████████████  62 errores  (52.1%)
asc_505  ████████████████████████████████████████████████      57 errores  (47.9%)
```

**Causa:** Todos los 119 errores son de tipo `duplicates_pk` — llaves primarias compuestas duplicadas.

| Archivo | Tabla | Regla | PK Compuesta | Filas totales | Filas con error | % afectado |
|---------|-------|-------|--------------|:---:|:---:|:---:|
| 505 | `asc_505` | `duplicates_pk` | `Patente, Pedimento, SeccionAduanera, NumeroFactura` | 97 | 57 | 58.8% |
| 554 | `asc_554` | `duplicates_pk` | `Patente, Pedimento, SeccionAduanera, Fraccion, SecuenciaFraccion, ClaveCaso` | 273 | 62 | 22.7% |

### Warnings (no bloquean la ingesta)

| Regla | Archivo | Tabla | Cantidad | Descripción |
|-------|---------|-------|:--------:|-------------|
| `normalize_contribuyente_name` | 501 | `asc_501` | 126 | `"PELIKAN MEXICO S.A DE C.V"` → `"PELIKAN MEXICO, S.A. DE C.V."` |

### Causa del Fallo

La configuración `stop_on_business_error: true` en `pipeline_config.yaml` hace que los 119 errores `duplicates_pk` bloqueen la Fase 6 de carga. Adicionalmente, `load.enabled: false` deshabilita completamente la ingesta independientemente del resultado de validación.

### Acciones Recomendadas

1. **Archivo 505** — Deduplicar filas con la misma combinación `(Patente, Pedimento, SeccionAduanera, NumeroFactura)`. Con 57/97 filas afectadas el archivo parece contener el pedimento repetido en bloques.
2. **Archivo 554** — Deduplicar filas con la misma combinación de 6 campos de PK. Los duplicados indican registros de fracciones/casos literalmente repetidos en el fuente.
3. **Nombre del contribuyente** — Estandarizar `"PELIKAN MEXICO S.A DE C.V"` → `"PELIKAN MEXICO, S.A. DE C.V."` en los archivos fuente para eliminar los 126 warnings del archivo 501.
4. **Habilitar carga** — Una vez corregidos los datos fuente: activar `load.enabled: true` en `pipeline_config.yaml`.

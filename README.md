# Carga Datos OPT

Pipeline de validacion ASC por fases (1-6):

- Fase 1: registry declarativo de esquemas
- Fase 2: parser y validacion estructural
- Fase 3: validacion referencial
- Fase 4: validacion de negocio
- Fase 5: orquestador + CLI + reporte consolidado
- Fase 6: loader a Supabase (`asc_<file_id>`)

## Ejecutar pipeline

```bash
uv run python run_pipeline.py --input-dir data/example
```

## Ejecutar pipeline + loader (dry-run)

```bash
uv run python run_pipeline.py \
  --input-dir data/example \
  --load-to-db \
  --dry-run-load \
  --load-mode upsert \
  --batch-size 500
```

## Variables de entorno Supabase (Fase 6)

- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `SUPABASE_PUBLISHABLE_KEY` (opcional para usos no-load)
- `SUPABASE_SCHEMA` (default `public`)
- `SUPABASE_LOAD_MODE` (`insert` o `upsert`)
- `SUPABASE_BATCH_SIZE` (default `1000`)
- `SUPABASE_DRY_RUN` (`true`/`false`)
- `SUPABASE_TIMEOUT_SECONDS` (opcional)

## Opciones CLI

```bash
uv run python run_pipeline.py \
  --input-dir data/example \
  --config config/pipeline_config.yaml \
  --business-config config/validation_rules.yaml \
  --mode permissive \
  --output-dir reports
```

## Salidas esperadas

- `reports/validation_report_consolidated.json`
- `reports/validation_report_consolidated.html`
- logs en `logs/`

## Dashboard de visualización de reportes de ejecución del pipeline

<img src="assets/report_viewer_ss.png" alt="Dashboard del pipeline" width="750">

*Ejemplo de dashboard generado tras la ejecución del pipeline con reporte consolidado. Acceso vía CLI usando el comando sugerido al final de la ejecución.*

```bash
uv run run_report_viewer.py
```
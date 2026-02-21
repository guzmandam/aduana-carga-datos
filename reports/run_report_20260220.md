# Reporte de Ingesta — Run 2026-02-20

**Fecha del run:** 2026-02-20 23:54:58  
**Resultado:** `FAILED` — `success=False`  
**Duración:** 1.57 segundos  
**Modo de validación:** `permissive`  
**Código fuente:** [github.com/guzmandam/aduana-carga-datos](https://github.com/guzmandam/aduana-carga-datos)

---

## Stack Tecnológico

| Capa | Tecnología | Versión mínima |
|------|-----------|----------------|
| Lenguaje | Python | 3.13 |
| Gestor de paquetes | uv | latest |
| Procesamiento de datos | pandas | 3.0.0 |
| Configuración | PyYAML | 6.0.3 |
| Variables de entorno | python-dotenv | 1.2.1 |
| CLI / output | rich | 14.3.2 |
| Base de datos destino | Supabase (PostgreSQL) | 2.28.0 |
| Web viewer (reportes) | Flask | 3.1.3 |

---

## Arquitectura del Pipeline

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
    style G fill:#aaa,color:#fff,stroke-dasharray: 5 5
    style I fill:#aaa,color:#fff,stroke-dasharray: 5 5
```

> La ingesta a Supabase (Fase 6) se ejecuta únicamente si todas las fases anteriores pasan sin errores. La configuración `stop_on_business_error: true` en `pipeline_config.yaml` hace que cualquier error de negocio bloquee la carga.

---

## Resumen del Run

| Métrica | Valor |
|---------|-------|
| Archivos procesados | 23 |
| Total de filas procesadas | 3,088 |
| Errores estructurales | 0 |
| Errores referenciales | 0 |
| **Errores de negocio** | **119** |
| Warnings de negocio | 126 |
| **Ingesta completada** | **No** |

### Archivos procesados

`501`, `502`, `503`, `504`, `505`, `506`, `507`, `508`, `509`, `510`, `511`, `512`, `520`, `551`, `552`, `553`, `554`, `555`, `556`, `557`, `558`, `701`, `702`

---

## Causa del Fallo — Errores Encontrados

Todos los 119 errores son de tipo `duplicates_pk` (regla de negocio configurada con `severity: error` en `validation_rules.yaml`). Se detectaron llaves primarias duplicadas en dos archivos:

### Archivo 505 — 57 errores

**Tabla:** `asc_505`  
**Regla:** `duplicates_pk`  
**Llave primaria compuesta:** `[Patente, Pedimento, SeccionAduanera, NumeroFactura]`  
**Total de filas en el archivo:** 97  
**Filas con duplicado:** 57 (≈58.8% del archivo)

Las duplicaciones están dispersas a lo largo de todo el archivo, desde la fila 2 hasta la 97. Esto sugiere que el archivo `505` contiene múltiples registros que repiten la misma combinación de patente + pedimento + aduana + número de factura.

**Muestra de filas afectadas (row_line):**

| Grupo | Filas (row_line) |
|-------|-----------------|
| Bloque 1 | 2, 3, 5, 6, 8, 9, 12 |
| Bloque 2 | 14, 15, 16, 18, 19, 20, 23 |
| Bloque 3 | 24–32, 34–41 |
| Bloque 4 | 43–56, 60–68 |
| Bloque 5 | 70–79, 82, 85–87, 90–97 |

---

### Archivo 554 — 62 errores

**Tabla:** `asc_554`  
**Regla:** `duplicates_pk`  
**Llave primaria compuesta:** `[Patente, Pedimento, SeccionAduanera, Fraccion, SecuenciaFraccion, ClaveCaso]`  
**Total de filas en el archivo:** 273  
**Filas con duplicado:** 62 (≈22.7% del archivo)

Las duplicaciones en `554` están distribuidas a lo largo de todo el archivo con mayor espaciado entre grupos, alcanzando hasta la fila 274. La llave es de 6 campos, lo que indica que los registros duplicados comparten exactamente la misma combinación de fracción arancelaria, secuencia y clave de caso dentro del mismo pedimento.

**Muestra de filas afectadas (row_line):**

| Grupo | Filas (row_line) |
|-------|-----------------|
| Inicio | 5, 6, 10, 12, 22, 26 |
| Medio-bajo | 31, 41, 43, 47, 48, 52 |
| Medio | 61, 62, 69, 72, 75, 86 |
| Medio-alto | 91, 93, 109, 125, 141, 160 |
| Final | 172–175, 179, 183, 185, 188, 197, 201–210, 220, 224, 230, 239, 244, 254, 263–274 |

---

## Distribución de Errores por Archivo

```
Archivo 505 ████████████████████████████████████████████ 57 errores (47.9%)
Archivo 554 ███████████████████████████████████████████████████ 62 errores (52.1%)
```

---

## Warnings Adicionales (no bloquean la ingesta)

Se detectaron 126 warnings de negocio, todos de tipo `normalize_contribuyente_name` en el archivo `501`. El valor `"PELIKAN MEXICO S.A DE C.V"` se normaliza a la forma canónica `"PELIKAN MEXICO, S.A. DE C.V."`. Estos warnings no impiden la ingesta pero indican que el nombre del contribuyente en los archivos fuente no sigue el formato estándar.

---

## Configuración Activa al Momento del Run

```yaml
# pipeline_config.yaml
error_handling:
  mode: strict
  stop_on_structural_error: true
  stop_on_referential_error: true
  stop_on_business_error: true   # ← causa del bloqueo

load:
  enabled: false   # ← carga a DB desactivada por config
  mode: upsert
  dry_run: false
```

> **Nota:** Adicionalmente, `load.enabled: false` en la configuración deshabilita completamente la Fase 6 de carga. Para que la ingesta proceda sería necesario: (1) corregir los duplicados en los archivos fuente, y (2) habilitar `load.enabled: true`.

---

## Acciones Recomendadas

1. **Archivo 505:** Revisar y deduplicar registros con la misma combinación `(Patente, Pedimento, SeccionAduanera, NumeroFactura)`. Con 57 de 97 filas afectadas, es probable que el archivo fuente contenga el pedimento completo repetido en bloques.

2. **Archivo 554:** Revisar y deduplicar registros con la misma combinación `(Patente, Pedimento, SeccionAduanera, Fraccion, SecuenciaFraccion, ClaveCaso)`. Al ser una PK de 6 columnas, los duplicados indican registros de casos/fracciones literalmente repetidos en el archivo fuente.

3. **Estandarización del nombre del contribuyente:** Corregir el valor `"PELIKAN MEXICO S.A DE C.V"` → `"PELIKAN MEXICO, S.A. DE C.V."` en los archivos fuente para eliminar los 126 warnings de normalización del archivo `501`.

4. **Habilitar carga:** Una vez corregidos los datos fuente, activar `load.enabled: true` en `pipeline_config.yaml` para que la Fase 6 ejecute la ingesta a Supabase.

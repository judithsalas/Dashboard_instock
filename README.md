# Dashboard IED UE-27 · Stock recibido

Dashboard interactivo en Streamlit para explorar el stock de inversión
extranjera directa (IED) recibido por los 27 países de la UE.

## Estructura

```
dashboard_instock/
├── app.py                 # Dashboard principal (streamlit run app.py)
├── prepare_data.py        # Pre-procesa los xlsx → data/instock.parquet
├── requirements.txt
├── data/
│   ├── instock.parquet            # Datos tidy listos para el dashboard
│   └── procesed_instock/          # Plantillas xlsx por país (fuente)
│       ├── plantilla_Austria_instock.xlsx
│       ├── …
│       └── plantilla_UE27_instock.xlsx
└── .streamlit/
    └── config.toml        # Tema y opciones de servidor
```

## Instalación

```bash
# 1. Crear y activar un entorno virtual (opcional pero recomendado)
python -m venv venv
source venv/bin/activate          # macOS / Linux
# venv\Scripts\activate            # Windows PowerShell

# 2. Instalar dependencias
pip install -r requirements.txt
```

## Uso

```bash
# Lanzar el dashboard
streamlit run app.py
```

Se abre automáticamente en `http://localhost:8501`.

## Re-generar el parquet

Si actualizas las plantillas en `data/procesed_instock/`, regenera el
fichero tidy:

```bash
python prepare_data.py
```

El dashboard cachea automáticamente el parquet, así que la actualización
se refleja al recargar la página.

## Vistas del dashboard

1. **Vista por país** — KPIs principales, evolución temporal, composición
   regional del stock recibido y top-15 economías de origen.
2. **Comparativa entre países** — selecciona varios países y compara su
   evolución, ranking en el año seleccionado y mix regional.
3. **Calidad de datos** — heatmap de cobertura país × año y resumen del
   problema de comparabilidad de 2024.
4. **Tabla de datos** — vista tabular filtrable y descargable en CSV.

## Notas sobre los datos

- Los valores son **stock** (saldo acumulado) en millones de dólares USD.
- Fuente: UNCTAD WIR, hoja `instock` de cada país.
- **2024**: 12 de 27 estados aún no han publicado datos. El dashboard
  muestra avisos cuando se selecciona un país sin dato 2024 o cuando se
  selecciona el agregado UE-27 en ese año.
- Los valores agregados (World, Europe, European Union, …) incluyen tanto
  los publicados directamente por la fuente como los reconstruidos por
  suma jerárquica cuando el padre no traía dato propio.

"""
prepare_data.py
---------------
Convierte las 27 plantillas de país + agregado UE-27 en un único DataFrame
"tidy" guardado como Parquet. Esto permite que el dashboard cargue al
instante sin parsear los Excel cada vez.

Estructura del DataFrame resultante:
    country         País destino (Austria, ..., UE 27)
    economy         Economía origen del flujo (World, Germany, ...)
    level           Nivel de indentación (0=World, 4=país individual)
    year            Año (1995, 2000, 2003, 2005, 2008, 2010, 2015,
                    2019, 2020, 2022, 2024)
    value           Stock IED recibido (millones USD)
    development     Ancestro a nivel 1 (Developed economies / Emerging
                    economies / Unspecified)
    region          Ancestro a nivel 2 (Europe, Asia, Africa, ...)
    sub_region      Sub-región (European Union, Central Asia, ...)
    is_aggregate    True si la fila es un sub-total jerárquico
"""

from pathlib import Path
import pandas as pd
import openpyxl

YEARS_REF = [1995, 2000, 2003, 2005, 2008, 2010, 2015,
             2019, 2020, 2022, 2024]

ROOT = Path(__file__).parent
SRC_DIR = ROOT / "data" / "procesed_instock"
OUT_PARQUET = ROOT / "data" / "instock.parquet"


def parse_one_file(filepath: Path):
    """Devuelve una lista de registros tidy a partir de una plantilla."""
    # Nombre país a partir del fichero
    stem = filepath.stem  # plantilla_<País>_instock
    parts = stem.replace("plantilla_", "").rsplit("_", 1)
    country = parts[0]
    if country == "UE27":
        country = "UE 27"

    wb = openpyxl.load_workbook(filepath, data_only=True)
    ws = wb[wb.sheetnames[0]]

    # Localizar cabecera "Region"
    header_row = header_col = None
    for row in ws.iter_rows(min_row=1, max_row=10):
        for cell in row:
            if isinstance(cell.value, str) and "Region" in cell.value:
                header_row = cell.row
                header_col = cell.column
                break
        if header_row:
            break

    # Mapa año -> columna
    year_cols = {}
    for c in range(header_col + 1, ws.max_column + 1):
        v = ws.cell(row=header_row, column=c).value
        try:
            y = int(str(v).strip())
            if y in YEARS_REF:
                year_cols[y] = c
        except (TypeError, ValueError):
            pass

    # Recorrido con seguimiento de antepasados por nivel
    ancestors = {}     # nivel -> nombre
    rows_meta = []     # (idx_in_records, indent, name)
    records = []

    # Primera pasada: recolectar (sin marcar agregados aún)
    for r in range(header_row + 1, ws.max_row + 1):
        # Buscar nombre y nivel
        name = None
        indent = None
        for c in range(header_col, header_col + 5):
            v = ws.cell(row=r, column=c).value
            if isinstance(v, str) and v.strip():
                name = v.strip()
                indent = c - header_col
                break
        if not name:
            continue

        # Actualizar pila de antepasados
        ancestors[indent] = name
        for d in [k for k in ancestors if k > indent]:
            del ancestors[d]

        development = ancestors.get(1)
        region      = ancestors.get(2)
        sub_region  = ancestors.get(3) or ancestors.get(2)

        for y, c in year_cols.items():
            v = ws.cell(row=r, column=c).value
            if isinstance(v, (int, float)):
                records.append({
                    "country":     country,
                    "economy":     name,
                    "level":       indent,
                    "year":        int(y),
                    "value":       float(v),
                    "development": development,
                    "region":      region,
                    "sub_region":  sub_region,
                    "is_aggregate": False,  # se actualizará después
                })

    wb.close()
    return records


def detect_aggregates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Marca como agregados los nombres que aparecen como ancestros
    de otros (es decir, tienen al menos un descendiente con nivel mayor).
    """
    # Nombres que son ancestros: aparecen en columnas development / region / sub_region
    ancestors_set = set()
    ancestors_set.update(df["development"].dropna().unique())
    ancestors_set.update(df["region"].dropna().unique())
    ancestors_set.update(df["sub_region"].dropna().unique())

    df["is_aggregate"] = df["economy"].isin(ancestors_set) | (df["level"] <= 2)
    return df


def main():
    files = sorted(SRC_DIR.glob("*.xlsx"))
    if not files:
        raise SystemExit(
            f"No encontré ficheros .xlsx en {SRC_DIR}. Copia ahí "
            "las plantillas instock antes de ejecutar este script."
        )

    print(f"Procesando {len(files)} plantillas…")
    all_records = []
    for fp in files:
        rows = parse_one_file(fp)
        all_records.extend(rows)
        print(f"  {fp.name:<40} {len(rows):>6} registros")

    df = pd.DataFrame(all_records)
    df = detect_aggregates(df)

    OUT_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT_PARQUET, index=False)

    print(f"\nGuardado: {OUT_PARQUET}")
    print(f"Total filas: {len(df):,}")
    print(f"Países:      {df['country'].nunique()}")
    print(f"Años:        {sorted(df['year'].unique())}")


if __name__ == "__main__":
    main()

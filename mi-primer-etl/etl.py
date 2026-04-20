from pathlib import Path
import pandas as pd
import glob
import os
import sys

# Ruta base del proyecto: carpeta donde está etl.py
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

# Verificar que existen los archivos CSV descargados
archivos = glob.glob(str(DATA_DIR / "ecommerce_*.csv"))

if not archivos:
    print("❌ No se encontraron los archivos. Asegurate de descargarlos en la carpeta data/")
    print("   Deberías tener: ecommerce_orders.csv, ecommerce_customers.csv, etc.")
    sys.exit(1)
else:
    print(f"📂 Archivos encontrados: {len(archivos)}")
    for f in sorted(archivos):
        print(f"  - {os.path.basename(f)}")

# Cargar los CSVs principales
df_orders = pd.read_csv(DATA_DIR / "ecommerce_orders.csv")
df_order_items = pd.read_csv(DATA_DIR / "ecommerce_order_items.csv")
df_customers = pd.read_csv(DATA_DIR / "ecommerce_customers.csv")
df_products = pd.read_csv(DATA_DIR / "ecommerce_products.csv")

# Explorar
print(f"\n📈 Resumen:")
print(f"Orders: {len(df_orders)} filas, {len(df_orders.columns)} columnas")
print(f"Order Items: {len(df_order_items)} filas")
print(f"Customers: {len(df_customers)} filas")
print(f"Products: {len(df_products)} filas")

print("\n🔍 Primeras filas de orders:")
print(df_orders.head())

print("\n📋 Info de orders:")
df_orders.info()


# Ver nulos por columna
print("Nulos por columna:")
print(df_orders.isnull().sum())

# Eliminar filas con nulos en campos críticos reales de orders
df_orders_clean = df_orders.dropna(subset=['customer_id', 'order_date', 'total_amount']).copy()

# Rellenar campos opcionales
df_orders_clean['promotion_id'] = df_orders_clean['promotion_id'].fillna(0)
df_orders_clean['notes'] = df_orders_clean['notes'].fillna('Sin notas')

print(f"Filas antes: {len(df_orders)}, después: {len(df_orders_clean)}")

# Ver duplicados
duplicados = df_orders_clean.duplicated().sum()
print(f"Duplicados encontrados: {duplicados}")

# Ver duplicados por columna específica (ej: order_id debería ser único)
duplicados_id = df_orders_clean.duplicated(subset=['order_id']).sum()
print(f"Order IDs duplicados: {duplicados_id}")

# Eliminar duplicados
df_orders_clean = df_orders_clean.drop_duplicates()

# Si hay IDs duplicados, quedarse con el más reciente
df_orders_clean = df_orders_clean.sort_values('order_date').drop_duplicates(
    subset=['order_id'], 
    keep='last'
)

# Ver tipos actuales
# Ver tipos actuales
print(df_orders_clean.dtypes)

# Convertir fecha
df_orders_clean['order_date'] = pd.to_datetime(df_orders_clean['order_date'], errors='coerce')

# Convertir columnas numéricas reales de orders
df_orders_clean['subtotal'] = pd.to_numeric(df_orders_clean['subtotal'], errors='coerce')
df_orders_clean['discount_percent'] = pd.to_numeric(df_orders_clean['discount_percent'], errors='coerce')
df_orders_clean['shipping_cost'] = pd.to_numeric(df_orders_clean['shipping_cost'], errors='coerce')
df_orders_clean['tax_amount'] = pd.to_numeric(df_orders_clean['tax_amount'], errors='coerce')
df_orders_clean['total_amount'] = pd.to_numeric(df_orders_clean['total_amount'], errors='coerce')
df_orders_clean['promotion_id'] = pd.to_numeric(df_orders_clean['promotion_id'], errors='coerce')

# Verificar
print("\nTipos después de conversión:")
print(df_orders_clean.dtypes)

# PREGUNTA 1: Top 5 clientes por gasto total
# Agrupamos por customer_id y sumamos total_amount
ventas_cliente = df_orders_clean.groupby('customer_id').agg({
  'total_amount': 'sum',
  'order_id': 'count'
}).rename(columns={'total_amount': 'total_gastado', 'order_id': 'cantidad_ordenes'})
ventas_cliente = ventas_cliente.sort_values('total_gastado', ascending=False)
print("🏆 Top 5 clientes:")
print(ventas_cliente.head())

# PREGUNTA 2: Producto más vendido
# Primero unimos orders con order_items para tener quantity
# Agrupamos por product_id y sumamos quantity
productos_vendidos = df_order_items.groupby('product_id')['quantity'].sum().sort_values(ascending=False)
print(f"\n📦 Producto más vendido: ID {productos_vendidos.idxmax()} ({productos_vendidos.max()} unidades)")

# PREGUNTA 3: Evolución mensual de ventas
# Agrupamos por mes y sumamos total_amount
df_orders_clean['mes'] = df_orders_clean['order_date'].dt.to_period('M')
ventas_mes = df_orders_clean.groupby('mes')['total_amount'].sum().reset_index()
ventas_mes.columns = ['mes', 'total_ventas']
print("\n📈 Ventas por mes:")
print(ventas_mes)

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

# Crear carpeta output si no existe
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Guardar métricas en CSV
ventas_cliente.to_csv(OUTPUT_DIR / "ventas_por_cliente.csv", index=False)
ventas_mes.to_csv(OUTPUT_DIR / "ventas_por_mes.csv", index=False)

# Guardar datos limpios
df_orders_clean.to_csv(OUTPUT_DIR / "orders_clean.csv", index=False)

print(f"✅ Archivos CSV guardados en: {OUTPUT_DIR}")

# Guardar en Parquet
df_orders_clean.to_parquet('output/orders_clean.parquet', index=False)

# Comparar tamaños
csv_size = os.path.getsize('output/orders_clean.csv') / 1024
parquet_size = os.path.getsize('output/orders_clean.parquet') / 1024

print(f"Tamaño CSV: {csv_size:.1f} KB")
print(f"Tamaño Parquet: {parquet_size:.1f} KB")
print(f"Parquet es {csv_size/parquet_size:.1f}x más chico")

# Crear README.md

readme_content = """
# Mi Primer ETL con Python

## Descripción
Pipeline ETL que procesa datos de e-commerce para generar métricas de ventas.

## Cómo correr
```bash
pip install pandas pyarrow
python etl.py
```

## Decisiones de limpieza
- **Nulos**: Eliminé filas sin customer_id, product_id o total (campos críticos)
- **Duplicados**: Eliminé duplicados por order_id, quedándome con el más reciente
- **Tipos**: Convertí order_date a datetime, total y quantity a numérico

## Output
- `ventas_por_cliente.csv`: Total gastado y cantidad de órdenes por cliente
- `ventas_por_mes.csv`: Ventas totales por mes
- `orders_clean.parquet`: Dataset limpio en formato optimizado

## Autor
Sebastián Corrales G - 4/19/2026
"""

with open('README.md', 'w') as f:
    f.write(readme_content)

print("✅ README.md creado")
import pandas as pd
import numpy as np
from datetime import date, timedelta

np.random.seed(42)

# ── Date range ────────────────────────────────────────────────────────────────
START = date(2025, 1, 1)
END   = date(2026, 5, 8)
dates = pd.date_range(START, END, freq="D")

# ── Products catalogue ────────────────────────────────────────────────────────
PRODUCTS = [
    # (name, category, base_price, base_daily_units, reorder_point, stock)
    ("Funda iPhone 15 Pro MagSafe",      "Protección",  349, 6,  30, 87),
    ("Funda Samsung S24 Ultra Carbon",   "Protección",  299, 5,  25, 63),
    ("Mica Vidrio iPhone 15 Pro Max",    "Protección",  199, 8,  40, 112),
    ("Mica Privacidad Samsung S24",      "Protección",  229, 4,  20, 48),
    ("Funda MagSafe Wallet iPhone 14",   "Protección",  419, 3,  15, 34),
    ("Cargador USB-C 65W GaN",           "Carga",       549, 5,  25, 71),
    ("Cargador Inalámbrico 15W MagSafe", "Carga",       649, 4,  20, 52),
    ("Cable USB-C a USB-C 2m",           "Carga",       149, 9,  45, 130),
    ("Cable Lightning MFi 1m",           "Carga",       199, 7,  35, 94),
    ("Power Bank 20,000 mAh PD",         "Carga",       799, 3,  15, 28),
    ("Audífonos TWS ANC Pro",            "Audio",       899, 4,  20, 44),
    ("Audífonos Bluetooth Over-Ear",     "Audio",       749, 2,  10, 19),
    ("Earbuds Sport IPX7",               "Audio",       499, 3,  15, 37),
    ("Adaptador USB-C a 3.5mm",          "Audio",       179, 6,  30, 75),
    ("Soporte Magnético Auto",           "Accesorios",  279, 5,  25, 68),
    ("Soporte de Escritorio 360°",       "Accesorios",  349, 3,  15, 41),
    ("Popsocket MagSafe Anillo",         "Accesorios",  199, 7,  35, 99),
    ("Limpiador de Pantalla Kit",        "Accesorios",   99, 8,  40, 120),
    ("Memoria USB-C 128 GB",             "Accesorios",  449, 4,  20, 55),
    ("Smartwatch Band Serie 9 44mm",     "Accesorios",  249, 3,  15, 32),
]

product_df = pd.DataFrame(PRODUCTS, columns=[
    "producto", "categoria", "precio_base", "unidades_base",
    "punto_reorden", "stock_actual"
])

# ── Promotional periods ───────────────────────────────────────────────────────
PROMOS = [
    (date(2025,  1, 28), date(2025,  2,  2), "Hot Sale Enero",          0.15),
    (date(2025,  3, 14), date(2025,  3, 16), "Día TEC Weekend",         0.10),
    (date(2025,  4, 17), date(2025,  4, 20), "Semana Santa",            0.20),
    (date(2025,  5, 12), date(2025,  5, 17), "Día de las Madres",       0.25),
    (date(2025,  5, 26), date(2025,  6,  1), "Hot Sale 2025",           0.30),
    (date(2025,  7,  4), date(2025,  7,  6), "Regreso Vacaciones",      0.12),
    (date(2025,  7, 18), date(2025,  7, 20), "Viernes TEC",             0.10),
    (date(2025,  8, 22), date(2025,  8, 31), "Back to School",          0.18),
    (date(2025, 10, 31), date(2025, 11,  1), "Halloween Flash",         0.15),
    (date(2025, 11, 28), date(2025, 11, 30), "Black Friday 2025",       0.35),
    (date(2025, 12,  1), date(2025, 12,  7), "Cyber Week",              0.25),
    (date(2025, 12, 18), date(2025, 12, 23), "Navidad",                 0.20),
    (date(2025, 12, 26), date(2025, 12, 31), "Rebajas Fin de Año",      0.20),
    (date(2026,  1, 27), date(2026,  2,  2), "Hot Sale Enero 2026",     0.15),
    (date(2026,  2, 12), date(2026,  2, 14), "San Valentín",            0.18),
    (date(2026,  3, 21), date(2026,  3, 25), "Equinoccio Tech",         0.12),
    (date(2026,  4,  2), date(2026,  4,  5), "Semana Santa 2026",       0.22),
    (date(2026,  5,  4), date(2026,  5,  8), "Día de las Madres 2026",  0.28),
]

promo_df = pd.DataFrame(PROMOS, columns=[
    "inicio", "fin", "nombre", "descuento"
])

def promo_for_date(d):
    for _, row in promo_df.iterrows():
        if row["inicio"] <= d.date() <= row["fin"]:
            return row["nombre"], row["descuento"]
    return None, 0.0

# ── Seasonality & trend ───────────────────────────────────────────────────────
def seasonality(d):
    """Monthly multiplier simulating tourist / school seasons in Cancún."""
    m = d.month
    # High: Dec-Jan (holidays), May-Jun (hot sale + vacations), Jul-Aug (summer)
    mul = {1: 1.15, 2: 1.00, 3: 1.05, 4: 1.10,
           5: 1.25, 6: 1.20, 7: 1.18, 8: 1.12,
           9: 0.90, 10: 0.95, 11: 1.20, 12: 1.35}
    return mul.get(m, 1.0)

def weekday_boost(d):
    wd = d.dayofweek  # 0=Mon … 6=Sun
    return {0: 0.85, 1: 0.88, 2: 0.90, 3: 0.92,
            4: 1.05, 5: 1.20, 6: 1.10}.get(wd, 1.0)

# Growth trend: ~15 % annual uplift
def trend(d):
    days_from_start = (d.date() - START).days
    return 1.0 + 0.15 * (days_from_start / 365)

# ── Build daily transactions ──────────────────────────────────────────────────
records = []

for dt in dates:
    promo_name, discount = promo_for_date(dt)
    promo_boost = 1.0 + discount * 1.8  # promotions lift volume

    for _, prod in product_df.iterrows():
        base   = prod["unidades_base"]
        factor = (seasonality(dt) * weekday_boost(dt) *
                  trend(dt) * promo_boost)
        units  = max(0, int(np.random.poisson(base * factor)))
        if units == 0:
            continue

        price_sold = round(prod["precio_base"] * (1 - discount), 2)
        revenue    = round(price_sold * units, 2)

        records.append({
            "fecha":      dt,
            "producto":   prod["producto"],
            "categoria":  prod["categoria"],
            "unidades":   units,
            "precio_unitario": price_sold,
            "ingreso":    revenue,
            "promocion":  promo_name if promo_name else "Sin promoción",
            "descuento":  discount,
        })

sales_df = pd.DataFrame(records)
sales_df["fecha"] = pd.to_datetime(sales_df["fecha"])

# ── Pre-computed aggregations ─────────────────────────────────────────────────

# Daily totals
daily = (sales_df.groupby("fecha")
         .agg(ingreso=("ingreso", "sum"),
              unidades=("unidades", "sum"),
              transacciones=("producto", "count"))
         .reset_index())
daily["ticket_promedio"] = (daily["ingreso"] / daily["transacciones"]).round(2)

# Monthly totals
monthly = (sales_df.assign(mes=sales_df["fecha"].dt.to_period("M"))
           .groupby("mes")
           .agg(ingreso=("ingreso", "sum"),
                unidades=("unidades", "sum"),
                transacciones=("producto", "count"))
           .reset_index())
monthly["mes_str"] = monthly["mes"].astype(str)
monthly["ticket_promedio"] = (monthly["ingreso"] / monthly["transacciones"]).round(2)

# By product
by_product = (sales_df.groupby(["producto", "categoria"])
              .agg(ingreso=("ingreso", "sum"),
                   unidades=("unidades", "sum"))
              .reset_index()
              .sort_values("ingreso", ascending=False))

# By category
by_cat = (sales_df.groupby("categoria")
          .agg(ingreso=("ingreso", "sum"),
               unidades=("unidades", "sum"))
          .reset_index()
          .sort_values("ingreso", ascending=False))

# Promo impact
promo_impact = (sales_df.groupby("promocion")
                .agg(ingreso=("ingreso", "sum"),
                     unidades=("unidades", "sum"),
                     dias=("fecha", "nunique"))
                .reset_index())
promo_impact["ingreso_por_dia"] = (promo_impact["ingreso"] / promo_impact["dias"]).round(2)
promo_impact = promo_impact.sort_values("ingreso", ascending=False)

# Inventory snapshot (enrich with sales velocity)
velocity = (sales_df.groupby("producto")
            .agg(unidades_totales=("unidades", "sum"))
            .reset_index())
velocity["dias_periodo"] = (END - START).days + 1
velocity["velocidad_diaria"] = (velocity["unidades_totales"] / velocity["dias_periodo"]).round(2)

inventory = product_df.merge(velocity, on="producto", how="left")
inventory["dias_cobertura"] = (inventory["stock_actual"] / inventory["velocidad_diaria"].replace(0, np.nan)).round(1)
inventory["estado"] = inventory["dias_cobertura"].apply(
    lambda x: "Crítico" if x < 7 else ("Bajo" if x < 14 else ("Normal" if x < 45 else "Alto"))
)
inventory["rotacion_pct"] = (
    (inventory["unidades_totales"] / (inventory["stock_actual"] + inventory["unidades_totales"])) * 100
).round(1)

# ── KPI summary ───────────────────────────────────────────────────────────────
TOTAL_REVENUE    = round(sales_df["ingreso"].sum(), 2)
TOTAL_UNITS      = int(sales_df["unidades"].sum())
TOTAL_TRANS      = len(sales_df)
AVG_TICKET       = round(TOTAL_REVENUE / TOTAL_TRANS, 2)
BEST_MONTH_ROW   = monthly.loc[monthly["ingreso"].idxmax()]
BEST_MONTH       = str(BEST_MONTH_ROW["mes_str"])
BEST_MONTH_REV   = round(BEST_MONTH_ROW["ingreso"], 2)

# Last 30 days vs previous 30 days
cut_end   = pd.Timestamp(END)
cut_mid   = cut_end - pd.Timedelta(days=30)
cut_start = cut_mid  - pd.Timedelta(days=30)

rev_last30 = sales_df[sales_df["fecha"] > cut_mid]["ingreso"].sum()
rev_prev30 = sales_df[(sales_df["fecha"] > cut_start) & (sales_df["fecha"] <= cut_mid)]["ingreso"].sum()
GROWTH_30D = round((rev_last30 - rev_prev30) / rev_prev30 * 100, 1) if rev_prev30 else 0

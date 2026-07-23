
import services.indexes_builder as ib
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import contextily as cx

PATH = "bd/Реестр (1).xlsx"
MAIN_TYPE_OF_ACTIVITY = "Основной вид деятельности"
MEDIUM_ENTERPRISE = "Среднее предприятие"
SMALL_ENTERPRISE = "Малое предприятие"
TYPE = "Тип субъекта"
LEGAL_ENTITY = "Юридическое лицо"
CATEGORY = "Категория"
N_41 = "41.2"

df = pd.read_excel(PATH, header=2)

df = df[df[MAIN_TYPE_OF_ACTIVITY].astype(str).str.contains(N_41, na=False)]
df = df[df[TYPE] == LEGAL_ENTITY]
df = df[df[CATEGORY].isin([SMALL_ENTERPRISE, MEDIUM_ENTERPRISE])]

builder = ib.index_builder()
builder.fill_inns(df)
builder.build_index_by_income()
builder.build_index_by_percent()
slovar = builder.get_top_500()

percent = builder.count_by_percent

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

ax1.plot(percent.keys(), percent.values(), color='blue', marker='o', linestyle='none', markersize=4)
ax1.set_xlim(0, 100)
ax1.set_ylim(0, max(percent.values()) + 10)
ax1.set_title('График распределения по процентам', fontsize=1)
ax1.set_xlabel('Проценты', fontsize=12)
ax1.set_ylabel('Количество', fontsize=12)
ax1.grid(True, alpha=0.3)

companies_with_location = [comp for comp in slovar if comp.location is not None]

df_location = pd.DataFrame({
    'comp': [comp.name for comp in companies_with_location],
    'latitude': [comp.location.latitude for comp in companies_with_location],
    'longitude': [comp.location.longitude for comp in companies_with_location]
})

if df_location.empty:
    print("No locations for map")

gdf = gpd.GeoDataFrame(
    df_location, 
    geometry=gpd.points_from_xy(df_location.longitude, df_location.latitude), 
    crs="EPSG:4326"
)
gdf = gdf.to_crs(epsg=3857)

gdf.plot(ax=ax2, marker='o', color='red', markersize=30, alpha=0.7)
cx.add_basemap(ax2, crs=gdf.crs)

ax2.set_title('Расположение компаний на карте', fontsize=14)

plt.show()
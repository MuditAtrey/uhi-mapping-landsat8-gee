import ee
import geemap

# Initialise the Earth Engine API
ee.Initialize()
Map = geemap.Map()

# ── Area of Interest ────────────────────────────────────────────────────────
kanpur = (ee.FeatureCollection('FAO/GAUL/2015/level2')
          .filter(ee.Filter.eq('ADM1_NAME', 'Uttar Pradesh'))
          .filter(ee.Filter.eq('ADM2_NAME', 'Kanpur Nagar')))
aoi = kanpur.geometry()
Map.centerObject(aoi, 11)

# ── Landsat-8 OLI/TIRS Collection 2 Level 2 ─────────────────────────────────
image = (ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
         .filterBounds(aoi)
         .filterDate('2023-01-01', '2023-12-31')
         .filter(ee.Filter.lt('CLOUD_COVER', 10))
         .median())

# ── NDVI ─────────────────────────────────────────────────────────────────────
ndvi = image.normalizedDifference(['SR_B5', 'SR_B4']).rename('NDVI')

# ── NDBI ─────────────────────────────────────────────────────────────────────
ndbi = image.normalizedDifference(['SR_B6', 'SR_B5']).rename('NDBI')

# ── Land Surface Temperature (Level 2 scale + offset → Celsius) ──────────────
lst = (image.select('ST_B10')
       .multiply(0.00341802)
       .add(149.0)
       .subtract(273.15)
       .rename('LST_Celsius'))

# ── LST Classification ────────────────────────────────────────────────────────
lst_class = lst.expression(
    "(b('LST_Celsius') < 28) ? 1 : (b('LST_Celsius') < 35) ? 2 : 3"
).rename('LST_Class')

# ── UHI Zones ────────────────────────────────────────────────────────────────
uhi_zones = lst.gt(35).selfMask()

# ── Statistics ───────────────────────────────────────────────────────────────
lst_mean = lst.reduceRegion(
    reducer=ee.Reducer.mean(),
    geometry=aoi,
    scale=30,
    maxPixels=1e13
)
print('Mean LST (Celsius):', lst_mean.getInfo())

class_areas = (ee.Image.pixelArea()
               .addBands(lst_class)
               .reduceRegion(
                   reducer=ee.Reducer.sum().group(groupField=1, groupName='class'),
                   geometry=aoi,
                   scale=30,
                   maxPixels=1e13
               ))
print('LST Class Areas (sq m):', class_areas.getInfo())

# ── Visualisation ─────────────────────────────────────────────────────────────
Map.addLayer(lst.clip(aoi), {
    'min': 20, 'max': 45,
    'palette': ['#313695', '#74add1', '#ffffbf', '#f46d43', '#a50026']
}, 'LST Celsius 2023')

Map.addLayer(lst_class.clip(aoi), {
    'min': 1, 'max': 3,
    'palette': ['#2c7bb6', '#ffffbf', '#d7191c']
}, 'LST Classes')

Map.addLayer(uhi_zones.clip(aoi),
             {'palette': ['#d7191c']}, 'UHI Zones Above 35 C')

Map.addLayer(ndbi.clip(aoi), {
    'min': -0.5, 'max': 0.5,
    'palette': ['#1a9641', '#ffffbf', '#d7191c']
}, 'NDBI 2023')

Map.addLayer(kanpur.style(color='#000000', fillColor='00000000', width=1.5),
             {}, 'Kanpur Nagar Boundary')

# ── Export ───────────────────────────────────────────────────────────────────
geemap.ee_export_image_to_drive(
    lst.clip(aoi),
    description='Kanpur_LST_2023',
    folder='GEE_Exports',
    scale=30,
    region=aoi,
    maxPixels=1e13
)

geemap.ee_export_image_to_drive(
    lst_class.clip(aoi),
    description='Kanpur_LST_Class_2023',
    folder='GEE_Exports',
    scale=30,
    region=aoi,
    maxPixels=1e13
)

# Display the interactive map
Map

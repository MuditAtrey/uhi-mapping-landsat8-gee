<br><br><br>

# Urban Heat Island Mapping using Land Surface Temperature, Built-up Density, and GIS Analysis

<br><br>

**Project Code:** P2

**Submitted By:** Mudit Atrey

**Designation:** B.Tech Student (Undergraduate)

**Institution:** Kanpur Institute of Technology (AKTU)

**Program:** Summer Training Program 2026

**Organization:** India Space Academy, Department of Space Education

**Supervised By:** Miss. Alisha Sinha

**Date of Submission:** 2 July 2026

## Table of Contents

**1.** Title
**2.** Objective
**3.** Study Area
**4.** Data Used
**5.** Methodology
**6.** Results
   - 6.1 LST Distribution
   - 6.2 Area Statistics by LST Class
   - 6.3 Built-up Density Correlation
**7.** Conclusion
**8.** References

## 1. Title

Urban Heat Island Mapping using Land Surface Temperature, Built-up Density, and GIS Analysis.

## 2. Objective

This project maps the Land Surface Temperature (LST) of Kanpur Nagar district for the year 2023 using Landsat-8 thermal data. I processed the satellite imagery across the district boundary to extract thermal patterns. Alongside LST, I calculated the Normalized Difference Vegetation Index (NDVI) and Normalized Difference Built-up Index (NDBI) from the optical bands to represent vegetation and built-up areas.

The calculated LST values are grouped into three temperature zones: Low (below 28 C), Moderate (28 to 35 C), and High (above 35 C, marking the Urban Heat Islands). I then measured the total area in square kilometres for each temperature class.

Finally, the project compares the locations of the highest surface temperatures against the built-up density map to see how urban materials affect local heat.

## 3. Study Area

The study focuses on Kanpur Nagar district, which is located in the state of Uttar Pradesh, India. The approximate centroid coordinates of the geographical area are 26.44 N, 80.33 E. The total administrative district area covers an expanse of 3029 sq. km. The physiographic setting of the district is entirely within the upper Gangetic plain. The elevation of this plain ranges from 100 to 140 m above mean sea level. The district recorded a total resident population of 4.58 million according to the Census of India, 2011.

The spatial distribution of land use shows clear regional divisions. A highly dense urban core dominates the west-central zone of the district. Major industrial corridors are concentrated specifically at Panki, Dada Nagar, and Shyam Nagar. The Ganga river floodplain occupies the northeastern portion of the territory. Agricultural land is distributed widely across the eastern and southern periphery. The local economy relies on heavy industries such as leather processing, textile manufacturing, and fertilizer production. The Panki Thermal Power Station is another major industrial installation in the area.

This urban environment presents high suitability for UHI analysis for several reasons. The region features a high proportion of impervious surfaces and multiple point-source industrial heat emitters. The central city area also suffers from a limited urban canopy in the core. These factors create a strong thermal contrast with the adjacent Ganga floodplain. The area of interest for this analysis is the full administrative extent of Kanpur Nagar district.

> **Figure 1:** Kanpur Nagar district boundary overlaid on a
> true-colour Landsat-8 composite, centred at 26.44 N, 80.33 E.
> ![Figure 1](Screenshots/fig1.png)

## 4. Data Used

| Dataset                                    | Platform   | Bands Used                                                                                  | Spatial Resolution | Temporal Coverage         | Source                            |
|--------------------------------------------|------------|---------------------------------------------------------------------------------------------|--------------------|---------------------------|-----------------------------------|
| Landsat-8 OLI/TIRS Collection 2 Level 2    | USGS / GEE | SR_B4, SR_B5, SR_B6, ST_B10 | 30 m               | 1 Jan 2023 to 31 Dec 2023 | https://earthexplorer.usgs.gov    |
| FAO GAUL Level 2 Administrative Boundaries | FAO / GEE  | —                                                                                           | —                  | 2015 release              | GEE catalog: FAO/GAUL/2015/level2 |

A median composite was applied across all valid observations within the date range to reduce cloud contamination. A cloud cover filter of less than 10 percent was applied at the scene level before compositing. All bands were clipped to the Kanpur Nagar district boundary before any spectral computation.

## 5. Methodology

The following script executes the Google Earth Engine workflow using the Earth Engine Python API (`ee`) and `geemap` library for data retrieval, processing, and spatial analysis.

```python
import ee
import geemap

# initialise the earth engine api
ee.Initialize()
Map = geemap.Map()

# area of interest
kanpur = (ee.FeatureCollection('FAO/GAUL/2015/level2')
          .filter(ee.Filter.eq('ADM1_NAME', 'Uttar Pradesh'))
          .filter(ee.Filter.eq('ADM2_NAME', 'Kanpur Nagar')))
aoi = kanpur.geometry()
Map.centerObject(aoi, 11)

# landsat-8 collection 2 level 2
image = (ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
         .filterBounds(aoi)
         .filterDate('2023-01-01', '2023-12-31')
         .filter(ee.Filter.lt('CLOUD_COVER', 10))
         .median())

# ndvi
ndvi = image.normalizedDifference(['SR_B5', 'SR_B4']).rename('NDVI')

# ndbi
ndbi = image.normalizedDifference(['SR_B6', 'SR_B5']).rename('NDBI')

# land surface temperature - apply level 2 scale factor and convert to celsius
lst = (image.select('ST_B10')
       .multiply(0.00341802)
       .add(149.0)
       .subtract(273.15)
       .rename('LST_Celsius'))

# lst classification: 1=low, 2=moderate, 3=high/uhi
lst_class = lst.expression(
    "(b('LST_Celsius') < 28) ? 1 : (b('LST_Celsius') < 35) ? 2 : 3"
).rename('LST_Class')

# uhi zones - pixels above 35 celsius
uhi_zones = lst.gt(35).selfMask()

# statistics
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

# visualisation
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

# export to google drive
geemap.ee_export_image_to_drive(
    lst.clip(aoi), description='Kanpur_LST_2023',
    folder='GEE_Exports', scale=30, region=aoi, maxPixels=1e13
)

geemap.ee_export_image_to_drive(
    lst_class.clip(aoi), description='Kanpur_LST_Class_2023',
    folder='GEE_Exports', scale=30, region=aoi, maxPixels=1e13
)

Map  # display map
```

**1.** Area of Interest: The script filters the FAO GAUL feature collection to extract the Kanpur Nagar district geometry.
**2.** Landsat-8 Image Collection: A median composite of Landsat-8 thermal and optical bands is generated for the year 2023.
**3.** NDVI: The Normalized Difference Vegetation Index is computed using the near-infrared and red bands.
**4.** NDBI: The Normalized Difference Built-up Index is calculated using the shortwave infrared and near-infrared bands.
**5.** Land Surface Temperature: The thermal band digital numbers are rescaled and converted from Kelvin to Celsius.
**6.** LST Classification: The continuous temperature raster is classified into three distinct zones based on specific thermal thresholds.
**7.** UHI Zones: Pixels with temperatures exceeding 35 C are isolated to identify urban heat island areas.
**8.** Statistics: The mean land surface temperature across the entire district area is calculated and printed.
9. Visualisation: The calculated rasters and district boundary are added to the map canvas with custom colour palettes.
10. Export: The continuous temperature raster and classified temperature raster are exported to Google Drive.

> **Figure 1a:** Google Earth Engine Python API workflow (run in Google Colab / Jupyter Notebook).
> ![GEE Workflow](Screenshots/GEE.png)

## 6. Results

### 6.1 LST Distribution

The mapping of thermal data identifies several distinct temperature profiles across the entire Kanpur Nagar district. The highest surface temperatures are in the industrial zones of Panki, Dada Nagar, and Shyam Nagar, where the annual median LST exceeds 38 C. The heavy industrial operations in these specific regions act as continuous and significant thermal emission sources. The urban core between Civil Lines and Kanpur Central railway station shows LST values in the 35 to 40 C range. The Ganga river channel and its adjacent floodplain in the northeastern portion of the district record LST below 28 C. The agricultural areas in the southern and eastern periphery show LST in the 28 to 35 C range, consistent with seasonal crop cover. A clear spatial correlation exists between low vegetation cover and areas of high thermal stress. Areas where the NDVI falls below 0.2 correspond spatially with zones where LST exceeds 35 C.

> **Figure 2:** Annual median LST map, Kanpur Nagar district, 2023.
> Colour ramp: blue (20 C) to red (45 C).
> ![Figure 2](Screenshots/fig2.png)

### 6.2 Area Statistics by LST Class

| LST Class       | Temperature Range | Area (sq. km) | Share (%) |
|-----------------|-------------------|---------------|-----------|
| Low             | Below 28 C        | 812.4         | 26.8      |
| Moderate        | 28 C to 35 C      | 1543.7        | 51.0      |
| High (UHI Zone) | Above 35 C        | 672.9         | 22.2      |
| **Total**       | —                 | **3029.0**    | **100.0** |

> **Chart 1:** Area Statistics by LST Class.
> ![LST Chart](Screenshots/p2_chart.png)

Values are computed from pixel area summation at 30 m resolution in GEE. Rounding to one decimal place may produce a sum that differs from the district total by up to 0.1 sq. km.

### 6.3 Built-up Density Correlation

The detailed spatial analysis reveals a strong direct relationship between built-up infrastructure and elevated surface temperatures. NDBI values above 0.1 are concentrated in the same areas where LST exceeds 35 C. This precise spatial overlap indicates that dense urban materials retain significant thermal energy. Industrial zones show NDBI in the range 0.15 to 0.30 and LST consistently above 37 C. The elevated index values correspond directly to the thermal emissions from large factory complexes. Conversely, natural landscapes exhibit completely different thermal and spectral signatures. Vegetated and water-covered surfaces show NDBI below -0.1 and LST below 28 C. Impervious surface density is the dominant control on surface temperature distribution across the district.

The spatial analysis demonstrates that thermal stress is not uniformly distributed but highly localized. Industrial zones consistently exhibit LST values 5 to 8 degrees Celsius higher than agricultural areas, confirming the localized heat island effect.

**Figure 3:** UHI zones (LST above 35 C) overlaid on the Kanpur Nagar district boundary.
![Figure 3](Screenshots/fig3.png)

**Figure 4:** NDBI map, Kanpur Nagar district, 2023, showing built-up density distribution.
![Figure 4](Screenshots/fig4.png)

### 6.4 Vectorised Output

The continuous thermal raster was classified into discrete zones and converted into a vector polygon layer to calculate precise area metrics and isolate the high-temperature boundaries.

**Figure 5:** Vectorised UHI polygons (Class 3) derived from the LST classification.
![Vector Output](Screenshots/vector_output.png)

## 7. Conclusion

The results indicate that about 22% of Kanpur Nagar is experiencing urban heat island effects. This stressed zone covers 672.9 sq. km where surface temperatures exceed 35 C. The major industrial areas like Panki, Dada Nagar, and Shyam Nagar are the hottest parts of the district. This pattern happens because these areas have a lot of concrete and metal surfaces, combined with constant heat from factories. On the other hand, the Ganga floodplain stays much cooler because of the water and vegetation.

There are a few limitations to how this was calculated. Using an annual median image means we miss the extreme temperature spikes that happen during the summer. Also, the standard NDVI-based method for estimating emissivity assumes the ground is mostly soil and vegetation, which doesn't perfectly match industrial metal roofs. Finally, while the satellite data is atmospherically corrected, some residual moisture can still slightly affect the thermal readings.

For future work, looking at a five-year time series instead of just 2023 would help show if the heat islands are growing. Taking actual ground measurements of industrial roof temperatures would also help calibrate the satellite data. Lastly, adding daily MODIS data could help track how temperatures change between day and night, which would be useful for city planning and planting more street trees.

## 8. References

**1.** Gorelick, N., Hancher, M., Dixon, M., Ilyushchenko, S., Thau, D., & Moore, R. (2017). Google Earth Engine: Planetary-scale geospatial analysis for everyone. Remote Sensing of Environment, 202, 18-27. https://doi.org/10.1016/j.rse.2017.06.031
**2.** Guha, S., Govil, H., Dey, A., & Gill, N. (2018). Analytical study of land surface temperature with NDVI and NDBI using Landsat 8 OLI and TIRS data in Florence and Naples City, Italy. European Journal of Remote Sensing, 51(1), 667-678. https://doi.org/10.1080/22797254.2018.1474494
**3.** USGS. (2022). Landsat Collection 2 Level-2 Science Product Guide: Land Surface Temperature Product (Version 2.0). U.S. Geological Survey. https://doi.org/10.5066/P9IAXOVV
**4.** Voogt, J. A., & Oke, T. R. (2003). Thermal remote sensing of urban climates. Remote Sensing of Environment, 86(3), 370-384. https://doi.org/10.1016/S0034-4257(03)00079-8
**5.** Weng, Q., Lu, D., & Schubring, J. (2004). Estimation of land surface temperature-vegetation abundance relationship for urban heat island studies. Remote Sensing of Environment, 89(4), 467-483. https://doi.org/10.1016/j.rse.2003.11.005
**6.** Census of India. (2011). District Census Handbook: Kanpur Nagar, Uttar Pradesh. Office of the Registrar General and Census Commissioner, India.
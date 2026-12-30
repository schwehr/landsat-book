// Chapter 14: Google Earth Engine (GEE) Landsat Collection 2 Median Composite
//
// Script: code/gee/landsat_c2_composite.js
// Run in: Google Earth Engine Code Editor (https://code.earthengine.google.com/)
//         Initialize with your own registered noncommercial or commercial
//         Google Cloud project (placeholder: <YOUR_GCP_PROJECT>).
//
// Datasets:
//   - USGS Landsat 8 Level-2, Collection 2, Tier 1: LANDSAT/LC08/C02/T1_L2
//   - USGS Landsat 9 Level-2, Collection 2, Tier 1: LANDSAT/LC09/C02/T1_L2
//
// Official USGS Collection 2 Level-2 Scale Factors (LSDS-1619):
//   - Surface Reflectance (SR_B.*):  SR = DN * 0.0000275 - 0.2
//   - Surface Temperature (ST_B10):  ST [K] = DN * 0.00341802 + 149.0
//
// QA_PIXEL Bit Assignments (16-bit unsigned integer, LSDS-1618 / LSDS-1619):
//   - Bit 0 (1):   Fill
//   - Bit 1 (2):   Dilated Cloud
//   - Bit 2 (4):   Cirrus (high confidence; Landsat 8-9 only)
//   - Bit 3 (8):   Cloud
//   - Bit 4 (16):  Cloud Shadow
//   - Bit 5 (32):  Snow
//   - Bit 6 (64):  Clear (1 when Cloud and Dilated Cloud bits are 0)
//   - Bit 7 (128): Water
//
// Note: Contains no API keys, credentials, or embedded project secrets.

// ---------------------------------------------------------------------------
// 1. Define Area of Interest (AOI) and Temporal Window
// ---------------------------------------------------------------------------
// Bounding box around San Francisco Bay & Central Valley margin (WRS-2 P044/R034).
var aoi = ee.Geometry.Rectangle([-122.60, 37.30, -121.60, 38.10]);
var startDate = '2025-06-01';
var endDate = '2025-09-30';
var maxSceneCloudCover = 30; // Scene-level metadata pre-filter (%)

// Toggle to mask snow pixels as well (useful for growing-season vegetation).
var maskSnow = false;

// ---------------------------------------------------------------------------
// 2. Cloud/Shadow/Saturation Masking and Collection 2 Scale Factor Function
// ---------------------------------------------------------------------------
function maskAndScaleLandsatC2L2(image) {
  var qa = image.select('QA_PIXEL');
  var radsat = image.select('QA_RADSAT');

  // Bitmask for Fill (0), Dilated Cloud (1), Cirrus (2), Cloud (3), Shadow (4).
  var qaMaskBits = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4);
  if (maskSnow) {
    qaMaskBits = qaMaskBits | (1 << 5);
  }

  // Keep only pixels where none of the masked QA_PIXEL bits are set
  // and no optical/SWIR band is radiometrically saturated (QA_RADSAT == 0).
  var clearMask = qa.bitwiseAnd(qaMaskBits).eq(0);
  var unsaturatedMask = radsat.eq(0);

  // Apply official USGS Collection 2 Level-2 linear scale factors.
  var opticalBands = image.select('SR_B.')
    .multiply(0.0000275)
    .add(-0.2);
  var thermalBands = image.select('ST_B10')
    .multiply(0.00341802)
    .add(149.0);

  // Replace raw scaled-integer bands with physical units while retaining
  // image properties (e.g., system:time_start, LANDSAT_PRODUCT_ID).
  return image
    .addBands(opticalBands, null, true)
    .addBands(thermalBands, null, true)
    .updateMask(clearMask)
    .updateMask(unsaturatedMask)
    .copyProperties(image, image.propertyNames());
}

// ---------------------------------------------------------------------------
// 3. Load, Filter, Harmonize (Merge), and Composite L8 + L9 Collections
// ---------------------------------------------------------------------------
var l8 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .filterBounds(aoi)
  .filterDate(startDate, endDate)
  .filter(ee.Filter.lt('CLOUD_COVER', maxSceneCloudCover))
  .map(maskAndScaleLandsatC2L2);

var l9 = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2')
  .filterBounds(aoi)
  .filterDate(startDate, endDate)
  .filter(ee.Filter.lt('CLOUD_COVER', maxSceneCloudCover))
  .map(maskAndScaleLandsatC2L2);

// Landsat 8 OLI and Landsat 9 OLI-2 share identical SR_B1..SR_B7 and ST_B10
// band designations in Collection 2, yielding an ~8-day combined revisit cadence.
var merged = l8.merge(l9);

print('Filtered Landsat 8 scene count:', l8.size());
print('Filtered Landsat 9 scene count:', l9.size());
print('Merged L8 + L9 scene count:', merged.size());

// Pixel-wise temporal median suppresses residual unmasked cloud/shadow outliers.
var composite = merged.median().clip(aoi);

// Derive NDVI and Land Surface Temperature in degrees Celsius.
var ndvi = composite.normalizedDifference(['SR_B5', 'SR_B4']).rename('NDVI');
var stCelsius = composite.select('ST_B10').subtract(273.15).rename('ST_C');

// ---------------------------------------------------------------------------
// 4. Visualization Layers in the Code Editor Map
// ---------------------------------------------------------------------------
Map.centerObject(aoi, 9);

Map.addLayer(
  composite,
  {bands: ['SR_B4', 'SR_B3', 'SR_B2'], min: 0.02, max: 0.30, gamma: 1.2},
  'True Color Median (SR_B4/B3/B2)'
);

Map.addLayer(
  composite,
  {bands: ['SR_B5', 'SR_B4', 'SR_B3'], min: 0.02, max: 0.45},
  'False Color NIR (SR_B5/B4/B3)',
  false
);

Map.addLayer(
  ndvi,
  {min: -0.1, max: 0.8, palette: ['0c2c84', 'ffffcc', '41ab5d', '004529']},
  'NDVI',
  false
);

Map.addLayer(
  stCelsius,
  {min: 15, max: 45, palette: ['313695', 'abd9e9', 'ffffbf', 'fdae61', 'a50026']},
  'Surface Temperature (C)',
  false
);

// ---------------------------------------------------------------------------
// 5. Optional Export Template (Uncomment to Run as a Batch Task)
// ---------------------------------------------------------------------------
/*
Export.image.toDrive({
  image: composite.select(['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7']),
  description: 'landsat_c2_l8_l9_median_sf_2025',
  folder: 'landsat_book_exports',
  region: aoi,
  scale: 30,
  crs: 'EPSG:32610',
  maxPixels: 1e9,
  fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true}
});
*/

# External System & Documentation Audits (`BUGS.md`)

This file collects verified bugs, errata, internal contradictions, stale metadata, and missing content discovered while building *The Landsat Program* academic reference book:

- **Part I — [NASA GCMD Keyword System Audit](#part-i-nasa-gcmd-keyword-system-audit)** (KMS v25.5 / GKV web app; Stage 10)
- **Part II — [USGS Landsat 7, 8, and 9 Data Users Handbooks Audit](#part-ii-usgs-landsat-7-8-and-9-data-users-handbooks-audit)** (`LSDS-1927` v3.0, `LSDS-1574` v5.0, `LSDS-2082` v1.0; Stage 12 — **132 verified issues**: 32 High, 58 Medium, 42 Low)

---

## Part I: NASA GCMD Keyword System Audit

This report logs verified bugs, misclassifications, typos, outdated metadata, duplicate UUIDs, and missing keywords discovered in the **NASA Global Change Master Directory (GCMD)** **Keyword Management System (KMS)** and **GCMD Keyword Viewer (GKV)** while mapping every substantive subsection of *The Landsat Program* reference book (148 subsections across 26 files, 1,066 keyword links) to canonical GKV URLs.

- **KMS Keyword Version Audited:** `25.5`
- **KMS Revision Timestamp:** `2026-12-22T14:40:38.794Z`
- **Audit Date:** `2026-12-30`
- **KMS Endpoint:** `https://cmr.earthdata.nasa.gov/kms/concepts/concept_scheme/<scheme>?format=csv&page_size=2000`
- **Viewer Base URL:** `https://gkv-keyword.earthdatacloud.nasa.gov/scheme/<scheme>/<uuid>`
- **Reproducible Audit Command:** `python3 scripts/gcmd_tools.py --audit-bugs --live-check`

> **Scope & Epistemic Hygiene:** Every entry below was programmatically verified against the live KMS v25.5 CSV exports (13,488 records across 11 schemes: `sciencekeywords` 3,792; `providers` 3,728; `projects` 2,124; `instruments` 2,118; `platforms` 1,333; `DataFormat` 172; `rucontenttype` 119; `ProjectionName` 51; `temporalresolutionrange` 21; `ProductLevelId` 16; `horizontalresolutionrange` 14). Terms confirmed **present** in KMS v25.5 (such as `COG`, `Military Grid Reference`, `AMERIFLUX`, `Fluxnet`, `LACIE`, `DOI/USGS/EROS`, `LP DAAC`, `Planet Labs`, `USDA/FS`, `USDA/FS/FIA`, and `EU/JRC/IES`) are explicitly *excluded* from the missing-keywords lists.

---

## 1. GKV Web Application & KMS API Bugs

| ID | Component | Observed Behavior | Expected Behavior / Impact |
|:---|:---|:---|:---|
| **GKV-1** | KMS Concept JSON (`viewer` field) | `https://cmr.earthdata.nasa.gov/kms/concept/<uuid>?format=json` still emits legacy `"viewer": "https://gcmd.earthdata.nasa.gov/KeywordViewer/scheme/<scheme>/<uuid>"`. Requesting that legacy URL redirects to `https://gkv-keyword.earthdatacloud.nasa.gov/` (HTTP 200), **dropping the scheme and UUID path**. | Update KMS `"viewer"` metadata and/or preserve the `/scheme/<scheme>/<uuid>` path in the server redirect so deep links remain functional. |
| **GKV-2** | GKV Single-Page App (SPA) HTTP status | Requesting a nonexistent UUID such as `https://gkv-keyword.earthdatacloud.nasa.gov/scheme/sciencekeywords/00000000-0000-0000-0000-000000000000` returns **`HTTP 200`**. | Automated link checkers cannot detect broken/retired GCMD UUIDs from HTTP status alone. Users should rely on KMS API checks (`/kms/keyword/<uuid>`) or an offline snapshot (`data/gcmd_used_concepts.json`). |
| **GKV-3** | GKV vs. KMS scheme identifier mismatch | The published GKV UI dropdown (`/kms/tree/concept_scheme/all`) exposes `"Earth Science"` and `"Earth Science Services"` as separate scheme strings, while `/kms/keyword/<uuid>` returns `"scheme": "sciencekeywords"` for both. | Standardize scheme naming (or document alias mapping prominently) so API consumers constructing GKV links do not generate broken `/scheme/Earth Science/...` URLs. |

---

## 2. Naming Errors, Misclassifications, Typos, Outdated Metadata & Duplicates (KMS v25.5)

### 2.1 Severe Misclassifications & Corrupted Metadata

| Scheme | Keyword / Short Name | UUID & GKV Link | Verbatim KMS v25.5 Value | Issue & Recommended Fix |
|:---|:---|:---|:---|:---|
| `instruments` | **Star Tracker** | [`2380ecc6-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/2380ecc6-b5ae-4ad8-a56a-9740166465aa) | `Active Remote Sensing > Altimeters > Radar Altimeters > Star Tracker` | **Severe misclassification:** Star trackers are passive optical attitude-determination sensors, *not* active radar altimeters. Move to a passive/optical attitude or spacecraft-subsystem category. |
| `instruments` | **STR** | [`b08d8f27-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/b08d8f27-9552-45f8-b5b1-f2ce993811ff) | `Active Remote Sensing > Altimeters > Radar Altimeters > STR` (`Long_Name`: `Star Tracker`) | Same misclassification as `Star Tracker` above. |
| `instruments` | **SWARM-STR** | [`18919103-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/18919103-a3e9-4c28-a5cb-81c76e3baeaa) | `Active Remote Sensing > Altimeters > Radar Altimeters > SWARM-STR` (`Swarm Star Tracker`) | Same misclassification as `Star Tracker` above. |
| `instruments` | **UTIG IMU** | [`e1539872-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/e1539872-b5fd-43e9-b67b-7b4252885aa0) | `Active Remote Sensing > Altimeters > Radar Altimeters > UTIG IMU` | **Severe misclassification:** Inertial Measurement Units (IMUs) are navigation/attitude sensors, not active radar altimeters. |
| `instruments` | **PS0 / PS1 / PS2 / PS2.SD / PSB.SD** | [`b83c7872-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/b83c7872-9b24-4ffe-97b3-a410d669f88e) (`PS0`), [`456fc7e9-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/456fc7e9-f39a-48f8-9fbc-86c2a219e0f2) (`PS1`), [`296313a6-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/296313a6-101e-4441-9c04-c49c5d3b0436) (`PS2`), [`87a3848a-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/87a3848a-9791-4039-8005-2692f3818762) (`PS2.SD`), [`80b5c374-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/80b5c374-728b-4ae3-b3e9-f86cc70475e0) (`PSB.SD`) | `Solar/Space Observing Instruments > Photon/Optical Detectors > Telescopes > ...` | **Severe misclassification:** PlanetScope Dove and SuperDove imagers are Earth-observing optical sensors, *not* solar/space-observing telescopes. Move under `Earth Remote Sensing Instruments > Passive Remote Sensing`. |
| `instruments` | **NUCLEAR PRECESSION MAGNETOMETER** | [`42265517-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/42265517-3396-4f51-8016-89b9dd143a2a) | `Long_Name`: `Scanning Microwave Spectrometer` | **Corrupted `Long_Name`:** Copy-paste error associating a magnetometer with a microwave spectrometer. |
| `projects` | **Cloud Mask** | [`83f29d58-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/projects/83f29d58-ae4a-4825-984d-a9d198607ab0) | `A - C > Cloud Mask` (empty `Long_Name`) | **Wrong scheme:** Cloud masking is an algorithmic processing technique / science keyword, not a research project. |
| `providers` | **DE/DLR** | [`2f9d7c12-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/providers/2f9d7c12-c02d-41fb-a168-4d91794187f7) | `ACADEMIC > GERMANY > DE/DLR` | **Wrong bucket:** DLR (German Aerospace Center) is Germany's national aerospace research agency; its child `DE/DLR/DFD` ([`60a2a918-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/providers/60a2a918-d6ff-4a39-8038-92e55abfa5c2)) sits under `GOVERNMENT AGENCIES-NON-US > GERMANY`. |

### 2.2 Naming Errors, Spelling Typos, Outdated Names & Formatting Glitches

| Scheme | Keyword | UUID & GKV Link | Verbatim KMS v25.5 Value | Authoritative Correction |
|:---|:---|:---|:---|:---|
| `platforms` | **EnMAP** | [`edd3cc77-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/platforms/edd3cc77-31a1-4ed3-8da4-64a9554aa6fa) | `Environmental Monitoring and Analysis Program` | Official DLR name: *Environmental **Mapping** and Analysis Program*. |
| `platforms` | **SWOT** | [`63b6f3d6-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/platforms/63b6f3d6-3e9a-40c9-ae91-13f580c7b6c3) | `Surface Water Ocean Topography` | Missing `and`: *Surface Water **and** Ocean Topography*. |
| `platforms` | **WORLDVIEW-3** | [`dfb49f10-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/platforms/dfb49f10-0755-464f-96b1-fc037802c86d) | `DigitalGlobe WORLDVIEW-3` | Stale operator: DigitalGlobe merged into **Maxar Technologies** (2017–2019). |
| `platforms` | **SPOT-1** | [`807f2f4d-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/platforms/807f2f4d-1c2e-43ed-87f2-17d7dcced093) | `Systeme Probatoire Pour l'Observation de la Terre-1` | Outdated provisional unaccented name; official CNES expansion is *Satellite Pour l'Observation de la Terre*. |
| `platforms` | **CBERS-1** (vs. **CBERS-4A**) | [`0303de56-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/platforms/0303de56-025a-416c-8a2e-ac14979dc455) / [`3c6f91fd-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/platforms/3c6f91fd-5abc-4007-ad96-cc585b38b1b1) | `Resource` (CBERS-1) vs. `Resources` (CBERS-4A) | Standardize singular/plural to *China–Brazil Earth **Resources** Satellite*. |
| `instruments` | **VIIRS** | [`dd7c719e-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/dd7c719e-5767-4ceb-b83a-66c1401dab4a) | `Visible-Infrared Imager-Radiometer Suite` | Official NASA/NOAA name: *Visible Infrared **Imaging** Radiometer Suite*. |
| `instruments` | **Sentinel-2 MSI** | [`fc57a9a0-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/fc57a9a0-a287-4bcf-a517-20811b55596b) | `Sentinel-2 Multispectral Imager` | Official ESA name: *Sentinel-2 **MultiSpectral Instrument***. |
| `instruments` | **OLCI** | [`65ed042c-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/65ed042c-df53-4afb-8b6a-1ea16958015d) | `Ocean and Land Colour Imager` | Official ESA name: *Ocean and Land Colour **Instrument***. |
| `instruments` | **LAC** | [`3e488a04-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/3e488a04-58da-4ef3-b30c-a8bb21a79630) | `LAC (Linear Etalon Imaging Spectrometer Array (LEISA) Atmospheric Corrector` | Doubled prefix and unmatched opening parenthesis. |
| `instruments` | **HSI** | [`5455b670-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/5455b670-66d7-417b-b616-877b94caafe0) | `Hyerspectral Imager` | Typo: missing `p` (*Hyperspectral*). |
| `instruments` | **Capella X-SAR** & **Umbra X-SAR** | [`ac65054e-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/ac65054e-932d-4f59-b000-7fb3becd5509), [`54463ca7-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/54463ca7-4d5b-43a3-bd50-7e68870f1871) | `...Synthetic Aperature Radar (X-SAR)` | Typo: `Aperature` → `Aperture`. |
| `sciencekeywords` | **VECTOR-BORN DISEASES** | [`9d92320e-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/sciencekeywords/9d92320e-b9b9-4ae8-8394-252eeda7ceb1) | `VECTOR-BORN DISEASES` | Typo: `VECTOR-BORN` → `VECTOR-BORNE`. |
| `sciencekeywords` | **BOREAL FOREST/TIAGA** | [`cafa8131-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/sciencekeywords/cafa8131-4a2d-4c8b-811c-0d64adf5fc06) | `BOREAL FOREST/TIAGA` | Typo: `TIAGA` → `TAIGA`. |
| `sciencekeywords` | **PYROCLASTIC PARTICAL SIZE DISTRIBUTION** | [`83cf8358-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/sciencekeywords/83cf8358-4fae-4f17-ba02-b8280f2b7209) | `PARTICAL` | Typo: `PARTICAL` → `PARTICLE`. |
| `sciencekeywords` | **CIRRUS KELVIN-HELMHOLTZ COLOMBIAH** | [`d6ba91a1-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/sciencekeywords/d6ba91a1-a5f4-47e3-9485-89348235acb9) | `COLOMBIAH` | Stray trailing `H` typo. |
| `sciencekeywords` | **ROCK-EVAL PRYOLYSIS** | [`2dc96cc9-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/sciencekeywords/2dc96cc9-a128-4dc8-b8c8-1d799201b5c6) | `PRYOLYSIS` | Typo: `PRYOLYSIS` → `PYROLYSIS`. |
| `sciencekeywords` | **BIODEGRATION** | [`3e934184-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/sciencekeywords/3e934184-42bd-45ff-b9c1-5c5321fd066f) | `BIODEGRATION` | Typo: missing `DA` (`BIODEGRADATION`). |
| `sciencekeywords` | **Urban Heat Island** | [`5ce8b673-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/sciencekeywords/5ce8b673-cdb9-4000-ad00-774d1c67c1b1) | `... > PUBLIC HEALTH > ENVIRONMENTAL HEALTH FACTORS > Urban Heat Island` | Mixed Title Case inside an ALL-CAPS hierarchy; also isolated exclusively under `PUBLIC HEALTH` (absent under `LAND SURFACE` / `CLIMATE`). |
| `projects` | **SEAS** | [`309eb110-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/projects/309eb110-b4cd-45f2-9722-b4041d669ed8) | `Shipboard Environmental Aquisition System` | Typo: `Aquisition` → `Acquisition`. |
| `projects` | **VIIRS+Cris Fusion** | [`9a6bdacb-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/projects/9a6bdacb-6ff5-4852-9575-43048576a83b) | `VIIRS+Cris Fusion` (empty `Long_Name`) | Casing: `Cris` → `CrIS` (Cross-track Infrared Sounder). |
| `providers` | **DOC/NOAA/NESDIS** | [`71a5b7b8-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/providers/71a5b7b8-b944-4d42-8338-80811fdf335e) | `...Information Services` | Official NOAA name is singular *Information **Service***. |
| `providers` | **DOC/NOAA/NWS/NCEP/SWPC** | [`e6d000ce-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/providers/e6d000ce-2591-4a2e-87d5-69a1f267f58c) | `National Centers for Environmental Protection` | Official NWS name: *National Centers for Environmental **Prediction***. |
| `providers` | **DOI/USGS/EROS/GISDATA** | [`9b76ff3e-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/providers/9b76ff3e-600c-45b0-a7d6-d1af8986e4bc) | `Earth Resources Observation Systems Data Center` | Outdated pre-2005 name (parent `DOI/USGS/EROS` correctly uses *Earth Resources Observation and Science Center*). |
| `providers` | **NASA/GSFC** | [`8fae8701-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/providers/8fae8701-a78b-426e-8b7a-c10efcb3d8c3) | Empty `Long_Name` | Add `Goddard Space Flight Center, National Aeronautics and Space Administration`. |
| `providers` | **AWS** (homonym trap) | [`37e8cd0f-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/providers/37e8cd0f-4d14-4f87-8c23-b33fb3b89c12) | `AWS Convergence Technologies, Inc.` | WeatherBug's parent company — **not** Amazon Web Services (which has no entry in `providers`). |
| `projects` | **ARD** (homonym trap) | [`f6ee137c-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/projects/f6ee137c-80ea-4ca3-85d3-21d331671a98) | `Norwegian and Russian Arctic Resources` | Not *Analysis Ready Data* — easy collision for automated taggers. |
| `ProjectionName` | **NAD83 / UTM zone 17N** & **WGS 84 / UTM zone 24N** | [`175c8ba4-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/ProjectionName/175c8ba4-4e82-4017-a3eb-2513a3899332), [`2a75423c-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/ProjectionName/2a75423c-60b8-4010-b87d-4f9d6ed1b4ba) | Two arbitrary individual UTM zones | Only zones `17N` (`NAD83`) and `24N` (`WGS 84`) are listed individually alongside generic `UTM Northern Hemisphere` / `UTM Southern Hemisphere`. Reference EPSG authority patterns consistently instead. |
| `DataFormat` | **Little-Endian** (missing `Big-Endian`) | [`5cd15e09-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/DataFormat/5cd15e09-8082-4049-98ae-f402e54929a4) | `Little-Endian` present; `Big-Endian` absent | Byte-order asymmetry (CCSDS 133.0-B Space Packet headers are big-endian). |

### 2.3 Duplicate Concepts & Redundant Hierarchy Entries

- **`platforms` — duplicate `LANDSAT` nodes:** [`3cc4a1e8-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/platforms/3cc4a1e8-3b94-4567-90b3-32137aec2d9e) (parent category `Landsat`) and [`77d92504-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/platforms/77d92504-8160-4f72-90b9-a7c9640f4361) (child leaf `LANDSAT`) share the exact same `Long_Name` (`LANDSAT`). The same redundant parent-category/child-leaf pattern appears for **`Nimbus`** (`f91ad0ef-...` / `df91d23f-...`, both blank `Long_Name`) and **`DMSP`** (`1cf8cbcd-...` with `Short_Name` `Defense Meteorological Satellite Program (DMSP)` and blank `Long_Name` vs. `64dfed70-...` with `Short_Name` `DMSP`).
- **`platforms` — duplicate `GOES-16` nodes:** Appears under both `Earth Observation Satellites` ([`cbc78fde-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/platforms/cbc78fde-7247-4906-b553-92c125fd848d)) and `Solar/Space Observation Satellites` ([`72ebfb29-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/platforms/72ebfb29-14dd-4306-a28c-ecfc25fc8ad6)).
- **`projects` — duplicate `LANDSAT 7` / `LANDSAT-7`:** [`2152ab3d-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/projects/2152ab3d-a5fe-4878-b607-be79b6584088) (`LANDSAT 7`, empty `Long_Name`) duplicates canonical [`3e2cc17e-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/projects/3e2cc17e-c2c4-4451-905b-e44381447f71) (`LANDSAT-7`, `Landsat-7 Project`).
- **`instruments` — duplicate `ATLAS` short names:** ICESat-2 laser altimeter ([`b3684b4b-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/b3684b4b-4f0b-48aa-8997-e3758fd04155)) shares exact `Short_Name` `ATLAS` with NASA's Airborne Tunable Laser Absorption Spectrometer ([`f0aac4fb-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/instruments/f0aac4fb-b886-4333-a947-3fede8da1f5b)).
- **`instruments` — 7 duplicate `GNSS RECEIVER` UUIDs & 2 `GPS` UUIDs:** Distinct `GNSS RECEIVER` leaf UUIDs exist under Beidou (`1e11acdb-...`), Galileo (`8a6adca1-...`), GLONASS (`db5ceeef-...`), GPS (`060f030c-...`), IRNSS (`6be16901-...`), QZSS (`c4d536ad-...`), and SBAS (`be02e58f-...`); `GPS` has both parent `47d0c7c0-...` and child `e5fde4c4-...`.
- **`providers` — duplicate `DOI` & `USGS`:** `DOI` appears at both [`97d229ff-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/providers/97d229ff-6693-4b97-bc16-33ab5c9f1661) and [`0111fbd3-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/providers/0111fbd3-e6ec-464a-bc65-2323c2328e7c); USGS appears as both `DOI/USGS` (`b84e7c7b-...`) and `USGS` (`5fea4160-...`).
- **`sciencekeywords` — cross-branch duplicates & misplaced indices:** `NDVI`, `EVI`, `NDWI`, and `NDSI` each appear under both `BIOSPHERE > VEGETATION > VEGETATION INDEX` and `LAND SURFACE > ... > VEGETATION INDEX` (placing snow index `NDSI` and water index `NDWI` inside `VEGETATION INDEX`). Similarly, `CALIBRATION`, `VIEWING GEOMETRY`, `EMISSIVITY`, `SOLAR IRRADIANCE`, `REFLECTANCE`, `BRIGHTNESS TEMPERATURE`, `LATENT HEAT FLUX`, `SENSIBLE HEAT FLUX`, `LANDSLIDES`, and `PERMAFROST` are duplicated across multiple hierarchies.
- **Cross-scheme inconsistency:** `SBG` exists in `projects` ([`59a1345e-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/projects/59a1345e-c0b6-435d-9e0a-510a70fb0436)) but is absent from `platforms`. `Sentinel-3A/B/C` and `Sentinel-5P` exist in `projects`, whereas `Sentinel-2` appears only in `platforms`.

---

## 3. Missing Keywords Recommended for Addition to NASA GCMD

### 3.1 High-Priority In-Scope Earth Observation & Metadata Gaps

| Scheme | Missing Keywords | Rationale |
|:---|:---|:---|
| `platforms` | **`LANDSAT-10`** / **`Landsat Next`** (planned Dec 2031, *May 2026 baseline*); **`ResourceSat-2`** / **`ResourceSat-2A`** (ISRO); **`TRISHNA`** (CNES/ISRO); **`LSTM`** (ESA Copernicus); **`CHIME`** (ESA Copernicus); **`SBG`** (NASA/ASI); **`TDRSS`** / **`TDRS`** (relay satellites critical to Landsats 4–7); **`SuperDove`** (PlanetScope generation); **`NEON`** (airborne/ecological platform). | Operational, historic, and late-2020s international flagship EO missions actively paired with Landsat data. |
| `instruments` | **`LandIS`** (Landsat 10 26-band payload); **`ETM`** (Landsat 6 Enhanced Thematic Mapper, distinct from `ETM+`); **`MUX`** (CBERS multispectral camera); **`HyMap`** (airborne hyperspectral); **`NIROPS`** (USFS airborne wildfire thermal line-scanner); **`MultiGAS`** (in situ volcanic gas analyzer); **`CIMEL`** (AERONET sun photometer); **`CAVIS`** (WorldView-3 atmospheric corrector); **`NEON AOP`**; **`Tiltmeter`**. | Named operational instruments widely referenced in peer-reviewed Earth-observation literature and calibration campaigns. *(Note: `NISAR` has separate `L-SAR` and `S-SAR` entries but no parent `NISAR` instrument alias.)* |
| `projects` | **`LANDSAT-8`**, **`LANDSAT-9`**, **`ERTS`** (alias), **`SLI`** (*Sustainable Land Imaging*), **`OpenET`**, **`MTBS`** (*Monitoring Trends in Burn Severity*), **`NLCD`** (*National Land Cover Database*), **`LCMAP`**, **`PRODES`**, **`DETER`**, **`CDL`** (*Cropland Data Layer*), **`RadCalNet`**, **`3DEP`**, **`NAIP`**, **`LIMA`**, **`GoLIVE`**, **`ITS_LIVE`**, **`SNOTEL`**, **`LGAC`** (*Landsat Global Archive Consolidation*). | Flagship multi-decadal programs producing public-domain datasets indexed across NASA/USGS/international portals. *(Only `LANDSAT 7`/`LANDSAT-7`, `LDCM`, `LEDAPS`, `HLS`, `WELD`, and `ULANDSAT` currently exist in `projects`.)* |
| `providers` | **`Amazon Web Services (AWS)`** (cloud host, distinct from WeatherBug `AWS`), **`Maxar Technologies`**, **`EOSAT`**, **`Ball Aerospace`**, **`Northrop Grumman`**, **`Raytheon`**, **`BAE Systems`**, **`ESA`** (top-level agency node; only sub-units exist), **`EU/EC/JRC`** (parent of `EU/JRC/IES`), **`CAST` / `CRESDA`** (China CBERS partners), **`CelesTrak`**, **`Space-Track`**. | Major data hosts, satellite operators, and institutional stewards of global Earth-observation archives. |
| `DataFormat` | **`STAC`** (*SpatioTemporal Asset Catalog*; note `STAC` exists in `rucontenttype` [`118a19f2-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/rucontenttype/118a19f2-ea68-400d-b139-4c32632e2602) as a URL type, not in `DataFormat`), **`GeoParquet`**, **`Cloud Optimized GeoTIFF`** (long-form synonym/alias for existing `COG`), **`Big-Endian`** (paired with existing `Little-Endian`), **`OMM`** (CCSDS Orbit Mean-Elements Message). | Core cloud-native Earth-observation and astrodynamics interchange standards adopted by NASA Earthdata, USGS, and ESA. |
| `ProjectionName` | **`WRS-1`**, **`WRS-2`**, **`WRS-3`** (*Worldwide Reference System* path/row grids), **`MGRS`** (explicit acronym alias alongside existing `Military Grid Reference`). | Essential spatial indexing grids for Landsat and Sentinel-2 collections. |
| `sciencekeywords` | **`BURN SEVERITY`**, **`NORMALIZED BURN RATIO (NBR)`**, **`IMPERVIOUS SURFACE`**, **`THERMOKARST`**, **`TASSELED CAP`**, **`CLOUD MASK` / `CLOUD SHADOW`**, **`ORTHORECTIFICATION`**, **`ANALYSIS READY DATA (ARD)`**, **`SURFACE REFLECTANCE`** (general term alongside `BI-DIRECTIONAL SURFACE REFLECTANCE`), **`SYNTHETIC APERTURE RADAR (SAR)`**, **`RADIOMETRIC CALIBRATION`**, **`OPEN DATA`**, **`CLOUD COMPUTING`**, **`DATA FUSION`**, **`TIME SERIES`**, **`STRAY LIGHT`**, **`GAP FILLING`**, **`SIGNAL-TO-NOISE RATIO (SNR)`**, **`MALARIA`**, **`CHOLERA`**. | Widely queried remote-sensing observables, algorithms, data-quality concepts, and public-health applications directly tied to Earth science data discovery. |

### 3.2 Out-of-Scope / Boundary Aerospace, Engineering & Policy Concepts

The following concepts appear in *The Landsat Program* (spacecraft hardware, RF engineering, legal/forensic chapters) and are **absent** from GCMD v25.5—documented here for completeness, though most reasonably sit *outside* GCMD's core Earth-science dataset-discovery mission:

- **Spacecraft Bus & Avionics:** Spacecraft propulsion, hydrazine thrusters, solar arrays, batteries/EPS, reaction wheels, thermal louvers, MLI, radiation-hardened avionics, single-event upsets, launch vehicles (`Delta`, `Atlas V`, `Titan II`).
- **RF & Communications Engineering:** Radio-frequency carrier modulation (`OQPSK`, `BPSK`, `LDPC`, `Viterbi`), Doppler shift, link budget, antenna `G/T` and `EIRP`, `CCSDS` framing/virtual channels (`VCDU`, `VCID`, `CFDP`; note the top-level `CCSDS` label exists in `DataFormat` at [`2da9aa88-...`](https://gkv-keyword.earthdatacloud.nasa.gov/scheme/DataFormat/2da9aa88-c3d4-4307-a86f-e048b6297899)), spectrum regulators (`ITU`, `FCC`, `NTIA`).
- **Legal, Governance & Forensics:** Human rights, environmental law, prior-appropriation water rights, statutory citations (`P.L. 98-365`, `P.L. 102-555`), Cold War reconnaissance agencies (`NRO`, `GAO`, `OMB`).

---

## 4. Submitting These Findings to NASA GCMD

Issues and new-keyword proposals can be submitted to NASA's Earthdata **Keyword Management System (KMS)** curation team through the official **NASA Earthdata Forum (GCMD Keywords tag)** or via the feedback widget embedded on [`https://gkv-keyword.earthdatacloud.nasa.gov/`](https://gkv-keyword.earthdatacloud.nasa.gov/).

---

## Part II: USGS Landsat 7, 8, and 9 Data Users Handbooks Audit

Full line-by-line audits were conducted on **2026-12-30** against the latest official USGS PDFs hosted at `d9-wret.s3.us-west-2.amazonaws.com` (discovered via the `www.usgs.gov/media/files/landsat-{7,8,9}-data-users-handbook` media pages; text extracted via `pdftotext -layout`):

| Mission | Document | Version & Date | Change Req. | Pages / Lines | Verified Issues | Direct PDF URL |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| **Landsat 7** | `LSDS-1927` | v3.0 (May 2024) | `CR 21649` | 152 pp. / 6,326 lines | **50** (11 H / 23 M / 16 L) | [PDF](https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/LSDS-1927_Landsat7-Data-Users-Handbook-v3.pdf) |
| **Landsat 8** | `LSDS-1574` | v5.0 (Nov 2019) | `CR 15147` | 114 pp. / 4,574 lines | **40** (10 H / 17 M / 13 L) | [PDF](https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/atoms/files/LSDS-1574_L8_Data_Users_Handbook-v5.0.pdf) |
| **Landsat 9** | `LSDS-2082` | v1.0 (Feb 2022) | `CR 20910` | 115 pp. / 4,919 lines | **42** (11 H / 18 M / 13 L) | [PDF](https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/LSDS-2082_L9-Data-Users-Handbook_v1.pdf) |

> **Verification & Hygiene Note:** Suspicious tables, equations, diagrams, and PDF hyperlink annotations were visually inspected on rendered PDF pages (`pdftoppm` / `pdftohtml`). Text-extraction artifacts (e.g., `pdftotext` stripping the lower bar of `±` in `LSDS-2082` pp. 10 and 12) were verified in the PDF and **excluded** from this report. Personal email local-parts and tenant GUIDs discovered inside leaked links (`L7-DUH-3`) are **redacted** below. Live `curl` probes note that `www.usgs.gov` returns HTTP `403` (WAF/bot protection) to bare non-browser requests; such responses are *not* reported as dead links.

### Systemic Cross-Handbook Defects

Several errors propagate verbatim from `LSDS-1574` (L8) into `LSDS-2082` (L9) and/or `LSDS-1927` (L7):
1. **Physically impossible solar array size (`9 × 0.4 m`):** Both `LSDS-1574` (p. 15) and `LSDS-2082` (p. 19) list a `3.6 m²` wing (`<1,400 W`), incompatible with the `4,300 W EOL` load (`L8-DUH-3`, `L9-DUH-8`).
2. **Inverted Polar Stereographic inequality (`≥ -63.0°`):** Both `LSDS-1574` (p. 51) and `LSDS-2082` (pp. 52, 60) invert the Antarctic threshold, mathematically selecting the entire planet *except* Antarctica (`L8-DUH-4`, `L9-DUH-2`).
3. **OLI/OLI-2 detector-count arithmetic mismatch (`70,672` vs. `69,160`):** Both `LSDS-1574` (p. 13) and `LSDS-2082` (p. 15) multiply `14 × (8×494 + 988)` and print `70,672` instead of `69,160` (`L8-DUH-13`, `L9-DUH-1`).
4. **Wrong standard acronym expansions:** `UTC` = *"Universal Time Code"* (all three handbooks), `UT1` = *"UTC Corrected"* / *"Universal Time Code Corrected"* (L8, L9), `NED` = *"Natural Elevation Data"* (L8, L9), and `NIST` = *"National Institute for Standards and Technology"* (L8, L9).
5. **180-day CPF EOP window misstated as `45 + 45`:** Both `LSDS-1574` (p. 39) and `LSDS-2082` (p. 43) state *"45 days before and 45 days after the effective start date"* instead of 45 days before start through 45 days after **end** (`L8-DUH-19`, `L9-DUH-22`).
6. **Stale pre-retirement/pre-Collection 2 artifacts:** All three handbooks still present the retired **LandsatLook Viewer** (retired March 13, 2025) as active; `LSDS-1927` and `LSDS-1574` carry stale Collection 1 content (retired Dec 30, 2022) and legacy `land-resources/nli/landsat/` paths; `LSDS-2082` retains legacy C1 `GLS2000` / `BQA` diagram labels.
7. **Orphaned ADD cross-references & TIRS row mismatch:** Both L8 and L9 promise focus/DOQ test-site lists in Appendix A and a *"TIRS(-2) LOS Model Creation algorithm"* after Appendix D/B that do not exist, and print `~30` unvignetted rows in prose vs. `~36` in the focal-plane diagram (`L8-DUH-14/17/26`, `L9-DUH-18/20/21`).

---

### A. Landsat 7 Data Users Handbook (`LSDS-1927` v3.0, May 2024) — 50 Issues

#### High Severity (11)

| ID | Location | Verbatim Quote | Issue & Authoritative Correction |
| :--- | :--- | :--- | :--- |
| **L7-DUH-1** | Sec. 5.6.5, Table 5-1, p. 81 (PDF p. 92) | `1 \| 6.2 \| 297.5 \| 6.2 \| 194.3 \| 6.2 \| 293.7 \| 6.2 \| 191.6` (all 14 reflective `LMIN` values positive) | **Catastrophic radiometry bug:** All 14 reflective-band `LMIN` entries (B1–B5, B7, B8, pre- and post-Jul 1, 2000) are **missing minus signs** (`-6.2, -6.0, -4.5, -4.5, -1.0, -0.35, -5.0` pre; `-6.2, -6.4, -5.0, -5.1, -1.0, -0.35, -4.7` post). Printed `+6.2` puts `L = 0` at `-4.48 DN` (LG) / `-7.49 DN` (HG), contradicting Sec. 5.6.8.1 (`5 DN` / `7.5 DN`). Band 6 `0.0`/`3.2` are genuinely non-negative. |
| **L7-DUH-2** | LOF / LOT, PDF p. 9+ (49 annotations) | `https://doimspp.sharepoint.com/.../LSDS-1927%20Landsat%207%20(L7)%20Data%20Users%20Handbook-v3-draft-tc.docx#_Toc...` | **49 leaked internal DOI SharePoint URLs** to an access-restricted tracked-changes Word draft instead of internal PDF destinations. |
| **L7-DUH-3** | Sec. 2.1.1.1, p. 14 (PDF p. 25) hyperlink | `https://gcc02.safelinks.protection.outlook.com/?url=...OSAM-1.html&data=...<redacted>%40contractor.usgs.gov%7C<redacted-guid>...` | **Leaked contractor email PII & tenant metadata** inside an Outlook SafeLink wrapping the canceled OSAM-1 page. Replace with plain public NASA URL (and note cancellation). |
| **L7-DUH-4** | Sec. 2.2.3.6, Table 2-7, p. 29 (PDF p. 40) | `Bands 5-7 \| Band 6`; area `10.741914 x 10ˉ5 cm2 \| 2.50064016 x 10ˉ5 cm2`; IFOV `42.5 µrad x 85.0 µrad` (Band 6) | **Three errors:** (1) Header should read `Bands 5 and 7`. (2) **Detector areas are swapped:** `0.004826×0.0051816 = 2.50064016×10⁻⁵ cm²` (B5/7); `0.0103632² = 10.73959×10⁻⁵ cm²` (B6). (3) Band 6 detectors are square → IFOV is **`85.0 × 85.0 µrad`**. |
| **L7-DUH-5** | Sec. 2.2.3.4, Table 2-5, p. 28 (PDF p. 39) | Band 8 size `0.0051816 x 0.0044958 cm`, area `2.50064016 x 10ˉ5 cm2` | **Wrong Band 8 detector area** (copied from B5/7): `0.0051816×0.0044958 = 2.329543728×10⁻⁵ cm²`. |
| **L7-DUH-6** | Sec. 2.2.3.3, Table 2-4, p. 27 (PDF p. 38) | `Scan rate in object space \| 9.610 µrad/sec`; `Linear image displacement rate \| 23.4188 cm/sec` | **Order-of-magnitude unit errors:** `583.7 µrad / 0.060743 s = 9.609 mrad/s` (**1,000× off** — should be `mrad/sec`); `0.14224 cm / 0.060743 s = 2.3417 cm/s` (**10× off** — should be `2.34188 cm/sec`). |
| **L7-DUH-7** | Sec. 1.2.2, Table 1-1, p. 5 (PDF p. 16) | `Landsat 8 \| ... \| X-Band: 384 / S-Band: 260` (under `Mbps`); `Landsat 9` data-rate cell `[blank]` | **Implausible S-band rate & missing L9 entry:** The entire S-band downlink allocation (`2200–2290 MHz`) is only `90 MHz` wide; `260 Mbps` S-band TT&C is physically implausible with standard modulation (likely condensed unit/label error). Landsat 9 (`X-Band: 384 Mbps`) is blank. |
| **L7-DUH-8** | Sec. 5.6.5 fn. `**`, p. 81 vs. App. E, pp. 137–138 | `Landsat 7 data were never processed using NLAPS.` vs. `At the start of the mission, two USGS Landsat 7 Level 1 product generation systems, LPGS and NLAPS, were available...` | **Direct internal contradiction** (also doc p. 80 `QCALMIN` cites NLAPS pre/post April 5, 2004). |
| **L7-DUH-9** | Sec. 5.6.11.1, Table 5-5, p. 93 (PDF p. 104) | `3 \| ≤ 16 equivalent bad scans, scattered` (between Score 4 `≤ 64` and Score 2 `≤ 128`) | **Copy-paste error from Score 5.** Paired even/odd scores share caps → Score `3` must be **`≤ 64 equivalent bad scans, scattered`**. |
| **L7-DUH-10** | Sec. 5.7.1, Table 5-7, p. 95 (PDF p. 106) | `9 \| 0.520 – 0.900 \| 15` | **Wrong band number:** ETM+ has Bands 1–8 (no Band 9); should read **`8`**. |
| **L7-DUH-11** | Sec. 2.2.3.8, Table 2-9, p. 30 (PDF p. 41) | `IFOV Size (µm)` (`42.5 x 42.5 ±4.3`, `85.0 x 85.0 ±9.0`, `18.5 x 21.3 ±4.3`) | **Wrong unit:** Angular IFOV values are in **microradians (`µrad`)**, not micrometers (`µm`). |

#### Medium Severity (23)

- **L7-DUH-12** (Sec. 2.1.1.1, p. 14): Claims L7 *"will be available for servicing by NASA's... OSAM-1 mission"* — **OSAM-1 was canceled March 1, 2024**, two months *before* v3.0 publication.
- **L7-DUH-13** (Table 5-3 p. 82 vs. Table B-1 p. 123): Internal `ESUN` mismatch — B1 `1970` vs `1969.000`, B2 `1842` vs `1840.000`, B3 `1547` vs `1551.000`, B7 `82.06` vs `82.07`, B8 `1369` vs `1368.000`.
- **L7-DUH-14** (Table 5-6, p. 94): PCD Score `1` prints `≤ 258 bad minor frames` (overlaps Score `0` `> 256` and contradicts `256` in prose); should be **`≤ 256`**.
- **L7-DUH-15** (Sec. 5.6.6 p. 82 & Sec. 5.6.10.2 p. 87): Both mispoint `ESUNλ` to **Table 5-2** (Earth–Sun distance) instead of **Table 5-3**.
- **L7-DUH-16** (App. A.3, p. 112): Memory Effect time constant prints **`10 µm`** instead of **`~10 ms`** (`1,100 × 9.611 µs = 10.57 ms`).
- **L7-DUH-17** (Sec. 5.6.6 fn. `**`, p. 82): `CEOS` expanded as *"Committee on Earth Sciences"* instead of **Committee on Earth Observation Satellites**.
- **L7-DUH-18** (Sec. 2.2.3.3, p. 26): `UTC` expanded as *"Universal Time Code"* instead of **Coordinated Universal Time**.
- **L7-DUH-19** (Sec. 1.2.1, pp. 2–3): Says *"In 1985, NOAA solicited bids... won... in August 1984"* (RFP was **Jan 1984**); says H.R. 6133 / **P.L. 102-555** became law *"in September of that year"* (signed **October 28, 1992**); cites House bills (`HR1275`, `HR1278`, `HR1702`) instead of enacted Public Laws (e.g., `P.L. 105-303`).
- **L7-DUH-20** (App. A.4, p. 113): Says SLC failed *"in June 2003"* (failed **May 31, 2003, 21:45 UTC**).
- **L7-DUH-21** (Sec. 5.7.3.2, p. 100): *"over 4 million archived ETM+ scenes... (ca. 2017). More than 17,000 unique scenes"* — confuses **WRS-2 path/row cells** with unique scenes (and USGS June 2025 decommissioning counts **>3.3 million** processed archive images).
- **L7-DUH-22** (Refs, p. 140): Broken DOI URL **`http://dx.doi.org10.1117/12.2239426`** (missing `/` after `.org`; DNS failure). Should be `https://doi.org/10.1117/12.2239426`.
- **L7-DUH-23** (Sec. 5.6.10.2 ACCA, pp. 86–93): Six editing errors — `(Filters 21-15)` (→ `21–25`); unnumbered `"equation 3"`; `"Eight different filters"` above `Filters 1-11`; Filter 9 gives `"May of 2001"` for B4 low-gain (contradicting Sec. 3.4.3 `Dec 2, 1999`/`Jul 13, 2000`); Filter 22 self-loop (`"passes to Filter 22"`); Filter 26 heading copied from Filter 17 (`"Threshold Shift Deployment"` → *"Nearest-Neighbor Cloud Filling"*).
- **L7-DUH-24** (Sec. 3.4.3, p. 52): Promises *"six land cover types"* but lists **five**.
- **L7-DUH-25** (App. B.2, p. 118): Claims *"11 first tier groups"* but lists **12** (Bumper Mode was added without updating the count).
- **L7-DUH-26** (Multiple): Internal contradictions — latency (`24 h` receipt p. 1 vs `6 h` receipt p. 9 vs `6 h` acquisition p. 11); IOC (`60-day` p. 6 vs `90-day` p. 56); BBR (`0.17 px` p. 56 vs `0.28 px` p. 61); orbit-lower date (Table 1-1 `5/6/2022` vs Sec. 1.3.1 pause `Apr 6`/resume `May 5, 2022`).
- **L7-DUH-27** (Tables 1-1 & 1-2, pp. 4–6): Omits **Landsat 6 ETM**; lists L4/5 MSS as Bands `4–7` (`80/ms`) instead of renumbered `1–4` (`~82 m` IFOV); footnotes say `"Landsat 3-8"`/`"4-8"` (omit **L9**); describes FWHM edge wavelengths as `"measured at Full Width at Half Maximum"`.
- **L7-DUH-28** (App. C intro, p. 125): Garbled sentence claiming Appendix C describes Collection 1 cross-calibration (it documents **pre-Collection 1999** L5–L7 tandem cal, and **C1 retired Dec 30, 2022**).
- **L7-DUH-29** (Sec. 3.10.2, p. 65): CPF split example (`19981128_19990131` / `19990201_19990225` for Jan 31 problem) is off by one day vs. stated rule (`19990130` / `19990131`).
- **L7-DUH-30** (Sec. 4.1.8, p. 72): Equates `DOY 177` to `25-JUN` (only true in leap years; non-leap years including 1999 = **June 26**).
- **L7-DUH-31** (Sec. 4.1.2, p. 68): Mentions `"NDVI 45 km sample"` vs. Sec. 3.4.2 `"original 15 km spatial resolution"` (unexplained 3× factor / typo).
- **L7-DUH-32** (Sec. 3.3.6.1 p. 50 vs. Refs p. 140): Reference years swapped — prose `(Thome et al., 2001)` / `(Schott et al., 2000)` vs. Refs `Thome 2000` / `Schott 2001`.
- **L7-DUH-33** (PDF hyperlinks): **2** internal `cms.usgs.gov` links; **4** deprecated `gpo.gov/fdsys/...` links (now `govinfo.gov`); **6** legacy `landsat.usgs.gov` links; **7** pre-reorg `www.usgs.gov/land-resources/nli/landsat/...` links; **2** legacy `ntrs.nasa.gov/archive/nasa/casi...` links; **2** legacy `pubs.er.usgs.gov` links; plain HTTP (`isccp`, `modtran5.com` → `http://modtran.spectral.com/`, `nvlpubs`, `ccsds`); and an unusual non-NASA BBC R&D whitepaper (`downloads.bbc.co.uk/.../WHP031.pdf`) linked for Reed-Solomon coding (PDF p. 44).
- **L7-DUH-34** (Post-May 2024 staleness): Sec. 6.1 (`p. 102`) still claims `"An average of 450 Landsat 7 scenes are added... each day"` despite Sec. 1.3.1 halting imaging Jan 19, 2024; L7 was decommissioned **June 4, 2025**; **LandsatLook Viewer** retired **Mar 13, 2025**; Figs. 2-15 (`1/18/22`), 5-10 (`2017`), 6-9 (`2019`), ISCCP (`2006`) frozen.

#### Low Severity (16)

`L7-DUH-35` `"Sold State Recorder"` (Table 1-1 fn.) · `L7-DUH-36` duplicated `"temperature - both"` (Table 2-8) · `L7-DUH-37` empty `"(see )"` cross-ref (Sec. 4.1 p. 67) · `L7-DUH-38` missing `rad` in `"42.5µ IFOVs"` (×3, p. 21) · `L7-DUH-39` `"leading, which leads"` (p. 25) · `L7-DUH-40` `"as small at 45 degrees"` (p. 49) · `L7-DUH-41` `"The rational for"` (p. 54) · `L7-DUH-42` `"focal plan calibration"` (p. 61) · `L7-DUH-43` `"128 band scans"` → `bad scans` (p. 93) · `L7-DUH-44` `"B and 6 View Coefficients"` (p. 120) · `L7-DUH-45` `"L0R"` instead of `L1R` + `"MSCD files"` (p. 136) · `L7-DUH-46` non-SI `"105°K"` → `105 K` (p. 42) · `L7-DUH-47` `"seven spectral bands"` above `"eight data points"` (p. 95), `"14 Hertz"` rounding without distinguishing half/full cycle (p. 60), `θs` degrees vs. `cos` radians warning (p. 82) · `L7-DUH-48` Refs unmatched `)` on `modtran5.com)`, doubled `J.C. Storey, J.C.`, unlinked `"Available in PDF form."` · `L7-DUH-49` List of Figures omits Figs. `C-1`, `D-1`, `D-2`, `E-1`, `E-2` · `L7-DUH-50` duplicated paragraph (Sec. 1.5), ambiguous `"Markham et al., 2003"`, `"hardly predictive nature"`, Fig. A-2 uses L5 MSS example, `20 kHz` SLC servo drive vs `13.99 Hz` mechanical scan undistinguished.

---

### B. Landsat 8 Data Users Handbook (`LSDS-1574` v5.0, November 2019) — 40 Issues

#### High Severity (10)

| ID | Location | Verbatim Quote | Issue & Authoritative Correction |
| :--- | :--- | :--- | :--- |
| **L8-DUH-1** | Sec. 1.2.1, p. 3 | `In 1984, Landsat 4 was launched with the MSS and a new instrument called the Thematic Mapper (TM).` | **Wrong launch year:** Landsat 4 launched **July 16, 1982** (L5 launched March 1, 1984). |
| **L8-DUH-2** | Sec. 2.2, p. 13 | `Silicon PIN (SiPIN) detectors ... (Bands 1 to 4 and 8). Mercury–Cadmium–Telluride (MgCdTe) ... (Bands 6, 7, and 9).` | **Two errors:** Chemical formula **`MgCdTe`** (magnesium) should be **`HgCdTe`** (mercury); **Band 5 (NIR)** is omitted from both lists (uses **HgCdTe**). |
| **L8-DUH-3** | Sec. 2.4, p. 15 | `A 9×0.4 m deployable Sun-tracking solar array...` | **Physically impossible area (`3.6 m²`):** `<1,400 W` vs. `4,300 W EOL` requirement (~`15.2–15.7 m²` active cells; NASA cites a `9.8 m` deployed wing). |
| **L8-DUH-4** | Sec. 4.2.1.2, p. 51 | `Polar Stereographic projection for scenes with a center latitude greater than or equal to -63.0 degrees` | **Inverted inequality:** Selects `-63°S` to `+90°N` (almost all of Earth!). Should be **`less than or equal to -63.0 degrees`**. |
| **L8-DUH-5** | Sec. 5.2, p. 54 | `(REFLECTANCEW_MULT_BAND_n from the metadata).` / `(REFLECTANCE_ADD_BAND_N from the metadata).` | **Broken metadata key:** Spurious `W` (`REFLECTANCE_MULT_BAND_n` in `MTL.txt`) and inconsistent uppercase `N` (`_n`). |
| **L8-DUH-6** | Sec. 5.4, Table 5-1, p. 55 (graphic) | Cumulative sum above Bit 15: **`65553`**; prose: `"The gray shaded areas in Table 5-1 show the bits that are currently being populated"` | **Digit transposition** (`65553` → **`65535`** = $2^{16}-1$) and **inverted shading description** (populated bits `0–12` are white; unused `13–15` are gray diagonal-hatched). |
| **L8-DUH-7** | Sec. 5.4, Table 5-2, p. 57 | `Cirrus Confidence - Low: ... 2800, 2804, 2804, 2808, ... 3756, 3780 ...` | **Duplicates `2804` and omits valid value `3776`** (bits `11–12 = 01`, `9–10 = 11`, `5–6 = 10`; verified programmatically). |
| **L8-DUH-8** | App. A.2, Table A-2, pp. 72–74 | Dec 19, 2014 data row repeats verbatim atop pp. 72, 73, and 74; Mar 7 row splits mid-sentence across pp. 73–74 | **Table-header pagination bug:** First data row erroneously styled as a repeating table header. |
| **L8-DUH-9** | App. A.1 p. 69 vs. pp. 13, 68, 76 | p. 69: `implemented into the processing system in February 2017.` vs. p. 76: `the TIRS Stray Light anomaly has not been addressed` | **Stale internal contradiction:** Pre-2017 stray-light caveats remain verbatim on pp. 13, 68, and 76 in v5.0 (Nov 2019). |
| **L8-DUH-10** | App. A.3, pp. 77–78 | `The metadata field SENSOR_MODE indicates "TRUNCATION_OLI = "LOWER"` / `Path 139, Rows 202 to 2017` | **Two errata:** No `SENSOR_MODE` field exists in `MTL.txt` (key is `TRUNCATION_OLI = "LOWER"` inside `IMAGE_ATTRIBUTES`, plus unmatched quote); **`2017`** is a typo for **`217`** (WRS-2 has 248 rows). |

#### Medium Severity (17)

- **L8-DUH-11** (Fig. 1-1, p. 4): Lists **`8` bits** for both L1–3 and L4–5 MSS (actually **6-bit** `0–63`, decompressed pseudo-7-bit); `185 km` swath contradicts prose `190 km` (`183 km` for RBV/MSS).
- **L8-DUH-12** (Table 2-2, p. 11): `ETM+ Band` column reads **`78`** instead of **`8`**.
- **L8-DUH-13** (Sec. 2.2, p. 13): **`70,672` operating detectors** vs. `14 × (8×494 + 988) = 69,160` (`1,512` unexplained, `108/SCA`).
- **L8-DUH-14** (Table 2-3 & Fig. 2-7, p. 14): Prose `~30` rows vs. Fig. 2-7 **`~36` unvignetted rows**; Table 2-3 omits units (`K`) and places ETM+ `0.22` under `280 K` without stating reference temperature; Fig. 2-5 labels `"12-14- Blind"` unexplained.
- **L8-DUH-15** (Sec. 2.4, pp. 15–16): `"without the instruments... 2071 kg fully loaded with fuel"` creates tension with public dry (`1,512 kg`), hydrazine (`386 kg`), and launch (`2,623–2,780 kg`) figures unless instruments total `552–709 kg` (reconcile against LDCM mass report).
- **L8-DUH-16** (Sec. 2.1, p. 9): Calls X-band antenna *"an all-Earth omni antenna"* (actually a fixed **`120°` Earth-Coverage Antenna** horn).
- **L8-DUH-17** (Sec. 3.2.8 p. 35 & Sec. 3.2.10.1 p. 37): Two broken refs to *"Appendix A"* for focus/DOQ test sites (Appendix A is Known Issues).
- **L8-DUH-18** (Sec. 3.2.10.3 p. 39 & App. E p. 105): `NED` = *"Natural Elevation Data"* (official: **National Elevation Dataset**).
- **L8-DUH-19** (Sec. 3.3.1, p. 39): `UTC` = *"Universal Time Code"*, `UT1` = *"UTC Corrected"*, and `180 days` explained as `45 d before + 45 d after start date` (`= 90 d`; should be 45 d before start to 45 d after **end**).
- **L8-DUH-20** (Table 3-3, p. 40): Header `L8CPFyyyy1mm1dd1_yyyy2mm2 dd2_cc.nn` drops `C`, `0`, `_` and adds a space; `nn` *"starts with 00"* contradicts prose (`01`); uses pre-launch **2012** example.
- **L8-DUH-21** (Sec. 3.3.1.1, pp. 41–42): Heading cites `2012..._01.01`, body shows `2013..._01.05`; `Sensor_Name` lists OLI only despite combined `LC08CPF`.
- **L8-DUH-22** (Table 3-4, p. 42): `LS8BPF...` lacks `0` padding vs. `LC08CPF`/`LC08RLUT` (matches real `LO8BPF`/`LT8BPF` in `MTL.txt`); `Nn` typo.
- **L8-DUH-23** (Sec. 4.1.2, Fig. 4-1, pp. 45–46): Orphaned *"subsequent sections"* sentence; QAS *"Analysis"* vs. *"Assessment"*; RPS/GPS *"System"* vs. *"Subsystem"*; `DSW/DRE/DGC/DFP` undefined while `PCS/DMS/UI` absent from diagram.
- **L8-DUH-24** (Sec. 4.1.4.1 p. 47 & 4.2.1.2 p. 51 vs. App. C p. 95): Says **"13 files"**, omitting `_ANG.txt` (**14 files**).
- **L8-DUH-25** (App. A.2, pp. 71–73): `13:53:23` to `00:40:35` is **10 h 47 min ≈ 6.5 orbits**, *not* `"2 orbits"`; prose gives **Mar 9** vs. Table A-2 **Mar 7**; Fig. A-6 y-axis omits current units (mA).
- **L8-DUH-26** (App. B.1/B.3, pp. 87–88): Orphaned ADD text (*"TIRS LOS Model Creation algorithm"* missing); Fig. B-2 plots unexplained `Band 16`/`Band 17`; Figs. B-1/B-2 omit radian units.
- **L8-DUH-27** (App. E, pp. 104–106): Five wrong expansions — `L1Gt` *"Systemic"*, `NED` *"Natural Elevation Data"*, `NIST` *"for"*, `UT1`, `UTC`; `GPS` omits *Global Positioning System*.

#### Low Severity (13)

`L8-DUH-28` unmatched `[` in `IIQS` formula (p. 49) · `L8-DUH-29` `10:00` vs `10:11 a.m.` and `400/500/650/700` scenes/day drift · `L8-DUH-30` unexplained nominal vs. FWHM edges + TM/ETM+ `10.0–12.5 µm` (vs. `10.4–12.5`) · `L8-DUH-31` stray-light sign/`±0.8` vs `0.87 K` subset drift · `L8-DUH-32` Fig. A-4 `"185 km"` vs prose `190 km` · `L8-DUH-33` Fig. 4-3 shows `OLI-2`/`TIRS-2`/TM/MSS while caption mentions only L7 ETM+ · `L8-DUH-34` non-SI `srad`, `"OLI QA band"`, Table 5-3 row `0` = `ND` · `L8-DUH-35` `"the it the"`, `18 px × 30 m = 540 m` vs `500 m`, `18 m` vs `~20 m LE90` · `L8-DUH-36` typos (`publically`, `guiding principal`, `((NEdL))`, `ranged up 5 K`, `Mount Rainer`, missing spaces after commas, `De`) · `L8-DUH-37` incomplete `(Foga, S.)` & unlinked refs · `L8-DUH-38` `LSDS-809` / `LSDS-649` title drift · `L8-DUH-39` `"cross-track banding... not possible"` (along-track exists) & `"oversaturation (OLI only)"` · `L8-DUH-40` **URLs & retired C1**: `https://usgs.gov/landsat` (**TLS/DNS failure `000`**), `https://landsatlook.usgs.gov/viewer.html` (**HTTP `403`**), `http://www.sciencedirect.com/...S0034425717300421` (**HTTP `403`**), deprecated `http://` links (`trac.osgeo.org`, `doi.org`, `dx.doi.org`), legacy `/land-resources/nli/landsat/` paths (7×), and Collection 1 / LandsatLook Viewer (retired Dec 30, 2022 / Mar 13, 2025).

---

### C. Landsat 9 Data Users Handbook (`LSDS-2082` v1.0, February 2022) — 42 Issues

#### High Severity (11)

| ID | Location | Verbatim Quote | Issue & Authoritative Correction |
| :--- | :--- | :--- | :--- |
| **L9-DUH-1** | Sec. 3.2, p. 15 | `494 illuminated detectors per SCA, per band (988 for the Pan band); therefore, 70,672 operating detectors...` | **Arithmetic error (from LSDS-1574):** $14 \times (8\times494 + 988) = \mathbf{69{,}160}$ (off by `1,512`, i.e., `108/SCA`). |
| **L9-DUH-2** | Sec. 5.2.1 p. 52 & Sec. 6.2.1 p. 60 | `center latitude greater than or equal to -63.0 degrees` | **Inverted inequality:** Should be **`less than or equal to -63.0°`** (Antarctica). |
| **L9-DUH-3** | Fig. 8-2 fn., p. 68 (PDF p. 76) | `It indicates Band 8 data saturation in OLI / TIRS` | **Self-contradiction:** Both Fig. 8-2 row (`0-6, 8*` / `Band 1-7, 9`) and Table 5-6 show bit 8 is **Band 9 (Cirrus)**, not Band 8. Also writes `ETM` instead of `ETM+`. |
| **L9-DUH-4** | Sec. 6.2.3, p. 62 (all 24 filenames) | `LC09_L2TP_097018_20211118_20211118_02_T2_SR_B1.TIF` | **Invalid L2 level code:** `L2TP` does not exist in C2 (must be **`L2SP`** or **`L2SR`**). |
| **L9-DUH-5** | App. A.2, Table A-2, p. 78 | `16 \| Nov 14, 2021 \| ... 14,30,45,62,78,94` | **Wrong WRS-2 path:** Stepping `+16 mod 233` gives **`46`**, not `45`. |
| **L9-DUH-6** | Tables 5-2 p. 53 & 6-2 p. 61 | `LC09_L1TP_029030_20190729_20200827_02_T1` / `L2SP_...` | **Impossible pre-launch dates:** >2 yr before L9's Sep 27, 2021 launch (copied from L8 with `08`→`09`). |
| **L9-DUH-7** | Sec. 3.3, Table 3-1, p. 17 (PDF p. 25) | `300 K` and `310 K` rows are digit-for-digit identical (`0.047 0.002 0.042 0.075 \| 0.066 0.003 0.060 0.111`) | **Duplicate table row:** `NEΔT` decreases monotonically with temperature; `310 K` duplicates `300 K` (also `330/360 K` match in 10.8 µm and `320/330/360 K` max `0.116` in 12.0 µm — verify against final prelaunch report). |
| **L9-DUH-8** | Sec. 3.4, p. 19 (PDF p. 27) | `A 9×0.4 m deployable sun-tracking solar array...` | **Physically impossible area (`3.6 m²`):** Copied from `LSDS-1574` (`L8-DUH-3`). |
| **L9-DUH-9** | App. C, pp. 84–94 (PDF p. 102) | `-<LANDSAT_METADATA_FILE>` ... `+<LEVEL1_PROJECTION_PARAMETERS>` | **Invalid & truncated XML:** Pasted from Internet Explorer's viewer (`-`/`+` break parsers) with `<LEVEL1_PROJECTION_PARAMETERS>` collapsed, omitting all 9 child fields present in App. B. |
| **L9-DUH-10** | Sec. 9.3.1, Fig. 9-9 (p. 75, PDF p. 83) | `Aerosol Quality Analysis Band (ANG)` & `Level-1 Product Metadata File (xml) Surface Reflectance` | **Wrong labels in official screenshot:** `ANG` is Angle Coefficients (not `SR_QA_AEROSOL`), and SR XML is Level-2 (not Level-1). |
| **L9-DUH-11** | App. E, p. 106 & Sec. 4.3.1 p. 42 | `UT1   UTC Corrected` / `UTC   Universal Time Code` | **Wrong standard expansions:** **Universal Time 1** and **Coordinated Universal Time**. |

#### Medium Severity (18)

- **L9-DUH-12** (Sec. 9.3, pp. 73–77): **LandsatLook Viewer** retired **March 13, 2025** (STAC API remains active).
- **L9-DUH-13** (Sec. 4.2.9.3 p. 42 & App. B): Lists legacy C1 **`GLS2000`** DEM instead of Collection 2 composite DEM (early `LPGS_15.5.0` also emitted `"GLS2000"`).
- **L9-DUH-14** (LOF p. vii & Sec. 9.2.2–9.3.2, pp. 72–77): Systematic **figure-numbering break** — LOF skips `9-6` and `9-8` (`9-7, 9-9..9-13`) while body captions run `9-6..9-11`, offsetting every citation by `+1` or `+2`.
- **L9-DUH-15** (Sec. 8 p. 67 vs. Fig. 9-5 p. 73): Calls Bands `6,5,4` *"‘natural’ looking (false color)"* while Fig. 9-5 button reads `"Natural Color"`; also mislabels L9 sensors `OLI/OLI-2` and `TIRS/TIRS-2`.
- **L9-DUH-16** (Sec. 5.2.8 / 6.2.8 vs. Tables 5-3 / 6-3): Says *"checksum file is not distributed with the final product"* while listing `MD5` in file-extension tables and example lists (absent from Tables 5-1/6-1).
- **L9-DUH-17** (Fig. 6-1, p. 59): Copy-pasted legacy L4–7/C1 ESPA diagram (`BQA img`, `NCEP`, `TOMS`, `NARR`, `MERRA`, `L1G` omitting `L1TP`).
- **L9-DUH-18** (Sec. 3.3 p. 17 vs. Fig. 3-6 p. 18): Prose `~30` vs. diagram `~36 unvignetted rows`.
- **L9-DUH-19** (Sec. 4.2.2, pp. 33–34): TIRS-2 thermal-contrast collimator paragraph pasted verbatim into **OLI-2** Prelaunch.
- **L9-DUH-20** (Sec. 4.2.8, p. 38): Dangling ref to *"focus test sites... listed in Appendix A"* (Appendix A has only First Light & Underfly tables).
- **L9-DUH-21** (App. D.3, p. 96): Dangling ref to *"TIRS-2 LOS Model Creation algorithm"* (absent).
- **L9-DUH-22** (Sec. 4.3.1, p. 43): `180 days` misstated as `45 d before + 45 d after start date` (should be **end** date).
- **L9-DUH-23** (Sec. 4.3.1 vs. Table 4-3, p. 43): CPF initial version `01` (prose) vs. `00` (table).
- **L9-DUH-24** (Sec. 9.2.1–9.2.2, p. 72): Mispoints to `6.2.1`/`5.2.1` (format) instead of `6.2.2`/`5.2.2` (file lists).
- **L9-DUH-25** (Refs, p. 107): `Rice et al., 1993` and `Arvidson et al., 2006` omitted from bibliography; `(Foga, S.)` incomplete inline and missing `vol. 194, pp. 379–390`.
- **L9-DUH-26** (App. D, Figs. D-1/D-2, pp. 95–96): L8 copy-paste captions omit `-2`; Fig. D-2 shows unexplained `Band 16`/`Band 17` and unmapped `SCA-A/B/C`.
- **L9-DUH-27** (Sec. 7, p. 66): Cites `1982–1999` **`MERRA-2`** reanalysis (out-of-scope L4–7 copy-paste for L9 launched in 2021).
- **L9-DUH-28** (Figs. 9-4, 9-7, 9-11): Screenshots show **`LC08_`** scenes; Fig. 9-11 (published Feb 2022) displays future date `Aug 19th, 2022`.
- **L9-DUH-29** (App. D.9 p. 99 & App. E): Cites **BIH** (abolished Jan 1, 1988; replaced by **IERS**).

#### Low Severity (13)

`L9-DUH-30` Table 4-4 `"stars with 00"` & case drift · `L9-DUH-31` Table 4-5 `MM`/`mm` reused for month & minutes · `L9-DUH-32` LPGS `"For L1-7 products"`, missing `"to"`, Fig. 5-1 acronym drift & 6 undefined boxes · `L9-DUH-33` `"While..., however"`, `"volcanos"`, omits noting TIRS-2 has no `QA_RADSAT` bit · `L9-DUH-34` `"Natural Elevation Data"` (p. 42) · `L9-DUH-35` `"National Institute for Standards"` (pp. 26, 105) · `L9-DUH-36` App. E mismatches (`ERS`, `LSDS`, `MTL`, `URAD`, `ANG`, `CMGDEM`, `FMask`, `RLUT`, `FP-IT`, `0R`) · `L9-DUH-37` typos/spacing/punctuation (`March 5,1978`, `within in`, `((NEdL))`, `Landsat Produce Identifier`, etc.) · `L9-DUH-38` stale `"Final on-orbit results will be published..."` placeholder (p. 17) · `L9-DUH-39` omits **Nov 2021 NAND-flash SSR bad-block anomaly** & X-band modulation/LDPC details · `L9-DUH-40` `"+/- 100 days"` (means `~100 days`) · `L9-DUH-41` Fig. 1-1 stale open-ended L7 bar (decommissioned Jun 4, 2025) · `L9-DUH-42` App. B BPF end timestamps precede `SCENE_CENTER_TIME` (verify against `LSDS-1835`), plus `32+` bare `OLI`/`TIRS` labels omitting `-2`.

#### URL Notes (`LSDS-2082` v1.0)
- Redirecting legacy URLs: `https://landsat.usgs.gov/igs-network` → `https://landsat.usgs.gov/IGS/igs-network/`; `https://www.nasa.gov/press-release/nasa-usgs-release-first-landsat-9-images` → `https://www.nasa.gov/news-release/nasa-usgs-release-first-landsat-9-images/`; `https://doi.org/10.5066/P975CC9B` resolves cleanly to USGS EROS archive page (WAF-403 on bare `curl`).
- Retired UI: `https://landsatlook.usgs.gov/` (Viewer retired Mar 13, 2025).

# Data sources

Draft from Phase 0 (URLs and licenses checked 2026-12-05, see `docs/VERIFICATION.md`).
Census vintage is 2024 for every Census input (approved 2026-12-05). Download dates come
from `data/raw/manifest.json` (UTC; RI first, then CT and MA on the same day). Every file
is listed there with its URL, size and sha256.

| Source | URL pattern | Vintage | License | Attribution text | Downloaded |
|---|---|---|---|---|---|
| Census Cartographic Boundary — states (1:500k) | `https://www2.census.gov/geo/tiger/GENZ{Y}/shp/cb_{Y}_us_state_500k.zip` | 2024 | Public domain | US Census Bureau, Cartographic Boundary Files | 2026-12-05 |
| Census Cartographic Boundary — counties (1:500k) | `https://www2.census.gov/geo/tiger/GENZ{Y}/shp/cb_{Y}_us_county_500k.zip` | 2024 | Public domain | US Census Bureau, Cartographic Boundary Files | 2026-12-05 |
| TIGER/Line Primary & Secondary Roads | `https://www2.census.gov/geo/tiger/TIGER{Y}/PRISECROADS/tl_{Y}_{SS}_prisecroads.zip` | 2024 | Public domain | US Census Bureau, TIGER/Line Shapefiles | 2026-12-05 |
| TIGER/Line County Subdivisions | `https://www2.census.gov/geo/tiger/TIGER{Y}/COUSUB/tl_{Y}_{SS}_cousub.zip` | 2024 | Public domain | US Census Bureau, TIGER/Line Shapefiles | 2026-12-05 |
| TIGER/Line Places | `https://www2.census.gov/geo/tiger/TIGER{Y}/PLACE/tl_{Y}_{SS}_place.zip` | 2024 | Public domain | US Census Bureau, TIGER/Line Shapefiles | 2026-12-05 |
| TIGER/Line Area Hydrography | `https://www2.census.gov/geo/tiger/TIGER{Y}/AREAWATER/tl_{Y}_{SSCCC}_areawater.zip` | 2024 | Public domain | US Census Bureau, TIGER/Line Shapefiles | 2026-12-05 |
| TIGER/Line Feature Names (route numbers via TLID, docs/DECISIONS.md D3) | `https://www2.census.gov/geo/tiger/TIGER{Y}/FEATNAMES/tl_{Y}_{SSCCC}_featnames.zip` | 2024 | Public domain | US Census Bureau, TIGER/Line Shapefiles | 2026-12-05 |
| ACS 5-year, B01003_001E (total population) | `https://api.census.gov/data/{Y}/acs/acs5` (API key required) | 2024 | Public domain | US Census Bureau, American Community Survey 5-year estimates | 2026-12-05 |
| OpenStreetMap extracts (Geofabrik) | `https://download.geofabrik.de/north-america/us/{slug}/{slug}-latest.osm.pbf` | Geofabrik snapshot 2026-12-04 (`{slug}-261204.osm.pbf`) | ODbL 1.0 | Map data © OpenStreetMap contributors (ODbL), openstreetmap.org/copyright | 2026-12-05 |
| FHWA America's Byways (National Scenic Byways + All-American Roads) | `https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/FHWA_ScenicByways_08042026_gdb/FeatureServer/0` | updated Sept 2026 | Public domain (per item license) | Federal Highway Administration, America's Byways | 2026-12-05 (included, docs/DECISIONS.md D2) |
| Natural Earth admin-0 countries 1:10m (land outside the US, grey context) | `https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip` | v5.1.1 | Public domain | Made with Natural Earth (credit optional) | 2026-12-05 |

Fonts (not data, listed for completeness): Noto Sans v2.015, SIL OFL 1.1,
https://github.com/notofonts/latin-greek-cyrillic/releases/tag/NotoSans-v2.015

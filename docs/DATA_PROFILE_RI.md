# Data profile — RI

Generated 2026-12-05 by `python -m etl.py.profile_data RI` from schema `raw` (TIGER/Line 2024, ACS 5-year 2024, OSM Geofabrik snapshot in `data/raw/manifest.json`).

## 1. Roads (TIGER Primary & Secondary Roads)

### MTFCC × RTTYP

| MTFCC | RTTYP | features |
|---|---|---|
| S1100 | I | 16 |
| S1100 | M | 14 |
| S1100 | S | 27 |
| S1100 | U | 13 |
| S1200 | M | 713 |
| S1200 | O | 5 |
| S1200 | S | 383 |
| S1200 | U | 95 |

### 15 sample FULLNAME per RTTYP (most frequent first)

- **I**: `I- 95` (10); `I- 295` (4); `I- 195` (2)
- **M**: `Main St` (24); `Post Rd` (24); `Kingstown Rd` (17); `County Rd` (15); `Pawtucket Ave` (13); `Victory Hwy` (13); `Nooseneck Hill Rd` (12); `S County Trl` (12); `Eddie Dowling Hwy` (11); `Frenchtown Rd` (9); `Ashaway Rd` (8); `Atwood Ave` (8); `Centerville Rd` (8); `Kersey St` (8); `Providence St` (8)
- **O**: `Rte 102` (2); `Rte 116` (2); `Rte 1a` (1)
- **S**: `State Rte 114` (36); `State Rte 5` (26); `State Rte 2` (23); `State Rte 103` (19); `State Rte 138` (19); `State Rte 108` (16); `State Rte 122` (15); `State Rte 1a` (15); `State Rte 104` (13); `State Rte 15` (13); `State Rte 33` (13); `State Rte 146` (12); `State Rte 115` (11); `State Rte 3` (10); `State Rte 126` (9)
- **U**: `US Hwy 1` (49); `US Hwy 44` (23); `US Hwy 1 Alt` (15); `US Hwy 6` (15); `US Hwy 6 Alt` (3); `US Hwy 6 Bus` (3)

### `ref` regex on FULLNAME

Regex: `^(?:I- ?|US Hwy |State Rte |State Hwy |Rte )(\d+[A-Za-z]?)\y`

| RTTYP | features | regex failed | % failed |
|---|---|---|---|
| I | 16 | 0 | 0.0 |
| M | 727 | 727 | 100.0 |
| O | 5 | 0 | 0.0 |
| S | 410 | 0 | 0.0 |
| U | 108 | 0 | 0.0 |

Failures for RTTYP I/U/S:

_none_

### Route numbers hidden behind local names (FEATNAMES)

PRISECROADS stores one name per feature. FEATNAMES lists every name of every edge (TLID); joining feature → its edges → all names of those edges recovers route numbers such as `US Hwy 1` behind `Post Rd`.

| RTTYP | MTFCC | features | with a route-number name | % |
|---|---|---|---|---|
| I | S1100 | 16 | 16 | 100.0 |
| M | S1100 | 14 | 13 | 92.9 |
| M | S1200 | 713 | 695 | 97.5 |
| O | S1200 | 5 | 5 | 100.0 |
| S | S1100 | 27 | 27 | 100.0 |
| S | S1200 | 383 | 383 | 100.0 |
| U | S1100 | 13 | 13 | 100.0 |
| U | S1200 | 95 | 95 | 100.0 |

Features whose highest route class carries more than one number (e.g. a long `Main St` feature that is RI-102 in one town and RI-3 in another):

| features with a route | ambiguous | % |
|---|---|---|
| 1247 | 154 | 12.3 |

## 2. Places

| source | features |
|---|---|
| TIGER COUSUB | 40 |
| TIGER COUSUB (functional, FUNCSTAT not F/N/S) | 39 |
| TIGER PLACE | 36 |
| TIGER PLACE by LSAD 25 | 8 |
| TIGER PLACE by LSAD 57 | 28 |
| OSM place=town | 31 |
| OSM place=village | 60 |
| OSM place=city | 8 |

LSAD 25 = city, 43 = town, 57 = CDP (census-designated place) [asumsi: LSAD code meanings from TIGER technical documentation, not re-read].

### Duplicate / clashing names

Names present in both COUSUB and PLACE (a city counted twice if both are used):

| name | appears as |
|---|---|
| Central Falls | COUSUB Central Falls city, PLACE Central Falls city |
| Charlestown | COUSUB Charlestown town, PLACE Charlestown CDP |
| Cranston | COUSUB Cranston city, PLACE Cranston city |
| East Providence | COUSUB East Providence city, PLACE East Providence city |
| Hopkinton | COUSUB Hopkinton town, PLACE Hopkinton CDP |
| Newport | COUSUB Newport city, PLACE Newport city |
| Pawtucket | COUSUB Pawtucket city, PLACE Pawtucket city |
| Providence | COUSUB Providence city, PLACE Providence city |
| Tiverton | COUSUB Tiverton town, PLACE Tiverton CDP |
| Warwick | COUSUB Warwick city, PLACE Warwick city |
| Westerly | COUSUB Westerly town, PLACE Westerly CDP |
| Woonsocket | COUSUB Woonsocket city, PLACE Woonsocket city |

OSM place nodes sharing one name:

_none_

## 3. City points: Option A vs Option B (PRD §8.2)

- **Option A**: OSM `place=city|town` node inside the town polygon with the same name, population from ACS for that COUSUB GEOID.
- **Option B**: COUSUB internal point (`INTPTLAT/INTPTLON`), name and population from Census.

| COUSUB towns | with matching OSM node | OSM city/town nodes | OSM nodes without a COUSUB match | median A↔B distance km | max A↔B distance km |
|---|---|---|---|---|---|
| 39 | 39 | 39 | 0 | 2.54 | 7.58 |

Largest A↔B distances (where the Census internal point is far from the town centre people know):

| town | km |
|---|---|
| Exeter | 7.58 |
| Foster | 7.48 |
| Westerly | 6.37 |
| South Kingstown | 4.94 |
| East Greenwich | 4.58 |
| Narragansett | 4.50 |
| Lincoln | 4.38 |
| Cranston | 4.17 |

Must-have places:

| name | in COUSUB (B) | OSM city/town (A) |
|---|---|---|
| Providence | True | True |
| Warwick | True | True |
| Cranston | True | True |
| Pawtucket | True | True |
| Newport | True | True |

## 4. Rest areas, services, fuel (OSM)

| type | mapped as | count |
|---|---|---|
| fuel | area | 114 |
| fuel | node | 106 |
| rest_area | area | 4 |
| rest_area | node | 2 |
| services | area | 1 |

## 5. Water

| source | polygons | total km² | polygons ≥ 0.25 km² |
|---|---|---|---|
| OSM natural=water / water=* | 3144 | 149.7 | 97 |
| TIGER AREAWATER | 4669 | 1324.3 | 118 |

## 6. Scenic byways (FHWA America's Byways)

| name | designation | year designated | length km |
|---|---|---|---|
| Revolutionary Heritage Byway | NSB | 2021 | 9.5 |

Source: FHWA layer `FHWA_ScenicByways_08042026_gdb`, item license 'public domain', updated September 2026 (docs/VERIFICATION.md §8).


# Data profile — CT

Generated 2026-12-05 by `python -m etl.py.profile_data CT` from schema `raw` (TIGER/Line 2024, ACS 5-year 2024, OSM Geofabrik snapshot in `data/raw/manifest.json`).

## 1. Roads (TIGER Primary & Secondary Roads)

### MTFCC × RTTYP

| MTFCC | RTTYP | features |
|---|---|---|
| S1100 | I | 48 |
| S1100 | M | 124 |
| S1100 | S | 65 |
| S1100 | U | 39 |
| S1200 | M | 1978 |
| S1200 | O | 4 |
| S1200 | S | 776 |
| S1200 | U | 228 |

### 15 sample FULLNAME per RTTYP (most frequent first)

- **I**: `I- 84` (16); `I- 95` (10); `I- 691` (6); `I- 91` (6); `I- 395` (4); `I- 291` (2); `I- 384` (2); `I- 684` (2)
- **M**: `Main St` (106); `E Main St` (39); `S Main St` (29); `Governor John Davis Lodge Tpke` (26); `Connecticut Tpke` (25); `N Main St` (23); `Boston Post Rd` (20); `W Main St` (19); `East St` (16); `Elm St` (14); `South St` (12); `West St` (12); `Bridge St` (11); `Danbury Rd` (11); `North St` (11)
- **O**: `Rte 171` (2); `Rte 198` (1); `Rte 39 N` (1)
- **S**: `State Hwy 17` (23); `State Hwy 66` (21); `State Hwy 12` (17); `State Hwy 32` (17); `State Hwy 15` (16); `State Hwy 34` (16); `State Hwy 72` (14); `State Hwy 8` (14); `State Hwy 2` (13); `State Hwy 113` (12); `State Hwy 110` (11); `State Hwy 190` (11); `State Hwy 109` (10); `State Hwy 136` (10); `State Hwy 63` (10)
- **U**: `US Hwy 1` (89); `US Hwy 6` (74); `US Hwy 202` (29); `US Hwy 44` (27); `US Hwy 7` (25); `US Hwy 5` (22); `US Hwy 1a` (1)

### `ref` regex on FULLNAME

Regex: `^(?:I- ?|US Hwy |State Rte |State Hwy |Rte )(\d+[A-Za-z]?)\y`

| RTTYP | features | regex failed | % failed |
|---|---|---|---|
| I | 48 | 0 | 0.0 |
| M | 2102 | 2102 | 100.0 |
| O | 4 | 0 | 0.0 |
| S | 841 | 0 | 0.0 |
| U | 267 | 0 | 0.0 |

Failures for RTTYP I/U/S:

_none_

### Route numbers hidden behind local names (FEATNAMES)

PRISECROADS stores one name per feature. FEATNAMES lists every name of every edge (TLID); joining feature → its edges → all names of those edges recovers route numbers such as `US Hwy 1` behind `Post Rd`.

| RTTYP | MTFCC | features | with a route-number name | % |
|---|---|---|---|---|
| I | S1100 | 48 | 48 | 100.0 |
| M | S1100 | 124 | 81 | 65.3 |
| M | S1200 | 1978 | 395 | 20.0 |
| O | S1200 | 4 | 4 | 100.0 |
| S | S1100 | 65 | 9 | 13.8 |
| S | S1200 | 776 | 51 | 6.6 |
| U | S1100 | 39 | 39 | 100.0 |
| U | S1200 | 228 | 228 | 100.0 |

Features whose highest route class carries more than one number (e.g. a long `Main St` feature that is RI-102 in one town and RI-3 in another):

| features with a route | ambiguous | % |
|---|---|---|
| 855 | 83 | 9.7 |

## 2. Places

| source | features |
|---|---|
| TIGER COUSUB | 174 |
| TIGER COUSUB (functional, FUNCSTAT not F/N/S) | 169 |
| TIGER PLACE | 215 |
| TIGER PLACE by LSAD 21 | 10 |
| TIGER PLACE by LSAD 00 | 1 |
| TIGER PLACE by LSAD 25 | 19 |
| TIGER PLACE by LSAD 57 | 185 |
| OSM place=town | 108 |
| OSM place=village | 223 |
| OSM place=city | 17 |

LSAD 25 = city, 43 = town, 57 = CDP (census-designated place) [asumsi: LSAD code meanings from TIGER technical documentation, not re-read].

### Duplicate / clashing names

Names present in both COUSUB and PLACE (a city counted twice if both are used):

| name | appears as |
|---|---|
| Ansonia | COUSUB Ansonia town, PLACE Ansonia city |
| Bethel | COUSUB Bethel town, PLACE Bethel CDP |
| Bridgeport | COUSUB Bridgeport town, PLACE Bridgeport city |
| Bridgewater | COUSUB Bridgewater town, PLACE Bridgewater CDP |
| Bristol | COUSUB Bristol town, PLACE Bristol city |
| Brooklyn | COUSUB Brooklyn town, PLACE Brooklyn CDP |
| Canaan | COUSUB Canaan town, PLACE Canaan CDP |
| Clinton | COUSUB Clinton town, PLACE Clinton CDP |
| Colchester | COUSUB Colchester town, PLACE Colchester CDP |
| Cornwall | COUSUB Cornwall town, PLACE Cornwall CDP |
| County subdivisions not defined | COUSUB County subdivisions not defined, COUSUB County subdivisions not defined, COUSUB County subdivisions not defined, COUSUB County subdivisions not defined, COUSUB County subdivisions not defined |
| Danbury | COUSUB Danbury town, PLACE Danbury city |
| Derby | COUSUB Derby town, PLACE Derby city |
| Durham | COUSUB Durham town, PLACE Durham CDP |
| East Hampton | COUSUB East Hampton town, PLACE East Hampton CDP |
| East Hartford | COUSUB East Hartford town, PLACE East Hartford CDP |
| East Haven | COUSUB East Haven town, PLACE East Haven CDP |
| Greenwich | COUSUB Greenwich town, PLACE Greenwich CDP |
| Groton | COUSUB Groton town, PLACE Groton city |
| Hartford | COUSUB Hartford town, PLACE Hartford city |
| Litchfield | COUSUB Litchfield town, PLACE Litchfield borough |
| Long Hill | PLACE Long Hill CDP, PLACE Long Hill CDP |
| Manchester | COUSUB Manchester town, PLACE Manchester CDP |
| Meriden | COUSUB Meriden town, PLACE Meriden city |
| Middletown | COUSUB Middletown town, PLACE Middletown city |
| Naugatuck | COUSUB Naugatuck town, PLACE Naugatuck borough |
| New Britain | COUSUB New Britain town, PLACE New Britain city |
| New Canaan | COUSUB New Canaan town, PLACE New Canaan CDP |
| New Haven | COUSUB New Haven town, PLACE New Haven city |
| Newington | COUSUB Newington town, PLACE Newington CDP |
| New London | COUSUB New London town, PLACE New London city |
| New Milford | COUSUB New Milford town, PLACE New Milford CDP |
| Newtown | COUSUB Newtown town, PLACE Newtown borough |
| Norfolk | COUSUB Norfolk town, PLACE Norfolk CDP |
| North Haven | COUSUB North Haven town, PLACE North Haven CDP |
| Norwalk | COUSUB Norwalk town, PLACE Norwalk city |
| Norwich | COUSUB Norwich town, PLACE Norwich city |
| Orange | COUSUB Orange town, PLACE Orange CDP |
| Portland | COUSUB Portland town, PLACE Portland CDP |
| Putnam | COUSUB Putnam town, PLACE Putnam CDP |
| Ridgefield | COUSUB Ridgefield town, PLACE Ridgefield CDP |
| Sharon | COUSUB Sharon town, PLACE Sharon CDP |
| Shelton | COUSUB Shelton town, PLACE Shelton city |
| Sherman | COUSUB Sherman town, PLACE Sherman CDP |
| Somers | COUSUB Somers town, PLACE Somers CDP |
| Stamford | COUSUB Stamford town, PLACE Stamford city |
| Stonington | COUSUB Stonington town, PLACE Stonington borough |
| Thomaston | COUSUB Thomaston town, PLACE Thomaston CDP |
| Torrington | COUSUB Torrington town, PLACE Torrington city |
| Waterbury | COUSUB Waterbury town, PLACE Waterbury city |
| Waterford | COUSUB Waterford town, PLACE Waterford CDP |
| Watertown | COUSUB Watertown town, PLACE Watertown CDP |
| West Hartford | COUSUB West Hartford town, PLACE West Hartford CDP |
| West Haven | COUSUB West Haven town, PLACE West Haven city |
| Weston | COUSUB Weston town, PLACE Weston CDP |
| Wethersfield | COUSUB Wethersfield town, PLACE Wethersfield CDP |
| Windsor Locks | COUSUB Windsor Locks town, PLACE Windsor Locks CDP |

OSM place nodes sharing one name:

| name | nodes | place values |
|---|---|---|
| Long Hill | 2 | village,village |
| Long Ridge | 2 | village,village |
| Riverside | 2 | village,village |

## 3. City points: Option A vs Option B (PRD §8.2)

- **Option A**: OSM `place=city|town` node inside the town polygon with the same name, population from ACS for that COUSUB GEOID.
- **Option B**: COUSUB internal point (`INTPTLAT/INTPTLON`), name and population from Census.

| COUSUB towns | with matching OSM node | OSM city/town nodes | OSM nodes without a COUSUB match | median A↔B distance km | max A↔B distance km |
|---|---|---|---|---|---|
| 169 | 120 | 125 | 5 | 1.99 | 7.55 |

Largest A↔B distances (where the Census internal point is far from the town centre people know):

| town | km |
|---|---|
| Madison | 7.55 |
| Guilford | 6.58 |
| East Haddam | 6.36 |
| Portland | 5.18 |
| Glastonbury | 5.18 |
| Woodstock | 4.49 |
| East Windsor | 4.23 |
| North Branford | 4.08 |

Must-have places:

| name | in COUSUB (B) | OSM city/town (A) |
|---|---|---|
| Providence | False | False |
| Warwick | False | False |
| Cranston | False | False |
| Pawtucket | False | False |
| Newport | False | False |

## 4. Rest areas, services, fuel (OSM)

| type | mapped as | count |
|---|---|---|
| fuel | area | 750 |
| fuel | node | 393 |
| rest_area | area | 16 |
| services | area | 24 |
| services | node | 2 |

## 5. Water

| source | polygons | total km² | polygons ≥ 0.25 km² |
|---|---|---|---|
| TIGER AREAWATER | 2340 | 1816.6 | 279 |
| OSM natural=water / water=* | 23401 | 465.2 | 262 |

## 6. Scenic byways (FHWA America's Byways)

| name | designation | year designated | length km |
|---|---|---|---|
| Connecticut State Route 169 | NSB | 1996 | 51.1 |
| Merritt Parkway | NSB | 1996 | 60.4 |

Source: FHWA layer `FHWA_ScenicByways_08042026_gdb`, item license 'public domain', updated September 2026 (docs/VERIFICATION.md §8).


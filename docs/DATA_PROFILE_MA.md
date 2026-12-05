# Data profile — MA

Generated 2026-12-05 by `python -m etl.py.profile_data MA` from schema `raw` (TIGER/Line 2024, ACS 5-year 2024, OSM Geofabrik snapshot in `data/raw/manifest.json`).

## 1. Roads (TIGER Primary & Secondary Roads)

### MTFCC × RTTYP

| MTFCC | RTTYP | features |
|---|---|---|
| S1100 | I | 112 |
| S1100 | M | 137 |
| S1100 | S | 88 |
| S1100 | U | 30 |
| S1200 | M | 3452 |
| S1200 | O | 13 |
| S1200 | S | 1757 |
| S1200 | U | 393 |

### 15 sample FULLNAME per RTTYP (most frequent first)

- **I**: `I- 495` (24); `I- 90` (23); `I- 93` (19); `I- 95` (16); `I- 91` (6); `I- 195` (4); `I- 290` (4); `I- 84` (4); `I- 190` (2); `I- 291` (2); `I- 295` (2); `I- 391` (2); `I- 395` (2); `I- 93 Nb Hov Lane` (1); `I- 93 Sb Hov Lane` (1)
- **M**: `Main St` (216); `Washington St` (70); `S Main St` (46); `N Main St` (41); `E Main St` (40); `Pleasant St` (31); `Broadway` (30); `W Main St` (28); `South St` (27); `Summer St` (27); `West St` (27); `Elm St` (24); `Massachusetts Tpke` (23); `Central St` (22); `Blue Star Memorial Hwy` (21)
- **O**: `Rte 6a` (6); `Old Rte 2` (3); `Rte 137` (1); `Rte 28` (1); `Rte 8 A` (1); `Rte 8a N` (1)
- **S**: `State Rte 28` (134); `State Rte 9` (69); `State Rte 2` (66); `State Rte 3 Alt` (60); `State Rte 2 Alt` (48); `State Rte 140` (47); `State Rte 110` (39); `State Rte 123` (39); `State Rte 10` (32); `State Rte 16` (31); `State Rte 12` (30); `State Rte 113` (29); `State Rte 138` (27); `State Rte 18` (27); `State Rte 1a` (27)
- **U**: `US Hwy 20` (100); `US Hwy 6` (68); `US Hwy 202` (41); `US Hwy 1` (40); `US Hwy 7` (36); `US Hwy 3` (30); `US Hwy 1 Alt` (28); `US Hwy 5` (27); `US Rte 1` (18); `US Rte 44` (14); `US Hwy 44` (11); `US Rte 20` (6); `US Rte 6` (4)

### `ref` regex on FULLNAME

Regex: `^(?:I- ?|US Hwy |State Rte |State Hwy |Rte )(\d+[A-Za-z]?)\y`

| RTTYP | features | regex failed | % failed |
|---|---|---|---|
| I | 112 | 0 | 0.0 |
| M | 3589 | 3586 | 99.9 |
| O | 13 | 3 | 23.1 |
| S | 1845 | 8 | 0.4 |
| U | 423 | 42 | 9.9 |

Failures for RTTYP I/U/S:

| RTTYP | FULLNAME | features |
|---|---|---|
| U | US Rte 1 | 18 |
| U | US Rte 44 | 14 |
| U | US Rte 20 | 6 |
| S | State Hwy Rte 6 | 5 |
| U | US Rte 6 | 4 |
| S | State Rd W | 1 |
| S | State Rd Bypass | 1 |
| S | State Rd E | 1 |

### Route numbers hidden behind local names (FEATNAMES)

PRISECROADS stores one name per feature. FEATNAMES lists every name of every edge (TLID); joining feature → its edges → all names of those edges recovers route numbers such as `US Hwy 1` behind `Post Rd`.

| RTTYP | MTFCC | features | with a route-number name | % |
|---|---|---|---|---|
| I | S1100 | 112 | 112 | 100.0 |
| M | S1100 | 137 | 133 | 97.1 |
| M | S1200 | 3452 | 3253 | 94.2 |
| O | S1200 | 13 | 13 | 100.0 |
| S | S1100 | 88 | 86 | 97.7 |
| S | S1200 | 1757 | 1740 | 99.0 |
| U | S1100 | 30 | 30 | 100.0 |
| U | S1200 | 393 | 363 | 92.4 |

Features whose highest route class carries more than one number (e.g. a long `Main St` feature that is RI-102 in one town and RI-3 in another):

| features with a route | ambiguous | % |
|---|---|---|
| 5730 | 803 | 14.0 |

## 2. Places

| source | features |
|---|---|
| TIGER COUSUB | 357 |
| TIGER COUSUB (functional, FUNCSTAT not F/N/S) | 351 |
| TIGER PLACE | 248 |
| TIGER PLACE by LSAD 25 | 58 |
| TIGER PLACE by LSAD 57 | 190 |
| OSM place=town | 191 |
| OSM place=village | 214 |
| OSM place=city | 42 |

LSAD 25 = city, 43 = town, 57 = CDP (census-designated place) [asumsi: LSAD code meanings from TIGER technical documentation, not re-read].

### Duplicate / clashing names

Names present in both COUSUB and PLACE (a city counted twice if both are used):

| name | appears as |
|---|---|
| Abington | COUSUB Abington town, PLACE Abington CDP |
| Adams | COUSUB Adams town, PLACE Adams CDP |
| Agawam Town | COUSUB Agawam Town city, PLACE Agawam Town city |
| Amesbury | COUSUB Amesbury city, PLACE Amesbury city |
| Amherst Town | COUSUB Amherst Town city, PLACE Amherst Town city |
| Andover | COUSUB Andover town, PLACE Andover CDP |
| Arlington | COUSUB Arlington town, PLACE Arlington CDP |
| Athol | COUSUB Athol town, PLACE Athol CDP |
| Attleboro | COUSUB Attleboro city, PLACE Attleboro city |
| Ayer | COUSUB Ayer town, PLACE Ayer CDP |
| Barnstable Town | COUSUB Barnstable Town city, PLACE Barnstable Town city |
| Barre | COUSUB Barre town, PLACE Barre CDP |
| Belchertown | COUSUB Belchertown town, PLACE Belchertown CDP |
| Bellingham | COUSUB Bellingham town, PLACE Bellingham CDP |
| Belmont | COUSUB Belmont town, PLACE Belmont CDP |
| Beverly | COUSUB Beverly city, PLACE Beverly city |
| Blandford | COUSUB Blandford town, PLACE Blandford CDP |
| Boston | COUSUB Boston city, PLACE Boston city |
| Bourne | COUSUB Bourne town, PLACE Bourne CDP |
| Boxford | COUSUB Boxford town, PLACE Boxford CDP |
| Braintree Town | COUSUB Braintree Town city, PLACE Braintree Town city |
| Brewster | COUSUB Brewster town, PLACE Brewster CDP |
| Bridgewater Town | COUSUB Bridgewater Town city, PLACE Bridgewater Town city |
| Brockton | COUSUB Brockton city, PLACE Brockton city |
| Brookfield | COUSUB Brookfield town, PLACE Brookfield CDP |
| Brookline | COUSUB Brookline town, PLACE Brookline CDP |
| Burlington | COUSUB Burlington town, PLACE Burlington CDP |
| Cambridge | COUSUB Cambridge city, PLACE Cambridge city |
| Chatham | COUSUB Chatham town, PLACE Chatham CDP |
| Chelsea | COUSUB Chelsea city, PLACE Chelsea city |
| Cheshire | COUSUB Cheshire town, PLACE Cheshire CDP |
| Chester | COUSUB Chester town, PLACE Chester CDP |
| Chicopee | COUSUB Chicopee city, PLACE Chicopee city |
| Clinton | COUSUB Clinton town, PLACE Clinton CDP |
| County subdivisions not defined | COUSUB County subdivisions not defined, COUSUB County subdivisions not defined, COUSUB County subdivisions not defined, COUSUB County subdivisions not defined, COUSUB County subdivisions not defined, COUSUB County subdivisions not defined |
| Danvers | COUSUB Danvers town, PLACE Danvers CDP |
| Dedham | COUSUB Dedham town, PLACE Dedham CDP |
| Deerfield | COUSUB Deerfield town, PLACE Deerfield CDP |
| Dennis | COUSUB Dennis town, PLACE Dennis CDP |
| Dover | COUSUB Dover town, PLACE Dover CDP |
| Duxbury | COUSUB Duxbury town, PLACE Duxbury CDP |
| East Brookfield | COUSUB East Brookfield town, PLACE East Brookfield CDP |
| Easthampton | COUSUB Easthampton city, PLACE Easthampton city |
| Edgartown | COUSUB Edgartown town, PLACE Edgartown CDP |
| Essex | COUSUB Essex town, PLACE Essex CDP |
| Everett | COUSUB Everett city, PLACE Everett city |
| Fall River | COUSUB Fall River city, PLACE Fall River city |
| Falmouth | COUSUB Falmouth town, PLACE Falmouth CDP |
| Fitchburg | COUSUB Fitchburg city, PLACE Fitchburg city |
| Foxborough | COUSUB Foxborough town, PLACE Foxborough CDP |
| Framingham | COUSUB Framingham city, PLACE Framingham city |
| Franklin Town | COUSUB Franklin Town city, PLACE Franklin Town city |
| Gardner | COUSUB Gardner city, PLACE Gardner city |
| Gloucester | COUSUB Gloucester city, PLACE Gloucester city |
| Granby | COUSUB Granby town, PLACE Granby CDP |
| Great Barrington | COUSUB Great Barrington town, PLACE Great Barrington CDP |
| Greenfield | COUSUB Greenfield city, PLACE Greenfield city |
| Groton | COUSUB Groton town, PLACE Groton CDP |
| Hanson | COUSUB Hanson town, PLACE Hanson CDP |
| Hatfield | COUSUB Hatfield town, PLACE Hatfield CDP |
| Haverhill | COUSUB Haverhill city, PLACE Haverhill city |
| Hingham | COUSUB Hingham town, PLACE Hingham CDP |
| Holbrook | COUSUB Holbrook town, PLACE Holbrook CDP |
| Holland | COUSUB Holland town, PLACE Holland CDP |
| Holyoke | COUSUB Holyoke city, PLACE Holyoke city |
| Hopedale | COUSUB Hopedale town, PLACE Hopedale CDP |
| Hopkinton | COUSUB Hopkinton town, PLACE Hopkinton CDP |
| Hudson | COUSUB Hudson town, PLACE Hudson CDP |
| Hull | COUSUB Hull town, PLACE Hull CDP |
| Huntington | COUSUB Huntington town, PLACE Huntington CDP |
| Ipswich | COUSUB Ipswich town, PLACE Ipswich CDP |
| Kingston | COUSUB Kingston town, PLACE Kingston CDP |
| Lawrence | COUSUB Lawrence city, PLACE Lawrence city |
| Lee | COUSUB Lee town, PLACE Lee CDP |
| Lenox | COUSUB Lenox town, PLACE Lenox CDP |
| Leominster | COUSUB Leominster city, PLACE Leominster city |
| Lexington | COUSUB Lexington town, PLACE Lexington CDP |
| Longmeadow | COUSUB Longmeadow town, PLACE Longmeadow CDP |
| Lowell | COUSUB Lowell city, PLACE Lowell city |
| Lunenburg | COUSUB Lunenburg town, PLACE Lunenburg CDP |
| Lynn | COUSUB Lynn city, PLACE Lynn city |
| Lynnfield | COUSUB Lynnfield town, PLACE Lynnfield CDP |
| Malden | COUSUB Malden city, PLACE Malden city |
| Marblehead | COUSUB Marblehead town, PLACE Marblehead CDP |
| Marlborough | COUSUB Marlborough city, PLACE Marlborough city |
| Marshfield | COUSUB Marshfield town, PLACE Marshfield CDP |
| Maynard | COUSUB Maynard town, PLACE Maynard CDP |
| Medfield | COUSUB Medfield town, PLACE Medfield CDP |
| Medford | COUSUB Medford city, PLACE Medford city |
| Melrose | COUSUB Melrose city, PLACE Melrose city |
| Methuen | COUSUB Methuen city, PLACE Methuen city |
| Milford | COUSUB Milford town, PLACE Milford CDP |
| Milton | COUSUB Milton town, PLACE Milton CDP |
| Nahant | COUSUB Nahant town, PLACE Nahant CDP |
| Nantucket | COUSUB Nantucket town, PLACE Nantucket CDP |
| Needham | COUSUB Needham town, PLACE Needham CDP |
| New Bedford | COUSUB New Bedford city, PLACE New Bedford city |
| Newburyport | COUSUB Newburyport city, PLACE Newburyport city |
| Newton | COUSUB Newton city, PLACE Newton city |
| North Adams | COUSUB North Adams city, PLACE North Adams city |
| Northampton | COUSUB Northampton city, PLACE Northampton city |
| North Attleborough Town | COUSUB North Attleborough Town city, PLACE North Attleborough Town city |
| Northborough | COUSUB Northborough town, PLACE Northborough CDP |
| North Brookfield | COUSUB North Brookfield town, PLACE North Brookfield CDP |
| Northfield | COUSUB Northfield town, PLACE Northfield CDP |
| Norwood | COUSUB Norwood town, PLACE Norwood CDP |
| Oak Bluffs | COUSUB Oak Bluffs town, PLACE Oak Bluffs CDP |
| Orange | COUSUB Orange town, PLACE Orange CDP |
| Orleans | COUSUB Orleans town, PLACE Orleans CDP |
| Oxford | COUSUB Oxford town, PLACE Oxford CDP |
| Palmer Town | COUSUB Palmer Town city, PLACE Palmer Town city |
| Peabody | COUSUB Peabody city, PLACE Peabody city |
| Pepperell | COUSUB Pepperell town, PLACE Pepperell CDP |
| Petersham | COUSUB Petersham town, PLACE Petersham CDP |
| Pittsfield | COUSUB Pittsfield city, PLACE Pittsfield city |
| Plymouth | COUSUB Plymouth town, PLACE Plymouth CDP |
| Provincetown | COUSUB Provincetown town, PLACE Provincetown CDP |
| Quincy | COUSUB Quincy city, PLACE Quincy city |
| Randolph Town | COUSUB Randolph Town city, PLACE Randolph Town city |
| Reading | COUSUB Reading town, PLACE Reading CDP |
| Revere | COUSUB Revere city, PLACE Revere city |
| Rockport | COUSUB Rockport town, PLACE Rockport CDP |
| Rowley | COUSUB Rowley town, PLACE Rowley CDP |
| Russell | COUSUB Russell town, PLACE Russell CDP |
| Rutland | COUSUB Rutland town, PLACE Rutland CDP |
| Salem | COUSUB Salem city, PLACE Salem city |
| Salisbury | COUSUB Salisbury town, PLACE Salisbury CDP |
| Sandwich | COUSUB Sandwich town, PLACE Sandwich CDP |
| Saugus | COUSUB Saugus town, PLACE Saugus CDP |
| Scituate | COUSUB Scituate town, PLACE Scituate CDP |
| Sharon | COUSUB Sharon town, PLACE Sharon CDP |
| Shirley | COUSUB Shirley town, PLACE Shirley CDP |
| Somerset | COUSUB Somerset town, PLACE Somerset CDP |
| Somerville | COUSUB Somerville city, PLACE Somerville city |
| Southbridge Town | COUSUB Southbridge Town city, PLACE Southbridge Town city |
| Spencer | COUSUB Spencer town, PLACE Spencer CDP |
| Springfield | COUSUB Springfield city, PLACE Springfield city |
| Stoneham | COUSUB Stoneham town, PLACE Stoneham CDP |
| Sturbridge | COUSUB Sturbridge town, PLACE Sturbridge CDP |
| Swampscott | COUSUB Swampscott town, PLACE Swampscott CDP |
| Taunton | COUSUB Taunton city, PLACE Taunton city |
| Topsfield | COUSUB Topsfield town, PLACE Topsfield CDP |
| Townsend | COUSUB Townsend town, PLACE Townsend CDP |
| Upton | COUSUB Upton town, PLACE Upton CDP |
| Wakefield | COUSUB Wakefield town, PLACE Wakefield CDP |
| Walpole | COUSUB Walpole town, PLACE Walpole CDP |
| Waltham | COUSUB Waltham city, PLACE Waltham city |
| Ware | COUSUB Ware town, PLACE Ware CDP |
| Warren | COUSUB Warren town, PLACE Warren CDP |
| Watertown | COUSUB Watertown city, PLACE Watertown city |
| Webster | COUSUB Webster town, PLACE Webster CDP |
| Wellesley | COUSUB Wellesley town, PLACE Wellesley CDP |
| Westborough | COUSUB Westborough town, PLACE Westborough CDP |
| West Brookfield | COUSUB West Brookfield town, PLACE West Brookfield CDP |
| Westfield | COUSUB Westfield city, PLACE Westfield city |
| West Springfield Town | COUSUB West Springfield Town city, PLACE West Springfield Town city |
| Weymouth Town | COUSUB Weymouth Town city, PLACE Weymouth Town city |
| Wilbraham | COUSUB Wilbraham town, PLACE Wilbraham CDP |
| Williamstown | COUSUB Williamstown town, PLACE Williamstown CDP |
| Wilmington | COUSUB Wilmington town, PLACE Wilmington CDP |
| Winchendon | COUSUB Winchendon town, PLACE Winchendon CDP |
| Winchester | COUSUB Winchester town, PLACE Winchester CDP |
| Winthrop Town | COUSUB Winthrop Town city, PLACE Winthrop Town city |
| Woburn | COUSUB Woburn city, PLACE Woburn city |
| Worcester | COUSUB Worcester city, PLACE Worcester city |

OSM place nodes sharing one name:

_none_

## 3. City points: Option A vs Option B (PRD §8.2)

- **Option A**: OSM `place=city|town` node inside the town polygon with the same name, population from ACS for that COUSUB GEOID.
- **Option B**: COUSUB internal point (`INTPTLAT/INTPTLON`), name and population from Census.

| COUSUB towns | with matching OSM node | OSM city/town nodes | OSM nodes without a COUSUB match | median A↔B distance km | max A↔B distance km |
|---|---|---|---|---|---|
| 351 | 218 | 233 | 15 | 1.44 | 8.53 |

Largest A↔B distances (where the Census internal point is far from the town centre people know):

| town | km |
|---|---|
| Dartmouth | 8.53 |
| Plymouth | 8.21 |
| Chatham | 6.99 |
| Fall River | 5.71 |
| Sandwich | 5.05 |
| Falmouth | 4.99 |
| Westport | 4.70 |
| Hull | 4.70 |

Must-have places:

| name | in COUSUB (B) | OSM city/town (A) |
|---|---|---|
| Providence | False | False |
| Warwick | True | False |
| Cranston | False | False |
| Pawtucket | False | False |
| Newport | False | False |

## 4. Rest areas, services, fuel (OSM)

| type | mapped as | count |
|---|---|---|
| fuel | node | 713 |
| rest_area | node | 3 |
| services | node | 2 |

## 5. Water

| source | polygons | total km² | polygons ≥ 0.25 km² |
|---|---|---|---|
| OSM natural=water / water=* | 0 |  | 0 |
| TIGER AREAWATER | 23663 | 7136.3 | 682 |

## 6. Scenic byways (FHWA America's Byways)

| name | designation | year designated | length km |
|---|---|---|---|
| Connecticut River Byway | NSB | 2009 | 60.4 |
| Mohawk Trail Scenic Byway | NSB | 2021 | 114.3 |
| Old King's Highway (Route 6A) | NSB | 2021 | 56.7 |
| The Battle Road Scenic Byway | AAR | 2021 | 23.1 |

Source: FHWA layer `FHWA_ScenicByways_08042026_gdb`, item license 'public domain', updated September 2026 (docs/VERIFICATION.md §8).


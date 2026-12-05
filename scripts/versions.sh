#!/usr/bin/env bash
# Print tool versions in the containers and on the host.
# Fails when host QGIS and container QGIS differ (major.minor.patch), PRD K3.
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/raw output/preview
semver() { grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1; }
rc=0

echo "== Host";   docker --version; docker compose version
echo "== PostGIS"
docker compose exec -T postgis sh -c \
  'psql -At -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT version();" -c "SELECT postgis_full_version();"' \
  2>/dev/null || echo "postgis not running (make up)"

echo "== ETL (GDAL / Python / osmium)"
docker compose run --rm -T --no-deps etl bash -c \
  'gdalinfo --version; python --version; python -c "import osgeo.gdal as g, pyogrio as p; print(\"osgeo\", g.__version__, \"| pyogrio libgdal\", p.__gdal_version_string__)"; osmium --version | head -1' \
  || { echo "etl image missing (make build)"; rc=1; }

echo "== QGIS"
if grep -q 'QGIS_TAG: AWAITING-APPROVAL' docker-compose.yml; then
  echo "container: not pinned yet (docs/VERIFICATION.md §1)"; ctr=""; rc=1
else
  ctr=$(docker compose --profile qgis run --rm -T --no-deps qgis \
        python3 -c 'from qgis.core import Qgis; print(Qgis.version())' 2>/dev/null | tail -1)
  echo "container: ${ctr:-<failed>}"
fi
if command -v qgis >/dev/null; then
  host=$(qgis --version 2>/dev/null | head -1); echo "host:      $host"
else
  host=""; echo "host:      not installed (see docs/HOST_SETUP.md)"
fi
c=$(echo "$ctr" | semver); h=$(echo "$host" | semver)
if [ -n "$c" ] && [ "$c" = "$h" ]; then
  echo "QGIS host == container: $c"
else
  echo "ERROR: QGIS host (${h:-none}) != container (${c:-none})" >&2; rc=1
fi
exit $rc

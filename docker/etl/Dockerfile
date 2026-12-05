# ETL image: Python 3.12 + GDAL (CLI and Python bindings from the same build) + osmium.
#
# Base choice: the official OSGeo GDAL image ships ogr2ogr and the osgeo Python
# bindings compiled together, on Ubuntu 24.04 whose system Python is 3.12.
# Pinned by tag AND digest so a re-push of the tag cannot change the build.
FROM ghcr.io/osgeo/gdal:ubuntu-small-3.12.4@sha256:9acfdf967ece13a9a1d9622a494d726aad6b9759aeaae40bbd4d8cb74c843971

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH

# osmium-tool for OSM tag filtering; build tools only to compile pyogrio
# against the system libgdal; postgresql-client for psql in load scripts.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      osmium-tool=1.16.0-1build1 \
      python3-venv python3-dev build-essential \
      postgresql-client make ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# --system-site-packages keeps the image's osgeo (GDAL) bindings importable.
# Note: the venv's numpy 2.x shadows the system numpy 1.26 that osgeo.gdal_array
# was compiled against, so gdal_array (raster<->numpy) is unusable. This project
# is vector-only (ogr2ogr, osgeo.ogr, pyogrio), which is unaffected.
RUN python3 -m venv --system-site-packages $VIRTUAL_ENV
COPY requirements.txt constraints.txt /tmp/
# constraints.txt locks every transitive dependency too.
RUN pip install --no-binary pyogrio -r /tmp/requirements.txt -c /tmp/constraints.txt \
 && python -c "import pyogrio, osgeo.gdal as g; \
assert pyogrio.__gdal_version_string__ == g.__version__, (pyogrio.__gdal_version_string__, g.__version__); \
print('GDAL match:', g.__version__)"

ENV HOME=/tmp
WORKDIR /work
CMD ["bash"]

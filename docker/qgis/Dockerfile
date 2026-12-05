# Headless QGIS for rendering. The tag MUST equal the QGIS version installed
# natively on the host (checked by `make versions`).
ARG QGIS_TAG
FROM qgis/qgis:${QGIS_TAG}

ENV QT_QPA_PLATFORM=offscreen \
    XDG_RUNTIME_DIR=/tmp/runtime-qgis \
    HOME=/tmp

# Project fonts (Noto Sans, OFL) installed system-wide so labels never fall back.
COPY qgis/fonts/ /usr/share/fonts/truetype/mini-road-atlas/
RUN fc-cache -f \
 && fc-list | grep -q "NotoSans-Regular" \
 && mkdir -p /tmp/runtime-qgis && chmod 1777 /tmp/runtime-qgis

WORKDIR /work
CMD ["bash"]

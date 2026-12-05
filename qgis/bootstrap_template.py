"""Create the first version of qgis/atlas_template.qgz (run ONCE, headless, in Docker).

    docker compose --profile qgis run --rm qgis python3 /work/qgis/bootstrap_template.py

After that the template belongs to the GUI (docs/STYLE_WORKFLOW.md). This script refuses
to overwrite an existing template unless --force is given, so GUI edits are never lost.

What it builds (PRD §9):
- project CRS = atlas.crs from config, all layers from PostgreSQL service "atlas" (no host/password)
- layer stack: water background -> land -> water -> boundaries -> byways -> roads by class
  -> POI -> places -> grid lines
- starter styles and labels following PRD §9.2/§9.3 (Noto Sans only)
- layouts atlas_portrait / atlas_landscape (state pages), overview_portrait /
  overview_landscape (page 2; only the one matching the overview's orientation renders)
  and legend
- every layer style exported to qgis/styles/<layer>.qml
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from qgis.core import (
    Qgis, QgsApplication, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem,
    QgsDataSourceUri, QgsFillSymbol, QgsLayerTreeLayer, QgsLayoutItemLabel, QgsLayoutItemLegend,
    QgsLayoutItemMap, QgsLayoutItemPage, QgsLayoutItemScaleBar, QgsLayoutMeasurement,
    QgsLayoutObject, QgsLayoutPoint, QgsLayoutSize, QgsLineSymbol, QgsMapThemeCollection,
    QgsMarkerSymbol, QgsPalLayerSettings, QgsPrintLayout, QgsProject, QgsProperty,
    QgsRendererCategory, QgsRuleBasedLabeling, QgsRuleBasedRenderer, QgsSimpleFillSymbolLayer,
    QgsSimpleLineSymbolLayer, QgsSingleSymbolRenderer, QgsSvgMarkerSymbolLayer,
    QgsTextBackgroundSettings, QgsTextBufferSettings, QgsTextFormat, QgsVectorLayer,
    QgsVectorLayerSimpleLabeling,
)
from qgis.PyQt.QtCore import QSizeF, Qt
from qgis.PyQt.QtGui import QColor, QFont

sys.path.insert(0, "/work")
from etl.py import config as cfgmod  # noqa: E402
from etl.py.pages import grid_rows_for  # noqa: E402

QGIS_DIR = Path(__file__).resolve().parent
TEMPLATE = QGIS_DIR / "atlas_template.qgz"
SYMBOLS = QGIS_DIR / "symbols"
STYLES = QGIS_DIR / "styles"
MM = Qgis.LayoutUnit.Millimeters
PT = Qgis.RenderUnit.Points
FONT = "Noto Sans"
LETTER = {"portrait": (215.9, 279.4), "landscape": (279.4, 215.9)}
ATTRIBUTION = ("Map data © OpenStreetMap contributors (ODbL), openstreetmap.org/copyright · "
               "US Census Bureau TIGER/Line & Cartographic Boundary Files · "
               "Portfolio demo — not for navigation")

# Palette (PRD §9.2: limited palette, strongest = interstate)
C = {
    "sea": "#cfe1ec", "land": "#fbf8f1", "context": "#e7e6e2", "water": "#cfe1ec",
    "county": "#bdb5a8", "state_line": "#7d766b",
    "interstate": "#a8322d", "us": "#d4722f", "state": "#e0ad3a", "secondary": "#9b9b9b",
    "casing": "#ffffff", "byway": "#5f9e62", "grid": "#7f9bb8", "text": "#222222",
    "water_text": "#4a7a99",
}


# ------------------------------------------------------------------ helpers
def text_format(size: float, style: str = "Regular", color: str = C["text"],
                buffer_mm: float = 0.0) -> QgsTextFormat:
    f = QgsTextFormat()
    f.setFont(QFont(FONT))
    f.setNamedStyle(style)
    f.setSize(size)
    f.setSizeUnit(PT)
    f.setColor(QColor(color))
    if buffer_mm:
        b = QgsTextBufferSettings()
        b.setEnabled(True)
        b.setSize(buffer_mm)
        b.setSizeUnit(Qgis.RenderUnit.Millimeters)
        b.setColor(QColor("#ffffff"))
        f.setBuffer(b)
    return f


SRID = "26986"  # replaced by atlas.crs in main()


def pg_layer(name: str, table: str, key: str, geom_type: str, geom_col: str = "geom",
             where: str = "") -> QgsVectorLayer:
    uri = QgsDataSourceUri()
    uri.setParam("service", "atlas")  # host/port/db/user come from pg_service.conf
    uri.setDataSource("carto", table, geom_col, where, key)
    uri.setSrid(SRID)
    uri.setWkbType(getattr(Qgis.WkbType, geom_type))
    layer = QgsVectorLayer(uri.uri(False), name, "postgres")
    if not layer.isValid():
        raise SystemExit(f"layer {name} ({table}) is not valid: is the database built? (make data)")
    return layer


def line(color: str, width: float, casing: str | None = None, casing_extra: float = 0.0,
         dash: bool = False, opacity: float = 1.0) -> QgsLineSymbol:
    layers = []
    if casing:
        c = QgsSimpleLineSymbolLayer(QColor(casing), width + casing_extra)
        c.setRenderingPass(0)
        layers.append(c)
    l = QgsSimpleLineSymbolLayer(QColor(color), width)
    l.setRenderingPass(1)
    if dash:
        l.setPenStyle(Qt.PenStyle.DashLine)
    l.setPenCapStyle(Qt.PenCapStyle.RoundCap)
    l.setPenJoinStyle(Qt.PenJoinStyle.RoundJoin)
    layers.append(l)
    s = QgsLineSymbol(layers)
    s.setOpacity(opacity)
    return s


def fill(color: str, outline: str | None = None, outline_w: float = 0.0) -> QgsFillSymbol:
    fl = QgsSimpleFillSymbolLayer(QColor(color))
    if outline:
        fl.setStrokeColor(QColor(outline))
        fl.setStrokeWidth(outline_w)
    else:
        fl.setStrokeStyle(Qt.PenStyle.NoPen)
    return QgsFillSymbol([fl])


def svg_marker(name: str, size: float, fill_color: str) -> QgsMarkerSymbol:
    m = QgsSvgMarkerSymbolLayer(str(SYMBOLS / name), size)
    m.setFillColor(QColor(fill_color))
    m.setStrokeColor(QColor("#ffffff"))
    m.setStrokeWidth(0.0)
    return QgsMarkerSymbol([m])


def shield_labels(svg: str, fill_c: str, stroke_c: str, text_color: str, priority: int,
                  repeat_mm: float, size_pt: float, obstacle: bool = False,
                  dup_mm: float = 0.0, min_len_mm: float = 0.0) -> QgsPalLayerSettings:
    """Route number in a generic SVG shield, horizontal, repeated along the line.

    dup_mm: drop a shield when the same number is already printed within this distance
    (Labels > Rendering > "Avoid duplicate labels"); min_len_mm: do not label segments
    shorter than this on paper (Labels > Rendering > "Suppress labeling of features
    smaller than"). Label review round 1, docs/LABEL_ITERATIONS.md."""
    s = QgsPalLayerSettings()
    s.fieldName = "ref"
    s.placement = Qgis.LabelPlacement.Horizontal
    s.repeatDistance = repeat_mm
    s.repeatDistanceUnit = Qgis.RenderUnit.Millimeters
    s.priority = priority
    s.lineSettings().setMergeLines(True)
    thin = s.thinningSettings()
    if dup_mm:
        thin.setAllowDuplicateRemoval(True)
        thin.setMinimumDistanceToDuplicate(dup_mm)
        thin.setMinimumDistanceToDuplicateUnit(Qgis.RenderUnit.Millimeters)
    if min_len_mm:
        thin.setMinimumFeatureSize(min_len_mm)
    s.setThinningSettings(thin)
    fmt = text_format(size_pt, "Condensed Bold", text_color)
    bg = QgsTextBackgroundSettings()
    bg.setEnabled(True)
    bg.setType(QgsTextBackgroundSettings.ShapeType.ShapeSVG)
    bg.setSvgFile(str(SYMBOLS / svg))
    bg.setSizeType(QgsTextBackgroundSettings.SizeType.SizeBuffer)
    bg.setSize(QSizeF(1.1, 0.55))
    bg.setSizeUnit(Qgis.RenderUnit.Millimeters)
    bg.setFillColor(QColor(fill_c))
    bg.setStrokeColor(QColor(stroke_c))
    bg.setStrokeWidth(0.0)
    fmt.setBackground(bg)
    s.setFormat(fmt)
    # only interstate lines act as obstacles: city labels must not cover them (PRD §9.3);
    # making every road an obstacle left no room for city labels in dense areas
    obs = s.obstacleSettings()
    obs.setIsObstacle(obstacle)
    obs.setFactor(1.0)
    s.placementSettings().setOverlapHandling(Qgis.LabelOverlapHandling.PreventOverlap)
    return s


def rule_labeling(rules: list[tuple[QgsPalLayerSettings, str, str]]) -> QgsRuleBasedLabeling:
    root = QgsRuleBasedLabeling.Rule(None)
    for settings, flt, desc in rules:
        r = QgsRuleBasedLabeling.Rule(settings)
        r.setFilterExpression(flt)
        r.setDescription(desc)
        root.appendChild(r)
    return QgsRuleBasedLabeling(root)


def place_settings(size: float, style: str, priority: int,
                   force: bool = False, positions_field: str = "") -> QgsPalLayerSettings:
    s = QgsPalLayerSettings()
    s.fieldName = "name"
    s.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint
    s.dist = 0.7
    s.distUnits = Qgis.RenderUnit.Millimeters
    s.priority = priority
    s.setFormat(text_format(size, style, C["text"], buffer_mm=0.7))
    if force:  # largest cities: placed even when every candidate position overlaps
        s.placementSettings().setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapIfRequired)
    if positions_field:  # data-defined candidate order, e.g. 'TL,L,T' (away from a neighbour)
        props = s.dataDefinedProperties()
        props.setProperty(QgsPalLayerSettings.Property.PredefinedPositionOrder,
                          QgsProperty.fromField(positions_field))
        s.setDataDefinedProperties(props)
    return s


# ------------------------------------------------------------------ layers
def build_layers(project: QgsProject, cfg: cfgmod.Config) -> dict[str, QgsVectorLayer]:
    L: dict[str, QgsVectorLayer] = {}
    atlas_state = "attribute(@atlas_feature, 'state')"
    atlas_kind = "attribute(@atlas_feature, 'kind')"

    # land: the page's own state (or every atlas state on the overview) is light,
    # everything else grey context (PRD §9.1)
    # kind 'country' = Canada (Natural Earth): without it land outside the US showed as sea
    lyr = pg_layer("land", "boundaries", "boundary_id", "MultiPolygon",
                   where="\"kind\" IN ('state', 'country')")
    root = QgsRuleBasedRenderer.Rule(None)
    own = QgsRuleBasedRenderer.Rule(fill(C["land"]), 0, 0,
        f"\"state\" = {atlas_state} OR ({atlas_kind} = 'overview' AND \"is_atlas_state\")",
        "Atlas state")
    ctx = QgsRuleBasedRenderer.Rule(fill(C["context"]), 0, 0, "ELSE", "Neighbouring area")
    root.appendChild(own)
    root.appendChild(ctx)
    lyr.setRenderer(QgsRuleBasedRenderer(root))
    L["land"] = lyr

    lyr = pg_layer("water", "water", "water_id", "MultiPolygon")
    lyr.setRenderer(QgsSingleSymbolRenderer(fill(C["water"])))
    ws = QgsPalLayerSettings()
    # TIGER abbreviates ("Housatonic Riv", "Salem Hbr"): spell them out on the map
    ws.fieldName = ("regexp_replace(regexp_replace(regexp_replace(regexp_replace(\"name\", "
                    "' Riv$', ' River'), ' Hbr$', ' Harbor'), ' Cv$', ' Cove'), '^Lk ', 'Lake ')")
    ws.isExpression = True
    ws.placement = Qgis.LabelPlacement.Horizontal
    ws.priority = 2
    ws.setFormat(text_format(6.5, "Italic", C["water_text"]))
    thin = ws.thinningSettings()
    thin.setAllowDuplicateRemoval(True)  # one "Buzzards Bay" per area, not one per polygon
    thin.setMinimumDistanceToDuplicate(60)
    thin.setMinimumDistanceToDuplicateUnit(Qgis.RenderUnit.Millimeters)
    ws.setThinningSettings(thin)
    # Marine polygons (MTFCC H2051) only when named "... Bay" or "... Sound": TIGER gives
    # some huge sea polygons the name of a small inlet ("Holly Pond", 234 km2, is part of
    # Long Island Sound), label review round 3.
    lyr.setLabeling(rule_labeling([(ws, "\"area_m2\" >= 20000000 AND \"name\" IS NOT NULL "
                                     "AND \"name\" NOT LIKE '%Ocean' AND (\"mtfcc\" <> 'H2051' "
                                     "OR regexp_match(\"name\", '(Bay|Sound)$'))",
                                     "Large water bodies")]))
    lyr.setLabelsEnabled(True)
    L["water"] = lyr

    lyr = pg_layer("county_lines", "boundaries", "boundary_id", "MultiPolygon",
                   where="\"kind\" = 'county'")
    sym = QgsFillSymbol([QgsSimpleFillSymbolLayer(QColor(0, 0, 0, 0))])
    sym.symbolLayer(0).setStrokeColor(QColor(C["county"]))
    sym.symbolLayer(0).setStrokeWidth(0.2)
    sym.symbolLayer(0).setStrokeStyle(Qt.PenStyle.DashLine)
    lyr.setRenderer(QgsSingleSymbolRenderer(sym))
    L["county_lines"] = lyr

    lyr = pg_layer("state_lines", "boundaries", "boundary_id", "MultiPolygon",
                   where="\"kind\" = 'state'")
    sym = QgsFillSymbol([QgsSimpleFillSymbolLayer(QColor(0, 0, 0, 0))])
    sym.symbolLayer(0).setStrokeColor(QColor(C["state_line"]))
    sym.symbolLayer(0).setStrokeWidth(0.45)
    lyr.setRenderer(QgsSingleSymbolRenderer(sym))
    L["state_lines"] = lyr

    lyr = pg_layer("byways", "byways", "byway_id", "MultiLineString")
    lyr.setRenderer(QgsSingleSymbolRenderer(line(C["byway"], 2.2, opacity=0.35)))
    L["byways"] = lyr

    road_specs = [
        # name, filter, color, width, casing extra, labels
        ("roads_secondary", "secondary", C["secondary"], 0.25, 0.0, None),
        # svg, fill, stroke, text, priority, repeat mm, size pt, obstacle, dup mm, min len mm
        ("roads_state", "state", C["state"], 0.45, 0.25,
         ("shield_state.svg", "#ffffff", "#2b3440", "#222222", 6, 110, 6.0, False, 70, 6)),
        ("roads_us", "us", C["us"], 0.7, 0.3,
         ("shield_us.svg", "#ffffff", "#2b3440", "#222222", 9, 90, 6.5, False, 55, 4)),
        ("roads_interstate", "interstate", C["interstate"], 1.05, 0.35,
         ("shield_interstate.svg", "#2b3440", "#ffffff", "#ffffff", 10, 80, 6.5, True, 45, 3)),
    ]
    for name, cls, color, width, extra, lab in road_specs:
        lyr = pg_layer(name, "roads", "road_id", "MultiLineString", where=f"\"road_class\" = '{cls}'")
        r = QgsSingleSymbolRenderer(line(color, width, C["casing"] if extra else None, extra))
        r.setUsingSymbolLevels(True)
        lyr.setRenderer(r)
        if cls == "secondary":
            # scale limit (PRD §9.3): secondary roads only on state-page scales
            lyr.setScaleBasedVisibility(True)
            lyr.setMinimumScale(cfg.max_scale_denom + 1)
        if lab:
            s = shield_labels(*lab)
            lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
            lyr.setLabelsEnabled(True)
        L[name] = lyr

    # overview roads: simplified geometry, interstate + US only
    lyr = pg_layer("overview_roads", "roads", "road_id", "MultiLineString", geom_col="geom_overview",
                   where="\"road_class\" IN ('interstate', 'us')")
    cats = [QgsRendererCategory("us", line(C["us"], 0.5), "US route"),
            QgsRendererCategory("interstate", line(C["interstate"], 0.8), "Interstate")]
    r = QgsCategorizedSymbolRenderer("road_class", cats)
    lyr.setRenderer(r)
    s = shield_labels("shield_interstate.svg", "#2b3440", "#ffffff", "#ffffff", 10, 70, 6.0,
                      dup_mm=45, min_len_mm=3)
    lyr.setLabeling(rule_labeling([(s, "\"road_class\" = 'interstate'", "Interstate shields")]))
    lyr.setLabelsEnabled(True)
    L["overview_roads"] = lyr

    lyr = pg_layer("poi", "poi", "poi_id", "Point", where="\"keep\"")
    cats = [QgsRendererCategory("fuel", svg_marker("poi_fuel.svg", 3.0, "#c2611f"), "Fuel"),
            QgsRendererCategory("rest_area", svg_marker("poi_rest_area.svg", 3.0, "#3f7d4e"), "Rest area"),
            QgsRendererCategory("services", svg_marker("poi_rest_area.svg", 3.0, "#2f6f8f"), "Services")]
    lyr.setRenderer(QgsCategorizedSymbolRenderer("poi_type", cats))
    L["poi"] = lyr

    # places: dot size and label size by rank (PRD §9.2 item 5); labels only for rank <= max_rank_shown
    lyr = pg_layer("places", "places", "place_id", "Point", where=f"\"rank\" <= {cfg.max_rank_shown}")
    dot = {1: 2.6, 2: 2.0, 3: 1.5, 4: 1.1}
    # Only rank 1 is forced (always printed, overlapping if it must). Smaller places are
    # labelled where there is room; the city index lists only labels QGIS really printed
    # (render/render_atlas.py -> etl/sql/95_index_printed.sql, PRD §8.5). Forcing every
    # rank made labels pile up around Boston (label review round 2).
    label = {1: (9.5, "Bold", 9, True), 2: (7.5, "Condensed Bold", 8, False), 3: (7, "Regular", 5, False),
             4: (6.5, "Condensed", 4, False)}
    breaks = cfg.rank_breaks
    desc = {1: f"{breaks[0]:,}+", 2: f"{breaks[1]:,}–{breaks[0] - 1:,}",
            3: f"{breaks[2]:,}–{breaks[1] - 1:,}", 4: f"under {breaks[2]:,}"}
    root = QgsRuleBasedRenderer.Rule(None)
    for rank in sorted(dot):
        if rank > cfg.max_rank_shown:
            continue
        sym = QgsMarkerSymbol.createSimple({"name": "circle", "color": "#222222",
                                            "outline_color": "#ffffff", "outline_width": "0.3",
                                            "size": str(dot[rank])})
        root.appendChild(QgsRuleBasedRenderer.Rule(sym, 0, 0, f"\"rank\" = {rank}",
                                                   f"Population {desc[rank]}"))
    lyr.setRenderer(QgsRuleBasedRenderer(root))
    rules = [(place_settings(*label[1]), "\"rank\" = 1 AND \"label_force\"", "rank 1, always"),
             # forced too, but only on the side away from the larger city (label_positions)
             (place_settings(*label[1][:3], True, "label_positions"),
              "\"rank\" = 1 AND NOT \"label_force\"", "rank 1 near a larger city")]
    rules += [(place_settings(*label[r]), f"\"rank\" = {r}", f"rank {r}")
              for r in sorted(label) if 1 < r <= cfg.max_rank_shown]
    lyr.setLabeling(rule_labeling(rules))
    lyr.setLabelsEnabled(True)
    L["places"] = lyr

    lyr = pg_layer("overview_places", "places", "place_id", "Point", where="\"rank\" <= 2")
    lyr.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
        {"name": "circle", "color": "#222222", "outline_color": "#ffffff", "size": "1.6"})))
    # overview: the 100k+ cities are always printed (Boston, Providence and Hartford were
    # missing behind interstate shields in round 0); 25k+ where there is room
    lyr.setLabeling(rule_labeling([(place_settings(8.5, "Bold", 10, True),
                                    "\"rank\" = 1 AND \"label_force\"", "rank 1, always"),
                                   # not forced here: overview labels are not indexed
                                   (place_settings(8.5, "Bold", 9, False, "label_positions"),
                                    "\"rank\" = 1 AND NOT \"label_force\"",
                                    "rank 1 near a larger city"),
                                   (place_settings(7, "Regular", 6), "\"rank\" = 2", "rank 2")]))
    lyr.setLabelsEnabled(True)
    L["overview_places"] = lyr

    # grid lines of the current atlas page only (cells come from carto.grid_cells)
    lyr = pg_layer("grid_lines", "grid_cells", "page_no,col_letter,row_num", "Polygon")
    sym = QgsFillSymbol([QgsSimpleFillSymbolLayer(QColor(0, 0, 0, 0))])
    sym.symbolLayer(0).setStrokeColor(QColor(C["grid"]))
    sym.symbolLayer(0).setStrokeWidth(0.15)
    sym.setOpacity(0.6)
    root = QgsRuleBasedRenderer.Rule(None)
    root.appendChild(QgsRuleBasedRenderer.Rule(
        sym, 0, 0, "\"page_no\" = attribute(@atlas_feature, 'page_no')", "Grid"))
    lyr.setRenderer(QgsRuleBasedRenderer(root))
    L["grid_lines"] = lyr

    lyr = pg_layer("atlas_pages", "atlas_pages", "page_no", "Polygon", geom_col="footprint")
    lyr.setRenderer(QgsSingleSymbolRenderer(fill("#000000")))
    L["atlas_pages"] = lyr

    # add to the project, top of the list = drawn last (on top)
    order = ["grid_lines", "places", "overview_places", "poi", "roads_interstate", "roads_us",
             "roads_state", "roads_secondary", "overview_roads", "byways", "state_lines",
             "county_lines", "water", "land", "atlas_pages"]
    root = project.layerTreeRoot()
    for name in order:
        project.addMapLayer(L[name], False)
        root.addLayer(L[name])
    root.findLayer(L["atlas_pages"].id()).setItemVisibilityChecked(False)

    # map themes: state pages vs overview page
    themes = project.mapThemeCollection()
    state_layers = ["grid_lines", "places", "poi", "roads_interstate", "roads_us", "roads_state",
                    "roads_secondary", "byways", "state_lines", "county_lines", "water", "land"]
    overview_layers = ["overview_places", "overview_roads", "state_lines", "water", "land"]
    for theme, names in (("state", state_layers), ("overview", overview_layers)):
        rec = QgsMapThemeCollection.MapThemeRecord()
        rec.setLayerRecords([QgsMapThemeCollection.MapThemeLayerRecord(L[n]) for n in names])
        themes.insert(theme, rec)
    return L


# ------------------------------------------------------------------ layouts
def add_label(layout, text, x, y, w, h, fmt, halign=Qt.AlignmentFlag.AlignLeft,
              valign=Qt.AlignmentFlag.AlignVCenter, item_id=None):
    lab = QgsLayoutItemLabel(layout)
    lab.setText(text)
    lab.setTextFormat(fmt)
    lab.setHAlign(halign)
    lab.setVAlign(valign)
    lab.attemptMove(QgsLayoutPoint(x, y, MM))
    lab.attemptResize(QgsLayoutSize(w, h, MM))
    if item_id:
        lab.setId(item_id)
    layout.addLayoutItem(lab)
    return lab


def add_scalebar(layout, map_item, units, unit_label, map_units_per_unit, x, y):
    sb = QgsLayoutItemScaleBar(layout)
    sb.setStyle("Single Box")
    sb.setLinkedMap(map_item)
    sb.setUnits(units)
    sb.setUnitLabel(unit_label)
    sb.setMapUnitsPerScaleBarUnit(map_units_per_unit)
    sb.setNumberOfSegmentsLeft(0)
    sb.setNumberOfSegments(4)
    sb.setSegmentSizeMode(Qgis.ScaleBarSegmentSizeMode.FitWidth)
    sb.setMinimumBarWidth(30)
    sb.setMaximumBarWidth(55)
    sb.setHeight(1.2)
    sb.setTextFormat(text_format(6.5))
    sb.attemptMove(QgsLayoutPoint(x, y, MM))
    layout.addLayoutItem(sb)
    sb.update()
    return sb


def build_atlas_layout(project, name, orientation, kind, theme, cfg, pages_layer):
    page_w, page_h = LETTER[orientation]
    frame_w_in, frame_h_in = cfg.frame_in[orientation]
    fw, fh = frame_w_in * 25.4, frame_h_in * 25.4
    x0 = (page_w - fw) / 2
    y0 = 19.0                                # title band (14 mm) + grid label band (5 mm)

    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.setName(name)
    pc = layout.pageCollection()
    pc.page(0).setPageSize(QgsLayoutSize(page_w, page_h, MM))
    # "Always export as vectors" (Layout panel > Export settings)
    layout.setCustomProperty("forceVector", True)
    layout.setCustomProperty("rasterize", False)

    m = QgsLayoutItemMap(layout)
    m.setId("map")
    m.attemptMove(QgsLayoutPoint(x0, y0, MM))
    m.attemptResize(QgsLayoutSize(fw, fh, MM))
    m.setCrs(QgsCoordinateReferenceSystem(cfg.crs))
    m.setFrameEnabled(True)
    m.setFrameStrokeWidth(QgsLayoutMeasurement(0.3, MM))
    m.setBackgroundColor(QColor(C["sea"]))
    m.setFollowVisibilityPreset(True)
    m.setFollowVisibilityPresetName(theme)
    # a valid starting extent; the atlas then re-centres it on each page.
    # zoomToExtent keeps the item size (setExtent would resize the frame to the extent's ratio)
    m.zoomToExtent(pages_layer.extent())
    m.setAtlasDriven(True)
    m.setAtlasScalingMode(QgsLayoutItemMap.AtlasScalingMode.Fixed)
    # the frame shows exactly the footprint: centre from the atlas feature, scale from data
    m.dataDefinedProperties().setProperty(QgsLayoutObject.DataDefinedProperty.MapScale,
                                          QgsProperty.fromExpression('"scale_denom"'))
    layout.addLayoutItem(m)

    atlas = layout.atlas()
    atlas.setCoverageLayer(pages_layer)
    atlas.setEnabled(True)
    atlas.setHideCoverage(True)
    atlas.setFilterFeatures(True)
    atlas.setFilterExpression(f"\"orientation\" = '{orientation}' AND \"kind\" = '{kind}'")
    atlas.setSortFeatures(True)
    atlas.setSortExpression('"page_no"')
    atlas.setPageNameExpression('"page_no"')

    # title (left) and page number from the atlas_pages attribute (right), PRD §9.1
    add_label(layout, '[% "title" %]', x0, 6, fw - 30, 10, text_format(16, "Bold"), item_id="title")
    add_label(layout, '[% "page_no" %]', x0 + fw - 30, 6, 30, 10, text_format(16, "Bold"),
              halign=Qt.AlignmentFlag.AlignRight, item_id="page_no")

    # grid labels outside the frame: A.. along top/bottom, 1.. along left/right.
    # Same division as carto.grid_cells (cols from config, rows = grid_rows_for(frame)).
    cols, rows = cfg.grid_cols, grid_rows_for(cfg.frame_in[orientation], cfg.grid_cols)
    gf = text_format(7, "Bold", "#4d6a87")
    cw, rh = fw / cols, fh / rows
    for c in range(cols):
        letter = chr(65 + c)
        for y in (y0 - 4.5, y0 + fh + 0.5):
            add_label(layout, letter, x0 + c * cw, y, cw, 4, gf, Qt.AlignmentFlag.AlignHCenter,
                      item_id=f"grid_col_{letter}_{'top' if y < y0 else 'bottom'}")
    for r in range(rows):
        for x in (x0 - 5.5, x0 + fw + 0.5):
            add_label(layout, str(r + 1), x, y0 + r * rh, 5, rh, gf, Qt.AlignmentFlag.AlignHCenter,
                      item_id=f"grid_row_{r + 1}_{'left' if x < x0 else 'right'}")

    # scale bars (miles + km), PRD §9.1
    sy = y0 + fh + 6
    add_scalebar(layout, m, Qgis.DistanceUnit.Miles, "mi", 1.0, x0, sy)
    add_scalebar(layout, m, Qgis.DistanceUnit.Kilometers, "km", 1.0, x0 + 70, sy)
    # explicit 'en' locale: the host GUI (id_ID) would otherwise print 1:500.000
    add_label(layout, "Scale 1:[% format_number(\"scale_denom\", 0, 'en') %]", x0 + fw - 60, sy, 60, 6,
              text_format(7), halign=Qt.AlignmentFlag.AlignRight, item_id="scale_text")
    add_label(layout, ATTRIBUTION, x0, page_h - 9, fw, 5, text_format(6, color="#555555"),
              halign=Qt.AlignmentFlag.AlignHCenter, item_id="attribution")
    project.layoutManager().addLayout(layout)
    return layout


def build_legend_layout(project, L):
    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.setName("legend")
    layout.pageCollection().page(0).setPageSize(QgsLayoutSize(*LETTER["portrait"], MM))
    layout.setCustomProperty("forceVector", True)
    add_label(layout, "Legend", 15, 12, 186, 12, text_format(18, "Bold"), item_id="title")
    lg = QgsLayoutItemLegend(layout)
    lg.setId("legend")
    lg.setTitle("")
    lg.setSyncMode(Qgis.LegendSyncMode.Manual)
    keep = {"roads_interstate": "Interstate", "roads_us": "US route", "roads_state": "State route",
            "roads_secondary": "Secondary road", "byways": "Scenic byway (FHWA)",
            "places": "Cities and towns", "poi": "Points of interest", "water": "Water",
            "state_lines": "State boundary", "county_lines": "County boundary"}
    root = lg.model().rootGroup()
    root.removeAllChildren()
    for lname, title in keep.items():
        node = root.addLayer(L[lname])
        # legend-only caption; node.setName() would rename the project layer itself
        node.setCustomProperty("legend/title-label", title)
    for comp in (Qgis.LegendComponent.Group, Qgis.LegendComponent.Subgroup,
                 Qgis.LegendComponent.SymbolLabel):
        st = lg.style(comp)
        st.setTextFormat(text_format(9 if comp != Qgis.LegendComponent.SymbolLabel else 8.5,
                                     "Bold" if comp != Qgis.LegendComponent.SymbolLabel else "Regular"))
        lg.setStyle(comp, st)
    lg.attemptMove(QgsLayoutPoint(15, 30, MM))
    layout.addLayoutItem(lg)
    lg.adjustBoxSize()
    add_label(layout, ATTRIBUTION.replace(" · ", "\n"), 15, 230, 186, 20, text_format(8),
              item_id="attribution")
    add_label(layout, "Portfolio demo — not client work", 15, 255, 186, 8,
              text_format(9, "Bold"), item_id="portfolio_note")
    project.layoutManager().addLayout(layout)
    return layout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true",
                    help="overwrite an existing template (destroys GUI edits!)")
    args = ap.parse_args()
    if TEMPLATE.exists() and not args.force:
        print(f"{TEMPLATE} exists and may contain GUI edits; refusing to overwrite "
              "(use --force only after asking the owner).", file=sys.stderr)
        return 2

    QgsApplication.setPrefixPath("/usr", True)
    app = QgsApplication([], False)
    app.initQgis()
    cfg = cfgmod.load()
    project = QgsProject.instance()
    project.clear()
    global SRID
    SRID = str(cfg.srid)
    project.setCrs(QgsCoordinateReferenceSystem(cfg.crs))
    project.setTitle(cfg.title)
    project.setFilePathStorage(Qgis.FilePathType.Relative)
    project.setBackgroundColor(QColor(C["sea"]))

    L = build_layers(project, cfg)
    pages = L["atlas_pages"]
    for o in ("portrait", "landscape"):
        build_atlas_layout(project, f"atlas_{o}", o, "state", "state", cfg, pages)
        build_atlas_layout(project, f"overview_{o}", o, "overview", "overview", cfg, pages)
    build_legend_layout(project, L)

    STYLES.mkdir(exist_ok=True)
    for name, lyr in L.items():
        msg, ok = lyr.saveNamedStyle(str(STYLES / f"{name}.qml"))
        if not ok:
            print(f"WARN style {name}: {msg}")
    if not project.write(str(TEMPLATE)):
        raise SystemExit(f"could not write {TEMPLATE}")
    print(f"wrote {TEMPLATE.relative_to(QGIS_DIR.parent)} with {len(L)} layers, "
          f"{len(project.layoutManager().layouts())} layouts; styles in qgis/styles/")
    app.exitQgis()
    return 0


if __name__ == "__main__":
    sys.exit(main())

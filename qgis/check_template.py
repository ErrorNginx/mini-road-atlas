"""Validate qgis/atlas_template.qgz before rendering (run automatically by make render).

Checks:
1. required layouts exist; atlas layouts are enabled on carto.atlas_pages with the
   expected orientation/kind filter and sorted by page_no
2. every layer uses PostgreSQL service "atlas" and stores no host/port/user/password
3. every font used by labels and layout items is installed (no silent fallback)
4. all file paths in the project are relative (no /work/, /home/, C:\\ …)
5. the map frame size equals config pages.frame_in (config is the single source of
   truth for the frame size; the template must follow it)
Exit code 1 with a list of problems if anything fails.
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

from qgis.core import (QgsApplication, QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemMap,
                       QgsLayoutItemScaleBar, QgsProject, QgsRuleBasedLabeling,
                       QgsVectorLayerSimpleLabeling, Qgis)
from qgis.PyQt.QtGui import QFontDatabase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from etl.py import config as cfgmod  # noqa: E402

TEMPLATE = Path(__file__).resolve().parent / "atlas_template.qgz"
ATLAS = {"atlas_portrait": ("portrait", "state"), "atlas_landscape": ("landscape", "state"),
         "overview_portrait": ("portrait", "overview"),
         "overview_landscape": ("landscape", "overview")}
TOLERANCE_MM = 0.5


def label_fonts(layer) -> set[str]:
    fams = set()
    lab = layer.labeling()
    settings = []
    if isinstance(lab, QgsVectorLayerSimpleLabeling):
        settings.append(lab.settings())
    elif isinstance(lab, QgsRuleBasedLabeling):
        stack = [lab.rootRule()]
        while stack:
            r = stack.pop()
            if r.settings():
                settings.append(r.settings())
            stack.extend(r.children())
    for s in settings:
        fams.add(s.format().font().family())
    return fams


def main() -> int:
    app = QgsApplication([], False)
    app.initQgis()
    problems: list[str] = []
    cfg = cfgmod.load()
    project = QgsProject.instance()
    if not project.read(str(TEMPLATE)):
        print(f"FAIL cannot read {TEMPLATE}")
        return 1

    # 1. layouts + atlas
    lm = project.layoutManager()
    for name, (orient, kind) in ATLAS.items():
        lay = lm.layoutByName(name)
        if lay is None:
            problems.append(f"layout {name} missing")
            continue
        atlas = lay.atlas()
        cov = atlas.coverageLayer()
        if not atlas.enabled():
            problems.append(f"{name}: atlas disabled")
        if cov is None or '"atlas_pages"' not in cov.source():
            problems.append(f"{name}: coverage layer is not carto.atlas_pages")
        flt = atlas.filterExpression().replace(" ", "")
        if f"\"orientation\"='{orient}'" not in flt or f"\"kind\"='{kind}'" not in flt:
            problems.append(f"{name}: filter {atlas.filterExpression()!r} should select "
                            f"orientation={orient} and kind={kind}")
        if atlas.sortExpression().strip('"') != "page_no":
            problems.append(f"{name}: atlas must be sorted by page_no")
        maps = [i for i in lay.items() if isinstance(i, QgsLayoutItemMap)]
        if len(maps) != 1:
            problems.append(f"{name}: expected 1 map item, found {len(maps)}")
            continue
        m = maps[0]
        if not m.atlasDriven():
            problems.append(f"{name}: map is not atlas-driven")
        # 5. frame size vs config
        w_cfg, h_cfg = (v * 25.4 for v in cfg.frame_in[orient])
        size = m.sizeWithUnits()
        if size.units() != Qgis.LayoutUnit.Millimeters:
            problems.append(f"{name}: map size not in millimetres")
        elif abs(size.width() - w_cfg) > TOLERANCE_MM or abs(size.height() - h_cfg) > TOLERANCE_MM:
            problems.append(
                f"{name}: map frame {size.width():.2f} x {size.height():.2f} mm differs from config "
                f"pages.frame_in.{orient} = {w_cfg:.2f} x {h_cfg:.2f} mm "
                f"({size.width() / 25.4:.3f} x {size.height() / 25.4:.3f} in). Update one to match.")
        if not lay.customProperty("forceVector", False):
            problems.append(f"{name}: 'Always export as vectors' is off")
    if lm.layoutByName("legend") is None:
        problems.append("layout legend missing")

    # 2. data sources
    for layer in project.mapLayers().values():
        src = layer.source()
        if layer.providerType() != "postgres" or "service='atlas'" not in src:
            problems.append(f"layer {layer.name()}: not using service 'atlas' ({layer.providerType()})")
        for key in ("host=", "port=", "user=", "password="):
            if re.search(rf"\b{key}", src):
                problems.append(f"layer {layer.name()}: stores {key[:-1]} in the project")

    # 3. fonts
    families = set(QFontDatabase.families())
    used: set[str] = set()
    for layer in project.mapLayers().values():
        if layer.labelsEnabled():
            used |= label_fonts(layer)
    for lay in lm.layouts():
        for item in lay.items():
            if isinstance(item, QgsLayoutItemLabel):
                used.add(item.textFormat().font().family())
            elif isinstance(item, QgsLayoutItemScaleBar):
                used.add(item.textFormat().font().family())
            elif isinstance(item, QgsLayoutItemLegend):
                for comp in (Qgis.LegendComponent.Group, Qgis.LegendComponent.Subgroup,
                             Qgis.LegendComponent.SymbolLabel):
                    used.add(item.style(comp).textFormat().font().family())
    for fam in sorted(used):
        if fam not in families:
            problems.append(f"font '{fam}' is used but not installed")

    # 4. relative paths
    with zipfile.ZipFile(TEMPLATE) as z:
        qgs = next(n for n in z.namelist() if n.endswith(".qgs"))
        xml = z.read(qgs).decode("utf-8", "replace")
    for pat in (r"/work/", r"/home/", r"[A-Za-z]:\\\\"):
        for m in set(re.findall(rf"[\"'>]({pat}[^\"'<]*)", xml)):
            problems.append(f"absolute path in project: {m}")
    if project.filePathStorage() != Qgis.FilePathType.Relative:
        problems.append("project path storage is not relative")

    print(f"fonts used: {', '.join(sorted(used))}")
    if problems:
        print("check_template FAILED:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"check_template OK: {len(ATLAS) + 1} layouts, {len(project.mapLayers())} layers, "
          "service 'atlas' only, fonts installed, relative paths, frame = config")
    app.exitQgis()
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""04_render: headless PyQGIS export of every atlas page to output/pages/p_<page_no>.pdf.

Runs in the qgis container (make render) and, for the native-vs-Docker comparison,
with the host's QGIS of the same version:
    python3 render/render_atlas.py [--project qgis/atlas_template.qgz] [--out output/pages]
        [--pages 3,4]
File names use the page_no ATTRIBUTE of carto.atlas_pages, never QGIS's own counter.
Also writes output/pages/labels.json: per page, the place_id of every city label QGIS
really placed (etl/py/printed_labels.py builds the final index from it).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from qgis.core import QgsApplication, QgsFeatureRequest, QgsLayoutExporter, QgsProject, Qgis

ROOT = Path(__file__).resolve().parents[1]
ATLAS_LAYOUTS = ("overview_portrait", "overview_landscape", "atlas_portrait", "atlas_landscape")


def pdf_settings() -> QgsLayoutExporter.PdfExportSettings:
    s = QgsLayoutExporter.PdfExportSettings()
    s.forceVectorOutput = True                     # never rasterise the map (PRD §10.3)
    s.rasterizeWholeImage = False
    s.textRenderFormat = Qgis.TextRenderFormat.AlwaysText  # real text: searchable, fonts embedded
    s.exportMetadata = True
    s.simplifyGeometries = True
    s.dpi = 300                                    # only affects raster elements (none planned)
    return s


def placed_labels(exporter: QgsLayoutExporter, layer) -> list[int]:
    """place_id of every label placed on the page. QGIS feature ids are NOT the
    place_id (the provider numbers bigint keys itself), so read the attribute."""
    fids = set()
    for results in exporter.labelingResults().values():
        for lab in results.allLabels():
            if lab.layerID == layer.id() and not lab.isUnplaced:
                fids.add(int(lab.featureId))
    req = QgsFeatureRequest().setFilterFids(sorted(fids)).setNoAttributes()
    req.setSubsetOfAttributes(["place_id"], layer.fields())
    req.setFlags(Qgis.FeatureRequestFlag.NoGeometry)
    return sorted(int(f["place_id"]) for f in layer.getFeatures(req))


def render(project_path: Path, out_dir: Path, only: set[int] | None) -> tuple[list[dict], dict]:
    project = QgsProject.instance()
    if not project.read(str(project_path)):
        raise SystemExit(f"cannot read {project_path}")
    out_dir.mkdir(parents=True, exist_ok=True)
    places = project.mapLayersByName("places")
    if len(places) != 1:
        raise SystemExit("template must have exactly one layer named 'places'")
    labels: dict[str, list[int]] = {}
    log = []
    manager = project.layoutManager()
    for name in ATLAS_LAYOUTS:
        layout = manager.layoutByName(name)
        if layout is None:
            raise SystemExit(f"layout {name} missing (run qgis/check_template.py)")
        atlas = layout.atlas()
        if not atlas.enabled():
            raise SystemExit(f"{name}: atlas not enabled")
        if atlas.updateFeatures() == 0:
            print(f"  (no pages for {name})")
            continue
        if not atlas.beginRender():
            raise SystemExit(f"{name}: cannot start atlas render")
        for i in range(atlas.count()):
            atlas.seekTo(i)
            page_no = int(atlas.layout().reportContext().feature()["page_no"])
            if only and page_no not in only:
                continue
            target = out_dir / f"p_{page_no:03d}.pdf"
            t = time.time()
            exporter = QgsLayoutExporter(layout)
            res = exporter.exportToPdf(str(target), pdf_settings())
            secs = time.time() - t
            if res != QgsLayoutExporter.ExportResult.Success:
                raise SystemExit(f"{name} page {page_no}: export failed ({res})")
            labels[str(page_no)] = placed_labels(exporter, places[0])
            log.append({"page_no": page_no, "layout": name, "file": target.name,
                        "seconds": round(secs, 2)})
            print(f"  p_{page_no:03d}.pdf  {name:20} {secs:6.2f}s")
        atlas.endRender()

    legend = manager.layoutByName("legend")
    if legend is None:
        raise SystemExit("layout legend missing")
    t = time.time()
    res = QgsLayoutExporter(legend).exportToPdf(str(out_dir / "legend.pdf"), pdf_settings())
    if res != QgsLayoutExporter.ExportResult.Success:
        raise SystemExit(f"legend export failed ({res})")
    log.append({"page_no": None, "layout": "legend", "file": "legend.pdf",
                "seconds": round(time.time() - t, 2)})
    print(f"  legend.pdf      legend               {time.time() - t:6.2f}s")
    return log, labels


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=str(ROOT / "qgis" / "atlas_template.qgz"))
    ap.add_argument("--out", default=str(ROOT / "output" / "pages"))
    ap.add_argument("--pages", default="", help="comma-separated page_no to render (default all)")
    args = ap.parse_args()
    only = {int(p) for p in args.pages.split(",") if p} or None

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QgsApplication([], False)
    app.initQgis()
    t0 = time.time()
    out = Path(args.out)
    if only is None:  # full render: remove stale pages from an earlier, larger atlas
        for old in out.glob("p_*.pdf"):
            old.unlink()
    log, labels = render(Path(args.project), out, only)
    total = time.time() - t0
    lab_file = out / "labels.json"
    if only and lab_file.exists():  # partial render: keep the other pages' results
        labels = {**json.loads(lab_file.read_text())["places"], **labels}
    lab_file.write_text(json.dumps({"layer": "places", "places": labels}) + "\n")
    (out / "render_log.json").write_text(json.dumps(
        {"qgis": Qgis.version(), "seconds_total": round(total, 1), "pages": log}, indent=2) + "\n")
    print(f"rendered {len(log)} files in {total:.1f}s with QGIS {Qgis.version()}")
    app.exitQgis()
    return 0


if __name__ == "__main__":
    sys.exit(main())

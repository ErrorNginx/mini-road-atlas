# Style workflow (QGIS 4.4 desktop)

For the template owner. The template `qgis/atlas_template.qgz` was generated once by
`qgis/bootstrap_template.py`; from now on it is edited in the QGIS GUI and committed.
The script refuses to overwrite it (only `make template FORCE=1`, and only after asking
the owner: it would discard every GUI edit).

Menu names below are from QGIS 4.4. Where the label in your GUI is slightly different,
look for the same word in the same menu.

## 1. Before you start

```bash
cd ~/projects/mini-road-atlas
make up            # PostGIS must run: the template reads every layer from it
make data          # carto.* must exist
```
One-time host setup (QGIS 4.4.0, fonts, `~/.pg_service.conf`, `~/.pgpass`):
[HOST_SETUP.md](HOST_SETUP.md).

Recommended: *Settings ▸ Options ▸ General ▸ Override system locale* → **English (United
States)**. The template already forces English number formatting where it prints numbers,
but new expressions you add would follow your Indonesian locale (`1:500.000`), and the
Docker render would then differ.

## 2. Open the template

1. Start QGIS 4.4 and open `qgis/atlas_template.qgz` (*Project ▸ Open*).
2. All layers connect through the service **atlas** (`~/.pg_service.conf` →
   `localhost:5433`). If QGIS asks for a password, check `~/.pgpass` (chmod 600).
3. The layer list (top = drawn last): `grid_lines`, `places`, `overview_places`, `poi`,
   `roads_interstate`, `roads_us`, `roads_state`, `roads_secondary`, `overview_roads`,
   `byways`, `state_lines`, `county_lines`, `water`, `land`, `atlas_pages` (hidden).

## 3. Where to change what

| What | Where |
|---|---|
| Line colour/width, fills, icons | Double-click a layer ▸ **Symbology** |
| Labels (font, size, shields, priority, obstacles) | Layer properties ▸ **Labels**. Roads use *Single labels*; `places` and `water` use *Rule-based labeling* (one rule per rank) |
| Shield shape | Labels ▸ **Background** ▸ SVG (files in `qgis/symbols/`) |
| Label priority / "do not cover" | Labels ▸ **Placement** ▸ *Priority*; Labels ▸ **Obstacles** (only `roads_interstate` is an obstacle) |
| Which layers show on state pages vs the overview | *View ▸ Panels ▸ Layers* ▸ eye icon ▸ **Map themes** `state` and `overview`. After changing visibility, *Replace Theme* with the same name |
| Page layout (title, grid letters, scale bars, footer) | *Project ▸ Layouts ▸* `atlas_portrait` / `atlas_landscape` / `overview_portrait` / `overview_landscape` / `legend` |

Do **not** change in the layout:
- the **map item size**: it must equal `pages.frame_in` in `config/regions.yaml`.
  `make render` stops if they differ. To change the frame, change the config first,
  then the map item, then the grid labels.
- the Atlas settings (coverage `atlas_pages`, filter, sort by `page_no`), and the
  map item's data-defined **Scale** (`"scale_denom"`). Page footprints, grid and index
  all come from `carto.atlas_pages`; the layout only displays them.
- *Layout ▸ Layout Properties ▸ Export settings ▸ Always export as vectors* must stay on.
- the layer name `places` and its rule filters on `"label_force"` / `"label_positions"`:
  `make render` reads which `places` labels QGIS printed and builds the city index from
  them (docs/DECISIONS.md D11). Changing city label sizes or priorities is fine; the
  index follows automatically, and `output/unprinted_places.tsv` lists towns that found
  no room.

## 4. Preview atlas pages in the GUI

1. Open a layout (e.g. `atlas_portrait`).
2. Toolbar **Atlas** (or *Atlas ▸ Preview Atlas*): switch preview on.
3. Use the arrows or the page drop-down (it shows `page_no`) to step through pages.
4. *Layout ▸ Export as PDF…* exports what you see; for comparison with Docker, export
   page 3 to `output/compare/gui_p_003.pdf` and tell Claude.

## 5. Save and export styles

1. *Project ▸ Save* (keeps `atlas_template.qgz`; paths are stored relative).
2. For every layer you changed: Layer properties ▸ **Style ▸ Save Style…** ▸
   *QGIS Layer Style File* ▸ `qgis/styles/<layer name>.qml` (overwrite). The `.qml`
   files are plain XML, so `git diff` shows what changed.
3. Check and render in Docker:
   ```bash
   make render                  # runs qgis/check_template.py first
   git diff --stat qgis/
   ```

## 6. Visual hierarchy in 8 points (PRD §9.2)

1. **Importance = contrast.** The most important thing (interstates) gets the darkest,
   thickest line, like a headline in a newspaper: you see it before you read anything.
2. **Every step down gets quieter.** Interstate → US → state → secondary is a staircase;
   if two steps look alike, the reader cannot tell which road is bigger.
3. **Background is quiet.** Land, water and boundaries are pale, like the paper of a book:
   they hold the page together without competing with the roads.
4. **One font family.** Noto Sans only; size and weight carry the hierarchy (bold = big
   city, italic = water), like one voice speaking louder or softer.
5. **Labels need breathing room.** A white halo (buffer) behind text separates it from
   lines, like a speaker's microphone cutting through crowd noise.
6. **Priorities decide collisions.** When two labels want the same place, the higher
   priority wins (interstate shield > US shield > big city > state shield > small town).
7. **Fewer, clearer labels beat many crowded ones.** A shield every few centimetres is
   enough; repeating it more is noise.
8. **Same rules on every page.** The value of an atlas is that page 3 and page 9 read the
   same way: change a style once, in the template, never per page.

# TROVIAN BIM Toolkit · 1.0.0-rc.1

21 local pyRevit commands for architectural practice. Target host is Revit 2025.3 on Windows with pyRevit 7 and IronPython. Revit and pyRevit are separate prerequisites. Only the original Issue Review has been observed on a live one-sheet project. The new commands and installer need host testing. Start with a disposable copy.

## Install or update

1. Close all Revit sessions and extract the complete release into a fresh folder.
2. Run Install.cmd from the extracted TROVIAN folder. The unsigned per-user installer verifies extension files against the bundled manifest and moves the previous extension to %APPDATA%\TROVIAN-Backups under a unique folder. This checks file integrity only. Use a trusted copy of the package.
3. If Windows blocks the script, use manual installation. Move the old TROVIAN.extension outside the Extensions directory and copy the new folder into %APPDATA%\pyRevit\Extensions. Maintain only one active copy. Restart Revit.
4. For rollback close Revit, move the new folder out, and restore the backup named previous as TROVIAN.extension. Remove the extension to uninstall. Settings persist in %APPDATA%\TROVIAN-settings.txt. Delete this preferences file to reset defaults.
5. Future builds use the same local installer. There is no background download or remote code execution.

## How to use the ribbon

Batch commands show the count and a confirmation. Long previews are truncated. Apply small batches. Revit Undo is available after a committed transaction. Verify family planes, hosts, view visibility, text, offsets and project standards before issue.

### Dimensions

- **Plan Dims** uses selected walls or visible walls when nothing is selected. In a floor plan, use a simple orthogonal layout. Up to four strings show projected wall faces at bottom and left and total widths at top and right. Repeated bands merge. Overlapping bands stop the run. Angled and curved walls are skipped. These dimensions do not trace individual room boundaries.
- **Grid Chain** takes parallel straight grids with optional aligned point columns. Coincident references merge. Pick the line position.
- **Opening Setout** takes doors or windows on a single straight wall and one perpendicular return wall. Pick the line for a chain of family centres from the nearest selected return face.
- **Wall Chain**, **Overall**, **Opening Width** and **SB Offset** are covered by the walkthrough below.

### Documentation

- **Room Tags** places default tags at room location points for positive-area rooms without visible tags. Check phase and crop.
- **Mark Sequence** writes marks for selected doors or windows in view order, top to bottom then left to right. Input D-,001 for D-001 onwards.
- **New Sheets** uses one loaded title block and pipe-separated titles. **Sheet Series** adds a title prefix and renumbers sheets sorted by number into a fresh range. Use a dash to keep names. Number collisions stop the run.
- **Place Views** pairs sheets with no viewports and views alphabetically, one centred viewport per sheet. Inspect the mapping. Bounds exclude viewport labels. Check schedules, title blocks and margins separately.
- **Issue Review** exports the drawing register and room report described below.

### Electrical

- **Place Board** needs a straight wall preselected. Choose a loaded wall-hosted device and click along the wall. The insertion height above the plan level defaults to 1200 mm. This is an editable example. Verify project specifications and facing. Face-based and non-hosted types are outside scope.
- **Circuit Notes** writes static text for selected devices that expose circuit numbers. Repeated runs may duplicate notes. **Fixture Key** creates a static text list in a drafting view. It contains no graphical symbols. Regenerate after changes. E-numbers follow alphabetical order and may change.
- **Live Count** creates a native schedule grouped by type for one category. **Device List** exports HTML and CSV counts, heights and circuits across the host model. Compare phases and categories before using totals.

### Manage

- **Settings** stores three comma-separated mm values for plan offset, additional overall offset and mounting height. Defaults are 900,500,1200.
- **Batch Text** overwrites one writable instance text parameter across a selection. Check existing data before confirming.
- **Health** exports local HTML and CSV tables for warnings, same-type point families coincident to rounded mm, printable views without viewports, loaded family usage and estimated material quantities. Zero instances or no sheet placement does not prove an item can be deleted. No purge is performed. Quantities exclude paint and linked models and may double-count parts or assemblies. Review exception rows and compare with a native material takeoff. No phase filter is applied.

## Verification and publishing

Follow ACCEPTANCE.md before a stable release. Offline tests include simulated transactions. Use Python 3.12 at repository root. Run python -B package.py after changing extension files, then python -B package.py --verify. Keep caches outside the installer. Upload the contents of this folder as the repository root, including .github. Tag v1.0.0-rc.1 as a prerelease and use CHANGELOG.md for release notes. The MIT licence covers this toolkit. Autodesk and pyRevit are independent projects. Review rights and branding before public distribution.

## Dimensions · Project2 test

Use a disposable project or a copy. These commands create native annotations and use your project's default linear dimension style. Enter a floor plan and set a work plane if prompted. Ctrl-select the elements BEFORE pressing a button on TROVIAN > Dimensions. Click a point on the plan for dimension placement. Esc cancels before placement. Undo a successful run with Ctrl+Z. Check the result and adjust text and witness lines manually.

1. Draw two straight, parallel basic walls, each 230 mm thick, with wall centrelines 3000 mm apart. Use constant-width walls with no joins and the Wall Centerline location line.
2. Select both walls. Click Wall Chain and pick a point just beyond their ends. Expect 230 / 2770 / 230 mm, subject to project rounding.
3. Reselect both walls. Click Overall and place farther out. Expect 3230 mm. Repeating with the same references in this view should be blocked.
4. Insert a wall-hosted door with Left and Right reference planes 900 mm apart. Select only the door. Try Opening Width. Expect 900 mm. Windows use the same workflow. This measures family references, which may differ from masonry opening sizes.
5. Place a wall-hosted switchboard with its insertion point and Center (Left/Right) plane coincident. Set its centre 450 mm from a perpendicular wall face. Select the device AND the perpendicular wall. Exclude the host wall. Run SB Offset. Expect 450 mm. With several selected return walls it uses the nearest eligible side plane along the host. For a tie, select only one.
6. Check a nonparallel wall selection fails without adding dimensions. Test Esc at placement. Confirm Issue Review still exports.

## Limits of the four manual dimension commands

Wall Chain, Overall, SB Offset and Opening Width create one dimension per run. Use straight vertical basic walls in the host model. Wall Chain measures both major side planes per wall, including thickness. Pick walls in one row. The tool checks parallelism and overlapping projections but cannot determine design intent. Split faces, curtain walls, angled junctions, links and non-wall hosts are unsupported. SB Offset checks approximate wall extent and height, not room boundaries, local recesses or actual material at openings. Select relevant walls only. It works with other compatible hosted families too. No automatic text collision avoidance. Duplicate checks compare complete reference sequences in either direction, not individual overlapping segments. Dimension placement requires live verification in Revit 2025.3.

## Issue Review

Issue Review is a read-only pyRevit command for checking architectural drawing sets and rooms before issue. No cloud account, API key or network calls. Reports contain project information. Choose a private output folder.

## Try the example

Open samples/output/Review.html in a browser. Choose Fix to see five flagged records. Search for Utility to isolate the unplaced room. Clear the search and choose All to return to nine records. Look up the Element ID column on the right to locate an item in Revit using Select by ID.

## Install on Windows

1. Target environment is Revit 2025 or 2026 with a compatible build of [pyRevit](https://github.com/pyrevitlabs/pyRevit/releases) attached. Issue Review ran in Revit 2025.3 on a one-sheet project. Dimension commands need live verification.
2. Extract the ZIP. Copy the entire TROVIAN.extension folder into %APPDATA%\\pyRevit\\Extensions (create the Extensions folder if needed). Alternatively register the folder containing TROVIAN.extension as a custom extension directory in pyRevit settings.
3. Reload pyRevit or restart Revit. Open a project copy, then TROVIAN > Documentation > Issue Review. Choose a writable folder.
4. Open the new timestamped folder for Review.html, Sheets.csv and Rooms.csv. Import CSV number and revision columns as text to preserve leading zeros. Values beginning with formula characters receive a protective apostrophe.
5. To uninstall, remove only TROVIAN.extension from the extension directory and reload.

## Interpret results

- Fix flags missing names or numbers, repeated numbers, missing title blocks, unplaced rooms and placed rooms with zero area. Repeated numbers are case-insensitive across all phases and options within each category. Review legitimate reuse manually.
- Review flags multiple title blocks, no viewports or regular schedules, and empty sheet issue date, drawn by or checked by. Text-only sheets may legitimately trigger a warning. Nonempty default values pass. Fix takes priority when both apply.
- Clear means the implemented rules found nothing. Independently verify dimensions, content, issue authorization and revision history.
- Host model only. Includes non-placeholder sheets even if excluded from the sheet list. Counts schedule instances, excluding title block revision schedules. Panel schedules are outside scope. Current numbered revision uses the sheet's numbering. Blank revisions are permitted. Room areas are in square metres.
- Outputs are snapshots. No model writes, automatic fixes, PDF exports or issue-history tracking.

## Revit acceptance checklist

On a disposable copy, compare counts with schedules under the same filters. Verify a sheet with one viewport, a schedule-only sheet, a missing title block and a blank checker. Compare the revision against a sheet with per-sheet numbering. Confirm one placed room area, an unplaced room and a non-enclosed room. Cancel folder selection and confirm no export. Check that running the command creates no undo entry. Record Revit and pyRevit builds with results.

## Development

Run from this directory with Python 3.9+ and no external packages.

    python demo.py
    python -m unittest discover -s tests

The demo writes a fresh local directory each run. Edit samples/project.json to try additional cases. The tests cover reporting and geometry logic. The adapter in the pushbutton folder requires Revit. Keep shared code compatible with IronPython 2.7. For contributions, add a regression test and describe expected results using synthetic data. Never commit client reports or models.


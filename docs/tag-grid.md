# Live tag data grid

Drag **Tag data grid** from the Display palette. Configure named rows by choosing
logical HMI tags; the selected tag determines the saved number, Boolean or text
type. Numeric rows have independent decimal places (0–6) and units. Rename or
reorder columns in **Grid columns**, and optionally show Units and Tag. Name,
Value and Quality remain required. No HTML, SQL or code is required.

This first dataset contract is an ordered list of 1–200 typed tag rows with stable
IDs and 3–5 typed built-in columns. Name/Tag/Units are text, Value uses its row's
declared scalar type, and Quality uses the shared status service. Optional Units
moves units out of the value cell instead of duplicating them. Page size is 1–50;
paging bounds rendered rows and uses the already cached
screen data. All configured row tags remain in the shared screen subscription,
including rows on other pages. There is no per-row polling or direct PLC transport
inside the control. Acquisition retains normal screen update rates and grouping.
UDT faceplates can use relative row tags such as `$.Pressure`.

Each row checks its own value type and sample quality. Missing, wrong-type, stale
or disconnected data replaces only that value with a dash and the existing
quality badge/inspection. Healthy rows remain visible. Boolean values use ON/OFF
text; numeric-looking strings retain their exact text. Strings longer than 2,000
UTF-16 units are visibly truncated for display, without altering stored values.
There are no editable cells, write actions, SQL queries or backend dataset calls.

Current source also counts unavailable rows across the complete configured list,
including other pages and rows hidden by search. The count is per row, so two
aliases of one unavailable tag count as two affected rows. Missing, wrong-type,
waiting, held, stale and disconnected samples cannot appear healthy in this count;
zero, OFF and valid empty text are not faults. This is data quality, not an alarm
count or an additional PLC health check.

Activate the summary to review affected translated row names and quality categories.
The read-only dialog updates from the same cached samples as the grid, including
runtime loss and recovery, without changing search, sort, page or acquisition.
It does not acknowledge alarms, edit values or request diagnostics. Healthy grids
start without summary chrome; after an explicit review the recovered summary stays
available until the grid unmounts, preserving close-button/Escape focus return.
Changing row identities/order resets the review. Normal control visibility/enable
conditions still apply. This source feature postdates Alpha 2; source snapshots
remain inert.

Paging buttons support keyboard/touch use and are local UI state; page selection
resets on reload or row-identity/order/page-size changes. Inside a tab container,
the selected page survives panel switches without keeping the hidden grid mounted;
leaving the screen/container clears this presentation-only cache. The designer
and static source preview show the first page initially; source snapshot paging
buttons remain inert. Review dense canvas fit and display dimensions normally.
Row labels/units use localization keys `control.<id>.row.<row-id>.label` and `.unit`.
Headers use `control.<id>.column.<column-key>`, listed in the Languages tool.
Configuration/source serialization and faceplate expansion preserve row IDs/types.
In current source, enable **Allow row search** to show an operator search box.
It matches configured or translated row names and logical tag names, ignoring case
and normalizing full-width characters. Live values and quality do not affect which
rows match. A query starts on the first matching page; **Clear search** returns to
the first unfiltered page. A match count and **No matching rows** distinguish a
filter from missing data. Quality badges remain attached to each displayed row.
All configured tags still acquire, including filtered-out rows; search adds no
backend query or subscription. Search is presentation-only and resets when the
grid unmounts, its row identities/order change or search is disabled. An empty
search retains the existing tab page behavior. The static source preview remains
inert. Search is off by default and is not included in the Alpha 2 binaries.

Default columns are omitted from canonical data to preserve existing grid source
hashes. Nondefault columns require a current runtime; older strict readers reject
the new field rather than dropping it. Unknown, duplicate, missing-core or invalid
saved columns reject; malformed renderer input falls back to the three core columns.
Likewise, default/false `search_enabled` is omitted for legacy hashes; true requires
a current runtime and survives designer, SQL/source and faceplate round trips.

Enable **Allow name/tag sorting** in current source to make Name and the optional
Tag header sortable. Activate a header to cycle ascending, descending and original
configured order. Sorting uses the displayed translated name or logical tag name,
with numeric-aware language comparison and stable configured-order ties. A locale
the browser rejects falls back to English comparison. Arrows and accessible
column direction identify the active sort without relying on color.

Search and sort work together across all matching rows before pagination. Changing
the sort returns to the first page; clearing search keeps the chosen sort. Live
values and quality never reorder rows. Unmounting the grid, changing row identities/
order or visible column keys, or toggling search/sort options resets this local
view. Hiding Tag clears a tag sort. No project edit, value write, query or extra
acquisition is caused by sorting. The saved `sort_enabled` defaults to false and is
omitted for legacy hashes; true needs a current runtime. Source snapshots stay
inert. Sorting and search both postdate the published Alpha 2 binaries.

Enable **Allow snapshot CSV export** in current source to show **Export matching
rows CSV**. It downloads all matching rows across pages in the current sort order,
using the visible columns and translated headings, labels, units and formatted
values. Hidden Tag/Units columns are not added; units already shown beside a value
stay with it. Each row also records sample time (UTC, blank if unavailable), the
common export time (UTC) and whether its text was truncated.

This is a browser-cached snapshot at the click, not a synchronized PLC sample,
historian query, raw typed dataset or backup. Zero, OFF and numeric-looking text
remain readable; bad/stale/disconnected values export blank with explicit quality.
Text shares the display's 2,000 UTF-16-unit limit with a truncation marker/flag.
CSV uses UTF-8 with a BOM, quoted cells and CRLF rows. Text beginning with potential
spreadsheet formula characters is prefixed with an apostrophe, including negative
formatted numbers; spreadsheet import settings still determine inferred types.
No-match disables export. Preparation errors show retry feedback; "CSV prepared"
does not confirm that the browser saved a file to disk.

Export performs no server query, write, project save or new acquisition. The
engineer enables it for already visible cached data; no new security permission
or hidden data access is introduced. `export_enabled` defaults to false and is
omitted for legacy hashes; true requires a current runtime. Source snapshots remain
inert. Export, search and sorting all postdate Alpha 2.

General JSON/SQL datasets, arbitrary column types, live-value sorting and editable
tables remain separate features. This control does not expose HMI internal tables
or create a general query API. These features are outside the scoped built-in
grid/tab/workflow contract delivered in #22.

Design inspiration: Sergio Gallegos's OpenWebHMI
[DataGrid](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/components/DataGrid.tsx),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: typed read-only presentation
and bounded page rendering. Independently implemented; no external code or text
copied. OpenHMI uses configured scalar tag rows with per-row quality rather than
bound JSON datasets or generic columns.

`test_tag_grid.py` covers actual models/serializers/field callbacks, formatting,
quality/type isolation, bounds, UDT references, SQL/HTTP/source and value-write
rejection. Headless browser tests cover row creation/type selection, translated
labels, paging, stale/recovery and no commands, plus source-preview redaction.
Fixtures are synthetic; no PLC or physical-display acceptance is implied.

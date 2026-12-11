# Live tag data grid

Drag **Tag data grid** from the Display palette. Configure named rows by choosing
logical HMI tags; the selected tag determines the saved number, Boolean or text
type. Numeric rows have independent decimal places (0–6) and units. The fixed
columns are Name, Value and Quality. No HTML, SQL or code is required.

This first dataset contract is an ordered list of 1–200 typed tag rows with stable
IDs. Page size is 1–50; paging bounds rendered rows and uses the already cached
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

Paging buttons support keyboard/touch use and are local UI state; page selection
resets on reload or row-identity/order/page-size changes. Inside a tab container,
the selected page survives panel switches without keeping the hidden grid mounted;
leaving the screen/container clears this presentation-only cache. The designer
and static source preview show the first page initially; source snapshot paging
buttons remain inert. Review dense canvas fit and display dimensions normally.
Row labels/units use localization keys `control.<id>.row.<row-id>.label` and `.unit`.
Configuration/source serialization and faceplate expansion preserve row IDs/types.
Older runtimes without this control kind reject it explicitly.

General JSON/SQL datasets, configurable columns, sorting, exports and editable
tables remain separate features. This control does not expose HMI internal tables
or create a general query API. #22 remains open for tabs and dataset expansion.

Design inspiration: Sergio Gallegos's OpenWebHMI
[DataGrid](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/components/DataGrid.tsx),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: typed read-only presentation
and bounded page rendering. Independently implemented; no external code or text
copied. OpenHMI uses configured scalar tag rows with per-row quality rather than
bound JSON datasets, generic columns or sorting.

`test_tag_grid.py` covers actual models/serializers/field callbacks, formatting,
quality/type isolation, bounds, UDT references, SQL/HTTP/source and value-write
rejection. Headless browser tests cover row creation/type selection, translated
labels, paging, stale/recovery and no commands, plus source-preview redaction.
Fixtures are synthetic; no PLC or physical-display acceptance is implied.

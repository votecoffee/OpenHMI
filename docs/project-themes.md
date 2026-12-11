# Project presentation profiles

Open **Theme** in the designer's project tools. Choose Standard, Dense or Touch,
set Standard gray or Light gray neutral surfaces, text scale (0.9–1.5), and a
station brand. Settings save with the draft;
**Apply live** publishes them using the existing revision and permission checks.
All screens, popups, nested faceplates and source snapshots share the project's
presentation context. There is no browser-local theme override.

Standard keeps existing spacing. Dense reduces flow-grid gaps and card padding.
Touch increases flow spacing and action-button minimum height to 56 CSS pixels.
Density never moves/resizes freeform objects. Review object dimensions, long
translations, text fit and touch targets on the intended operator display.
Text scaling covers the existing HMI, canvas and trend stylesheet fonts; authored
graphic/SVG dimensions and fixed freeform geometry remain unchanged.

The Noto font, grayscale surfaces, process-value blue, alarm priorities, quality
badges, security group colors, lock symbols and status text keep their existing
semantics. These profiles cannot supply arbitrary CSS, fonts or status colors.
The built-in light profile changes screen/header/sidebar/faceplate/container
backgrounds only. Authored canvas background images keep their original pixels.
External CSS packs, custom logos/fonts and arbitrary palette editing are outside
this bounded profile contract.

The saved `theme` uses version 1 with `density`, `surface`, `text_scale` and `station_name`.
Unsupported versions, extra properties and invalid values reject on the server.
The renderer has field defaults for partial supported data and a standard fallback
for unrecognized data; it does not authorize saving unsupported themes. Default
themes are omitted from canonical configuration; Standard surface is omitted
even from nondefault themes. This preserves existing source base hashes and
appearance, including projects using checkpoint-105 branding/density. Light
surfaces require a current runtime/CLI; older strict readers reject the new
explicit field rather than silently dropping it. Nondefault themes travel with full
project saves, source export, backups and project history. Screen-only fragments
and screen-only restoration do not replace project-wide settings.

Contract tests exercise actual settings callbacks, strict Python models,
SQLite/source round trips and both legacy hash cases. Headless browser fixtures
check translated labels, flow touch sizes, unchanged canvas coordinates,
quality/priority/security cues and themed source snapshots. Synthetic initial
read responses prove partial/unknown presentation fallback without changing saved
themes or revisions. Physical display and touch acceptance remain separate.

Design inspiration: Sergio Gallegos's OpenWebHMI
[project theme editor](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/docs/theme-editor.md),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: project-owned presentation
settings shared by designer/runtime with CSS-variable fallbacks. This is an
independent implementation; no external code or text copied. Its editable
error/warning colors, general CSS variables and localStorage mode are not adopted.

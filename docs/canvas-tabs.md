# Canvas tab containers

In a freeform screen, select controls and choose **Pack into tabs**. The container
starts with two panels and places the selected controls in the first. Select the
container to edit panel labels, add/remove panels and assign each control to a
panel. **Preview panel** changes only the designer view. Save/Apply follows the
existing project workflow. Controls retain their IDs, bindings and stored boxes;
unpacking returns them to their canvas positions.

Tab containers support 2–20 uniquely identified panels. Each member belongs to
exactly one panel. Removing a panel moves its controls to the first remaining
panel. Adding a panel creates a new stable identity. Duplicate/copy/paste and
portable control import remap member references; portable imports also remap
panel translations. Nested containers are not supported. Panel contents use a
stack layout within the container's bounds, with normal scrolling when needed.

At runtime, click/tap a tab to select it. Left/Right and Home/End move focus;
Enter/Space activate the focused tab. Each tab has an associated panel, one
selected state and a roving keyboard stop. Focus stays on the activating tab;
Tab then moves into the selected panel. Labels support project localization through
`control.<container-id>.panel.<panel-id>` (with normal secondary-screen prefixes).

Only the selected panel mounts widgets. Hidden panels therefore do not keep
camera frames, history polling, dialogs or local widget timers mounted. Unsent
value edits reset when leaving a panel. Tag-grid page selection is retained for
the same grid while this container remains mounted. Only presentation page
numbers are cached, never values, edit proposals, actions or credentials. Other
widget-local state still resets.
Already dispatched operations retain their existing server/journal ownership;
tab changes never cancel, replay or confirm a PLC command. Tab visibility does
not replace authorization, enable bindings or PLC interlocks. Selection persists
through ordinary live updates while the panel ID exists; reload starts at the
first saved panel. Removing a selected panel falls back to the first available.
Leaving the screen or changing the container's membership clears its grid-page
cache. Grid row identity/order or page-size changes reset that grid to the first
page. Cache entries are scoped by screen/container/control identity and bounded
to 256 recently selected grids; older entries fall back to the first page.

All panel tag references remain in the existing shared screen subscription at
the screen's update rate, even for hidden panels. This keeps cached values ready
when switching, without per-panel leases or new transport paths. It does not
reduce PLC demand for hidden tags. Alarms/history configured independently of
visible widgets retain their normal runtime ownership. Reduced hidden-tag demand
and retained unsent widget edits are separate future policies.

Legacy grid/stack container serialization remains unchanged. Tab containers need
a current runtime; older strict readers reject the new mode. Source snapshots
show the first panel with inert controls. Review sizing, overflow, translations
and touch use on the intended operator display; no physical acceptance is implied.

Design inspiration: Sergio Gallegos's OpenWebHMI
[Tabs](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/components/Tabs.tsx),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: identified labeled panels
and a selected child view. Independently implemented; no code/text copied.
OpenHMI uses explicit member partitions, manual keyboard activation and documented
widget/acquisition lifetimes rather than positional child mapping or a bound tag.

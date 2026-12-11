// Shared object membership/order rules; no editor or runtime side effects.
export const lookup = (map, key) => map && Object.hasOwn(map, key) ? map[key] : undefined;

export const memberIDs = layout => new Set(Object.values(layout.containers).flatMap(container => container.members));
export const decorationEntries = layout => Object.entries(layout.decorations ?? {});
export const objectEntries = layout => [...Object.entries(layout.boxes), ...Object.entries(layout.containers), ...decorationEntries(layout)];
export const topObjects = layout => {
  const members = memberIDs(layout);
  return objectEntries(layout).filter(([key, object]) => !members.has(key) && !object.locked).sort((a, b) => a[1].z - b[1].z);
};

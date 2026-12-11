const same = (a, b) => a === b || (a && b && typeof a === 'object' && typeof b === 'object'
  && Array.isArray(a) === Array.isArray(b) && Object.keys(a).length === Object.keys(b).length
  && Object.keys(a).every(key => Object.hasOwn(b, key) && same(a[key], b[key])));

export function previewLiveSnapshot(live, candidate) {
  const applied = live.project ?? {};
  const nextRoots = new Map((candidate.tags ?? []).map(tag => [tag.name, tag]));
  const oldRoots = new Map((applied.tags ?? []).map(tag => [tag.name, tag]));
  const root = (roots, name) => {
    if (roots.has(name)) return roots.get(name);
    for (let dot = name.lastIndexOf('.'); dot >= 0; dot = name.lastIndexOf('.', dot - 1)) {
      const tag = roots.get(name.slice(0, dot));
      if (tag && Object.hasOwn(tag.members ?? {}, name.slice(dot + 1))) return tag;
      if (dot === 0) break;
    }
  };
  const route = (project, id) => project.connections?.find(item => item.id === id);
  const trustedRoots = new Map([...nextRoots].map(([name, tag]) => [name, same(tag, oldRoots.get(name))
    && (!tag.connection || same(route(candidate, tag.connection), route(applied, tag.connection)))]));
  const values = {}, samples = {};
  for (const name of new Set([...Object.keys(live.values ?? {}), ...Object.keys(live.samples ?? {})])) {
    const next = root(nextRoots, name), old = root(oldRoots, name);
    const trusted = !next && !old || !!next && !!old && next.name === old.name && trustedRoots.get(next.name);
    if (trusted) {
      if (Object.hasOwn(live.values ?? {}, name)) values[name] = live.values[name];
      if (Object.hasOwn(live.samples ?? {}, name)) samples[name] = live.samples[name];
    } else samples[name] = { quality: 'pending', quality_reason: 'pending' };
  }
  return { ...live, values, samples, project: candidate, activeRevision: null,
    ...(!same(candidate.alarms, applied.alarms) ? { alarms: null, alarmConnected: false } : {}),
    connections: (candidate.connections ?? []).map(connection => {
      const cached = live.connections?.find(item => item.id === connection.id);
      return cached && same(connection, route(applied, connection.id))
        ? cached : { id: connection.id, connected: false, recovering: false };
    }) };
}

export function candidateImageIds(project) {
  const result = new Set();
  for (const screen of [project, ...(project.screens ?? []), ...(project.faceplates ?? [])]) {
    if (screen.layout?.background) result.add(screen.layout.background);
    for (const item of Object.values(screen.layout?.decorations ?? {})) if (item.image) result.add(item.image);
    for (const control of screen.controls) {
      for (const key of ['image', 'on_image', 'off_image']) if (control[key]) result.add(control[key]);
      for (const state of control.states ?? []) if (state.image) result.add(state.image);
    }
  }
  return [...result];
}

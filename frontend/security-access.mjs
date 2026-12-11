export function allowed(session, permission, groups = []) {
  if (!session) return false;
  if (!session.configured && !groups.length) return true;
  const user = session.user;
  return !!user?.permissions.includes(permission) && (!groups.length || user.permissions.includes('security.manage') || groups.some(group => user.groups.includes(group)));
}

export function canInspect(session, permission) {
  return allowed(session, permission) || !!session?.user?.permissions.includes('security.manage');
}

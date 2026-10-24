export const canonicalCourseAliases = [
  ["isms-p", "cred:isms_p_auditor", "credential"],
  ["cppg", "cred:cppg", "credential"],
  ["security-engineer", "cred:info_sec_engineer", "credential"],
  ["security-industrial", "cred:info_sec_industrial_engineer", "credential"],
  ["sw-weakness", "prog:sw_weakness_diagnostician", "program"],
  ["information-engineer", "cred:info_process_engineer", "credential"],
  ["information-industrial", "cred:info_process_industrial_engineer", "credential"],
] as const;

export function canonicalCourseRouteIds(): string[] {
  return canonicalCourseAliases.map(([routeId]) => routeId);
}

export function courseRouteIdsMatch(courseIds: readonly string[]): boolean {
  const canonicalIds = canonicalCourseRouteIds();
  if (courseIds.length === 0 || courseIds.length !== canonicalIds.length) return false;

  const courseIdSet = new Set(courseIds);
  const canonicalIdSet = new Set(canonicalIds);
  if (courseIdSet.size !== courseIds.length || canonicalIdSet.size !== canonicalIds.length) return false;
  return canonicalIds.every((routeId) => courseIdSet.has(routeId));
}

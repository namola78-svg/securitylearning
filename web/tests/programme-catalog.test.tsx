import { describe, expect, it } from "vitest";
import { canonicalCourseAliases, courseRouteIdsMatch } from "@/lib/canonical/course-route-aliases";
import { loadCanonicalProgrammeCatalog, syntheticCanonicalData } from "@/lib/canonical/adapter";
import { listCourses } from "@/lib/data";

const expected = [
  ["isms-p", "cred:isms_p_auditor", "credential"],
  ["cppg", "cred:cppg", "credential"],
  ["security-engineer", "cred:info_sec_engineer", "credential"],
  ["security-industrial", "cred:info_sec_industrial_engineer", "credential"],
  ["sw-weakness", "prog:sw_weakness_diagnostician", "program"],
  ["information-engineer", "cred:info_process_engineer", "credential"],
  ["information-industrial", "cred:info_process_industrial_engineer", "credential"],
] as const;

describe("seven-programme route and DTO registry", () => {
  it("keeps the seven route IDs and canonical aliases aligned", () => {
    const courseIds = listCourses().map(({ id }) => id);
    expect(courseIds).toEqual(expected.map(([routeId]) => routeId));
    expect(canonicalCourseAliases).toEqual(expected);
    expect(courseRouteIdsMatch(courseIds)).toBe(true);
    expect(courseRouteIdsMatch([...courseIds, "unmapped-course"])).toBe(false);
  });

  it("retains programme kinds and proposed synthetic boundaries", () => {
    const result = loadCanonicalProgrammeCatalog();
    expect(result.status).toBe("ready");
    if (result.status !== "ready") return;
    expect(result.programmes.map(({ routeId, canonicalId, kind }) => [routeId, canonicalId, kind])).toEqual(expected);
    expect(result.programmes.every(({ authorityId, reviewState, dataLane }) =>
      authorityId === null && reviewState === "PROPOSED" && dataLane === "SYNTHETIC")).toBe(true);
    expect(syntheticCanonicalData.contents.every(({ publicationStatus, rightsStatus, reviewState, dataLane, demoLabel }) =>
      publicationStatus === "HOLD" && rightsStatus === "UNKNOWN" && reviewState === "PROPOSED" && dataLane === "SYNTHETIC" && demoLabel)).toBe(true);
  });
});
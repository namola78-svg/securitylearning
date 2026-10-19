import { afterEach, describe, expect, it } from "vitest";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { ProgrammeCatalog, type ProgrammeCatalogItem } from "@/components/programme-catalog";
import { loadCanonicalProgrammeCatalog } from "@/lib/canonical/adapter";
import { courseRouteIdsMatch } from "@/lib/canonical/course-route-aliases";
import { listCourses } from "@/lib/data";

afterEach(cleanup);

function catalogueItems(): ProgrammeCatalogItem[] {
  const data = loadCanonicalProgrammeCatalog();
  if (data.status !== "ready") throw new Error("Canonical DEMO programme data should validate.");
  const demoByRoute = new Map(listCourses().map((course) => [course.id, course]));
  return data.programmes.map((programme) => {
    const demo = demoByRoute.get(programme.routeId);
    if (!demo) throw new Error(`Missing local DEMO progress for ${programme.routeId}.`);
    return {
      ...programme,
      category: demo.category,
      demoProgress: demo.progress,
      demoStudied: demo.studied,
      demoLessons: demo.lessons,
    };
  });
}

describe("seven-programme catalogue", () => {
  it("keeps course routes and canonical programme aliases in sync", () => {
    const courseIds = listCourses().map((course) => course.id);
    expect(courseRouteIdsMatch(courseIds)).toBe(true);
    expect(courseRouteIdsMatch([...courseIds, "unmapped-course"])).toBe(false);
  });

  it("renders all seven validated DTOs with their distinct kind and existing course route", () => {
    render(<ProgrammeCatalog programmes={catalogueItems()} />);
    const expectedNames = ["ISMS-P 인증심사원", "CPPG 개인정보관리사", "정보보안기사", "정보보안산업기사", "정보처리기사", "정보처리산업기사", "SW보안약점진단원"];
    for (const name of expectedNames) expect(screen.getByRole("heading", { name })).toBeTruthy();
    expect(screen.getByText("7개 트랙 표시")).toBeTruthy();
    const hrefs = screen.getAllByRole("link", { name: /데모 과정 보기/ }).map((link) => link.getAttribute("href")).sort();
    expect(hrefs).toEqual(["/courses/cppg", "/courses/information-engineer", "/courses/information-industrial", "/courses/isms-p", "/courses/security-engineer", "/courses/security-industrial", "/courses/sw-weakness"].sort());
    expect(screen.getByText("교육 프로그램 · DEMO")).toBeTruthy();
    expect(screen.getAllByText("자격 · DEMO")).toHaveLength(6);
  });

  it("searches programme names and exposes the changing result count accessibly", () => {
    render(<ProgrammeCatalog programmes={catalogueItems()} />);
    const search = screen.getByRole("searchbox", { name: "이름으로 검색" });
    fireEvent.change(search, { target: { value: "정보보안" } });
    const results = screen.getByRole("status", { name: "" });
    expect(results.getAttribute("aria-live")).toBe("polite");
    expect(within(results).getByText("2개 트랙 표시")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "정보보안기사" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "정보보안산업기사" })).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "CPPG 개인정보관리사" })).toBeNull();
  });

  it("filters the credential and program DTO kinds without changing their identities", () => {
    render(<ProgrammeCatalog programmes={catalogueItems()} />);
    const filter = screen.getByRole("combobox", { name: "트랙 유형" });
    fireEvent.change(filter, { target: { value: "program" } });
    expect(screen.getByText("1개 트랙 표시")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "SW보안약점진단원" })).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "ISMS-P 인증심사원" })).toBeNull();
    fireEvent.change(filter, { target: { value: "credential" } });
    expect(screen.getByText("6개 트랙 표시")).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "SW보안약점진단원" })).toBeNull();
  });

  it("shows a clear empty state when search and kind filters have no match", () => {
    render(<ProgrammeCatalog programmes={catalogueItems()} />);
    fireEvent.change(screen.getByRole("searchbox", { name: "이름으로 검색" }), { target: { value: "없는 트랙" } });
    expect(screen.getByRole("heading", { name: "검색 결과가 없습니다" })).toBeTruthy();
    expect(screen.getByText("0개 트랙 표시")).toBeTruthy();
  });
});

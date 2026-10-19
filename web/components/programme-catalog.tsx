"use client";

import { useState } from "react";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import type { ProgrammeCatalogView } from "@/lib/canonical/adapter";

export type ProgrammeCatalogItem = ProgrammeCatalogView & {
  category: string;
  demoProgress: number;
  demoStudied: number;
  demoLessons: number;
};

type ProgrammeKindFilter = "all" | ProgrammeCatalogView["kind"];

export function ProgrammeCatalog({ programmes }: { programmes: readonly ProgrammeCatalogItem[] }) {
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState<ProgrammeKindFilter>("all");
  const normalizedQuery = query.trim().toLocaleLowerCase("ko-KR");
  const filtered = programmes.filter((programme) => {
    const matchesName = programme.name.toLocaleLowerCase("ko-KR").includes(normalizedQuery);
    return matchesName && (kind === "all" || programme.kind === kind);
  });

  return <>
    <section className="catalogue-notice" aria-label="카탈로그 데이터 상태">
      <span className="icon-[lucide--info]" aria-hidden="true" />
      <p><strong>SYNTHETIC · DEMO</strong> 후보 트랙 정보와 진도 예시입니다. 공식 자격 검증, 학습 성과 또는 합격 가능성을 나타내지 않습니다. 콘텐츠 재사용 권리는 미검증이며 게시 상태는 HOLD입니다.</p>
    </section>

    <section className="catalogue-controls" aria-label="학습 트랙 검색 및 필터">
      <div className="catalogue-search">
        <label htmlFor="programme-search">이름으로 검색</label>
        <div className="catalogue-input-wrap">
          <span className="icon-[lucide--search]" aria-hidden="true" />
          <Input id="programme-search" type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="예: 정보보안기사" autoComplete="off" />
        </div>
      </div>
      <div className="catalogue-filter">
        <label htmlFor="programme-kind">트랙 유형</label>
        <select id="programme-kind" value={kind} onChange={(event) => setKind(event.target.value as ProgrammeKindFilter)}>
          <option value="all">모든 유형</option>
          <option value="credential">자격 트랙</option>
          <option value="program">교육 프로그램</option>
        </select>
      </div>
      <p className="catalogue-result-count" role="status" aria-live="polite">{filtered.length}개 트랙 표시</p>
    </section>

    {filtered.length ? <div className="catalogue-grid">
      {filtered.map((programme) => <Card className="catalogue-card" key={programme.canonicalId} data-canonical-id={programme.canonicalId} data-programme-kind={programme.kind}>
        <div className="catalogue-card-top">
          <span className="catalogue-mark icon-[lucide--shield-check]" aria-hidden="true" />
          <Badge>{programme.category}</Badge>
          <Badge className="badge-demo">{programme.kind === "credential" ? "자격 · DEMO" : "교육 프로그램 · DEMO"}</Badge>
        </div>
        <h2>{programme.name}</h2>
        <p className="catalogue-description">{programme.description}</p>
        <p className="catalogue-id">후보 ID · <code>{programme.canonicalId}</code></p>
        <div className="catalogue-progress">
          <Progress value={programme.demoProgress} label={`${programme.name} 합성 데모 진도`} />
          <span>{programme.demoProgress}%</span>
        </div>
        <p className="catalogue-demo-progress">합성 데모 진도 · {programme.demoStudied} / {programme.demoLessons}개 학습 항목</p>
        <Link className="button button-secondary catalogue-link" href={`/courses/${programme.routeId}`} aria-label={`${programme.name} 데모 과정 보기`}>
          과정 살펴보기 <span className="icon-[lucide--arrow-right]" aria-hidden="true" />
        </Link>
      </Card>)}
    </div> : <Card className="catalogue-empty" role="status">
      <span className="empty-icon icon-[lucide--search-x]" aria-hidden="true" />
      <h2>검색 결과가 없습니다</h2>
      <p>검색어를 바꾸거나 트랙 유형을 ‘모든 유형’으로 선택해 보세요.</p>
    </Card>}
  </>;
}

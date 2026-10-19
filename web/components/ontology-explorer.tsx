"use client";

import Link from "next/link";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { getCourse } from "@/lib/data";
import type { CanonicalUiData } from "@/lib/canonical/adapter";
import { ConceptLabel, conceptLabelText } from "@/components/concept-label";
import type { UiLocale } from "@/lib/locale";

const relationNames: Record<string, string> = {
  broader: "상위 개념",
  narrower: "하위 개념",
  related: "관련 개념",
  prerequisiteOf: "선행 관계",
  implements: "구현 관계",
  mitigates: "완화 관계",
};

const nodePositions = [
  { x: 135, y: 115, left: "17%", top: "23%" },
  { x: 665, y: 115, left: "83%", top: "23%" },
  { x: 135, y: 385, left: "17%", top: "77%" },
  { x: 665, y: 385, left: "83%", top: "77%" },
];
const center = { x: 400, y: 250 };

export function OntologyExplorer({ data, uiLocale = "ko" }: { data: CanonicalUiData; uiLocale?: UiLocale }) {
  const [selected, setSelected] = useState("least-privilege");
  const concept = data.concepts.find((item) => item.routeId === selected);
  if (!concept) return <section className="ontology-notice" role="alert"><strong>개념을 표시할 수 없습니다.</strong><p>선택한 개념이 검증된 DEMO 데이터에 없습니다.</p></section>;

  const related = data.relationHints.filter(({ relation }) => relation.anchorConceptId === concept.canonicalId);
  const visibleRelations = related.slice(0, nodePositions.length);
  const course = getCourse(concept.courseId);
  const credential = data.credentials.find((item) => item.routeId === course?.id);
  const title = conceptLabelText(concept.label, uiLocale);

  return <>
    <section className="ontology-status-notice" aria-label="지식지도 데이터 및 게시 상태">
      <div className="ontology-status-heading"><span className="icon-[lucide--info]" aria-hidden="true"/><div><p className="eyebrow">지식지도 상태 안내</p><strong>합성 데모 데이터</strong></div></div>
      <dl className="ontology-status-grid">
        <div><dt>데이터 유형</dt><dd>SYNTHETIC DEMO</dd></div>
        <div><dt>공식 출처</dt><dd>검증 전</dd></div>
        <div><dt>콘텐츠 재사용 권리</dt><dd>HOLD</dd></div>
        <div><dt>운영 게시 권한</dt><dd>미승인</dd></div>
        <div><dt>PostgreSQL Canonical Authority</dt><dd>미연결</dd></div>
      </dl>
      <p className="ontology-status-footnote">이 화면의 안내는 서버 측 권리·게시 검증이나 접근 통제를 대체하지 않습니다.</p>
    </section>
    <div className="ontology-layout">
      <Card className="graph-card">
        <div className="graph-heading"><div><p className="eyebrow">개념 지도 · DEMO</p><h2><ConceptLabel label={concept.label} uiLocale={uiLocale}/></h2></div><div className="graph-key" aria-label="관계 범례"><span><i className="key-dot"/>개념 노드</span><span><i className="key-arrow"/>저장된 방향</span><span><i className="key-line"/>합성 관계 힌트</span></div></div>
        <div className="graph-canvas" role="group" aria-label={`${title} 중심의 합성 개념 관계 지도`}>
          <svg className="graph-lines" viewBox="0 0 800 500" role="img" aria-label="관계 화살표는 계약에 저장된 주체에서 객체 방향을 나타냅니다.">
            <defs><marker id="relation-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" /></marker></defs>
            {visibleRelations.map(({ relation }, index) => {
              const position = nodePositions[index];
              const outgoing = relation.subjectId === concept.canonicalId && relation.objectId === relation.relatedConceptId;
              const start = outgoing ? center : position;
              const end = outgoing ? position : center;
              const midX = (start.x + end.x) / 2;
              const midY = (start.y + end.y) / 2 - (index % 2 === 0 ? 12 : -12);
              return <g key={relation.id} className={`relation-edge relation-${relation.relationType}`} data-direction={outgoing ? "OUTGOING" : "INCOMING"} data-subject-id={relation.subjectId} data-object-id={relation.objectId}>
                <line x1={start.x} y1={start.y} x2={end.x} y2={end.y} markerEnd="url(#relation-arrow)" />
                <text x={midX} y={midY} textAnchor="middle">{relationNames[relation.relationType] ?? relation.relationType}</text>
              </g>;
            })}
          </svg>
          <button type="button" onClick={() => setSelected(concept.routeId)} className="graph-node graph-node-center active" data-concept-id={concept.canonicalId} aria-label={`선택됨: ${title}`} aria-pressed="true"><span className="node-dot"/><ConceptLabel label={concept.label} uiLocale={uiLocale}/></button>
          {visibleRelations.map(({ relation, concept: item }, index) => {
            const position = nodePositions[index];
            return <button type="button" key={relation.id} onClick={() => setSelected(item.routeId)} className="graph-node graph-node-related" data-concept-id={item.canonicalId} style={{ left: position.left, top: position.top }} aria-pressed={item.routeId === selected} aria-label={`${conceptLabelText(item.label, uiLocale)} 선택, ${relationNames[relation.relationType] ?? relation.relationType}`}><span className="node-dot"/><ConceptLabel label={item.label} uiLocale={uiLocale}/></button>;
          })}
        </div>
        <div className="graph-mobile-list" aria-label="개념 선택">{data.concepts.map((node) => <button type="button" key={node.canonicalId} className={node.routeId === selected ? "active" : ""} onClick={() => setSelected(node.routeId)} aria-pressed={node.routeId === selected}><span className="node-dot"/><ConceptLabel label={node.label} uiLocale={uiLocale}/><span className="icon-[lucide--chevron-right]" aria-hidden="true"/></button>)}</div>
        <div className="relation-list"><h3>연결 관계와 방향</h3>{related.length ? <ul>{related.map(({ relation, concept: item }) => {
          const outgoing = relation.subjectId === concept.canonicalId && relation.objectId === relation.relatedConceptId;
          return <li key={relation.id}><button type="button" onClick={() => setSelected(item.routeId)}><span className="relation-arrow" aria-hidden="true">{outgoing ? "→" : "←"}</span><span><strong>{relationNames[relation.relationType] ?? relation.relationType}</strong><small>{outgoing ? `${title} → ${conceptLabelText(item.label, uiLocale)}` : `${conceptLabelText(item.label, uiLocale)} → ${title}`} · 합성 관계 힌트</small></span><span className="relation-direction">{outgoing ? "나가는 방향" : "들어오는 방향"}</span></button></li>;
        })}</ul> : <p className="muted small">표시할 관계 힌트가 없습니다.</p>}</div>
      </Card>
      <aside className="ontology-detail" aria-label="선택한 개념 상세 정보">
        <Card><p className="eyebrow">선택한 개념 · {concept.canonicalId}</p><Badge className="badge-demo">합성 DEMO</Badge><p className="selected-concept-title"><ConceptLabel label={concept.label} uiLocale={uiLocale}/></p><p className="ontology-definition">{concept.definition}</p><Link className="button" aria-label={`${title} 상세 학습으로 이동`} href={`/concepts/${concept.routeId}`}>상세 학습으로 이동 <span className="icon-[lucide--arrow-right]" aria-hidden="true"/></Link></Card>
        <Card><p className="eyebrow">연결 개념</p><h3>합성 관계 힌트</h3>{related.length ? <div className="related-list">{related.map(({ relation, concept: item }) => {
          const outgoing = relation.subjectId === concept.canonicalId && relation.objectId === relation.relatedConceptId;
          return <button type="button" key={relation.id} className="ontology-related" onClick={() => setSelected(item.routeId)} aria-label={`${conceptLabelText(item.label, uiLocale)} 선택, ${relationNames[relation.relationType] ?? relation.relationType}, ${outgoing ? "나가는 방향" : "들어오는 방향"}`}><span className="related-node"/><span><ConceptLabel label={item.label} uiLocale={uiLocale}/><small>{relationNames[relation.relationType] ?? relation.relationType} · {outgoing ? "선택 개념에서 나감 →" : "선택 개념으로 들어옴 ←"}</small></span><span className="icon-[lucide--arrow-up-right]" aria-hidden="true"/></button>;
        })}</div> : <p className="muted small">합성 관계 힌트가 없습니다.</p>}</Card>
        <Card><p className="eyebrow">연결된 학습 과정</p><h3>DEMO 과정 연결</h3>{course && credential ? <Link href={`/courses/${course.id}`} className="programme-link"><span className="programme-mark icon-[lucide--shield-check]" aria-hidden="true"/><span><strong>{course.name}</strong><small>{credential.canonicalId} · 합성 연결</small></span><span className="icon-[lucide--arrow-up-right]" aria-hidden="true"/></Link> : <p className="muted small">연결된 학습 과정이 없습니다.</p>}</Card>
      </aside>
    </div>
    <section className="all-concepts"><div className="section-heading"><div><p className="eyebrow">개념 탐색</p><h2>전체 개념</h2></div><span className="muted small">합성 DEMO {data.concepts.length}개</span></div><div className="concept-chip-list">{data.concepts.map((item) => <button type="button" key={item.canonicalId} className={`concept-chip ${item.routeId === selected ? "active" : ""}`} onClick={() => setSelected(item.routeId)} aria-pressed={item.routeId === selected}><ConceptLabel label={item.label} uiLocale={uiLocale}/><span className="icon-[lucide--arrow-up-right]" aria-hidden="true"/></button>)}</div></section>
    <div className="demo-footer"><span className="icon-[lucide--info]" aria-hidden="true"/><span>이 화면은 로컬 합성 DTO 검증용이며 데이터베이스와 신뢰된 게시 승인은 연결되지 않았습니다.</span></div>
  </>;
}

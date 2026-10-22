import { router, useLocalSearchParams } from "expo-router";
import { concepts, exactId, programmes } from "../../src/data";
import { useSession } from "../../src/session";
import { Page, Action, Card, Heading, Body } from "../../src/ui";
export default function CourseDetail() {
  const { id } = useLocalSearchParams<{ id: string | string[] }>();
  const programme = programmes.find(p => p.routeId === exactId(id));
  const { update } = useSession();
  if (!programme) return <Page title="과정을 찾을 수 없습니다"><Action label="과정 목록으로" onPress={() => router.replace("/")} /></Page>;
  const items = concepts.filter(c => c.courseId === programme.routeId);
  return <Page title={programme.name} subtitle={programme.description}>
    <Body>{programme.kind === "program" ? "교육 프로그램" : "자격 학습 과정"} · 합성 개념 {items.length}개</Body>
    <Action label="이 과정의 카드 보기" onPress={() => {
      update(s => ({ ...s, flashcards: { q: "", course: programme.routeId, unit: "", card: "" } }));
      router.push("/flashcards");
    }} />
    {items.map(concept => <Card key={concept.id}><Heading>{concept.title}</Heading><Body>{concept.summary}</Body>
      <Action label={concept.title + " 학습하기"} secondary onPress={() => router.push({ pathname: "/concepts/[id]", params: { id: concept.id } })} />
    </Card>)}
  </Page>;
}

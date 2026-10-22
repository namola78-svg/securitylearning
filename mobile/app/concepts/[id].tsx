import { router, useLocalSearchParams } from "expo-router";
import { cards, concepts, exactId, programmes } from "../../src/data";
import { useSession } from "../../src/session";
import { Page, Action, Card, Heading, Body } from "../../src/ui";
export default function ConceptDetail() {
  const { id } = useLocalSearchParams<{ id: string | string[] }>();
  const concept = concepts.find(c => c.id === exactId(id));
  const { update } = useSession();
  if (!concept) return <Page title="개념을 찾을 수 없습니다"><Action label="검색으로 돌아가기" onPress={() => router.replace("/search")} /></Page>;
  const card = cards.find(c => c.conceptId === concept.id);
  const programme = programmes.find(p => p.routeId === concept.courseId);
  return <Page title={concept.title} subtitle={programme?.name + " · " + concept.unit}>
    <Card><Heading>개념 이해</Heading><Body>{concept.definition}</Body><Heading>예시</Heading><Body>{concept.example}</Body></Card>
    {card ? <Action label="이 개념을 카드로 복습" onPress={() => {
      update(s => ({ ...s, flashcards: { q: "", course: concept.courseId, unit: "", card: card.id } }));
      router.push("/flashcards");
    }} /> : <Body>이 개념의 카드는 아직 준비 중입니다.</Body>}
    <Action label="검색 조건을 유지하고 돌아가기" secondary onPress={() => router.replace("/search")} />
  </Page>;
}

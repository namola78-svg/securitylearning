import { router } from "expo-router";
import { programmes } from "../src/data";
import { Page, Action, Card, Heading, Body } from "../src/ui";
import { Icon } from "../src/icon";
export default function Programmes() {
  return <Page title="오늘의 작은 학습" subtitle="한 개념씩 이해하고, 카드로 다시 떠올려 보세요.">
    <Icon name="book-open" />
    <Action label="과정·개념 검색" onPress={() => router.push("/search")} />
    <Action label="플래시카드 이어보기" secondary onPress={() => router.push("/flashcards")} />
    <Heading>7개 학습 과정</Heading>
    {programmes.map(programme => <Card key={programme.routeId}>
      <Body>{programme.kind === "program" ? "교육 프로그램" : "자격 학습 과정"}</Body>
      <Heading>{programme.name}</Heading><Body>{programme.description}</Body>
      <Action label={programme.name + " 살펴보기"} secondary
        onPress={() => router.push({ pathname: "/courses/[id]", params: { id: programme.routeId } })} />
    </Card>)}
  </Page>;
}

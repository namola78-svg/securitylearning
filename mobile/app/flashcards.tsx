import { useState } from "react";
import { Text, TextInput, View } from "react-native";
import { useLocalSearchParams } from "expo-router";
import { resolveFlashcardBrowse, type FlashcardQuery } from "@securitylearning/learning-core/catalog";
import { catalogue, programmes } from "../src/data";
import { useSession } from "../src/session";
import { Page, Action, Card, Heading, Body, styles } from "../src/ui";
import { Icon } from "../src/icon";
export default function Flashcards() {
  const incoming = useLocalSearchParams<FlashcardQuery>();
  const { preferences, update } = useSession();
  const [query, setQuery] = useState<FlashcardQuery>(() => ({
    q: incoming.q ?? preferences.flashcards.q, course: incoming.course ?? preferences.flashcards.course,
    unit: incoming.unit ?? preferences.flashcards.unit,
    ...((incoming.card ?? preferences.flashcards.card) ? { card: incoming.card ?? preferences.flashcards.card } : {}),
  }));
  const [revealedId, setRevealedId] = useState<string | null>(null);
  const result = resolveFlashcardBrowse(query, catalogue);
  function change(next: FlashcardQuery) {
    setQuery(next); setRevealedId(null);
    const browse = resolveFlashcardBrowse(next, catalogue);
    if (browse.status === "ready" && !browse.filterIssue && !browse.selectionIssue) update(s => ({
      ...s, flashcards: { q: browse.filters.search, course: browse.filters.courseId ?? "", unit: browse.filters.unit ?? "", card: browse.selectedCardId ?? "" },
    }));
  }
  const item = result.status === "ready" ? result.items.find(i => i.card.id === result.selectedCardId) : undefined;
  const position = result.status === "ready" ? result.items.findIndex(i => i.card.id === result.selectedCardId) : -1;
  function move(offset: number) {
    if (result.status !== "ready") return;
    const target = result.items[position + offset];
    if (target) change({ ...query, card: target.card.id });
  }
  return <Page title="기억을 꺼내는 카드" subtitle="질문을 읽고 떠올린 뒤 해설을 확인하세요.">
    <Icon name="layers" />
    <TextInput accessibilityLabel="플래시카드 검색어" placeholder="카드 검색" style={styles.input}
      value={typeof query.q === "string" ? query.q : ""} onChangeText={q => change({ ...query, q, card: undefined })} />
    <View style={styles.row}><Action label="모든 과정" secondary selected={!query.course} onPress={() => change({ ...query, course: "", unit: "", card: undefined })} />
      {programmes.map(p => <Action key={p.routeId} label={p.name} secondary selected={query.course === p.routeId}
        onPress={() => change({ ...query, course: p.routeId, unit: "", card: undefined })} />)}</View>
    {result.status === "ready" ? <View style={styles.row}><Action label="모든 단원" secondary selected={!query.unit} onPress={() => change({ ...query, unit: "", card: undefined })} />
      {result.catalog.units.map(unit => <Action key={unit} label={unit} secondary selected={query.unit === unit} onPress={() => change({ ...query, unit, card: undefined })} />)}</View> : null}
    <Action label="카드 필터 초기화" secondary onPress={() => change({ q: "", course: "", unit: "" })} />
    {result.status !== "ready" ? <Text accessibilityRole="alert">카드 목록을 사용할 수 없습니다.</Text> :
      result.filterIssue || result.selectionIssue ? <Text accessibilityRole="alert" style={styles.error}>카드 선택이나 검색 조건이 올바르지 않습니다. 필터를 초기화해 주세요.</Text> :
      !item ? <Body>조건에 맞는 카드가 없습니다.</Body> :
      <Card><Body>{item.course.name} · {position + 1} / {result.items.length}</Body><Heading>{item.card.front}</Heading>
        <Action label={revealedId === item.card.id ? "해설 숨기기" : "해설 확인"} secondary onPress={() => {
          setRevealedId(revealedId === item.card.id ? null : item.card.id);
          if (revealedId !== item.card.id) changeAndReveal(item.card.id);
        }} />
        {revealedId === item.card.id ? <Text accessibilityLiveRegion="polite" style={styles.body}>{item.card.back}</Text> : null}
        <Action label="이전 카드" disabled={position <= 0} onPress={() => move(-1)} />
        <Action label="다음 카드" disabled={position >= result.items.length - 1} onPress={() => move(1)} />
      </Card>}
  </Page>;
  function changeAndReveal(id: string) { change({ ...query, card: id }); setRevealedId(id); }
}

import { useState } from "react";
import { Text, TextInput, View } from "react-native";
import { router, useLocalSearchParams } from "expo-router";
import { searchLearning, type LearningSearchParams } from "@securitylearning/learning-core/search";
import { programmes, searchData } from "../src/data";
import { useSession } from "../src/session";
import { Page, Action, Card, Heading, Body, styles } from "../src/ui";
import { Icon } from "../src/icon";
export default function Search() {
  const incoming = useLocalSearchParams<{ q?: string | string[]; course?: string | string[] }>();
  const { preferences, update } = useSession();
  const [params, setParams] = useState<LearningSearchParams>(() => ({
    q: incoming.q ?? preferences.search.q, course: incoming.course ?? preferences.search.course,
  }));
  const result = searchLearning(searchData, { status: "ready", programmes }, params);
  function change(next: LearningSearchParams) {
    setParams(next);
    if (typeof next.q === "string" && typeof next.course === "string") {
      const search = { q: next.q, course: next.course };
      update(previous => ({ ...previous, search }));
    }
  }
  return <Page title="과정·개념 검색" subtitle="검색 조건은 상세 화면을 다녀와도 유지됩니다.">
    <Icon name="search" />
    <TextInput accessibilityLabel="과정과 개념 검색어" placeholder="예: 최소 권한" style={styles.input}
      value={typeof params.q === "string" ? params.q : ""} onChangeText={q => change({ ...params, q })} />
    <Heading>과정 선택</Heading><View style={styles.row}>
      <Action label="전체 과정" secondary selected={params.course === ""} onPress={() => change({ ...params, course: "" })} />
      {programmes.map(p => <Action key={p.routeId} label={p.name} secondary selected={params.course === p.routeId}
        onPress={() => change({ ...params, course: p.routeId })} />)}
    </View>
    <Action label="검색 조건 초기화" secondary onPress={() => change({ q: "", course: "" })} />
    {result.status !== "ready" ? <Text accessibilityRole="alert">{result.message}</Text> :
      result.error ? <Text accessibilityRole="alert" style={styles.error}>{result.error}</Text> : <>
        <Heading>과정 {result.courses.length}개 · 개념 {result.concepts.length}개</Heading>
        {result.courses.length + result.concepts.length === 0 ? <Body>일치하는 항목이 없습니다. 검색어나 과정을 바꿔 보세요.</Body> : null}
        {[...result.courses, ...result.concepts].map(item => <Card key={item.kind + item.id}>
          <Body>{item.kind === "course" ? "과정" : item.courseName}</Body><Heading>{item.title}</Heading><Body>{item.description}</Body>
          <Action label={item.title + " 상세 보기"} onPress={() => router.push({
            pathname: item.kind === "course" ? "/courses/[id]" : "/concepts/[id]", params: { id: item.id },
          })} />
        </Card>)}
      </>}
  </Page>;
}

import { router } from "expo-router";
import { Page, Action } from "../src/ui";
export default function NotFound() {
  return <Page title="화면을 찾을 수 없습니다"><Action label="과정 목록으로" onPress={() => router.replace("/")} /></Page>;
}

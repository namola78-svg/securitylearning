import { Stack } from "expo-router";
import { ActivityIndicator, Text, View } from "react-native";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { StatusBar } from "expo-status-bar";
import { SessionProvider, useSession } from "../src/session";
import { colors } from "../src/ui";
function Routes() {
  const { ready } = useSession();
  if (!ready) return <View style={{ flex: 1, justifyContent: "center", alignItems: "center", gap: 16 }}>
    <ActivityIndicator accessibilityLabel="학습 설정 불러오는 중" color={colors.accent} />
    <Text accessibilityLiveRegion="polite">학습 설정을 불러오고 있습니다.</Text>
  </View>;
  return <Stack screenOptions={{ headerTintColor: colors.accent, headerTitle: "SecurityLearning" }} />;
}
export default function Layout() {
  return <SafeAreaProvider><SessionProvider><StatusBar style="dark" /><Routes /></SessionProvider></SafeAreaProvider>;
}

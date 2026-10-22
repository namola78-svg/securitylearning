import { Pressable, ScrollView, StyleSheet, Text, View, type TextStyle, type ViewStyle } from "react-native";
import type { ReactNode } from "react";
import { useSession } from "./session";
export const colors = { ink: "#172e3b", muted: "#506270", accent: "#075e69", line: "#ccdce0", paper: "#f2f7f8" };
export function Page({ title, subtitle, children }: { title: string; subtitle?: string; children: ReactNode }) {
  const { mode, reset } = useSession();
  return <ScrollView style={styles.page} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
    <Text style={styles.eyebrow}>SECURITYLEARNING · DEMO</Text>
    <Text accessibilityRole="header" style={styles.title}>{title}</Text>
    {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
    <View style={styles.notice}><Text style={styles.note}>직접 작성한 합성 학습 예시입니다. 공식 기출·자격 역량 증명이 아닙니다.</Text></View>
    {mode === "memory" ? <Text accessibilityRole="alert" style={styles.error}>기기에 저장하지 못했습니다. 이번 실행에서는 계속 사용할 수 있습니다.</Text> : null}
    {reset ? <Text accessibilityRole="alert" style={styles.error}>저장된 설정을 읽지 못해 기본값으로 시작했습니다.</Text> : null}
    {children}
  </ScrollView>;
}
export function Action({ label, onPress, selected = false, disabled = false, secondary = false }: {
  label: string; onPress(): void; selected?: boolean; disabled?: boolean; secondary?: boolean;
}) {
  return <Pressable accessibilityRole="button" accessibilityState={{ selected, disabled }} disabled={disabled}
    onPress={onPress} style={({ pressed }) => [styles.action, (secondary || selected) && styles.secondary, pressed && { opacity: .75 }, disabled && { opacity: .4 }]}>
    <Text style={[styles.actionText, (secondary || selected) && { color: colors.accent }]}>{label}</Text>
  </Pressable>;
}
export function Card({ children }: { children: ReactNode }) { return <View style={styles.card}>{children}</View>; }
export function Heading({ children }: { children: ReactNode }) { return <Text accessibilityRole="header" style={styles.heading}>{children}</Text>; }
export function Body({ children }: { children: ReactNode }) { return <Text style={styles.body}>{children}</Text>; }
export const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: colors.paper },
  content: { padding: 20, gap: 16, paddingBottom: 44, width: "100%", maxWidth: 820, alignSelf: "center" },
  eyebrow: { color: colors.accent, fontSize: 12, fontWeight: "700", letterSpacing: 1.5 },
  title: { color: colors.ink, fontSize: 29, fontWeight: "800" },
  subtitle: { color: colors.muted, fontSize: 16, lineHeight: 25 },
  notice: { backgroundColor: "#e2eff0", padding: 14, borderRadius: 10 },
  note: { color: colors.accent, fontSize: 13, lineHeight: 21 },
  error: { color: "#9c3023", fontSize: 15, lineHeight: 24 },
  card: { backgroundColor: "#fff", borderWidth: 1, borderColor: colors.line, borderRadius: 16, padding: 20, gap: 12 },
  heading: { color: colors.ink, fontSize: 20, fontWeight: "700" },
  body: { color: colors.ink, fontSize: 16, lineHeight: 27 },
  action: { backgroundColor: colors.accent, paddingVertical: 14, paddingHorizontal: 16, borderRadius: 10, minHeight: 48, justifyContent: "center", borderWidth: 1, borderColor: colors.accent },
  actionText: { color: "#fff", fontSize: 16, fontWeight: "600", textAlign: "center" },
  secondary: { backgroundColor: "#eef7f7", borderColor: "#8aafb5" },
  input: { backgroundColor: "#fff", color: colors.ink, padding: 14, minHeight: 50, borderWidth: 1, borderColor: "#728d96", borderRadius: 10, fontSize: 16 },
  row: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
} satisfies Record<string, ViewStyle | TextStyle>);

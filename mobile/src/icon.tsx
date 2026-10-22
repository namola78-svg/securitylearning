import { SvgXml } from "react-native-svg";
import icons from "./icons.json";
import { colors } from "./ui";
export function Icon({ name }: { name: keyof typeof icons }) {
  return <SvgXml xml={icons[name]} color={colors.accent} width={28} height={28} accessibilityElementsHidden importantForAccessibility="no-hide-descendants" />;
}

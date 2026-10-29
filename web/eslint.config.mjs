import js from "@eslint/js";
import tseslint from "typescript-eslint";
import reactHooks from "eslint-plugin-react-hooks";
import jsxA11y from "eslint-plugin-jsx-a11y";
import globals from "globals";
import { defineConfig, globalIgnores } from "eslint/config";

export default defineConfig([
  globalIgnores([".next/**", "out/**", "build/**", "coverage/**", "next-env.d.ts"]),
  js.configs.recommended,
  ...tseslint.configs.recommended,
  reactHooks.configs.flat.recommended,
  jsxA11y.flatConfigs.recommended,
  {
    files: ["**/*.{js,mjs,cjs}"],
    languageOptions: { globals: globals.node },
  },
  {
    files: ["**/*.{ts,tsx}"],
    languageOptions: { globals: { ...globals.node, ...globals.browser } },
    rules: { "no-undef": "off" },
  },
  {
    files: ["scripts/verify-learning-search.mjs", "scripts/verify-browser.mjs", "scripts/verify-private-rdf-preview.mjs", "scripts/verify-assessment-browser.mjs", "scripts/verify-assessment-recovery.mjs", "scripts/verify-assessment-capacity-feedback.mjs", "scripts/verify-assessment-tabs.mjs", "scripts/verify-assessment-history.mjs", "scripts/verify-assessment-review.mjs", "scripts/verify-assessment-answer-check.mjs", "scripts/verify-assessment-resume.mjs"],
    languageOptions: { globals: { ...globals.node, ...globals.browser } },
  },
]);

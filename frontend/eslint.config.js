import globals from "globals";
import pluginVue from "eslint-plugin-vue";
import { defineConfig } from "eslint/config";

export default defineConfig([
  { ignores: ["dist/**"] },
  {
    files: ["**/*.{js,mjs,cjs,vue}"],
    languageOptions: {
      sourceType: "module",
      globals: globals.browser,
    },
  },
  ...pluginVue.configs["flat/essential"],
]);

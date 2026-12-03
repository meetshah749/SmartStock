import nextVitals from "eslint-config-next/core-web-vitals";

export default [
  ...nextVitals,
  {
    ignores: [".next/**", "node_modules/**", "next-env.d.ts"],
    rules: {
      // Existing React 18 hydration/data-loading effects are supported. Keep the
      // compiler's render-performance guidance visible without blocking fixes.
      "react-hooks/set-state-in-effect": "warn",
    },
  },
];

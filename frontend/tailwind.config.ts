import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        obsidian: "#0B0D12",
        surface: "#111827",
        surfaceElevated: "#161F32",
        crimson: "#E11D48",
        amberAccent: "#F59E0B",
      },
      boxShadow: {
        crimsonGlow: "0 0 24px -6px rgba(225, 29, 72, 0.35)",
        amberGlow: "0 0 24px -6px rgba(245, 158, 11, 0.3)",
      },
    },
  },
  plugins: [],
};

export default config;

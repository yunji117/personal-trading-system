"use client";

import { useTheme } from "./ThemeProvider";

export default function ThemeToggleButton() {
  const { theme, toggleTheme } = useTheme();

  return (
    <button type="button" className="theme-toggle-button" onClick={toggleTheme}>
      {theme === "dark" ? "라이트 모드" : "다크 모드"}
    </button>
  );
}

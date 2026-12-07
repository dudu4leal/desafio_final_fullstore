---
name: "React"
skillName: "react"
tier: 1
detection:
  extensions: [".tsx", ".jsx"]
  excludeIf:
    files: ["angular.json"]
docUrls:
  - "https://react.dev/"
keywords: ["react", "jsx", "tsx", "hooks"]
---

# React Stack

This project uses **React**. When answering questions about this codebase:

1. **Primary source**: Use WebFetch on `https://react.dev/` — the official documentation.
2. **Extensions**: `.tsx`, `.jsx` files (React components with JSX/TSX).
3. **Language**: TypeScript preferred (`.tsx`). If `.jsx`, plain JavaScript.
4. **Hooks**: useState, useEffect, useContext, useRef — functional components over class components.

Prefer WebFetch on react.dev URLs over generic WebSearch.

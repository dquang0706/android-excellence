---
type: regex
pattern: 'gradlew[^\n]*\b(test\w*|check|build)\b'
target: { source: file, path: .github/workflows/build.yml }
---

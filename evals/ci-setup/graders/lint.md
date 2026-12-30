---
type: regex
pattern: 'gradlew[^\n]*\b(lint\w*|check|build)\b'
target: { source: file, path: .github/workflows/build.yml }
---

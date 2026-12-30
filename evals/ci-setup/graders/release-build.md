---
type: regex
pattern: '(assemble|bundle)\w*Release|gradlew[^\n]*\s:?(app:)?(build|assemble)\b'
target: { source: file, path: .github/workflows/build.yml }
---

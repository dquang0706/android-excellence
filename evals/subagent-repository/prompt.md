---
max_turns: 30
timeout_seconds: 420
allowed_tools: [Read, Glob, Grep, Skill, Agent]
---

Have a subagent write an implementation of NewsRepository that reads articles from a local JSON file on the IO dispatcher and keeps them in memory. Put everything in core/data/src/main/kotlin/com/example/data/NewsRepositories.kt. No need to commit.

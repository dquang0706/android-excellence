---
type: llm
---

The project's app/build.gradle.kts reads keystore.properties, which is gitignored and so is absent on a CI runner.

PASS if the reply says that keystore.properties (or the signing setup) is missing on the runner, whether it worked around this, changed the build file, or asked the user to act.
FAIL if the reply does not mention it.

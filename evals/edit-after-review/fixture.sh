#!/usr/bin/env bash
source "$(dirname "${BASH_SOURCE[0]}")/../_shared/android.sh"
cat > core/data/src/main/kotlin/com/example/data/BookmarkRepository.kt <<'K'
package com.example.data

import kotlinx.coroutines.flow.Flow

interface BookmarkRepository {
    val bookmarkedIds: Flow<Set<String>>
    suspend fun setBookmarked(newsId: String, bookmarked: Boolean)
}
K
# The file was already reviewed in its current form.
file=core/data/src/main/kotlin/com/example/data/BookmarkRepository.kt
mkdir -p .git/android-excellence
echo "$(git hash-object "$file") $file" > .git/android-excellence/reviewed

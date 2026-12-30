# Sourced by each case's fixture.sh: a small Android-shaped repository with one commit.
set -euo pipefail

git init -q -b main .
git config user.name "Eval" && git config user.email "eval@example.com"
mkdir -p gradle feature/news/src/main/kotlin/com/example/news core/data/src/main/kotlin/com/example/data
cat > settings.gradle.kts <<'K'
rootProject.name = "News"
include(":core:data", ":feature:news")
K
cat > gradle/libs.versions.toml <<'K'
[plugins]
android-library = { id = "com.android.library", version = "9.0.0" }
K
echo 'plugins { alias(libs.plugins.android.library) }' | tee core/data/build.gradle.kts > feature/news/build.gradle.kts
cat > README.md <<'K'
# News
Small Android sample. There is no Gradle wrapper here, so the project cannot be built locally.
K
cat > core/data/src/main/kotlin/com/example/data/NewsRepository.kt <<'K'
package com.example.data

import kotlinx.coroutines.flow.Flow

data class NewsItem(val id: String, val title: String)

interface NewsRepository {
    val news: Flow<List<NewsItem>>
    suspend fun sync()
}
K
cat > feature/news/src/main/kotlin/com/example/news/NewsViewModel.kt <<'K'
package com.example.news

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.data.NewsItem
import com.example.data.NewsRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn

sealed interface NewsUiState {
    data object Loading : NewsUiState
    data class Success(val items: List<NewsItem>) : NewsUiState
}

@HiltViewModel
class NewsViewModel @Inject constructor(
    private val newsRepository: NewsRepository,
) : ViewModel() {
    val uiState: StateFlow<NewsUiState> = newsRepository.news
        .map<List<NewsItem>, NewsUiState>(NewsUiState::Success)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), NewsUiState.Loading)
}
K
cat > feature/news/src/main/kotlin/com/example/news/NewsScreen.kt <<'K'
package com.example.news

import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle

@Composable
fun NewsRoute(modifier: Modifier = Modifier, viewModel: NewsViewModel = hiltViewModel()) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    NewsScreen(uiState = uiState, onShareClick = {}, modifier = modifier)
}

@Composable
internal fun NewsScreen(uiState: NewsUiState, onShareClick: () -> Unit, modifier: Modifier = Modifier) {
    when (uiState) {
        NewsUiState.Loading -> Text("Loading", modifier)
        is NewsUiState.Success -> LazyColumn(modifier) {
            items(uiState.items, key = { it.id }) { Text(it.title) }
            item { Button(onClick = onShareClick) { Text("Share") } }
        }
    }
}
K
git add -A && git commit -qm "Initial commit"

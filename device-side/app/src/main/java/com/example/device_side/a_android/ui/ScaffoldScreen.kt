package com.example.device_side.a_android.ui

import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import com.example.device_side.R

/** 担当A: 起動確認用の表示。機能画面・画面遷移はこれから実装する。 */
@Composable
fun ScaffoldScreen(modifier: Modifier = Modifier) {
    Text(
        text = stringResource(R.string.scaffold_message),
        modifier = modifier,
    )
}

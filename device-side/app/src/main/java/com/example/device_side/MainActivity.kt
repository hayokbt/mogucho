package com.example.device_side

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Scaffold
import androidx.compose.ui.Modifier
import com.example.device_side.a_android.ui.ScaffoldScreen
import com.example.device_side.ui.theme.DevicesideTheme

// 担当A: アプリの入口。画面はa_android、保存・集計処理はc_internalに配置する。
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            DevicesideTheme {
                Scaffold(modifier = Modifier.fillMaxSize()) { innerPadding ->
                    ScaffoldScreen(
                        modifier = Modifier.padding(innerPadding)
                    )
                }
            }
        }
    }
}

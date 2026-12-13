package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun CameraScreen(onBack: () -> Unit, onCapture: () -> Unit) {
    Column(Modifier.fillMaxSize().background(Color(0xFF142D23))) {
        PageHeader("食事を撮影", onBack, dark = true)
        Column(
            Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 24.dp),
            verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Box(Modifier.fillMaxWidth().aspectRatio(1f).clip(RoundedCornerShape(24.dp)).background(Color(0xFF264535)).padding(12.dp)) {
                MealIllustration(Modifier.fillMaxSize().clip(RoundedCornerShape(20.dp)))
                Text("サンプル画像", Modifier.align(Alignment.BottomCenter).padding(12.dp).background(Forest, CircleShape).padding(horizontal = 12.dp, vertical = 5.dp),
                    fontSize = 10.sp, color = Color.White)
            }
            Spacer(Modifier.height(20.dp))
            Text("食事全体が枠に入るように撮影", color = Color.White, fontSize = 14.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(8.dp))
            Text("明るい場所で、真上から撮るのがおすすめです。", color = Color(0xFFAABFB0), fontSize = 11.sp, textAlign = TextAlign.Center)
        }
        Column(Modifier.fillMaxWidth().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Surface(onClick = onCapture, shape = CircleShape, color = Cream, modifier = Modifier.size(76.dp)) {
                Box(Modifier.padding(6.dp).background(Cream, CircleShape), contentAlignment = Alignment.Center) {
                    Surface(shape = CircleShape, border = BorderStroke(1.dp, Green), color = Cream, modifier = Modifier.fillMaxSize()) {
                        Box(contentAlignment = Alignment.Center) { Text("◎", color = Green, fontSize = 32.sp) }
                    }
                }
            }
            Spacer(Modifier.height(10.dp))
            Text("タップしてサンプル写真を確認", color = Color(0xFFAABFB0), fontSize = 10.sp)
        }
    }
}

@Preview(name = "02 食事を撮影", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun CameraPreview() { MealDesignTheme { CameraScreen({}, {}) } }

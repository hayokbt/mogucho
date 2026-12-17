package com.example.device_side.a_android.ui.screens

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.*
import androidx.camera.view.LifecycleCameraController
import androidx.camera.view.PreviewView
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.example.device_side.a_android.camera.MealPhotos
import com.example.device_side.a_android.ui.*
import kotlinx.coroutines.*

@Composable
internal fun CameraCaptureScreen(onBack: () -> Unit, onCaptured: (String) -> Unit) {
    val context = LocalContext.current
    val lifecycle = LocalLifecycleOwner.current
    val scope = rememberCoroutineScope()
    val photos = remember { MealPhotos(context) }
    var granted by remember { mutableStateOf(ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) }
    var error by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    var ready by remember { mutableStateOf(false) }
    var revision by remember { mutableIntStateOf(0) }
    var front by remember { mutableStateOf(false) }
    val controller = remember { LifecycleCameraController(context).apply { setEnabledUseCases(LifecycleCameraController.IMAGE_CAPTURE) } }
    val captureCallback by rememberUpdatedState(onCaptured)
    val permission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted = it }
    DisposableEffect(lifecycle) {
        val observer = androidx.lifecycle.LifecycleEventObserver { _, event ->
            if (event == androidx.lifecycle.Lifecycle.Event.ON_RESUME)
                granted = ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED
        }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer) }
    }
    DisposableEffect(granted, lifecycle, revision, front) {
        var active = true
        ready = false
        var source: androidx.lifecycle.LiveData<CameraState>? = null
        val observer = androidx.lifecycle.Observer<CameraState> {
            ready = it.type == CameraState.Type.OPEN
            if (it.error != null) error = "カメラを利用できません。再試行やカメラ切替をお試しください。"
        }
        if (granted) {
            try {
                controller.cameraSelector = if (front) CameraSelector.DEFAULT_FRONT_CAMERA else CameraSelector.DEFAULT_BACK_CAMERA
                controller.bindToLifecycle(lifecycle)
                controller.initializationFuture.addListener({
                    if (active) try {
                        controller.initializationFuture.get()
                        source = controller.cameraInfo?.cameraState
                        source?.observe(lifecycle, observer)
                    } catch (_: Exception) { error = "カメラを起動できませんでした。前後のカメラ切替をお試しください。" }
                }, ContextCompat.getMainExecutor(context))
            } catch (_: Exception) { error = "カメラを起動できませんでした。前後のカメラ切替や再試行をお試しください。" }
        }
        onDispose { active = false; source?.removeObserver(observer); ready = false; controller.unbind() }
    }
    Column(Modifier.fillMaxSize()) {
        PageHeader("食事を撮影", onBack)
        if (granted) AndroidView(factory = { PreviewView(it).apply { this.controller = controller } },
            modifier = Modifier.weight(1f).fillMaxWidth())
        else Column(Modifier.weight(1f).padding(20.dp)) {
            Text("撮影にはカメラへのアクセス許可が必要です。")
            Button(onClick = { permission.launch(Manifest.permission.CAMERA) }) { Text("カメラを許可") }
            TextButton(onClick = { context.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:${context.packageName}"))) }) { Text("端末のアプリ設定を開く") }
        }
        Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Label("明るい場所で、食事全体が入るように撮影してください。")
            error?.let { DesignNotice(it, true) }
            Row {
                TextButton(onClick = { error = null; front = !front }, enabled = !busy && granted) { Text("前後カメラを切替") }
                TextButton(onClick = { error = null; revision++ }, enabled = !busy) { Text("再試行") }
            }
            PrimaryAction(if (busy) "写真を処理中…" else if (!ready && granted) "カメラを準備中…" else "写真を撮る", {
                busy = true; error = null
                val file = photos.captureFile()
                try {
                    controller.takePicture(ImageCapture.OutputFileOptions.Builder(file).build(),
                        ContextCompat.getMainExecutor(context), object : ImageCapture.OnImageSavedCallback {
                            override fun onImageSaved(output: ImageCapture.OutputFileResults) {
                                if (!scope.isActive) { photos.delete(file.path); return }
                                scope.launch {
                                    var prepared: java.io.File? = null
                                    var handedOff = false
                                    try {
                                        withContext(Dispatchers.IO) { prepared = photos.prepare(file) }
                                        ensureActive()
                                        captureCallback(requireNotNull(prepared).path)
                                        handedOff = true
                                    } catch (e: CancellationException) { throw e }
                                    catch (_: Exception) { error = "写真を処理できませんでした。もう一度撮影してください。" }
                                    finally {
                                        busy = false
                                        photos.delete(file.path)
                                        if (!handedOff) photos.delete(prepared?.path)
                                    }
                                }
                            }
                            override fun onError(exception: ImageCaptureException) {
                                photos.delete(file.path); busy = false; error = "撮影に失敗しました。再試行してください。"
                            }
                        })
                } catch (_: Exception) { photos.delete(file.path); busy = false; error = "カメラが利用できません。再試行してください。" }
            }, granted && ready && !busy)
        }
    }
}

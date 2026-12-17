package com.example.device_side.a_android.ui

import android.content.pm.PackageManager
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.ContextCompat

/** 接続操作時に許可を要求。未設定URLでは要求しない。 */
@Composable
internal fun rememberNetworkAction(onDenied: () -> Unit): (String, () -> Unit) -> Unit {
    val context = LocalContext.current
    var pending by remember { mutableStateOf<(() -> Unit)?>(null) }
    val denied by rememberUpdatedState(onDenied)
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        val action = pending
        pending = null
        if (granted) action?.invoke() else denied()
    }
    return { base, action ->
        if (base.isNotBlank() && Build.VERSION.SDK_INT >= 37 &&
            ContextCompat.checkSelfPermission(context, "android.permission.ACCESS_LOCAL_NETWORK") != PackageManager.PERMISSION_GRANTED) {
            if (pending == null) { pending = action; launcher.launch("android.permission.ACCESS_LOCAL_NETWORK") }
        } else action()
    }
}

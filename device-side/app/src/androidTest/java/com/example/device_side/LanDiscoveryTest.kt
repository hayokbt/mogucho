package com.example.device_side

import android.content.Context
import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import android.os.Build
import androidx.test.platform.app.InstrumentationRegistry
import com.example.device_side.a_android.network.*
import java.net.URI
import java.util.UUID
import kotlinx.coroutines.*
import org.junit.Assert.*
import org.junit.Test

class LanDiscoveryTest {
    @Test fun androidNsdFindsAnAdvertisedMoguchoServer() = runBlocking {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val context = instrumentation.targetContext
        if (Build.VERSION.SDK_INT >= 37) {
            instrumentation.uiAutomation.grantRuntimePermission(context.packageName, "android.permission.ACCESS_LOCAL_NETWORK")
        }
        val manager = context.getSystemService(Context.NSD_SERVICE) as NsdManager
        val registered = CompletableDeferred<String>()
        val listener = object : NsdManager.RegistrationListener {
            override fun onServiceRegistered(info: NsdServiceInfo) { registered.complete(info.serviceName) }
            override fun onRegistrationFailed(info: NsdServiceInfo, error: Int) { registered.completeExceptionally(IllegalStateException("NSD registration: $error")) }
            override fun onServiceUnregistered(info: NsdServiceInfo) {}
            override fun onUnregistrationFailed(info: NsdServiceInfo, error: Int) {}
        }
        val info = NsdServiceInfo().apply {
            serviceName = "mogucho-test-${UUID.randomUUID()}"
            serviceType = LanDiscovery.SERVICE_TYPE
            port = 8123
            setAttribute("app", "mogucho")
            setAttribute("api", "v1")
        }
        manager.registerService(info, NsdManager.PROTOCOL_DNS_SD, listener)
        try {
            val name = withTimeout(10_000) { registered.await() }
            val endpoint = LanEndpointResolver(LanDiscovery(context)).resolve("http://old.invalid:8000/", name)
            assertEquals("http", URI(endpoint).scheme)
            assertEquals(8123, URI(endpoint).port)
            assertNotEquals("old.invalid", URI(endpoint).host)
        } finally { manager.unregisterService(listener) }
    }
}

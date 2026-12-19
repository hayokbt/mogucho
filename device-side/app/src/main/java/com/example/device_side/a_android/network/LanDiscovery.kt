package com.example.device_side.a_android.network

import android.content.Context
import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import android.net.wifi.WifiManager
import android.os.Build
import java.net.Inet4Address
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withTimeoutOrNull
import okhttp3.HttpUrl

data class LanServer(val name: String, val url: String)

interface LanServiceDiscovery {
    fun servers(name: String? = null): Flow<List<LanServer>>
}

/** 保存するのはサービス名。送信のたびに現在のアドレスを調べ、別のPCへ切り替えない。 */
class LanEndpointResolver(private val discovery: LanServiceDiscovery) {
    suspend fun resolve(manualUrl: String, serviceName: String?): String {
        if (serviceName == null) return manualUrl
        return withTimeoutOrNull(8_000) {
            discovery.servers(serviceName).map { list -> list.firstOrNull { it.name == serviceName }?.url }
                .filterNotNull().firstOrNull()
        } ?: throw ApiException("SERVER_NOT_FOUND", "選択したサーバーが見つかりません。同じLANとPCの起動を確認してください。")
    }
}

/** Android標準のDNS-SD。探索中だけマルチキャストを受信し、終了時に解放する。 */
@Suppress("DEPRECATION")
class LanDiscovery(context: Context) : LanServiceDiscovery {
    private val manager = context.getSystemService(Context.NSD_SERVICE) as NsdManager
    private val wifi = context.applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
    private val resolveMutex = Mutex()

    private fun events(): Flow<Pair<Boolean, NsdServiceInfo>> = callbackFlow {
        val lock = wifi.createMulticastLock("mogucho-discovery").apply { setReferenceCounted(false) }
        val stopped = AtomicBoolean(false)
        val listener = object : NsdManager.DiscoveryListener {
            override fun onDiscoveryStarted(type: String) {
                if (stopped.get()) runCatching { manager.stopServiceDiscovery(this) }
            }
            override fun onServiceFound(info: NsdServiceInfo) { trySend(true to info) }
            override fun onServiceLost(info: NsdServiceInfo) { trySend(false to info) }
            override fun onDiscoveryStopped(type: String) { close() }
            override fun onStartDiscoveryFailed(type: String, code: Int) {
                close(ApiException("DISCOVERY_FAILED", "サーバーを検索できません。LANの許可とWi-Fi接続を確認してください。"))
            }
            override fun onStopDiscoveryFailed(type: String, code: Int) { close() }
        }
        try {
            lock.acquire()
            manager.discoverServices(SERVICE_TYPE, NsdManager.PROTOCOL_DNS_SD, listener)
            awaitClose { stopped.set(true); runCatching { manager.stopServiceDiscovery(listener) } }
        } finally {
            if (lock.isHeld) lock.release()
        }
    }

    override fun servers(name: String?): Flow<List<LanServer>> = flow {
        val known = linkedMapOf<String, LanServer>()
        emit(emptyList())
        events().collect { (found, service) ->
            if (name == null || service.serviceName == name) {
                if (!found) known.remove(service.serviceName)
                else {
                    val resolved = resolveMutex.withLock {
                        withTimeoutOrNull(3_000) { resolveService(service) }
                    }
                    if (resolved != null) known[resolved.name] = resolved
                }
                emit(known.values.sortedBy { it.name })
            }
        }
    }

    private suspend fun resolveService(service: NsdServiceInfo): LanServer? = suspendCancellableCoroutine { continuation ->
        val listener = object : NsdManager.ResolveListener {
            override fun onResolveFailed(info: NsdServiceInfo, code: Int) {
                if (continuation.isActive) continuation.resume(null)
            }
            override fun onServiceResolved(info: NsdServiceInfo) {
                if (!continuation.isActive) return
                val host = if (Build.VERSION.SDK_INT >= 34) info.hostAddresses.filterIsInstance<Inet4Address>().firstOrNull()
                    else info.host as? Inet4Address
                val app = info.attributes["app"]?.toString(Charsets.UTF_8)
                val api = info.attributes["api"]?.toString(Charsets.UTF_8)
                val url = if (host != null && info.port in 1..65535 && app == "mogucho" && api == "v1") {
                    HttpUrl.Builder().scheme("http").host(host.hostAddress!!).port(info.port).build().toString()
                } else null
                continuation.resume(url?.let { LanServer(info.serviceName, it) })
            }
        }
        continuation.invokeOnCancellation {
            if (Build.VERSION.SDK_INT >= 34) runCatching { manager.stopServiceResolution(listener) }
        }
        try { manager.resolveService(service, listener) }
        catch (error: Exception) { if (continuation.isActive) continuation.resumeWithException(error) }
    }

    companion object { const val SERVICE_TYPE = "_mogucho._tcp." }
}

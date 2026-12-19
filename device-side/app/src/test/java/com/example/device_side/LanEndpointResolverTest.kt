package com.example.device_side

import com.example.device_side.a_android.network.*
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import org.junit.Assert.*
import org.junit.Test

class LanEndpointResolverTest {
    @Test fun manualAddressDoesNotStartDiscovery() = runBlocking {
        val discovery = object : LanServiceDiscovery {
            override fun servers(name: String?): Flow<List<LanServer>> = error("手入力では探索しない")
        }
        assertEquals("http://10.0.2.2:8000/", LanEndpointResolver(discovery).resolve("http://10.0.2.2:8000/", null))
    }

    @Test fun followsNewAddressOfSelectedServerAndIgnoresOtherTeamPcs() = runBlocking {
        var address = "http://192.168.1.2:8000/"
        var searches = 0
        val discovery = object : LanServiceDiscovery {
            override fun servers(name: String?) = flow {
                assertEquals("mogucho-team-c", name)
                searches++
                emit(listOf(LanServer("mogucho-team-b", "http://192.168.1.9:8000/")))
                emit(listOf(LanServer("mogucho-team-c", address)))
            }
        }
        val resolver = LanEndpointResolver(discovery)
        assertEquals(address, resolver.resolve("http://old-address:8000/", "mogucho-team-c"))
        address = "http://192.168.1.31:9000/"
        assertEquals(address, resolver.resolve("http://old-address:8000/", "mogucho-team-c"))
        assertEquals(2, searches)
    }

    @Test fun missingSelectedServerDoesNotFallBackToAnotherPcOrOldIp() = runBlocking {
        val discovery = object : LanServiceDiscovery {
            override fun servers(name: String?) = flowOf(listOf(LanServer("another-pc", "http://192.168.1.9:8000/")))
        }
        val error = runCatching { LanEndpointResolver(discovery).resolve("http://old-address:8000/", "selected-pc") }.exceptionOrNull()
        assertTrue(error is ApiException)
        assertTrue(error!!.message!!.contains("選択したサーバー"))
    }

    @Test fun cancellingRequestClosesDiscovery() = runBlocking {
        val started = CompletableDeferred<Unit>()
        var closed = false
        val discovery = object : LanServiceDiscovery {
            override fun servers(name: String?) = flow<List<LanServer>> {
                try { started.complete(Unit); awaitCancellation() }
                finally { closed = true }
            }
        }
        val job = launch { LanEndpointResolver(discovery).resolve("", "selected-pc") }
        started.await()
        job.cancelAndJoin()
        assertTrue(closed)
    }
}

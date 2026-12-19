package com.example.device_side.a_android.network

import com.example.device_side.a_android.data.settings.AppSettings
import java.io.File
import java.io.IOException
import java.util.concurrent.TimeUnit
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException
import kotlinx.coroutines.suspendCancellableCoroutine
import okhttp3.*
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.asRequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject

/** リダイレクト/自動再送をせず、取消を実際のHTTP呼出しへ伝える。 */
class ApiClient(private val client: OkHttpClient = OkHttpClient.Builder()
    .connectTimeout(15, TimeUnit.SECONDS).readTimeout(120, TimeUnit.SECONDS)
    // 画面操作中にサーバーのkeep-aliveが切れるため、待機接続は次の操作へ持ち越さない。
    .connectionPool(ConnectionPool(0, 1, TimeUnit.SECONDS))
    .callTimeout(150, TimeUnit.SECONDS).retryOnConnectionFailure(false)
    .followRedirects(false).followSslRedirects(false).build()) {
    private fun url(base: String, path: String): HttpUrl {
        val normalized = AppSettings.normalizeBaseUrl(base)
        if (normalized.isEmpty()) throw ApiException("NO_ENDPOINT", "アプリ設定でAPI接続先を登録してください。")
        return normalized.toHttpUrl().newBuilder().addPathSegments("api/v1/$path").build()
    }
    suspend fun health(base: String) = ApiCodec.health(request(Request.Builder().url(url(base, "health")).build()))
    suspend fun analyze(base: String, file: File): Analysis {
        require(file.isFile && file.length() in 1..10_000_000)
        val body = MultipartBody.Builder().setType(MultipartBody.FORM)
            .addFormDataPart("image", "meal.jpg", file.asRequestBody("image/jpeg".toMediaType())).build()
        return decode { ApiCodec.analysis(request(Request.Builder().url(url(base, "meals/analyze")).post(body).build())) }
    }
    suspend fun recommendations(base: String, input: JSONObject) = decode {
        ApiCodec.recommendations(request(Request.Builder().url(url(base, "recommendations"))
            .post(input.toString().toRequestBody("application/json; charset=utf-8".toMediaType())).build()))
    }
    suspend fun recipe(base: String, id: String) = decode {
        require(id.length in 1..128)
        val endpoint = url(base, "recipes").newBuilder().addPathSegment(id).build()
        ApiCodec.recipe(request(Request.Builder().url(endpoint).build()))
    }
    private suspend fun <T> decode(block: suspend () -> T): T = try { block() }
        catch (e: ApiException) { throw e }
        catch (e: kotlinx.coroutines.CancellationException) { throw e }
        catch (_: IllegalArgumentException) { throw ApiException("INVALID_RESPONSE", "サーバーの応答形式を確認してください。") }
        catch (_: org.json.JSONException) { throw ApiException("INVALID_RESPONSE", "サーバーの応答を読み取れませんでした。") }
        catch (_: IllegalStateException) { throw ApiException("INVALID_RESPONSE", "サーバーの応答形式を確認してください。") }
    private suspend fun request(request: Request): JSONObject = suspendCancellableCoroutine { continuation ->
        val call = client.newCall(request)
        continuation.invokeOnCancellation { call.cancel() }
        call.enqueue(object : Callback {
            override fun onFailure(call: Call, e: IOException) {
                if (continuation.isActive) continuation.resumeWithException(
                    ApiException("NETWORK_ERROR", "接続できませんでした。接続先・ネットワーク・サーバーを確認して再試行してください。"))
            }
            override fun onResponse(call: Call, response: Response) {
                try {
                    val json = response.use {
                        val body = it.body ?: throw ApiException("INVALID_RESPONSE", "サーバーの応答が空です。")
                        val bytes = body.byteStream().use { stream ->
                            val output = java.io.ByteArrayOutputStream()
                            val buffer = ByteArray(8192)
                            while (true) {
                                val count = stream.read(buffer)
                                if (count < 0) break
                                if (output.size() + count > 1_000_000) throw ApiException("INVALID_RESPONSE", "サーバーの応答が大きすぎます。")
                                output.write(buffer, 0, count)
                            }
                            output.toByteArray()
                        }
                        val parsed = runCatching { JSONObject(String(bytes, Charsets.UTF_8)) }.getOrNull()
                        if (!it.isSuccessful) {
                            val code = parsed?.optJSONObject("error")?.optString("code").orEmpty()
                            throw ApiException(code, errorMessage(code, it.code))
                        }
                        parsed ?: throw ApiException("INVALID_RESPONSE", "サーバーの応答を読み取れませんでした。")
                    }
                    if (continuation.isActive) continuation.resume(json)
                } catch (e: Exception) {
                    if (continuation.isActive) continuation.resumeWithException(e)
                }
            }
        })
    }
    companion object {
        fun errorMessage(code: String, status: Int): String = when (code) {
            "NOT_FOOD_IMAGE" -> "料理・食べ物の写真ではないと判定されました。料理がはっきり写るように撮り直してください。"
            "FOOD_NOT_RECOGNIZED" -> "料理の材料を確認できなかったため記録できません。料理全体がはっきり写るように撮り直してください。"
            "MODEL_NOT_READY" -> "解析モデルが準備できていません。サーバーのモデル設定を確認してください。"
            "DATABASE_NOT_READY" -> "食品・料理データが準備できていません。サーバーで更新を確認してください。"
            "INVALID_IMAGE", "UNSUPPORTED_IMAGE_TYPE" -> "写真を読み取れませんでした。撮り直してください。"
            "IMAGE_TOO_LARGE" -> "写真が大きすぎます。撮り直してください。"
            "RECIPE_NOT_FOUND" -> "この料理は現在利用できません。推薦を更新してください。"
            "VALIDATION_ERROR" -> "送信内容がAPI仕様に合いません。設定や入力内容を確認してください。"
            else -> if (status >= 500) "サーバーでエラーが発生しました。時間をおいて再試行してください。"
                else "通信に失敗しました（HTTP $status）。接続先を確認してください。"
        }
    }
}

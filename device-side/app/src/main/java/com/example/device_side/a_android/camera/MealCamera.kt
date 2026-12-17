package com.example.device_side.a_android.camera

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Matrix
import androidx.exifinterface.media.ExifInterface
import java.io.File
import java.util.UUID

/** 所有ディレクトリだけを操作。写真はJPEG/RGBへ正規化し、位置情報などのEXIFは送らない。 */
class MealPhotos(context: Context) {
    private val root = File(context.filesDir, "meal_photos").apply { mkdirs() }
    fun captureFile(): File = File(root, "capture-${UUID.randomUUID()}.jpg")
    fun prepare(source: File): File {
        require(owns(source))
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeFile(source.path, bounds)
        require(bounds.outWidth > 0 && bounds.outHeight > 0)
        val options = BitmapFactory.Options().apply {
            inPreferredConfig = Bitmap.Config.ARGB_8888
            inSampleSize = 1
            while (maxOf(bounds.outWidth, bounds.outHeight) / inSampleSize > 3200) inSampleSize *= 2
        }
        val bitmap = requireNotNull(BitmapFactory.decodeFile(source.path, options))
        val exif = ExifInterface(source)
        val matrix = Matrix().apply {
            if (exif.isFlipped) postScale(-1f, 1f)
            postRotate(exif.rotationDegrees.toFloat())
            val scale = minOf(1f, 1600f / maxOf(bitmap.width, bitmap.height))
            postScale(scale, scale)
        }
        val transformed = Bitmap.createBitmap(bitmap, 0, 0, bitmap.width, bitmap.height, matrix, true)
        val output = File(root, "meal-${UUID.randomUUID()}.jpg")
        try {
            output.outputStream().use { require(transformed.compress(Bitmap.CompressFormat.JPEG, 85, it)) }
            require(output.length() in 1..10_000_000)
            source.delete()
            return output
        } catch (e: Exception) { output.delete(); throw e }
        finally { if (transformed !== bitmap) transformed.recycle(); bitmap.recycle() }
    }
    private fun owns(file: File) = file.canonicalFile.parentFile == root.canonicalFile
    fun delete(path: String?) { path?.let { File(it) }?.takeIf { owns(it) }?.delete() }
    fun cleanup(keep: Set<String>) {
        root.listFiles()?.filter { it.path !in keep && System.currentTimeMillis() - it.lastModified() > 86_400_000 }
            ?.forEach { it.delete() }
    }
}

package com.example.device_side

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.exifinterface.media.ExifInterface
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.device_side.a_android.camera.MealPhotos
import com.example.device_side.a_android.links.RecipeLink
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

@RunWith(AndroidJUnit4::class)
class MealPhotoTest {
    @Test fun jpegIsRotatedResizedAndStrippedOfExif() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val photos = MealPhotos(context)
        val raw = photos.captureFile()
        val bitmap = Bitmap.createBitmap(2000, 1000, Bitmap.Config.ARGB_8888)
        raw.outputStream().use { bitmap.compress(Bitmap.CompressFormat.JPEG, 90, it) }
        bitmap.recycle()
        ExifInterface(raw).apply {
            setAttribute(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_ROTATE_90.toString())
            setAttribute(ExifInterface.TAG_GPS_LATITUDE, "35/1,0/1,0/1")
            saveAttributes()
        }
        val normalized = photos.prepare(raw)
        try {
            assertFalse(raw.exists())
            val result = BitmapFactory.decodeFile(normalized.path)
            assertEquals(800, result.width)
            assertEquals(1600, result.height)
            result.recycle()
            assertTrue(normalized.length() in 1..10_000_000)
            assertNull(ExifInterface(normalized).getAttribute(ExifInterface.TAG_GPS_LATITUDE))
        } finally { photos.delete(normalized.path) }
    }
    @Test fun deletionCannotRemoveFilesOutsideOwnedPhotoDirectory() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val outside = File.createTempFile("keep", ".txt", context.cacheDir)
        try {
            MealPhotos(context).delete(outside.path)
            assertTrue(outside.exists())
        } finally { outside.delete() }
    }
    @Test fun browserAcceptsOnlyHttpLinksWithoutCredentials() {
        assertTrue(RecipeLink.valid("https://example.com/recipe"))
        listOf("file:///etc/passwd", "intent://example", "javascript:alert(1)", "https://user:password@example.com/").forEach {
            assertFalse(RecipeLink.valid(it))
        }
    }
}

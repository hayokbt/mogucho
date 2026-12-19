package com.example.device_side

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.device_side.a_android.data.local.entity.ProfileEntity
import com.example.device_side.a_android.domain.DietaryReference
import com.example.device_side.a_android.network.ApiCodec
import com.example.device_side.a_android.state.LocalUiState
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class DietaryReferenceTest {
    private val reference get() = DietaryReference.load(ApplicationProvider.getApplicationContext<Context>())
    private val woman get() = ProfileEntity(age = 30, sex = "女性", heightCm = 160.0, weightKg = 53.0, activityLevel = 2)
    @Test fun allNineteenReferencesAreLoadedWithCorrectTypesAndUnits() {
        val t = reference.targets(woman)
        assertEquals(19, t.references.size)
        assertEquals(2050.0, t.energy!!, 0.0)
        assertEquals(4.0, t.references.getValue("vitamin_b12_ug").lower!!, 0.0)
        assertEquals("adequate", t.references.getValue("vitamin_b12_ug").kind)
        assertEquals(2050.0 * .2 / 9, t.references.getValue("fat_g").lower!!, .0001)
        assertEquals(6.5, t.references.getValue("salt_equivalent_g").upper!!, 0.0)
        assertNull(t.asMap()["salt_equivalent_g"])
        val request = ApiCodec.recommendationRequest(LocalUiState(reference = reference))
        assertEquals(19, reference.targets(woman).asMap().size)
        assertTrue(request.getJSONObject("target_nutrition").isNull("energy_kcal"))
    }
    @Test fun pregnancyStagesAndBreastfeedingUseOfficialAdditions() {
        val expected = listOf("pregnancy_early" to (50.0 to 0.0), "pregnancy_middle" to (250.0 to 5.0),
            "pregnancy_late" to (450.0 to 25.0), "breastfeeding" to (350.0 to 20.0))
        expected.forEach { (stage, add) ->
            val targets = reference.targets(woman.copy(lifeStage = stage, menstruating = true))
            assertEquals(2050.0 + add.first, targets.energy!!, 0.0)
            assertEquals(50.0 + add.second, targets.protein!!, 0.0)
        }
        assertEquals(6.0 + 8.5, reference.targets(woman.copy(lifeStage = "pregnancy_middle")).references.getValue("iron_mg").lower!!, 0.0)
    }
    @Test fun childrenMenstruationAndUnsupportedChoicesStayDistinct() {
        assertEquals(900.0, reference.targets(woman.copy(age = 1, activityLevel = 1)).energy!!, 0.0)
        assertEquals(55.0, reference.targets(woman.copy(age = 16)).protein!!, 0.0)
        assertEquals(10.5, reference.targets(woman.copy(menstruating = true)).references.getValue("iron_mg").lower!!, 0.0)
        assertNull(reference.targets(woman.copy(age = 75, activityLevel = 3)).energy)
        assertTrue(reference.targets(woman.copy(lifeStage = "unspecified")).references.isEmpty())
    }
    @Test fun optionalWeightEstimateDoesNotApplyToPregnancyOrUnsupportedBmi() {
        val profile = woman.copy(age = 25, sex = "男性", heightCm = 170.0, weightKg = 60.0, useWeightEnergy = true)
        assertEquals(2489.0, reference.targets(profile).energy!!, 0.0)
        assertEquals(2600.0, reference.targets(profile.copy(weightKg = 100.0)).energy!!, 0.0)
        assertEquals(2300.0, reference.targets(woman.copy(lifeStage = "pregnancy_middle", useWeightEnergy = true)).energy!!, 0.0)
    }
    @Test fun legacyConfidenceIsIgnoredAndMissingNameGetsEditableDefault() {
        val value = JSONObject("""{"analysis_id":"legacy","model_version":"test","dish_name":null,"dish_confidence":null,
            "estimated_total_weight_g":150,"unidentified_weight_g":0,"ingredients":[{"ingredient_id":"white_rice","name":"テスト米","estimated_weight_g":150}],"nutrition":{},"nutrition_status":"unavailable","warnings":[]}""")
        assertEquals("食事", ApiCodec.analysis(value).name)
    }
}

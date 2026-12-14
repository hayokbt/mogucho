"""業務ルート公開前から参照できるAPI契約の一覧。"""
from app.schemas.common import Nutrition
from app.schemas.errors import ErrorResponse
from app.schemas.health import HealthResponse
from app.schemas.meals import MealAnalysisResponse
from app.schemas.recipes import RecipeDetailResponse
from app.schemas.recommendations import RecommendationRequest, RecommendationResponse

CONTRACT_MODELS = (
    HealthResponse, MealAnalysisResponse, RecommendationRequest,
    RecommendationResponse, RecipeDetailResponse, ErrorResponse,
)

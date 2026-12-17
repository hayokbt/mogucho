"""栄養の欠損/部分値/上限と、決定的な複数品ランキングを検証する。"""
from copy import deepcopy
import json

from fastapi.testclient import TestClient
import pytest

from app.config import Settings
from app.database.connection import database_connection, transaction
from app.database.initialization import initialize_database
from app.main import create_app
from app.recipes.rebuild import rebuild_recipe_database
from app.schemas.recipes import RecipeDetailResponse
from app.schemas.recommendations import RecommendationRequest
from app.services.recommendation import rank_combinations


def recipe(identifier, **nutrition):
    return RecipeDetailResponse(recipe_id=identifier, name=identifier, serving_weight_g=100.,
                                recipe_url='https://example.test/recipe', nutrition=nutrition)


def ranked(recipes, **kwargs):
    return rank_combinations(recipes, RecommendationRequest(**kwargs)).model_dump()


def ids(result):
    return [tuple(item['recipe_id'] for item in candidate['recipes']) for candidate in result['recommendations']]


def test_combination_search_finds_three_dish_optimum_without_duplicates():
    result = ranked([recipe('c', energy_kcal=40), recipe('a', energy_kcal=30), recipe('b', energy_kcal=30)],
                    current_nutrition={'energy_kcal': 0}, target_nutrition={'energy_kcal': 100})
    assert ids(result) == [('a', 'b', 'c'), ('a', 'c'), ('b', 'c')]
    assert [item['score'] for item in result['recommendations']] == [1., .7, .7]
    assert [item['rank'] for item in result['recommendations']] == [1, 2, 3]


def test_equal_score_prefers_fewer_dishes_then_sorted_ids_independent_of_input_order():
    recipes = [recipe('z', protein_g=10), recipe('b', protein_g=5), recipe('a', protein_g=5)]
    params = dict(current_nutrition={'protein_g': 0}, target_nutrition={'protein_g': 10})
    expected = [('z',), ('a', 'b'), ('a',)]
    assert ids(ranked(recipes, **params)) == expected
    assert ids(ranked(list(reversed(recipes)), **params)) == expected


def test_units_have_equal_weight_and_overshoot_is_penalized():
    result = ranked([recipe('balanced', energy_kcal=500, protein_g=10),
                     recipe('energy_only', energy_kcal=1000, protein_g=0),
                     recipe('overshoot', energy_kcal=2300, protein_g=40)], max_dishes=1,
                    current_nutrition={'energy_kcal': 0, 'protein_g': 0},
                    target_nutrition={'energy_kcal': 1000, 'protein_g': 20})
    assert ids(result) == [('balanced',), ('energy_only',)]
    assert [candidate['score'] for candidate in result['recommendations']] == [.5, .5]


@pytest.mark.parametrize('params', [
    {}, {'current_nutrition': {'energy_kcal': 0}}, {'target_nutrition': {'energy_kcal': 100}},
    {'current_nutrition': {'energy_kcal': 0}, 'target_nutrition': {'energy_kcal': 0}},
    {'current_nutrition': {'energy_kcal': 0}, 'target_nutrition': {'energy_kcal': 100}, 'partial_nutrients': ['energy_kcal']},
    {'current_nutrition': {'energy_kcal': 100}, 'target_nutrition': {'energy_kcal': 100}},
])
def test_no_comparison_or_no_improvement_returns_empty(params):
    assert ids(ranked([recipe('a', energy_kcal=50)], **params)) == []


def test_candidates_missing_any_comparison_field_are_excluded():
    result = ranked([recipe('missing', energy_kcal=100), recipe('known', energy_kcal=50, protein_g=10), recipe('all_unknown')],
                    current_nutrition={'energy_kcal': 0, 'protein_g': 0},
                    target_nutrition={'energy_kcal': 100, 'protein_g': 20})
    assert ids(result) == [('known',)]


def test_partial_current_is_ignored_for_score_but_not_treated_as_zero():
    result = ranked([recipe('a', energy_kcal=50, protein_g=200)], current_nutrition={'energy_kcal': 0, 'protein_g': 5},
                    target_nutrition={'energy_kcal': 100, 'protein_g': 20}, partial_nutrients=['protein_g'])
    assert result['recommendations'][0]['score'] == .5


@pytest.mark.parametrize(('current', 'partial', 'expected'), [(0, [], [('zero',), ('known',)]),
                                                            (None, [], []), (0, ['salt_equivalent_g'], [])])
def test_limits_require_complete_current_and_candidate_values(current, partial, expected):
    result = ranked([recipe('missing', energy_kcal=90), recipe('known', energy_kcal=50, salt_equivalent_g=1),
                     recipe('zero', energy_kcal=60, salt_equivalent_g=0)],
                    current_nutrition={'energy_kcal': 0, 'salt_equivalent_g': current},
                    target_nutrition={'energy_kcal': 100}, nutrition_limits={'salt_equivalent_g': 1},
                    partial_nutrients=partial, max_dishes=1)
    assert ids(result) == expected


def test_limit_includes_current_and_accepts_exact_boundary():
    result = ranked([recipe('a', energy_kcal=40), recipe('b', energy_kcal=60)],
                    current_nutrition={'energy_kcal': 40}, target_nutrition={'energy_kcal': 100},
                    nutrition_limits={'energy_kcal': 100})
    assert ids(result) == [('b',), ('a',)]


def test_zero_limit_and_missing_noncomparison_totals_are_preserved():
    result = ranked([recipe('a', energy_kcal=30, salt_equivalent_g=0, protein_g=5),
                     recipe('b', energy_kcal=30, salt_equivalent_g=0)],
                    current_nutrition={'energy_kcal': 0, 'salt_equivalent_g': 0},
                    target_nutrition={'energy_kcal': 60}, nutrition_limits={'salt_equivalent_g': 0})
    assert ids(result)[0] == ('a', 'b')
    assert result['recommendations'][0]['total_nutrition']['protein_g'] is None
    assert result['recommendations'][0]['total_nutrition']['salt_equivalent_g'] == 0


def test_max_dishes_and_limit_are_respected():
    result = ranked([recipe(str(i), energy_kcal=10) for i in range(5)],
                    current_nutrition={'energy_kcal': 0}, target_nutrition={'energy_kcal': 100}, max_dishes=1, limit=2)
    assert ids(result) == [('0',), ('1',)]


def test_extreme_finite_inputs_do_not_produce_invalid_scores_or_totals():
    result = ranked([recipe('a', energy_kcal=1e308), recipe('b', energy_kcal=1e308)],
                    current_nutrition={'energy_kcal': 0}, target_nutrition={'energy_kcal': 1e308})
    assert ids(result) == [('a',), ('b',)]
    assert ids(ranked([recipe('a', energy_kcal=1e308)], current_nutrition={'energy_kcal': 1e308},
                      target_nutrition={'energy_kcal': 1e-308})) == []


@pytest.fixture
def recommendation_api(recipe_setup):
    database, catalog, data = recipe_setup
    definition = deepcopy(data['recipes'][0])
    data['recipes'] = []
    for ident, weight in [('c', 40), ('a', 30), ('b', 30)]:
        item = deepcopy(definition)
        item.update(recipe_id=ident, serving_weight_g=float(weight),
                    ingredients=[dict(ingredient_id='price:test_a', weight_g=float(weight), weight_basis='prepared')])
        data['recipes'].append(item)
    catalog.write_text(json.dumps(data))
    rebuild_recipe_database(database, catalog_path=catalog)
    with TestClient(create_app(Settings(database_path=database))) as client:
        yield client, database


def test_recommendation_http_uses_master_without_loading_ml_or_writing(recommendation_api):
    client, database = recommendation_api
    before = database.read_bytes()
    response = client.post('/api/v1/recommendations', json={
        'current_nutrition': {'energy_kcal': 0}, 'target_nutrition': {'energy_kcal': 100}})
    assert response.status_code == 200, response.text
    assert ids(response.json()) == [('a', 'b', 'c'), ('a', 'c'), ('b', 'c')]
    assert database.read_bytes() == before
    assert client.get('/api/v1/health').json()['model_loaded'] is False
    assert client.post('/api/v1/recommendations', json={}).json() == {'recommendations': []}


@pytest.mark.parametrize('kind', ['stale', 'missing', 'legacy'])
def test_incomplete_cache_returns_database_not_ready(recommendation_api, kind):
    client, database = recommendation_api
    with database_connection(database, read_only=False) as connection, transaction(connection):
        if kind == 'stale': connection.execute("UPDATE food_nutrition SET energy_kcal=999")
        elif kind == 'missing': connection.execute("DELETE FROM recipe_nutrition WHERE recipe_id='a'")
        else: connection.execute("UPDATE recipe_nutrition SET nutrition_source='{}'")
    response = client.post('/api/v1/recommendations', json={
        'current_nutrition': {'energy_kcal': 0}, 'target_nutrition': {'energy_kcal': 100}})
    assert response.status_code == 503 and response.json()['error']['code'] == 'DATABASE_NOT_READY'


def test_empty_valid_database_returns_no_candidates(tmp_path):
    database = tmp_path / 'empty.db'
    initialize_database(database)
    with TestClient(create_app(Settings(database_path=database))) as client:
        response = client.post('/api/v1/recommendations', json={
            'current_nutrition': {'energy_kcal': 0}, 'target_nutrition': {'energy_kcal': 100}})
        assert response.status_code == 200 and response.json() == {'recommendations': []}


@pytest.mark.parametrize('bad', [{'budget_yen': 1}, {'max_dishes': True}, {'limit': '2'}, {'profile': {}},
                               {'current_nutrition': {'energy_kcal': '10'}}, {'partial_nutrients': ['protein_g', 'protein_g']}])
def test_http_rejects_invalid_and_retired_fields(client, bad):
    response = client.post('/api/v1/recommendations', json=bad)
    assert response.status_code == 422 and response.json()['error']['code'] == 'VALIDATION_ERROR'


@pytest.mark.parametrize('kind', ['inactive', 'unknown'])
def test_http_excludes_inactive_or_wholly_unknown_recipes(recommendation_api, kind):
    client, database = recommendation_api
    with database_connection(database, read_only=False) as connection, transaction(connection):
        if kind == 'inactive':
            connection.execute("UPDATE recipes SET is_active=0 WHERE recipe_id='a'")
        else:
            from app.schemas.common import Nutrition
            fields = ','.join(field + '=NULL' for field in Nutrition.model_fields)
            connection.execute(f"UPDATE recipe_nutrition SET {fields} WHERE recipe_id='a'")
    response = client.post('/api/v1/recommendations', json={
        'current_nutrition': {'energy_kcal': 0}, 'target_nutrition': {'energy_kcal': 100}})
    assert response.status_code == 200
    assert all('a' not in candidate for candidate in ids(response.json()))

"""画像のHTTP境界と推論→栄養の連結。画像・DBへの書込みを行わない。"""
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image
import pytest
from starlette.requests import Request
import anyio

from app.config import MAX_IMAGE_BYTES, Settings
from app.database.connection import database_connection, transaction
from app.database.initialization import initialize_database
from app.main import create_app
from app.materials.catalog import read_catalog
from app.schemas.common import Nutrition
from app.services.images import receive_image
from app.schemas.errors import ApiError
from app.services.food_detection import NOT_FOOD_MESSAGE


def image_bytes(fmt='PNG', mode='RGB'):
    with BytesIO() as buffer, Image.new(mode, (12, 8), 'white') as image:
        image.save(buffer, format=fmt)
        return buffer.getvalue()


@pytest.fixture
def analysis_api(model_bundle, tmp_path):
    directory, _, _, calls, prediction = model_bundle
    database = tmp_path / 'master.db'
    initialize_database(database)
    with database_connection(database, read_only=False) as connection, transaction(connection):
        for item in read_catalog().ingredients:
            connection.execute('INSERT INTO ingredients VALUES(?,?,?,?,?,?,?,?)',
                               (item.ingredient_id, item.name_en, item.name_ja, item.source_dataset,
                                item.source_ingredient_id, 1, 1, item.notes))
        connection.execute("INSERT INTO foods VALUES('00001','01','合成食品','炊飯',0,NULL)")
        fields = ','.join(Nutrition.model_fields)
        connection.execute(f"INSERT INTO food_nutrition(food_code,{fields}) VALUES({','.join('?' for _ in range(20))})",
                           ('00001', *([100.] * 19)))
        connection.execute("INSERT INTO ingredient_food_mappings VALUES('white_rice','00001','direct','試験',0)")
    application = create_app(Settings(database_path=database, model_directory=directory))
    with TestClient(application, raise_server_exceptions=False) as client:
        yield client, database, calls, prediction


@pytest.mark.parametrize(('fmt', 'mime', 'mode'), [('JPEG', 'image/jpeg', 'RGB'), ('PNG', 'image/png', 'RGBA')])
def test_analysis_infers_rgb_calculates_nutrition_and_does_not_save(analysis_api, fmt, mime, mode):
    client, database, calls, _ = analysis_api
    before = database.read_bytes()
    files = set(database.parent.rglob('*'))
    ids = []
    for _ in range(2):
        response = client.post('/api/v1/meals/analyze', files={'image': ('meal', image_bytes(fmt, mode), mime)})
        assert response.status_code == 200, response.text
        result = response.json()
        ids.append(result['analysis_id'])
        assert result['model_version'] == 'test-model'
        assert result['dish_name'] == '食事'
        assert 'dish_confidence' not in result
        assert all('confidence' not in item for item in result['ingredients'])
        assert result['estimated_total_weight_g'] == 150
        assert result['ingredients'][0]['name'] == '白米ごはん'
        assert set(result['nutrition'].values()) == {150.}
        assert result['nutrition_status'] == 'estimated'
    assert ids[0] != ids[1]
    assert sum(call[0] == 'load' for call in calls) == 1
    assert sum(call[0] == 'predict' for call in calls) == 2
    assert database.read_bytes() == before
    assert set(database.parent.rglob('*')) == files


def test_partial_and_unmapped_materials_remain_explicit(analysis_api):
    client, _, _, prediction = analysis_api
    prediction['ingredients'].append(dict(ingredient_id='broccoli', confidence=.8, estimated_weight_g=20.))
    prediction['estimated_total_weight_g'] = 180.
    prediction['unidentified_weight_g'] = 10.
    result = client.post('/api/v1/meals/analyze', files={'image': ('x', image_bytes(), 'image/png')}).json()
    assert result['nutrition_status'] == 'partial'
    assert result['nutrition']['energy_kcal'] == 150.
    assert any('NUTRITION_UNMAPPED:broccoli' in item for item in result['warnings'])
    assert any('UNIDENTIFIED_WEIGHT' in item for item in result['warnings'])


def test_non_food_returns_422_without_analysis_or_database_changes(analysis_api, monkeypatch):
    client, database, calls, _ = analysis_api
    before = database.read_bytes()
    def reject(image):
        raise ApiError("NOT_FOOD_IMAGE", NOT_FOOD_MESSAGE)
    monkeypatch.setattr(client.app.state.inference._food_detector, "require_food", reject)
    response = client.post('/api/v1/meals/analyze', files={'image': ('x', image_bytes(), 'image/png')})
    assert response.status_code == 422
    assert response.json() == {"error": {"code": "NOT_FOOD_IMAGE", "message": NOT_FOOD_MESSAGE}}
    assert 'analysis_id' not in response.json()
    assert not any(call[0] == 'predict' for call in calls)
    assert database.read_bytes() == before


@pytest.mark.parametrize(('payload', 'mime', 'status', 'code'), [
    (b'', 'image/png', 400, 'INVALID_IMAGE'),
    (b'not a picture', 'image/jpeg', 400, 'INVALID_IMAGE'),
    (image_bytes()[:-20], 'image/png', 400, 'INVALID_IMAGE'),
    (image_bytes(), 'image/jpeg', 400, 'INVALID_IMAGE'),
    (image_bytes('GIF'), 'image/png', 415, 'UNSUPPORTED_IMAGE_TYPE'),
    (image_bytes(), 'application/octet-stream', 415, 'UNSUPPORTED_IMAGE_TYPE'),
    (b'x' * (MAX_IMAGE_BYTES + 1), 'image/png', 413, 'IMAGE_TOO_LARGE'),
])
def test_image_validation_precedes_inference(client, payload, mime, status, code):
    response = client.post('/api/v1/meals/analyze', files={'image': ('x', payload, mime)})
    assert response.status_code == status, response.text
    assert response.json()['error']['code'] == code


def test_exact_ten_megabytes_are_accepted_without_using_content_length(client):
    payload = image_bytes()
    payload += b'\0' * (MAX_IMAGE_BYTES - len(payload))
    response = client.post('/api/v1/meals/analyze', files={'image': ('x', payload, 'image/png')})
    assert response.status_code == 503 and response.json()['error']['code'] == 'MODEL_NOT_READY'


@pytest.mark.parametrize('files', [
    {'other': ('x', image_bytes(), 'image/png')},
    [('image', ('x', image_bytes(), 'image/png')), ('image', ('y', image_bytes(), 'image/png'))],
    [('image', ('x', image_bytes(), 'image/png')), ('extra', (None, 'value'))],
])
def test_extra_or_wrong_multipart_fields_are_rejected(client, files):
    response = client.post('/api/v1/meals/analyze', files=files)
    assert response.status_code == 422 and response.json()['error']['code'] == 'VALIDATION_ERROR'


@pytest.mark.parametrize('body', [b'', b'--test\r\n', b'--test\r\nContent-Disposition: form-data; name="image"; filename="x"\r\nContent-Type: image/png\r\n\r\nx'])
def test_incomplete_multipart_is_rejected(client, body):
    response = client.post('/api/v1/meals/analyze', content=body, headers={'content-type': 'multipart/form-data; boundary=test'})
    assert response.status_code == 422 and response.json()['error']['code'] == 'VALIDATION_ERROR'


def test_chunked_stream_without_content_length_is_parsed_incrementally():
    payload = image_bytes()
    body = (b'--test\r\nContent-Disposition: form-data; name="image"; filename="x"\r\n'
            b'Content-Type: image/png\r\n\r\n' + payload + b'\r\n--test--\r\n')

    async def run():
        chunks = iter([body[index:index + 7] for index in range(0, len(body), 7)])
        async def receive():
            chunk = next(chunks, b'')
            return dict(type='http.request', body=chunk, more_body=bool(chunk))
        request = Request(dict(type='http', method='POST', path='/', headers=[
            (b'content-type', b'multipart/form-data; boundary=test')]), receive)
        received, fmt = await receive_image(request)
        assert received == payload and fmt == 'PNG'
    anyio.run(run)


def test_excessive_pixel_count_is_rejected(client, monkeypatch):
    monkeypatch.setattr('app.services.images.MAX_IMAGE_PIXELS', 95)
    response = client.post('/api/v1/meals/analyze', files={'image': ('x', image_bytes(), 'image/png')})
    assert response.status_code == 400 and response.json()['error']['code'] == 'INVALID_IMAGE'


@pytest.mark.parametrize('kind', ['master_mismatch', 'no_db', 'broken_output'])
def test_analysis_dependency_and_internal_failures_use_common_envelope(analysis_api, kind):
    client, database, _, prediction = analysis_api
    if kind == 'master_mismatch':
        with database_connection(database, read_only=False) as connection, transaction(connection):
            connection.execute("UPDATE ingredients SET is_model_supported=0 WHERE ingredient_id='white_rice'")
    elif kind == 'no_db':
        database.unlink()
    else:
        prediction['model_version'] = 'private-model-version'
    response = client.post('/api/v1/meals/analyze', files={'image': ('x', image_bytes(), 'image/png')})
    assert response.status_code == (500 if kind == 'broken_output' else 503)
    assert response.json()['error']['code'] == ('INTERNAL_ERROR' if kind == 'broken_output' else 'DATABASE_NOT_READY')
    assert 'private-model-version' not in response.text


def test_animated_png_is_rejected(client):
    with BytesIO() as buffer, Image.new('RGB', (4, 4), 'white') as first, Image.new('RGB', (4, 4), 'black') as second:
        first.save(buffer, format='PNG', save_all=True, append_images=[second])
        response = client.post('/api/v1/meals/analyze', files={'image': ('x', buffer.getvalue(), 'image/png')})
    assert response.status_code == 400 and response.json()['error']['code'] == 'INVALID_IMAGE'


def test_exif_orientation_is_applied_before_inference(analysis_api):
    client, _, calls, _ = analysis_api
    with BytesIO() as buffer, Image.new('RGB', (12, 8), 'white') as image:
        exif = image.getexif()
        exif[274] = 6
        image.save(buffer, format='JPEG', exif=exif)
        response = client.post('/api/v1/meals/analyze', files={'image': ('x', buffer.getvalue(), 'image/jpeg')})
    assert response.status_code == 200
    assert calls[-1] == ('predict', (8, 12))


def test_stream_limit_does_not_trust_declared_content_length(client):
    response = client.post('/api/v1/meals/analyze', headers={'content-length': '1'},
                           files={'image': ('x', b'x' * (MAX_IMAGE_BYTES + 1), 'image/png')})
    assert response.status_code == 413 and response.json()['error']['code'] == 'IMAGE_TOO_LARGE'

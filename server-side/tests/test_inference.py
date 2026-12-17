"""実重みの代わりにML境界を差し替え、任意ロードと契約検査を検証する。"""
import json
from types import SimpleNamespace
import sys

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.config import Settings
from app.database.initialization import initialize_database
from app.main import create_app
from app.services.inference import InferenceService


def test_startup_loads_once_on_cpu_health_tracks_model_and_database(model_bundle, tmp_path):
    directory, _, _, calls, _ = model_bundle
    database = tmp_path / 'master.db'
    application = create_app(Settings(database_path=database, model_directory=directory))
    with TestClient(application) as client:
        for _ in range(2):
            assert client.get('/api/v1/health').json() == dict(status='degraded', model_loaded=True,
                                                            database_ready=False, model_version='test-model')
        initialize_database(database)
        assert client.get('/api/v1/health').json()['status'] == 'ok'
        assert calls == [('load', directory, 'cpu')]
    assert application.state.inference.model_version is None


@pytest.mark.parametrize('bad', ['missing', 'weights', 'count', 'labels', 'label_version', 'version', 'input', 'scale', 'loader'])
def test_unavailable_or_inconsistent_model_keeps_api_running(model_bundle, tmp_path, monkeypatch, bad):
    directory, config, rows, _, _ = model_bundle
    if bad == 'missing':
        directory = tmp_path / 'absent'
    elif bad == 'weights':
        (directory / 'model_weights.pth').unlink()
    elif bad == 'count':
        config['num_ingredients'] = True
    elif bad == 'labels':
        rows[0]['ingredient_id'] = rows[1]['ingredient_id']
        (directory / 'ingredient_labels.json').write_text(json.dumps(dict(label_version='v1', ingredients=rows)))
    elif bad == 'label_version':
        config['label_version'] = 'v2'
    elif bad == 'version':
        config['model_version'] = ''
    elif bad == 'input':
        config['input']['size_hw'] = [224, 224]
    elif bad == 'scale':
        config['weight_scale_g'] = 1
    elif bad == 'loader':
        def broken(*args, **kwargs):
            raise RuntimeError('private-path-and-model-details')
        monkeypatch.setitem(sys.modules, 'food_ml.inference', SimpleNamespace(IngredientPredictor=broken))
    if directory.exists():
        (directory / 'model_config.json').write_text(json.dumps(config))
    with TestClient(create_app(Settings(database_path=tmp_path / 'none', model_directory=directory))) as client:
        result = client.get('/api/v1/health').json()
        assert result['model_loaded'] is False and result['model_version'] is None
        assert client.get('/docs').status_code == 200


def test_no_configuration_does_not_import_ml(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('ML must not be imported')
    monkeypatch.setattr('app.services.inference.importlib.import_module', forbidden)
    service = InferenceService()
    service.load(None)
    assert service.model_version is None


@pytest.mark.parametrize('bad', ['version', 'id', 'negative', 'duplicate', 'weight', 'nan'])
def test_invalid_ml_output_is_rejected(model_bundle, bad):
    directory, _, _, _, prediction = model_bundle
    service = InferenceService()
    service.load(directory)
    if bad == 'version': prediction['model_version'] = 'other'
    elif bad == 'id': prediction['ingredients'][0]['ingredient_id'] = 'unknown'
    elif bad == 'negative': prediction['ingredients'][0]['estimated_weight_g'] = -1.
    elif bad == 'duplicate': prediction['ingredients'].append(prediction['ingredients'][0].copy())
    elif bad == 'weight': prediction['estimated_total_weight_g'] = 0.
    else: prediction['ingredients'][0]['confidence'] = float('nan')
    with Image.new('RGB', (4, 4)) as image, pytest.raises(ValueError):
        service.predict(image)

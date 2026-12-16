"""独立した旧DDLから移行し、DDL/再計算失敗時の旧DB復元も検証する。"""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

from app.database.connection import APPLICATION_ID, TABLES, database_connection, database_is_ready, validate_database
from app.database.migration import migrate_database
from app.schemas.common import Nutrition
from app.services.recipes import get_recipe_detail

LEGACY_SCHEMA = Path(__file__).with_name('fixtures') / 'schema_v1.sql'


def snapshot(path):
    with sqlite3.connect(path) as connection:
        names = [r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return (connection.execute('PRAGMA user_version').fetchone()[0],
                connection.execute('SELECT type,name,sql FROM sqlite_master ORDER BY name').fetchall(),
                {name: connection.execute(f'SELECT * FROM "{name}" ORDER BY 1').fetchall() for name in names})


@pytest.fixture
def legacy(tmp_path):
    path = tmp_path / 'legacy.db'
    with sqlite3.connect(path) as connection:
        connection.executescript(LEGACY_SCHEMA.read_text())
        connection.execute(f'PRAGMA application_id={APPLICATION_ID}')
        connection.execute('PRAGMA user_version=1')
        connection.execute("INSERT INTO foods VALUES('00123','01','合成食品','ゆで',0,'出典注記')")
        fields = ','.join(Nutrition.model_fields)
        connection.execute(f"INSERT INTO food_nutrition(food_code,{fields}) VALUES({','.join('?' for _ in range(20))})",
                           ('00123', *([100.] * 19)))
        connection.execute("INSERT INTO ingredients VALUES('price:keep','kept','材料','server-pricing','keep',1,0,'元の理由')")
        connection.execute("INSERT INTO ingredient_food_mappings VALUES('price:keep','00123','approximate','近似理由',123)")
        connection.execute("INSERT INTO ingredient_prices VALUES('price:keep',100,'gram',100,NULL,1,1,'旧統計',123,NULL)")
        for ident, active in [('owned',0), ('custom',1), ('disabled',0), ('retired',0)]:
            connection.execute('INSERT INTO recipes VALUES(?,?,?,?,?,?,?,?,?)',
                               (ident,ident,75.,99,'https://example.test/'+ident,123,active,1000,2000))
            connection.execute('INSERT INTO recipe_ingredients VALUES(?,?,?)',(ident,'price:keep',50.))
            source = {'type':'mogucho-recipe-v1','source_note':'原料合算の注記','catalog_version':'v1',
                      'components':[dict(ingredient_id='price:keep',name='材料',weight_g=50.,weight_basis='raw_input')],
                      'warnings':['PRICE_MISSING: old','FOOD_STATE: old'], 'input_signature':'old-price-hash'}
            connection.execute('INSERT INTO recipe_nutrition(recipe_id,energy_kcal,nutrition_source) VALUES(?,?,?)',
                               (ident,999.,json.dumps(source)))
        connection.execute('INSERT INTO dataset_metadata VALUES(?,?,?,?,?,?,?)',
            ('recipe-catalog','標準料理','v1','repository:fixture','fixture',123,json.dumps({
                'owned_recipe_ids':['owned','retired'], 'results':[{'recipe_id':'owned','price_status':'partial','is_active':False}]})))
        connection.execute("INSERT INTO dataset_metadata VALUES('retail-prices','過去の統計','v1','https://example.test/source','旧出典',123,'履歴')")
    return path


def test_migration_preserves_masters_custom_recipes_sources_and_recalculates(legacy):
    assert not database_is_ready(legacy)
    with database_connection(legacy) as connection:
        before = {table:[tuple(r) for r in connection.execute(f'SELECT * FROM {table} ORDER BY 1')]
                  for table in ('foods','food_nutrition','ingredients','ingredient_food_mappings','recipe_ingredients')}
    result = migrate_database(legacy)
    assert result['schema_version'] == 2 and set(result['tables']) == set(TABLES)
    assert database_is_ready(legacy)
    with database_connection(legacy) as connection:
        validate_database(connection)
        for table, rows in before.items():
            assert [tuple(r) for r in connection.execute(f'SELECT * FROM {table} ORDER BY 1')] == rows
        for ident, active in [('owned',1), ('custom',1), ('disabled',0), ('retired',0)]:
            row = dict(connection.execute('SELECT * FROM recipes WHERE recipe_id=?',(ident,)).fetchone())
            assert row['is_active'] == active and row['created_at'] == 1000 and row['updated_at'] == 2000
            assert row['recipe_url'] == 'https://example.test/'+ident and row['serving_weight_g'] == 75.
            assert 'price_yen' not in row and 'price_checked_at' not in row
            nutrition = dict(connection.execute('SELECT * FROM recipe_nutrition WHERE recipe_id=?',(ident,)).fetchone())
            assert nutrition['energy_kcal'] == 50.
            source = json.loads(nutrition['nutrition_source'])
            assert source['type'] == 'mogucho-recipe-v2' and source['input_signature'] != 'old-price-hash'
            assert source['source_note'] == '原料合算の注記' and source['catalog_version'] == 'v1'
            assert source['components'][0]['weight_basis'] == 'raw_input'
            assert any(w.startswith('APPROXIMATE_FOOD:') for w in source['warnings'])
            assert all(not w.startswith('PRICE_') for w in source['warnings'])
        assert tuple(connection.execute("SELECT * FROM dataset_metadata WHERE dataset_id='retail-prices'").fetchone()) == (
            'retail-prices','過去の統計','v1','https://example.test/source','旧出典',123,'履歴')
        archive = json.loads(connection.execute("SELECT remarks FROM dataset_metadata WHERE dataset_id='schema-v1-recipe-sources'").fetchone()[0])
        assert json.loads(archive['nutrition_sources']['custom'])['input_signature'] == 'old-price-hash'
        assert connection.execute('PRAGMA foreign_key_check').fetchone() is None
    assert get_recipe_detail(legacy,'owned').nutrition.energy_kcal == 50.
    before = snapshot(legacy)
    with pytest.raises(ValueError,match='version 1'):
        migrate_database(legacy)
    assert snapshot(legacy) == before


@pytest.mark.parametrize('kind', ['partial','unknown','inactive','missing_values'])
def test_migration_revalidates_inactive_owned_recipes(legacy, kind):
    with sqlite3.connect(legacy) as connection:
        if kind == 'partial': connection.execute('UPDATE food_nutrition SET protein_g=NULL')
        elif kind == 'unknown':
            connection.execute('UPDATE food_nutrition SET '+','.join(f'{field}=NULL' for field in Nutrition.model_fields))
        elif kind == 'inactive': connection.execute('UPDATE ingredients SET is_active=0')
        else: connection.execute('DELETE FROM food_nutrition')
    result = migrate_database(legacy)
    owned = next(r for r in result['results'] if r['recipe_id']=='owned')
    assert owned['is_active'] == (kind == 'partial')
    with database_connection(legacy) as connection:
        assert connection.execute("SELECT protein_g FROM recipe_nutrition WHERE recipe_id='owned'").fetchone()[0] is None


@pytest.mark.parametrize('stage', ['cache','final_validation'])
def test_migration_failure_rolls_back_ddl_rows_indexes_and_version(legacy, monkeypatch, stage):
    from app.database import migration
    before = snapshot(legacy)
    original = migration.write_recipe_nutrition
    def fail_late(repository, ident, *args):
        if ident == 'owned': raise ValueError('再計算中の失敗')
        return original(repository, ident, *args)
    def fail_validation(*args): raise ValueError('最終検証の失敗')
    if stage == 'cache': monkeypatch.setattr(migration,'write_recipe_nutrition',fail_late)
    else: monkeypatch.setattr(migration,'validate_database',fail_validation)
    with pytest.raises(ValueError): migrate_database(legacy)
    assert snapshot(legacy) == before
    with sqlite3.connect(legacy) as connection:
        assert connection.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        assert connection.execute('PRAGMA foreign_key_check').fetchone() is None
        assert connection.execute('SELECT price_yen FROM ingredient_prices').fetchone()[0] == 100


def test_empty_legacy_database_and_missing_file(tmp_path):
    path = tmp_path / 'empty.db'
    with sqlite3.connect(path) as connection:
        connection.executescript(LEGACY_SCHEMA.read_text())
        connection.execute(f'PRAGMA application_id={APPLICATION_ID}')
        connection.execute('PRAGMA user_version=1')
    assert migrate_database(path)['tables'] == dict.fromkeys(TABLES,0)
    missing = tmp_path / 'missing.db'
    with pytest.raises(sqlite3.OperationalError): migrate_database(missing)
    assert not missing.exists()


@pytest.mark.parametrize('kind',['foreign','bad_columns','broken_fk'])
def test_foreign_or_incomplete_legacy_database_is_unchanged(legacy, kind):
    with sqlite3.connect(legacy) as connection:
        if kind == 'foreign': connection.execute('PRAGMA application_id=0')
        elif kind == 'bad_columns': connection.execute('ALTER TABLE foods DROP COLUMN remarks')
        else: connection.execute("UPDATE ingredient_food_mappings SET food_code='99999'")
    before = snapshot(legacy)
    with pytest.raises(ValueError): migrate_database(legacy)
    assert snapshot(legacy) == before


def test_migration_cli_from_another_directory(legacy,tmp_path):
    script = Path(__file__).resolve().parents[1] / 'scripts/migrate_db.py'
    command = [sys.executable,str(script),'--db',str(legacy)]
    result = subprocess.run(command,cwd=tmp_path,capture_output=True,text=True)
    assert result.returncode == 0,result.stderr
    assert json.loads(result.stdout)['schema_version'] == 2
    assert subprocess.run(command,cwd=tmp_path,capture_output=True).returncode == 1

from io import BytesIO

from PIL import Image
import pytest
from sqlalchemy.exc import OperationalError

from app import create_app
from app.models import db, Inspection, InspectionImage
from app.services.images import MAX_IMAGE_BYTES
from conftest import csrf, inspection_data, register


def photo(fmt='PNG', name='점검 사진.png', content_type=None):
    stream = BytesIO()
    Image.new('RGB', (32, 24), '#006c5b').save(stream, format=fmt)
    stream.seek(0)
    return (stream, name, content_type or Image.MIME[fmt])


def test_photos_persist_with_record_and_after_restart(app, client):
    register(client)
    data = inspection_data(client)
    data['images'] = [photo(), photo('JPEG', '타이어.jpg'), photo('WEBP', '단자.webp')]
    response = client.post('/inspections', data=data)
    assert response.status_code == 303
    page = client.get(response.location).text
    assert '첨부 이미지' in page and '점검 사진.png' in page and '단자.webp' in page
    with app.app_context():
        record = Inspection.query.one()
        assert len(record.images) == 3
        uri = app.config['SQLALCHEMY_DATABASE_URI']
    restarted = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': uri})
    restarted_client = restarted.test_client()
    for image_id, mimetype in enumerate(('image/png', 'image/jpeg', 'image/webp'), 1):
        response = restarted_client.get(f'/records/inspection/1/images/{image_id}')
        assert response.status_code == 200 and response.mimetype == mimetype
        assert response.headers['X-Content-Type-Options'] == 'nosniff'
        assert 'no-store' in response.headers['Cache-Control']
        with Image.open(BytesIO(response.data)) as image:
            assert image.size == (32, 24)
    # Photos remain accessible when their device is archived.
    client.post('/scooters/1/archive', data={'csrf_token': csrf(client), 'confirm_archive': 'yes'})
    assert client.get('/records/inspection/1/images/1').status_code == 200
    with restarted.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.mark.parametrize('case', ['text', 'svg', 'gif', 'empty', 'truncated', 'too_large', 'too_many', 'pixels'])
def test_invalid_images_do_not_save_any_record(app, client, case):
    register(client)
    data = inspection_data(client, notes='입력한 메모 유지')
    bad = {
        'text': lambda: (BytesIO(b'not an image'), 'fake.jpg', 'image/jpeg'),
        'svg': lambda: (BytesIO(b'<svg onload="alert(1)"></svg>'), 'fake.svg', 'image/svg+xml'),
        'gif': lambda: photo('GIF', 'photo.gif'),
        'empty': lambda: (BytesIO(b''), 'empty.png', 'image/png'),
        'truncated': lambda: (BytesIO(photo('JPEG')[0].read()[:100]), 'broken.jpg', 'image/jpeg'),
        'too_large': lambda: (BytesIO(b'x' * (MAX_IMAGE_BYTES + 1)), 'big.png', 'image/png'),
        'pixels': lambda: large_photo(),
    }
    data['images'] = [photo() for _ in range(6)] if case == 'too_many' else [photo(), bad[case]()]
    response = client.post('/inspections', data=data)
    assert response.status_code == 422
    assert '입력한 메모 유지' in response.text and '이미지를 다시 선택' in response.text
    with app.app_context():
        assert Inspection.query.count() == InspectionImage.query.count() == 0


def large_photo():
    stream = BytesIO()
    Image.new('1', (5000, 4001)).save(stream, format='PNG')
    stream.seek(0)
    return stream, 'large.png', 'image/png'


def test_actual_image_type_and_safe_filename(app, client):
    register(client)
    data = inspection_data(client)
    data['images'] = photo(name='../<script>alert(1)</script>.png', content_type='text/html')
    assert client.post('/inspections', data=data).status_code == 303
    page = client.get('/records/inspection/1').text
    assert '<script>alert(1)</script>' not in page
    response = client.get('/records/inspection/1/images/1')
    assert response.mimetype == 'image/png'
    with app.app_context():
        assert '/' not in InspectionImage.query.one().filename


def test_five_photos_and_retry_do_not_duplicate(app, client):
    register(client)
    data = inspection_data(client)
    data['images'] = [photo() for _ in range(5)]
    first = client.post('/inspections', data=data)
    assert first.status_code == 303
    data['images'] = photo()
    assert client.post('/inspections', data=data).location == first.location
    with app.app_context():
        assert Inspection.query.count() == 1 and InspectionImage.query.count() == 5
    # A record cannot serve another record's photo.
    client.post('/inspections', data=inspection_data(client))
    assert client.get('/records/inspection/2/images/1').status_code == 404
    assert client.get('/records/inspection/1/images/999').status_code == 404


def test_images_and_record_rollback_together(app, client, monkeypatch):
    register(client)
    data = inspection_data(client)
    def broken():
        db.session.flush()
        raise OperationalError('test', None, Exception('database unavailable'))
    with monkeypatch.context() as patch:
        patch.setattr(db.session, 'commit', broken)
        data['images'] = photo()
        response = client.post('/inspections', data=data)
    assert response.status_code == 503 and '이미지를 다시 선택' in response.text
    with app.app_context():
        assert Inspection.query.count() == InspectionImage.query.count() == 0
    data['images'] = photo()
    assert client.post('/inspections', data=data).status_code == 303


def test_form_error_with_photo_and_optional_empty_upload(app, client):
    register(client)
    data = inspection_data(client, tire='')
    data['images'] = photo()
    response = client.post('/inspections', data=data)
    assert response.status_code == 422 and '이미지를 다시 선택' in response.text
    data.update(tire='ok', images=(BytesIO(b''), ''))
    assert client.post('/inspections', data=data).status_code == 303
    assert '첨부 이미지' not in client.get('/records/inspection/1').text
    with app.app_context():
        assert InspectionImage.query.count() == 0


def test_upload_csrf_and_request_limit(app, client):
    register(client)
    data = inspection_data(client, csrf_token='wrong')
    data['images'] = photo()
    assert client.post('/inspections', data=data).status_code == 400
    app.config['MAX_CONTENT_LENGTH'] = 1024
    data = inspection_data(client)
    data['images'] = (BytesIO(b'x' * 2048), 'big.png')
    response = client.post('/inspections', data=data)
    assert response.status_code == 413 and '첨부 용량이 너무 큽니다' in response.text
    with app.app_context():
        assert Inspection.query.count() == InspectionImage.query.count() == 0


def test_existing_database_gets_image_table_without_losing_records(app, client):
    register(client)
    assert client.post('/inspections', data=inspection_data(client, notes='기존 기록')).status_code == 303
    with app.app_context():
        # Reproduce the pre-feature schema in this isolated test database.
        InspectionImage.__table__.drop(db.engine)
        uri = app.config['SQLALCHEMY_DATABASE_URI']
    upgraded = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': uri})
    upgraded_client = upgraded.test_client()
    assert '기존 기록' in upgraded_client.get('/records/inspection/1').text
    data = inspection_data(upgraded_client)
    data['images'] = photo()
    assert upgraded_client.post('/inspections', data=data).status_code == 303
    with upgraded.app_context():
        assert Inspection.query.count() == 2 and InspectionImage.query.count() == 1
        db.session.remove()
        db.engine.dispose()

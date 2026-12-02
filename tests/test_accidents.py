from html.parser import HTMLParser
from io import BytesIO
from urllib.parse import unquote

from PIL import Image
import pytest
from sqlalchemy.exc import OperationalError

from app import create_app
from app.models import db, AccidentReport, AccidentImage, Inspection
from app.services.images import MAX_IMAGE_BYTES
from conftest import csrf, register


def accident_data(client, **changes):
    class Fields(HTMLParser):
        def __init__(self):
            super().__init__()
            self.values = {}

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == 'input' and attrs.get('name') in ('csrf_token', 'submission_token', 'scooter_id'):
                self.values[attrs['name']] = attrs['value']

    parser = Fields()
    parser.feed(client.get('/accidents').text)
    data = dict(parser.values, occurred_on='2026-11-25', location='OO은행 앞', notes='사고 현장 기록')
    data.update(changes)
    return data


def photo(fmt='PNG', name='사고 사진.png'):
    stream = BytesIO()
    Image.new('RGB', (32, 24), '#006c5b').save(stream, format=fmt)
    stream.seek(0)
    return stream, name


def test_accidents_available_without_device_and_sms(client):
    response = client.get('/accidents')
    assert response.status_code == 200
    assert 'sms:01012345678?body=[킥보드 사고 신고] 현재위치: OO시 OO은행 근처, 구급차 필요합니다.' in unquote(response.text)
    assert '점검 PDF A 보험사로 전송' in response.text
    assert 'A 보험사로 PDF가 전송되었습니다.' in response.text
    assert 'href="/accidents"' in client.get('/').text
    data = accident_data(client, images=photo())
    assert client.post('/accidents', data=data).status_code == 303


def test_accident_photos_persist_and_retry_does_not_duplicate(app, client):
    register(client)
    data = accident_data(client, images=[photo(), photo('JPEG', '현장.jpg'), photo('WEBP', '기기.webp')])
    response = client.post('/accidents', data=data)
    assert response.status_code == 303
    assert '사고 현장 기록' in client.get(response.location).text
    data['images'] = photo()
    assert client.post('/accidents', data=data).location == response.location
    with app.app_context():
        assert AccidentReport.query.count() == 1
        assert AccidentImage.query.count() == 3
        assert Inspection.query.count() == 0
        assert AccidentReport.query.one().scooter_snapshot_json['nickname'] == '나의 출퇴근 킥보드'
        uri = app.config['SQLALCHEMY_DATABASE_URI']
    restarted = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': uri})
    try:
        for image_id, mimetype in enumerate(('image/png', 'image/jpeg', 'image/webp'), 1):
            response = restarted.test_client().get(f'/accidents/1/images/{image_id}')
            assert response.status_code == 200 and response.mimetype == mimetype
            assert response.headers['X-Content-Type-Options'] == 'nosniff'
            assert 'no-store' in response.headers['Cache-Control']
            with Image.open(BytesIO(response.data)) as image:
                assert image.size == (32, 24)
    finally:
        with restarted.app_context():
            db.session.remove()
            db.engine.dispose()
    client.post('/scooters/1/archive', data={'csrf_token': csrf(client), 'confirm_archive': 'yes'})
    assert client.get('/accidents/1').status_code == 200
    assert client.get('/accidents/1/images/1').status_code == 200
    client.post('/accidents', data=accident_data(client))
    assert client.get('/accidents/2/images/1').status_code == 404


@pytest.mark.parametrize('case', ['fake', 'too_many', 'too_large', 'future_date', 'location_length'])
def test_invalid_accident_does_not_save(app, client, case):
    data = accident_data(client, images=photo())
    if case == 'fake':
        data['images'] = (BytesIO(b'<svg onload="alert(1)"/>'), 'fake.png')
    elif case == 'too_many':
        data['images'] = [photo() for _ in range(6)]
    elif case == 'too_large':
        data['images'] = (BytesIO(b'x' * (MAX_IMAGE_BYTES + 1)), 'big.png')
    elif case == 'future_date':
        data['occurred_on'] = '2026-11-26'
    elif case == 'location_length':
        data['location'] = '가' * 201
    response = client.post('/accidents', data=data)
    assert response.status_code == 422
    assert '사고 현장 기록' in response.text and '이미지를 다시 선택' in response.text
    with app.app_context():
        assert AccidentReport.query.count() == AccidentImage.query.count() == 0


def test_accident_csrf_session_and_request_limit(app, client):
    data = accident_data(client, csrf_token='invalid')
    assert client.post('/accidents', data=data).status_code == 400
    data = accident_data(client)
    other_client = app.test_client()
    data['csrf_token'] = csrf(other_client)
    assert other_client.post('/accidents', data=data).status_code == 400
    data = accident_data(client, submission_token='invalid')
    assert client.post('/accidents', data=data).status_code == 400
    app.config['MAX_CONTENT_LENGTH'] = 2048
    data = accident_data(client, images=(BytesIO(b'x' * 3000), 'big.jpg'))
    assert client.post('/accidents', data=data).status_code == 413
    with app.app_context():
        assert AccidentReport.query.count() == 0


def test_accident_database_failure_preserves_form_and_rolls_back(app, client, monkeypatch):
    data = accident_data(client, images=photo())

    def broken():
        db.session.flush()
        raise OperationalError('test', None, Exception('database unavailable'))

    with monkeypatch.context() as patch:
        patch.setattr(db.session, 'commit', broken)
        response = client.post('/accidents', data=data)
    assert response.status_code == 503
    assert '사고 현장 기록' in response.text and '이미지를 다시 선택' in response.text
    with app.app_context():
        assert AccidentReport.query.count() == AccidentImage.query.count() == 0
    data['images'] = photo()
    assert client.post('/accidents', data=data).status_code == 303


def test_accident_device_switch_and_escaped_text(client):
    register(client)
    register(client, nickname='두 번째 기기')
    response = client.get('/select-scooter?scooter_id=1&destination=accidents')
    assert response.location.endswith('/accidents?scooter_id=1')
    data = accident_data(client, notes='<script>alert(1)</script>', images=photo(name='../현장.png'))
    assert data['scooter_id'] == '1'
    response = client.post('/accidents', data=data)
    detail = client.get(response.location).text
    assert '&lt;script&gt;' in detail and '<script>alert(1)</script>' not in detail
    assert '나의 출퇴근 킥보드' in detail
    assert '../현장.png' not in detail

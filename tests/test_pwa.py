from io import BytesIO
from PIL import Image


def test_manifest_icons_and_install_metadata(client):
    response = client.get('/manifest.webmanifest')
    assert response.status_code == 200
    assert response.mimetype == 'application/manifest+json'
    assert 'no-store' in response.headers['Cache-Control']
    assert 'Set-Cookie' not in response.headers
    manifest = response.json
    assert manifest['name'].startswith('킥로그')
    assert manifest['start_url'] == manifest['scope'] == manifest['id'] == '/'
    assert manifest['display'] == 'standalone'
    assert manifest['lang'] == 'ko'
    assert {icon['sizes'] for icon in manifest['icons']} == {'192x192', '512x512'}
    assert any(icon['purpose'] == 'maskable' for icon in manifest['icons'])
    for icon in manifest['icons']:
        response = client.get(icon['src'])
        assert response.mimetype == icon['type']
        with Image.open(BytesIO(response.data)) as image:
            assert f'{image.width}x{image.height}' == icon['sizes']
            assert image.mode == 'RGB'
    with Image.open(BytesIO(client.get('/static/icons/apple-touch-icon.png').data)) as image:
        assert image.size == (180, 180)
    html = client.get('/').text
    assert 'rel="manifest" href="/manifest.webmanifest"' in html
    assert 'rel="apple-touch-icon"' in html
    assert 'data-service-worker="/sw.js"' in html
    assert 'viewport-fit=cover' in html


def test_worker_precache_and_offline_page_are_session_independent(app, client, monkeypatch):
    # PWA resources must remain available even when DB-backed page context fails.
    def fail():
        raise AssertionError('PWA infrastructure must not query application context')
    monkeypatch.setitem(app.template_context_processors, None, [fail])
    response = client.get('/sw.js')
    assert response.status_code == 200
    assert response.mimetype == 'application/javascript'
    assert response.headers['Service-Worker-Allowed'] == '/'
    assert response.headers['Cache-Control'] == 'no-store'
    assert 'Set-Cookie' not in response.headers
    version = app.config['PWA_VERSION']
    assert f'/offline?v={version}' in response.text
    from app.pwa import ASSETS
    for name in ASSETS:
        assert f'/static/{name}?v={version}' in response.text
        assert client.get(f'/static/{name}?v={version}').status_code == 200
    offline = client.get('/offline')
    assert offline.status_code == 200
    assert '인터넷 연결을 확인해주세요' in offline.text
    assert 'csrf_token' not in offline.text
    assert 'Set-Cookie' not in offline.headers


def test_pwa_urls_follow_application_mount(client):
    environment = {'SCRIPT_NAME': '/kicklog'}
    manifest = client.get('/manifest.webmanifest', environ_overrides=environment).json
    assert manifest['scope'] == manifest['start_url'] == manifest['id'] == '/kicklog/'
    assert all(icon['src'].startswith('/kicklog/static/') for icon in manifest['icons'])
    response = client.get('/sw.js', environ_overrides=environment)
    assert response.headers['Service-Worker-Allowed'] == '/kicklog/'
    assert '/kicklog/offline?v=' in response.text
    offline = client.get('/offline', environ_overrides=environment).text
    assert 'href="/kicklog/"' in offline
    assert 'href="/kicklog/static/app.css?v=' in offline

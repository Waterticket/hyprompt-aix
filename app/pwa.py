"""Install metadata and a versioned, static-only offline cache."""
import hashlib
from pathlib import Path

from flask import Blueprint, Response, current_app, jsonify, url_for

bp = Blueprint('pwa', __name__)
ASSETS = ('app.css', 'app.js', 'pwa.js', 'icons/icon-192.png',
          'icons/icon-512.png', 'icons/icon-maskable-512.png',
          'icons/apple-touch-icon.png', 'icons/icon.svg')


def init_pwa(app):
    root = Path(app.root_path)
    digest = hashlib.sha256()
    for path in [*(root / 'static' / name for name in ASSETS),
                 root / 'templates/pwa/offline.html', root / 'templates/pwa/sw.js']:
        digest.update(path.read_bytes())
    app.config['PWA_VERSION'] = digest.hexdigest()[:16]
    app.register_blueprint(bp)

    @app.context_processor
    def pwa_context():
        return {'pwa_version': app.config['PWA_VERSION']}


@bp.get('/manifest.webmanifest')
def manifest():
    root = url_for('web.dashboard')
    response = jsonify(
        id=root, name='킥로그 · 나의 킥보드 관리', short_name='킥로그',
        description='나의 전동킥보드 정보와 점검·배터리 교체 이력을 관리합니다.',
        lang='ko', start_url=root, scope=root, display='standalone',
        background_color='#f4f6f3', theme_color='#006c5b',
        icons=[
            {'src': url_for('static', filename=f'icons/{name}'),
             'sizes': size, 'type': 'image/png', 'purpose': purpose}
            for name, size, purpose in (
                ('icon-192.png', '192x192', 'any'),
                ('icon-512.png', '512x512', 'any'),
                ('icon-maskable-512.png', '512x512', 'maskable'),
            )
        ],
    )
    response.mimetype = 'application/manifest+json'
    return response


@bp.get('/offline')
def offline():
    # This page has no session, CSRF tokens or database-backed context.
    html = current_app.jinja_env.get_template('pwa/offline.html').render(
        pwa_version=current_app.config['PWA_VERSION'])
    return Response(html, mimetype='text/html')


@bp.get('/sw.js')
def service_worker():
    version = current_app.config['PWA_VERSION']
    source = current_app.jinja_env.get_template('pwa/sw.js').render(
        version=version, scope=url_for('web.dashboard'),
        offline_url=url_for('pwa.offline', v=version),
        assets=[url_for('static', filename=name, v=version) for name in ASSETS],
    )
    return Response(source, mimetype='application/javascript', headers={
        'Service-Worker-Allowed': url_for('web.dashboard'),
        'Cache-Control': 'no-store',
    })

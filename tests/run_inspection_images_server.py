"""Dedicated file-backed QA database for concurrent image requests."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import create_app

db_path = Path('tmp/inspection-images-qa.db').resolve()
db_path.parent.mkdir(parents=True, exist_ok=True)
db_path.unlink(missing_ok=True)  # Only the dedicated image browser-test database.
app = create_app({'SQLALCHEMY_DATABASE_URI': 'sqlite:///' + str(db_path),
                  'KAKAO_MAP_JAVASCRIPT_KEY': ''})
app.run(host='127.0.0.1', port=5093)

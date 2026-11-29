"""Load settings from synthetic .env files without Django setup or a database."""
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'produtividade/settings.py'


class SettingsEnvironmentTests(unittest.TestCase):
    def load(self, content='', environment=None):
        with tempfile.TemporaryDirectory(prefix='myprod-settings-test-') as directory:
            root = Path(directory)
            package = root / 'produtividade'
            package.mkdir()
            source = package / 'settings.py'
            source.write_text(SOURCE.read_text())
            if content:
                (root / '.env').write_text(content)
            with patch.dict(os.environ, environment or {}, clear=True):
                return runpy.run_path(str(source))

    def test_loads_repository_env_and_parses_booleans_and_lists(self):
        config = self.load('SECRET_KEY=synthetic-file-key\nDEBUG=false\n'
                           'ALLOWED_HOSTS=localhost, 127.0.0.1,,\n'
                           'CORS_ALLOWED_ORIGINS=http://localhost:8001\n'
                           'CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8001\n'
                           'MYSQL_DATABASE=synthetic_db\nMYSQL_PASSWORD=synthetic_password\n')
        self.assertEqual(config['SECRET_KEY'], 'synthetic-file-key')
        self.assertIs(config['DEBUG'], False)
        self.assertEqual(config['ALLOWED_HOSTS'], ['localhost', '127.0.0.1'])
        self.assertEqual(config['CORS_ALLOWED_ORIGINS'], ['http://localhost:8001'])
        self.assertEqual(config['CSRF_TRUSTED_ORIGINS'], ['http://127.0.0.1:8001'])
        self.assertEqual(config['DATABASES']['default']['NAME'], 'synthetic_db')
        self.assertEqual(config['DATABASES']['default']['PASSWORD'], 'synthetic_password')

    def test_process_environment_overrides_file_values(self):
        config = self.load('SECRET_KEY=file-key\nMYSQL_PASSWORD=file-password\nDEBUG=false\n',
                           {'SECRET_KEY': 'process-key', 'MYSQL_PASSWORD': 'process-password', 'DEBUG': 'true'})
        self.assertEqual(config['SECRET_KEY'], 'process-key')
        self.assertEqual(config['DATABASES']['default']['PASSWORD'], 'process-password')
        self.assertIs(config['DEBUG'], True)

    def test_file_is_optional_when_process_supplies_configuration(self):
        config = self.load(environment={'SECRET_KEY': 'synthetic-runtime-key'})
        self.assertEqual(config['SECRET_KEY'], 'synthetic-runtime-key')
        self.assertIs(config['DEBUG'], False)
        for key in ('ALLOWED_HOSTS', 'CORS_ALLOWED_ORIGINS', 'CSRF_TRUSTED_ORIGINS'):
            self.assertEqual(config[key], [])


if __name__ == '__main__':
    unittest.main()

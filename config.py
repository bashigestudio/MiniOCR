import json
from pathlib import Path

CONFIG_DIR = Path.home() / '.miniocr'
CONFIG_FILE = CONFIG_DIR / 'config.json'

DEFAULT_LANGUAGE = 'ch'
DEFAULT_USE_GPU = False
DEFAULT_WINDOW_GEOMETRY = '960x720'
DEFAULT_DPI = 300


class Config:
    def __init__(self):
        self.language = DEFAULT_LANGUAGE
        self.use_gpu = DEFAULT_USE_GPU
        self.window_geometry = DEFAULT_WINDOW_GEOMETRY
        self.last_dir = ''
        self.dpi = DEFAULT_DPI
        self.load()

    def load(self):
        try:
            if CONFIG_FILE.exists():
                data = json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
                for key in ('language', 'use_gpu', 'window_geometry', 'last_dir', 'dpi'):
                    if key in data:
                        setattr(self, key, data[key])
        except Exception:
            pass

    def save(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        data = {
            'language': self.language,
            'use_gpu': self.use_gpu,
            'window_geometry': self.window_geometry,
            'last_dir': self.last_dir,
            'dpi': self.dpi,
        }
        CONFIG_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


SUPPORTED_LANGUAGES = {
    'ch': '中文',
    'en': 'English',
    'fr': 'Français',
    'de': 'Deutsch',
    'es': 'Español',
    'pt': 'Português',
    'it': 'Italiano',
    'ru': 'Русский',
    'ja': '日本語',
    'ko': '한국어',
    'ar': 'العربية',
    'tr': 'Türkçe',
    'vi': 'Tiếng Việt',
    'th': 'ไทย',
}

IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif', '.webp'}
PDF_EXTENSION = '.pdf'

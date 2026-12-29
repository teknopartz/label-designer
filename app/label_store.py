import json
import os
import re
import unicodedata

STORE_DIR = os.path.join(os.path.dirname(__file__), 'data', 'templates')


# The name is also the file's name, so what matters is that it can't point
# anywhere else: no slashes, no leading dot, nothing invisible. Apostrophes,
# ampersands, accents and emoji are all fine.
def _safe_filename(name):
    name = unicodedata.normalize('NFC', name or '').strip()
    if not name:
        raise ValueError('The template needs a name')
    if len(name) > 60:
        raise ValueError('That name is too long (60 characters at most)')
    if name.startswith('.') or re.search(r'[/\\\x00-\x1f\x7f]', name):
        raise ValueError("Template names can't use / or \\, or start with a dot")
    return name + '.json'


def list_templates():
    if not os.path.isdir(STORE_DIR):
        return []
    names = [f[:-5] for f in os.listdir(STORE_DIR) if f.endswith('.json')]
    return sorted(names, key=str.lower)


def load_template(name):
    path = os.path.join(STORE_DIR, _safe_filename(name))
    if not os.path.exists(path):
        raise FileNotFoundError(name)
    with open(path) as f:
        return json.load(f)


def save_template(name, data):
    os.makedirs(STORE_DIR, exist_ok=True)
    path = os.path.join(STORE_DIR, _safe_filename(name))
    with open(path, 'w') as f:
        json.dump(data, f)


def delete_template(name):
    path = os.path.join(STORE_DIR, _safe_filename(name))
    if os.path.exists(path):
        os.remove(path)

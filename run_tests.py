import os
import sys
import ctypes

OSGEO_PATH = r'C:\Users\USER\AppData\Local\Programs\OSGeo4W'
if hasattr(os, 'add_dll_directory'):
    try:
        os.add_dll_directory(os.path.join(OSGEO_PATH, 'bin'))
    except Exception:
        pass
os.environ['PATH'] = os.environ.get('PATH', '') + ';' + os.path.join(OSGEO_PATH, 'bin')

try:
    ctypes.CDLL(os.path.join(OSGEO_PATH, 'bin', 'sqlite3.dll'))
    ctypes.CDLL(os.path.join(OSGEO_PATH, 'bin', 'gdal312.dll'))
except Exception:
    pass

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.development')

import django
django.setup()

import pytest
if __name__ == '__main__':
    sys.exit(pytest.main(["-v", "--tb=short"]))

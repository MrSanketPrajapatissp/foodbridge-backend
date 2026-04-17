# Local settings for GDAL configuration
import os

# Exact OSGeo4W installation path
OSGEO_PATH = r'C:\Users\USER\AppData\Local\Programs\OSGeo4W'

# Exact DLL paths we found
GDAL_LIBRARY_PATH = os.path.join(OSGEO_PATH, 'bin', 'gdal312.dll')  # This is the exact version you have
GEOS_LIBRARY_PATH = os.path.join(OSGEO_PATH, 'bin', 'geos_c.dll')

# Set data directory for GDAL
os.environ['GDAL_DATA'] = os.path.join(OSGEO_PATH, 'share', 'gdal')
os.environ['PROJ_LIB'] = os.path.join(OSGEO_PATH, 'share', 'proj')

# Add OSGeo4W bin directory to PATH
os.environ['PATH'] = os.environ['PATH'] + ';' + os.path.join(OSGEO_PATH, 'bin')

if hasattr(os, 'add_dll_directory'):
    try:
        os.add_dll_directory(os.path.join(OSGEO_PATH, 'bin'))
    except Exception:
        pass

print("GDAL configuration loaded from local_settings.py")
from django.contrib.gis.geos import Point

def create_point(longitude, latitude):
    """Create a PostGIS Point from coordinates."""
    if longitude is not None and latitude is not None:
        return Point(float(longitude), float(latitude), srid=4326)
    return None

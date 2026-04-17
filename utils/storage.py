import hashlib

def calculate_file_hash(file_obj):
    """Calculates SHA256 hash of a file object."""
    sha256_hash = hashlib.sha256()
    for chunk in file_obj.chunks():
        sha256_hash.update(chunk)
    file_obj.seek(0)
    return sha256_hash.hexdigest()

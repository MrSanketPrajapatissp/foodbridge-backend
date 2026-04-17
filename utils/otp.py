import secrets
import bcrypt

def generate_secure_otp():
    """Generates a secure 6-digit OTP."""
    otp = str(secrets.randbelow(1000000)).zfill(6)
    salt = bcrypt.gensalt()
    otp_hash = bcrypt.hashpw(otp.encode('utf-8'), salt).decode('utf-8')
    return otp, otp_hash

def verify_secure_otp(otp, otp_hash):
    """Verifies a plain-text OTP against its bcrypt hash."""
    return bcrypt.checkpw(otp.encode('utf-8'), otp_hash.encode('utf-8'))

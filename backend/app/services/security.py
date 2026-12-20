import hashlib, hmac, secrets, time
from ..database import DB_DIR

def secret_key():
    path=DB_DIR/".auth_secret"
    if not path.exists(): path.write_text(secrets.token_hex(32),encoding="utf-8")
    return path.read_text(encoding="utf-8").strip().encode()

def password_hash(password:str,salt:str|None=None):
    salt=salt or secrets.token_hex(16)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),600_000).hex()
    return salt,digest

def issue_token():
    expiry=int(time.time())+60*60*12; nonce=secrets.token_hex(12); body=f"1.{expiry}.{nonce}"
    signature=hmac.new(secret_key(),body.encode(),hashlib.sha256).hexdigest()
    return f"{body}.{signature}",expiry

def valid_token(token:str):
    try:
        version,expiry,nonce,signature=token.split("."); body=f"{version}.{expiry}.{nonce}"
        expected=hmac.new(secret_key(),body.encode(),hashlib.sha256).hexdigest()
        return version=="1" and int(expiry)>int(time.time()) and hmac.compare_digest(signature,expected)
    except Exception: return False

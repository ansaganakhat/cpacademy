"""Generate a high-entropy coach login code and SQL locally. Never commit the code."""
import secrets, hashlib
code = secrets.token_hex(32)
digest = hashlib.sha256(code.encode()).hexdigest()
print('KEEP PRIVATE — coach login code:', code)
print("Run the following SQL in CP Academy D1 console (not the login code):")
print("INSERT INTO accounts(id,name,role,key_hash) VALUES('coach','Жаттықтырушы','coach','" + digest + "');")

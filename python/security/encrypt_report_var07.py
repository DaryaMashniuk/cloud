"""Конвертное шифрование отчёта Варианта 7 (GOLF) и разбор структуры конверта."""
import base64
import json
import os
import boto3
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

endpoint = os.getenv("AWS_ENDPOINT_URL", "http://localhost:5001")
kms = boto3.client("kms", endpoint_url=endpoint)
s3 = boto3.client("s3", endpoint_url=endpoint)

BUCKET = "cloud-lab-var07"
OBJECT_KEY = "reports/golf_var_report.json.enc"

report = {
    "symbol": "GOLF",
    "variant": 7,
    "seed": 1259,
    "horizon": 12,
    "sigma": 0.012,
    "status": "verified",
}
plaintext = json.dumps(report, ensure_ascii=False).encode("utf-8")

# 1. Главный ключ в KMS (хранилище ключей)
key_id = kms.create_key(Description="quantflow-var07-reports-master")["KeyMetadata"]["KeyId"]

# 2. Генерация ключа данных (открытого — для шифрования, зашифрованного — в конверт)
dk = kms.generate_data_key(KeyId=key_id, KeySpec="AES_256")
nonce = os.urandom(12)
aad = b"GOLF"
ciphertext = AESGCM(dk["Plaintext"]).encrypt(nonce, plaintext, aad)
del dk["Plaintext"]  # открытый ключ данных удаляется из памяти

# 3. Сохранение конверта в объектное хранилище S3
try:
    s3.create_bucket(Bucket=BUCKET)
except Exception:
    pass

envelope = {
    "key_id": key_id,
    "aad": aad.decode(),
    "nonce": base64.b64encode(nonce).decode(),
    "encrypted_key": base64.b64encode(dk["CiphertextBlob"]).decode(),
    "ciphertext": base64.b64encode(ciphertext).decode(),
}
s3.put_object(Bucket=BUCKET, Key=OBJECT_KEY, Body=json.dumps(envelope, indent=2).encode("utf-8"))

# 4. Чтение и разбор конверта из хранилища
stored_env = json.loads(s3.get_object(Bucket=BUCKET, Key=OBJECT_KEY)["Body"].read())
print("=== РАЗБОР КОНВЕРТА ИЗ ХРАНИЛИЩА ===")
print(f"Бакет / объект     : {BUCKET}/{OBJECT_KEY}")
print(f"Главный ключ KMS   : {stored_env['key_id']}")
print(f"AAD (контекст)     : {stored_env['aad']}")
print(f"Nonce (12 байт)    : {stored_env['nonce']}")
print(f"Зашифр. ключ данных: {stored_env['encrypted_key'][:48]}... (длина {len(base64.b64decode(stored_env['encrypted_key']))} байт)")
print(f"Шифртекст + тег    : {stored_env['ciphertext'][:48]}... (длина {len(base64.b64decode(stored_env['ciphertext']))} байт; открытый текст {len(plaintext)} байт)")

# 5. Расшифрование ключа данных через KMS и проверка отчёта
data_key = kms.decrypt(CiphertextBlob=base64.b64decode(stored_env["encrypted_key"]))["Plaintext"]
decrypted = AESGCM(data_key).decrypt(
    base64.b64decode(stored_env["nonce"]),
    base64.b64decode(stored_env["ciphertext"]),
    stored_env["aad"].encode(),
)
print("Расшифрованный отчёт:", decrypted.decode("utf-8"))

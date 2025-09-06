# db/minio_config.py
from minio import Minio
import os
from dotenv import load_dotenv

load_dotenv()

endpoint   = os.getenv("MINIO_ENDPOINT")
access_key = os.getenv("MINIO_ACCESS_KEY")
secret_key = os.getenv("MINIO_SECRET_KEY")
bucket_name = os.getenv("MINIO_BUCKET", "osint-media")

if not endpoint or not access_key or not secret_key:
    raise ValueError("❌ Missing MinIO env vars")

minio_client = Minio(
    endpoint,
    access_key=access_key,
    secret_key=secret_key,
    secure=False,
)

# Ensure bucket exists
if not minio_client.bucket_exists(bucket_name):
    minio_client.make_bucket(bucket_name)

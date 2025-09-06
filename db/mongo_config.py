# db/mongo_config.py
import pymongo
import gridfs
import os
from dotenv import load_dotenv
from pymongo.errors import OperationFailure

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise ValueError("❌ MONGO_URI not found in .env")

DB_NAME = os.getenv("MONGO_DB", "osint_db")

client = pymongo.MongoClient(MONGO_URI)
db = client[DB_NAME]

# Telegram
messages_collection = db["messages"]

# Twitter
tweets_collection = db["tweets"]

# GridFS shared
fs = gridfs.GridFS(db)

# Helpful indexes (idempotent)
try:
    messages_collection.create_index(
        [("chat_id", 1), ("message_id", 1)], unique=True, name="uniq_telegram_message"
    )
    tweets_collection.create_index(
        [("tweet_id", 1)], unique=True, name="uniq_tweet_id"
    )
    tweets_collection.create_index([("username", 1), ("created_at", -1)], name="by_user_time")
except OperationFailure:
    pass

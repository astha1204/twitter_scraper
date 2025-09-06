import os
import io
import requests
from dotenv import load_dotenv
import tweepy
from db.mongo_config import tweets_collection, fs
from db.minio_config import minio_client, bucket_name

# --- Load env ---
load_dotenv()
bearer_token = os.getenv("TWITTER_BEARER_TOKEN")

if not bearer_token:
    raise ValueError("❌ Missing TWITTER_BEARER_TOKEN in .env")

client = tweepy.Client(bearer_token=bearer_token)

# Choose users from env or fallback
users = os.getenv("TWITTER_USERS", "narendramodi").split(",")

# Track last seen tweet per user (dedup)
last_seen = {}


def fetch_and_store():
    """Fetch latest tweets for configured users and store them in MongoDB + MinIO."""

    for username in users:
        username = username.strip()
        print(f"📌 Fetching tweets for @{username}...")

        try:
            # get user id
            user_data = client.get_user(username=username)
            if not user_data or not user_data.data:
                print(f"⚠️ Could not find user {username}")
                continue

            user_id = user_data.data.id
            since_id = last_seen.get(username)

            # fetch tweets
            tweets = client.get_users_tweets(
                id=user_id,
                since_id=since_id,
                max_results=10,  # between 5–100
                tweet_fields=["id", "text", "created_at"],
                expansions=["attachments.media_keys"],
                media_fields=["url", "type"]
            )

            if not tweets.data:
                print("✅ No new tweets.")
                continue

            # update last seen
            last_seen[username] = tweets.data[0].id

            # safe media map
            includes = tweets.includes or {}
            media_map = {m["media_key"]: m for m in includes.get("media", [])}

            # process tweets
            for tweet in tweets.data:
                doc = {
                    "tweet_id": str(tweet.id),
                    "text": tweet.text,
                    "date": str(tweet.created_at),
                    "user_id": user_id,
                    "username": username,
                }

                # --- Handle media safely ---
                if tweet.attachments and "media_keys" in tweet.attachments:
                    doc["media_ids"] = []
                    for key in tweet.attachments["media_keys"]:
                        media = media_map.get(key)
                        if media and "url" in media:
                            try:
                                resp = requests.get(media["url"], stream=True)
                                resp.raise_for_status()
                                buffer = io.BytesIO(resp.content)

                                # 1) Save to MongoDB GridFS
                                file_id = fs.put(
                                    buffer,
                                    filename=f"{tweet.id}",
                                    content_type="image/jpeg"
                                )
                                doc["media_ids"].append(str(file_id))

                                # 2) Save to MinIO
                                buffer.seek(0)
                                minio_client.put_object(
                                    bucket_name,
                                    f"{tweet.id}.jpg",
                                    buffer,
                                    length=len(buffer.getvalue()),
                                    content_type="image/jpeg",
                                )

                                doc["minio_object"] = f"{tweet.id}.jpg"

                            except Exception as e:
                                print(f"❌ Error downloading media: {e}")

                # --- Save tweet metadata ---
                tweets_collection.insert_one(doc)
                print(f"✅ Saved tweet {tweet.id} from @{username}")

        except tweepy.TooManyRequests:
            print("⚠️ Rate limit hit. Skipping this user for now...")
            continue
        except Exception as e:
            print(f"❌ Error fetching tweets for @{username}: {e}")
 
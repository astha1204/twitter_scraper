# import os
# import io
# import time
# import schedule
# import requests
# from dotenv import load_dotenv
# import tweepy
# from db.mongo_config import tweets_collection, fs
# from db.minio_config import minio_client, bucket_name

# # --- Load env ---
# load_dotenv()
# bearer_token = os.getenv("TWITTER_BEARER_TOKEN")

# if not bearer_token:
#     raise ValueError("❌ Missing TWITTER_BEARER_TOKEN in .env")

# client = tweepy.Client(bearer_token=bearer_token)

# # Track last seen tweet for deduplication
# last_seen = {}

# # Choose one user (to reduce rate limit errors)
# users = ["narendramodi"]


# def fetch_and_store():
#     """Fetch latest tweets for users and save them."""
#     for username in users:
#         print(f"📌 Fetching tweets for @{username}...")

#         try:
#             user_data = client.get_user(username=username)
#             if not user_data or not user_data.data:
#                 print(f"⚠️ Could not find user {username}")
#                 continue

#             user_id = user_data.data.id
#             since_id = last_seen.get(username)

#             tweets = client.get_users_tweets(
#                 id=user_id,
#                 since_id=since_id,
#                 max_results=10,  # valid range: 5–100
#                 tweet_fields=["id", "text", "created_at"],
#                 expansions=["attachments.media_keys"],
#                 media_fields=["url", "type"]
#             )

#             if not tweets.data:
#                 print("✅ No new tweets.")
#                 continue

#             # update last_seen with newest tweet
#             last_seen[username] = tweets.data[0].id

#             # safe includes/media
#             includes = tweets.includes if tweets.includes else {}
#             media_map = {m["media_key"]: m for m in includes.get("media", [])}

#             # process each tweet
#             for tweet in tweets.data:
#                 doc = {
#                     "tweet_id": int(tweet.id),
#                     "text": tweet.text,
#                     "date": str(tweet.created_at),
#                     "user_id": user_id,
#                     "username": username,
#                 }

#                 # --- Handle media ---
#                 if hasattr(tweet, "attachments") and "media_keys" in tweet.attachments:
#                     doc["media_ids"] = []
#                     for key in tweet.attachments["media_keys"]:
#                         media = media_map.get(key)
#                         if media and "url" in media:
#                             try:
#                                 resp = requests.get(media["url"], stream=True)
#                                 resp.raise_for_status()
#                                 buffer = io.BytesIO(resp.content)

#                                 # Save to GridFS
#                                 file_id = fs.put(
#                                     buffer,
#                                     filename=f"{tweet.id}",
#                                     content_type="image/jpeg"
#                                 )
#                                 doc["media_ids"].append(str(file_id))

#                                 # Save to MinIO
#                                 buffer.seek(0)
#                                 minio_client.put_object(
#                                     bucket_name,
#                                     f"{tweet.id}.jpg",
#                                     buffer,
#                                     length=len(buffer.getvalue()),
#                                     content_type="image/jpeg",
#                                 )

#                                 doc["minio_object"] = f"{tweet.id}.jpg"

#                             except Exception as e:
#                                 print(f"❌ Error downloading media: {e}")

#                 # --- Save tweet metadata ---
#                 tweets_collection.insert_one(doc)
#                 print(f"✅ Saved tweet {tweet.id} from @{username}")

#         except tweepy.TooManyRequests:
#             print("⚠️ Rate limit hit. Skipping this user for now...")
#             continue
#         except Exception as e:
#             print(f"❌ Error fetching tweets: {e}")


# def job():
#     fetch_and_store()


# if __name__ == "__main__":
#     # run once immediately
#     job()

#     # then every 60 mins
#     schedule.every(60).minutes.do(job)
#     print("📌 Twitter scheduler started... Fetching every 60 mins.")

#     while True:
#         schedule.run_pending()
#         time.sleep(1)

from twitter_fetcher import fetch_and_store

if __name__ == "__main__":
    print("📌 Running one-time Twitter fetch...")
    fetch_and_store()
    print("✅ Done.")
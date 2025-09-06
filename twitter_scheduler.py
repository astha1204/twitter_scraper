# import schedule
# import time
# from twitter_fetcher import fetch_and_store

# def job():
#     """Run the Twitter fetch task"""
#     print("📌 Running Twitter fetch job...")
#     fetch_and_store()

# # Run once at startup
# job()

# # Schedule every 60 minutes
# schedule.every(60).minutes.do(job)

# print("📌 Twitter Scheduler started... Fetching every 60 mins.")

# # Keep running forever
# while True:
#     schedule.run_pending()
#     time.sleep(1)

import schedule
import time
from twitter_fetcher import fetch_and_store

def job():
    print("📌 Running Twitter fetch job...")
    fetch_and_store()

if __name__ == "__main__":
    # Run once immediately
    job()

    # Schedule every 60 minutes
    schedule.every(60).minutes.do(job)
    print("📌 Twitter Scheduler started... Fetching every 60 mins.")

    # Keep running forever
    while True:
        schedule.run_pending()
        time.sleep(1)

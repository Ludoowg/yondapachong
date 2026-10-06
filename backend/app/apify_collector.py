import json
import os
from dotenv import load_dotenv
from apify_client import ApifyClient

load_dotenv()

# Initialize the ApifyClient with your API token
#client = ApifyClient("apify_api_1WSgp6agTlEyBsMJRVRPATbDXhWOv53SbXz9")
client = ApifyClient(os.environ["APIFY_API_TOKEN"])

# Prepare the Actor input
run_input = {
    "startUrls": [
        {"url": "https://www.reddit.com/r/SaaS/"},
        {"url": "https://www.reddit.com/r/startups/"},
        {"url": "https://www.reddit.com/r/Entrepreneur/"},
        {"url": "https://www.reddit.com/r/smallbusiness/"}
    ],

    "skipComments": False,

    "maxPostCount": 30,
    "maxComments": 10,

    "maxItems": 300,

    "proxy": {
        "useApifyProxy": True,
        "apifyProxyGroups": ["RESIDENTIAL"]
    }
}

# Run the Actor and wait for it to finish
run = client.actor("oAuCIx3ItNrs2okjQ").call(run_input=run_input)

# Fetch and print Actor results from the run's dataset (if there are any)
items = []

for item in client.dataset(run.default_dataset_id).iterate_items():
    items.append(item)

with open("reddit_data.json", "w", encoding="utf-8") as file:
    json.dump(
        items,
        file,
        ensure_ascii=False,
        indent=2
    )

print(f"{len(items)} items saved in reddit_data.json")


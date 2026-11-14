import os
from apify_client import ApifyClient

from ...observability import langfuse

from langfuse import observe

@observe(
    name="collect-reddit-data",
    as_type="tool",
    capture_input=False,
    capture_output=False,
)
def apify_collector(urls: list[str]):

    langfuse.update_current_span(
        input={"url_count": len(urls)},
        metadata={"actor_id": "oAuCIx3ItNrs2okjQ"},
    )

    client = ApifyClient(os.environ["APIFY_API_TOKEN"])


    # Prepare the Actor input
    run_input = {

        "sessionToken": os.environ["REDDIT_SESSION_TOKEN"],
        
        "startUrls": [
            {"url": url}
            for url in urls
        ],


        "skipComments": False,

        "maxPostCount": 3,
        "maxComments": 1,

        "maxItems": 30,

        "proxy": {
            "useApifyProxy": True,
            "apifyProxyGroups": ["RESIDENTIAL"]
        }
    }

    # Run the Actor and wait for it to finish
    run = client.actor("oAuCIx3ItNrs2okjQ").call(run_input=run_input)

    if run is None:
        raise RuntimeError("Apify actor run did not return a result")

    # Fetch Actor results for immediate ingestion by the search workflow.
    items = []

    for item in client.dataset(run.default_dataset_id).iterate_items():
        items.append(item)

    langfuse.update_current_span(
        output={"item_count": len(items)},
    )

    return items


from pydantic import BaseModel
from urllib.parse import urlparse

from ...observability import langfuse

from agents import Agent, Runner, WebSearchTool

def valid_reddit_url(url: str) -> bool:
    parsed = urlparse(url)

    if parsed.scheme != "https":
        return False

    if parsed.netloc not in {"reddit.com", "www.reddit.com"}:
        return False

    if "/search/" not in parsed.path:
        return False

    if "/comments/" in parsed.path:
        return False

    return True

class OutputResponse(BaseModel):
        urls: list[str]


def reddit_url_generator(search: str) -> OutputResponse:

    valid_urls = []

    if not search.strip():
        raise ValueError("Search query cannot be empty")
    
    agent = Agent(
        name="Reddit URL finder assistant",
        model="gpt-6-astra",
        instructions="""
            You are a Reddit research assistant.

            Your task is to find relevant Reddit search URLs on the web
            that can be used to retrieve useful discussions about
            the user's question.

            Rules:
            - use the web_search tool
            - Return Reddit URLs only.
            - Prefer relevant subreddits such as r/SaaS,
            r/startups, r/Entrepreneur, etc. when appropriate.
            - Find search URLs, not URLs to specific Reddit posts.
            - Do not invent post IDs.
            - Return several complementary searches when useful.
        """,
        tools= [ WebSearchTool() ],
        output_type=OutputResponse
    )

    try:
        result = Runner.run_sync(agent, search)

    except Exception as error:
        raise RuntimeError(
            f"Agent execution failed: {error}"
        ) from error


    if result.final_output is None:
        raise RuntimeError(
            "The LLM did not return valid Reddit URLs"
        )

    candidate_urls = result.final_output.urls

    with langfuse.start_as_current_observation(
        as_type="guardrail",
        name="validate-reddit-urls",
        input={"candidate_count": len(candidate_urls)},
    ) as validation:
        for url in candidate_urls:
            if valid_reddit_url(url):
                valid_urls.append(url)

        valid_candidate_count = len(valid_urls)
        unique_valid_urls = list(dict.fromkeys(valid_urls))
        valid_urls = unique_valid_urls[:7]

        validation.update(
            output={
                "returned_count": len(valid_urls),
                "invalid_count": len(candidate_urls) - valid_candidate_count,
                "duplicate_count": valid_candidate_count - len(unique_valid_urls),
                "truncated_count": max(len(unique_valid_urls) - len(valid_urls), 0),
            }
        )

    if not valid_urls:
        raise RuntimeError("The agent did not return any valid Reddit search URL")

    return OutputResponse(urls=valid_urls)





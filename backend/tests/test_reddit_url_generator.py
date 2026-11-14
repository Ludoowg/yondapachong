import pytest

from app.services.reddit.reddit_url_generator import reddit_url_generator

pytestmark = pytest.mark.integration

def test_reddit_url_generator():
    response = reddit_url_generator("Can I become rich in doing software engineer?").urls
    print(response)
    assert len(response) > 0
    for url in response:
        assert isinstance(url, str)
        assert url.startswith("https://www.reddit.com/")

def test_reddit_url_generator_no_query():
    with pytest.raises(ValueError):
        reddit_url_generator("")
    with pytest.raises(ValueError):
        reddit_url_generator("      ")
    


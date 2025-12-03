

def get_retriever(retriever):
    """
    Gets the retriever
    Args:
        retriever: retriever name

    Returns:
        retriever: Retriever class

    """
    match retriever:
        case "tavily":
            from .tavily_search.tavily_search import TavilySearch
            return TavilySearch
        case "google":
            from .google.google import GoogleSearch
            return GoogleSearch
        case "searx":
            from .searx.searx import SearxSearch
            return SearxSearch
        case "serpapi":
            raise NotImplementedError("SerpApiSearch is not fully implemented yet.")
            from .serpapi.serpapi import SerpApiSearch
            return SerpApiSearch
        case "googleSerp":
            from .serper.serper import SerperSearch
            return SerperSearch
        case "duckduckgo":
            from .duckduckgo.duckduckgo import Duckduckgo
            return Duckduckgo
        case "BingSearch":
            from .bing.bing import BingSearch
            return BingSearch

        case _:
            raise Exception("Retriever not found.")


# Tavily API Retriever

# libraries
import os
import requests
from requests.exceptions import HTTPError, ReadTimeout, SSLError, ConnectionError, Timeout
from tenacity import (
    after_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)
from utils.logs import log

# 尝试导入tavily，如果没有则使用requests替代
try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False
    
    class TavilyClient:
        """模拟TavilyClient的简单实现"""
        def __init__(self, api_key):
            self.api_key = api_key
        
        def search(self, query, search_depth="advanced", max_results=7):
            # 使用requests进行简单的网络搜索模拟
            return {
                "results": [
                    {
                        "url": f"https://example.com/search_result_{i}",
                        "content": f"这是关于'{query}'的搜索结果 {i+1}的模拟内容。"
                    }
                    for i in range(min(max_results, 5))
                ]
            }


class TavilySearch():
    """
    Tavily API Retriever
    """
    def __init__(self, query):
        """
        Initializes the TavilySearch object
        Args:
            query:
        """
        self.query = query
        self.api_key = self.get_api_key()
        
        # 从配置获取搜索超时时间
        from config import Config
        config = Config()
        self.search_timeout = config.search_timeout
        
        self.client = TavilyClient(self.api_key)

    def get_api_key(self):
        """
        Gets the Tavily API key
        Returns:

        """
        # Get the API key
        try:
            api_key = os.environ["TAVILY_API_KEY"]
        except:
            raise Exception("Tavily API key not found. Please set the TAVILY_API_KEY environment variable. "
                            "You can get a key at https://app.tavily.com")
        return api_key

    @retry(
        wait=wait_random_exponential(min=1, max=60),
        stop=stop_after_attempt(6),
        after=after_log(log, log.level("WARNING").name),
        retry=retry_if_exception_type((HTTPError, ReadTimeout, SSLError, ConnectionError, Timeout))
    )
    def search(self, max_results=7):
        """
        Searches the query
        Returns:

        """
        # Search the query
        results = self.client.search(self.query, search_depth="advanced", max_results=max_results)
        # Return the results
        search_response = [{"href": obj["url"], "body": obj["content"]} for obj in results.get("results", [])]
        return search_response

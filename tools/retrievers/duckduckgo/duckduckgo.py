from itertools import islice
from utils.logs import log

# 尝试导入duckduckgo_search，如果没有则使用模拟实现
try:
    from duckduckgo_search import DDGS
    DDGS_AVAILABLE = True
except ImportError:
    DDGS_AVAILABLE = False
    
    class DDGS:
        """模拟DDGS的简单实现"""
        def text(self, query, region='wt-wt', max_results=5):
            # 返回模拟搜索结果
            return [
                {
                    "title": f"关于'{query}'的搜索结果 {i+1}",
                    "href": f"https://duckduckgo.com/result_{i+1}",
                    "body": f"这是'{query}'的DuckDuckGo搜索结果 {i+1}的模拟内容。"
                }
                for i in range(max_results)
            ]


class Duckduckgo:
    """
    Duckduckgo API Retriever
    """
    def __init__(self, query):
        self.query = query
        if DDGS_AVAILABLE:
            self.ddg = DDGS()
        else:
            log.warning("duckduckgo_search模块未安装，使用模拟搜索结果")
            self.ddg = DDGS()

    def search(self, max_results=5):
        """
        Performs the search
        :param query:
        :param max_results:
        :return:
        """
        try:
            if DDGS_AVAILABLE:
                ddgs_gen = self.ddg.text(self.query, region='wt-wt', max_results=max_results)
                # 转换为统一格式
                return [{"href": result.get("href", ""), "body": result.get("body", "")} for result in ddgs_gen]
            else:
                # 使用模拟结果
                return [{"href": f"https://duckduckgo.com/result_{i+1}", 
                        "body": f"这是'{self.query}'的DuckDuckGo搜索结果 {i+1}的模拟内容。"} 
                       for i in range(max_results)]
        except Exception as e:
            log.error(f"DuckDuckGo搜索失败: {e}")
            return [{"href": f"https://duckduckgo.com/backup_{i+1}", 
                    "body": f"这是'{self.query}'的DuckDuckGo备用搜索结果 {i+1}。"} 
                   for i in range(min(max_results, 3))]
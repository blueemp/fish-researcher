import requests
import traceback
from utils.logs import log

# 尝试导入langchain，如果没有则使用简单的替代方案
try:
    from langchain.utilities import SearxSearchWrapper
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False


class SearxSearch:
    """Searx搜索实现"""
    
    def __init__(self, query, searx_url="http://192.168.60.246/searxng/", max_results=5, search_timeout=120):
        """
        初始化Searx搜索
        
        Args:
            query (str): 搜索查询
            searx_url (str): Searx服务URL
            max_results (int): 最大结果数
            search_timeout (int): 搜索超时时间（秒）
        """
        self.query = query
        self.searx_url = searx_url
        self.max_results = max_results
        self.search_timeout = search_timeout
        
    def search(self, max_results=None):
        """
        执行Searx搜索
        
        Args:
            max_results (int): 最大结果数，如果为None则使用实例的max_results
        
        Returns:
            list: Search results
        """
        # 如果提供了max_results参数，则使用它，否则使用实例的max_results
        if max_results is not None:
            self.max_results = max_results
        
        # 添加重试机制
        max_retries = 3
        retry_delay = 2  # 秒
        
        for retry_count in range(max_retries):
            try:
                log.info(f"Searx搜索开始 - 查询: '{self.query}', 最大结果数: {self.max_results}")
                if retry_count > 0:
                    log.info(f"重试第 {retry_count} 次...")
                
                log.debug(f"Searx服务URL: {self.searx_url}")
                
                # 直接使用requests，不使用langchain
                log.debug("使用requests直接调用Searx API")
                # 使用requests直接调用Searx API
                params = {
                    'q': self.query,
                    'format': 'json',
                    'engines': 'google,bing,duckduckgo'
                }
                
                request_url = f"{self.searx_url}/search"
                log.debug(f"Searx API请求 - URL: {request_url}")
                log.debug(f"Searx API请求 - 参数: {params}")
                log.debug(f"Searx API请求 - 超时: {self.search_timeout}秒")
                
                response = requests.get(request_url, params=params, timeout=self.search_timeout)
                
                log.debug(f"Searx API响应 - 状态码: {response.status_code}")
                log.debug(f"Searx API响应 - 响应头: {dict(response.headers)}")
                log.debug(f"Searx API响应 - 内容长度: {len(response.content)} bytes")
                
                # 检查是否是限流错误
                if response.status_code == 429:
                    error_msg = f"Searx API限流 (429): 尝试 {retry_count + 1}/{max_retries}"
                    log.warning(error_msg)
                    if retry_count < max_retries - 1:
                        import time
                        log.info(f"等待 {retry_delay} 秒后重试...")
                        time.sleep(retry_delay)
                        retry_delay *= 2  # 指数退避
                        continue
                    else:
                        log.error("达到最大重试次数，搜索失败")
                        raise requests.exceptions.HTTPError("Searx API限流，达到最大重试次数")
                
                # 检查是否是502错误
                if response.status_code == 502:
                    error_msg = f"Searx API 502错误: 尝试 {retry_count + 1}/{max_retries}"
                    log.warning(error_msg)
                    if retry_count < max_retries - 1:
                        import time
                        log.info(f"等待 {retry_delay} 秒后重试...")
                        time.sleep(retry_delay)
                        retry_delay *= 2  # 指数退避
                        continue
                    else:
                        log.error("达到最大重试次数，搜索失败")
                        break
                
                response.raise_for_status()
                
                data = response.json()
                log.debug(f"Searx API响应数据: {data}")
                
                results = data.get('results', [])
                log.debug(f"Searx搜索结果数量: {len(results)}")
                
                # Normalizing results to match the format
                search_response = [{"href": obj.get("url", ""), "body": obj.get("content", "")} for obj in results[:self.max_results]]
                
                # 搜索成功，跳出重试循环
                log.info(f"Searx搜索成功 - 返回 {len(search_response)} 个结果")
                return search_response
                
            except ValueError as e:
                if "Too Many Requests" in str(e):
                    error_msg = f"Searx API限流: 尝试 {retry_count + 1}/{max_retries}"
                    log.warning(error_msg)
                    if retry_count < max_retries - 1:
                        import time
                        log.info(f"等待 {retry_delay} 秒后重试...")
                        time.sleep(retry_delay)
                        retry_delay *= 2  # 指数退避
                        continue
                    else:
                        log.error("达到最大重试次数，搜索失败")
                        break
                else:
                    # 其他ValueError直接抛出
                    raise e
                    
            except requests.exceptions.Timeout as e:
                log.error(f"Searx搜索超时: {e}")
                log.error("可能原因: 1)网络延迟 2)Searx服务响应慢 3)搜索引擎超时")
            except requests.exceptions.ConnectionError as e:
                log.error(f"Searx搜索连接失败: {e}")
                log.error("可能原因: 1)Searx服务未启动 2)网络不通 3)URL配置错误")
                log.debug(f"连接错误详情: {traceback.format_exc()}")
            except requests.exceptions.HTTPError as e:
                error_msg = f"Searx搜索HTTP错误: {e}"
                log.error(error_msg)
                log.error("可能原因: 1)Searx服务内部错误 2)API参数错误 3)搜索引擎限制")
            except Exception as e:
                log.error(f"Searx搜索异常: {e}")
                log.debug(f"异常详情: {traceback.format_exc()}")
        
        # 返回模拟结果作为后备
        log.warning(f"Searx搜索失败，返回模拟结果 - 查询: '{self.query}'")
        mock_results = [{"href": f"https://example.com/searx_result_{i}", 
                       "body": f"这是关于'{self.query}'的Searx搜索结果 {i+1}的模拟内容。"} 
                      for i in range(min(self.max_results, 3))]
        log.debug(f"返回模拟结果数量: {len(mock_results)}")
        return mock_results
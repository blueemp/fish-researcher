from typing import List

from .retriever import SearchAPIRetriever
from utils.logs import log
from .faiss_storage import FaissStorage

# 尝试导入langchain，如果没有则使用简单的替代方案
try:
    from langchain.retrievers import ContextualCompressionRetriever
    from langchain.retrievers.document_compressors import DocumentCompressorPipeline, EmbeddingsFilter
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain.embeddings import OpenAIEmbeddings
    from langchain.schema import Document
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

# 确保基本类可用
if 'Document' not in globals():
    class Document:
        def __init__(self, page_content, metadata=None):
            self.page_content = page_content
            self.metadata = metadata or {}

if 'OpenAIEmbeddings' not in globals():
    class OpenAIEmbeddings:
        def __init__(self, **kwargs):
            pass
        
        def embed_documents(self, texts):
            # 简单的模拟嵌入
            return [[hash(text) % 1000] * 384 for text in texts]
        
        def embed_query(self, text):
            return [hash(text) % 1000] * 384

if 'RecursiveCharacterTextSplitter' not in globals():
    class RecursiveCharacterTextSplitter:
        def __init__(self, chunk_size=1000, chunk_overlap=100):
            self.chunk_size = chunk_size
            self.chunk_overlap = chunk_overlap
        
        def split_text(self, text):
            # 简单的文本分割
            chunks = []
            for i in range(0, len(text), self.chunk_size - self.chunk_overlap):
                chunks.append(text[i:i + self.chunk_size])
            return chunks

if 'EmbeddingsFilter' not in globals():
    class EmbeddingsFilter:
        def __init__(self, embeddings, similarity_threshold=0.78):
            self.embeddings = embeddings
            self.similarity_threshold = similarity_threshold
        
        def compress_documents(self, docs, query):
            # 简单的过滤，返回所有文档
            return docs

if 'DocumentCompressorPipeline' not in globals():
    class DocumentCompressorPipeline:
        def __init__(self, transformers):
            self.transformers = transformers
        
        def compress_documents(self, docs, query):
            # 简单的压缩，返回所有文档
            return docs

if 'ContextualCompressionRetriever' not in globals():
    class ContextualCompressionRetriever:
        def __init__(self, base_compressor, base_retriever):
            self.base_compressor = base_compressor
            self.base_retriever = base_retriever
        
        def get_relevant_documents(self, query):
            docs = self.base_retriever.get_relevant_documents(query)
            return self.base_compressor.compress_documents(docs, query)

class SimpleEmbeddings:
    """简化的embeddings实现，用于fallback"""
    def __init__(self):
        pass
    
    def embed_documents(self, texts):
        # 简单的模拟嵌入，基于文本hash
        return [[hash(text) % 1000] * 384 for text in texts]
    
    def embed_query(self, text):
        return [hash(text) % 1000] * 384
    
    def __call__(self, text):
        """实现__call__方法以兼容langchain接口"""
        if isinstance(text, list):
            return self.embed_documents(text)
        else:
            return self.embed_query(text)


# DNS缓存，避免重复解析
_DNS_CACHE = {}

# 标记是否在连接检查模式，避免缓存污染
_CONNECTION_CHECK_MODE = False

class Memory:
    def __init__(self, cfg, task_id):
        """
        self.documents = []  # scraper page content list: [{"url": "url1", "raw_content": "content1"}, {"url": "url2", "raw_content": "content2"}]
        self.context = {}  # scraper page content dict: {"url1": "content1", "url2": "content2"}
        self.messages = [] # OpenAI chat messages, not used currently, for future
        """
        self.task_id = task_id
        self.cfg = cfg
        
        # 根据配置创建合适的embeddings
        self.embeddings = self._create_embeddings()
        
        self.documents = []
        self.context = {}
        self.messages = []
        
        # 只有在embeddings可用时才创建FaissStorage
        if self.embeddings is not None:
            self.faiss_storage = FaissStorage(task_id, self.embeddings)
        else:
            self.faiss_storage = None
            
        self.top_k = cfg.max_search_results_per_query

    def _create_embeddings(self):
        """根据LLM提供商创建合适的embeddings"""
        log.info(f"开始创建Embeddings - LLM提供商: {self.cfg.llm_provider}")
        
        # 尝试创建embeddings，如果失败则回退到简化版本
        return self._try_create_embeddings()
    
    def _try_create_embeddings(self):
        """尝试创建embeddings，包含多重错误处理"""
        import traceback
        from urllib.parse import urlparse
        
        # 对于ollama，直接使用简化版embeddings，避免IPv6解析问题
        if self.cfg.llm_provider == "ollama":
            log.warning("Ollama提供商使用简化版Embeddings，避免IPv6解析问题")
            return SimpleEmbeddings()
        
        try:
            if self.cfg.llm_provider == "openai":
                return self._create_openai_embeddings("openai")
            elif self.cfg.llm_provider == "mock":
                return self._create_openai_embeddings("mock")
            else:
                # 默认使用OpenAI配置
                return self._create_openai_embeddings("default")
                
        except Exception as e:
            return self._handle_embeddings_error(e)
    
    def _create_openai_embeddings(self, provider_type):
        """创建OpenAI兼容的embeddings"""
        log.debug(f"{provider_type.title()} Embeddings配置:")
        
        if provider_type == "openai":
            api_key = self.cfg.openai_api_key
            base_url = self.cfg.openai_base_url
            model = getattr(self.cfg, 'openai_embedding_model', 'text-embedding-ada-002')
        else:  # ollama, mock, default
            api_key = self.cfg.ollama_api_key
            base_url = self.cfg.ollama_base_url
            model = getattr(self.cfg, 'ollama_embedding_model', 'nomic-embed-text:v1.5')
        
        log.debug(f"  API Key: {api_key[:10] if api_key else 'None'}...")
        log.debug(f"  Base URL: {base_url}")
        log.debug(f"  Model: {model}")
        
        # 预先验证和清理URL
        cleaned_url = self._validate_and_clean_url(base_url, provider_type)
        if not cleaned_url:
            raise ValueError(f"URL验证失败: {base_url}")
        
        # 尝试多种方法创建embeddings
        urls_to_try = [cleaned_url]
        
        # 对于本地服务，优先尝试IPv4地址
        if provider_type in ["ollama", "mock"]:
            ipv4_url = self._force_ipv4_url(cleaned_url)
            if ipv4_url and ipv4_url != cleaned_url:
                log.info(f"添加IPv4 URL到尝试列表: {ipv4_url}")
                urls_to_try.insert(0, ipv4_url)  # IPv4优先
        
        # 尝试每个URL
        for i, try_url in enumerate(urls_to_try):
            try:
                log.debug(f"尝试创建Embeddings (URL {i+1}/{len(urls_to_try)}): {try_url}")
                log.debug(f"URL详情 - Scheme: {try_url.split('://')[0] if '://' in try_url else 'None'}")
                log.debug(f"URL详情 - Netloc: {try_url.split('://')[1].split('/')[0] if '://' in try_url else 'None'}")
                
                embeddings = OpenAIEmbeddings(
                    openai_api_key=api_key,
                    openai_api_base=try_url,
                    model=model
                )
                
                log.info(f"Embeddings创建成功 (URL {i+1}): {try_url}")
                return embeddings
                
            except Exception as embed_error:
                log.warning(f"URL {i+1} 创建失败: {embed_error}")
                
                # 如果是最后一个URL也失败了，抛出异常
                if i == len(urls_to_try) - 1:
                    log.error("所有URL尝试均失败")
                    raise embed_error
                
                # 检查是否是IPv6相关错误
                if "Invalid port" in str(embed_error) or "IPv6" in str(embed_error):
                    log.warning("检测到IPv6相关问题，尝试下一个URL")
                    continue
                else:
                    # 非IPv6错误，直接抛出
                    raise embed_error
        
        # 理论上不会到达这里
        raise RuntimeError("Embeddings创建失败：所有尝试均失败")
    
    def _validate_and_clean_url(self, url, provider_type):
        """验证和清理URL"""
        from urllib.parse import urlparse
        
        try:
            parsed = urlparse(url)
            log.debug(f"URL解析结果:")
            log.debug(f"  Scheme: {parsed.scheme}")
            log.debug(f"  Netloc: {parsed.netloc}")
            log.debug(f"  Hostname: {parsed.hostname}")
            log.debug(f"  Port: {parsed.port}")
            
            if not parsed.hostname:
                log.error(f"{provider_type.title()} Base URL格式错误: 无法解析主机名 - {url}")
                return None
            
            # 检查URL是否包含必要的路径
            if provider_type in ["ollama", "mock"] and not parsed.path.endswith('/v1'):
                # 确保Ollama URL包含/v1路径
                if parsed.path == '' or parsed.path == '/':
                    cleaned_url = url.rstrip('/') + '/v1'
                    log.info(f"为{provider_type}添加/v1路径: {cleaned_url}")
                    return cleaned_url
            
            return url
            
        except Exception as url_error:
            log.error(f"{provider_type.title()} Base URL解析失败: {url_error}")
            log.error(f"原始URL: {url}")
            return None
    
    def _force_ipv4_url(self, url):
        """尝试强制使用IPv4地址，增强IPv6过滤，使用DNS缓存"""
        import socket
        from urllib.parse import urlparse
        
        try:
            parsed = urlparse(url)
            hostname = parsed.hostname
            
            if not hostname:
                return None
            
            # 检查是否是纯IPv4地址格式，如果是则直接返回
            if self._is_valid_ipv4(hostname):
                log.debug(f"主机名已经是有效的IPv4地址: {hostname}")
                return url
            
            # 如果在连接检查模式，跳过DNS缓存以避免污染
            if not _CONNECTION_CHECK_MODE:
                # 检查DNS缓存
                cache_key = f"{hostname}:{parsed.port or 80}"
                if cache_key in _DNS_CACHE:
                    cached_ipv4 = _DNS_CACHE[cache_key]
                    if cached_ipv4:
                        new_netloc = f"{cached_ipv4}:{parsed.port or 80}"
                        new_url = url.replace(parsed.netloc, new_netloc)
                        log.debug(f"使用缓存的IPv4地址: {hostname} -> {cached_ipv4}")
                        return new_url
            
            log.debug(f"开始IPv4地址解析: {hostname}")
            
            # 方法1：直接获取IPv4地址
            try:
                addr_info = socket.getaddrinfo(hostname, parsed.port or 80, socket.AF_INET, socket.SOCK_STREAM)
                if addr_info:
                    ipv4_address = addr_info[0][4][0]
                    if self._is_valid_ipv4(ipv4_address):
                        new_netloc = f"{ipv4_address}:{parsed.port or 80}"
                        new_url = url.replace(parsed.netloc, new_netloc)
                        
                        # 缓存结果（仅在非连接检查模式下）
                        if not _CONNECTION_CHECK_MODE:
                            _DNS_CACHE[cache_key] = ipv4_address
                        
                        log.info(f"IPv4地址解析成功: {hostname} -> {ipv4_address}")
                        return new_url
                    else:
                        log.warning(f"解析的地址不是有效IPv4: {ipv4_address}")
            except Exception as e:
                log.debug(f"方法1失败: {e}")
            
            # 方法2：获取所有地址并过滤IPv4
            try:
                all_addr_info = socket.getaddrinfo(hostname, parsed.port or 80)
                ipv4_addresses = []
                
                for addr in all_addr_info:
                    family, socktype, proto, canonname, sockaddr = addr
                    if family == socket.AF_INET:  # IPv4
                        ip_address = sockaddr[0]
                        if self._is_valid_ipv4(ip_address):
                            ipv4_addresses.append(ip_address)
                
                if ipv4_addresses:
                    # 使用第一个IPv4地址
                    ipv4_address = ipv4_addresses[0]
                    new_netloc = f"{ipv4_address}:{parsed.port or 80}"
                    new_url = url.replace(parsed.netloc, new_netloc)
                    
                    # 缓存结果（仅在非连接检查模式下）
                    if not _CONNECTION_CHECK_MODE:
                        _DNS_CACHE[cache_key] = ipv4_address
                    
                    log.info(f"IPv4地址过滤成功: {hostname} -> {ipv4_address}")
                    return new_url
                else:
                    log.warning(f"未找到有效的IPv4地址: {hostname}")
                    # 缓存失败结果
                    _DNS_CACHE[cache_key] = None
                    
            except Exception as e:
                log.debug(f"方法2失败: {e}")
            
            # 方法3：检查是否是IPv6地址并尝试清理
            try:
                if self._is_ipv6_address(hostname):
                    log.warning(f"检测到IPv6地址，尝试转换: {hostname}")
                    # 尝试移除IPv6包装
                    clean_hostname = hostname.strip('[]')
                    if clean_hostname != hostname and not self._is_ipv6_address(clean_hostname):
                        new_url = url.replace(hostname, clean_hostname)
                        log.info(f"清理IPv6包装: {hostname} -> {clean_hostname}")
                        return new_url
                    else:
                        log.warning(f"无法转换IPv6地址: {hostname}")
            except Exception as e:
                log.debug(f"方法3失败: {e}")
                
        except Exception as e:
            log.warning(f"IPv4地址解析异常: {e}")
        
        return None
    
    def _is_valid_ipv4(self, address):
        """检查是否是有效的IPv4地址"""
        import socket
        import re
        
        try:
            # 检查基本格式
            if not re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', address):
                return False
            
            # 使用socket库验证
            socket.inet_aton(address)
            return True
        except (socket.error, re.error):
            return False
    
    def _is_ipv6_address(self, address):
        """检查是否是IPv6地址"""
        import socket
        
        try:
            # 检查IPv6特征
            if ':' in address:
                # 尝试解析为IPv6
                socket.inet_pton(socket.AF_INET6, address)
                return True
        except (socket.error, ValueError):
            pass
        
        return False
    
    def _handle_embeddings_error(self, error):
        """处理embeddings创建错误"""
        import traceback
        
        log.error(f"创建Embeddings失败:")
        log.error(f"  错误类型: {type(error).__name__}")
        log.error(f"  错误信息: {error}")
        log.error(f"  LLM提供商: {self.cfg.llm_provider}")
        
        # 特殊处理网络地址解析错误
        if "Invalid port" in str(error) or "invalid literal for int" in str(error):
            log.error("检测到网络地址解析错误，可能是IPv6地址格式问题")
            log.error("这通常是由于DNS解析返回IPv6地址但格式不正确导致的")
            log.error("建议解决方案:")
            log.error("1. 检查系统DNS配置")
            log.error("2. 尝试使用IPv4地址")
            log.error("3. 在网络配置中禁用IPv6")
        
        log.debug(f"详细堆栈: {traceback.format_exc()}")
        log.warning(f"回退到简化版Embeddings")
        
        # 创建简化的embeddings实现
        return SimpleEmbeddings()

    def _get_contextual_retriever(self, pages):
        if self.embeddings is None or isinstance(self.embeddings, SimpleEmbeddings):
            # 如果没有embeddings或是简化版embeddings，返回简单的检索器
            log.info("使用简化版检索器（无语义搜索）")
            return SearchAPIRetriever(pages=pages)
            
        splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
        relevance_filter = EmbeddingsFilter(embeddings=self.embeddings, similarity_threshold=0.78)
        pipeline_compressor = DocumentCompressorPipeline(
            transformers=[splitter, relevance_filter]
        )
        base_retriever = SearchAPIRetriever(
            pages=pages
        )
        contextual_retriever = ContextualCompressionRetriever(
            base_compressor=pipeline_compressor, base_retriever=base_retriever
        )
        return contextual_retriever

    def _pretty_print_docs(self, docs):
        return f"\n".join(f"Source: {d.metadata.get('source')}\n"
                          f"Title: {d.metadata.get('title')}\n"
                          f"Content: {d.page_content}\n"
                          for i, d in enumerate(docs) if i < self.top_k)

    def _get_context(self, query, pages):
        compressed_docs = self._get_contextual_retriever(pages)
        relevant_docs = compressed_docs.get_relevant_documents(query)  # 这句代码开始真正执行相似度计算，比较耗时
        return self._pretty_print_docs(relevant_docs)

    def add_memory(self, url_content_list):
        """
        Args:
            url_content_list:  url-content pair list, formatted as below
            [{"url": "url1", "raw_content": "content1"}, {"url": "url2", "raw_content": "content2"}]

        """
        self.documents.extend(url_content_list)
        lc_documents = []
        for url_content in url_content_list:
            self.context.update({url_content["url"]: url_content["raw_content"]})
            if url_content["raw_content"] is not None:
                # 之所以在这里才做非None判断，是因为self.context中的key要做已爬url去重，即使爬虫爬不到内容的url也要留着，防止无效重爬
                splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
                for idx, chunk in enumerate(splitter.split_text(url_content["raw_content"])):
                    lc_documents.append(
                        Document(page_content=chunk, metadata={"source": url_content["url"], "chunk_id": idx}))
        
        # 只有在faiss_storage可用时才添加文档
        if self.faiss_storage is not None:
            self.faiss_storage.add(lc_documents)

    def get_similar_content_by_query(self, query, pages):
        return self._get_context(query, pages)

    def retrieve_memory(self, query):
        if self.faiss_storage is None:
            # 如果没有faiss_storage，返回空结果
            return ""
        docs = self.faiss_storage.search_similar(query, k=self.top_k)
        return self._pretty_print_docs(docs)

    def get_new_urls(self, url_set_input):
        """ Gets the new urls from the given url set.
        Args: url_set_input (set[str]): The url set to get the new urls from
        Returns: list[str]: The new urls from the given url set
        """

        new_urls = []
        for url in url_set_input:
            if url not in self.context.keys():
                log.info(f"✅ Adding source url to research: {url}")
                new_urls.append(url)

        return new_urls

    def add_messages(self, messages):
        self.messages.extend(messages)
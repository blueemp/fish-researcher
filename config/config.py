import os
from dotenv import load_dotenv
load_dotenv()


class Config:
    """Config class for Insight Researcher."""

    def __init__(self):
        """Initialize the config class."""
        # 强制重新加载.env文件，确保使用最新配置
        import os
        from dotenv import load_dotenv
        
        # 清除可能的环境变量缓存
        env_vars_to_clear = ['OLLAMA_FAST_MODEL', 'OLLAMA_SMART_MODEL', 'OPENAI_FAST_MODEL', 'OPENAI_SMART_MODEL']
        for var in env_vars_to_clear:
            os.environ.pop(var, None)
        
        # 重新加载.env文件
        load_dotenv()
        
        # 基础配置
        self.retriever = os.getenv('SEARCH_RETRIEVER', "tavily")
        self.llm_provider = os.getenv('LLM_PROVIDER', "openai")
        self.mock_llm = True if 'true' == os.getenv('MOCK_LLM', 'False').lower() else False
        
        # 日志配置
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
        
        # 默认温度配置（向后兼容）
        self.temperature = float(os.getenv('TEMPERATURE', 0.55))
        
        # 根据LLM提供商配置模型参数和温度参数
        self._configure_llm_settings()
        self._configure_temperature_settings()
        
        # 其他配置
        self.browse_chunk_max_length = int(os.getenv('BROWSE_CHUNK_MAX_LENGTH', 8192))
        self.user_agent = os.getenv('USER_AGENT', "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                                  "(KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0")
        self.max_search_results_per_query = int(os.getenv('MAX_SEARCH_RESULTS_PER_QUERY', 5))
        self.memory_backend = os.getenv('MEMORY_BACKEND', "local")
        self.total_words = int(os.getenv('TOTAL_WORDS', 15000))
        self.report_mode = os.getenv('REPORT_MODE', "full_report")
        self.report_format = os.getenv('REPORT_FORMAT', "APA")
        self.max_iterations = int(os.getenv('MAX_ITERATIONS', 3))
        
        # 连接超时配置
        self.llm_timeout = int(os.getenv('LLM_TIMEOUT', 90))
        self.search_timeout = int(os.getenv('SEARCH_TIMEOUT', 120))
        
        # 字数限制配置
        self.min_words = int(os.getenv('MIN_WORDS', 1500))
        self.max_words = int(os.getenv('MAX_WORDS', 150000))
        self.default_words = int(os.getenv('DEFAULT_WORDS', 15000))
        
        # OpenAI配置
        self.openai_api_key = os.getenv('OPENAI_API_KEY', '')
        self.openai_base_url = self._validate_and_normalize_base_url(
            os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1'), 
            'OPENAI_BASE_URL'
        )
        self.openai_embedding_model = os.getenv('OPENAI_EMBEDDING_MODEL', 'text-embedding-ada-002')
        
        # Ollama配置
        self.ollama_base_url = self._validate_and_normalize_base_url(
            os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434/v1'), 
            'OLLAMA_BASE_URL'
        )
        self.ollama_api_key = os.getenv('OLLAMA_API_KEY', 'ollama')
        self.ollama_embedding_model = os.getenv('OLLAMA_EMBEDDING_MODEL', 'nomic-embed-text:v1.5')
        
        # 搜索引擎配置
        self.tavily_api_key = os.getenv('TAVILY_API_KEY', '')
        self.google_api_key = os.getenv('GOOGLE_API_KEY', '')
        self.google_cx_key = os.getenv('GOOGLE_CX_KEY', '')
        self.bing_api_key = os.getenv('BING_API_KEY', '')
        self.serper_api_key = os.getenv('SERPER_API_KEY', '')
        self.serpapi_api_key = os.getenv('SERPAPI_API_KEY', '')
        self.searx_url = os.getenv('SEARX_URL', '')
        
        # 验证配置
        self._validate_config()
    
    def _configure_llm_settings(self):
        """根据LLM提供商配置模型设置"""
        # 确保使用最新的环境变量值，而不是缓存的值
        env_vars_to_clear = ['OLLAMA_FAST_MODEL', 'OLLAMA_SMART_MODEL', 'OPENAI_FAST_MODEL', 'OPENAI_SMART_MODEL']
        for var in env_vars_to_clear:
            os.environ.pop(var, None)
        
        # 从.env文件重新读取
        from dotenv import load_dotenv
        load_dotenv()
        
        if self.llm_provider == "ollama":
            self.fast_llm_model = os.getenv('OLLAMA_FAST_MODEL', "qwen3:4b")
            self.smart_llm_model = os.getenv('OLLAMA_SMART_MODEL', "qwen3:30b")
        elif self.llm_provider == "openai":
            self.fast_llm_model = os.getenv('OPENAI_FAST_MODEL', "gpt-3.5-turbo")
            self.smart_llm_model = os.getenv('OPENAI_SMART_MODEL', "gpt-4")
        else:  # mock或其他
            # 共用ollama模式环境变量
            self.fast_llm_model = os.getenv('OLLAMA_FAST_MODEL', "qwen3:4b")
            self.smart_llm_model = os.getenv('OLLAMA_SMART_MODEL', "qwen3:30b")
    
    def _configure_temperature_settings(self):
        """配置不同模型的温度参数"""
        # 默认温度（已在__init__中设置为self.temperature）
        default_temperature = self.temperature
        
        try:
            if self.llm_provider == "ollama":
                self.fast_temperature = float(os.getenv('OLLAMA_FAST_TEMPERATURE', default_temperature))
                self.smart_temperature = float(os.getenv('OLLAMA_SMART_TEMPERATURE', default_temperature))
            elif self.llm_provider == "openai":
                self.fast_temperature = float(os.getenv('OPENAI_FAST_TEMPERATURE', default_temperature))
                self.smart_temperature = float(os.getenv('OPENAI_SMART_TEMPERATURE', default_temperature))
            else:  # mock或其他
                # 共用ollama模式环境变量
                self.fast_temperature = float(os.getenv('OLLAMA_FAST_TEMPERATURE', default_temperature))
                self.smart_temperature = float(os.getenv('OLLAMA_SMART_TEMPERATURE', default_temperature))
            
            # 验证温度参数范围（0.0-2.0是OpenAI的合理范围）
            for attr_name in ['fast_temperature', 'smart_temperature']:
                temp_value = getattr(self, attr_name)
                if not (0.0 <= temp_value <= 2.0):
                    print(f"警告: {attr_name}={temp_value} 超出推荐范围[0.0, 2.0]，使用默认值")
                    setattr(self, attr_name, default_temperature)
                    
        except (ValueError, TypeError) as e:
            print(f"温度参数配置错误: {e}，使用默认温度值")
            self.fast_temperature = default_temperature
            self.smart_temperature = default_temperature
    
    def _validate_and_normalize_base_url(self, base_url, config_name):
        """验证并标准化base_url格式，确保以/v1结尾"""
        if not base_url:
            raise ValueError(f"{config_name}不能为空")
        
        # 移除末尾的斜杠
        base_url = base_url.rstrip('/')
        
        # 检查是否已经以/v1结尾
        if not base_url.endswith('/v1'):
            print(f"⚠️  配置警告: {config_name} 应该以 /v1 结尾")
            print(f"   当前配置: {base_url}")
            print(f"   建议修改为: {base_url}/v1")
            print(f"   正在自动修正...")
            base_url += '/v1'
        
        # 验证URL格式
        from urllib.parse import urlparse
        try:
            parsed = urlparse(base_url)
            if not parsed.scheme or not parsed.netloc:
                raise ValueError(f"{config_name} URL格式无效: {base_url}")
            
            # 检查端口号是否有效
            if parsed.port and (parsed.port < 1 or parsed.port > 65535):
                raise ValueError(f"{config_name} 端口号无效: {parsed.port}")
                
        except Exception as e:
            raise ValueError(f"{config_name} URL解析失败: {e}")
        
        return base_url
    
    def _validate_config(self):
        """验证配置的有效性"""
        # 验证LLM提供商
        valid_providers = ["openai", "ollama", "mock"]
        if self.llm_provider not in valid_providers:
            raise ValueError(f"无效的LLM提供商: {self.llm_provider}，支持的提供商: {valid_providers}")
        
        # 验证搜索引擎
        valid_retrievers = ["tavily", "google", "duckduckgo", "searx", "bing", "serper", "serpapi"]
        if self.retriever not in valid_retrievers:
            raise ValueError(f"无效的搜索引擎: {self.retriever}，支持的引擎: {valid_retrievers}")
        
        # 验证必需的API密钥
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OpenAI模式需要设置OPENAI_API_KEY")
        
        if self.retriever == "tavily" and not self.tavily_api_key:
            raise ValueError("Tavily搜索引擎需要设置TAVILY_API_KEY")
        
        if self.retriever == "google" and (not self.google_api_key or not self.google_cx_key):
            raise ValueError("Google搜索引擎需要设置GOOGLE_API_KEY和GOOGLE_CX_KEY")
        
        if self.retriever == "bing" and not self.bing_api_key:
            raise ValueError("Bing搜索引擎需要设置BING_API_KEY")
        
        if self.retriever == "serper" and not self.serper_api_key:
            raise ValueError("Serper搜索引擎需要设置SERPER_API_KEY")
        
        if self.retriever == "serpapi" and not self.serpapi_api_key:
            raise ValueError("SerpApi搜索引擎需要设置SERPAPI_API_KEY")
        
        if self.retriever == "searx" and not self.searx_url:
            raise ValueError("Searx搜索引擎需要设置SEARX_URL")
    
    def _check_network_connectivity(self, base_url, service_name):
        """通用网络连通性检查"""
        from urllib.parse import urlparse
        import socket
        import traceback
        from utils.logs import log
        
        try:
            log.debug(f"开始解析{service_name} URL: {base_url}")
            log.debug(f"URL类型: {type(base_url)}")
            
            parsed_url = urlparse(base_url)
            log.debug(f"URL解析结果 - scheme: {parsed_url.scheme}, netloc: {parsed_url.netloc}, hostname: {parsed_url.hostname}, port: {parsed_url.port}")
            
            host = parsed_url.hostname
            port = parsed_url.port
            
            if not host:
                error_msg = f"无法解析{service_name} URL: {base_url}"
                print(f"❌ {error_msg}")
                log.error(f"URL解析失败: {error_msg}")
                return False
            
            if not port:
                port = 443 if parsed_url.scheme == 'https' else 80
            
            log.debug(f"{service_name}解析 - 主机: {host}, 端口: {port}")
            
            # 检查IP+端口连通性
            print(f"🌐 检查网络连通性: {host}:{port}")
            log.info(f"网络连通性检查: {host}:{port}")
            
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)  # 网络连通性检查用较短超时
            
            try:
                result = sock.connect_ex((host, port))
                if result == 0:
                    print(f"✅ 网络连通性检查通过: {host}:{port}")
                    log.info(f"网络连通性检查通过: {host}:{port}")
                    return True
                else:
                    error_msg = f"网络连通性检查失败: {host}:{port} (错误代码: {result})"
                    print(f"❌ {error_msg}")
                    log.error(f"网络连通性检查失败: {host}:{port} (错误代码: {result})")
                    log.error("可能原因: 1)网络不可达 2)端口被防火墙阻拦 3)主机地址错误")
                    return False
            finally:
                sock.close()
                
        except Exception as e:
            error_msg = f"网络连通性检查异常: {e}"
            print(f"❌ {error_msg}")
            log.error(f"网络连通性检查异常: {e}")
            log.debug(f"网络检查异常详情: {traceback.format_exc()}")
            return False

    def _check_llm_connection(self):
        """检查LLM连接状态（兼容性方法）"""
        return self.check_provider_connection(self.llm_provider)

    def check_provider_connection(self, provider_type):
        """检查指定LLM提供商的连接状态 - 使用统一的LLM接口"""
        import traceback
        from utils.logs import log
        
        print(f"🔍 调试: check_provider_connection 被调用，provider_type={provider_type}")
        
        if provider_type == "mock":
            print("✅ Mock模式 - 无需网络连接")
            log.info(f"{provider_type}连接检查: Mock模式，无需网络连接")
            return True
        
        print(f"\n🔍 检查{provider_type.upper()}服务连接...")
        log.info(f"开始检查{provider_type}服务连接")
        
        # 临时切换到指定提供商进行检查
        original_provider = self.llm_provider
        self.llm_provider = provider_type
        self._configure_llm_settings()
        self._configure_temperature_settings()
        
        # 使用统一的LLM接口进行连接检查
        from llm.openai_provider import OpenAIGPTAPI
        from memory.memory import _CONNECTION_CHECK_MODE
        
        # 设置连接检查模式，避免DNS缓存污染
        _CONNECTION_CHECK_MODE = True
        
        # 初始化成功标志
        success = False
        result = {"error": "未知错误"}
        
        try:
            print(f"🔍 调试: 进入try块")
            if provider_type == "ollama":
                print(f"🔍 调试: 创建ollama API实例")
                api = OpenAIGPTAPI(
                    memory=None,
                    provider_type="ollama",
                    base_url=self.ollama_base_url,
                    api_key=self.ollama_api_key
                )
                print(f"🔍 调试: 调用api.check_connection")
                success, result = api.check_connection(self.fast_llm_model)
                print(f"🔍 调试: API检查完成，success={success}")
            
            elif provider_type == "openai":
                api = OpenAIGPTAPI(
                    memory=None,
                    provider_type="openai",
                    base_url=self.openai_base_url,
                    api_key=self.openai_api_key
                )
                success, result = api.check_connection(self.fast_llm_model)
            
            else:
                print(f"⚠️  不支持的提供商: {provider_type}")
                success = False
                result = {"error": f"不支持的提供商: {provider_type}"}
            
            # 显示检测结果
            if success:
                print(f"✅ {provider_type.upper()}服务连接成功")
                if result.get("models"):
                    model_names = [model.get('id', '') for model in result["models"][:10]]
                    print(f"   可用模型: {', '.join(model_names)}{'...' if len(result['models']) > 10 else ''}")
                log.info(f"{provider_type}连接检查成功: {result.get('endpoint', 'unknown')}")
            else:
                print(f"❌ {provider_type.upper()}服务连接失败")
                if result.get("error"):
                    print(f"   错误信息: {result['error']}")
                log.warning(f"{provider_type}连接检查失败")
            
            # 恢复原始提供商配置
            self.llm_provider = original_provider
            self._configure_llm_settings()
            self._configure_temperature_settings()
            
            print(f"🔍 调试: 连接检查完成，success={success}")
            return success
            
        except Exception as e:
            import traceback
            error_msg = f"{provider_type}连接检查异常: {e}"
            print(f"❌ {error_msg}")
            log.error(f"{provider_type}连接检查异常: {e}")
            log.debug(f"异常详情: {traceback.format_exc()}")
            print(f"🔍 调试: 异常处理，返回False")
            return False
            
        finally:
            # 清除连接检查模式
            _CONNECTION_CHECK_MODE = False
            print(f"🔍 调试: 清除连接检查模式")
    
    def get_provider_config(self, provider_type):
        """获取指定提供商的配置信息"""
        config = {
            'provider_type': provider_type,
            'base_url': None,
            'api_key': None,
            'fast_model': None,
            'smart_model': None,
            'fast_temperature': None,
            'smart_temperature': None
        }
        
        if provider_type == "ollama":
            config['base_url'] = self.ollama_base_url
            config['api_key'] = self.ollama_api_key
            config['fast_model'] = self.fast_llm_model
            config['smart_model'] = self.smart_llm_model
            config['fast_temperature'] = self.fast_temperature
            config['smart_temperature'] = self.smart_temperature
        elif provider_type == "openai":
            config['base_url'] = self.openai_base_url
            config['api_key'] = self.openai_api_key
            config['fast_model'] = self.fast_llm_model
            config['smart_model'] = self.smart_llm_model
            config['fast_temperature'] = self.fast_temperature
            config['smart_temperature'] = self.smart_temperature
        elif provider_type == "mock":
            # Mock模式共用ollama配置
            config['base_url'] = self.ollama_base_url
            config['api_key'] = self.ollama_api_key
            config['fast_model'] = self.fast_llm_model
            config['smart_model'] = self.smart_llm_model
            config['fast_temperature'] = self.fast_temperature
            config['smart_temperature'] = self.smart_temperature
        
        return config
    
    def get_connection_config(self):
        """获取连接相关配置"""
        return {
            'llm_timeout': self.llm_timeout,
            'search_timeout': self.search_timeout,
            'user_agent': self.user_agent
        }
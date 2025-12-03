import os
import requests
import json
from colorama import Fore, Style
from tenacity import (
    after_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)
from utils.logs import log
import requests
import json
import traceback
from urllib.parse import urlparse

# 尝试导入OpenAI异常，如果没有则使用requests异常
try:
    from openai import APIConnectionError
except ImportError:
    from requests.exceptions import RequestException as APIConnectionError
from .token_counter import (
    count_message_tokens,
    count_string_tokens,
)

# 简化：直接使用我们的统一适配器，不依赖langchain
LANGCHAIN_AVAILABLE = False
lc_openai = None  # 不使用langchain适配器


class UnifiedOpenAIAdapter:
    """统一的OpenAI API适配器，支持OpenAI和Ollama"""
    
    def __init__(self, provider_type="openai", base_url=None, api_key=None):
        from utils.logs import log
        
        log.debug(f"初始化UnifiedOpenAIAdapter - provider_type: {provider_type}")
        log.debug(f"初始化UnifiedOpenAIAdapter - 输入base_url: {base_url}")
        log.debug(f"初始化UnifiedOpenAIAdapter - 输入api_key: {api_key}")
        
        self.provider_type = provider_type
        self.base_url = base_url
        self.api_key = api_key
        
        log.debug(f"初始化UnifiedOpenAIAdapter - 最终base_url: {self.base_url}")
        log.debug(f"初始化UnifiedOpenAIAdapter - 最终api_key: {'已设置' if self.api_key else '未设置'}")
        
        self.session = requests.Session()
        
        # 设置默认headers
        self.session.headers.update({
            'Content-Type': 'application/json',
        })
        
        if self.api_key:
            self.session.headers.update({
                'Authorization': f'Bearer {self.api_key}'
            })
    
    def create(self, model, messages, temperature=1.0, max_tokens=None, provider=None, stream=False):
        """创建聊天完成请求"""
        data = {
            'model': model,
            'messages': messages,
            'temperature': temperature
        }
        
        if max_tokens:
            data['max_tokens'] = max_tokens
        
        if stream:
            return self._create_stream(data)
        else:
            return self._create_non_stream(data)
    
    def _create_stream(self, data):
        """创建流式请求 - 忠实于OpenAI API接口"""
        data['stream'] = True
        # 直接使用base_url，期望它已经包含正确的/v1路径
        url = f'{self.base_url}/chat/completions'
        
        try:
            response = self.session.post(url, headers=self.session.headers, json=data, stream=True)
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            # 如果是404错误，很可能是base_url配置问题
            if e.response.status_code == 404:
                error_msg = f"OpenAI API端点不存在: {url}"
                print(f"❌ {error_msg}")
                print(f"   Base URL: {self.base_url}")
                print(f"   请检查config.py和.env文件中的{self.provider_type.upper()}_BASE_URL配置")
                print(f"   确保配置项以 /v1 结尾，例如: http://localhost:11434/v1")
                raise requests.exceptions.HTTPError(f"{error_msg} - 请检查base_url配置")
            else:
                raise
        
        for line in response.iter_lines():
            if line:
                line = line.decode('utf-8')
                if line.startswith('data: '):
                    data_str = line[6:]
                    if data_str.strip() == '[DONE]':
                        break
                    try:
                        chunk_data = json.loads(data_str)
                        if 'choices' in chunk_data and len(chunk_data['choices']) > 0:
                            yield chunk_data
                    except json.JSONDecodeError:
                        continue
    
    def _create_non_stream(self, data):
        """创建非流式请求 - 忠实于OpenAI API接口"""
        # 直接使用base_url，期望它已经包含正确的/v1路径
        url = f'{self.base_url}/chat/completions'
        
        try:
            response = self.session.post(url, headers=self.session.headers, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            # 如果是404错误，很可能是base_url配置问题
            if e.response.status_code == 404:
                error_msg = f"OpenAI API端点不存在: {url}"
                print(f"❌ {error_msg}")
                print(f"   Base URL: {self.base_url}")
                print(f"   请检查config.py和.env文件中的{self.provider_type.upper()}_BASE_URL配置")
                print(f"   确保配置项以 /v1 结尾，例如: http://localhost:11434/v1")
                raise requests.exceptions.HTTPError(f"{error_msg} - 请检查base_url配置")
            else:
                raise


# 创建统一的适配器实例
def get_adapter(provider_type, base_url=None, api_key=None):
    """获取API适配器"""
    if LANGCHAIN_AVAILABLE:
        # 如果有langchain，使用langchain的适配器
        return lc_openai
    else:
        # 使用自定义适配器
        return UnifiedOpenAIAdapter(provider_type, base_url, api_key)


class OpenAIGPTAPI:
    def __init__(self, memory, provider_type="openai", base_url=None, api_key=None):
        self.memory = memory
        self.provider_type = provider_type
        
        # 通过Config接口获取配置
        from config import Config
        config = Config()
        provider_config = config.get_provider_config(provider_type)
        
        # 使用配置中的值
        self.base_url = base_url or provider_config['base_url']
        self.api_key = api_key or provider_config['api_key']
        
        # 创建适配器
        self.adapter = get_adapter(provider_type, self.base_url, self.api_key)
        
        # 获取连接配置
        connection_config = config.get_connection_config()
        self.llm_timeout = connection_config['llm_timeout']
        self.search_timeout = connection_config['search_timeout']
        
        # 创建统一的连接检测器
        self.connection_checker = LLMConnectionChecker(
            base_url=self.adapter.base_url,
            api_key=self.api_key or '',
            llm_timeout=self.llm_timeout,
            provider_type=provider_type
        )
        
        # 初始化Token计数器
        self._token_counter = TokenCounter()
        
        # 存储模型配置
        self.fast_llm_model = provider_config['fast_model']
        self.smart_llm_model = provider_config['smart_model']
        self.fast_temperature = provider_config['fast_temperature']
        self.smart_temperature = provider_config['smart_temperature']
    
    def get_model_config(self, model_type="fast"):
        """获取模型配置"""
        if model_type == "fast":
            return {
                'model': self.fast_llm_model,
                'temperature': self.fast_temperature
            }
        elif model_type == "smart":
            return {
                'model': self.smart_llm_model,
                'temperature': self.smart_temperature
            }
        else:
            raise ValueError(f"不支持的模型类型: {model_type}")
    
    def check_connection(self, test_model=None):
        """
        检查LLM连接状态
        返回: (bool, dict) - (是否可用, 详细信息)
        """
        if test_model is None:
            # 通过模型配置获取测试模型
            model_config = self.get_model_config("fast")
            test_model = model_config['model']
        
        return self.connection_checker.check_connection(test_model)
    
    def _check_ollama_connection(self):
        """检查Ollama服务连接"""
        import traceback
        
        try:
            if hasattr(self.adapter, 'session'):
                request_url = f"{self.adapter.base_url}/models"
                log.debug(f"Ollama连接检查 - URL: {request_url}")
                log.debug(f"Ollama连接检查 - Timeout: {self.llm_timeout}秒")
                
                response = self.adapter.session.get(request_url, timeout=self.llm_timeout)
                
                log.debug(f"Ollama连接检查响应 - Status: {response.status_code}")
                log.debug(f"Ollama连接检查响应 - Headers: {dict(response.headers)}")
                
                response.raise_for_status()
                
                try:
                    response_data = response.json()
                    log.debug(f"Ollama连接检查响应数据: {response_data}")
                    models = response_data.get('data', [])
                    model_ids = [model.get('id', '') for model in models]
                    log.info(f"Ollama服务连接成功 - 可用模型: {model_ids}")
                except Exception as json_error:
                    log.warning(f"Ollama连接响应解析失败: {json_error}")
                    log.info("Ollama服务连接成功")
            else:
                log.warning("无法检查Ollama连接（使用langchain适配器）")
        except requests.exceptions.Timeout as e:
            log.error(f"Ollama连接检查超时: {e}")
            log.error("可能原因: 1)网络延迟 2)服务响应慢 3)防火墙阻拦")
        except requests.exceptions.ConnectionError as e:
            log.error(f"Ollama连接检查失败: {e}")
            log.error("可能原因: 1)服务未启动 2)网络不通 3)地址或端口错误")
            log.debug(f"连接错误详情: {traceback.format_exc()}")
        except Exception as e:
            log.error(f"Ollama连接检查异常: {e}")
            log.debug(f"异常详情: {traceback.format_exc()}")
    
    def get_available_models(self):
        """获取可用模型列表（仅Ollama）"""
        if self.provider_type != "ollama":
            return []
        
        try:
            if hasattr(self.adapter, 'session'):
                request_url = f"{self.adapter.base_url}/models"
                log.debug(f"获取Ollama模型列表 - Timeout: {self.llm_timeout}秒")
                
                response = self.adapter.session.get(request_url, timeout=self.llm_timeout)
                
                log.debug(f"模型列表响应 - Status: {response.status_code}")
                log.debug(f"模型列表响应 - Headers: {dict(response.headers)}")
                
                response.raise_for_status()
                
                data = response.json()
                log.debug(f"模型列表响应数据: {data}")
                
                models = [model['id'] for model in data.get('data', [])]
                log.info(f"获取到Ollama模型列表: {models}")
                return models
        except requests.exceptions.Timeout as e:
            log.error(f"获取模型列表超时: {e}")
        except requests.exceptions.ConnectionError as e:
            log.error(f"获取模型列表连接失败: {e}")
        except Exception as e:
            log.error(f"获取模型列表失败: {e}")
            log.debug(f"获取模型列表异常详情: {traceback.format_exc()}")
        return []

    @retry(
        wait=wait_random_exponential(min=1, max=30),
        stop=stop_after_attempt(3),
        after=after_log(log, log.level("WARNING").name),
        retry=retry_if_exception_type((requests.exceptions.RequestException,)),
    )
    def send_chat_completion_request(self, messages, model, temperature=1.0, max_tokens=None, stream=False,
                                           llm_provider=None, websocket=None):
        # 详细的请求参数日志
        log.debug(f"{self.provider_type.title()} API请求开始")
        log.debug(f"请求参数 - 模型: {model}")
        log.debug(f"请求参数 - 温度: {temperature}")
        log.debug(f"请求参数 - 最大令牌: {max_tokens}")
        log.debug(f"请求参数 - 流式: {stream}")
        log.debug(f"请求参数 - 提供商: {llm_provider}")
        log.debug(f"请求参数 - 消息数量: {len(messages)}")
        log.debug(f"请求参数 - Base URL: {self.adapter.base_url}")
        
        # validate input
        if model is None:
            error_msg = "模型参数不能为None"
            log.error(f"请求验证失败: {error_msg}")
            raise ValueError(error_msg)
        
        
        
        if not stream:
            # 非流式请求
            if LANGCHAIN_AVAILABLE:
                result = self.adapter.ChatCompletion.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    provider=llm_provider,
                )
                # 确保result是字典而不是generator
                if hasattr(result, '__iter__') and not isinstance(result, dict):
                    # 如果是generator，获取第一个（也是唯一一个）结果
                    result = next(result)
            else:
                result = self.adapter.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    provider=llm_provider,
                )
            
            # 处理响应
            if isinstance(result, dict) and "choices" in result and len(result["choices"]) > 0:
                choice = result["choices"][0]
                message = choice.get("message", {})
                
                # 获取响应内容，支持多种格式
                response = message.get("content", "")
                if not response:
                    # 如果content为空，尝试从reasoning字段获取
                    response = message.get("reasoning", "")
                
                # 更新token使用统计
                usage = result.get("usage", {})
                if not usage:
                    # 如果没有usage信息，计算token
                    usage = self._calc_and_update_tokens(messages, response, model)
                self._update_token_usage(usage, model)
                
                msg = {"role": "assistant", "model": model, "content": response}
                log.debug(f"{self.provider_type.title()}响应成功: {len(response)}字符")
                messages.append(msg)
                if self.memory:
                    self.memory.add_messages(messages)
                return response
            else:
                error_msg = f"响应格式异常: {result}"
                log.error(f"{self.provider_type.title()}响应格式错误: {error_msg}")
                raise ValueError(error_msg)
        else:
            # 流式请求
            response = ""
            buffer = ""
            char_count = 0
            last_print_time = 0
            import time
            
            if LANGCHAIN_AVAILABLE:
                chunk_generator = self.adapter.ChatCompletion.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    provider=llm_provider,
                    stream=True,
                )
            else:
                chunk_generator = self.adapter.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    provider=llm_provider,
                    stream=True,
                )

            for chunk in chunk_generator:
                content = chunk["choices"][0].get("delta", {}).get("content")
                if content is not None:
                    response += content
                    buffer += content
                    char_count += len(content)
                    
                    # 实时流式输出策略
                    current_time = time.time()
                    
                    # 条件1: 遇到换行符立即输出
                    if "\n" in buffer:
                        lines = buffer.split("\n")
                        for i, line in enumerate(lines):
                            if i < len(lines) - 1:  # 除了最后一行
                                if websocket is not None:
                                    websocket.send_json({"type": "report", "output": line + "\n"})
                                else:
                                    print(f"{Fore.GREEN}{line}{Style.RESET_ALL}", end="", flush=True)
                        buffer = lines[-1]  # 保留最后一行
                    
                    # 条件2: 缓冲区达到一定长度或时间间隔输出
                    elif (len(buffer) >= 10 or 
                          (current_time - last_print_time > 0.1 and buffer) or
                          char_count % 50 == 0):
                        
                        if websocket is not None:
                            websocket.send_json({"type": "report", "output": buffer})
                        else:
                            print(f"{Fore.GREEN}{buffer}{Style.RESET_ALL}", end="", flush=True)
                        buffer = ""
                        last_print_time = current_time
            
            # 输出剩余的缓冲区内容
            if buffer:
                if websocket is not None:
                    websocket.send_json({"type": "report", "output": buffer})
                else:
                    print(f"{Fore.GREEN}{buffer}{Style.RESET_ALL}", end="", flush=True)
            
            # 流式输出结束，换行
            if not websocket:
                print()  # 换行
            
            # 更新token使用统计
            usage = self._calc_and_update_tokens(messages, response, model)
            self._update_token_usage(usage, model)
            
            msg = {"role": "assistant", "model": model, "content": response}
            log.debug(f"{self.provider_type.title()}流式响应完成 - 总字符数: {len(response)}")
            messages.append(msg)
            if self.memory:
                self.memory.add_messages(messages)
            return response

    def format_messages(self, messages):
        if isinstance(messages, list):
            return '\n' + '\n'.join(f'{msg["role"]}:\n{msg["content"]}' for msg in messages)
        elif isinstance(messages, dict):
            return '\n' + f'{messages["role"]}:\n{messages["content"]}'
        else:
            return '\n' + f'{messages}'

    def _update_token_usage(self, usage: dict, model):
        try:
            prompt_tokens = int(usage["prompt_tokens"])
            completion_tokens = int(usage["completion_tokens"])
            self._token_counter.update_tokens(prompt_tokens, completion_tokens, model)
        except Exception as e:
            log.error("updating token usage failed!", e)

    def _calc_and_update_tokens(self, messages: list[dict], rsp: str, model: str) -> dict:
        usage = {}
        try:
            prompt_tokens = count_message_tokens(messages, model)
            completion_tokens = count_string_tokens(rsp, model)
            usage["prompt_tokens"] = prompt_tokens
            usage["completion_tokens"] = completion_tokens
            self._update_token_usage(usage, model)
        except Exception as e:
            log.error("token calculation failed!", e)

    def get_token_stats(self):
        """获取token使用统计"""
        return self._token_counter.get_total_tokens()


class LLMConnectionChecker:
    """统一的LLM连接检测器"""
    
    def __init__(self, base_url, api_key, llm_timeout=90, provider_type="openai"):
        self.base_url = base_url
        self.api_key = api_key
        self.llm_timeout = llm_timeout
        self.provider_type = provider_type
        self.session = requests.Session()
        
        # 设置默认headers
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'Fish-Researcher/1.0'
        })
        
        if self.api_key and self.api_key != 'ollama':
            self.session.headers.update({
                'Authorization': f'Bearer {self.api_key}'
            })
    
    def check_connection(self, test_model="gpt-3.5-turbo"):
        """
        统一的LLM连接检测
        使用OpenAI Chat Completions格式进行检测
        """
        log.info(f"开始检查LLM服务连接: {self.base_url}")
        
        try:
            # 第一步：网络连通性检查
            if not self._check_network_connectivity():
                return False, {"available": False, "models": [], "error": "网络连通性检查失败"}
            
            # 第二步：API检测
            models, successful_endpoint = self._check_api_availability(test_model)
            
            if models:
                return True, {
                    "available": True, 
                    "models": models, 
                    "endpoint": successful_endpoint,
                    "base_url": self.base_url
                }
            else:
                return False, {
                    "available": False, 
                    "models": [], 
                    "endpoint": None,
                    "error": "API不可用",
                    "base_url": self.base_url
                }
        
        except Exception as e:
            log.error(f"LLM连接检测异常: {e}")
            log.debug(f"异常详情: {traceback.format_exc()}")
            return False, {
                "available": False, 
                "models": [], 
                "error": str(e),
                "base_url": self.base_url
            }
    
    def _check_network_connectivity(self):
        """检查网络连通性"""
        try:
            parsed_url = urlparse(self.base_url)
            host = parsed_url.hostname
            port = parsed_url.port or (443 if parsed_url.scheme == 'https' else 80)
            
            log.debug(f"网络连通性检查: {host}:{port}")
            
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            
            try:
                result = sock.connect_ex((host, port))
                if result == 0:
                    log.info(f"网络连通性检查通过: {host}:{port}")
                    return True
                else:
                    log.error(f"网络连通性检查失败: {host}:{port} (错误代码: {result})")
                    return False
            finally:
                sock.close()
                
        except Exception as e:
            log.error(f"网络连通性检查异常: {e}")
            return False
    
    def _check_api_availability(self, test_model):
        """检查API可用性 - 期望base_url已包含正确的/v1路径"""
        # 直接使用base_url，不再自动修复
        base_url = self.base_url.rstrip('/')
        
        # API端点
        models_endpoint = f"{base_url}/models"
        chat_endpoint = f"{base_url}/chat/completions"
        
        models = []
        successful_endpoint = None
        
        # 第一步：尝试获取模型列表
        try:
            log.debug(f"尝试获取模型列表: {models_endpoint}")
            
            response = self.session.get(
                models_endpoint, 
                timeout=self.llm_timeout,
                verify=False
            )
            
            log.debug(f"模型列表响应状态码: {response.status_code}")
            
            if response.status_code == 200:
                log.info(f"模型列表API响应正常: {models_endpoint}")
                successful_endpoint = models_endpoint
                
                try:
                    response_data = response.json()
                    if 'data' in response_data:
                        models = response_data.get('data', [])
                        model_names = [model.get('id', '') for model in models]
                        log.info(f"获取到{len(model_names)}个模型: {model_names[:10]}...")
                        return models, successful_endpoint
                    else:
                        log.warning(f"模型列表响应格式异常: {response_data}")
                
                except Exception as json_error:
                    log.error(f"模型列表响应解析失败: {json_error}")
            
            elif response.status_code == 404:
                log.warning(f"模型列表端点不存在: {models_endpoint}")
                print(f"❌ 404错误: 模型列表端点不存在")
                print(f"   尝试的端点: {models_endpoint}")
                print(f"   Base URL: {self.base_url}")
                print(f"   请检查.env文件中的{self.provider_type.upper()}_BASE_URL配置")
                print(f"   确保配置项以 /v1 结尾")
            else:
                log.warning(f"模型列表API响应异常: {models_endpoint} - HTTP {response.status_code}")
        
        except requests.exceptions.Timeout:
            log.warning(f"模型列表请求超时: {models_endpoint}")
        except requests.exceptions.ConnectionError:
            log.warning(f"模型列表连接错误: {models_endpoint}")
        except Exception as e:
            log.error(f"模型列表检测遇到意外错误: {e}")
        
        # 第二步：如果模型列表失败，尝试Chat Completions测试
        if not models:
            try:
                log.debug(f"尝试Chat Completions测试: {chat_endpoint}")
                
                test_request = {
                    "model": test_model,
                    "messages": [{"role": "user", "content": "测试连接"}],
                    "temperature": 0.1,
                    "max_tokens": 10
                }
                
                response = self.session.post(
                    chat_endpoint,
                    json=test_request,
                    timeout=self.llm_timeout,
                    verify=False
                )
                
                log.debug(f"Chat Completions响应状态码: {response.status_code}")
                
                if response.status_code == 200:
                    log.info(f"Chat Completions API响应正常: {chat_endpoint}")
                    successful_endpoint = chat_endpoint
                    
                    try:
                        response_data = response.json()
                        if 'choices' in response_data and len(response_data['choices']) > 0:
                            # 创建一个虚拟的模型列表
                            models = [{"id": test_model}]
                            log.info(f"Chat Completions测试成功，模型可用: {test_model}")
                            return models, successful_endpoint
                        else:
                            log.warning(f"Chat Completions响应格式异常: {response_data}")
                    
                    except Exception as json_error:
                        log.error(f"Chat Completions响应解析失败: {json_error}")
                
                elif response.status_code == 404:
                    log.warning(f"Chat Completions端点不存在: {chat_endpoint}")
                    print(f"❌ 404错误: Chat Completions端点不存在")
                    print(f"   尝试的端点: {chat_endpoint}")
                    print(f"   Base URL: {self.base_url}")
                    print(f"   请检查.env文件中的{self.provider_type.upper()}_BASE_URL配置")
                    print(f"   确保配置项以 /v1 结尾")
                else:
                    log.warning(f"Chat Completions API响应异常: {chat_endpoint} - HTTP {response.status_code}")
            
            except requests.exceptions.Timeout:
                log.warning(f"Chat Completions请求超时: {chat_endpoint}")
            except requests.exceptions.ConnectionError:
                log.warning(f"Chat Completions连接错误: {chat_endpoint}")
            except Exception as e:
                log.error(f"Chat Completions检测遇到意外错误: {e}")
        
        return models, successful_endpoint


class TokenCounter:
    """统计token使用量和API调用次数"""

    def __init__(self, provider_type="openai"):
        self.provider_type = provider_type
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
        self.total_api_calls = 0

    def update_tokens(self, prompt_tokens, completion_tokens, model):
        """
        更新token统计和API调用次数

        Args:
        prompt_tokens (int): The number of tokens used in the prompt.
        completion_tokens (int): The number of tokens used in the completion.
        model (str): The model used for the API call.
        """
        self.total_prompt_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens
        self.total_api_calls += 1
        
        # 记录使用统计
        if self.provider_type == "ollama":
            log.info(
                f"Ollama使用统计 - "
                f"Prompt tokens: {prompt_tokens}, "
                f"Completion tokens: {completion_tokens}, "
                f"API调用次数: {self.total_api_calls}"
            )
        else:
            log.info(
                f"Token使用统计 - "
                f"Prompt tokens: {prompt_tokens}, "
                f"Completion tokens: {completion_tokens}, "
                f"API调用次数: {self.total_api_calls}"
            )
    
    def get_total_tokens(self):
        """获取总token数"""
        return {
            "prompt_tokens": self.total_prompt_tokens,
            "completion_tokens": self.total_completion_tokens,
            "total_tokens": self.total_prompt_tokens + self.total_completion_tokens,
            "api_calls": self.total_api_calls
        }

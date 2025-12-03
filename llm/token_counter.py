import tiktoken


TOKEN_MAX = {
    "gpt-3.5-turbo": 4096,
    "gpt-3.5-turbo-0301": 4096,
    "gpt-3.5-turbo-0613": 4096,
    "gpt-3.5-turbo-16k": 16384,
    "gpt-3.5-turbo-16k-0613": 16384,
    "gpt-3.5-turbo-1106": 16384,
    "gpt-4-0314": 8192,
    "gpt-4": 8192,
    "gpt-4-32k": 32768,
    "gpt-4-32k-0314": 32768,
    "gpt-4-0613": 8192,
    "gpt-4-1106-preview": 128000,
    "text-embedding-ada-002": 8192,
    "chatglm_turbo": 32768,
    
    # Ollama模型token限制
    "qwen3:4b": 32768,
    "qwen3:8b": 32768,
    "qwen3:30b": 32768,
    "qwen3:1.7b": 32768,
    "phi3:3.8b": 32768,
    "gemma3:4b": 32768,
    "llama3.2:3b": 32768,
    "deepseek-r1:8b": 32768,
    "deepseek-r1:14b": 32768,
    "deepseek-r1:32b": 32768
}


def count_message_tokens(messages, model="gpt-3.5-turbo-0613"):
    """Return the number of tokens used by a list of messages."""
    # 检查是否为Ollama模型
    ollama_models = ["qwen3:4b", "qwen3:8b", "qwen3:30b", "qwen3:1.7b", "phi3:3.8b", 
                     "gemma3:4b", "llama3.2:3b", "deepseek-r1:8b", "deepseek-r1:14b", "deepseek-r1:32b"]
    
    try:
        if model in ollama_models:
            # Ollama模型使用cl100k_base编码
            encoding = tiktoken.get_encoding("cl100k_base")
        else:
            encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        # 对于未知模型，使用cl100k_base编码
        encoding = tiktoken.get_encoding("cl100k_base")
    
    # 检查是否为Ollama模型
    ollama_models = ["qwen3:4b", "qwen3:8b", "qwen3:30b", "qwen3:1.7b", "phi3:3.8b", 
                     "gemma3:4b", "llama3.2:3b", "deepseek-r1:8b", "deepseek-r1:14b", "deepseek-r1:32b"]
    
    if model in ollama_models:
        # Ollama模型使用与GPT-4类似的token计算方式
        tokens_per_message = 3
        tokens_per_name = 1
    elif model in {
        "gpt-3.5-turbo-0613",
        "gpt-3.5-turbo-16k-0613",
        "gpt-3.5-turbo-1106",
        "gpt-4-0314",
        "gpt-4-32k-0314",
        "gpt-4-0613",
        "gpt-4-32k-0613",
        "gpt-4-1106-preview",
    }:
        tokens_per_message = 3
        tokens_per_name = 1
    elif model == "gpt-3.5-turbo-0301":
        tokens_per_message = 4  # every message follows <|start|>{role/name}\n{content}<|end|>\n
        tokens_per_name = -1  # if there's a name, the role is omitted
    elif "gpt-3.5-turbo" in model:
        print("Warning: gpt-3.5-turbo may update over time. Returning num tokens assuming gpt-3.5-turbo-0613.")
        return count_message_tokens(messages, model="gpt-3.5-turbo-0613")
    elif "gpt-4" in model:
        print("Warning: gpt-4 may update over time. Returning num tokens assuming gpt-4-0613.")
        return count_message_tokens(messages, model="gpt-4-0613")
    else:
        raise NotImplementedError(
            f"num_tokens_from_messages() is not implemented for model {model}. "
            f"See https://github.com/openai/openai-python/blob/main/chatml.md "
            f"for information on how messages are converted to tokens."
        )
    num_tokens = 0
    for message in messages:
        num_tokens += tokens_per_message
        for key, value in message.items():
            num_tokens += len(encoding.encode(value))
            if key == "name":
                num_tokens += tokens_per_name
    num_tokens += 3  # every reply is primed with <|start|>assistant<|message|>
    return num_tokens


def count_string_tokens(string: str, model_name: str) -> int:
    """
    Returns the number of tokens in a text string.

    Args:
        string (str): The text string.
        model_name (str): The name of the encoding to use. (e.g., "gpt-3.5-turbo")

    Returns:
        int: The number of tokens in the text string.
    """
    # 检查是否为Ollama模型
    ollama_models = ["qwen3:4b", "qwen3:8b", "qwen3:30b", "qwen3:1.7b", "phi3:3.8b", 
                     "gemma3:4b", "llama3.2:3b", "deepseek-r1:8b", "deepseek-r1:14b", "deepseek-r1:32b"]
    
    try:
        if model_name in ollama_models:
            # Ollama模型使用cl100k_base编码
            encoding = tiktoken.get_encoding("cl100k_base")
        else:
            encoding = tiktoken.encoding_for_model(model_name)
    except KeyError:
        # 对于未知模型，使用cl100k_base编码
        encoding = tiktoken.get_encoding("cl100k_base")
    
    return len(encoding.encode(string))


def get_max_completion_tokens(messages: list[dict], model: str, default: int) -> int:
    """Calculate the maximum number of completion tokens for a given model and list of messages.

    Args:
        messages: A list of messages.
        model: The model name.

    Returns:
        The maximum number of completion tokens.
    """
    if model not in TOKEN_MAX:
        return default
    return TOKEN_MAX[model] - count_message_tokens(messages) - 1

from .prompts import *
import json
from utils.logs import log
from colorama import Fore, Style
from .mock_provider import MockLLM
from .openai_provider import OpenAIGPTAPI


class LLM:
    def __init__(self, cfg, memory):
        self.cfg = cfg
        self.memory = memory
        self.mock_llm = MockLLM()
        
        # 初始化统一的API提供程序
        self.api_llm = OpenAIGPTAPI(
            memory=memory,
            provider_type=cfg.llm_provider
        )
        
        # 初始化prompt模板
        self.agent_role_prompt = self._get_agent_role_prompt()
        self.sub_query_prompt = self._get_sub_query_prompt()
        self.generate_outline_prompt = self._get_generate_outline_prompt()
        self.generate_chapter_prompt = self._get_generate_chapter_prompt()
    
    def _get_agent_role_prompt(self):
        """获取Agent角色选择prompt"""
        return "You are an AI critical thinker research assistant. Your primary goal is to write well written, critically acclaimed, objective and structured reports on given text."
    
    def _get_sub_query_prompt(self):
        """获取子查询生成prompt"""
        return "Please break down the following research query into 3-5 specific sub-queries that will help gather comprehensive information: \"{{query}}\"\n\nEach sub-query should:\n1. Be specific and focused\n2. Cover different aspects of the research\n3. Help gather relevant information for the final report\n\nReturn the sub-queries as a numbered list, one per line."
    
    def _get_generate_outline_prompt(self):
        """获取大纲生成prompt"""
        return "Based on the gathered research information, create a comprehensive outline for a research report on: \"{}\"\n\nThe outline should:\n1. Have a clear structure with main sections and subsections\n2. Include chapter importance annotations using [importance: X.X] format (0.5-2.0)\n3. Be logical and well-organized\n4. Cover all key aspects of the research topic\n\nFormat the outline with proper markdown structure."
    
    def _get_generate_chapter_prompt(self):
        """获取章节生成prompt"""
        return "Based on the research outline and gathered information, write a detailed chapter for the following section: {}\n\nRequirements:\n1. Be comprehensive and well-researched\n2. Use proper citations for sources\n3. Maintain academic writing style\n4. Be objective and analytical\n5. Include relevant data and examples\n6. Write in clear, professional language"

    def choose_agent(self, query):
        """根据查询选择合适的Agent角色"""
        prompt = self.agent_role_prompt
        try:
            # 通过Config接口获取智能模型配置
            model_config = self.api_llm.get_model_config("smart")
            
            response = self.api_llm.send_chat_completion_request(
                messages=[{"role": "user", "content": prompt}],
                model=model_config['model'],
                temperature=model_config['temperature'],
            )
            # send_chat_completion_request 返回字符串，我们将其作为 role
            role = response
            agent = "You are an AI critical thinker research assistant."
            return agent, role
        except Exception as e:
            log.warning(f"选择Agent失败，使用默认Agent: {e}")
            # 返回默认的Agent
            default_agent = "You are an AI critical thinker research assistant. Your sole purpose is to write well written, critically acclaimed, objective and structured reports on given text."
            default_role = default_agent
            return default_agent, default_role

    def get_sub_queries(self, query):
        """将主查询分解为子查询"""
        prompt = self.sub_query_prompt.replace("{query}", query)
        try:
            # 通过Config接口获取快速模型配置
            model_config = self.api_llm.get_model_config("fast")
            
            response = self.api_llm.send_chat_completion_request(
                messages=[{"role": "user", "content": prompt}],
                model=model_config['model'],
                temperature=model_config['temperature'],
            )
            
            # 将响应解析为子查询列表
            sub_queries = []
            lines = response.strip().split('\n')
            for line in lines:
                line = line.strip()
                # 移除编号前缀 (如 "1. ", "2. " 等)
                if line and (line[0].isdigit() or line.startswith('-') or line.startswith('*')):
                    # 找到第一个空格或点后的内容
                    if '. ' in line:
                        line = line.split('. ', 1)[1]
                    elif '- ' in line:
                        line = line.split('- ', 1)[1]
                    elif '* ' in line:
                        line = line.split('* ', 1)[1]
                
                if line:
                    sub_queries.append(line)
            
            # 如果没有解析出有效的子查询，返回整个响应作为单个查询
            if not sub_queries:
                sub_queries = [response]
            
            return sub_queries
        except Exception as e:
            log.warning(f"获取子查询失败，使用简单分解: {e}")
            # 返回简单的查询分解
            return [query]

    def generate_report(self, query, context, agent_role_prompt, report_type, websocket=None):
        generate_prompt = get_report_by_type(report_type)
        report = ""
        try:
            log.info(f"ask llm to generate_report for '{query}'")
            # 通过Config接口获取智能模型配置
            model_config = self.api_llm.get_model_config("smart")
            
            report = self.api_llm.send_chat_completion_request(
                model=model_config['model'],
                messages=[
                    {"role": "system", "content": f"{agent_role_prompt}"},
                    {"role": "user", "content": f"{generate_prompt(query, context, self.cfg.report_format, self.cfg.total_words)}"}],
                temperature=model_config['temperature'],
                llm_provider=self.cfg.llm_provider,
                stream=True,
                websocket=websocket
            )
        except Exception as e:
            print(f"{Fore.RED}Error in generate_report: {e}{Style.RESET_ALL}")

        return report

    def generate_outline(self, query, agent_role_prompt, context="", websocket=None, word_manager=None):
        if self.cfg.mock_llm:
            return self.mock_llm.generate_outline(query, agent_role_prompt)
        outline = ""
        try:
            outline_prompt = generate_outline_prompt(query, context)
            # 如果有字数管理器，更新提示包含字数要求
            if word_manager:
                outline_prompt = word_manager.update_outline_prompt(outline_prompt)
            
            log.info(f"ask llm to generate_outline for '{query}'")
            
            # 通过Config接口获取智能模型配置
            model_config = self.api_llm.get_model_config("smart")
            
            outline = self.api_llm.send_chat_completion_request(
                model=model_config['model'],
                messages=[
                    {"role": "system", "content": f"{agent_role_prompt}"},
                    {"role": "user", "content": f"{outline_prompt}"}],
                temperature=model_config['temperature'],
                llm_provider=self.cfg.llm_provider,
                stream=True,
                websocket=websocket
            )
        except Exception as e:
            log.error(f"Error in generate_outline: {e}")

        return outline

    def generate_chapter(self, chapter, query, agent_role_prompt, context="", websocket=None, word_manager=None, chapter_words=None):
        content = ""
        try:
            log.info(f"ask llm to generate_chapter for '{chapter}'")
            chapter_prompt = generate_chapter_prompt(chapter, query, context, self.cfg.total_words)
            
            # 如果有字数管理器和章节字数分配，更新提示
            if word_manager and chapter_words:
                chapter_prompt = word_manager.update_chapter_prompt(chapter_prompt, chapter, chapter_words)
                # 记录字数分配信息，确保正确传递
                chapter_info = chapter_words.get(chapter, {})
                target_words = chapter_info.get('target', 0)
                importance = chapter_info.get('importance', 1.0)
                log.info(f"章节 '{chapter}' 字数分配: 目标{target_words}字, 重要性{importance:.1f}")
            
            # 通过Config接口获取快速模型配置
            model_config = self.api_llm.get_model_config("fast")
            
            content = self.api_llm.send_chat_completion_request(
                model=model_config['model'],
                messages=[
                    {"role": "system", "content": f"{agent_role_prompt}"},
                    {"role": "user", "content": f"{chapter_prompt}"}],
                temperature=model_config['temperature'],
                llm_provider=self.cfg.llm_provider,
                stream=True,
                websocket=websocket
            )
        except Exception as e:
            log.error(f"Error in generate_chapter: {e}")

        return content

    def get_token_stats(self):
        """获取token使用统计"""
        return self.api_llm.get_token_stats()

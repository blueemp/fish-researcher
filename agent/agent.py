import os
from config import Config
from llm import LLM
from memory import Memory
from tools import Tool
from collections import OrderedDict
from utils.logs import log, get_cur_timestamp
from utils.util import write_report_to_file
from utils.report_word_manager import ReportWordManager
from colorama import Fore, Style

# 导出cur_timestamp
cur_timestamp = get_cur_timestamp

# 尝试导入markdown_to_json，如果没有则使用简单的替代方案
try:
    from markdown_to_json import dictify
except ImportError:
    def dictify(markdown_text):
        """简单的markdown解析替代方案"""
        return {"content": markdown_text}


class Agent:
    """
    Insight Researcher
    """

    def __init__(self, query, report_type, config=None):
        """
        Initializes the Agent
        Args:
            query (str): The query to research
            report_type (str): The type of report to generate
            config (Config, optional): Pre-initialized config to avoid重复连接检查
        """
        self.query = query
        self.report_type = report_type
        self.agent = None
        self.role = None
        # 使用传入的配置或创建新配置（避免重复连接检查）
        self.cfg = config if config is not None else Config()
        # 生成任务ID
        from utils.util import cur_timestamp
        self.task_id = cur_timestamp()
        self.memory = Memory(self.cfg, self.task_id)
        self.tool = Tool(self.cfg, self.memory)
        self.llm = LLM(self.cfg, self.memory)
        # 初始化字数管理器
        self.word_manager = ReportWordManager(self.cfg.total_words, report_type)

    def run(self):
        """
        Runs the Insight Researcher
        Returns:
            Report
        """
        if self.report_type not in ['outline_report', 'full_report']:
            raise ValueError(
                f"unsupported report_type: {self.report_type}, report_type must be one of ['outline_report', 'full_report']")

        task_id = cur_timestamp
        
        # 研究开始
        print(f"\n🚀 {Fore.CYAN}Fish Researcher 智能研究助手{Style.RESET_ALL}")
        print(f"=" * 60)
        print(f"📋 {Fore.YELLOW}研究任务:{Style.RESET_ALL} {self.query}")
        print(f"📄 {Fore.YELLOW}报告类型:{Style.RESET_ALL} {self.report_type}")
        print(f"🎯 {Fore.YELLOW}目标字数:{Style.RESET_ALL} {self.cfg.total_words} 字")
        print(f"🤖 {Fore.YELLOW}AI模型:{Style.RESET_ALL} {self.cfg.llm_provider.upper()}")
        print(f"=" * 60)
        
        # Generate Agent
        print(f"\n🧠 {Fore.BLUE}正在选择合适的研究专家角色...{Style.RESET_ALL}")
        self.agent, self.role = self.llm.choose_agent(self.query)
        print(f"👤 {Fore.GREEN}已选择研究专家:{Style.RESET_ALL}")
        print(f"   {self.role}")

        # 生成大纲
        outline = self.generate_outline()
        log.debug(f"Finished writing outline...\n{outline}")
        
        if self.report_type == "outline_report":
            print(f"\n📄 {Fore.GREEN}大纲报告生成完成!{Style.RESET_ALL}")
            file_paths = write_report_to_file(self.task_id, outline, self.query)
            print(f"💾 报告已保存到:")
            print(f"   📄 {file_paths['md_path']}")
            print(f"   🌐 {file_paths['html_path']}")
            if os.path.exists(file_paths['pdf_path']):
                print(f"   📋 {file_paths['pdf_path']}")
            return outline
        
        # 生成完整报告
        print(f"\n📝 {Fore.CYAN}开始生成完整研究报告...{Style.RESET_ALL}")
        # 计算章节字数分配
        chapter_words = self.word_manager.calculate_chapter_words(outline)
        
        # 验证字数分配
        validation_result = self.word_manager.validate_word_allocation(chapter_words)
        if not validation_result["valid"]:
            log.warning(f"字数分配验证发现问题: {validation_result['warnings']}")
        else:
            log.info("字数分配验证通过")
        
        # 显示章节字数分配规划
        print(f"\n📊 {Fore.YELLOW}章节字数分配规划:{Style.RESET_ALL}")
        print(f"   📋 大纲字数: {self.word_manager.outline_max_words} 字 ({self.word_manager.outline_max_words/self.cfg.total_words*100:.0f}%)")
        print(f"   📝 章节总字数: {self.cfg.total_words - self.word_manager.outline_max_words} 字 ({(self.cfg.total_words - self.word_manager.outline_max_words)/self.cfg.total_words*100:.0f}%)")
        print(f"\n📚 {Fore.CYAN}各章节详细分配:{Style.RESET_ALL}")
        
        # 按重要性排序显示章节
        sorted_chapters = sorted(chapter_words.items(), key=lambda x: x[1]['importance'], reverse=True)
        for i, (chapter, info) in enumerate(sorted_chapters, 1):
            importance = info['importance']
            target = info['target']
            min_words = info['min']
            max_words = info['max']
            
            # 根据重要性显示不同颜色
            if importance >= 1.8:
                importance_color = Fore.RED
                importance_desc = "关键"
            elif importance >= 1.3:
                importance_color = Fore.YELLOW
                importance_desc = "重要"
            elif importance >= 0.8:
                importance_color = Fore.GREEN
                importance_desc = "标准"
            else:
                importance_color = Fore.BLUE
                importance_desc = "辅助"
            
            print(f"   {i}. {importance_color}•{Style.RESET_ALL} {chapter[:60]}{'...' if len(chapter) > 60 else ''}")
            print(f"      {importance_color}[{importance_desc}]{Style.RESET_ALL} 重要性: {importance:.1f} | 目标: {target}字 | 范围: {min_words}-{max_words}字")
        
        report = self.generate_report(outline, chapter_words)
        log.debug("Finished writing full report...\n{}".format(report))
        
        # 保存报告并获取文件路径
        file_paths = write_report_to_file(self.task_id, report, self.query)
        
        print(f"\n🎉 {Fore.GREEN}研究报告生成完成!{Style.RESET_ALL}")
        print(f"💾 报告已保存到:")
        print(f"   📄 {file_paths['md_path']}")
        print(f"   🌐 {file_paths['html_path']}")
        if os.path.exists(file_paths['pdf_path']):
            print(f"   📋 {file_paths['pdf_path']}")
        
        return report

    def generate_outline(self):
        """
        generate outline
        Returns: outline
        """
        # Generate sub-queries
        print(f"\n🧠 {Fore.CYAN}正在分析研究主题并生成子查询...{Style.RESET_ALL}")
        sub_queries = self.llm.get_sub_queries(self.query)
        print(f"📋 {Fore.YELLOW}将基于以下 {len(sub_queries)} 个子查询进行研究:{Style.RESET_ALL}")
        for i, sub_query in enumerate(sub_queries, 1):
            print(f"   {i}. {sub_query}")
        
        context = []
        # Run Sub-Queries
        for i, sub_query in enumerate(sub_queries, 1):
            print(f"\n🔎 {Fore.BLUE}[{i}/{len(sub_queries)}] 正在研究: {sub_query}{Style.RESET_ALL}")
            scraped_sites = self.tool.scrape_sites_by_query(sub_query)
            print(f"📊 {Fore.GREEN}找到 {len(scraped_sites)} 个相关资源{Style.RESET_ALL}")
            similar_contents = self.memory.get_similar_content_by_query(sub_query, scraped_sites)
            context.append(similar_contents)
        
        print(f"\n✍️ {Fore.MAGENTA}正在生成研究报告大纲...{Style.RESET_ALL}")
        print(f"📝 {Fore.CYAN}研究主题: {self.query}{Style.RESET_ALL}")
        context_str = "\n".join(context)
        outline = self.llm.generate_outline(query=self.query, agent_role_prompt=self.role, context=context_str, word_manager=self.word_manager)
        
        # 显示token使用统计
        token_stats = self.llm.get_token_stats()
        print(f"\n📊 {Fore.YELLOW}大纲生成完成! Token使用统计:{Style.RESET_ALL}")
        print(f"   总Token数: {token_stats.get('total_tokens', 0)}")
        print(f"   API调用次数: {token_stats.get('api_calls', 0)}")
        
        return outline

    def generate_report(self, outline, chapter_words):
        """
        generate full report based on the outline
        Args:
            outline: Markdown formatted outline generated before
            chapter_words: 章节字数分配

        Returns: full long report
        """
        leaf_chapters = self._get_outline_leaves(outline)
        report = outline
        
        print(f"\n📚 {Fore.CYAN}开始生成完整报告 - 共 {len(leaf_chapters)} 个章节{Style.RESET_ALL}")
        print(f"📊 {Fore.YELLOW}目标字数分配:{Style.RESET_ALL}")
        
        # 显示字数分配信息
        for chapter, query in list(leaf_chapters.items())[:5]:  # 只显示前5个
            words = chapter_words.get(chapter, 0)
            print(f"   {Fore.GREEN}•{Style.RESET_ALL} {chapter[:50]}{'...' if len(chapter) > 50 else ''}: {words}字")
        if len(leaf_chapters) > 5:
            print(f"   ... 还有 {len(leaf_chapters) - 5} 个章节")
        
        for i, (chapter, query) in enumerate(leaf_chapters.items(), 1):
            print(f"\n🔎 {Fore.BLUE}[{i}/{len(leaf_chapters)}] 正在生成章节: {chapter}{Style.RESET_ALL}")
            print(f"📝 {Fore.CYAN}研究查询: {query}{Style.RESET_ALL}")
            
            # 研究阶段
            print(f"🔍 {Fore.YELLOW}正在收集相关资料...{Style.RESET_ALL}")
            self.tool.scrape_sites_by_query(query)
            context = self.memory.retrieve_memory(query)
            
            # 写作阶段 - 改进章节匹配逻辑
            chapter_info = self._find_chapter_word_allocation(chapter, chapter_words)
            allocated_words = chapter_info.get('target', 0)
            min_words = chapter_info.get('min', 0)
            max_words = chapter_info.get('max', 0)
            importance = chapter_info.get('importance', 1.0)
            
            # 根据重要性显示不同颜色
            if importance >= 1.8:
                importance_color = Fore.RED
                importance_desc = "关键章节"
            elif importance >= 1.3:
                importance_color = Fore.YELLOW
                importance_desc = "重要章节"
            elif importance >= 0.8:
                importance_color = Fore.GREEN
                importance_desc = "标准章节"
            else:
                importance_color = Fore.BLUE
                importance_desc = "辅助章节"
            
            print(f"✍️ {Fore.MAGENTA}正在撰写{importance_color}{importance_desc}{Style.RESET_ALL} (目标: {allocated_words}字, 范围: {min_words}-{max_words}字, 重要性: {importance:.1f})...{Style.RESET_ALL}")
            
            chapter_content = self.llm.generate_chapter(
                chapter=chapter, 
                query=query, 
                agent_role_prompt=self.role,
                context=context,
                word_manager=self.word_manager,
                chapter_words=chapter_words
            )
            
            # 更新报告
            report = report.replace(query, chapter_content)
            
            # 章节完成提示
            actual_words = len(chapter_content)
            # 检查字数是否符合要求
            if actual_words >= min_words and actual_words <= max_words:
                status_color = Fore.GREEN
                status_desc = "符合要求"
            elif actual_words < min_words:
                status_color = Fore.YELLOW
                status_desc = "略少"
            else:
                status_color = Fore.YELLOW
                status_desc = "略多"
            
            print(f"✅ {Fore.GREEN}章节 {i} 完成!{Style.RESET_ALL} 实际字数: {actual_words}字 | 目标: {allocated_words}字 | 状态: {status_color}{status_desc}{Style.RESET_ALL}")
        
        # 最终统计
        final_stats = self.llm.get_token_stats()
        print(f"\n🎉 {Fore.GREEN}完整报告生成完成!{Style.RESET_ALL}")
        print(f"📊 {Fore.YELLOW}最终Token使用统计:{Style.RESET_ALL}")
        print(f"   总Token数: {final_stats.get('total_tokens', 0)}")
        print(f"   API调用次数: {final_stats.get('api_calls', 0)}")
        print(f"   报告总字数: {len(report)} 字符")
        
        return report

    def _get_leaf_key_values(self, json_obj, current_path='', result=None):
        if result is None:
            result = OrderedDict()

        if isinstance(json_obj, dict):
            for key, value in json_obj.items():
                new_path = f"{current_path} - {key}" if current_path else key
                self._get_leaf_key_values(value, new_path, result)
        elif isinstance(json_obj, list):
            for index, item in enumerate(json_obj):
                new_path = f"{current_path}[{index}]"
                self._get_leaf_key_values(item, new_path, result)
        else:
            # 当前节点既不是字典也不是列表，因此是叶子节点
            result[current_path] = json_obj

        return result

    def _find_chapter_word_allocation(self, chapter_key: str, chapter_words: dict):
        """
        查找章节对应的字数分配，处理标题格式不匹配问题
        Args:
            chapter_key: 从大纲解析的章节key
            chapter_words: 章节字数分配字典
        Returns:
            dict: 章节字数分配信息
        """
        import re
        
        # 首先尝试直接匹配
        if chapter_key in chapter_words:
            return chapter_words[chapter_key]
        
        # 从chapter_key中提取章节号和标题
        # 格式："主标题 - 章节号. 章节标题 [importance: X.X]"
        # 提取章节号（如"1.1", "2.3"等）
        section_match = re.search(r'(\d+\.\d+)', chapter_key)
        if not section_match:
            log.warning(f"无法从章节key中提取章节号: '{chapter_key}'")
            return self._get_default_allocation()
        
        section_number = section_match.group(1)
        log.debug(f"提取到章节号: {section_number}")
        
        # 在chapter_words中查找匹配的章节
        for allocated_chapter, info in chapter_words.items():
            # 检查是否包含相同的章节号
            if section_number in allocated_chapter:
                log.info(f"章节匹配成功: '{chapter_key}' -> '{allocated_chapter}' (章节号: {section_number})")
                return info
        
        # 如果章节号匹配失败，尝试标题内容匹配
        # 提取章节标题的核心内容
        title_match = re.search(r'\d+\.\d+\s+(.+?)(?:\s*\[importance:|$)', chapter_key)
        if title_match:
            core_title = title_match.group(1).strip()
            log.debug(f"提取到章节标题: '{core_title}'")
            
            for allocated_chapter, info in chapter_words.items():
                # 检查标题内容是否匹配
                allocated_title_match = re.search(r'\d+\.\d+\s+(.+?)(?:\s*\[importance:|$)', allocated_chapter)
                if allocated_title_match:
                    allocated_core_title = allocated_title_match.group(1).strip()
                    
                    # 计算标题相似度
                    if self._calculate_similarity(core_title, allocated_core_title) > 0.6:
                        log.info(f"章节标题匹配成功: '{chapter_key}' -> '{allocated_chapter}'")
                        return info
        
        # 最后尝试关键词匹配
        words_in_chapter = set(re.findall(r'[\u4e00-\u9fff]+', chapter_key))  # 提取中文词汇
        best_match = None
        best_score = 0
        
        for allocated_chapter, info in chapter_words.items():
            words_in_allocated = set(re.findall(r'[\u4e00-\u9fff]+', allocated_chapter))
            # 计算词汇重叠度
            overlap = len(words_in_chapter & words_in_allocated)
            if len(words_in_chapter) > 0:
                score = overlap / len(words_in_chapter)
                
                if score > best_score and score > 0.4:  # 至少40%重叠
                    best_score = score
                    best_match = info
        
        if best_match:
            log.warning(f"章节关键词匹配: '{chapter_key}' -> 重叠度{best_score:.2f}")
            return best_match
        
        # 如果都失败了，返回默认值并记录警告
        log.warning(f"章节字数分配匹配失败: '{chapter_key}'，使用默认值")
        return self._get_default_allocation()
    
    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """计算两个字符串的相似度"""
        words1 = set(str1.lower().split())
        words2 = set(str2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return intersection / union if union > 0 else 0.0
    
    def _get_default_allocation(self) -> dict:
        """获取默认的字数分配"""
        return {
            'target': 1000,
            'min': 500,
            'max': 1500,
            'importance': 1.0,
            'weight': 1.0
        }

    def _get_outline_leaves(self, markdown_outline):
        outline_dict = dictify(markdown_outline)
        return self._get_leaf_key_values(outline_dict)

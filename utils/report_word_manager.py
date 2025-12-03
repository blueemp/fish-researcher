"""
报告字数管理器
处理不同报告类型的字数分配逻辑
"""
import re
from utils.logs import log


class ReportWordManager:
    """报告字数管理器"""
    
    def __init__(self, total_words: int, report_type: str = "full_report"):
        self.total_words = total_words
        self.report_type = report_type
        self.outline_max_words = min(1500, int(total_words * 0.1))
        
    def get_outline_words(self):
        """获取大纲字数限制"""
        if self.report_type == "outline_report":
            # outline报告的总字数就是大纲字数
            return self.total_words
        else:
            # full_report中大纲占10%且不超过1500字
            return self.outline_max_words
    
    def calculate_chapter_words(self, outline_content: str):
        """
        根据大纲计算各章节的智能字数分配
        Args:
            outline_content: 大纲内容
        Returns:
            dict: 章节名称到字数的映射
        """
        if self.report_type == "outline_report":
            return {}
        
        # 解析大纲结构
        outline_structure = self._parse_outline_structure(outline_content)
        if not outline_structure['chapters']:
            return {}
        
        # 计算剩余字数（总字数减去大纲字数）
        remaining_words = self.total_words - self.outline_max_words
        
        # 智能分配字数
        chapter_words = self._intelligent_word_allocation(outline_structure, remaining_words)
        
        total_allocated = sum(info['target'] for info in chapter_words.values())
        log.info(f"智能字数分配: 大纲{self.outline_max_words}字, {len(chapter_words)}个章节共{total_allocated}字")
        return chapter_words
    
    def _parse_outline_structure(self, outline_content: str):
        """
        解析大纲的完整结构，包括层级关系和重要性
        Args:
            outline_content: 大纲内容
        Returns:
            dict: 包含章节、层级信息和重要性的大纲结构
        """
        structure = {
            'chapters': [],
            'hierarchy': {},
            'levels': {},
            'importance': {}  # 新增：章节重要性映射
        }
        
        lines = outline_content.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if line.startswith('#'):
                # 确定标题级别
                level = len(line) - len(line.lstrip('#'))
                title = line.lstrip('#').strip()
                
                if level == 1:  # 一级标题
                    current_section = title
                    structure['hierarchy'][title] = []
                elif level == 2:  # 二级标题
                    if current_section:
                        structure['hierarchy'][current_section].append(title)
                elif level == 3:  # 三级标题（章节）
                    # 解析章节标题和重要性
                    chapter_title, importance = self._parse_chapter_with_importance(line)
                    
                    structure['chapters'].append(chapter_title)
                    structure['levels'][chapter_title] = {
                        'level': level,
                        'section': current_section,
                        'subsection': structure['hierarchy'].get(current_section, [])[-1] if current_section else None
                    }
                    structure['importance'][chapter_title] = importance
        
        return structure
    
    def _intelligent_word_allocation(self, outline_structure: dict, remaining_words: int):
        """
        基于大纲结构和LLM标注的重要性进行智能字数分配
        Args:
            outline_structure: 大纲结构
            remaining_words: 剩余可分配字数
        Returns:
            dict: 章节字数分配
        """
        chapters = outline_structure['chapters']
        if not chapters:
            return {}
        
        # 获取LLM标注的重要性，如果没有则使用计算权重
        importance_map = outline_structure.get('importance', {})
        
        # 检查是否有LLM标注的重要性
        has_llm_importance = any(importance != 1.0 for importance in importance_map.values())
        
        if has_llm_importance:
            # 使用LLM标注的重要性进行分配
            chapter_weights = importance_map
            log.info("使用LLM标注的章节重要性进行字数分配")
        else:
            # 回退到计算权重
            chapter_weights = self._calculate_chapter_weights(outline_structure)
            log.info("使用计算的章节权重进行字数分配")
        
        # 精确的字数分配算法
        chapter_words = self._precise_word_allocation(chapters, chapter_weights, remaining_words, importance_map)
        
        return chapter_words
    
    def _precise_word_allocation(self, chapters: list, chapter_weights: dict, remaining_words: int, importance_map: dict):
        """
        精确的字数分配算法，确保总和等于剩余字数
        Args:
            chapters: 章节列表
            chapter_weights: 章节权重
            remaining_words: 剩余可分配字数
            importance_map: 重要性映射
        Returns:
            dict: 章节字数分配
        """
        # 计算基础权重总和
        total_weight = sum(chapter_weights.values())
        
        # 初始分配
        initial_allocation = {}
        total_allocated = 0
        
        for chapter in chapters:
            weight = chapter_weights.get(chapter, 1.0)
            # 基于权重的初始分配
            target_words = int((weight / total_weight) * remaining_words)
            
            # 根据重要性调整最小和最大字数
            importance = importance_map.get(chapter, 1.0)
            
            # 动态调整最小/最大字数范围
            if importance >= 1.8:  # 关键章节
                min_words = max(500, int(target_words * 0.8))
                max_words = int(target_words * 1.4)
            elif importance >= 1.3:  # 重要章节
                min_words = max(400, int(target_words * 0.75))
                max_words = int(target_words * 1.3)
            elif importance >= 0.8:  # 标准章节
                min_words = max(300, int(target_words * 0.7))
                max_words = int(target_words * 1.2)
            else:  # 辅助章节
                min_words = max(200, int(target_words * 0.6))
                max_words = int(target_words * 1.1)
            
            initial_allocation[chapter] = {
                'target': target_words,
                'min': min_words,
                'max': max_words,
                'weight': weight,
                'importance': importance
            }
            total_allocated += target_words
        
        # 调整分配以确保总和正确
        chapter_words = self._adjust_allocation_balance(initial_allocation, remaining_words)
        
        # 记录分配统计
        final_total = sum(info['target'] for info in chapter_words.values())
        log.info(f"字数分配完成: {len(chapters)}个章节，总目标{final_total}字，剩余字数{remaining_words}")
        
        return chapter_words
    
    def _adjust_allocation_balance(self, allocation: dict, target_total: int):
        """
        调整分配平衡，确保总和等于目标字数
        Args:
            allocation: 初始分配
            target_total: 目标总字数
        Returns:
            dict: 调整后的分配
        """
        current_total = sum(info['target'] for info in allocation.values())
        difference = target_total - current_total
        
        if abs(difference) == 0:
            return allocation
        
        # 按重要性排序章节
        sorted_chapters = sorted(
            allocation.items(),
            key=lambda x: x[1]['importance'],
            reverse=True
        )
        
        # 分配差值
        if difference > 0:  # 需要增加字数
            for chapter, info in sorted_chapters:
                if difference <= 0:
                    break
                # 检查是否可以增加
                can_add = info['max'] - info['target']
                if can_add > 0:
                    add_amount = min(can_add, difference)
                    allocation[chapter]['target'] += add_amount
                    difference -= add_amount
        else:  # 需要减少字数
            difference = -difference
            for chapter, info in reversed(sorted_chapters):
                if difference <= 0:
                    break
                # 检查是否可以减少
                can_subtract = info['target'] - info['min']
                if can_subtract > 0:
                    subtract_amount = min(can_subtract, difference)
                    allocation[chapter]['target'] -= subtract_amount
                    difference -= subtract_amount
        
        return allocation
    
    def _calculate_chapter_weights(self, outline_structure: dict):
        """
        根据章节在大纲中的位置和内容计算权重
        Args:
            outline_structure: 大纲结构
        Returns:
            dict: 章节权重映射
        """
        chapters = outline_structure['chapters']
        levels = outline_structure['levels']
        weights = {}
        
        # 基础权重
        base_weight = 1.0
        
        # 根据章节位置调整权重
        for i, chapter in enumerate(chapters):
            weight = base_weight
            
            # 章节位置权重：开头和结尾的章节权重稍高
            if i == 0 or i == len(chapters) - 1:
                weight *= 1.2
            
            # 根据章节内容关键词调整权重
            chapter_lower = chapter.lower()
            if any(keyword in chapter_lower for keyword in ['分析', 'analysis', '研究', 'research']):
                weight *= 1.1
            elif any(keyword in chapter_lower for keyword in ['总结', 'summary', '结论', 'conclusion']):
                weight *= 1.3
            elif any(keyword in chapter_lower for keyword in ['介绍', 'introduction', '概述', 'overview']):
                weight *= 0.9
            
            weights[chapter] = weight
        
        return weights
    
    def _parse_outline_chapters(self, outline_content: str):
        """
        解析大纲中的章节（保持向后兼容）
        Args:
            outline_content: 大纲内容
        Returns:
            list: 章节标题列表
        """
        structure = self._parse_outline_structure(outline_content)
        return structure['chapters']
    
    def _parse_chapter_with_importance(self, line: str):
        """
        解析带有重要性标注的章节行
        Args:
            line: 章节行内容
        Returns:
            tuple: (章节标题, 重要性值)
        """
        # 匹配重要性标注 [importance: X.X]
        importance_pattern = r'\[importance:\s*(\d+\.?\d*)\]'
        importance_match = re.search(importance_pattern, line)
        
        # 提取重要性值
        importance = 1.0  # 默认重要性
        if importance_match:
            try:
                importance = float(importance_match.group(1))
                # 限制重要性范围在0.5-2.0之间
                importance = max(0.5, min(2.0, importance))
            except ValueError:
                importance = 1.0
        
        # 移除重要性标注，获取纯章节标题
        chapter_title = re.sub(importance_pattern, '', line).strip()
        
        # 提取章节标题（去掉后面的英文描述）
        if '\n' in chapter_title:
            chapter_title = chapter_title.split('\n')[0]
        
        return chapter_title, importance
    
    def get_chapter_prompt_words(self, chapter_title: str, chapter_words: dict):
        """
        为特定章节生成字数提示
        Args:
            chapter_title: 章节标题
            chapter_words: 章节字数分配
        Returns:
            str: 字数提示文本
        """
        if chapter_title not in chapter_words:
            return f"最少500字"
        
        word_info = chapter_words[chapter_title]
        return f"建议{word_info['target']}字（范围：{word_info['min']}-{word_info['max']}字）"
    
    def update_outline_prompt(self, base_prompt: str):
        """
        更新大纲生成提示，包含字数要求
        Args:
            base_prompt: 基础提示
        Returns:
            str: 更新后的提示
        """
        outline_words = self.get_outline_words()
        
        if self.report_type == "outline_report":
            word_instruction = f"大纲报告应该包含至少{outline_words}字的详细内容。"
        else:
            remaining_words = self.total_words - outline_words
            word_instruction = f"大纲字数控制原则：\n" \
                             f"- 大纲部分应控制在{outline_words}字左右（占总字数的约{outline_words/self.total_words*100:.0f}%）\n" \
                             f"- 剩余{remaining_words}字将根据章节重要性标注动态分配给各章节\n" \
                             f"- 请合理使用重要性标注[importance: X.X]来指导后续字数分配\n" \
                             f"- 重要性2.0章节将获得最多字数，0.5章节获得最少字数"
        
        return f"{base_prompt}\n\n{word_instruction}"
    
    def update_chapter_prompt(self, base_prompt: str, chapter_title: str, chapter_words: dict):
        """
        更新章节生成提示，包含字数要求
        Args:
            base_prompt: 基础提示
            chapter_title: 章节标题
            chapter_words: 章节字数分配
        Returns:
            str: 更新后的提示
        """
        if chapter_title not in chapter_words:
            return base_prompt
        
        word_info = chapter_words[chapter_title]
        importance = word_info.get('importance', 1.0)
        
        # 根据重要性调整字数描述
        if importance >= 1.8:
            priority_desc = "（关键章节，需要详细深入分析）"
        elif importance >= 1.3:
            priority_desc = "（重要章节，需要充分展开）"
        elif importance >= 0.8:
            priority_desc = "（标准章节，需要适当阐述）"
        else:
            priority_desc = "（辅助章节，需要简要说明）"
        
        word_instruction = f"本章内容应包含{word_info['target']}字左右，严格控制在{word_info['min']}-{word_info['max']}字范围内{priority_desc}。"
        
        # 查找并替换字数相关的要求
        # 首先尝试替换"a minimum of X words"
        updated_prompt = re.sub(
            r'a minimum of \d+ words',
            word_instruction,
            base_prompt,
            flags=re.IGNORECASE
        )
        
        # 如果没有找到，尝试替换中文的"最少X字"
        if updated_prompt == base_prompt:
            updated_prompt = re.sub(
                r'最少\d+字',
                word_instruction,
                base_prompt
            )
        
        # 如果还是没有找到，在提示末尾添加字数要求
        if updated_prompt == base_prompt:
            updated_prompt = base_prompt + f"\n\n{word_instruction}"
        
        # 添加质量控制说明
        quality_instruction = f"\n\n质量控制要求：\n" \
                             f"- 字数严格控制在{word_info['min']}-{word_info['max']}字之间\n" \
                             f"- 内容必须与'{chapter_title}'高度相关\n" \
                             f"- 重要性等级：{importance}，请据此调整内容深度和广度\n" \
                             f"- 避免空洞的套话，提供具体的事实、数据和分析"
        
        updated_prompt += quality_instruction
        
        return updated_prompt
    
    def validate_word_allocation(self, chapter_words: dict):
        """
        验证字数分配的准确性和合理性
        Args:
            chapter_words: 章节字数分配
        Returns:
            dict: 验证结果
        """
        if not chapter_words:
            return {"valid": False, "error": "章节字数分配为空"}
        
        total_target = sum(info['target'] for info in chapter_words.values())
        total_min = sum(info['min'] for info in chapter_words.values())
        total_max = sum(info['max'] for info in chapter_words.values())
        expected_total = self.total_words - self.outline_max_words
        
        validation_result = {
            "valid": True,
            "total_target": total_target,
            "total_min": total_min,
            "total_max": total_max,
            "expected_total": expected_total,
            "difference": abs(total_target - expected_total),
            "chapters_count": len(chapter_words),
            "warnings": []
        }
        
        # 检查总字数偏差
        if validation_result["difference"] > expected_total * 0.05:  # 超过5%偏差
            validation_result["warnings"].append(f"总字数偏差较大: {validation_result['difference']}字")
        
        # 检查章节字数范围
        for chapter, info in chapter_words.items():
            if info['target'] < info['min'] or info['target'] > info['max']:
                validation_result["warnings"].append(f"章节'{chapter}'字数超出范围")
        
        # 检查重要性分布
        importance_values = [info['importance'] for info in chapter_words.values()]
        high_importance = sum(1 for imp in importance_values if imp >= 1.5)
        low_importance = sum(1 for imp in importance_values if imp < 0.8)
        
        if high_importance == 0:
            validation_result["warnings"].append("没有高重要性章节，可能影响报告重点")
        
        if low_importance == len(chapter_words):
            validation_result["warnings"].append("所有章节都是低重要性，可能影响报告深度")
        
        if validation_result["warnings"]:
            validation_result["valid"] = False
        
        return validation_result
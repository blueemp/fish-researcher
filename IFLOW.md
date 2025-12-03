# Fish Researcher 项目文档

## 项目概述

Fish Researcher 是基于大语言模型的智能研究报告生成系统，支持多LLM提供商、智能字数分配和流式输出。已完成配置分工固化、流式输出优化、温度参数管理、Searx搜索集成、自动化测试框架、PDF报告生成和精确字数控制系统。

## 核心技术栈

- **Python 3.8+** - 主要编程语言
- **OpenAI API/Ollama** - 大语言模型支持
- **FAISS** - 向量数据库语义搜索
- **Colorama** - 终端彩色流式输出
- **Requests** - HTTP客户端
- **Pydantic** - 数据验证管理
- **LangChain** - LLM应用框架（可选依赖）
- **Playwright** - 网页抓取支持
- **Selenium** - 浏览器自动化
- **BeautifulSoup4** - HTML解析
- **FAISS-CPU** - 向量数据库
- **Markdown** - 报告格式化
- **Loguru** - 高级日志系统
- **Tenacity** - 重试机制
- **Tiktoken** - Token计数
- **PyYAML** - YAML配置支持
- **WeasyPrint** - PDF生成引擎
- **PDFKit** - 备用PDF生成工具

## 项目架构

### 核心模块
1. **Agent** - 研究流程协调器
2. **Config** - 配置管理和验证
3. **LLM** - 统一模型接口层
4. **Memory** - 向量化内容管理
5. **Tools** - 搜索抓取工具集

### 工作流程
```
连接检查 → 自动设置研究参数 → 配置加载 → Agent初始化 → 角色选择 → 子查询生成 → 信息收集 → 大纲生成 → 字数分配 → 报告生成 → 文件输出
```

### 新增模块
- **main_test.py** - 自动化测试框架，支持多种测试模式
- **Searx搜索集成** - 私有搜索引擎支持，包含错误重试机制
- **网页抓取工具** - 支持Playwright和Selenium双引擎
- **IPv6兼容性处理** - 自动检测和回退IPv4连接
- **配置缓存清理** - 动态重载.env配置文件

## 核心功能

### 1. 配置管理系统
- **配置验证**：自动检查base_url格式，确保以/v1结尾
- **分工固化**：config.py负责验证，openai_provider.py忠实API实现
- **错误提示**：详细的配置指导和修正建议

### 2. 流式输出优化
- **实时字符输出**：多重触发条件，避免等待换行
- **彩色界面**：进度指示、状态信息、结构化布局
- **用户体验**：连续视觉反馈，专业级交互界面

### 3. 多LLM支持
- **OpenAI兼容**：统一Chat Completions格式
- **Ollama本地**：qwen3:4b、qwen3:30b等模型
- **Mock模式**：开发测试专用

### 4. 智能字数管理
- **大纲10%原则**：大纲严格控制在总字数的10%，剩余90%动态分配
- **LLM重要性标注**：0.5-2.0范围自动标注，指导字数分配
- **精确动态分配算法**：基于重要性进行智能字数分配，确保总和准确
- **字数平衡调整**：自动调整分配偏差，确保目标字数精确达成
- **质量控制机制**：最小/最大字数范围控制，重要性等级差异化处理
- **分配验证系统**：实时验证字数分配合理性，提供优化建议
- **智能章节匹配**：通过章节号和标题相似度算法，确保字数分配正确传递
- **字数分配可视化**：大纲阶段显示详细分配规划，按重要性排序展示
- **实时监控反馈**：章节生成过程中显示字数达标状态和对比分析
- **双模式策略**：outline和full报告不同字数控制策略

### 5. 温度参数优化
- **任务分类**：快速任务(0.6-0.8)、智能任务(0.3-0.5)
- **提供商特定**：OPENAI/OLLAMA独立温度配置
- **动态切换**：运行时自动更新温度参数

### 6. 多格式报告输出
- **智能文件命名**：报告题目+生成时间的命名规则，自动清理非法字符
- **多格式支持**：同时生成Markdown、HTML和PDF三种格式
- **PDF引擎选择**：支持WeasyPrint和PDFKit两种生成引擎
- **样式优化**：PDF格式包含专业的中文字体和页面布局
- **输出目录管理**：统一的outputs目录结构，便于文件管理

## 安装运行

### 环境要求
```bash
Python 3.8+
虚拟环境（推荐）
```

### 安装步骤
```bash
git clone <repository-url>
cd fish-researcher
python -m venv venv
source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 配置文件
```

### 运行方式

#### 交互模式
```bash
python main.py
# 按提示选择：运行模式 → 报告类型 → 标题 → 字数
```

#### 自动测试模式
```bash
python main_test.py
# 自动使用预设参数：大学生创业方向研究，15000字

# 支持的测试选项
python main_test.py --test              # 运行所有测试
python main_test.py --test-basic        # 基础功能测试
python main_test.py --test-config       # 配置加载测试
python main_test.py --test-llm          # LLM连接测试
python main_test.py --test-agent        # Agent工作流测试
```

## 配置说明

### 关键配置项
```bash
# LLM提供商
LLM_PROVIDER=ollama/openai/mock

# OpenAI配置
OPENAI_API_KEY=your_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_FAST_MODEL=gpt-3.5-turbo
OPENAI_SMART_MODEL=gpt-4

# Ollama配置
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_FAST_MODEL=qwen3:4b
OLLAMA_SMART_MODEL=qwen3:30b

# 温度参数
OPENAI_FAST_TEMPERATURE=0.6
OPENAI_SMART_TEMPERATURE=0.4
OLLAMA_FAST_TEMPERATURE=0.6
OLLAMA_SMART_TEMPERATURE=0.4

# 搜索引擎配置
SEARCH_RETRIEVER=searx/tavily/google/duckduckgo/bing/serper/serpapi
SEARX_URL=http://your-searx-instance/
```

## 测试框架

### main_test.py 功能
- **自动化测试**：无需用户交互，使用预设参数
- **多级测试**：支持基础功能、配置、LLM连接、工作流测试
- **命令行参数**：灵活的测试选项控制
- **错误处理**：完整的异常捕获和日志记录
- **连接检查**：多提供商状态检测

### 测试用例
```python
def test_basic_functionality():
    """基础功能测试"""
    
def test_config_loading():
    """配置加载测试"""
    
def test_llm_connection():
    """LLM连接测试"""
    
def test_agent_workflow():
    """Agent工作流测试"""
```

## 开发指南
```

## 开发指南

### 项目结构
```
fish-researcher/
├── agent/agent.py          # 研究流程核心
├── config/config.py        # 配置管理验证
├── llm/                   # LLM接口层
├── memory/                # 向量存储
├── tools/                 # 搜索工具
├── utils/                 # 工具函数
└── main.py                # 主入口
```

### 扩展开发
1. **新LLM提供商**：继承统一接口
2. **新搜索引擎**：实现搜索接口
3. **报告格式**：修改提示词模板
4. **字数算法**：扩展管理器逻辑

## 输出说明

报告保存在 `outputs/` 目录，采用智能命名规则：
- `{报告题目}_{生成时间}.md` - Markdown格式
- `{报告题目}_{生成时间}.html` - HTML格式  
- `{报告题目}_{生成时间}.pdf` - PDF格式（推荐）

### 文件命名示例
```
大学生创业方向研究_20251203_154530.md
大学生创业方向研究_20251203_154530.html
大学生创业方向研究_20251203_154530.pdf
人工智能方向创业情况调查_20251203_180507.pdf
```

### 实际输出验证
系统已成功生成多份完整报告，包括：
- ✅ Markdown格式：便于编辑和版本控制
- ✅ HTML格式：支持网页浏览和分享
- ✅ PDF格式：专业排版，适合正式发布
- ✅ 智能命名：自动清理特殊字符，确保文件系统兼容性

### PDF生成说明
- 优先使用WeasyPrint引擎，支持中文字体和复杂布局
- 备用PDFKit引擎，需要额外安装wkhtmltopdf系统包
- 自动添加页眉页脚、目录结构和专业排版
- 包含完整的报告格式化和样式优化

## 测试支持

### 自动化测试
```bash
python main_test.py                    # 自动运行主流程
python main_test.py --test             # 运行所有测试
python main_test.py --test-basic       # 基础功能测试
python main_test.py --test-config      # 配置加载测试
python main_test.py --test-llm         # LLM连接测试
python main_test.py --test-agent       # Agent工作流测试
```

### 手动测试（已废弃）
```bash
# 以下测试文件已被main_test.py替代
# python test_basic.py          # 基础功能
# python test_complete.py        # 完整流程
# python test_config_validation.py # 配置验证
```

## 已完成优化

### ✅ 配置分工固化
- config.py：base_url格式验证和自动修正
- openai_provider.py：忠实OpenAI API实现
- 错误处理：详细配置指导和建议

### ✅ 流式输出优化
- 实时字符输出，多重触发条件
- 彩色进度指示和状态显示
- 专业级用户交互界面

### ✅ 温度参数系统
- FAST/SMART模型独立温度配置
- 任务类型智能温度分配
- 提供商特定参数支持

### ✅ 智能字数管理
- 大纲10%原则和精确字数控制
- LLM重要性标注系统(0.5-2.0)
- 基于重要性的动态字数分配算法
- 字数平衡调整和验证机制
- 双模式报告策略和质量控制

### ✅ 统一适配器架构
- OpenAI/Ollama统一接口
- 动态配置切换
- 前置连接检查

### ✅ 自动化测试框架
- main_test.py完整测试套件
- 多级测试用例覆盖
- 命令行参数控制

### ✅ Searx搜索集成
- 私有搜索引擎支持
- 502/429错误重试机制
- 指数退避算法

### ✅ IPv6兼容性修复
- 自动IPv6检测
- IPv4回退机制
- DNS缓存优化

### ✅ 配置动态重载
- 环境变量缓存清理
- .env文件强制重载
- 配置优先级修正

### ✅ 多格式报告输出
- 智能文件命名系统
- PDF生成引擎集成
- 中文字体和样式优化
- 专业排版和布局

### ✅ 精确字数控制系统
- 大纲10%原则严格执行
- 重要性驱动的动态分配
- 字数平衡自动调整
- 分配合理性验证
- 智能章节匹配算法
- 字数分配可视化系统
- 实时字数监控反馈

## 故障排除

### 常见问题
1. **配置错误**：检查base_url以/v1结尾
2. **连接失败**：验证API密钥和网络
3. **模型不可用**：检查模型名称正确性
4. **字数异常**：确保大纲包含重要性标注，检查字数分配验证结果
5. **Searx 502错误**：自动重试机制处理
6. **IPv6解析问题**：自动回退IPv4连接
7. **配置不生效**：环境变量缓存问题
8. **PDF生成失败**：检查WeasyPrint安装或尝试PDFKit替代方案
9. **文件名异常**：报告标题包含特殊字符导致清理后名称变化

### 错误处理
- 404错误：详细配置指导
- 连接超时：网络诊断建议
- 格式错误：自动修正和提示
- Searx错误：指数退避重试
- IPv6错误：自动IPv4回退
- 配置错误：缓存清理重载
- PDF错误：引擎切换和降级处理
- 字数分配错误：自动调整和警告提示
- 章节匹配失败：智能回退算法和默认值处理
- 变量作用域错误：自动检测和修复机制

### 已知问题解决方案
1. **Searx API 502 Bad Gateway**
   - 系统自动重试3次，指数退避
   - 移除langchain依赖，使用直接请求
   - 增强错误处理和日志记录

2. **IPv6地址解析错误**
   - Ollama提供商强制使用SimpleEmbeddings
   - 自动IPv6检测和IPv4回退
   - DNS缓存避免重复解析

3. **配置文件更改不生效**
   - 清除环境变量缓存
   - 强制重新加载.env文件
   - 配置优先级：.env > 系统环境变量

4. **PDF生成失败**
   - 安装WeasyPrint：`pip install weasyprint`
   - 或使用PDFKit：`pip install pdfkit`并安装wkhtmltopdf
   - 系统依赖检查和自动降级

5. **字数分配不准确**
   - 检查大纲中的重要性标注格式
   - 验证字数管理器配置
   - 查看分配验证结果日志

6. **章节匹配失败**
   - 确认大纲格式符合标准（包含章节号如1.1, 2.3）
   - 检查重要性标注格式[importance: X.X]
   - 查看章节匹配日志确认匹配算法工作状态

## 项目状态

项目已完成核心功能开发，具备：
- 统一LLM适配器架构
- 配置分工固化机制  
- 流式输出优化系统
- 精确字数控制系统
- 温度参数优化
- 完善错误处理
- 自动化测试框架
- Searx搜索集成
- IPv6兼容性支持
- 配置动态重载
- 多格式报告输出
- PDF生成引擎

### 最新版本特性
- **测试框架完善**：main_test.py提供完整的自动化测试
- **搜索引擎扩展**：支持Searx私有搜索引擎
- **网络连接优化**：IPv6/IPv4自动切换和错误恢复
- **配置管理增强**：动态重载和缓存清理机制
- **依赖管理优化**：LangChain作为可选依赖，提高兼容性
- **字数控制革命**：大纲10%原则+重要性驱动的精确分配算法
- **报告输出升级**：智能命名+多格式输出+专业PDF生成
- **质量保证体系**：字数分配验证+自动平衡调整机制
- **章节匹配突破**：智能章节号匹配算法，解决字数传递难题
- **可视化增强**：字数分配规划和实时监控的完整可视化界面
- **生产就绪**：outputs目录自动管理，支持实际报告生成和存储

系统稳定可用，支持生产环境部署。推荐使用PDF格式输出获得最佳阅读体验。
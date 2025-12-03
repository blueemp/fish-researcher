import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import Agent
from config import Config
from utils.logs import init_logger


def get_user_choice(prompt, options, default_index=0):
    """获取用户选择，支持默认选项"""
    while True:
        print(f"\n{prompt}")
        for i, option in enumerate(options, 1):
            default_marker = " (默认)" if i - 1 == default_index else ""
            print(f"{i}. {option}{default_marker}")
        
        try:
            choice = input(f"请选择 (输入数字，直接回车选择默认: {options[default_index]}): ").strip()
            if choice == "":
                # 用户直接回车，选择默认选项
                return options[default_index]
            
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(options):
                return options[choice_idx]
            else:
                print("无效选择，请重新输入")
        except ValueError:
            print("请输入有效数字")
        except KeyboardInterrupt:
            print("\n\n程序已取消")
            sys.exit(0)


def get_report_title():
    """获取研究报告标题"""
    while True:
        try:
            title = input("请输入研究报告标题: ").strip()
            if title:
                return title
            else:
                print("报告标题不能为空，请重新输入")
        except KeyboardInterrupt:
            print("\n\n程序已取消")
            sys.exit(0)


def get_target_words(min_words, max_words, default_words):
    """获取目标字数，支持范围验证"""
    while True:
        try:
            words = input(f"请输入报告目标字数 ({min_words}-{max_words}, 默认{default_words}): ").strip()
            if words == "":
                # 用户直接回车，使用默认值
                return default_words
            
            words_int = int(words)
            if min_words <= words_int <= max_words:
                return words_int
            else:
                print(f"字数必须在{min_words}到{max_words}之间，请重新输入")
        except ValueError:
            print("请输入有效数字")
        except KeyboardInterrupt:
            print("\n\n程序已取消")
            sys.exit(0)


def main():
    print("=== Fish Researcher 智能研究报告生成系统 ===")
    
    # 初始化日志系统（尽早初始化）
    log = None
    try:
        # 先用默认配置初始化日志
        default_config = Config()
        log = init_logger(default_config.log_level)
    except Exception as e:
        print(f"警告: 日志系统初始化失败: {e}")
    
    try:
        # 第一步：加载配置
        print("\n📋 步骤1: 加载配置")
        print("=" * 50)
        
        print("📋 加载配置文件...")
        config = Config()
        
        # 重新初始化日志系统（使用正确的配置）
        log = init_logger(config.log_level)
        log.info("Fish Researcher 启动")
        
        print(f"✅ 配置加载完成")
        print(f"📊 当前配置:")
        print(f"   运行模式: {config.llm_provider}")
        print(f"   快速模型: {config.fast_llm_model}")
        print(f"   智能模型: {config.smart_llm_model}")
        print(f"   搜索引擎: {config.retriever}")
        print(f"   报告模式: {config.report_mode}")
        print(f"   默认字数: {config.total_words}")
        
        # 第二步：用户交互
        print("\n🚀 步骤2: 用户交互")
        print("=" * 50)
        
        # 输入研究报告标题
        report_title = get_report_title()
        
        # 输入报告目标字数
        target_words = get_target_words(1500, 150000, config.total_words)
        
        # 更新配置中的目标字数
        config.total_words = target_words
        
        print(f"\n📝 步骤3: 初始化日志系统")
        print(f"   ✅ 日志系统初始化完成 (级别: {config.log_level})")
        
        # 第四步：LLM连接检查
        print(f"\n🔍 步骤4: LLM服务连接检查")
        print("=" * 50)
        
        # 检查当前配置的提供商
        print(f"检查 {config.llm_provider.upper()} 服务连接...")
        connection_success = config.check_provider_connection(config.llm_provider)
        
        if not connection_success:
            print(f"\n❌ 错误: {config.llm_provider.upper()} 服务连接失败")
            print("请检查:")
            print("1. 服务是否正常运行")
            print("2. 网络连接是否正常")
            print("3. 配置文件中的API密钥和服务地址是否正确")
            print("4. 尝试修改配置文件中的LLM_PROVIDER设置")
            sys.exit(1)
        
        # 第五步：可选检查其他提供商状态
        print(f"\n📊 步骤5: 其他提供商状态检查")
        print("=" * 50)
        
        other_providers = ["openai", "ollama", "mock"]
        other_providers.remove(config.llm_provider)
        
        print("检查其他提供商可用性:")
        connection_status = {}
        for provider in other_providers:
            success = config.check_provider_connection(provider)
            connection_status[provider] = success
            status_icon = "✅" if success else "❌"
            status_text = "可用" if success else "不可用"
            print(f"   {status_icon} {provider.upper()}: {status_text}")
        
        # 第六步：启动研究流程
        print(f"\n🎯 步骤6: 开始研究报告生成")
        print("=" * 50)
        
        print(f"开始生成报告...")
        print(f"运行模式: {config.llm_provider}")
        print(f"报告模式: {config.report_mode}")
        print(f"报告标题: {report_title}")
        print(f"目标字数: {target_words}")
        print("-" * 50)
        
        log.info(f"配置信息 - 运行模式: {config.llm_provider}, 报告模式: {config.report_mode}, 报告标题: {report_title}, 目标字数: {target_words}")
        
        # 创建Agent并运行研究（传入已检查的配置，避免重复连接检查）
        agent = Agent(query=report_title, report_type=config.report_mode, config=config)
        report = agent.run()
        print(report)
        
        log.info("报告生成完成")
        
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n错误: {e}")
        if log:
            log.error(f"程序运行出错: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
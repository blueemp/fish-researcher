import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import Agent
from config import Config
from utils.logs import init_logger


def main():
    print("=== Fish Researcher 智能研究报告生成系统 - 自动测试模式 ===")
    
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
        log.info("Fish Researcher 启动 - 自动测试模式")
        
        print(f"✅ 配置加载完成")
        print(f"📊 当前配置:")
        print(f"   运行模式: {config.llm_provider}")
        print(f"   快速模型: {config.fast_llm_model}")
        print(f"   智能模型: {config.smart_llm_model}")
        print(f"   搜索引擎: {config.retriever}")
        print(f"   报告模式: {config.report_mode}")
        print(f"   默认字数: {config.total_words}")
        
        # 第二步：自动设置研究参数
        print("\n🚀 步骤2: 自动设置研究参数")
        print("=" * 50)
        
        # 自动设置研究报告标题
        report_title = "大学生创业方向研究"
        print(f"📝 报告标题: {report_title}")
        
        # 自动设置报告目标字数
        target_words = 15000
        print(f"📊 目标字数: {target_words}")
        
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
        import traceback
        print(f"详细错误信息:\n{traceback.format_exc()}")
        if log:
            log.error(f"程序运行出错: {e}")
            log.error(f"详细错误信息:\n{traceback.format_exc()}")
        sys.exit(1)


# 测试函数集合 - 以后所有测试代码都添加到这里
def test_basic_functionality():
    """基础功能测试"""
    print("\n=== 基础功能测试 ===")
    # TODO: 添加基础功能测试代码
    pass


def test_config_loading():
    """配置加载测试"""
    print("\n=== 配置加载测试 ===")
    # TODO: 添加配置加载测试代码
    pass


def test_llm_connection():
    """LLM连接测试"""
    print("\n=== LLM连接测试 ===")
    # TODO: 添加LLM连接测试代码
    pass


def test_agent_workflow():
    """Agent工作流测试"""
    print("\n=== Agent工作流测试 ===")
    # TODO: 添加Agent工作流测试代码
    pass


def run_all_tests():
    """运行所有测试"""
    print("\n=== 运行所有测试 ===")
    test_basic_functionality()
    test_config_loading()
    test_llm_connection()
    test_agent_workflow()
    print("\n=== 所有测试完成 ===")


if __name__ == "__main__":
    import argparse
    
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='Fish Researcher 自动测试系统')
    parser.add_argument('--test', action='store_true', help='运行所有测试')
    parser.add_argument('--test-basic', action='store_true', help='运行基础功能测试')
    parser.add_argument('--test-config', action='store_true', help='运行配置加载测试')
    parser.add_argument('--test-llm', action='store_true', help='运行LLM连接测试')
    parser.add_argument('--test-agent', action='store_true', help='运行Agent工作流测试')
    
    args = parser.parse_args()
    
    if args.test:
        run_all_tests()
    elif args.test_basic:
        test_basic_functionality()
    elif args.test_config:
        test_config_loading()
    elif args.test_llm:
        test_llm_connection()
    elif args.test_agent:
        test_agent_workflow()
    else:
        # 默认运行主程序
        main()
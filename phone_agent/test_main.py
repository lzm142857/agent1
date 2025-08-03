#!/usr/bin/env python3
"""
测试Phone Agent主程序功能
"""

import asyncio
import json
from main import PhoneAgentSystem

async def test_phone_agent():
    """测试Phone Agent功能"""
    print("开始测试Phone Agent...")
    
    # 创建系统实例
    system = PhoneAgentSystem(output_dir="test_outputs")
    
    # 初始化系统
    print("正在初始化系统...")
    if not await system.initialize():
        print("系统初始化失败")
        return
    
    print("系统初始化成功")
    
    # 测试文本处理
    test_text = "我的手机无法开机，需要帮助"
    print(f"\n测试文本: {test_text}")
    
    result = await system.process_text_input(test_text, "test_user")
    
    if result:
        print("\n处理成功！")
        print(f"会话ID: {result['session_id']}")
        print(f"主要需求类型: {result['primary_requirement_type']}")
        print(f"总结: {result['summary']}")
        
        if result['thinking_results']:
            print(f"\n思考结果数量: {len(result['thinking_results'])}")
            for i, thinking in enumerate(result['thinking_results'], 1):
                print(f"  {i}. 模式: {thinking['mode']}")
                print(f"     内容: {thinking['content'][:100]}...")
        
        # 检查是否生成了思考文件
        thinking_file = system.output_dir / "phone_agent_text.txt"
        if thinking_file.exists():
            print(f"\n✅ 思考内容已保存到: {thinking_file}")
            
            # 读取并显示部分内容
            with open(thinking_file, 'r', encoding='utf-8') as f:
                content = f.read()
                print(f"文件大小: {len(content)} 字符")
                print("文件内容预览:")
                print(content[:500] + "..." if len(content) > 500 else content)
        else:
            print(f"\n❌ 思考文件未生成: {thinking_file}")
        
        # 测试获取思考历史
        history = system.get_thinking_history(limit=5)
        print(f"\n历史思考会话数量: {len(history)}")
        
        # 测试获取思考上下文
        context = system.get_thinking_context()
        print(f"思考上下文长度: {len(context)} 字符")
        
    else:
        print("处理失败")
    
    # 关闭系统
    await system.shutdown()
    print("\n测试完成")

if __name__ == "__main__":
    asyncio.run(test_phone_agent()) 
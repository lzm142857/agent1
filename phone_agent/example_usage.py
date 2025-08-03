#!/usr/bin/env python3
"""
Phone Agent 使用示例
展示如何调用agent并读取思考内容
"""

import asyncio
import json
from main import PhoneAgentSystem

async def example_usage():
    """使用示例"""
    print("=== Phone Agent 使用示例 ===")
    
    # 1. 创建系统实例
    system = PhoneAgentSystem(output_dir="example_outputs")
    
    # 2. 初始化系统
    print("1. 初始化系统...")
    if not await system.initialize():
        print("初始化失败")
        return
    print("✅ 系统初始化成功")
    
    # 3. 处理多个文本输入
    test_texts = [
        "我的手机无法开机，需要帮助",
        "网络连接不稳定，经常断线",
        "想要了解最新的手机型号"
    ]
    
    for i, text in enumerate(test_texts, 1):
        print(f"\n{i}. 处理文本: {text}")
        result = await system.process_text_input(text, f"user_{i}")
        
        if result:
            print(f"   ✅ 处理成功 - 需求类型: {result['primary_requirement_type']}")
        else:
            print(f"   ❌ 处理失败")
    
    # 4. 读取思考历史
    print(f"\n4. 读取思考历史...")
    history = system.get_thinking_history(limit=5)
    print(f"   历史会话数量: {len(history)}")
    
    for i, session in enumerate(history, 1):
        print(f"   会话 {i}: {session['session_id']} - {session['timestamp']}")
    
    # 5. 获取特定会话的思考上下文
    if history:
        latest_session = history[-1]
        print(f"\n5. 获取最新会话的思考上下文...")
        context = system.get_thinking_context(latest_session['session_id'])
        print(f"   上下文长度: {len(context)} 字符")
        print(f"   内容预览: {context[:200]}...")
    
    # 6. 展示如何供其他agent调用
    print(f"\n6. 供其他agent调用的方法:")
    print(f"   # 获取历史思考内容")
    print(f"   history = system.get_thinking_history(limit=10)")
    print(f"   ")
    print(f"   # 获取特定会话的思考上下文")
    print(f"   context = system.get_thinking_context('session_id')")
    print(f"   ")
    print(f"   # 读取思考文件")
    print(f"   with open('example_outputs/phone_agent_text.txt', 'r', encoding='utf-8') as f:")
    print(f"       content = f.read()")
    
    # 7. 关闭系统
    await system.shutdown()
    print(f"\n✅ 示例完成")

if __name__ == "__main__":
    asyncio.run(example_usage()) 
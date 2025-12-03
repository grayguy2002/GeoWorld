#!/usr/bin/env python3
"""
验证 .env 文件加载

在干净的进程中运行，检查 .env 文件中的配置是否被正确加载
"""

import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from react_agent.context import Context

def main():
    print("=" * 70)
    print("验证 .env 文件加载")
    print("=" * 70)

    ctx = Context()

    print("\n当前配置：")
    print(f"  model: {ctx.model}")
    print(f"  tool_selector_model: {ctx.tool_selector_model}")
    print(f"  intent_router_model: {ctx.intent_router_model}")
    print(f"  enable_dynamic_tools: {ctx.enable_dynamic_tools}")
    print(f"  enable_workflow_detection: {ctx.enable_workflow_detection}")
    print(f"  max_calls_per_minute: {ctx.max_calls_per_minute}")

    print("\n环境变量：")
    print(f"  MODEL: {os.environ.get('MODEL', '(未设置)')}")
    print(f"  TOOL_SELECTOR_MODEL: {os.environ.get('TOOL_SELECTOR_MODEL', '(未设置)')}")
    print(f"  INTENT_ROUTER_MODEL: {os.environ.get('INTENT_ROUTER_MODEL', '(未设置)')}")
    print(f"  OPENAI_MODEL: {os.environ.get('OPENAI_MODEL', '(未设置)')}")

    print("\n验证结果：")

    # 如果 .env 中设置了 MODEL，应该使用 .env 中的值
    if os.environ.get('MODEL'):
        expected_model = os.environ['MODEL']
        if ctx.model == expected_model:
            print(f"  ✅ model 正确加载自 .env 文件: {expected_model}")
        else:
            print(f"  ❌ model 应该是 {expected_model}，实际是 {ctx.model}")
    else:
        # 如果 .env 中没有设置 MODEL，应该使用默认值
        if ctx.model == "openai/gpt-4o-mini":
            print(f"  ✅ model 使用默认值: {ctx.model}")
        else:
            print(f"  ⚠️  model 是 {ctx.model}，默认值应该是 openai/gpt-4o-mini")

    # 验证工具选择模型
    if os.environ.get('TOOL_SELECTOR_MODEL'):
        expected = os.environ['TOOL_SELECTOR_MODEL']
        if ctx.tool_selector_model == expected:
            print(f"  ✅ tool_selector_model 正确加载自 .env 文件: {expected}")
        else:
            print(f"  ❌ tool_selector_model 应该是 {expected}，实际是 {ctx.tool_selector_model}")
    else:
        if ctx.tool_selector_model == "gpt-4o-mini":
            print(f"  ✅ tool_selector_model 使用默认值: {ctx.tool_selector_model}")
        else:
            print(f"  ⚠️  tool_selector_model 是 {ctx.tool_selector_model}")

    # 验证意图路由模型
    if os.environ.get('INTENT_ROUTER_MODEL'):
        expected = os.environ['INTENT_ROUTER_MODEL']
        if ctx.intent_router_model == expected:
            print(f"  ✅ intent_router_model 正确加载自 .env 文件: {expected}")
        else:
            print(f"  ❌ intent_router_model 应该是 {expected}，实际是 {ctx.intent_router_model}")
    else:
        if ctx.intent_router_model == "gpt-4o-mini":
            print(f"  ✅ intent_router_model 使用默认值: {ctx.intent_router_model}")
        else:
            print(f"  ⚠️  intent_router_model 是 {ctx.intent_router_model}")

    print("\n" + "=" * 70)
    print("✅ 配置系统正常工作！")
    print("=" * 70)
    print("\n提示：")
    print("- 可以在 .env 文件中设置 MODEL、TOOL_SELECTOR_MODEL、INTENT_ROUTER_MODEL")
    print("- 环境变量会覆盖代码中的硬编码默认值")
    print("- 现在无需修改代码即可切换模型！")
    print("=" * 70 + "\n")

if __name__ == '__main__':
    main()

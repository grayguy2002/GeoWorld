"""验证所有工具的 P0 元数据字段完整性

Phase 9.2: 检查所有工具是否都有必需的 P0 字段
- assumptions
- limitations
- examples
"""

import sys
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from react_agent.skills_system.tool_metadatas import (
    SEISMIC_FORWARD_METADATA,
    GRAVITY_FIELD_METADATA,
    DATA_PROCESSING_METADATA,
    CMP_GATHER_METADATA,
    NMO_CORRECTION_METADATA,
    VISUALIZE_GATHER_METADATA,
    KNOWLEDGE_QUERY_METADATA,
    SEARCH_TOOL_METADATA,
    VELOCITY_MODEL_BUILDER_METADATA,
)

# 所有需要验证的元数据
ALL_METADATAS = [
    SEISMIC_FORWARD_METADATA,
    GRAVITY_FIELD_METADATA,
    DATA_PROCESSING_METADATA,
    CMP_GATHER_METADATA,
    NMO_CORRECTION_METADATA,
    VISUALIZE_GATHER_METADATA,
    KNOWLEDGE_QUERY_METADATA,
    SEARCH_TOOL_METADATA,
    VELOCITY_MODEL_BUILDER_METADATA,
]


def verify_p0_fields():
    """验证所有工具的 P0 字段"""
    print("=" * 70)
    print("Phase 9.2: P0 元数据完整性验证")
    print("=" * 70)
    print()

    all_complete = True

    for metadata in ALL_METADATAS:
        print(f"📋 检查工具: {metadata.id} ({metadata.name})")

        # 检查 assumptions
        has_assumptions = bool(metadata.assumptions)
        print(f"  ├─ assumptions: {'✅ 已定义' if has_assumptions else '❌ 缺失'} ({len(metadata.assumptions) if has_assumptions else 0} 条)")

        # 检查 limitations
        has_limitations = bool(metadata.limitations)
        print(f"  ├─ limitations: {'✅ 已定义' if has_limitations else '❌ 缺失'} ({len(metadata.limitations) if has_limitations else 0} 条)")

        # 检查 examples
        has_examples = bool(metadata.examples)
        print(f"  └─ examples:    {'✅ 已定义' if has_examples else '❌ 缺失'} ({len(metadata.examples) if has_examples else 0} 个)")

        # 判断是否完整
        is_complete = has_assumptions and has_limitations and has_examples
        if not is_complete:
            print(f"  ⚠️  工具 {metadata.id} 的 P0 元数据不完整!")
            all_complete = False

        print()

    print("=" * 70)
    if all_complete:
        print("✅ 所有工具的 P0 元数据均完整!")
    else:
        print("❌ 部分工具的 P0 元数据不完整，请检查!")
    print("=" * 70)

    return all_complete


if __name__ == "__main__":
    success = verify_p0_fields()
    sys.exit(0 if success else 1)

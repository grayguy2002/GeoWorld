"""基于元数据的智能参数验证器

Phase 9.2: P0 基础 - 参数验证

本模块提供基于 SkillMetadata 的智能参数验证功能，利用以下元数据字段：
- assumptions: 检查参数是否违反方法假设
- limitations: 预警参数是否超出使用限制
- examples: 自动填充默认参数

设计原则：
1. 验证逻辑基于元数据驱动
2. 错误和警告分离（errors 阻止执行，warnings 仅提示）
3. 支持自动参数填充
4. 提供清晰的中文提示
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Any, List

from .wrapper import SkillWrapper


@dataclass
class ValidationResult:
    """参数验证结果

    Attributes:
        is_valid: 参数是否有效（True=可执行，False=阻止执行）
        message: 验证消息（中文，包含错误和警告）
        auto_filled: 自动填充的参数字典
        warnings: 警告列表（不阻止执行）
        errors: 错误列表（阻止执行）
    """

    is_valid: bool
    message: str
    auto_filled: Dict[str, Any] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


class ParameterValidator:
    """基于元数据的参数验证器

    利用 SkillMetadata 中的字段进行智能验证：
    - assumptions: 检查参数是否违反方法假设
    - limitations: 预警参数是否超出使用限制
    - examples: 自动填充默认参数

    Example:
        >>> validator = ParameterValidator()
        >>> skill = registry.get("velocity_model_builder")
        >>> params = {"layer_velocities": [2000, 3000]}
        >>> result = validator.validate(skill, params)
        >>> if result.is_valid:
        ...     print("验证通过")
    """

    def validate(
        self,
        skill: SkillWrapper,
        params: Dict[str, Any],
    ) -> ValidationResult:
        """执行参数验证

        Args:
            skill: 技能包装器
            params: 用户提供的参数字典

        Returns:
            ValidationResult 对象，包含验证结果和自动填充参数
        """
        errors = []
        warnings = []
        auto_filled = {}

        # 1. 基于 assumptions 验证（严格检查，违反则阻止执行）
        assumption_errors = self._validate_assumptions(skill, params)
        errors.extend(assumption_errors)

        # 2. 基于 limitations 验证（警告级别，不阻止执行）
        limitation_warnings = self._validate_limitations(skill, params)
        warnings.extend(limitation_warnings)

        # 3. 基于 examples 自动填充默认值
        auto_filled = self._auto_fill_from_examples(skill, params)
        if auto_filled:
            warnings.append(
                f"ℹ️  自动填充参数: {', '.join(auto_filled.keys())}"
            )

        # 4. 生成验证结果
        is_valid = len(errors) == 0

        if is_valid and len(warnings) == 0:
            message = "✅ 参数验证通过"
        elif is_valid:
            message = "✅ 参数验证通过\n\n" + "\n".join(warnings)
        else:
            message = "❌ 参数验证失败\n\n" + "\n".join(errors)
            if warnings:
                message += "\n\n⚠️  警告:\n" + "\n".join(warnings)

        return ValidationResult(
            is_valid=is_valid,
            message=message,
            auto_filled=auto_filled,
            warnings=warnings,
            errors=errors,
        )

    def _validate_assumptions(
        self,
        skill: SkillWrapper,
        params: Dict[str, Any],
    ) -> List[str]:
        """基于 assumptions 字段验证参数

        检查参数是否违反工具的基本假设。违反假设会导致验证失败。

        Args:
            skill: 技能包装器
            params: 参数字典

        Returns:
            错误消息列表
        """
        errors = []
        assumptions = skill.metadata.assumptions

        if not assumptions:
            return errors

        # 使用策略模式：针对不同工具ID的特定验证逻辑
        # 这里先实现 velocity_model_builder 的验证，其他工具后续扩展

        if skill.id == "velocity_model_builder":
            errors.extend(self._validate_velocity_model_assumptions(params))

        # 未来可以添加更多工具的验证逻辑
        # elif skill.id == "seismic_forward_1d":
        #     errors.extend(self._validate_seismic_forward_assumptions(params))

        return errors

    def _validate_velocity_model_assumptions(
        self,
        params: Dict[str, Any],
    ) -> List[str]:
        """验证 velocity_model_builder 的假设

        假设（来自元数据）：
        - 水平层状介质
        - 各向同性
        - 速度正值且通常递增
        - 层内速度恒定
        """
        errors = []
        velocities = params.get("layer_velocities", [])

        # 检查"速度正值"假设
        if velocities and any(v <= 0 for v in velocities):
            negative_values = [v for v in velocities if v <= 0]
            errors.append(
                f"❌ 违反假设 '速度正值': 发现非正速度值 {negative_values}"
            )

        # 注意：速度递增不是强制要求（可能有低速层），所以放在 limitations 中检查

        return errors

    def _validate_limitations(
        self,
        skill: SkillWrapper,
        params: Dict[str, Any],
    ) -> List[str]:
        """基于 limitations 字段验证参数（警告级别）

        检查参数是否超出工具的使用限制。超出限制会发出警告但不阻止执行。

        Args:
            skill: 技能包装器
            params: 参数字典

        Returns:
            警告消息列表
        """
        warnings = []
        limitations = skill.metadata.limitations

        if not limitations:
            return warnings

        # 针对不同工具的限制检查
        if skill.id == "velocity_model_builder":
            warnings.extend(self._validate_velocity_model_limitations(params))

        return warnings

    def _validate_velocity_model_limitations(
        self,
        params: Dict[str, Any],
    ) -> List[str]:
        """验证 velocity_model_builder 的限制

        限制（来自元数据）：
        - 不支持横向变速（仅1D模型）
        - 最多100层（性能限制）
        - 不考虑速度各向异性
        - 不支持复杂地质构造
        """
        warnings = []
        velocities = params.get("layer_velocities", [])
        num_layers = len(velocities)

        # 检查"最多100层"限制
        if num_layers > 100:
            warnings.append(
                f"⚠️  超出限制 '最多100层': 当前 {num_layers} 层，可能导致性能问题"
            )

        # 检查速度是否严格递增（软限制，给出建议）
        if velocities and len(velocities) > 1:
            if velocities != sorted(velocities):
                warnings.append(
                    "⚠️  速度未严格递增，可能存在低速层或逆掩推覆体（请确认是否符合地质预期）"
                )

        # 检查层速度比是否过大（可能物理不合理）
        if len(velocities) > 1:
            max_ratio = max(
                velocities[i + 1] / velocities[i]
                for i in range(len(velocities) - 1)
                if velocities[i] > 0
            )
            if max_ratio > 10:
                warnings.append(
                    f"⚠️  最大层速度比 {max_ratio:.1f} > 10，可能超出物理合理范围"
                )

        return warnings

    def _auto_fill_from_examples(
        self,
        skill: SkillWrapper,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """基于 examples 字段自动填充默认参数

        从元数据的 examples 中提取默认值，自动填充用户未提供的参数。

        Args:
            skill: 技能包装器
            params: 参数字典

        Returns:
            自动填充的参数字典
        """
        auto_filled = {}

        if not skill.metadata.examples:
            return auto_filled

        # 使用第一个示例的参数作为默认值
        example_params = skill.metadata.examples[0].parameters

        for key, default_value in example_params.items():
            # 如果用户未提供该参数，且示例中有值，则自动填充
            if key not in params and default_value is not None:
                # 跳过特殊说明性值（如 "从 xxx 获取"）
                if isinstance(default_value, str) and any(
                    keyword in default_value for keyword in ["获取", "from"]
                ):
                    continue

                auto_filled[key] = default_value

        return auto_filled


__all__ = [
    "ParameterValidator",
    "ValidationResult",
]

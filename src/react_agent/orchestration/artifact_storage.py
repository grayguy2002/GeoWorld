"""
Artifact Storage System for Workflow Orchestration

工件存储系统：用于工作流执行过程中存储和管理工具输出结果。
采用内存 + 持久化目录的双重存储策略，减少上下文 Token 消耗。

Key Features:
- 内存缓存：快速访问当前会话的工件
- 持久化存储：将完整数据写入 ./artifacts/ 目录
- 摘要生成：为每个工件生成简短摘要用于上下文
- 引用传递：下游工具通过 artifact_id 获取完整数据
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4


@dataclass
class Artifact:
    """工件数据模型"""
    artifact_id: str
    artifact_type: str  # 工具名称或数据类型
    created_at: datetime
    summary: str  # 人类可读摘要（用于上下文）
    full_data: Dict[str, Any]  # 完整数据
    file_path: Optional[Path] = None  # 持久化文件路径
    metadata: Dict[str, Any] = field(default_factory=dict)  # 额外元数据


class ArtifactStorage:
    """
    工件存储管理器

    负责工作流执行过程中的数据存储和检索：
    - 内存缓存确保快速访问
    - 持久化目录确保数据可追溯
    - 摘要生成确保上下文精简
    """

    def __init__(
        self,
        persist_dir: str = "./artifacts",
        enable_persistence: bool = True,
    ):
        """
        初始化工件存储

        Args:
            persist_dir: 持久化目录路径
            enable_persistence: 是否启用文件持久化
        """
        self.memory: Dict[str, Artifact] = {}
        self.persist_dir = Path(persist_dir)
        self.enable_persistence = enable_persistence

        if enable_persistence:
            self.persist_dir.mkdir(parents=True, exist_ok=True)

    def store(
        self,
        artifact_type: str,
        data: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        存储工件并返回 artifact_id

        Args:
            artifact_type: 工件类型（通常是工具名称）
            data: 完整数据
            metadata: 额外元数据（可选）

        Returns:
            artifact_id: 工件唯一标识符
        """
        # 生成唯一 ID
        timestamp = datetime.now()
        artifact_id = f"{artifact_type}_{timestamp:%Y%m%d_%H%M%S}_{uuid4().hex[:6]}"

        # 生成摘要
        summary = self._generate_summary(artifact_type, data)

        # 确定文件路径
        file_path = None
        if self.enable_persistence:
            file_path = self.persist_dir / f"{artifact_id}.json"

        # 创建工件对象
        artifact = Artifact(
            artifact_id=artifact_id,
            artifact_type=artifact_type,
            created_at=timestamp,
            summary=summary,
            full_data=data,
            file_path=file_path,
            metadata=metadata or {},
        )

        # 存储到内存
        self.memory[artifact_id] = artifact

        # 持久化到文件
        if self.enable_persistence and file_path:
            self._persist(artifact)

        return artifact_id

    def get_summary(self, artifact_id: str) -> str:
        """
        获取工件摘要（用于上下文传递）

        Args:
            artifact_id: 工件标识符

        Returns:
            人类可读的摘要字符串

        Raises:
            KeyError: 工件不存在
        """
        if artifact_id not in self.memory:
            raise KeyError(f"Artifact not found: {artifact_id}")
        return self.memory[artifact_id].summary

    def get_full_data(self, artifact_id: str) -> Dict[str, Any]:
        """
        获取完整数据（用于下游工具）

        Args:
            artifact_id: 工件标识符

        Returns:
            完整的数据字典

        Raises:
            KeyError: 工件不存在
        """
        if artifact_id not in self.memory:
            # 尝试从文件加载
            if self.enable_persistence:
                loaded = self._load_from_file(artifact_id)
                if loaded:
                    return loaded.full_data
            raise KeyError(f"Artifact not found: {artifact_id}")
        return self.memory[artifact_id].full_data

    def get_artifact(self, artifact_id: str) -> Artifact:
        """
        获取完整的工件对象

        Args:
            artifact_id: 工件标识符

        Returns:
            Artifact 对象

        Raises:
            KeyError: 工件不存在
        """
        if artifact_id not in self.memory:
            raise KeyError(f"Artifact not found: {artifact_id}")
        return self.memory[artifact_id]

    def list_artifacts(
        self,
        artifact_type: Optional[str] = None,
    ) -> List[str]:
        """
        列出所有工件 ID

        Args:
            artifact_type: 可选的类型过滤

        Returns:
            工件 ID 列表
        """
        if artifact_type:
            return [
                aid for aid, a in self.memory.items()
                if a.artifact_type == artifact_type
            ]
        return list(self.memory.keys())

    def clear(self) -> None:
        """清空内存缓存（不删除持久化文件）"""
        self.memory.clear()

    def _generate_summary(
        self,
        artifact_type: str,
        data: Dict[str, Any],
    ) -> str:
        """
        为工件生成人类可读的摘要

        根据不同的工件类型生成针对性的摘要，
        确保摘要简洁且包含关键信息。
        """
        # 如果数据包含 results 字段，优先从 results 中提取
        # (工具返回格式: {status: "success", results: {...}, interpretation: "..."})
        results = data.get("results", data)

        # 可视化结果（优先检查，避免被 velocity 匹配）
        if "plotter" in artifact_type.lower() or artifact_type.endswith("_plotter"):
            # 可视化工具直接在顶层返回 output_path
            image_path = data.get("output_path", data.get("image_path", data.get("file_path", "")))
            if image_path:
                from pathlib import Path
                return f"可视化: {Path(image_path).name}"
            return "可视化完成"

        # 速度模型
        if artifact_type == "velocity_model_builder" or "velocity" in artifact_type.lower():
            velocities = results.get("velocities", [])
            num_layers = results.get("num_layers", len(velocities))
            if velocities:
                v_min, v_max = min(velocities), max(velocities)
                total_depth = results.get("total_depth", 0)
                if total_depth:
                    return f"{num_layers}层速度模型 ({v_min:.0f}-{v_max:.0f} m/s, {total_depth:.0f}m深)"
                return f"{num_layers}层速度模型 ({v_min:.0f}-{v_max:.0f} m/s)"
            return f"{num_layers}层速度模型"

        # 密度模型
        if artifact_type == "density_model_builder" or "density" in artifact_type.lower():
            densities = results.get("densities", [])
            if densities:
                d_min, d_max = min(densities), max(densities)
                return f"{len(densities)}层密度模型 ({d_min:.2f}-{d_max:.2f} g/cm³)"
            return "密度模型"

        # 地震正演结果
        if artifact_type == "seismic_forward_1d" or "seismogram" in artifact_type.lower():
            n_receivers = results.get("n_receivers", results.get("n_traces", results.get("num_traces", "?")))
            n_samples = results.get("n_samples", results.get("time_samples", "?"))
            dt = results.get("dt", "?")
            if dt != "?" and isinstance(dt, (int, float)):
                return f"地震记录 ({n_receivers}道, {n_samples}采样, dt={dt:.4f}s)"
            return f"地震记录 ({n_receivers}道, {n_samples}采样, dt={dt}s)"

        # 质量检查结果
        if artifact_type == "model_quality_checker" or "quality" in artifact_type.lower():
            # quality_status 在顶层，不在 results 中
            quality_status = data.get("quality_status", "UNKNOWN")
            status = data.get("status", "UNKNOWN")
            issues = data.get("issues", [])
            n_issues = len(issues) if isinstance(issues, list) else 0
            # 优先显示 quality_status（PASS/WARNING/FAIL），其次是 status（success/error）
            display_status = quality_status if quality_status != "UNKNOWN" else status
            return f"质量检查: {display_status}" + (f" ({n_issues}个问题)" if n_issues > 0 else "")

        # 地震道分析
        if artifact_type == "seismic_trace_analyzer":
            first_break_time = results.get("first_break", {}).get("time", "?")
            dominant_freq = results.get("frequency_analysis", {}).get("dominant_frequency_hz", "?")
            rms_amp = results.get("amplitude_analysis", {}).get("rms_amplitude", "?")

            parts = []
            if first_break_time != "?":
                parts.append(f"初至{first_break_time:.2f}s")
            if dominant_freq != "?":
                parts.append(f"主频{dominant_freq:.1f}Hz")
            if rms_amp != "?" and isinstance(rms_amp, (int, float)):
                parts.append(f"RMS{rms_amp:.3f}")

            if parts:
                return ", ".join(parts)
            return "地震道分析完成"

        # 默认摘要
        keys = list(data.keys())[:5]
        return f"{artifact_type}: {', '.join(keys)}"

    def _persist(self, artifact: Artifact) -> None:
        """将工件持久化到文件"""
        if not artifact.file_path:
            return

        persist_data = {
            "artifact_id": artifact.artifact_id,
            "artifact_type": artifact.artifact_type,
            "created_at": artifact.created_at.isoformat(),
            "summary": artifact.summary,
            "full_data": artifact.full_data,
            "metadata": artifact.metadata,
        }

        with open(artifact.file_path, "w", encoding="utf-8") as f:
            json.dump(persist_data, f, ensure_ascii=False, indent=2, default=str)

    def _load_from_file(self, artifact_id: str) -> Optional[Artifact]:
        """从文件加载工件"""
        file_path = self.persist_dir / f"{artifact_id}.json"
        if not file_path.exists():
            return None

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            artifact = Artifact(
                artifact_id=data["artifact_id"],
                artifact_type=data["artifact_type"],
                created_at=datetime.fromisoformat(data["created_at"]),
                summary=data["summary"],
                full_data=data["full_data"],
                file_path=file_path,
                metadata=data.get("metadata", {}),
            )

            # 缓存到内存
            self.memory[artifact_id] = artifact
            return artifact

        except Exception:
            return None


# 全局单例（可选使用）
_GLOBAL_ARTIFACT_STORAGE: Optional[ArtifactStorage] = None


def get_artifact_storage(
    persist_dir: str = "./artifacts",
    enable_persistence: bool = True,
) -> ArtifactStorage:
    """
    获取全局 ArtifactStorage 实例

    Args:
        persist_dir: 持久化目录
        enable_persistence: 是否启用持久化

    Returns:
        ArtifactStorage 单例
    """
    global _GLOBAL_ARTIFACT_STORAGE
    if _GLOBAL_ARTIFACT_STORAGE is None:
        _GLOBAL_ARTIFACT_STORAGE = ArtifactStorage(
            persist_dir=persist_dir,
            enable_persistence=enable_persistence,
        )
    return _GLOBAL_ARTIFACT_STORAGE


def reset_artifact_storage() -> None:
    """重置全局存储（用于测试）"""
    global _GLOBAL_ARTIFACT_STORAGE
    if _GLOBAL_ARTIFACT_STORAGE:
        _GLOBAL_ARTIFACT_STORAGE.clear()
    _GLOBAL_ARTIFACT_STORAGE = None

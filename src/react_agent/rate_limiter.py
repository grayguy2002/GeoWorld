"""Global LLM Rate Limiter

智能速率限制器，防止触发 API 速率限制（429 错误）。

Features:
- 滑动窗口速率限制（基于时间戳队列）
- 自动等待，避免突发请求
- 支持不同的速率配置（RPM - Requests Per Minute）
- 异步等待，不阻塞事件循环
"""

import asyncio
import sys
import time
from collections import deque
from typing import Optional


class GlobalRateLimiter:
    """全局 LLM 速率限制器（单例模式）

    使用滑动窗口算法跟踪最近 60 秒内的 LLM 调用次数。
    当接近速率限制时，自动等待以避免触发 429 错误。

    Example:
        >>> limiter = get_rate_limiter()
        >>> await limiter.acquire()  # 获取调用许可（必要时等待）
        >>> # ... 执行 LLM 调用 ...
    """

    _instance: Optional['GlobalRateLimiter'] = None

    def __init__(self, max_calls_per_minute: int = 20, min_interval: float = 0.5):
        """初始化速率限制器

        Args:
            max_calls_per_minute: 每分钟最大调用次数（默认 20）
            min_interval: 两次调用之间的最小间隔（秒，默认 0.5）
        """
        self.max_calls = max_calls_per_minute
        self.min_interval = min_interval
        self.calls: deque = deque()  # 调用时间戳队列
        self.last_call_time: float = 0.0  # 最后一次调用时间

    @classmethod
    def get_instance(cls, max_calls_per_minute: int = 20, min_interval: float = 0.5) -> 'GlobalRateLimiter':
        """获取单例实例

        Args:
            max_calls_per_minute: 每分钟最大调用次数
            min_interval: 最小调用间隔（秒）

        Returns:
            GlobalRateLimiter 单例实例
        """
        if cls._instance is None:
            cls._instance = cls(max_calls_per_minute, min_interval)
        return cls._instance

    @classmethod
    def reset_instance(cls):
        """重置单例实例（用于测试）"""
        cls._instance = None

    async def acquire(self, caller: str = "unknown") -> float:
        """获取 LLM 调用许可（必要时等待）

        使用滑动窗口算法：
        1. 移除 60 秒前的旧记录
        2. 检查最小间隔约束
        3. 检查每分钟调用次数限制
        4. 必要时等待，然后记录调用

        Args:
            caller: 调用者标识（用于日志）

        Returns:
            等待时间（秒），0 表示无需等待
        """
        now = time.time()
        wait_time = 0.0

        # 1. 移除 60 秒前的旧记录
        while self.calls and now - self.calls[0] > 60:
            self.calls.popleft()

        # 2. 检查最小间隔约束
        if self.last_call_time > 0:
            time_since_last = now - self.last_call_time
            if time_since_last < self.min_interval:
                min_wait = self.min_interval - time_since_last
                wait_time = max(wait_time, min_wait)

        # 3. 检查每分钟调用次数限制
        if len(self.calls) >= self.max_calls:
            # 计算需要等待的时间（到最早调用过期）
            rpm_wait = 60 - (now - self.calls[0]) + 0.1  # +0.1 秒缓冲
            wait_time = max(wait_time, rpm_wait)

        # 4. 如果需要等待，显示提示并等待
        if wait_time > 0:
            print(
                f"  ⏳ 速率限制: {caller} 等待 {wait_time:.1f}秒 "
                f"(最近 60s 已调用 {len(self.calls)}/{self.max_calls} 次)",
                file=sys.stderr,
                flush=True
            )
            await asyncio.sleep(wait_time)
            now = time.time()  # 更新当前时间

        # 5. 记录本次调用
        self.calls.append(now)
        self.last_call_time = now

        return wait_time

    def get_stats(self) -> dict:
        """获取速率限制器统计信息

        Returns:
            包含统计信息的字典
        """
        now = time.time()

        # 移除过期记录
        while self.calls and now - self.calls[0] > 60:
            self.calls.popleft()

        return {
            "calls_in_last_60s": len(self.calls),
            "max_calls_per_minute": self.max_calls,
            "utilization": len(self.calls) / self.max_calls if self.max_calls > 0 else 0,
            "time_since_last_call": now - self.last_call_time if self.last_call_time > 0 else None,
        }


# =============================================================================
# 全局访问函数
# =============================================================================

def get_rate_limiter(
    max_calls_per_minute: int = 20,
    min_interval: float = 0.5
) -> GlobalRateLimiter:
    """获取全局速率限制器实例

    这是推荐的访问方式。

    Args:
        max_calls_per_minute: 每分钟最大调用次数（默认 20）
        min_interval: 最小调用间隔（秒，默认 0.5）

    Returns:
        GlobalRateLimiter 单例实例

    Example:
        >>> limiter = get_rate_limiter(max_calls_per_minute=30)
        >>> await limiter.acquire("intent_router")
    """
    return GlobalRateLimiter.get_instance(max_calls_per_minute, min_interval)


def reset_rate_limiter():
    """重置全局速率限制器（用于测试）"""
    GlobalRateLimiter.reset_instance()


__all__ = [
    "GlobalRateLimiter",
    "get_rate_limiter",
    "reset_rate_limiter",
]

# GeoWorld V2 文档中心

欢迎查阅 GeoWorld V2 的完整文档。所有文档已按类别整理如下。

---

## 📚 文档导航

### ⭐ 项目交接文档（新手必读）

| 文档 | 说明 | 受众 |
|------|------|------|
| [PROJECT_HANDOFF.md](PROJECT_HANDOFF.md) | **项目交接文档** - 后续AI Agent必读，包含完整项目状态、架构、任务规划 | 🤖 AI Agent / 新开发者 |

### 🎯 技能系统文档 (Skills System)

位置: `docs/skills_system/`

| 文档 | 说明 | 状态 |
|------|------|------|
| [SKILLS_USER_GUIDE.md](skills_system/SKILLS_USER_GUIDE.md) | **用户手册** - 新用户必读，5分钟快速上手 | ⭐ 推荐 |
| [SKILLS_SYSTEM_PROGRESS.md](skills_system/SKILLS_SYSTEM_PROGRESS.md) | 项目进度跟踪 - 查看开发历程和当前状态 | 📊 |
| [PHASE1_SUMMARY.md](skills_system/PHASE1_SUMMARY.md) | Phase 1: 元数据系统 (439行) | ✅ |
| [PHASE2_SUMMARY.md](skills_system/PHASE2_SUMMARY.md) | Phase 2: 注册表系统 (598行) | ✅ |
| [PHASE3_SUMMARY.md](skills_system/PHASE3_SUMMARY.md) | Phase 3: 工具迁移 (1160行) | ✅ |
| [PHASE4_SUMMARY.md](skills_system/PHASE4_SUMMARY.md) | Phase 4: Agent智能化 (1017行) | ✅ |
| [PHASE5_SUMMARY.md](skills_system/PHASE5_SUMMARY.md) | Phase 5: 系统完善 (730行测试) | ✅ |
| [PHASE6_1_SUMMARY.md](skills_system/PHASE6_1_SUMMARY.md) | Phase 6.1: 智能化MVP (动态工具选择) | ✅ |

**技能系统总览**:
- 📊 **6个阶段全部完成** (100%) - 新增Phase 6.1/6.2
- 📝 **3,500+行核心代码** + 1,600+行测试
- ✅ **143个测试** 全部通过
- 🎯 **7个工具成功迁移**
- 💻 **8个CLI命令**
- 📚 **8份完整文档**

---

### 🧪 NMO 评估文档 (Evaluation)

位置: `docs/eval_nmo/`

| 文档 | 说明 |
|------|------|
| [EVAL_NMO_IMPLEMENTATION_PLAN.md](eval_nmo/EVAL_NMO_IMPLEMENTATION_PLAN.md) | NMO 功能实现计划 |
| [eval_nmo_knowledge_requirements.md](eval_nmo/eval_nmo_knowledge_requirements.md) | NMO 知识需求分析 |
| [eval_nmo_tool_requirements.md](eval_nmo/eval_nmo_tool_requirements.md) | NMO 工具需求定义 |

---

### 🔧 兼容性报告 (Compatibility)

位置: `docs/compatibility/`

| 文档 | 说明 |
|------|------|
| [COMPATIBILITY_REPORT.md](compatibility/COMPATIBILITY_REPORT.md) | 系统兼容性测试报告 |

---

## 🚀 快速开始

### 新用户

1. **开始使用技能系统**
   - 阅读 [SKILLS_USER_GUIDE.md](skills_system/SKILLS_USER_GUIDE.md)
   - 5分钟快速上手，包含8个CLI命令详解

2. **了解技能系统架构**
   - 查看 [SKILLS_SYSTEM_PROGRESS.md](skills_system/SKILLS_SYSTEM_PROGRESS.md)
   - 了解整体架构和实现进度

### 开发者

1. **理解技术细节**
   - 按顺序阅读 Phase 1-5 总结文档
   - 了解渐进式架构设计过程

2. **扩展功能**
   - Phase 1: 如何定义新的技能元数据
   - Phase 2: 如何使用注册表管理技能
   - Phase 3: 如何迁移现有工具
   - Phase 4: 如何使用智能推荐
   - Phase 5: 如何编写测试

---

## 📖 推荐阅读顺序

### 🤖 后续AI Agent（必读）
1. ⭐ **PROJECT_HANDOFF.md** - 项目交接文档（包含当前状态、架构、下一步任务）
2. 📊 **SKILLS_SYSTEM_PROGRESS.md** - 技能系统开发历程
3. 📁 **PHASE_6_2_SUMMARY.md** (v2根目录) - 最新功能：对话上下文记忆

### 入门用户
1. ⭐ **SKILLS_USER_GUIDE.md** - 快速上手
2. 📊 **SKILLS_SYSTEM_PROGRESS.md** - 了解系统全貌

### 技术人员
1. 🤖 **PROJECT_HANDOFF.md** - 项目整体架构和当前状态
2. 📊 **SKILLS_SYSTEM_PROGRESS.md** - 项目概览
3. ✅ **PHASE1_SUMMARY.md** - 元数据系统
4. ✅ **PHASE2_SUMMARY.md** - 注册表系统
5. ✅ **PHASE3_SUMMARY.md** - 工具迁移
6. ✅ **PHASE4_SUMMARY.md** - Agent智能化
7. ✅ **PHASE5_SUMMARY.md** - 系统完善
8. ✅ **PHASE6_1_SUMMARY.md** - 智能化MVP

### 研究人员
- 📚 所有 Phase 文档 - 了解渐进式设计过程
- 🧪 NMO 评估文档 - 了解评估方法
- 🔗 **K-Dense-AI/claude-scientific-skills** - Skills系统设计参考

---

## 🎯 关键功能速查

### 技能系统

**CLI 命令**:
```bash
/skills help           # 显示帮助
/skills list           # 列出所有技能
/skills search <q>     # 搜索技能
/skills info <id>      # 查看详情
/skills check <id>     # 检查依赖
/skills recommend <q>  # 获取推荐
/skills categories     # 列出类别
```

**Python API**:
```python
from react_agent.skills_system import (
    initialize_skills_system,      # 初始化
    get_all_skills,                 # 获取所有技能
    execute_skill_by_id,            # 执行技能
    get_recommended_tools_for_query,# 智能推荐
    DependencyChecker,              # 依赖检查
)
```

---

## 📊 文档统计

| 类别 | 文档数 | 总行数 |
|------|--------|--------|
| 技能系统 | 7份 | ~5,000行 |
| NMO评估 | 3份 | ~1,000行 |
| 兼容性 | 1份 | ~500行 |
| **合计** | **11份** | **~6,500行** |

---

## 🔗 相关链接

- **项目根目录**: `../README.md`
- **源代码**: `../src/react_agent/skills_system/`
- **测试代码**: `../tests/test_*`
- **示例代码**: `../examples/`
- **覆盖率报告**: `../htmlcov/index.html`

---

## 📝 更新日志

| 日期 | 更新内容 |
|------|---------|
| 2025-11-20 | ⭐ 添加 PROJECT_HANDOFF.md - 完整项目交接文档（AI Agent必读） |
| 2025-11-20 | Phase 6.2 完成 - 对话上下文记忆、话题检测、显示一致性修复 |
| 2025-11-20 | Phase 6.1 完成 - 智能工具选择、性能监控 |
| 2025-11-19 | 创建文档中心，整理所有文档到 docs/ 目录 |
| 2025-11-19 | Phase 5 完成，添加测试和用户指南 |
| 2025-11-19 | Phase 4 完成，添加 Agent 智能化文档 |
| 2025-11-19 | Phase 3 完成，添加工具迁移文档 |
| 2025-11-19 | Phase 2 完成，添加注册表文档 |
| 2025-11-19 | Phase 1 完成，添加元数据系统文档 |

---

## 🔗 重要外部资源

### 参考项目
- **K-Dense-AI/claude-scientific-skills**: https://github.com/K-Dense-AI/claude-scientific-skills
  - Skills系统设计参考（已完成skills系统搭建，可参考工具组织方式）

### 下一步任务
参见 [PROJECT_HANDOFF.md](PROJECT_HANDOFF.md) "下一步工作规划"章节：
1. **扩展工具库** - 网罗各种专业地球物理算法
2. **自动化评估** - 编写evaluation脚本测试agent性能
3. **系统优化** - 提升推荐准确度、增强错误处理

---

**最后更新**: 2025-11-20
**维护者**: GeoWorld Development Team

欢迎查阅文档，如有问题请参考用户指南或联系开发团队！

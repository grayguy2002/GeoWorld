"""现有工具的元数据定义

为 GeoWorld v2 中现有的 8 个地球物理工具定义完整的元数据。
"""

from .metadata import create_skill_metadata, SkillCategory, ComputationalCost


# ============================================================================
# 工具元数据定义
# ============================================================================

# 1. 地震正演
SEISMIC_FORWARD_METADATA = create_skill_metadata(
    id="seismic_forward_modeling",
    name="地震正演模拟",
    name_en="Seismic Forward Modeling",
    category=SkillCategory.SEISMIC,
    short_description="基于射线理论的地震波形正演计算，生成合成地震记录和时距曲线",
    detailed_description="""
    地震正演模拟工具实现了基于射线理论的简化地震波传播正演。
    主要功能包括：
    - 层状介质中的P波传播模拟
    - 反射波时距关系计算
    - 合成地震记录生成
    - 可视化时距曲线和地震剖面

    适用于教学演示、速度模型验证和正演建模研究。
    """,
    use_cases=["速度模型验证", "教学演示", "正演建模", "参数测试"],
    examples=[
        {
            "description": "简单三层模型正演",
            "parameters": {
                "velocity_model": "2000,3000,4000",
                "source_depth": 1.0,
                "offset_range": "0,5,0.1"
            },
            "expected_output": "合成地震记录和时距曲线图",
            "use_case": "教学演示"
        }
    ],
    physical_basis=["射线理论", "双曲线时距关系", "NMO方程"],
    mathematical_formulation="t(x) = sqrt(t0^2 + x^2/v_rms^2)",
    dependencies=["numpy", "matplotlib"],
    computational_cost=ComputationalCost.MEDIUM,
    difficulty_level=2,
    assumptions=["水平层状介质", "小炮检距近似"],
    limitations=["不适用于复杂构造", "不考虑多次波"],
    quality_metrics=["时距曲线拟合度", "合成记录质量"],
    mcp_enabled=True
)

# 2. 重力场正演
GRAVITY_FIELD_METADATA = create_skill_metadata(
    id="gravity_field_modeling",
    name="重力场正演计算",
    name_en="Gravity Field Modeling",
    category=SkillCategory.GRAVITY,
    short_description="计算不同几何体(球体、圆柱体、棱柱体)的重力异常响应",
    detailed_description="""
    重力场正演工具基于重力位理论，计算各种几何体的重力异常。
    支持的异常体类型：
    - 球体模型（矿体、岩体）
    - 圆柱体模型（管道、矿脉）
    - 棱柱体模型（断层、地质体）

    提供重力异常曲线和地质模型剖面可视化。
    """,
    use_cases=["矿体重力异常模拟", "地质构造分析", "重力勘探设计"],
    examples=[
        {
            "description": "球体重力异常",
            "parameters": {
                "anomaly_body_type": "sphere",
                "density_contrast": 0.5,
                "body_depth": 100.0,
                "body_size": "50"
            },
            "expected_output": "重力异常曲线和地质剖面图",
            "use_case": "矿体重力异常模拟"
        }
    ],
    physical_basis=["万有引力定律", "重力位理论"],
    mathematical_formulation="Δg = G * M * z / r^3",
    dependencies=["numpy", "matplotlib"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=3,
    assumptions=["点质量或简单几何体近似"],
    limitations=["忽略地形影响", "不考虑区域背景"],
    references=["Telford, W.M. et al. (1990). Applied Geophysics."],
    mcp_enabled=True
)

# 3. 数据处理
DATA_PROCESSING_METADATA = create_skill_metadata(
    id="geophysical_data_processing",
    name="地球物理数据处理",
    name_en="Geophysical Data Processing",
    category=SkillCategory.DATA_PROCESSING,
    short_description="提供滤波、归一化、去趋势等常用数据处理功能",
    detailed_description="""
    地球物理数据处理工具集，提供常用的信号处理方法：
    - 滤波：低通、高通、带通滤波
    - 归一化：数据标准化
    - 去趋势：消除线性趋势

    所有处理都提供前后对比可视化。
    """,
    use_cases=["噪声压制", "数据标准化", "趋势分析"],
    examples=[
        {
            "description": "低通滤波",
            "parameters": {
                "processing_type": "filter",
                "data_description": "sine:10,1000",
                "filter_params": "lowpass:50"
            },
            "expected_output": "处理前后对比图",
            "use_case": "噪声压制"
        }
    ],
    dependencies=["numpy", "matplotlib", "scipy"],
    optional_dependencies=["scipy"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=2,
    assumptions=["信号平稳性"],
    limitations=[
        "仅适用于1D时间序列",
        "不支持多维数据处理",
        "滤波参数需要手动指定"
    ],
    quality_metrics=["信噪比", "相关系数"],
    mcp_enabled=True
)

# 4. CMP道集模拟
CMP_GATHER_METADATA = create_skill_metadata(
    id="simulate_seismic_cmp_gather",
    name="地震CMP道集模拟",
    name_en="Seismic CMP Gather Simulation",
    category=SkillCategory.SEISMIC,
    short_description="模拟共中心点(CMP)地震道集数据",
    detailed_description="""
    CMP道集模拟工具生成含有反射同相轴的合成地震道集。
    功能特点：
    - 多层反射界面模拟
    - 时距曲线生成
    - 叠加速度分析

    用于NMO校正和速度分析的测试数据生成。
    """,
    use_cases=["速度分析", "NMO校正测试", "教学演示"],
    examples=[
        {
            "description": "标准CMP道集",
            "parameters": {
                "num_traces": 24,
                "offset_min": 100,
                "offset_max": 2400,
                "velocity": 2000
            },
            "expected_output": "CMP道集图像",
            "use_case": "速度分析"
        }
    ],
    physical_basis=["射线理论", "NMO方程"],
    dependencies=["numpy", "matplotlib"],
    computational_cost=ComputationalCost.MEDIUM,
    difficulty_level=3,
    assumptions=["水平层状介质"],
    limitations=[
        "仅适用于水平层状模型",
        "不考虑各向异性",
        "炮检距范围需手动指定"
    ],
    mcp_enabled=True
)

# 5. NMO校正
NMO_CORRECTION_METADATA = create_skill_metadata(
    id="apply_nmo_correction",
    name="NMO动校正",
    name_en="NMO Correction",
    category=SkillCategory.SEISMIC,
    short_description="应用正常时差(NMO)动校正到地震道集",
    detailed_description="""
    NMO动校正工具实现了地震数据处理中的关键步骤。
    主要功能：
    - 基于指定速度进行NMO校正
    - 校正前后对比
    - 支持多种速度模型

    是地震数据叠加前的必要处理步骤。
    """,
    use_cases=["地震数据叠加", "速度分析", "数据处理流程"],
    examples=[
        {
            "description": "标准NMO校正",
            "parameters": {
                "velocity": 2000,
                "apply_mute": True
            },
            "expected_output": "校正后的道集",
            "use_case": "地震数据叠加"
        }
    ],
    physical_basis=["双曲线时距", "速度分析"],
    mathematical_formulation="t0 = sqrt(t^2 - x^2/v^2)",
    dependencies=["numpy", "matplotlib"],
    computational_cost=ComputationalCost.MEDIUM,
    difficulty_level=3,
    assumptions=["各向同性介质", "水平层状"],
    limitations=[
        "仅适用于双曲线时距",
        "不考虑速度横向变化",
        "拉伸畸变可能产生假象"
    ],
    mcp_enabled=True
)

# 6. 道集可视化
VISUALIZE_GATHER_METADATA = create_skill_metadata(
    id="visualize_seismic_gather",
    name="地震道集可视化",
    name_en="Seismic Gather Visualization",
    category=SkillCategory.VISUALIZATION,
    short_description="可视化地震道集数据的多种显示方式",
    detailed_description="""
    地震道集可视化工具提供专业的地震数据显示。
    支持的显示方式：
    - 波形显示(Wiggle)
    - 密度显示
    - 波形+密度叠加

    帮助地球物理学家分析地震数据特征。
    """,
    use_cases=["数据质量检查", "解释分析", "报告制作"],
    assumptions=[
        "输入数据为二维数组格式（道×时间采样点）",
        "所有道具有相同采样率和时间长度",
        "数据已完成基本质控（无明显坏道）"
    ],
    limitations=[
        "仅支持2D显示（不支持3D体数据可视化）",
        "大数据量（>10000道）可能导致内存不足",
        "不支持交互式道编辑和实时参数调整"
    ],
    examples=[
        {
            "description": "波形显示",
            "parameters": {
                "display_type": "wiggle",
                "trace_spacing": 1
            },
            "expected_output": "道集可视化图",
            "use_case": "数据质量检查"
        }
    ],
    dependencies=["numpy", "matplotlib"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=1,
    mcp_enabled=True
)

# 7. 知识查询
KNOWLEDGE_QUERY_METADATA = create_skill_metadata(
    id="query_geophysical_knowledge",
    name="地球物理知识查询",
    name_en="Geophysical Knowledge Query",
    category=SkillCategory.KNOWLEDGE,
    short_description="查询地球物理学相关的专业知识和概念解释",
    detailed_description="""
    地球物理知识库查询工具提供专业知识检索。
    涵盖内容：
    - 地震学基础理论
    - 重磁勘探方法
    - 数据处理技术
    - 解释方法

    帮助用户快速获取专业知识。
    """,
    use_cases=["概念学习", "方法查询", "理论查找"],
    assumptions=[
        "查询关键词与地球物理学相关",
        "知识库内容定期更新维护",
        "查询语言为中文或英文"
    ],
    limitations=[
        "知识库范围限于地球物理学领域",
        "不支持复杂多步推理和跨学科查询",
        "知识可能存在时效性问题（依赖更新频率）"
    ],
    examples=[
        {
            "description": "查询NMO概念",
            "parameters": {
                "query": "什么是NMO校正"
            },
            "expected_output": "相关知识解释",
            "use_case": "概念学习"
        }
    ],
    dependencies=[],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=1,
    mcp_enabled=True
)

# 8. 搜索工具
SEARCH_TOOL_METADATA = create_skill_metadata(
    id="search",
    name="网络搜索",
    name_en="Web Search",
    category=SkillCategory.GENERAL,
    short_description="在线搜索相关信息和资料",
    detailed_description="""
    网络搜索工具提供在线信息检索能力。
    可用于：
    - 查找最新研究资料
    - 搜索技术文档
    - 获取外部信息
    """,
    use_cases=["资料查找", "信息检索", "文献搜索"],
    assumptions=[
        "网络连接稳定可用",
        "Tavily API密钥有效且未超出配额",
        "查询语言为英文时搜索效果最佳"
    ],
    limitations=[
        "完全依赖第三方API（Tavily Search Engine）",
        "搜索结果数量受max_results参数限制",
        "不保证搜索结果的准确性和时效性",
        "API调用可能产生费用或受速率限制"
    ],
    examples=[
        {
            "description": "搜索地球物理资料",
            "parameters": {
                "query": "seismic processing methods"
            },
            "expected_output": "搜索结果列表",
            "use_case": "资料查找"
        }
    ],
    dependencies=[],
    computational_cost=ComputationalCost.MEDIUM,
    difficulty_level=1,
    mcp_enabled=False  # 外部工具，不暴露为MCP
)

# 9. 速度模型构建器 (Phase 9.1)
VELOCITY_MODEL_BUILDER_METADATA = create_skill_metadata(
    id="velocity_model_builder",
    name="速度模型构建器",
    name_en="Velocity Model Builder",
    category=SkillCategory.SEISMIC,

    short_description="构建层状速度模型，用于地震正演计算",

    detailed_description="""
    速度模型构建器用于创建水平层状介质的速度分布模型。

    主要功能：
    - 层状速度模型构建（恒定速度层）
    - 模型物理合理性验证
    - 速度/慢度转换
    - 支持简单沉积盆地模型生成

    基于 SimPEG 思想实现，适用于一维/二维地震正演建模、教学演示和快速原型开发。

    物理基础：
    - 水平层状介质假设
    - 各向同性介质
    - 速度通常随深度递增（沉积盆地压实规律）
    """,

    use_cases=[
        "地震正演建模",
        "速度分析",
        "合成数据生成",
        "教学演示",
        "模型原型设计"
    ],

    examples=[
        {
            "description": "三层沉积盆地速度模型",
            "parameters": {
                "layer_velocities": [2000, 3000, 4000],
                "layer_thicknesses": [500, 800, 1000],
                "model_type": "constant"
            },
            "expected_output": "VelocityModel 对象，包含速度、厚度、深度等信息",
            "use_case": "沉积盆地建模"
        },
        {
            "description": "五层递增速度模型",
            "parameters": {
                "layer_velocities": [1500, 2000, 2500, 3000, 3500],
                "layer_thicknesses": [200, 300, 400, 500, 600],
                "model_type": "constant"
            },
            "expected_output": "详细的分层速度模型",
            "use_case": "速度分析"
        }
    ],

    # ========== Phase 9 P0: 参数验证关键字段 ==========

    assumptions=[
        "水平层状介质（不考虑横向变速）",
        "各向同性（速度在各方向相同）",
        "速度正值且通常递增（符合沉积盆地特征）",
        "层内速度恒定（constant 模式）"
    ],

    limitations=[
        "不支持横向变速（仅1D模型）",
        "最多100层（性能限制）",
        "不考虑速度各向异性",
        "不支持复杂地质构造（如断层、褶皱）",
        "linear 模式暂未完全实现"
    ],

    dependencies=["numpy", "scipy"],
    optional_dependencies=[],

    related_skills=[],  # 这是起点工具，无前置依赖
    related_knowledge=["速度模型", "层状介质", "地震波速度", "沉积盆地"],

    # ========== Phase 9 P1: 工作流和质量控制字段 ==========

    computational_cost=ComputationalCost.LOW,  # < 1s
    difficulty_level=1,  # 初学者友好

    quality_metrics=[
        "速度值 > 0",
        "厚度值 > 0",
        "层速度比 < 10（物理合理性）",
        "总层数 ≤ 100"
    ],

    # ========== 其他字段 ==========

    physical_basis=[
        "弹性波传播理论",
        "层状介质假设",
        "Snell定律",
        "射线理论基础"
    ],

    mathematical_formulation="v(z) = const (恒定速度层), 慢度 s = 1/v",

    version="1.0.0",
    author="GeoWorld Team",

    references=[
        "https://github.com/simpeg/simpeg - VelocityModel concept",
        "Sheriff & Geldart (1995). Exploration Seismology. Cambridge University Press.",
        "Yilmaz, O. (2001). Seismic Data Analysis. SEG."
    ],

    tags=["seismic", "forward-modeling", "velocity-model", "1d", "phase9"],

    mcp_enabled=True
)

# 10. 一维地震正演 (Phase 9.1 补充)
SEISMIC_FORWARD_1D_METADATA = create_skill_metadata(
    id="seismic_forward_1d",
    name="一维地震正演",
    name_en="1D Seismic Forward Modeling",
    category=SkillCategory.SEISMIC,

    short_description="基于射线理论的一维声波正演，生成合成地震记录",

    detailed_description="""
    一维地震正演工具，基于射线理论实现。

    主要功能：
    - 计算双曲线时距关系
    - 计算各层界面反射系数
    - 生成 Ricker 震源子波
    - 褶积生成合成地震记录

    适用于速度模型验证、合成数据生成、教学演示。
    """,

    use_cases=[
        "速度模型验证",
        "合成数据生成",
        "教学演示",
        "NMO校正验证"
    ],

    examples=[{
        "description": "标准一维正演",
        "parameters": {
            "velocity_model_json": '{"velocities": [2000, 3000, 4000], "thicknesses": [500, 800, 1000], ...}',
            "source_frequency": 30.0,
            "receiver_offsets": [0, 500, 1000, 1500, 2000],
            "time_length": 2.0,
            "dt": 0.002
        },
        "expected_output": "SyntheticSeismogram 对象（JSON格式）",
        "use_case": "速度模型验证"
    }],

    # ========== P0: 参数验证关键字段 ==========
    assumptions=[
        "一维层状模型（水平层）",
        "声波近似（忽略S波）",
        "震源频率 5-100 Hz",
        "小角度入射（射线理论有效）"
    ],

    limitations=[
        "不考虑衰减（Q值）",
        "不考虑多次波",
        "炮检距建议 < 5km（射线理论有效范围）",
        "不支持复杂波场模拟（绕射、散射）"
    ],

    # ========== P0: 依赖关系（关键！）==========
    dependencies=["numpy", "scipy"],
    related_skills=["velocity_model_builder"],  # 依赖速度模型！

    # ========== P1: 成本与质量 ==========
    computational_cost=ComputationalCost.MEDIUM,

    quality_metrics=[
        "采样率满足 Nyquist 准则: dt ≤ 1/(2*f_max)",
        "记录长度覆盖最深反射",
        "数值稳定性（无 NaN/Inf）",
        "反射系数合理范围 [-1, 1]"
    ],

    # ========== 其他字段 ==========
    physical_basis=[
        "射线理论",
        "Snell定律",
        "反射透射系数",
        "褶积模型"
    ],

    mathematical_formulation="t(x) = sqrt(t0^2 + x^2/v_rms^2)  (双曲线时距)",

    version="1.0.0",
    author="GeoWorld Team",

    references=[
        "Yilmaz, O. (2001). Seismic Data Analysis. SEG.",
        "Sheriff & Geldart (1995). Exploration Seismology. Cambridge University Press."
    ],

    tags=["seismic", "forward-modeling", "ray-theory", "1d", "phase9"],

    difficulty_level=2,
    mcp_enabled=True
)

# 11. 2D声波方程FDTD正演 (Phase 10)
ACOUSTIC_WAVE_FORWARD_2D_METADATA = create_skill_metadata(
    id="acoustic_wave_forward_2d",
    name="2D声波方程FDTD正演",
    name_en="2D Acoustic Wave FDTD Forward Modeling",
    category=SkillCategory.SEISMIC,
    short_description="基于Devito的2D声波方程时域有限差分(FDTD)正演，专业波场模拟工具",
    detailed_description="""
    2D声波方程FDTD正演工具，基于Devito库实现专业级波场模拟。

    核心功能：
    - 2D声波方程时域有限差分求解
    - Ricker小波震源激发
    - 自动CFL稳定性检查
    - 吸收边界条件（damping layer）
    - 波场快照和地震记录生成
    - 支持复杂速度模型（任意2D变速）

    物理方程：∂²p/∂t² = c²∇²p
    适用于复杂地质模型波场模拟、偏移成像验证、波场传播研究。
    """,
    use_cases=["复杂2D地质结构波场模拟", "偏移成像算法验证", "波场传播机制研究", "合成地震记录生成"],
    examples=[
        {
            "description": "均匀速度模型100x100网格FDTD正演",
            "parameters": {
                "velocity_model_json": '{"nx":100,"nz":100,"velocity":...}',
                "source_x": 50.0,
                "source_z": 50.0,
                "receiver_x_list": [20.0, 40.0, 60.0, 80.0],
                "time_range": (0.0, 0.5),
                "dt": 0.001
            },
            "expected_output": "波场快照25个，地震记录4道x500采样",
            "use_case": "教学演示"
        }
    ],
    physical_basis=["声波方程", "FDTD方法", "CFL稳定性条件", "Ricker小波"],
    mathematical_formulation="∂²p/∂t² = c²∇²p, CFL: c*dt*√(1/dx² + 1/dz²) ≤ 0.707",
    dependencies=["devito>=4.8.0", "numpy", "scipy"],
    computational_cost=ComputationalCost.HIGH,
    difficulty_level=4,
    assumptions=["2D均匀网格", "声波近似", "完美弹性介质", "点震源"],
    limitations=["仅2D", "仅声波", "CPU计算", "推荐<500x500网格"],
    quality_metrics=["CFL稳定性", "波场连续性", "边界反射抑制"],
    references=["Louboutin et al. (2019). Devito. Geoscientific Model Development."],
    mcp_enabled=False
)

# 12. 射线追踪求解器 (Phase 10)
RAY_TRACING_SOLVER_METADATA = create_skill_metadata(
    id="ray_tracing_solver",
    name="射线追踪求解器",
    name_en="Ray Tracing Solver",
    category=SkillCategory.SEISMIC,
    short_description="基于PyKonal的Fast Marching Method射线追踪，快速计算初至波走时场和射线路径",
    detailed_description="""
    射线追踪求解器，基于PyKonal库的Fast Marching Method求解Eikonal方程。

    核心功能：
    - Fast Marching Method求解Eikonal方程
    - 初至波走时场计算
    - 射线路径追踪（gradient descent）
    - 支持复杂2D速度模型
    - 比FDTD快10-100倍

    物理方程：|∇T| = 1/c (Eikonal equation)
    适用于快速走时计算、射线路径可视化、速度模型验证。
    """,
    use_cases=["初至波走时计算", "射线路径可视化", "速度模型质量检查", "层析/偏移成像输入"],
    examples=[
        {
            "description": "均匀模型100x100射线追踪",
            "parameters": {
                "velocity_model_json": '{"nx":100,"nz":100,"velocity":...}',
                "source_x": 50.0,
                "source_z": 10.0,
                "receiver_x_list": [20.0, 40.0, 60.0, 80.0],
                "receiver_z": 50.0
            },
            "expected_output": "走时场、4条射线路径、到达时间",
            "use_case": "快速走时计算"
        }
    ],
    physical_basis=["Eikonal方程", "Fast Marching Method", "几何光学近似", "初至波"],
    mathematical_formulation="|∇T| = 1/c, FMM求解走时场",
    dependencies=["pykonal>=0.3.0", "numpy", "scipy"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=3,
    assumptions=["高频近似", "初至波", "各向同性", "射线近似"],
    limitations=["仅2D", "无波形振幅", "无多次波", "复杂构造中精度降低"],
    quality_metrics=["走时场连续性", "射线路径合理性", "速度场一致性"],
    references=["Sethian (1996). A fast marching level set method. PNAS, 93(4), 1591-1595."],
    mcp_enabled=False
)

# Phase 10: Reflectivity Method 1D
REFLECTIVITY_METHOD_1D_METADATA = create_skill_metadata(
    id="reflectivity_method_1d",
    name="1D反射率法",
    name_en="1D Reflectivity Method",
    category=SkillCategory.SEISMIC,
    short_description="基于反射率法的1D层状介质合成地震记录生成，频率域精确计算",
    detailed_description="""
    1D反射率法工具，基于频率域反射率法计算层状介质中的合成地震记录。

    核心功能：
    - 频率域反射率法计算
    - 反射/透射系数计算（Z阻抗对比）
    - Ricker小波震源
    - 包含多次反射（free-surface multiples）
    - 适用于任意层数1D模型
    - 计算速度快（<1秒）

    物理方程：R = (Z₂-Z₁)/(Z₂+Z₁), T = 2Z₂/(Z₂+Z₁)
    适用于层状模型理论地震记录、AVO分析、地震解释验证。
    """,
    use_cases=[
        "层状地质模型的理论地震记录生成",
        "AVO/AVA分析前期研究",
        "地震解释辅助（正演建模验证）",
        "地层反射特征分析",
        "快速合成记录（教学演示）"
    ],
    examples=[{
        "description": "3层模型合成地震记录",
        "parameters": {
            "layer_vp": [2000.0, 3000.0, 4000.0],
            "layer_vs": [1155.0, 1732.0, 2309.0],
            "layer_rho": [2000.0, 2200.0, 2400.0],
            "layer_thickness": [100.0, 200.0, 1e10],
            "time_samples": 1000,
            "dt": 0.001,
            "source_frequency": 30.0,
            "max_multiples": 2
        },
        "expected_output": "合成地震记录，包含初至波和多次反射",
        "use_case": "层状模型理论地震记录"
    }],
    physical_basis=[
        "反射/透射系数（Zoeppritz简化）",
        "阻抗对比：Z = ρ × vₚ",
        "传播矩阵法（Propagator Matrix）",
        "频率域合成 + 逆FFT"
    ],
    mathematical_formulation="R = (Z₂-Z₁)/(Z₂+Z₁), T = 2Z₂/(Z₂+Z₁), 频率域卷积 + IFFT",
    dependencies=["numpy", "scipy"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=3,
    assumptions=[
        "水平层状介质",
        "垂直入射（当前版本）",
        "仅P波（忽略S波转换）",
        "完美弹性（无衰减）",
        "无横向变速"
    ],
    limitations=[
        "仅1D（无2D/3D支持）",
        "仅垂直入射",
        "无S波转换",
        "无衰减/品质因子Q",
        "不适用于复杂构造"
    ],
    references=[
        "Kennett, B.L.N. (1983). Seismic Wave Propagation in Stratified Media.",
        "Fuchs & Müller (1971). Computation of synthetic seismograms."
    ],
    mcp_enabled=False
)

# ============================================================================
# Week 2-3: Extended Tools (Model Builders, Wavefield Analysis, QC, Visualization)
# ============================================================================

# 13. Velocity Model Loader (Week 2 Day 9)
VELOCITY_MODEL_LOADER_METADATA = create_skill_metadata(
    id="velocity_model_loader",
    name="速度模型加载器",
    name_en="Velocity Model Loader",
    category=SkillCategory.SEISMIC,
    short_description="从多种来源加载或创建2D速度模型（层状、梯度、标准模型、文件、自定义）",
    detailed_description="""
    速度模型加载器，支持从多种来源创建2D速度模型。

    支持的模型类型：
    - Layered Model：层状模型（指定各层速度和厚度）
    - Gradient Model：梯度模型（线性或指数速度变化）
    - Standard Models：标准模型库（two_layer, three_layer, gradient_simple, homogeneous）
    - File Loading：从JSON文件加载
    - Custom Uniform：自定义均匀速度模型

    适用于地震正演建模、速度分析、合成数据生成。
    """,
    use_cases=[
        "地震正演建模前的模型准备",
        "速度模型快速原型设计",
        "教学演示（标准模型）",
        "从文件加载已有模型",
        "自定义速度模型生成"
    ],
    examples=[
        {
            "description": "创建三层速度模型",
            "parameters": {
                "source": "layered",
                "layers": [[2000, 100], [3000, 200], [4000, 300]],
                "nx": 100,
                "nz": 60,
                "dx": 10.0,
                "dz": 10.0
            },
            "expected_output": "JSON格式的速度模型（velocity数组、网格参数、统计信息）",
            "use_case": "沉积盆地建模"
        },
        {
            "description": "线性梯度模型",
            "parameters": {
                "source": "gradient",
                "v0": 2000,
                "gradient": 0.5,
                "gradient_type": "linear",
                "nx": 100,
                "nz": 100
            },
            "expected_output": "线性速度递增模型",
            "use_case": "速度分析"
        }
    ],
    physical_basis=["层状介质假设", "沉积盆地压实规律", "速度随深度递增"],
    mathematical_formulation="v(z) = const (层状), v(z) = v0 + gradient×z (线性梯度), v(z) = v0×exp(gradient×z) (指数梯度)",
    dependencies=["numpy"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=1,
    assumptions=[
        "2D均匀网格",
        "层内速度恒定（层状模型）",
        "速度正值且通常递增",
        "无横向变速（梯度模型）"
    ],
    limitations=[
        "最大支持1000×1000网格",
        "不支持3D模型",
        "不考虑速度各向异性",
        "不支持复杂地质构造（如断层、褶皱）"
    ],
    quality_metrics=["速度值 > 0", "速度范围合理（300-8000 m/s）"],
    references=[
        "Sheriff & Geldart (1995). Exploration Seismology. Cambridge University Press."
    ],
    mcp_enabled=True
)

# 14. Density Model Builder (Week 2 Day 9)
DENSITY_MODEL_BUILDER_METADATA = create_skill_metadata(
    id="density_model_builder",
    name="密度模型构建器",
    name_en="Density Model Builder",
    category=SkillCategory.SEISMIC,
    short_description="从速度模型生成密度模型（支持Gardner、Ludwig-Nafe、Brocher经验关系）",
    detailed_description="""
    密度模型构建器，基于速度-密度经验关系从速度模型生成密度模型。

    支持的经验关系：
    - Gardner's Relation：ρ = 1.741 × (vp/1000)^0.25（最常用，SI单位校准）
    - Ludwig-Nafe Relation：适用于海洋沉积物
    - Brocher's Relation：5次多项式拟合，适用于地壳岩石（1.5-8.5 km/s）
    - Constant Density：常数密度（用于快速测试）

    适用于声波/弹性波正演建模、AVO分析、地震阻抗反演。
    """,
    use_cases=[
        "从速度模型生成密度模型（正演建模前准备）",
        "AVO分析所需的密度参数估算",
        "地震阻抗计算",
        "教学演示（速度-密度关系）"
    ],
    examples=[
        {
            "description": "使用Gardner关系生成密度模型",
            "parameters": {
                "velocity_model_json": '{"velocity": [[2000, 3000], [4000, 5000]], "nx": 2, "nz": 2}',
                "relation": "gardner",
                "output_unit": "kg/m3"
            },
            "expected_output": "密度模型JSON（density数组、统计信息、中文解释）",
            "use_case": "沉积盆地密度模型"
        }
    ],
    physical_basis=[
        "Gardner关系：ρ = 1.741 × (vp/1000)^0.25",
        "Ludwig-Nafe关系：ρ = 1.0 + 0.7v（v单位：km/s）",
        "Brocher关系：5次多项式拟合"
    ],
    mathematical_formulation="ρ = 1.741 × (vp/1000)^0.25（Gardner，SI单位）",
    dependencies=["numpy"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=1,
    assumptions=[
        "速度-密度经验关系在目标区域有效",
        "速度模型为纵波速度（Vp）",
        "密度与速度存在统计相关性"
    ],
    limitations=[
        "经验关系仅为统计平均，存在误差",
        "不适用于特殊岩性（如盐岩）",
        "不考虑孔隙度、流体饱和度等因素",
        "Gardner关系在超高速（>6 km/s）精度降低"
    ],
    quality_metrics=["密度值 > 0", "密度范围合理（1000-4000 kg/m³）"],
    references=[
        "Gardner, G.H.F. et al. (1974). Formation velocity and density—the diagnostic basics for stratigraphic traps.",
        "Brocher, T.M. (2005). Empirical relations between elastic wavespeeds and density in the Earth's crust."
    ],
    mcp_enabled=True
)

# 15. Seismic Trace Analyzer (Week 2 Day 10-11)
SEISMIC_TRACE_ANALYZER_METADATA = create_skill_metadata(
    id="seismic_trace_analyzer",
    name="地震道分析器",
    name_en="Seismic Trace Analyzer",
    category=SkillCategory.DATA_PROCESSING,
    short_description="分析1D地震时间序列（初至拾取、振幅统计、频率分析、能量计算）",
    detailed_description="""
    地震道分析器，提供1D地震时间序列的详细分析。

    核心分析功能：
    - 初至拾取（first break picking）：自适应阈值算法
    - 振幅统计：最大值、RMS、峰峰值
    - 频率分析：FFT主频、频带估算
    - 能量计算：总能量、时窗能量

    适用于正演结果分析、地震数据质量检查、波场特征提取。
    """,
    use_cases=[
        "正演模拟结果分析（地震记录特征提取）",
        "地震数据质量检查",
        "初至时间自动拾取",
        "震源频率验证",
        "振幅异常检测"
    ],
    examples=[
        {
            "description": "分析Ricker小波地震道",
            "parameters": {
                "trace_data": "[0.0, 0.1, ..., -0.2, 0.0]",
                "dt": 0.001,
                "threshold_factor": 3.0
            },
            "expected_output": "初至时间、主频、振幅统计、能量分析",
            "use_case": "震源子波分析"
        }
    ],
    physical_basis=["快速傅里叶变换（FFT）", "自适应阈值初至拾取", "RMS振幅"],
    mathematical_formulation="主频 = argmax(|FFT(trace)|), RMS = sqrt(mean(trace²)), 初至 = first(|trace| > threshold)",
    dependencies=["numpy", "scipy"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=2,
    assumptions=[
        "采样率满足Nyquist准则",
        "噪声水平可从前10%窗口估计",
        "信号为因果（初至拾取假设）"
    ],
    limitations=[
        "仅支持1D时间序列（不支持多道分析）",
        "初至拾取在低信噪比时可能失效",
        "频率分析受采样率和记录长度限制"
    ],
    quality_metrics=["采样率 > 2×主频", "初至检测信噪比 > 3"],
    mcp_enabled=True
)

# 16. Wavefield Snapshot Analyzer (Week 2 Day 10-11)
WAVEFIELD_SNAPSHOT_ANALYZER_METADATA = create_skill_metadata(
    id="wavefield_snapshot_analyzer",
    name="波场快照分析器",
    name_en="Wavefield Snapshot Analyzer",
    category=SkillCategory.DATA_PROCESSING,
    short_description="分析2D波场空间分布（振幅统计、能量分布、波前位置、空间覆盖）",
    detailed_description="""
    波场快照分析器，提供2D波场空间分布的详细分析。

    核心分析功能：
    - 波场振幅统计：最大值、RMS、空间分布
    - 能量分布：空间积分、能量密度
    - 波前位置估算：最大振幅位置
    - 空间覆盖范围：有效波场区域

    适用于FDTD正演结果分析、波场传播可视化、数值模拟验证。
    """,
    use_cases=[
        "FDTD正演波场快照分析",
        "波前传播路径追踪",
        "波场能量分布检查",
        "数值频散检测",
        "边界反射分析"
    ],
    examples=[
        {
            "description": "分析Gaussian脉冲波场",
            "parameters": {
                "wavefield_json": '{"wavefield": [[...], [...]], "nx": 100, "nz": 50}',
                "dx": 10.0,
                "dz": 10.0
            },
            "expected_output": "波场振幅统计、最大振幅位置、总能量、空间覆盖率",
            "use_case": "波场质量检查"
        }
    ],
    physical_basis=["波场空间积分", "能量密度计算", "振幅峰值检测"],
    mathematical_formulation="总能量 = ∫∫ u²(x,z) dx dz, RMS = sqrt(mean(u²))",
    dependencies=["numpy"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=2,
    assumptions=[
        "2D均匀网格",
        "波场数据为压力场或位移场",
        "网格间距已知"
    ],
    limitations=[
        "仅支持2D波场（不支持3D）",
        "不区分不同波型（P波/S波）",
        "大规模波场（>10000×10000）可能内存不足"
    ],
    quality_metrics=["波场连续性", "能量守恒偏差 < 5%"],
    mcp_enabled=True
)

# 17. Model Quality Checker (Week 2 Day 12-13)
MODEL_QUALITY_CHECKER_METADATA = create_skill_metadata(
    id="model_quality_checker",
    name="模型质量检查器",
    name_en="Model Quality Checker",
    category=SkillCategory.DATA_PROCESSING,
    short_description="检查速度/密度模型的物理合理性和数值质量（正演模拟前预检查）",
    detailed_description="""
    模型质量检查器，在正演模拟前验证模型的物理合理性和数值质量。

    检查项目：
    - 速度范围检查：合理范围300-8000 m/s
    - 密度范围检查：合理范围1000-4000 kg/m³
    - 梯度平滑性检查：检测大于50%的突变
    - 异常值检测：超过3σ的值
    - 速度-密度相关性：物理一致性验证

    输出分级诊断：PASS/WARNING/FAIL + 详细问题报告。
    """,
    use_cases=[
        "正演模拟前模型质量预检查",
        "模型参数合理性验证",
        "模型构建后的质量控制",
        "异常值和数值错误检测"
    ],
    examples=[
        {
            "description": "检查层状速度模型质量",
            "parameters": {
                "velocity_model_json": '{"velocity": [[2000, 3000], [4000, 5000]], "nx": 2, "nz": 2}',
                "density_model_json": None
            },
            "expected_output": "质量状态（PASS/WARNING/FAIL）、问题列表、统计信息、建议",
            "use_case": "正演前质量检查"
        }
    ],
    physical_basis=["地球物理速度范围", "密度范围", "梯度平滑性准则"],
    mathematical_formulation="梯度 = |Δv| / v, 异常值 = |v - mean| > 3σ",
    dependencies=["numpy"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=1,
    assumptions=[
        "速度/密度应在地球物理合理范围内",
        "相邻网格点速度变化通常<50%",
        "速度-密度应满足经验关系（如果两者都提供）"
    ],
    limitations=[
        "仅检查数值合理性，不保证地质合理性",
        "阈值为经验值，可能不适用于所有场景",
        "不检查模型的地质构造合理性"
    ],
    quality_metrics=[
        "速度范围：500-6000 m/s (PASS), 300-500或6000-8000 (WARNING), <300或>8000 (FAIL)",
        "梯度变化：<30% (PASS), 30-50% (WARNING), >50% (FAIL)"
    ],
    mcp_enabled=True
)

# 18. Simulation Quality Validator (Week 2 Day 12-13)
SIMULATION_QUALITY_VALIDATOR_METADATA = create_skill_metadata(
    id="simulation_quality_validator",
    name="模拟质量验证器",
    name_en="Simulation Quality Validator",
    category=SkillCategory.DATA_PROCESSING,
    short_description="验证正演模拟结果的数值稳定性和物理合理性（正演后质量验证）",
    detailed_description="""
    模拟质量验证器，在正演模拟后验证结果的数值稳定性和物理合理性。

    检查项目：
    - 数值稳定性检查：NaN、Inf检测
    - 振幅合理性检查：1e-10 到 1e6范围
    - 能量守恒检查：时间序列能量一致性
    - 因果性检查：时间序列起始10%应低能量
    - 动态范围检查：<120 dB
    - FDTD数值频散检测（可选）

    输出分级诊断：PASS/WARNING/FAIL + 详细问题报告。
    """,
    use_cases=[
        "正演模拟后结果质量验证",
        "数值不稳定性检测（NaN/Inf）",
        "物理合理性检查（因果性、能量守恒）",
        "FDTD模拟质量评估"
    ],
    examples=[
        {
            "description": "验证Ricker小波地震记录",
            "parameters": {
                "simulation_result_json": '{"seismogram": [0.0, 0.1, ..., -0.2, 0.0]}',
                "dt": 0.001
            },
            "expected_output": "质量状态（PASS/WARNING/FAIL）、NaN/Inf检测、振幅统计、因果性检查",
            "use_case": "正演后质量验证"
        }
    ],
    physical_basis=["数值稳定性理论", "能量守恒定律", "因果性原则"],
    mathematical_formulation="NaN检测：any(isnan(data)), 因果性：E_initial < 0.1×E_total",
    dependencies=["numpy"],
    computational_cost=ComputationalCost.LOW,
    difficulty_level=1,
    assumptions=[
        "模拟结果为时间序列或2D波场",
        "因果性假设：信号起始部分应低能量",
        "能量应守恒（误差<5%）"
    ],
    limitations=[
        "仅检查数值质量，不验证物理准确性",
        "阈值为经验值，可能需要调整",
        "不检查相位、频散等高级特性"
    ],
    quality_metrics=[
        "NaN/Inf：无 (PASS), 存在 (FAIL)",
        "振幅范围：1e-10到1e6 (PASS), 边界附近 (WARNING), 超出 (FAIL)",
        "因果性：初始能量<10% (PASS), 10-50% (WARNING), >50% (FAIL)"
    ],
    mcp_enabled=True
)

# 19. Velocity Model Plotter (Week 3 Day 15-16)
VELOCITY_MODEL_PLOTTER_METADATA = create_skill_metadata(
    id="velocity_model_plotter",
    name="速度模型绘图器",
    name_en="Velocity Model Plotter",
    category=SkillCategory.VISUALIZATION,
    short_description="可视化2D速度/密度模型（彩色图、颜色条、物理单位标注）",
    detailed_description="""
    速度模型绘图器，提供专业的2D速度/密度模型可视化。

    核心功能：
    - 彩色图（pcolormesh）+ 颜色条
    - 支持多种colormap（jet, viridis, seismic等）
    - 坐标轴标注（物理单位：米）
    - PNG输出（150 DPI高清）
    - 自动检测模型类型（velocity/density）
    - 自定义标题和输出路径
    - **支持1D层状模型和2D网格模型两种格式**

    **重要**: 直接传递 velocity_model_builder 或 density_model_builder 的 'results' 字段，无需手动转换格式。

    适用于模型展示、报告制作、教学演示。
    """,
    use_cases=[
        "速度/密度模型可视化展示",
        "正演建模报告制作",
        "教学演示",
        "模型质量检查（视觉验证）"
    ],
    examples=[
        {
            "description": "可视化层状速度模型（从velocity_model_builder获取）",
            "parameters": {
                "model_json": '{"velocities": [2000, 3000, 4000], "thicknesses": [100, 200, 300], "depths": [0, 100, 300, 600], "num_layers": 3}',
                "title": "Layered Velocity Model",
                "cmap": "jet",
                "output_path": None
            },
            "expected_output": "PNG图像文件路径、模型统计信息、图像元数据",
            "use_case": "模型可视化"
        }
    ],
    physical_basis=["2D彩色图可视化", "颜色映射理论"],
    mathematical_formulation="pcolormesh(x, z, model)",
    dependencies=["matplotlib", "numpy"],
    computational_cost=ComputationalCost.MEDIUM,
    difficulty_level=1,
    assumptions=[
        "2D均匀网格",
        "模型数据为速度或密度",
        "matplotlib Agg后端可用（无GUI依赖）"
    ],
    limitations=[
        "仅支持2D模型（不支持3D）",
        "大规模模型（>1000×1000）绘图较慢",
        "不支持交互式可视化"
    ],
    quality_metrics=["图像分辨率 150 DPI", "颜色条清晰可读"],
    mcp_enabled=True
)

# 20. Seismogram Plotter (Week 3 Day 15-16)
SEISMOGRAM_PLOTTER_METADATA = create_skill_metadata(
    id="seismogram_plotter",
    name="地震记录绘图器",
    name_en="Seismogram Plotter",
    category=SkillCategory.VISUALIZATION,
    short_description="可视化地震记录（Wiggle图、彩色图、组合图，支持单道或多道）",
    detailed_description="""
    地震记录绘图器，提供专业的地震数据可视化。

    核心功能：
    - Wiggle plot：经典波形图
    - Image plot：彩色图
    - Both模式：同时显示wiggle和image
    - 支持单道或多道地震记录
    - 自动振幅缩放和截断
    - PNG输出（150 DPI高清）

    适用于地震数据展示、正演结果可视化、数据质量检查。
    """,
    use_cases=[
        "地震记录可视化展示",
        "正演模拟结果展示",
        "地震数据质量检查",
        "教学演示（波形分析）"
    ],
    examples=[
        {
            "description": "可视化单道Ricker小波",
            "parameters": {
                "seismogram_json": '{"trace": [0.0, 0.1, ..., -0.2, 0.0], "dt": 0.001}',
                "plot_type": "wiggle",
                "title": "Ricker Wavelet",
                "output_path": None
            },
            "expected_output": "PNG图像文件路径、数据统计信息、图像元数据",
            "use_case": "单道波形可视化"
        },
        {
            "description": "可视化多道地震记录",
            "parameters": {
                "seismogram_json": '{"traces": [[...], [...], ...], "dt": 0.001, "dx": 10.0}',
                "plot_type": "both",
                "clip_percentile": 98.0
            },
            "expected_output": "Wiggle+Image组合图",
            "use_case": "多道地震记录分析"
        }
    ],
    physical_basis=["Wiggle plot地震学标准可视化", "振幅归一化", "百分位数截断"],
    mathematical_formulation="trace_normalized = trace / max(|trace|), trace_scaled = trace_normalized × scale + offset",
    dependencies=["matplotlib", "numpy"],
    computational_cost=ComputationalCost.MEDIUM,
    difficulty_level=1,
    assumptions=[
        "采样率和时间长度已知",
        "所有道具有相同采样率",
        "matplotlib Agg后端可用（无GUI依赖）"
    ],
    limitations=[
        "仅支持2D显示（不支持3D体数据）",
        "大数据量（>10000道）可能导致内存不足",
        "不支持交互式道编辑"
    ],
    quality_metrics=["图像分辨率 150 DPI", "波形清晰可读"],
    mcp_enabled=True
)


# ============================================================================
# 元数据映射字典
# ============================================================================

TOOL_METADATA_MAP = {
    "seismic_forward_modeling": SEISMIC_FORWARD_METADATA,
    "gravity_field_modeling": GRAVITY_FIELD_METADATA,
    "geophysical_data_processing": DATA_PROCESSING_METADATA,
    "simulate_seismic_cmp_gather": CMP_GATHER_METADATA,
    "apply_nmo_correction": NMO_CORRECTION_METADATA,
    "visualize_seismic_gather": VISUALIZE_GATHER_METADATA,
    "query_geophysical_knowledge": KNOWLEDGE_QUERY_METADATA,
    "search": SEARCH_TOOL_METADATA,
    "velocity_model_builder": VELOCITY_MODEL_BUILDER_METADATA,  # Phase 9.1
    "seismic_forward_1d": SEISMIC_FORWARD_1D_METADATA,  # Phase 9.1
    "acoustic_wave_forward_2d": ACOUSTIC_WAVE_FORWARD_2D_METADATA,  # Phase 10
    "ray_tracing_solver": RAY_TRACING_SOLVER_METADATA,  # Phase 10
    "reflectivity_method_1d": REFLECTIVITY_METHOD_1D_METADATA,  # Phase 10
    # Week 2-3: Extended Tools
    "velocity_model_loader": VELOCITY_MODEL_LOADER_METADATA,  # Week 2 Day 9
    "density_model_builder": DENSITY_MODEL_BUILDER_METADATA,  # Week 2 Day 9
    "seismic_trace_analyzer": SEISMIC_TRACE_ANALYZER_METADATA,  # Week 2 Day 10-11
    "wavefield_snapshot_analyzer": WAVEFIELD_SNAPSHOT_ANALYZER_METADATA,  # Week 2 Day 10-11
    "model_quality_checker": MODEL_QUALITY_CHECKER_METADATA,  # Week 2 Day 12-13
    "simulation_quality_validator": SIMULATION_QUALITY_VALIDATOR_METADATA,  # Week 2 Day 12-13
    "velocity_model_plotter": VELOCITY_MODEL_PLOTTER_METADATA,  # Week 3 Day 15-16
    "seismogram_plotter": SEISMOGRAM_PLOTTER_METADATA,  # Week 3 Day 15-16
}


# ============================================================================
# 便捷访问函数
# ============================================================================

def get_tool_metadata(tool_name: str):
    """获取指定工具的元数据

    Args:
        tool_name: 工具名称

    Returns:
        SkillMetadata 或 None
    """
    return TOOL_METADATA_MAP.get(tool_name)


def get_all_tool_metadatas():
    """获取所有工具元数据列表

    Returns:
        元数据列表
    """
    return list(TOOL_METADATA_MAP.values())


__all__ = [
    "TOOL_METADATA_MAP",
    "get_tool_metadata",
    "get_all_tool_metadatas",
    # 单独的元数据
    "SEISMIC_FORWARD_METADATA",
    "GRAVITY_FIELD_METADATA",
    "DATA_PROCESSING_METADATA",
    "CMP_GATHER_METADATA",
    "NMO_CORRECTION_METADATA",
    "VISUALIZE_GATHER_METADATA",
    "KNOWLEDGE_QUERY_METADATA",
    "SEARCH_TOOL_METADATA",
    "VELOCITY_MODEL_BUILDER_METADATA",  # Phase 9.1
    "SEISMIC_FORWARD_1D_METADATA",  # Phase 9.1
    "ACOUSTIC_WAVE_FORWARD_2D_METADATA",  # Phase 10
    "RAY_TRACING_SOLVER_METADATA",  # Phase 10
    "REFLECTIVITY_METHOD_1D_METADATA",  # Phase 10
    # Week 2-3: Extended Tools
    "VELOCITY_MODEL_LOADER_METADATA",  # Week 2 Day 9
    "DENSITY_MODEL_BUILDER_METADATA",  # Week 2 Day 9
    "SEISMIC_TRACE_ANALYZER_METADATA",  # Week 2 Day 10-11
    "WAVEFIELD_SNAPSHOT_ANALYZER_METADATA",  # Week 2 Day 10-11
    "MODEL_QUALITY_CHECKER_METADATA",  # Week 2 Day 12-13
    "SIMULATION_QUALITY_VALIDATOR_METADATA",  # Week 2 Day 12-13
    "VELOCITY_MODEL_PLOTTER_METADATA",  # Week 3 Day 15-16
    "SEISMOGRAM_PLOTTER_METADATA",  # Week 3 Day 15-16
]

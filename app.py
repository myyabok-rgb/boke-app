import streamlit as st
import math

# ==========================================
# 0. 博克智能材料数据库
# ==========================================
MATERIAL_DB = {
    "S30408 (304)": {"std_stress": 137.0, "desc": "最常用的奥氏体不锈钢"},
    "S31603 (316L)": {"std_stress": 117.0, "desc": "耐腐蚀强但太软，最适合强化"},
    "S30403 (304L)": {"std_stress": 117.0, "desc": "低碳版304"},
    "S32168 (321)": {"std_stress": 137.0, "desc": "含钛不锈钢"}
}

# 常用标准封头模具库 (DN)
STD_HEAD_LIST = [
    600, 800, 1000, 1200, 1400, 1600, 1800, 
    2000, 2200, 2400, 2500, 2600, 2800, 3000, 3200
]

# ==========================================
# 1. 核心计算函数
# ==========================================
def calculate_gb150_thickness(p_design, diameter, stress, weld_eff=0.85, c=1.3):
    numerator = p_design * diameter
    denominator = 2 * stress * weld_eff - p_design
    if denominator <= 0: return 999.9
    return (numerator / denominator) + c

# ==========================================
# 2. 界面配置
# ==========================================
st.set_page_config(page_title="博克智能·双模工艺终端", page_icon="🏭", layout="wide")

st.markdown("""
<style>
    .header-box { background-color: #2c3e50; color: white; padding: 15px; border-radius: 5px; text-align: center; margin-bottom: 20px;}
    .money-card { background-color: #d1e7dd; border-left: 5px solid #198754; padding: 15px; border-radius: 8px; }
    .work-card { background-color: #fff3cd; border-left: 5px solid #ffc107; padding: 15px; border-radius: 8px; margin-top: 10px; }
    .step-box { background-color: #f8f9fa; border: 1px solid #dee2e6; padding: 10px; margin-bottom: 5px; border-radius: 5px; }
    .big-num { font-size: 22px; font-weight: bold; }
    .mode-tag { background-color: #007bff; color: white; padding: 2px 6px; border-radius: 4px; font-size: 12px; }
</style>
""", unsafe_allow_html=True)

st.title("🏭 博克智能 · 整体强化工艺终端 (双模版)")

# ==========================================
# 3. 侧边栏：参数输入
# ==========================================
with st.sidebar:
    st.header("1. 工艺模式选择")
    # 新增：模式切换
    calc_mode = st.radio(
        "定径方式",
        ("模式A: 指定成品内径 (需定制封头)", "模式B: 选用标准封头 (推荐)"),
        index=1
    )
    
    st.header("2. 设备参数")
    vol = st.number_input("容积 (m³)", value=10.0)
    p_work = st.number_input("工作压力 (MPa)", value=2.0, step=0.1)
    
    # 根据模式显示不同的输入框
    if "模式A" in calc_mode:
        st.info("ℹ️ 逆向计算：根据想要的成品尺寸，反推下料尺寸。")
        input_dia = st.number_input("目标成品内径 (mm)", value=2200.0, step=100.0)
    else:
        st.success("✅ 正向计算：直接使用标准模具，计算拉伸后变成多大。")
        input_dia = st.selectbox("选择标准封头模具 (DN)", STD_HEAD_LIST, index=8) # 默认选中2200

    st.header("3. 材质与强度")
    mat_name = st.selectbox("选择材质", list(MATERIAL_DB.keys()))
    mat_data = MATERIAL_DB[mat_name]
    stress_std = st.number_input("标准许用应力 (MPa)", value=mat_data['std_stress'])
    stress_cs = st.number_input("强化后许用应力 (MPa)", value=233.0)
    target_yield = stress_cs * 1.5 
    
    st.header("4. 工艺设定")
    strain_rate_pct = st.slider("设定应变率 (%)", 3.0, 5.0, 4.0)

# ==========================================
# 4. 后台计算逻辑 (双模分支)
# ==========================================
p_design = p_work * 1.1
strain_rate = strain_rate_pct / 100.0

if "模式A" in calc_mode:
    # --- 模式A：逆向 (Old V35.1) ---
    dia_final = input_dia              # 用户输入的是最终想要的
    dia_pre = dia_final / (1 + strain_rate) # 算出要缩小的尺寸
    head_desc = f"定制非标 φ{dia_pre:.0f} mm"
    dia_note = f"下料需缩小至 {dia_pre:.1f}mm"
else:
    # --- 模式B：正向 (New Standard) ---
    dia_pre = float(input_dia)         # 用户输入的是采购的标品
    dia_final = dia_pre * (1 + strain_rate) # 算出最终会变成多大
    head_desc = f"标准 DN{int(dia_pre)}"
    dia_note = f"成品将胀大至 {dia_final:.1f}mm"

# 统一进行壁厚计算
t_std_calc = calculate_gb150_thickness(p_design, dia_final, stress_std)
t_std_plate = math.ceil(t_std_calc) 
if t_std_plate % 2 != 0: t_std_plate += 1 

t_cs_calc = calculate_gb150_thickness(p_design, dia_final, stress_cs)
t_cs_plate = math.ceil(t_cs_calc) 
if t_cs_plate % 2 != 0: t_cs_plate += 1

# 成本计算 (高度估算)
height = 2800 
area = 3.14159 * dia_final * height / 1e6 
money_saved = (area * t_std_plate * 7.93 - area * t_cs_plate * 7.93) * 25

# 施工压力计算 Pk
# Pk = (2 * t * yield) / (D_pre + t) -> 用强化前的尺寸算打压
pk_pressure = (2 * t_cs_plate * target_yield) / (dia_pre + t_cs_plate)
p_yield_start = pk_pressure * 0.7 

# ==========================================
# 5. 界面展示
# ==========================================

# --- 第一部分：效益核算 ---
st.markdown("### 💰 第一步：降本效益核算")
c1, c2, c3 = st.columns(3)
with c1:
    st.info(f"传统板厚 (原厂)")
    st.metric("需采购", f"{t_std_plate:.0f} mm")
with c2:
    st.success(f"强化板厚 (强化)")
    st.metric("需采购", f"{t_cs_plate:.0f} mm")
with c3:
    st.markdown(f"""
    <div class="money-card">
        <h4>🎉 筒体省钱</h4>
        <span class="big-num" style="color:#d63031">¥ {money_saved:,.0f}</span>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# --- 第二部分：车间施工单 ---
st.markdown(f"### 🛠️ 第二步：整体强化施工单 (模式：{'标准封头' if '模式B' in calc_mode else '定制封头'})")

with st.container():
    st.markdown(f"""
    <div class="header-box">
        <h3>📄 整体应变强化任务单</h3>
        <p>设备编号：BOKE-{int(vol)}m3-CS · 材质：{mat_name}</p>
    </div>
    """, unsafe_allow_html=True)

    col_a, col_b = st.columns([1, 1.5])
    
    # 动态生成物料说明
    if "模式B" in calc_mode:
        # 标准封头模式显示
        material_html = f"""
        <ul>
            <li><strong>采购板厚：</strong> <span class="big-num">{t_cs_plate} mm</span></li>
            <li><strong>★ 封头采购：</strong> <span class="big-num" style="color:#28a745">{head_desc}</span></li>
            <li><strong>★ 筒体下料：</strong> 卷制内径 <span style="font-weight:bold; color:#28a745">φ{dia_pre:.0f} mm</span></li>
            <li><small>优势：直接使用标准模具，无开模费。</small></li>
        </ul>
        """
    else:
        # 定制封头模式显示
        material_html = f"""
        <ul>
            <li><strong>采购板厚：</strong> <span class="big-num">{t_cs_plate} mm</span></li>
            <li><strong>★ 封头采购：</strong> <span class="big-num" style="color:#d63031">{head_desc}</span></li>
            <li><strong>★ 筒体下料：</strong> 卷制内径 <span style="font-weight:bold; color:#d63031">φ{dia_pre:.1f} mm</span></li>
            <li><small>注意：必须按预缩尺寸定制，严禁买成品！</small></li>
        </ul>
        """

    with col_a:
        st.markdown(f"""
        <div class="work-card">
            <h4>1️⃣ 关键物料准备</h4>
            {material_html}
        </div>
        
        <div class="work-card" style="border-left-color: #0d6efd; background-color: #cfe2ff;">
            <h4>2️⃣ 压力设定 (Pk)</h4>
            <ul>
                <li><strong>目标屈服强度：</strong> {target_yield:.0f} MPa</li>
                <li><strong>★ 最终打压压力：</strong> <span class="big-num" style="color:#0d6efd">{pk_pressure:.2f} MPa</span></li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with col_b:
        st.markdown("#### 3️⃣ 整体强化 SOP (一步到位)")
        st.markdown(f"""
        <div class="step-box">
            <strong>步骤一：整体组焊</strong><br>
            将 φ{dia_pre:.0f}mm 筒体与 <strong>{head_desc}</strong> 直接组对焊接。完成所有探伤检测。
        </div>
        <div class="step-box">
            <strong>步骤二：注水查漏</strong><br>
            注满水排气，升压至 0.5 MPa，检查所有焊缝（含环缝）无渗漏。
        </div>
        <div class="step-box">
            <strong>步骤三：塑性爬坡 ({p_yield_start:.2f} MPa)</strong><br>
            缓慢升压至 {p_yield_start:.2f} MPa，材料开始屈服，筒体和封头同步开始“膨胀”。
        </div>
        <div class="step-box" style="background-color: #fff3cd; border: 1px solid #ffecb5;">
            <strong>步骤四：保压定型 ({pk_pressure:.2f} MPa)</strong><br>
            升压至目标压力 <strong>{pk_pressure:.2f} MPa</strong>，停泵<b>保压 45-60 分钟</b>。<br>
            <small>注：{dia_note}，属于正常现象。</small>
        </div>
        <div class="step-box" style="background-color: #d4edda; border: 1px solid #c3e6cb;">
            <strong>步骤五：完工测量</strong><br>
            卸压。测量筒体内径是否达到 <strong>{dia_final:.1f} mm</strong>。无需切割封头，直接转下道工序。
        </div>
        """, unsafe_allow_html=True)
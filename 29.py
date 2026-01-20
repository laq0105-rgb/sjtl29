import streamlit as st
import math

# 1. 页面基本配置
st.set_page_config(page_title="矿热炉参数一体化自由推演", layout="wide")

# 2. 密码保护逻辑 (密码: tl343005)
if "password_correct" not in st.session_state:
    st.session_state["password_correct"] = False

if not st.session_state["password_correct"]:
    st.markdown("<h3 style='text-align: center;'>系统安全验证</h3>", unsafe_allow_html=True)
    _, center_col, _ = st.columns([1, 1, 1])
    with center_col:
        input_pwd = st.text_input("请输入访问授权密码", type="password")
        if st.button("确认登录"):
            if input_pwd == "tl343005":
                st.session_state["password_correct"] = True
                st.rerun()
            else:
                st.error("密码错误")
    st.stop()

# 3. 界面样式
st.markdown("""
    <style>
    div[data-testid="stMetricContainer"] { background-color: #ffffff; border: 1px solid #e2e8f0; padding: 10px; border-radius: 4px; }
    .stNumberInput label { font-size: 0.85em; font-weight: 600; color: #475569; }
    h2, h5 { color: #1e293b; border-left: 4px solid #3b82f6; padding-left: 10px; }
    </style>
    """, unsafe_allow_html=True)

st.markdown("<h2 style='text-align: center; border:none;'>矿热炉参数全自由推演一体化系统</h2>", unsafe_allow_html=True)
st.divider()

# 4. 初始化数据
if 'p_active' not in st.session_state:
    st.session_state.p_active = 36000.0  
    st.session_state.u_sys_common = 250.0 
    st.session_state.u_sys_max = 250.0    
    st.session_state.cos_phi1 = 0.60     
    st.session_state.cos_phi2 = 0.85     
    st.session_state.u_cap_n = 350.0     
    st.session_state.q_unit = 70.0
    # 初始计算有效容量
    tan_diff = math.tan(math.acos(0.60)) - math.tan(math.acos(0.85))
    st.session_state.q_eff = 36000.0 * tan_diff
    st.session_state.total_steps = 40

# 5. 核心联动逻辑
def global_sync(trigger_key):
    # 只要是有功功率或功率因数变化，重新计算有效容量
    if trigger_key in ["p_active", "cos_phi1", "cos_phi2"]:
        tan_diff = math.tan(math.acos(st.session_state.cos_phi1)) - math.tan(math.acos(st.session_state.cos_phi2))
        st.session_state.q_eff = st.session_state.p_active * tan_diff

    # 手动改动有效容量反推有功功率
    elif trigger_key == "q_eff":
        tan_diff = math.tan(math.acos(st.session_state.cos_phi1)) - math.tan(math.acos(st.session_state.cos_phi2))
        if tan_diff != 0:
            st.session_state.p_active = st.session_state.q_eff / tan_diff

    # 电压自动匹配建议
    if trigger_key == "u_sys_max":
        if st.session_state.u_sys_max <= 280:
            st.session_state.u_cap_n, st.session_state.q_unit = 350.0, 70.0
        elif st.session_state.u_sys_max <= 315:
            st.session_state.u_cap_n, st.session_state.q_unit = 380.0, 84.0
        else:
            st.session_state.u_cap_n, st.session_state.q_unit = 400.0, 90.0

    # 演算安装总容量
    st.session_state.q_inst = st.session_state.q_eff * 0.99 * (st.session_state.u_cap_n**2 / st.session_state.u_sys_common**2)
    
    # 更新硬件路数
    q_step_val = st.session_state.q_unit * 6
    st.session_state.total_steps = math.ceil((st.session_state.q_inst / 3) / q_step_val)

# 6. 布局
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("##### 基础运行参数")
    st.number_input("有功功率 (kW)", key="p_active", on_change=global_sync, args=("p_active",))
    st.number_input("系统常用电压 (V)", key="u_sys_common", on_change=global_sync, args=("u_sys_common",))
    st.number_input("二次最高电压 (V)", key="u_sys_max", on_change=global_sync, args=("u_sys_max",))
    
with col2:
    st.markdown("##### 功率因数与容量")
    st.slider("自然因数 cosφ1", 0.40, 0.90, key="cos_phi1", on_change=global_sync, args=("cos_phi1",))
    st.slider("目标因数 cosφ2", 0.80, 0.98, key="cos_phi2", on_change=global_sync, args=("cos_phi2",))
    st.number_input("有效总容量 (kVar)", key="q_eff", on_change=global_sync, args=("q_eff",))
    st.number_input("安装总容量 (kVar)", key="q_inst")

with col3:
    st.markdown("##### 硬件选型指标")
    st.number_input("电容器电压 (V)", key="u_cap_n", on_change=global_sync, args=("u_cap_n",))
    st.number_input("单台容量 (kVar)", key="q_unit", on_change=global_sync, args=("q_unit",))
    st.number_input("投切路数 (每相)", key="total_steps")

st.divider()

# 7. 物理配置核算（增加偶数化逻辑）
q_step_final = st.session_state.q_unit * 6 
actual_total_q = q_step_final * st.session_state.total_steps * 3 
i_run = q_step_final / (math.sqrt(3) * st.session_state.u_sys_common / 1000)
load_pct = (i_run / 1800.0) * 100

# 核心逻辑：计算初始柜数，如果是奇数则+1变成偶数
raw_num_cabinets = math.ceil(st.session_state.total_steps / 6)
if raw_num_cabinets % 2 != 0:
    final_num_cabinets = raw_num_cabinets + 1
else:
    final_num_cabinets = raw_num_cabinets

st.markdown("##### 物理配置与安全实时核算")
res_c1, res_c2, res_c3, res_c4 = st.columns(4)
res_c1.metric("实配安装总量", f"{actual_total_q:.0f} kVar")
res_c2.metric("建议柜数 (每相)", f"{final_num_cabinets} 台")
res_c3.metric("支路运行电流", f"{i_run:.2f} A")
res_c4.metric("接触器负载率", f"{load_pct:.1f}%")

st.caption("注：演算系统逻辑已优化。建议柜数已设定为自动偶数化处理，以满足双排布置需求。")

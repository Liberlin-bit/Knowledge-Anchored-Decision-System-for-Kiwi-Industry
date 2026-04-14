import streamlit as st
import pandas as pd
import json
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


st.set_page_config(
    page_title="KADS-Kiwi 信用评估系统",
    page_icon="🥝",
    layout="wide"
)


def load_satellite_data():
    cache_file = Path("sensors/satellite_index.json")
    if cache_file.exists():
        with open(cache_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def load_synthetic_data():
    data_dir = Path("data/synthetic_data")
    csv_files = list(data_dir.glob("synthetic_pool_*.csv"))
    if csv_files:
        latest = sorted(csv_files)[-1]
        return pd.read_csv(latest)
    return None


st.title("🥝 KADS-Kiwi 信用评估系统")
st.markdown("**知识锚定型决策系统 - 猕猴桃产业金融评估**")

st.markdown("---")


tab1, tab2, tab3 = st.tabs(["📊 卫星监测", "👨‍🌾 农户管理", "🧠 贝叶斯推理"])


with tab1:
    st.header("卫星遥感监测")
    
    sat_data = load_satellite_data()
    
    if sat_data:
        st.success("✅ 卫星数据已加载")
        
        for parcel in sat_data.get('parcels', []):
            with st.expander(f"地块 {parcel.get('parcel_id', 'Unknown')}", expanded=True):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    ndvi_23 = parcel.get('ndvi_2023_aug_adjusted')
                    st.metric("2023年8月 NDVI", 
                             f"{ndvi_23:.3f}" if ndvi_23 is not None else "N/A")
                with col2:
                    ndvi_24 = parcel.get('ndvi_2024_july')
                    st.metric("2024年7月 NDVI", 
                             f"{ndvi_24:.3f}" if ndvi_24 is not None else "N/A")
                with col3:
                    trend_val = parcel.get('ndvi_trend')
                    if trend_val is not None:
                        st.metric("年度趋势", 
                                 f"{trend_val:+.3f}",
                                 delta_color="normal")
                    else:
                        st.metric("年度趋势", "N/A")
                
                st.write(f"**趋势方向:** {parcel.get('trend_direction', 'N/A')}")
    else:
        st.warning("⚠️ 请先运行卫星数据提取 (main.py)")
        st.info("运行: `python main.py --step extract`")


with tab2:
    st.header("农户数据库")
    
    df = load_synthetic_data()
    
    if df is not None:
        st.success(f"✅ 已加载 {len(df)} 条农户数据")
        
        filters = st.columns(4)
        with filters[0]:
            credit_filter = st.multiselect("信用等级", 
                                         options=df['Credit_Label'].unique())
        with filters[1]:
            fertilizer_filter = st.multiselect("肥料类型", 
                                            options=df['Fertilizer'].unique())
        with filters[2]:
            equipment_filter = st.multiselect("设备等级", 
                                             options=df['Equipment'].unique())
        with filters[3]:
            variety_filter = st.multiselect("品种", 
                                           options=df['Variety'].unique())
        
        filtered = df.copy()
        if credit_filter:
            filtered = filtered[filtered['Credit_Label'].isin(credit_filter)]
        if fertilizer_filter:
            filtered = filtered[filtered['Fertilizer'].isin(fertilizer_filter)]
        if equipment_filter:
            filtered = filtered[filtered['Equipment'].isin(equipment_filter)]
        if variety_filter:
            filtered = filtered[filtered['Variety'].isin(variety_filter)]
        
        st.dataframe(filtered, use_container_width=True)
        
        st.markdown("### 统计概览")
        stats = st.columns(4)
        with stats[0]:
            st.metric("总农户数", len(filtered))
        with stats[1]:
            st.metric("A级客户", len(filtered[filtered['Credit_Label'] == 'A']))
        with stats[2]:
            st.metric("B级客户", len(filtered[filtered['Credit_Label'] == 'B']))
        with stats[3]:
            st.metric("C级客户", len(filtered[filtered['Credit_Label'] == 'C']))
    else:
        st.warning("⚠️ 请先运行数据合成")
        st.info("运行: `python main.py --step synthesize`")


with tab3:
    st.header("贝叶斯因果推理")
    
    st.markdown("### 单客户评估")
    
    col1, col2 = st.columns(2)
    
    with col1:
        farm_id = st.text_input("农户ID", "FARM_001")
        area_size = st.number_input("种植面积(亩)", min_value=1, value=50)
        variety = st.selectbox("品种", ["Red", "Green", "Yellow"])
        fertilizer = st.selectbox("肥料类型", ["Chemical", "Green", "Organic"])
    
    with col2:
        equipment = st.selectbox("设备等级", ["Basic", "Intermediate", "Advanced"])
        gov_order = st.radio("政府订单", [0, 1], format_func=lambda x: "有" if x else "无")
        satellite_trend = st.number_input("NDVI年度趋势", value=0.0, step=0.01)
    
    if st.button("🔍 开始推理", type="primary"):
        from core.reasoning_brain import BayesianReasoningEngine
        
        engine = BayesianReasoningEngine()
        
        farmer_data = {
            'Farm_ID': farm_id,
            'Area_Size': area_size,
            'Variety': variety,
            'Fertilizer': fertilizer,
            'Equipment': equipment,
            'Gov_Order': gov_order
        }
        
        result = engine.process_farmer(farmer_data, satellite_trend)
        
        st.success("推理完成!")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("信用评分", f"{result['credit_score']:.3f}")
        with col2:
            st.metric("信用等级", result['credit_label'])
        
        st.markdown("### 推理理由")
        for reason in result['reasoning']:
            st.write(f"- {reason}")
        
        st.markdown("### 信任概率分布")
        cols = st.columns(3)
        with cols[0]:
            st.metric("高可信", f"{result['trust'].get('high', 0)*100:.1f}%")
        with cols[1]:
            st.metric("中可信", f"{result['trust'].get('medium', 0)*100:.1f}%")
        with cols[2]:
            st.metric("低可信", f"{result['trust'].get('low', 0)*100:.1f}%")


st.markdown("---")
st.markdown("**KADS-Kiwi v1.0** | 由西农专家知识驱动的猕猴桃产业金融评估系统")
import streamlit as st
import pandas as pd
import networkx as nx
from pyvis.network import Network
import streamlit.components.v1 as components
import io
from networkx.algorithms import community
import math

# ================= 页面设置与 CSS 美化 =================
st.set_page_config(page_title="PPI 网络可视化工具", layout="wide")

st.markdown("""
<style>
    /* 1. 隐藏默认菜单和页脚，设置全局冷灰背景 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* 隐藏顶部默认导航栏的底色，让背景融为一体 */
    header[data-testid="stHeader"] {background-color: transparent !important;}
    
    /* 主背景：极浅的冷灰蓝 */
    .stApp {
        background-color: #f4f6f9;
    }

    /* 2. 全局字体 */
    html, body, [class*="css"] {
        font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif;
    }

    /* 3. 主标题渐变色 */
    .main-title {
        background: linear-gradient(90deg, #1f77b4 0%, #2ca02c 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.8rem !important;
        font-weight: 800 !important;
        text-align: center;
        margin-bottom: 0px;
        padding-bottom: 5px;
    }
    .sub-title {
        text-align: center;
        color: #666;
        font-size: 1.1rem;
        margin-bottom: 30px;
        letter-spacing: 1px;
    }

    /* 4. 顶部指标卡片美化 */
    div[data-testid="stMetric"] {
        background-color: #ffffff;
        border: 1px solid #e0e0e0;
        padding: 15px 20px;
        border-radius: 10px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.06); /* 阴影加深一点点 */
        transition: transform 0.2s, box-shadow 0.2s;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.1);
    }

    /* 5. 按钮美化（统一圆角和悬停反馈） */
    .stButton > button, .stDownloadButton > button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.3s ease;
        border: 1px solid #e0e0e0;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        transform: scale(1.02);
        border-color: #1f77b4;
        color: #1f77b4;
    }

    /* 6. 侧边栏背景与输入框美化 */
    section[data-testid="stSidebar"] {
        background-color: #ffffff;
        box-shadow: 2px 0 8px rgba(0,0,0,0.03);
        border-right: none;
    }
    /* 输入框圆角及聚焦发光 */
    .stTextInput > div > div > input, .stTextArea > div > div > textarea, .stSelectbox > div > div > div {
        border-radius: 8px !important;
        border: 1px solid #ccc !important;
        transition: border-color 0.3s, box-shadow 0.3s !important;
    }
    .stTextInput > div > div > input:focus, .stTextArea > div > div > textarea:focus {
        border-color: #1f77b4 !important;
        box-shadow: 0 0 0 2px rgba(31,119,180,0.2) !important;
    }

    /* 7. 提示框（Success, Info, Warning, Error）马卡龙色系美化 */
    div[data-testid="stAlert"] {
        border-radius: 8px;
        border-left: 5px solid;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        padding: 15px;
    }
    /* 成功提示：薄荷绿 */
    div[data-testid="stAlert"][kind="success"] {
        background-color: #d4edda; color: #155724; border-left-color: #28a745;
    }
    /* 信息提示：淡天蓝 */
    div[data-testid="stAlert"][kind="info"] {
        background-color: #d1ecf1; color: #0c5460; border-left-color: #17a2b8;
    }
    /* 警告提示：鹅黄 */
    div[data-testid="stAlert"][kind="warning"] {
        background-color: #fff3cd; color: #856404; border-left-color: #ffc107;
    }
    /* 错误提示：柔粉红 */
    div[data-testid="stAlert"][kind="error"] {
        background-color: #f8d7da; color: #721c24; border-left-color: #dc3545;
    }

    /* 8. 自定义细长滚动条（Chrome/Safari/Edge） */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    ::-webkit-scrollbar-track {
        background: transparent;
    }
    ::-webkit-scrollbar-thumb {
        background: #c1c1c1;
        border-radius: 10px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #a8a8a8;
    }
    
    /* 9. 表格卡片化（外框阴影、圆角和内边距） */
    div[data-testid="stDataFrame"] {
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06); /* 阴影加深一点点 */
        background: #ffffff;
        padding: 8px;
        transition: box-shadow 0.3s ease;
    }
    div[data-testid="stDataFrame"]:hover {
        box-shadow: 0 6px 15px rgba(0, 0, 0, 0.08);
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">PPI 力导向网络可视化工具</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">智能输入 | 高级拓扑 | 社区发现 | 置信度过滤 | 稳定力导向布局</div>', unsafe_allow_html=True)

# 初始化 session_state
if 'current_df' not in st.session_state:
    st.session_state.current_df = None
if 'data_source_name' not in st.session_state:
    st.session_state.data_source_name = ""
if 'uploader_key' not in st.session_state:
    st.session_state.uploader_key = 0

# ================= 内置示例数据 =================
EXAMPLE_CSV_CONTENT = """source,target,score
ATM,CCNB1,0.621
ATM,MDM2,0.995
ATM,TP53,0.999
ATM,CDK1,0.714
ATM,PARP1,0.959
ATM,RAD51,0.997
ATM,ATR,0.999
ATM,CHEK2,0.999
ATM,BRCA1,0.999
ATR,CCNB1,0.61
ATR,MDM2,0.731
ATR,TP53,0.999
ATR,ATM,0.999
ATR,CDK1,0.716
ATR,PARP1,0.787
ATR,RAD51,0.983
ATR,CHEK2,0.999
ATR,BRCA1,0.999
BRCA1,CCNB1,0.924
BRCA1,MDM2,0.732
BRCA1,TP53,0.999
BRCA1,ATM,0.999
BRCA1,ATR,0.999
BRCA1,PARP1,0.989
BRCA1,CHEK2,0.999
BRCA1,CDK1,0.949
BRCA1,RAD51,0.999
CCNB1,ATR,0.61
CCNB1,ATM,0.621
CCNB1,MDM2,0.622
CCNB1,RAD51,0.752
CCNB1,CHEK2,0.78
CCNB1,PARP1,0.801
CCNB1,TP53,0.832
CCNB1,BRCA1,0.924
CCNB1,CDK1,0.999
CDK1,CCNB1,0.999
CDK1,MDM2,0.764
CDK1,TP53,0.997
CDK1,ATM,0.714
CDK1,ATR,0.716
CDK1,PARP1,0.767
CDK1,CHEK2,0.735
CDK1,RAD51,0.791
CDK1,BRCA1,0.949
CHEK2,CCNB1,0.78
CHEK2,MDM2,0.994
CHEK2,TP53,0.999
CHEK2,ATM,0.999
CHEK2,ATR,0.999
CHEK2,PARP1,0.762
CHEK2,CDK1,0.735
CHEK2,RAD51,0.922
CHEK2,BRCA1,0.999
MDM2,CCNB1,0.622
MDM2,RAD51,0.429
MDM2,ATR,0.731
MDM2,BRCA1,0.732
MDM2,CDK1,0.764
MDM2,PARP1,0.796
MDM2,CHEK2,0.994
MDM2,ATM,0.995
MDM2,TP53,0.999
PARP1,CCNB1,0.801
PARP1,MDM2,0.796
PARP1,TP53,0.999
PARP1,ATM,0.959
PARP1,ATR,0.787
PARP1,CHEK2,0.762
PARP1,CDK1,0.767
PARP1,RAD51,0.838
PARP1,BRCA1,0.989
RAD51,CCNB1,0.752
RAD51,MDM2,0.429
RAD51,TP53,0.999
RAD51,ATM,0.997
RAD51,ATR,0.983
RAD51,PARP1,0.838
RAD51,CHEK2,0.922
RAD51,CDK1,0.791
RAD51,BRCA1,0.999
TP53,CCNB1,0.832
TP53,MDM2,0.999
TP53,CDK1,0.997
TP53,ATM,0.999
TP53,ATR,0.999
TP53,PARP1,0.999
TP53,CHEK2,0.999
TP53,BRCA1,0.999
TP53,RAD51,0.999"""

EXAMPLE_TSV_CONTENT = """#node1	node2	node1_string_id	node2_string_id	neighborhood_on_chromosome	gene_fusion	phylogenetic_cooccurrence	homology	coexpression	experimentally_determined_interaction	database_annotated	automated_textmining	combined_score
ATM	CCNB1	9606.ENSP00000278616	9606.ENSP00000256442	0	0	0	0	0	0.078	0	0.606	0.621
ATM	MDM2	9606.ENSP00000278616	9606.ENSP00000258149	0	0	0	0	0.097	0.902	0.750	0.835	0.995
ATM	TP53	9606.ENSP00000278616	9606.ENSP00000269305	0	0	0	0	0	0.999	0.900	0.954	0.999
ATM	CDK1	9606.ENSP00000278616	9606.ENSP00000378699	0	0	0	0	0	0	0	0.714	0.714
ATM	PARP1	9606.ENSP00000278616	9606.ENSP00000355759	0	0	0	0	0.075	0.788	0	0.812	0.959
ATM	RAD51	9606.ENSP00000278616	9606.ENSP00000493712	0	0	0	0	0	0.865	0.800	0.925	0.997
ATM	ATR	9606.ENSP00000278616	9606.ENSP00000343741	0	0	0	0	0.564	0.252	0.972	0.900	0.611	0.999
ATM	CHEK2	9606.ENSP00000278616	9606.ENSP00000372023	0	0	0	0	0.047	0.999	0.900	0.980	0.999
ATM	BRCA1	9606.ENSP00000278616	9606.ENSP00000418960	0	0	0	0	0	0.999	0.900	0.969	0.999
ATR	CCNB1	9606.ENSP00000343741	9606.ENSP00000256442	0	0	0	0	0.078	0.377	0	0.377	0.610
ATR	MDM2	9606.ENSP00000343741	9606.ENSP00000258149	0	0	0	0	0.062	0.532	0	0.437	0.731
ATR	TP53	9606.ENSP00000343741	9606.ENSP00000269305	0	0	0	0	0	0.999	0.900	0.657	0.999
ATR	ATM	9606.ENSP00000343741	9606.ENSP00000278616	0	0	0	0	0.564	0.252	0.972	0.900	0.611	0.999
ATR	CDK1	9606.ENSP00000343741	9606.ENSP00000378699	0	0	0	0	0.075	0.312	0	0.591	0.716
ATR	PARP1	9606.ENSP00000343741	9606.ENSP00000355759	0	0	0	0	0.086	0.457	0	0.607	0.787
ATR	RAD51	9606.ENSP00000343741	9606.ENSP00000493712	0	0	0	0	0.069	0.839	0.500	0.800	0.983
ATR	CHEK2	9606.ENSP00000343741	9606.ENSP00000372023	0	0	0	0	0.069	0.978	0.900	0.973	0.999
ATR	BRCA1	9606.ENSP00000343741	9606.ENSP00000418960	0	0	0	0	0.108	0.999	0.900	0.693	0.999
BRCA1	CCNB1	9606.ENSP00000418960	9606.ENSP00000256442	0	0	0	0	0.248	0.802	0	0.533	0.924
BRCA1	MDM2	9606.ENSP00000418960	9606.ENSP00000258149	0	0	0	0	0	0.229	0	0.667	0.732
BRCA1	TP53	9606.ENSP00000418960	9606.ENSP00000269305	0	0	0	0	0.075	0.999	0.500	0.944	0.999
BRCA1	ATM	9606.ENSP00000418960	9606.ENSP00000278616	0	0	0	0	0	0.999	0.900	0.969	0.999
BRCA1	ATR	9606.ENSP00000418960	9606.ENSP00000343741	0	0	0	0	0.108	0.999	0.900	0.693	0.999
BRCA1	PARP1	9606.ENSP00000418960	9606.ENSP00000355759	0	0	0	0	0.094	0.845	0	0.932	0.989
BRCA1	CHEK2	9606.ENSP00000418960	9606.ENSP00000372023	0	0	0	0	0.201	0.999	0.500	0.950	0.999
BRCA1	CDK1	9606.ENSP00000418960	9606.ENSP00000378699	0	0	0	0	0.364	0.802	0	0.629	0.949
BRCA1	RAD51	9606.ENSP00000418960	9606.ENSP00000493712	0	0	0	0	0.426	0.999	0.900	0.966	0.999
CCNB1	ATR	9606.ENSP00000256442	9606.ENSP00000343741	0	0	0	0	0.078	0.377	0	0.377	0.610
CCNB1	ATM	9606.ENSP00000256442	9606.ENSP00000278616	0	0	0	0	0	0.078	0	0.606	0.621
CCNB1	MDM2	9606.ENSP00000256442	9606.ENSP00000258149	0	0	0	0	0	0.064	0	0.613	0.622
CCNB1	RAD51	9606.ENSP00000256442	9606.ENSP00000493712	0	0	0	0	0.410	0.305	0	0.445	0.752
CCNB1	CHEK2	9606.ENSP00000256442	9606.ENSP00000372023	0	0	0	0	0.173	0.217	0	0.688	0.780
CCNB1	PARP1	9606.ENSP00000256442	9606.ENSP00000355759	0	0	0	0	0.160	0.346	0	0.667	0.801
CCNB1	TP53	9606.ENSP00000256442	9606.ENSP00000269305	0	0	0	0	0.077	0.279	0	0.768	0.832
CCNB1	BRCA1	9606.ENSP00000256442	9606.ENSP00000418960	0	0	0	0	0.248	0.802	0	0.533	0.924
CCNB1	CDK1	9606.ENSP00000256442	9606.ENSP00000378699	0	0	0	0	0.903	0.999	0.900	0.972	0.999
CDK1	CCNB1	9606.ENSP00000378699	9606.ENSP00000256442	0	0	0	0	0.903	0.999	0.900	0.972	0.999
CDK1	MDM2	9606.ENSP00000378699	9606.ENSP00000258149	0	0	0	0	0	0.124	0.400	0.588	0.764
CDK1	TP53	9606.ENSP00000378699	9606.ENSP00000269305	0	0	0	0	0.075	0.986	0	0.831	0.997
CDK1	ATM	9606.ENSP00000378699	9606.ENSP00000278616	0	0	0	0	0	0	0	0.714	0.714
CDK1	ATR	9606.ENSP00000378699	9606.ENSP00000343741	0	0	0	0	0.075	0.312	0	0.591	0.716
CDK1	PARP1	9606.ENSP00000378699	9606.ENSP00000355759	0	0	0	0	0.147	0.331	0	0.626	0.767
CDK1	CHEK2	9606.ENSP00000378699	9606.ENSP00000372023	0	0	0	0	0.149	0.209	0	0.620	0.735
CDK1	RAD51	9606.ENSP00000378699	9606.ENSP00000493712	0	0	0	0	0.509	0	0	0.592	0.791
CDK1	BRCA1	9606.ENSP00000378699	9606.ENSP00000418960	0	0	0	0	0.364	0.802	0	0.629	0.949
CHEK2	CCNB1	9606.ENSP00000372023	9606.ENSP00000256442	0	0	0	0	0.173	0.217	0	0.688	0.780
CHEK2	MDM2	9606.ENSP00000372023	9606.ENSP00000258149	0	0	0	0	0.064	0.918	0.750	0.728	0.994
CHEK2	TP53	9606.ENSP00000372023	9606.ENSP00000269305	0	0	0	0	0.075	0.999	0.900	0.946	0.999
CHEK2	ATM	9606.ENSP00000372023	9606.ENSP00000278616	0	0	0	0	0.047	0.999	0.900	0.980	0.999
CHEK2	ATR	9606.ENSP00000372023	9606.ENSP00000343741	0	0	0	0	0.069	0.978	0.900	0.973	0.999
CHEK2	PARP1	9606.ENSP00000372023	9606.ENSP00000355759	0	0	0	0	0.122	0	0	0.741	0.762
CHEK2	CDK1	9606.ENSP00000372023	9606.ENSP00000378699	0	0	0	0	0.149	0.209	0	0.620	0.735
CHEK2	RAD51	9606.ENSP00000372023	9606.ENSP00000493712	0	0	0	0	0.257	0.420	0	0.834	0.922
CHEK2	BRCA1	9606.ENSP00000372023	9606.ENSP00000418960	0	0	0	0	0.201	0.999	0.500	0.950	0.999
MDM2	CCNB1	9606.ENSP00000258149	9606.ENSP00000256442	0	0	0	0	0	0.064	0	0.613	0.622
MDM2	RAD51	9606.ENSP00000258149	9606.ENSP00000493712	0	0	0	0	0	0	0	0.429	0.429
MDM2	ATR	9606.ENSP00000258149	9606.ENSP00000343741	0	0	0	0	0.062	0.532	0	0.437	0.731
MDM2	BRCA1	9606.ENSP00000258149	9606.ENSP00000418960	0	0	0	0	0	0.229	0	0.667	0.732
MDM2	CDK1	9606.ENSP00000258149	9606.ENSP00000378699	0	0	0	0	0	0.124	0.400	0.588	0.764
MDM2	PARP1	9606.ENSP00000258149	9606.ENSP00000355759	0	0	0	0	0.081	0.457	0	0.625	0.796
MDM2	CHEK2	9606.ENSP00000258149	9606.ENSP00000372023	0	0	0	0	0.064	0.918	0.750	0.728	0.994
MDM2	ATM	9606.ENSP00000258149	9606.ENSP00000278616	0	0	0	0	0.097	0.902	0.750	0.835	0.995
MDM2	TP53	9606.ENSP00000258149	9606.ENSP00000269305	0	0	0	0	0.129	0.999	0.900	0.984	0.999
PARP1	CCNB1	9606.ENSP00000355759	9606.ENSP00000256442	0	0	0	0	0.160	0.346	0	0.667	0.801
PARP1	MDM2	9606.ENSP00000355759	9606.ENSP00000258149	0	0	0	0	0.081	0.457	0	0.625	0.796
PARP1	TP53	9606.ENSP00000355759	9606.ENSP00000269305	0	0	0	0	0.075	0.997	0	0.896	0.999
PARP1	ATM	9606.ENSP00000355759	9606.ENSP00000278616	0	0	0	0	0.075	0.788	0	0.812	0.959
PARP1	ATR	9606.ENSP00000355759	9606.ENSP00000343741	0	0	0	0	0.086	0.457	0	0.607	0.787
PARP1	CHEK2	9606.ENSP00000355759	9606.ENSP00000372023	0	0	0	0	0.122	0	0	0.741	0.762
PARP1	CDK1	9606.ENSP00000355759	9606.ENSP00000378699	0	0	0	0	0.147	0.331	0	0.626	0.767
PARP1	RAD51	9606.ENSP00000355759	9606.ENSP00000493712	0	0	0	0	0.095	0	0	0.829	0.838
PARP1	BRCA1	9606.ENSP00000355759	9606.ENSP00000418960	0	0	0	0	0.094	0.845	0	0.932	0.989
RAD51	CCNB1	9606.ENSP00000493712	9606.ENSP00000256442	0	0	0	0	0.410	0.305	0	0.445	0.752
RAD51	MDM2	9606.ENSP00000493712	9606.ENSP00000258149	0	0	0	0	0	0	0	0.429	0.429
RAD51	TP53	9606.ENSP00000493712	9606.ENSP00000269305	0	0	0	0	0.075	0.999	0	0.811	0.999
RAD51	ATM	9606.ENSP00000493712	9606.ENSP00000278616	0	0	0	0	0	0.865	0.800	0.925	0.997
RAD51	ATR	9606.ENSP00000493712	9606.ENSP00000343741	0	0	0	0	0.069	0.839	0.500	0.800	0.983
RAD51	PARP1	9606.ENSP00000493712	9606.ENSP00000355759	0	0	0	0	0.095	0	0	0.829	0.838
RAD51	CHEK2	9606.ENSP00000493712	9606.ENSP00000372023	0	0	0	0	0.257	0.420	0	0.834	0.922
RAD51	CDK1	9606.ENSP00000493712	9606.ENSP00000378699	0	0	0	0	0.509	0	0	0.592	0.791
RAD51	BRCA1	9606.ENSP00000493712	9606.ENSP00000418960	0	0	0	0	0.426	0.999	0.900	0.966	0.999
TP53	CCNB1	9606.ENSP00000269305	9606.ENSP00000256442	0	0	0	0	0.077	0.279	0	0.768	0.832
TP53	MDM2	9606.ENSP00000269305	9606.ENSP00000258149	0	0	0	0	0.129	0.999	0.900	0.984	0.999
TP53	CDK1	9606.ENSP00000269305	9606.ENSP00000378699	0	0	0	0	0.075	0.986	0	0.831	0.997
TP53	ATM	9606.ENSP00000269305	9606.ENSP00000278616	0	0	0	0	0	0.999	0.900	0.954	0.999
TP53	ATR	9606.ENSP00000269305	9606.ENSP00000343741	0	0	0	0	0	0.999	0.900	0.657	0.999
TP53	PARP1	9606.ENSP00000269305	9606.ENSP00000355759	0	0	0	0	0.075	0.997	0	0.896	0.999
TP53	CHEK2	9606.ENSP00000269305	9606.ENSP00000372023	0	0	0	0	0.075	0.999	0.900	0.946	0.999
TP53	BRCA1	9606.ENSP00000269305	9606.ENSP00000418960	0	0	0	0	0.075	0.999	0.500	0.944	0.999
TP53	RAD51	9606.ENSP00000269305	9606.ENSP00000493712	0	0	0	0	0.075	0.999	0	0.811	0.999"""


def clean_input_data(df):
    df.columns = df.columns.str.strip()
    rename_dict = {}
    for col in df.columns:
        c_lower = col.lower()
        if c_lower in ['node1', '#node1', 'source', 'from', 'gene1']:
            rename_dict[col] = 'source'
        elif c_lower in ['node2', 'target', 'to', 'gene2']:
            rename_dict[col] = 'target'
        elif c_lower in ['combined_score', 'score', 'weight']:
            rename_dict[col] = 'score'
    df = df.rename(columns=rename_dict)
    keep_cols = [c for c in ['source', 'target', 'score'] if c in df.columns]
    return df[keep_cols]


# ================= 1. 输入数据 =================
st.subheader("1. 输入数据")

with st.expander(" 点击查看支持的数据格式要求及下载示例文件（必读）", expanded=False):
    st.markdown("""
    **本工具需要的是“相互作用边表（Edge List）”。**
    *   **智能识别**：支持标准表头 `source` 和 `target`，也**完美兼容 STRING 数据库直接导出的原始文件**（包含 `#node1`, `node2`, `combined_score` 等十几列）。
    *   **可选列**：包含 `score` 列会自动映射为连线粗细。
    """)

    col_dl1, col_dl2 = st.columns(2)
    with col_dl1:
        st.download_button(
            label=" 下载 [标准纯边表] 示例 (CSV)",
            data=EXAMPLE_CSV_CONTENT.encode('utf-8'),
            file_name="示例1_标准边表.csv",
            mime="text/csv",
            key="dl_btn_csv"
        )
    with col_dl2:
        st.download_button(
            label=" 下载 [STRING原始多列] 示例 (TSV)",
            data=EXAMPLE_TSV_CONTENT.encode('utf-8'),
            file_name="示例2_STRING原始格式.tsv",
            mime="text/tab-separated-values",
            key="dl_btn_tsv"
        )

    st.write("**标准格式预览 (前5行)：**")
    example_df = pd.read_csv(io.StringIO(EXAMPLE_CSV_CONTENT)).head()
    st.dataframe(example_df, hide_index=True)

st.markdown("---")

if st.button(" 一键加载官方示例数据 (ATM 信号网络)", use_container_width=True):
    st.session_state.current_df = pd.read_csv(io.StringIO(EXAMPLE_CSV_CONTENT))
    st.session_state.data_source_name = "官方示例数据 (标准CSV)"
    st.success("已加载官方示例数据！请下滑查看图表。")
    st.rerun()

input_mode = st.radio("或选择自定义数据输入方式：", [" 上传文件 (支持 CSV / TSV)", " 直接粘贴边表"], horizontal=True, key="input_mode_selector")

if "上传文件" in input_mode:
    uploaded_file = st.file_uploader("上传文件", type=["csv", "tsv", "txt"], key=f"upload_{st.session_state.uploader_key}")
    if uploaded_file is not None:
        if st.session_state.data_source_name != uploaded_file.name:
            try:
                if uploaded_file.name.endswith('.tsv') or uploaded_file.name.endswith('.txt'):
                    df_raw = pd.read_csv(uploaded_file, sep='\t')
                else:
                    df_raw = pd.read_csv(uploaded_file)
                st.session_state.current_df = clean_input_data(df_raw)
                st.session_state.data_source_name = uploaded_file.name
                st.success(f"已成功载入文件：{uploaded_file.name} (自动清洗完成)")
            except Exception as e:
                st.error(f"读取文件失败: {e}")

elif "粘贴" in input_mode:
    default_text = "source,target,score\nEGFR,GRB2,0.99\nGRB2,SOS1,0.95\nSOS1,HRAS,0.92\nHRAS,RAF1,0.90\nRAF1,MAP2K1,0.88\nMAP2K1,MAPK1,0.96\nEGFR,PIK3CA,0.85\nPIK3CA,AKT1,0.94\nEGFR,STAT3,0.91\nSTAT3,JAK1,0.89\nEGFR,SOS1,0.78\nEGFR,ERBB2,0.93\nAKT1,MTOR,0.9\nMTOR,PTEN,0.85"
    pasted_text = st.text_area("在此粘贴数据:", value=default_text, height=150)

    if st.button("确认提交并生成网络", type="primary"):
        if pasted_text.strip():
            try:
                df_raw = pd.read_csv(io.StringIO(pasted_text))
                st.session_state.current_df = clean_input_data(df_raw)
                st.session_state.data_source_name = "粘贴板数据"
                st.success("数据解析成功！")
            except Exception as e:
                st.error(f"解析失败: {e}")

# ================= 2. 数据预处理与侧边栏 =================
df = st.session_state.current_df

with st.sidebar.expander("📁 数据管理", expanded=True):
    if df is not None:
        st.info(f"当前数据源：\n**{st.session_state.data_source_name}**")
        if st.button("清空当前数据"):
            st.session_state.current_df = None
            st.session_state.data_source_name = ""
            st.session_state.uploader_key += 1
            st.rerun()

if df is not None:
    try:
        if 'source' not in df.columns or 'target' not in df.columns:
            st.error("格式错误：未识别出 source 和 target 列！")
            st.stop()

        has_score = 'score' in df.columns
        base_G = nx.from_pandas_edgelist(df, source='source', target='target')
        node_count = base_G.number_of_nodes()

        if node_count > 0:
            degrees = dict(base_G.degree())
            max_deg = max(degrees.values())
            min_deg = min(degrees.values())
        else:
            max_deg, min_deg = 1, 1

        if has_score:
            min_score_val = float(df['score'].min())
            max_score_val = float(df['score'].max())
            if max_score_val == min_score_val:
                max_score_val = min_score_val + 0.01
        else:
            min_score_val, max_score_val = 0.0, 1.0

        # ================= 侧边栏参数 =================
        st.sidebar.markdown("---")
        st.sidebar.header("布局参数调节")

        default_physics_state = node_count <= 40
        enable_physics = st.sidebar.checkbox(
            "开启物理动画 (拖拽弹动)",
            value=default_physics_state,
            help="小规模数据建议开启，体验Q弹的交互；大规模数据建议关闭，防止画面持续抖动。",
            key=f"physics_{st.session_state.data_source_name}_{node_count}"
        )

        if node_count > 40:
            st.sidebar.caption("💡 提示：当前数据量较大，已默认关闭物理动画以防抖动。")
        else:
            st.sidebar.caption("💡 提示：当前数据量较小，物理动画体验良好。")

        default_spring = min(max(150, node_count * 6), 600)
        default_gravity = min(max(-5000, -node_count * 200), -12000)

        spring_length = st.sidebar.slider("节点连线长度", 50, 1500, default_spring, 10)
        gravity = st.sidebar.slider("节点排斥力", -40000, -1000, default_gravity, 500)

        slider_max = max(10, max_deg + 2)
        min_degree_filter = st.sidebar.slider("过滤：最小连接数 (Degree)", 1, slider_max, 1, 1)

        if has_score:
            min_score_filter = st.sidebar.slider("过滤：最小置信度 (Score)", float(min_score_val), float(max_score_val),
                                                 float(min_score_val), 0.01)
        else:
            min_score_filter = 0.0

        st.sidebar.markdown("---")
        st.sidebar.header("🎯 视图与高亮")

        # 节点着色模式
        color_mode = st.sidebar.radio("节点着色模式", ("按 Degree 着色", "按 社区 着色"), key="color_mode_selector")

        # 连线颜色主题选择
        line_color_mode = st.sidebar.radio(
            "连线颜色主题",
            ("默认浅灰", "清新天蓝", "柔和薄荷", "淡雅香芋"),
            key="line_color_selector"
        )

        # 颜色映射字典
        line_color_map = {
            "默认浅灰": "#cccccc",
            "清新天蓝": "#a2d2ff",
            "柔和薄荷": "#b9fbc0",
            "淡雅香芋": "#cdb4db"
        }
        selected_line_color = line_color_map[line_color_mode]

        # 图例占位符提前，确保渲染在搜索框上方
        legend_placeholder = st.sidebar.empty()

        st.sidebar.markdown("---")
        # 搜索框
        sub_network_gene = st.sidebar.text_input("提取子网络 (中心基因):", key="sub_network_gene_input").strip().upper()
        search_gene = st.sidebar.text_input("搜索并高亮:", key="search_gene_input").strip().upper()

        # ================= 计算网络指标 =================
        with st.spinner("正在计算网络拓扑..."):
            filtered_df = df.copy()
            if has_score and min_score_filter > 0:
                filtered_df = filtered_df[filtered_df['score'] >= min_score_filter]

            G = nx.from_pandas_edgelist(filtered_df, source='source', target='target',
                                        edge_attr='score' if has_score else None)
            nodes_to_remove = [node for node, deg in dict(G.degree()).items() if deg < min_degree_filter]
            G.remove_nodes_from(nodes_to_remove)

            if sub_network_gene and sub_network_gene in G.nodes:
                neighbors = list(G.neighbors(sub_network_gene))
                G = G.subgraph([sub_network_gene] + neighbors).copy()

            if G.number_of_nodes() > 0:
                degrees = dict(G.degree())
                bc = nx.betweenness_centrality(G)
                node_community_map = {}
                if color_mode == "按 社区 着色":
                    try:
                        communities_gen = community.louvain_communities(G)
                        for idx, comm in enumerate(communities_gen):
                            for node in comm:
                                node_community_map[node] = idx
                    except:
                        pass
            else:
                degrees, bc, node_community_map = {}, {}, {}

        # ================= 3. 数据预览与统计（平铺） =================
        st.markdown("---")
        st.subheader("2. 数据预览与网络拓扑")
        col1, col2 = st.columns([1, 1.2])

        with col1:
            st.write(f"**数据预览 (来源: {st.session_state.data_source_name})**")
            st.dataframe(df, height=400)

        with col2:
            st.write(f"**网络拓扑分析**")
            if G.number_of_nodes() > 0:
                m_col1, m_col2 = st.columns(2)
                m_col1.metric("节点数 (Nodes)", G.number_of_nodes())
                m_col2.metric("边数 (Edges)", G.number_of_edges())
                m_col1.metric("网络密度", f"{nx.density(G):.3f}")
                m_col2.metric("平均聚类系数", f"{nx.average_clustering(G):.3f}")

                stats_data = [{"Gene": n, "Degree": degrees[n], "Betweenness": bc[n]} for n in G.nodes()]
                stats_data = sorted(stats_data, key=lambda x: (x['Degree'], x['Betweenness']), reverse=True)
                st.write("**核心节点 (Top 5)**")
                top_df = pd.DataFrame(stats_data[:5])
                top_df['Betweenness'] = top_df['Betweenness'].round(3)
                # 使用 Pandas Styler 美化 Top 5 表格
                st.dataframe(
                    top_df.style.background_gradient(cmap='Blues', subset=['Degree', 'Betweenness']),
                    hide_index=True,
                    use_container_width=True
                )
            else:
                st.warning("当前过滤条件下没有节点。")

        # ================= 4. 画图（平铺） =================
        st.markdown("---")
        st.subheader("3. 力导向交互图")

        if G.number_of_nodes() > 0:
            net = Network(height="650px", width="100%", bgcolor="#ffffff", font_color="black", directed=False)
            comm_colors = ['#ff4b4b', '#1f77b4', '#2ca02c', '#ff7f0e', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f']
            current_max_deg = max(degrees.values()) if degrees else 1
            current_avg_deg = sum(degrees.values()) / len(degrees) if degrees else 1

            if color_mode == "按 Degree 着色":
                min_deg_val = min(degrees.values()) if degrees else 1
                legend_html = f"""
                <div style="margin-bottom: 15px;">
                    <div style="font-size: 14px; font-weight: bold; margin-bottom: 5px; color: #333;">节点度 (Degree) 颜色图例</div>
                    <div style="height: 18px; width: 100%; border-radius: 4px; background: linear-gradient(to right, #87ceeb 0%, #ffd700 35%, #ff8c00 70%, #ff0000 100%);"></div>
                    <div style="display: flex; justify-content: space-between; font-size: 12px; margin-top: 4px; color: #666;">
                        <span>Min: {min_deg_val}</span>
                        <span>Max: {current_max_deg}</span>
                    </div>
                </div>
                """
                legend_placeholder.markdown(legend_html, unsafe_allow_html=True)
            else:
                legend_placeholder.info("💡 当前为社区着色模式。")

            for node in G.nodes():
                deg = degrees.get(node, 0)
                node_size = 15 + math.log2(deg + 1) * 6
                is_highlight = (search_gene and node.upper() == search_gene) or (
                            sub_network_gene and node.upper() == sub_network_gene)

                if is_highlight:
                    color = '#ffff00'
                    G.nodes[node]['borderWidth'] = 4
                    node_size += 10
                else:
                    if color_mode == "按 社区 着色" and node in node_community_map:
                        color = comm_colors[node_community_map[node] % len(comm_colors)]
                    else:
                        if deg >= current_max_deg and current_max_deg > current_avg_deg:
                            color = '#ff0000'
                        elif deg >= current_avg_deg * 1.2:
                            color = '#ff8c00'
                        elif deg >= current_avg_deg:
                            color = '#ffd700'
                        else:
                            color = '#87ceeb'
                    if search_gene and node.upper() != search_gene:
                        color = '#e0e0e0'

                G.nodes[node]['size'] = node_size
                b_val = bc.get(node, 0.0)
                tooltip_text = f"基因: {node}\nDegree: {deg}\nBetweenness: {b_val:.3f}"
                if color_mode == "按 社区 着色" and node in node_community_map:
                    tooltip_text += f"\n社区: {node_community_map[node] + 1}"
                G.nodes[node]['title'] = tooltip_text
                G.nodes[node]['color'] = color
                G.nodes[node]['font'] = {'size': 14, 'face': 'arial', 'color': '#333333'}

            if has_score:
                for u, v, data in G.edges(data=True):
                    try:
                        s = float(data.get('score', 0.5))
                        G[u][v]['width'] = 1 + s * 2
                        G[u][v]['color'] = {'color': selected_line_color, 'opacity': 0.6}
                    except:
                        pass

            net.from_nx(G)

            if enable_physics:
                physics_config = f""" "physics": {{ "enabled": true, "barnesHut": {{ "gravitationalConstant": {gravity}, "centralGravity": 0.1, "springLength": {spring_length}, "springConstant": 0.04, "damping": 0.85, "avoidOverlap": 1 }}, "maxVelocity": 25, "minVelocity": 0.75, "stabilization": {{ "enabled": true, "iterations": 500 }} }} """
            else:
                physics_config = f""" "physics": {{ "enabled": true, "barnesHut": {{ "gravitationalConstant": {gravity}, "centralGravity": 0.05, "springLength": {spring_length}, "springConstant": 0.04, "damping": 0.95, "avoidOverlap": 1 }}, "stabilization": {{ "enabled": true, "iterations": 1000 }} }} """

            options = f""" var options = {{ {physics_config} }} """
            net.set_options(options)
            html_data = net.generate_html()

            # 动态注释防缓存
            dynamic_comment = f"<!-- {spring_length}_{gravity}_{min_score_filter}_{min_degree_filter}_{color_mode}_{enable_physics} -->"
            html_data = html_data.replace("</body>", f"{dynamic_comment}</body>")

            # 终极防抖大招
            if not enable_physics:
                js_kill_physics = """
                <script type="text/javascript">
                  setTimeout(function() {
                    if (typeof network !== 'undefined') {
                      network.fit(); // 初始加载时先居中一次
                      network.on("stabilizationIterationsDone", function () {
                        network.setOptions( { physics: false } );
                        network.fit(); // 锁定后再次居中，确保不偏
                      });
                      setTimeout(function() {
                        network.setOptions( { physics: false } );
                        network.fit(); // 双保险
                      }, 1500);
                    }
                  }, 200);
                </script>
                """
                html_data = html_data.replace("</body>", f"{js_kill_physics}</body>")

            with st.spinner("正在重新生成网络布局并渲染，请稍候..."):
                components.html(html_data, height=650)

            # 5. 导出
            st.markdown("### 导出结果")
            col_dl1, col_dl2 = st.columns(2)

            with col_dl1:
                st.download_button("下载交互图 (HTML)", data=html_data, file_name="ppi_network.html", mime="text/html",
                                   use_container_width=True, key="dl_net_html")

            with col_dl2:
                if 'stats_data' in locals() and len(stats_data) > 0:
                    stats_csv = pd.DataFrame(stats_data).to_csv(index=False).encode('utf-8')
                    st.download_button("下载拓扑统计 (CSV)", data=stats_csv, file_name="network_stats.csv",
                                       mime="text/csv", use_container_width=True, key="dl_stats_csv")

    except Exception as e:
        st.error(f"发生错误: {e}")
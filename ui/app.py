"""Streamlit chat interface for the aviation operations agent."""

import sys
import os
import json
import streamlit as st

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.orchestrator import run_agent

st.set_page_config(
    page_title="Havacılık Operasyonları AI",
    page_icon="TK",
    layout="wide",
)

# Custom styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    *, html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background-color: #0e1117;
    }

    /* Header */
    .main-header {
        color: #ffffff;
        font-size: 1.8rem;
        font-weight: 700;
        margin-bottom: 0;
        letter-spacing: -0.02em;
    }
    .main-subheader {
        color: #c62828;
        font-size: 0.95rem;
        font-weight: 500;
        margin-top: 2px;
        margin-bottom: 1.5rem;
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #161b22;
        border-right: 1px solid #21262d;
    }
    section[data-testid="stSidebar"] .stMarkdown h2 {
        color: #c62828;
        font-size: 1rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stMarkdown li {
        color: #b0b8c4;
        font-size: 0.85rem;
    }
    section[data-testid="stSidebar"] .stMarkdown strong {
        color: #e0e0e0;
    }

    /* Sidebar buttons */
    section[data-testid="stSidebar"] .stButton > button {
        background-color: #1a1f26;
        color: #d0d7de;
        border: 1px solid #30363d;
        font-size: 0.82rem;
        text-align: left;
        padding: 8px 12px;
        border-radius: 6px;
        transition: all 0.15s ease;
    }
    section[data-testid="stSidebar"] .stButton > button:hover {
        background-color: #c62828;
        color: #ffffff;
        border-color: #c62828;
    }

    /* Chat messages */
    .stChatMessage {
        background-color: #161b22;
        border: 1px solid #21262d;
        border-radius: 8px;
        padding: 1rem;
    }

    /* Expander */
    .streamlit-expanderHeader {
        background-color: #1a1f26;
        color: #c62828;
        font-size: 0.85rem;
        border-radius: 6px;
    }

    /* Divider */
    hr {
        border-color: #21262d;
    }

    /* Chat input */
    .stChatInput textarea {
        font-family: 'Inter', sans-serif;
        background-color: #161b22;
        border: 1px solid #30363d;
        color: #d0d7de;
    }
    .stChatInput textarea:focus {
        border-color: #c62828;
    }

    /* Spinner */
    .stSpinner > div {
        border-top-color: #c62828 !important;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header">Havacılık Operasyonları Dinamik Raporlama Sistemi</div>', unsafe_allow_html=True)
st.markdown('<div class="main-subheader">Turkish Technology  --  Akıllı Otomasyon Müdürlüğü</div>', unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.header("Mevcut Araçlar")
    tools_info = {
        "get_flight_status": "Uçuş durumu sorgulama",
        "get_passenger_complaints": "Yolcu şikayetleri",
        "get_ticket_cancellations": "Bilet iptal/iade",
        "get_weather_reports": "Hava durumu raporları",
        "get_maintenance_logs": "Bakım kayıtları",
        "get_crew_assignments": "Ekip atamaları",
        "run_cross_analysis": "Çapraz analiz",
    }
    for tool, desc in tools_info.items():
        st.markdown(f"- **{tool}**: {desc}")

    st.divider()
    st.header("Örnek Sorular")
    example_prompts = [
        "Son 1 ayda en çok rötar yapan 5 uçuş hangisi?",
        "IST-ESB hattında gecikme nedenleri nelerdir?",
        "Kötü hava koşullarının uçuşlara etkisi ne oldu?",
        "Açık şikayet sayısı kaç? Hangi kategorilerde yoğunlaşıyor?",
        "Teknik bakım nedeniyle geciken uçuşlar hangileri?",
        "Son 1 ayda iptal edilen uçuşlardan gelen şikayetler neler?",
        "Ekip sorunları yaşanan uçuşlar ve etkileri nelerdir?",
        "Bekleyen iade talepleri ve toplam tutar ne kadar?",
    ]
    for prompt in example_prompts:
        if st.button(prompt, key=prompt, use_container_width=True):
            st.session_state["prefilled_prompt"] = prompt

# Chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "steps" in msg:
            with st.expander("Araç Çağrı Detayları"):
                for step in msg["steps"]:
                    st.markdown(f"**Adım {step['iteration']}** - `{step['tool']}`")
                    st.json(step["input"])
                    st.caption(step.get("output_summary", ""))
                    st.divider()

# Handle prefilled prompt from sidebar
prefilled = st.session_state.pop("prefilled_prompt", None)

# Chat input
user_input = st.chat_input("Sorunuzu yazın...") or prefilled

if user_input:
    # Display user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Get agent response
    with st.chat_message("assistant"):
        with st.spinner("Analiz ediliyor..."):
            result = run_agent(user_input)

        st.markdown(result["answer"])

        if result["execution_steps"]:
            with st.expander(f"Araç Çağrı Detayları ({len(result['tools_used'])} araç, {result['processing_time']}s)"):
                for step in result["execution_steps"]:
                    st.markdown(f"**Adım {step['iteration']}** - `{step['tool']}`")
                    st.json(step["input"])
                    st.caption(step.get("output_summary", ""))
                    st.divider()

    st.session_state.messages.append({
        "role": "assistant",
        "content": result["answer"],
        "steps": result["execution_steps"],
    })

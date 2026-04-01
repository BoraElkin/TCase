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
    page_icon="✈️",
    layout="wide",
)

st.title("✈️ Agentic AI - Havacılık Operasyonları")
st.caption("Turkish Technology Akıllı Otomasyon Müdürlüğü")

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

"""TowerIQ — Executive Overview (Streamlit page)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
st.set_page_config(page_title="TowerIQ — Executive Overview", page_icon="🏢", layout="wide")

# Apply shared CSS
from app import *  # noqa: F401,F403 — loads CSS and session state only
from pages._1_executive_overview import render

if st.session_state.get("analysis_results"):
    render(st.session_state["df"], st.session_state["analysis_results"],
           st.session_state["building_config"])
else:
    st.info("Go to the Home page, load data, and run analysis first.")

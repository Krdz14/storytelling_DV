"""The Models That Move the Market. Run: streamlit run app.py"""
import streamlit as st

st.set_page_config(page_title="The Models That Move the Market", page_icon="🚗", layout="wide")
st.navigation([
    st.Page("views/story.py", title="The story", default=True),
    st.Page("views/evidence.py", title="Evidence & method"),
], position="top").run()

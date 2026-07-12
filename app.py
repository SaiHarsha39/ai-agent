#!/usr/bin/env python3
"""Revamp Agent -- Streamlit GUI for question answering with verified citations.

Run:
    streamlit run app.py

Features:
  * Upload your own documents (.txt/.md/.pdf) into the knowledge base.
  * Ask questions and get cited, verified answers (or an honest "not found").
  * Clear the knowledge base to start fresh.
"""
from __future__ import annotations

import glob
import os
import shutil

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:  # noqa: BLE001
    pass

import streamlit as st

from revamp_agent.config import TOP_K, has_anthropic_key, has_openai_key
from revamp_agent.pipeline import ResearchAgent
from revamp_agent.synthesize import resolve_answer_backend

st.set_page_config(page_title="Revamp Agent", page_icon="🔬",
                   layout="centered", initial_sidebar_state="collapsed")

KB_DIR = "data/kb"          # runtime knowledge base (uploads land here)
SEED_DIR = "data/sources"   # committed sample docs used to seed KB on first run
ANSWER_BACKENDS = {"OpenAI GPT": "openai", "Claude": "claude"}
EMBED_BACKENDS = {"OpenAI embeddings": "openai"}
ACCENT = "#0F9D8A"


# --------------------------------------------------------------------------- #
# Knowledge-base helpers
# --------------------------------------------------------------------------- #
def ensure_kb() -> None:
    """Create the KB folder, seeding it with the sample docs on first run."""
    if not os.path.isdir(KB_DIR):
        os.makedirs(KB_DIR, exist_ok=True)
        for f in sorted(glob.glob(os.path.join(SEED_DIR, "*"))):
            if os.path.isfile(f):
                shutil.copy(f, os.path.join(KB_DIR, os.path.basename(f)))


def kb_files():
    return sorted(f for f in glob.glob(os.path.join(KB_DIR, "*"))
                  if os.path.isfile(f) and f.lower().endswith((".txt", ".md", ".pdf")))


def kb_signature():
    return tuple((os.path.basename(f), os.path.getsize(f)) for f in kb_files())


def seed_kb() -> None:
    for f in sorted(glob.glob(os.path.join(SEED_DIR, "*"))):
        if os.path.isfile(f):
            shutil.copy(f, os.path.join(KB_DIR, os.path.basename(f)))


def clear_kb() -> None:
    if os.path.isdir(KB_DIR):
        shutil.rmtree(KB_DIR)
    os.makedirs(KB_DIR, exist_ok=True)


ensure_kb()

# --------------------------------------------------------------------------- #
# Styling
# --------------------------------------------------------------------------- #
st.markdown(f"""
<style>
#MainMenu, footer {{visibility: hidden;}}
.block-container {{padding-top: 1.6rem; max-width: 880px;}}
.topbar {{
  display:flex; align-items:baseline; gap:14px;
  border-bottom: 3px solid {ACCENT}; padding-bottom: 12px; margin-bottom: 4px;
}}
.topbar h1 {{margin:0; font-size:1.55rem; font-weight:800; letter-spacing:-.4px;}}
.topbar span {{color:#5f6b6a; font-size:.95rem;}}
.badge {{display:inline-block; padding:4px 12px; border-radius:6px; font-size:.8rem;
         font-weight:700; letter-spacing:.3px;}}
.badge-found    {{background:#e3f5f1; color:#0b6f61; border:1px solid #9fdcd1;}}
.badge-notfound {{background:#fdf0e3; color:#96590a; border:1px solid #f3cf9e;}}
.chip {{display:inline-block; background:#e9f6f4; color:{ACCENT}; border:1px solid #bde5df;
        padding:2px 10px; border-radius:6px; font-size:.78rem; font-weight:600; margin:2px 4px 2px 0;}}
.chip-bad {{background:#fdeaea; color:#c0392b; border-color:#f3b7b1;}}
.answer-card {{background:#f6fbfa; border:1px solid #d8ece8; border-top:4px solid {ACCENT};
        border-radius:10px; padding:16px 20px; font-size:1.04rem; line-height:1.6;}}
.src-meta {{font-size:.8rem; color:#6b7280;}}
div.stButton > button {{border-radius:8px; font-weight:600;}}
</style>
<div class="topbar">
  <h1>🔬 Revamp Agent</h1>
  <span>document Q&amp;A with verified citations</span>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Tabs: Ask · Knowledge base · Settings
# --------------------------------------------------------------------------- #
tab_ask, tab_kb, tab_cfg = st.tabs(["💬 Ask", "📁 Knowledge base", "⚙️ Settings"])

with tab_kb:
    files = kb_files()
    left, right = st.columns([3, 2])
    with left:
        st.subheader(f"{len(files)} document(s) loaded")
        if files:
            for f in files:
                st.write("📄 " + os.path.basename(f))
        else:
            st.caption("Nothing loaded yet.")
    with right:
        uploads = st.file_uploader("Add documents", type=["txt", "md", "pdf"],
                                   accept_multiple_files=True)
        if st.button("➕ Add to knowledge base", use_container_width=True,
                     disabled=not uploads):
            for uf in uploads:
                with open(os.path.join(KB_DIR, uf.name), "wb") as out:
                    out.write(uf.getbuffer())
            st.session_state.pop("last_result", None)
            st.rerun()
        c1, c2 = st.columns(2)
        if c1.button("🗑️ Clear all", use_container_width=True):
            clear_kb()
            st.session_state.pop("last_result", None)
            st.rerun()
        if c2.button("↩️ Load samples", use_container_width=True):
            clear_kb()
            seed_kb()
            st.session_state.pop("last_result", None)
            st.rerun()

with tab_cfg:
    st.write(f"{'✅' if has_openai_key() else '⚪'} OpenAI key  ·  "
             f"{'✅' if has_anthropic_key() else '⚪'} Anthropic key")
    answer_choice = st.selectbox("Answer model", list(ANSWER_BACKENDS), index=0)
    embed_choice = st.selectbox("Retrieval", list(EMBED_BACKENDS), index=0)
    st.caption("An OpenAI key is required for retrieval embeddings; an Anthropic "
               "key optionally switches answers to Claude.")


# --------------------------------------------------------------------------- #
# Build (and cache) the agent in session state; rebuild only when needed
# --------------------------------------------------------------------------- #
with tab_ask:
    files = kb_files()
    if not files:
        st.info("📭 The knowledge base is empty. Add documents in the "
                "**Knowledge base** tab, or click **Load samples** there.")
        st.stop()

    build_key = (kb_signature(), EMBED_BACKENDS[embed_choice])
    if st.session_state.get("build_key") != build_key:
        try:
            with st.spinner("Indexing knowledge base…"):
                st.session_state.agent = ResearchAgent(
                    KB_DIR, embed_backend=EMBED_BACKENDS[embed_choice],
                    answer_backend="openai")
            st.session_state.build_key = build_key
        except Exception as exc:  # noqa: BLE001
            st.error(f"Could not index the knowledge base: {exc}")
            st.stop()

    agent = st.session_state.agent
    # Answer backend is cheap to switch (no re-embedding).
    try:
        agent.answer_backend = resolve_answer_backend(ANSWER_BACKENDS[answer_choice])
    except RuntimeError as exc:
        st.warning(str(exc))
        agent.answer_backend = resolve_answer_backend("auto")

    st.markdown(f"<span class='src-meta'>🧠 {agent.describe()}</span>",
                unsafe_allow_html=True)

    # ----------------------------------------------------------------------- #
    # Ask
    # ----------------------------------------------------------------------- #
    with st.form("ask_form", clear_on_submit=False):
        question = st.text_input("Your question",
                                 placeholder="Ask something about the documents…")
        submitted = st.form_submit_button("🔍  Ask", type="primary")

    if submitted and question.strip():
        with st.status("Working…", expanded=True) as status:
            st.write("🔎 Retrieving relevant passages…")
            st.write("🧠 Synthesising a cited answer…")
            result = agent.ask(question.strip(), k=TOP_K)
            st.write("✅ Verifying citations…")
            status.update(label="Done", state="complete")
        st.session_state.last_result = result

    # ----------------------------------------------------------------------- #
    # Render the last answer
    # ----------------------------------------------------------------------- #
    result = st.session_state.get("last_result")
    if result:
        st.markdown("### Answer")
        if result["answer_found"]:
            st.markdown('<span class="badge badge-found">✔ ANSWER FOUND IN SOURCES</span>',
                        unsafe_allow_html=True)
        else:
            st.markdown('<span class="badge badge-notfound">✖ NOT IN SOURCES — declined to guess</span>',
                        unsafe_allow_html=True)
        st.markdown(f'<div class="answer-card">{result["answer"]}</div>',
                    unsafe_allow_html=True)

        # Citations
        if result["cited_ids"]:
            chips = "".join(f'<span class="chip">S{i}</span>' for i in result["valid_ids"])
            bad = "".join(f'<span class="chip chip-bad">S{i} (unverified)</span>'
                          for i in result["hallucinated_ids"])
            ok = "✅ all citations verified" if result["citations_ok"] else "⚠️ hallucinated citation!"
            st.markdown(f"**Citations** {chips}{bad} &nbsp; {ok}", unsafe_allow_html=True)

        with st.expander("Retrieved passages", expanded=True):
            for s in result["sources"]:
                used = s["id"] in result["valid_ids"]
                with st.container(border=True):
                    tag = "✅ cited" if used else "not cited"
                    st.markdown(
                        f"<b>[S{s['id']}]</b> &nbsp;<span class='chip'>{s['source']}</span>"
                        f"<span class='src-meta'>&nbsp; relevance {s['score']} · {tag}</span>",
                        unsafe_allow_html=True)
                    st.markdown(f"<span class='src-meta'>{s['snippet']}</span>",
                                unsafe_allow_html=True)

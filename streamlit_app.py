"""Accessible Streamlit companion for VisionAssist's shared analysis service."""

from __future__ import annotations

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from app.services.analysis import InvalidImageError, get_analysis_service
from app.services.commands import interpret_voice_command

st.set_page_config(page_title="VisionAssist AI", page_icon="👁️", layout="centered", initial_sidebar_state="collapsed")
voice_assistant = components.declare_component("visionassist_voice", path=str(Path(__file__).parent / "components" / "voice_assistant"))


def analyze_source(source) -> None:
    """Analyze the current camera/upload payload through the one shared service."""
    with st.spinner("Analyzing objects, scene, and text…"):
        st.session_state.analysis = get_analysis_service().analyze_bytes(source.getvalue())


def handle_voice_event(event: dict | None, source) -> None:
    if not event or not isinstance(event, dict):
        return
    transcript = str(event.get("transcript", "")).strip()
    event_id = event.get("recordedAt")
    if not transcript or event_id == st.session_state.get("last_voice_event"):
        return
    st.session_state.last_voice_event = event_id
    command = interpret_voice_command(transcript)
    if command.command == "stop_assistant":
        st.session_state.voice_stopped = True
        st.info("Voice assistant stopped. Press Start listening to enable it again.")
        return
    st.session_state.voice_stopped = False
    st.info(command.action)
    if command.should_capture:
        if source is None:
            st.warning("Capture or upload an image first, then repeat the command.")
        else:
            try:
                analyze_source(source)
            except InvalidImageError as error:
                st.error(str(error))
            except Exception as error:
                st.error("Analysis could not complete. Check model dependencies and try again.")
                st.exception(error)


st.markdown("""<style>.stApp { background:#0b1220; color:#f7fbff; } .block-container { max-width:760px; padding-top:1.5rem; } div[data-testid="stButton"] button { min-height:3.2rem; font-size:1.05rem; font-weight:600; width:100%; } div[data-testid="stExpander"] { border-color:#40516e; }</style>""", unsafe_allow_html=True)
st.title("👁️ VisionAssist AI")
st.caption("Voice-first visual assistance. Say “Hey VisionAssist,” then capture, describe scene, read text, or stop assistant.")

with st.sidebar:
    st.header("Accessibility")
    speech_rate = st.slider("Speech rate", 0.6, 1.4, 1.0, 0.1)
    voice_name = st.text_input("Preferred voice name", value="English (India)")
    high_contrast = st.toggle("High contrast", value=True)
    large_text = st.toggle("Large text", value=False)
if large_text:
    st.markdown("<style>.stApp { font-size: 1.17rem; }</style>", unsafe_allow_html=True)
if high_contrast:
    st.markdown("<style>.stApp { color:#fff; } p, label { color:#fff !important; }</style>", unsafe_allow_html=True)

camera_image = st.camera_input("Camera mode")
uploaded_image = st.file_uploader("Or upload an image", type=["jpg", "jpeg", "png", "webp"])
source = camera_image or uploaded_image
event = voice_assistant(response="" if st.session_state.get("voice_stopped") else getattr(st.session_state.get("analysis"), "response", ""), speech_rate=speech_rate, voice_name=voice_name, key="voice-assistant", default=None)
handle_voice_event(event, source)

command = st.text_input("Voice command transcript", placeholder="capture, describe scene, read text, or stop assistant")
if command:
    action = interpret_voice_command(command)
    st.info(action.action)
    if action.should_capture and source is not None and st.button("Run typed command"):
        analyze_source(source)

if source is not None:
    st.image(source, caption="Current image", use_container_width=True)
    if st.button("Analyze image", type="primary"):
        try:
            analyze_source(source)
        except InvalidImageError as error:
            st.error(str(error))
        except Exception as error:
            st.error("Analysis could not complete. Check model dependencies and try again.")
            st.exception(error)
else:
    st.info("Capture or upload an image to begin.")

result = st.session_state.get("analysis")
if result:
    st.success("Analysis complete")
    st.subheader("Spoken response")
    st.write(result.response or "No notable scene details were found.")
    st.subheader("Scene description")
    st.write(result.scene or result.caption or "No scene label found.")
    st.subheader("Text found")
    st.write(result.ocr or "No readable text detected.")
    st.subheader("Priority objects")
    for item in result.priority_objects:
        st.markdown(f"**{item.label.title()}** — {item.distance}, {item.position} · {item.confidence:.0%} confidence")
        st.progress(item.confidence)
    with st.expander("Full Florence caption"):
        st.write(result.caption)
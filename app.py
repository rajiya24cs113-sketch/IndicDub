import streamlit as st
import io
import os
import re
import shutil
from datetime import datetime

from backend import LANGUAGES, dub_video


# ---------------- CONFIGURATION ----------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_HISTORY_DIR = os.path.join(BASE_DIR, "generated_videos")

os.makedirs(VIDEO_HISTORY_DIR, exist_ok=True)


# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="IndicDub",
    page_icon="🎬",
    layout="wide"
)


# ---------------- CUSTOM DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #F1F3FF, #E8E3FF);
    color: #20243A;
}

.block-container {
    padding-top: 2rem;
    max-width: 1100px;
}

h1, h2, h3, p, label {
    color: #25213B !important;
}

.title {
    text-align: center;
    font-size: 42px;
    font-weight: 800;
    color: #7045C5;
}

.subtitle {
    text-align: center;
    font-size: 17px;
    color: #625B79 !important;
    margin-bottom: 30px;
}

[data-testid="stFileUploader"] {
    background: white;
    padding: 20px;
    border: 2px dashed #7952D6;
    border-radius: 15px;
}

[data-testid="stFileUploader"] section {
    background: white !important;
}

[data-testid="stFileUploader"] button {
    background: #7045C5 !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: bold !important;
}

.stButton > button {
    background: #7045C5;
    color: white;
    border: none;
    border-radius: 10px;
    padding: 10px 25px;
    font-weight: bold;
    min-height: 45px;
}

.stButton > button:hover {
    background: #5530A5;
    color: white;
}

.stDownloadButton > button {
    background: #198754;
    color: white;
    border-radius: 10px;
    border: none;
    font-weight: bold;
}

[data-baseweb="select"] > div {
    background: white !important;
    border-radius: 8px;
}

[data-testid="stRadio"] label {
    color: #25213B !important;
}

[data-testid="stAlert"] {
    border-radius: 10px;
}

hr {
    border-color: #D5C9F2;
}
</style>
""", unsafe_allow_html=True)


# ---------------- SESSION STATE ----------------

defaults = {
    "page": 1,
    "video_data": None,
    "video_name": None,
    "target_language": None,
    "voice_gender": "Female",
    "subtitle_option": "Translated Subtitles",
    "upload_key": 0
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------- SAVE GENERATED VIDEO ----------------

def save_generated_video(source_path, original_name):

    safe_name = re.sub(
        r"[^A-Za-z0-9_-]",
        "_",
        os.path.splitext(original_name)[0]
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    filename = f"{safe_name}_{timestamp}_IndicDub.mp4"

    destination = os.path.join(
        VIDEO_HISTORY_DIR,
        filename
    )

    shutil.copy2(source_path, destination)

    return destination


# ---------------- GET VIDEO HISTORY ----------------

def get_video_history():

    videos = []

    for filename in os.listdir(VIDEO_HISTORY_DIR):

        if filename.lower().endswith(".mp4"):

            path = os.path.join(VIDEO_HISTORY_DIR, filename)

            if os.path.isfile(path):
                videos.append(path)

    videos.sort(
        key=os.path.getmtime,
        reverse=True
    )

    return videos


# ---------------- HEADER ----------------

st.markdown(
    '<div class="title">🎬 IndicDub</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'AI-Based Video Translation and Dubbing into Regional Indian Languages'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ==================================================
# PAGE 1: UPLOAD VIDEO
# ==================================================

if st.session_state.page == 1:

    st.header("📤 Upload Your Video")

    st.write(
        "Upload your video. IndicDub will automatically detect "
        "the original spoken language."
    )

    uploaded_file = st.file_uploader(
        "Choose a video file",
        type=["mp4", "mov", "avi", "mkv"],
        key=f"video_upload_{st.session_state.upload_key}"
    )

    st.info("🌐 Original Language: Automatically detected by IndicDub")

    st.write("### 🌍 Translation Settings")

    language_names = list(LANGUAGES.keys())

    target_language = st.selectbox(
        "Translate Into",
        language_names,
        index=1 if len(language_names) > 1 else 0,
        key="target_select"
    )

    st.write("### 🎙️ Voice Settings")

    voice_gender = st.radio(
        "Select Voice",
        ["Male", "Female"],
        horizontal=True
    )

    st.write("### 📝 Subtitle Settings")

    subtitle_option = st.selectbox(
        "Choose Subtitle Type",
        [
            "Translated Subtitles",
            "Original Subtitles",
            "Both"
        ]
    )

    st.divider()

    if st.button("Next ➜", use_container_width=True):

        if uploaded_file is None:

            st.error("Please upload a video first.")

        else:

            st.session_state.video_data = uploaded_file.getvalue()
            st.session_state.video_name = uploaded_file.name

            st.session_state.target_language = target_language
            st.session_state.voice_gender = voice_gender
            st.session_state.subtitle_option = subtitle_option

            st.session_state.page = 2

            st.rerun()


    # ---------------- VIDEO HISTORY ----------------

    st.divider()

    st.header("📚 My Generated Videos")

    saved_videos = get_video_history()

    if saved_videos:

        st.success(f"{len(saved_videos)} saved video(s)")

        for index, video_path in enumerate(saved_videos):

            filename = os.path.basename(video_path)

            with st.expander(f"🎬 {filename}"):

                st.video(video_path)

                with open(video_path, "rb") as video:

                    st.download_button(
                        "⬇ Download Video",
                        data=video.read(),
                        file_name=filename,
                        mime="video/mp4",
                        key=f"history_download_{index}",
                        use_container_width=True
                    )

    else:

        st.info("No generated videos yet. Create your first dubbed video!")


# ==================================================
# PAGE 2: PREVIEW AND GENERATE
# ==================================================

elif st.session_state.page == 2:

    st.header("🎥 Preview Your Video")

    st.success("Your video has been uploaded successfully!")

    st.write("### Uploaded Video")

    st.video(st.session_state.video_data)

    st.divider()

    st.write("### Selected Settings")

    col1, col2 = st.columns(2)

    with col1:

        st.info("Original Language: Auto Detect")

        st.info(
            f"Target Language: {st.session_state.target_language}"
        )

    with col2:

        st.info(
            f"Voice: {st.session_state.voice_gender}"
        )

        st.info(
            f"Subtitles: {st.session_state.subtitle_option}"
        )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        if st.button("⬅ Back", use_container_width=True):

            st.session_state.page = 1
            st.rerun()

    with col2:

        generate = st.button(
            "🚀 Generate Dubbed Video",
            use_container_width=True
        )

    if generate:

        try:

            class UploadedVideo(io.BytesIO):

                def __init__(self, data, name):
                    super().__init__(data)
                    self.name = name

            video_file = UploadedVideo(
                st.session_state.video_data,
                st.session_state.video_name
            )

            with st.spinner(
                "🎙️ Detecting language, translating, "
                "generating voice and synchronizing lips..."
            ):

                transcript, translated, output_path, subtitle_data = dub_video(
                    video_file,
                    "Auto Detect",
                    st.session_state.target_language,
                    st.session_state.voice_gender,
                    st.session_state.subtitle_option
                )

            if not os.path.isfile(output_path):
                raise FileNotFoundError("Generated video was not found.")

            # Copy video from temporary folder to permanent storage
            saved_path = save_generated_video(
                output_path,
                st.session_state.video_name
            )

            st.success("🎉 Your dubbed video is ready and saved permanently!")

            st.write("### 🎬 Final Dubbed Video")

            st.video(saved_path)

            with open(saved_path, "rb") as video:

                st.download_button(
                    label="⬇ Download Dubbed Video",
                    data=video.read(),
                    file_name=os.path.basename(saved_path),
                    mime="video/mp4",
                    use_container_width=True
                )

            with st.expander("Original Transcript"):
                st.write(transcript)

            with st.expander("Translated Transcript"):
                st.write(translated)

        except Exception as e:

            st.error("Something went wrong while generating the video.")

            st.exception(e)

    st.divider()

    if st.button("🔄 Start New Video", use_container_width=True):

        st.session_state.video_data = None
        st.session_state.video_name = None
        st.session_state.page = 1

        # Change uploader key to reset the upload widget.
        st.session_state.upload_key += 1

        # Previous generated videos are NOT deleted.
        st.rerun()
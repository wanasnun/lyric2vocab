import streamlit as st
import re
from nlp_logic import run_pipeline, supported_languages, MAX_WORDS, is_valid_youtube_url, sort_vocab_df

st.set_page_config(page_title="Lyric2Vocab", page_icon=":material/headphones:",
                   initial_sidebar_state="collapsed")


st.html("""

<style>
    @import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@300..700&family=Henny+Penny&display=swap');
    @import url('https://fonts.googleapis.com/css2?family=Google+Sans:ital,opsz,wght@0,17..18,400..700;1,17..18,400..700&display=swap');

    /* --- 1. ฟอนต์หลัก --- */
    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stSidebar"],
    p, li, a, label, input, textarea,
    [data-testid="stMarkdownContainer"] *,
    [data-baseweb="select"] * {
        font-family: 'Fredoka', 'GoogleSans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
        color: #4A5759;
    }

    /* --- 2. ฟอนต์หัวข้อ (อังกฤษ: Henny Penny -> ไทย: GoogleSans) --- */
    h1, h2, h3, .header-title,
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3 {
        font-family: 'Henny Penny', 'GoogleSans', -apple-system, BlinkMacSystemFont, sans-serif !important;
        letter-spacing: 1px;
    }

    /* --- 3. จัดลำดับชั้นให้พื้นหลัง --- */
    [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:not(:has(.pixel-bg)) {
        position: relative;
        z-index: 2;
    }
    [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:has(.pixel-bg) {
        position: static;
        z-index: auto;
        height: 0;
        margin: 0;
        overflow: visible;
    }

    /* --- 4. กล่องพื้นหลัง Pixel Art เคลื่อนไหว (Pure CSS) --- */
    .pixel-bg {
        position: fixed;
        top: 0;
        left: 0;
        width: 100vw;
        height: 100vh;
        pointer-events: none;
        z-index: 1;
        overflow: hidden;
    }

    .pixel-bg .px-sprite {
        position: absolute;
        width: 5px;
        height: 5px;
        background: transparent;
        opacity: 0.72;
        animation: pixelFloat 7s ease-in-out infinite;
    }

    /* โน้ตเดี่ยว ♪ (ชมพูตุ่น) */
    .pixel-bg .px-1 {
        top: 12%; left: 6%;
        color: #EDAFB8;
        animation-duration: 6s; animation-delay: 0s;
        box-shadow:
            20px 5px, 25px 5px,
            20px 10px, 30px 10px,
            20px 15px, 30px 15px,
            20px 20px, 25px 20px,
            20px 25px,
            10px 30px, 15px 30px, 20px 30px,
            5px 35px, 10px 35px, 15px 35px, 20px 35px,
            10px 40px, 15px 40px, 20px 40px;
    }

    /* โน้ตคู่ ♫ (เขียวเสจ) */
    .pixel-bg .px-2 {
        top: 16%; right: 8%;
        color: #B0C4B1;
        animation-duration: 8s; animation-delay: 1s;
        box-shadow:
            15px 5px, 20px 5px, 25px 5px, 30px 5px, 35px 5px, 40px 5px, 45px 5px, 50px 5px,
            15px 10px, 20px 10px, 25px 10px, 30px 10px, 35px 10px, 40px 10px, 45px 10px, 50px 10px,
            15px 15px, 50px 15px,
            15px 20px, 50px 20px,
            15px 25px, 50px 25px,
            15px 30px, 40px 30px, 45px 30px, 50px 30px,
            5px 35px, 10px 35px, 15px 35px, 40px 35px, 45px 35px, 50px 35px,
            5px 40px, 10px 40px, 15px 40px;
    }

    /* ตัวอักษร A (เทาเข้มจาง) */
    .pixel-bg .px-3 {
        top: 48%; left: 7%;
        color: #4A5759; opacity: 0.3;
        animation-duration: 7.5s; animation-delay: 0.5s;
        box-shadow:
            10px 5px, 15px 5px, 20px 5px,
            5px 10px, 25px 10px,
            5px 15px, 25px 15px,
            5px 20px, 10px 20px, 15px 20px, 20px 20px, 25px 20px,
            5px 25px, 25px 25px,
            5px 30px, 25px 30px;
    }

    /* ตัวอักษร ก (ชมพูตุ่น) */
    .pixel-bg .px-4 {
        top: 52%; right: 9%;
        color: #EDAFB8;
        animation-duration: 6.8s; animation-delay: 2s;
        box-shadow:
            10px 5px, 15px 5px, 20px 5px, 25px 5px,
            5px 10px, 30px 10px,
            10px 15px, 30px 15px,
            5px 20px, 30px 20px,
            5px 25px, 30px 25px,
            5px 30px, 30px 30px,
            5px 35px, 30px 35px;
    }

    /* ดาวประกาย ✦ (เขียวเสจ) */
    .pixel-bg .px-5 {
        bottom: 18%; left: 10%;
        color: #B0C4B1;
        animation-duration: 5.5s; animation-delay: 1.2s;
        box-shadow:
            15px 0px,
            15px 5px,
            10px 10px, 15px 10px, 20px 10px,
            0px 15px, 5px 15px, 10px 15px, 15px 15px, 20px 15px, 25px 15px, 30px 15px,
            10px 20px, 15px 20px, 20px 20px,
            15px 25px,
            15px 30px;
    }

    /* โน้ตเดี่ยว ♪ (เทาเข้มจาง) */
    .pixel-bg .px-6 {
        bottom: 16%; right: 11%;
        color: #4A5759; opacity: 0.3;
        animation-duration: 7s; animation-delay: 0.8s;
        box-shadow:
            20px 5px, 25px 5px,
            20px 10px, 30px 10px,
            20px 15px, 30px 15px,
            20px 20px, 25px 20px,
            20px 25px,
            10px 30px, 15px 30px, 20px 30px,
            5px 35px, 10px 35px, 15px 35px, 20px 35px,
            10px 40px, 15px 40px, 20px 40px;
    }

    @keyframes pixelFloat {
        0%, 100% { transform: translateY(0px) rotate(0deg); }
        50%      { transform: translateY(-18px) rotate(4deg); }
    }
    /* --- ไอแพด / แท็บเล็ต --- */
    @media (max-width: 1024px) {
        .pixel-bg .px-sprite {
            opacity: 0.45;
            zoom: 0.85;
        }
        .pixel-bg .px-1 { left: 4%; }
        .pixel-bg .px-3 { left: 4%; }
        .pixel-bg .px-5 { left: 5%; }
    }

    /* --- มือถือ --- */
    @media (max-width: 640px) {
        .pixel-bg .px-sprite {
            opacity: 0.3;
            zoom: 0.65;
        }
        /* ซ่อนคู่กลางจอ */
        .pixel-bg .px-3,
        .pixel-bg .px-4 {
            display: none;
        }
        .pixel-bg .px-1 { top: 8%; left: 3%; }
        .pixel-bg .px-2 { top: 10%; right: 6%; }
        .pixel-bg .px-5 { bottom: 8%; left: 4%; }
        .pixel-bg .px-6 { bottom: 8%; right: 6%; }
    }

    /* --- 5. แบนเนอร์ Text Art ส่วนหัว --- */
    .header-box {
        border: none;
        background: transparent;
        box-shadow: none;
        padding: 14px 4px 18px 4px;
        margin-bottom: 16px;
    }
    .header-ornament {
        font-family: 'Fredoka', 'GoogleSans', sans-serif;
        font-size: 0.9rem;
        letter-spacing: 3px;
        color: #4A5759;
        opacity: 0.72;
        margin-bottom: 0;
    }
    .header-title {
        font-size: clamp(2.3rem, 6vw, 3.3rem);
        font-weight: 400;
        color: #4A5759;
        margin: 14px 0 18px 0;
        line-height: 1.25;
        letter-spacing: 3px;
        text-shadow: 0px 5px 3px #B0C4B1, 0 3px 8px rgba(176, 196, 177, 0.28);
    }
    .header-sub {
        font-family: 'Fredoka', 'GoogleSans', sans-serif;
        font-size: clamp(0.9rem, 2.2vw, 1rem);
        color: #4A5759;
        opacity: 0.75;
        letter-spacing: 1.5px;
        margin-top: 0;
    }
    .pink {
    color: #EDAFB8;
    font-weight: 600;
    }

    /* --- 6. ปุ่ม Analyze --- */
    button[data-testid="stBaseButton-primary"],
    button[kind="primary"] {
        font-family: 'Fredoka', 'GoogleSans', sans-serif !important;
        font-size: 1.05rem !important;
        font-weight: 500 !important;
        letter-spacing: 0.5px;
        padding: 0.45rem 1.6rem !important;
        background-color: #EDAFB8 !important;
        color: #4A5759 !important;
        border: 1.5px solid rgba(74, 87, 89, 0.28) !important;
        border-radius: 14px !important;
        box-shadow: 0 3px 0 rgba(74, 87, 89, 0.14), 0 6px 14px rgba(74, 87, 89, 0.07) !important;
        transition: transform 0.18s ease, box-shadow 0.18s ease, background-color 0.2s ease !important;
    }
    button[data-testid="stBaseButton-primary"]:hover,
    button[kind="primary"]:hover {
        background-color: #B0C4B1 !important;
        color: #4A5759 !important;
        transform: translateY(-2px);
        box-shadow: 0 5px 0 rgba(74, 87, 89, 0.13), 0 8px 18px rgba(74, 87, 89, 0.09) !important;
    }
    button[data-testid="stBaseButton-primary"]:active,
    button[kind="primary"]:active {
        transform: translateY(2px) !important;
        box-shadow: 0 1px 0 rgba(74, 87, 89, 0.14), 0 2px 6px rgba(74, 87, 89, 0.06) !important;
    }

    /* --- 7. Animation ระหว่างรอวิเคราะห์ --- */
    .pixel-loader {
        display: flex;
        align-items: center;
        gap: 16px;
        padding: 14px 20px;
        margin-top: 12px;
        border: 1.5px solid rgba(74, 87, 89, 0.18);
        border-radius: 18px;
        background: rgba(222, 219, 210, 0.48);
        backdrop-filter: blur(4px);
        box-shadow: 0 6px 18px rgba(74, 87, 89, 0.06);
    }
    .eq-bars {
        display: flex;
        align-items: center;
        gap: 5px;
        height: 26px;
    }
    .eq-bar {
        width: 5px;
        height: 8px;
        border: none;
        border-radius: 999px;
        animation: eqWave 1.1s ease-in-out infinite;
    }
    .eq-bar:nth-child(odd)  { background: #EDAFB8; }
    .eq-bar:nth-child(even) { background: #B0C4B1; }
    .eq-bar:nth-child(1) { animation-delay: 0.00s; }
    .eq-bar:nth-child(2) { animation-delay: 0.15s; }
    .eq-bar:nth-child(3) { animation-delay: 0.30s; }
    .eq-bar:nth-child(4) { animation-delay: 0.45s; }
    .eq-bar:nth-child(5) { animation-delay: 0.60s; }

    @keyframes eqWave {
        0%, 100% { height: 7px;  opacity: 0.6; }
        50%      { height: 24px; opacity: 1; }
    }

    .loader-title {
        font-family: 'Fredoka', 'GoogleSans', sans-serif;
        font-size: 1rem;
        font-weight: 500;
        color: #4A5759;
    }
    .loader-sub {
        font-family: 'Fredoka', 'GoogleSans', sans-serif;
        font-size: 0.85rem;
        color: #4A5759;
        opacity: 0.72;
    }

    /* --- 8. ปุ่ม Download CSV --- */
    [data-testid="stDownloadButton"] button {
        font-family: 'Fredoka', 'GoogleSans', sans-serif !important;
        font-size: 1.02rem !important;
        font-weight: 500 !important;
        letter-spacing: 0.5px;
        padding: 0.45rem 1.6rem !important;
        background-color: #FFFFFF !important;
        color: #4A5759 !important;
        border: 1.5px solid rgba(74, 87, 89, 0.25) !important;
        border-radius: 14px !important;
        box-shadow: 0 3px 0 rgba(74, 87, 89, 0.12), 0 6px 14px rgba(74, 87, 89, 0.06) !important;
        transition: transform 0.18s ease, box-shadow 0.18s ease, background-color 0.2s ease !important;
    }
    [data-testid="stDownloadButton"] button:hover {
        background-color: #FAF8F5 !important;
        color: #4A5759 !important;
        border-color: rgba(74, 87, 89, 0.35) !important;
        transform: translateY(-2px);
        box-shadow: 0 5px 0 rgba(74, 87, 89, 0.12), 0 8px 18px rgba(74, 87, 89, 0.08) !important;
    }
    [data-testid="stDownloadButton"] button:active {
        transform: translateY(2px) !important;
        box-shadow: 0 1px 0 rgba(74, 87, 89, 0.12), 0 2px 6px rgba(74, 87, 89, 0.05) !important;
    }

</style>

<div class="pixel-bg" aria-hidden="true">
<svg class="px-sprite px-1" viewBox="0 0 8 10" shape-rendering="crispEdges" fill="#EDAFB8"><rect x="4" y="1" width="1" height="7"/><rect x="5" y="1" width="1" height="1"/><rect x="6" y="2" width="1" height="2"/><rect x="5" y="4" width="1" height="1"/><rect x="2" y="6" width="3" height="3"/><rect x="1" y="7" width="1" height="1"/></svg>
<svg class="px-sprite px-2" viewBox="0 0 12 10" shape-rendering="crispEdges" fill="#B0C4B1"><rect x="3" y="1" width="8" height="2"/><rect x="3" y="3" width="1" height="5"/><rect x="10" y="3" width="1" height="4"/><rect x="1" y="7" width="3" height="2"/><rect x="8" y="6" width="3" height="2"/></svg>
<svg class="px-sprite px-3" viewBox="0 0 7 8" shape-rendering="crispEdges" fill="#4A5759"><rect x="2" y="1" width="3" height="1"/><rect x="1" y="2" width="1" height="5"/><rect x="5" y="2" width="1" height="5"/><rect x="2" y="4" width="3" height="1"/></svg>
<svg class="px-sprite px-4" viewBox="0 0 8 9" shape-rendering="crispEdges" fill="#EDAFB8"><rect x="2" y="1" width="4" height="1"/><rect x="1" y="2" width="1" height="1"/><rect x="2" y="3" width="1" height="1"/><rect x="1" y="4" width="1" height="4"/><rect x="6" y="2" width="1" height="6"/></svg>
<svg class="px-sprite px-5" viewBox="0 0 7 7" shape-rendering="crispEdges" fill="#B0C4B1"><rect x="3" y="0" width="1" height="7"/><rect x="0" y="3" width="7" height="1"/><rect x="2" y="2" width="3" height="3"/></svg>
<svg class="px-sprite px-6" viewBox="0 0 8 10" shape-rendering="crispEdges" fill="#4A5759"><rect x="4" y="1" width="1" height="7"/><rect x="5" y="1" width="1" height="1"/><rect x="6" y="2" width="1" height="2"/><rect x="5" y="4" width="1" height="1"/><rect x="2" y="6" width="3" height="3"/><rect x="1" y="7" width="1" height="1"/></svg>
</div>
""")
st.markdown(
    '<div class="pixel-bg" aria-hidden="true">'
    '<div class="px-sprite px-1"></div>'
    '<div class="px-sprite px-2"></div>'
    '<div class="px-sprite px-3"></div>'
    '<div class="px-sprite px-4"></div>'
    '<div class="px-sprite px-5"></div>'
    '<div class="px-sprite px-6"></div>'
    '</div>',
    unsafe_allow_html=True,
)

# Sidebar
with st.sidebar:
    st.header("· About ·")
    st.html('<div style="font-size: 0.85rem; opacity: 0.9;">· · ─────── ·♫· ─────── · ·</span></div>')
    st.markdown(
        "This website was created as part of the coursework for "
        "**2209261: Basic Programming for Natural Language Processing (BASIC PROG NLP)**."
        )
    st.markdown("**Developed by:** Wanasnun Buanoi")
    st.markdown("**Powered by:** Google Gemini API for text & video lyric analysis.")
    st.html('<div style="font-size: 0.85rem; letter-spacing: 2px; margin-top: 6px;">♪ ♫ ♩ A · ก · あ · 한 ♩ ♫ ♪</span></div>')

# Title
st.html("""
<div class="header-box">
    <div class="header-ornament">♫  ·  ⋆  ·  ｡  ♪  ₊  ˚  ♬  ﾟ.  ⋆  ₊  ♪  ·  ｡  ♬  ·  ♫</span></div>
    <div class="header-title">Lyric2Vocab <span class="pink">⋆ ݁♫ .</div>
    <div class="header-sub"><span class="pink">♪</span> ♫ <span class="pink">♩</span> A · <span class="pink">ก</span> · あ · <span class="pink">한</span> · Ñ <span class="pink">♩</span> ♫ <span class="pink">♪</span></div>
</div>
""")

st.write("𝄢 Extract notable vocabulary and phrases from song lyrics or public YouTube videos,  \ncomplete with part of speech, meanings, and translations tailored to the song context.")
st.divider()

# Input
song_info = st.text_input("**Song / Artist** (Optional)", 
                          placeholder="e.g., Hong Kong - The Weeknd, รอ SIS (TER) - DICEBLUE")

col1, col2 = st.columns(2)
with col1:
    og_lang = st.selectbox('**Original Language**',options=supported_languages,index=None,
        placeholder="Select original language")
with col2:
    target_lang = st.selectbox("**Target Language**",options=supported_languages,index=None,
        placeholder="Select target language")


mode = (
    st.segmented_control(
        "**Input Source**",
        options=["Paste Lyrics", "YouTube URL"],
        default="Paste Lyrics",
    )
    or "Paste Lyrics"
)

raw_lyric, raw_url = "", ""

if mode == "Paste Lyrics":
    raw_lyric = st.text_area("**Lyrics**", 
                placeholder="Paste lyrics here...\n(supports Thai, English, Japanese, Chinese, Korean, Spanish)",
                height=200,)
else:
    raw_url = st.text_input("**YouTube Video URL**", 
                            placeholder="e.g., https://www.youtube.com/watch?v=... or https://youtu.be/...",
    )
    st.caption("Supports public YouTube video links only (playlists and channels are not supported).")

    if raw_url.strip() and not is_valid_youtube_url(raw_url):
        st.warning("Please enter a valid YouTube video URL")

num_words = st.slider('**Number of Words**', min_value=3,max_value=MAX_WORDS,value=10,step=1)

# Button
is_ready = bool(
    og_lang
    and target_lang
    and (raw_lyric.strip() if mode == "Paste Lyrics" else is_valid_youtube_url(raw_url))
)

analyze_clicked = st.button("♫  **Analyze**  ♫", type="primary", disabled=not is_ready)
loader_box = st.empty()

if analyze_clicked:
    st.toast("♪ Tuning into your lyrics...")
    loader_box.html("""
    <div class="pixel-loader">
        <div class="eq-bars">
            <div class="eq-bar"></div>
            <div class="eq-bar"></div>
            <div class="eq-bar"></div>
            <div class="eq-bar"></div>
            <div class="eq-bar"></div>
        </div>
        <div>
            <div class="loader-title">( 〜  ANALYZING LYRICS  〜 )</div>
            <div class="loader-sub">♪ Extracting vocabulary & translations  ( A » ก » あ ) ...</div>
        </div>
    </div>
    """)
    try:
        df_result = run_pipeline(
            og_lang,
            target_lang,
            raw_lyric=raw_lyric,
            raw_url=raw_url,
            )
        st.session_state["df_vocab"] = df_result
        st.session_state["song_info"] = song_info.strip()

        st.toast("♫ Analysis complete!")

    except ValueError as e:
        st.warning(str(e))
    except Exception as e:
        st.error(f"API Error: {e}")
    finally:
        loader_box.empty()


# CSV
if "df_vocab" in st.session_state:
    st.divider()
    saved_song = st.session_state.get("song_info", "")

    if saved_song:
        st.subheader(f"𝄞 {saved_song}")
    else:
        st.subheader("𝄞 Vocabulary List")

    df_show = sort_vocab_df(st.session_state["df_vocab"].head(num_words))
    st.dataframe(df_show, use_container_width=True, hide_index=True,
                 column_config={
        "No.": st.column_config.NumberColumn(width=35),
        "Est. Level (CEFR)": st.column_config.TextColumn(width="small"),
        "Part of Speech": st.column_config.TextColumn(width="small"),
        "Description": st.column_config.TextColumn(width="large"),
        f"in {target_lang}": st.column_config.TextColumn(width="medium"),
    },)

    if len(df_show) < num_words:
        st.caption(
            f"Note: Only {len(df_show)} notable words/phrases were found in these lyrics (fewer than requested)."
        )

    safe_song = re.sub(r'[\\/*?:"<>|]+', "_", saved_song).strip(" _")
    file_name = f"{safe_song}_vocab.csv" if safe_song else "lyrics_vocab.csv"
    csv_data = df_show.to_csv(index=False).encode("utf-8-sig")

    st.download_button(
        label="Download as CSV",
        data=csv_data,
        file_name=file_name,
        mime="text/csv",
    )

st.divider()
st.html("""
<p style="text-align: center; font-size: 0.85rem; opacity: 0.65; margin-top: 0;">
    ♮ · Disclaimer: AI-generated results may be inaccurate. Please verify important details. ♭ ♯
</p>
""")
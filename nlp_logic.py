######

import re
import pandas as pd
import streamlit as st
from google import genai
from google.genai import types, errors
from pydantic import BaseModel, Field
from typing import Literal

######

# Setting
supported_languages = ["Thai", "English", "Chinese", "Japanese", "Korean", "Spanish"]
MODEL = "gemini-3.5-flash-lite"
MAX_WORDS = 20

@st.cache_resource
def get_client():
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
client = get_client()


# Text Cleaning & URL Validation
def clean_lyric(text):
    text = re.sub(r"\[.*?\]|\(.*?\)", "", text)
    text = re.sub(r"[^\w\sก-๙'’.,!?-]", "", text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)

def extract_youtube_id(url: str) -> str | None:
    if not url or not url.strip():
        return None
    pattern = re.compile(
        r"^https?://(www\.|m\.|music\.)?"
        r"(youtube\.com/(watch\?.*v=|shorts/)|youtu\.be/)"
        r"([a-zA-Z0-9_-]{11})([&?#].*)?$"
    )
    match = pattern.match(url.strip())
    return match.group(4) if match else None

def is_valid_youtube_url(url: str) -> bool:
    return extract_youtube_id(url) is not None


# Gemini Schema
class VocabItem(BaseModel):
    vocab: str = Field(
        description="คำศัพท์หรือวลีที่น่าสนใจในรูปฐาน (base form / lemma / รูปพจนานุกรม) โดยไม่ผันรูป")
    reading: str = Field(
        description=(
            "คำอ่านของคำศัพท์: ใส่พินอินพร้อมวรรณยุกต์สำหรับ Chinese (เช่น páihuái), "
            "โรมันจิสำหรับ Japanese (เช่น setsunai), "
            "Revised Romanization สำหรับ Korean (เช่น geuriwohada) "
            "หากเป็นภาษาอื่นให้คืนค่าว่าง \"\""
        ))
    pos: str = Field(description="ชนิดของคำ (ใช้ภาษาไทยหากเนื้อเพลงเป็นภาษาไทย และใช้ภาษาอังกฤษสำหรับภาษาอื่น)")
    cefr: Literal["A1", "A2", "B1", "B2", "C1", "C2"] = Field(
        description="ระดับความยากของคำศัพท์โดยประมาณเทียบตามกรอบ CEFR (A1 ง่ายสุด ถึง C2 ยากสุด)"
    )
    description: str = Field(description="อธิบายความหมายอย่างง่ายในภาษาเดียวกับเนื้อเพลง")
    translation: str = Field(description="คำแปลในภาษาเป้าหมายที่ตรงกับบริบทของเพลง")

class LyricAnalysisResult(BaseModel):
    vocabularies: list[VocabItem]

def get_pos_guide(og_lang: str) -> str:
    if og_lang == "Thai":
        return "เป็นภาษาไทย เช่น คำนาม, คำกริยา, คำวิเศษณ์, สำนวน, คำสแลง"
    return "เป็นภาษาอังกฤษ เช่น Noun, Verb, Adjective, Adverb, Idiom, Slang"

def build_prompt(og_lang: str, target_lang: str, max_words: int, source_instruction: str, lyric_text: str = "") -> str:
    pos_guide = get_pos_guide(og_lang)
    lyric_section = f"\n    เนื้อเพลง:\n    {lyric_text}" if lyric_text else ""
    reading_guides = {
        "Japanese": "\n    - ระบุคำอ่านโรมันจิในฟิลด์ reading ทุกคำ เช่น setsunai",
        "Chinese": "\n    - ระบุพินอินพร้อมวรรณยุกต์ในฟิลด์ reading ทุกคำ เช่น páihuái",
        "Korean": "\n    - ระบุคำอ่านอักษรโรมัน (Revised Romanization) ในฟิลด์ reading ทุกคำ เช่น geuriwohada",
    }
    reading_rule = reading_guides.get(og_lang, '\n    - ให้ฟิลด์ reading เป็นค่าว่าง ""')

    return f"""
    {source_instruction} (เพลงภาษา {og_lang}) และคัดเลือกคำศัพท์หรือวลีที่น่าสนใจและควรเรียนรู้
    (หลีกเลี่ยงคำพื้นฐานง่ายเกินไป) จำนวนสูงสุด {max_words} คำ
    หากมีคำที่น่าสนใจไม่ถึง {max_words} คำ หรือไม่มีเนื้อร้องให้สกัด ให้คืนค่าเท่าที่มีจริง ห้ามแต่งคำเพิ่ม

    เงื่อนไขของคำศัพท์:
    - ให้ดึงออกมาเป็น "รูปฐาน (base form / lemma / รูปพจนานุกรม)" ที่ไม่ได้ผันรูปตามกาล เพศ พจน์ หรือบริบทไวยากรณ์ (ยกเว้นกรณีที่เป็นสำนวนหรือวลีตายตัว ให้คงรูปสำนวนนั้นไว้) {reading_rule}

    สำหรับแต่ละคำ ให้ระบุ:
    - ชนิดของคำ (POS) {pos_guide}
    - ระดับความยากโดยประมาณเทียบตามกรอบ CEFR (A1, A2, B1, B2, C1, หรือ C2)
    - คำอธิบายความหมายแบบเข้าใจง่ายเป็นภาษา {og_lang}
    - คำแปลให้ตรงกับบริบทเพลงเป็นภาษา {target_lang}
    {lyric_section}
    """

def _generate_vocab(contents, is_youtube: bool = False) -> list[dict]:
    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=LyricAnalysisResult,
                temperature=0.3,
            ),
        )
        if not response.text:
            raise ValueError("Unable to extract data from this source. Please try again.")

        parsed = LyricAnalysisResult.model_validate_json(response.text)
        return parsed.model_dump()["vocabularies"]

    except errors.APIError as e:
        err_msg = str(e).lower()
        if e.code == 429 or "quota" in err_msg or "resource_exhausted" in err_msg:
            raise ValueError(
                "API quota exceeded (the video may be too long or rate limit reached). Please wait a moment or try a shorter song."
            )

        if is_youtube and e.code in (400, 403, 404):
            raise ValueError(
                "Unable to retrieve data from this link (the video may be private, deleted, or restricted). Please try again."
            )

        raise ValueError(f"Gemini API error ({e.code}): {e.message}")


# Cached Analysis Functions
@st.cache_data(show_spinner=False)
def analyze_lyrics(cleaned_text, og_lang, target_lang, max_words=MAX_WORDS):
    prompt = build_prompt(
        og_lang=og_lang,
        target_lang=target_lang,
        max_words=max_words,
        source_instruction="วิเคราะห์เนื้อเพลงด้านล่าง",
        lyric_text=cleaned_text,
    )
    return _generate_vocab(prompt, is_youtube=False)


@st.cache_data(show_spinner=False)
def analyze_youtube(clean_url, og_lang, target_lang, max_words=MAX_WORDS):
    prompt = build_prompt(
        og_lang=og_lang,
        target_lang=target_lang,
        max_words=max_words,
        source_instruction="ดึงเนื้อร้องจากเสียงหรือคำบรรยายในวิดีโอ YouTube ที่แนบมานี้ แล้ววิเคราะห์เนื้อเพลง",
    )
    contents = [
        types.Part.from_uri(file_uri=clean_url, mime_type="video/*"),
        prompt,
    ]
    return _generate_vocab(contents, is_youtube=True)


# DataFrame
def create_vocab_df(vocab_list, og_lang, target_lang):
    target_col = f"in {target_lang}"
    needs_reading = og_lang in ("Japanese", "Chinese", "Korean")

    rows = []
    for i, item in enumerate(vocab_list, start=1):
        vocab_text = item["vocab"]
        reading = item.get("reading", "").strip()
        if needs_reading and reading:
            vocab_text = f"{vocab_text} ({reading})"

        rows.append(
            {
                "No.": i,
                "Vocab": vocab_text,
                "Part of Speech": item["pos"],
                "Est. Level (CEFR)": item["cefr"],
                target_col: item["translation"],
                "Description": item["description"],
            }
        )
    return pd.DataFrame(rows)

# Sort DF
CEFR_ORDER = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6}
def sort_vocab_df(df: pd.DataFrame) -> pd.DataFrame:
    df_sorted = df.copy()
    df_sorted["_order"] = df_sorted["Est. Level (CEFR)"].map(CEFR_ORDER).fillna(99)
    df_sorted = (
        df_sorted.sort_values("_order", kind="mergesort")
        .drop(columns=["_order"])
        .reset_index(drop=True)
    )
    df_sorted["No."] = range(1, len(df_sorted) + 1)
    return df_sorted


# Pipeline
def run_pipeline(og_lang, target_lang, raw_lyric="", raw_url=""):
    if not og_lang or og_lang not in supported_languages:
        raise ValueError("Please select the original language.")

    if not target_lang or target_lang not in supported_languages:
        raise ValueError("Please select a target language.")

    if og_lang == target_lang:
        raise ValueError("Original and target languages must be different.")

    # YouTube
    if raw_url and raw_url.strip():
        video_id = extract_youtube_id(raw_url)
        if not video_id:
            raise ValueError("Please enter a valid YouTube video URL before analyzing.")

        # Convert to single video URL (strips playlist parameters)
        clean_url = f"https://www.youtube.com/watch?v={video_id}"
        vocab_list = analyze_youtube(clean_url, og_lang, target_lang, max_words=MAX_WORDS)

        if not vocab_list:
            raise ValueError("Unable to extract lyrics from this video. Please make sure the video has clear vocals/lyrics and try again.")

    # Plain text
    elif raw_lyric and raw_lyric.strip():
        cleaned_text = clean_lyric(raw_lyric)
        if not cleaned_text:
            raise ValueError("No valid lyrics found to analyze.")

        vocab_list = analyze_lyrics(cleaned_text, og_lang, target_lang, max_words=MAX_WORDS)

        if not vocab_list:
            raise ValueError("No notable vocabulary found in the provided lyrics.")

    else:
        raise ValueError("Please enter lyrics or a YouTube URL.")

    return create_vocab_df(vocab_list, og_lang, target_lang)


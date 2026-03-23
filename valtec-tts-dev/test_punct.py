import sys
import os

project_root = r"c:\Tiktok_AFF\Du_An_Aff\Tool_Video\TOOL_CODE\Tool_Dichtiengtrung\valtec-tts-dev"
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.vietnamese.text_processor import process_vietnamese_text
from src.vietnamese.phonemizer import text_to_phonemes

test_texts = [
    "Xin chào các bạn, hôm nay thế nào?",
    "Giá bán là 100.000đ.",
    "Tôi đi (chơi) nhé!",
    "Dấu ngoặc kép \"Xin chào\". Dấu chấm phẩy; Dấu hai chấm: ngoặc vuông [] và ngoặc nhọn {}",
]

for text in test_texts:
    processed = process_vietnamese_text(text)
    phones, tones, word2ph = text_to_phonemes(processed, use_viphoneme=True)
    phones_char, tones_char, word2ph_char = text_to_phonemes(processed, use_viphoneme=False)
    
    print(f"Original: {text}")
    print(f"Processed: {processed}")
    print(f"Phones (vp) : {' '.join(phones)}")
    print(f"Tones  (vp) : {tones}")
    print(f"Phones (char): {' '.join(phones_char)}")
    print(f"Tones  (char): {tones_char}")
    print("-" * 50)

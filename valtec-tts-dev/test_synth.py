import sys
import os
import torch

project_root = r"c:\Tiktok_AFF\Du_An_Aff\Tool_Video\TOOL_CODE\Tool_Dichtiengtrung\valtec-tts-dev"
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.vietnamese.text_processor import process_vietnamese_text
from valtec_tts.tts import TTS

# Initialize TTS
tts = TTS()

texts = [
    "Xin chào các bạn, hôm nay thế nào?",
    "Xin chào các bạn. Hôm nay thế nào?",
    "Xin chào các bạn! Hôm nay thế nào?",
    "100%"
]

for t in texts:
    print(f"\nProcessing: {t}")
    processed = process_vietnamese_text(t)
    print(f"Processed: {processed}")
    
    # Try to synthesize
    try:
        audio, sr = tts.synthesize(processed)
        print(f"Synthesized shape: {audio.shape}")
    except Exception as e:
        print(f"Error: {e}")

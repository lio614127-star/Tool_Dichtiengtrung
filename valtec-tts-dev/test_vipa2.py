import sys
import os

project_root = r"c:\Tiktok_AFF\Du_An_Aff\Tool_Video\TOOL_CODE\Tool_Dichtiengtrung\valtec-tts-dev"
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from viphoneme import vi2IPA

text = "Xin chào, đây là giọng nói mẫu để bạn nghe thử."
ipa = vi2IPA(text)
print("Input:", text)
print("Raw vi2IPA output:", ipa)

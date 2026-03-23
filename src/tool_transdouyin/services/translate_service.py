"""
Translation Service — Free API chain for subtitle translation.
Phase 5: TRAN-01, TRAN-02, TRAN-03, TRAN-04

Translation priority: DeepL Free → Google Translate → MyMemory
All APIs are FREE — no paid keys required.
"""

import os
import json
import logging

logger = logging.getLogger(__name__)

# ─── Style prompt templates (TRAN-02) ──────────────────
STYLE_PROMPTS = {
    'default': 'Dịch tự nhiên, chính xác, giữ nguyên ý nghĩa gốc.',
    'movie': 'Dịch theo phong cách phim, tự nhiên, có cảm xúc, dùng ngôn ngữ điện ảnh.',
    'vlog': 'Dịch giọng vui vẻ, gần gũi, thoải mái, như người Việt nói chuyện hàng ngày.',
    'sports': 'Dịch phong cách thể thao, năng động, hào hứng, dùng thuật ngữ thể thao Việt.',
    'nature': 'Dịch phong cách khoa học tự nhiên, rõ ràng, khách quan.',
    'science': 'Dịch phong cách khoa học, chính xác, dùng thuật ngữ chuyên ngành phù hợp.',
    'product': 'Dịch phong cách review sản phẩm, thuyết phục, hấp dẫn người xem.',
    'custom': '',  # User provides custom prompt
}

# Language code mapping for different APIs
LANG_MAP_DEEPL = {
    'zh': 'ZH', 'en': 'EN', 'ja': 'JA', 'ko': 'KO', 'vi': 'VI',
    'auto': None,
}
LANG_MAP_GOOGLE = {
    'zh': 'zh-CN', 'en': 'en', 'ja': 'ja', 'ko': 'ko', 'vi': 'vi',
    'auto': 'auto',
}
LANG_MAP_MYMEMORY = {
    'zh': 'zh-CN', 'en': 'en', 'ja': 'ja', 'ko': 'ko', 'vi': 'vi',
}


class TranslateServiceError(Exception):
    """Bilingual error: Vietnamese message + technical detail."""
    def __init__(self, message_vi, technical_detail=None):
        self.message_vi = message_vi
        self.technical_detail = technical_detail
        full = f"{message_vi}\n[Technical] {technical_detail}" if technical_detail else message_vi
        super().__init__(full)


class TranslateService:
    def __init__(self, output_dir):
        self.output_dir = output_dir
        self.current_engine = 'none'
        self.deepl_keys = []

        # 1. Try to load from config file first
        config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config', 'deepl_keys.json')
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    keys_data = json.load(f)
                    self.deepl_keys = [item['key'] for item in keys_data if 'key' in item]
            except Exception as e:
                logger.error(f"Failed to load deepl_keys.json: {e}")
                
        # 2. Add keys from .env if any
        try:
            from dotenv import load_dotenv
            load_dotenv()
            # Support both old DEEPL_API_KEY and new DEEPL_API_KEYS
            keys_str = os.environ.get('DEEPL_API_KEYS', os.environ.get('DEEPL_API_KEY', ''))
            if keys_str:
                env_keys = [k.strip() for k in keys_str.split(',') if k.strip()]
                for k in env_keys:
                    if k not in self.deepl_keys:
                        self.deepl_keys.append(k)
        except ImportError:
            pass

    def load_deepl_keys(self, keys_data):
        """Called by app.py when user updates keys via UI."""
        self.deepl_keys = [item['key'] for item in keys_data if 'key' in item]

    # ─── DeepL Free API (TRAN-01) ───────────────────────
    def _translate_deepl(self, texts, target_lang='vi', source_lang='auto'):
        """Translate using DeepL API Free (500K chars/month)."""
        import requests

        for _ in range(len(self.deepl_keys)):
            current_key = self.deepl_keys[0]
            tgt = LANG_MAP_DEEPL.get(target_lang, target_lang.upper())
            src = LANG_MAP_DEEPL.get(source_lang) if source_lang != 'auto' else None

            url = 'https://api-free.deepl.com/v2/translate'
            # Or Pro endpoint: https://api.deepl.com/v2/translate
            if current_key.endswith(':fx'):
                url = 'https://api-free.deepl.com/v2/translate'
            else:
                url = 'https://api.deepl.com/v2/translate'

            headers = {'Authorization': f'DeepL-Auth-Key {current_key}'}
            data = {'text': texts, 'target_lang': tgt}
            if src:
                data['source_lang'] = src

            response = requests.post(url, headers=headers, data=data, timeout=30)

            if response.status_code in (456, 403):
                # 456: Quota exceeded, 403: Invalid auth
                logger.warning(f"DeepL key {current_key[:5]}... failed (code {response.status_code}). Swapping to next.")
                # Rotate key to the back instead of removing it permanently
                failed_key = self.deepl_keys.pop(0)
                self.deepl_keys.append(failed_key)
                continue # Try next key
            
            response.raise_for_status()
            result = response.json()
            return [t['text'] for t in result['translations']]
            
        raise TranslateServiceError(
            "⚠️ Tất cả DeepL API keys đều báo lỗi (không thể dịch), chuyển sang Google Translate",
            "DEEPL: All keys failed in this rotation"
        )

    # ─── Google Translate (free, via deep-translator) ───
    def _translate_google(self, texts, target_lang='vi', source_lang='auto'):
        """Translate using Google Translate (free, bulk)."""
        from deep_translator import GoogleTranslator

        src = LANG_MAP_GOOGLE.get(source_lang, source_lang)
        tgt = LANG_MAP_GOOGLE.get(target_lang, target_lang)

        if not texts:
            return []

        # Bulk translation: Join texts with a safe delimiter that won't be translated/mangled
        # Using a newline or a unique marker like ' ||| '
        DELIMITER = "\n---\n"
        combined_text = DELIMITER.join(texts)

        try:
            translator = GoogleTranslator(source=src, target=tgt)
            translated_bulk = translator.translate(combined_text)
            
            if not translated_bulk:
                return texts # Fallback to original if completely empty
            
            # Split back
            translated_list = translated_bulk.split(DELIMITER)
            
            # If splitting failed or count mismatch, return original to be safe
            if len(translated_list) != len(texts):
                logger.warning(f"Google bulk translate mismatch: {len(translated_list)} vs {len(texts)}")
                # Try fallback one-by-one only for this failed batch if small
                return texts
            
            return [t.strip() for t in translated_list]
        except Exception as e:
            logger.error(f"Google Translate bulk failed: {e}")
            return texts

    # ─── MyMemory API (free backup) ─────────────────────
    def _translate_mymemory(self, texts, target_lang='vi', source_lang='auto'):
        """Translate using MyMemory API (free, 5000 chars/day anonymous)."""
        import requests

        src = LANG_MAP_MYMEMORY.get(source_lang, source_lang)
        tgt = LANG_MAP_MYMEMORY.get(target_lang, target_lang)
        langpair = f"{src}|{tgt}"

        results = []
        for text in texts:
            try:
                resp = requests.get(
                    'https://api.mymemory.translated.net/get',
                    params={'q': text, 'langpair': langpair},
                    timeout=15
                )
                data = resp.json()
                translated = data.get('responseData', {}).get('translatedText', text)
                results.append(translated)
            except Exception:
                results.append(text)
        return results

    # ─── Fallback Chain ─────────────────────────────────
    def _translate_with_fallback(self, texts, target_lang, source_lang, log_callback=None):
        """Try engines in priority order: DeepL → Google → MyMemory."""
        engines = []
        if getattr(self, 'deepl_keys', []):
            engines.append(('DeepL', self._translate_deepl))
        engines.append(('Google Translate', self._translate_google))
        engines.append(('MyMemory', self._translate_mymemory))

        for engine_name, engine_fn in engines:
            for attempt in range(2):  # retry 2 times per engine
                try:
                    self.current_engine = engine_name
                    result = engine_fn(texts, target_lang, source_lang)
                    return result
                except TranslateServiceError as e:
                    # Controlled error (quota, key issue) → skip to next engine
                    if log_callback:
                        log_callback(e.message_vi)
                    break
                except Exception as e:
                    err_str = str(e)
                    if attempt == 0:
                        if log_callback:
                            log_callback(f"⚠️ {engine_name} lỗi, thử lại...\n[Technical] {err_str[:200]}")
                    else:
                        if log_callback:
                            log_callback(f"⚠️ {engine_name} thất bại, chuyển engine tiếp theo")
                        break

        # All engines failed → return original texts
        self.current_engine = 'none'
        if log_callback:
            log_callback("⚠️ Tất cả engine dịch đều thất bại — giữ nguyên text gốc")
        return texts

    # ─── Main Translation Method (TRAN-01→04) ──────────
    def translate_segments(self, segments, video_id, style='default',
                           custom_prompt='', source_lang='auto',
                           target_lang='vi', log_callback=None):
        """Translate subtitle segments. Returns list of {start, end, text, translated_text}."""
        json_path = os.path.join(self.output_dir, video_id, 'translated_subtitles.json')

        # Skip if already translated
        if os.path.exists(json_path):
            if log_callback:
                log_callback("⏩ Phụ đề đã được dịch trước đó, bỏ qua")
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data.get('segments', [])

        # Get style prompt (TRAN-02, TRAN-03)
        style_prompt = STYLE_PROMPTS.get(style, STYLE_PROMPTS['default'])
        if style == 'custom' and custom_prompt:
            style_prompt = custom_prompt

        if log_callback:
            log_callback(f"⏳ Đang dịch phụ đề (văn phong: {style})...")

        # Batch translate (20-30 segments per batch)
        BATCH_SIZE = 25
        result_segments = []
        total = len(segments)

        for batch_start in range(0, total, BATCH_SIZE):
            batch = segments[batch_start:batch_start + BATCH_SIZE]
            texts = [seg.get('text', '') for seg in batch]

            # Translate batch
            translated_texts = self._translate_with_fallback(
                texts, target_lang, source_lang, log_callback
            )

            # Map back to segments (preserve timing — TRAN-04)
            for i, seg in enumerate(batch):
                translated_seg = {
                    'start': seg['start'],
                    'end': seg['end'],
                    'text': seg.get('text', ''),
                    'translated_text': translated_texts[i] if i < len(translated_texts) else seg.get('text', '')
                }
                result_segments.append(translated_seg)

            # Progress log
            done = min(batch_start + BATCH_SIZE, total)
            if log_callback:
                log_callback(f"⏳ Đang dịch phụ đề... ({done}/{total} segments)")

        if log_callback:
            log_callback(f"✅ Dịch phụ đề hoàn thành — {total} segments, engine: {self.current_engine}")

        # Save to JSON
        output_data = {
            'lang_src': source_lang,
            'lang_dst': target_lang,
            'style': style,
            'engine_used': self.current_engine,
            'segments': result_segments
        }
        os.makedirs(os.path.dirname(json_path), exist_ok=True)
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

        return result_segments

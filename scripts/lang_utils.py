#!/usr/bin/env python3
"""Shared helpers for normalizing arbitrary languages and matching Android resource qualifiers."""

from __future__ import annotations

import re
from typing import Callable

# Exact folder names verified from ingbrzy/Xiaomi.eu-HyperOS-4.0-XML-Global (qcom-sdk37).
XIAOMI_EU_LANG_MAP: dict[str, str] = {
    "ar": "Arabic",
    "az": "Azerbaijani",
    "be": "Belarusian",
    "bg": "Bulgarian",
    "my": "Burmese",
    "ca": "Catalan",
    "hr": "Croatian",
    "cs": "Czech",
    "da": "Danish",
    "nl": "Dutch",
    "en": "English",
    "fi": "Finnish",
    "fr": "French",
    "de": "German",
    "el": "Greek",
    "he": "Hebrew",
    "iw": "Hebrew",
    "hu": "Hungarian",
    "it": "Italian",
    "ja": "Japanese",
    "ko": "Korean",
    "lt": "Lithuanian",
    "nb": "Norwegian",
    "no": "Norwegian",
    "fa": "Persian",
    "pl": "Polish",
    "pt-br": "Portuguese-Brazil",
    "pt-rbr": "Portuguese-Brazil",
    "pt-pt": "Portuguese-Portugal",
    "pt-rpt": "Portuguese-Portugal",
    "pt": "Portuguese-Portugal",
    "ro": "Romanian",
    "ru": "Russian",
    "sr": "Serbian",
    "sk": "Slovak",
    "sl": "Slovenian",
    "es": "Spanish",
    "sv": "Swedish",
    "th": "Thai",
    "tr": "Turkish",
    "uk": "Ukrainian",
    "vi": "Vietnamese",
}

# Preferred canonical Android qualifier for each Xiaomi.eu folder name (lowercase key).
FOLDER_TO_ANDROID_CODE: dict[str, str] = {
    "arabic": "ar",
    "azerbaijani": "az",
    "belarusian": "be",
    "bulgarian": "bg",
    "burmese": "my",
    "catalan": "ca",
    "croatian": "hr",
    "czech": "cs",
    "danish": "da",
    "dutch": "nl",
    "english": "en",
    "finnish": "fi",
    "french": "fr",
    "german": "de",
    "greek": "el",
    "hebrew": "he",
    "hungarian": "hu",
    "italian": "it",
    "japanese": "ja",
    "korean": "ko",
    "lithuanian": "lt",
    "norwegian": "nb",
    "persian": "fa",
    "polish": "pl",
    "portuguese-brazil": "pt-rBR",
    "portuguese-portugal": "pt-rPT",
    "romanian": "ro",
    "russian": "ru",
    "serbian": "sr",
    "slovak": "sk",
    "slovenian": "sl",
    "spanish": "es",
    "swedish": "sv",
    "thai": "th",
    "turkish": "tr",
    "ukrainian": "uk",
    "vietnamese": "vi",
}

ANDROID_LEGACY_ALIASES: dict[str, tuple[str, ...]] = {
    "he": ("he", "iw"),
    "iw": ("iw", "he"),
    "id": ("id", "in"),
    "in": ("in", "id"),
    "yi": ("yi", "ji"),
    "ji": ("ji", "yi"),
    "nb": ("nb", "no"),
    "no": ("no", "nb"),
}

KNOWN_APK_LABELS: dict[str, str] = {
    "vi": "vietnamese",
    "en": "english",
    "all": "multilang",
}

_LANG_REGION_RE = re.compile(r"^([a-z]{2,3})[-_]r?([a-z]{2})$", re.IGNORECASE)
_SLUG_INVALID_RE = re.compile(r"[^a-zA-Z0-9._-]+")
_SIMPLE_LANG_RE = re.compile(r"^[a-z]{2,3}$", re.IGNORECASE)


def parse_lang_tokens(raw: str | None) -> list[str]:
    """Split a comma-separated language spec into non-empty tokens; returns ['all'] for empty/all."""
    if not raw or not raw.strip():
        return ["all"]
    tokens = [t.strip() for t in raw.split(",") if t.strip()]
    if not tokens or any(t.lower() == "all" for t in tokens):
        return ["all"]
    seen: set[str] = set()
    deduped: list[str] = []
    for tok in tokens:
        key = tok.lower()
        if key not in seen:
            seen.add(key)
            deduped.append(tok)
    return deduped


def normalize_android_lang(token: str) -> str:
    """Convert a language code or Xiaomi.eu folder name into an Android qualifier (e.g. vi, pt-rBR, zh-rCN)."""
    cleaned = token.strip()
    if not cleaned:
        return ""
    lower = cleaned.lower()
    if lower in FOLDER_TO_ANDROID_CODE:
        return FOLDER_TO_ANDROID_CODE[lower]
    if lower.startswith("b+"):
        return cleaned
    m = _LANG_REGION_RE.match(cleaned)
    if m:
        return f"{m.group(1).lower()}-r{m.group(2).upper()}"
    if _SIMPLE_LANG_RE.match(cleaned):
        return lower
    return cleaned


def resolve_xiaomi_eu_folder(token: str) -> str:
    """Map an Android/BCP-47 code or folder name to the Xiaomi.eu folder name when known."""
    cleaned = token.strip()
    if not cleaned:
        return ""
    lower = cleaned.lower()
    if lower in FOLDER_TO_ANDROID_CODE:
        code = FOLDER_TO_ANDROID_CODE[lower]
        return XIAOMI_EU_LANG_MAP.get(code.lower(), cleaned)
    if lower in XIAOMI_EU_LANG_MAP:
        return XIAOMI_EU_LANG_MAP[lower]
    # Try matching lang-region variants such as pt_BR -> pt-br -> Portuguese-Brazil
    m = _LANG_REGION_RE.match(cleaned)
    if m:
        lang = m.group(1).lower()
        region = m.group(2).lower()
        for key in (f"{lang}-{region}", f"{lang}-r{region}", lang):
            if key in XIAOMI_EU_LANG_MAP:
                return XIAOMI_EU_LANG_MAP[key]
    return cleaned


def resolve_xiaomi_eu_langs(raw: str | None) -> list[str]:
    """Resolve a user-supplied language spec into Xiaomi.eu folder names or ['all']."""
    tokens = parse_lang_tokens(raw)
    if tokens == ["all"]:
        return ["all"]
    seen: set[str] = set()
    resolved: list[str] = []
    for tok in tokens:
        folder = resolve_xiaomi_eu_folder(tok)
        key = folder.lower()
        if key not in seen:
            seen.add(key)
            resolved.append(folder)
    return resolved


def is_vi_only_or_all(raw: str | None) -> bool:
    """Return True if the language spec is 'all' or includes Vietnamese."""
    tokens = parse_lang_tokens(raw)
    if tokens == ["all"]:
        return True
    return any(normalize_android_lang(tok).lower() in ("vi", "vi-rvn") for tok in tokens)


def _pattern_for_android_lang(token: str) -> str:
    norm = normalize_android_lang(token)
    lower = norm.lower()
    if lower.startswith("b+"):
        return rf"(?:^|-){re.escape(lower)}(?:-|$)"
    m = _LANG_REGION_RE.match(norm)
    if m:
        lang = m.group(1).lower()
        region = m.group(2).lower()
        lang_opts = ANDROID_LEGACY_ALIASES.get(lang, (lang,))
        lang_group = "|".join(re.escape(c) for c in lang_opts)
        return rf"(?:^|-)(?:{lang_group})-r?{re.escape(region)}(?:-|$)"
    lang_opts = ANDROID_LEGACY_ALIASES.get(lower, (lower,))
    lang_group = "|".join(re.escape(c) for c in lang_opts)
    return rf"(?:^|-)(?:{lang_group})(?:-|$)"


def build_res_dir_matcher(lang_mode: str | None) -> Callable[[str], bool]:
    """Return a fast predicate checking whether an Android res/ subdirectory matches lang_mode."""
    tokens = parse_lang_tokens(lang_mode)
    if tokens == ["all"]:
        return lambda _name: True
    combined = re.compile("|".join(_pattern_for_android_lang(tok) for tok in tokens), re.IGNORECASE)
    return lambda name: bool(combined.search(name))


def sanitize_slug(raw: str) -> str:
    """Return a lowercase filename/artifact-safe slug."""
    cleaned = _SLUG_INVALID_RE.sub("-", raw.strip().lower()).strip("-._")
    return cleaned or "custom"


def apk_label_for_lang(lang_mode: str | None) -> str:
    """Compute the label segment for output APKs (keeps vietnamese/english/multilang compatibility)."""
    tokens = parse_lang_tokens(lang_mode)
    if tokens == ["all"]:
        return KNOWN_APK_LABELS["all"]
    norm_tokens = [normalize_android_lang(t).lower() for t in tokens]
    if len(norm_tokens) == 1 and norm_tokens[0] in KNOWN_APK_LABELS:
        return KNOWN_APK_LABELS[norm_tokens[0]]
    return sanitize_slug("-".join(norm_tokens))

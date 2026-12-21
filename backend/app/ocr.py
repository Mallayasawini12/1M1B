import base64
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Optional

try:
    import pymupdf  # type: ignore
except ImportError:
    pymupdf = None  # type: ignore

from app.config import settings

_COMMON_WORDS = {
    "the", "and", "for", "that", "this", "with", "are", "from", "was", "were",
    "have", "has", "not", "but", "can", "will", "into", "also", "such", "more",
    "than", "their", "they", "them", "these", "those", "which", "when", "where",
    "what", "about", "each", "other", "both", "used", "using", "between", "is",
    "in", "on", "at", "to", "of", "by", "as", "an", "or", "it", "be", "we", "you",
    "data", "system", "model", "learning", "algorithm", "function", "rule",
    "knowledge", "time", "process", "memory", "value", "table", "page", "unit",
    "definition", "example", "used", "one", "two", "all", "new", "may", "only",
}

_PS_OCR_SCRIPT = r"""
param([string]$InputDir, [string]$OutputJson)
$ErrorActionPreference = 'Stop'

Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
[void][Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType = WindowsRuntime]
[void][Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await-WinRT($AsyncOp, [Type]$ResultType) {
    $m = $asTaskGeneric.MakeGenericMethod($ResultType)
    $t = $m.Invoke($null, @($AsyncOp))
    try {
        $t.Wait(-1) | Out-Null
    } catch {
        $ex = $_.Exception
        while ($ex.InnerException) { $ex = $ex.InnerException }
        throw ("WINRT_ERR: " + $ex.GetType().FullName + " :: " + $ex.Message)
    }
    return $t.Result
}

$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) {
    $lang = New-Object Windows.Globalization.Language('en-US')
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
}
if (-not $engine) {
    throw "No Windows OCR language pack available."
}

$results = @{}
$files = Get-ChildItem -Path $InputDir -Filter 'page_*.png' | Sort-Object Name
foreach ($f in $files) {
    $pageKey = [System.IO.Path]::GetFileNameWithoutExtension($f.Name).Replace('page_', '')
    $netStream = [System.IO.File]::OpenRead($f.FullName)
    $stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($netStream)
    try {
        $decoder = Await-WinRT ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Await-WinRT ($decoder.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8, [Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied)) ([Windows.Graphics.Imaging.SoftwareBitmap])
        try {
            $ocrResult = Await-WinRT ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
            $lines = @()
            foreach ($line in $ocrResult.Lines) {
                $lines += $line.Text
            }
            $results[$pageKey] = ($lines -join "`n")
        } finally {
            $bitmap.Dispose()
        }
    } finally {
        $stream.Dispose()
        $netStream.Dispose()
    }
}

$json = $results | ConvertTo-Json -Depth 4
[System.IO.File]::WriteAllText($OutputJson, $json, [System.Text.Encoding]::UTF8)
"""


def is_ocr_text_readable(texts: dict[int, str]) -> bool:
    """Reject gibberish OCR output from handwritten notes or blurry scans."""
    combined = " ".join(texts.values()).strip()
    if len(combined) < 40:
        return False
    tokens = re.findall(r"\S+", combined)
    if len(tokens) < 12:
        return False

    clean_alpha = sum(1 for t in tokens if re.match(r"^[A-Za-z][A-Za-z'\-.,:;!?()]*$", t))
    non_ascii = sum(1 for ch in combined if ord(ch) > 127)
    words_lower = [re.sub(r"[^a-z]", "", t.lower()) for t in tokens]
    common_hits = sum(1 for w in words_lower if w in _COMMON_WORDS)
    long_alpha = sum(1 for w in words_lower if len(w) >= 4)

    alpha_ratio = clean_alpha / max(len(tokens), 1)
    non_ascii_ratio = non_ascii / max(len(combined), 1)
    common_ratio = common_hits / max(len(tokens), 1)

    return alpha_ratio >= 0.72 and non_ascii_ratio <= 0.03 and common_ratio >= 0.06 and long_alpha >= 5


def _resolve_vision_provider(user_settings: Any = None) -> tuple[str, str, str]:
    if user_settings:
        prov = (user_settings.llm_provider or "local").lower()
        key = (user_settings.api_key or "").strip()
        model = (user_settings.model_name or "").strip()
        if prov == "gemini":
            eff = key or settings.GEMINI_API_KEY
            if eff:
                return ("gemini", eff, model or settings.GEMINI_MODEL)
        if prov == "openai":
            eff = key or settings.OPENAI_API_KEY
            if eff:
                return ("openai", eff, model or settings.OPENAI_MODEL)
    if settings.GEMINI_API_KEY:
        return ("gemini", settings.GEMINI_API_KEY, settings.GEMINI_MODEL)
    if settings.OPENAI_API_KEY:
        return ("openai", settings.OPENAI_API_KEY, settings.OPENAI_MODEL)
    return ("none", "", "")


def _vision_ocr_pages(
    file_path: Path,
    page_numbers: list[int],
    provider: str,
    api_key: str,
    model_name: str,
) -> dict[int, str]:
    """Transcribe scanned or handwritten pages accurately via multimodal Gemini or OpenAI Vision."""
    prompt = (
        "Transcribe ALL text on this study-notes page accurately (including headings, bullet points, "
        "tables, definitions, and handwritten notes). Preserve structure cleanly. Do NOT add commentary."
    )
    results: dict[int, str] = {}
    with pymupdf.open(str(file_path)) as doc:
        for pnum in page_numbers:
            if not (1 <= pnum <= len(doc)):
                continue
            pix = doc[pnum - 1].get_pixmap(dpi=150, colorspace=pymupdf.csRGB)
            png_bytes = pix.tobytes("png")
            if provider == "gemini":
                from google import genai
                from google.genai import types

                client = genai.Client(api_key=api_key)
                resp = client.models.generate_content(
                    model=model_name,
                    contents=[
                        types.Part.from_bytes(data=png_bytes, mime_type="image/png"),
                        prompt,
                    ],
                )
                txt = (resp.text or "").strip()
            else:
                from openai import OpenAI

                b64 = base64.b64encode(png_bytes).decode("ascii")
                client = OpenAI(api_key=api_key)
                resp = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/png;base64,{b64}"},
                                },
                            ],
                        }
                    ],
                    temperature=0.0,
                )
                txt = (resp.choices[0].message.content or "").strip()
            if txt:
                results[pnum] = txt
    return results


def _windows_ocr_pages(file_path: Path, page_numbers: list[int], dpi: int = 180) -> dict[int, str]:
    if os.name != "nt":
        return {}
    with tempfile.TemporaryDirectory(prefix="eduguide_ocr_") as tmp:
        tmp_dir = Path(tmp)
        script_path = tmp_dir / "run_ocr.ps1"
        out_json = tmp_dir / "ocr_out.json"
        script_path.write_text(_PS_OCR_SCRIPT, encoding="utf-8")

        with pymupdf.open(str(file_path)) as doc:
            for pnum in page_numbers:
                if 1 <= pnum <= len(doc):
                    pix = doc[pnum - 1].get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB)
                    if pix.width > 3600 or pix.height > 3600:
                        pix = doc[pnum - 1].get_pixmap(dpi=120, colorspace=pymupdf.csRGB)
                    pix.save(str(tmp_dir / f"page_{pnum:04d}.png"))

        proc = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(script_path),
                "-InputDir",
                str(tmp_dir),
                "-OutputJson",
                str(out_json),
            ],
            capture_output=True,
            text=True,
            timeout=180,
        )
        if proc.returncode != 0 or not out_json.exists():
            raise RuntimeError((proc.stderr or proc.stdout).strip()[:300])

        raw = out_json.read_text(encoding="utf-8-sig")
        data = json.loads(raw) if raw.strip() else {}
        return {
            int(k): v.strip()
            for k, v in data.items()
            if k.isdigit() and isinstance(v, str) and v.strip()
        }


def ocr_pdf_pages(
    file_path: Path,
    page_numbers: list[int],
    user_settings: Any = None,
    dpi: int = 180,
) -> dict[int, str]:
    """
    Transcribe scanned PDF pages. Uses Gemini/OpenAI Vision OCR if configured
    (handles both printed scans AND handwritten notes). Otherwise falls back to
    local native Windows OCR with a strict readability quality gate.
    """
    if pymupdf is None:
        raise ValueError("Scanned PDF OCR requires PyMuPDF, which is not available in this serverless environment.")
    if not page_numbers:
        return {}

    prov, api_key, model_name = _resolve_vision_provider(user_settings)
    if prov in ("gemini", "openai"):
        vision_res = _vision_ocr_pages(file_path, page_numbers, prov, api_key, model_name)
        if vision_res:
            return vision_res

    local_res = _windows_ocr_pages(file_path, page_numbers, dpi=dpi)
    if not is_ocr_text_readable(local_res):
        raise ValueError(
            "This PDF contains handwritten or low-contrast scanned pages that offline OCR "
            "cannot read reliably. Configure GEMINI_API_KEY or OPENAI_API_KEY in backend/.env "
            "to enable accurate Vision OCR for handwritten notes, or upload a typed PDF, DOCX, or PPTX."
        )
    return local_res

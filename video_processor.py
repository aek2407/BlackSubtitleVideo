"""
Prototype video processor.

Detects text boxes with Tesseract, keeps bright/near-white pixels inside those
boxes, draws them over pure black frames, then remuxes the original audio.

This is a practical prototype, not a perfect subtitle separator. OCR can miss
Arabic diacritics, ornate Quranic fonts, moving text, or low-contrast letters.
"""
import os
import shutil
import subprocess
import tempfile

import cv2
import numpy as np
import pytesseract
from pytesseract import Output


def _extract_text_pixels(frame, lang="ara+eng"):
    h, w = frame.shape[:2]
    result = np.zeros((h, w, 3), dtype=np.uint8)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    data = pytesseract.image_to_data(
        gray, lang=lang, config="--psm 11",
        output_type=Output.DICT
    )

    for i, raw in enumerate(data["text"]):
        text = (raw or "").strip()
        try:
            confidence = float(data["conf"][i])
        except (ValueError, TypeError):
            continue
        if not text or confidence < 25:
            continue

        x, y = int(data["left"][i]), int(data["top"][i])
        bw, bh = int(data["width"][i]), int(data["height"][i])
        if bw < 2 or bh < 2:
            continue

        pad_x = max(3, int(bw * 0.08))
        pad_y = max(3, int(bh * 0.18))
        x1, y1 = max(0, x-pad_x), max(0, y-pad_y)
        x2, y2 = min(w, x+bw+pad_x), min(h, y+bh+pad_y)

        roi = frame[y1:y2, x1:x2]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

        # Select light, low-saturation pixels likely to belong to white subtitles.
        # A small dilation helps retain thin Arabic strokes and diacritics.
        mask = ((hsv[:, :, 2] >= 165) & (hsv[:, :, 1] <= 115)).astype(np.uint8) * 255
        kernel = np.ones((2, 2), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.dilate(mask, np.ones((2, 2), np.uint8), iterations=1)

        region = result[y1:y2, x1:x2]
        region[mask > 0] = (255, 255, 255)

    return result


def process_video(input_path, output_path, progress_callback=None, status_callback=None):
    if not os.path.isfile(input_path):
        raise FileNotFoundError("ملف الفيديو غير موجود")

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(
            "FFmpeg غير موجود. يجب تضمين نسخة Android متوافقة منه في التطبيق."
        )

    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError("تعذر فتح الفيديو")

    fps = cap.get(cv2.CAP_PROP_FPS)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if fps <= 0 or width <= 0 or height <= 0:
        cap.release()
        raise RuntimeError("تعذر قراءة خصائص الفيديو")

    output_dir = os.path.dirname(output_path) or "."
    os.makedirs(output_dir, exist_ok=True)
    fd, silent_video = tempfile.mkstemp(suffix=".mp4", dir=output_dir)
    os.close(fd)

    writer = cv2.VideoWriter(
        silent_video, cv2.VideoWriter_fourcc(*"mp4v"),
        fps, (width, height)
    )
    if not writer.isOpened():
        cap.release()
        raise RuntimeError("تعذر إنشاء ملف الفيديو المؤقت")

    count = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            writer.write(_extract_text_pixels(frame))
            count += 1
            if progress_callback and total:
                progress_callback(int(count * 85 / total))
    finally:
        cap.release()
        writer.release()

    if status_callback:
        status_callback("جاري دمج الصوت الأصلي...")

    try:
        # Re-encode video to H.264; copy original audio stream without re-encoding.
        command = [
            ffmpeg, "-y", "-i", silent_video, "-i", input_path,
            "-map", "0:v:0", "-map", "1:a?",
            "-c:v", "libx264", "-preset", "ultrafast",
            "-pix_fmt", "yuv420p", "-c:a", "copy",
            "-shortest", "-movflags", "+faststart", output_path
        ]
        completed = subprocess.run(command, capture_output=True, text=True)
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr[-1200:])
    finally:
        if os.path.exists(silent_video):
            os.remove(silent_video)

    if progress_callback:
        progress_callback(100)
    return output_path

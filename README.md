# Black Subtitle Video — Android prototype

This repository contains an early Kivy prototype and a GitHub Actions workflow for attempting a cloud Android debug build.

## What the prototype attempts
- Choose a video from the device.
- Detect text with Tesseract (`ara+eng`).
- Keep likely light text pixels on black frames.
- Reuse the source audio stream through FFmpeg.

## Important: not a finished APK
The current Python code is not yet a production-ready Android app. `pytesseract` is only a Python wrapper: it does not bundle the Tesseract engine or Arabic/English trained-data files. FFmpeg is also not bundled. The current Buildozer configuration does not package either native dependency. In addition, Android media selection currently uses a desktop-style file chooser and needs proper Android Storage Access Framework/content-URI handling.

Therefore, a GitHub Actions build may stop during dependency compilation or may produce an APK that cannot process videos. A successful build job alone would not prove the video-processing feature works. Do not distribute this prototype as a finished app.

## Cloud build from a phone
1. Create/sign in to GitHub.
2. Create a new repository and upload the contents of this folder (including the hidden `.github` folder).
3. Open the repository's **Actions** tab and select **Android APK build**.
4. Choose **Run workflow**. The workflow also runs after a push to `main`.
5. If the job succeeds, open its run and download the artifact named `BlackSubtitleVideo-debug-apk`.

The workflow is a build pipeline scaffold only; it does not solve the missing Android-native OCR/FFmpeg dependencies.

## Desktop prototype requirements
- Python 3.10+
- FFmpeg on PATH
- Tesseract OCR with `ara` and `eng` language data
- Python packages listed in `requirements.txt`

Install with `pip install -r requirements.txt`, then run `python main.py`.

## Work still required before a reliable Android release
1. Bundle an Android-compatible Tesseract engine and `ara.traineddata`/`eng.traineddata`, or replace OCR with an Android-native OCR integration.
2. Bundle Android-compatible FFmpeg or use Android `MediaExtractor`/`MediaMuxer` for audio preservation.
3. Replace the desktop file chooser with Android's Storage Access Framework and handle content URIs.
4. Test on real Android devices and validate Arabic diacritics, moving text, and audio/video synchronization.

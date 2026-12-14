import os
import threading
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.properties import StringProperty, NumericProperty
from kivy.uix.screenmanager import ScreenManager, Screen
from plyer import filechooser

from video_processor import process_video


KV = r"""
ScreenManager:
    MainScreen:

<MainScreen>:
    name: "main"
    BoxLayout:
        orientation: "vertical"
        padding: "18dp"
        spacing: "12dp"
        canvas.before:
            Color:
                rgba: 0.025, 0.025, 0.03, 1
            Rectangle:
                pos: self.pos
                size: self.size

        Label:
            text: "BLACK SUBTITLE VIDEO"
            font_size: "22sp"
            bold: True
            color: 1, 1, 1, 1
            size_hint_y: None
            height: "54dp"

        Label:
            text: "تحويل الفيديو إلى خلفية سوداء مع إبقاء الكتابة والصوت"
            font_size: "15sp"
            color: .85, .85, .85, 1
            size_hint_y: None
            height: "58dp"
            halign: "center"
            text_size: self.width, None

        Button:
            text: "اختيار فيديو"
            size_hint_y: None
            height: "52dp"
            background_normal: ""
            background_color: .17, .17, .19, 1
            on_release: root.choose_video()

        Label:
            text: root.selected_name
            color: 1, 1, 1, 1
            size_hint_y: None
            height: "45dp"
            text_size: self.width, None
            halign: "center"

        Button:
            text: "بدء المعالجة"
            size_hint_y: None
            height: "52dp"
            background_normal: ""
            background_color: .12, .34, .62, 1
            disabled: root.busy
            on_release: root.start_processing()

        ProgressBar:
            max: 100
            value: root.progress
            size_hint_y: None
            height: "12dp"

        Label:
            text: root.status
            color: .55, .9, .65, 1
            font_size: "13sp"
            text_size: self.width, None
            halign: "center"

        Label:
            text: "تنبيه: قد تحتاج الكتابة القرآنية إلى مراجعة بسبب التشكيل والخطوط المزخرفة."
            color: .75, .7, .55, 1
            font_size: "12sp"
            text_size: self.width, None
            halign: "center"
"""


class MainScreen(Screen):
    selected_name = StringProperty("لم يتم اختيار فيديو")
    status = StringProperty("اختر ملف MP4 للبدء")
    progress = NumericProperty(0)
    busy = False
    input_path = None

    def choose_video(self):
        try:
            filechooser.open_file(
                filters=[("Video", "*.mp4", "*.mov", "*.mkv")],
                on_selection=self._on_selection
            )
        except Exception as exc:
            self.status = f"تعذر فتح الملفات: {exc}"

    def _on_selection(self, selection):
        if selection:
            self.input_path = selection[0]
            self.selected_name = Path(self.input_path).name
            self.status = "تم اختيار الفيديو"

    def start_processing(self):
        if not self.input_path:
            self.status = "يرجى اختيار فيديو أولاً"
            return
        self.busy = True
        self.progress = 0
        self.status = "جاري تحليل الإطارات واستخراج النص..."
        threading.Thread(target=self._worker, daemon=True).start()

    def _set_progress(self, value):
        Clock.schedule_once(lambda dt: setattr(self, "progress", value))

    def _set_status(self, message):
        def update(_dt):
            self.status = message
            if message.startswith("اكتملت"):
                self.busy = False
            elif message.startswith("تعذر") or message.startswith("حدث خطأ"):
                self.busy = False
        Clock.schedule_once(update)

    def _worker(self):
        try:
            output_dir = Path(App.get_running_app().user_data_dir) / "output"
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / "black_subtitles.mp4"
            process_video(
                self.input_path,
                str(output_path),
                progress_callback=self._set_progress,
                status_callback=self._set_status
            )
            self._set_status(f"اكتملت المعالجة. الملف محفوظ في: {output_path}")
        except Exception as exc:
            self._set_status(f"حدث خطأ: {exc}")


class BlackSubtitleVideoApp(App):
    def build(self):
        self.title = "Black Subtitle Video"
        return Builder.load_string(KV)


if __name__ == "__main__":
    BlackSubtitleVideoApp().run()

"""FiikHubDownloader para Android — APK nativo (Kivy + yt-dlp).

Sem FFmpeg no Android: o app baixa streams prontos do YouTube —
m4a/opus para áudio, MP4 único de até 720p para vídeo — sem
transcodificação. Para converter formatos é preciso o app de desktop.
"""

import os
import threading

import yt_dlp
from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

def default_out_dir():
    candidates = []
    env_dir = os.environ.get("FIIK_OUTPUT_DIR")
    if env_dir:
        candidates.append(env_dir)
    try:  # caminho dentro do Android (privado do app, sempre gravável)
        from android.storage import app_storage_path
        candidates.append(os.path.join(app_storage_path(), "Download"))
    except Exception as exc:
        print(f"[fiikhub] android.storage indisponível: {exc!r}")
    candidates.append(os.path.join(os.path.expanduser("~"), "Downloads"))
    for path in candidates:
        try:
            os.makedirs(path, exist_ok=True)
            return path
        except OSError as exc:
            print(f"[fiikhub] não foi possível usar {path}: {exc!r}")
    return candidates[-1]


try:  # só existe dentro do APK
    from android.toast import toast as android_toast

    def toast(msg):
        android_toast(msg)
except Exception:  # fora do Android (ex.: teste no desktop)
    def toast(msg):
        print("[toast]", msg)


AUDIO_FORMATS = {
    "M4A (áudio · 128k)": "bestaudio[ext=m4a]/bestaudio/best",
    "Opus (áudio · melhor qualidade)": "bestaudio[ext=webm]/bestaudio[ext=opus]/bestaudio/best",
}
VIDEO_FORMATS = {
    "MP4 (vídeo ≤ 720p)": "b[height<=720][ext=mp4]/b[height<=720]",
    "MP4 (vídeo ≤ 480p)": "b[height<=480][ext=mp4]/b[height<=480]",
}
FORMATS = {**AUDIO_FORMATS, **VIDEO_FORMATS}


class DownloadCancelled(Exception):
    pass


class QueueRow(BoxLayout):
    """Uma linha de item da fila: URL + botão de remover."""

    def __init__(self, item, on_remove, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None,
                         height=dp(44), spacing=dp(4), **kwargs)
        self.item = item
        self.label = Label(text=item["url"], shorten=True, halign="left", valign="middle")
        self.add_widget(self.label)
        self.remove_btn = Button(text="✕", size_hint_x=None, width=dp(44))
        self.remove_btn.bind(on_release=lambda *_: on_remove(item))
        self.add_widget(self.remove_btn)


class FiikHubApp(App):
    title = "FiikHubDownloader"

    def build(self):
        self.queue = []
        self._busy = False
        self._cancel = threading.Event()

        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))

        title_label = Label(text="FiikHubDownloader", font_size="22sp",
                            size_hint_y=None, height=dp(40), bold=True)
        root.add_widget(title_label)

        url_row = BoxLayout(orientation="horizontal", spacing=dp(4),
                            size_hint_y=None, height=dp(46))
        self.url_field = TextInput(hint_text="Cole a URL do YouTube",
                                   multiline=False, size_hint_x=1)
        url_row.add_widget(self.url_field)
        paste_btn = Button(text="Colar", size_hint_x=None, width=dp(70))
        paste_btn.bind(on_release=self.on_paste)
        url_row.add_widget(paste_btn)
        root.add_widget(url_row)

        options_row = BoxLayout(orientation="horizontal", size_hint_y=None,
                                height=dp(46), spacing=dp(8))
        self.playlist_check = CheckBox(size_hint=(None, 1), width=dp(44))
        self.playlist_check.active = False
        playlist_label = Label(text="Baixar playlist inteira",
                               halign="left", valign="middle")
        playlist_label.bind(size=playlist_label.setter("text_size"))
        options_row.add_widget(self.playlist_check)
        options_row.add_widget(playlist_label)
        root.add_widget(options_row)

        format_row = BoxLayout(orientation="horizontal", size_hint_y=None,
                               height=dp(46), spacing=dp(8))
        format_row.add_widget(Label(text="Formato:", size_hint_x=None,
                                    width=dp(80)))
        self.format_spinner = Spinner(text=list(FORMATS)[0],
                                      values=list(FORMATS),
                                      size_hint_x=1)
        format_row.add_widget(self.format_spinner)
        root.add_widget(format_row)

        self.status_label = Label(text=f"Pasta de destino: {default_out_dir()}",
                                  size_hint_y=None, height=dp(28), font_size="12sp",
                                  size_hint_x=1, shorten=True, shorten_from="left",
                                  halign="left", valign="middle")
        self.status_label.bind(size=self.status_label.setter("text_size"))
        root.add_widget(self.status_label)

        self.progress = ProgressBar(max=100, value=0, size_hint_y=None, height=dp(8))
        root.add_widget(self.progress)

        action_row = BoxLayout(orientation="horizontal", size_hint_y=None,
                               height=dp(48), spacing=dp(8))
        add_btn = Button(text="Adicionar à fila")
        add_btn.bind(on_release=self.on_add)
        cancel_btn = Button(text="Cancelar")
        cancel_btn.bind(on_release=self.on_cancel)
        action_row.add_widget(add_btn)
        action_row.add_widget(cancel_btn)
        root.add_widget(action_row)

        self.queue_box = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
        self.queue_box.bind(minimum_height=self.queue_box.setter("height"))
        scroll = ScrollView()
        scroll.add_widget(self.queue_box)
        root.add_widget(scroll)

        return root

    def _set_status(self, text):
        self.status_label.text = text

    def set_status(self, text):
        Clock.schedule_once(lambda *_: self._set_status(text))

    def set_progress(self, fraction):
        def _apply(*_):
            self.progress.value = 100 * fraction
        Clock.schedule_once(_apply)

    def on_paste(self, *_args):
        self.url_field.text = (Clipboard.paste() or "").strip()

    def on_add(self, *_args):
        url = self.url_field.text.strip()
        if not url:
            self.set_status("Cole uma URL do YouTube primeiro.")
            return
        if "youtube.com" not in url and "youtu.be" not in url:
            self.set_status("Essa URL não parece ser do YouTube.")
            return
        item = {
            "url": url,
            "format": self.format_spinner.text,
            "playlist": self.playlist_check.active,
        }
        self.queue.append(item)
        self.queue_box.add_widget(QueueRow(item, self.remove_item))
        self.url_field.text = ""
        self.maybe_start_next()

    def remove_item(self, item):
        if item in self.queue:
            self.queue.remove(item)
        for child in list(self.queue_box.children):
            if getattr(child, "item", None) is item:
                self.queue_box.remove_widget(child)
                break

    def maybe_start_next(self):
        if self._busy or not self.queue:
            return
        self._busy = True
        self._cancel.clear()
        item = self.queue[0]
        threading.Thread(target=self.work, args=(item,), daemon=True).start()

    def on_cancel(self, *_args):
        self._cancel.set()
        self.set_status("Cancelando…")

    def work(self, item):
        try:
            self.download(item)
            self.set_status("Download concluído.")
            toast("Download concluído")
        except DownloadCancelled:
            self.set_status("Download cancelado.")
        except Exception as exc:
            self.set_status(f"Erro: {exc}")
            toast("Falha no download")
        finally:
            def _cleanup(*_):
                if item in self.queue:
                    self.queue.remove(item)
                for row in list(self.queue_box.children):
                    if getattr(row, "item", None) is item:
                        self.queue_box.remove_widget(row)
                self._busy = False
                self.maybe_start_next()
            Clock.schedule_once(_cleanup)

    def download(self, item):
        out_dir = default_out_dir()
        fmt_string = FORMATS[item["format"]]
        total_items = {"count": 1}

        def progress_hook(data):
            if self._cancel.is_set():
                raise DownloadCancelled()
            status = data.get("status")
            info = data.get("info_dict") or {}
            if status == "downloading":
                total = (data.get("total_bytes")
                         or data.get("total_bytes_estimate") or 0)
                got = data.get("downloaded_bytes") or 0
                if total:
                    index = (info.get("playlist_index") or 1) - 1
                    total_items["count"] = info.get("n_entries") or total_items["count"]
                    frac = (index + got / total) / total_items["count"]
                    self.set_progress(frac)

        opts = {
            "quiet": True,
            "no_warnings": True,
            "format": fmt_string,
            "outtmpl": os.path.join(out_dir, "%(title)s.%(ext)s"),
            "restrictfilenames": True,
            "noplaylist": not item["playlist"],
            "ignoreerrors": True,
            "extractor_args": {
                "youtube": {
                    "player_client": ["web_embedded", "tv", "android", "web"],
                },
            },
            "progress_hooks": [progress_hook],
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            retcode = ydl.download([item["url"]])
        if retcode:
            raise RuntimeError("vídeo indisponível ou formato indisponível")
        self.set_progress(1.0)


if __name__ == "__main__":
    FiikHubApp().run()

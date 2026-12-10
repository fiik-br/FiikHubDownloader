"""FiikHubDownloader para Android — APK nativo (KivyMD + yt-dlp).

Sem FFmpeg no Android: o app baixa streams prontos do YouTube —
m4a/opus para áudio, MP4 único de até 720p para vídeo — sem
transcodificação. Para converter formatos é preciso o app de desktop.
"""

import os
import threading

import yt_dlp
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.scrollview import ScrollView

from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton, MDRaisedButton, MDFlatButton
from kivymd.uix.dropdownitem import MDDropDownItem
from kivymd.uix.label import MDLabel
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.progressbar import MDProgressBar
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.textfield import MDTextField
from kivymd.uix.toolbar import MDTopAppBar

try:  # só existe dentro do APK
    from android import storage

    def default_out_dir():
        path = os.path.join(storage.app_storage_path(), "Download")
        os.makedirs(path, exist_ok=True)
        return path

    from android.toast import toast as android_toast

    def toast(msg):
        android_toast(msg)
except Exception:  # fora do Android (ex.: teste no desktop)
    def default_out_dir():
        path = os.environ.get("FIIK_OUTPUT_DIR") or os.path.expanduser("~/Downloads")
        os.makedirs(path, exist_ok=True)
        return path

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


class QueueRow(MDBoxLayout):
    """Uma linha de item da fila: URL + botão de remover."""

    def __init__(self, item, on_remove, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None,
                         height=dp(48), spacing=dp(4), **kwargs)
        self.item = item
        self.label = MDLabel(text=item["url"], shorten=True, shorten_from="right")
        self.add_widget(self.label)
        self.remove_btn = MDIconButton(icon="close-circle-outline",
                                       on_release=lambda *_: on_remove(item))
        self.add_widget(self.remove_btn)


class FiikHubApp(MDApp):
    def build(self):
        self.title = "FiikHubDownloader"
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "DeepOrange"

        self.queue = []
        self._busy = False
        self._cancel = threading.Event()

        root = MDBoxLayout(orientation="vertical")
        root.add_widget(MDTopAppBar(title="FiikHubDownloader", elevation=4))

        content = MDBoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
        root.add_widget(content)

        url_row = MDBoxLayout(orientation="horizontal", spacing=dp(4),
                              size_hint_y=None, height=dp(56))
        self.url_field = MDTextField(hint_text="Cole a URL do YouTube",
                                     size_hint_x=1)
        url_row.add_widget(self.url_field)
        url_row.add_widget(MDIconButton(icon="clipboard-text-outline",
                                        on_release=self.on_paste))
        content.add_widget(url_row)

        options_row = MDBoxLayout(orientation="horizontal", size_hint_y=None,
                                  height=dp(48), spacing=dp(8))
        self.playlist_check = MDCheckbox(size_hint=(None, 1), width=dp(40))
        self.playlist_label = MDLabel(text="Baixar playlist inteira")
        options_row.add_widget(self.playlist_check)
        options_row.add_widget(self.playlist_label)
        content.add_widget(options_row)

        self.format_button = MDDropDownItem(text=list(FORMATS)[0],
                                            pos_hint={"center_x": 0.5})
        self.menu = MDDropdownMenu(
            caller=self.format_button,
            items=[{"text": name,
                    "viewclass": "OneLineListItem",
                    "on_release": lambda x=name: self.set_format(x)}
                   for name in FORMATS],
            width_mult=4,
        )
        format_row = MDBoxLayout(orientation="horizontal", size_hint_y=None,
                                 height=dp(48), spacing=dp(8))
        self.format_button.bind(on_release=self.menu.open)
        format_row.add_widget(self.format_button)
        content.add_widget(format_row)
        self._format_name = list(FORMATS)[0]

        self.status_label = MDLabel(text=f"Pasta de destino: {default_out_dir()}",
                                    font_style="Caption",
                                    size_hint_y=None, height=dp(24))
        content.add_widget(self.status_label)

        self.progress = MDProgressBar(value=0, max=100, size_hint_y=None, height=dp(6))
        content.add_widget(self.progress)

        action_row = MDBoxLayout(orientation="horizontal", size_hint_y=None,
                                 height=dp(48), spacing=dp(8))
        self.add_button = MDRaisedButton(text="Adicionar à fila",
                                         on_release=self.on_add)
        self.cancel_button = MDFlatButton(text="Cancelar",
                                          on_release=self.on_cancel)
        action_row.add_widget(self.add_button)
        action_row.add_widget(self.cancel_button)
        content.add_widget(action_row)

        self.queue_box = MDBoxLayout(orientation="vertical",
                                     adaptive_height=True,
                                     spacing=dp(4))
        scroll = ScrollView()
        scroll.add_widget(self.queue_box)
        content.add_widget(scroll)

        return root

    def set_format(self, name):
        self._format_name = name
        self.format_button.text = name
        self.menu.dismiss()

    def on_paste(self, *_args):
        from kivy.core.clipboard import Clipboard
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
            "format": self._format_name,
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

    def _set_status(self, text):
        self.status_label.text = text

    def set_status(self, text):
        Clock.schedule_once(lambda *_: self._set_status(text))

    def set_progress(self, fraction):
        def _apply(*_):
            self.progress.value = 100 * fraction
        Clock.schedule_once(_apply)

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
            leftover = [i for i in self.queue_box.children if getattr(i, "item", None) is item]
            def _cleanup(*_):
                if item in self.queue:
                    self.queue.remove(item)
                for row in leftover:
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

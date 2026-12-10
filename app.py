#!/usr/bin/env python3
"""FiikHubDownloader — interface GTK4/libadwaita."""

import os
import shutil
import subprocess
import sys
import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gio, Gtk

from downloader import (
    AUDIO_QUALITY,
    VIDEO_QUALITY,
    VIDEO_QUALITIES,
    AudioDownloader,
    is_valid_youtube_url,
)
from i18n import LANGUAGES, get_language, set_language, t

APP_ID = "com.github.fiikbr.FiikHubDownloader"
APP_TITLE = "FiikHubDownloader"

QUALITY_LABELS = ("128 kbps", "192 kbps", "256 kbps", "320 kbps")
VIDEO_QUALITY_LABELS = tuple(f"{h}p" for h in VIDEO_QUALITIES)
FORMAT_LABELS = ("MP3", "M4A", "FLAC", "OGG", "WAV", "MP4")
BROWSER_IDS = (None, "firefox", "chrome", "chromium", "brave",
                "edge", "opera", "vivaldi")
BROWSER_NAMES = ("Firefox", "Chrome", "Chromium", "Brave",
                 "Edge", "Opera", "Vivaldi")


def browser_labels():
    return (t("browser_none"),) + BROWSER_NAMES


class QueueItem:
    """Um download aguardando (ou em andamento) na fila."""

    def __init__(self, url, playlist, quality, fmt, browser, cookiefile):
        self.url = url
        self.playlist = playlist
        self.quality = quality
        self.fmt = fmt
        self.browser = browser
        self.cookiefile = cookiefile
        self.selected = None
        self.row = None


class Window(Adw.ApplicationWindow):
    def __init__(self, app, downloader):
        super().__init__(application=app, title=APP_TITLE)
        self.set_default_size(560, 540)
        self.set_resizable(True)

        self._downloader = downloader
        self._alive = True
        self._downloading = False
        # FIIK_OUTPUT_DIR permite definir a pasta inicial (útil no Android/Termux,
        # onde o seletor de pastas GTK não funciona e ~/Downloads nem sempre existe)
        default_dir = (os.environ.get("FIIK_OUTPUT_DIR")
                       or os.path.expanduser("~/Downloads"))
        if not os.path.isdir(default_dir):
            default_dir = os.path.expanduser("~")
        self._output_dir = default_dir
        self._cookiefile = None
        self._cookie_mode = "auto"  # "auto" (navegador) ou "file" (.txt)
        self._queue = []
        self._fetching_playlist = False
        self._playlist_dialog = None
        self._status_key = "waiting"
        self._status_message = None

        self._build_ui()
        self.connect("close-request", self._on_close_request)

    def _build_ui(self):
        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(self._build_header())

        clamp = Adw.Clamp(maximum_size=640)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_margin_top(28)
        box.set_margin_bottom(28)
        box.set_margin_start(24)
        box.set_margin_end(24)

        title = Gtk.Label(label=APP_TITLE, css_classes=["title-1"], xalign=0)
        box.append(title)

        self._subtitle_label = Gtk.Label(
            label=t("subtitle"),
            css_classes=["dim-label"],
            wrap=True,
            xalign=0,
        )
        box.append(self._subtitle_label)

        self._url_label = Gtk.Label(label=t("url_label"), css_classes=["heading"], xalign=0)
        box.append(self._url_label)

        self._url_entry = Gtk.Entry(placeholder_text="https://www.youtube.com/watch?v=…")
        self._url_entry.connect("activate", self._on_download)
        box.append(self._url_entry)

        playlist_list = Gtk.ListBox()
        playlist_list.add_css_class("boxed-list")
        playlist_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self._playlist_switch = Adw.SwitchRow(
            title=t("playlist_toggle_title"),
            subtitle=t("playlist_toggle_subtitle"),
        )
        playlist_list.append(self._playlist_switch)
        box.append(playlist_list)

        self._audio_quality_model = Gtk.StringList.new(list(QUALITY_LABELS))
        self._video_quality_model = Gtk.StringList.new(list(VIDEO_QUALITY_LABELS))
        self._audio_quality_index = list(QUALITY_LABELS).index(f"{AUDIO_QUALITY} kbps")
        self._video_quality_index = list(VIDEO_QUALITY_LABELS).index(f"{VIDEO_QUALITY}p")
        self._quality_is_video = False
        audio_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._quality_label = Gtk.Label(label=t("quality_label"), xalign=0)
        audio_row.append(self._quality_label)
        self._quality_dd = Gtk.DropDown.new_from_strings(QUALITY_LABELS)
        self._quality_dd.set_model(self._audio_quality_model)
        self._quality_dd.set_selected(self._audio_quality_index)
        audio_row.append(self._quality_dd)
        self._format_label = Gtk.Label(label=t("format_label"), xalign=0)
        audio_row.append(self._format_label)
        self._format_dd = Gtk.DropDown.new_from_strings(FORMAT_LABELS)
        self._format_dd.connect("notify::selected", self._on_format_changed)
        audio_row.append(self._format_dd)
        box.append(audio_row)

        self._save_label = Gtk.Label(label=t("save_label"), css_classes=["heading"], xalign=0)
        box.append(self._save_label)

        folder_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._folder_label = Gtk.Label(
            label=t("folder_selected").format(path=self._output_dir),
            wrap=True,
            xalign=0,
            hexpand=True,
        )
        self._folder_button = Gtk.Button(label=t("folder_button"))
        self._folder_button.connect("clicked", self._on_choose_folder)
        folder_row.append(self._folder_label)
        folder_row.append(self._folder_button)
        box.append(folder_row)

        action_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._download_btn = Gtk.Button(label=t("add_to_queue"))
        self._download_btn.add_css_class("suggested-action")
        self._download_btn.connect("clicked", self._on_download)
        self._cancel_btn = Gtk.Button(label=t("cancel"))
        self._cancel_btn.add_css_class("destructive-action")
        self._cancel_btn.connect("clicked", self._on_cancel)
        self._cancel_btn.set_visible(False)
        action_row.append(self._download_btn)
        action_row.append(self._cancel_btn)
        box.append(action_row)

        self._queue_list = Gtk.ListBox()
        self._queue_list.add_css_class("boxed-list")
        self._queue_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self._queue_scroll = Gtk.ScrolledWindow()
        self._queue_scroll.set_child(self._queue_list)
        self._queue_scroll.set_min_content_height(110)
        self._queue_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._queue_scroll.set_visible(False)
        box.append(self._queue_scroll)

        self._title_label = Gtk.Label(label="", wrap=True, xalign=0, ellipsize=False)
        box.append(self._title_label)

        self._progress = Gtk.ProgressBar()
        self._progress.set_show_text(True)
        self._progress.set_fraction(0.0)
        box.append(self._progress)

        self._status_label = Gtk.Label(
            label=t("status_waiting"), xalign=0, wrap=True
        )
        box.append(self._status_label)

        self._path_label = Gtk.Label(label="", xalign=0, wrap=True, selectable=True)
        box.append(self._path_label)

        clamp.set_child(box)
        toolbar.set_content(clamp)
        self.set_content(toolbar)

    def _build_header(self):
        """Header bar com o botão de configurações no popover."""
        header = Adw.HeaderBar()

        pop_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            margin_top=14, margin_bottom=14,
            margin_start=14, margin_end=14,
        )

        cookie_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self._cookie_auto_title = Gtk.Label(label=t("cookie_auto_title"), xalign=0)
        self._cookie_auto_hint = Gtk.Label(
            label=t("cookie_auto_subtitle"),
            css_classes=["dim-label", "caption"],
            xalign=0,
        )
        cookie_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        cookie_text.append(self._cookie_auto_title)
        cookie_text.append(self._cookie_auto_hint)
        self._cookie_auto_switch = Gtk.Switch(
            active=True, valign=Gtk.Align.CENTER, halign=Gtk.Align.END, hexpand=False
        )
        cookie_text.set_hexpand(True)
        cookie_row.append(cookie_text)
        cookie_row.append(self._cookie_auto_switch)
        pop_box.append(cookie_row)

        browser_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._browser_label = Gtk.Label(label=t("browser_label"), xalign=0)
        browser_row.append(self._browser_label)
        self._browser_dd = Gtk.DropDown.new_from_strings(browser_labels())
        browser_row.append(self._browser_dd)
        pop_box.append(browser_row)

        file_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._cookiefile_btn = Gtk.Button(label=t("cookies_file_button"))
        self._cookiefile_btn.connect("clicked", self._on_choose_cookiefile)
        self._cookiefile_label = Gtk.Label(label=t("cookies_none"), xalign=0, hexpand=True)
        self._cookie_clear_btn = Gtk.Button(label=t("cookie_clear"))
        self._cookie_clear_btn.connect("clicked", self._on_clear_cookiefile)
        self._cookie_clear_btn.set_sensitive(False)
        file_row.append(self._cookiefile_btn)
        file_row.append(self._cookiefile_label)
        file_row.append(self._cookie_clear_btn)
        pop_box.append(file_row)

        separator = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        pop_box.append(separator)

        language_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._language_label = Gtk.Label(label=t("language_label"), xalign=0, hexpand=True)
        self._language_dd = Gtk.DropDown.new_from_strings(list(LANGUAGES.values()))
        self._language_dd.set_selected(list(LANGUAGES).index(get_language()))
        self._language_dd.connect("notify::selected", self._on_language_changed)
        language_row.append(self._language_label)
        language_row.append(self._language_dd)
        pop_box.append(language_row)

        self._popover = Gtk.Popover()
        self._popover.set_child(pop_box)

        self._settings_btn = Gtk.MenuButton()
        self._settings_btn.set_icon_name("applications-system-symbolic")
        self._settings_btn.set_tooltip_text(t("settings_tooltip"))
        self._settings_btn.set_popover(self._popover)
        header.pack_end(self._settings_btn)

        self._cookie_auto_switch.connect(
            "notify::active", self._on_cookie_mode_changed
        )
        self._apply_cookie_mode()
        return header

    def _on_language_changed(self, *_args):
        lang = list(LANGUAGES)[self._language_dd.get_selected()]
        if set_language(lang):
            self._apply_language()

    def _apply_language(self):
        self._subtitle_label.set_text(t("subtitle"))
        self._url_label.set_text(t("url_label"))
        self._playlist_switch.set_title(t("playlist_toggle_title"))
        self._playlist_switch.set_subtitle(t("playlist_toggle_subtitle"))
        self._quality_label.set_text(
            t("resolution_label") if self._quality_is_video else t("quality_label")
        )
        self._format_label.set_text(t("format_label"))
        self._save_label.set_text(t("save_label"))
        self._folder_label.set_text(t("folder_selected").format(path=self._output_dir))
        self._folder_button.set_label(t("folder_button"))
        self._download_btn.set_label(t("add_to_queue"))
        self._cancel_btn.set_label(t("cancel"))
        self._settings_btn.set_tooltip_text(t("settings_tooltip"))
        self._cookie_auto_title.set_text(t("cookie_auto_title"))
        self._cookie_auto_hint.set_text(t("cookie_auto_subtitle"))
        self._browser_label.set_text(t("browser_label"))
        self._language_label.set_text(t("language_label"))
        self._cookiefile_btn.set_label(t("cookies_file_button"))
        self._cookie_clear_btn.set_label(t("cookie_clear"))
        if not self._cookiefile:
            self._cookiefile_label.set_text(t("cookies_none"))

        # mantém a seleção do navegador ao reconstruir o dropdown
        selected = self._browser_dd.get_selected()
        self._browser_dd.set_model(
            Gtk.StringList.new(browser_labels())
        )
        self._browser_dd.set_selected(selected)

        if self._status_message:
            self._status_label.set_text(self._status_message)
        elif self._status_key:
            self._status_label.set_text(t(f"status_{self._status_key}"))
        else:
            self._status_label.set_text(t("status_downloading"))

    def _apply_cookie_mode(self):
        """Mostra/esconde as opções conforme o modo de cookies escolhido."""
        auto = self._cookie_auto_switch.get_active()
        self._cookie_mode = "auto" if auto else "file"
        self._browser_dd.set_sensitive(auto)
        self._cookiefile_btn.set_visible(not auto)
        self._cookiefile_label.set_visible(not auto)
        self._cookie_clear_btn.set_visible(not auto)

    def _on_close_request(self, *_args):
        self._alive = False
        self._downloader.cancel()
        return False

    def _on_choose_folder(self, *_args):
        dialog = Gtk.FileDialog.new()
        if os.path.isdir(self._output_dir):
            dialog.set_initial_folder(Gio.File.new_for_path(self._output_dir))
        dialog.select_folder(self, None, self._on_folder_selected, None)

    def _on_folder_selected(self, dialog, result, _user_data):
        try:
            folder = dialog.select_folder_finish(result)
        except GLib.Error:
            return
        self._output_dir = folder.get_path()
        self._folder_label.set_text(t("folder_selected").format(path=self._output_dir))

    def _on_cookie_mode_changed(self, *_args):
        self._apply_cookie_mode()

    def _on_format_changed(self, *_args):
        fmt = FORMAT_LABELS[self._format_dd.get_selected()].lower()
        now_video = fmt == "mp4"
        if now_video != self._quality_is_video:
            if now_video:
                self._audio_quality_index = self._quality_dd.get_selected()
                self._quality_dd.set_model(self._video_quality_model)
                self._quality_dd.set_selected(self._video_quality_index)
            else:
                self._video_quality_index = self._quality_dd.get_selected()
                self._quality_dd.set_model(self._audio_quality_model)
                self._quality_dd.set_selected(self._audio_quality_index)
            self._quality_is_video = now_video
        if now_video:
            self._quality_label.set_text(t("resolution_label"))
            self._quality_dd.set_sensitive(True)
        else:
            self._quality_label.set_text(t("quality_label"))
            self._quality_dd.set_sensitive(fmt != "wav")

    def _on_choose_cookiefile(self, *_args):
        dialog = Gtk.FileDialog.new()
        dialog.set_title(t("cookies_dialog_title"))
        cookie_filter = Gtk.FileFilter()
        cookie_filter.set_name("cookies.txt")
        cookie_filter.add_pattern("*.txt")
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(cookie_filter)
        dialog.set_filters(filters)
        dialog.open(self, None, self._on_cookiefile_selected, None)

    def _on_cookiefile_selected(self, dialog, result, _user_data):
        try:
            file = dialog.open_finish(result)
        except GLib.Error:
            return
        path = file.get_path()
        if not path:
            return
        self._cookiefile = path
        self._cookiefile_label.set_text(os.path.basename(path))
        self._cookie_clear_btn.set_sensitive(True)

    def _on_clear_cookiefile(self, *_args):
        self._cookiefile = None
        self._cookiefile_label.set_text(t("cookies_none"))
        self._cookie_clear_btn.set_sensitive(False)

    def _on_download(self, *_args):
        url = self._url_entry.get_text().strip()
        if not url:
            self._set_status("error", t("error_need_url"))
            return
        if not is_valid_youtube_url(url):
            self._set_status("error", t("error_invalid_url"))
            return
        if not os.path.isdir(self._output_dir):
            self._set_status("error", t("error_invalid_folder"))
            return

        item = self._make_item(url)
        if item.playlist:
            self._fetch_playlist_and_show_dialog(item)
            return
        self._enqueue(item)

    def _make_item(self, url):
        if self._cookie_mode == "auto":
            browser = BROWSER_IDS[self._browser_dd.get_selected()]
            cookiefile = None
        else:
            browser = None
            cookiefile = self._cookiefile
        fmt = FORMAT_LABELS[self._format_dd.get_selected()].lower()
        if fmt == "mp4":
            quality = VIDEO_QUALITY_LABELS[self._quality_dd.get_selected()].removesuffix("p")
        else:
            quality = QUALITY_LABELS[self._quality_dd.get_selected()].split()[0]
        return QueueItem(
            url=url,
            playlist=self._playlist_switch.get_active(),
            quality=quality,
            fmt=fmt,
            browser=browser,
            cookiefile=cookiefile,
        )

    def _enqueue(self, item):
        self._queue.append(item)
        self._append_queue_row(item)
        self._url_entry.set_text("")
        self._set_status("waiting")
        if not self._downloading:
            self._start_next()

    def _fetch_playlist_and_show_dialog(self, item):
        if self._fetching_playlist:
            return
        self._fetching_playlist = True
        self._set_status("info", t("playlist_fetching"))

        def worker():
            try:
                entries = self._downloader.list_playlist(
                    item.url,
                    cookies_from_browser=item.browser,
                    cookiefile=item.cookiefile,
                )
                error = None
            except Exception as exc:  # erros do yt-dlp variam demais
                entries, error = None, str(exc)
            self._post(self._apply_playlist_list, item, entries, error)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_playlist_list(self, item, entries, error):
        self._fetching_playlist = False
        if not self._alive:
            return
        if error:
            self._set_status("error", self._downloader._friendly_error(
                Exception(error)))
            return
        if not entries:
            self._set_status("error", t("error_playlist_empty"))
            return
        self._show_playlist_dialog(item, entries)

    def _show_playlist_dialog(self, item, entries):
        dialog = Adw.Dialog()
        dialog.set_title(t("dialog_select_title"))
        dialog.set_content_width(440)
        dialog.set_content_height(500)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(Adw.HeaderBar())

        listbox = Gtk.ListBox()
        listbox.add_css_class("boxed-list")
        listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        checks = []
        for entry in entries:
            row = Gtk.ListBoxRow()
            hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,
                           margin_top=4, margin_bottom=4,
                           margin_start=10, margin_end=10)
            check = Gtk.CheckButton(active=True)
            label = Gtk.Label(label=entry["title"], xalign=0, hexpand=True,
                              wrap=True)
            hbox.append(check)
            hbox.append(label)
            row.set_child(hbox)
            listbox.append(row)
            checks.append((check, entry))
            check.connect("toggled", lambda *a: update_count())

        scroll = Gtk.ScrolledWindow()
        scroll.set_child(listbox)
        scroll.set_vexpand(True)
        box.append(scroll)

        bottom = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8,
                         margin_top=10, margin_bottom=10,
                         margin_start=12, margin_end=12)
        count_label = Gtk.Label(xalign=0, hexpand=True)
        cancel_btn = Gtk.Button(label=t("cancel"))
        ok_btn = Gtk.Button(label=t("dialog_download_selected"))
        ok_btn.add_css_class("suggested-action")
        bottom.append(count_label)
        bottom.append(cancel_btn)
        bottom.append(ok_btn)
        box.append(bottom)

        def update_count(*_args):
            n = sum(1 for check, _e in checks if check.get_active())
            count_label.set_text(t("dialog_selected_count").format(
                n=n, total=len(checks)))
            ok_btn.set_sensitive(n > 0)

        update_count()

        def on_cancel(_btn):
            dialog.close()

        def on_confirm(_btn):
            item.selected = [
                i for i, (check, _e) in enumerate(checks, 1)
                if check.get_active()
            ]
            dialog.close()
            self._enqueue(item)

        cancel_btn.connect("clicked", on_cancel)
        ok_btn.connect("clicked", on_confirm)

        dialog.set_child(box)
        self._playlist_dialog = dialog
        dialog.present(self)

    def _append_queue_row(self, item):
        row = Gtk.ListBoxRow()
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8,
                      margin_top=6, margin_bottom=6,
                      margin_start=10, margin_end=10)
        label = Gtk.Label(label=item.url, xalign=0, hexpand=True,
                          ellipsize=2, single_line_mode=True)
        remove_btn = Gtk.Button(label="✗")
        remove_btn.add_css_class("flat")
        remove_btn.connect("clicked", self._on_remove_queue_item, item)
        box.append(label)
        box.append(remove_btn)
        row.set_child(box)
        item.row = row
        self._queue_list.append(row)
        self._queue_scroll.set_visible(True)

    def _on_remove_queue_item(self, _btn, item):
        if item in self._queue:
            self._queue.remove(item)
            self._queue_list.remove(item.row)
            self._queue_scroll.set_visible(bool(self._queue))

    def _start_next(self):
        """Inicia o próximo download da fila, se houver."""
        if not self._queue or self._downloading:
            return
        item = self._queue.pop(0)
        self._queue_list.remove(item.row)
        self._queue_scroll.set_visible(bool(self._queue))

        self._downloading = True
        self._cancel_btn.set_visible(True)
        self._title_label.set_text("")
        self._path_label.set_text("")
        self._progress.set_fraction(0.0)
        self._set_status("waiting")

        worker = threading.Thread(
            target=self._run_download, args=(item,), daemon=True
        )
        worker.start()

    def _on_cancel(self, *_args):
        self._downloader.cancel()
        for item in list(self._queue):
            self._queue.remove(item)
            self._queue_list.remove(item.row)
        self._queue_scroll.set_visible(False)
        self._set_status("cancelling")

    def _run_download(self, item):
        self._downloader.download(
            item.url,
            self._output_dir,
            on_status=lambda s: self._post(self._apply_status, s),
            on_progress=lambda p, t, sp, i, n: self._post(
                self._apply_progress, p, t, sp, i, n
            ),
            on_finished=lambda r: self._post(self._apply_finished, r),
            playlist=item.playlist,
            quality=item.quality,
            audio_format=item.fmt,
            cookies_from_browser=item.browser,
            cookiefile=item.cookiefile,
            selected=item.selected,
        )

    def _post(self, func, *args):
        """Agenda uma atualização de UI na thread principal do GTK."""
        if not self._alive:
            return
        GLib.idle_add(func, *args)

    def _apply_status(self, status):
        if not self._alive:
            return
        self._set_status(status)

    def _apply_progress(self, percent, title, speed, item, total_items):
        if not self._alive:
            return
        if title:
            if total_items > 1:
                self._title_label.set_text(
                    t("downloading_item").format(n=item, total=total_items, title=title)
                )
            else:
                self._title_label.set_text(t("downloading_title").format(title=title))
        self._progress.set_fraction(max(0.0, min(1.0, percent / 100.0)))
        text = t("progress_downloading").format(percent=f"{percent:.0f}")
        if speed:
            text += f" ({speed})"
        self._status_key = None
        self._status_message = None
        self._status_label.set_text(text)

    def _apply_finished(self, result):
        if not self._alive:
            return
        self._downloading = False
        self._cancel_btn.set_visible(False)
        if result.get("cancelled"):
            self._progress.set_fraction(0.0)
            self._set_status("cancelled")
        elif result.get("error"):
            self._set_status("error", result["error"])
        else:
            path = result.get("path")
            self._progress.set_fraction(1.0)
            if path:
                if result.get("playlist"):
                    text = t("saved_folder").format(path=path)
                    summary = t("notification_playlist_title")
                    body = os.path.basename(path.rstrip("/"))
                else:
                    text = t("saved_file").format(path=path)
                    summary = t("notification_music_title")
                    body = os.path.basename(path)
                note = result.get("note")
                if note:
                    text += f"\n{note}"
                self._path_label.set_text(text)
                self._notify(summary, body)
            self._set_status("done")
        self._start_next()

    @staticmethod
    def _notify(summary, body):
        """Envia uma notificação desktop, se a plataforma suportar."""
        if shutil.which("notify-send"):
            cmd = ["notify-send", "-a", APP_TITLE, summary, body]
        elif sys.platform == "win32":
            esc = lambda s: str(s).replace("'", "''")
            script = (
                "[Windows.UI.Notifications.ToastNotificationManager, "
                "Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null;"
                "$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(1);"
                "$t.GetElementsByTagName('text').Item(0).AppendChild("
                f"$t.CreateTextNode('{esc(summary)}')) | Out-Null;"
                "$t.GetElementsByTagName('text').Item(1).AppendChild("
                f"$t.CreateTextNode('{esc(body)}')) | Out-Null;"
                "$toast = [Windows.UI.Notifications.ToastNotification]::new($t);"
                "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('FiikHubDownloader').Show($toast)"
            )
            cmd = ["powershell", "-NoProfile", "-Command", script]
        else:
            return
        try:
            subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            pass

    def _set_status(self, status, message=None):
        self._status_key = status
        self._status_message = message
        self._status_label.set_text(message or t(f"status_{status}"))
        if status == "error":
            self._status_label.add_css_class("error")
        else:
            self._status_label.remove_css_class("error")


class App(Adw.Application):
    def __init__(self):
        # NON_UNIQUE permite rodar várias instâncias do aplicativo ao mesmo tempo
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.NON_UNIQUE,
        )
        self._downloader = AudioDownloader()
        self._window = None

    def do_activate(self):
        if self._window is None:
            self._window = Window(self, self._downloader)
        self._window.present()


def main():
    app = App()
    return app.run(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
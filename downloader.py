"""Lógica de download do YouTube usando yt-dlp (áudio e vídeo).

Esta camada é independente da interface gráfica. Ela é chamada a partir
de uma thread e reporta o progresso via callbacks.
"""

import os
import threading
import urllib.parse
from importlib.util import find_spec

import yt_dlp
from yt_dlp.utils import DownloadError, sanitize_filename

YT_DOMAINS = (
    "youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "youtube-nocookie.com",
)

AUDIO_QUALITY = "192"
QUALITIES = ("128", "192", "256", "320")
VIDEO_QUALITY = "720"
VIDEO_QUALITIES = ("360", "480", "720", "1080")

AUDIO_CODECS = {
    "mp3": "mp3",
    "m4a": "m4a",
    "flac": "flac",
    "ogg": "vorbis",
    "wav": "wav",
}

# Formatos que aceitam capa embutida; ogg/flac exigem o módulo mutagen
THUMB_FORMATS = ("mp3", "m4a")
THUMB_FORMATS_MUTAGEN = ("flac", "ogg")


class DownloadCancelled(Exception):
    """Download cancelado pelo usuário."""


def is_valid_youtube_url(url):
    """Confere se a URL parece apontar para um vídeo do YouTube."""
    try:
        parts = urllib.parse.urlsplit(url.strip())
    except ValueError:
        return False
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return False
    host = parts.netloc.lower()
    return any(host == d or host.endswith("." + d) for d in YT_DOMAINS)


def _human_speed(speed):
    """Formata velocidade em bytes/segundo para texto amigável."""
    if not speed:
        return None
    size = float(speed)
    for unit in ("B/s", "KiB/s", "MiB/s", "GiB/s"):
        if size < 1024 or unit == "GiB/s":
            return f"{size:.1f} {unit}"
        size /= 1024
    return None


class AudioDownloader:
    """Baixa o melhor áudio ou vídeo disponível no formato pedido."""

    def __init__(self):
        self._cancelled = threading.Event()

    def cancel(self):
        """Solicita o cancelamento do download em andamento."""
        self._cancelled.set()

    def list_playlist(self, url, cookies_from_browser=None, cookiefile=None):
        """Lista os vídeos de uma playlist (extração rápida, sem download).

        Retorna uma lista de dicts com ``title`` e ``url`` de cada item.
        """
        opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": "in_playlist",
            "noplaylist": False,
        }
        if cookiefile:
            opts["cookiefile"] = cookiefile
        elif cookies_from_browser:
            opts["cookiesfrombrowser"] = (cookies_from_browser,)
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        entries = info.get("entries") or []
        items = []
        for entry in entries:
            entry_url = entry.get("webpage_url") or (
                f"https://www.youtube.com/watch?v={entry['id']}"
                if entry.get("id") else None
            )
            if entry_url:
                items.append({
                    "title": entry.get("title") or entry_url,
                    "url": entry_url,
                })
        return items

    def download(self, url, output_dir, on_status, on_progress, on_finished,
                 playlist=False, quality=AUDIO_QUALITY, audio_format="mp3",
                 cookies_from_browser=None, cookiefile=None, selected=None):
        """Executa o download em bloco (chame dentro de uma thread).

        Se ``playlist`` for True, URLs de playlist baixam todos os vídeos;
        caso contrário, apenas o primeiro vídeo é baixado. ``audio_format``
        define o formato de saída; para "mp4" baixa o vídeo (``quality`` é a
        altura em pixels, ex.: "720"); caso contrário baixa só o áudio
        (``quality`` é o bitrate em kbps).
        ``cookies_from_browser`` (ex.: "firefox") ou ``cookiefile``
        (caminho para cookies.txt) autenticam o download; o arquivo
        tem prioridade sobre o navegador.
        ``selected`` (playlists) é a lista de índices 1-based desejados.

        Callbacks:
            on_status(status: str)   -> info|downloading|converting|done
            on_progress(percent, title, speed, item, total_items)
            on_finished(result: dict) -> {"path", "playlist", "items"}
                                        | {"error"} | {"cancelled"}
        """
        self._cancelled.clear()
        try:
            result = self._download(url, output_dir, on_status, on_progress,
                                    playlist, quality, audio_format,
                                    cookies_from_browser, cookiefile, selected)
        except DownloadCancelled:
            on_finished({"cancelled": True})
        except Exception as exc:
            on_finished({"error": self._friendly_error(exc)})
        else:
            on_finished(result)

    @staticmethod
    def _cleanup_leftovers(output_dir, title):
        """Remove miniaturas/arquivos parciais deixados por um download falho."""
        base = sanitize_filename(title or "audio", restricted=True)
        for name in os.listdir(output_dir):
            stem, ext = os.path.splitext(name)
            if stem == base and ext in (".webp", ".jpg", ".jpeg", ".part"):
                try:
                    os.remove(os.path.join(output_dir, name))
                except OSError:
                    pass

    @staticmethod
    def _cleanup_orphans(output_dir, before, media_ext=".mp3"):
        """Remove imagens criadas nesta execução sem arquivo de mídia
        correspondente (ex.: a capa da playlist, que não é embutida)."""
        media = {os.path.splitext(n)[0] for n in os.listdir(output_dir)
                 if n.endswith(media_ext)}
        for name in os.listdir(output_dir):
            stem, ext = os.path.splitext(name)
            if name in before or stem in media:
                continue
            if ext in (".jpg", ".jpeg", ".webp", ".part"):
                try:
                    os.remove(os.path.join(output_dir, name))
                except OSError:
                    pass

    def _build_opts(self, output_dir, progress_hook, playlist,
                    quality=AUDIO_QUALITY, audio_format="mp3",
                    cookies_from_browser=None, cookiefile=None):
        if audio_format == "mp4":
            height = quality or VIDEO_QUALITY
            postprocessors = [
                {"key": "FFmpegMetadata"},
                {"key": "EmbedThumbnail"},
            ]
            # Prefere streams já em mp4/m4a; o resto é remuxado para mp4
            format_spec = (
                f"bv*[height<={height}][ext=mp4]+ba[ext=m4a]/"
                f"bv*[height<={height}]+ba/"
                f"b[height<={height}]/"
                "bv*+ba/b"
            )
            media = {"format": format_spec, "merge_output_format": "mp4"}
            embed_thumb = True
        else:
            # WAV (e outros sem EmbedThumbnail viável) não precisam da capa
            embed_thumb = (
                audio_format in THUMB_FORMATS
                or (audio_format in THUMB_FORMATS_MUTAGEN and find_spec("mutagen"))
            )
            postprocessors = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": AUDIO_CODECS.get(audio_format, audio_format),
                    # WAV é PCM lossless: bitrate não se aplica (None = sem -b:a)
                    "preferredquality": (
                        None if audio_format == "wav" else str(quality)
                    ),
                },
                {"key": "FFmpegMetadata"},
            ]
            if embed_thumb:
                postprocessors.append({"key": "EmbedThumbnail"})
            media = {"format": "bestaudio/best"}
        opts = {
            **media,
            "outtmpl": os.path.join(output_dir, "%(title)s.%(ext)s"),
            "restrictfilenames": True,
            "noplaylist": not playlist,
            # Em playlists, vídeos indisponíveis são pulados e o download
            # continua com o próximo (o total de falhas vem no retcode).
            "ignoreerrors": playlist,
            # O client padrão costuma levar a erro 403 no fetch da mídia;
            # web_embedded resolve; os demais são tentados como fallback.
            "extractor_args": {
                "youtube": {
                    "player_client": ["web_embedded", "tv", "android", "web", "mweb"],
                },
            },
            "quiet": True,
            "no_warnings": True,
            "overwrites": False,
            "writethumbnail": embed_thumb,
            "postprocessors": postprocessors,
            "progress_hooks": [progress_hook],
        }
        # O arquivo cookies.txt tem prioridade sobre o navegador.
        if cookiefile:
            opts["cookiefile"] = cookiefile
        elif cookies_from_browser:
            opts["cookiesfrombrowser"] = (cookies_from_browser,)
        return opts

    def _download(self, url, output_dir, on_status, on_progress, playlist,
                  quality, audio_format,
                  cookies_from_browser=None, cookiefile=None, selected=None):
        if self._cancelled.is_set():
            raise DownloadCancelled()
        os.makedirs(output_dir, exist_ok=True)
        before = set(os.listdir(output_dir))

        on_status("info")
        state = {"title": None, "item": 1, "total_items": 1}
        try:
            if playlist:
                result = self._download_playlist(url, output_dir, on_status,
                                                 on_progress, state,
                                                 quality, audio_format,
                                                 cookies_from_browser,
                                                 cookiefile, selected)
            else:
                result = self._download_one(url, output_dir, on_status,
                                            on_progress, state, quality,
                                            audio_format,
                                            cookies_from_browser, cookiefile)
        except Exception:
            self._cleanup_leftovers(output_dir, state["title"])
            self._cleanup_orphans(output_dir, before, f".{audio_format}")
            raise
        else:
            self._cleanup_orphans(output_dir, before, f".{audio_format}")
            return result

    def _progress_hook(self, state, on_status, on_progress):
        """Progresso de um item, já somado ao total da playlist quando houver."""

        def hook(data):
            if self._cancelled.is_set():
                raise DownloadCancelled()
            idict = data.get("info_dict") or {}
            title = idict.get("title")
            if title:
                state["title"] = title
            status = data.get("status")
            if status == "downloading":
                item = idict.get("playlist_index") or state["item"]
                total = idict.get("n_entries") or state["total_items"]
                state["item"], state["total_items"] = item, total
                total_bytes = (
                    data.get("total_bytes")
                    or data.get("total_bytes_estimate")
                    or 0
                )
                got = data.get("downloaded_bytes") or 0
                fraction = (got / total_bytes) if total_bytes else 0.0
                overall = ((item - 1) + fraction) / total * 100
                on_progress(
                    min(overall, 99.9),
                    title,
                    _human_speed(data.get("speed")),
                    item,
                    total,
                )
            elif status == "finished":
                on_status("converting")
                on_progress(
                    100.0 * state["item"] / state["total_items"],
                    state["title"],
                    None,
                    state["item"],
                    state["total_items"],
                )

        return hook

    def _download_playlist(self, url, output_dir, on_status, on_progress, state,
                           quality, audio_format,
                           cookies_from_browser=None, cookiefile=None,
                           selected=None):
        """Baixa uma playlist, item a item.

        ``selected`` é uma lista de índices (1-based) dos itens desejados;
        None baixa todos. Vídeos com erro são pulados e contabilizados.
        """
        hook = self._progress_hook(state, on_status, on_progress)
        media_ext = f".{audio_format}"
        media_before = {n for n in os.listdir(output_dir)
                        if n.endswith(media_ext)}

        on_status("info")
        if selected is None:
            # caminho direto: yt-dlp resolve e baixa tudo em uma passada
            with yt_dlp.YoutubeDL(
                self._build_opts(output_dir, hook, playlist=True,
                                 quality=quality,
                                 audio_format=audio_format,
                                 cookies_from_browser=cookies_from_browser,
                                 cookiefile=cookiefile)
            ) as ydl:
                retcode = ydl.download([url])
                if self._cancelled.is_set():
                    raise DownloadCancelled()
        else:
            entries = self.list_playlist(
                url, cookies_from_browser, cookiefile
            )
            if self._cancelled.is_set():
                raise DownloadCancelled()
            chosen = [entries[i - 1] for i in selected
                      if 0 < i <= len(entries)]
            total = len(chosen)
            skipped = 0
            state["total_items"] = total
            # instância sem ignoreerrors: falhas por item são tratadas aqui
            with yt_dlp.YoutubeDL(
                self._build_opts(output_dir, hook, playlist=False,
                                 quality=quality,
                                 audio_format=audio_format,
                                 cookies_from_browser=cookies_from_browser,
                                 cookiefile=cookiefile)
            ) as ydl:
                for idx, entry in enumerate(chosen, 1):
                    if self._cancelled.is_set():
                        raise DownloadCancelled()
                    state["item"] = idx
                    state["title"] = entry["title"]
                    on_progress(0.0, entry["title"], None, idx, total)
                    try:
                        ydl.download([entry["url"]])
                    except DownloadError:
                        skipped += 1
                        continue
            retcode = 1 if skipped else 0

        on_status("done")
        result = {"path": output_dir, "playlist": True}
        if retcode:
            new_media = [
                n for n in os.listdir(output_dir)
                if n.endswith(media_ext) and n not in media_before
            ]
            if new_media:
                result["note"] = (
                    "Alguns vídeos da playlist foram pulados "
                    "(indisponíveis ou com erro)."
                )
            else:
                raise DownloadError("Nenhum vídeo da playlist pôde ser baixado.")
        return result

    def _download_one(self, url, output_dir, on_status, on_progress, state,
                      quality, audio_format,
                      cookies_from_browser=None, cookiefile=None):
        hook = self._progress_hook(state, on_status, on_progress)
        with yt_dlp.YoutubeDL(
            self._build_opts(output_dir, hook, playlist=False,
                             quality=quality,
                             audio_format=audio_format,
                             cookies_from_browser=cookies_from_browser,
                             cookiefile=cookiefile)
        ) as ydl:
            info = ydl.extract_info(url, download=False)
            if self._cancelled.is_set():
                raise DownloadCancelled()

            title = info.get("title")
            if title:
                state["title"] = title
                on_progress(0.0, title, None, 1, 1)

            expected = os.path.join(
                output_dir,
                sanitize_filename(title or "audio", restricted=True)
                + f".{audio_format}",
            )
            if os.path.exists(expected):
                on_status("done")
                return {"path": expected, "playlist": False}

            ydl.process_ie_result(info, download=True)

            if self._cancelled.is_set():
                raise DownloadCancelled()

        on_status("done")
        return {"path": expected, "playlist": False}

    @staticmethod
    def _friendly_error(exc):
        msg = str(exc)
        low = msg.lower()
        if "unsupported url" in low:
            return "URL não suportada ou inválida."
        if "private video" in low:
            return "Este vídeo é privado e não pode ser baixado."
        if "unavailable" in low:
            return "Este vídeo não está disponível."
        if "ffmpeg" in low or "postprocessing" in low or "merge" in low:
            return "Falha ao processar o vídeo/áudio com o FFmpeg. Verifique a instalação do FFmpeg."
        if "copyright" in low or "legal" in low:
            return "O download foi bloqueado por restrições de direitos autorais."
        if "403" in msg:
            return (
                "O YouTube recusou o download (erro 403). Isso costuma acontecer "
                "em IPs de datacenter/VPN ou quando há bloqueio regional."
            )
        if "getaddrinfo" in low or "connection" in low or "timeout" in low:
            return "Falha de conexão. Verifique sua internet."
        if "cookie" in low:
            return (
                "Não foi possível carregar os cookies. Verifique se o "
                "navegador está instalado/fechado ou se o arquivo cookies.txt é válido."
            )
        return msg or "Erro desconhecido ao baixar."
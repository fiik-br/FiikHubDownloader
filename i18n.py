"""Internacionalização mínima (en/pt/es) sem dependências externas.

A preferência fica em ``~/.config/FiikHubDownloader/config.json``;
o padrão é inglês.
"""

import json
import os

from gi.repository import GLib

LANGUAGES = {
    "en": "English",
    "pt": "Português (Brasil)",
    "es": "Español",
}
DEFAULT_LANGUAGE = "en"

STRINGS = {
    "en": {
        "downloading_item": "Downloading {n} of {total}: {title}",
        "downloading_title": "Downloading: {title}",
        "progress_downloading": "Downloading… {percent}%",
        "subtitle": "Paste a YouTube video URL to download its audio or video.",
        "url_label": "YouTube URL",
        "playlist_toggle_title": "Download whole playlist",
        "playlist_toggle_subtitle": "If the URL is a playlist, download every video in it",
        "quality_label": "Quality:",
        "resolution_label": "Resolution:",
        "format_label": "Format:",
        "save_label": "Save to",
        "folder_button": "Choose folder",
        "folder_selected": "Selected folder: {path}",
        "add_to_queue": "Add to queue",
        "cancel": "Cancel",
        "settings_tooltip": "Settings",
        "cookie_auto_title": "Automatic cookies",
        "cookie_auto_subtitle": "Extracts cookies from the chosen browser",
        "browser_label": "Browser:",
        "browser_none": "None",
        "cookies_file_button": "cookies.txt file…",
        "cookies_none": "none",
        "cookie_clear": "Clear",
        "cookies_dialog_title": "Select cookies.txt file",
        "language_label": "Language",
        "status_waiting": "Waiting for download…",
        "status_info": "Fetching information…",
        "status_downloading": "Downloading…",
        "status_converting": "Processing…",
        "status_done": "Done",
        "status_error": "Error",
        "status_cancelled": "Download cancelled",
        "status_cancelling": "Cancelling…",
        "error_need_url": "Paste a YouTube URL first.",
        "error_invalid_url": "That doesn't look like a YouTube URL.",
        "error_invalid_folder": "Choose a valid destination folder.",
        "error_playlist_empty": "The playlist is empty or could not be read.",
        "playlist_fetching": "Fetching playlist videos…",
        "saved_file": "File saved: {path}",
        "saved_folder": "Files saved in: {path}",
        "notification_music_title": "Music downloaded",
        "notification_playlist_title": "Playlist finished",
        "playlist_skipped_note": "Some videos were skipped (unavailable or with errors).",
        "playlist_none_downloaded": "No video from the playlist could be downloaded.",
        "dialog_select_title": "Select videos",
        "dialog_selected_count": "{n} of {total} selected",
        "dialog_download_selected": "Download selected",
        "err_unsupported_url": "Unsupported or invalid URL.",
        "err_private": "This video is private and cannot be downloaded.",
        "err_unavailable": "This video is unavailable.",
        "err_ffmpeg": "Failed to process the media with FFmpeg. Check your FFmpeg installation.",
        "err_copyright": "The download was blocked for copyright reasons.",
        "err_http_403": ("YouTube refused the download (error 403). This usually happens "
                         "from datacenter/VPN IPs or under regional restrictions."),
        "err_connection": "Connection failed. Check your internet.",
        "err_cookie": ("Could not load the cookies. Check that the browser is "
                       "installed/closed or that the cookies.txt file is valid."),
        "err_unknown": "Unknown error while downloading.",
    },
    "pt": {
        "downloading_item": "Baixando {n} de {total}: {title}",
        "downloading_title": "Baixando: {title}",
        "progress_downloading": "Baixando… {percent}%",
        "subtitle": "Cole a URL de um vídeo do YouTube para baixar áudio ou vídeo.",
        "url_label": "URL do YouTube",
        "playlist_toggle_title": "Baixar playlist inteira",
        "playlist_toggle_subtitle": "Se a URL for uma playlist, baixa todos os vídeos dela",
        "quality_label": "Qualidade:",
        "resolution_label": "Resolução:",
        "format_label": "Formato:",
        "save_label": "Salvar em",
        "folder_button": "Escolher pasta",
        "folder_selected": "Pasta selecionada: {path}",
        "add_to_queue": "Adicionar à fila",
        "cancel": "Cancelar",
        "settings_tooltip": "Configurações",
        "cookie_auto_title": "Cookies automáticos",
        "cookie_auto_subtitle": "Extrai cookies do navegador escolhido",
        "browser_label": "Navegador:",
        "browser_none": "Nenhum",
        "cookies_file_button": "Arquivo cookies.txt…",
        "cookies_none": "nenhum",
        "cookie_clear": "Limpar",
        "cookies_dialog_title": "Selecionar arquivo cookies.txt",
        "language_label": "Idioma",
        "status_waiting": "Aguardando download…",
        "status_info": "Obtendo informações…",
        "status_downloading": "Baixando…",
        "status_converting": "Processando…",
        "status_done": "Concluído",
        "status_error": "Erro",
        "status_cancelled": "Download cancelado",
        "status_cancelling": "Cancelando…",
        "error_need_url": "Cole uma URL do YouTube primeiro.",
        "error_invalid_url": "Essa URL não parece ser do YouTube.",
        "error_invalid_folder": "Escolha uma pasta de destino válida.",
        "error_playlist_empty": "A playlist está vazia ou não pôde ser lida.",
        "playlist_fetching": "Obtendo lista de vídeos da playlist…",
        "saved_file": "Arquivo salvo: {path}",
        "saved_folder": "Arquivos salvos em: {path}",
        "notification_music_title": "Música baixada",
        "notification_playlist_title": "Playlist concluída",
        "playlist_skipped_note": "Alguns vídeos da playlist foram pulados (indisponíveis ou com erro).",
        "playlist_none_downloaded": "Nenhum vídeo da playlist pôde ser baixado.",
        "dialog_select_title": "Selecionar vídeos",
        "dialog_selected_count": "{n} de {total} selecionado(s)",
        "dialog_download_selected": "Baixar selecionados",
        "err_unsupported_url": "URL não suportada ou inválida.",
        "err_private": "Este vídeo é privado e não pode ser baixado.",
        "err_unavailable": "Este vídeo não está disponível.",
        "err_ffmpeg": "Falha ao processar o vídeo/áudio com o FFmpeg. Verifique a instalação do FFmpeg.",
        "err_copyright": "O download foi bloqueado por restrições de direitos autorais.",
        "err_http_403": ("O YouTube recusou o download (erro 403). Isso costuma acontecer "
                         "em IPs de datacenter/VPN ou quando há bloqueio regional."),
        "err_connection": "Falha de conexão. Verifique sua internet.",
        "err_cookie": ("Não foi possível carregar os cookies. Verifique se o "
                       "navegador está instalado/fechado ou se o arquivo cookies.txt é válido."),
        "err_unknown": "Erro desconhecido ao baixar.",
    },
    "es": {
        "downloading_item": "Descargando {n} de {total}: {title}",
        "downloading_title": "Descargando: {title}",
        "progress_downloading": "Descargando… {percent}%",
        "subtitle": "Pega la URL de un vídeo de YouTube para descargar el audio o el vídeo.",
        "url_label": "URL de YouTube",
        "playlist_toggle_title": "Descargar playlist completa",
        "playlist_toggle_subtitle": "Si la URL es una playlist, descarga todos sus vídeos",
        "quality_label": "Calidad:",
        "resolution_label": "Resolución:",
        "format_label": "Formato:",
        "save_label": "Guardar en",
        "folder_button": "Elegir carpeta",
        "folder_selected": "Carpeta seleccionada: {path}",
        "add_to_queue": "Añadir a la cola",
        "cancel": "Cancelar",
        "settings_tooltip": "Configuración",
        "cookie_auto_title": "Cookies automáticas",
        "cookie_auto_subtitle": "Extrae cookies del navegador elegido",
        "browser_label": "Navegador:",
        "browser_none": "Ninguno",
        "cookies_file_button": "Archivo cookies.txt…",
        "cookies_none": "ninguno",
        "cookie_clear": "Borrar",
        "cookies_dialog_title": "Seleccionar archivo cookies.txt",
        "language_label": "Idioma",
        "status_waiting": "Esperando descarga…",
        "status_info": "Obteniendo información…",
        "status_downloading": "Descargando…",
        "status_converting": "Procesando…",
        "status_done": "Completado",
        "status_error": "Error",
        "status_cancelled": "Descarga cancelada",
        "status_cancelling": "Cancelando…",
        "error_need_url": "Pega primero una URL de YouTube.",
        "error_invalid_url": "Eso no parece una URL de YouTube.",
        "error_invalid_folder": "Elige una carpeta de destino válida.",
        "error_playlist_empty": "La playlist está vacía o no se pudo leer.",
        "playlist_fetching": "Obteniendo lista de vídeos de la playlist…",
        "saved_file": "Archivo guardado: {path}",
        "saved_folder": "Archivos guardados en: {path}",
        "notification_music_title": "Música descargada",
        "notification_playlist_title": "Playlist completada",
        "playlist_skipped_note": "Algunos vídeos se omitieron (no disponibles o con errores).",
        "playlist_none_downloaded": "Ningún vídeo de la playlist se pudo descargar.",
        "dialog_select_title": "Seleccionar vídeos",
        "dialog_selected_count": "{n} de {total} seleccionado(s)",
        "dialog_download_selected": "Descargar seleccionados",
        "err_unsupported_url": "URL no compatible o inválida.",
        "err_private": "Este vídeo es privado y no se puede descargar.",
        "err_unavailable": "Este vídeo no está disponible.",
        "err_ffmpeg": "Error al procesar el vídeo/audio con FFmpeg. Revisa la instalación de FFmpeg.",
        "err_copyright": "La descarga fue bloqueada por restricciones de derechos de autor.",
        "err_http_403": ("YouTube rechazó la descarga (error 403). Suele pasar con "
                         "IPs de datacenter/VPN o bloqueo regional."),
        "err_connection": "Error de conexión. Revisa tu internet.",
        "err_cookie": ("No se pudieron cargar las cookies. Verifica que el "
                       "navegador esté instalado/cerrado o que el archivo cookies.txt sea válido."),
        "err_unknown": "Error desconocido al descargar.",
    },
}

_config_path = os.path.join(GLib.get_user_config_dir(), "FiikHubDownloader", "config.json")


def _read_config():
    try:
        with open(_config_path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {}


def _write_config(data):
    try:
        os.makedirs(os.path.dirname(_config_path), exist_ok=True)
        with open(_config_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def _load():
    lang = _read_config().get("language", DEFAULT_LANGUAGE)
    return lang if lang in LANGUAGES else DEFAULT_LANGUAGE


_current = _load()


def get_language():
    return _current


def set_language(lang):
    global _current
    if lang not in LANGUAGES:
        return False
    _current = lang
    cfg = _read_config()
    cfg["language"] = lang
    _write_config(cfg)
    return True


def t(key):
    return STRINGS.get(_current, STRINGS[DEFAULT_LANGUAGE]).get(
        key, STRINGS[DEFAULT_LANGUAGE].get(key, key)
    )

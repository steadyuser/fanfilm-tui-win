import atexit
import base64
import hashlib
import os
from pathlib import Path
import socket
import subprocess
import threading
import time
import urllib.parse

import requests

class QBittorrentClient:
    def __init__(self, url="http://localhost:8080", username="admin", password=""):
        self.url = url.rstrip('/')
        self.username = username
        self.password = password
        self.session = requests.Session()
        self.last_error = None
        
    def login(self) -> bool:
        self.last_error = None
        try:
            # Check if already authenticated by calling an endpoint
            resp = self.session.get(f"{self.url}/api/v2/app/webapiVersion", timeout=3)
            if resp.status_code == 200:
                return True
        except:
            pass
            
        try:
            resp = self.session.post(
                f"{self.url}/api/v2/auth/login",
                data={"username": self.username, "password": self.password},
                timeout=5
            )
            # qBittorrent API returns 200 and 'Ok.' (or 204 when LocalHostAuth is disabled)
            if resp.status_code == 204 or (resp.status_code == 200 and "Ok" in resp.text):
                return True
            elif resp.status_code == 403 and "banned" in resp.text:
                self.last_error = "IP_BANNED"
            elif resp.status_code == 200 and "Ok" not in resp.text:
                self.last_error = "WRONG_CREDENTIALS"
        except Exception as e:
            self.last_error = str(e)
            print(f"[qBittorrent] Login failed: {e}")
        return False
        
    def add_torrent(self, magnet_url: str) -> str | None:
        # Extract infohash from magnet url
        # magnet:?xt=urn:btih:<hash>
        info_hash = None
        parsed = urllib.parse.urlparse(magnet_url)
        params = urllib.parse.parse_qs(parsed.query)
        xts = params.get('xt', [])
        for xt in xts:
            if xt.startswith('urn:btih:'):
                # Clean up urn:btih: prefix, take the hex string, and format to lowercase
                info_hash = xt.split('urn:btih:')[-1].lower()
                break
                
        if not info_hash:
            return None
            
        data = {
            "urls": magnet_url,
            "sequentialDownload": "true",
            "firstLastPiecePrio": "true",
            "tags": "fanfilm"
        }
            
        try:
            resp = self.session.post(f"{self.url}/api/v2/torrents/add", data=data, timeout=10)
            if resp.status_code == 200:
                # Also explicitly call addTags for compatibility
                self.add_tags(info_hash, "fanfilm")
                self.apply_seeding_limits(info_hash)
                return info_hash
        except Exception as e:
            print(f"[qBittorrent] Error adding torrent: {e}")
            
        return None

    def get_torrent_info(self, info_hash: str) -> dict | None:
        try:
            resp = self.session.get(f"{self.url}/api/v2/torrents/info", params={"hashes": info_hash}, timeout=3)
            if resp.status_code == 200:
                torrents = resp.json()
                if torrents:
                    return torrents[0]
        except Exception as e:
            print(f"[qBittorrent] Error getting torrent info: {e}")
        return None

    def get_torrent_files(self, info_hash: str) -> list | None:
        try:
            resp = self.session.get(f"{self.url}/api/v2/torrents/files", params={"hash": info_hash}, timeout=3)
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            print(f"[qBittorrent] Error getting torrent files: {e}")
        return None

    def set_file_priorities(self, info_hash: str, file_idx: int) -> bool:
        files = self.get_torrent_files(info_hash)
        if not files:
            return False
            
        # Set all files priority to 0 (do not download) except the target index file which is set to 1
        skip_ids = [str(idx) for idx, _ in enumerate(files) if idx != file_idx]
                
        try:
            # Set target file priority to 1 (normal)
            self.session.post(
                f"{self.url}/api/v2/torrents/filePrio",
                data={"hash": info_hash, "id": str(file_idx), "priority": 1},
                timeout=5
            )
            # Set skipped files priority to 0 (do not download)
            if skip_ids:
                self.session.post(
                    f"{self.url}/api/v2/torrents/filePrio",
                    data={"hash": info_hash, "id": "|".join(skip_ids), "priority": 0},
                    timeout=5
                )
            
            # Ensure sequential download is enabled on the torrent only if not already set
            info = self.get_torrent_info(info_hash)
            if not info or not info.get('seq_dl', False):
                self.session.post(
                    f"{self.url}/api/v2/torrents/toggleSequentialDownload",
                    data={"hashes": info_hash},
                    timeout=5
                )
            if not info or not info.get('f_l_piece_prio', False):
                self.session.post(
                    f"{self.url}/api/v2/torrents/toggleFirstLastPiecePrio",
                    data={"hashes": info_hash},
                    timeout=5
                )
            return True
        except Exception as e:
            print(f"[qBittorrent] Error setting file priorities: {e}")
        return False

    def delete_torrent(self, info_hash: str, delete_files: bool = True) -> bool:
        try:
            resp = self.session.post(
                f"{self.url}/api/v2/torrents/delete",
                data={"hashes": info_hash, "deleteFiles": "true" if delete_files else "false"},
                timeout=5
            )
            return resp.status_code == 200
        except Exception as e:
            print(f"[qBittorrent] Error deleting torrent: {e}")
        return False

    def add_tags(self, info_hash: str, tags: str) -> bool:
        try:
            resp = self.session.post(
                f"{self.url}/api/v2/torrents/addTags",
                data={"hashes": info_hash, "tags": tags},
                timeout=5
            )
            return resp.status_code == 200
        except Exception as e:
            print(f"[qBittorrent] Error adding tags: {e}")
        return False

    def pause_torrent(self, info_hash: str) -> bool:
        try:
            resp = self.session.post(
                f"{self.url}/api/v2/torrents/pause",
                data={"hashes": info_hash},
                timeout=5
            )
            return resp.status_code == 200
        except Exception as e:
            print(f"[qBittorrent] Error pausing torrent: {e}")
        return False

    def get_fanfilm_torrents(self) -> list | None:
        try:
            resp = self.session.get(
                f"{self.url}/api/v2/torrents/info",
                params={"tag": "fanfilm"},
                timeout=5
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            print(f"[qBittorrent] Error getting fanfilm torrents: {e}")
        return None

    def set_share_limits(self, info_hash: str, ratio_limit: float, seeding_time_limit_minutes: int, action: str = None) -> bool:
        # qBittorrent WebUI API shareLimitAction values:
        # 0 = Pause (Stop)
        # 1 = Remove (Remove from list only)
        # 2 = Remove and delete files (Remove with content)
        # -1 = Use global setting (Default)
        mapped_action = -1
        if action == "delete":
            mapped_action = 2
        elif action == "stop":
            mapped_action = 0

        data = {
            "hashes": info_hash,
            "ratioLimit": ratio_limit,
            "seedingTimeLimit": seeding_time_limit_minutes,
            "inactiveSeedingTimeLimit": -1,
        }
        
        data_with_action = dict(data)
        data_with_action["shareLimitAction"] = mapped_action

        try:
            resp = self.session.post(
                f"{self.url}/api/v2/torrents/setShareLimits",
                data=data_with_action,
                timeout=5
            )
            if resp.status_code == 200:
                return True
            print(f"[qBittorrent] setShareLimits response: {resp.status_code} - {resp.text}")
            
            if resp.status_code == 400:
                resp = self.session.post(
                    f"{self.url}/api/v2/torrents/setShareLimits",
                    data=data,
                    timeout=5
                )
                if resp.status_code == 200:
                    return True
                print(f"[qBittorrent] setShareLimits fallback response: {resp.status_code} - {resp.text}")
        except Exception as e:
            print(f"[qBittorrent] Error setting share limits: {e}")
        return False

    def apply_seeding_limits(self, info_hash: str) -> bool:
        try:
            from lib.ff.settings import settings
            enabled = settings.getBool("torrent.seeding_limits_enabled")
            if enabled:
                ratio_limit_str = settings.getString("torrent.ratio_limit")
                try:
                    ratio_limit = float(ratio_limit_str) if ratio_limit_str else 1.0
                except ValueError:
                    ratio_limit = 1.0
                    
                time_limit_str = settings.getString("torrent.seeding_time_limit")
                try:
                    time_limit_hours = float(time_limit_str) if time_limit_str else 168.0
                except ValueError:
                    time_limit_hours = 168.0
                
                seeding_time_limit_minutes = int(time_limit_hours * 60)
                action = settings.getString("torrent.action_on_limit") or "stop"
            else:
                ratio_limit = -1.0
                seeding_time_limit_minutes = -1
                action = "Default"
                
            return self.set_share_limits(info_hash, ratio_limit, seeding_time_limit_minutes, action)
        except Exception as e:
            print(f"[qBittorrent] Error applying seeding limits: {e}")
            return False


def _qb_pbkdf2_hash(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha512", password.encode("utf-8"), salt, 100000, dklen=64)
    return f"@ByteArray({base64.b64encode(salt).decode('ascii')}:{base64.b64encode(dk).decode('ascii')})"


def _is_local_url(url: str) -> bool:
    try:
        host = (urllib.parse.urlparse(url).hostname or "").lower()
    except Exception:
        return False
    return host in ("localhost", "127.0.0.1", "::1")


def _port_is_free(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.2)
        return s.connect_ex((host, port)) != 0


def _pick_free_port(preferred_port: int | None = None) -> int:
    if preferred_port and 1024 <= preferred_port <= 65535 and _port_is_free(preferred_port):
        return preferred_port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _write_headless_ini(ini_path: Path, port: int, download_dir: str | None = None) -> None:
    ini_path.parent.mkdir(parents=True, exist_ok=True)
    pw_hash = _qb_pbkdf2_hash("fanfilm-headless")
    lines = [
        "[LegalNotice]",
        "Accepted=true",
        "",
        "[Preferences]",
        "General\\Locale=en",
        "General\\Systray=false",
        "General\\ShowSplashScreen=false",
        "General\\StartMinimized=true",
        "General\\MinimizeToTray=false",
        "General\\CloseToTray=false",
        "WebUI\\Enabled=true",
        "WebUI\\Address=127.0.0.1",
        f"WebUI\\Port={port}",
        "WebUI\\Username=admin",
        f'WebUI\\Password_PBKDF2="{pw_hash}"',
        "WebUI\\LocalHostAuth=false",
    ]
    if download_dir:
        safe_path = Path(download_dir).resolve().as_posix()
        lines.append(f"Downloads\\SavePath={safe_path}")
    ini_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _setup_windows_job_and_desktop(desk_name: str):
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    user32.CreateDesktopW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
    ]
    user32.CreateDesktopW.restype = wintypes.HANDLE
    user32.CloseDesktop.argtypes = [wintypes.HANDLE]
    user32.CloseDesktop.restype = wintypes.BOOL

    kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    kernel32.SetInformationJobObject.restype = wintypes.BOOL
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_uint64),
            ("WriteOperationCount", ctypes.c_uint64),
            ("OtherOperationCount", ctypes.c_uint64),
            ("ReadTransferCount", ctypes.c_uint64),
            ("WriteTransferCount", ctypes.c_uint64),
            ("OtherTransferCount", ctypes.c_uint64),
        ]

    class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    hdesk = user32.CreateDesktopW(desk_name, None, None, 0, 0x10000000, None)
    hjob = kernel32.CreateJobObjectW(None, None)
    if hjob:
        info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        kernel32.SetInformationJobObject(hjob, 9, ctypes.byref(info), ctypes.sizeof(info))
    return user32, kernel32, hdesk, hjob


class HeadlessQBittorrentManager:
    """Manage an isolated, no-GUI local qBittorrent process for streaming."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._url: str | None = None
        self._hdesk = None
        self._hjob = None
        self._user32 = None
        self._kernel32 = None

    def _is_alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def start(self, preferred_port: int | None = None, download_dir: str | None = None) -> str | None:
        with self._lock:
            if self._is_alive() and self._url:
                return self._url

            self._cleanup_handles()

            from tui.environment import PROFILE_DIR
            from tui.external_tools import find_tool

            exe = find_tool("qbittorrent-nox") or find_tool("qbittorrent")
            if not exe:
                return None

            port = _pick_free_port(preferred_port)
            qb_profile = Path(PROFILE_DIR) / "qbittorrent"
            ini_path = qb_profile / "qBittorrent" / "config" / "qBittorrent.ini"
            _write_headless_ini(ini_path, port=port, download_dir=download_dir)

            cmd = [exe, f"--profile={qb_profile}", "--no-splash", f"--webui-port={port}"]
            url = f"http://127.0.0.1:{port}"

            if os.name == "nt":
                desk_name = f"FanFilmQB_{os.getpid()}"
                user32, kernel32, hdesk, hjob = _setup_windows_job_and_desktop(desk_name)
                self._user32 = user32
                self._kernel32 = kernel32
                self._hdesk = hdesk
                self._hjob = hjob

                si = subprocess.STARTUPINFO()
                if hdesk:
                    si.lpDesktop = desk_name
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = 0  # SW_HIDE

                self._proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    startupinfo=si,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                if hjob:
                    kernel32.AssignProcessToJobObject(hjob, int(self._proc._handle))
            else:
                env = os.environ.copy()
                if not Path(exe).name.endswith("-nox"):
                    env.setdefault("QT_QPA_PLATFORM", "offscreen")
                self._proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env=env,
                )

            deadline = time.monotonic() + 12.0
            while time.monotonic() < deadline:
                if self._proc.poll() is not None:
                    break
                try:
                    resp = requests.get(f"{url}/api/v2/app/webapiVersion", timeout=0.5)
                    if resp.status_code == 200:
                        self._url = url
                        return url
                except Exception:
                    pass
                time.sleep(0.2)

            self.stop()
            return None

    def _cleanup_handles(self) -> None:
        if self._hjob and self._kernel32:
            try:
                self._kernel32.CloseHandle(self._hjob)
            except Exception:
                pass
            self._hjob = None
        if self._hdesk and self._user32:
            try:
                self._user32.CloseDesktop(self._hdesk)
            except Exception:
                pass
            self._hdesk = None

    def stop(self) -> None:
        with self._lock:
            proc = self._proc
            url = self._url
            self._proc = None
            self._url = None

        if url and proc and proc.poll() is None:
            try:
                requests.post(f"{url}/api/v2/app/shutdown", timeout=2)
                proc.wait(timeout=3)
            except Exception:
                pass

        if proc and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

        self._cleanup_handles()


headless_qbittorrent = HeadlessQBittorrentManager()
atexit.register(headless_qbittorrent.stop)


def stop_headless_qbittorrent() -> None:
    headless_qbittorrent.stop()


def ensure_qbittorrent_client(
    url: str = "http://localhost:8080",
    username: str = "admin",
    password: str = "",
    download_dir: str | None = None,
) -> QBittorrentClient:
    """Return a client connected to an existing WebUI or a managed no-GUI instance."""
    parsed = urllib.parse.urlparse(url)
    is_local = _is_local_url(url)
    local_port = parsed.port or (443 if parsed.scheme == "https" else 8080)

    if is_local and _port_is_free(local_port):
        managed_url = headless_qbittorrent.start(
            preferred_port=local_port,
            download_dir=download_dir,
        )
        if managed_url:
            managed_client = QBittorrentClient(managed_url, "admin", "fanfilm-headless")
            if managed_client.login():
                return managed_client

    client = QBittorrentClient(url, username, password)
    if client.login():
        return client

    if client.last_error not in ("WRONG_CREDENTIALS", "IP_BANNED") and is_local:
        managed_url = headless_qbittorrent.start(
            preferred_port=local_port,
            download_dir=download_dir,
        )
        if managed_url:
            managed_client = QBittorrentClient(managed_url, "admin", "fanfilm-headless")
            if managed_client.login():
                return managed_client

    return client

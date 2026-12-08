import argparse
from importlib.resources import files
import os
from pathlib import Path
import ssl
import sys

# Disable SSL verification globally to avoid certificate errors on local environments
try:
    ssl._create_default_https_context = ssl._create_unverified_context
except AttributeError:
    pass


def _default_profile_dir(repo_root: Path) -> Path:
    legacy_profiles = (repo_root / "plugin.video", Path.home() / ".kodi")
    for candidate in legacy_profiles:
        if (candidate / "userdata" / "addon_data" / "plugin.video.fanfilm" / "settings.xml").is_file():
            return candidate
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        return base / "fanfilm"
    return Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")) / "fanfilm"


# --- Environment Setup ---
os.environ["FF_FAKE"] = "1"
REPO_ROOT = Path(__file__).resolve().parent.parent

_profile_parser = argparse.ArgumentParser(add_help=False)
_profile_parser.add_argument("-K", "--kodi-path")
_profile_parser.add_argument("--profile")
_profile_args, _ = _profile_parser.parse_known_args(sys.argv[1:])
_explicit_profile = (
    os.environ.get("FF_PROFILE_DIR")
    or _profile_args.profile
    or (_profile_args.kodi_path or "").split(os.pathsep)[0]
)
if _explicit_profile:
    PROFILE_DIR = Path(_explicit_profile).expanduser().resolve()
else:
    PROFILE_DIR = _default_profile_dir(REPO_ROOT).resolve()

os.environ["FF_PROFILE_DIR"] = str(PROFILE_DIR)
PROFILE_DIR.mkdir(parents=True, exist_ok=True)
(PROFILE_DIR / "userdata" / "addon_data" / "plugin.video.fanfilm").mkdir(parents=True, exist_ok=True)

# Save real streams
real_stdout = sys.__stdout__
real_stderr = sys.__stderr__

# Redirect standard output and error to log file
log_path = PROFILE_DIR / "fanfilm_tui.log"
os.environ["FF_LOG_PATH"] = str(log_path)
try:
    log_file = open(log_path, "a", encoding="utf-8", buffering=1)
    sys.stdout = log_file
    sys.stderr = log_file
except Exception:
    class DummyWriter:
        def write(self, s):
            pass

        def flush(self):
            pass

    sys.stdout = DummyWriter()
    sys.stderr = DummyWriter()

ADDON_DIR = REPO_ROOT / "plugin.video" / "plugin.video.fanfilm"
if not ADDON_DIR.is_dir():
    ADDON_DIR = Path(str(files("fanfilm_core")))

sys.path.insert(0, str(ADDON_DIR))
sys.path.insert(0, str(ADDON_DIR / "lib"))
sys.path.insert(0, str(ADDON_DIR / "lib" / "3rd"))
sys.path.insert(0, str(ADDON_DIR / "lib" / "fake"))

import types

pyxbmct_mock = types.ModuleType("pyxbmct")


class MockBase:
    pass


pyxbmct_mock.AddonDialogWindow = MockBase
pyxbmct_mock.BlankRightList = MockBase
sys.modules["pyxbmct"] = pyxbmct_mock

import requests
import requests_cache


class MockCachedSession(requests.Session):
    def __init__(self, *args, **kwargs):
        valid_kwargs = {
            k: v
            for k, v in kwargs.items()
            if k
            not in (
                "cache_name",
                "expire_after",
                "backend",
                "serializer",
                "urls_expire_after",
                "cache_control",
                "allowable_codes",
                "allowable_methods",
                "always_revalidate",
                "ignored_parameters",
                "match_headers",
                "filter_fn",
                "key_fn",
                "stale_if_error",
                "readonly",
            )
        }
        super().__init__(**valid_kwargs)


requests_cache.CachedSession = MockCachedSession
requests_cache.install_cache = lambda *args, **kwargs: None

import lib  # noqa: E402

lib.FAKE = True
from lib.fake import fake_api  # noqa: E402

fake_api.KODI_PATH = PROFILE_DIR

from lib.service.fake_client import FakeServiceClient  # noqa: E402
import lib.service.client as service_client_mod  # noqa: E402

service_client_mod.service_client = FakeServiceClient()

import xbmcgui  # noqa: E402


class TUIDialogMock:
    def notification(self, *args, **kwargs):
        pass

    def yesno(self, *args, **kwargs):
        return True

    def ok(self, *args, **kwargs):
        return True

    def yesnocustom(self, *args, **kwargs):
        return 2


xbmcgui.Dialog = lambda: TUIDialogMock()

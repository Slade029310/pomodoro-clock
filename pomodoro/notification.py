import winsound
from .config import SOUND_ENABLED

try:
    from plyer import notification as plyer_notify
    HAS_PLYER = True
except ImportError:
    HAS_PLYER = False


def notify(title, message):
    if HAS_PLYER:
        try:
            plyer_notify.notify(
                title=title,
                message=message,
                app_name="番茄时钟",
                timeout=5,
            )
        except Exception:
            pass

    if SOUND_ENABLED:
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)

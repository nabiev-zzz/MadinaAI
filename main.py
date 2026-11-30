import logging

from app.core.assistant import MadinaAssistant
from app.core.logging_config import configure_logging
from app.core.settings import PROJECT_ROOT
from app.ui.dashboard import MadinaDashboard


def main() -> None:
    try:
        logger = configure_logging(PROJECT_ROOT)
    except Exception:
        logging.basicConfig(level=logging.INFO)
        logger = logging.getLogger("madina")
        logger.exception("Rotating log tizimini ishga tushirib bo'lmadi.")

    logger.info("MADINA AI ishga tushmoqda.")
    dashboard = MadinaDashboard()
    assistant = MadinaAssistant(ui_event=dashboard.handle_event)
    dashboard.on_timer_finished = assistant.notify_timer_finished
    dashboard.on_text_submitted = assistant.submit_text
    dashboard.run(assistant.run)


if __name__ == "__main__":
    main()

from app.core.assistant import MadinaAssistant
from app.ui.dashboard import MadinaDashboard


def main() -> None:
    dashboard = MadinaDashboard()
    assistant = MadinaAssistant(ui_event=dashboard.handle_event)
    dashboard.on_timer_finished = assistant.notify_timer_finished
    dashboard.on_text_submitted = assistant.submit_text
    dashboard.run(assistant.run)


if __name__ == "__main__":
    main()

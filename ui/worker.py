"""Background work for the screens."""

from PyQt6.QtCore import QThread, pyqtSignal

class Worker(QThread):
    """Runs slow work in the background so the window doesn't freeze."""
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)
    running = set()  # keeps a worker alive if its page is closed before it ends

    def __init__(self, work, on_success, on_failure):
        super().__init__()
        self.work = work
        self.succeeded.connect(on_success)
        self.failed.connect(on_failure)
        self.finished.connect(self.forget)
        Worker.running.add(self)
        self.start()

    def run(self):
        try:
            self.succeeded.emit(self.work())
        except Exception as e:
            self.failed.emit(str(e))

    def forget(self):
        Worker.running.discard(self)

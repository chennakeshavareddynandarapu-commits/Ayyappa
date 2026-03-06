import sys
from PyQt5.QtWidgets import QApplication
from ui import MainWindow

class AntigravityController:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.window = MainWindow()

    def run(self):
        self.window.show()
        return self.app.exec_()

if __name__ == "__main__":
    controller = AntigravityController()
    sys.exit(controller.run())

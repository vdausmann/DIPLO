import sys
from PySide6.QtWidgets import QApplication, QHBoxLayout, QMainWindow, QWidget
from PySide6.QtCore import QFileSystemWatcher, QTimer
from diplo_lib import CVImageSequencerWidget
from diplo_lib.assets.styles.style import DARK, LIGHT, STYLE
from diplo_lib.ui import main_window
from pathlib import Path

USE_DARK = False



def main():
    """
    Main function to run the application.
    """
    app = QApplication(sys.argv)
    
    # Create an instance of the main window
    main_window = QMainWindow()
    main_window.setWindowTitle("DIPLO - Digital Plankton Observer: Workflow Editor")
    main_window.setGeometry(0, 0, 1400, 720)
    #main_window.setFixedSize(1920, 1080)
    # main_window.setGeometry(330, 60, 1260, 960)


    app.setStyle("Fusion")
    if USE_DARK:
        for key in DARK:
            STYLE[key] = DARK[key]
        qss = Path("./diplo_lib/assets/styles/dark_style.qss").read_text()
        app.setStyleSheet(qss)
    else:
        for key in LIGHT:
            STYLE[key] = LIGHT[key]
        qss = Path("./diplo_lib/assets/styles/light_style.qss").read_text()
        app.setStyleSheet(qss)

    central_widget = CVImageSequencerWidget(app)
    main_window.setCentralWidget(central_widget)

    main_window.show()


    watcher = QFileSystemWatcher(["./diplo_lib/"])
    watcher.fileChanged.connect(lambda: print("file change"))

    # Start the event loop
    sys.exit(app.exec())

if __name__ == "__main__":
    main()

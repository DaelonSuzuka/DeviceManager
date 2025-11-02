from application import Application
from main_window import MainWindow

import PySide6.QtAsyncio as QtAsyncio


def run():
    Application()
    MainWindow()

    QtAsyncio.run(handle_sigint=True)


if __name__ == '__main__':
    run()

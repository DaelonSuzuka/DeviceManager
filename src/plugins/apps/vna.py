from qtpy.QtCore import QSettings
from qtpy.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton, QSpinBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from plugins.devices.kc901c import KC901C


class VnaApp(QWidget):
    tab_name = 'VNA'

    def __init__(self, parent=None):
        super().__init__(parent)
        self.device = None
        settings = QSettings()
        layout = QVBoxLayout(self)
        connection = QHBoxLayout()
        layout.addLayout(connection)
        connection.addWidget(QLabel('KC901C+'))
        self.host = QLineEdit(settings.value('kc901c/host', ''))
        self.host.setPlaceholderText('VNA address')
        connection.addWidget(self.host)
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(settings.value('kc901c/port', 901, type=int))
        connection.addWidget(self.port)
        self.acquire = QPushButton('Acquire')
        self.release = QPushButton('Release')
        self.acquire.clicked.connect(self._acquire)
        self.release.clicked.connect(self._release)
        connection.addWidget(self.acquire)
        connection.addWidget(self.release)

        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.grid = []
        for label, lo, hi, value in [('Start (Hz)', 9000, 2_000_000_000, 13950200), ('Stop (Hz)', 9000, 2_000_000_000, 14050200), ('Points', 3, 501, 11)]:
            controls.addWidget(QLabel(label))
            field = QSpinBox()
            field.setRange(lo, hi)
            field.setValue(value)
            controls.addWidget(field)
            self.grid.append(field)
        self.sweep = QPushButton('Sweep S11 (cal off)')
        self.sweep.clicked.connect(self._sweep)
        controls.addWidget(self.sweep)
        self.status = QLabel('Not connected')
        layout.addWidget(self.status)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(['Frequency (Hz)', 'Real S11', 'Imaginary S11'])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.table)
        self._enabled()

    def _enabled(self):
        for widget in (self.acquire, self.host, self.port):
            widget.setEnabled(self.device is None)
        self.release.setEnabled(self.device is not None)
        self.sweep.setEnabled(self.device is not None and self.device.state == 'ready')

    def _acquire(self):
        host = self.host.text().strip()
        if not host:
            self.status.setText('Enter the VNA address')
            return
        self.device = KC901C(host, self.port.value(), self)
        self.device.signals.acquired.connect(self._ready)
        self.device.signals.sweep_received.connect(self._result)
        self.device.signals.failed.connect(self.status.setText)
        self.device.signals.released.connect(self._released)
        self.table.setRowCount(0)
        self.status.setText('Connecting…')
        self.device.acquire()
        self._enabled()

    def _ready(self, serial):
        settings = QSettings()
        settings.setValue('kc901c/host', self.device.host)
        settings.setValue('kc901c/port', self.device.tcp_port)
        self.status.setText(f'{serial} — remote control, auto-release after 60 s idle')
        self._enabled()

    def _sweep(self):
        try:
            self.device.sweep(*(field.value() for field in self.grid))
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        self.status.setText('Sweeping…')
        self.table.setRowCount(0)
        self._enabled()

    def _result(self, data):
        self.table.setRowCount(len(data['s11']))
        for row, values in enumerate(data['s11']):
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
        self.status.setText(f"{data['serial']} — {len(data['s11'])} points, calibration off")
        self._enabled()

    def _release(self):
        self.device.release()
        self._enabled()

    def _released(self):
        self.device.deleteLater()
        self.device = None
        self.status.setText('Disconnected — ' + self.status.text())
        self._enabled()

    def closeEvent(self, event):
        if self.device:
            self.device.close()
        super().closeEvent(event)

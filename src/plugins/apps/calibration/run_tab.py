import json
from qtstrap import *
from codex import DeviceManager
from .constants import freqs, powers, antennas
from plugins.widgets import *


@DeviceManager.subscribe
class RunTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.target = QComboBox()
        self.master = QComboBox()

        self.start = QPushButton('Start')
        self.stop = QPushButton('Stop', enabled=False)

        mode = QAbstractItemView.SelectionMode.ExtendedSelection
        self.freqs = PersistentListWidget('cal_freqs', items=freqs, selectionMode=mode)
        self.powers = PersistentListWidget('cal_powers', items=powers, selectionMode=mode)
        self.antennas = PersistentListWidget('cal_antennas', items=antennas, selectionMode=mode)

        self.plans = {}

        for plan_file in sorted(Path('./plans').glob('*.json')):
            plan = json.loads(plan_file.read_text())
            self.plans[plan['name']] = plan

        self.plan_list = PersistentListWidget('cal_plan', items=self.plans.keys())

        with CHBoxLayout(self) as layout:
            with layout.vbox():
                layout.add(RadioInfo())
                layout.add(HLine())
                layout.add(MeterInfo())
                layout.add(HLine())
                layout.add(CalibrationTargetInfo())
                layout.add(QLabel(), 1)
            with layout.vbox():
                with layout.hbox():
                    layout.add(self.start)
                    layout.add(self.stop)
                self.status = QLabel()
                self.status.setWordWrap(True)
                layout.add(self.status)
                layout.add(QLabel('Plan'))
                layout.add(self.plan_list)
                layout.add(QLabel(), 1)
            layout.add(QLabel(), 1)

    def get_plan(self):
        plan_name = self.plan_list.selectedItems()[0].text()

        return self.plans[plan_name]

    def device_added(self, device):
        self.target.clear()
        self.target.addItems(device.title for _, device in self.devices.items())
        self.master.clear()
        self.master.addItems(device.title for _, device in self.devices.items())

    def device_removed(self, guid):
        self.target.clear()
        self.target.addItems(device.title for _, device in self.devices.items())
        self.master.clear()
        self.master.addItems(device.title for _, device in self.devices.items())

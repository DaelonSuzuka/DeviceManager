from qtstrap import *
from codex import DeviceManager
from .constants import freqs, powers, antennas
from plugins.widgets import *
from pathlib import Path


@DeviceManager.subscribe
class PlanTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.plans = Path('./plans').glob('*.json')
        print(list(self.plans))

        self.script = {'freqs': [], 'powers': []}

        mode = QAbstractItemView.SelectionMode.ExtendedSelection
        self.freqs = PersistentListWidget('cal_freqs', items=freqs, selectionMode=mode)
        self.powers = PersistentListWidget('cal_powers', items=powers, selectionMode=mode)
        self.antennas = PersistentListWidget('cal_antennas', items=antennas, selectionMode=mode)

        self.new = QPushButton('New Plan')
        self.save = QPushButton('Save')

        with CHBoxLayout(self) as layout:
            with layout.vbox():
                with layout.hbox():
                    layout += self.new
                    layout += self.save
                layout.add(QLabel('Plans'))
                layout.add(QLabel(), 1)

            with layout.vbox():
                layout.add(QLabel('Freqs'))
                layout.add(self.freqs)
                layout.add(QLabel('Powers'))
                layout.add(self.powers)
                layout.add(QLabel('Antennas'))
                layout.add(self.antennas)
            layout.add(QLabel(), 1)

    def get_script(self):
        self.script['freqs'] = [f.text() for f in self.freqs.selectedItems()]
        self.script['powers'] = [p.text() for p in self.powers.selectedItems()]
        return self.script

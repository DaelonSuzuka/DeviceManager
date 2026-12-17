import json
from codex import DeviceManager
from qtstrap import *
from qtstrap import QThread, QWidget, QProgressBar, PersistentTabWidget, CVBoxLayout

from plugins.widgets import *

from .constants import *
from .graph_tab import GraphTab
from .results_tab import ResultsTab
from .plan_tab import PlanTab
from .run_tab import RunTab
from .worker import CalibrationWorker
from .adc_probe import AdcProbe, summarize


@DeviceManager.subscribe
class CalibrationApp(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.tab_name = 'Calibration'
        self.setStyleSheet("""
            QWidget { font-size: 16pt; }
            QPushButton { 
                max-width: 2000px; 
                max-height: 2000px; 
            } 
        """)

        self._thread = QThread()
        self.worker = CalibrationWorker()
        self.worker.moveToThread(self._thread)
        self._thread.start()
        self.worker.started.connect(self.worker_started)
        self.worker.stopped.connect(self.worker_stopped)
        self.worker.finished.connect(self.worker_finished)

        self.progress = QProgressBar()
        self.worker.updated.connect(self.progress.setValue)

        self.plans = PlanTab()
        self.graphs = GraphTab()
        self.setup = RunTab()
        self.setup.start.clicked.connect(self.start_worker)
        self.setup.stop.clicked.connect(self.stop_worker)

        self.results_tab = ResultsTab()
        self.probe = AdcProbe()
        self.probe.updated.connect(self.progress.setValue)
        self.probe.status.connect(self.setup.status.setText)
        self.probe.finished.connect(self.probe_finished)
        QApplication.instance().aboutToQuit.connect(self.probe.stop)

        tabs = {
            'Plan': self.plans,
            'Run': self.setup,
            'results': self.results_tab,
            'graphs': self.graphs,
        }

        self.tabs = PersistentTabWidget('calibration_tabs', tabs=tabs)

        with CVBoxLayout(self) as layout:
            with layout.hbox():
                layout.add(self.progress)
            layout.add(self.tabs, 1)

    def close(self):
        if self.setup.stop.isEnabled():
            self.stop_worker()
        self._thread.terminate()
        return True

    def start_worker(self):
        plan = self.setup.get_plan()
        self.setup.status.clear()
        if plan['name'] == 'adc_probe':
            self.probe.start(plan, self.devices)
            if self.probe.running:
                self.worker_started(len(self.probe.points))
        else:
            self.worker.start(plan)

    def stop_worker(self):
        if self.probe.running:
            self.probe.stop()
        else:
            self.worker.stop()

    def device_removed(self, guid):
        if self.probe.running and guid in self.probe.guids:
            self.probe.stop('Device disconnected; check PTT')

    def probe_finished(self, results):
        self.worker_stopped()
        self.results_tab.everything.setText(json.dumps(results, indent=4))
        self.results_tab.data.setText(json.dumps(results['data'], indent=4))
        self.results_tab.header.setPlainText(summarize(results))

    def worker_started(self, steps):
        self.progress.setMaximum(steps)
        self.progress.setValue(0)
        self.setup.start.setEnabled(False)
        self.setup.stop.setEnabled(True)

    def worker_stopped(self):
        self.progress.setValue(0)
        self.setup.start.setEnabled(True)
        self.setup.stop.setEnabled(False)

    def worker_finished(self, results):
        if len(results) == 0 or len(results['data']) == 0:
            return

        self.results_tab.display_results(results)
        self.graphs.set_data(results['data'])

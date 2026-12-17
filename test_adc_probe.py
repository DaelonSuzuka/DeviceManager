"""uv run python test_adc_probe.py — no serial hardware or RF."""
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parent / 'src'))
from qtstrap import QApplication
from plugins.apps.calibration import adc_probe
from plugins.devices.calibration_target import CalibrationTarget
from plugins.devices.alpha4510A import Alpha4510A
from plugins.kenwood_ts480.kenwoodTS480 import TS480

app = QApplication.instance() or QApplication(['test', '-platform', 'offscreen'])
PLAN = json.loads(Path('plans/adc_probe.json').read_text())
IDLE = dict.fromkeys(adc_probe.LIMITS, 0)
FRAME = dict(IDLE, stock=73280, f1=73280, f2=70400, end=73280, gain4=32)


class ProbeTest(unittest.TestCase):
    def setUp(self):
        self.rig = [CalibrationTarget(port='DummyPort'), Alpha4510A(port='DummyPort'), TS480(port='DummyPort'),
                    SimpleNamespace(profile_name='DTS-6', set_antenna=Mock())]
        self.target, self.meter, self.radio, self.switch = self.rig
        self.target._handshake_response = {'product_name': 'AT-600ProII'}
        for d in self.rig:
            d.guid = d.profile_name
        self.probe = adc_probe.AdcProbe()
        self.now = 1.0
        clock = patch.object(adc_probe, 'monotonic', lambda: self.now)
        clock.start()
        self.addCleanup(clock.stop)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.object(adc_probe, 'Path', return_value=Path(tmp.name)):
            self.probe.start(PLAN, {d.guid: d for d in self.rig})
        self.addCleanup(self.probe.stop)
        self.assertNotIn('TX0;', self.commands)

    @property
    def commands(self):
        return list(self.radio.queue.queue)

    def reply(self, data):
        request = json.loads(self.target.queue.get_nowait())
        self.assertEqual(request['request'], 'adc_probe')
        self.target.receive(json.dumps({'adc32': data}))  # no message_id

    def advance(self, seconds):
        self.now += seconds
        self.probe.tick()

    def test_sweep(self):
        self.reply(IDLE)
        self.switch.set_antenna.assert_called_once_with(1)
        for p in PLAN['powers']:
            self.assertEqual(self.commands[-1], 'TX0;')
            self.advance(.36)
            for i in range(24):
                self.meter.receive(f'$APW,{p},0.2,1.1,22,14000,*FF')
                self.reply(dict(FRAME, f1=FRAME['f1'] + i))
                self.advance(.05)
        self.assertEqual([s for s in self.commands if s in ('TX0;', 'RX;')], ['TX0;', 'RX;'] * 8)
        self.assertEqual([s for s in self.commands if s.startswith('PC') and len(s)>3], ['PC'+p+';' for p in PLAN['powers']])
        result = json.loads(self.probe.path.read_text())
        self.assertEqual(result['status'], 'Complete')
        summary = adc_probe.summarize(result)
        self.assertEqual(summary.count('+90.4 +/- 0.2'), 8)
        self.assertEqual(summary.count('F2 on 4x: 100.0%'), 8)
        self.assertEqual([row['power'] for row in result['data']], PLAN['powers'])
        for row in result['data']:
            self.assertEqual(row['raw']['m_fwd_raw'], [int(row['power'])] * 10)
            self.assertEqual([r['f1'] for r in row['adc32']], list(range(73280,73304)))

    def test_no_firmware(self):
        self.advance(.8)
        self.reply(IDLE)
        self.assertFalse(self.probe.running)
        self.assertNotIn('TX0;', self.commands)

    def test_missing_reply(self):
        self.reply(IDLE)
        self.advance(.4)
        self.advance(.8)
        self.reply(FRAME)
        self.assertEqual(self.commands[-1], 'RX;')
        self.assertFalse(self.probe.running)

    def test_no_meter(self):
        self.reply(IDLE)
        self.advance(.36)
        while self.probe.running and self.now < 5:
            self.reply(FRAME)
            self.advance(.05)
        self.assertEqual(self.commands[-1], 'RX;')
        self.assertIn('timeout', self.probe.result['status'])
        self.assertGreater(len(self.probe.result['partial']['adc32']), 24)
        self.assertEqual(self.probe.result['data'], [])

    def test_stale_meter(self):
        self.reply(IDLE)
        self.advance(.36)
        for _ in range(10):
            self.meter.receive('$APW,100,0.2,1.1,22,14000,*FF')
        for _ in range(24):
            self.reply(FRAME)
            self.advance(.05)
        self.advance(2)
        self.assertEqual(self.commands[-1], 'RX;')
        self.assertEqual(self.probe.result['data'], [])

    def test_already_on(self):
        self.reply(FRAME)
        self.assertFalse(self.probe.running)
        self.assertNotIn('TX0;', self.commands)
        self.switch.set_antenna.assert_not_called()

    def test_stop(self):
        self.reply(IDLE)
        self.probe.stop()
        self.advance(3)
        self.assertEqual(self.commands[-1], 'RX;')
        self.assertFalse(self.probe.timer.isActive())

    def test_bad_frame(self):
        self.reply(IDLE)
        self.advance(.36)
        self.reply({'stock':0})
        self.assertEqual(self.commands[-1], 'RX;')
        self.assertFalse(self.probe.running)


class TabTest(unittest.TestCase):
    def test_timer_and_disconnect(self):
        from plugins.apps.calibration.calibration_app import CalibrationApp
        from qtstrap import QEventLoop, QTimer

        tab = CalibrationApp()
        try:
            target = CalibrationTarget(port='DummyPort')
            target._handshake_response = {'product_name': 'AT-600ProII'}
            radio = TS480(port='DummyPort')
            for dev in [target, radio, Alpha4510A(port='DummyPort'),
                        SimpleNamespace(profile_name='DTS-6', set_antenna=Mock())]:
                dev.guid = dev.profile_name
                tab.on_device_added(dev)
            plans = tab.setup.plan_list
            plans.blockSignals(True)  # don't persist the test's choice
            plans.setCurrentRow(list(tab.setup.plans).index('adc_probe'))
            with TemporaryDirectory() as tmp, patch.object(adc_probe, 'Path', return_value=Path(tmp)):
                for disconnect in (False, True):
                    tab.setup.start.click()
                    self.assertTrue(tab.setup.stop.isEnabled())
                    target.receive(json.dumps({'adc32': IDLE}))
                    self.assertEqual(radio.queue.queue[-1], 'TX0;')
                    if disconnect:
                        tab.on_device_removed(target.guid)
                    else:
                        loop = QEventLoop()
                        tab.probe.finished.connect(loop.quit)
                        QTimer.singleShot(2000, loop.quit)
                        loop.exec()
                        self.assertIn('No ADC reply', tab.setup.status.text())
                    self.assertEqual([s for s in radio.queue.queue if s in ('TX0;', 'RX;')][-1], 'RX;')
                    self.assertTrue(tab.setup.start.isEnabled())
                    self.assertTrue(tab.probe.path.is_file())
        finally:
            tab.close()
            tab._thread.wait(2000)


if __name__ == '__main__':
    unittest.main()

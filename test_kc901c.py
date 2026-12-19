"""Run with the DeviceManager interpreter. Loopback TCP only; no instruments."""
import sys
import unittest
from pathlib import Path
from time import monotonic
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent / 'src'))
from qtpy.QtNetwork import QHostAddress, QTcpServer
from qtpy.QtTest import QTest
from qtpy.QtWidgets import QApplication

from bench_daemon import QUERIES
from plugins.devices.kc901c import KC901C, parse_s11, sweep_command

app = QApplication.instance() or QApplication(['test', '-platform', 'offscreen'])


class KC901Test(unittest.TestCase):
    def setUp(self):
        self.server = QTcpServer()
        self.assertTrue(self.server.listen(QHostAddress.LocalHost, 0))
        self.vna = KC901C('127.0.0.1', self.server.serverPort())
        self.addCleanup(self.server.close)
        self.addCleanup(self.vna.close)
        self.results, self.errors, self.ids = [], [], []
        self.vna.signals.sweep_received.connect(self.results.append)
        self.vna.signals.failed.connect(self.errors.append)
        self.vna.signals.acquired.connect(self.ids.append)

    def until(self, predicate):
        deadline = monotonic() + 2
        while not predicate():
            self.assertLess(monotonic(), deadline, (self.vna.state, self.errors))
            QTest.qWait(5)

    def expect(self, data):
        self.until(lambda: self.peer.bytesAvailable() >= len(data))
        self.assertEqual(bytes(self.peer.read(len(data))), data)

    def connect(self):
        QUERIES['KC901C+']['acquire'](self.vna)
        self.until(self.server.hasPendingConnections)
        self.peer = self.server.nextPendingConnection()
        self.expect(b'C')
        self.peer.write(b'$start,id\n$000018022036\n$end\n')
        self.expect(b'$s11,init\n')
        self.until(lambda: self.vna.state == 'ready')
        self.assertEqual(self.ids[-1], '000018022036')

    def released(self):
        self.expect(b'$s11,stop\n$local\n')
        self.until(lambda: self.vna.state == 'idle')

    def test_reacquire_and_fragmented_sweep(self):
        self.assertFalse(self.server.hasPendingConnections())
        with self.assertRaises(RuntimeError):
            self.vna.sweep(10000, 12000, 3)
        for n in (1, 2):
            self.connect()
            QUERIES['KC901C+']['sweep'](self.vna, 10000, 12000, 3)
            with self.assertRaises(RuntimeError):
                self.vna.sweep(10000, 12000, 3)
            self.expect(b'$s11,run,caloff,ri,2,ss,10000,12000\n')
            self.peer.write(b'$start,s11,ri\n$10000,-1.0e-')
            QTest.qWait(30)
            self.assertEqual(len(self.results), n - 1)
            self.peer.write(b'01,0.2\n$11000,1,0\n$12000,0,1\n$end\n')
            self.until(lambda: len(self.results) == n)
            self.assertEqual(self.results[-1], dict(serial='000018022036', calibration='caloff', s11=[[10000, -0.1, 0.2], [11000, 1, 0], [12000, 0, 1]]))
            QUERIES['KC901C+']['release'](self.vna)
            self.released()
        self.assertFalse(self.errors)

    def test_idle_release_and_shutdown(self):
        self.connect()
        self.assertEqual(self.vna.timer.interval(), 60000)
        self.vna.timer.start(30)
        self.released()
        self.connect()
        self.vna.close()
        self.released()
        self.assertFalse(self.errors)

    def test_partial_sweep_timeout(self):
        self.connect()
        self.vna.sweep(10000, 12000, 3)
        self.expect(b'$s11,run,caloff,ri,2,ss,10000,12000\n')
        self.peer.write(b'$start,s11,ri\n$10000,1,0\n')
        self.vna.timer.start(30)
        self.released()
        self.assertIn('Timeout', self.errors[0])
        self.assertFalse(self.results)

    def test_wrong_identity(self):
        self.vna.acquire()
        self.until(self.server.hasPendingConnections)
        self.peer = self.server.nextPendingConnection()
        self.expect(b'C')
        self.peer.write(b'$start,id\n$not-an-id\n$end\n')
        self.expect(b'$local\n')
        self.assertTrue(self.errors)
        self.assertFalse(self.ids)

    def test_reject_invalid_grids(self):
        for params in [(10000, 12000, 2), (10000, 9999, 3), (10000, 10001, 3), (10000, 12000, 11.0), (10000, 12000, 502)]:
            with self.assertRaises((TypeError, ValueError)):
                sweep_command(*params)
        for row in [b'$10001,0,nan', b'$10000,0,1', b'$10002,0,1', b'$10001,garbage']:
            with self.assertRaises(ValueError):
                parse_s11([b'$start,s11,ri', b'$10000,0,1', row, b'$10002,0,1'], 10000, 10002, 3)

    def test_desktop(self):
        from plugins.apps import apps
        from plugins.apps.vna import VnaApp
        self.assertIn(VnaApp, apps)
        with patch('plugins.apps.vna.QSettings') as settings:
            settings.return_value.value.side_effect = lambda key, default, **kw: default
            tab = VnaApp()
            self.addCleanup(tab.close)
            tab.host.setText('127.0.0.1')
            tab.port.setValue(self.server.serverPort())
            tab.acquire.click()
            self.until(self.server.hasPendingConnections)
            self.peer = self.server.nextPendingConnection()
            self.expect(b'C')
            self.peer.write(b'$start,id\n$0001\n$end\n')
            self.expect(b'$s11,init\n')
            self.until(tab.sweep.isEnabled)
            tab.sweep.click()
            self.expect(b'$s11,run,caloff,ri,10,ss,13950200,14050200\n')
            self.peer.write(b'$start,s11,ri\n' + b''.join(f'${f},0.5,-0.1\n'.encode() for f in range(13950200, 14050201, 10000)) + b'$end\n')
            self.until(lambda: tab.table.rowCount() == 11)
            self.assertEqual(tab.table.item(5, 0).text(), '14000200')
            self.assertEqual(tab.table.item(5, 2).text(), '-0.1')
            tab.release.click()
            self.expect(b'$s11,stop\n$local\n')
            self.until(tab.acquire.isEnabled)


if __name__ == '__main__':
    unittest.main()

"""Run instead of the GUI. Only the named ports are eligible for discovery."""
import argparse
import logging
import signal

from qtpy.QtCore import QCoreApplication, QSettings, QTimer

from codex import DeviceManager
from codex.daemon import EngineServer
from plugins.devices.alpha4510A import Alpha4510A
from plugins.devices.calibration_target import CalibrationTarget
from plugins.devices.dts6 import DTS6
from plugins.devices.kc901c import KC901C
from plugins.kenwood_ts480.kenwoodTS480 import TS480


# A successful call only queues a device query; watch the named signals for replies.
QUERIES = {
    KC901C.profile_name: {'acquire': KC901C.acquire, 'sweep': KC901C.sweep, 'release': KC901C.release},
    TS480.profile_name: {
        'check_status': TS480.check_status,
        'get_vfoA_frequency': TS480.get_vfoA_frequency,
        'get_power_level': TS480.get_power_level,
        'get_mode': TS480.get_mode,
    },
    DTS6.profile_name: {'get_antenna': DTS6.get_antenna},
    CalibrationTarget.profile_name: {
        'adc_probe': lambda target: target.send({'request': 'adc_probe'}),
        'rf': lambda target: target.send({'request': 'rf'}),
    },
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=43001, help='loopback WebSocket port')
    parser.add_argument('serial', nargs='+', help='serial ports to probe, e.g. /dev/ttyS2')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    app = QCoreApplication(['bench_daemon'])
    # Share the GUI's autodetection cache, not a second device configuration.
    app.setOrganizationName('DaelonCo')
    app.setApplicationName('DeviceManager')
    manager = DeviceManager(app, port_filter=lambda p: p.device in args.serial)
    manager.starting_devices = []
    server = EngineServer(manager, QUERIES, port=args.port)
    settings = QSettings()
    if host := settings.value('kc901c/host', ''):
        vna = KC901C(host, settings.value('kc901c/port', 901, type=int), app)
        server.add(vna)  # QTcpSocket drives this profile, not the serial scan loop.
        app.aboutToQuit.connect(vna.close)
    app.aboutToQuit.connect(server.close)
    app.aboutToQuit.connect(manager.close)
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: QTimer.singleShot(0, app.quit))
    print(f'Codex Engine ws://127.0.0.1:{server.server.serverPort()}', flush=True)
    return app.exec()


if __name__ == '__main__':
    raise SystemExit(main())

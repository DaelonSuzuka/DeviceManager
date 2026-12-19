"""uv run python test_discovery.py — cold imports, no hardware."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'src'))
from qtstrap import QApplication, QWidget
from codex import DeviceManager

app = QApplication.instance() or QApplication(['test', '-platform', 'offscreen'])


class IWasJustPassingThroughApp(QWidget):
    pass


class DiscoveryTest(unittest.TestCase):
    def test_device_import_registers_profiles_without_reexporting_classes(self):
        import plugins.devices as devices

        self.assertEqual(DeviceManager.profiles()['Alpha4510A'].__module__, 'plugins.devices.alpha4510A')
        self.assertFalse(hasattr(devices, 'Alpha4510A'))

    def test_only_plugin_apps_become_tabs(self):
        from plugins.apps import apps
        from plugins.apps.servitor import ServitorApp
        from plugins.apps.calibration.calibration_app import CalibrationApp

        self.assertIs(apps[0], ServitorApp)
        self.assertIn(CalibrationApp, apps)
        self.assertNotIn(IWasJustPassingThroughApp, apps)
        self.assertEqual(len(apps), len(set(apps)))


if __name__ == '__main__':
    unittest.main()

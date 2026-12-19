import json
from codex import JudiStandardMixin, SerialDevice
from qtstrap import *


class Signals(QObject):
    rf_received = Signal(dict)
    adc_received = Signal(dict)
    handshake_received = Signal(dict)

    @property
    def message_tree(self):
        return {'update': {'rf': self.rf_received.emit}, 'adc32': self.adc_received.emit}


targets = [
    'AT-200ProII',
    'AT-600ProII',
    'AT-1000ProII',
]


def check_if_target(raw_msg: str):
    # print(f'testing target: {raw_msg}')

    try:
        message = json.loads(raw_msg)
        name = message['update']['device_info']['product_name']
        # print(f'got name: {name}')
    except Exception as e:
        # print('didn\'t get name', e)
        return ''

    if name in targets:
        return 'CalibrationTarget'
    return ''


class CalibrationTarget(JudiStandardMixin, SerialDevice):
    profile_name = 'CalibrationTarget'

    autodetect = {
        'bauds': [1000000],
        'checker': check_if_target,
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.signals = Signals()
        self.message_tree.merge(self.signals.message_tree)
        self.message_tree.merge(self.common_message_tree)

    def enable_rf_updates(self):
        # FIXME(ari): AT-200ProIIv2 currently answers individual 'rf' requests
        # but ignores 'enable_updates'. The keyed calibration worker waits for a stream.
        self.send({ "request": "enable_updates" })
        
    def disable_rf_updates(self):
        self.send({ "request": "disable_updates" })

    @property
    def description(self):
        return {
            'profile_name': self.profile_name,
            'guid': self.guid,
            'port': self.port,
            'title': self.title,
            'product_name': self._handshake_response['product_name'],
            'serial_number': self.guid,
            # 'firmware_version': self.firmware_version,
            # 'protocol_version': self.protocol_version,
        }

"""One outstanding JUDI request: the development firmware can omit message_id."""
import json
from datetime import datetime
from pathlib import Path
from time import monotonic

from qtstrap import QObject, QTimer, Signal

from .worker import DataQueue


SUMS = 'stock rev f1 f2 r1 r2 switched same solo vdd slow end'.split()
LIMITS = {k: 32 * (4095 if k in ('switched', 'same', 'solo', 'vdd') else 5000) for k in SUMS}
LIMITS.update(gain4=32, rail=32, acq=255)
METER = dict(m_fwd='forward', m_rev='reverse', m_swr='swr', m_freq='frequency', m_temp='temperature')


def summarize(result):
    from statistics import mean, pstdev

    lines = [result['status'], 'mV: mean +/- SD across paired bursts']
    for point in result['data']:
        samples = point['adc32']
        lines.append(f"\n{point['power']} W set, {point['m_fwd']:.1f} W measured, n={len(samples)}")
        for a, b in [('f1', 'f2'), ('switched', 'same'), ('same', 'solo'), ('slow', 'stock'), ('end', 'stock')]:
            delta = [(s[a] - s[b]) / 32 for s in samples]
            lines.append(f'{a}-{b:<6} {mean(delta):+.1f} +/- {pstdev(delta):.1f}')
        lines.append(f"F2 on 4x: {mean(s['gain4'] for s in samples)/32:.1%}; rail hits: {sum(s['rail'] for s in samples)}")
    return '\n'.join(lines)


class AdcProbe(QObject):
    updated = Signal(int)
    finished = Signal(dict)
    status = Signal(str)

    def __init__(self):
        super().__init__()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.running = self.keyed = False
        self.reference = DataQueue(METER, stabilize={'m_fwd': 0.1, 'm_rev': 0.05})

    def start(self, plan, devices):
        if self.running:
            return
        if self.keyed:
            self.status.emit('Previous unkey failed; check PTT and restart')
            return
        rig = {}
        for profile in ('CalibrationTarget', 'Alpha4510A', 'TS-480', 'DTS-6'):
            matches = [d for d in devices.values() if d.profile_name == profile]
            if len(matches) != 1:
                self.status.emit(f'Need one {profile}; found {len(matches)}')
                return
            rig[profile] = matches[0]
        self.target, self.meter = rig['CalibrationTarget'], rig['Alpha4510A']
        self.radio, self.switch = rig['TS-480'], rig['DTS-6']
        self.guids = {d.guid for d in rig.values()}
        device = self.target.description
        if device['product_name'] != 'AT-600ProII':
            self.status.emit('ADC probe requires AT-600ProII')
            return
        self.points = [(f, p) for f in plan['freqs'] for p in plan['powers']]
        stamp = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        self.path = Path('results') / f'{stamp}_AT-600ProII_adc_probe.json'
        self.result = dict(device=device, plan=plan, data=[])
        self.target.signals.adc_received.connect(self.receive)
        self.meter.signals.update.connect(self.measure)
        self.running = True
        self.pending = False
        self.sample_at = monotonic()
        self.status.emit('Checking probe with RF off')
        self.timer.start(50)
        self.tick()

    def tick(self):
        if not self.running:
            return
        now = monotonic()
        if self.keyed and now >= self.deadline:
            self.stop('3 s point timeout: incomplete probe or unstable/missing Alpha')
        elif self.pending:
            if now >= self.reply_by:
                self.stop('No ADC reply; check bench firmware and JUDI')
        elif now >= self.sample_at:
            self.pending = True
            self.reply_by = now + 0.75
            try:
                self.target.send({'request': 'adc_probe'})
            except Exception as exc:
                self.stop(f'Probe send failed: {exc}')

    def measure(self, rf):
        if self.running and self.keyed and monotonic() >= self.sample_at:
            self.last_meter = monotonic()
            for name, key in METER.items():
                self.reference[name].append(rf[key])

    def receive(self, adc):
        if not self.running or not self.pending:
            return
        now = monotonic()
        if now >= self.reply_by or (self.keyed and now >= self.deadline):
            self.stop('Late ADC reply')
            return
        self.pending = False
        if any(type(adc.get(k)) is not int or not 0 <= adc[k] <= hi for k, hi in LIMITS.items()):
            self.stop('Invalid adc32 frame')
            return
        try:
            if not self.keyed:
                if adc['stock'] > 100 * 32 or adc['end'] > 100 * 32:
                    self.stop('Expected RF off before keying')
                    return
                self.result['preflight'] = adc
                self.switch.set_antenna(1)
                self.begin_point()
                return

            self.samples.append(adc)
            if len(self.samples) < 24 or not self.reference.is_ready():
                return
            if now - self.last_meter > 0.35 or min(self.reference['m_fwd']) <= 0:
                return
            self.unkey()
            point = self.reference.get_data()
            point.update(freq=self.freq, power=self.power, adc32=self.samples)
            self.result['data'].append(point)
            self.updated.emit(len(self.result['data']))
            if len(self.result['data']) == len(self.points):
                self.stop('Complete')
            else:
                self.begin_point()
        except Exception as exc:
            self.stop(f'Acquisition failed: {exc}')

    def begin_point(self):
        self.freq, self.power = self.points[len(self.result['data'])]
        self.samples = []
        self.reference.clear()
        self.radio.set_vfoA_frequency(int(self.freq))
        self.radio.set_power_level(int(self.power))
        self.status.emit(f'ADC probe: {self.power} W')
        self.keyed = True
        now = monotonic()
        self.sample_at = now + 0.35
        self.deadline = now + 3.0
        self.radio.key()

    def unkey(self):
        self.radio.unkey()
        self.keyed = False

    def stop(self, reason='Stopped'):
        if not self.running:
            return
        self.timer.stop()
        self.running = False
        if self.keyed:
            try:
                self.unkey()
            except Exception as exc:
                reason = f'CHECK PTT: unkey failed ({exc}); {reason}'
            self.result['partial'] = dict(freq=self.freq, power=self.power, adc32=self.samples)
        self.target.signals.adc_received.disconnect(self.receive)
        self.meter.signals.update.disconnect(self.measure)
        self.result['status'] = reason
        try:
            with self.path.open('x') as f:
                json.dump(self.result, f, indent=4)
        except OSError as exc:
            reason += f'; save failed: {exc}'
        self.status.emit(reason)
        self.finished.emit(self.result)

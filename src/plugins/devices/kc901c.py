"""KC901C+ Ethernet S11. Connecting takes the front panel away from the operator."""
import math

from qtpy.QtCore import QObject, QTimer, Signal
from qtpy.QtNetwork import QAbstractSocket, QTcpSocket


class KC901Signals(QObject):
    acquired = Signal(str)  # instrument ID, including leading zeros
    sweep_received = Signal(dict)
    released = Signal()
    failed = Signal(str)


def sweep_command(start_hz, stop_hz, points):
    if not all(type(n) is int for n in (start_hz, stop_hz, points)):
        raise TypeError('Expected integer Hz and point count')
    if not 9000 <= start_hz < stop_hz <= 2_000_000_000:
        raise ValueError('Expected increasing frequencies from 9 kHz to 2 GHz')
    # Our C+ counts intervals, not samples. A count of 1 can start continuous output.
    if not 3 <= points <= 501 or stop_hz - start_hz < points - 1:
        raise ValueError('Expected 3–501 points at least 1 Hz apart')
    return f'$s11,run,caloff,ri,{points - 1},ss,{start_hz},{stop_hz}\n'.encode('ascii')


def parse_s11(lines, start_hz, stop_hz, points):
    if len(lines) != points + 1 or lines[0] != b'$start,s11,ri':
        raise ValueError(f'Expected {points} S11 RI points, received {len(lines) - 1}: {lines[:1]!r}')
    trace = []
    for i, line in enumerate(lines[1:]):
        freq, re, im = line.removeprefix(b'$').split(b',')
        hz, real, imag = int(freq), float(re), float(im)
        expected = start_hz + (stop_hz - start_hz) * i / (points - 1)
        if hz not in (math.floor(expected), math.ceil(expected)) or (trace and hz <= trace[-1][0]):
            raise ValueError(f'Unexpected frequency at point {i}: {hz} Hz (expected {expected:g})')
        if not math.isfinite(real) or not math.isfinite(imag):
            raise ValueError(f'Invalid complex S11 at {hz} Hz')
        trace.append([hz, real, imag])
    return trace


class KC901C(QObject):
    profile_name = 'KC901C+'

    def __init__(self, host, port=901, parent=None):
        super().__init__(parent)
        self.host, self.tcp_port = host, port
        self.port = f'{host}:{port}'
        self.guid = f'{self.profile_name}@{self.port}'
        self.description = dict(profile_name=self.profile_name, guid=self.guid, port=self.port, title=self.guid)
        self.signals = KC901Signals(self)
        self.socket = QTcpSocket(self)
        self.socket.connected.connect(self._connected)
        self.socket.readyRead.connect(self._read)
        self.socket.errorOccurred.connect(self._socket_error)
        self.socket.disconnected.connect(self._disconnected)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._timeout)
        self.state = 'idle'
        self.serial = None
        self.lines = []

    def _enter(self, state, ms):
        self.state = state
        self.timer.start(ms)

    def acquire(self):
        if self.state != 'idle':
            raise RuntimeError(f'KC901C+ is {self.state}')
        self.lines.clear()
        self.serial = None
        self._enter('connecting', 4000)
        self.socket.connectToHost(self.host, self.tcp_port)

    def _connected(self):
        self._enter('identifying', 4000)
        self.socket.write(b'C')

    def sweep(self, start_hz, stop_hz, points=101):
        if self.state != 'ready':
            raise RuntimeError(f'Acquire and wait for readiness first (currently {self.state})')
        command = sweep_command(start_hz, stop_hz, points)
        self.grid = start_hz, stop_hz, points
        self._enter('sweeping', 15000)
        self.socket.write(command)

    def _read(self):
        if self.state in ('stopping', 'releasing', 'idle'):
            self.socket.readAll()
            return
        while self.socket.canReadLine():
            line = bytes(self.socket.readLine(256)).strip()
            if not line:
                continue
            if line == b'$end':
                lines, self.lines = self.lines, []
                try:
                    self._packet(lines)
                except ValueError as exc:
                    self._fail(str(exc))
                return
            if len(line) > 128 or len(self.lines) >= 502 or line.lower().startswith(b'$error'):
                self._fail(f'Unexpected VNA response: {line[:80]!r}')
                return
            self.lines.append(line)
        if self.socket.bytesAvailable() > 128:
            self._fail('Unterminated VNA response')

    def _packet(self, lines):
        if self.state == 'identifying':
            if len(lines) != 2 or lines[0] != b'$start,id' or not lines[1].startswith(b'$') or not lines[1][1:].isdigit():
                raise ValueError(f'Invalid KC901 identity: {lines[:2]!r}')
            self.serial = lines[1][1:].decode('ascii')
            self.socket.write(b'$s11,init\n')
            # INIT, STOP and LOCAL are silent on the C+. Give the mode change time.
            self._enter('initializing', 600)
        elif self.state == 'sweeping':
            trace = parse_s11(lines, *self.grid)
            self._enter('ready', 60000)
            self.signals.sweep_received.emit(dict(serial=self.serial, calibration='caloff', s11=trace))
        else:
            raise ValueError(f'Unexpected packet while {self.state}: {lines[:1]!r}')

    def _timeout(self):
        if self.state == 'initializing':
            self._enter('ready', 60000)
            self.signals.acquired.emit(self.serial)
        elif self.state == 'ready':
            self.release()  # abandoned client: don't leave the panel locked
        elif self.state == 'stopping':
            self._local()
        elif self.state == 'releasing':
            self.socket.abort()
        else:
            self._fail(f'Timeout while {self.state}')

    def release(self):
        if self.state in ('idle', 'stopping', 'releasing'):
            return
        if self.socket.state() != QAbstractSocket.ConnectedState:
            self.socket.abort()
            self._disconnected()
        elif self.serial is None:
            self._local()
        else:
            self._enter('stopping', 600)
            self.socket.write(b'$s11,stop\n')

    def _local(self):
        self._enter('releasing', 1500)
        self.socket.write(b'$local\n')
        self.socket.disconnectFromHost()

    def _disconnected(self):
        if self.state != 'idle':
            self.timer.stop()
            self.state = 'idle'
            self.signals.released.emit()

    def _socket_error(self, _error):
        if self.state != 'idle':
            self.signals.failed.emit(self.socket.errorString())
            self.socket.abort()
            self._disconnected()

    def _fail(self, message):
        self.signals.failed.emit(message)
        self.release()

    def close(self):
        # Application shutdown: the Qt event loop won't service another timer.
        self.release()
        if self.state == 'stopping':
            self._local()
        if self.socket.bytesToWrite():
            self.socket.waitForBytesWritten(500)
        self.socket.abort()

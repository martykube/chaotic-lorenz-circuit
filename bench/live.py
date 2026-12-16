#!/usr/bin/env python3
"""Live view of the circuit in a web browser: a software oscilloscope.

  live.py              the board on USB
  live.py --fake       a simulated board, no hardware needed

Then open http://localhost:8765. Display only: nothing is saved (use capture.py for data).
Only one program can use the board at a time, so stop this before running capture.py.
The same file serves both circuits; it uses whichever protocol module sits next to it.
"""
import argparse, json, os, struct, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import numpy as np
try:
    import lorenzproto as proto; NAME = 'Chaotic Lorenz Circuit'; SETTINGS = 0
except ImportError:
    import jerkproto as proto; NAME = 'Chaotic Jerk Circuit'; SETTINGS = 8

KEEP = 50000                                    # frames kept (10 s at 5 kS/s)


class Reader(threading.Thread):
    """Streams from the board into a ring buffer. Columns: X, Y, Z in volts (Y = -YM)."""
    def __init__(self, dev, fs, pace):
        super().__init__(daemon=True)
        self.dev, self.fs, self.pace = dev, float(fs), pace
        self.buf = np.zeros((KEEP, 3), np.float32); self.n = 0
        self.sel, self.missing, self.error, self.todo, self.lock = -1, 0, '', [], threading.Lock()

    def run(self):
        try:
            p = proto.Parser(); self.dev.write('STOP'); self.dev.write(f'RATE {int(self.fs)}'); self.dev.write('RUN')
            expect, t0, last = 0, None, time.time()
            while True:
                while self.todo: self.dev.write(self.todo.pop(0))
                for pk in p.feed(self.dev.read()):
                    if pk['type'] == 'T':
                        st = proto.parse_state(pk['text'])
                        if 'fs' in st: self.fs = float(st['fs'])
                        if 'sel' in st: self.sel = int(st['sel'])
                        if pk['text'].startswith('ERR'): self.error = pk['text']
                    if pk['type'] != 'D': continue
                    last = time.time(); t0 = t0 or last
                    v = proto.codes_to_volts(pk['frames']) * (1, -1, 1)
                    with self.lock:
                        self.missing += max(0, pk['first'] - expect); expect = pk['first'] + len(v)
                        self.buf[(self.n + np.arange(len(v))) % KEEP] = v; self.n += len(v)
                    if self.pace: time.sleep(max(0, self.n / self.fs - (last - t0)))    # the simulated board runs too fast
                self.error = 'No data from the board' if time.time() - last > 2 else ''
        except Exception as e:
            self.error = f'Connection lost: {e}'

    def since(self, i):
        with self.lock:
            i = min(max(i, self.n - KEEP + 1000, 0), self.n)
            return i, self.n, self.buf[np.arange(i, self.n) % KEEP].tobytes()


def handler(reader):
    page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'live.html'), encoding='utf-8').read()
    page = page.replace('__CONFIG__', json.dumps(dict(name=NAME, settings=SETTINGS))).encode()

    class H(BaseHTTPRequestHandler):
        def reply(self, body, kind, code=200):
            self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)

        def do_GET(self):
            if self.path == '/': self.reply(page, 'text/html; charset=utf-8')
            elif self.path.startswith('/data/') and self.path[6:].isdigit():
                i, n, raw = reader.since(int(self.path[6:]))
                note = json.dumps(dict(fs=reader.fs, sel=reader.sel, missing=int(reader.missing), error=reader.error)).encode().ljust(256)
                self.reply(struct.pack('<dd', i, n) + note + raw, 'application/octet-stream')
            else: self.reply(b'not found', 'text/plain', 404)

        def do_POST(self):                      # the jerk circuit's setting switch, nothing else
            s = self.path.removeprefix('/setting/')
            if self.headers.get('X-Live') == '1' and s.isdigit() and int(s) < SETTINGS:
                reader.todo += [f'SEL {int(s)}', 'STATE']; self.reply(b'ok', 'text/plain')
            else: self.reply(b'no', 'text/plain', 400)

        def log_message(self, *a): pass
    return H


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--fake', action='store_true'); ap.add_argument('--port', help='serial port')
    ap.add_argument('--fs', type=int, default=5000); ap.add_argument('--http', type=int, default=8765)
    a = ap.parse_args()
    r = Reader(proto.FakeDevice() if a.fake else proto.Device(a.port), a.fs, a.fake and SETTINGS == 0); r.start()
    server = ThreadingHTTPServer(('127.0.0.1', a.http), handler(r))
    print(f'{NAME}{" (simulated)" if a.fake else ""}: open http://localhost:{a.http}   Ctrl+C to stop', flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        try: r.dev.write('STOP'); r.dev.close()
        except Exception: pass

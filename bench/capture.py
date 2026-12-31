#!/usr/bin/env python3
"""Bench capture for the Chaotic Lorenz Circuit.

  capture.py id                        board state
  capture.py cal  --board 3            calibration: 120 releases of each signal (~1 min)
  capture.py run  --board 3            5 chaotic runs of 62 s at 5 kS/s
  capture.py session --board 3         calibration, 5 runs, calibration again (a drift check; ~8 min)
  add --fake to any of these to run the real firmware code on a simulated board.

One .npz per run in data/bench/board<N>/: codes (n x 3 uint16: X, YM, Z), events, and a JSON 'meta'.
File names start with the UTC time the RUN or CAL command was sent (YYYYmmdd-HHMMSSZ); meta 'started' is that
time and 'saved' when the file was written (before 2026-12-31 the name and 'started' were the save time, local).
Then: fit_cal.py data/bench/board3/*-cal-*.npz
"""
import argparse, datetime, json, os, platform, sys, time
import numpy as np
import roomsensor
from lorenzproto import Device, FakeDevice, Parser, codes_to_volts, parse_state

HERE = os.path.dirname(os.path.abspath(__file__))


class Board:
    def __init__(self, fake=False, port=None, seed=0):
        self.dev = FakeDevice(seed) if fake else Device(port)
        self.p = Parser()
        self.pending = []

    def packets(self, timeout=0.2):
        if self.pending:
            got, self.pending = self.pending, []
            return got
        t = time.time() + timeout
        while time.time() < t:
            got = self.p.feed(self.dev.read())
            if got: return got
        return []

    def ask(self, line, want='STATE', timeout=2.0):
        """Send a command; return the first text reply starting with `want` (events are kept)."""
        self.dev.write(line)
        t = time.time() + timeout
        skipped = []
        while time.time() < t:
            got = self.packets()
            for i, pk in enumerate(got):
                if pk['type'] == 'T' and pk['text'].startswith('ERR'): raise RuntimeError(pk['text'])
                if pk['type'] == 'T' and pk['text'].startswith(want):
                    self.pending = got[i + 1:] + self.pending   # keep what came after the reply
                    return pk['text']
                skipped.append(pk)   # replies to earlier switch commands: not needed outside a run
        raise TimeoutError(f'no {want} reply to {line!r}')

    def set(self, **kw):
        for k, v in kw.items():
            self.dev.write(f'{k.upper()} {int(v)}')

    def record(self, command, seconds):
        """Send RUN or CAL and collect everything until the board says DONE."""
        started = datetime.datetime.now().astimezone()
        st = parse_state(self.ask(command))
        st['started'] = started
        chunks, firsts, events, flags, done = [], [], [], 0, False
        deadline = time.time() + seconds * 1.2 + 10
        while not done:
            if time.time() > deadline: self.dev.write('STOP'); raise TimeoutError('run did not finish')
            for pk in self.packets(0.05):
                if pk['type'] == 'D':
                    chunks.append(pk['frames']); firsts.append(pk['first']); flags |= pk['flags']
                elif pk['type'] == 'E':
                    events.append(pk); flags |= pk['flags']
                elif pk['type'] == 'T' and pk['text'].startswith('DONE'):
                    done = True; st['done'] = pk['text']; flags |= pk['flags']
        nframes = int(parse_state(st['done'])['frames'])
        codes = np.full((nframes, 3), 0, np.uint16)
        have = np.zeros(nframes, bool)
        for f, c in zip(firsts, chunks):
            n = min(len(c), nframes - f)
            codes[f:f + n] = c[:n]; have[f:f + n] = True
        ev = np.array([(e['raw'] / e['raw_per_frame'], e['pins'], ord(e['code'])) for e in events if e['streaming']],
                      dtype=[('frame', 'f8'), ('pins', 'u1'), ('code', 'u1')])
        return codes, have, ev, st, flags

    def close(self): self.dev.close()


def room(args):
    """Room temperature + humidity at the end of the record (SHT45, roomsensor.py); --temp overrides by hand."""
    if args.temp is not None:
        return dict(room_temp_C=args.temp, room_rh_pct=None, room_sensor='manual (--temp)')
    return roomsensor.read(fake=args.fake)


def save(outdir, kind, codes, have, ev, st, flags, args, extra):
    os.makedirs(outdir, exist_ok=True)
    now = datetime.datetime.now().astimezone()
    start = st.get('started') or now   # when RUN/CAL was sent
    meta = dict(kind=kind, board=args.board, board_uid=st.get('id'), fw=st.get('fw'), fs=float(st['fs']),
                D=int(st['D']), raw_rate=float(st['raw']), channels=['X', 'YM', 'Z'],
                channel_time_offset_s=[0.0, 1 / float(st['raw']), 2 / float(st['raw'])],
                volts='node V = (1.6957 - code/65536*3.3)/0.2 (nominal; ADC gain/offset not corrected)',
                missing_frames=int((~have).sum()), flags=flags, done=st.get('done'),
                started=start.isoformat(timespec='seconds'), saved=now.isoformat(timespec='seconds'), host=platform.node(),
                notes=args.notes, session=args.session, **room(args), **extra)
    name = f"{start.astimezone(datetime.timezone.utc):%Y%m%d-%H%M%S}Z-{kind}-r{extra['rep']}.npz"
    path = os.path.join(outdir, name)
    np.savez_compressed(path, codes=codes, have=have, events=ev, meta=json.dumps(meta))
    x = codes_to_volts(codes[have])
    print(f'  {name}: {len(codes)} frames, missing {meta["missing_frames"]}, '
          f'X {x[:, 0].min():+.2f}..{x[:, 0].max():+.2f} V', flush=True)
    return path


def do_cal(b, args, rep=0):
    """The firmware runs the whole sequence: run, freeze all three, release one; rotating X, YM, Z."""
    b.ask(f'RATE {args.fs}')
    n, (run, freeze, rel) = 3 * args.releases, args.cal_ms
    rec = b.record(f'CAL 3 {n} {run} {freeze} {rel}', n * (1.5 * run + freeze + rel) / 1e3)
    save(args.out, 'cal', *rec, args, dict(rep=rep, releases_per_channel=args.releases, run_freeze_release_ms=args.cal_ms))


def do_runs(b, args, reps):
    b.ask(f'RATE {args.fs}')
    b.set(hold=0)
    for r in range(reps):
        rec = b.record(f'RUN {int(args.secs * args.fs)}', args.secs)
        save(args.out, 'run', *rec, args, dict(rep=r, discard_s=2.0))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=['id', 'cal', 'run', 'session'])
    ap.add_argument('--board', type=int, help='the number written on the board (required except for id)')
    ap.add_argument('--reps', type=int)
    ap.add_argument('--secs', type=float, default=62.0)
    ap.add_argument('--fs', type=int, default=5000)
    ap.add_argument('--releases', type=int, default=120, help='per signal')
    ap.add_argument('--cal-ms', type=int, nargs=3, default=[60, 5, 80], metavar=('RUN', 'FREEZE', 'RELEASE'))
    ap.add_argument('--fake-seed', type=int, default=0)
    ap.add_argument('--temp', type=float, help='room temperature, C, typed by hand (overrides the SHT45 reading)')
    ap.add_argument('--notes', default='')
    ap.add_argument('--session', help='session id stored in every record (default for session: <circuit>-board<N>-<UTC start>)')
    ap.add_argument('--port'); ap.add_argument('--fake', action='store_true')
    ap.add_argument('--out')
    args = ap.parse_args()
    b = Board(args.fake, args.port, args.fake_seed)
    print(b.ask('STATE'))
    if args.what == 'id': return
    if args.board is None: sys.exit('--board N is required')
    args.out = args.out or os.path.join(HERE, '..', 'data', 'bench' + ('-fake' if args.fake else ''), f'board{args.board}')
    if args.what == 'session' and not args.session:
        args.session = f"lorenz-board{args.board}-{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%MZ}"
    if args.session: print('session', args.session)
    r = room(args)
    print(f"room sensor: {r['room_temp_C']} C, {r['room_rh_pct']} %RH ({r['room_sensor']})" if r['room_temp_C'] is not None
          else f"ROOM SENSOR: NONE ({r['room_sensor']}); records get room_temp_C = null", flush=True)
    t0 = time.time()
    if args.what in ('cal', 'session'): do_cal(b, args, 0)
    if args.what in ('run', 'session'): do_runs(b, args, args.reps or 5)
    if args.what == 'session': do_cal(b, args, 1)
    print(f'done in {(time.time() - t0) / 60:.1f} min -> {os.path.abspath(args.out)}')
    b.close()


if __name__ == '__main__':
    main()

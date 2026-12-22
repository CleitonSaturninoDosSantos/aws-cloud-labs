"""Local HTTP health checks for two already registered, healthy targets."""
from contextlib import contextmanager
from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread


@dataclass
class Health:
    healthy: bool = True
    streak: int = 0

    def observe(self, status):
        """Switch after two consecutive checks contradict the current state."""
        passed = status == 200
        self.streak = 0 if passed == self.healthy else self.streak + 1
        if self.streak == 2:
            self.healthy = passed
            self.streak = 0


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status = self.server.health_code if self.path == '/health' else 404
        self.send_response(status)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def log_message(self, *args):
        pass


@contextmanager
def target():
    with HTTPServer(('127.0.0.1', 0), Handler) as server:
        server.health_code = 200
        worker = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join()


def probe(server, path='/health'):
    connection = HTTPConnection('127.0.0.1', server.server_port, timeout=2)
    try:
        connection.request('GET', path)
        with connection.getresponse() as response:
            return response.status
    except (OSError, HTTPException):
        return None
    finally:
        connection.close()


def candidates(states):
    healthy = [name for name, state in states.items() if state.healthy]
    if not states:
        return 'empty', []
    if not healthy:
        return 'fail-open', list(states)
    return 'normal', healthy


def run():
    states = {'A': Health(), 'B': Health()}
    # Each tuple sets the response of each local endpoint for one round.
    schedule = [(200, 200), (200, 503), (200, 503), (503, 503),
                (503, 503), (200, 503), (200, 503), (200, 200), (200, 200)]
    with target() as a, target() as b:
        rows = []
        for i, (a.health_code, b.health_code) in enumerate(schedule, start=1):
            codes = probe(a), probe(b)
            for state, code in zip(states.values(), codes):
                state.observe(code)
            mode, names = candidates(states)
            rows.append((i, *codes, mode, ','.join(names)))
        return rows


if __name__ == '__main__':
    print('round\thttp_A\thttp_B\tmode\tcandidates')
    for row in run():
        print(*row, sep='\t')

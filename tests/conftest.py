import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
POE = ROOT / 'upstream/poe-world'
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
for p in (ROOT / 'offline', ROOT / 'experiments', POE, POE / 'OC_Atari', POE / 'openai-hf-interface'):
    sys.path.insert(0, str(p))


@pytest.fixture
def stub_server():
    """A local stand-in for the model server that records every request."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            seen.append(body)
            choice = lambda i: {'index': i, 'finish_reason': 'stop',
                                'message': {'role': 'assistant', 'content': f'reply {i}'}}
            out = json.dumps({'id': 'x', 'object': 'chat.completion', 'created': 0, 'model': body['model'],
                              'choices': [choice(i) for i in range(body.get('n') or 1)],
                              'usage': {'prompt_tokens': 7, 'completion_tokens': 2, 'total_tokens': 9}}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{server.server_port}/v1', seen
    server.shutdown()

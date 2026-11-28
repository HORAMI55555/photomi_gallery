#!/bin/bash
set -eu
cd "$(dirname "$0")"
exec python3 - <<'PY'
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
import webbrowser,threading
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory='docs'));url='http://127.0.0.1:'+str(server.server_port)+'/ja/'
print('PHOTOMI GALLERY  '+url+'   終了：Control + C',flush=True);threading.Timer(.4,lambda:webbrowser.open(url)).start()
try:server.serve_forever()
except KeyboardInterrupt:pass
finally:server.server_close()
PY

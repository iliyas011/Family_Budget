"""Mount Django Admin on the existing local BudgetTracker HTTP server."""
import os
from http.server import BaseHTTPRequestHandler
from wsgiref.simple_server import ServerHandler, WSGIRequestHandler


def build_admin(db_path):
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from django.core.wsgi import get_wsgi_application

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'budget_admin.settings')
    os.environ['BUDGET_DB'] = str(db_path.resolve())
    return StaticFilesHandler(get_wsgi_application())


def serve_admin(request):
    path = request.path.split('?', 1)[0]
    if request.server.admin_app is None or not (path == '/admin' or path.startswith(('/admin/', '/admin-assets/'))):
        return False
    if request.headers.get('Host') not in {
        f'localhost:{request.server.server_port}', f'127.0.0.1:{request.server.server_port}',
    }:
        request.send_error(404)
        return True
    environ = request.get_environ()
    environ['budget.auth'] = request.server.auth
    environ['budget.recovery'] = request.server.recovery
    handler = ServerHandler(request.rfile, request.wfile, request.get_stderr(), environ, multithread=True)
    handler.request_handler = request
    handler.run(request.server.admin_app)
    return True


class BudgetRequestHandler(WSGIRequestHandler):
    """Parse requests once, then dispatch the admin subtree as WSGI."""
    handle = BaseHTTPRequestHandler.handle

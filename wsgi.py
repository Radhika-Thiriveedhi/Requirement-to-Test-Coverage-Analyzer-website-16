"""Production WSGI application entrypoint for TestMap."""

from app import create_app

application = create_app()

import sys

from . import server

if "--demo" in sys.argv:
    from . import demo
    demo.start()
    server.PORT = 8771  # next to a real JobFinder, never instead of it
server.main(open_browser="--no-browser" not in sys.argv)

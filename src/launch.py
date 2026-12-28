"""Start the local demo with the same database as the Flask CLI."""
import webbrowser

from werkzeug.serving import make_server

from .app import create_app


def main():
    url = "http://127.0.0.1:5000/"
    with make_server("127.0.0.1", 5000, create_app(), threaded=True) as server:
        print(f"Open {url} in your browser. Press Ctrl+C to stop.")
        webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    main()

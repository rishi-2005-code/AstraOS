"""Opening a browser is opt-in and must follow a successful loopback bind."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
from server import main


class LauncherTests(unittest.TestCase):
    def run_server(self, *options):
        with tempfile.TemporaryDirectory() as folder, patch("server.handler"), \
                patch("server.os.umask"), patch("builtins.print"), \
                patch.object(sys, "argv", ["server", "--db", str(Path(folder) / "local.db"),
                                          "--port", "19984", *options]):
            main()

    @patch("server.Thread")
    @patch("server.ThreadingHTTPServer")
    def test_default_headless_and_explicit_browser(self, server, thread):
        self.run_server()
        thread.assert_not_called()
        self.run_server("--open")
        self.assertEqual(thread.call_args.kwargs["args"], ("http://127.0.0.1:19984",))
        thread.return_value.start.assert_called_once()
        self.assertEqual(server.return_value.server_close.call_count, 2)

    @patch("server.Thread")
    @patch("server.ThreadingHTTPServer", side_effect=OSError("busy"))
    def test_busy_port_does_not_open_another_service(self, server, thread):
        with self.assertRaises(SystemExit), patch("sys.stderr"):
            self.run_server("--open")
        thread.assert_not_called()

    @patch("server.ThreadingHTTPServer")
    @patch("server.Path.home", side_effect=RuntimeError("No home"))
    def test_service_user_honors_explicit_database_without_home(self, home, server):
        self.run_server()
        with tempfile.TemporaryDirectory() as folder, patch("server.handler"), \
                patch("server.os.umask"), patch("builtins.print"), \
                patch.dict("os.environ", {"ASTRA_DB": str(Path(folder) / "service.db")}), \
                patch.object(sys, "argv", ["server"]):
            main()
            self.assertTrue((Path(folder) / "service.db").is_file())
        home.assert_not_called()
        self.assertEqual(server.call_count, 2)

    @patch("server.Path.home", side_effect=RuntimeError("No home"))
    def test_service_user_without_home_gets_database_guidance(self, home):
        with patch("server.os.umask"), patch.object(sys, "argv", ["server"]), \
                patch.dict("os.environ", {"ASTRA_DB": ""}), patch("sys.stderr") as error:
            with self.assertRaises(SystemExit):
                main()
            self.assertIn("--db or ASTRA_DB", str(error.write.call_args_list))

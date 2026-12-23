"""Exercise the CLI against a private Linux SOCK_SEQPACKET server."""
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
import unittest


class IpcTimeout(unittest.TestCase):
    def test_reload_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            shutil.copytree(Path(__file__).resolve().parents[1] / "src", src)
            header = src / "ipc_client.h"
            header.write_text(header.read_text().replace("/tmp/epass_drm_app.sock", "./test.sock"))
            subprocess.run(["cc", "-Isrc", *src.glob("*.c"), "-o", "epassctl"], cwd=tmp, check=True)
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as server:
                server.bind(str(Path(tmp) / "test.sock"))
                server.listen(1)
                server.settimeout(3)
                for case in ("success", "closed", "silent", "success"):
                    with self.subTest(case=case), subprocess.Popen(
                        ["./epassctl", "app", "reload_list"], cwd=tmp
                    ) as client:
                        try:
                            conn, _ = server.accept()
                            with conn:
                                conn.settimeout(3)
                                self.assertTrue(conn.recv(64))
                                start = time.monotonic()
                                if case == "success":
                                    conn.send(bytes(4))
                                elif case == "closed":
                                    conn.close()
                                self.assertEqual(client.wait(timeout=3.5), 0 if case == "success" else 1)
                                if case == "silent":
                                    self.assertGreaterEqual(time.monotonic() - start, 1.75)
                        finally:
                            if client.poll() is None:
                                client.kill()


if __name__ == "__main__":
    unittest.main()

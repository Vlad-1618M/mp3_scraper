# ___ Network connectivity and quality tests:
# ___ Skip with: pytest -m "not network"

import time
import pytest
import requests

# ___ Endpoints (small, reliable):
CONNECT_URL = "https://httpbin.org/get"
DOWNLOAD_URL = "https://httpbin.org/bytes/10240"  # 10 KB
TIMEOUT = 10


def _human_speed(bytes_per_sec: float) -> str:
    """___ Format bytes/sec as human-readable (KB/s, MB/s)."""
    if bytes_per_sec >= 1_000_000:
        return f"{bytes_per_sec / 1_000_000:.2f} MB/s"
    if bytes_per_sec >= 1_000:
        return f"{bytes_per_sec / 1_000:.2f} KB/s"
    return f"{bytes_per_sec:.1f} B/s"


def _human_size(num_bytes: int) -> str:
    """___ Format bytes as human-readable."""
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"


@pytest.mark.network
class TestNetworkConnectivity:
    """___ Internet connection checks."""

    def test_internet_reachable(self):
        """___ Basic connectivity to a known endpoint."""
        r = requests.get(CONNECT_URL, timeout=TIMEOUT)
        assert r.status_code == 200

    def test_connection_latency(self):
        """___ Report round-trip latency in ms."""
        start = time.perf_counter()
        requests.get(CONNECT_URL, timeout=TIMEOUT)
        elapsed_ms = (time.perf_counter() - start) * 1000
        assert elapsed_ms < TIMEOUT * 1000
        # ___ Report for visibility (pytest -v shows docstrings):
        print(f"\n  Latency: {elapsed_ms:.0f} ms")


@pytest.mark.network
class TestDownloadSpeed:
    """___ Download speed measurement in human format."""

    def test_download_speed_report(self):
        """___ Download small file, report speed in KB/s or MB/s."""
        start = time.perf_counter()
        r = requests.get(DOWNLOAD_URL, timeout=TIMEOUT, stream=True)
        r.raise_for_status()
        data = r.content
        elapsed = time.perf_counter() - start
        assert elapsed > 0
        bytes_per_sec = len(data) / elapsed
        speed_str = _human_speed(bytes_per_sec)
        size_str = _human_size(len(data))
        assert bytes_per_sec > 0
        print(f"\n  Downloaded {size_str} in {elapsed:.2f}s → {speed_str}")


@pytest.mark.network
class TestRedirectsAndProxy:
    """___ Check for redirects, VPN, or proxy indicators."""

    def test_no_unexpected_redirects(self):
        """___ Report redirect chain; fail if redirected to unexpected domain."""
        r = requests.get(CONNECT_URL, timeout=TIMEOUT, allow_redirects=True)
        history = r.history
        final_url = r.url
        # ___ httpbin.org may redirect http→https; that's expected:
        if history:
            redirect_chain = " → ".join(h.url for h in history) + f" → {final_url}"
            print(f"\n  Redirect chain: {redirect_chain}")
            # ___ Fail if we ended up somewhere other than httpbin:
            assert "httpbin.org" in final_url, f"Unexpected final URL: {final_url}"
        assert r.status_code == 200

    def test_proxy_headers_report(self):
        """___ Report proxy-related headers if present (VPN/proxy indicator)."""
        r = requests.get("https://httpbin.org/headers", timeout=TIMEOUT)
        r.raise_for_status()
        headers = r.json().get("headers", {})
        proxy_headers = [
            k for k in headers
            if k.lower() in ("x-forwarded-for", "x-real-ip", "via", "x-forwarded-host", "x-forwarded-proto")
        ]
        if proxy_headers:
            print(f"\n  Proxy-related headers: {proxy_headers}")
            for h in proxy_headers:
                print(f"    {h}: {headers[h]}")
        # ___ No assert - just report; presence may indicate VPN/proxy

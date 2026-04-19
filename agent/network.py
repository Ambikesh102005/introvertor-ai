"""
Network Module - Network scanning, interface info, and connectivity tools.
"""

import socket
import subprocess
import re
from concurrent.futures import ThreadPoolExecutor, as_completed


def get_network_interfaces():
    """Get network interface information."""
    try:
        result = subprocess.run(
            ["ip", "-brief", "addr"], capture_output=True, text=True, timeout=10
        )
        interfaces = []
        for line in result.stdout.strip().split("\n"):
            if line.strip():
                parts = line.split()
                iface = {
                    "name": parts[0] if len(parts) > 0 else "N/A",
                    "state": parts[1] if len(parts) > 1 else "N/A",
                    "addresses": parts[2:] if len(parts) > 2 else [],
                }
                interfaces.append(iface)
        return interfaces
    except (subprocess.SubprocessError, FileNotFoundError):
        return [{"error": "Could not get interface info"}]


def get_public_ip():
    """Get public IP address using a DNS-based method."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(5)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return {"local_ip": ip}
    except (socket.error, OSError):
        return {"local_ip": "N/A"}


def get_open_connections():
    """Get active network connections."""
    try:
        result = subprocess.run(
            ["ss", "-tuln"], capture_output=True, text=True, timeout=10
        )
        connections = []
        lines = result.stdout.strip().split("\n")
        if len(lines) > 1:
            for line in lines[1:]:
                parts = line.split()
                if len(parts) >= 5:
                    connections.append({
                        "protocol": parts[0],
                        "state": parts[1],
                        "local_address": parts[4],
                    })
        return connections
    except (subprocess.SubprocessError, FileNotFoundError):
        return [{"error": "Could not get connections"}]


def get_listening_ports():
    """Get all listening ports on the system."""
    try:
        result = subprocess.run(
            ["ss", "-tlnp"], capture_output=True, text=True, timeout=10
        )
        ports = []
        lines = result.stdout.strip().split("\n")
        if len(lines) > 1:
            for line in lines[1:]:
                parts = line.split()
                if len(parts) >= 4:
                    local = parts[3]
                    # Extract port number
                    port_match = re.search(r":(\d+)$", local)
                    port = port_match.group(1) if port_match else local
                    ports.append({
                        "state": parts[0],
                        "local_address": local,
                        "port": port,
                    })
        return ports
    except (subprocess.SubprocessError, FileNotFoundError):
        return [{"error": "Could not get listening ports"}]


def _check_port(host, port, timeout=1):
    """Check if a single port is open on a host."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return port if result == 0 else None
    except (socket.error, OSError):
        return None


def port_scan(host, port_range=(1, 1024), max_workers=100):
    """
    Scan a host for open ports within a given range.
    Uses threading for faster scanning.
    """
    open_ports = []
    start, end = port_range

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(_check_port, host, port): port
            for port in range(start, end + 1)
        }
        for future in as_completed(futures):
            result = future.result()
            if result is not None:
                open_ports.append(result)

    open_ports.sort()
    return {"host": host, "scanned_range": f"{start}-{end}", "open_ports": open_ports}


def dns_lookup(domain):
    """Perform DNS lookup for a domain."""
    results = {}
    try:
        results["A"] = socket.gethostbyname(domain)
    except socket.gaierror:
        results["A"] = "N/A"

    try:
        _, _, addrs = socket.gethostbyname_ex(domain)
        results["all_ips"] = addrs
    except socket.gaierror:
        results["all_ips"] = []

    try:
        hostname, _, _ = socket.gethostbyaddr(results.get("A", domain))
        results["reverse_dns"] = hostname
    except (socket.herror, socket.gaierror):
        results["reverse_dns"] = "N/A"

    return {"domain": domain, "results": results}


def ping(host, count=4):
    """Ping a host and return results."""
    try:
        result = subprocess.run(
            ["ping", "-c", str(count), "-W", "2", host],
            capture_output=True, text=True, timeout=30
        )
        output = result.stdout.strip()
        # Parse summary line
        stats = {}
        for line in output.split("\n"):
            if "packets transmitted" in line:
                stats["summary"] = line.strip()
            if "rtt" in line or "round-trip" in line:
                stats["timing"] = line.strip()

        return {
            "host": host,
            "reachable": result.returncode == 0,
            "stats": stats,
            "output": output,
        }
    except subprocess.TimeoutExpired:
        return {"host": host, "reachable": False, "error": "Timeout"}
    except (subprocess.SubprocessError, FileNotFoundError):
        return {"host": host, "reachable": False, "error": "Ping not available"}


def traceroute(host):
    """Run traceroute to a host."""
    try:
        result = subprocess.run(
            ["traceroute", "-m", "15", "-w", "2", host],
            capture_output=True, text=True, timeout=60
        )
        return {"host": host, "output": result.stdout.strip()}
    except subprocess.TimeoutExpired:
        return {"host": host, "error": "Timeout"}
    except FileNotFoundError:
        # Try tracepath as fallback
        try:
            result = subprocess.run(
                ["tracepath", host],
                capture_output=True, text=True, timeout=60
            )
            return {"host": host, "output": result.stdout.strip()}
        except (subprocess.SubprocessError, FileNotFoundError):
            return {"host": host, "error": "traceroute/tracepath not available"}


def get_arp_table():
    """Get ARP table showing local network devices."""
    try:
        result = subprocess.run(
            ["arp", "-a"], capture_output=True, text=True, timeout=10
        )
        return {"arp_table": result.stdout.strip()}
    except (subprocess.SubprocessError, FileNotFoundError):
        try:
            result = subprocess.run(
                ["ip", "neigh"], capture_output=True, text=True, timeout=10
            )
            return {"arp_table": result.stdout.strip()}
        except (subprocess.SubprocessError, FileNotFoundError):
            return {"error": "Could not get ARP table"}


def get_routing_table():
    """Get system routing table."""
    try:
        result = subprocess.run(
            ["ip", "route"], capture_output=True, text=True, timeout=10
        )
        return {"routing_table": result.stdout.strip()}
    except (subprocess.SubprocessError, FileNotFoundError):
        return {"error": "Could not get routing table"}

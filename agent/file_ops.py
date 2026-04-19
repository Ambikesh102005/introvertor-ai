"""
File Operations Module - File search, management, and analysis tools.
"""

import os
import stat
import hashlib
import shutil
import subprocess
import fnmatch
from datetime import datetime


def search_files(directory, pattern="*", recursive=True):
    """Search for files matching a pattern in a directory."""
    matches = []
    if recursive:
        for root, dirs, files in os.walk(directory):
            for filename in fnmatch.filter(files, pattern):
                filepath = os.path.join(root, filename)
                matches.append(filepath)
    else:
        if os.path.isdir(directory):
            for filename in fnmatch.filter(os.listdir(directory), pattern):
                filepath = os.path.join(directory, filename)
                if os.path.isfile(filepath):
                    matches.append(filepath)
    return {"directory": directory, "pattern": pattern, "matches": matches[:500]}


def search_content(directory, text, file_pattern="*", max_results=100):
    """Search for text content inside files (like grep)."""
    results = []
    count = 0
    for root, dirs, files in os.walk(directory):
        for filename in fnmatch.filter(files, file_pattern):
            if count >= max_results:
                break
            filepath = os.path.join(root, filename)
            try:
                with open(filepath, "r", errors="ignore") as f:
                    for line_num, line in enumerate(f, 1):
                        if text in line:
                            results.append({
                                "file": filepath,
                                "line": line_num,
                                "content": line.strip()[:200],
                            })
                            count += 1
                            if count >= max_results:
                                break
            except (PermissionError, IsADirectoryError, OSError):
                continue
    return {"search_text": text, "results": results}


def get_file_info(filepath):
    """Get detailed information about a file."""
    try:
        st = os.stat(filepath)
        info = {
            "path": os.path.abspath(filepath),
            "name": os.path.basename(filepath),
            "size_bytes": st.st_size,
            "size_human": _human_size(st.st_size),
            "permissions": stat.filemode(st.st_mode),
            "owner_uid": st.st_uid,
            "group_gid": st.st_gid,
            "created": datetime.fromtimestamp(st.st_ctime).isoformat(),
            "modified": datetime.fromtimestamp(st.st_mtime).isoformat(),
            "accessed": datetime.fromtimestamp(st.st_atime).isoformat(),
            "is_file": os.path.isfile(filepath),
            "is_dir": os.path.isdir(filepath),
            "is_symlink": os.path.islink(filepath),
        }
        if os.path.islink(filepath):
            info["link_target"] = os.readlink(filepath)
        return info
    except (OSError, FileNotFoundError) as e:
        return {"path": filepath, "error": str(e)}


def file_hash(filepath, algorithm="sha256"):
    """Calculate hash of a file."""
    algorithms = {
        "md5": hashlib.md5,
        "sha1": hashlib.sha1,
        "sha256": hashlib.sha256,
        "sha512": hashlib.sha512,
    }
    if algorithm not in algorithms:
        return {"error": f"Unsupported algorithm: {algorithm}"}

    try:
        h = algorithms[algorithm]()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return {"file": filepath, "algorithm": algorithm, "hash": h.hexdigest()}
    except (OSError, FileNotFoundError) as e:
        return {"file": filepath, "error": str(e)}


def list_directory(path, show_hidden=False, sort_by="name"):
    """List directory contents with details."""
    try:
        entries = []
        for name in os.listdir(path):
            if not show_hidden and name.startswith("."):
                continue
            full_path = os.path.join(path, name)
            try:
                st = os.stat(full_path)
                entries.append({
                    "name": name,
                    "type": "dir" if os.path.isdir(full_path) else "file",
                    "size": _human_size(st.st_size),
                    "permissions": stat.filemode(st.st_mode),
                    "modified": datetime.fromtimestamp(st.st_mtime).strftime(
                        "%Y-%m-%d %H:%M"
                    ),
                })
            except OSError:
                entries.append({"name": name, "type": "unknown", "error": "stat failed"})

        if sort_by == "size":
            entries.sort(key=lambda x: x.get("size", ""), reverse=True)
        elif sort_by == "modified":
            entries.sort(key=lambda x: x.get("modified", ""), reverse=True)
        else:
            entries.sort(key=lambda x: x.get("name", ""))

        return {"path": path, "entries": entries, "count": len(entries)}
    except (OSError, FileNotFoundError) as e:
        return {"path": path, "error": str(e)}


def read_file(filepath, lines=None):
    """Read a file's contents. Optionally limit to first N lines."""
    try:
        with open(filepath, "r", errors="replace") as f:
            if lines:
                content = "".join(f.readline() for _ in range(lines))
            else:
                content = f.read(1_000_000)  # 1MB max
        return {"file": filepath, "content": content}
    except (OSError, FileNotFoundError) as e:
        return {"file": filepath, "error": str(e)}


def write_file(filepath, content, append=False):
    """Write or append content to a file."""
    try:
        mode = "a" if append else "w"
        with open(filepath, mode) as f:
            f.write(content)
        return {"file": filepath, "action": "append" if append else "write", "success": True}
    except OSError as e:
        return {"file": filepath, "error": str(e)}


def copy_file(src, dst):
    """Copy a file or directory."""
    try:
        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
        return {"source": src, "destination": dst, "success": True}
    except OSError as e:
        return {"error": str(e)}


def move_file(src, dst):
    """Move/rename a file or directory."""
    try:
        shutil.move(src, dst)
        return {"source": src, "destination": dst, "success": True}
    except OSError as e:
        return {"error": str(e)}


def delete_file(path, force=False):
    """Delete a file or directory."""
    try:
        if os.path.isdir(path):
            if force:
                shutil.rmtree(path)
            else:
                os.rmdir(path)
        else:
            os.remove(path)
        return {"path": path, "deleted": True}
    except OSError as e:
        return {"path": path, "error": str(e)}


def find_large_files(directory, min_size_mb=100, limit=20):
    """Find large files in a directory tree."""
    large_files = []
    min_bytes = min_size_mb * 1024 * 1024
    for root, dirs, files in os.walk(directory):
        for name in files:
            filepath = os.path.join(root, name)
            try:
                size = os.path.getsize(filepath)
                if size >= min_bytes:
                    large_files.append({
                        "path": filepath,
                        "size": _human_size(size),
                        "size_bytes": size,
                    })
            except OSError:
                continue
    large_files.sort(key=lambda x: x["size_bytes"], reverse=True)
    return {"directory": directory, "min_size_mb": min_size_mb, "files": large_files[:limit]}


def find_suid_files(directory="/"):
    """Find files with SUID/SGID bits set (security audit)."""
    try:
        result = subprocess.run(
            ["find", directory, "-perm", "-4000", "-type", "f"],
            capture_output=True, text=True, timeout=30
        )
        suid = [f.strip() for f in result.stdout.strip().split("\n") if f.strip()]

        result2 = subprocess.run(
            ["find", directory, "-perm", "-2000", "-type", "f"],
            capture_output=True, text=True, timeout=30
        )
        sgid = [f.strip() for f in result2.stdout.strip().split("\n") if f.strip()]

        return {"suid_files": suid[:100], "sgid_files": sgid[:100]}
    except (subprocess.SubprocessError, subprocess.TimeoutExpired):
        return {"error": "Search timed out or failed"}


def _human_size(size_bytes):
    """Convert bytes to human-readable format."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"

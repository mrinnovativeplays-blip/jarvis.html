"""File management module - list, move, find, create, rename, delete, zip files."""

from __future__ import annotations

import fnmatch
import os
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any


class FileManagerModule:
    """Manages file operations: list, move, find, create, rename, delete, zip."""

    KNOWN_FOLDERS: dict[str, str] = {
        "downloads": str(Path.home() / "Downloads"),
        "documents": str(Path.home() / "Documents"),
        "desktop": str(Path.home() / "Desktop"),
        "pictures": str(Path.home() / "Pictures"),
        "music": str(Path.home() / "Music"),
        "videos": str(Path.home() / "Videos"),
        "home": str(Path.home()),
    }

    def _resolve_path(self, path: str) -> str:
        """Resolve a path, supporting known folder names and ~."""
        cleaned = path.strip().strip("'\"")
        lower = cleaned.lower().rstrip("/").rstrip("\\")

        # Remove common prefixes
        for prefix in ["my ", "the "]:
            if lower.startswith(prefix):
                lower = lower[len(prefix):]
                cleaned = cleaned[len(prefix):]

        # Remove trailing "folder"
        if lower.endswith(" folder"):
            lower = lower[:-7]
            cleaned = cleaned[:len(cleaned) - 7]

        if lower in self.KNOWN_FOLDERS:
            return self.KNOWN_FOLDERS[lower]

        expanded = os.path.expanduser(cleaned)
        if os.path.isabs(expanded):
            return expanded

        return str(Path.home() / expanded)

    def list_dir(self, path: str) -> dict[str, Any]:
        """List contents of a directory."""
        resolved = self._resolve_path(path)
        if not os.path.exists(resolved):
            return {"success": False, "message": f"Path not found: {resolved}"}
        if not os.path.isdir(resolved):
            return {"success": False, "message": f"Not a directory: {resolved}"}

        entries: list[dict[str, Any]] = []
        try:
            for item in sorted(os.listdir(resolved)):
                full_path = os.path.join(resolved, item)
                stat = os.stat(full_path)
                entries.append({
                    "name": item,
                    "is_dir": os.path.isdir(full_path),
                    "size": stat.st_size,
                    "size_human": self._human_size(stat.st_size),
                    "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                })
        except PermissionError:
            return {"success": False, "message": f"Permission denied: {resolved}"}

        dirs = [e for e in entries if e["is_dir"]]
        files = [e for e in entries if not e["is_dir"]]
        summary = f"{len(dirs)} folders, {len(files)} files in {resolved}"
        return {"success": True, "message": summary, "data": {"path": resolved, "entries": entries}}

    def move_files(self, pattern: str, source: str, destination: str) -> dict[str, Any]:
        """Move files matching a pattern from source to destination."""
        src = self._resolve_path(source)
        dst = self._resolve_path(destination)

        if not os.path.isdir(src):
            return {"success": False, "message": f"Source directory not found: {src}"}

        os.makedirs(dst, exist_ok=True)

        # Build glob pattern
        glob_pattern = pattern.strip()
        if not any(c in glob_pattern for c in "*?."):
            glob_pattern = f"*.{glob_pattern.lstrip('.')}"

        moved: list[str] = []
        for item in os.listdir(src):
            if fnmatch.fnmatch(item.lower(), glob_pattern.lower()):
                src_path = os.path.join(src, item)
                dst_path = os.path.join(dst, item)
                if os.path.isfile(src_path):
                    shutil.move(src_path, dst_path)
                    moved.append(item)

        if moved:
            return {
                "success": True,
                "message": f"Moved {len(moved)} files from {src} to {dst}",
                "data": {"moved_files": moved},
            }
        return {"success": False, "message": f"No files matching '{pattern}' found in {src}"}

    def copy_file(self, source: str, destination: str) -> dict[str, Any]:
        """Copy a file or directory."""
        src = self._resolve_path(source)
        dst = self._resolve_path(destination)

        if not os.path.exists(src):
            return {"success": False, "message": f"Source not found: {src}"}

        try:
            if os.path.isdir(src):
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                os.makedirs(os.path.dirname(dst) if not os.path.isdir(dst) else dst, exist_ok=True)
                if os.path.isdir(dst):
                    dst = os.path.join(dst, os.path.basename(src))
                shutil.copy2(src, dst)
            return {"success": True, "message": f"Copied {src} to {dst}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to copy: {e}"}

    def find_files(self, pattern: str, location: str | None = None) -> dict[str, Any]:
        """Find files matching a pattern."""
        search_root = self._resolve_path(location) if location else str(Path.home())

        if not os.path.isdir(search_root):
            return {"success": False, "message": f"Search location not found: {search_root}"}

        # Check if searching by time
        results: list[dict[str, Any]] = []
        glob_pattern = pattern.strip()

        # Handle natural language like "pictures from last week"
        file_types = {
            "pictures": ["*.jpg", "*.jpeg", "*.png", "*.gif", "*.bmp", "*.webp", "*.svg"],
            "images": ["*.jpg", "*.jpeg", "*.png", "*.gif", "*.bmp", "*.webp", "*.svg"],
            "photos": ["*.jpg", "*.jpeg", "*.png", "*.gif", "*.bmp", "*.webp"],
            "documents": ["*.pdf", "*.doc", "*.docx", "*.txt", "*.odt", "*.rtf"],
            "pdfs": ["*.pdf"],
            "videos": ["*.mp4", "*.avi", "*.mkv", "*.mov", "*.wmv", "*.webm"],
            "music": ["*.mp3", "*.wav", "*.flac", "*.aac", "*.ogg", "*.wma"],
            "audio": ["*.mp3", "*.wav", "*.flac", "*.aac", "*.ogg", "*.wma"],
        }

        patterns_to_search: list[str] = []
        lower_pattern = glob_pattern.lower()

        for file_type, extensions in file_types.items():
            if file_type in lower_pattern:
                patterns_to_search = extensions
                break

        if not patterns_to_search:
            if "*" in glob_pattern or "." in glob_pattern:
                patterns_to_search = [glob_pattern]
            else:
                patterns_to_search = [f"*{glob_pattern}*"]

        max_results = 100
        count = 0
        for root, _dirs, files in os.walk(search_root):
            # Skip hidden directories
            if any(part.startswith(".") for part in Path(root).parts):
                continue
            for filename in files:
                if count >= max_results:
                    break
                for pat in patterns_to_search:
                    if fnmatch.fnmatch(filename.lower(), pat.lower()):
                        full_path = os.path.join(root, filename)
                        try:
                            stat = os.stat(full_path)
                            results.append({
                                "name": filename,
                                "path": full_path,
                                "size": self._human_size(stat.st_size),
                                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                            })
                            count += 1
                        except OSError:
                            pass
                        break
            if count >= max_results:
                break

        return {
            "success": True,
            "message": f"Found {len(results)} files matching '{pattern}'",
            "data": {"results": results},
        }

    def create_folder(self, name: str) -> dict[str, Any]:
        """Create a new folder."""
        path = self._resolve_path(name)
        if os.path.exists(path):
            return {"success": False, "message": f"Already exists: {path}"}
        try:
            os.makedirs(path)
            return {"success": True, "message": f"Created folder: {path}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to create folder: {e}"}

    def rename(self, old_name: str, new_name: str) -> dict[str, Any]:
        """Rename a file or folder."""
        old_path = self._resolve_path(old_name)
        if not os.path.exists(old_path):
            return {"success": False, "message": f"Not found: {old_path}"}

        new_path = os.path.join(os.path.dirname(old_path), new_name.strip())
        try:
            os.rename(old_path, new_path)
            return {"success": True, "message": f"Renamed '{old_name}' to '{new_name}'"}
        except Exception as e:
            return {"success": False, "message": f"Failed to rename: {e}"}

    def delete_file(self, path: str) -> dict[str, Any]:
        """Delete a file (requires confirmation via safety manager)."""
        resolved = self._resolve_path(path)
        if not os.path.exists(resolved):
            return {"success": False, "message": f"Not found: {resolved}"}

        return {
            "success": True,
            "message": f"Ready to delete: {resolved}. Awaiting confirmation.",
            "requires_confirmation": True,
            "confirmation_action": "delete_execute",
            "confirmation_data": {"path": resolved},
        }

    def delete_execute(self, path: str) -> dict[str, Any]:
        """Execute deletion after confirmation."""
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            return {"success": True, "message": f"Deleted: {path}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to delete: {e}"}

    def zip_folder(self, path: str) -> dict[str, Any]:
        """Zip a folder or file."""
        resolved = self._resolve_path(path)
        if not os.path.exists(resolved):
            return {"success": False, "message": f"Not found: {resolved}"}

        zip_path = resolved.rstrip("/\\") + ".zip"
        try:
            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                if os.path.isdir(resolved):
                    for root, _dirs, files in os.walk(resolved):
                        for file in files:
                            file_path = os.path.join(root, file)
                            arcname = os.path.relpath(file_path, os.path.dirname(resolved))
                            zf.write(file_path, arcname)
                else:
                    zf.write(resolved, os.path.basename(resolved))

            size = self._human_size(os.path.getsize(zip_path))
            return {"success": True, "message": f"Created {zip_path} ({size})"}
        except Exception as e:
            return {"success": False, "message": f"Failed to zip: {e}"}

    def unzip(self, path: str) -> dict[str, Any]:
        """Unzip a file."""
        resolved = self._resolve_path(path)
        if not os.path.exists(resolved):
            return {"success": False, "message": f"Not found: {resolved}"}

        extract_dir = resolved.rsplit(".", 1)[0]
        try:
            with zipfile.ZipFile(resolved, "r") as zf:
                zf.extractall(extract_dir)
            return {"success": True, "message": f"Extracted to {extract_dir}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to unzip: {e}"}

    def read_file(self, path: str) -> dict[str, Any]:
        """Read contents of a text file."""
        resolved = self._resolve_path(path)
        if not os.path.exists(resolved):
            return {"success": False, "message": f"Not found: {resolved}"}
        if not os.path.isfile(resolved):
            return {"success": False, "message": f"Not a file: {resolved}"}

        try:
            content = Path(resolved).read_text(errors="replace")
            if len(content) > 5000:
                content = content[:5000] + f"\n... (truncated, total {len(content)} characters)"
            return {
                "success": True,
                "message": f"Contents of {os.path.basename(resolved)}",
                "data": {"content": content, "path": resolved},
            }
        except Exception as e:
            return {"success": False, "message": f"Failed to read file: {e}"}

    def file_info(self, path: str) -> dict[str, Any]:
        """Get file/folder info."""
        resolved = self._resolve_path(path)
        if not os.path.exists(resolved):
            return {"success": False, "message": f"Not found: {resolved}"}

        stat = os.stat(resolved)
        info: dict[str, Any] = {
            "path": resolved,
            "name": os.path.basename(resolved),
            "is_dir": os.path.isdir(resolved),
            "size": self._human_size(stat.st_size),
            "size_bytes": stat.st_size,
            "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        }

        if os.path.isdir(resolved):
            total_size = 0
            file_count = 0
            dir_count = 0
            for root, dirs, files in os.walk(resolved):
                dir_count += len(dirs)
                file_count += len(files)
                for f in files:
                    try:
                        total_size += os.path.getsize(os.path.join(root, f))
                    except OSError:
                        pass
            info["total_size"] = self._human_size(total_size)
            info["file_count"] = file_count
            info["dir_count"] = dir_count

        return {
            "success": True,
            "message": f"{info['name']}: {info.get('total_size', info['size'])}",
            "data": info,
        }

    @staticmethod
    def _human_size(size: int) -> str:
        fsize = float(size)
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if fsize < 1024:
                return f"{fsize:.1f} {unit}"
            fsize /= 1024
        return f"{fsize:.1f} PB"

    def execute(self, action: str, args: dict[str, Any]) -> dict[str, Any]:
        """Execute a file management action."""
        method_map: dict[str, Any] = {
            "list_dir": lambda: self.list_dir(args.get("path", ".")),
            "move_files": lambda: self.move_files(
                args.get("pattern", "*"), args.get("source", "."), args.get("destination", ".")
            ),
            "copy_file": lambda: self.copy_file(args.get("source", ""), args.get("destination", "")),
            "find_files": lambda: self.find_files(args.get("pattern", "*"), args.get("location")),
            "create_folder": lambda: self.create_folder(args.get("name", "")),
            "rename": lambda: self.rename(args.get("old_name", ""), args.get("new_name", "")),
            "delete_file": lambda: self.delete_file(args.get("path", "")),
            "delete_execute": lambda: self.delete_execute(args.get("path", "")),
            "zip_folder": lambda: self.zip_folder(args.get("path", "")),
            "unzip": lambda: self.unzip(args.get("path", "")),
            "read_file": lambda: self.read_file(args.get("path", "")),
            "file_info": lambda: self.file_info(args.get("path", "")),
        }

        handler = method_map.get(action)
        if handler:
            return handler()
        return {"success": False, "message": f"Unknown file action: {action}"}

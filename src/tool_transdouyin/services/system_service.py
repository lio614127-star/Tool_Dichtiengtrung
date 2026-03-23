import os
import psutil
import torch
import subprocess
import platform

class SystemService:
    @staticmethod
    def get_system_info():
        # Get cleaner processor name
        cpu_name = platform.processor()
        if platform.system() == "Windows":
            import winreg
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
                cpu_name = winreg.QueryValueEx(key, "ProcessorNameString")[0]
            except:
                pass

        gpu_available = torch.cuda.is_available()
        gpu_name = torch.cuda.get_device_name(0) if gpu_available else "Không có GPU"

        info = {
            "cpu": {
                "name": cpu_name.strip(),
                "cores": psutil.cpu_count(logical=False),
                "threads": psutil.cpu_count(logical=True),
                "usage": psutil.cpu_percent(interval=None)
            },
            "gpu": {
                "available": gpu_available,
                "name": gpu_name,
                "count": torch.cuda.device_count() if gpu_available else 0
            },
            "ffmpeg": {
                "available": False,
                "version": "Không tìm thấy"
            },
            "models": {
                "whisper": False,
                "demucs": False
            }
        }

        # GPU VRAM info
        if gpu_available:
            try:
                vram_total = torch.cuda.get_device_properties(0).total_mem
                vram_free = torch.cuda.mem_get_info(0)[0]
                info["gpu"]["vram_total_gb"] = round(vram_total / (1024**3), 1)
                info["gpu"]["vram_free_gb"] = round(vram_free / (1024**3), 1)
            except Exception:
                pass

        # Check FFmpeg
        try:
            res = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True, shell=True)
            if res.returncode == 0:
                info["ffmpeg"]["available"] = True
                info["ffmpeg"]["version"] = res.stdout.split('\n')[0]
        except:
            pass

        # Check Faster-Whisper
        try:
            import faster_whisper
            info["models"]["whisper"] = True
        except ImportError:
            info["models"]["whisper"] = False

        # Check Demucs (placeholder until Phase 6)
        try:
            import demucs
            info["models"]["demucs"] = True
        except ImportError:
            info["models"]["demucs"] = False

        return info

if __name__ == "__main__":
    import json
    service = SystemService()
    print(json.dumps(service.get_system_info(), indent=4))

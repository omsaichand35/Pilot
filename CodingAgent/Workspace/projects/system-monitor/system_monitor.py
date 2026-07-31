#!/usr/bin/env python3
"""
System Monitor Script

Checks CPU usage, total RAM, and disk space on the primary drive using psutil.
Prints metrics in a formatted table.
"""

import sys


def get_system_metrics():
    """Retrieve system metrics using psutil."""
    import psutil

    # CPU usage (percentage over 1 second interval)
    cpu_percent = psutil.cpu_percent(interval=1)

    # Total RAM in GB
    memory = psutil.virtual_memory()
    total_ram_gb = memory.total / (1024 ** 3)

    # Disk usage for primary drive (root on Unix, C: on Windows)
    if sys.platform == "win32":
        disk_path = "C:\\"
    else:
        disk_path = "/"

    disk = psutil.disk_usage(disk_path)
    total_disk_gb = disk.total / (1024 ** 3)
    used_disk_gb = disk.used / (1024 ** 3)
    free_disk_gb = disk.free / (1024 ** 3)
    disk_percent = disk.percent

    return {
        "cpu_percent": cpu_percent,
        "total_ram_gb": total_ram_gb,
        "total_disk_gb": total_disk_gb,
        "used_disk_gb": used_disk_gb,
        "free_disk_gb": free_disk_gb,
        "disk_percent": disk_percent,
        "disk_path": disk_path,
    }


def print_metrics_table(metrics):
    """Print system metrics in a formatted table."""
    print("\n" + "=" * 60)
    print(f"{'SYSTEM MONITOR':^60}")
    print("=" * 60)
    print(f"{'Metric':<30} {'Value':>25}")
    print("-" * 60)
    print(f"{'CPU Usage':<30} {metrics['cpu_percent']:>24.1f}%")
    print(f"{'Total RAM':<30} {metrics['total_ram_gb']:>24.2f} GB")
    print("-" * 60)
    print(f"{'Disk Path':<30} {metrics['disk_path']:>25}")
    print(f"{'Total Disk Space':<30} {metrics['total_disk_gb']:>24.2f} GB")
    print(f"{'Used Disk Space':<30} {metrics['used_disk_gb']:>24.2f} GB")
    print(f"{'Free Disk Space':<30} {metrics['free_disk_gb']:>24.2f} GB")
    print(f"{'Disk Usage':<30} {metrics['disk_percent']:>24.1f}%")
    print("=" * 60 + "\n")


def main():
    """Main entry point."""
    try:
        metrics = get_system_metrics()
    except ImportError:
        print("Error: psutil library is not installed.")
        print("Please install it using: pip install psutil")
        sys.exit(1)
    except Exception as e:
        print(f"Error retrieving system metrics: {e}")
        sys.exit(1)

    print_metrics_table(metrics)


if __name__ == "__main__":
    main()
"""
系统资源监控程序。

监控操作系统的 CPU 占用率、磁盘使用率、网络收发速率、磁盘 IO 读写速率，
并以格式化表格输出每次监控结果，退出前输出本次监控的平均值汇总。

依赖: psutil
平台: Windows / Linux / macOS
"""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass, field
from typing import List

import psutil


# ---------------------------------------------------------------------------
# 数据结构
# ---------------------------------------------------------------------------

@dataclass
class Snapshot:
    """单次监控采样结果。"""

    seq: int          # 第几次采样（从 1 开始）
    cpu: float        # CPU 占用率 (%)
    disk_pct: float   # 磁盘使用率 (%)
    net_recv: float   # 网络接收速率 (KB/s)
    net_sent: float   # 网络发送速率 (KB/s)
    io_read: float    # 磁盘 IO 读取速率 (KB/s)
    io_write: float   # 磁盘 IO 写入速率 (KB/s)


@dataclass
class Summary:
    """多次监控的平均值汇总。"""

    count: int
    avg_cpu: float
    avg_disk_pct: float
    avg_net_recv: float
    avg_net_sent: float
    avg_io_read: float
    avg_io_write: float


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def _human_rate(bits: float) -> float:
    """将字节/秒转换为 KB/s。"""
    return bits / 1024.0


def _format_table(rows: List[List[object]], headers: List[str], widths: List[int]) -> str:
    """
    格式化简单的等宽表格。

    :param rows: 数据行列表，每个元素为一行的单元格内容
    :param headers: 表头
    :param widths: 每列宽度
    :return: 拼接好的表格字符串
    """
    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def _fmt_row(cells: List[object]) -> str:
        parts = []
        for cell, w in zip(cells, widths):
            text = str(cell)
            # 右对齐数字，其他左对齐
            if isinstance(cell, (int, float)):
                parts.append(f" {text:>{w}} ")
            else:
                parts.append(f" {text:<{w}} ")
        return "|" + "|".join(parts) + "|"

    lines: List[str] = [sep, _fmt_row(headers), sep]
    for row in rows:
        lines.append(_fmt_row(row))
    lines.append(sep)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 采样逻辑
# ---------------------------------------------------------------------------

def _get_disk_usage() -> float:
    """获取系统盘（Windows 下为 C:）的磁盘使用率百分比。"""
    target = "C:\\" if sys.platform.startswith("win") else "/"
    try:
        return psutil.disk_usage(target).percent
    except Exception:
        # 回退到默认分区
        return psutil.disk_usage(psutil.disk_partitions()[0].mountpoint).percent


def _sample_once(cpu_prev: float, disk_io_prev: tuple) -> tuple:
    """
    进行一次采样并返回 Snapshot 及下一轮的基线值。

    :param cpu_prev: 上一次 CPU 累计时间
    :param disk_io_prev: 上一次磁盘 IO 累计 (read_bytes, write_bytes)
    :return: (Snapshot, 新的 cpu_prev, 新的 disk_io_prev)
    """
    # CPU 占用率（interval=0 表示从上次调用到现在）
    cpu_pct = psutil.cpu_percent(interval=None)

    # 磁盘使用率
    disk_pct = _get_disk_usage()

    # 网络收发速率（累计字节）
    net_io = psutil.net_io_counters()

    # 磁盘 IO 速率（累计字节）
    disk_io = psutil.disk_io_counters()
    cur_read = disk_io.read_bytes if disk_io else 0
    cur_write = disk_io.write_bytes if disk_io else 0

    # 网络与 IO 速率需要两次采样做差，这里的 _prev 是 *上一轮采样* 的值，
    # 但由于 main 中用 sleep 间隔后直接调用 cpu_percent(interval=None)，
    # 网络/IO 速率也通过"本轮累计 - 基线"再除以间隔时间得到
    # （真正的差值计算在 main 中完成，这里先取当前累计值）
    return cpu_pct, disk_pct, net_io.bytes_recv, net_io.bytes_sent, cur_read, cur_write


def _collect_snapshots(count: int, interval: float) -> List[Snapshot]:
    """
    执行 count 次采样，每次间隔 interval 秒。

    :param count: 采样次数
    :param interval: 采样间隔秒数
    :return: Snapshot 列表
    """
    snapshots: List[Snapshot] = []

    # 第一次调用 psutil.cpu_percent / net_io_counters / disk_io_counters
    # 只是初始化基线，不产生有效数据
    psutil.cpu_percent(interval=None)
    net_prev = psutil.net_io_counters()
    disk_io_prev = psutil.disk_io_counters()
    time.sleep(interval)

    for i in range(1, count + 1):
        cpu_pct = psutil.cpu_percent(interval=None)
        disk_pct = _get_disk_usage()

        net_cur = psutil.net_io_counters()
        disk_io_cur = psutil.disk_io_counters()

        # 网络速率 (KB/s)
        recv_rate = _human_rate(net_cur.bytes_recv - net_prev.bytes_recv) / interval
        sent_rate = _human_rate(net_cur.bytes_sent - net_prev.bytes_sent) / interval

        # 磁盘 IO 速率 (KB/s)
        if disk_io_prev is not None and disk_io_cur is not None:
            read_rate = _human_rate(disk_io_cur.read_bytes - disk_io_prev.read_bytes) / interval
            write_rate = _human_rate(disk_io_cur.write_bytes - disk_io_prev.write_bytes) / interval
        else:
            read_rate = 0.0
            write_rate = 0.0

        snap = Snapshot(
            seq=i,
            cpu=round(cpu_pct, 2),
            disk_pct=round(disk_pct, 2),
            net_recv=round(recv_rate, 2),
            net_sent=round(sent_rate, 2),
            io_read=round(read_rate, 2),
            io_write=round(write_rate, 2),
        )
        snapshots.append(snap)

        # 更新基线
        net_prev = net_cur
        disk_io_prev = disk_io_cur

        # 最后一次不需要再等
        if i < count:
            time.sleep(interval)

    return snapshots


# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------

def _print_snapshots(snapshots: List[Snapshot]) -> None:
    """打印每次监控结果的格式化表格。"""
    headers = ["#", "CPU(%)", "Disk(%)", "NetRecv(KB/s)", "NetSent(KB/s)", "IORead(KB/s)", "IOWrite(KB/s)"]
    widths = [4, 8, 8, 14, 14, 14, 14]

    rows: List[List[object]] = []
    for s in snapshots:
        rows.append([
            s.seq,
            f"{s.cpu:.2f}",
            f"{s.disk_pct:.2f}",
            f"{s.net_recv:.2f}",
            f"{s.net_sent:.2f}",
            f"{s.io_read:.2f}",
            f"{s.io_write:.2f}",
        ])

    print("\n>>> 本次监控明细")
    print(_format_table(rows, headers, widths))


def _build_summary(snapshots: List[Snapshot]) -> Summary:
    """根据采样结果构造平均值汇总。"""
    n = len(snapshots)
    if n == 0:
        return Summary(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

    def avg(key: str) -> float:
        return round(sum(getattr(s, key) for s in snapshots) / n, 2)

    return Summary(
        count=n,
        avg_cpu=avg("cpu"),
        avg_disk_pct=avg("disk_pct"),
        avg_net_recv=avg("net_recv"),
        avg_net_sent=avg("net_sent"),
        avg_io_read=avg("io_read"),
        avg_io_write=avg("io_write"),
    )


def _print_summary(summary: Summary) -> None:
    """打印平均值汇总表格。"""
    headers = ["次数", "CPU(%)", "Disk(%)", "NetRecv(KB/s)", "NetSent(KB/s)", "IORead(KB/s)", "IOWrite(KB/s)"]
    widths = [6, 8, 8, 14, 14, 14, 14]
    row: List[object] = [
        summary.count,
        f"{summary.avg_cpu:.2f}",
        f"{summary.avg_disk_pct:.2f}",
        f"{summary.avg_net_recv:.2f}",
        f"{summary.avg_net_sent:.2f}",
        f"{summary.avg_io_read:.2f}",
        f"{summary.avg_io_write:.2f}",
    ]

    print("\n>>> 本次监控平均值汇总")
    print(_format_table([row], headers, widths))


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------

def _parse_args(argv: List[str]) -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="系统资源监控程序（CPU/磁盘/网络/IO）",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--count",
        type=int,
        default=10,
        help="监控次数",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=3.0,
        help="监控间隔秒数",
    )
    args = parser.parse_args(argv)

    if args.count <= 0:
        parser.error("--count 必须为正整数")
    if args.interval <= 0:
        parser.error("--interval 必须为正数")

    return args


def main(argv: List[str] | None = None) -> int:
    """
    程序入口。

    :param argv: 命令行参数列表，None 则使用 sys.argv[1:]
    :return: 进程退出码
    """
    args = _parse_args(sys.argv[1:] if argv is None else argv)

    print(f"系统监控启动: count={args.count}, interval={args.interval}s")
    print("按 Ctrl+C 可随时终止\n")

    try:
        snapshots = _collect_snapshots(args.count, args.interval)
    except KeyboardInterrupt:
        print("\n[中断] 用户手动停止")
        return 130

    _print_snapshots(snapshots)
    summary = _build_summary(snapshots)
    _print_summary(summary)

    return 0


if __name__ == "__main__":
    sys.exit(main())

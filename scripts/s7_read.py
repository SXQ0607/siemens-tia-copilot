#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s7_read.py — S7 在线只读监控（可选依赖 python-snap7，纯标准库解码）

【只读声明】本脚本只做只读监控：连接 PLC 后仅调用 client.db_read() 读取数据块，
绝不提供、也不会调用任何写操作（db_write / write_area / 下载 / 改运行模式等）。
写操作永不提供。

依赖: python-snap7 为可选依赖，未安装时仅在线读取不可用（--selftest 仍可离线运行）。
      pip install python-snap7

用法:
  python scripts/s7_read.py --ip 192.168.0.1 --db 1 --offset 0 --size 4 --type real
  python scripts/s7_read.py --ip 192.168.0.1 --db 1 --offset 0 --size 2 --type u16
  python scripts/s7_read.py --selftest          # 离线解码单测（不联网），打印 SELFTEST PASS

类型（S7 为大端序）:
  bytes : 原始字节，十六进制打印（默认）
  u16   : 无符号 16 位整数（size 必须为 2）
  i16   : 有符号 16 位整数，二进制补码（size 必须为 2）
  real  : 32 位 IEEE754 浮点（size 必须为 4）

退出码: 0 成功; 2 参数错误; 3 缺少 python-snap7; 4 连接/读取失败
"""
import sys
import struct
import argparse

TYPES = ("bytes", "u16", "i16", "real")
_FIXED_SIZE = {"u16": 2, "i16": 2, "real": 4}


# ---------------------------------------------------------------------------
# 纯解码函数（无 IO，可离线单测）
# ---------------------------------------------------------------------------
def _need(raw, n, typ):
    if len(raw) != n:
        raise ValueError("类型 %s 需要 %d 字节，实际 %d 字节" % (typ, n, len(raw)))


def decode_bytes(raw):
    """原始字节 -> 十六进制字符串，如 b'\\x12\\x34' -> '12 34'。"""
    return " ".join("%02X" % b for b in bytes(raw))


def decode_u16(raw):
    """大端无符号 16 位整数。"""
    _need(raw, 2, "u16")
    return struct.unpack(">H", bytes(raw))[0]


def decode_i16(raw):
    """大端有符号 16 位整数（二进制补码）。"""
    _need(raw, 2, "i16")
    return struct.unpack(">h", bytes(raw))[0]


def decode_real(raw):
    """大端 32 位 IEEE754 单精度浮点。"""
    _need(raw, 4, "real")
    return struct.unpack(">f", bytes(raw))[0]


DECODERS = {"bytes": decode_bytes, "u16": decode_u16, "i16": decode_i16, "real": decode_real}


def decode(raw, typ):
    """按 typ 解码字节串，非法类型/尺寸错误显式抛 ValueError。"""
    if typ not in DECODERS:
        raise ValueError("不支持的类型: %r（支持: %s）" % (typ, ", ".join(TYPES)))
    return DECODERS[typ](raw)


def format_value(raw, typ):
    """解码并格式化为面向人阅读的字符串。"""
    val = decode(raw, typ)
    if typ == "bytes":
        return val if val else "(空)"
    if typ == "u16":
        return "%d (0x%04X)" % (val, val)
    if typ == "i16":
        return "%d" % val
    # real: 保留可读精度，避免 -0.0 / 科学计数法误读
    return "%.7g" % val


# ---------------------------------------------------------------------------
# 离线自检：解码单测（不联网、不需要 python-snap7）
# ---------------------------------------------------------------------------
def selftest():
    # bytes
    assert decode(b"\x12\x34\xAB\xCD", "bytes") == "12 34 AB CD"
    assert decode(b"", "bytes") == ""
    # u16 大端
    assert decode(b"\x12\x34", "u16") == 0x1234 == 4660
    assert decode(b"\xFF\xFF", "u16") == 65535
    assert decode(b"\x00\x00", "u16") == 0
    # i16 大端补码
    assert decode(b"\x00\x64", "i16") == 100
    assert decode(b"\xFF\xFE", "i16") == -2
    assert decode(b"\x80\x00", "i16") == -32768
    assert decode(b"\xFF\xFF", "i16") == -1
    # real 大端 IEEE754
    assert decode(struct.pack(">f", 3.5), "real") == 3.5
    assert abs(decode(bytes.fromhex("40490FDB"), "real") - 3.14159265) < 1e-6
    assert decode(bytes.fromhex("00000000"), "real") == 0.0
    assert decode(bytes.fromhex("C2F60000"), "real") == -123.0
    # 尺寸不匹配必须显式报错
    for bad, typ in ((b"\x01", "u16"), (b"\x01\x02\x03", "i16"), (b"\x01\x02", "real")):
        try:
            decode(bad, typ)
            raise AssertionError("尺寸不匹配应抛 ValueError: %s %r" % (typ, bad))
        except ValueError:
            pass
    # 未知类型必须显式报错
    try:
        decode(b"\x00\x01", "f64")
        raise AssertionError("未知类型应抛 ValueError")
    except ValueError:
        pass
    # 格式化冒烟
    assert format_value(b"\x12\x34", "u16") == "4660 (0x1234)"
    assert format_value(b"\xFF\xFE", "i16") == "-2"
    print("SELFTEST PASS")
    return 0


# ---------------------------------------------------------------------------
# 在线只读读取（唯一联网路径；仅 db_read，写操作永不提供）
# ---------------------------------------------------------------------------
def _load_snap7():
    """延迟导入 python-snap7；未安装返回 None（不抛异常，由调用方给安装提示）。"""
    try:
        import snap7  # type: ignore
        return snap7
    except Exception:
        return None


def read_once(ip, db, offset, size, typ):
    """连接 PLC 读取一个 DB 区域并打印解码结果（只读，仅调用 db_read）。"""
    snap7 = _load_snap7()
    if snap7 is None:
        print("缺少可选依赖 python-snap7，请先安装: pip install python-snap7", file=sys.stderr)
        return 3
    client = snap7.client.Client()
    try:
        # 只读路径：connect -> db_read，绝不调用任何写接口
        client.connect(ip, 0, 1)
        raw = client.db_read(db, offset, size)
    except Exception as e:
        print("连接/读取失败: %s" % e, file=sys.stderr)
        return 4
    finally:
        try:
            client.disconnect()
        except Exception:
            pass
        try:
            client.destroy()
        except Exception:
            pass
    try:
        shown = format_value(raw, typ)
    except ValueError as e:
        print("解码失败: %s" % e, file=sys.stderr)
        return 2
    print("[只读] %s DB%d.DBB%d size=%d type=%s => %s" % (ip, db, offset, size, typ, shown))
    return 0


def main():
    ap = argparse.ArgumentParser(description="S7 在线只读监控（只读，永不提供写操作；可选依赖 python-snap7）")
    ap.add_argument("--ip", help="PLC IP 地址，如 192.168.0.1")
    ap.add_argument("--db", type=int, help="DB 块号（如 1）")
    ap.add_argument("--offset", type=int, default=0, help="起始字节偏移（默认 0）")
    ap.add_argument("--size", type=int, help="读取字节数")
    ap.add_argument("--type", default="bytes", choices=TYPES, help="解码类型（默认 bytes）")
    ap.add_argument("--selftest", action="store_true", help="离线解码自检（不联网），打印 SELFTEST PASS")
    a = ap.parse_args()

    if a.selftest:
        return selftest()
    if not a.ip or a.db is None or a.size is None:
        ap.error("在线读取需要 --ip / --db / --size（或使用 --selftest 离线自检）")
    if a.db < 0 or a.offset < 0 or a.size <= 0:
        ap.error("--db/--offset 不能为负，--size 必须大于 0")
    if a.type in _FIXED_SIZE and a.size != _FIXED_SIZE[a.type]:
        ap.error("--type %s 要求 --size %d（当前 %d）" % (a.type, _FIXED_SIZE[a.type], a.size))
    if a.size > 4096:
        ap.error("--size 过大（只读监控建议单次 <= 4096 字节）")
    return read_once(a.ip, a.db, a.offset, a.size, a.type)


if __name__ == "__main__":
    sys.exit(main())

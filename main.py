# ===============================================================
#    ██████╗  ██████╗  ██████╗ ███╗   ███╗ ██████╗ ██████╗ ███████╗
#   ██╔═══██╗██╔═══██╗██╔═══██╗████╗ ████║██╔═══██╗██╔══██╗██╔════╝
#   ██║   ██║██║   ██║██║   ██║██╔████╔██║██║   ██║██║  ██║███████╗
#   ██║▄▄ ██║██║▄▄ ██║██║▄▄ ██║██║╚██╔╝██║██║   ██║██║  ██║╚════██║
#   ╚██████╔╝╚██████╔╝╚██████╔╝██║ ╚═╝ ██║╚██████╔╝██████╔╝███████║
#    ╚══▀▀═╝  ╚══▀▀═╝  ╚══▀▀═╝ ╚═╝     ╚═╝ ╚═════╝ ╚═════╝ ╚══════╝
#
#        DIABLO — Premium All-in-One Free Fire TCP Bot
#        Login Engine + Bot Core + Main Entry Point
#        Run this file directly: python main.py
#        Includes .S1 - .S11 full feature handlers
# ===============================================================

import ast
import asyncio
import json
import operator
import os
import random
import re
import sys
import time
import uuid
from datetime import datetime

import aiohttp
import httpx
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from google_play_scraper import app as play_scraper
from protobuf_decoder.protobuf_decoder import Parser

try:
    from cfonts import render
    _HAS_CFONTS = True
except Exception:
    _HAS_CFONTS = False

    def render(text, colors=None, align=None):
        return text

# --- Game-specific modules ---
from xC4 import *
from xP import JoinSq, OpenCh, MsqSq, ExitSq
from byte import Encrypt_ID, encrypt_api
from Pb2 import (
    DEcwHisPErMsG_pb2,
    sQ_pb2,
    MajoRLoGinrEs_pb2,
    PorTs_pb2,
    MajoRLoGinrEq_pb2,
)

# --- Config file (UID / PW / REGION / ADMIN) ---
from config import UID, PW, REGION_PREF, ADMIN_UID

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# ===============================================================
#                    Console Design Helpers
# ===============================================================

C = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "cyan": "\033[1;36m",
    "green": "\033[1;32m",
    "yellow": "\033[1;33m",
    "red": "\033[1;31m",
    "magenta": "\033[1;35m",
    "white": "\033[1;37m",
    "gray": "\033[1;90m",
    "blue": "\033[1;34m",
    "pink": "\033[1;95m",
    "orange": "\033[38;5;208m",
    "purple": "\033[38;5;129m",
    "gold": "\033[38;5;220m",
    "mint": "\033[38;5;121m",
}


def c(text, color):
    return f"{C.get(color, '')}{text}{C['reset']}"


def log(level, msg):
    icons = {
        "INFO": ("cyan", "i"),
        "OK":   ("green", "+"),
        "WAIT": ("yellow", "~"),
        "WARN": ("orange", "!"),
        "ERROR": ("red", "x"),
        "BOT":  ("magenta", "*"),
        "NET":  ("blue", "<>"),
        "AUTH": ("gold", "#"),
        "CHAT": ("pink", ">"),
        "CMD":  ("mint", "/"),
    }
    color, icon = icons.get(level, ("white", "*"))
    ts = time.strftime("%H:%M:%S")
    tag = f"{c(f'[{ts}]', 'gray')} {c(f'{icon} {level:<5}', color)}"
    print(f" {tag} {c('|', 'gray')} {msg}")


def print_banner():
    banner = render('DIABLO', colors=['red', 'yellow'], align='center')
    sub    = render('PREMIUM TCP BOT', colors=['cyan', 'magenta'], align='center')
    print()
    print(c("╔" + "═" * 62 + "╗", "magenta"))
    print(c("║", "magenta") + c(" " * 62, "magenta") + c("║", "magenta"))
    print(c("║", "magenta") + banner.center(70) + c("║", "magenta"))
    print(c("║", "magenta") + sub.center(68) + c("║", "magenta"))
    print(c("║", "magenta") + c(" " * 62, "magenta") + c("║", "magenta"))
    print(c("║", "magenta") + c("Developed & Powered by DIABLO".center(62), "gold") + c("║", "magenta"))
    print(c("╚" + "═" * 62 + "╝", "magenta"))
    print()


def print_line(title, value, icon=">"):
    print(f"  {c(icon, 'cyan')}  {c(f'{title:<12}', 'white')} {c(':', 'gray')} {c(str(value), 'gold')}")


def print_box(title, lines, color="magenta"):
    if isinstance(lines, dict):
        lines = [f"{c(k, 'white')} {c(':', 'gray')} {c(v, 'green')}" for k, v in lines.items()]
    elif isinstance(lines, list) and lines and isinstance(lines[0], tuple):
        lines = [f"{c(k, 'white')} {c(':', 'gray')} {c(v, 'green')}" for k, v in lines]
    width = 56
    print()
    print(c(f"┌{'─' * width}┐", color))
    print(c("│", color) + c(f"  {title.center(width - 4)}  ", "gold") + c("│", color))
    print(c(f"├{'─' * width}┤", color))
    for line in lines:
        print(c("│", color) + f"  {line:<{width - 2}} " + c("│", color))
    print(c(f"└{'─' * width}┘", color))
    print()


def print_divider(char="─", color="gray", width=62):
    print(c(char * width, color))


def print_tag(text, color="cyan"):
    print(f"  {c('>', color)} {c(text, color)}")


# ===============================================================
#                    Global State & Constants
# ===============================================================

online_writer = None
whisper_writer = None
bot_uid = None
ToKen = None
region = None
bot_server_url = "https://clientbp.ppmainecoonghj.com"
bot_nickname = "DIABLO"
bot_clan_id = 0
admin_uid = ADMIN_UID

evo_cycle_running = False
evo_cycle_task = None
bot_enabled = True

DEFAULT_RELEASE_VERSION = "OB55"
DEFAULT_CLIENT_VERSION = "1.132.21"
DEFAULT_CLIENT_VERSION_CODE = "2019121229"
DEFAULT_LOGIN_URL = "https://loginbp.ppmainecoonghj.com/"
DEFAULT_CLIENT_URL = "https://clientbp.ppmainecoonghj.com"

EVO_IDS = [
    909000063, 909000075, 909040010, 909000081, 909039011,
    909045001, 909038012, 909042008, 909051003, 909035012,
    909000098, 909033002, 909037011, 909049010, 909041005,
    909038010, 909033001, 909035007, 909000090, 909000085,
    909000068,
]

AES_KEY = b'Yg&tc%DEuh6%Zc^8'
AES_IV  = b'6oyZDr22E3ychjM%'

BADGE_VALUES = {
    "s1": 1048576,
    "s2": 32768,
    "s3": 2048,
    "s4": 64,
    "s5": 262144,
}

REGION_LANG = {
    "BD": "en", "IND": "en", "PK": "en", "SG": "en", "ID": "id",
    "ME": "en", "VN": "vi", "TW": "zh", "CIS": "ru", "TH": "th",
    "EU": "en", "US": "en", "SAC": "es", "LK": "en", "BR": "pt",
}

DEFAULT_HEADERS = {
    'User-Agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)',
    'Accept': '*/*',
    'Accept-Encoding': 'deflate, gzip',
    'X-GA': 'v1 1',
    'ReleaseVersion': DEFAULT_RELEASE_VERSION,
    'Content-Type': 'application/x-www-form-urlencoded',
    'X-Unity-Version': '2018.4.12f1',
}


def build_game_headers(release_version=DEFAULT_RELEASE_VERSION, token=None):
    """Build standard OB55 Unity client HTTP headers with a fresh X-GA-SV timestamp."""
    hdrs = DEFAULT_HEADERS.copy()
    hdrs['X-GA-SV'] = str(int(time.time()))
    hdrs['ReleaseVersion'] = str(release_version)
    if token:
        hdrs['Authorization'] = f"Bearer {token}"
    return hdrs


# ===============================================================
#                    Emote Map Loading
# ===============================================================

try:
    _emotes_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emotes.json")
    with open(_emotes_path, "r", encoding="utf-8") as _f:
        _emote_list = json.load(_f)

    GENERAL_EMOTES_MAP = {}
    EMOTE_MAP = {}
    for item in _emote_list:
        num_str = str(item["Number"]).strip()
        emote_id = int(item["Id"])
        GENERAL_EMOTES_MAP[num_str] = emote_id
        GENERAL_EMOTES_MAP[num_str.lower()] = emote_id
        if num_str.isdigit():
            EMOTE_MAP[int(num_str)] = emote_id

    print_tag(f"Emotes loaded: {len(GENERAL_EMOTES_MAP)} entries (numeric: {len(EMOTE_MAP)})", "green")
except Exception as _e:
    GENERAL_EMOTES_MAP = {}
    EMOTE_MAP = {}
    print_tag(f"Failed to load emotes.json: {_e}", "red")

NAME_EMOTES = {
    "ak": 909000063, "scar": 909000068, "mp40": 909000075,
    "m1014": 909000081, "xm8": 909000085, "famas": 909000090,
    "ump": 909000098, "m1887": 909035007, "woodpecker": 909042008,
    "groza": 909041005, "m4a1": 909033001, "thompson": 909038010,
    "g18": 909038012, "parafal": 909045001, "p90": 909049010,
    "m60": 909051003, "fist": 909037011, "ring": 909050009,
    "heart": 909038004, "love": 909000010, "dance": 909000027,
    "hello": 909000001, "hi": 909000001, "money": 909000129,
    "lol": 909000002, "sad": 909038005, "angry": 909000014,
    "chicken": 909000006, "dab": 909000005, "selfie": 909000040,
    "shower": 909051004, "flower": 909051002, "petals": 909051013,
}


# ===============================================================
#                    Protobuf Helpers
# ===============================================================

def _pb_varint(n):
    if n < 0:
        n = (1 << 64) + n
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


def _pb_tag(f, w):
    return _pb_varint((f << 3) | w)


def _pb_field(f, v):
    if isinstance(v, bool):
        v = int(v)
    if isinstance(v, int):
        return _pb_tag(f, 0) + _pb_varint(v)
    if isinstance(v, str):
        d = v.encode('utf-8')
        return _pb_tag(f, 2) + _pb_varint(len(d)) + d
    if isinstance(v, (bytes, bytearray)):
        d = bytes(v)
        return _pb_tag(f, 2) + _pb_varint(len(d)) + d
    return b""


def _decode_pb_raw(data):
    """Lightweight wire-level protobuf decoder returning {field_num: value}."""
    def _read_varint(buf, pos):
        val = shift = 0
        while pos < len(buf):
            byte = buf[pos]
            pos += 1
            val |= (byte & 0x7F) << shift
            if byte < 0x80:
                break
            shift += 7
        return val, pos

    fields = {}
    i = 0
    while i < len(data):
        header, i = _read_varint(data, i)
        field_num, wire_type = header >> 3, header & 7
        if wire_type == 0:
            val, i = _read_varint(data, i)
        elif wire_type == 2:
            length, i = _read_varint(data, i)
            raw = data[i:i + length]
            i += length
            try:
                val = raw.decode('utf-8')
            except Exception:
                val = raw
        elif wire_type == 5:
            val = int.from_bytes(data[i:i + 4], 'little')
            i += 4
        elif wire_type == 1:
            val = int.from_bytes(data[i:i + 8], 'little')
            i += 8
        else:
            break
        if field_num in fields:
            if not isinstance(fields[field_num], list):
                fields[field_num] = [fields[field_num]]
            fields[field_num].append(val)
        else:
            fields[field_num] = val
    return fields


def get_proto_field(d, key, default=None):
    if not d or not isinstance(d, dict):
        return default
    if key in d:
        return d[key].get('data', default)
    if str(key) in d:
        return d[str(key)].get('data', default)
    return default


async def parse_results(parsed_results):
    result_dict = {}
    for result in parsed_results:
        field_data = {"wire_type": result.wire_type}
        if result.wire_type in ("varint", "string", "bytes"):
            field_data["data"] = result.data
        elif result.wire_type == "length_delimited":
            if hasattr(result.data, "results"):
                field_data["data"] = await parse_results(result.data.results)
            elif isinstance(result.data, list):
                field_data["data"] = await parse_results(result.data)
            else:
                field_data["data"] = str(result.data)
        result_dict[str(result.field)] = field_data
    return result_dict


# ===============================================================
#                    Safe Math Evaluator
# ===============================================================

_MATH_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_eval_math(expr):
    """Safely evaluate basic arithmetic expressions without eval()."""
    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _MATH_OPS:
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exponent too large")
            return _MATH_OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _MATH_OPS:
            return _MATH_OPS[type(node.op)](_eval(node.operand))
        raise ValueError("Unsupported expression")

    tree = ast.parse(expr, mode='eval')
    return _eval(tree)


# ===============================================================
#                    AES Helpers
# ===============================================================

async def aes_encrypt(payload, key, iv):
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return cipher.encrypt(pad(payload, AES.block_size))


async def encrypt_packet(packet_hex, key, iv):
    cipher = AES.new(key, AES.MODE_CBC, iv)
    packet_bytes = bytes.fromhex(packet_hex)
    padded_packet = pad(packet_bytes, AES.block_size)
    return cipher.encrypt(padded_packet).hex()


# ===============================================================
#                    OB55 Login Engine
# ===============================================================

async def get_playstore_version():
    loop = asyncio.get_event_loop()
    try:
        res = await loop.run_in_executor(
            None,
            lambda: play_scraper('com.dts.freefireth', lang='en', country='us'),
        )
        return res.get("version", DEFAULT_CLIENT_VERSION)
    except Exception:
        return DEFAULT_CLIENT_VERSION


async def version_config(client_http, region_code="BD"):
    app_version = await get_playstore_version()
    lang = REGION_LANG.get(region_code, "en")
    api_url = (
        f"https://version.ggwhitehawk.com/live/ver.php?version={app_version}"
        f"&lang={lang}&device=android&channel=android&appstore=googleplay"
        f"&region={region_code}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
    )
    try:
        res = await client_http.get(api_url)
        data = res.json()
        rel = data.get("latest_release_version") or DEFAULT_RELEASE_VERSION
        rem = data.get("remote_version") or DEFAULT_CLIENT_VERSION
        srv = data.get("server_url") or DEFAULT_LOGIN_URL
        return rel, rem, srv
    except Exception:
        log("WARN", f"Version endpoint unavailable, using defaults ({DEFAULT_RELEASE_VERSION} / {DEFAULT_CLIENT_VERSION}).")
        return DEFAULT_RELEASE_VERSION, DEFAULT_CLIENT_VERSION, DEFAULT_LOGIN_URL


async def get_access_token(client_http, uid, password):
    """Authenticate guest account via Garena OAuth v2 JSON endpoint."""
    url = "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant"
    hdrs = {
        "User-Agent": "GarenaMSDK/4.0.44(SM-S938U ;Android 15;en;US;app 1.132.1 2019121229;)",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
        "Host": "100067.connect.garena.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
    }
    payload = {
        "client_id": 100067,
        "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
        "client_type": 2,
        "device_id": f"02-{uuid.uuid4()}",
        "password": str(password),
        "response_type": "token",
        "uid": int(uid) if str(uid).isdigit() else uid,
    }
    for attempt in range(3):
        try:
            r = await client_http.post(url, headers=hdrs, json=payload)
            if r.status_code == 200:
                rd = r.json()
                open_id = rd.get("open_id")
                access_token = rd.get("access_token")
                if open_id and access_token:
                    return open_id, access_token, rd.get("platform", 4)
            elif r.status_code == 403:
                log("WARN", f"Guest OAuth attempt {attempt + 1} returned HTTP 403 (request rejected/rate-limited).")
        except Exception as e:
            log("WARN", f"Guest OAuth attempt {attempt + 1} error: {e}")
        await asyncio.sleep(0.5)
    return None


async def build_majorlogin_payload(open_id, access_token, platform, client_version, for_getlogin=False):
    """Build AES-CBC encrypted OB55 MajorLogin / GetLoginData protobuf payload."""
    try:
        proto = MajoRLoGinrEq_pb2.MajorLogin()
        proto.event_time = str(datetime.now())[:-7]
        proto.game_name = "free fire"
        proto.platform_id = 1
        proto.client_version = str(client_version or DEFAULT_CLIENT_VERSION)
        proto.client_version_code = DEFAULT_CLIENT_VERSION_CODE
        proto.system_software = "Android OS 15 / API-35 (V417IR/163)"
        proto.system_hardware = "Handheld"
        proto.device_type = "Handheld"
        proto.screen_width = 1334
        proto.screen_height = 750
        proto.screen_dpi = "240"
        proto.processor_details = "x86-64 SSE3 SSE4.1 SSE4.2 AVX | 3200 | 4"
        proto.memory = 3932
        proto.gpu_renderer = "Adreno (TM) 640"
        proto.gpu_version = "OpenGL ES 3.2 v334 R"
        proto.unique_device_id = f"Google|{uuid.uuid4()}"
        proto.client_ip = f"{random.randint(103, 223)}.{random.randint(10, 250)}.{random.randint(10, 250)}.{random.randint(10, 250)}"
        proto.language = "en"
        proto.open_id = str(open_id)
        proto.open_id_type = "4"
        proto.login_open_id_type = 4
        proto.access_token = str(access_token)
        proto.login_by = 2
        proto.platform_sdk_id = 1
        proto.origin_platform_type = "0" if for_getlogin else "4"
        proto.primary_platform_type = "4"
        proto.reg_avatar = 1
        proto.channel_type = 3
        proto.telecom_operator = "WIFI"
        proto.network_operator_a = "WIFI"
        proto.network_type = "WIFI"
        proto.network_type_a = "WIFI"
        proto.cpu_type = 2
        proto.cpu_architecture = "64"
        proto.graphics_api = "OpenGLES2"
        proto.supported_astc_bitset = 7167
        proto.client_using_version = "7428b253defc164018c604a1ebbfebdf"
        proto.loading_time = 7694
        proto.release_channel = "android"
        proto.extra_info = "KqsHT7NKeFIXnsvwgzOfCnlmxxFnBTz2nfnfZBYcG4NGJdcG3B3ptyfcA91kzXQ9mpeox3WlloYaPDZDHyNUQnKlj6wUMs+uqkLoYsO2yVMlzxBP"
        proto.android_engine_init_flag = 111207
        proto.if_push = 1
        proto.is_vpn = 1
        proto.external_storage_total = 128929
        proto.external_storage_available = 112788
        proto.internal_storage_total = 503
        proto.internal_storage_available = 492
        proto.game_disk_storage_available = 119358
        proto.game_disk_storage_total = 128929
        proto.external_sdcard_avail_storage = 119358
        proto.external_sdcard_total_storage = 128929
        proto.library_path = "/data/app/~~-3-4NICid6vUOpYC873PMg==/com.dts.freefireth-CCsz6wm7GYt2S4ooNDJjTg==/lib/arm64"
        proto.library_token = "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~-3-4NICid6vUOpYC873PMg==/com.dts.freefireth-CCsz6wm7GYt2S4ooNDJjTg==/base.apk"

        base_payload = proto.SerializeToString()

        extra = b""
        extra += _pb_field(25, "Samsung SM-S938U")
        extra += _pb_field(96, '{"cur_rate":null,"support_etc2":false}')
        extra += _pb_field(102, bytes.fromhex("4b504c10050f08041d505a175a5147594b3e57550f045f7657435c5210506e080334"))
        if for_getlogin:
            extra += _pb_field(103, 1)
        extra += _pb_field(104, 6930)
        extra += _pb_field(105, 1)
        extra += _pb_field(106, "https://dl.ak.freefiremobile.com/live/ABHotUpdates/|https://core-ak.freefiremobile.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066")
        extra += _pb_field(107, "1.738b29e2ac8351b8")

        return await aes_encrypt(base_payload + extra, AES_KEY, AES_IV)
    except Exception as e:
        log("ERROR", f"Failed to build MajorLogin payload: {e}")
        return None


async def send_majorlogin(client_http, data, release_version, server_url):
    try:
        url = f"{server_url}MajorLogin" if server_url.endswith('/') else f"{server_url}/MajorLogin"
        req_headers = build_game_headers(release_version)

        response = await client_http.post(url, headers=req_headers, content=data)
        if response.status_code != 200 or len(response.content) < 40:
            log("ERROR", f"MajorLogin HTTP {response.status_code} ({len(response.content)} bytes)")
            return None

        pb_offset = 0
        res_proto = MajoRLoGinrEs_pb2.MajorLoginRes()
        try:
            res_proto.ParseFromString(response.content)
        except Exception:
            pass

        if not (res_proto.account_uid and res_proto.token):
            for offset in range(min(128, len(response.content))):
                try:
                    cc = MajoRLoGinrEs_pb2.MajorLoginRes()
                    cc.ParseFromString(response.content[offset:])
                    if cc.account_uid and cc.token:
                        res_proto = cc
                        pb_offset = offset
                        break
                except Exception:
                    pass

        dict_res = {}
        try:
            parsed = Parser().parse(response.content[pb_offset:].hex())
            dict_res = await parse_results(parsed)
        except Exception:
            pass

        key_val = res_proto.key or get_proto_field(dict_res, 22) or AES_KEY
        iv_val  = res_proto.iv  or get_proto_field(dict_res, 23) or AES_IV

        if isinstance(key_val, str):
            try:
                key_val = bytes.fromhex(key_val)
            except Exception:
                pass
        if isinstance(iv_val, str):
            try:
                iv_val = bytes.fromhex(iv_val)
            except Exception:
                pass

        res_proto.key = key_val
        res_proto.iv  = iv_val
        if not res_proto.url:
            res_proto.url = DEFAULT_CLIENT_URL
        return res_proto
    except Exception as e:
        log("ERROR", f"MajorLogin error: {e}")
        return None


async def send_getlogin(client_http, data, base_url, token, release_version):
    try:
        url = f"{base_url.rstrip('/')}/GetLoginData"
        req_headers = build_game_headers(release_version, token=token)

        response = await client_http.post(url, headers=req_headers, content=data)
        if response.status_code != 200:
            log("ERROR", f"GetLoginData HTTP {response.status_code}")
            return None

        res_proto = PorTs_pb2.GetLoginData()
        try:
            res_proto.ParseFromString(response.content)
        except Exception:
            pass

        dict_res = {}
        try:
            parsed = Parser().parse(response.content.hex())
            dict_res = await parse_results(parsed)
        except Exception:
            pass
        return res_proto, dict_res
    except Exception as e:
        log("ERROR", f"GetLoginData error: {e}")
        return None


async def do_login(uid, password, region_pref="BD"):
    async with httpx.AsyncClient(verify=False, timeout=15.0) as client_http:
        log("NET", "Fetching version configuration...")
        vc = await version_config(client_http, region_pref)
        if not vc:
            log("ERROR", "Version configuration failed.")
            return None
        release_version, client_version, server_url = vc
        log("OK", f"Version: {client_version} | Release: {release_version}")

        log("NET", "Requesting guest access token...")
        tg = await get_access_token(client_http, uid, password)
        if not tg:
            log("ERROR", "Failed to obtain access token (check UID/password or request status).")
            return None
        open_id, access_token, platform = tg
        log("OK", "Access token received successfully.")

        log("INFO", "Building MajorLogin payload...")
        payload = await build_majorlogin_payload(open_id, access_token, platform, client_version, for_getlogin=False)
        if not payload:
            log("ERROR", "Failed to build MajorLogin payload.")
            return None

        log("NET", "Sending MajorLogin request...")
        major_res = await send_majorlogin(client_http, payload, release_version, server_url)
        if not major_res or not major_res.account_uid:
            log("ERROR", "MajorLogin was rejected by the server.")
            return None
        log("OK", f"Account UID received: {major_res.account_uid}")

        log("NET", "Sending GetLoginData request...")
        getlogin_payload = await build_majorlogin_payload(open_id, access_token, platform, client_version, for_getlogin=True) or payload
        gl = await send_getlogin(client_http, getlogin_payload, major_res.url, major_res.token, release_version)
        if not gl:
            log("ERROR", "GetLoginData failed.")
            return None
        res_proto, dict_res = gl
        log("OK", "Login data received successfully.")

        online_addr = res_proto.Online_IP_Port or get_proto_field(dict_res, 14, "0.0.0.0:0")
        if ':' in online_addr:
            online_ip, online_port = online_addr.split(":")
        else:
            online_ip, online_port = "0.0.0.0", "0"

        chat_addr = res_proto.AccountIP_Port or get_proto_field(dict_res, 32, online_addr)
        if ':' in chat_addr:
            chat_ip, chat_port = chat_addr.split(":")
        else:
            chat_ip, chat_port = online_ip, online_port

        print_box("DIABLO — Login Successful", [
            ("Bot UID",      major_res.account_uid),
            ("Account Name", res_proto.AccountName or "Unknown"),
            ("Region",       major_res.region or region_pref),
            ("Guild ID",     res_proto.Clan_ID or 0),
            ("Online",       f"{online_ip}:{online_port}"),
            ("Chat",         f"{chat_ip}:{chat_port}"),
            ("Server",       major_res.url),
        ])

        return {
            "bot_uid":      str(major_res.account_uid),
            "token":        major_res.token,
            "region":       major_res.region or region_pref,
            "key":          major_res.key or AES_KEY,
            "iv":           major_res.iv or AES_IV,
            "timestamp":    major_res.timestamp or int(time.time()),
            "online_ip":    online_ip,
            "online_port":  online_port,
            "chat_ip":      chat_ip,
            "chat_port":    chat_port,
            "account_name": res_proto.AccountName or "Unknown",
            "clan_id":      res_proto.Clan_ID or 0,
            "clan_data":    res_proto.Clan_Compiled_Data or "",
            "server_url":   major_res.url or DEFAULT_CLIENT_URL,
        }


# ===============================================================
#                    Utility Functions
# ===============================================================

def get_random_color():
    colors = [
        "[FF0000]", "[00FF00]", "[0000FF]", "[FFFF00]", "[FF00FF]", "[00FFFF]", "[FFFFFF]", "[FFA500]",
        "[A52A2A]", "[800080]", "[000000]", "[808080]", "[C0C0C0]", "[FFC0CB]", "[FFD700]", "[ADD8E6]",
        "[90EE90]", "[D2691E]", "[DC143C]", "[00CED1]", "[9400D3]", "[F08080]", "[20B2AA]", "[FF1493]",
        "[7CFC00]", "[B22222]", "[FF4500]", "[DAA520]", "[00BFFF]", "[00FF7F]", "[4682B4]", "[6495ED]",
        "[5F9EA0]", "[DDA0DD]", "[E6E6FA]", "[B0C4DE]", "[556B2F]", "[8FBC8F]", "[2E8B57]", "[3CB371]",
        "[6B8E23]", "[808000]", "[B8860B]", "[CD5C5C]", "[8B0000]", "[FF6347]", "[FF8C00]", "[BDB76B]",
    ]
    return random.choice(colors)


def build_ob55_online_auth(account_uid, token, kts, key, iv):
    token_bytes = token.encode("utf-8")
    cipher = AES.new(key, AES.MODE_CBC, iv)
    enc_token = cipher.encrypt(pad(token_bytes, 16))
    opcode = bytes.fromhex("830c")
    uid_bytes = int(account_uid).to_bytes(8, byteorder="big")
    kts_bytes = int(kts).to_bytes(4, byteorder="big")
    len_bytes = len(enc_token).to_bytes(8, byteorder="big")
    return opcode + uid_bytes + kts_bytes + len_bytes + enc_token, enc_token


def create_auth_token_chat(account_id, jwt_token, timestamp, key, iv):
    try:
        K = bytes.fromhex(key) if isinstance(key, str) else key
        V = bytes.fromhex(iv) if isinstance(iv, str) else iv
        jwt_bytes = jwt_token.encode('utf-8')
        ct = AES.new(K, AES.MODE_CBC, V).encrypt(pad(jwt_bytes, AES.block_size))
        uid_b = int(account_id).to_bytes(8, 'big')
        ts_b = int(timestamp).to_bytes(4, 'big')
        len_b = len(ct).to_bytes(4, 'big')
        header = bytes.fromhex('6d19') + uid_b + ts_b + len_b
        return (header + ct).hex()
    except Exception as e:
        print_tag(f"Chat auth token error: {e}", "red")
        return None


async def cHTypE(H):
    if not H:
        return 'Squid'
    elif H == 1 or H == 3:
        return 'CLan'
    elif H == 2:
        return 'PrivaTe'
    return 'Squid'


async def DecodeWhisperMessage(hex_packet):
    packet = bytes.fromhex(hex_packet)
    proto = DEcwHisPErMsG_pb2.DecodeWhisper()
    proto.ParseFromString(packet)
    return proto


async def GeTSQDaTa(D):
    try:
        return D['5']['data']['1']['data'], D['5']['data']['17']['data'], D['5']['data']['31']['data']
    except KeyError:
        return None, None, None


async def get_colorful_message(message_text, message_number):
    color_palette = [
        "FF0000", "FFFF00", "0000FF", "FF00FF", "00FFFF", "FFA500",
        "FF1493", "00FF7F", "7B68EE", "FF66CC", "00CED1", "FF69B4",
        "32CD32", "9370DB", "FF4500", "1E90FF", "ADFF2F", "FF6347",
    ]
    color_index = (message_number - 1) % len(color_palette)
    return f"[C][B][{color_palette[color_index]}]{message_text}"


# ===============================================================
#                    Packet Builders
# ===============================================================

async def SEndMsG(H, message, Uid, chat_id, key, iv):
    TypE = await cHTypE(H)
    if TypE == 'Squid':
        msg_packet = await xSEndMsgsQ(message, chat_id, key, iv, region or "BD")
    elif TypE == 'CLan':
        msg_packet = await xSEndMsg(message, 1, chat_id, chat_id, key, iv)
    elif TypE == 'PrivaTe':
        msg_packet = await xSEndMsg(message, 2, Uid, Uid, key, iv)
    return msg_packet


async def SEndPacKeT(OnLinE, ChaT, TypE, PacKeT):
    if TypE == 'ChaT' and ChaT:
        whisper_writer.write(PacKeT)
        await whisper_writer.drain()
    elif TypE == 'OnLine':
        online_writer.write(PacKeT)
        await online_writer.drain()
    else:
        return 'Unsupported'


async def safe_send_message(chat_type, message, target_uid, chat_id, key, iv, max_retries=3):
    for attempt in range(max_retries):
        try:
            P = await SEndMsG(chat_type, message, target_uid, chat_id, key, iv)
            await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
            return True
        except Exception:
            if attempt < max_retries - 1:
                await asyncio.sleep(0.5)
    return False


# ===============================================================
#      DOT .S1 - .S11 Handlers (9 Special Packet Commands)
# ===============================================================

async def handle_dot_s1(uid, chat_id, key, iv, region_code, chat_type, bot_uid_val):
    """`.S1` — Battle Royale group invite."""
    try:
        bot_nick = globals().get('bot_nickname', 'DIABLO')
        pkt = await S1_GroupInvitePacket(uid, chat_id, chat_type, key, iv, region_code, bot_uid_val, bot_nick)
        if pkt and whisper_writer:
            whisper_writer.write(pkt)
            await whisper_writer.drain()
            print_tag(".S1 — Battle Royale invite sent", "green")
            await safe_send_message(chat_type, "[B][C][00FF00].S1 — Battle Royale invite sent!", uid, chat_id, key, iv)
            return True
        return False
    except Exception as e:
        print_tag(f".S1 error: {e}", "red")
        return False


async def handle_dot_s2(uid, chat_id, key, iv, region_code, chat_type, bot_uid_val):
    """`.S2` — BR Ranked invite."""
    try:
        bot_nick = globals().get('bot_nickname', 'DIABLO')
        pkt = await S2_BrRankInvitePacket(uid, chat_id, chat_type, key, iv, region_code, bot_uid_val, bot_nick)
        if pkt and whisper_writer:
            whisper_writer.write(pkt)
            await whisper_writer.drain()
            print_tag(".S2 — BR Rank invite sent", "green")
            await safe_send_message(chat_type, "[B][C][00FF00].S2 — BR Rank invite sent!", uid, chat_id, key, iv)
            return True
        return False
    except Exception as e:
        print_tag(f".S2 error: {e}", "red")
        return False


async def handle_dot_s3(uid, chat_id, key, iv, region_code, chat_type, bot_uid_val):
    """`.S3` — Room recruit card."""
    try:
        bot_nick = globals().get('bot_nickname', 'DIABLO')
        pkt = await S3_RoomRecruitPacket(uid, chat_id, chat_type, key, iv, region_code, bot_uid_val, bot_nick)
        if pkt and whisper_writer:
            whisper_writer.write(pkt)
            await whisper_writer.drain()
            print_tag(".S3 — Room recruit sent", "green")
            await safe_send_message(chat_type, "[B][C][00FF00].S3 — Room recruit sent!", uid, chat_id, key, iv)
            return True
        return False
    except Exception as e:
        print_tag(f".S3 error: {e}", "red")
        return False


async def handle_dot_s4(uid, chat_id, key, iv, region_code, chat_type, bot_uid_val):
    """`.S4` — Invisible Royale invite."""
    try:
        bot_nick = globals().get('bot_nickname', 'DIABLO')
        pkt = await S4_InvisibleRoyalPacket(uid, chat_id, chat_type, key, iv, region_code, bot_uid_val, bot_nick)
        if pkt and whisper_writer:
            whisper_writer.write(pkt)
            await whisper_writer.drain()
            print_tag(".S4 — Invisible Royale sent", "green")
            await safe_send_message(chat_type, "[B][C][00FF00].S4 — Invisible Royale sent!", uid, chat_id, key, iv)
            return True
        return False
    except Exception as e:
        print_tag(f".S4 error: {e}", "red")
        return False


async def handle_dot_s5(uid, chat_id, key, iv, region_code, chat_type, bot_uid_val):
    """`.S5` — Guild invite card."""
    try:
        bot_nick = globals().get('bot_nickname', 'DIABLO')
        pkt = await S5_GuildInvitePacket(uid, chat_id, chat_type, key, iv, region_code, bot_uid_val, bot_nick)
        if pkt and whisper_writer:
            whisper_writer.write(pkt)
            await whisper_writer.drain()
            print_tag(".S5 — Guild invite sent", "green")
            await safe_send_message(chat_type, "[B][C][00FF00].S5 — Guild invite sent!", uid, chat_id, key, iv)
            return True
        return False
    except Exception as e:
        print_tag(f".S5 error: {e}", "red")
        return False


async def handle_dot_s6(uid, chat_id, key, iv, region_code, chat_type, bot_uid_val):
    """`.S6` — HUD layout share."""
    try:
        bot_nick = globals().get('bot_nickname', 'DIABLO')
        pkt = await S6_HudSharePacket(uid, chat_id, chat_type, key, iv, region_code, bot_uid_val, bot_nick)
        if pkt and whisper_writer:
            whisper_writer.write(pkt)
            await whisper_writer.drain()
            print_tag(".S6 — HUD share sent", "green")
            await safe_send_message(chat_type, "[B][C][00FF00].S6 — HUD share sent!", uid, chat_id, key, iv)
            return True
        return False
    except Exception as e:
        print_tag(f".S6 error: {e}", "red")
        return False


async def handle_dot_s7(uid, chat_id, key, iv, region_code, chat_type, bot_uid_val):
    """`.S7` — Craftland map share."""
    try:
        bot_nick = globals().get('bot_nickname', 'DIABLO')
        pkt = await S7_CraftlandMapPacket(uid, chat_id, chat_type, key, iv, region_code, bot_uid_val, bot_nick)
        if pkt and whisper_writer:
            whisper_writer.write(pkt)
            await whisper_writer.drain()
            print_tag(".S7 — Craftland map sent", "green")
            await safe_send_message(chat_type, "[B][C][00FF00].S7 — Craftland map sent!", uid, chat_id, key, iv)
            return True
        return False
    except Exception as e:
        print_tag(f".S7 error: {e}", "red")
        return False


async def handle_dot_s8(uid, chat_id, key, iv, region_code, chat_type, bot_uid_val):
    """`.S8` — Invisible buff card."""
    try:
        bot_nick = globals().get('bot_nickname', 'DIABLO')
        pkt = await S8_InvisibleBuffPacket(uid, chat_id, chat_type, key, iv, region_code, bot_uid_val, bot_nick)
        if pkt and whisper_writer:
            whisper_writer.write(pkt)
            await whisper_writer.drain()
            print_tag(".S8 — Invisible buff sent", "green")
            await safe_send_message(chat_type, "[B][C][00FF00].S8 — Invisible buff sent!", uid, chat_id, key, iv)
            return True
        return False
    except Exception as e:
        print_tag(f".S8 error: {e}", "red")
        return False


async def handle_dot_s11(uid, chat_id, key, iv, region_code, chat_type, bot_uid_val):
    """`.S11` — Relay Mart discount share."""
    try:
        bot_nick = globals().get('bot_nickname', 'DIABLO')
        pkt = await S11_DiscountSharePacket(uid, chat_id, chat_type, key, iv, region_code, bot_uid_val, bot_nick)
        if pkt and whisper_writer:
            whisper_writer.write(pkt)
            await whisper_writer.drain()
            print_tag(".S11 — Relay Mart discount sent", "green")
            await safe_send_message(chat_type, "[B][C][00FF00].S11 — Relay Mart discount share sent!", uid, chat_id, key, iv)
            return True
        return False
    except Exception as e:
        print_tag(f".S11 error: {e}", "red")
        return False


# ===============================================================
#              Squad / Invite / Animation Packets
# ===============================================================

async def Fixed_ChangeSquad(size, uid, K, V, region_code):
    fields = {
        1: 17,
        2: {1: int(uid), 2: 1, 3: int(size - 1), 4: 62, 5: "\u001a", 8: 5, 13: 329},
    }
    if region_code.lower() == "ind":
        packet = '0514'
    elif region_code.lower() == "bd":
        packet = "0519"
    else:
        packet = "0515"
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), packet, K, V)


async def Fixed_SendInvite(size, target_uid, K, V, region_code):
    fields = {
        1: 2,
        2: {1: int(target_uid), 2: region_code.upper(), 4: int(size)},
    }
    if region_code.lower() == "ind":
        packet = '0514'
    elif region_code.lower() == "bd":
        packet = "0519"
    else:
        packet = "0515"
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), packet, K, V)


async def JoinSq_original(code, K, V):
    skinz = {
        1: 4,
        2: {
            4: r"\u0001\u0007\t\n\u000b\u0012\u0019 '",
            5: str(code),
            6: 6,
            8: 1,
            9: {
                1: "08FFF3BE903F27DF0203110111110000006B0003006800169194106F13CF106E4676251411010404dfe9e8b5ca3ca4f96a3119c00000004f03060301cacfa16d",
                2: 130,
                3: r"tY_S\u0013\b\u0001M\u0002\u0000T\u0000\u0005\u000e\b\t\u0002\u0000\u0003U\u0003\u0001V\u000fR\u000e\tRQ\u0002\u0004\u0005US\u0003XS\u0005\u0001\u0002\u0011\u0001\u0002JuTAEN\u001e\u0002\u001c\u0002\u001f\u0013\b\u0003M\u001cDbz_Q@}p_QOgsC\u001dYVI\u0004UAAj_ga\u0004\u0012\u0000K\u001d\u0007_t\u0019b\bCx\u0002UeGat\u001fTTCBLER`\u0006\u0001\r\f\u0012\u0006\u0005N^^\u0002acH~r\u0004_\u0003RO|\u000bcd_@~`Rnqrgh\n\u0015\nL\\Nh\u0000~G\u000et\u0000eb]VQ\u0006t^F[ZIGxCdZD\u000b\u0011\u0002OA~LP@\u000fcSDyATQApaT^{|wa]\\\u0001E\u000f\u0013\nJfxve}\u0004J\u0003c{YL\u0007^^yDYQf\bhe\u0005_wg\r\u0010\u0007\bEHpX@||\u0002Z\\uTGyA\u0001JP\u0005t~VkTE\u0000J\\\u000b\u0013\nMr\u0018zTzK}qE]vnvwROuheYvwduvQ\r\u001a\u0005M\u0006z\u001dfXfzvHFc~dXUz}O\u001aB\u0005t\u0002i\u001co_\u0004\u0012\u0003\u0007J\u0006b\u0003\u000eqlfvbEstgu~wB\u0001v@`yI\u0002ZPx\f\u0014\u0003NR\u0002yBZvuD_cd\u0004q]lH]\u0007bD}pCe\t\u0004t\n",
                4: "w^_R",
                6: 11,
                7: r"\u0014\u0004aqrg\u0015\u0013",
                8: DEFAULT_CLIENT_VERSION,
                9: 3,
                10: 2,
                11: "\u0003bbSQ6wxegh9qAdV2KyoVleA17yPmYF+yTnOrl+JMknmppeUBe5ZsiHueP2mZZ4KOs6b2Ail1S9z3qIeU9hGFZ2M6PP39/zjIc/RFVPAkgDagySswMVmYaPhkzU5IqNPow2843fyQUz9xI10NdMhl1WiI4Y6wCXBotiUS9wSgujQ4j0fWXUyklCxBWo8r27hyoGSVrPdTPXFMnJJpPRRFFmWqc3fWvMg+BNfxSRJOZRSrkzG0nNvSIJ4uZB2pqAlHIPEYx7bI6zsgwUVDiLZJKTUTyuCGbOd1DegDUFfazFesTG1LJknT5WhgzCsrBIy+f2l+LeJe5DW7wEwNaHambM7ECXcJcLIhB9kJJsW0tFvXkk3HSdcQ8N1K6wjSKWhpkW0kV8Zrjj0jkhS/7AZ6T9GJRIA827YDtTorBvbx1UkXjYrqYI1nSa2GaMexGnqlurc5DE3v1R+mUBI9GqmjEPgTSYVBxyeCdQMHaMXGtspAhvkiO84ToU87sP45pylDEfFOVoc/rcmdzWeqlYPsv6txKRtIHcb0cO+MoVShoU8ZUVRDF3znbqzVrscPIfplBaa79lwvQqzRubLl9XY=",
            },
            11: {1: "IDC4", 2: 281, 3: "ME"},
            13: "en",
            16: "7OR\u0019",
            20: r"\b\u0015",
            27: r"\bH\u0010\u0003",
        },
    }
    return await GeneRaTePk((await CrEaTe_ProTo(skinz)).hex(), '0515', K, V)


async def accept_squad_invite(uid, code, K, V, region_code):
    fields = {
        1: 4,
        2: {
            1: int(uid),
            3: int(uid),
            4: r"rYUW\u0017\t\u0007NR\u000f\u0005\u0004\\W\u0002\u000fV\u0004TPQ\u0003\u000f\u0005\u0004]\u0005\u000b\u0000\u0002W\u0005\r\nVY\u0004\u0007\u0007\u0007\u0017\u0001\bNQ\fS\u0005\u000e\u0006\f\u0005\rT\u0002\r\u0000TS\u0007U\u0004X\u0006RY\u0005\u0003\u0003SW\u0000\u000eQ\u0000^\u0014\u0003\u0004JXS\u000f\u0000g{gqfePblEZJp{_xU\bmQW\f\u0007\u000f\u0015\u0007H\\U^CHXh@Ax`\u000f~\rPN~Nz\\\u001fr_ckPU\u000b\u0015\u0005\u0003Ekfp\u07fcY\u0001nWV\u0002\u0005azE~N\u0007HTg\u0007w}@\u0002{\t\u0013\u0001NeNP]DUf|]ugINs{\u0001\\rAgB_\u0004fA]\u0004\r\u001a\u0000HpOv\\\u0005|gS\u0019\\A\u07fWW\u0003\u07fTqFGi\u0004Qr\u0019dW\u0004\u0011\rD\u0002yeZ]A\u0016a\u0007Ungeg\u0007E\\P\u001b\u000b\u0004\u0005dd\ff\r\u000f\u0017\t\u000fNRyZd\u0012tZ\fe\u0007AGv\u07fw]{P\u001c\u07f\u000ff\u0005ZJK\u0004\u0005\u0014\u0001Jgq\u001frymsB\u0001\u000fd`\u001bj~[}\u0004SDZ|IxKB\u0000\n\u0011\u0002J^`tjYN\u0007WQdE[PQ\u0002_{VP`S\t\u07f\u001dP\n\u000f\u000f\u0015\u0004\u0004L{V\u0003@yP[rgJ{Hpk\u0001\u000bw\u0001Agt_\u0003HxPc\u000b\u0017\u0005E`y\ngWoy\u0006S{A\u001b``Y\u0002Xzw}dDWOKsg\t\u0013\u000eNf\u000e\\`\u0005AwJc\u0003BM\u0001^\u0000R\u0002Qoh]tbS~`G\r\u001a\u0004HibAQ\u000f^XNt~kDUWaeaNqcLQ]Py[G\u0004",
            8: 1,
            9: {
                1: "08FBA33CFF105FDD02030A01111100000003000100020000B687046B0D6D2083467625141101030175a63c900e748c3f6a311e04000000ff00040202cacfa16d",
                2: 197,
                3: "735154531406054a035305025a0e50560f5100040250020f5e0401520653000303505e0d520302501500064d705548424e1f051a001e12040a441d45677f5a56477574565e4f6274451d585849005a4f456d5b64670c1400496d017842740c670100040069536e72586c02016e657e566b524403081500044d0d515b637f757c19095c7c510b00417f565e5e066f5b584d6e02400a160e4d58496d0177400e750763605c575d0f7d5f475e5f4c407f4b60534b0b140549751e66407a4860726e44400e6103557e515c646f43577106077b60051b0f4b4e474e58457e4f615c01406000051e0361516e7b67614e040102540c1609004a0e40730f62517f446a135179507e706850547f7e7a67795553597c0a1206445b456640046265725c4d505d446d50737b7c42035970486370645e0b12034d506f5c7a1c554f574b0e765a0f0a7364505203477569456c6c420f0a1604014b647149136c186f795f5d78755e550e7842545e53747b08705f7f5d0a14004a08666b5a5b5f00045c7f5e584d72584262705f56055c61475564790515004b76514178587f52797a0f077a070953507d7f4d784f794f667b4256081b0e4a75627d4778417a06717574747c4c78557b4b7a0a697f0e714573600a",
                4: "{Y_R",
                6: 13,
                7: "1c6f017306741513",
                8: DEFAULT_CLIENT_VERSION,
                9: 2,
                10: 1,
                11: "036262535136784d584e38742b416456324b796f566c6537392f763672324d4773683377706379634f6b6b6f7447397934523930517432797246474c464c624c777a7747344d4d5257623146756d2b6556777a62597736743973492b787059612f55596e43465a59485235713348705830306c485a6f3632565145574e7145705866414c38734a754646575247386d376f5444566a4c484c576e714c52576f4e653236437a734c346a4144482b71694b55384d71476c5936546669544863716c487a345568463869396a365233366d49774b71746c36714f797568513854367945714b69742f45466d2b3636634b787649304f384d6c41385166454b6253467366477a2f30684e6a543873305369722f3962635a2f4679376c752f61632f366765704d415734566b442b36374f535756473665377a775a79312b797a42334b70632b7571782b577437414d39727761644439575765704570567849526d66654f5847627775787a68574b5664344c49586f415a364b387063647450627953575857455135706a542b653669365a2f6177444a3179356f774d5a534f64487262392b7877424a4d444f7848565a7a483372547a30314a316738517675466b656c3042433746473630683456427041494457487956684e794b4f5145507139467a4a6272686b316146306768766578512f6a2f484767426a5268675134645243372b477a5a687a2b77505967376454746f2b494d56363774642b54435653314234346b4148395a6d415872763758615941626477644e664f533170484875736b7336346f72463452534d3772656345417661484e61484854314c5545686e786a5a616d4d4f303d",
            },
            10: str(code),
            11: {1: "IDC3", 2: 84, 3: region_code.upper() if region_code else "BD"},
            13: "en",
            16: "374f5219",
            20: {1: 21},
            23: "a_1477547277882450725",
            27: {1: 2, 2: 8},
        },
    }
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0515', K, V)


async def leave_channel_req(channel_id, channel_type, key, iv):
    fields = {1: 4, 2: {1: int(channel_id), 2: int(channel_type), 3: "en"}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '1215', key, iv)


async def animation_packet(animation_id, key, iv):
    fields = {1: 88, 2: {1: {1: int(animation_id)}}}
    packet_hex = (await CrEaTe_ProTo(fields)).hex()
    encrypted = await encrypt_packet(packet_hex, key, iv)
    pl = len(encrypted) // 2
    hl = format(pl, 'x')
    final = "051500" + "0" * (6 - len(hl)) + hl + encrypted
    return bytes.fromhex(final)


async def Look_Changer(bundle_id, key, iv, look_type=1, region_code="bd"):
    fields = {1: 88, 2: {1: {1: bundle_id, 2: look_type}, 2: 2}}
    packet_hex = (await CrEaTe_ProTo(fields)).hex()
    encrypted = await encrypt_packet(packet_hex, key, iv)
    hl = await DecodE_HeX(len(encrypted) // 2)
    if region_code.lower() == "ind":
        pt = "0514"
    elif region_code.lower() == "bd":
        pt = "0519"
    else:
        pt = "0515"
    if len(hl) == 2:
        h = f"{pt}000000"
    elif len(hl) == 3:
        h = f"{pt}00000"
    elif len(hl) == 4:
        h = f"{pt}0000"
    elif len(hl) == 5:
        h = f"{pt}000"
    else:
        h = f"{pt}000000"
    return bytes.fromhex(h + hl + encrypted)


# ===============================================================
#              Badge Packet & Command Handler
# ===============================================================

async def request_join_with_badge(target_uid, badge_value, key, iv, region_code="BD"):
    try:
        avatar_id = int(await xBunnEr())
        fields = {
            1: 33,
            2: {
                1: int(target_uid),
                2: region_code.upper(),
                3: 1,
                4: 1,
                5: bytes([1, 7, 9, 10, 11, 18, 25, 26, 32]),
                6: "DIABLO",
                7: 330,
                8: 1000,
                10: region_code.upper(),
                11: bytes([
                    49, 97, 99, 52, 98, 56, 48, 101, 99, 102, 48, 52, 55, 56,
                    97, 52, 52, 50, 48, 51, 98, 102, 56, 102, 97, 99, 54, 49,
                    50, 48, 102, 53,
                ]),
                12: 1,
                13: int(target_uid),
                14: {
                    1: 2203434355,
                    2: 8,
                    3: b"\x10\x15\x08\x0A\x0B\x13\x0C\x0F\x11\x04\x07\x02\x03\x0D\x0E\x12\x01\x05\x06",
                },
                16: 1,
                17: 1,
                18: 312,
                19: 46,
                23: bytes([16, 1, 24, 1]),
                24: avatar_id,
                26: {},
                27: {1: 11, 2: int(bot_uid) if bot_uid else 12999994075, 3: 9999},
                28: {},
                31: {1: 1, 2: int(badge_value)},
                32: int(badge_value),
                34: {
                    1: int(target_uid),
                    2: 8,
                    3: b"\x0F\x06\x15\x08\x0A\x0B\x13\x0C\x11\x04\x0E\x14\x07\x02\x01\x05\x10\x03\x0D\x12",
                },
            },
            10: "en",
            13: {2: 1, 3: 1},
        }
        proto_hex = (await CrEaTe_ProTo(fields)).hex()
        if region_code.lower() == "ind":
            pt = "0514"
        elif region_code.lower() == "bd":
            pt = "0519"
        else:
            pt = "0515"
        return await GeneRaTePk(proto_hex, pt, key, iv)
    except Exception as e:
        print_tag(f"Badge packet error: {e}", "red")
        return None


async def handle_badge_command(cmd, inPuTMsG, uid, chat_id, key, iv, region_code, chat_type):
    parts = inPuTMsG.strip().split()
    badge_name = {
        "s1": "Craftland Badge",
        "s2": "New V-Badge",
        "s3": "Moderator Badge",
        "s4": "Small V-Badge",
        "s5": "Pro Badge",
    }.get(cmd, "Badge")

    if len(parts) < 2:
        msg = (
            f"[B][C][FFD700]✦ DIABLO ✦\n"
            f"[B][C][FFFFFF]{badge_name}\n"
            f"[B][C][00FFFF]Usage: /{cmd} <uid>"
        )
        await safe_send_message(chat_type, msg, uid, chat_id, key, iv)
        return

    target_uid = parts[1].strip()
    if not target_uid.isdigit():
        msg = "[B][C][FF0000]✦ DIABLO ✦\n[B][C][FFFFFF]Please enter digits only."
        await safe_send_message(chat_type, msg, uid, chat_id, key, iv)
        return

    badge_value = BADGE_VALUES.get(cmd, 1048576)

    proc = (
        f"[B][C][00FFFF]✦ DIABLO ✦\n"
        f"[B][C][FFFFFF]Sending {badge_name}...\n"
        f"[B][C][FFFFFF]Target UID: {target_uid}"
    )
    await safe_send_message(chat_type, proc, uid, chat_id, key, iv)

    try:
        pkt = await request_join_with_badge(target_uid, badge_value, key, iv, region_code)
        if pkt:
            for _ in range(5):
                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', pkt)
                await asyncio.sleep(0.2)
            ok = (
                f"[B][C][00FF00]✦ DIABLO ✦\n"
                f"[B][C][FFFFFF]Sent: {badge_name}\n"
                f"[B][C][FFFFFF]Target UID: {target_uid}\n"
                f"[B][C][FFFFFF]Count: 5x"
            )
            await safe_send_message(chat_type, ok, uid, chat_id, key, iv)
        else:
            fail = "[B][C][FF0000]✦ DIABLO ✦\n[B][C][FFFFFF]Failed to build badge packet."
            await safe_send_message(chat_type, fail, uid, chat_id, key, iv)
    except Exception as e:
        err = f"[B][C][FF0000]✦ DIABLO ✦\n[B][C][FFFFFF]Error: {str(e)[:30]}"
        await safe_send_message(chat_type, err, uid, chat_id, key, iv)


# ===============================================================
#                    OB55 API Calls
# ===============================================================

async def send_friend_request(target_uid, token, region_code):
    try:
        encrypted_id = Encrypt_ID(target_uid)
        payload = f"08a7c4839f1e10{encrypted_id}1801"
        ep = await aes_encrypt(bytes.fromhex(payload), AES_KEY, AES_IV)
        url = f"{bot_server_url.rstrip('/')}/RequestAddingFriend"
        headers = build_game_headers(DEFAULT_RELEASE_VERSION, token=token)
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=ep, ssl=False) as r:
                return (True, "Friend request sent!") if r.status == 200 else (False, f"Status: {r.status}")
    except Exception as e:
        return False, f"Error: {str(e)}"


async def remove_friend(target_uid, token, region_code):
    try:
        import RemoveFriend_Req_pb2
        msg = RemoveFriend_Req_pb2.RemoveFriend()
        msg.AuthorUid = int(bot_uid or admin_uid)
        msg.TargetUid = int(target_uid)
        eb = await aes_encrypt(msg.SerializeToString(), AES_KEY, AES_IV)
        url = f"{bot_server_url.rstrip('/')}/RemoveFriend"
        headers = build_game_headers(DEFAULT_RELEASE_VERSION, token=token)
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=eb, headers=headers, ssl=False) as r:
                return (True, "Friend removed!") if r.status == 200 else (False, f"Status: {r.status}")
    except Exception as e:
        return False, f"Error: {str(e)}"


async def get_account_info_direct(player_id, token, server_url=None):
    """Fetch player info directly from OB55 /GetAccountInfoByAccountID endpoint."""
    try:
        base = (server_url or bot_server_url or DEFAULT_CLIENT_URL).rstrip('/')
        url = f"{base}/GetAccountInfoByAccountID"
        raw_pb = _pb_field(1, int(player_id)) + _pb_field(2, 4)
        enc_body = await aes_encrypt(raw_pb, AES_KEY, AES_IV)
        headers = build_game_headers(DEFAULT_RELEASE_VERSION, token=token)
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=enc_body, ssl=False, timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status != 200:
                    return False, f"HTTP {r.status}"
                raw = await r.read()
                if not raw:
                    return False, "Empty response"
                pb = _decode_pb_raw(raw)
                return True, {
                    "accountId": pb.get(1, player_id),
                    "nickname": pb.get(3, "Unknown"),
                    "region": pb.get(5, "Unknown"),
                    "level": pb.get(6, 0),
                    "exp": pb.get(7, 0),
                    "liked": pb.get(21, 0),
                    "lastLoginAt": pb.get(24, 0),
                    "createAt": pb.get(44, 0),
                }
    except Exception as e:
        return False, f"Error: {str(e)}"


async def fuzzy_search_account(query_text, token, server_url=None):
    """Search accounts by name/UID via OB55 /FuzzySearchAccountByName endpoint."""
    try:
        base = (server_url or bot_server_url or DEFAULT_CLIENT_URL).rstrip('/')
        url = f"{base}/FuzzySearchAccountByName"
        raw_pb = _pb_field(1, str(query_text))
        enc_body = await aes_encrypt(raw_pb, AES_KEY, AES_IV)
        headers = build_game_headers(DEFAULT_RELEASE_VERSION, token=token)
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=enc_body, ssl=False, timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status != 200:
                    return False, f"HTTP {r.status}"
                raw = await r.read()
                if not raw:
                    return False, "No results found"
                parsed = Parser().parse(raw.hex())
                data = await parse_results(parsed)
                return True, data
    except Exception as e:
        return False, f"Error: {str(e)}"


async def check_banned(player_id):
    try:
        url = f"https://ff.garena.com/api/antihack/check_banned?lang=en&uid={player_id}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 15)",
            "Accept": "application/json",
            "referer": "https://ff.garena.com/en/support/",
            "x-requested-with": "B6FksShzIgjfrYImLpTsadjS86sddhFH",
        }
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, ssl=False) as r:
                if r.status == 200:
                    return True, await r.json()
                return False, f"Failed: HTTP {r.status}"
    except Exception as e:
        return False, f"Error: {str(e)}"


async def get_player_info(player_id):
    if ToKen:
        ok, direct = await get_account_info_direct(player_id, ToKen, bot_server_url)
        if ok:
            return True, {"direct": direct}
    try:
        url = f"https://nirob-x-info.vercel.app/info?uid={player_id}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, ssl=False, timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 200:
                    return True, await r.json()
                return False, f"Failed: HTTP {r.status}"
    except Exception as e:
        return False, f"Error: {str(e)}"


def format_player_info(data):
    if "direct" in data:
        d = data["direct"]
        created = datetime.fromtimestamp(d["createAt"]).strftime("%Y-%m-%d") if d.get("createAt") else "N/A"
        last_on = datetime.fromtimestamp(d["lastLoginAt"]).strftime("%Y-%m-%d %H:%M") if d.get("lastLoginAt") else "N/A"
        m1 = (
            f"[b][c]{get_random_color()} PLAYER INFO (DIABLO)\n"
            f"[b][c][FFFFFF]Name: {d.get('nickname', 'Unknown')}\n"
            f"[b][c][FFFFFF]UID: {d.get('accountId', '0')}\n"
            f"[b][c][FFFFFF]Region: {d.get('region', 'Unknown')}\n"
            f"[b][c][FFFFFF]Level: {d.get('level', 0)} (EXP: {d.get('exp', 0)})\n"
            f"[b][c][FFFFFF]Likes: {d.get('liked', 0)}\n"
            f"[b][c][FFFFFF]Created: {created} | Last Login: {last_on}"
        )
        return (m1,)

    basic = data.get("basicInfo", {})
    clan = data.get("clanBasicInfo", {})
    captain = data.get("captainBasicInfo", {})
    pet = data.get("petInfo", {})
    social = data.get("socialInfo", {})
    credit = data.get("creditScoreInfo", {})
    diamond = data.get("diamondCostRes", {})

    def x(v):
        return str(v) if v else "0"

    m1 = (
        f"[b][c]{get_random_color()} PLAYER INFO (DIABLO)\n"
        f"[b][c][FFFFFF]Name: {captain.get('nickname', basic.get('nickname', 'Unknown'))}\n"
        f"[b][c][FFFFFF]UID: {x(captain.get('accountId', basic.get('accountId', '0')))}\n"
        f"[b][c][FFFFFF]Likes: {x(captain.get('liked', basic.get('liked', '0')))}\n"
        f"[b][c][FFFFFF]Level: {captain.get('level', basic.get('level', '0'))}\n"
        f"[b][c][FFFFFF]Region: {captain.get('region', basic.get('region', 'Unknown'))}"
    )
    m2 = (
        f"[b][c]{get_random_color()} GUILD INFO\n"
        f"[b][c][FFFFFF]Guild: {clan.get('clanName', 'No Guild')}\n"
        f"[b][c][FFFFFF]Guild ID: {x(clan.get('clanId', '0'))}\n"
        f"[b][c][FFFFFF]Leader: {x(clan.get('captainId', 'Unknown'))}\n"
        f"[b][c][FFFFFF]Members: {clan.get('memberNum', '0')}/{clan.get('capacity', '0')}\n"
        f"[b][c][FFFFFF]Level: {clan.get('clanLevel', '0')}"
    )
    m3 = (
        f"[b][c]{get_random_color()} EXTRA INFO\n"
        f"[b][c][FFFFFF]Pet: {pet.get('name', 'N/A')} (Lv.{pet.get('level', 'N/A')})\n"
        f"[b][c][FFFFFF]Credit Score: {credit.get('creditScore', 'N/A')}\n"
        f"[b][c][FFFFFF]Diamonds: {diamond.get('diamondCost', 'N/A')}\n"
        f"[b][c][FFFFFF]Bio: {social.get('signature', 'N/A')}"
    )
    return m1, m2, m3


def format_check_result(data):
    try:
        inner = data.get("data", data) if isinstance(data, dict) else {}
        is_banned = inner.get("is_banned")
        if is_banned is not None:
            status = "BANNED" if is_banned else "NOT BANNED"
            period = inner.get("period", 0)
            return (
                f"[b][c]{get_random_color()} BAN CHECK (DIABLO)\n"
                f"[b][c][FFFFFF]Status: {status}\n"
                f"[b][c][FFFFFF]Duration: {period} days"
            )
        return (
            f"[b][c]{get_random_color()} BAN CHECK (DIABLO)\n"
            f"[b][c][FFFFFF]Type: {data.get('ban_type', 'Unknown')}\n"
            f"[b][c][FFFFFF]Duration: {data.get('ban_duration', 'Unknown')}"
        )
    except Exception as e:
        return f"[b][c]Error: {str(e)}"


# ===============================================================
#                    Evo Gun Emote Cycle Loop
# ===============================================================

async def evo_gun_cycle(uids, evo_ids_list, key, iv, region_code):
    global evo_cycle_running
    while evo_cycle_running:
        for emote_id in evo_ids_list:
            if not evo_cycle_running:
                break
            for uid_str in uids:
                try:
                    H = await Emote_k(int(uid_str), int(emote_id), key, iv, region_code)
                    await SEndPacKeT(whisper_writer, online_writer, 'OnLine', H)
                except Exception:
                    pass
            if evo_cycle_running:
                for _ in range(5):
                    if not evo_cycle_running:
                        break
                    await asyncio.sleep(1)
        if evo_cycle_running:
            await asyncio.sleep(2)


# ===============================================================
#                    Squad Welcome Message
# ===============================================================

WELCOME_DELAY = 3
_welcomed = {}


async def send_welcome(chat_code, key, iv):
    try:
        now = time.time()
        if now - _welcomed.get(chat_code, 0) < 60:
            return
        _welcomed[chat_code] = now
        await asyncio.sleep(WELCOME_DELAY)
        msg = (
            "[B][C][FFD700]Hello & Welcome!\n"
            "[B][C][FF00FF]Welcome to the DIABLO Premium Bot.\n"
            "[B][C][00FFFF]Type /help to see all available commands!"
        )
        await safe_send_message(0, msg, None, chat_code, key, iv)
    except Exception:
        pass


# ===============================================================
#                    TCP Online Server Handler
# ===============================================================

async def TcPOnLine(ip, port, key, iv, AutHToKen, reconnect_delay=0.5):
    global online_writer, whisper_writer, region, bot_uid
    while True:
        try:
            reader, writer = await asyncio.open_connection(ip, int(port))
            online_writer = writer
            token_bytes = bytes.fromhex(AutHToKen) if isinstance(AutHToKen, str) else AutHToKen
            writer.write(token_bytes)
            await writer.drain()
            print_tag(f"Connected to Online Server: {ip}:{port}", "green")
            while True:
                data = await reader.read(9999)
                if not data:
                    break
                hex_data = data.hex()
                if not hex_data.startswith("0500"):
                    continue
                try:
                    packet_json = json.loads(await DeCode_PackEt(hex_data[10:]))
                except Exception:
                    continue

                try:
                    if (
                        '5' in packet_json
                        and 'data' in packet_json['5']
                        and '1' in packet_json['5']['data']
                        and '8' in packet_json['5']['data']
                    ):
                        owner = packet_json['5']['data']['1']['data']
                        code = packet_json['5']['data']['8']['data']
                        print_tag(f"Squad invite received from: {owner}", "yellow")
                        join_pkt = await accept_squad_invite(owner, code, key, iv, region)
                        if join_pkt and online_writer:
                            await SEndPacKeT(whisper_writer, online_writer, 'OnLine', join_pkt)
                except Exception:
                    pass

                try:
                    uid_g, chat_code, squad_code = await GeTSQDaTa(packet_json)
                    if uid_g is not None:
                        INV_JOIN = await AutH_Chat(3, uid_g, chat_code, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'ChaT', INV_JOIN)
                        asyncio.create_task(send_welcome(uid_g, key, iv))
                except Exception:
                    pass

                try:
                    if packet_json.get('4', {}).get('data') == 8:
                        f5 = packet_json.get('5', {}).get('data', {})
                        if f5.get('2', {}).get('data') == 5:
                            chat_code = f5.get('17', {}).get('data')
                            if chat_code is not None:
                                LeAvE = await leave_channel_req(chat_code, 3, key, iv)
                                await SEndPacKeT(whisper_writer, online_writer, 'ChaT', LeAvE)
                                print_tag("Kicked from squad! Left chat channel.", "red")
                except Exception:
                    pass
            writer.close()
            await writer.wait_closed()
            online_writer = None
        except Exception as e:
            print_tag(f"Online server error ({ip}:{port}): {e}", "red")
            online_writer = None
        await asyncio.sleep(reconnect_delay)


# ===============================================================
#                    TCP Chat Server Handler
# ===============================================================

async def TcPChaT(ip, port, AutHToKen, key, iv, login_data, ready_event, region_code, reconnect_delay=0.5):
    global whisper_writer, online_writer, ToKen, bot_uid, bot_enabled
    global bot_nickname, bot_clan_id
    global evo_cycle_running, evo_cycle_task

    print_tag(f"{region_code} -> Connecting to Chat Server...", "cyan")
    while True:
        try:
            reader, writer = await asyncio.open_connection(ip, int(port))
            whisper_writer = writer
            bytes_payload = bytes.fromhex(AutHToKen) if isinstance(AutHToKen, str) else AutHToKen
            whisper_writer.write(bytes_payload)
            await whisper_writer.drain()
            ready_event.set()
            print_tag(f"Connected to Chat Server: {ip}:{port}", "green")

            clan_id = login_data.get("clan_id", 0)
            clan_data = login_data.get("clan_data", "")
            if clan_id:
                try:
                    pK = await AuthClan(int(clan_id), str(clan_data), key, iv)
                    if whisper_writer:
                        whisper_writer.write(pK)
                        await whisper_writer.drain()
                        print_tag(f"Guild authentication successful! Guild ID: {clan_id}", "green")
                except Exception as e:
                    print_tag(f"Guild authentication failed: {e}", "red")

            while True:
                data = await reader.read(9999)
                if not data:
                    break
                if not data.hex().startswith("120000"):
                    continue
                try:
                    response = await DecodeWhisperMessage(data.hex()[10:])
                    uid = response.Data.uid
                    chat_id = response.Data.Chat_ID
                    XX = response.Data.chat_type
                    inPuTMsG = response.Data.msg.lower()
                    msg_raw = response.Data.msg
                except Exception:
                    continue

                # -----------------------------------------------
                # .S1 / .S2 / .S3 / .S4 / .S5 / .S6 / .S7 / .S8 / .S11
                # -----------------------------------------------
                _cmd = msg_raw.strip()
                if _cmd == '.S1':
                    await handle_dot_s1(uid, chat_id, key, iv, region_code, XX, bot_uid)
                    continue
                elif _cmd == '.S2':
                    await handle_dot_s2(uid, chat_id, key, iv, region_code, XX, bot_uid)
                    continue
                elif _cmd == '.S3':
                    await handle_dot_s3(uid, chat_id, key, iv, region_code, XX, bot_uid)
                    continue
                elif _cmd == '.S4':
                    await handle_dot_s4(uid, chat_id, key, iv, region_code, XX, bot_uid)
                    continue
                elif _cmd == '.S5':
                    await handle_dot_s5(uid, chat_id, key, iv, region_code, XX, bot_uid)
                    continue
                elif _cmd == '.S6':
                    await handle_dot_s6(uid, chat_id, key, iv, region_code, XX, bot_uid)
                    continue
                elif _cmd == '.S7':
                    await handle_dot_s7(uid, chat_id, key, iv, region_code, XX, bot_uid)
                    continue
                elif _cmd == '.S8':
                    await handle_dot_s8(uid, chat_id, key, iv, region_code, XX, bot_uid)
                    continue
                elif _cmd == '.S11':
                    await handle_dot_s11(uid, chat_id, key, iv, region_code, XX, bot_uid)
                    continue

                if not bot_enabled and not inPuTMsG.strip().startswith('/on'):
                    if inPuTMsG.strip() != '/on':
                        continue

                # -----------------------------------------------
                # Help Menu
                # -----------------------------------------------
                if inPuTMsG.strip() in ("/help", "help", "bot help"):
                    help_boxes = [
                        """
[B][C][FFD700]═══════════════
[B][C][00FFFF]✿ DIABLO BOT ✿
[B][C][FFD700]═══════════════
[B][C][FF00FF]✿ 01 ┃ [00FF7F]SQUAD JOIN
[B][C][FF00FF]   └─ [00FFFF]/join <CODE>
[B][C][FFD700]✿ 02 ┃ [00FF7F]SQUAD EXIT
[B][C][FFD700]   └─ [00FFFF]/exit
[B][C][FF00FF]✿ 03 ┃ [00FF7F]3 PLAYER GROUP
[B][C][FF00FF]   └─ [00FFFF]/3
[B][C][FFD700]✿ 04 ┃ [00FF7F]5 PLAYER GROUP
[B][C][FFD700]   └─ [00FFFF]/5
[B][C][FF00FF]✿ 05 ┃ [00FF7F]6 PLAYER GROUP
[B][C][FF00FF]   └─ [00FFFF]/6
[B][C][FFD700]═══════════════""",
                        """
[B][C][FFD700]═══════════════
[B][C][00FFFF]✿ DIABLO BOT ✿
[B][C][FFD700]═══════════════
[B][C][FF00FF]✿ 01 ┃ [00FF7F]EVO EMOTE
[B][C][FF00FF]   └─ [00FFFF]/evo <UID> <NUMBER>
[B][C][FFD700]✿ 02 ┃ [00FF7F]EVO CYCLE
[B][C][FFD700]   └─ [00FFFF]/evos
[B][C][FF00FF]✿ 03 ┃ [00FF7F]STOP CYCLE
[B][C][FF00FF]   └─ [00FFFF]/sevos
[B][C][FFD700]✿ 04 ┃ [00FF7F]SEND BUNDLE
[B][C][FFD700]   └─ [00FFFF]/b <1-12>
[B][C][FF00FF]✿ 05 ┃ [00FF7F]EMOTE BY NAME
[B][C][FF00FF]   └─ [00FFFF]/e <NAME>
[B][C][FFD700]═══════════════""",
                        """
[B][C][FFD700]═══════════════
[B][C][00FFFF]✿ DIABLO BOT ✿
[B][C][FFD700]═══════════════
[B][C][FF00FF]✿ 01 ┃ [00FF7F]EMOTE BY NUMBER
[B][C][FF00FF]   └─ [00FFFF]<NUMBER>
[B][C][FFD700]✿ 02 ┃ [00FF7F]LOVE MESSAGE
[B][C][FFD700]   └─ [00FFFF]/love <NAME>
[B][C][FF00FF]✿ 03 ┃ [00FF7F]BANTER
[B][C][FF00FF]   └─ [00FFFF]/gali <NAME>
[B][C][FFD700]✿ 04 ┃ [00FF7F]ROAST
[B][C][FFD700]   └─ [00FFFF]/rt <NAME>
[B][C][FF00FF]✿ 05 ┃ [00FF7F]COMPLIMENT
[B][C][FF00FF]   └─ [00FFFF]/praisa <NAME>
[B][C][FFD700]✿ 06 ┃ [00FF7F]S5 PRO BADGE
[B][C][FFD700]   └─ [00FFFF]/s5 <UID>
[B][C][FFD700]═══════════════""",
                        """
[B][C][FFD700]═══════════════
[B][C][00FFFF]✿ DIABLO BOT ✿
[B][C][FFD700]═══════════════
[B][C][FF00FF]✿ 01 ┃ [00FF7F]LOVE LETTER
[B][C][FF00FF]   └─ [00FFFF]/later <NAME>
[B][C][FFD700]✿ 02 ┃ [00FF7F]LUCK
[B][C][FFD700]   └─ [00FFFF]/luck <NAME>
[B][C][FF00FF]✿ 03 ┃ [00FF7F]JOKES
[B][C][FF00FF]   └─ [00FFFF]/joke
[B][C][FFD700]✿ 04 ┃ [00FF7F]QUIZ
[B][C][FFD700]   └─ [00FFFF]/quiz
[B][C][FF00FF]✿ 05 ┃ [00FF7F]DICE ROLL
[B][C][FF00FF]   └─ [00FFFF]/roll
[B][C][FFD700]═══════════════""",
                        """
[B][C][FFD700]═══════════════
[B][C][00FFFF]✿ DIABLO BOT ✿
[B][C][FFD700]═══════════════
[B][C][FF00FF]✿ 01 ┃ [00FF7F]HOROSCOPE
[B][C][FF00FF]   └─ [00FFFF]/zodiac
[B][C][FFD700]✿ 02 ┃ [00FF7F]WEATHER
[B][C][FFD700]   └─ [00FFFF]/weather
[B][C][FF00FF]✿ 03 ┃ [00FF7F]TRUTH
[B][C][FF00FF]   └─ [00FFFF]/truth
[B][C][FFD700]✿ 04 ┃ [00FF7F]DARE
[B][C][FFD700]   └─ [00FFFF]/dare
[B][C][FF00FF]✿ 05 ┃ [00FF7F]CALCULATOR
[B][C][FF00FF]   └─ [00FFFF]/mth <MATH>
[B][C][FFD700]✿ 06 ┃ [00FF7F]S4 SMALL V-BADGE
[B][C][FFD700]   └─ [00FFFF]/s4 <UID>
[B][C][FFD700]═══════════════""",
                        """
[B][C][FFD700]═══════════════
[B][C][00FFFF]✿ DIABLO BOT ✿
[B][C][FFD700]═══════════════
[B][C][FF00FF]✿ 01 ┃ [00FF7F]PLAYER INFO
[B][C][FF00FF]   └─ [00FFFF]/info <UID>
[B][C][FFD700]✿ 02 ┃ [00FF7F]SEARCH ACCOUNT
[B][C][FFD700]   └─ [00FFFF]/search <NAME>
[B][C][FF00FF]✿ 03 ┃ [00FF7F]BAN CHECK
[B][C][FF00FF]   └─ [00FFFF]/check <UID>
[B][C][FFD700]✿ 04 ┃ [00FF7F]AI CHAT
[B][C][FFD700]   └─ [00FFFF]/ai <QUESTION>
[B][C][FF00FF]✿ 05 ┃ [00FF7F]YOUTUBE / TIKTOK
[B][C][FF00FF]   └─ [00FFFF]/yt <CH> | /tt <USER>
[B][C][FFD700]═══════════════""",
                        """
[B][C][FFD700]═══════════════
[B][C][00FFFF]✿ DIABLO BOT ✿
[B][C][FFD700]═══════════════
[B][C][FF00FF]✿ 01 ┃ [00FF7F]ADD FRIEND (ADMIN)
[B][C][FF00FF]   └─ [00FFFF]/add <UID>
[B][C][FFD700]✿ 02 ┃ [00FF7F]REMOVE FRIEND (ADMIN)
[B][C][FFD700]   └─ [00FFFF]/remove <UID>
[B][C][FF00FF]✿ 03 ┃ [00FF7F]S1 CRAFTLAND
[B][C][FF00FF]   └─ [00FFFF]/s1 <UID>
[B][C][FFD700]✿ 04 ┃ [00FF7F]S2 NEW V-BADGE
[B][C][FFD700]   └─ [00FFFF]/s2 <UID>
[B][C][FF00FF]✿ 05 ┃ [00FF7F]S3 MODERATOR
[B][C][FF00FF]   └─ [00FFFF]/s3 <UID>
[B][C][FFD700]═══════════════""",
                        """
[B][C][FFD700]═══════════════
[B][C][00FFFF]✿ DIABLO BOT ✿
[B][C][FFD700]═══════════════
[B][C][FF00FF]✿ 01 ┃ [00FF7F]BATTLE ROYALE
[B][C][FF00FF]   └─ [00FFFF].S1
[B][C][FFD700]✿ 02 ┃ [00FF7F]BR RANK INVITE
[B][C][FFD700]   └─ [00FFFF].S2
[B][C][FF00FF]✿ 03 ┃ [00FF7F]ROOM RECRUIT
[B][C][FF00FF]   └─ [00FFFF].S3
[B][C][FFD700]✿ 04 ┃ [00FF7F]INVISIBLE ROYAL
[B][C][FFD700]   └─ [00FFFF].S4
[B][C][FFD700]═══════════════""",
                        """
[B][C][FFD700]═══════════════
[B][C][FF00FF]✿ 05 ┃ [00FF7F]GUILD INVITE
[B][C][FF00FF]   └─ [00FFFF].S5
[B][C][FFD700]✿ 06 ┃ [00FF7F]HUD SHARE
[B][C][FFD700]   └─ [00FFFF].S6
[B][C][FF00FF]✿ 07 ┃ [00FF7F]CRAFTLAND MAP
[B][C][FF00FF]   └─ [00FFFF].S7
[B][C][FFD700]✿ 08 ┃ [00FF7F]INVISIBLE BUFF
[B][C][FFD700]   └─ [00FFFF].S8
[B][C][FF00FF]✿ 09 ┃ [00FF7F]RELAY MART DISCOUNT
[B][C][FF00FF]   └─ [00FFFF].S11
[B][C][FFD700]═══════════════""",
                        """
[B][C][FFD700]═══════════════
[B][C][00FFFF]✦ DIABLO SOCIAL & FUN COMMANDS ✦
[B][C][FFD700]═══════════════
[B][C][FFFFFF]/ig <username>  Instagram profile
[B][C][FFFFFF]/tt <username>  TikTok profile
[B][C][FFFFFF]/yt <channel>   YouTube channel
[B][C][FFFFFF]/ai <question>  Ask AI
[B][C][FFFFFF]/mth or /math   Calculator
[B][C][FFFFFF]/dare [en|bn|hi]  Challenge + penalty
[B][C][FFFFFF]/joke [en|bn|hi]  Joke
[B][C][FFFFFF]/truth  /wyr  /quiz  /roll  /zodiac  /weather
[B][C][FFFFFF]/love /gali /rt /praisa /later /sadlater /luck <name>
[B][C][FFFFFF]/s1-/s5 <uid>  Badge requests
[B][C][FFFFFF]/spm <uid>  One request for each badge
[B][C][FFD700]═══════════════
[B][C][00FFFF]✦ MUSIC & VOICE ✦
[B][C][FFFFFF]/search <song>  Search YouTube
[B][C][FFFFFF]/play [num] / /queue / /remove <num>
[B][C][FFFFFF]/pause / /resume / /skip / /stop
[B][C][FFFFFF]/np / /say <text> / /volup / /voldown
[B][C][FFFFFF]/ping / /status / /leave
[B][C][FFD700]═══════════════""",
                        """
[B][C][FFD700]Premium Free Fire TCP Bot. [B][C][FF00FF]Developed & Powered by DIABLO. [B][C][00FFFF]Enjoy all squad, emote, info, and utility features! [B][C][00FF7F]Telegram: @diablo_apis""",
                    ]
                    for box in help_boxes:
                        await safe_send_message(XX, box, uid, chat_id, key, iv)
                        await asyncio.sleep(0.5)

                elif inPuTMsG.strip() == '/on':
                    if str(uid) != admin_uid:
                        await safe_send_message(XX, "[B][C][FF0000]Only the admin can use /on.", uid, chat_id, key, iv)
                    else:
                        bot_enabled = True
                        await safe_send_message(XX, "[B][C][00FF00]Bot is now ENABLED.", uid, chat_id, key, iv)

                elif inPuTMsG.strip() == '/off':
                    if str(uid) != admin_uid:
                        await safe_send_message(XX, "[B][C][FF0000]Only the admin can use /off.", uid, chat_id, key, iv)
                    else:
                        bot_enabled = False
                        await safe_send_message(XX, "[B][C][FF0000]Bot is now DISABLED.", uid, chat_id, key, iv)

                elif inPuTMsG.strip() in ('/3', '/5', '/6'):
                    mode_size = int(inPuTMsG.strip()[1])
                    await safe_send_message(XX, f"[B][C][00FFFF]Creating a {mode_size}-player squad...\n", uid, chat_id, key, iv)
                    try:
                        PAc = await OpEnSq(key, iv, region_code)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', PAc)
                        await asyncio.sleep(1.0)

                        C_pkt = await Fixed_ChangeSquad(mode_size, uid, key, iv, region_code)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', C_pkt)
                        await asyncio.sleep(1.0)

                        V_pkt = await Fixed_SendInvite(mode_size, uid, key, iv, region_code)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', V_pkt)
                        await asyncio.sleep(1.0)

                        E_pkt = await ExiT(None, key, iv)
                        await asyncio.sleep(2.0)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', E_pkt)

                        await safe_send_message(XX, f"[B][C][00FF00]Success! {mode_size}-player squad invite sent to you!\n", uid, chat_id, key, iv)
                    except Exception as e:
                        print_tag(f"Error in /{mode_size}: {e}", "red")

                elif inPuTMsG.startswith('/join '):
                    if music_bot is not None and music_bot.is_online:
                        continue
                    try:
                        code = inPuTMsG.split('/join ')[1].strip()
                        EM = await JoinSq_original(code, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', EM)
                        await safe_send_message(XX, f"[B][C]{get_random_color()}\nJoined squad: {code}", uid, chat_id, key, iv)
                    except Exception as e:
                        print_tag(f"Squad join error: {e}", "red")

                elif inPuTMsG.startswith('/exit') or inPuTMsG.startswith('/leave'):
                    if inPuTMsG.startswith('/leave') and music_bot is not None and music_bot.is_online:
                        continue
                    await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await ExiT(uid, key, iv))
                    await safe_send_message(XX, f"[B][C]{get_random_color()}\nLeft the squad.", uid, chat_id, key, iv)

                elif inPuTMsG.startswith('/evos'):
                    parts = inPuTMsG.strip().split()
                    uids = [str(uid)]
                    for p in parts[1:]:
                        if p.isdigit() and len(p) >= 7:
                            uids.append(p)
                    if evo_cycle_task and not evo_cycle_task.done():
                        evo_cycle_running = False
                        evo_cycle_task.cancel()
                        await asyncio.sleep(0.3)
                    evo_cycle_running = True
                    evo_cycle_task = asyncio.create_task(evo_gun_cycle(uids, EVO_IDS, key, iv, region_code))
                    await safe_send_message(
                        XX,
                        "[B][C][FF00FF]✦━━━━━━━━━━━━━━━━━━━━✦\n"
                        "[B][C][00FFFF]Evo Emote Cycle Started!\n"
                        "[B][C][FFD700]Enjoy all Evo gun emotes,\n"
                        "[B][C][00FF00]Powered by DIABLO!\n"
                        "[B][C][FF4D6D]Send /sevos to stop.\n"
                        "[B][C][FF00FF]✦━━━━━━━━━━━━━━━━━━━━✦",
                        uid, chat_id, key, iv,
                    )

                elif inPuTMsG.strip() == '/sevos':
                    if evo_cycle_task and not evo_cycle_task.done():
                        evo_cycle_running = False
                        evo_cycle_task.cancel()
                        await safe_send_message(XX, "[B][C][FFFFFF]Evo emote cycle stopped.", uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith('/s1'):
                    await handle_badge_command('s1', inPuTMsG, uid, chat_id, key, iv, region_code, XX)
                elif inPuTMsG.strip().startswith('/s2'):
                    await handle_badge_command('s2', inPuTMsG, uid, chat_id, key, iv, region_code, XX)
                elif inPuTMsG.strip().startswith('/s3'):
                    await handle_badge_command('s3', inPuTMsG, uid, chat_id, key, iv, region_code, XX)
                elif inPuTMsG.strip().startswith('/s4'):
                    await handle_badge_command('s4', inPuTMsG, uid, chat_id, key, iv, region_code, XX)
                elif inPuTMsG.strip().startswith('/s5'):
                    await handle_badge_command('s5', inPuTMsG, uid, chat_id, key, iv, region_code, XX)
                elif inPuTMsG.strip().startswith('/spm'):
                    parts = inPuTMsG.strip().split()
                    if len(parts) < 2 or not parts[1].isdigit():
                        await safe_send_message(XX, "[B][C][FFFFFF]Usage: /spm <uid>", uid, chat_id, key, iv)
                    else:
                        target_uid = parts[1]
                        await safe_send_message(XX, f"[B][C][FFFFFF]Sending one request for each badge to {target_uid}...", uid, chat_id, key, iv)
                        sent = 0
                        for badge_cmd in ('s1', 's2', 's3', 's4', 's5'):
                            badge_pkt = await request_join_with_badge(target_uid, BADGE_VALUES.get(badge_cmd, 1048576), key, iv, region_code)
                            if badge_pkt:
                                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', badge_pkt)
                                sent += 1
                                await asyncio.sleep(0.3)
                        await safe_send_message(XX, f"[B][C][FFFFFF]SPM complete: {sent}/5 badge requests sent to {target_uid}.", uid, chat_id, key, iv)

                elif inPuTMsG.startswith('/evo ') and not inPuTMsG.startswith('/evos'):
                    parts = inPuTMsG.strip().split()
                    try:
                        if len(parts) < 3:
                            await safe_send_message(XX, "[B][C][FF0000]Usage: /evo <uid> <emote_number>", uid, chat_id, key, iv)
                            continue
                        emote_key = parts[-1].lower().strip()
                        uids_l = [p for p in parts[1:-1] if p.isdigit()]
                        if not uids_l:
                            await safe_send_message(XX, "[B][C][FF0000]Please provide at least one valid UID.", uid, chat_id, key, iv)
                            continue
                        emote_id = None
                        if emote_key in GENERAL_EMOTES_MAP:
                            emote_id = GENERAL_EMOTES_MAP[emote_key]
                        elif emote_key.isdigit() and int(emote_key) in EMOTE_MAP:
                            emote_id = EMOTE_MAP[int(emote_key)]
                        if emote_id is None:
                            await safe_send_message(XX, f"[B][C][FF0000]Emote '{emote_key}' not found.", uid, chat_id, key, iv)
                            continue
                        for t in uids_l:
                            try:
                                H = await Emote_k(int(t), int(emote_id), key, iv, region_code)
                                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', H)
                                await asyncio.sleep(0.1)
                            except Exception:
                                pass
                        await safe_send_message(XX, f"[B][C][FFFFFF]Evo emote {emote_key} sent!", uid, chat_id, key, iv)
                    except Exception as e:
                        print_tag(f"Evo emote error: {e}", "red")

                elif inPuTMsG.strip().startswith('/b '):
                    parts = inPuTMsG.strip().split()
                    bundle_ids = {
                        "1": 914000002, "2": 914000003, "3": 914038001, "4": 914039001,
                        "5": 914042001, "6": 914044001, "7": 914047001, "8": 914047002,
                        "9": 914048001, "10": 914050001, "11": 914051001, "12": 914053001,
                    }
                    if len(parts) < 2:
                        await safe_send_message(XX, "[B][C][FFFFFF]Usage: /b <1-12>", uid, chat_id, key, iv)
                    elif parts[1] in bundle_ids:
                        bid = bundle_ids[parts[1]]
                        try:
                            anim_pkt = await animation_packet(bid, key, iv)
                            if anim_pkt and online_writer:
                                online_writer.write(anim_pkt)
                                await online_writer.drain()
                            await asyncio.sleep(3)
                            b_pkt = await Look_Changer(bid, key, iv, look_type=1, region_code=region_code)
                            if b_pkt and online_writer:
                                online_writer.write(b_pkt)
                                await online_writer.drain()
                            await safe_send_message(XX, f"[B][C][FFFFFF]Bundle {parts[1]} sent!", uid, chat_id, key, iv)
                        except Exception as e:
                            print_tag(f"Bundle error: {e}", "red")
                    else:
                        await safe_send_message(XX, "[B][C][FF0000]Bundle not found (choose 1-12).", uid, chat_id, key, iv)

                elif (inPuTMsG.strip().isdigit() and int(inPuTMsG.strip()) in EMOTE_MAP) or inPuTMsG.startswith('/e '):
                    parts = inPuTMsG.strip().split()
                    try:
                        if len(parts) < 2 and not (len(parts) == 1 and parts[0].isdigit()):
                            await safe_send_message(XX, "[B][C][FF0000]Usage: send an emote number or /e <NAME>", uid, chat_id, key, iv)
                            continue
                        last = parts[-1].lower().strip()
                        is_num = last in GENERAL_EMOTES_MAP
                        is_name = last in NAME_EMOTES
                        if not (is_num or is_name):
                            await safe_send_message(XX, f"[B][C][FF0000]Emote '{last}' not found.", uid, chat_id, key, iv)
                            continue
                        tgt_uids = []
                        if len(parts) == 1 or len(parts) == 2:
                            tgt_uids.append(int(uid))
                        else:
                            for p in parts[1:-1]:
                                if p.isdigit():
                                    tgt_uids.append(int(p))
                        emote_id = GENERAL_EMOTES_MAP.get(last) if is_num else NAME_EMOTES.get(last)
                        sc = 0
                        for t in tgt_uids:
                            try:
                                H = await Emote_k(t, int(emote_id), key, iv, region_code)
                                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', H)
                                sc += 1
                                await asyncio.sleep(0.1)
                            except Exception:
                                pass
                        if sc > 0:
                            await safe_send_message(
                                XX,
                                "[B][C][FF00FF]✦━━━━━━━━━━━━━━━━━━━━✦\n"
                                "[B][C][00FFFF]Emote Triggered!\n"
                                "[B][C][FFD700]Enjoy the emote,\n"
                                "[B][C][00FF00]Powered by DIABLO!\n"
                                "[B][C][FF00FF]✦━━━━━━━━━━━━━━━━━━━━✦",
                                uid, chat_id, key, iv,
                            )
                    except Exception as e:
                        print_tag(f"Emote error: {e}", "red")

                elif inPuTMsG.strip().startswith('/love '):
                    try:
                        name = inPuTMsG.strip()[6:].strip()
                        msgs = [
                            f"[B][C][FF1493]{name}, you are my favorite person!",
                            f"[B][C][FF66CC]{name}, life feels brighter with you around!",
                            f"[B][C][FF00FF]{name}, you mean everything to me!",
                            f"[B][C][FF69B4]{name}, you are my whole world!",
                            f"[B][C][FF1493]{name}, sending you lots of love!",
                            f"[B][C][FF66CC]{name}, stay happy and keep smiling!",
                        ]
                        for m in msgs:
                            await safe_send_message(XX, m, uid, chat_id, key, iv)
                            await asyncio.sleep(1.5)
                    except Exception as e:
                        print_tag(f"Love command error: {e}", "red")

                elif inPuTMsG.strip().startswith('/gali ') or inPuTMsG.strip().startswith('/insult '):
                    try:
                        name = inPuTMsG.strip().split(maxsplit=1)[1].strip()
                        blocked = ["DIABLO", "DIABLO"]
                        if name.lower() in blocked:
                            await safe_send_message(XX, "[B][C][FF0000]You cannot target the bot developer DIABLO!", uid, chat_id, key, iv)
                            continue
                        msgs = [
                            f"[B][C][FF0000]{name}, even training dummies dodge better than you!",
                            f"[B][C][FF0000]{name}, your aim needs a GPS!",
                            f"[B][C][FF0000]{name}, you loot for 10 minutes just to donate it!",
                            f"[B][C][FF0000]{name}, even lag has faster reflexes than you!",
                            f"[B][C][FF0000]{name}, you are the lobby's favorite free kill!",
                            f"[B][C][FF0000]{name}, time to practice in Training Grounds!",
                        ]
                        for m in msgs:
                            await safe_send_message(XX, m, uid, chat_id, key, iv)
                            await asyncio.sleep(1.5)
                    except Exception as e:
                        print_tag(f"Banter command error: {e}", "red")

                elif inPuTMsG.strip().startswith('/rt ') or inPuTMsG.strip().startswith('/roast '):
                    try:
                        name = inPuTMsG.strip().split(maxsplit=1)[1].strip()
                        msgs = [
                            f"[B][C][FF0000]{name} plays like a lobby bot!",
                            f"[B][C][FF0000]{name} is a Training Ground statue!",
                            f"[B][C][FF0000]{name}'s headshot rate is in negative digits!",
                            f"[B][C][FF0000]{name} runs away the second footsteps appear!",
                            f"[B][C][FF0000]{name} is the biggest camper in Free Fire!",
                            f"[B][C][FF0000]Even bots laugh watching {name}'s gameplay!",
                        ]
                        for m in msgs:
                            await safe_send_message(XX, m, uid, chat_id, key, iv)
                            await asyncio.sleep(1.5)
                    except Exception as e:
                        print_tag(f"Roast command error: {e}", "red")

                elif inPuTMsG.strip().startswith('/praisa ') or inPuTMsG.strip().startswith('/praise '):
                    try:
                        name = inPuTMsG.strip().split(maxsplit=1)[1].strip()
                        msgs = [
                            f"[B][C][FFFFFF]{name}, you are an awesome person!",
                            f"[B][C][FFFFFF]{name}, your hard work will definitely pay off!",
                            f"[B][C][FFFFFF]{name}, you are truly one of a kind!",
                            f"[B][C][FFFFFF]{name}, your future is super bright!",
                            f"[B][C][FFFFFF]{name}, you are born to be a leader!",
                            f"[B][C][FFFFFF]{name}, your positive vibe makes everyone's day better!",
                        ]
                        for m in msgs:
                            await safe_send_message(XX, m, uid, chat_id, key, iv)
                            await asyncio.sleep(0.8)
                    except Exception as e:
                        print_tag(f"Compliment command error: {e}", "red")

                elif inPuTMsG.strip().startswith('/later ') or inPuTMsG.strip().startswith('/letter '):
                    try:
                        name = inPuTMsG.strip().split(maxsplit=1)[1].strip()
                        msg = (
                            f"[B][C][FF1493]Dear {name},\n\n"
                            f"Every day passes with thoughts of you,\n"
                            f"Every moment feels incomplete without you,\n"
                            f"You are the reason this heart\n"
                            f"keeps beating with joy.\n\n"
                            f"Yours forever."
                        )
                        await safe_send_message(XX, msg, uid, chat_id, key, iv)
                    except Exception as e:
                        print_tag(f"Love letter error: {e}", "red")

                elif inPuTMsG.strip().startswith('/sadlater '):
                    name = inPuTMsG.strip().split(maxsplit=1)[1].strip()
                    if name:
                        msg = (f"[B][C][FFFFFF]Dear {name},\n\nSome goodbyes are harder than words can explain.\nI will keep the memories, wish you the best, and quietly move forward.\nTake care.")
                        await safe_send_message(XX, msg, uid, chat_id, key, iv)

                elif inPuTMsG.strip().lower() in ('/joke', '/joke en', '/joke bn', '/joke hi'):
                    lang = inPuTMsG.strip().lower().split()[-1] if len(inPuTMsG.strip().split()) > 1 else 'en'
                    joke_sets = {
                        'en': ["Patient: Doctor, it hurts whenever I walk.\nDoctor: Then don't walk!", "Teacher: Why was the math book sad?\nStudent: It had too many problems!", "Why do gamers love dark mode?\nBecause light attracts bugs!"],
                        'bn': ["শিক্ষক: পড়া শিখেছ?\nছাত্র: জি স্যার, কিন্তু বইটা এখনো শেখেনি!", "বন্ধু: এত হাসছিস কেন?\nআমি: Wi-Fi ফুল সিগন্যাল, কিন্তু লাইফে নেটওয়ার্ক নাই!", "ডাক্তার: রাতে ঘুম হয়?\nরোগী: জি, তবে সকালে অ্যালার্মের সাথে যুদ্ধ হয়!"],
                        'hi': ["टीचर: होमवर्क क्यों नहीं किया?\nछात्र: सर, बिजली चली गई थी!", "दोस्त: इतना खुश क्यों है?\nमैं: आज फोन की बैटरी 100% है!", "डॉक्टर: आराम करो।\nमरीज: जी, ऑफिस से छुट्टी दिलवा दीजिए!"],
                    }
                    await safe_send_message(XX, f"[B][C][FFFFFF]JOKE ({lang.upper()})\n\n{random.choice(joke_sets[lang])}", uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith('/luck '):
                    try:
                        name = inPuTMsG.strip()[6:].strip().title()
                        predictions = [
                            f"{name}, big success is coming your way soon!",
                            f"{name}, great fortune is waiting for you!",
                            f"{name}, good news in love is right around the corner!",
                            f"{name}, you are destined to be a champion!",
                            f"{name}, tough days are ending and bright days are ahead!",
                            f"{name}, your biggest dream is about to come true!",
                        ]
                        p = random.choice(predictions)
                        await safe_send_message(XX, f"[B][C][FFFFFF]FORTUNE\n\n[FFFFFF]Name: {name}\n\n[FFFFFF]{p}", uid, chat_id, key, iv)
                    except Exception as e:
                        print_tag(f"Luck command error: {e}", "red")

                elif inPuTMsG.strip() == '/quiz':
                    quizzes = [
                        ("What is the largest ocean on Earth?", "Pacific Ocean"),
                        ("How many meters are in 1 kilometer?", "1000"),
                        ("In which direction does the sun rise?", "East"),
                        ("What is the chemical formula of water?", "H2O"),
                        ("How many bones are in the adult human body?", "206"),
                        ("How many players start in a standard Free Fire BR match?", "50"),
                        ("What planet is known as the Red Planet?", "Mars"),
                        ("What is the capital of Japan?", "Tokyo"),
                    ]
                    q, a = random.choice(quizzes)
                    await safe_send_message(XX, f"[B][C][FFFFFF]QUIZ\n\n[FFFFFF]Q: {q}\n\n[FFFFFF]Answer: {a}", uid, chat_id, key, iv)

                elif inPuTMsG.strip() == '/roll':
                    d1 = random.randint(1, 6)
                    d2 = random.randint(1, 6)
                    total = d1 + d2
                    faces = {1: "⚀", 2: "⚁", 3: "⚂", 4: "⚃", 5: "⚄", 6: "⚅"}
                    await safe_send_message(
                        XX,
                        f"[B][C][FFFFFF]DICE ROLL\n\n[FFFFFF]Dice 1: {faces[d1]} {d1}\n[FFFFFF]Dice 2: {faces[d2]} {d2}\n\n[FFFFFF]Total: {total}/12",
                        uid, chat_id, key, iv,
                    )

                elif inPuTMsG.strip() in ('/zodiac', '/rashi'):
                    signs = [
                        "Aries ♈", "Taurus ♉", "Gemini ♊", "Cancer ♋", "Leo ♌", "Virgo ♍",
                        "Libra ♎", "Scorpio ♏", "Sagittarius ♐", "Capricorn ♑", "Aquarius ♒", "Pisces ♓",
                    ]
                    horos = [
                        "Today is going to be an amazing day for you!",
                        "Good news in love or friendship may arrive today!",
                        "Stay mindful with financial decisions today.",
                        "You will learn something exciting today!",
                        "Take good care of your health and rest well.",
                    ]
                    s = random.choice(signs)
                    h = random.choice(horos)
                    await safe_send_message(XX, f"[B][C][FFFFFF]HOROSCOPE\n\n[FFFFFF]Sign: {s}\n\n[FFFFFF]{h}", uid, chat_id, key, iv)

                elif inPuTMsG.strip() in ('/weather', '/abohawa'):
                    cities = ["New York", "London", "Dubai", "Tokyo", "Singapore", "Dhaka"]
                    weathers = ["Sunny", "Partly Cloudy", "Cloudy", "Rainy", "Light Showers"]
                    city = random.choice(cities)
                    temp = f"{random.randint(18, 38)}°C"
                    w = random.choice(weathers)
                    hum = f"{random.randint(40, 90)}%"
                    await safe_send_message(
                        XX,
                        f"[B][C][FFFFFF]WEATHER\n\n[FFFFFF]City: {city}\n[FFFFFF]Temp: {temp}\n[FFFFFF]Sky: {w}\n[FFFFFF]Humidity: {hum}",
                        uid, chat_id, key, iv,
                    )

                elif inPuTMsG.strip() == '/truth':
                    truths = [
                        "Who do you care about the most?",
                        "What is your biggest secret?",
                        "When was the last time you cried?",
                        "Who is your current crush?",
                        "What is the funniest lie you ever told?",
                        "What is your biggest fear?",
                    ]
                    t = random.choice(truths)
                    await safe_send_message(XX, f"[B][C][FFFFFF]TRUTH\n\n{t}", uid, chat_id, key, iv)

                elif inPuTMsG.strip().lower() == '/wyr':
                    questions = [
                        "Would you rather have unlimited diamonds or unlimited Booyahs?",
                        "Would you rather play every match with random teammates or solo?",
                        "Would you rather lose your best skin or your account level?",
                        "Would you rather always get red ping or never use your favorite character?",
                        "Would you rather be the best rusher or the best sniper?",
                    ]
                    await safe_send_message(XX, f"[B][C][FFFFFF]WOULD YOU RATHER?\n\n{random.choice(questions)}", uid, chat_id, key, iv)

                elif inPuTMsG.strip().lower() in ('/dare', '/dare en', '/dare bn', '/dare hi'):
                    lang = inPuTMsG.strip().lower().split()[-1] if len(inPuTMsG.strip().split()) > 1 else 'en'
                    dare_sets = {
                        'en': ["Use only pistols in your next match!", "Do your best emote right now!", "Say a tongue twister three times fast!", "Play one round without using a vehicle!"],
                        'bn': ["পরের ম্যাচে শুধু পিস্তল ব্যবহার করো!", "৩০ সেকেন্ডে একটি মজার গান গাও!", "এক মিনিট কাউকে 'না' বলবে না!", "পরের ম্যাচে কোনো গাড়ি ব্যবহার করবে না!"],
                        'hi': ["अगले मैच में सिर्फ पिस्टल इस्तेमाल करो!", "तीन बार जल्दी से टंग ट्विस्टर बोलो!", "एक मिनट तक किसी को मना मत करो!", "अगले मैच में गाड़ी का इस्तेमाल मत करो!"],
                    }
                    dare_text = random.choice(dare_sets[lang])
                    difficulty = random.choice(["Easy", "Medium", "Hard"])
                    penalties = {
                        'en': ["Do 10 squats", "No emotes for one match", "Play the next round without looting from drops"],
                        'bn': ["১০টি স্কোয়াট দাও", "এক ম্যাচ কোনো ইমোট ব্যবহার করবে না", "পরের রাউন্ডে ড্রপ থেকে লুট করবে না"],
                        'hi': ["10 स्क्वाट करो", "एक मैच तक इमोट इस्तेमाल मत करो", "अगले राउंड में ड्रॉप से लूट मत करो"],
                    }
                    penalty = random.choice(penalties[lang])
                    await safe_send_message(XX, f"[B][C][FFFFFF]DARE ({lang.upper()})\n\n{dare_text}\n\n[FFFFFF]Difficulty: {difficulty}\n[FFFFFF]Penalty: {penalty}", uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith('/mth') or inPuTMsG.strip().startswith('/math') or inPuTMsG.strip().startswith('/calc'):
                    parts = inPuTMsG.strip().split(maxsplit=1)
                    if len(parts) < 2:
                        await safe_send_message(XX, "[B][C][FFFFFF]Usage: /mth 2+2 or /math 2+2", uid, chat_id, key, iv)
                    else:
                        expr = parts[1].strip().replace("×", "*").replace("÷", "/").replace("x", "*")
                        try:
                            if not re.match(r'^[\d\s\+\-\*\/\.\(\)\%]+$', expr):
                                raise ValueError("Invalid")
                            result = safe_eval_math(expr)
                            if isinstance(result, float) and result == int(result):
                                result = int(result)
                            await safe_send_message(XX, f"[B][C][FFFFFF]Result: {result}", uid, chat_id, key, iv)
                        except Exception:
                            await safe_send_message(XX, "[B][C][FF0000]Invalid math expression.", uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith('/info '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        await safe_send_message(XX, f"[B][C][FFFFFF]Fetching info for UID {parts[1]}...", uid, chat_id, key, iv)
                        try:
                            ok, data_info = await get_player_info(parts[1])
                            if ok:
                                for m in format_player_info(data_info):
                                    await safe_send_message(XX, m, uid, chat_id, key, iv)
                                    await asyncio.sleep(0.5)
                            else:
                                await safe_send_message(XX, f"[B][C][FF0000]{data_info}", uid, chat_id, key, iv)
                        except Exception as e:
                            await safe_send_message(XX, f"[B][C][FF0000]Error: {e}", uid, chat_id, key, iv)
                    else:
                        await safe_send_message(XX, "[B][C][FF0000]Usage: /info <uid>", uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith('/search '):
                    query_text = msg_raw.strip()[8:].strip()
                    if query_text and ToKen:
                        await safe_send_message(XX, f"[B][C][FFFFFF]Searching for '{query_text}'...", uid, chat_id, key, iv)
                        try:
                            ok, res_data = await fuzzy_search_account(query_text, ToKen, bot_server_url)
                            if ok and isinstance(res_data, dict):
                                summary = json.dumps(res_data, ensure_ascii=False)[:220]
                                await safe_send_message(XX, f"[B][C][00FFFF]SEARCH RESULT (DIABLO)\n[FFFFFF]{summary}", uid, chat_id, key, iv)
                            else:
                                await safe_send_message(XX, f"[B][C][FF0000]Search failed: {res_data}", uid, chat_id, key, iv)
                        except Exception as e:
                            await safe_send_message(XX, f"[B][C][FF0000]Error: {e}", uid, chat_id, key, iv)
                    else:
                        await safe_send_message(XX, "[B][C][FF0000]Usage: /search <name_or_uid>", uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith('/check '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        try:
                            ok, result = await check_banned(parts[1])
                            reply = format_check_result(result) if ok else f"[B][C][FF0000]{result}"
                        except Exception as e:
                            reply = f"[B][C][FF0000]Error: {e}"
                        await safe_send_message(XX, reply, uid, chat_id, key, iv)
                    else:
                        await safe_send_message(XX, "[B][C][FF0000]Usage: /check <uid>", uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith('/ig '):
                    username = inPuTMsG.strip()[4:].strip().lstrip('@')
                    if username:
                        try:
                            url = "https://kallu-insta-info-api.vercel.app/api/insta/" + __import__("urllib.parse", fromlist=["quote"]).quote(username)
                            async with aiohttp.ClientSession() as session:
                                async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as r:
                                    data_ig = await r.json(content_type=None) if r.status == 200 else {}
                                    if r.status == 200:
                                        profile = data_ig.get('data', data_ig) if isinstance(data_ig, dict) else {}
                                        msg = (f"[B][C][FFFFFF]INSTAGRAM PROFILE\n\n"
                                               f"[FFFFFF]Username: {profile.get('username', username)}\n"
                                               f"[FFFFFF]Name: {profile.get('full_name', profile.get('name', 'Unknown'))}\n"
                                               f"[FFFFFF]Followers: {profile.get('followers', profile.get('follower_count', 'N/A'))}\n"
                                               f"[FFFFFF]Following: {profile.get('following', profile.get('following_count', 'N/A'))}\n"
                                               f"[FFFFFF]Posts: {profile.get('posts', profile.get('media_count', 'N/A'))}\n"
                                               f"[FFFFFF]Bio: {str(profile.get('biography', profile.get('bio', 'N/A')))[:250]}")
                                    else:
                                        msg = f"[B][C][FF0000]Instagram API error: HTTP {r.status}"
                        except Exception as e:
                            msg = f"[B][C][FF0000]Instagram error: {str(e)[:120]}"
                        await safe_send_message(XX, msg, uid, chat_id, key, iv)
                    else:
                        await safe_send_message(XX, "[B][C][FFFFFF]Usage: /ig <username>", uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith('/ai '):
                    question = inPuTMsG.strip()[4:].strip()
                    if question:
                        await safe_send_message(XX, "[B][C][FFFFFF]AI is thinking...", uid, chat_id, key, iv)
                        try:
                            ai_url = "https://apiiiii-pi.vercel.app/ask?key=hasib&ask=" + __import__("urllib.parse", fromlist=["quote"]).quote(question)
                            async with aiohttp.ClientSession() as session:
                                async with session.get(ai_url, timeout=aiohttp.ClientTimeout(total=15)) as r:
                                    if r.status == 200:
                                        raw_answer = await r.text()
                                        try:
                                            ai_data = json.loads(raw_answer)
                                            answer = ai_data.get("answer", ai_data.get("response", raw_answer)) if isinstance(ai_data, dict) else raw_answer
                                        except Exception:
                                            answer = raw_answer
                                        msg = f"[B][C][FFFFFF]AI Reply:\n\n[FFFFFF]{str(answer)[:3500]}"
                                    else:
                                        msg = f"[B][C][FF0000]AI Error: HTTP {r.status}"
                        except Exception as e:
                            msg = f"[B][C][FF0000]Error: {e}"
                        await safe_send_message(XX, msg, uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith('/yt '):
                    channel = inPuTMsG.strip()[4:].strip()
                    if channel:
                        try:
                            url = "https://diablo-yt-info.vercel.app/yt-info/yt?channel=" + __import__("urllib.parse", fromlist=["quote"]).quote(channel.lstrip("@"))
                            async with aiohttp.ClientSession() as session:
                                async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as r:
                                    if r.status == 200:
                                        data_yt = await r.json()
                                        stats = data_yt.get("statistics", {})
                                        msg = (
                                            f"[B][C][FFFFFF]YOUTUBE INFO\n\n"
                                            f"[FFFFFF]Name: {data_yt.get('channel_title', 'Unknown')}\n"
                                            f"[FFFFFF]Subscribers: {stats.get('subscribers', '0')}\n"
                                            f"[FFFFFF]Views: {stats.get('views', '0')}"
                                        )
                                    else:
                                        msg = "[B][C][FF0000]YouTube API error."
                        except Exception as e:
                            msg = f"[B][C][FF0000]Error: {e}"
                        await safe_send_message(XX, msg, uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith('/tt '):
                    username = inPuTMsG.strip()[4:].strip()
                    if username:
                        try:
                            url = "https://tiktok-api-mafia-ayan.vercel.app/tkinfo?username=" + __import__("urllib.parse", fromlist=["quote"]).quote(username.lstrip("@"))
                            async with aiohttp.ClientSession() as session:
                                async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as r:
                                    if r.status == 200:
                                        data_tt = await r.json()
                                        ident = data_tt.get("identity", {})
                                        stats = data_tt.get("statistics", {})
                                        msg = (
                                            f"[B][C][FFFFFF]TIKTOK INFO\n\n"
                                            f"[FFFFFF]Name: {ident.get('full_name', 'Unknown')}\n"
                                            f"[FFFFFF]Followers: {stats.get('followers', '0')}\n"
                                            f"[FFFFFF]Likes: {stats.get('likes', '0')}"
                                        )
                                    else:
                                        msg = "[B][C][FF0000]TikTok API error."
                        except Exception as e:
                            msg = f"[B][C][FF0000]Error: {e}"
                        await safe_send_message(XX, msg, uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith("/add ") and str(uid) == admin_uid:
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        try:
                            ok, msg = await send_friend_request(parts[1], ToKen, region_code)
                            reply = f"[B][C]{get_random_color()} {msg}"
                        except Exception as e:
                            reply = f"[B][C][FF0000]Error: {e}"
                    else:
                        reply = "[B][C][FF0000]Usage: /add <uid>"
                    await safe_send_message(XX, reply, uid, chat_id, key, iv)

                elif inPuTMsG.strip().startswith("/remove ") and str(uid) == admin_uid:
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        try:
                            ok, msg = await remove_friend(parts[1], ToKen, region_code)
                            reply = f"[B][C]{get_random_color()} {msg}"
                        except Exception as e:
                            reply = f"[B][C][FF0000]Error: {e}"
                    else:
                        reply = "[B][C][FF0000]Usage: /remove <uid>"
                    await safe_send_message(XX, reply, uid, chat_id, key, iv)

            writer.close()
            await writer.wait_closed()
            whisper_writer = None
        except Exception as e:
            print_tag(f"Chat server error ({ip}:{port}): {e}", "red")
            whisper_writer = None
        await asyncio.sleep(reconnect_delay)


# --- DIABLO Music / Voice command engine ---
import ctypes.util
import shutil
import tempfile
import socket
import struct
import subprocess
import requests
import edge_tts
from typing import Dict, Optional, Tuple, List
from urllib.parse import urlparse
from datetime import datetime
from ReQAPI import (AES_CBC128, pb_encode, FreeFireAPI, ProtoBuf, OB56_KEY, OB56_IV, OB_VERSION, UNITY_VERSION, UNITY_USER_AGENT)
from GPackGEN import GPackGEN


CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

#Guest Token
def get_guest_token(uid: str, password: str) -> Tuple[Optional[str], Optional[str]]:
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    headers = {
        "Host": "100067.connect.garena.com",
        "User-Agent": "GarenaMSDK/5.5.0P1(SM-G998B;Android 13;en-US;USA;)",
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "close",
        "If-Modified-Since": datetime.now().strftime("%a, %d %b %Y %H:%M:%S GMT"),
    }
    payload = {
        "uid": uid, "password": password,
        "response_type": "token", "client_type": "2",
        "client_secret": CLIENT_SECRET, "client_id": "100067",
    }
    try:
        resp = requests.post(url, headers=headers, data=payload, timeout=10)
        data = resp.json()
        if 'access_token' in data:
            return data['access_token'], data['open_id']
        print(f"[{uid}] Token Error: {data.get('error')}")
        return None, None
    except Exception as e:
        print(f"[{uid}] Net Error: {e}")
        return None, None

def dump_hex(tag: str, data: bytes):
    print(f"\n{'='*60}")
    print(f"  {tag}  ({len(data)} bytes)")
    print(f"{'='*60}")
    for i in range(0, len(data), 16):
        chunk = data[i:i+16]
        hex_part  = ' '.join(f'{b:02X}' for b in chunk)
        ascii_part = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
        print(f"  {i:04X}  {hex_part:<48}  |{ascii_part}|")
    print(f"{'='*60}\n")

def normalize_keys(d):
    if isinstance(d, dict):
        return {str(k): normalize_keys(v) for k, v in d.items()}
    if isinstance(d, list):
        return [normalize_keys(i) for i in d]
    return d

def music_parse_results(parsed_results):
    from protobuf_decoder.protobuf_decoder import Parser
    result_dict = {}
    for result in parsed_results:
        if result.field not in result_dict:
            result_dict[result.field] = []
        field_data = {}
        if result.wire_type in ["varint", "string", "bytes"]:
            field_data = result.data
        elif result.wire_type == "length_delimited":
            field_data = music_parse_results(result.data.results)
        result_dict[result.field].append(field_data)
    return {
        key: value[0] if len(value) == 1 else value for key, value in result_dict.items()
    }

APP_ID = "FFD58FB4F76F648C2A5E21EBCFA3AAE81B4C9B7D97"
VOICE_DISPATCHERS = [("148.222.67.12", 6674), ("148.222.82.60", 6674)]
VOICE_UUID = "549d9699-0c7f-4b19-89c5-4f5b56ea9708"
UDP_TOKEN = 0x6050BE7E
UDP_HELLO_K = bytes.fromhex("e4060000")
UDP_SILENCE = b"\x48"


def _voice_device_id(region: str = "BD") -> str:
    reg = str(region or "BD").upper()
    return f"{APP_ID}{reg}"


def _vi(n: int) -> bytes:
    o = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        o.append(b | (0x80 if n else 0))
        if not n:
            return bytes(o)


def _vs(f: int, v) -> bytes:
    b = v.encode() if isinstance(v, str) else v
    return _vi((f << 3) | 2) + _vi(len(b)) + b


def _vn(f: int, v: int) -> bytes:
    return _vi(f << 3) + _vi(int(v))


def _voice_inner(cmd_type: int, device_id: str) -> bytes:
    return (
        _vn(1, cmd_type) + _vn(2, 11) + _vn(3, 1) + _vs(4, "samsung") + _vs(5, "14")
        + _vn(6, 562135118) + _vs(7, "armeabi-v7a") + _vs(8, "") + _vs(9, VOICE_UUID)
        + _vs(10, device_id[:42]) + _vs(11, "voice") + _vs(12, "SM-E135F")
        + _vn(13, 1) + _vs(14, "exynos850")
    )


def built_voice_server_packet(chat_id: str, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    inner = _voice_inner(17, device_id)
    body = _vs(1, f"{device_id}_{chat_id}") + _vs(2, inner) + _vn(3, 2) + _vs(4, "ie")
    return struct.pack(">I", len(body)) + body


def built_voice_auth_packet(chat_id: str, uid: int, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    inner = _voice_inner(7, device_id)
    body = (
        _vs(1, inner) + _vs(2, f"{device_id}_{chat_id}") + _vn(4, 5) + _vn(5, 1) + _vn(6, 1104)
        + _vn(7, 0) + _vn(8, 0) + _vn(10, 1) + _vs(11, str(uid)) + _vn(12, 0) + _vn(14, 0) + _vn(16, 1)
    )
    return struct.pack(">I", len(body)) + body


def built_voice_ping_packet(session: int, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    inner = _voice_inner(9, device_id)
    body = _vs(1, inner) + _vn(2, int(session))
    return struct.pack(">I", len(body)) + body


def built_voice_bin_packet(session: int, uid: int, chat_id: str, server_ip: str, port: int, stamp: int, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    s16 = lambda x: (lambda b: struct.pack(">H", len(b)) + b)(x.encode() if isinstance(x, str) else x)
    body = (
        bytes.fromhex("feffff7f04b50001")
        + s16(VOICE_UUID)
        + s16(device_id[:42])
        + s16(device_id[42:] + "_" + str(chat_id))
        + s16(str(uid))
        + b"\x00\x00\x00\x00"
        + struct.pack(">H", int(session))
        + s16("0.0.0.0")
        + s16(server_ip)
        + b"\x00\x00"
        + struct.pack(">H", int(port))
        + struct.pack(">I", stamp & 0xFFFFFFFF)
        + b"\x00\x00\x00\x00"
    )
    return struct.pack(">I", len(body)) + body


def built_voice_type30_packet(session: int, chat_id: str, value: int = 1073121296, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    inner = _voice_inner(0x1E, device_id)
    body = _vs(1, inner) + _vn(2, int(session)) + _vs(3, f"{device_id}_{chat_id}") + _vn(4, int(value))
    return struct.pack(">I", len(body)) + body


def built_voice_join_batch(session: int, uid: int, chat_id: str, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    frame = lambda b: struct.pack(">I", len(b)) + b
    session = int(session)
    pkt_a = frame(_vs(1, _voice_inner(0x18, device_id)) + _vn(2, session) + _vs(3, str(uid)) + _vn(4, 0) + _vn(5, 0))
    pkt_b = frame(_vs(1, _voice_inner(0x18, device_id)) + _vn(2, session) + _vs(3, str(uid)) + _vn(4, 1) + _vn(5, 0))
    pkt_c = frame(
        _vs(1, _voice_inner(0x23, device_id)) + _vn(2, session) + _vs(3, f"{device_id}_{chat_id}")
        + _vn(4, 0) + _vn(5, 2**64 - 1) + _vn(6, 1)
    )
    return pkt_a + pkt_b + pkt_c


def built_voice_all_packet(session: int, chat_id: str, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    body = _vs(1, _voice_inner(0x37, device_id)) + _vn(2, int(session)) + _vs(3, f"{device_id}_{chat_id}") + _vs(4, "all")
    return struct.pack(">I", len(body)) + body


def built_udp_hello(session: int, token: int = UDP_TOKEN) -> bytes:
    return bytes([0x71, 0, 0, 0]) + UDP_HELLO_K + struct.pack(">II", token, int(session))


def built_udp_audio(seq: int, ts: int, session: int, opus_frame: bytes, ssrc: int) -> bytes:
    return b"\x41\x6f" + struct.pack(">HIII", seq & 0xFFFF, ts & 0xFFFFFFFF, ssrc & 0xFFFFFFFF, int(session)) + opus_frame


async def opus_frames_from_file(path: str, bitrate: str = "64k", volume: float = 1.0) -> List[bytes]:
    if not os.path.exists(path):
        print(f"[AUDIO] File not found: {path}")
        return []
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg", "-loglevel", "error", "-i", path, "-vn", "-ac", "1", "-ar", "48000",
        "-af", f"volume={max(0.1, min(5.0, float(volume))):.2f}",
        "-c:a", "libopus", "-application", "audio", "-frame_duration", "20",
        "-b:a", bitrate, "-cutoff", "20000", "-f", "ogg", "pipe:1",
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    data, err = await proc.communicate()
    if proc.returncode != 0 or not data:
        print(f"[AUDIO] ffmpeg failed: {err.decode(errors='ignore')[:200]}")
        return []
    pk, cur, p = [], b"", 0
    while p + 27 <= len(data) and data[p:p + 4] == b"OggS":
        n = data[p + 26]
        seg = data[p + 27:p + 27 + n]
        q = p + 27 + n
        for l in seg:
            cur += data[q:q + l]
            q += l
            if l < 255:
                pk.append(cur)
                cur = b""
        p = q
    return pk[2:]


def _clean_track_title(raw: str, max_len: int = 26) -> str:
    """Shorten YouTube titles cleanly for Free Fire's narrow in-game chat box."""
    import re
    s = str(raw or "Unknown").strip()
    s = re.sub(r'["\'`]+', "", s)
    s = re.sub(r'\([^)]*(?:official|lyric|audio|video|hd|4k|8k|full\s*song|slowed|reverb|status)[^)]*\)', '', s, flags=re.I)
    s = re.sub(r'\[[^\]]*(?:official|lyric|audio|video|hd|4k|8k|full\s*song)[^\]]*\]', '', s, flags=re.I)
    if "|" in s:
        parts = [p.strip() for p in s.split("|") if p.strip()]
        ascii_parts = [p for p in parts if any("a" <= c.lower() <= "z" for c in p)]
        s = ascii_parts[0] if ascii_parts else parts[0]
    s = re.sub(r'\s+', ' ', s).strip(" -|/,.")
    if len(s) > max_len:
        cut = s[:max_len].rstrip(" -|/,(")
        if " " in cut and len(cut) > 12:
            cut = cut.rsplit(" ", 1)[0]
        s = cut.rstrip(" -|/,(")
    return s or "Track"


class VoiceUDP:
    def __init__(self, ip: str, port: int, session: int, idle_silence: bool = True):
        self.ip, self.port, self.session = ip, int(port), int(session)
        self.idle_silence = idle_silence
        self.ssrc = random.getrandbits(32)
        self.start_ts = random.randint(0x10000000, 0x3FFFFFFF)
        self.ts = self.start_ts
        self.seq = random.getrandbits(16)
        self.transport = None
        self.task = None
        self.hello_ev = asyncio.Event()
        self.rx_count = 0
        self.queue: List[bytes] = []
        self.stats = {}
        self.is_running = False
        self.paused = False

    def _rx(self, data: bytes):
        self.rx_count += 1
        if data[:1] == b"\x71":
            self.hello_ev.set()
            print(f"[UDP] RX hello echo OK ({len(data)}B)")
            return
        if len(data) >= 16 and data[0] == 0x41:
            ssrc, sess = struct.unpack(">II", data[8:16])
            if ssrc == self.ssrc or sess == self.session:
                return
            payload = data[16:]
            st = self.stats.setdefault(sess, [0, 0])
            st[0] += 1
            if len(payload) > 1:
                st[1] += 1
                if st[1] == 1:
                    print(f"[UDP] First SPEECH frame from session={sess} ssrc={ssrc:08x} ({len(payload)}B)")

    async def hello(self, tries: int = 3, wait: float = 1.0) -> bool:
        outer = self
        class _Proto(asyncio.DatagramProtocol):
            def datagram_received(self, data, addr):
                outer._rx(data)
        loop = asyncio.get_running_loop()
        self.transport, _ = await loop.create_datagram_endpoint(_Proto, remote_addr=(self.ip, self.port))
        for _ in range(tries):
            pkt = built_udp_hello(self.session)
            self.transport.sendto(pkt)
            print(f"[UDP] TX hello -> {self.ip}:{self.port}")
            try:
                await asyncio.wait_for(self.hello_ev.wait(), wait)
                return True
            except asyncio.TimeoutError:
                pass
        print("[UDP] Warning: hello echo timeout (UDP may still work)")
        return False

    def start_stream(self):
        if self.task is None:
            self.is_running = True
            self.task = asyncio.create_task(self._run())

    async def _run(self):
        nxt = time.monotonic()
        speech_tx = 0
        try:
            while self.is_running:
                if self.paused:
                    frame = UDP_SILENCE if self.idle_silence else None
                elif self.queue:
                    frame = self.queue.pop(0)
                    speech_tx += 1
                    if speech_tx % 250 == 1:
                        print(f"[UDP] TX speech frame #{speech_tx} ({len(frame)}B, q={len(self.queue)})")
                else:
                    frame = UDP_SILENCE if self.idle_silence else None
                if frame is not None and self.transport is not None:
                    self.transport.sendto(built_udp_audio(self.seq, self.ts, self.session, frame, self.ssrc))
                    self.seq = (self.seq + 1) & 0xFFFF
                self.ts = (self.ts + 960) & 0xFFFFFFFF
                nxt += 0.02
                d = nxt - time.monotonic()
                if d > 0:
                    await asyncio.sleep(d)
                else:
                    nxt = time.monotonic()
        except asyncio.CancelledError:
            pass
        finally:
            self.is_running = False

    def stop_audio(self):
        self.queue.clear()

    async def stop(self):
        self.is_running = False
        self.queue.clear()
        if self.task:
            self.task.cancel()
            try: await self.task
            except Exception: pass
            self.task = None
        if self.transport:
            self.transport.close()
            self.transport = None


async def send_voice_server(chat_id: str, region: str = "BD", timeout: float = 8.0) -> Optional[Dict]:
    def _decode(body: bytes):
        def _rv(d, p):
            r = s = 0
            while p < len(d):
                b = d[p]; p += 1
                r |= (b & 0x7F) << s
                if not (b & 0x80): return r, p
                s += 7
            raise ValueError("truncated varint")
        out, p = {}, 0
        while p < len(body):
            t, p = _rv(body, p)
            fn, wt = t >> 3, t & 7
            if wt == 0:
                v, p = _rv(body, p)
            elif wt == 2:
                l, p = _rv(body, p)
                v = body[p:p + l]; p += l
                try:
                    x = v.decode()
                    v = x if x.isprintable() else v
                except Exception:
                    pass
            else:
                raise ValueError(f"unsupported wire type {wt}")
            out[fn] = v
        return out

    pkt = built_voice_server_packet(chat_id, region)
    for host, port in VOICE_DISPATCHERS:
        writer = None
        try:
            print(f"[VOICE] Connecting dispatcher {host}:{port} | room={region}_{chat_id}")
            reader, writer = await asyncio.wait_for(asyncio.open_connection(host, int(port)), timeout)
            writer.write(pkt[:4]); await writer.drain()
            writer.write(pkt[4:]); await writer.drain()
            hdr = await asyncio.wait_for(reader.readexactly(4), timeout)
            n = struct.unpack(">I", hdr)[0]
            if n == 0 or n > 65535:
                continue
            body = await asyncio.wait_for(reader.readexactly(n), timeout)
            res = _decode(body)
            ip, prt = res.get(1), res.get(2)
            if isinstance(ip, str) and isinstance(prt, int):
                print(f"[VOICE] Redirect -> {ip}:{prt}")
                return res
        except Exception as e:
            print(f"[VOICE] Dispatcher {host}:{port} error: {e}")
        finally:
            if writer:
                writer.close()
                try: await writer.wait_closed()
                except Exception: pass
    return None


async def run_voice_session(bot, ip: str, port: int, chat_id: str, uid: int, audio_file: str = "s1.mp3", cleanup: bool = False, timeout: float = 8.0):
    region = str(getattr(bot, "region", "BD") or "BD").upper()

    def _rv(d, p):
        r = s = 0
        while p < len(d):
            b = d[p]; p += 1
            r |= (b & 0x7F) << s
            if not (b & 0x80): return r, p
            s += 7
        raise ValueError("truncated varint")

    def _decode(body):
        out, p = {}, 0
        while p < len(body):
            t, p = _rv(body, p)
            fn, wt = t >> 3, t & 7
            if wt == 0:
                v, p = _rv(body, p)
            elif wt == 2:
                l, p = _rv(body, p)
                raw = body[p:p + l]; p += l
                if not raw:
                    v = ""
                else:
                    try:
                        x = raw.decode()
                        if x.isprintable(): v = x
                        else: raise ValueError
                    except Exception:
                        try:
                            n = _decode(raw)
                            v = n if n else raw.hex()
                        except Exception:
                            v = raw.hex()
            else:
                raise ValueError(f"unsupported wire type {wt}")
            if fn in out:
                if not isinstance(out[fn], list):
                    out[fn] = [out[fn]]
                out[fn].append(v)
            else:
                out[fn] = v
        return out

    def _decode_bin(b):
        p = 8
        def s16():
            nonlocal p
            l = struct.unpack(">H", b[p:p + 2])[0]; p += 2
            v = b[p:p + l].decode(errors="ignore"); p += l
            return v
        d = {"type": "BIN", "uuid": s16(), "device42": s16(), "dev_chat": s16(), "uid": s16()}
        p += 4; d["session"] = struct.unpack(">H", b[p:p + 2])[0]; p += 2
        d["local_ip"] = s16(); d["server_ip"] = s16()
        p += 2; d["port"] = struct.unpack(">H", b[p:p + 2])[0]; p += 2
        d["stamp"] = struct.unpack(">I", b[p:p + 4])[0]
        return d

    async def rx(reader, t=None):
        t = t or timeout
        hdr = await asyncio.wait_for(reader.readexactly(4), t)
        n = struct.unpack(">I", hdr)[0]
        if n == 0 or n > 65535:
            raise ValueError(f"bad response length: {n}")
        body = await asyncio.wait_for(reader.readexactly(n), t)
        return _decode_bin(body) if body[:4] == b"\xfe\xff\xff\x7f" else _decode(body)

    async def tx(writer, pkt, name):
        writer.write(pkt[:4]); await writer.drain()
        writer.write(pkt[4:]); await writer.drain()
        print(f"[VOICE2] TX {name} ({len(pkt)}B)")

    now_stamp = lambda: int(time.time() * 1000) & 0xFFFFFFFF

    writer = None
    pump_task = None
    ping_task = None
    udp = None
    events = []

    try:
        print(f"[VOICE2] Connecting {ip}:{port} | chat_id={chat_id} | uid={uid}")
        reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, int(port)), timeout)

        await tx(writer, built_voice_auth_packet(chat_id, uid, region), "AUTH(type 7)")
        auth = await rx(reader)
        st_obj = auth.get(1) if isinstance(auth.get(1), dict) else {}
        auth_status = st_obj.get(2)
        session = auth.get(3)
        udp_port = auth.get(2)
        if not isinstance(session, int) or not isinstance(udp_port, int):
            print(f"[VOICE2] Invalid AUTH response: {auth}")
            return
        print(f"[VOICE2] status={auth_status} session={session} udp_port={udp_port}")

        async def pump():
            try:
                while True:
                    ev = await rx(reader, 30)
                    events.append(ev)
                    if isinstance(ev, dict):
                        if ev.get("type") == "BIN":
                            print(f"[VOICE2] RX Peer BIN uid={ev.get('uid')} sess={ev.get('session')} dev={ev.get('dev_chat')}")
                        else:
                            f1 = ev.get(1) if isinstance(ev.get(1), dict) else ev.get(1)
                            print(f"[VOICE2] RX TCP cmd={f1} keys={list(ev.keys())}")
            except (asyncio.CancelledError, asyncio.IncompleteReadError, asyncio.TimeoutError):
                pass
            except Exception as e:
                print(f"[VOICE2] Reader error: {e}")

        pump_task = asyncio.create_task(pump())

        def seen(typ):
            return any(isinstance(e, dict) and isinstance(e.get(1), dict) and e[1].get(1) == typ for e in events)

        async def wait_type(typ, t):
            end = time.time() + t
            while time.time() < end:
                if seen(typ): return True
                await asyncio.sleep(0.05)
            return False

        await tx(writer, built_voice_ping_packet(session, region), "PING(type 9)")
        await asyncio.sleep(0.1)
        await tx(writer, built_voice_bin_packet(session, uid, chat_id, ip, int(port), now_stamp(), region), "BIN(#8)")

        udp = VoiceUDP(ip, udp_port, session, idle_silence=True)
        await udp.hello()
        await asyncio.sleep(1.5)

        burst = (
            built_voice_type30_packet(session, chat_id, value=udp.start_ts, region=region)
            + built_voice_join_batch(session, uid, chat_id, region)
            + built_voice_all_packet(session, chat_id, region)
        )
        await tx(writer, burst, "0x1e + JOIN x3 + ALL")

        udp.start_stream()
        bot._active_voice_client = udp

        ok_1f = await wait_type(0x1F, 4.0)
        ok_24 = await wait_type(0x24, 4.0)
        ok_38 = await wait_type(0x38, 4.0)
        print(f"[VOICE2] Ready acks: 0x1f={ok_1f} 0x24={ok_24} 0x38={ok_38}")
        await tx(writer, built_voice_bin_packet(session, uid, chat_id, ip, int(port), now_stamp(), region), "BIN(#13)")

        if audio_file:
            await bot._play_file_into_udp(audio_file, cleanup=cleanup)

        print("[VOICE2] Voice active! Keep-alive PING running (5s).")

        async def ping_loop():
            try:
                while not writer.is_closing():
                    await asyncio.sleep(5)
                    await tx(writer, built_voice_ping_packet(session, region), "PING(type 9)")
            except asyncio.CancelledError:
                pass
            except Exception as e:
                print(f"[VOICE2] Ping error: {e}")

        ping_task = asyncio.create_task(ping_loop())
        while not pump_task.done():
            await asyncio.sleep(1)
        print("[VOICE2] Voice TCP connection closed by server.")

    except asyncio.CancelledError:
        pass
    except Exception as e:
        print(f"[VOICE2] Error: {e}")
    finally:
        if ping_task:
            ping_task.cancel()
        if udp:
            if bot._active_voice_client is udp:
                bot._active_voice_client = None
            await udp.stop()
        if pump_task:
            pump_task.cancel()
        if writer:
            writer.close()
            try: await writer.wait_closed()
            except Exception: pass
        bot.busy = False


def trigger_music_pipeline(bot, gvoice_room_id, gvoice_squad_id, audio_file="s1.mp3", cleanup=False):
    async def _run():
        region = str(getattr(bot, "region", "BD") or "BD").upper()
        chat_id = str(gvoice_room_id)
        for _pfx in ("VN_", "BB_", "IDC1_", f"{region}_"):
            if chat_id.startswith(_pfx):
                chat_id = chat_id[len(_pfx):]
                break
        res = await send_voice_server(chat_id, region)
        if not res or not isinstance(res.get(1), str) or not isinstance(res.get(2), int):
            print("[VOICE] Failed to get voice server redirect")
            bot.busy = False
            return
        await bot._stop_voice_session()
        bot._voice_task = asyncio.create_task(
            run_voice_session(bot, res[1], res[2], chat_id, bot.account_uid, audio_file=audio_file, cleanup=cleanup)
        )

    if bot._main_loop and bot._main_loop.is_running():
        asyncio.run_coroutine_threadsafe(_run(), bot._main_loop)
    else:
        asyncio.create_task(_run())

def try_parse_voice_info(data: bytes, bot):
    if len(data) <= 3: return
    from protobuf_decoder.protobuf_decoder import Parser

    def find_squad_and_room(data_dict):
        if isinstance(data_dict, dict):
            if "5" in data_dict and isinstance(data_dict["5"], dict):
                f5 = data_dict["5"]
                s_id = f5.get("1") or data_dict.get("1")
                for try_key in ["14", "31", "33", "17", "16", "20"]:
                    r_id = f5.get(try_key)
                    if r_id and s_id:
                        r_id_str = str(r_id)
                        for pfx in ["VN_", "BB_", "IDC1_"]:
                            if r_id_str.startswith(pfx):
                                r_id_str = r_id_str[len(pfx):]
                                break
                        return s_id, r_id_str
            for k, v in data_dict.items():
                res = find_squad_and_room(v)
                if res[0] is not None: return res
        elif isinstance(data_dict, list):
            for item in data_dict:
                res = find_squad_and_room(item)
                if res[0] is not None: return res
        return None, None

    for header_len in range(3, 7):
        payload = data[header_len:]
        if not payload: continue
        try:
            pb = ProtoBuf(payload)
            parsed_data = pb.protobuf()
            squad_id, room_id_raw = find_squad_and_room(parsed_data)
            
            if room_id_raw:
                print(f"[SCANNER] Room ID: {room_id_raw}")
                trigger_music_pipeline(bot, str(room_id_raw), squad_id)
                return
        except Exception: pass

#
async def host_and_invite_once(bot, team_code: str, stay_in_team: bool = False):
    bot.run_count = getattr(bot, 'run_count', 0) + 1
    uid = bot.uid

    try:
        if not bot.online_writer or bot.online_writer.is_closing():
            return False, "Connection writer closed"
        if not bot.is_online:
            return False, "Bot is offline"

        while not bot.packet_queue.empty():
            try: bot.packet_queue.get_nowait()
            except: break

        # JOIN TEAMCODE
        join_pkt = bot.pgen.join_squad(team_code)
        bot.online_writer.write(join_pkt)
        await bot.online_writer.drain()

        print(f"[{uid}] Join sent for team {team_code}, waiting for response (5s)...")
        gvoice_room_id = None
        gvoice_squad_id = None
        raw_team_id = None
        owner_uid = bot.account_uid

        try:
            join_resp = await asyncio.wait_for(bot.packet_queue.get(), timeout=5.0)
            from protobuf_decoder.protobuf_decoder import Parser
            try:
                for hdr in range(3, 7):
                    try:
                        jr_raw = parse_results(Parser().parse(join_resp[hdr:].hex()))
                        jr = normalize_keys(jr_raw)
                        if "5" in jr and isinstance(jr["5"], dict):
                            f5 = jr["5"]
                            sq = f5.get("1")
                            if sq:
                                owner_uid = sq
                            for rk in ["17", "14", "31", "33"]:
                                rv = f5.get(rk)
                                if rv and (isinstance(rv, (int, str))):
                                    raw_team_id = str(rv)
                                    rv_str = raw_team_id
                                    for _pfx in ["VN_", "BB_", "IDC1_"]:
                                        if rv_str.startswith(_pfx):
                                            rv_str = rv_str[len(_pfx):]
                                            break
                                    if rv_str.isdigit() or "_" in rv_str:
                                        gvoice_room_id  = rv_str
                                        gvoice_squad_id = sq
                                        print(f"  [JOIN] room_id={gvoice_room_id} (field5.{rk})")
                                        break
                            if gvoice_room_id: break
                    except Exception: continue
            except Exception:
                pass

            if not gvoice_room_id:
                try_parse_voice_info(join_resp, bot)

        except asyncio.TimeoutError:
            print(f"[{uid}] Timeout 5s — no join response received")
            if not stay_in_team:
                return False, "Join response timeout"

        if gvoice_room_id and gvoice_squad_id:
            bot.current_room_id = gvoice_room_id
            bot.current_squad_id = gvoice_squad_id
            bot.current_squad_owner = owner_uid
            if raw_team_id:
                await bot._subscribe_team_chat(owner_uid, raw_team_id)
            print(f"[{uid}] Triggering GRTC Pipeline (room={gvoice_room_id})")
            trigger_music_pipeline(bot, gvoice_room_id, gvoice_squad_id)

        if not stay_in_team:
            await asyncio.sleep(0.5)
            leave_pkt = bot.pgen.leave_squad(bot.account_uid or 1)
            bot.online_writer.write(leave_pkt)
            await bot.online_writer.drain()
            print(f"[{uid}] Left squad (web-API mode)")

        return True, f"Joined team {team_code}"

    except Exception as e:
        return False, str(e)

#BotInstance
class BotInstance:
    def __init__(self, uid: str, password: str):
        self.uid = uid
        self.password = password
        self.key = None
        self.iv = None
        self.token = None
        self.jwt_token = None
        self.base_url = None
        self.account_uid = None
        self.region = None
        self.region_code = 25
        self.auto_accept_friend = True
        self._accepted_friends = set()
        self.online_writer = None
        self.online_reader = None
        self.chat_writer = None
        self.chat_reader = None
        self.keepalive_task = None
        self.chat_keepalive_task = None
        self.reconnect_task = None
        self._read_task = None
        self._chat_read_task = None
        self._active_voice_client = None
        self._voice_task = None
        self.is_online = False
        self.busy = False
        self.cooldown_until = 0
        self.lock = asyncio.Lock()
        self._stop_reconnect = False
        self.packet_queue = asyncio.Queue()
        self.run_count = 0
        self.pgen = None
        self._main_loop = None
        self.music_playlist = self._load_music_playlist()
        self.current_track = None
        self.temp_search_results = []
        self.playlist_chat_id = None
        self.current_room_id = None
        self.current_squad_id = None
        self.current_squad_owner = None
        self.current_team_chat_id = None
        self._last_invite_owner = None
        self.has_played_welcome = False
        self.volume = 1.0

    def _send_online_packet_threadsafe(self, pkt: bytes):
        if self._main_loop and self.online_writer and not self.online_writer.is_closing():
            async def _tx():
                try:
                    if self.online_writer and not self.online_writer.is_closing():
                        self.online_writer.write(pkt)
                        await self.online_writer.drain()
                except Exception:
                    pass
            asyncio.run_coroutine_threadsafe(_tx(), self._main_loop)

    async def _stop_voice_session(self):
        if self._active_voice_client is not None:
            try:
                await self._active_voice_client.stop()
            except Exception:
                pass
            self._active_voice_client = None
        if self._voice_task and not self._voice_task.done():
            self._voice_task.cancel()
            try:
                await asyncio.wait_for(asyncio.shield(self._voice_task), timeout=2.0)
            except Exception:
                pass
        self._voice_task = None

    async def _safe_close_connection(self):
        await self._stop_voice_session()
        for t in (self._read_task, self._chat_read_task, self.keepalive_task, self.chat_keepalive_task):
            if t and not t.done():
                t.cancel()
                try: await asyncio.wait_for(asyncio.shield(t), timeout=2.0)
                except: pass
        self._read_task = None
        self._chat_read_task = None
        self.keepalive_task = None
        self.chat_keepalive_task = None
        for w in (self.online_writer, self.chat_writer):
            if w and not w.is_closing():
                try:
                    w.close()
                    await asyncio.wait_for(w.wait_closed(), timeout=3.0)
                except: pass
        self.online_writer = None
        self.online_reader = None
        self.chat_writer = None
        self.chat_reader = None

    async def login_and_connect(self):
        self._main_loop = asyncio.get_running_loop()
        await self._safe_close_connection()

        def _do_auth():
            api = FreeFireAPI()
            return api.get(f"{self.uid}:{self.password}")

        login_result = await asyncio.get_event_loop().run_in_executor(None, _do_auth)
        if isinstance(login_result, dict) and "error" in login_result:
            self._stop_reconnect = True
            raise Exception(f"Account flagged/banned ({login_result['error']}) - reconnect stopped")
        if not login_result or login_result == "account not found":
            raise Exception("FreeFireAPI auth failed")

        self.account_uid = login_result["UserAccountUID"]
        self.jwt_token = login_result["UserAuthToken"]
        base_url = (login_result.get("BaseUrl") or "https://clientbp.ppmainecoonghj.com").strip()
        if base_url and not base_url.startswith(("http://", "https://")):
            base_url = "https://" + base_url
        self.base_url = base_url.rstrip("/")
        self.region = login_result["LockRegion"]
        self.region_code = int(login_result.get("RegionCode") or 25)
        online_ip   = login_result["GameServerAddress"]["onlineip"]
        online_port = login_result["GameServerAddress"]["onlineport"]
                
        auth_packet = bytes(login_result["UserAuthPacket"])
        logindata   = login_result["logindata"]

        jsdata = {
            "iv": login_result["iv"],
            "key": login_result["key"],
            "LockRegion": self.region,
            "UserNickName": login_result["UserNickName"],
            "ClientVersion": login_result["ClientVersion"],
        }
        self.pgen = GPackGEN(logindata, jsdata)

        reader, writer = await asyncio.open_connection(online_ip, int(online_port))
        writer.write(auth_packet)
        await writer.drain()
        ka_init = bytes.fromhex(f"02{self.region_code:02X}")
        writer.write(ka_init)
        await writer.drain()
        self.online_reader = reader
        self.online_writer = writer
        await asyncio.sleep(3.0)
        self.is_online = True
        print(f"[{self.uid[:8]}] TCP connected ✅")

        self._read_task     = asyncio.create_task(self._read_responses())
        self.keepalive_task = asyncio.create_task(self._delayed_keep_alive())

        chat_ip = login_result["GameServerAddress"].get("chatip")
        chat_port = login_result["GameServerAddress"].get("chatport")
        chat_auth_packet = bytes(login_result.get("UserChatAuthPacket") or b"")
        if chat_ip and chat_port and chat_auth_packet:
            try:
                c_reader, c_writer = await asyncio.open_connection(chat_ip, int(chat_port))
                c_writer.write(chat_auth_packet)
                await c_writer.drain()
                c_writer.write(ka_init)
                await c_writer.drain()
                self.chat_reader = c_reader
                self.chat_writer = c_writer
                self._chat_read_task = asyncio.create_task(self._read_chat_responses())
                self.chat_keepalive_task = asyncio.create_task(self._chat_keep_alive())
                print(f"[{self.uid[:8]}] CHAT connected ✅ ({chat_ip}:{chat_port})")
            except Exception as ce:
                print(f"[{self.uid[:8]}] CHAT connect skipped: {ce}")

    async def _delayed_keep_alive(self):
        ka_pkt = bytes.fromhex(f"02{self.region_code:02X}")
        while self.is_online:
            try:
                if self.online_writer and not self.online_writer.is_closing():
                    self.online_writer.write(ka_pkt)
                    await asyncio.wait_for(self.online_writer.drain(), timeout=3.0)
                await asyncio.sleep(3)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[{self.uid[:8]}] KeepAlive error: {e}")
                self.is_online = False
                break

    async def _confirm_friend_request(self, target_uid: int):
        if not self.jwt_token or not self.base_url or not self.account_uid:
            return False
        if target_uid in self._accepted_friends:
            return True
        url = f"{self.base_url}/ConfirmFriendRequest"
        payload = AES_CBC128(
            pb_encode({1: int(target_uid), 2: int(self.account_uid)}),
            OB56_KEY,
            OB56_IV,
        )
        headers = {
            "Accept": "*/*",
            "Accept-Encoding": "deflate, gzip",
            "Authorization": f"Bearer {self.jwt_token}",
            "Content-Type": "application/x-www-form-urlencoded",
            "Host": urlparse(self.base_url).netloc,
            "ReleaseVersion": OB_VERSION,
            "User-Agent": UNITY_USER_AGENT,
            "X-GA": "v1 1",
            "X-GA-SV": str(int(time.time())),
            "X-Unity-Version": UNITY_VERSION,
        }

        def _post():
            return requests.post(url, data=payload, headers=headers, verify=False, timeout=8)

        try:
            resp = await asyncio.get_event_loop().run_in_executor(None, _post)
            if resp.status_code == 200:
                self._accepted_friends.add(target_uid)
                nick = ""
                try:
                    info = ProtoBuf(resp.content).protobuf()
                    nick = info.get("3") or ""
                except Exception:
                    pass
                print(f"[{self.uid[:8]}] [FRIEND ACCEPT] uid={target_uid} ({nick}) OK")
                return True
            print(f"[{self.uid[:8]}] [FRIEND ACCEPT] uid={target_uid} HTTP {resp.status_code}")
            return False
        except Exception as e:
            print(f"[{self.uid[:8]}] [FRIEND ACCEPT ERROR] uid={target_uid}: {e}")
            return False

    def _handle_incoming_friend_packet(self, payload: bytes) -> bool:
        """Detect incoming 0600 friend request packets and trigger auto-accept."""
        if not self.auto_accept_friend or not payload:
            return False
        try:
            decoded = ProtoBuf(payload).protobuf()
        except Exception:
            return False
        if not isinstance(decoded, dict):
            return False
        f1 = decoded.get("1")
        f2 = decoded.get("2")
        f4 = decoded.get("4")
        f5 = decoded.get("5")
        if (
            f1 == int(self.account_uid)
            and f2 == 6
            and f4 == 1
            and isinstance(f5, dict)
        ):
            target_uid = f5.get("1")
            f12 = f5.get("12")
            if (
                isinstance(target_uid, int)
                and target_uid > 0
                and target_uid != int(self.account_uid)
                and f12 == 8
            ):
                print(f"[{self.uid[:8]}] [ONLINE] Friend request from uid={target_uid} -> auto-accepting...")
                asyncio.create_task(self._confirm_friend_request(target_uid))
                return True
        return False

    async def _send_chat_reply(self, chat_id: int, chat_type: int, text: str):
        if not self.chat_writer or self.chat_writer.is_closing() or not self.pgen:
            return
        try:
            pkt = self.pgen.send_chat(chat_id, chat_type, text)
            self.chat_writer.write(pkt)
            await self.chat_writer.drain()
        except Exception as e:
            print(f"[{self.uid[:8]}] [CHAT SEND ERROR] {e}")

    async def _send_random_progress(self, reply_id: int, chat_type: int, label: str, stage: str):
        """Show a realistic, varied progress percentage at a completed processing stage."""
        ranges = {
            "start": (10, 20),
            "middle": (30, 60),
            "encode": (60, 90),
            "done": (100, 100),
        }
        low, high = ranges.get(stage, (10, 90))
        percent = random.randint(low, high)
        await self._send_chat_reply(
            reply_id, chat_type,
            f"[00FFFF]{label}: [FFFF00]{percent}%"
        )

    async def _play_welcome_voice(self):
        """Speak the JXE-style welcome once, after the voice UDP stream is ready."""
        if self.has_played_welcome:
            return
        udp = self._active_voice_client
        if udp is None or not getattr(udp, "is_running", False):
            return
        temp_mp3 = None
        try:
            fd, temp_mp3 = tempfile.mkstemp(prefix="diablo_welcome_", suffix=".mp3")
            os.close(fd)
            communicate = edge_tts.Communicate(
                "Welcome to DIABLOs Music Bot",
                "en-US-ChristopherNeural",
                rate="-10%",
                pitch="-15Hz",
            )
            await communicate.save(temp_mp3)
            frames = await opus_frames_from_file(temp_mp3, volume=self.volume)
            if frames and self._active_voice_client is udp and udp.is_running:
                udp.queue.extend(frames)
                self.has_played_welcome = True
                print(f"[{self.uid[:8]}] [WELCOME] Playing voice welcome ({len(frames)} frames)")
            else:
                print(f"[{self.uid[:8]}] [WELCOME] No voice frames generated")
        except Exception as e:
            print(f"[{self.uid[:8]}] [WELCOME TTS ERROR] {e}")
        finally:
            if temp_mp3 and os.path.exists(temp_mp3):
                try:
                    os.remove(temp_mp3)
                except Exception:
                    pass

    async def _say_voice_text(self, text: str, reply_id: int, chat_type: int):
        """Convert /say text to speech and play it in the active team voice room."""
        udp = self._active_voice_client
        if udp is None or not getattr(udp, "is_running", False):
            await self._send_chat_reply(reply_id, chat_type, "[FF0000]Bot is not connected to a Team Voice room. Join a team first.")
            return
        temp_mp3 = None
        try:
            await self._send_random_progress(reply_id, chat_type, "Preparing speech", "start")
            fd, temp_mp3 = tempfile.mkstemp(prefix="diablo_say_", suffix=".mp3")
            os.close(fd)
            communicate = edge_tts.Communicate(
                text,
                "en-US-ChristopherNeural",
                rate="-10%",
                pitch="-15Hz",
            )
            await communicate.save(temp_mp3)
            await self._send_random_progress(reply_id, chat_type, "Speech generated", "middle")
            frames = await opus_frames_from_file(temp_mp3, volume=self.volume)
            if frames and self._active_voice_client is udp and udp.is_running:
                await self._send_random_progress(reply_id, chat_type, "Preparing audio", "encode")
                udp.queue.extend(frames)
                await self._send_random_progress(reply_id, chat_type, "Speech ready", "done")
                await self._send_chat_reply(reply_id, chat_type, f"[00FF00]Speaking: [00FFFF]{text[:120]}")
                print(f"[{self.uid[:8]}] [SAY] Queued {len(frames)} voice frames")
            else:
                await self._send_chat_reply(reply_id, chat_type, "[FF0000]Could not generate voice audio.")
        except Exception as e:
            print(f"[{self.uid[:8]}] [SAY TTS ERROR] {e}")
            await self._send_chat_reply(reply_id, chat_type, "[FF0000]Text-to-speech failed. Please try again.")
        finally:
            if temp_mp3 and os.path.exists(temp_mp3):
                try:
                    os.remove(temp_mp3)
                except Exception:
                    pass

    async def _subscribe_team_chat(self, owner_uid: int, raw_team_id: str):
        if not self.chat_writer or self.chat_writer.is_closing() or not self.pgen or not raw_team_id:
            return
        try:
            pkt = self.pgen.auth_team_chat(owner_uid, raw_team_id)
            self.chat_writer.write(pkt)
            await self.chat_writer.drain()
            self.current_team_chat_id = str(raw_team_id)
            print(f"[{self.uid[:8]}] [CHAT] Team chat subscribed (owner={owner_uid} team={raw_team_id})")
            await self._send_chat_reply(owner_uid, 0, "[00FF00]Bot successfully connected with team chat & voice chat")
        except Exception as e:
            print(f"[{self.uid[:8]}] [TEAM CHAT AUTH ERROR] {e}")

    async def _search_youtube(self, query: str) -> List[Dict]:
        yt_cmd = shutil.which("yt-dlp") or "yt-dlp"
        try:
            proc = await asyncio.create_subprocess_exec(
                yt_cmd, f"ytsearch5:{query}", "--dump-json", "--flat-playlist", "--no-playlist",
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await proc.communicate()
            results = []
            for line in stdout.decode("utf-8", errors="ignore").strip().splitlines():
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    vid = data.get("id")
                    if not vid:
                        continue
                    results.append({
                        "id": vid,
                        "title": data.get("title", "Unknown"),
                        "channel": data.get("channel") or data.get("uploader") or "",
                        "url": f"https://www.youtube.com/watch?v={vid}",
                        "duration": data.get("duration_string", "?"),
                    })
                except Exception:
                    pass
            self.temp_search_results = results
            return results
        except Exception as e:
            print(f"[{self.uid[:8]}] [YT SEARCH ERROR] {e}")
            return []

    async def _play_file_into_udp(self, audio_file: str, cleanup: bool = False):
        try:
            frames = await opus_frames_from_file(audio_file, volume=self.volume)
        finally:
            if cleanup and os.path.exists(audio_file):
                try:
                    os.remove(audio_file)
                    parent_dir = os.path.dirname(audio_file)
                    if os.path.basename(parent_dir).startswith("musicff_"):
                        os.rmdir(parent_dir)
                except Exception:
                    pass
        if not frames:
            print(f"[{self.uid[:8]}] [AUDIO] No Opus frames produced for {audio_file}")
            return False
        udp = self._active_voice_client
        if udp is None or not getattr(udp, "is_running", False):
            return False
        udp.queue.clear()
        udp.queue.extend(frames)
        print(f"[{self.uid[:8]}] [AUDIO] Queued {len(frames)} frames ({len(frames)*0.02:.1f}s)")
        return True

    def _playlist_file(self):
        base = os.environ.get("DIABLO_DATA_DIR") or os.path.join(os.getcwd(), "data")
        safe_uid = re.sub(r"[^A-Za-z0-9_-]", "_", str(self.uid))
        folder = os.path.join(base, "music_cache", safe_uid)
        os.makedirs(folder, exist_ok=True)
        return os.path.join(folder, "playlist.json")

    def _load_music_playlist(self):
        try:
            with open(self._playlist_file(), "r", encoding="utf-8") as f:
                items = json.load(f)
            return [item for item in items if isinstance(item, dict)
                    and item.get("file") and os.path.isfile(item["file"])]
        except Exception:
            return []

    def _save_music_playlist(self):
        try:
            with open(self._playlist_file(), "w", encoding="utf-8") as f:
                json.dump(self.music_playlist, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[{self.uid[:8]}] [PLAYLIST SAVE ERROR] {e}")

    def _music_cache_dir(self):
        base = os.environ.get("DIABLO_DATA_DIR") or os.path.join(os.getcwd(), "data")
        safe_uid = re.sub(r"[^A-Za-z0-9_-]", "_", str(self.uid))
        path = os.path.join(base, "music_cache", safe_uid)
        os.makedirs(path, exist_ok=True)
        return path

    async def _download_youtube_to_cache(self, track: Dict, reply_id: int, chat_type: int):
        """Download a selected search result once and keep it for /play."""
        yt_cmd = shutil.which("yt-dlp") or "yt-dlp"
        cache_dir = self._music_cache_dir()
        video_id = re.sub(r"[^A-Za-z0-9_-]", "_", str(track.get("id") or "track"))
        target_mp3 = os.path.join(cache_dir, f"{video_id}.mp3")
        try:
            if os.path.isfile(target_mp3) and os.path.getsize(target_mp3) > 0:
                track["file"] = target_mp3
                self.music_playlist.append(track)
                self._save_music_playlist()
                await self._send_chat_reply(reply_id, chat_type,
                    f"[00FF00]Saved to playlist: [00FFFF]{_clean_track_title(track['title'], 28)}")
                return

            await self._send_random_progress(reply_id, chat_type, "Downloading song", "start")
            out_tmpl = os.path.join(cache_dir, f"{video_id}.%(ext)s")
            proc = await asyncio.create_subprocess_exec(
                yt_cmd, "-x", "--audio-format", "mp3", "--audio-quality", "0",
                "-o", out_tmpl, "--no-playlist", track["url"],
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            _, stderr = await proc.communicate()
            if proc.returncode != 0 or not os.path.isfile(target_mp3):
                err_txt = stderr.decode("utf-8", errors="ignore")[:180]
                print(f"[{self.uid[:8]}] [YT DOWNLOAD ERROR] {err_txt}")
                await self._send_chat_reply(reply_id, chat_type,
                    "[FF0000]Download failed! Song was not added to playlist.")
                return

            track["file"] = target_mp3
            self.music_playlist.append(track)
            self._save_music_playlist()
            await self._send_random_progress(reply_id, chat_type, "Download complete", "done")
            await self._send_chat_reply(reply_id, chat_type,
                f"[00FF00]Saved to playlist: [00FFFF]{_clean_track_title(track['title'], 28)}")
        except Exception as e:
            print(f"[{self.uid[:8]}] [YT CACHE ERROR] {e}")
            await self._send_chat_reply(reply_id, chat_type, "[FF0000]Could not save this song.")

    async def _play_cached_track(self, track: Dict, reply_id: int, chat_type: int):
        path = track.get("file")
        title = _clean_track_title(track.get("title", "Unknown"), 28)
        if not path or not os.path.isfile(path):
            await self._send_chat_reply(reply_id, chat_type,
                "[FF0000]Saved audio file is missing. Search the song again.")
            return
        await self._send_chat_reply(reply_id, chat_type, f"[00FFFF]Loading saved song: {title}")
        try:
            if self._active_voice_client is not None and getattr(self._active_voice_client, "is_running", False):
                ok = await self._play_file_into_udp(path, cleanup=False)
                if not ok:
                    await self._send_chat_reply(reply_id, chat_type, "[FF0000]Audio playback failed.")
                    return
            elif self.current_room_id:
                self.busy = True
                trigger_music_pipeline(self, self.current_room_id, self.current_squad_id,
                                       audio_file=path, cleanup=False)
            else:
                await self._send_chat_reply(reply_id, chat_type,
                    "[FFFF00]Saved song is ready. Invite bot or use /join <teamcode> first.")
                return
            self.current_track = track
            await self._send_chat_reply(reply_id, chat_type, f"[00FF00]Now playing: [00FFFF]{title}")
        except Exception as e:
            print(f"[{self.uid[:8]}] [CACHED PLAY ERROR] {e}")
            await self._send_chat_reply(reply_id, chat_type, "[FF0000]Could not play saved song.")

    async def _download_and_play_youtube(self, url: str, title: str, reply_id: int, chat_type: int):
        yt_cmd = shutil.which("yt-dlp") or "yt-dlp"
        tmp_dir = tempfile.mkdtemp(prefix="musicff_")
        out_tmpl = os.path.join(tmp_dir, "track.%(ext)s")
        target_mp3 = os.path.join(tmp_dir, "track.mp3")
        try:
            await self._send_random_progress(reply_id, chat_type, "Downloading song", "start")
            proc = await asyncio.create_subprocess_exec(
                yt_cmd, "-x", "--audio-format", "mp3", "--audio-quality", "0",
                "-o", out_tmpl, "--no-playlist", url,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            _, stderr = await proc.communicate()
            if proc.returncode != 0 or not os.path.exists(target_mp3):
                err_txt = stderr.decode("utf-8", errors="ignore")[:120]
                print(f"[{self.uid[:8]}] [YT DOWNLOAD ERROR] {err_txt}")
                await self._send_chat_reply(reply_id, chat_type, "[FF0000]Download failed! Try another song.")
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return

            await self._send_random_progress(reply_id, chat_type, "Download complete", "middle")
            if self._active_voice_client is not None and getattr(self._active_voice_client, "is_running", False):
                ok = await self._play_file_into_udp(target_mp3, cleanup=True)
                if ok:
                    await self._send_random_progress(reply_id, chat_type, "Audio prepared", "encode")
                    await self._send_random_progress(reply_id, chat_type, "Playback ready", "done")
                if ok:
                    self.current_track = {"title": title, "url": url}
                msg = f"[00FF00]Now playing: [00FFFF]{_clean_track_title(title, 28)}" if ok else "[FF0000]Audio encode failed."
                await self._send_chat_reply(reply_id, chat_type, msg)
            elif self.current_room_id:
                self.busy = True
                trigger_music_pipeline(self, self.current_room_id, self.current_squad_id, audio_file=target_mp3, cleanup=True)
                self.current_track = {"title": title, "url": url}
                await self._send_chat_reply(reply_id, chat_type, f"[00FF00]Now playing: [00FFFF]{_clean_track_title(title, 28)}")
            else:
                shutil.rmtree(tmp_dir, ignore_errors=True)
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]Saved to playlist! Invite bot or use /join <teamcode> to play.")
        except Exception as e:
            print(f"[{self.uid[:8]}] [YT PLAY ERROR] {e}")
            shutil.rmtree(tmp_dir, ignore_errors=True)
            await self._send_chat_reply(reply_id, chat_type, "[FF0000]Playback error! Please try again.")

    async def _chat_join_cmd(self, team_code: str, reply_id: int, chat_type: int):
        ok, msg = await self.run_host_bot(team_code, stay_in_team=True)
        reply = f"[00FF00]Joined team {team_code} & playing music!" if ok else f"[FF0000]Join failed: {msg}"
        await self._send_chat_reply(reply_id, chat_type, reply)

    async def _handle_chat_packet(self, payload: bytes):
        if not payload:
            return
        try:
            decoded = ProtoBuf(payload).protobuf()
        except Exception:
            return
        if not isinstance(decoded, dict):
            return
        f5 = decoded.get("5")
        if not isinstance(f5, dict):
            return
        sender_uid = f5.get("1")
        chat_id = f5.get("2")
        chat_type = f5.get("3") or 0
        message = f5.get("4")
        if not isinstance(sender_uid, int) or sender_uid <= 0 or sender_uid == int(self.account_uid or 0):
            return
        if isinstance(message, bytes):
            message = message.decode("utf-8", errors="ignore")
        if not isinstance(message, str) or not message.strip():
            return
        cmd = message.strip()
        reply_id = sender_uid if chat_type == 2 else (chat_id or self.current_squad_owner or sender_uid)
        print(f"[{self.uid[:8]}] [CHAT] uid={sender_uid} chat_id={chat_id} type={chat_type} msg={cmd}")
        low = cmd.lower()
        if low in ("/help", "/cmds"):
            await self._send_chat_reply(
                reply_id, chat_type,
                "[FFFF00]Diablo Music Bot Commands:\n"
                "[00FF00]/join <teamcode> - Join team\n"
                "[00FF00]/search <song> - Search YouTube\n"
                "[00FF00]/play [num] - Play / show playlist\n"
                "[00FF00]/remove <num> - Remove song\n"
                "[00FF00]/stop - Stop music\n"
                "[00FF00]/leave - Leave team\n"
                "[00FF00]/status - Bot status\n"
                "[00FF00]/say <text> - Speak in team voice\n"
                "[00FF00]/volup or ++ - Increase volume\n"
                "[00FF00]/voldown or -- - Decrease volume\n"
                "[00FF00]/pause - Pause audio\n"
                "[00FF00]/resume - Resume audio\n"
                "[00FF00]/skip - Play next saved song\n"
                "[00FF00]/queue - Show saved songs\n"
                "[00FF00]/np - Show current song\n"
                "[00FF00]/ping - Check bot response"
            )
            if not self.has_played_welcome:
                await self._play_welcome_voice()
        elif low == "/say" or low.startswith("/say "):
            say_text = cmd[4:].strip()
            if not say_text:
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]Usage: /say <anything>")
                return
            if len(say_text) > 500:
                await self._send_chat_reply(reply_id, chat_type, "[FF0000]Text too long! Maximum 500 characters.")
                return
            asyncio.create_task(self._say_voice_text(say_text, reply_id, chat_type))
        elif low.startswith("/join"):
            tc = "".join(ch for ch in cmd[5:] if ch.isdigit())
            if not tc:
                await self._send_chat_reply(reply_id, chat_type, "[FF0000]Usage: /join <teamcode>")
                return
            await self._send_chat_reply(reply_id, chat_type, f"[00FFFF]Joining team {tc}...")
            asyncio.create_task(self._chat_join_cmd(tc, reply_id, chat_type))
        elif low.startswith("/search "):
            query = cmd[8:].strip()
            if not query:
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]Usage: /search <song name>")
                return
            await self._send_chat_reply(reply_id, chat_type, f"[00FFFF]Searching: {query}...")
            results = await self._search_youtube(query)
            if not results:
                await self._send_chat_reply(reply_id, chat_type, "[FF0000]No results found.")
                return
            self.playlist_chat_id = reply_id
            lines = [f"[FFFF00]Search: {query}"]
            for i, r in enumerate(results):
                clean_t = _clean_track_title(r["title"], max_len=24)
                dur = r.get("duration") or "?"
                lines.append(f"[FFFFFF]{i+1}. [00FFFF]{clean_t} [AAAAAA]({dur})")
            lines.append("[00FF00]Reply !1-!5 to play")
            await self._send_chat_reply(reply_id, chat_type, "\n".join(lines))
        elif low == "/search":
            await self._send_chat_reply(reply_id, chat_type, "[FFFF00]Usage: /search <song name>")
        elif cmd in ("!1", "!2", "!3", "!4", "!5") and self.temp_search_results:
            if self.playlist_chat_id in (None, chat_id, reply_id, sender_uid):
                idx = int(cmd[1:]) - 1
                if 0 <= idx < len(self.temp_search_results):
                    selected = self.temp_search_results[idx]
                    self.temp_search_results.clear()
                    self.playlist_chat_id = None
                    asyncio.create_task(self._download_youtube_to_cache(selected, reply_id, chat_type))
                else:
                    await self._send_chat_reply(reply_id, chat_type, "[FF0000]Invalid selection number.")
        elif low in ("/queue", "/playlist"):
            if not self.music_playlist:
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]Queue is empty! Use /search <song>")
            else:
                lines = ["[FFFF00]Music Queue / Saved Playlist:"]
                for i, item in enumerate(self.music_playlist[:15]):
                    title = _clean_track_title(item.get("title", "Unknown"), 30)
                    lines.append(f"[FFFFFF]{i+1}. [00FFFF]{title}")
                await self._send_chat_reply(reply_id, chat_type, "\n".join(lines))
        elif low.startswith("/play "):
            arg = cmd[6:].strip()
            if arg.isdigit():
                idx = int(arg) - 1
                if 0 <= idx < len(self.music_playlist):
                    selected = self.music_playlist[idx]
                    asyncio.create_task(self._play_cached_track(selected, reply_id, chat_type))
                else:
                    await self._send_chat_reply(reply_id, chat_type, f"[FF0000]Invalid number! Total: {len(self.music_playlist)}")
            else:
                await self._send_chat_reply(reply_id, chat_type, "[FF0000]Usage: /play <number>")
        elif low == "/play":
            if not self.music_playlist:
                if self.current_room_id:
                    if self._active_voice_client is not None and getattr(self._active_voice_client, "is_running", False):
                        await self._play_file_into_udp("s1.mp3", cleanup=False)
                    else:
                        self.busy = True
                        trigger_music_pipeline(self, self.current_room_id, self.current_squad_id, audio_file="s1.mp3")
                    self.current_track = {"title": "Default Track", "file": "s1.mp3"}
                    await self._send_chat_reply(reply_id, chat_type, "[00FF00]Now playing: [00FFFF]Default Track")
                else:
                    await self._send_chat_reply(reply_id, chat_type, "[FFFF00]Playlist empty! Use /search <song>")
            else:
                lines = ["[FFFF00]Playlist:"]
                for i, s in enumerate(self.music_playlist[:8]):
                    clean_t = _clean_track_title(s["title"], max_len=24)
                    lines.append(f"[FFFFFF]{i+1}. [00FFFF]{clean_t} [00FF00](SAVED)")
                lines.append("[00FF00]/play <num> | /remove <num>")
                await self._send_chat_reply(reply_id, chat_type, "\n".join(lines))
        elif low.startswith("/remove "):
            arg = cmd[8:].strip()
            if arg.isdigit():
                idx = int(arg) - 1
                if 0 <= idx < len(self.music_playlist):
                    rem = self.music_playlist.pop(idx)
                    self._save_music_playlist()
                    await self._send_chat_reply(reply_id, chat_type, f"[00FF00]Removed: {rem['title'][:40]}")
                else:
                    await self._send_chat_reply(reply_id, chat_type, f"[FF0000]Invalid number! Total: {len(self.music_playlist)}")
            else:
                await self._send_chat_reply(reply_id, chat_type, "[FF0000]Usage: /remove <number>")
        elif low == "/ping":
            started = time.monotonic()
            await self._send_chat_reply(reply_id, chat_type, f"[00FF00]Pong! Bot is online | {int((time.monotonic()-started)*1000)}ms")
        elif low in ("/np", "/nowplaying"):
            if self.current_track:
                title = _clean_track_title(self.current_track.get("title", "Unknown"), 45)
                await self._send_chat_reply(reply_id, chat_type, f"[00FF00]Now Playing: [00FFFF]{title}")
            else:
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]No current song information.")
        elif low == "/skip":
            if not self.music_playlist:
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]No saved next song. Use /search <song>")
            else:
                next_index = 0
                if self.current_track:
                    for i, item in enumerate(self.music_playlist):
                        if item.get("file") == self.current_track.get("file") or item.get("url") == self.current_track.get("url"):
                            next_index = i + 1
                            break
                if next_index >= len(self.music_playlist):
                    await self._send_chat_reply(reply_id, chat_type, "[FFFF00]No next saved song in playlist.")
                else:
                    next_track = self.music_playlist[next_index]
                    asyncio.create_task(self._play_cached_track(next_track, reply_id, chat_type))
        elif low.startswith("/volup") or (cmd and set(cmd) == {"+"}):
            parts = low.split()
            if low.startswith("/volup") and len(parts) > 1 and parts[1].isdigit():
                self.volume = max(0.1, min(5.0, int(parts[1]) / 100.0))
            else:
                steps = len(cmd) if cmd and set(cmd) == {"+"} else 1
                self.volume = max(0.1, min(5.0, round(self.volume + (0.15 * steps), 2)))
            await self._send_chat_reply(reply_id, chat_type,
                f"[00FF00]Volume increased: {int(self.volume * 100)}%")
        elif low.startswith("/voldown") or (cmd and set(cmd) == {"-"}):
            parts = low.split()
            if low.startswith("/voldown") and len(parts) > 1 and parts[1].isdigit():
                self.volume = max(0.1, min(5.0, int(parts[1]) / 100.0))
            else:
                steps = len(cmd) if cmd and set(cmd) == {"-"} else 1
                self.volume = max(0.1, min(5.0, round(self.volume - (0.15 * steps), 2)))
            await self._send_chat_reply(reply_id, chat_type,
                f"[00FF00]Volume decreased: {int(self.volume * 100)}%")
        elif low == "/pause":
            udp = self._active_voice_client
            if udp is None or not getattr(udp, "is_running", False):
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]No active Team Voice audio session.")
            elif getattr(udp, "paused", False):
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]Audio is already paused. Use /resume.")
            else:
                udp.paused = True
                await self._send_chat_reply(reply_id, chat_type, "[00FF00]Audio paused. Use /resume to continue.")
        elif low == "/resume":
            udp = self._active_voice_client
            if udp is None or not getattr(udp, "is_running", False):
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]No active Team Voice audio session.")
            elif not getattr(udp, "paused", False):
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]Audio is already playing.")
            else:
                udp.paused = False
                await self._send_chat_reply(reply_id, chat_type, "[00FF00]Audio resumed.")
        elif low == "/leave":
            await self._stop_voice_session()
            self.busy = False
            self.current_room_id = None
            self.current_squad_id = None
            self.current_team_chat_id = None
            if self.online_writer and not self.online_writer.is_closing() and self.pgen:
                self.online_writer.write(self.pgen.leave_squad(self.account_uid or 1))
                await self.online_writer.drain()
            await self._send_chat_reply(reply_id, chat_type, "[00FF00]Left team.")
        elif low == "/stop":
            udp = self._active_voice_client
            if udp is not None and getattr(udp, "is_running", False):
                udp.stop_audio()
                udp.paused = False
                self.current_track = None
                await self._send_chat_reply(reply_id, chat_type, "[FF0000]Audio stopped.")
            else:
                await self._send_chat_reply(reply_id, chat_type, "[FFFF00]Nothing is playing.")
        elif low == "/status":
            st = "Playing" if (self._active_voice_client and getattr(self._active_voice_client, "is_running", False)) else ("Busy" if self.busy else "Ready")
            await self._send_chat_reply(reply_id, chat_type, f"[00FF00]Bot Online ({st}) | Playlist: {len(self.music_playlist)} | Region: {self.region}")
        elif cmd.startswith("/"):
            await self._send_chat_reply(reply_id, chat_type, "[FF0000]Unknown command! Use /help")

    async def _chat_keep_alive(self):
        ka_pkt = bytes.fromhex(f"02{self.region_code:02X}")
        while self.is_online and self.chat_writer and not self.chat_writer.is_closing():
            try:
                await asyncio.sleep(10)
                if self.chat_writer and not self.chat_writer.is_closing():
                    self.chat_writer.write(ka_pkt)
                    await asyncio.wait_for(self.chat_writer.drain(), timeout=3.0)
            except asyncio.CancelledError:
                break
            except Exception:
                break

    async def _read_chat_responses(self):
        try:
            while self.is_online and self.chat_reader:
                try:
                    header = await self.chat_reader.readexactly(5)
                    length = int.from_bytes(header[1:5], "big")
                    if length > 5_000_000:
                        break
                    body = await self.chat_reader.readexactly(length) if length else b""
                    if header[:2] == b"\x12\x00":
                        await self._handle_chat_packet(body)
                except asyncio.IncompleteReadError:
                    break
                except asyncio.CancelledError:
                    raise
                except Exception:
                    break
        except asyncio.CancelledError:
            pass

    def _handle_incoming_squad_packet(self, payload: bytes) -> bool:
        """Auto-accept incoming 0500 squad invites and play music when invited."""
        if not payload or not self.pgen:
            return False
        try:
            decoded = ProtoBuf(payload).protobuf()
        except Exception:
            return False
        if not isinstance(decoded, dict):
            return False
        f2 = decoded.get("2")
        f4 = decoded.get("4")
        f5 = decoded.get("5")
        if f2 == 5 and f4 == 3 and isinstance(f5, dict):
            owner_uid = f5.get("1")
            group_id = f5.get("8")
            if owner_uid and group_id:
                self._last_invite_owner = owner_uid
                print(f"[{self.uid[:8]}] [ONLINE] Squad invite from uid={owner_uid} group={group_id} -> accepting...")
                async def _accept():
                    try:
                        if self.online_writer and not self.online_writer.is_closing():
                            self.online_writer.write(self.pgen.accept_squad(owner_uid, group_id))
                            await self.online_writer.drain()
                    except Exception as e:
                        print(f"[{self.uid[:8]}] [INVITE ACCEPT ERROR] {e}")
                asyncio.create_task(_accept())
                return True
        if not self.busy and f2 == 5 and f4 != 3 and isinstance(f5, dict):
            sq = f5.get("1")
            owner_uid = self._last_invite_owner or sq or self.account_uid
            print(f"[{self.uid[:8]}] [TEAM F5] f4={f4} fields={ {k: f5.get(k) for k in ('1','14','16','17','31','33') if f5.get(k) is not None} }")
            for rk in ("17", "14", "31", "33"):
                rv = f5.get(rk)
                if rv:
                    raw_team_id = str(rv)
                    rv_str = raw_team_id
                    for _pfx in ("VN_", "BB_", "IDC1_"):
                        if rv_str.startswith(_pfx):
                            rv_str = rv_str[len(_pfx):]
                            break
                    if rv_str.isdigit() or "_" in rv_str:
                        print(f"[{self.uid[:8]}] [INVITE] Joined squad -> room={rv_str} (playing music)")
                        self.current_room_id = rv_str
                        self.current_squad_id = sq
                        self.current_squad_owner = owner_uid
                        asyncio.create_task(self._subscribe_team_chat(owner_uid, raw_team_id))
                        self.busy = True
                        trigger_music_pipeline(self, rv_str, sq)
                        return True
        return False

    async def _read_responses(self):
        try:
            while self.is_online:
                try:
                    header = await self.online_reader.readexactly(5)
                    length = int.from_bytes(header[1:5], "big")
                    if length > 5_000_000:
                        self.is_online = False
                        break
                    body = await self.online_reader.readexactly(length) if length else b""
                    if header[:2] == b"\x06\x00" and self._handle_incoming_friend_packet(body):
                        continue
                    if header[:2] == b"\x05\x00" and self._handle_incoming_squad_packet(body):
                        continue
                    await self.packet_queue.put(header + body)
                except asyncio.IncompleteReadError:
                    self.is_online = False
                    break
                except asyncio.CancelledError:
                    raise
                except Exception:
                    self.is_online = False
                    break
        except asyncio.CancelledError:
            pass

    async def _reconnect_loop(self):
        backoff = 15
        while not self._stop_reconnect:
            if not self.is_online and not self.busy:
                await asyncio.sleep(backoff)
                if self.busy:
                    continue
                try:
                    await self.login_and_connect()
                    backoff = 15
                except Exception as e:
                    print(f"[{self.uid[:8]}] Reconnect failed: {e} (retry in {backoff}s)")
                    backoff = min(backoff * 2, 120)
            await asyncio.sleep(5)

    async def start(self):
        await self.login_and_connect()
        self._stop_reconnect = False
        self.reconnect_task = asyncio.create_task(self._reconnect_loop())

    async def close(self):
        self._stop_reconnect = True
        self.is_online = False
        if self.keepalive_task: self.keepalive_task.cancel()
        if self.reconnect_task: self.reconnect_task.cancel()
        await self._safe_close_connection()

    def is_available(self) -> bool:
        # 10-minute safety timeout
        if self.busy and hasattr(self, '_busy_start_time') and time.time() - self._busy_start_time > 600:
            self.busy = False
        return self.is_online and not self.busy and time.time() >= self.cooldown_until

    async def run_host_bot(self, team_code: str, stay_in_team: bool = False) -> Tuple[bool, str]:
        async with self.lock:
            if self.busy: return False, "Bot is busy playing music in another team"
            self.busy = True
            self._busy_start_time = time.time()
        try:
            success, msg = await host_and_invite_once(self, team_code, stay_in_team=stay_in_team)
            if not success:
                self.busy = False
            return success, msg
        except Exception as e:
            self.busy = False
            return False, str(e)



# ===============================================================
#                    Main Entry Point
# ===============================================================

music_bot = None

async def MaiiiinE():
    global bot_uid, ToKen, region, bot_nickname, bot_clan_id, bot_server_url, music_bot

    Uid = UID
    Pw  = PW
    if not Uid or not Pw:
        log("ERROR", "Missing bot.txt credentials. Set bot_uid= and bot_password= in bot.txt.")
        return

    print_banner()
    log("INFO", "Starting login sequence...")
    log("INFO", f"Target Region: {REGION_PREF}")
    print()

    try:
        result = await do_login(Uid, Pw, REGION_PREF)
    except Exception as e:
        log("ERROR", f"Login exception: {e}")
        return

    if not result:
        log("ERROR", "Login failed. Retrying in 10 seconds...")
        await asyncio.sleep(10)
        return

    bot_uid = result["bot_uid"]
    ToKen   = result["token"]
    region  = result["region"]
    bot_server_url = result.get("server_url", DEFAULT_CLIENT_URL) or DEFAULT_CLIENT_URL
    bot_nickname = result.get("account_name", "DIABLO") or "DIABLO"
    bot_clan_id  = result.get("clan_id", 0) or 0

    key         = result["key"]
    iv          = result["iv"]
    timestamp   = result["timestamp"]
    online_ip   = result["online_ip"]
    online_port = result["online_port"]
    chat_ip     = result["chat_ip"]
    chat_port   = result["chat_port"]
    acc_name    = result["account_name"]

    log("OK", "Login completed successfully!")

    # Music engine uses the same configured UID/PW; it is embedded in this main.py.
    try:
        music_bot = BotInstance(str(Uid), str(Pw))
        await music_bot.start()
        log("OK", "Music/Voice command engine started.")
    except Exception as music_error:
        music_bot = None
        log("WARN", f"Music engine could not start: {music_error}")

    print_box(
        "DIABLO — Account Information",
        [
            f"\033[1;37mUID\033[0m      : \033[1;32m{result['bot_uid']}\033[0m",
            f"\033[1;37mName\033[0m     : \033[1;32m{acc_name}\033[0m",
            f"\033[1;37mRegion\033[0m   : \033[1;32m{result['region']}\033[0m",
            f"\033[1;37mOnline\033[0m   : \033[1;32m{online_ip}:{online_port}\033[0m",
            f"\033[1;37mChat\033[0m     : \033[1;32m{chat_ip}:{chat_port}\033[0m",
        ],
    )

    log("INFO", "Generating TCP authentication tokens...")
    ChatAutH      = create_auth_token_chat(int(result["bot_uid"]), result["token"], int(timestamp), key, iv)
    OnlineAutH, _ = build_ob55_online_auth(int(result["bot_uid"]), result["token"], int(timestamp), key, iv)
    log("OK", "Authentication tokens generated successfully.")

    log("WAIT", "Connecting to Chat Server...")
    ready_event = asyncio.Event()

    t1 = asyncio.create_task(
        TcPChaT(chat_ip, chat_port, ChatAutH, key, iv, result, ready_event, result["region"])
    )
    await ready_event.wait()
    log("OK", "Chat Server connected.")

    await asyncio.sleep(1)

    log("WAIT", "Connecting to Online Server...")
    t2 = asyncio.create_task(
        TcPOnLine(online_ip, online_port, key, iv, OnlineAutH)
    )

    print()
    print(c("╔" + "═" * 60 + "╗", "green"))
    print(c("║", "green") + "BOT ONLINE".center(60) + c("║", "green"))
    print(c("╚" + "═" * 60 + "╝", "green"))
    print()
    print_line("Developer", "DIABLO")
    print_line("Region",    result['region'])
    print_line("Bot UID",   result['bot_uid'])
    print_line("Name",      acc_name)
    print_line("Status",    "\033[1;32mONLINE\033[0m")
    print()
    print(c("  DIABLO — Premium OB55 TCP Bot  ", "gold").center(60))
    print(c("  All Systems Operational  ", "cyan").center(60))
    print()

    await asyncio.gather(t1, t2)


async def StarTinG():
    attempt = 0
    while True:
        attempt += 1
        try:
            log("BOT", f"Starting session #{attempt} — DIABLO")
            await asyncio.wait_for(MaiiiinE(), timeout=7 * 60 * 60)
        except asyncio.TimeoutError:
            log("WARN", "Session token expired, restarting...")
            await asyncio.sleep(3)
        except KeyboardInterrupt:
            log("WARN", "Stopped by user. Goodbye!")
            sys.exit(0)
        except Exception as e:
            log("ERROR", f"Unexpected error: {e} -> retrying in 5 seconds...")
            await asyncio.sleep(5)


if __name__ == '__main__':
    try:
        asyncio.run(StarTinG())
    except KeyboardInterrupt:
        print("\n\033[1;31m  Bot stopped — DIABLO  \033[0m\n")

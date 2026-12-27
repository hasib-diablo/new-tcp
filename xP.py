# ===============================================================
#    ██████╗  ██████╗  ██████╗ ███╗   ███╗ ██████╗ ██████╗ ███████╗
#   ██╔═══██╗██╔═══██╗██╔═══██╗████╗ ████║██╔═══██╗██╔══██╗██╔════╝
#   ██║   ██║██║   ██║██║   ██║██╔████╔██║██║   ██║██║  ██║███████╗
#   ██║▄▄ ██║██║▄▄ ██║██║▄▄ ██║██║╚██╔╝██║██║   ██║██║  ██║╚════██║
#   ╚██████╔╝╚██████╔╝╚██████╔╝██║ ╚═╝ ██║╚██████╔╝██████╔╝███████║
#    ╚══▀▀═╝  ╚══▀▀═╝  ╚══▀▀═╝ ╚═╝     ╚═╝ ╚═════╝ ╚═════╝ ╚══════╝
#
#               @QQQMODS — Protocol Core (xP.py)
#               Squad / Chat / Protocol Packet Builder (OB55)
# ===============================================================

import base64
import binascii
import datetime
import json
import os
import random
import re
import socket
import sys
import threading
import time
import urllib3
from datetime import datetime

import psutil
import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from google.protobuf.timestamp_pb2 import Timestamp
from protobuf_decoder.protobuf_decoder import Parser

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# ===============================================================
#              AES Key & IV (API Encryption)
# ===============================================================

Key = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
Iv  = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])


# ===============================================================
#              Color & Device Profile Helpers (@QQQMODS)
# ===============================================================

def generate_random_color():
    """Return a random bold/colored chat tag."""
    color_list = [
        "[00FF00][b][c]", "[FFDD00][b][c]", "[3813F3][b][c]", "[FF0000][b][c]",
        "[0000FF][b][c]", "[FFA500][b][c]", "[DF07F8][b][c]", "[11EAFD][b][c]",
        "[DCE775][b][c]", "[A8E6CF][b][c]", "[7CB342][b][c]", "[FF0000][b][c]",
        "[FFB300][b][c]", "[90EE90][b][c]", "[FF4500][b][c]", "[FFD700][b][c]",
        "[32CD32][b][c]", "[87CEEB][b][c]", "[9370DB][b][c]", "[FF69B4][b][c]",
        "[8A2BE2][b][c]", "[00BFFF][b][c]", "[1E90FF][b][c]", "[20B2AA][b][c]",
        "[00FA9A][b][c]", "[008000][b][c]", "[FFFF00][b][c]", "[FF8C00][b][c]",
        "[DC143C][b][c]", "[FF6347][b][c]", "[FFA07A][b][c]", "[FFDAB9][b][c]",
        "[CD853F][b][c]", "[D2691E][b][c]", "[BC8F8F][b][c]", "[F0E68C][b][c]",
        "[556B2F][b][c]", "[808000][b][c]", "[4682B4][b][c]", "[6A5ACD][b][c]",
        "[7B68EE][b][c]", "[8B4513][b][c]", "[C71585][b][c]", "[4B0082][b][c]",
        "[B22222][b][c]", "[228B22][b][c]", "[8B008B][b][c]", "[483D8B][b][c]",
        "[556B2F][b][c]", "[800000][b][c]", "[008080][b][c]", "[000080][b][c]",
        "[800080][b][c]", "[808080][b][c]", "[A9A9A9][b][c]", "[D3D3D3][b][c]", "[F0F0F0][b][c]",
    ]
    return random.choice(color_list)


def Device():
    """Return a random Android device profile tuple."""
    versions = ['4.0.44', '4.0.42', '4.0.40', '4.0.38']
    models = [
        'SM-S938U', 'SM-S928B', 'SM-S918B', 'SM-A546E', 'SM-G998B',
        'Redmi Note 13', 'POCO F5', 'OnePlus 12', 'ASUS_Z01QD',
    ]
    android_versions = ['12', '13', '14', '15']
    languages = ['en', 'en-US']
    countries = ['US', 'GB', 'SG', 'AE']
    return (
        random.choice(versions),
        random.choice(models),
        random.choice(android_versions),
        random.choice(languages),
        random.choice(countries),
    )


# ===============================================================
#              AES Encryption / Decryption
# ===============================================================

def EnC_AEs(HeX):
    """Encrypt hex API payload."""
    cipher = AES.new(Key, AES.MODE_CBC, Iv)
    return cipher.encrypt(pad(bytes.fromhex(HeX), AES.block_size)).hex()


def DEc_AEs(HeX):
    """Decrypt hex API payload."""
    cipher = AES.new(Key, AES.MODE_CBC, Iv)
    return unpad(cipher.decrypt(bytes.fromhex(HeX)), AES.block_size).hex()


def EnC_PacKeT(HeX, K, V):
    """Encrypt TCP packet payload."""
    return AES.new(K, AES.MODE_CBC, V).encrypt(pad(bytes.fromhex(HeX), 16)).hex()


def DEc_PacKeT(HeX, K, V):
    """Decrypt TCP packet payload."""
    return unpad(AES.new(K, AES.MODE_CBC, V).decrypt(bytes.fromhex(HeX)), 16).hex()


# ===============================================================
#              UID / Varint Encoding & Decoding
# ===============================================================

def EnC_Uid(H, Tp):
    """Convert numeric UID to varint hex string."""
    e, H = [], int(H)
    while H:
        e.append((H & 0x7F) | (0x80 if H > 0x7F else 0))
        H >>= 7
    return bytes(e).hex() if Tp == 'Uid' else None


def EnC_Vr(N):
    """Convert non-negative integer to varint bytes."""
    if N < 0:
        return b''
    H = []
    while True:
        chunk = N & 0x7F
        N >>= 7
        if N:
            chunk |= 0x80
        H.append(chunk)
        if not N:
            break
    return bytes(H)


def DEc_Uid(H):
    """Convert varint hex string back to integer."""
    n = s = 0
    for b in bytes.fromhex(H):
        n |= (b & 0x7F) << s
        if not b & 0x80:
            break
        s += 7
    return n


# ===============================================================
#              Protobuf Field Builders (@QQQMODS)
# ===============================================================

def CrEaTe_VarianT(field_number, value):
    """Create a varint protobuf field."""
    field_header = (field_number << 3) | 0
    return EnC_Vr(field_header) + EnC_Vr(value)


def CrEaTe_LenGTh(field_number, value):
    """Create a length-delimited protobuf field."""
    field_header = (field_number << 3) | 2
    encoded_value = value.encode() if isinstance(value, str) else value
    return EnC_Vr(field_header) + EnC_Vr(len(encoded_value)) + encoded_value


def CrEaTe_ProTo(fields):
    """Serialize a dictionary into protobuf wire bytes."""
    packet = bytearray()
    for field, value in fields.items():
        if isinstance(value, dict):
            nested_packet = CrEaTe_ProTo(value)
            packet.extend(CrEaTe_LenGTh(field, nested_packet))
        elif isinstance(value, int):
            packet.extend(CrEaTe_VarianT(field, value))
        elif isinstance(value, (str, bytes)):
            packet.extend(CrEaTe_LenGTh(field, value))
    return packet


# ===============================================================
#              Hex & Packet Decoders
# ===============================================================

def DecodE_HeX(H):
    """Convert integer to minimum 2-digit hex string."""
    R = hex(H)
    F = str(R)[2:]
    if len(F) == 1:
        return "0" + F
    return F


def Fix_PackEt(parsed_results):
    """Normalize protobuf decoder results into a nested dictionary."""
    result_dict = {}
    for result in parsed_results:
        field_data = {'wire_type': result.wire_type}
        if result.wire_type in ("varint", "string", "bytes"):
            field_data['data'] = result.data
        elif result.wire_type == 'length_delimited':
            field_data["data"] = Fix_PackEt(result.data.results)
        result_dict[result.field] = field_data
    return result_dict


def DeCode_PackEt(input_text):
    """Parse hex-encoded protobuf payload and return JSON string."""
    try:
        parsed_results = Parser().parse(input_text)
        parsed_results_dict = Fix_PackEt(parsed_results)
        return json.dumps(parsed_results_dict)
    except Exception as e:
        print(f"Decode error: {e}")
        return None


# ===============================================================
#              Banner, Color, and Chat Helpers
# ===============================================================

def xBunnEr():
    """Return default banner ID."""
    bN = [902000306]
    return random.choice(bN)


def xMsgPr(Msg, Tp, Tp2, id, K, V):
    """Build synchronous chat message packet (@QQQMODS)."""
    feilds = {
        1: id,
        2: Tp2,
        3: Tp,
        4: Msg,
        5: int(time.time()),
        7: 2,
        9: {
            1: "@QQQMODS",
            2: xBunnEr(),
            3: 901048018,
            4: 330,
            5: 909000014,
            8: "@QQQMODS",
            10: 1,
            11: 1,
            13: {1: 2, 2: 1},
            14: {
                1: 1158053040,
                2: 8,
                3: "\u0010\u0015\b\n\u000b\u0015\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006",
            },
        },
        10: "en",
        13: {2: 1, 3: 1},
        14: {},
    }
    Pk = str(CrEaTe_ProTo(feilds).hex())
    Pk = "080112" + EnC_Uid(len(Pk) // 2, Tp='Uid') + Pk
    return GeneRaTePk(str(Pk), '1215', K, V)


def ArA_CoLor():
    """Return a random pastel hex color code."""
    Tp = [
        "FF9999", "99FF99", "99CCFF", "FFD700", "FFB6C1", "FFA07A",
        "98FB98", "E6E6FA", "AFEEEE", "F0E68C", "FFE4B5", "D8BFD8",
        "FFFACD", "87CEFA", "FFDEAD", "B0E0E6", "FFDAB9", "E0FFFF",
        "F5DEB3", "FFC0CB", "FFF0F5", "ADD8E6",
    ]
    return random.choice(Tp)


# ===============================================================
#              Chat & Squad Packet Builders
# ===============================================================

def OpenCh(idT, sq, K, V):
    """Build packet to open a chat channel."""
    fields = {1: 3, 2: {1: idT, 3: "en", 4: sq}}
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '1215', K, V)


def OpenSq(K, V):
    """Build packet to open a squad."""
    fields = {
        1: 1,
        2: {
            2: "\u0001", 3: 1, 4: 1, 5: "en", 9: 1, 11: 1, 13: 1,
            14: {2: 5756, 6: 11, 8: "1.132.21", 9: 2, 10: 4},
        },
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', K, V)


def ChSq(Nu, Uid, K, V):
    """Build packet to change squad slot size."""
    fields = {
        1: 17,
        2: {1: int(Uid), 2: 1, 3: int(Nu - 1), 4: 62, 5: "\u001a", 8: 5, 13: 329},
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', K, V)


def ExitSq(id, K, V):
    """Build packet to exit the squad."""
    fields = {1: 7, 2: {1: int(id) if id else 11037044965}}
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', K, V)


def MsqSq(msg, idT, K, V):
    """Build squad message packet."""
    fields = {
        1: 1,
        2: {
            1: 12404281032,
            2: idT,
            4: msg,
            7: 2,
            10: "en",
            9: {
                1: "@QQQMODS",
                2: xBunnEr(),
                4: 330,
                5: 909000014,
                8: "@QQQMODS",
                10: 1,
                11: 1,
                12: {1: 2},
                14: {
                    1: 1158053040,
                    2: 8,
                    3: "\u0010\u0015\b\n\u000b\u0015\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006",
                },
            },
            13: {1: 2, 2: 1},
            14: {},
        },
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '1215', K, V)


def SendSq(Nu, Uid, K, V):
    """Build squad invite packet."""
    fields = {1: 2, 2: {1: int(Uid), 2: "ME", 4: int(Nu)}}
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', K, V)


def JoinSq(code, key, iv):
    """Build packet to join squad via team code."""
    fields = {
        1: 4,
        2: {
            4: bytes.fromhex("01090a0b121920"),
            5: str(code),
            6: 6,
            8: 1,
            9: {
                2: 800,
                6: 11,
                8: "1.132.21",
                9: 5,
                10: 1,
            },
        },
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', key, iv)


def GhostSq(player_id, nm, secret_code, key, iv):
    """Build squad state packet."""
    fields = {
        1: 61,
        2: {
            1: int(player_id),
            2: {
                1: int(player_id),
                2: 1159,
                3: f"[b][c][{ArA_CoLor()}]{nm}",
                5: 12,
                6: 999,
                7: 1,
                8: {2: 1, 3: 1},
                9: 3,
            },
            3: secret_code,
        },
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', key, iv)


# ===============================================================
#              UID Formatter & Low-Level Protobuf Parser
# ===============================================================

def xMsGFixinG(n):
    """Format numeric value in 3-digit groups."""
    return ' | '.join(str(n)[i:i + 3] for i in range(0, len(str(n)), 3))


def _V(b, i):
    """Internal protobuf varint reader."""
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7F) << s
        if c < 0x80:
            break
        s += 7
    return r, i


def PrOtO(hx):
    """Low-level hex protobuf parser."""
    b, i, R = bytes.fromhex(hx), 0, {}
    while i < len(b):
        H, i = _V(b, i)
        F, T = H >> 3, H & 7
        if T == 0:
            R[F], i = _V(b, i)
        elif T == 2:
            L, i = _V(b, i)
            S = b[i:i + L]
            i += L
            try:
                R[F] = S.decode()
            except Exception:
                try:
                    R[F] = PrOtO(S.hex())
                except Exception:
                    R[F] = S
        elif T == 5:
            R[F] = int.from_bytes(b[i:i + 4], 'little')
            i += 4
        else:
            raise ValueError(f'Unknown wire type: {T}')
    return R


def GeT_KEy(obj, target):
    """Recursively locate the last matching key inside nested dicts/lists."""
    values = []

    def collect(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == target:
                    values.append(v)
                collect(v)
        elif isinstance(o, list):
            for v in o:
                collect(v)

    collect(obj)
    return values[-1] if values else None


# ===============================================================
#              Core Packet Framer (@QQQMODS)
# ===============================================================

def GeneRaTePk(Pk, N, K, V):
    """Encrypt protobuf payload and prepend opcode + length header."""
    PkEnc = EnC_PacKeT(Pk, K, V)
    length_hex = DecodE_HeX(int(len(PkEnc) // 2))
    if len(length_hex) == 2:
        HeadEr = N + "000000"
    elif len(length_hex) == 3:
        HeadEr = N + "00000"
    elif len(length_hex) == 4:
        HeadEr = N + "0000"
    elif len(length_hex) == 5:
        HeadEr = N + "000"
    else:
        print('Error: Failed to generate packet header.')
        return None
    return bytes.fromhex(HeadEr + length_hex + PkEnc)


# ===============================================================
#              Guild Access & Input Validation
# ===============================================================

def GuiLd_AccEss(Tg, Nm, Uid, BLk, OwN, AprV):
    """Check whether a user is authorized for guild commands."""
    return Tg in Nm and Uid not in BLk and Uid in (OwN | AprV)


def ChEck_Commande(id):
    """Check command input for disallowed bracket characters."""
    return "<" not in id and ">" not in id and "[" not in id and "]" not in id


# ===============================================================
#              Bot Restart & Time Utilities
# ===============================================================

def ResTarT_BoT():
    """Restart the bot process cleanly on unrecoverable error."""
    print('\nRestarting bot process (@QQQMODS)...')
    p = psutil.Process(os.getpid())
    open_files = p.open_files()
    connections = p.net_connections()
    for handler in open_files:
        try:
            os.close(handler.fd)
        except Exception:
            pass
    for conn in connections:
        try:
            conn.close()
        except Exception:
            pass
    sys.path.append(os.path.dirname(os.path.abspath(sys.argv[0])))
    python = sys.executable
    os.execl(python, python, *sys.argv)


def GeT_Time(timestamp):
    """Compute elapsed days, hours, minutes, and seconds since timestamp."""
    last_login = datetime.fromtimestamp(timestamp)
    now = datetime.now()
    diff = now - last_login
    d = diff.days
    h, rem = divmod(diff.seconds, 3600)
    m, s = divmod(rem, 60)
    return d, h, m, s


# ===============================================================
#                    @QQQMODS — End of xP.py
# ===============================================================

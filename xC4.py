# ===============================================================
#    ██████╗  ██████╗  ██████╗ ███╗   ███╗ ██████╗ ██████╗ ███████╗
#   ██╔═══██╗██╔═══██╗██╔═══██╗████╗ ████║██╔═══██╗██╔══██╗██╔════╝
#   ██║   ██║██║   ██║██║   ██║██╔████╔██║██║   ██║██║  ██║███████╗
#   ██║▄▄ ██║██║▄▄ ██║██║▄▄ ██║██║╚██╔╝██║██║   ██║██║  ██║╚════██║
#   ╚██████╔╝╚██████╔╝╚██████╔╝██║ ╚═╝ ██║╚██████╔╝██████╔╝███████║
#    ╚══▀▀═╝  ╚══▀▀═╝  ╚══▀▀═╝ ╚═╝     ╚═╝ ╚═════╝ ╚═════╝ ╚══════╝
#
#              @QQQMODS — Premium Bot Core
#              Free Fire OB55 TCP Bot Engine
#              Protocol / Packet / Squad / Chat
#              Includes .S1 - .S11 Packet Builders
# ===============================================================

import asyncio
import base64
import binascii
import datetime
import json
import os
import random
import re
import socket
import threading
import time
import urllib3
from datetime import datetime

import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from google.protobuf.timestamp_pb2 import Timestamp
from protobuf_decoder.protobuf_decoder import Parser

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# ===============================================================
#              Global Variables (Shared with main.py)
# ===============================================================

bot_uid = None
ToKen   = None
region  = None


# ===============================================================
#              AES Key & IV (API Encryption)
# ===============================================================

Key = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
Iv  = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])


# ===============================================================
#                    AES Encryption Utilities
# ===============================================================

async def EnC_AEs(HeX):
    """Encrypt API payload (hex -> hex)."""
    cipher = AES.new(Key, AES.MODE_CBC, Iv)
    return cipher.encrypt(pad(bytes.fromhex(HeX), AES.block_size)).hex()


async def DEc_AEs(HeX):
    """Decrypt API payload (hex -> hex)."""
    cipher = AES.new(Key, AES.MODE_CBC, Iv)
    return unpad(cipher.decrypt(bytes.fromhex(HeX)), AES.block_size).hex()


async def EnC_PacKeT(HeX, K, V):
    """Encrypt TCP packet payload."""
    return AES.new(K, AES.MODE_CBC, V).encrypt(pad(bytes.fromhex(HeX), 16)).hex()


async def DEc_PacKeT(HeX, K, V):
    """Decrypt TCP packet payload."""
    return unpad(AES.new(K, AES.MODE_CBC, V).decrypt(bytes.fromhex(HeX)), 16).hex()


# ===============================================================
#              UID / Varint Encoding & Decoding
# ===============================================================

async def EnC_Uid(H, Tp):
    """Encode numeric UID as protobuf varint hex."""
    e, H = [], int(H)
    while H:
        e.append((H & 0x7F) | (0x80 if H > 0x7F else 0))
        H >>= 7
    return bytes(e).hex() if Tp == 'Uid' else None


async def EnC_Vr(N):
    """Encode an integer as varint bytes."""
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
    """Decode varint hex back to integer."""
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

async def CrEaTe_VarianT(field_number, value):
    """Build a varint protobuf field."""
    field_header = (field_number << 3) | 0
    return await EnC_Vr(field_header) + await EnC_Vr(value)


async def CrEaTe_LenGTh(field_number, value):
    """Build a length-delimited protobuf field."""
    field_header = (field_number << 3) | 2
    encoded_value = value.encode() if isinstance(value, str) else value
    return await EnC_Vr(field_header) + await EnC_Vr(len(encoded_value)) + encoded_value


async def CrEaTe_ProTo(fields):
    """Serialize a nested Python dictionary into a raw protobuf payload."""
    packet = bytearray()
    for field, value in fields.items():
        if isinstance(value, dict):
            nested_packet = await CrEaTe_ProTo(value)
            packet.extend(await CrEaTe_LenGTh(field, nested_packet))
        elif isinstance(value, int):
            packet.extend(await CrEaTe_VarianT(field, value))
        elif isinstance(value, (str, bytes)):
            packet.extend(await CrEaTe_LenGTh(field, value))
    return packet


# ===============================================================
#              Hex & Packet Decoders
# ===============================================================

async def DecodE_HeX(H):
    """Convert an integer to a minimum 2-digit hex string."""
    R = hex(H)
    F = str(R)[2:]
    if len(F) == 1:
        return "0" + F
    return F


async def Fix_PackEt(parsed_results):
    """Normalize parsed protobuf decoder results into a nested dictionary."""
    result_dict = {}
    for result in parsed_results:
        field_data = {'wire_type': result.wire_type}
        if result.wire_type in ("varint", "string", "bytes"):
            field_data['data'] = result.data
        elif result.wire_type == 'length_delimited':
            field_data["data"] = await Fix_PackEt(result.data.results)
        result_dict[result.field] = field_data
    return result_dict


async def DeCode_PackEt(input_text):
    """Parse hex-encoded protobuf bytes and return JSON string."""
    try:
        parsed_results = Parser().parse(input_text)
        parsed_results_dict = await Fix_PackEt(parsed_results)
        return json.dumps(parsed_results_dict)
    except Exception as e:
        print(f"Decode error: {e}")
        return None


# ===============================================================
#              Random Helpers (@QQQMODS)
# ===============================================================

def xMsGFixinG(n):
    """Format numeric value in 3-digit groups."""
    return ' | '.join(str(n)[i:i + 3] for i in range(0, len(str(n)), 3))


async def Ua():
    """Generate a GarenaMSDK User-Agent string."""
    versions = [
        '4.0.44', '4.0.42', '4.0.40', '4.0.38', '4.0.36',
    ]
    models = [
        'SM-S938U', 'SM-S928B', 'SM-S918B', 'SM-A546E', 'SM-G998B',
        'Redmi Note 13', 'POCO F5', 'OnePlus 12', 'ASUS_Z01QD',
    ]
    android_versions = ['12', '13', '14', '15']
    languages = ['en', 'en-US']
    countries = ['US', 'GB', 'SG', 'AE']
    version = random.choice(versions)
    model = random.choice(models)
    android = random.choice(android_versions)
    lang = random.choice(languages)
    country = random.choice(countries)
    return f"GarenaMSDK/{version}({model} ;Android {android};{lang};{country};app 1.132.1 2019121229;)"


async def ArA_CoLor():
    """Return a random hex color code."""
    Tp = [
        "32CD32", "00BFFF", "00FA9A", "90EE90", "FF4500", "FF6347", "FF69B4",
        "FF8C00", "FF6347", "FFD700", "FFDAB9", "F0F0F0", "F0E68C", "D3D3D3",
        "A9A9A9", "D2691E", "CD853F", "BC8F8F", "6A5ACD", "483D8B", "4682B4",
        "9370DB", "C71585", "FF8C00", "FFA07A",
    ]
    return random.choice(Tp)


async def xBunnEr():
    """Return a random banner/avatar ID."""
    bN = [
        902000126, 902000154, 902000003, 902027018, 902027027, 902039014,
        902040027, 902042011, 902048021, 902048018, 902000027, 902000078,
        902000013, 902000093, 902000100, 902000117, 902000111, 902000151,
        902000207, 902000203, 902027016, 902033016, 902055006, 902055003,
        902050001, 902050002, 902050003, 902050004, 902050006,
    ]
    return random.choice(bN)


# ===============================================================
#                    Chat Packets (@QQQMODS)
# ===============================================================

async def xSEndMsg(Msg, Tp, Tp2, id, K, V):
    """Build a clan or private chat message packet."""
    feilds = {
        1: id, 2: Tp2, 3: Tp, 4: Msg, 5: int(time.time()), 7: 2,
        9: {
            1: "@QQQMODS", 2: int(await xBunnEr()), 3: 901048018, 4: 330,
            5: 909034009, 8: "@QQQMODS", 10: 1, 11: 1, 13: {1: 2},
            14: {
                1: 12484827014, 2: 8,
                3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006",
            },
            12: 0,
        },
        10: "en", 13: {3: 1},
    }
    Pk = (await CrEaTe_ProTo(feilds)).hex()
    Pk = "080112" + await EnC_Uid(len(Pk) // 2, Tp='Uid') + Pk
    return await GeneRaTePk(Pk, '1201', K, V)


async def xSEndMsgsQ(Msg, id, K, V, region="BD"):
    """Build a squad chat message packet."""
    avatar = await xBunnEr()
    fields = {
        1: id, 2: id, 4: Msg, 5: int(time.time()), 8: 904990072,
        9: {
            1: "[FFFFFF]@QQQMODS", 2: avatar, 3: 2, 4: 329,
            5: 1001000001, 6: 66, 7: 66, 8: "@QQQMODS",
            9: 66, 10: 66, 11: 66, 12: 66, 13: {1: 68, 2: 67},
            14: {
                1: 1158053040, 2: 8,
                3: b"\x10\x15\x08\x0A\x0B\x15\x0C\x0F\x11\x04\x07\x02\x03\x0D\x0E\x12\x01\x05\x06",
            },
        },
        10: "en", 13: {66: 66},
        14: {
            11: {
                1: 3, 2: 7, 3: 170, 4: 999, 5: 1,
                6: region, 7: 2, 8: 2, 9: 2,
            }
        },
    }
    Pk = (await CrEaTe_ProTo(fields)).hex()
    Pk = "080112" + await EnC_Uid(len(Pk) // 2, Tp='Uid') + Pk
    return await GeneRaTePk(Pk, '1201', K, V)


# ===============================================================
#                    Authentication Packets
# ===============================================================

async def AuthClan(CLan_Uid, AuTh, K, V):
    """Build guild channel authentication packet."""
    fields = {1: 3, 2: {1: int(CLan_Uid), 2: 1, 4: str(AuTh)}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '1201', K, V)


async def AutH_GlobAl(K, V):
    """Build global chat authentication packet."""
    fields = {1: 3, 2: {2: 5, 3: "en"}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '1215', K, V)


async def AutH_Chat(T, uid, code, K, V):
    """Build squad/channel chat authentication packet."""
    fields = {1: T, 2: {1: uid, 3: "en", 4: str(code)}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '1215', K, V)


# ===============================================================
#                    Squad & Action Packets
# ===============================================================

async def LagSquad(K, V):
    """Build squad sync packet."""
    fields = {1: 15, 2: {1: 1124759936, 2: 1}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0515', K, V)


async def GeT_Status(PLayer_Uid, K, V):
    """Build player online status lookup packet."""
    PLayer_Uid = await EnC_Uid(PLayer_Uid, Tp='Uid')
    if len(PLayer_Uid) == 8:
        Pk = f'080112080a04{PLayer_Uid}1005'
    elif len(PLayer_Uid) == 10:
        Pk = f"080112090a05{PLayer_Uid}1005"
    else:
        return None
    return await GeneRaTePk(Pk, '0f15', K, V)


async def GenJoinSquadsPacket(code, K, V):
    """Build squad join packet by team code."""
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
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0515', K, V)


async def GenJoinGlobaL(owner, code, K, V):
    """Build global squad join packet."""
    fields = {
        1: 4,
        2: {1: owner, 6: 1, 8: 1, 13: "en", 15: code, 16: "OR"},
    }
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0515', K, V)


async def FS(K, V, region):
    """Build friend status packet."""
    fields = {1: 9, 2: {1: 13256361202}}
    if region.lower() == "ind":
        packet = '0514'
    elif region.lower() == "bd":
        packet = "0519"
    else:
        packet = "0515"
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), packet, K, V)


async def Emote_k(TarGeT, idT, K, V, region):
    """Build emote action packet."""
    fields = {1: 21, 2: {1: 804266360, 2: 909000001, 5: {1: TarGeT, 3: idT}}}
    if region.lower() == "ind":
        packet = '0514'
    elif region.lower() == "bd":
        packet = "0519"
    else:
        packet = "0515"
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), packet, K, V)


async def GeTSQDaTa(D):
    """Extract UID, chat code, and squad code from squad notification packet."""
    uid = D['5']['data']['1']['data']
    chat_code = D["5"]["data"]["17"]["data"]
    squad_code = D["5"]["data"]["31"]["data"]
    return uid, chat_code, squad_code


async def Msg_Sq(msg, owner, bot, K, V):
    """Build direct squad chat packet."""
    fields = {
        1: 1,
        2: {
            1: bot, 2: owner, 4: msg, 5: int(time.time()), 7: 2,
            9: {
                1: "@QQQMODS", 2: await xBunnEr(), 3: 909000024, 4: 330,
                5: 909000024, 7: 2, 10: 1, 11: 1, 12: 0, 13: {1: 2},
                14: {
                    1: bot, 2: 8,
                    3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006",
                },
            },
            10: "en", 13: {3: 1}, 14: "",
        },
    }
    proto_bytes = await CrEaTe_ProTo(fields)
    return await GeneRaTePk(proto_bytes.hex(), '1215', K, V)


async def ghost_packet(player_id, secret_code, K, V):
    """Build squad state update packet."""
    fields = {
        1: 61,
        2: {
            1: int(player_id),
            2: {
                1: int(player_id), 2: int(time.time()), 3: "@QQQMODS",
                5: 12, 6: 9999999, 7: 1,
                8: {2: 1, 3: 1}, 9: 3,
            },
            3: secret_code,
        },
    }
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0515', K, V)


# ===============================================================
#              Core Packet Framer (@QQQMODS)
# ===============================================================

async def GeneRaTePk(Pk, N, K, V):
    """Encrypt protobuf payload and prepend opcode + length header."""
    PkEnc = await EnC_PacKeT(Pk, K, V)
    length_hex = await DecodE_HeX(int(len(PkEnc) // 2))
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
#                    Squad Operations
# ===============================================================

async def CreateNewSquad(K, V, region):
    """Build packet to create a new squad."""
    fields = {
        1: 1,
        2: {
            2: '011d', 3: 1, 4: 3, 5: 'en',
            8: {1: 'IDC4', 2: 145, 3: region.upper() if region else 'ME'},
            9: 1,
            10: '01030407090a0b12191a201d2729',
            11: 1, 13: 1,
            14: {
                1: {6: 56}, 2: 731,
                3: '745d59541601024c01015f02020d0905030304570608570d57060d53540402025f5707545301060613050645775945454c18021c051e1a0306491a4760785c53477d735a53486073421b5d5841075642426f5c63610914084e1f005e721f6001467e0c51634263771f5f554642434556660104040f13050445636e74634379505365047256665e405459657766510f615a5250420d11084858416a0d7a470c720065655c5f5a0370584559584a457f43675f460c16024e477a4258430c6050417a45545c47786456597a7a7163545907714109160849667377607d0b4a07657c5c45045f5d784f5b5665096464065875620411050d4d7f7444766661406a6205545d5b5f74507e0b0b535c67580877607d0a1a0148761e795678487f7871465874697177534971666d5a7574677075550d17034503781a675e60787f4d406d7a625d57797d441b47057b026d1a685a0d1102044b0d60040d706067756547767d66777b7f46007346667e43065e5c780813074c5606764057727546596364037054674d590161467f73416209077108',
                4: 'w]ZP', 6: 11, 7: '140b7d71715b751011',
                8: '1.132.21', 9: 3, 10: 2,
                11: '0362625351363559382b505637416456324b796f566c6364724541566d46795954394b384445494d7a4b646d4b4231562f2b5a727577754a307847426c36712b38683863796b56447967524f4e3676493259347a646974684371364b73464d33724e534a4c4274594f3256565a5465786235484c324c39544a7652514c55374a525663696154544d46776e594e4b4c35353150336c5831475150635668615a77396251674b4d30395a4b6a2f4d675a38656d66757a6e4b356f5a6734367841626a7761363273366235636469637867386a6d4e4944594c383638686e756c3044316a4e445636444a4a69614758456154782b5450696c6f69476f58333638497234563266697a63783934436f5562735039765855683438356a626233356a717a5577504365554c55776374534574456d68426c3957453943524873422b76504a39704863323479517a70446c74644779536f6a6a4f573166433343413733374e617255546d734a70355431686b35635853307134557a6f7a6b75684b6d42423067354f4563634b627a68506c585943712f666a59767531624174504d766437486f4e6e39696e53767679796c6156386e315837636b7978384575626b5868414734565069425961556a75667a2b75675a474164356872324c3156615434613143485745702f6b446142364849434b756f705770706c703151373265463252744f62544957487775305a6753474659514266396f6e48744e7a5035336e72457072366f6c5349455354393839414f494858313471384d4a5763546d514267486d6c3456454c617354426d6f2b36764149525752783664617256692f345147566f4c785944593359477a366e513d3d',
            },
            19: 329, 21: '374f5219', 24: {1: 21},
        },
    }
    if region.lower() == "ind":
        packet = '0514'
    elif region.lower() == "bd":
        packet = "0519"
    else:
        packet = "0515"
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), packet, K, V)


async def ChangeSquadTo5(uid, K, V, region):
    """Build packet to change squad size."""
    fields = {1: 17, 2: {1: int(uid), 2: 1, 3: 4, 4: 1, 5: '011d', 8: 1}}
    if region.lower() == "ind":
        packet = '0514'
    elif region.lower() == "bd":
        packet = "0519"
    else:
        packet = "0515"
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), packet, K, V)


async def SendInvite(target_uid, K, V, region):
    """Build squad invite packet for target player."""
    fields = {1: 2, 2: {1: int(target_uid), 2: region.upper() if region else 'ME', 4: 1}}
    if region.lower() == "ind":
        packet = '0514'
    elif region.lower() == "bd":
        packet = "0519"
    else:
        packet = "0515"
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), packet, K, V)


# --- Short Aliases ---
async def OpEnSq(K, V, region):
    return await CreateNewSquad(K, V, region)


async def cHSq(Nu, Uid, K, V, region):
    return await ChangeSquadTo5(Uid, K, V, region)


async def SEnd_InV(Nu, Uid, K, V, region):
    return await SendInvite(Uid, K, V, region)


async def ExiT(idT, K, V):
    """Build packet to leave current squad."""
    fields = {1: 7, 2: {1: idT}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0515', K, V)


# ===============================================================
#              Join Squad by Team Code
# ===============================================================

async def JoinSquadByTeamCode(team_code, K, V, region):
    """Join a squad directly using a team code."""
    hh = {
        1: 4,
        2: {
            4: "\u0001\u0007\t\n\u000b\u0012\u0019 '",
            5: str(team_code),
            6: 6, 8: 1,
            9: {
                1: "08FFF3BE903F27DF0203110111110000006B0003006800169194106F13CF106E4676251411010404dfe9e8b5ca3ca4f96a3119c00000004f03060301cacfa16d",
                2: 130,
                3: "tY_S\u0013\b\u0001M\u0002\u0000T\u0000\u0005\u000e\b\t\u0002\u0000\u0003U\u0003\u0001V\u000fR\u000e\tRQ\u0002\u0004\u0005US\u0003XS\u0005\u0001\u0002\u0011\u0001\u0002JuTAEN\u001e\u0002\u001c\u0002\u001f\u0013\b\u0003M\u001cDbz_Q@}p_QOgsC\u001dYVI\u0004UAAj_ga\u0004\u0012\u0000K\u001d\u0007_t\u0019b\bCx\u0002UeGat\u001fTTCBLER`\u0006\u0001\r\f\u0012\u0006\u0005N^^\u0002acH~r\u0004_\u0003RO|\u000bcd_@~`Rnqrgh\n\u0015\nL\\Nh\u0000~G\u000et\u0000eb]VQ\u0006t^F[ZIGxCdZD\u000b\u0011\u0002OA~LP@\u000fcSDyATQApaT^{|wa]\\\u0001E\u000f\u0013\nJfxve}\u0004J\u0003c{YL\u0007^^yDYQf\bhe\u0005_wg\r\u0010\u0007\bEHpX@||\u0002Z\\uTGyA\u0001JP\u0005t~VkTE\u0000J\\\u000b\u0013\nMr\u0018zTzK}qE]vnvwROuheYvwduvQ\r\u001a\u0005M\u0006z\u001dfXfzvHFc~dXUz}O\u001aB\u0005t\u0002i\u001co_\u0004\u0012\u0003\u0007J\u0006b\u0003\u000eqlfvbEstgu~wB\u0001v@`yI\u0002ZPx\f\u0014\u0003NR\u0002yBZvuD_cd\u0004q]lH]\u0007bD}pCe\t\u0004t\n",
                4: "w^_R", 6: 11, 7: "\u0014\u0004aqrg\u0015\u0013",
                8: "1.132.21", 9: 3, 10: 2,
                11: "\u0003bbSQ6wxegh9qAdV2KyoVleA17yPmYF+yTnOrl+JMknmppeUBe5ZsiHueP2mZZ4KOs6b2Ail1S9z3qIeU9hGFZ2M6PP39/zjIc/RFVPAkgDagySswMVmYaPhkzU5IqNPow2843fyQUz9xI10NdMhl1WiI4Y6wCXBotiUS9wSgujQ4j0fWXUyklCxBWo8r27hyoGSVrPdTPXFMnJJpPRRFFmWqc3fWvMg+BNfxSRJOZRSrkzG0nNvSIJ4uZB2pqAlHIPEYx7bI6zsgwUVDiLZJKTUTyuCGbOd1DegDUFfazFesTG1LJknT5WhgzCsrBIy+f2l+LeJe5DW7wEwNaHambM7ECXcJcLIhB9kJJsW0tFvXkk3HSdcQ8N1K6wjSKWhpkW0kV8Zrjj0jkhS/7AZ6T9GJRIA827YDtTorBvbx1UkXjYrqYI1nSa2GaMexGnqlurc5DE3v1R+mUBI9GqmjEPgTSYVBxyeCdQMHaMXGtspAhvkiO84ToU87sP45pylDEfFOVoc/rcmdzWeqlYPsv6txKRtIHcb0cO+MoVShoU8ZUVRDF3znbqzVrscPIfplBaa79lwvQqzRubLl9XY=",
            },
            11: {1: "IDC4", 2: 281, 3: region.upper() if region else "ME"},
            13: "en", 16: "7OR\u0019",
            20: "\b\u0015", 27: "\bH\u0010\u0003",
        },
    }
    return await GeneRaTePk((await CrEaTe_ProTo(hh)).hex(), '0515', K, V)


# ===============================================================
#      DOT .S1 - .S11 Packet Builders (Opcode 1215)
#      Called by main.py handlers
#      Signature: (uid, chat_id, chat_type, key, iv, region, bot_uid_val, bot_nick)
# ===============================================================

async def _resolve_dot_target(uid, chat_id, chat_type):
    """Resolve target channel/user ID based on chat_type."""
    if chat_type == 0:       # squad
        return chat_id
    elif chat_type == 1:     # clan
        return globals().get('bot_clan_id', 0) or chat_id
    elif chat_type == 2:     # private
        return uid
    elif chat_type == 3:     # custom room
        return chat_id
    else:
        return chat_id


async def _build_dot_1215(bot_uid_val, target_id, chat_type, bot_nick, hud_json, key, iv):
    """Common opcode-1215 packet builder for .S1-.S11 cards."""
    try:
        fields = {
            1: 1,
            2: {
                1: int(bot_uid_val),
                2: int(target_id),
                3: int(chat_type),
                5: int(time.time()),
                7: 1,
                8: hud_json,
                9: {
                    1: bot_nick,
                    2: int(await xBunnEr()),
                    4: 330,
                    5: 102000015,
                    8: "@QQQMODS",
                    10: 1,
                    11: 1,
                    13: {1: 2},
                    14: {
                        1: 1158053040,
                        2: 8,
                        3: b"\x10\x15\x08\x0a\x0b\x15\x0c\x0f\x11\x04\x07\x02\x03\x0d\x0e\x12\x01\x05\x06",
                    },
                },
                10: "en",
                13: {2: 2, 3: 1},
            },
        }
        return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '1215', key, iv)
    except Exception as e:
        print(f"_build_dot_1215 error: {e}")
        return None


async def S1_GroupInvitePacket(uid, chat_id, chat_type, key, iv, region, bot_uid_val, bot_nick):
    """`.S1` — Battle Royale group invite (HUD: group)."""
    target_id = await _resolve_dot_target(uid, chat_id, chat_type)
    hud = '{"GroupID":6654519138,"Group":3,"Map":[1],"Game":1,"Match":1,"MemberNum":999999,"RequireRankMin":0,"RequireRankMax":0,"CSSpecialModeEventId":0,"GroupTag":"0;0","SecretCode":null,"RecruitCode":"1780692258731930007_bzbcklj5au","showGameBuf":0,"hasLuckyBuf":false,"hasMapBonus":false,"type":"group"}'
    return await _build_dot_1215(bot_uid_val, target_id, chat_type, bot_nick, hud, key, iv)


async def S2_BrRankInvitePacket(uid, chat_id, chat_type, key, iv, region, bot_uid_val, bot_nick):
    """`.S2` — BR Ranked invite (HUD: group, Maps 1/22/29)."""
    target_id = await _resolve_dot_target(uid, chat_id, chat_type)
    hud = '{"GroupID":888888,"Group":100000000,"Map":[1,22,29],"Game":1,"Match":2,"MemberNum":100000000,"RequireRankMin":304,"RequireRankMax":306,"CSSpecialModeEventId":0,"GroupTag":"0;0","SecretCode":null,"RecruitCode":"1780597252574426981_7hfhzq6t6z","showGameBuf":0,"hasLuckyBuf":false,"hasMapBonus":false,"type":"group"}'
    return await _build_dot_1215(bot_uid_val, target_id, chat_type, bot_nick, hud, key, iv)


async def S3_RoomRecruitPacket(uid, chat_id, chat_type, key, iv, region, bot_uid_val, bot_nick):
    """`.S3` — Room recruit card (HUD: RoomRecruit)."""
    target_id = await _resolve_dot_target(uid, chat_id, chat_type)
    hud = '{"RoomId":114286960,"gameMode":15,"groupMode":3,"currentRoomNum":999,"MaxRoomNum":999,"RecruitCode":"1780644044933419171_cva174oh74","OwnerNickname":"[B][C][I][FF0000]@QQQMODS","type":"RoomRecruit"}'
    return await _build_dot_1215(bot_uid_val, target_id, chat_type, bot_nick, hud, key, iv)


async def S4_InvisibleRoyalPacket(uid, chat_id, chat_type, key, iv, region, bot_uid_val, bot_nick):
    """`.S4` — Invisible Royale card (HUD: group, Map 100)."""
    target_id = await _resolve_dot_target(uid, chat_id, chat_type)
    hud = '{"GroupID":6654519138,"Group":3,"Map":[100],"Game":100,"Match":1,"MemberNum":99999999,"RequireRankMin":0,"RequireRankMax":0,"CSSpecialModeEventId":10,"GroupTag":"10;100","SecretCode":"1780692258731930007_bzbcklj5au","RecruitCode":"1780692258731930007_bzbcklj5au","showGameBuf":0,"hasLuckyBuf":true,"hasMapBonus":true,"type":"group"}'
    return await _build_dot_1215(bot_uid_val, target_id, chat_type, bot_nick, hud, key, iv)


async def S5_GuildInvitePacket(uid, chat_id, chat_type, key, iv, region, bot_uid_val, bot_nick):
    """`.S5` — Guild invite card (HUD: clan)."""
    target_id = await _resolve_dot_target(uid, chat_id, chat_type)
    hud = '{"id":3099063260,"Name":"[B][C][I][FF0000]@QQQMODS","Level":999,"MemberNum":"(999/999)","Apply":1,"Declaration":"@QQQMODS","m_LimitLevel":100,"m_LimitRank":321,"m_LimitCSRank":321,"m_ClanBadgeID":10,"m_EntryType":1,"type":"clan"}'
    return await _build_dot_1215(bot_uid_val, target_id, chat_type, bot_nick, hud, key, iv)


async def S6_HudSharePacket(uid, chat_id, chat_type, key, iv, region, bot_uid_val, bot_nick):
    """`.S6` — HUD share card (HUD: HUDShare)."""
    target_id = await _resolve_dot_target(uid, chat_id, chat_type)
    hud = '{"ShareCode":"#FFHUDT6O3j8tHQPFPo7eP","type":"HUDShare"}'
    return await _build_dot_1215(bot_uid_val, target_id, chat_type, bot_nick, hud, key, iv)


async def S7_CraftlandMapPacket(uid, chat_id, chat_type, key, iv, region, bot_uid_val, bot_nick):
    """`.S7` — Craftland map share card (HUD: UGCMapShare)."""
    target_id = await _resolve_dot_target(uid, chat_id, chat_type)
    hud = '{"WorkshopCode":"#FREEFIRE651C8B8671A6A8360CCACEE764A3CCE64204","type":"UGCMapShare"}'
    return await _build_dot_1215(bot_uid_val, target_id, chat_type, bot_nick, hud, key, iv)


async def S8_InvisibleBuffPacket(uid, chat_id, chat_type, key, iv, region, bot_uid_val, bot_nick):
    """`.S8` — Invisible buff card (HUD: Buf)."""
    target_id = await _resolve_dot_target(uid, chat_id, chat_type)
    hud = '{"BufLoc":"T_36_YY_SOCIALBUFF_TEAM_TIPS","type":"Buf"}'
    return await _build_dot_1215(bot_uid_val, target_id, chat_type, bot_nick, hud, key, iv)


async def S11_DiscountSharePacket(uid, chat_id, chat_type, key, iv, region, bot_uid_val, bot_nick):
    """`.S11` — Relay Mart discount share (HUD: RelayMartDiscountCodeShare)."""
    target_id = await _resolve_dot_target(uid, chat_id, chat_type)
    hud = '{"ShareDiscountCode": "MASTER","SharerAccountID": 12345678,"DiscountValue": 999,"type": "RelayMartDiscountCodeShare"}'
    return await _build_dot_1215(bot_uid_val, target_id, chat_type, bot_nick, hud, key, iv)


# ===============================================================
#                @QQQMODS — End of xC4.py
# ===============================================================

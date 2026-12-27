# ===============================================================
#    ██████╗  ██████╗  ██████╗ ███╗   ███╗ ██████╗ ██████╗ ███████╗
#   ██╔═══██╗██╔═══██╗██╔═══██╗████╗ ████║██╔═══██╗██╔══██╗██╔════╝
#   ██║   ██║██║   ██║██║   ██║██╔████╔██║██║   ██║██║  ██║███████╗
#   ██║▄▄ ██║██║▄▄ ██║██║▄▄ ██║██║╚██╔╝██║██║   ██║██║  ██║╚════██║
#   ╚██████╔╝╚██████╔╝╚██████╔╝██║ ╚═╝ ██║╚██████╔╝██████╔╝███████║
#    ╚══▀▀═╝  ╚══▀▀═╝  ╚══▀▀═╝ ╚═╝     ╚═╝ ╚═════╝ ╚═════╝ ╚══════╝
#
#               @QQQMODS — API Core (xHeaders.py)
#               Free Fire OB55 API Wrapper
#               Player Info / Search / Emote / Token Helpers
# ===============================================================

import base64
import binascii
import json
import os
import pickle
import re
import socket
import sys
import threading
import time
import urllib3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Thread

import jwt
import psutil
import requests
from google.protobuf.timestamp_pb2 import Timestamp
from protobuf_decoder.protobuf_decoder import Parser

from xP import EnC_AEs, EnC_Uid, DeCode_PackEt, CrEaTe_ProTo, xMsGFixinG

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# ===============================================================
#                    Constants & OB55 Headers (@QQQMODS)
# ===============================================================

DEFAULT_CLIENT_HOST = "https://clientbp.ppmainecoonghj.com"

DEFAULT_OB_HEADERS = {
    'User-Agent':       'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)',
    'Accept':           '*/*',
    'Accept-Encoding':  'deflate, gzip',
    'X-GA':             'v1 1',
    'ReleaseVersion':   'OB55',
    'Content-Type':     'application/x-www-form-urlencoded',
    'X-Unity-Version':  '2018.4.12f1',
    'Host':             'clientbp.ppmainecoonghj.com',
    'Connection':       'Keep-Alive',
}


def build_ob55_headers(token=None):
    """Return OB55 client headers with current X-GA-SV timestamp."""
    headers = DEFAULT_OB_HEADERS.copy()
    headers['X-GA-SV'] = str(int(time.time()))
    if token:
        headers['Authorization'] = f'Bearer {token}'
    return headers


# ===============================================================
#                    Token & Emote Helpers (@QQQMODS)
# ===============================================================

def GeTToK():
    """Read saved JWT token from token.txt."""
    with open("token.txt", "r", encoding="utf-8") as f:
        return f.read().strip()


def equie_emote(JWT, url=DEFAULT_CLIENT_HOST):
    """Send ChooseEmote request using OB55 headers."""
    endpoint = f"{url.rstrip('/')}/ChooseEmote"
    headers = build_ob55_headers(token=JWT)
    data = bytes.fromhex("CA F6 83 22 2A 25 C7 BE FE B5 1F 59 54 4D B3 13")
    return requests.post(endpoint, headers=headers, data=data, verify=False)


# ===============================================================
#                    Player Info & Search (@QQQMODS)
# ===============================================================

def get_account_info(uid, token=None, base_url=DEFAULT_CLIENT_HOST):
    """Fetch player account info via OB55 /GetAccountInfoByAccountID."""
    jwt_token = token or GeTToK()
    payload_hex = CrEaTe_ProTo({1: int(uid), 2: 4}).hex()
    data = bytes.fromhex(EnC_AEs(payload_hex))
    url = f"{base_url.rstrip('/')}/GetAccountInfoByAccountID"
    headers = build_ob55_headers(token=jwt_token)
    response = requests.post(url, headers=headers, data=data, verify=False, timeout=15)
    if response.status_code in (200, 201) and response.content:
        packet = binascii.hexlify(response.content).decode('utf-8')
        return json.loads(DeCode_PackEt(packet))
    return None


def fuzzy_search_account(name_or_uid, token=None, base_url=DEFAULT_CLIENT_HOST):
    """Search accounts via OB55 /FuzzySearchAccountByName."""
    jwt_token = token or GeTToK()
    payload_hex = CrEaTe_ProTo({1: str(name_or_uid)}).hex()
    data = bytes.fromhex(EnC_AEs(payload_hex))
    url = f"{base_url.rstrip('/')}/FuzzySearchAccountByName"
    headers = build_ob55_headers(token=jwt_token)
    response = requests.post(url, headers=headers, data=data, verify=False, timeout=15)
    if response.status_code in (200, 201) and response.content:
        packet = binascii.hexlify(response.content).decode('utf-8')
        return json.loads(DeCode_PackEt(packet))
    return None


def GeT_Name(uid, Token=None, base_url=DEFAULT_CLIENT_HOST):
    """Retrieve a player's nickname by UID."""
    data = bytes.fromhex(EnC_AEs(f"08{EnC_Uid(uid, Tp='Uid')}1007"))
    url = f"{base_url.rstrip('/')}/GetPlayerPersonalShow"
    headers = build_ob55_headers(token=Token or GeTToK())

    response = requests.post(url, headers=headers, data=data, verify=False, timeout=15)
    if response.status_code in (200, 201):
        packet = binascii.hexlify(response.content).decode('utf-8')
        player_data = json.loads(DeCode_PackEt(packet))
        try:
            return player_data["1"]["data"]["3"]["data"]
        except Exception:
            return ''
    return ''


def GeT_PLayer_InFo(uid, Token=None, base_url=DEFAULT_CLIENT_HOST):
    """Fetch formatted player profile and guild info."""
    data = bytes.fromhex(EnC_AEs(f"08{EnC_Uid(uid, Tp='Uid')}1007"))
    url = f"{base_url.rstrip('/')}/GetPlayerPersonalShow"
    headers = build_ob55_headers(token=Token or GeTToK())

    response = requests.post(url, headers=headers, data=data, verify=False, timeout=15)

    if response.status_code in (200, 201):
        packet = binascii.hexlify(response.content).decode('utf-8')
        player_data = json.loads(DeCode_PackEt(packet))
        no_clan = False
        try:
            a1 = str(player_data["1"]["data"]["1"]["data"])
            a2 = player_data["1"]["data"]["21"]["data"]
            a3 = player_data["1"]["data"]["3"]["data"]
            player_server = player_data["1"]["data"]["5"]["data"]
            player_bio    = player_data["9"]["data"]["9"]["data"]
            player_level  = player_data["1"]["data"]["6"]["data"]
            account_date  = datetime.fromtimestamp(player_data["1"]["data"]["44"]["data"]).strftime("%I:%M %p - %d/%m/%y")
            last_login    = datetime.fromtimestamp(player_data["1"]["data"]["24"]["data"]).strftime("%I:%M %p - %d/%m/%y")

            try:
                clan_id          = player_data["6"]["data"]["1"]["data"]
                clan_name        = player_data["6"]["data"]["2"]["data"]
                clan_leader      = player_data["6"]["data"]["3"]["data"]
                clan_level       = player_data["6"]["data"]["4"]["data"]
                clan_members_num = player_data["6"]["data"]["6"]["data"]
                clan_leader_name = player_data["7"]["data"]["3"]["data"]
            except Exception:
                no_clan = True

            if no_clan:
                out = f'''
[b][c][90EE90][Success] Player Info Retrieved!

[FFFF00][1] - Profile Info:
[ffffff]
 Name : {a3}
 UID : {xMsGFixinG(a1)}
 Likes : {xMsGFixinG(a2)}
 Level : {player_level}
 Server : {player_server}
 Bio : {player_bio}
 Created : {account_date}
 Last Login : {last_login}

  [90EE90]Dev : @QQQMODS\n'''
                return out.replace('[i]', '')

            out = f'''
[b][c][90EE90][Success] Player Info Retrieved!

[FFFF00][1] - Profile Info:
[ffffff]
 Name : {a3}
 UID : {xMsGFixinG(a1)}
 Likes : {xMsGFixinG(a2)}
 Level : {player_level}
 Server : {player_server}
 Bio : {player_bio}
 Created : {account_date}
 Last Login : {last_login}

[b][c][FFFF00][2] - Guild Info:
[ffffff]
 Guild Name : {clan_name}
 Guild UID : {xMsGFixinG(clan_id)}
 Guild Level : {clan_level}
 Guild Members : {clan_members_num}
 Leader UID : {xMsGFixinG(clan_leader)}
 Leader Name : {clan_leader_name}

  [90EE90]Dev : @QQQMODS\n'''
            return out.replace('[i]', '')

        except Exception:
            return '\n[b][c][FFD700]Failed to retrieve player info!\n'
    return '\n[b][c][FFD700]Failed to retrieve player info!\n'


# ===============================================================
#                    @QQQMODS — End of xHeaders.py
# ===============================================================

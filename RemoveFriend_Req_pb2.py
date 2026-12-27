# -*- coding: utf-8 -*-
# ===============================================================
#    ██████╗  ██████╗  ██████╗ ███╗   ███╗ ██████╗ ██████╗ ███████╗
#   ██╔═══██╗██╔═══██╗██╔═══██╗████╗ ████║██╔═══██╗██╔══██╗██╔════╝
#   ██║   ██║██║   ██║██║   ██║██╔████╔██║██║   ██║██║  ██║███████╗
#   ██║▄▄ ██║██║▄▄ ██║██║▄▄ ██║██║╚██╔╝██║██║   ██║██║  ██║╚════██║
#   ╚██████╔╝╚██████╔╝╚██████╔╝██║ ╚═╝ ██║╚██████╔╝██████╔╝███████║
#    ╚══▀▀═╝  ╚══▀▀═╝  ╚══▀▀═╝ ╚═╝     ╚═╝ ╚═════╝ ╚═════╝ ╚══════╝
#
#       RemoveFriend_Req.proto — @QQQMODS EDITION
#       Auto-generated Protobuf Module (RemoveFriend Request)
# ===============================================================
#
#  Source File      : RemoveFriend_Req.proto
#  Protobuf Version : 4.25.1
#  Developer        : @QQQMODS
#
#  NOTE: Auto-generated file — keep descriptor bytes intact.
# ===============================================================

"""Generated protocol buffer code — @QQQMODS Edition."""

# --- Protobuf Core Imports ---
from google.protobuf import descriptor as _descriptor
from google.protobuf import descriptor_pool as _descriptor_pool
from google.protobuf import symbol_database as _symbol_database
from google.protobuf.internal import builder as _builder

# @@protoc_insertion_point(imports)


# ===============================================================
#              Initialize Symbol Database
# ===============================================================

_sym_db = _symbol_database.Default()


# ===============================================================
#              Descriptor Definition (RemoveFriend Message)
# ===============================================================
#
#  Message Structure:
#    RemoveFriend
#      AuthorUid : int64 (field 1) - Requester UID
#      TargetUid : int64 (field 2) - Friend UID to remove
# ===============================================================

DESCRIPTOR = _descriptor_pool.Default().AddSerializedFile(
    b'\n\x16RemoveFriend_Req.proto'
    b'\"4\n\x0cRemoveFriend'
    b'\x12\x11\n\tAuthorUid\x18\x01 \x01(\x03'
    b'\x12\x11\n\tTargetUid\x18\x02 \x01(\x03'
    b'b\x06proto3'
)


# ===============================================================
#              Message & Enum Builder (@QQQMODS)
# ===============================================================

_globals = globals()
_builder.BuildMessageAndEnumDescriptors(DESCRIPTOR, _globals)
_builder.BuildTopDescriptorsAndMessages(DESCRIPTOR, 'RemoveFriend_Req_pb2', _globals)


# ===============================================================
#              C-Descriptor Fallback Support
# ===============================================================

if _descriptor._USE_C_DESCRIPTORS == False:
    DESCRIPTOR._options = None

    # Set serialized byte range for RemoveFriend message
    _globals['_REMOVEFRIEND']._serialized_start = 26
    _globals['_REMOVEFRIEND']._serialized_end   = 78


# @@protoc_insertion_point(module_scope)


# ===============================================================
#                    @QQQMODS — End of File
# ===============================================================
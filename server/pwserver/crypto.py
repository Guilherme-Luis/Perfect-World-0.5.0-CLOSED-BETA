"""GNET security layer used by the 2005 Perfect World client.

* Client -> Server : ARCFour (RC4)
* Server -> Client : ARCFour only in 0.5.0 [0.5.0: the client has no DecompressARCFourSecurity class]
                     (the 0.7.2 public beta adds MPPC compression; that encoder lives in the 0.7.2 project)
* Keys             : HMAC_MD5(key=identity, msg=response || nonce)   [0.7.2, same in 0.5.0]
"""
import hashlib
import hmac


def hmac_md5(key: bytes, msg: bytes) -> bytes:
    return hmac.new(key, msg, hashlib.md5).digest()


def challenge_response(username: bytes, password: bytes, nonce: bytes) -> bytes:
    """What the client sends in Response.response."""
    return hmac_md5(hashlib.md5(username + password).digest(), nonce)


def session_key(identity: bytes, response: bytes, nonce: bytes) -> bytes:
    return hmac_md5(identity, response + nonce)


class RC4:
    def __init__(self, key: bytes):
        s = list(range(256))
        j = 0
        for i in range(256):
            j = (j + s[i] + key[i % len(key)]) & 0xff
            s[i], s[j] = s[j], s[i]
        self.s = s
        self.i = 0
        self.j = 0

    def update(self, data: bytes) -> bytes:
        s, i, j = self.s, self.i, self.j
        out = bytearray(len(data))
        for k, b in enumerate(data):
            i = (i + 1) & 0xff
            j = (j + s[i]) & 0xff
            s[i], s[j] = s[j], s[i]
            out[k] = b ^ s[(s[i] + s[j]) & 0xff]
        self.i, self.j = i, j
        return bytes(out)


class Security:
    """Base: no-op."""

    def update(self, data: bytes) -> bytes:
        return data


class ARCFourSecurity(Security):
    def __init__(self, key):
        self.rc4 = RC4(key)

    def update(self, data):
        return self.rc4.update(data)

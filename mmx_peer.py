#!/usr/bin/env python3
"""MMX-HS1 reference peer (independent of the Rust code: python hashlib/hmac + `cryptography` X25519/ChaCha20Poly1305).
  python3 mmx_peer.py selftest                      # known answers from rust/mmx-mobile/src/hs.rs + loopback + tamper
  python3 mmx_peer.py serve 0.0.0.0 9000 <psk_hex>  # echo server for the phone app (one connection at a time)
Not audited. Plain TCP carrying its own encrypted records: for lab testing, not for secrets on the internet."""
import hashlib, hmac, os, socket, struct, sys, threading
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives import serialization as ser
MAXREC = 1 << 20
def H(b): return hashlib.sha256(b).digest()
def M(k, m): return hmac.new(k, m, hashlib.sha256).digest()
def expand(prk, info, n):
    out, t, c = b"", b"", 1
    while len(out) < n: t = M(prk, t + info + bytes([c])); out += t; c += 1
    return out[:n]
def pub(sk): return X25519PrivateKey.from_private_bytes(sk).public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)
def dh(sk, pk): return X25519PrivateKey.from_private_bytes(sk).exchange(X25519PublicKey.from_public_bytes(pk))
def derive(sk, peer, psk, m1, m2pre):
    d = dh(sk, peer)
    if d == bytes(32): raise ValueError("low-order peer key")
    prk = M(H(b"MMX-HS1 salt" + psk), d); th = H(m1 + m2pre)
    return expand(prk, b"MMX-HS1 keys" + th, 128), th
def fin(okm, th, who): return M(okm[64:96] if who == b"S" else okm[96:128], who + th)
def client_msgs(ent, psk):
    sk, nonce = ent[:32], ent[32:]; m1 = b"MMX1\x01" + pub(sk) + nonce; return sk, m1
def client_finish(sk, m1, m2, psk):
    assert len(m2) == 85 and m2[:5] == b"MMX1\x02"
    okm, th = derive(sk, m2[5:37], psk, m1, m2[:53])
    if not hmac.compare_digest(fin(okm, th, b"S"), m2[53:]): raise ValueError("server proof failed")
    return b"MMX1\x03" + fin(okm, th, b"C"), okm
def server_msgs(ent, psk, m1):
    assert len(m1) == 53 and m1[:5] == b"MMX1\x01"
    sk, nonce = ent[:32], ent[32:]; m2 = b"MMX1\x02" + pub(sk) + nonce
    okm, th = derive(sk, m1[5:37], psk, m1, m2); return m2 + fin(okm, th, b"S"), okm, th
def server_check(okm, th, m3):
    assert len(m3) == 37 and m3[:5] == b"MMX1\x03"
    if not hmac.compare_digest(fin(okm, th, b"C"), m3[5:]): raise ValueError("client proof failed")
class Rec:
    def __init__(s, key): s.k = ChaCha20Poly1305(key); s.seq = 0
    def seal(s, pt):
        hdr = struct.pack(">I", len(pt) + 16); ct = s.k.encrypt(b"\0" * 4 + struct.pack("<Q", s.seq), pt, hdr); s.seq += 1; return hdr + ct
    def open(s, frame):
        n = struct.unpack(">I", frame[:4])[0]
        if n != len(frame) - 4: raise ValueError("authentication failed")
        pt = s.k.decrypt(b"\0" * 4 + struct.pack("<Q", s.seq), frame[4:], frame[:4]); s.seq += 1; return pt
def rd(c, n):
    b = b""
    while len(b) < n:
        x = c.recv(n - len(b))
        if not x: raise EOFError
        b += x
    return b
def read_frame(c):
    h = rd(c, 4); n = struct.unpack(">I", h)[0]
    if n < 16 or n > MAXREC + 16: raise ValueError("bad length")
    return h + rd(c, n)
def serve_conn(c, psk, ent=None):
    ent = ent or os.urandom(48); m1 = rd(c, 53); m2, okm, th = server_msgs(ent, psk, m1); c.sendall(m2)
    server_check(okm, th, rd(c, 37)); rx, tx = Rec(okm[:32]), Rec(okm[32:64]); return rx, tx
def client_conn(c, psk, ent=None):
    ent = ent or os.urandom(48); sk, m1 = client_msgs(ent, psk); c.sendall(m1)
    m3, okm = client_finish(sk, m1, rd(c, 85), psk); c.sendall(m3); return Rec(okm[32:64]), Rec(okm[:32])  # rx(s2c), tx(c2s)
def ent(n): return bytes((n + i) & 255 for i in range(48))
def selftest():
    psk = b"mmx-test-psk"; sk, m1 = client_msgs(ent(1), psk)
    assert m1.hex() == "4d4d58310107a37cbc142093c8b755dc1b10e86cb426374ad16aa853ed0bdfc0b2b86d1c7c2122232425262728292a2b2c2d2e2f30", "M1 != hs.rs KAT"
    m2, okm, th = server_msgs(ent(101), psk, m1)
    assert m2[53:].hex() == "26d901f24cd4084424fad35b7eef823572789aea54e90e735fa388f377ddfbb8", "fin_s != hs.rs KAT"
    m3, okm_c = client_finish(sk, m1, m2, psk)
    assert m3[5:].hex() == "50ab527be2425b7589bdb31bf18d24d133588e65d543264bb00dca222dea9bc4", "fin_c != hs.rs KAT"
    assert okm[:32].hex() == "2ae8b38c5e831e3631cc9100919bf544afa2d7a588574a3a5d69148d08f0ec49" and okm == okm_c, "c2s != hs.rs KAT"
    print("OK  hs.rs handshake known answers reproduced (M1, fin_s, fin_c, c2s key)")
    a, b = socket.socketpair(); res = {}
    def srv():
        try:
            rx, tx = serve_conn(b, b"0123456789abcdef")
            for _ in range(3): b.sendall(tx.seal(rx.open(read_frame(b))))
            res["srv"] = "ok"
        except Exception as e: res["srv"] = repr(e)
    t = threading.Thread(target=srv); t.start()
    rx, tx = client_conn(a, b"0123456789abcdef")
    for m in (b"", b"hello", b"\xab" * 100000): a.sendall(tx.seal(m)); assert rx.open(read_frame(a)) == m
    t.join(); assert res["srv"] == "ok", res; print("OK  loopback handshake + 3 echoed records (empty, 5 B, 100 KB)")
    f = bytearray(Rec(b"k" * 32).seal(b"payload")); f[-1] ^= 1
    try: Rec(b"k" * 32).open(bytes(f)); raise SystemExit("tamper NOT detected")
    except Exception as e: assert "NOT" not in str(e); print("OK  tampered frame rejected")
    try: client_finish(sk, m1, m2, b"wrong-psk"); raise SystemExit("wrong PSK NOT detected")
    except ValueError: print("OK  wrong PSK rejected")
def serve(host, port, psk):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind((host, port)); s.listen(1); print("listening", host, port, flush=True)
    while True:
        c, addr = s.accept(); c.settimeout(60); print("connection from", addr, flush=True)
        try:
            rx, tx = serve_conn(c, psk); print("  handshake ok", flush=True)
            while True:
                m = rx.open(read_frame(c)); print("  got", len(m), "bytes", flush=True); c.sendall(tx.seal(m))
        except Exception as e: print("  closed:", repr(e), flush=True)
        finally: c.close()
if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]: selftest()
    elif sys.argv[1:2] == ["serve"] and len(sys.argv) == 5:
        k = bytes.fromhex(sys.argv[4]); assert len(k) >= 16, "PSK must be >= 16 bytes"; serve(sys.argv[2], int(sys.argv[3]), k)
    else: print(__doc__)

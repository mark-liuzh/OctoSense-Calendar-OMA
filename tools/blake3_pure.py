#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""纯标准库 BLAKE3 实现（供 digest 门禁使用，避免门禁依赖第三方包）。

为什么需要它
------------
App Hub 用 BLAKE3 计算 bundle 的完整性摘要（权威实现：
`OctoSense-App-Hub` → `crates/app-contract/src/bundle.rs::digest_dir`，
`app-policy` 只是 re-export）。而本仓库的门禁工具按既有约定
**只用 Python 标准库、无第三方依赖**（AGENTS.md：实测脚本只使用
Python 3 标准库与 curl）。若 digest 门禁依赖 `pip install blake3`，
换台机器 / 换个 CI 环境就会因缺包而跳过这道门禁 —— 门禁形同虚设。

因此内嵌一份纯 Python 实现。`tools/digest_gate.py` 会：
  1. 若环境里有官方 `blake3` 包 ⇒ 用它算，并与本实现**交叉验证**；
  2. 若没有 ⇒ 只用本实现。

实现口径
--------
严格照 BLAKE3 官方参考实现（Rust `Hasher`）的树结构：
  - 输入按 1024 字节切 chunk；chunk 内按 64 字节切 block；
  - 最后一个 block 永不提前压缩（满块也留到 output 才带 CHUNK_END 压）；
  - 每完成一个 chunk，按「总数为偶数就与栈顶合并」的规则维护子树栈；
  - 收尾时从栈顶（最右）开始逐个与当前输出合并成根。
"""
import struct

__all__ = ["blake3_hex", "has_native", "native_hex"]

IV = [
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
]

MSG_PERMUTATION = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]

CHUNK_START = 1 << 0
CHUNK_END = 1 << 1
PARENT = 1 << 2
ROOT = 1 << 3

BLOCK_LEN = 64
CHUNK_LEN = 1024
_MASK = 0xFFFFFFFF


def _rotr(x, n):
    return ((x >> n) | (x << (32 - n))) & _MASK


def _g(state, a, b, c, d, mx, my):
    state[a] = (state[a] + state[b] + mx) & _MASK
    state[d] = _rotr(state[d] ^ state[a], 16)
    state[c] = (state[c] + state[d]) & _MASK
    state[b] = _rotr(state[b] ^ state[c], 12)
    state[a] = (state[a] + state[b] + my) & _MASK
    state[d] = _rotr(state[d] ^ state[a], 8)
    state[c] = (state[c] + state[d]) & _MASK
    state[b] = _rotr(state[b] ^ state[c], 7)


def _round(state, m):
    _g(state, 0, 4, 8, 12, m[0], m[1])
    _g(state, 1, 5, 9, 13, m[2], m[3])
    _g(state, 2, 6, 10, 14, m[4], m[5])
    _g(state, 3, 7, 11, 15, m[6], m[7])
    _g(state, 0, 5, 10, 15, m[8], m[9])
    _g(state, 1, 6, 11, 12, m[10], m[11])
    _g(state, 2, 7, 8, 13, m[12], m[13])
    _g(state, 3, 4, 9, 14, m[14], m[15])


def _compress(cv, block_words, counter, block_len, flags):
    """一次压缩，返回 16 个 32 位字。"""
    state = [
        cv[0], cv[1], cv[2], cv[3], cv[4], cv[5], cv[6], cv[7],
        IV[0], IV[1], IV[2], IV[3],
        counter & _MASK, (counter >> 32) & _MASK,
        block_len, flags,
    ]
    m = list(block_words)
    for i in range(7):
        _round(state, m)
        if i < 6:
            m = [m[MSG_PERMUTATION[j]] for j in range(16)]
    return [state[i] ^ state[i + 8] for i in range(8)] + list(state[8:])


def _words(block):
    return list(struct.unpack("<16I", block))


def _parent_cv(left_cv, right_cv, key_words, flags):
    """由两个子链值算出父链值。"""
    block_words = list(left_cv) + list(right_cv)
    out = _compress(list(key_words), block_words, 0, BLOCK_LEN, flags | PARENT)
    return out[:8]


class _Output:
    """一个输出节点（chunk 或 parent）。"""

    def __init__(self, input_cv, block_words, counter, block_len, flags):
        self.input_cv = input_cv
        self.block_words = block_words
        self.counter = counter
        self.block_len = block_len
        self.flags = flags

    def chaining_value(self):
        return _compress(self.input_cv, self.block_words, self.counter,
                         self.block_len, self.flags)[:8]

    def root_output_bytes(self, length=32):
        out = b""
        counter = 0
        while len(out) < length:
            words = _compress(self.input_cv, self.block_words, counter,
                              self.block_len, self.flags | ROOT)
            out += struct.pack("<16I", *words)
            counter += 1
        return out[:length]


class _ChunkState:
    """一个 chunk 的压缩状态。"""

    def __init__(self, key_words, chunk_counter, flags):
        self.key_words = key_words
        self.chunk_counter = chunk_counter
        self.flags = flags
        self.cv = list(key_words)
        self.buf = b""
        self.blocks_compressed = 0

    def _start_flag(self):
        return CHUNK_START if self.blocks_compressed == 0 else 0

    def len(self):
        return self.blocks_compressed * BLOCK_LEN + len(self.buf)

    def update(self, data):
        # ⚠️ 与官方实现同形：只有「还有后续输入」时才压缩已满的 block ——
        #   最后一个满块必须留到 output() 才带 CHUNK_END 压，否则摘要会错。
        while data:
            if len(self.buf) == BLOCK_LEN:
                block_words = _words(self.buf)
                self.cv = _compress(self.cv, block_words, self.chunk_counter,
                                    BLOCK_LEN, self.flags | self._start_flag())[:8]
                self.blocks_compressed += 1
                self.buf = b""
            take = min(BLOCK_LEN - len(self.buf), len(data))
            self.buf += data[:take]
            data = data[take:]

    def output(self):
        block = self.buf + b"\x00" * (BLOCK_LEN - len(self.buf))
        return _Output(self.cv, _words(block), self.chunk_counter,
                       len(self.buf), self.flags | self._start_flag() | CHUNK_END)


class _Hasher:
    """BLAKE3 树结构维护（对照官方 Rust `Hasher`）。"""

    def __init__(self):
        self.key_words = list(IV)
        self.flags = 0
        self.chunk = _ChunkState(self.key_words, 0, self.flags)
        self.cv_stack = []

    def _add_chunk_cv(self, new_cv, total_chunks):
        """加入一个已完成 chunk 的链值，按官方规则合并子树。

        `total_chunks` = 含本次在内的已完成 chunk 总数。
        官方实现：总数为偶数时，把栈顶弹出与 new_cv 合并成父节点，
        直到总数为奇数才停下入栈。
        """
        while total_chunks & 1 == 0:
            new_cv = _parent_cv(self.cv_stack.pop(), new_cv,
                                self.key_words, self.flags)
            total_chunks >>= 1
        self.cv_stack.append(new_cv)

    def update(self, data):
        # ⚠️⚠️ 必须与官方 Rust `Hasher::update` 同形：
        #   官方是「把数据填进**当前** chunk，填满（1024 字节）才 flush 这个 chunk
        #   并开下一个」，而**不是**「先把输入切成完整 chunk 再逐个处理」。
        #   两者在 chunk 整数倍长度上会给出不同摘要 —— 2026-12-28 实测：
        #   先切法在 len=1024/2048/4096 等全部失配，随机长度却恰好一致
        #   （因为随机长度几乎不会正好落在 chunk 边界）。
        #   ⇒ 这类「只在边界上错」的 bug 用随机样本测不出来，必须专门测边界。
        while data:
            if self.chunk.len() == CHUNK_LEN:
                # 当前 chunk 填满了 ⇒ 结算它，开一个新的
                self._add_chunk_cv(self.chunk.output().chaining_value(),
                                   self.chunk.chunk_counter + 1)
                self.chunk = _ChunkState(self.key_words,
                                         self.chunk.chunk_counter + 1, self.flags)
            want = CHUNK_LEN - self.chunk.len()
            take = min(want, len(data))
            self.chunk.update(data[:take])
            data = data[take:]

    def finalize(self, length=32):
        output = self.chunk.output()
        # 从栈顶（最右）开始逐个向左合并
        i = len(self.cv_stack) - 1
        while i >= 0:
            left = self.cv_stack[i]
            right = output.chaining_value()
            block_words = list(left) + list(right)
            output = _Output(list(self.key_words), block_words, 0,
                             BLOCK_LEN, self.flags | PARENT)
            i -= 1
        return output.root_output_bytes(length)


def blake3_hex(data):
    """返回 BLAKE3 的 32 字节摘要（十六进制）。"""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("blake3_hex 需要 bytes")
    h = _Hasher()
    h.update(bytes(data))
    return h.finalize(32).hex()


def selftest():
    """自检：与官方 blake3 包交叉验证（权威向量 + 边界长度 + 随机样本）。

    没有官方包时，只跑内置的权威向量（向量本身由官方实现生成）。
    """
    vectors = [
        (b"", "af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262"),
        (b"\x00" * 63, "990a6d20859d8f43865abd59d92a07aaef1c25c2257d017db07710152d06c0d5"),
        (b"\x00" * 64, "4d006976636a8696d909a630a4081aad4d7c50f81afdee04020bf05086ab6a55"),
        (b"\x00" * 1023, "5b10416d32f16b046bf4f2a8867960a16e99280dfd694e9a809a6bf849531697"),
        (b"\x00" * 1024, "d6fd9de5bccf223f523b316c9cd1cf9a9d87ea42473d68e011dad13f09bf8917"),
        (b"\x00" * 1025, "d2beb49d87e59db174cb3ff1440f1899422968df670d060fd7ce759e8cc160e7"),
        (b"\x00" * 2048, "be2a8de3dcf46c94ce85cdc8e07ac308f4d8a95490d956c38d780fd610db0813"),
        (b"\x00" * 2049, "b982335435308f3f5f5f51f5d45ecae6194641975e7b0bcaa1facd48ebabb28e"),
        (b"\x00" * 3072, "aae9f164c4ba4a3f9bae88f07bc4df6042b4d7d08e079aa01bba465a7872d1a5"),
        (b"\x00" * 4096, "b6fb73fc46938c981e2b0b4b1ef282adcfc89854d01bfe3972fdc4785b41b2c7"),
        (b"\x00" * 5120, "30afd6f866182c27a59494b16f2ef615db4cbd8c0c1d7644ee9acf7690623d1e"),
        (b"\x00" * 16384, "111f6c2f2ac0fc43154414a6e3e4c104cb04907e9453d3ac85cc5f55cc015b48"),
    ]
    ok = bad = 0
    for data, expected in vectors:
        got = blake3_hex(data)
        if got == expected:
            ok += 1
        else:
            bad += 1
            print("FAIL 向量 len=%d\n  got     = %s\n  expected = %s"
                  % (len(data), got, expected))
    print("权威向量: PASS=%d FAIL=%d" % (ok, bad))

    if not has_native():
        print("（环境无官方 blake3 包，跳过交叉验证）")
        return 0 if bad == 0 else 1

    # 与官方包交叉验证：边界长度 + 随机样本 + 分片喂入
    import os
    import random
    fails = []
    lengths = [0, 1, 63, 64, 65, 1023, 1024, 1025, 2048, 2049, 3072,
               4096, 5120, 8192, 16384, 65536, 100000]
    for n in lengths:
        data = os.urandom(n)
        if blake3_hex(data) != native_hex(data):
            fails.append("边界 len=%d" % n)
    print("边界长度交叉验证: %d/%d 一致" % (len(lengths) - len(fails), len(lengths)))

    rnd = random.Random(20261228)
    rfail = 0
    for _ in range(50):
        data = os.urandom(rnd.randint(0, 20000))
        if blake3_hex(data) != native_hex(data):
            rfail += 1
    print("随机样本交叉验证: %d/50 一致" % (50 - rfail))

    # 分片喂入（增量接口）也必须一致
    for n in (5000, 100000):
        data = os.urandom(n)
        h = _Hasher()
        off = 0
        while off < n:
            k = rnd.randint(1, 3000)
            h.update(data[off:off + k])
            off += k
        if h.finalize(32).hex() != native_hex(data):
            fails.append("分片 len=%d" % n)

    total_bad = bad + len(fails) + rfail
    if total_bad:
        print("FAIL: 纯 Python 实现与官方 blake3 包不一致 —— digest 门禁不可信")
        for f in fails:
            print("  " + f)
        return 1
    print("纯 Python BLAKE3 与官方实现完全一致 ✅")
    return 0


def has_native():
    """环境里是否装了官方 blake3 包。"""
    try:
        import blake3  # noqa: F401
        return True
    except Exception:
        return False


def native_hex(data):
    """用官方包算摘要。"""
    import blake3
    return blake3.blake3(data).hexdigest()


if __name__ == "__main__":
    raise SystemExit(selftest())

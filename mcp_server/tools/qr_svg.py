from __future__ import annotations

import html

# Pure-Python ISO/IEC 18004 QR Code encoder (Versions 1-10, Byte Mode, Error Correction Level M).
# Zero external dependencies — generates crisp, scannable, WCAG-accessible inline SVG.

_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def _rs_generator_poly(deg: int) -> list[int]:
    poly = [1]
    for i in range(deg):
        nxt = [0] * (len(poly) + 1)
        for j, coeff in enumerate(poly):
            nxt[j] ^= coeff
            nxt[j + 1] ^= _gf_mul(coeff, _EXP[i])
        poly = nxt
    return poly


def _rs_encode(data: list[int], ec_count: int) -> list[int]:
    gen = _rs_generator_poly(ec_count)
    res = list(data) + [0] * ec_count
    for i in range(len(data)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data):]


# (version, total_data_codewords, ec_per_block, g1_cnt, g1_dc, g2_cnt, g2_dc, alignment_centers)
_VERSION_TABLE_M: list[tuple[int, int, int, int, int, int, int, list[int]]] = [
    (1, 16, 10, 1, 16, 0, 0, []),
    (2, 28, 16, 1, 28, 0, 0, [6, 18]),
    (3, 44, 26, 1, 44, 0, 0, [6, 22]),
    (4, 64, 18, 2, 32, 0, 0, [6, 26]),
    (5, 86, 24, 2, 43, 0, 0, [6, 30]),
    (6, 108, 16, 4, 27, 0, 0, [6, 34]),
    (7, 124, 18, 4, 31, 0, 0, [6, 22, 38]),
    (8, 154, 22, 2, 38, 2, 39, [6, 24, 42]),
    (9, 182, 22, 3, 36, 2, 37, [6, 26, 46]),
    (10, 216, 26, 4, 43, 1, 44, [6, 28, 50]),
]


def _format_bits_m(mask_id: int) -> int:
    data = (0b00 << 3) | mask_id
    rem = data << 10
    poly = 0b10100110111
    for i in range(4, -1, -1):
        if rem & (1 << (i + 10)):
            rem ^= poly << i
    return ((data << 10) | rem) ^ 0b101010000010010


def _version_bits(ver: int) -> int:
    rem = ver << 12
    poly = 0b1111100100101
    for i in range(5, -1, -1):
        if rem & (1 << (i + 12)):
            rem ^= poly << i
    return (ver << 12) | rem


def encode_qr_matrix(text: str) -> list[list[int]]:
    """Encodes a UTF-8 URL or string into an ISO/IEC 18004 Level-M QR bit matrix (0=light, 1=dark)."""
    raw = text.encode("utf-8")
    spec = None
    for row in _VERSION_TABLE_M:
        ver, total_dc = row[0], row[1]
        count_bits = 8 if ver <= 9 else 16
        if 4 + count_bits + 8 * len(raw) <= total_dc * 8:
            spec = row
            break
    if spec is None:
        raise ValueError("URL/payload exceeds QR Version 10 Level M capacity (~213 UTF-8 bytes)")

    ver, total_dc, ec_per_blk, g1_cnt, g1_dc, g2_cnt, g2_dc, align = spec
    size = 17 + 4 * ver

    bits: list[int] = [0, 1, 0, 0]
    count_bits = 8 if ver <= 9 else 16
    for i in range(count_bits - 1, -1, -1):
        bits.append((len(raw) >> i) & 1)
    for b in raw:
        for i in range(7, -1, -1):
            bits.append((b >> i) & 1)

    cap_bits = total_dc * 8
    for _ in range(min(4, cap_bits - len(bits))):
        bits.append(0)
    while len(bits) % 8 != 0:
        bits.append(0)

    data_bytes: list[int] = []
    for i in range(0, len(bits), 8):
        val = 0
        for b in bits[i : i + 8]:
            val = (val << 1) | b
        data_bytes.append(val)

    pad_cycle = [0xEC, 0x11]
    pi = 0
    while len(data_bytes) < total_dc:
        data_bytes.append(pad_cycle[pi])
        pi ^= 1

    data_blocks: list[list[int]] = []
    ec_blocks: list[list[int]] = []
    offset = 0
    for _ in range(g1_cnt):
        blk = data_bytes[offset : offset + g1_dc]
        offset += g1_dc
        data_blocks.append(blk)
        ec_blocks.append(_rs_encode(blk, ec_per_blk))
    for _ in range(g2_cnt):
        blk = data_bytes[offset : offset + g2_dc]
        offset += g2_dc
        data_blocks.append(blk)
        ec_blocks.append(_rs_encode(blk, ec_per_blk))

    codewords: list[int] = []
    max_dc = max(len(b) for b in data_blocks)
    for i in range(max_dc):
        for blk in data_blocks:
            if i < len(blk):
                codewords.append(blk[i])
    for i in range(ec_per_blk):
        for blk in ec_blocks:
            codewords.append(blk[i])

    matrix = [[0] * size for _ in range(size)]
    is_func = [[False] * size for _ in range(size)]

    def set_func(r: int, c: int, val: int) -> None:
        matrix[r][c] = val
        is_func[r][c] = True

    def place_finder(r0: int, c0: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = r0 + dr, c0 + dc
                if 0 <= rr < size and 0 <= cc < size:
                    in_outer = 0 <= dr <= 6 and 0 <= dc <= 6
                    on_border = dr in (0, 6) or dc in (0, 6)
                    in_center = 2 <= dr <= 4 and 2 <= dc <= 4
                    set_func(rr, cc, 1 if (in_outer and (on_border or in_center)) else 0)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    for r0 in align:
        for c0 in align:
            if (r0 == 6 and c0 == 6) or (r0 == 6 and c0 == size - 7) or (r0 == size - 7 and c0 == 6):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    val = 1 if (max(abs(dr), abs(dc)) in (0, 2)) else 0
                    set_func(r0 + dr, c0 + dc, val)

    for i in range(8, size - 8):
        if not is_func[6][i]:
            set_func(6, i, 1 if i % 2 == 0 else 0)
        if not is_func[i][6]:
            set_func(i, 6, 1 if i % 2 == 0 else 0)

    for i in range(9):
        if i != 6:
            is_func[8][i] = True
            is_func[i][8] = True
    for i in range(8):
        is_func[8][size - 1 - i] = True
        is_func[size - 1 - i][8] = True
    set_func(size - 8, 8, 1)

    if ver >= 7:
        vbits = _version_bits(ver)
        for i in range(18):
            bit = (vbits >> i) & 1
            r = i // 3
            c = size - 11 + (i % 3)
            set_func(r, c, bit)
            set_func(c, r, bit)

    cw_bits: list[int] = []
    for cw in codewords:
        for i in range(7, -1, -1):
            cw_bits.append((cw >> i) & 1)

    bit_idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not is_func[r][c]:
                    matrix[r][c] = cw_bits[bit_idx] if bit_idx < len(cw_bits) else 0
                    bit_idx += 1
        upward = not upward
        col -= 2

    mask_fns = [
        lambda r, c: (r + c) % 2 == 0,
        lambda r, c: r % 2 == 0,
        lambda r, c: c % 3 == 0,
        lambda r, c: (r + c) % 3 == 0,
        lambda r, c: ((r // 2) + (c // 3)) % 2 == 0,
        lambda r, c: ((r * c) % 2) + ((r * c) % 3) == 0,
        lambda r, c: (((r * c) % 2) + ((r * c) % 3)) % 2 == 0,
        lambda r, c: (((r + c) % 2) + ((r * c) % 3)) % 2 == 0,
    ]

    coords1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8), (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    coords2 = [
        (size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8), (size - 5, 8), (size - 6, 8), (size - 7, 8),
        (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5), (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1),
    ]

    def apply_mask_and_format(mask_id: int) -> list[list[int]]:
        m = [row[:] for row in matrix]
        fn = mask_fns[mask_id]
        for r in range(size):
            for c in range(size):
                if not is_func[r][c] and fn(r, c):
                    m[r][c] ^= 1
        fb = _format_bits_m(mask_id)
        for i in range(15):
            bit = (fb >> (14 - i)) & 1
            r1, c1 = coords1[i]
            r2, c2 = coords2[i]
            m[r1][c1] = bit
            m[r2][c2] = bit
        return m

    def score_matrix(m: list[list[int]]) -> int:
        dark = sum(sum(row) for row in m)
        balance = abs((dark * 100 // (size * size)) - 50) * 2
        runs = 0
        for r in range(size):
            run = 1
            for c in range(1, size):
                if m[r][c] == m[r][c - 1]:
                    run += 1
                    if run == 5:
                        runs += 3
                    elif run > 5:
                        runs += 1
                else:
                    run = 1
        return balance + runs

    best_m: list[list[int]] = []
    best_score = 10**9
    for mid in range(8):
        cand = apply_mask_and_format(mid)
        sc = score_matrix(cand)
        if sc < best_score:
            best_score = sc
            best_m = cand
    return best_m


def generate_qr_svg(
    url: str,
    label: str = "Scan QR code to open the interactive patient story",
    quiet_zone: int = 4,
    pixel_size: int = 160,
) -> str:
    """Renders an ISO/IEC 18004 Level-M QR code as a compact, WCAG-accessible single-path inline SVG."""
    mat = encode_qr_matrix(url)
    n = len(mat)
    vb = n + 2 * quiet_zone
    cmds: list[str] = []
    for r in range(n):
        for c in range(n):
            if mat[r][c]:
                cmds.append(f"M{c + quiet_zone},{r + quiet_zone}h1v1h-1z")
    path_d = "".join(cmds)
    safe_label = html.escape(label)
    safe_url = html.escape(url)
    return (
        f'<svg class="clinic-qr-svg" viewBox="0 0 {vb} {vb}" width="{pixel_size}" height="{pixel_size}" '
        f'role="img" aria-label="{safe_label}: {safe_url}" shape-rendering="crispEdges" '
        f'xmlns="http://www.w3.org/2000/svg">'
        f"<title>{safe_label}</title>"
        f"<desc>QR code linking to {safe_url}</desc>"
        f'<rect width="{vb}" height="{vb}" fill="#ffffff"/>'
        f'<path d="{path_d}" fill="#111111"/>'
        f"</svg>"
    )

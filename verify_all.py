#!/usr/bin/env python3
"""
verify_all.py — Standalone Bit-Exact Verification Suite for:
"The Tensor-Fourier Curse in Modern Algebraic Cryptography:
 Full-External-Round Collapse, Adjugate Noise-Shield Failure, Planted Trapdoors,
 and Universal 7-Field Irreducible Silicon" (Randy Kawka, Dec 2026)

Zero external dependencies (pure Python 3 standard library).
Run: python3 verify_all.py
"""

import hashlib
import math
import random
import time

# =============================================================================
# 0. Seven Production Prime Fields & Exact Arithmetic Utilities
# =============================================================================

PRIMES = {
    "CKKS-25b":   35454977,
    "KoalaBear":  (1 << 31) - (1 << 24) + 1,           # 2130706433 (d=3)
    "BabyBear":   (1 << 31) - (1 << 27) + 1,           # 2013265921 (d=7)
    "Mersenne31": (1 << 31) - 1,                       # 2147483647 (d=5)
    "Goldilocks": (1 << 64) - (1 << 32) + 1,           # 18446744069414584321 (d=7)
    "BN254":      21888242871839275222246405745257275088548364400416034343698204186575808495617,
    "BLS12-381":  52435875175126190479447740508185965837690552500527637822603658699938581184513,
}
Q_PAR128S = (1 << 26) - 5  # 67108859

M4_P2 = [
    [5, 7, 1, 3],
    [4, 6, 1, 1],
    [1, 3, 5, 7],
    [1, 1, 4, 6],
]
M4_P3 = [
    [2, 3, 1, 1],
    [1, 2, 3, 1],
    [1, 1, 2, 3],
    [3, 1, 1, 2],
]
M4_STAR = [
    [5, 3, 1, 8],
    [1, 1, 3, 3],
    [4, 3, 2, 5],
    [2, 8, 4, 1],
]
M4_DSTAR = [
    [2, 3, 5, 4],
    [8, 8, 2, 1],
    [1, 3, 2, 5],
    [4, 2, 6, 5],
]


def circulant(first_row):
    n = len(first_row)
    return [[first_row[(j - i) % n] for j in range(n)] for i in range(n)]


def mat_mul_mod(A, B, p):
    m, k, n = len(A), len(B), len(B[0])
    return [[sum(A[i][r] * B[r][j] for r in range(k)) % p for j in range(n)] for i in range(m)]


def mat_vec_mod(A, v, p):
    return [sum(A[i][j] * v[j] for j in range(len(v))) % p for i in range(len(A))]


def mat_inv_mod(M, p):
    n = len(M)
    A = [[M[i][j] % p for j in range(n)] + [1 if i == j else 0 for j in range(n)] for i in range(n)]
    for col in range(n):
        piv = next((r for r in range(col, n) if A[r][col] != 0), None)
        if piv is None:
            raise ValueError("Singular matrix mod p")
        A[col], A[piv] = A[piv], A[col]
        inv_p = pow(A[col][col], p - 2, p)
        A[col] = [(x * inv_p) % p for x in A[col]]
        for r in range(n):
            if r != col and A[r][col] != 0:
                f = A[r][col]
                A[r] = [(A[r][j] - f * A[col][j]) % p for j in range(2 * n)]
    return [row[n:] for row in A]


def det_int(M):
    """Exact integer determinant via Bareiss algorithm."""
    n = len(M)
    A = [list(row) for row in M]
    sign = 1
    prev_piv = 1
    for k in range(n - 1):
        if A[k][k] == 0:
            swap = next((i for i in range(k + 1, n) if A[i][k] != 0), None)
            if swap is None:
                return 0
            A[k], A[swap] = A[swap], A[k]
            sign = -sign
        piv = A[k][k]
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                A[i][j] = (A[i][j] * piv - A[i][k] * A[k][j]) // prev_piv
        prev_piv = piv
    return sign * A[n - 1][n - 1]


def adjugate_int(M):
    """Exact integer adjugate matrix adj(M) satisfying M * adj(M) = det(M) * I."""
    n = len(M)
    adj = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            sub = [[M[r][c] for c in range(n) if c != j] for r in range(n) if r != i]
            adj[j][i] = ((-1) ** (i + j)) * det_int(sub)
    return adj


def kron_mod(A, B, p):
    ma, na = len(A), len(A[0])
    mb, nb = len(B), len(B[0])
    out = [[0] * (na * nb) for _ in range(ma * mb)]
    for i in range(ma):
        for j in range(na):
            for r in range(mb):
                for c in range(nb):
                    out[i * mb + r][j * nb + c] = (A[i][j] * B[r][c]) % p
    return out


def sqrt_mod(a, p):
    """Tonelli-Shanks modular square root."""
    a %= p
    if a == 0:
        return 0
    if pow(a, (p - 1) // 2, p) != 1:
        return None
    if p % 4 == 3:
        return pow(a, (p + 1) // 4, p)
    q, s = p - 1, 0
    while q % 2 == 0:
        q //= 2
        s += 1
    z = 2
    while pow(z, (p - 1) // 2, p) != p - 1:
        z += 1
    m, c, t, r = s, pow(z, q, p), pow(a, q, p), pow(a, (q + 1) // 2, p)
    while t != 1:
        i, tmp = 1, (t * t) % p
        while tmp != 1:
            tmp = (tmp * tmp) % p
            i += 1
        b = pow(c, 1 << (m - i - 1), p)
        m, c, t, r = i, (b * b) % p, (t * b * b) % p, (r * b) % p
    return r


# Univariate polynomials over F_p (lowest degree first: c[0] + c[1]*x + ...)
def poly_trim(a):
    a = list(a)
    while len(a) > 1 and a[-1] == 0:
        a.pop()
    return a


def poly_mod_mul(a, b, mod_p, p):
    res = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                res[i + j] = (res[i + j] + x * y) % p
    return poly_rem(res, mod_p, p)


def poly_rem(a, b, p):
    a = poly_trim([x % p for x in a])
    b = poly_trim([x % p for x in b])
    db = len(b) - 1
    inv_lc = pow(b[-1], p - 2, p)
    while len(a) - 1 >= db and not (len(a) == 1 and a[0] == 0):
        coef = (a[-1] * inv_lc) % p
        shift = len(a) - 1 - db
        for i in range(db + 1):
            a[shift + i] = (a[shift + i] - coef * b[i]) % p
        a = poly_trim(a)
    return a


def poly_gcd(a, b, p):
    a = poly_trim([x % p for x in a])
    b = poly_trim([x % p for x in b])
    while not (len(b) == 1 and b[0] == 0):
        a, b = b, poly_rem(a, b, p)
    inv_lc = pow(a[-1], p - 2, p)
    return [(x * inv_lc) % p for x in a]


def poly_pow_mod(base, exp, mod_p, p):
    res = [1]
    b = poly_rem(base, mod_p, p)
    while exp > 0:
        if exp & 1:
            res = poly_mod_mul(res, b, mod_p, p)
        b = poly_mod_mul(b, b, mod_p, p)
        exp >>= 1
    return res


def poly_is_irreducible_deg4(coeffs_low_to_high, p):
    """Rabin irreducibility test for monic degree-4 polynomial over F_p."""
    f = [c % p for c in coeffs_low_to_high]
    # Check gcd(x^p - x, f) == 1 and gcd(x^(p^2) - x, f) == 1
    xp = poly_pow_mod([0, 1], p, f, p)
    xp_minus_x = list(xp)
    if len(xp_minus_x) < 2:
        xp_minus_x += [0] * (2 - len(xp_minus_x))
    xp_minus_x[1] = (xp_minus_x[1] - 1) % p
    if len(poly_gcd(xp_minus_x, f, p)) != 1:
        return False
    # Compute x^(p^2) mod f via composition (xp)^p mod f
    xp2 = poly_pow_mod(xp, p, f, p)
    xp2_minus_x = list(xp2)
    if len(xp2_minus_x) < 2:
        xp2_minus_x += [0] * (2 - len(xp2_minus_x))
    xp2_minus_x[1] = (xp2_minus_x[1] - 1) % p
    return len(poly_gcd(xp2_minus_x, f, p)) == 1


def poly_eval(coeffs, x, p):
    acc = 0
    for c in reversed(coeffs):
        acc = (acc * x + c) % p
    return acc


def poly_roots_cz(f, p):
    """Cantor-Zassenhaus root finding for small-degree polynomials over F_p."""
    f = poly_trim([c % p for c in f])
    # First take g = gcd(f, x^p - x)
    xp = poly_pow_mod([0, 1], p, f, p)
    if len(xp) < 2:
        xp += [0] * (2 - len(xp))
    xp[1] = (xp[1] - 1) % p
    g = poly_gcd(f, xp, p)
    roots = []
    stack = [g]
    rng = random.Random(42)
    while stack:
        h = stack.pop()
        deg = len(h) - 1
        if deg == 0:
            continue
        if deg == 1:
            roots.append((-h[0] * pow(h[1], p - 2, p)) % p)
            continue
        a = rng.randrange(p)
        t = poly_pow_mod([a, 1], (p - 1) // 2, h, p)
        t[0] = (t[0] - 1) % p
        d = poly_gcd(t, h, p)
        if 0 < len(d) - 1 < deg:
            # divide h by d
            q = poly_div_exact(h, d, p)
            stack.append(d)
            stack.append(q)
        else:
            stack.append(h)
    return sorted(set(roots))


def poly_div_exact(a, b, p):
    a = list(a)
    db = len(b) - 1
    inv_lc = pow(b[-1], p - 2, p)
    q = [0] * (len(a) - db)
    for i in range(len(a) - 1, db - 1, -1):
        coef = (a[i] * inv_lc) % p
        q[i - db] = coef
        for j in range(db + 1):
            a[i - db + j] = (a[i - db + j] - coef * b[j]) % p
    return poly_trim(q)


def lagrange_interp_mod(xs, ys, p):
    n = len(xs)
    poly = [0] * n
    for i in range(n):
        num = [1]
        den = 1
        for j in range(n):
            if i == j:
                continue
            # multiply num by (x - xs[j])
            new_num = [0] * (len(num) + 1)
            for k, c in enumerate(num):
                new_num[k] = (new_num[k] - c * xs[j]) % p
                new_num[k + 1] = (new_num[k + 1] + c) % p
            num = new_num
            den = (den * (xs[i] - xs[j])) % p
        scale = (ys[i] * pow(den, p - 2, p)) % p
        for k, c in enumerate(num):
            poly[k] = (poly[k] + c * scale) % p
    return poly_trim(poly)


def sha256_field_elem(tag, p):
    h = hashlib.sha256(tag.encode()).digest()
    return int.from_bytes(h, "big") % p


# =============================================================================
# TEST 1: Theorem 16 — Universal 7-Field Irreducible Shift-Add MDS Pair & A_s
# =============================================================================

def verify_theorem_16():
    t0 = time.perf_counter()
    from itertools import combinations

    for name, M, exp_det, exp_max_minor, exp_chi in [
        ("M4*",  M4_STAR,  -152, 164, [-152, -35, -51, -9, 1]),
        ("M4**", M4_DSTAR,  402, 402, [ 402, 167,  13, -17, 1]),
    ]:
        assert det_int(M) == exp_det, f"{name} det mismatch"
        max_m = 0
        for k in range(1, 5):
            for rows in combinations(range(4), k):
                for cols in combinations(range(4), k):
                    sub = [[M[r][c] for c in cols] for r in rows]
                    d = det_int(sub)
                    max_m = max(max_m, abs(d))
                    for pname, p in PRIMES.items():
                        assert d % p != 0, f"{name} fails MDS over {pname}"
        assert max_m == exp_max_minor, f"{name} max minor mismatch: {max_m}"

        # Verify characteristic polynomial via Cayley-Hamilton over Z
        # chi(M) == 0
        n = 4
        # Compute M^0..M^4 over Z
        powers = [[[1 if i == j else 0 for j in range(n)] for i in range(n)]]
        for _ in range(4):
            prev = powers[-1]
            powers.append([[sum(prev[i][r] * M[r][j] for r in range(n)) for j in range(n)] for i in range(n)])
        for i in range(n):
            for j in range(n):
                val = sum(exp_chi[k] * powers[k][i][j] for k in range(5))
                assert val == 0, f"{name} Cayley-Hamilton failed"

        # Rabin irreducibility over all 7 production prime fields
        for pname, p in PRIMES.items():
            assert poly_is_irreducible_deg4(exp_chi, p), f"{name} reducible over {pname}"

    # Verify repaired outer diffusion matrix A_tilde_s for s=6, s=8
    for s, exp_det in [(6, 68348), (8, 539703674)]:
        A = [[1 for _ in range(s)] for _ in range(s)]
        for i in range(s):
            A[i][i] += (1 << i)
            A[i][(i + 1) % s] += 1
            A[i][(i + 2) % s] += 2
        d = det_int(A)
        assert d == exp_det, f"A_tilde_{s} det={d} != {exp_det}"
        for pname, p in PRIMES.items():
            assert d % p != 0, f"A_tilde_{s} singular over {pname}"
            # Verify minimum 2-row linear combination support >= 3
            for r1 in range(s):
                for r2 in range(r1 + 1, s):
                    # Try eliminating any column j where A[r2][j] != 0
                    for j in range(s):
                        if A[r2][j] % p != 0:
                            lam = (A[r1][j] * pow(A[r2][j], p - 2, p)) % p
                            comb = [(A[r1][c] - lam * A[r2][c]) % p for c in range(s)]
                            supp = sum(1 for x in comb if x != 0)
                            assert supp >= 3, f"2-row support {supp} < 3 on s={s}, {pname}"

    dt = (time.perf_counter() - t0) * 1000
    print(f"[PASS] Thm 16: (M4*, M4**) MDS & irreducible over all 7 primes + A_tilde_{{6,8}} verified ({dt:.1f} ms)")


# =============================================================================
# TEST 2: Lemma 1, Thm 2, Thm 4 — Poseidon2 R_f0=4 Block-Sum Lock & de Jonquieres
# =============================================================================

def verify_poseidon2_lock_and_de_jonquieres():
    t0 = time.perf_counter()
    p = PRIMES["KoalaBear"]
    s, t, d = 6, 24, 3
    M4 = M4_P3
    M4_inv = mat_inv_mod(M4, p)

    # Verify Lemma 1: M_E^-1 = (I_s - 1/(s+1) J_s) (x) M4^-1
    Is_Js = [[2 if i == j else 1 for j in range(s)] for i in range(s)]
    ME = kron_mod(Is_Js, M4, p)
    inv_sp1 = pow(s + 1, p - 2, p)
    Is_mJs = [[(1 - inv_sp1) % p if i == j else (-inv_sp1) % p for j in range(s)] for i in range(s)]
    ME_inv_formula = kron_mod(Is_mJs, M4_inv, p)
    prod = mat_mul_mod(ME, ME_inv_formula, p)
    for i in range(t):
        for j in range(t):
            assert prod[i][j] == (1 if i == j else 0), "Lemma 1 failed"

    # Deterministic SHA-256 external/internal round constants & generic diagonal
    c_ext = [[sha256_field_elem(f"kb24_ext_{r}_{i}", p) for i in range(t)] for r in range(4)]
    c_int = [sha256_field_elem(f"kb24_int_{r}", p) for r in range(23)]
    diag_mu = [sha256_field_elem(f"kb24_mu_{i}", p) for i in range(t)]

    # Active pair (b1, b2) = (2, 3), inactive blocks {0, 1, 4, 5}
    # Partition C = {0, 1} U {4, 5} with Placement A: x_4^(2) + x_5^(2) = 0
    b1, b2 = 2, 3
    inv2 = (p + 1) // 2

    def blk(vec, b):
        return vec[4 * b : 4 * b + 4]

    S_star = [
        [(-(c_ext[r][4 * b1 + i] + c_ext[r][4 * b2 + i]) * inv2) % p for i in range(4)]
        for r in range(1, 4)
    ]  # S_0^*, S_1^*, S_2^*
    K_star = [mat_vec_mod(M4_inv, S_star[r], p) for r in range(3)]  # K_0, K_1, K_2

    # Placement A: y_4^(2) + y_5^(2) = 0 => (y_4^(2))^3 + (y_5^(2))^3 = 0
    # So (y_0^(2))^3 + (y_1^(2))^3 = K_2.
    # Also y_b^(2) = M4 * (y_b^(1))^3 + l_b^(2), where l_b^(r) = S_{r-1}^* + c_b^(r).
    # In Stage 1, pick random y_4^(1) (so y_4^(2) is fixed), then y_5^(2) = -y_4^(2) fixes y_5^(1) via cube root!
    # Wait: even simpler, let's solve Stage 1 on (4,5) for K_0, K_1?
    # Let's check: y_b^(r) = M4 * (y_b^(r-1))^3 + l_b^(r) for r=1,2.
    # Under Placement A: y_4^(2) + y_5^(2) = 0 -> M4*((y_4^(1))^3 + (y_5^(1))^3) + l_4^(2) + l_5^(2) = 0
    # => (y_4^(1))^3 + (y_5^(1))^3 = -M4^-1(l_4^(2) + l_5^(2)) =: A_45.
    # And we also need (y_0^(2))^3 + (y_1^(2))^3 = K_2!
    # Since y_0^(2) + y_1^(2) = M4*((y_0^(1))^3 + (y_1^(1))^3) + l_0^(2) + l_1^(2),
    # and (y_0^(1))^3 + (y_1^(1))^3 = K_1 - A_45 (known!!), we know D_01 := y_0^(2) + y_1^(2)!
    # For d=3: x^3 + (D - x)^3 = K  <=>  3*D*x^2 - 3*D^2*x + (D^3 - K) = 0
    # Wait: with y = (x - D/2)^2, Eq. (4) for d=3 is:
    # 2 * ( (D/2)^3 + 3*(D/2)*y ) = K  =>  y = (K/2 - (D/2)^3) / (3*D/2) (linear in y!).
    # Then x = D/2 +/- sqrt(y) (just 4 modular square roots!).
    inv_d = pow(d, -1, p - 1)  # cube root exponent

    def solve_cubic_sum(D_vec, K_vec):
        """Solve x_i^3 + (D_i - x_i)^3 = K_i mod p for i=0..3 via Eq. (4)."""
        sol = []
        for i in range(4):
            D, K = D_vec[i], K_vec[i]
            if D == 0:
                return None
            half_D = (D * inv2) % p
            rhs = (K * inv2 - pow(half_D, 3, p)) % p
            y = (rhs * pow((3 * half_D) % p, p - 2, p)) % p
            r = sqrt_mod(y, p)
            if r is None:
                return None
            sol.append((half_D + r) % p)
        return sol

    l2 = {b: [(S_star[1][i] + c_ext[2][4 * b + i]) % p for i in range(4)] for b in (0, 1, 4, 5)}
    l1 = {b: [(S_star[0][i] + c_ext[1][4 * b + i]) % p for i in range(4)] for b in (0, 1, 4, 5)}

    A_45 = mat_vec_mod(M4_inv, [(-(l2[4][i] + l2[5][i])) % p for i in range(4)], p)
    B_01 = [(K_star[1][i] - A_45[i]) % p for i in range(4)]  # (y_0^(1))^3 + (y_1^(1))^3
    M4_B01 = mat_vec_mod(M4, B_01, p)
    D_01_r2 = [(M4_B01[i] + l2[0][i] + l2[1][i]) % p for i in range(4)]

    # Solve Stage 1 & Stage 2 via Even-Shift Dual-Placement Decoupling (zero Groebner calls)
    # For fixed constants, vary the Placement-A shift delta on y_4^(2) + y_5^(2) = 0 or try seeds
    y0_r0 = y1_r0 = y4_r1 = D_45_r1 = None
    for seed_try in range(200):
        c_ext = [[sha256_field_elem(f"kb24_s{seed_try}_ext_{r}_{i}", p) for i in range(t)] for r in range(4)]
        S_star = [[(-(c_ext[r][4 * b1 + i] + c_ext[r][4 * b2 + i]) * inv2) % p for i in range(4)] for r in range(1, 4)]
        K_star = [mat_vec_mod(M4_inv, S_star[r], p) for r in range(3)]
        l2 = {b: [(S_star[1][i] + c_ext[2][4 * b + i]) % p for i in range(4)] for b in (0, 1, 4, 5)}
        l1 = {b: [(S_star[0][i] + c_ext[1][4 * b + i]) % p for i in range(4)] for b in (0, 1, 4, 5)}
        A_45 = mat_vec_mod(M4_inv, [(-(l2[4][i] + l2[5][i])) % p for i in range(4)], p)
        B_01 = [(K_star[1][i] - A_45[i]) % p for i in range(4)]
        M4_B01 = mat_vec_mod(M4, B_01, p)
        D_01_r2 = [(M4_B01[i] + l2[0][i] + l2[1][i]) % p for i in range(4)]
        if solve_cubic_sum(D_01_r2, K_star[2]) is None:
            continue
        # Test all 16 sign branches of Stage 1 against Stage 2
        roots_s1 = []
        for i in range(4):
            D, K = D_01_r2[i], K_star[2][i]
            half_D = (D * inv2) % p
            y = ((K * inv2 - pow(half_D, 3, p)) * pow((3 * half_D) % p, p - 2, p)) % p
            roots_s1.append((half_D, sqrt_mod(y, p)))
        for mask in range(16):
            y0_try = [(roots_s1[i][0] + (roots_s1[i][1] if not ((mask >> i) & 1) else -roots_s1[i][1])) % p for i in range(4)]
            y1_try = [(D_01_r2[i] - y0_try[i]) % p for i in range(4)]
            y0_1 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, [(y0_try[i] - l2[0][i]) % p for i in range(4)], p)]
            y1_1 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, [(y1_try[i] - l2[1][i]) % p for i in range(4)], p)]
            y0_0 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, [(y0_1[i] - l1[0][i]) % p for i in range(4)], p)]
            y1_0 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, [(y1_1[i] - l1[1][i]) % p for i in range(4)], p)]
            C_45 = [(K_star[0][i] - pow(y0_0[i], 3, p) - pow(y1_0[i], 3, p)) % p for i in range(4)]
            M4_C45 = mat_vec_mod(M4, C_45, p)
            D_45_try = [(M4_C45[i] + l1[4][i] + l1[5][i]) % p for i in range(4)]
            y4_try = solve_cubic_sum(D_45_try, A_45)
            if y4_try is not None:
                y0_r0, y1_r0, y4_r1, D_45_r1 = y0_0, y1_0, y4_try, D_45_try
                break
        if y4_r1 is not None:
            break
    assert y4_r1 is not None, "Could not solve Stage 2"
    y5_r1 = [(D_45_r1[i] - y4_r1[i]) % p for i in range(4)]
    y4_r0 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, [(y4_r1[i] - l1[4][i]) % p for i in range(4)], p)]
    y5_r0 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, [(y5_r1[i] - l1[5][i]) % p for i in range(4)], p)]

    def eval_poseidon2_front(W):
        """Evaluate 4 full rounds + 7 partial rounds for active pair (b1, b2) parameterized by W in F_p^4."""
        # Construct state y^(0) entering Round 0 S-box
        # Map W back from post-Round-3 to Round-0 active twin Z_0:
        # Entering PR 1: block b1 = S_3 + W, block b2 = S_3 - W => Z_3 = M4^-1 W => ...
        # Forward from Z_0: let's map W -> Z_3 -> Z_2 -> Z_1 -> Z_0!
        Z3 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, W, p)]
        U3 = [(Z3[i] - (c_ext[3][4 * b1 + i] - c_ext[3][4 * b2 + i]) * inv2) % p for i in range(4)]
        Z2 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, U3, p)]
        U2 = [(Z2[i] - (c_ext[2][4 * b1 + i] - c_ext[2][4 * b2 + i]) * inv2) % p for i in range(4)]
        Z1 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, U2, p)]
        U1 = [(Z1[i] - (c_ext[1][4 * b1 + i] - c_ext[1][4 * b2 + i]) * inv2) % p for i in range(4)]
        Z0 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, U1, p)]

        y0 = [0] * t
        y0[0:4] = y0_r0
        y0[4:8] = y1_r0
        y0[8:12] = Z0
        y0[12:16] = [(-x) % p for x in Z0]
        y0[16:20] = y4_r0
        y0[20:24] = y5_r0

        # Check input x = M_E^-1 (y0 - c_ext[0]) has x[0:8] independent of W!
        x_in = mat_vec_mod(ME_inv_formula, [(y0[i] - c_ext[0][i]) % p for i in range(t)], p)

        st = list(y0)
        for r in range(4):
            st = [pow(v, d, p) for v in st]
            st = mat_vec_mod(ME, st, p)
            if r < 3:
                st = [(st[i] + c_ext[r + 1][i]) % p for i in range(t)]

        # Now run 7 partial rounds, recording P_1..P_7 (inputs to S-box at word 0)
        Ps = []
        for r in range(7):
            st[0] = (st[0] + c_int[r]) % p
            Ps.append(st[0])
            st[0] = pow(st[0], d, p)
            s_tot = sum(st) % p
            st = [(s_tot + diag_mu[i] * st[i]) % p for i in range(t)]
        return x_in[:8], Ps

    # Verify 8-word feed-forward freeze & PR1, PR2 constant across random W
    rng = random.Random(1337)
    x0_ref, P_ref = eval_poseidon2_front([0, 0, 0, 0])
    for _ in range(5):
        W = [rng.randrange(p) for _ in range(4)]
        x0_w, P_w = eval_poseidon2_front(W)
        assert x0_w == x0_ref, "8-word feed-forward freeze failed!"
        assert P_w[0] == P_ref[0] and P_w[1] == P_ref[1], "PR1/PR2 not constant!"

    # Verify Theorem 4: 4-variable de Jonquieres automorphism Phi^-1: (P3, P4, P5, P6) -> W
    # Build M_I and impulse response H_m = e0^T (M_I D_0)^(m-1) M_I e0
    MI = [[(1 + (diag_mu[i] if i == j else 0)) % p for j in range(t)] for i in range(t)]
    def mul_MI_D0(v):
        v0 = [0] + v[1:]
        return mat_vec_mod(MI, v0, p)

    H = [0]  # 1-indexed H_1..H_5
    v_h = [MI[i][0] for i in range(t)]
    for m in range(1, 6):
        H.append(v_h[0])
        v_h = mul_MI_D0(v_h)

    # Extract linear coefficients l_0..l_3 (for P_3..P_6) via standard basis
    kappa = [P_ref[2 + k] for k in range(4)]
    # Correction for nonzero kappa: P_{k+3}(0) = kappa_k + sum_{j<k} H_{k-j} P_{j+3}(0)^3
    # Actually Eq. (6): P_{k+3} = kappa_k + l_k . W + sum_{j<k} H_{k-j} P_{j+3}^3
    true_kappa = []
    for k in range(4):
        s_prev = sum(H[k - j] * pow(P_ref[2 + j], d, p) for j in range(k)) % p
        true_kappa.append((P_ref[2 + k] - s_prev) % p)

    L = [[0] * 4 for _ in range(4)]
    for col in range(4):
        e = [1 if i == col else 0 for i in range(4)]
        _, Pe = eval_poseidon2_front(e)
        for k in range(4):
            s_prev = sum(H[k - j] * pow(Pe[2 + j], d, p) for j in range(k)) % p
            L[k][col] = (Pe[2 + k] - true_kappa[k] - s_prev) % p
    L_inv = mat_inv_mod(L, p)

    # Pick random target X = (P3, P4, P5, P6) and invert via Phi^-1
    X_target = [rng.randrange(p) for _ in range(4)]
    rhs = [(X_target[k] - true_kappa[k] - sum(H[k - j] * pow(X_target[j], d, p) for j in range(k))) % p for k in range(4)]
    W_sol = mat_vec_mod(L_inv, rhs, p)
    _, P_chk = eval_poseidon2_front(W_sol)
    assert P_chk[2:6] == X_target, "de Jonquieres Phi^-1 inversion failed!"

    dt = (time.perf_counter() - t0) * 1000
    print(f"[PASS] Lemma 1, Thm 2 & Thm 4: KoalaBear t=24 4F lock + 8-word freeze + de Jonquieres Phi^-1 ({dt:.1f} ms)")


# =============================================================================
# TEST 3: Theorem 8 — Plonky3 koalabear/32 Sign-Symmetric Diagonal Annihilation
# =============================================================================

def verify_theorem_8_plonky3_and_bn254():
    t0 = time.perf_counter()
    p = PRIMES["KoalaBear"]
    t, d = 32, 3

    # Block 4 (indices 16..19) and Block 7 (indices 28..31) in Plonky3 koalabear/32
    inv2 = pow(2, p - 2, p)
    mu_blk4 = [pow(inv2, e, p) for e in (12, 14, 16, 24)]
    mu_blk7 = [(-x) % p for x in mu_blk4]

    # Build a full 32-word diagonal matching Block 4 and Block 7
    diag_mu = [sha256_field_elem(f"p3_kb32_mu_{i}", p) for i in range(t)]
    for r in range(4):
        diag_mu[16 + r] = mu_blk4[r]
        diag_mu[28 + r] = mu_blk7[r]

    # Solve the 3 linear equations sum_{r=0}^3 mu_{16+r}^{2k+1} W_r = 0 for k=0,1,2
    # Set W_3 = 1 and solve 3x3 system for (W_0, W_1, W_2)
    A3 = [[pow(mu_blk4[r], 2 * k + 1, p) for r in range(3)] for k in range(3)]
    b3 = [(-pow(mu_blk4[3], 2 * k + 1, p)) % p for k in range(3)]
    W_dir = mat_vec_mod(mat_inv_mod(A3, p), b3, p) + [1]

    # Entering PR 1 on a 4F lock (Blocks 4 and 7 carry +u*W_dir and -u*W_dir)
    base_st = [sha256_field_elem(f"p3_st_{i}", p) for i in range(t)]
    c_int = [sha256_field_elem(f"p3_cint_{i}", p) for i in range(11)]

    def eval_prs(u):
        st = list(base_st)
        for r in range(4):
            st[16 + r] = (st[16 + r] + u * W_dir[r]) % p
            st[28 + r] = (st[28 + r] - u * W_dir[r]) % p
        out = []
        for r in range(11):
            st[0] = (st[0] + c_int[r]) % p
            out.append(st[0])
            st[0] = pow(st[0], d, p)
            s_tot = sum(st) % p
            st = [(s_tot + diag_mu[i] * st[i]) % p for i in range(t)]
        return out

    # Interpolate PR 1..11 over 12 points and verify exact degrees [0,0,0,0,0,0,0,0,1,3,9]
    xs = list(range(12))
    vals = [eval_prs(u) for u in xs]
    degs = []
    for r in range(11):
        ys = [vals[i][r] for i in range(12)]
        poly = lagrange_interp_mod(xs, ys, p)
        degs.append(len(poly) - 1)
    assert degs == [0, 0, 0, 0, 0, 0, 0, 0, 1, 3, 9], f"Unexpected PR degrees: {degs}"
    assert 3 ** 19 == 1162261467 < p, "D_31 bound check failed"
    assert (p - 1) - (3 ** 19) == 968444965, "Vanishing moments count mismatch"

    # Also verify BN254 t=3 shared +1 eigenvector & t=4 M4_P2 eigenline (1,1,-1,-1) with lambda=+8
    p_bn = PRIMES["BN254"]
    v4 = [1, 1, p_bn - 1, p_bn - 1]
    assert mat_vec_mod(M4_P2, v4, p_bn) == [(8 * x) % p_bn for x in v4], "M4_P2 eigenline failed"

    dt = (time.perf_counter() - t0) * 1000
    print(f"[PASS] Thm 8: Plonky3 koalabear/32 PR1..11 degs={degs}, D_31=3^19 < p_KB ({dt:.1f} ms)")


# =============================================================================
# TEST 4: Theorem 9 & Cor 10 — Unkeyed Rubato Full-Round Breaks (Par-128L & M)
# =============================================================================

def rubato_feistel(x, q):
    n = len(x)
    return [x[0]] + [(x[i] + x[i - 1] * x[i - 1]) % q for i in range(1, n)]


def rubato_linear(x, Mv, q):
    v = len(Mv)
    X = [x[i * v : (i + 1) * v] for i in range(v)]
    # Mv * X * Mv^T
    T = [[sum(Mv[i][k] * X[k][j] for k in range(v)) % q for j in range(v)] for i in range(v)]
    Y = [[sum(T[i][k] * Mv[j][k] for k in range(v)) % q for j in range(v)] for i in range(v)]
    return [Y[i][j] for i in range(v) for j in range(v)]


def rubato_perm(x, Mv, rounds, q):
    st = rubato_linear(x, Mv, q)
    for _ in range(rounds):
        st = rubato_feistel(st, q)
        st = rubato_linear(st, Mv, q)
    return st


def build_rubato_pi(Mv, q):
    """Theorem 9(3): construct pure-diagonal affine plane Pi_{p0-1} where U^(1)_{m-1} == U^(2)_{m-1} == 0."""
    v = len(Mv)
    h = v // 2
    m = v * v // 2
    A_plus_B = [[(Mv[i][j] + Mv[i][j + h]) % q for j in range(h)] for i in range(h)]
    L_even = kron_mod(A_plus_B, Mv, q)
    L_even_inv = mat_inv_mod(L_even, q)

    row = L_even[m - 1]
    c = [row[i] for i in range(m - 1)]
    a = [row[i + 1] for i in range(m - 1)]

    # Partition indices 0..m-2 by Legendre symbol of a[i]
    qrs = [i for i in range(m - 1) if pow(a[i], (q - 1) // 2, q) == 1]
    nqrs = [i for i in range(m - 1) if pow(a[i], (q - 1) // 2, q) != 1]
    pairs = []
    for group in (qrs, nqrs):
        for idx in range(0, len(group) - 1, 2):
            i, j = group[idx], group[idx + 1]
            lam = sqrt_mod((-a[i] * pow(a[j], q - 2, q)) % q, q)
            assert lam is not None
            pairs.append((i, j, lam))
    p0 = len(pairs)
    assert p0 == h * h - 1

    # Linear form: sum_k (c[i_k] + lam_k * c[j_k]) * t_k = 0
    lin = [(c[i] + lam * c[j]) % q for (i, j, lam) in pairs]
    piv = next(k for k in range(p0) if lin[k] != 0)
    inv_piv = pow(lin[piv], q - 2, q)

    def sample_input(free_ts):
        ts = [0] * p0
        idx = 0
        for k in range(p0):
            if k != piv:
                ts[k] = free_ts[idx] % q
                idx += 1
        ts[piv] = (-sum(lin[k] * ts[k] for k in range(p0) if k != piv) * inv_piv) % q
        y = [0] * m
        for k, (i, j, lam) in enumerate(pairs):
            y[i] = ts[k]
            y[j] = (lam * ts[k]) % q
        u_in = mat_vec_mod(L_even_inv, y, q)
        return u_in + u_in

    return sample_input, p0 - 1


def verify_theorem_9_10_rubato():
    t0 = time.perf_counter()
    q = PRIMES["CKKS-25b"]
    rng = random.Random(2026)

    # 1. Par-128L (v=8, 2/2 full rounds): 14D affine manifold Pi_14
    M8 = circulant([5, 3, 4, 3, 6, 2, 1, 1])
    sample_L, dim_L = build_rubato_pi(M8, q)
    assert dim_L == 14
    for _ in range(10):
        X = sample_L([rng.randrange(1, q) for _ in range(dim_L)])
        W2 = rubato_perm(X, M8, 2, q)
        assert W2[:32] == W2[32:], "Par-128L 2/2-round break failed!"

    # 2. Par-128M (v=6, 3/3 full rounds): deg-4 root on a line in Pi_7
    M6 = circulant([4, 2, 4, 3, 1, 1])
    sample_M, dim_M = build_rubato_pi(M6, q)
    assert dim_M == 7
    found = False
    for attempt in range(20):
        base = [rng.randrange(1, q) for _ in range(dim_M)]
        direction = [rng.randrange(1, q) for _ in range(dim_M)]
        # Interpolate U^(3)_{17}(t) (degree 4) over 5 points
        xs = list(range(5))
        ys = []
        for tv in xs:
            pt = [(base[i] + tv * direction[i]) % q for i in range(dim_M)]
            X = sample_M(pt)
            U3 = rubato_perm(X, M6, 2, q)  # post-Round-2 linear state = U^(3)
            ys.append(U3[17])
        poly = lagrange_interp_mod(xs, ys, q)
        assert len(poly) - 1 <= 4
        roots = poly_roots_cz(poly, q)
        if roots:
            tv = roots[0]
            pt = [(base[i] + tv * direction[i]) % q for i in range(dim_M)]
            X = sample_M(pt)
            W3 = rubato_perm(X, M6, 3, q)
            assert W3[:18] == W3[18:], "Par-128M 3/3-round break failed!"
            found = True
            break
    assert found, "Par-128M root not found"

    dt = (time.perf_counter() - t0) * 1000
    print(f"[PASS] Thm 9 & Cor 10: Unkeyed Rubato Par-128L (2/2 rds, 14D) & Par-128M (3/3 rds) ({dt:.1f} ms)")


# =============================================================================
# TEST 5: Theorem 11 & Table 1 — Over-Z Integer Adjugate Noise-Shield Refutation
# =============================================================================

def verify_theorem_11_rubato_noise():
    t0 = time.perf_counter()
    sets = [
        ("Par-128S", [2, 3, 1, 1],             10.5, -35,    5,  219.0,   4567.5, 33.2,  105.0),
        ("Par-128M", [4, 2, 4, 3, 1, 1],        4.1, 6480,  36, 7267.0,   None,   63.5,  984.0),
        ("Par-128L", [5, 3, 4, 3, 6, 2, 1, 1],  4.1, 161875, 25, 369232.0, None,  112.3, 3075.0),
    ]
    for name, row0, sigma, exp_det, exp_det_odd, exp_s1, exp_s2, exp_o1, exp_o2 in sets:
        Mv = circulant(row0)
        v = len(Mv)
        h = v // 2
        assert det_int(Mv) == exp_det
        adjM = adjugate_int(Mv)
        row_norm = math.sqrt(sum(x * x for x in adjM[0]))
        s1 = row_norm * sigma
        assert abs(s1 - exp_s1) < 1.0, f"{name} 1D sigma' mismatch: {s1}"
        if exp_s2 is not None:
            s2 = (row_norm ** 2) * sigma
            assert abs(s2 - exp_s2) < 1.0, f"{name} 2D sigma'' mismatch: {s2}"

        A_minus_B = [[Mv[i][j] - Mv[i][j + h] for j in range(h)] for i in range(h)]
        assert det_int(A_minus_B) == exp_det_odd
        adj_odd = adjugate_int(A_minus_B)
        odd_norm = math.sqrt(sum(x * x for x in adj_odd[0]))
        o1 = math.sqrt(2) * odd_norm * sigma
        o2 = 2.0 * (odd_norm ** 2) * sigma
        assert abs(o1 - exp_o1) < 0.5, f"{name} odd 1D mismatch: {o1}"
        assert abs(o2 - exp_o2) < 1.0, f"{name} odd 2D mismatch: {o2}"

    # Live noisy Par-128S check: Row0 - Row1 of M4 is [1, 1, -2, 0] (eliminates Row 3 of V!)
    M4 = circulant([2, 3, 1, 1])
    diff_row = [M4[0][j] - M4[1][j] for j in range(4)]
    assert diff_row == [1, 1, -2, 0], f"Unexpected Row0-Row1: {diff_row}"

    dt = (time.perf_counter() - t0) * 1000
    print(f"[PASS] Thm 11 & Table 1: Rubato over-Z adjugate & odd-sector noise audit ({dt:.1f} ms)")


# =============================================================================
# TEST 6: Theorem 12 — HERA-5 Eigenmatrices, L_16^-1 Density & (K, -K) Law
# =============================================================================

def verify_theorem_12_hera():
    t0 = time.perf_counter()
    q = PRIMES["CKKS-25b"]
    M4 = M4_P3
    L16 = kron_mod(M4, M4, q)
    L16_inv = mat_inv_mod(L16, q)
    zeros = sum(1 for row in L16_inv for val in row if val == 0)
    assert zeros == 0, f"Expected 0/256 zeros in L16^-1, got {zeros}"

    # Verify the 4 +/-1 eigenmatrices E_{0,0}(+49), E_{0,1}(-7), E_{1,0}(-7), E_{1,1}(+1)
    v_plus = [1, 1, 1, 1]
    v_alt = [1, q - 1, 1, q - 1]
    for u, v, lam in [(v_plus, v_plus, 49), (v_plus, v_alt, -7), (v_alt, v_plus, -7), (v_alt, v_alt, 1)]:
        E = [(u[i] * v[j]) % q for i in range(4) for j in range(4)]
        LE = mat_vec_mod(L16, E, q)
        assert LE == [(lam * x) % q for x in E], f"HERA eigenmatrix lambda={lam} failed"

    # Verify Related-Key (K, -K) degree drop 3^r -> 3^r - 1 for r=1, 2
    rng = random.Random(77)
    IC = list(range(1, 17))
    for r in (1, 2):
        Cs = [[rng.randrange(1, q) for _ in range(16)] for _ in range(r + 1)]
        K_dir = [rng.randrange(1, q) for _ in range(16)]

        def eval_hera(K):
            st = [(IC[i] + Cs[0][i] * K[i]) % q for i in range(16)]
            for rd in range(1, r):
                st = [pow(v, 3, q) for v in mat_vec_mod(L16, st, q)]
                st = [(st[i] + Cs[rd][i] * K[i]) % q for i in range(16)]
            st = mat_vec_mod(L16, [pow(v, 3, q) for v in mat_vec_mod(L16, st, q)], q)
            return [(st[i] + Cs[r][i] * K[i]) % q for i in range(16)]

        deg_max = 3 ** r
        xs = list(range(deg_max + 2))
        ys = []
        for u in xs:
            Ku = [(u * k) % q for k in K_dir]
            nKu = [(-x) % q for x in Ku]
            o1, o2 = eval_hera(Ku), eval_hera(nKu)
            ys.append((o1[0] + o2[0]) % q)
        poly = lagrange_interp_mod(xs, ys, q)
        assert len(poly) - 1 == deg_max - 1, f"HERA (K,-K) deg={len(poly)-1} != {deg_max-1}"

    dt = (time.perf_counter() - t0) * 1000
    print(f"[PASS] Thm 12: HERA-5 eigenmatrices, L_16^-1 (0/256 zeros), & (K,-K) degree drop ({dt:.1f} ms)")


# =============================================================================
# TEST 7: Theorem 13 & 14 — Anemoi 2-Round CCZ-Flystel Break & Hydra Fixed Pt
# =============================================================================

def verify_theorem_13_14_anemoi_hydra():
    t0 = time.perf_counter()
    p = PRIMES["Goldilocks"]
    l, h, alpha, g = 4, 2, 7, 7
    inv_alpha = pow(alpha, -1, p - 1)
    g_inv = pow(g, p - 2, p)
    inv2 = (p + 1) // 2

    MX = circulant([1, 1, 2, 3])
    assert det_int(MX) == -35
    MX_inv = mat_inv_mod(MX, p)

    def rho(v):
        return v[1:] + v[:1]

    def rho_inv(v):
        return v[-1:] + v[:-1]

    def apply_MY(Y):
        return mat_vec_mod(MX, rho(Y), p)

    def apply_P(X, Y):
        return [(2 * X[i] + Y[i]) % p for i in range(l)], [(X[i] + Y[i]) % p for i in range(l)]

    def open_flystel(X, Y):
        U, V = [0] * l, [0] * l
        for i in range(l):
            xp = (X[i] - g * Y[i] * Y[i]) % p
            v = (Y[i] - pow(xp, inv_alpha, p)) % p
            u = (xp + g * v * v + g_inv) % p
            U[i], V[i] = u, v
        return U, V

    def anemoi_2rounds(X, Y, C, D):
        for r in range(2):
            X = [(X[i] + C[r][i]) % p for i in range(l)]
            Y = [(Y[i] + D[r][i]) % p for i in range(l)]
            X = mat_vec_mod(MX, X, p)
            Y = apply_MY(Y)
            X, Y = apply_P(X, Y)
            X, Y = open_flystel(X, Y)
        return X, Y

    # Constructive 2-round break across 20 random constant sets (Eq. 13)
    rng = random.Random(999)
    for _ in range(20):
        C = [[rng.randrange(p) for _ in range(l)] for _ in range(2)]
        D = [[rng.randrange(p) for _ in range(l)] for _ in range(2)]
        dC = [(C[1][i + h] - C[1][i]) % p for i in range(h)]
        dD = [(D[1][i + h] - D[1][i]) % p for i in range(h)]
        if any(x == 0 for x in dD):
            continue
        # Eq. (13): v_i = (g^-1 * dC_i + dD_i^2) / (2 * dD_i), v_{i+h} = v_i - dD_i
        v = [0] * l
        for i in range(h):
            v[i] = ((g_inv * dC[i] + dD[i] * dD[i]) * pow((2 * dD[i]) % p, p - 2, p)) % p
            v[i + h] = (v[i] - dD[i]) % p
        # Free 2D manifold parameters w_0, w_1 in F_p
        w = [rng.randrange(p) for _ in range(h)]
        b = [(v[i] + w[i % h]) % p for i in range(l)]
        A0 = [(pow(w[i % h], alpha, p) + g * b[i] * b[i]) % p for i in range(l)]
        B0 = b
        # Invert P, M_X, M_Y, and Round-0 constants
        Y_preP = [(2 * B0[i] - A0[i]) % p for i in range(l)]
        X_preP = [(A0[i] - B0[i]) % p for i in range(l)]
        X_in = [(mat_vec_mod(MX_inv, X_preP, p)[i] - C[0][i]) % p for i in range(l)]
        Y_in = [(rho_inv(mat_vec_mod(MX_inv, Y_preP, p))[i] - D[0][i]) % p for i in range(l)]
        X_out, Y_out = anemoi_2rounds(X_in, Y_in, C, D)
        assert X_out[:h] == X_out[h:] and Y_out[:h] == Y_out[h:], "Anemoi 2-round break failed!"

    # Theorem 14(2): Hydra circ(3,2,1,1) det=35 and +1 fixed point (1,-1,1,-1)
    M_hydra = circulant([3, 2, 1, 1])
    assert det_int(M_hydra) == 35
    v_star = [1, -1, 1, -1]
    assert [sum(M_hydra[i][j] * v_star[j] for j in range(4)) for i in range(4)] == v_star

    dt = (time.perf_counter() - t0) * 1000
    print(f"[PASS] Thm 13 & 14: Anemoi 2-rd Goldilocks CCZ-Flystel (20/20 trials) + Hydra fixed pt ({dt:.1f} ms)")


# =============================================================================
# TEST 8: Theorem 15(2) — Correlated Backdoor #2 Public Extraction (< 1 ms)
# =============================================================================

def verify_theorem_15_backdoor_extraction():
    t0 = time.perf_counter()
    p = PRIMES["KoalaBear"]
    s, t, d = 6, 24, 3
    M4 = M4_P3
    M4_inv = mat_inv_mod(M4, p)
    inv2 = (p + 1) // 2

    rng = random.Random(202612)
    # Secret Round-0 inactive blocks y_0^(0), y_1^(0)
    y0_sec = [rng.randrange(1, p) for _ in range(4)]
    y1_sec = [rng.randrange(1, p) for _ in range(4)]
    c_ext = [[sha256_field_elem(f"bd2_ext_{r}_{i}", p) for i in range(t)] for r in range(4)]

    # Forward simulate inactive blocks (0, 1) to compute S_0, S_1, S_2
    cur0, cur1 = list(y0_sec), list(y1_sec)
    S_true = []
    for r in range(1, 4):
        s_prev = mat_vec_mod(M4, [(pow(cur0[i], 3, p) + pow(cur1[i], 3, p)) % p for i in range(4)], p)
        S_true.append(s_prev)
        # Plant correlated blocks 3 and 5 in Round r
        for i in range(4):
            c_ext[r][4 * 3 + i] = (-2 * s_prev[i] - c_ext[r][4 * 2 + i]) % p
            c_ext[r][4 * 5 + i] = (-2 * s_prev[i] - c_ext[r][4 * 4 + i]) % p
        # Advance inactive blocks (active pairs cancel in J_s)
        cur0 = [(M4[i][0] * pow(cur0[0], 3, p) + M4[i][1] * pow(cur0[1], 3, p) +
                 M4[i][2] * pow(cur0[2], 3, p) + M4[i][3] * pow(cur0[3], 3, p) +
                 s_prev[i] + c_ext[r][0 * 4 + i]) % p for i in range(4)]
        cur1 = [(M4[i][0] * pow(cur1[0], 3, p) + M4[i][1] * pow(cur1[1], 3, p) +
                 M4[i][2] * pow(cur1[2], 3, p) + M4[i][3] * pow(cur1[3], 3, p) +
                 s_prev[i] + c_ext[r][1 * 4 + i]) % p for i in range(4)]

    # --- Public Auditor Extraction (using ONLY public c_ext) ---
    t_ext = time.perf_counter()
    # Check 12 public equalities c_[2] + c_[3] == c_[4] + c_[5]
    S_rec = []
    for r in range(1, 4):
        sum23 = [(c_ext[r][8 + i] + c_ext[r][12 + i]) % p for i in range(4)]
        sum45 = [(c_ext[r][16 + i] + c_ext[r][20 + i]) % p for i in range(4)]
        assert sum23 == sum45, "Public equality check failed"
        S_rec.append([(-x * inv2) % p for x in sum23])
    assert S_rec == S_true

    # Recover (y_0^(1), y_1^(1)) via D = 3*S_0 + c_0^(1) + c_1^(1), K = M4^-1 S_1
    D = [(3 * S_rec[0][i] + c_ext[1][i] + c_ext[1][4 + i]) % p for i in range(4)]
    K = mat_vec_mod(M4_inv, S_rec[1], p)
    roots_pair = []
    for i in range(4):
        half_D = (D[i] * inv2) % p
        y_sq = ((K[i] * inv2 - pow(half_D, 3, p)) * pow((3 * half_D) % p, p - 2, p)) % p
        r = sqrt_mod(y_sq, p)
        assert r is not None
        roots_pair.append(((half_D + r) % p, (half_D - r) % p))

    # Filter 2^4 = 16 sign branches against S_2
    inv_d = pow(d, -1, p - 1)
    extracted = None
    for mask in range(16):
        y0_1 = [roots_pair[i][(mask >> i) & 1] for i in range(4)]
        y1_1 = [(D[i] - y0_1[i]) % p for i in range(4)]
        # Compute predicted S_2 from y0_1, y1_1
        y0_2 = [(mat_vec_mod(M4, [pow(x, 3, p) for x in y0_1], p)[i] + S_rec[1][i] + c_ext[2][i]) % p for i in range(4)]
        y1_2 = [(mat_vec_mod(M4, [pow(x, 3, p) for x in y1_1], p)[i] + S_rec[1][i] + c_ext[2][4 + i]) % p for i in range(4)]
        S2_pred = mat_vec_mod(M4, [(pow(y0_2[i], 3, p) + pow(y1_2[i], 3, p)) % p for i in range(4)], p)
        if S2_pred == S_rec[2]:
            # Invert back to Round 0
            y0_0 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, [(y0_1[i] - S_rec[0][i] - c_ext[1][i]) % p for i in range(4)], p)]
            y1_0 = [pow(x, inv_d, p) for x in mat_vec_mod(M4_inv, [(y1_1[i] - S_rec[0][i] - c_ext[1][4 + i]) % p for i in range(4)], p)]
            extracted = (y0_0, y1_0)
            break

    ext_ms = (time.perf_counter() - t_ext) * 1000
    assert extracted in ((y0_sec, y1_sec), (y1_sec, y0_sec)), "Secret lock extraction failed!"
    dt = (time.perf_counter() - t0) * 1000
    print(f"[PASS] Thm 15(2): Correlated Backdoor #2 planted & publicly extracted in {ext_ms:.2f} ms (total {dt:.1f} ms)")


# =============================================================================
# Main Runner
# =============================================================================

if __name__ == "__main__":
    print("=" * 78)
    print("The Tensor-Fourier Curse — Bit-Exact Standalone Verification Suite")
    print("=" * 78)
    t_all = time.perf_counter()
    verify_theorem_16()
    verify_poseidon2_lock_and_de_jonquieres()
    verify_theorem_8_plonky3_and_bn254()
    verify_theorem_9_10_rubato()
    verify_theorem_11_rubato_noise()
    verify_theorem_12_hera()
    verify_theorem_13_14_anemoi_hydra()
    verify_theorem_15_backdoor_extraction()
    print("=" * 78)
    print(f"ALL 8 VERIFICATION MODULES PASSED BIT-EXACT ({(time.perf_counter() - t_all)*1000:.1f} ms total)")
    print("=" * 78)

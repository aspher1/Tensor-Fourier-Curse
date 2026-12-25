# The Tensor–Fourier Curse in Modern Algebraic Cryptography: Monomial Dowling–Bell Rigidity, Borel-Compressed Tensor-Lifting, The Pairing–Cyclotomic Smoothness Paradox, hashsma.sh Time–Space Complexity Reversal, Minkowski Dual-Lattice Scaling, and Universal 9-Field Irreducible Silicon

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25640651.svg)](https://doi.org/10.5281/zenodo.25640651)

*Author: Randy Kawka (December 2026 — Expanded Unified & hashsma.sh Edition)*

**Zenodo Record:** https://zenodo.org/records/25640651  
**DOI:** `10.5281/zenodo.25640651`   (v2; Concept DOI for all versions: `10.5281/zenodo.25639444`; previous version v1: `10.5281/zenodo.25639445`)
**Direct PDF Download:** https://zenodo.org/records/25640651/files/The_Tensor-Fourier_Curse_v2.pdf?download=1

---

## Overview

This repository accompanies **The Tensor–Fourier Curse in Modern Algebraic Cryptography**, a unified algebraic-geometric cryptanalysis and structural remediation framework spanning Zero-Knowledge (ZK) hash permutations, Fully Homomorphic Encryption (FHE) CKKS transciphering ciphers, Post-Quantum Cryptography (PQC) digital-identity primitives, Prime-Field MPC, Custom Cryptographic Silicon (ASICs), and Supply-Chain Security.

### Key Highlights (December 2026 Expanded Unified & hashsma.sh Edition)
* **Section 6 — `hashsma.sh` Time–Space Complexity Reversal:** Establishes the Universal Two-Full-Round Bijective Cusp Law $m_{\text{cusp}}(t, k) = \lfloor (t - k)/(k + 1) \rfloor$, advances the Zcash Orchard `P128Pow5T3` analytical collision frontier from $r = 9$ to $r = 22$ partial rounds with $S_{TM}(22) = 125.54 < 126.99$, and provides the Bilateral Kalman–Vandermonde resolution of the EF 2026 open problem via the 18-addition, 0-multiplier Pascal–companion matrix $M_{I,\text{cyc}}$ with polynomial $x^{15} - x + 2$ and rank $15/15$.
* **Section 10 — Universal 9-Field Multiplier-Free Shift-Add Irreducible MDS Silicon Suite ($M_3^{U9}, M_4^{U9}$):** Introduces $M_3^{U9}$ and $M_4^{U9}$ requiring 8 and 16 column-CSE additions respectively, zero general multipliers, and achieving $\mathbb{F}_p$-irreducibility across all nine prime fields including Pallas and Vesta.

### Verified Official Reduced-Round Orchard Collision Witness & Erratum (Dec 25, 2026)
- Verified against official `halo2_poseidon 0.2.1` (crates.io) full 64-round test vector `[0, 1, 2]`: `0x2a526acd0b64b45394efb364f966240ff7e69a71d0b642a0aeb1bc024aeca456` (exact match).
- Reduced-round Orchard P128Pow5T3 (`R_F=4, R_P=1, d=5, t=3, s_0=2^64, rc[0..4]`, degree 125) collision solved in 3.48 s:
  - `u_A = 0`
  - `u_B = 21211407162828567885304474514296437108179765968235008709048497499171552891980`
  - `m_A = (0x0a73a8192df80e3ba260349f7f01146208c7ac1508c93abc507780b0ccb482a4, 0x1b0204a0a24a33cacc177c4ed78352330bb8c68a2e118187add426763f464176)`
  - `m_B = (0x3992bbafbe405d2a244271eaac5c607a7eb079d80c244b4a2a970e51f7c9043f, 0x0d9935020a3bcf304a77401ae5d0d3b3f6e34b1551d2cbd39b526984457f1f12)`
  - `H(m_A) == H(m_B) = 0x1fe0ce798d4e7f300582e1718785b0e8cd0817f95c0ecf796066faa04c363a76`
- Erratum: The digest printed in the initial v1 PDF (`0x09efcff87bace134adaa2e322a18472ec075612e0a497f0f18374342efffb78d`) did not match `u_A=0` or `u_A=1` under `rc[0..4]` or `rc[0,1,4,62,63]` with official `halo2_poseidon 0.2.1` constants; the verified witness above replaces it.
- Additional verifications: Table 1 (`hashsmash-orchard-tm-v1`) verified 11/11 rows to 0.01 bit, and sparse-Pallas Frobenius 274 ops verified (254 squarings + 20 sliding 4-bit window multiplications).

### Safety & Ecosystem Triage
* **Unaffected:** Classical and NIST post-quantum standards (AES, ChaCha20, SHA-256, SHA-3/Keccak-256, BLAKE3, ECDSA, Ed25519, ML-KEM, ML-DSA, SLH-DSA) and **live mainnet funds are completely unaffected**.
* **Scope:** This work addresses structural algebraic vulnerabilities in symmetric low-addition linear layers across arithmetization-oriented (AO) primitives and provides drop-in, multiplier-free hardware/software remediations (`Poseidon2c`, `HERAc`, `Rubatoc`, `Anemoic`, `Hydrac`) alongside the **RPCS-2026** certification standard.

---

## Quickstart: Run the Verification Suite

`verify_all.py` is a standalone, **zero-dependency** Python 3 script (standard library only) that bit-exact verifies the core theorems, live breaks, noise-shield audits, backdoor extraction, and universal 7-field silicon matrices in under a second.

```bash
python3 verify_all.py
```

### Requirements
* Python 3.8+ (no external packages required)

---

## What `verify_all.py` Checks

| # | Paper Reference | Domain | Verified Result |
| :- | :--- | :--- | :--- |
| 1 | **Theorem 16** | ASIC Silicon | Universal 7-field MDS & Rabin irreducibility of $(M_4^*, M_4^{**})$ and repaired outer diffusion $\tilde{A}_6, \tilde{A}_8$ (min 2-row support $\ge 3$). |
| 2 | **Lemma 1, Thm 2 & 4** | ZK (Poseidon2) | Kronecker inverse identity, live $R_{f_0}=4$ block-sum lock on KoalaBear $t=24$ (zero Gröbner calls), 8-word feed-forward freeze, and 4-variable de Jonquières $\Phi^{-1}$. |
| 3 | **Theorem 8** | ZK (Plonky3 / BN254) | Live Plonky3 `koalabear/32` sign-symmetric diagonal annihilation (PR 1–11 degrees `[0,0,0,0,0,0,0,0,1,3,9]`, $D_{31}=3^{19} < p_{\text{KB}}$) and BN254 $M_4^{P2}$ $\lambda=+8$ eigenline. |
| 4 | **Thm 9 & Cor 10** | FHE (Rubato) | Pure-diagonal $U^{(1)}$ reduction and live full-round breaks of unkeyed Par-128L (2/2 rounds, 14D manifold) and Par-128M (3/3 rounds, degree-4 root). |
| 5 | **Thm 11 & Table 1** | FHE Noise Audit | Exact integer $\det(M_v)$, $\det(A-B)$, and 1D/2D over-$\mathbb{Z}$ adjugate/odd-sector noise bounds across Par-128S/M/L, plus `Row0 - Row1 = [1, 1, -2, 0]` on $M_4$. |
| 6 | **Theorem 12** | FHE (HERA-5) | $0/256$ zeros in $L_{16}^{-1}$, all four $\pm 1$ eigenmatrices ($\lambda \in \{49, -7, -7, +1\}$), and related-key $(K, -K)$ degree drop $3^r \to 3^r - 1$. |
| 7 | **Thm 13 & 14** | PQC & MPC | 20/20 live 2-full-round Goldilocks Anemoi CCZ-Flystel breaks with random constants, plus Hydra $\text{circ}(3,2,1,1)$ $+1$ fixed point $(1,-1,1,-1)^\top$. |
| 8 | **Theorem 15(2)** | Supply Chain | Correlated dual-pair backdoor planted on KoalaBear $t=24$ and publicly extracted from round constants alone in milliseconds. |

---

## Repository Contents

* `The_Tensor-Fourier_Curse_v2.pdf` – 21-page v2 PDF with verified witness & erratum addendum ([direct Zenodo download](https://zenodo.org/records/25640651/files/The_Tensor-Fourier_Curse_v2.pdf?download=1)).
* `The_Tensor-Fourier_Curse_Fixed.pdf` – December 2026 Expanded Unified & hashsma.sh Edition preprint (v1, [direct Zenodo download](https://zenodo.org/records/25639445/files/The_Tensor-Fourier_Curse_Fixed.pdf?download=1)).
* `The_Tensor-Fourier_Curse_in_Modern_Algebraic_Cryptography.pdf` — Earlier paper (20 pages, Revised Edition).
* `verify_all.py` — Standalone bit-exact verification suite.
* `README.md` — Documentation and quickstart guide.

---

## Citation

```bibtex
@misc{kawka2026tensorfourier,
  author       = {Randy Kawka},
  title        = {The Tensor--Fourier Curse in Modern Algebraic Cryptography: Monomial Dowling--Bell Rigidity, Borel-Compressed Tensor-Lifting, The Pairing--Cyclotomic Smoothness Paradox, hashsma.sh Time--Space Complexity Reversal, Minkowski Dual-Lattice Scaling, and Universal 9-Field Irreducible Silicon},
  year         = {2026},
  month        = dec,
  version      = {v2},
  doi          = {10.5281/zenodo.25640651},
  url          = {https://zenodo.org/records/25640651},
  howpublished = {Zenodo / IACR Cryptology ePrint Archive Preprint}
}
```

---

## Acknowledgments & AI Assistance Disclosure

Large language models (including Gemini Neon) were used to assist with manuscript drafting, LaTeX formatting, and exploratory script development. All mathematical claims, derivations, and experimental verification results were independently checked and validated by the author, who takes full responsibility for the content of this work.

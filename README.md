# The Tensor–Fourier Curse in Modern Algebraic Cryptography

**Full-External-Round Collapse, Adjugate Noise-Shield Failure, Planted Trapdoors, and Universal 7-Field Irreducible Silicon**

*Author: Randy Kawka (December 2026 — Revised Edition)*

---

## Overview

This repository accompanies **The Tensor–Fourier Curse in Modern Algebraic Cryptography**, a unified algebraic-geometric cryptanalysis and structural remediation framework spanning Zero-Knowledge (ZK) hash permutations, Fully Homomorphic Encryption (FHE) CKKS transciphering ciphers, Post-Quantum Cryptography (PQC) digital-identity primitives, Prime-Field MPC, Custom Cryptographic Silicon (ASICs), and Supply-Chain Security.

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

* `The_Tensor-Fourier_Curse_in_Modern_Algebraic_Cryptography.pdf` — Full paper (20 pages, Revised Edition).
* `verify_all.py` — Standalone bit-exact verification suite.
* `README.md` — Documentation and quickstart guide.

---

## Citation

```bibtex
@misc{kawka2026tensorfourier,
  author       = {Randy Kawka},
  title        = {The Tensor--Fourier Curse in Modern Algebraic Cryptography: Full-External-Round Collapse, Adjugate Noise-Shield Failure, Planted Trapdoors, and Universal 7-Field Irreducible Silicon},
  year         = {2026},
  month        = dec,
  howpublished = {IACR Cryptology ePrint Archive / Preprint}
}
```

---

## Acknowledgments & AI Assistance Disclosure

Large language models (including Gemini Neon) were used to assist with manuscript drafting, LaTeX formatting, and exploratory script development. All mathematical claims, derivations, and experimental verification results were independently checked and validated by the author, who takes full responsibility for the content of this work.
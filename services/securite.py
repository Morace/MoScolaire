"""Primitives de sécurité : hachage scrypt, vérification, génération de codes.

Format de stockage : 'scrypt$<sel_hex>$<hash_hex>'.
Aucune dépendance à la base, au domaine ou à l'UI.
"""
from __future__ import annotations

import hashlib
import secrets

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
SEL_LEN = 16
PREFIX = "scrypt"

# Alphabet sans caractères ambigus (I, O, 0, 1)
ALPHABET_CODE = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def hacher_secret(secret: str) -> str:
    """Hache un secret avec scrypt + sel aléatoire."""
    sel = secrets.token_bytes(SEL_LEN)
    derive = hashlib.scrypt(
        secret.encode("utf-8"),
        salt=sel,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    return f"{PREFIX}${sel.hex()}${derive.hex()}"


def verifier_secret(secret: str, hash_stocke: str) -> bool:
    """Vérifie un secret contre un hash stocké. False sur tout format invalide."""
    try:
        prefixe, sel_hex, hash_hex = hash_stocke.split("$")
    except ValueError:
        return False
    if prefixe != PREFIX:
        return False
    try:
        sel = bytes.fromhex(sel_hex)
        attendu = bytes.fromhex(hash_hex)
    except ValueError:
        return False
    calcule = hashlib.scrypt(
        secret.encode("utf-8"),
        salt=sel,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=len(attendu),
    )
    return secrets.compare_digest(calcule, attendu)


def generer_code_recuperation(groupes: int = 4, taille: int = 4) -> str:
    """Génère un code lisible du type 'ABCD-EFGH-IJKL-MNOP'."""
    blocs = [
        "".join(secrets.choice(ALPHABET_CODE) for _ in range(taille))
        for _ in range(groupes)
    ]
    return "-".join(blocs)


def normaliser_code(code: str) -> str:
    """Supprime espaces et tirets, passe en majuscules."""
    return code.strip().upper().replace(" ", "").replace("-", "")

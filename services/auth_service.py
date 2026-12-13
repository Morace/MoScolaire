"""Service d'authentification : compte unique, mot de passe, récupération."""
from __future__ import annotations

import sqlite3

from repositories.parametre_repository import ParametreRepository
from repositories.utilisateur_repository import Utilisateur, UtilisateurRepository
from services import securite

LONGUEUR_MIN_MOT_DE_PASSE = 6


class AuthErreur(Exception):
    """Erreur fonctionnelle renvoyée aux appels UI."""


class AuthService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.user_repo = UtilisateurRepository(conn)
        self.param_repo = ParametreRepository(conn)

    def necessite_premiere_ouverture(self) -> bool:
        return not self.user_repo.existe()

    def obtenir_utilisateur(self) -> Utilisateur | None:
        return self.user_repo.obtenir()

    def creer_compte(self, nom_utilisateur: str, mot_de_passe: str) -> tuple[Utilisateur, str]:
        nom_utilisateur = nom_utilisateur.strip()
        if not nom_utilisateur:
            raise AuthErreur("Le nom d'utilisateur est obligatoire.")
        if len(mot_de_passe) < LONGUEUR_MIN_MOT_DE_PASSE:
            raise AuthErreur(f"Le mot de passe doit faire au moins {LONGUEUR_MIN_MOT_DE_PASSE} caractères.")
        if self.user_repo.existe():
            raise AuthErreur("Un compte existe déjà.")

        hash_mdp = securite.hacher_secret(mot_de_passe)
        code_clair = securite.generer_code_recuperation()
        hash_code = securite.hacher_secret(securite.normaliser_code(code_clair))
        user = self.user_repo.creer(nom_utilisateur, hash_mdp, hash_code)
        return user, code_clair

    def verifier_connexion(self, nom_utilisateur: str, mot_de_passe: str) -> bool:
        user = self.user_repo.obtenir()
        if user is None: return False
        if user.nom_utilisateur != nom_utilisateur.strip(): return False
        return securite.verifier_secret(mot_de_passe, user.hash_mot_de_passe)

    def verifier_mot_de_passe(self, mot_de_passe: str) -> bool:
        user = self.user_repo.obtenir()
        if user is None: return False
        return securite.verifier_secret(mot_de_passe, user.hash_mot_de_passe)

    def verifier_code_recuperation(self, code: str) -> bool:
        user = self.user_repo.obtenir()
        if user is None: return False
        return securite.verifier_secret(securite.normaliser_code(code), user.hash_code_recuperation)

    def verifier_code_deblocage(self, code: str) -> bool:
        hash_stocke = self.param_repo.obtenir("code_deblocage_hash")
        if not hash_stocke: return False
        return securite.verifier_secret(code, hash_stocke)

    def changer_mot_de_passe(self, ancien: str, nouveau: str) -> None:
        user = self.user_repo.obtenir()
        if user is None: raise AuthErreur("Aucun compte.")
        if not securite.verifier_secret(ancien, user.hash_mot_de_passe):
            raise AuthErreur("Ancien mot de passe incorrect.")
        if len(nouveau) < LONGUEUR_MIN_MOT_DE_PASSE:
            raise AuthErreur(f"Le nouveau mot de passe doit faire au moins {LONGUEUR_MIN_MOT_DE_PASSE} caractères.")
        self.user_repo.mettre_a_jour_mot_de_passe(securite.hacher_secret(nouveau))

    def reinitialiser_mot_de_passe(self, code_recuperation: str, nouveau: str) -> None:
        """Permet de définir un nouveau mot de passe via le code de récupération."""
        user = self.user_repo.obtenir()
        if user is None:
            raise AuthErreur("Aucun compte.")
        if not self.verifier_code_recuperation(code_recuperation):
            raise AuthErreur("Code de récupération incorrect.")
        if len(nouveau) < LONGUEUR_MIN_MOT_DE_PASSE:
            raise AuthErreur(f"Le nouveau mot de passe doit faire au moins {LONGUEUR_MIN_MOT_DE_PASSE} caractères.")
        self.user_repo.mettre_a_jour_mot_de_passe(securite.hacher_secret(nouveau))

    def changer_code_deblocage(self, nouveau_code: str) -> None:
        nouveau_code = nouveau_code.strip()
        if not nouveau_code:
            raise AuthErreur("Le code de déblocage ne peut pas être vide.")
        self.param_repo.definir("code_deblocage_hash", securite.hacher_secret(nouveau_code))

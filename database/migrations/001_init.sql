-- Migration 001 : schéma initial
-- Notes et moyennes stockées en TEXT (Decimal au niveau applicatif).

CREATE TABLE IF NOT EXISTS utilisateur (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    nom_utilisateur       TEXT NOT NULL UNIQUE,
    hash_mot_de_passe     TEXT NOT NULL,
    hash_code_recuperation TEXT NOT NULL,
    date_creation         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS parametre (
    cle     TEXT PRIMARY KEY,
    valeur  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS annee_scolaire (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    libelle  TEXT NOT NULL UNIQUE,
    active   INTEGER NOT NULL DEFAULT 0 CHECK (active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS matiere (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    nom     TEXT NOT NULL,
    groupe  TEXT NOT NULL CHECK (groupe IN ('A', 'B', 'C'))
);

CREATE TABLE IF NOT EXISTS classe (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    nom               TEXT NOT NULL,
    niveau            TEXT NOT NULL,
    annee_scolaire_id INTEGER NOT NULL,
    mode              TEXT NOT NULL
                      CHECK (mode IN ('PROFESSEUR_PRINCIPAL', 'MA_MATIERE')),
    matiere_unique_id INTEGER,
    FOREIGN KEY (annee_scolaire_id) REFERENCES annee_scolaire(id) ON DELETE CASCADE,
    FOREIGN KEY (matiere_unique_id) REFERENCES matiere(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS eleve (
    id                              INTEGER PRIMARY KEY AUTOINCREMENT,
    classe_id                       INTEGER NOT NULL,
    nom                             TEXT NOT NULL,
    prenom                          TEXT NOT NULL,
    sexe                            TEXT NOT NULL CHECK (sexe IN ('M', 'F')),
    date_naissance                  TEXT,
    lieu_naissance                  TEXT,
    redoublant                      INTEGER NOT NULL DEFAULT 0 CHECK (redoublant IN (0, 1)),
    inapte_sport                    INTEGER NOT NULL DEFAULT 0 CHECK (inapte_sport IN (0, 1)),
    eleve_special                   INTEGER NOT NULL DEFAULT 0 CHECK (eleve_special IN (0, 1)),
    absences_annuelles_non_justifiees TEXT,
    ordre                           INTEGER,
    FOREIGN KEY (classe_id) REFERENCES classe(id) ON DELETE CASCADE
);

-- Index non unique : la détection des doublons (nom + prénom) se fait
-- dans le service d'import, pas par contrainte pour ne pas bloquer.
CREATE INDEX IF NOT EXISTS idx_eleve_nom_prenom ON eleve(nom, prenom);

CREATE TABLE IF NOT EXISTS matiere_classe (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    classe_id            INTEGER NOT NULL,
    matiere_id           INTEGER NOT NULL,
    coefficient          TEXT NOT NULL,            -- décimal en texte
    nombre_interrogations INTEGER NOT NULL
                         CHECK (nombre_interrogations BETWEEN 2 AND 4),
    enseignant           TEXT,
    FOREIGN KEY (classe_id) REFERENCES classe(id) ON DELETE CASCADE,
    FOREIGN KEY (matiere_id) REFERENCES matiere(id) ON DELETE CASCADE,
    UNIQUE (classe_id, matiere_id)
);

CREATE TABLE IF NOT EXISTS note (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    eleve_id           INTEGER NOT NULL,
    matiere_classe_id  INTEGER NOT NULL,
    semestre           INTEGER NOT NULL CHECK (semestre IN (1, 2)),
    type               TEXT NOT NULL
                       CHECK (type IN ('I1', 'I2', 'I3', 'I4', 'D1', 'D2')),
    valeur             TEXT,                        -- NULL si absente
    absente            INTEGER NOT NULL DEFAULT 0 CHECK (absente IN (0, 1)),
    FOREIGN KEY (eleve_id) REFERENCES eleve(id) ON DELETE CASCADE,
    FOREIGN KEY (matiere_classe_id) REFERENCES matiere_classe(id) ON DELETE CASCADE,
    UNIQUE (eleve_id, matiere_classe_id, semestre, type)
);

-- Élève spécial : MI, D1, D2 saisis manuellement ; MS calculée par le moteur.
CREATE TABLE IF NOT EXISTS moyenne_speciale (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    eleve_id          INTEGER NOT NULL,
    matiere_classe_id INTEGER NOT NULL,
    semestre          INTEGER NOT NULL CHECK (semestre IN (1, 2)),
    mi                TEXT,
    d1                TEXT,
    d2                TEXT,
    FOREIGN KEY (eleve_id) REFERENCES eleve(id) ON DELETE CASCADE,
    FOREIGN KEY (matiere_classe_id) REFERENCES matiere_classe(id) ON DELETE CASCADE,
    UNIQUE (eleve_id, matiere_classe_id, semestre)
);

CREATE TABLE IF NOT EXISTS discipline (
    id                       INTEGER PRIMARY KEY AUTOINCREMENT,
    eleve_id                 INTEGER NOT NULL,
    semestre                 INTEGER NOT NULL CHECK (semestre IN (1, 2)),
    absences_justifiees      TEXT,
    absences_non_justifiees  TEXT,
    consignes                TEXT,
    avertissement_conduite   INTEGER NOT NULL DEFAULT 0 CHECK (avertissement_conduite IN (0, 1)),
    blame_conduite           INTEGER NOT NULL DEFAULT 0 CHECK (blame_conduite IN (0, 1)),
    exclusion_jours          TEXT,
    FOREIGN KEY (eleve_id) REFERENCES eleve(id) ON DELETE CASCADE,
    UNIQUE (eleve_id, semestre)
);

CREATE TABLE IF NOT EXISTS semestre_cloture (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    classe_id    INTEGER NOT NULL,
    semestre     INTEGER NOT NULL CHECK (semestre IN (1, 2)),
    cloture      INTEGER NOT NULL DEFAULT 0 CHECK (cloture IN (0, 1)),
    date_cloture TEXT,
    FOREIGN KEY (classe_id) REFERENCES classe(id) ON DELETE CASCADE,
    UNIQUE (classe_id, semestre)
);

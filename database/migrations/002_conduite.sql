-- 002 : conduit à une note unique (ex. conduite)
-- 1. Drapeau note_unique sur matiere_classe
ALTER TABLE matiere_classe ADD COLUMN note_unique INTEGER NOT NULL DEFAULT 0;

-- 2. Recréer note avec un type 'C' supplémentaire
PRAGMA foreign_keys = OFF;

CREATE TABLE note_new (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    eleve_id           INTEGER NOT NULL,
    matiere_classe_id  INTEGER NOT NULL,
    semestre           INTEGER NOT NULL CHECK (semestre IN (1, 2)),
    type               TEXT NOT NULL
                       CHECK (type IN ('I1', 'I2', 'I3', 'I4', 'D1', 'D2', 'C')),
    valeur             TEXT,
    absente            INTEGER NOT NULL DEFAULT 0 CHECK (absente IN (0, 1)),
    FOREIGN KEY (eleve_id) REFERENCES eleve(id) ON DELETE CASCADE,
    FOREIGN KEY (matiere_classe_id) REFERENCES matiere_classe(id) ON DELETE CASCADE,
    UNIQUE (eleve_id, matiere_classe_id, semestre, type)
);

INSERT INTO note_new SELECT * FROM note;
DROP TABLE note;
ALTER TABLE note_new RENAME TO note;

PRAGMA foreign_keys = ON;

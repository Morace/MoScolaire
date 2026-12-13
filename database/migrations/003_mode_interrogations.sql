-- 003 : mode_interrogations (I1_IN par défaut, ou MI direct)
-- + nouveau type 'MI' autorisé dans note

ALTER TABLE matiere_classe
    ADD COLUMN mode_interrogations TEXT NOT NULL DEFAULT 'I1_IN'
    CHECK (mode_interrogations IN ('I1_IN', 'MI'));

PRAGMA foreign_keys = OFF;

CREATE TABLE note_new (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    eleve_id           INTEGER NOT NULL,
    matiere_classe_id  INTEGER NOT NULL,
    semestre           INTEGER NOT NULL CHECK (semestre IN (1, 2)),
    type               TEXT NOT NULL
                       CHECK (type IN ('I1', 'I2', 'I3', 'I4',
                                        'MI', 'D1', 'D2', 'C')),
    valeur             TEXT,
    absente            INTEGER NOT NULL DEFAULT 0 CHECK (absente IN (0, 1)),
    FOREIGN KEY (eleve_id) REFERENCES eleve(id) ON DELETE CASCADE,
    FOREIGN KEY (matiere_classe_id) REFERENCES matiere_classe(id) ON DELETE CASCADE,
    UNIQUE (eleve_id, matiere_classe_id, semestre, type)
);

INSERT INTO note_new SELECT * FROM note;
DROP TABLE note;
ALTER TABLE note_new RENAME TO note;


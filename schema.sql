CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL CHECK (kind IN ('income', 'expense')),
    category TEXT NOT NULL CHECK (
        (kind = 'income' AND category IN ('Жалақы', 'Қосымша табыс', 'Басқа кіріс')) OR
        (kind = 'expense' AND category IN ('Азық-түлік', 'Көлік', 'Коммуналдық', 'Демалыс', 'Басқа шығыс'))
    ),
    amount_minor INTEGER NOT NULL CHECK (typeof(amount_minor) = 'integer' AND amount_minor BETWEEN 1 AND 100000000000),
    date TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '' CHECK (length(note) <= 120),
    owner TEXT NOT NULL DEFAULT 'family',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

-- One shared household. The built-in account is Parent; transactions have an author.
CREATE TABLE IF NOT EXISTS account (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    username TEXT NOT NULL,
    salt TEXT NOT NULL,
    password_hash TEXT NOT NULL
);




-- Optional user-entered description for transactions in the 'Басқа шығыс' category.
CREATE TABLE IF NOT EXISTS category (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id INTEGER NOT NULL UNIQUE,
    description TEXT NOT NULL CHECK (length(trim(description)) BETWEEN 1 AND 120),
    FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS category_limits (
    category TEXT PRIMARY KEY,
    limit_minor INTEGER NOT NULL CHECK (limit_minor BETWEEN 0 AND 100000000000)
);

-- Savings goals (e.g. a car or a trip to Dubai) with a visual progress indicator.
CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 60),
    icon TEXT NOT NULL DEFAULT 'target',
    target_minor INTEGER NOT NULL CHECK (target_minor BETWEEN 1 AND 100000000000),
    saved_minor INTEGER NOT NULL DEFAULT 0 CHECK (saved_minor BETWEEN 0 AND 100000000000),
    deadline TEXT,
    owner TEXT NOT NULL DEFAULT 'family',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    subject TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS activity_action_actor ON activity(action, actor, id);

CREATE TABLE IF NOT EXISTS personal_limits (
    owner TEXT NOT NULL,
    month TEXT NOT NULL,
    limit_minor INTEGER NOT NULL CHECK (limit_minor > 0),
    PRIMARY KEY (owner, month)
);

CREATE TABLE IF NOT EXISTS challenges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('avoid', 'reduce', 'quest')),
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    baseline_start TEXT,
    category TEXT,
    keyword TEXT,
    target INTEGER NOT NULL CHECK (target >= 0)
);
CREATE TABLE IF NOT EXISTS challenge_members (
    challenge_id INTEGER NOT NULL REFERENCES challenges(id),
    owner TEXT NOT NULL,
    saved_minor INTEGER NOT NULL DEFAULT 0 CHECK (saved_minor >= 0),
    PRIMARY KEY (challenge_id, owner)
);

CREATE TABLE IF NOT EXISTS xp_awards (
    owner TEXT NOT NULL,
    reason TEXT NOT NULL,
    source_id INTEGER NOT NULL,
    xp INTEGER NOT NULL CHECK (xp > 0),
    PRIMARY KEY (reason, source_id, owner)
);

CREATE TABLE IF NOT EXISTS kaspi_imports (
    owner TEXT NOT NULL,
    statement_hash TEXT NOT NULL,
    row_number INTEGER NOT NULL,
    PRIMARY KEY (owner, statement_hash, row_number)
);

CREATE TABLE IF NOT EXISTS transaction_versions (
    transaction_id INTEGER NOT NULL REFERENCES transactions(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('created', 'edited')),
    actor TEXT NOT NULL,
    changed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    kind TEXT NOT NULL,
    category TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    date TEXT NOT NULL,
    note TEXT NOT NULL,
    category_description TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (transaction_id, version)
);

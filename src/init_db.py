import psycopg

from src import config

SCHEMA = [
    """
    CREATE TABLE IF NOT EXISTS heroes (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        hero_class TEXT NOT NULL,
        level INTEGER NOT NULL DEFAULT 1,
        xp INTEGER NOT NULL DEFAULT 0,
        gold INTEGER NOT NULL DEFAULT 0,
        hp_current INTEGER NOT NULL,
        hp_max INTEGER NOT NULL,
        attack INTEGER NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS monsters (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        image_url TEXT,
        hp_base INTEGER NOT NULL,
        attack INTEGER NOT NULL,
        xp_reward INTEGER NOT NULL,
        gold_reward INTEGER NOT NULL DEFAULT 0
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS dungeons (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        required_level INTEGER NOT NULL DEFAULT 1,
        boss_id INTEGER NOT NULL,
        completed BOOLEAN NOT NULL DEFAULT FALSE,
        FOREIGN KEY (boss_id) REFERENCES monsters(id)
    );
    """,
]

SEED_MONSTERS = [
    ("Schrecky", "monstre-1.png", 12, 4, 20, 5),
    ("Monos", "monstre-2.png", 18, 6, 30, 8),
    ("Dragonnet", "monstre-3.png", 26, 8, 45, 12),
    ("Seigneur démon", "monstre-4.png", 34, 10, 65, 16),
    ("Troll", "monstre-5.png", 44, 12, 85, 22),
    ("Blurb", "monstre-6.png", 56, 15, 110, 30),
    ("Slurpy", "monstre-7.png", 72, 18, 150, 40),
]

SEED_DUNGEONS = [
    ("Clairière paisible", 1, 1),
    ("Caverne humide", 2, 2),
    ("Forêt profonde", 3, 3),
    ("Camp gobelin", 1, 2),
    ("Caverne cristalline", 1, 1),
    ("Marais fétide", 1, 2),
    ("Canyon venteux", 1, 3),
    ("Cryptes lugubres", 2, 4),
    ("Fortin déchu", 2, 5),
    ("Galeries scintillantes", 2, 5),
    ("Cratère fumant", 2, 4),
    ("Gouffre des échos", 3, 6),
    ("Tour des arcanes", 3, 6),
    ("Volcan grondeur", 3, 7),
    ("Citadelle démoniaque", 3, 7),
]

# Crée le schéma PostgreSQL/Neon et (optionnellement) réinitialise les tables avec les données de départ.
def init_db() -> None:
    url = config.DATABASE_URL

    with psycopg.connect(url) as conn:
        with conn.cursor() as cursor:
            for statement in SCHEMA:
                cursor.execute(statement)
                
            cursor.execute("TRUNCATE TABLE heroes, dungeons, monsters RESTART IDENTITY CASCADE;")

            # Ré-insère toujours les données de départ (après TRUNCATE, ou si tables vides).
            cursor.executemany(
                """
                INSERT INTO monsters (name, image_url, hp_base, attack, xp_reward, gold_reward)
                VALUES (%s, %s, %s, %s, %s, %s);
                """,
                SEED_MONSTERS,
            )
            cursor.executemany(
                """
                INSERT INTO dungeons (name, required_level, boss_id)
                VALUES (%s, %s, %s);
                """,
                SEED_DUNGEONS,
            )

        conn.commit()

if __name__ == "__main__":
    
    init_db()

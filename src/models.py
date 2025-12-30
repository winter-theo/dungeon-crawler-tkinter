from typing import Optional

import psycopg
from psycopg.rows import dict_row

from src import config

def _get_conn():
    if not config.DATABASE_URL:
        raise RuntimeError("DATABASE_URL/NEON_DATABASE_URL est requis pour accéder aux données.")
    return psycopg.connect(config.DATABASE_URL, row_factory=dict_row)


# Représente un héros persistant dans la base.
class Hero:
    id: int
    name: str
    hero_class: str
    level: int
    xp: int
    gold: int
    hp_current: int
    hp_max: int
    attack: int

    def __init__(
        self,
        id: int,
        name: str,
        hero_class: str,
        level: int,
        xp: int,
        gold: int,
        hp_current: int,
        hp_max: int,
        attack: int,
    ):
        self.id = id
        self.name = name
        self.hero_class = hero_class
        self.level = level
        self.xp = xp
        self.gold = gold
        self.hp_current = hp_current
        self.hp_max = hp_max
        self.attack = attack

    @classmethod
    def get_first(cls):
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM heroes ORDER BY id LIMIT 1;").fetchone()
            return Hero(**row) if row else None

    @classmethod
    def get_by_id(cls, hero_id: int):
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM heroes WHERE id = %s;", (hero_id,)).fetchone()
            return Hero(**row) if row else None

    @classmethod
    def create(cls, name: str, hero_class: str, hp: int, attack: int, gold: int):
        with _get_conn() as conn:
            row = conn.execute(
                """
                INSERT INTO heroes (name, hero_class, level, xp, gold, hp_current, hp_max, attack)
                VALUES (%s, %s, 1, 0, %s, %s, %s, %s)
                RETURNING *;
                """,
                (name, hero_class, gold, hp, hp, attack),
            ).fetchone()
            conn.commit()
            return Hero(**row)

    def save(self):
        with _get_conn() as conn:
            conn.execute(
                """
                UPDATE heroes
                SET name=%s, hero_class=%s, level=%s, xp=%s, gold=%s, hp_current=%s, hp_max=%s, attack=%s
                WHERE id=%s;
                """,
                (
                    self.name,
                    self.hero_class,
                    self.level,
                    self.xp,
                    self.gold,
                    self.hp_current,
                    self.hp_max,
                    self.attack,
                    self.id,
                ),
            )
            conn.commit()
        return self


# Représente un monstre stocké en base (utilisé comme boss).
class Monster:
    id: int
    name: str
    image_url: Optional[str]
    hp_base: int
    attack: int
    xp_reward: int
    gold_reward: int

    def __init__(
        self,
        id: int,
        name: str,
        image_url: Optional[str],
        hp_base: int,
        attack: int,
        xp_reward: int,
        gold_reward: int,
    ):
        self.id = id
        self.name = name
        self.image_url = image_url
        self.hp_base = hp_base
        self.attack = attack
        self.xp_reward = xp_reward
        self.gold_reward = gold_reward

    @classmethod
    def get_by_id(cls, monster_id: int):
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM monsters WHERE id = %s;", (monster_id,)).fetchone()
            return Monster(**row) if row else None

    @classmethod
    def list_all(cls) -> list["Monster"]:
        with _get_conn() as conn:
            rows = conn.execute("SELECT * FROM monsters;").fetchall()
            return [Monster(**r) for r in rows]


# Représente un donjon et son boss associé.
class Dungeon:
    id: int
    name: str
    required_level: int
    boss_id: int
    completed: bool = False

    def __init__(
        self,
        id: int,
        name: str,
        required_level: int,
        boss_id: int,
        completed: bool = False,
    ):
        self.id = id
        self.name = name
        self.required_level = required_level
        self.boss_id = boss_id
        self.completed = completed

    @classmethod
    def list_all(cls) -> list["Dungeon"]:
        with _get_conn() as conn:
            rows = conn.execute("SELECT * FROM dungeons ORDER BY required_level;").fetchall()
            return [Dungeon(**r) for r in rows]

    @classmethod
    def get_by_id(cls, dungeon_id: int):
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM dungeons WHERE id = %s;", (dungeon_id,)).fetchone()
            return Dungeon(**row) if row else None

    @classmethod
    def complete(cls, dungeon_id: int):
        with _get_conn() as conn:
            conn.execute("UPDATE dungeons SET completed = TRUE WHERE id = %s;", (dungeon_id,))
            conn.commit()


# Résume le résultat d'une attaque pour l'UI.
class AttackResult:
    log: str
    hero_hp: int
    monster_hp: int
    hero_alive: bool
    monster_alive: bool
    level_up: bool = False

    def __init__(
        self,
        log: str,
        hero_hp: int,
        monster_hp: int,
        hero_alive: bool,
        monster_alive: bool,
        level_up: bool = False,
    ):
        self.log = log
        self.hero_hp = hero_hp
        self.monster_hp = monster_hp
        self.hero_alive = hero_alive
        self.monster_alive = monster_alive
        self.level_up = level_up


# État de combat en cours (PV courants séparés des valeurs max).
class BattleState:
    hero: Hero
    monster: Monster
    hero_hp: int
    monster_hp: int
    dungeon_id: int | None = None

    def __init__(
        self,
        hero: Hero,
        monster: Monster,
        hero_hp: int,
        monster_hp: int,
        dungeon_id: int | None = None,
    ):
        self.hero = hero
        self.monster = monster
        self.hero_hp = hero_hp
        self.monster_hp = monster_hp
        self.dungeon_id = dungeon_id

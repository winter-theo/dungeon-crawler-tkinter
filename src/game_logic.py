import random
from typing import Optional

from src import config
from src import models


# Service de jeu : regroupe la logique métier indépendante de l'UI.
class GameService:
    def __init__(self):
        pass

    # Héros --------------------------------------------------------------
    # Charge le héros existant (ou None si aucun).
    def load_hero(self) -> Optional[models.Hero]:
        return models.Hero.get_first()

    # Crée un héros avec des stats de base adaptées à la classe.
    def create_hero(self, name: str, hero_class: str) -> models.Hero:
        hero_cls = hero_class.lower()
        # Stats de départ selon la classe.
        if hero_cls == "guerrier":
            base_hp = config.STARTING_HP_WARRIOR
            base_attack = config.STARTING_ATTACK_WARRIOR
        else: 
            base_hp = config.STARTING_HP_MAGE
            base_attack = config.STARTING_ATTACK_MAGE
        
        return models.Hero.create(
            name=name,
            hero_class=hero_class,
            hp=base_hp,
            attack=base_attack,
            gold=config.STARTING_GOLD,
        )

    # Donjons / combats --------------------------------------------------
    # Liste tous les donjons ; l'UI affiche les restrictions éventuelles.
    def list_available_dungeons(self, hero: models.Hero) -> list[models.Dungeon]:
        return list(models.Dungeon.list_all())

    # Prépare un état de combat pour un donjon donné.
    def load_battle_info(self, dungeon_id: int) -> models.BattleState:

        # Récupération du héros
        hero = models.Hero.get_first()
        if not hero:
            raise RuntimeError("Aucun héros trouvé. Créez un personnage d'abord.")
        
        # Récupération du donjon
        dungeon = models.Dungeon.get_by_id(dungeon_id)
        if not dungeon:
            raise ValueError("Donjon introuvable.")
        
        # Récupération du boss
        monster = models.Monster.get_by_id(dungeon.boss_id)
        if not monster:
            raise RuntimeError("Boss introuvable dans la base.")
        
        # Les PV en combat peuvent être découplés des PV stockés (permet d'afficher un combat sans perdre l'état sauvegardé).
        return models.BattleState(
            hero=hero,
            monster=monster,
            hero_hp=hero.hp_current,
            monster_hp=monster.hp_base,
            dungeon_id=dungeon.id,
        )

    # Résout une attaque du héros puis la riposte éventuelle du monstre.
    def hero_attack(self, state: models.BattleState) -> models.AttackResult:
        hero_damage = max(1, state.hero.attack + random.randint(-2, 2))
        state.monster_hp = max(0, state.monster_hp - hero_damage)
        log_lines = [f"{state.hero.name} attaque et inflige {hero_damage} dégâts."]

        if state.monster_hp == 0:
            log_lines.append(f"{state.monster.name} est vaincu !")
            leveled = self._handle_victory(state)
            if leveled:
                log_lines.append("Level Up !")
            return models.AttackResult(
                log="\n".join(log_lines),
                hero_hp=state.hero_hp,
                monster_hp=state.monster_hp,
                hero_alive=True,
                monster_alive=False,
                level_up=leveled,
            )

        # Riposte du monstre.
        monster_damage = max(1, state.monster.attack + random.randint(-1, 1))
        state.hero_hp = max(0, state.hero_hp - monster_damage)
        log_lines.append(f"{state.monster.name} riposte et inflige {monster_damage} dégâts.")

        hero_alive = state.hero_hp > 0
        state.hero.hp_current = state.hero_hp
        state.hero.save()

        if not hero_alive:
            log_lines.append(f"{state.hero.name} tombe au combat.")

        return models.AttackResult(
            log="\n".join(log_lines),
            hero_hp=state.hero_hp,
            monster_hp=state.monster_hp,
            hero_alive=hero_alive,
            monster_alive=True,
            level_up=False,
        )

    # Persistences -------------------------------------------------------
    # Met à jour l'état du héros après une victoire.
    def _handle_victory(self, state: models.BattleState) -> bool:
        hero = state.hero
        hero.xp += state.monster.xp_reward
        hero.gold += state.monster.gold_reward
        hero.hp_current = max(1, state.hero_hp)  # on conserve les PV restants
        leveled = self._process_level_up(hero)
        hero.save()
        if state.dungeon_id is not None:
            models.Dungeon.complete(state.dungeon_id)
        return leveled

    # Soigne le héros contre de l'or.
    def rest_at_inn(self, hero: models.Hero, cost: int = 10) -> bool:
        """Soigne le héros au maximum en échange d'or. Retourne True si le soin a été payé."""
        if hero.gold < cost:
            return False
        hero.gold -= cost
        hero.hp_current = hero.hp_max
        hero.save()
        return True

    # Gère la montée de niveau si le seuil d'XP est atteint.
    def _process_level_up(self, hero: models.Hero) -> bool:
        threshold = config.XP_PER_LEVEL * hero.level
        leveled = False
        while hero.xp >= threshold:
            hero.level += 1
            hero.hp_max += 5
            hero.attack += 2
            threshold = config.XP_PER_LEVEL * hero.level
            leveled = True
        return leveled

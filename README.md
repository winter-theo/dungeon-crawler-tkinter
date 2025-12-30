# Dungeon Crawler – Application Bureau (Tkinter + PostgreSQL/Neon)

Projet réalisé dans le cadre du laboratoire 1 du cours Développement d’une Application Bureau.  
Option C : Dungeon Crawler (RPG connecté).

Ce projet est un mini RPG tour par tour développé en Python avec Tkinter.  
Les données du jeu (héros, progression, donjons, monstres) sont stockées dans une base de données PostgreSQL distante hébergée sur Neon.

---

## Prérequis

- Python 3.10 ou plus
- Connexion Internet (requise pour l’accès à la base de données)
- Dépendances Python :
  pip install -r requirements.txt

---

## Structure du projet

- main.py  
  Point d’entrée de l’application.

- src/config.py  
  Configuration générale (connexion à la base, constantes de jeu, chemins).

- src/init_db.py  
  Script de création et d’initialisation de la base PostgreSQL/Neon.

- src/models.py  
  Modèles de données et accès à la base (Hero, Monster, Dungeon, etc.).

- src/game_logic.py  
  Logique métier du jeu (création du héros, combats, progression).

- src/ui.py  
  Interface graphique Tkinter (création du héros, hub, combat).

- assets/  
  Sprites des héros et des monstres.

---

## Mise en route

1. Vérifier la version de Python :
   python --version  
   (Python 3.10 ou plus requis)

2. Installer les dépendances :
   pip install -r requirements.txt

3. Créer ou réinitialiser la base de données :
   python -m src.init_db

4. Lancer l’application :
   python main.py

---

## Fonctionnalités principales

- Création d’un héros (Guerrier ou Mage).
- Hub central affichant les statistiques du héros et la liste des donjons.
- Accès aux donjons selon le niveau requis.
- Combat tour par tour contre le boss du donjon sélectionné.
- Affichage des points de vie et d’un journal de combat.
- Gain d’expérience et d’or après chaque victoire.
- Montée de niveau automatique lorsque le seuil d’expérience est atteint.
- Sauvegarde persistante de la progression du héros en base de données.

---

## Notes

- Un donjon devient indisponible une fois son boss vaincu (champ `completed` dans la table `dungeons`).
- Chaque monstre accorde de l’expérience et de l’or au héros.
- Le nombre d’XP requis pour monter de niveau est configurable via la constante `XP_PER_LEVEL` dans `config.py`.
- Les points de vie et l’expérience du héros sont sauvegardés en base à chaque modification.

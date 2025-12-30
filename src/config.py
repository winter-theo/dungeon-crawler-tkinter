import os
from pathlib import Path

# Répertoire racine du projet (utile pour localiser les assets).
BASE_DIR = Path(__file__).resolve().parent.parent
IMAGES_DIR = BASE_DIR / "assets"


DATABASE_URL='postgresql://neondb_owner:npg_p6qRnt7duyIM@ep-aged-field-ahcwro6r-pooler.c-3.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require'

# Paramètres pour le jeu indépendants de la classe de l'héros.
STARTING_ATTACK = 8
STARTING_GOLD = 50
XP_PER_LEVEL = 20

# Valeurs par classe pour rendre les différences plus claires.
STARTING_HP_WARRIOR = 40
STARTING_ATTACK_WARRIOR = 8
STARTING_HP_MAGE = 26
STARTING_ATTACK_MAGE = 12

import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

from src import config
from src import models
from src.game_logic import GameService


# Helpers pour charger les sprites avec un fallback coloré.
def _create_placeholder_sprite(color: str, size: int = 96) -> tk.PhotoImage:
    img = tk.PhotoImage(width=size, height=size)
    img.put(color, to=(0, 0, size - 1, size - 1))
    return img


def _load_image_or_placeholder(path: Path, fallback_color: str, size: int = 96) -> tk.PhotoImage:
    try:
        return tk.PhotoImage(file=str(path))
    except Exception:
        return _create_placeholder_sprite(fallback_color, size=size)


def _load_hero_sprite(hero: models.Hero, size: int = 96) -> tk.PhotoImage:
    filename = "hero_guerrier.png" if hero.hero_class.lower() == "guerrier" else "hero_mage.png"
    path = config.IMAGES_DIR / filename
    return _load_image_or_placeholder(path, "#4CAF50", size=size)


def _load_monster_sprite(monster: models.Monster, size: int = 96) -> tk.PhotoImage:
    if monster.image_url:
        path = Path(monster.image_url)
        if not path.is_absolute():
            path = config.IMAGES_DIR / path
    else:
        slug = monster.name.lower().replace(" ", "_")
        path = config.IMAGES_DIR / f"{slug}.png"
    return _load_image_or_placeholder(path, "#E53935", size=size)


# Application Tkinter : orchestre les écrans et la navigation.
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Dungeon Crawler")
        self.geometry("520x520")
        self.service = GameService()

        self.hero = None  # type: models.Hero | None

        self.container = ttk.Frame(self, padding=12)
        self.container.pack(fill="both", expand=True)

        self.create_ui = HeroCreationUI(self.container, self)
        self.hub_ui = HubUI(self.container, self)
        self.battle_ui = BattleUI(self.container, self)

        loaded_hero = self.service.load_hero()
        self.hero = loaded_hero
        if self.hero:
            self.show_hub()
        else:
            self.withdraw()  # évite un écran vide avant le message
            messagebox.showinfo("Info", "Créez d'abord un héros.")
            self.show_create()
            self.deiconify()


    # Affiche l'écran de création de héros.
    def show_create(self):
        self._show_ui(self.create_ui)

    # Affiche le hub et recharge le héros si besoin.
    def show_hub(self):
        self.hero = self.service.load_hero()
        self.hub_ui.refresh(self.hero)
        self._show_ui(self.hub_ui)

    # Lance un combat pour un donjon donné.
    def show_battle(self, dungeon: models.Dungeon):
        self.battle_ui.initialize_battle(dungeon)
        self._show_ui(self.battle_ui)

    # Bascule l'affichage sur l'UI demandée.
    def _show_ui(self, ui: ttk.Frame):
        for widget in self.container.winfo_children():
            widget.pack_forget()
        ui.pack(fill="both", expand=True)


# Écran de création de héros.
class HeroCreationUI(ttk.Frame):
    def __init__(self, parent, app: App):
        super().__init__(parent)
        self.app = app

        ttk.Label(self, text="Créer votre héros", font=("Arial", 16, "bold")).pack(pady=10)

        form = ttk.Frame(self)
        form.pack(pady=10)

        ttk.Label(form, text="Nom").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        ttk.Label(form, text="Classe").grid(row=1, column=0, padx=5, pady=5, sticky="e")

        self.name_var = tk.StringVar()
        self.class_var = tk.StringVar(value="Guerrier")
        ttk.Entry(form, textvariable=self.name_var, width=25).grid(row=0, column=1, padx=5, pady=5)
        ttk.Combobox(form, textvariable=self.class_var, values=["Guerrier", "Mage"], state="readonly").grid(
            row=1, column=1, padx=5, pady=5
        )

        ttk.Button(self, text="Créer et continuer", command=self.create_hero).pack(pady=15)

    # Crée un héros en base puis redirige vers le hub.
    def create_hero(self):
        name = self.name_var.get().strip()
        hero_class = self.class_var.get()
        if not name:
            messagebox.showwarning("Nom manquant", "Choisissez un nom pour votre héros.")
            return
        try:
            self.app.hero = self.app.service.create_hero(name=name, hero_class=hero_class)
        except Exception as exc:
            messagebox.showerror("Erreur", f"Impossible de créer le héros : {exc}")
            return
        messagebox.showinfo("Bienvenue", f"{hero_class} {name} rejoint l'aventure !")

        self.app.show_hub()


# Écran principal (statistiques, repos, choix de donjon).
class HubUI(ttk.Frame):
    def __init__(self, parent, app: App):
        super().__init__(parent)
        self.app = app
        self.hero: models.Hero | None = None

        ttk.Label(self, text="HUB - Ville principale", font=("Arial", 15, "bold")).pack(pady=8)

        hero_panel = ttk.Frame(self)
        hero_panel.pack(pady=(0, 8), fill="x", expand=True)
        hero_panel.columnconfigure(1, weight=1)

        self.hero_sprite_label = ttk.Label(hero_panel)
        self.hero_sprite_label.grid(row=0, column=0, rowspan=2, padx=6, pady=4)

        hp_frame = ttk.Frame(hero_panel)
        hp_frame.grid(row=0, column=1, sticky="ew", padx=6, pady=(8, 4))
        hp_frame.columnconfigure(1, weight=1)
        ttk.Label(hp_frame, text="PV").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.hero_hp_bar = ttk.Progressbar(hp_frame, length=220)
        self.hero_hp_bar.grid(row=0, column=1, sticky="ew")
        self.hero_hp_text = ttk.Label(hp_frame, justify="right", anchor="e")
        self.hero_hp_text.grid(row=1, column=1, sticky="e", pady=(2, 0))

        stats_frame = ttk.Frame(hero_panel)
        stats_frame.grid(row=1, column=1, sticky="w", padx=6, pady=(0, 6))
        self.hero_info_fields: dict[str, ttk.Label] = {}
        rows = [
            ("Nom", "nom"),
            ("Classe", "classe"),
            ("Niveau", "niveau"),
            ("XP", "xp"),
            ("Attaque", "attaque"),
            ("Or", "or"),
        ]
        for idx, (title, key) in enumerate(rows):
            ttk.Label(stats_frame, text=f"{title} :").grid(row=idx, column=0, sticky="w", padx=(0, 6), pady=1)
            value_label = ttk.Label(stats_frame, width=22, anchor="w")
            value_label.grid(row=idx, column=1, sticky="w", pady=1)
            self.hero_info_fields[key] = value_label

        ttk.Label(self, text="Donjons disponibles").pack(pady=8)
        list_frame = ttk.Frame(self)
        list_frame.pack(pady=5, fill="both", expand=True)
        self.dungeon_list = tk.Listbox(list_frame, height=6)
        self.dungeon_list.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.dungeon_list.yview)
        scrollbar.pack(side="right", fill="y")
        self.dungeon_list.config(yscrollcommand=scrollbar.set)

        actions = ttk.Frame(self)
        actions.pack(pady=10)
        ttk.Button(actions, text="Se reposer à l'auberge (-10 or)", command=self.rest).grid(row=0, column=0, padx=6)
        ttk.Button(actions, text="Lancer le donjon sélectionné", command=self.start_selected_dungeon).grid(
            row=0, column=1, padx=6
        )

    # Rafraîchit les stats et la liste des donjons.
    def refresh(self, hero: models.Hero):
        self.hero = hero
        self._update_hero_panel()
        self._load_dungeons()

    # Met à jour le sprite et la barre de PV du héros sur le hub.
    def _update_hero_panel(self):
        if not self.hero:
            return
        self.hero_sprite = _load_hero_sprite(self.hero)
        self.hero_sprite_label.config(image=self.hero_sprite, text=self.hero.name, compound="top")
        self.hero_hp_bar.config(maximum=self.hero.hp_max)
        self.hero_hp_bar["value"] = self.hero.hp_current
        self.hero_hp_text.config(text=f"{self.hero.hp_current}/{self.hero.hp_max}")

        fields = {
            "nom": self.hero.name,
            "classe": self.hero.hero_class,
            "niveau": f"{self.hero.level}",
            "xp": f"{self.hero.xp}/{self.hero.level * config.XP_PER_LEVEL}",
            "attaque": f"{self.hero.attack}",
            "or": f"{self.hero.gold}",
        }
        for key, value in fields.items():
            if key in self.hero_info_fields:
                self.hero_info_fields[key].config(text=value)

    # Charge la liste des donjons accessibles.
    def _load_dungeons(self):
        self.dungeon_list.delete(0, tk.END)
        if not self.hero:
            return
        dungeons = self.app.service.list_available_dungeons(self.hero)
        self._available_dungeons = dungeons  # mémorise l'objet pour le bouton de lancement
        for idx, d in enumerate(dungeons):
            self.dungeon_list.insert(
                tk.END, f"{d.name} (Niv. requis {d.required_level})"
            )
            locked = self.hero.level < d.required_level
            completed = getattr(d, "completed", False)
            if locked or completed:
                self.dungeon_list.itemconfig(idx, fg="gray")

    # Démarre le donjon sélectionné dans la liste.
    def start_selected_dungeon(self):
        selection = self.dungeon_list.curselection()
        if not selection:
            messagebox.showinfo("Choix requis", "Sélectionnez un donjon.")
            return
        dungeon = self._available_dungeons[selection[0]]
        if self.hero and self.hero.level < dungeon.required_level:
            messagebox.showinfo("Niveau insuffisant", "Votre niveau est trop bas pour ce donjon.")
            return
        if getattr(dungeon, "completed", False):
            messagebox.showinfo("Info", "Donjon déjà terminé.")
            return
        self.app.show_battle(dungeon)

    # Achète un repos à l'auberge si assez d'or.
    def rest(self):
        if not self.hero:
            return
        paid = self.app.service.rest_at_inn(self.hero, cost=10)
        if not paid:
            messagebox.showwarning("Pas assez d'or", "Vous n'avez pas assez pour l'auberge.")
        self.refresh(self.hero)


# Écran de combat : affiche l'info, le log et l'action attaquer.
class BattleUI(ttk.Frame):
    def __init__(self, parent, app: App):
        super().__init__(parent)
        self.app = app
        self.state: models.BattleState | None = None

        # Styles pour les blocs gris.
        style = ttk.Style(self)
        style.configure("Card.TLabelframe", background="#e0e0e0", relief="flat")
        style.configure("Card.TLabelframe.Label", background="#e0e0e0", font=("Arial", 12, "bold"))
        style.configure("Card.TLabel", background="#e0e0e0")

        # Bloc joueur et bloc monstre, côte à côte.
        info_frame = ttk.Frame(self)
        info_frame.pack(pady=8, fill="x")
        info_frame.columnconfigure(0, weight=1)
        info_frame.columnconfigure(1, weight=1)

        self.hero_block = ttk.Labelframe(info_frame, text="Joueur", style="Card.TLabelframe", padding=6)
        self.hero_block.grid(row=0, column=0, padx=6, pady=4, sticky="nsew")
        self.hero_block.columnconfigure(0, weight=1)

        self.hero_sprite_label = ttk.Label(self.hero_block, style="Card.TLabel")
        self.hero_sprite_label.grid(row=0, column=0, pady=6)
        self.hero_hp_bar = ttk.Progressbar(self.hero_block, length=200)
        self.hero_hp_bar.grid(row=1, column=0, padx=6, pady=4, sticky="ew")
        self.hero_hp_text = ttk.Label(self.hero_block, justify="center", style="Card.TLabel")
        self.hero_hp_text.grid(row=2, column=0, pady=(0, 2))
        self.hero_gold_label = ttk.Label(self.hero_block, style="Card.TLabel")
        self.hero_gold_label.grid(row=3, column=0, sticky="w", padx=4, pady=(0, 6))

        self.monster_block = ttk.Labelframe(info_frame, text="Monstre", style="Card.TLabelframe", padding=6)
        self.monster_block.grid(row=0, column=1, padx=6, pady=4, sticky="nsew")
        self.monster_block.columnconfigure(0, weight=1)

        self.monster_sprite_label = ttk.Label(self.monster_block, style="Card.TLabel")
        self.monster_sprite_label.grid(row=0, column=0, pady=6)
        self.monster_hp_bar = ttk.Progressbar(self.monster_block, length=200)
        self.monster_hp_bar.grid(row=1, column=0, padx=6, pady=4, sticky="ew")
        self.monster_hp_text = ttk.Label(self.monster_block, justify="center", style="Card.TLabel")
        self.monster_hp_text.grid(row=2, column=0, pady=(0, 2))
        self.monster_gold_placeholder = ttk.Label(self.monster_block, text="", style="Card.TLabel")
        self.monster_gold_placeholder.grid(row=3, column=0, pady=(0, 6))

        self.log = tk.Text(self, height=1, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, pady=6)

        buttons = ttk.Frame(self)
        buttons.pack(pady=6)
        self.attack_button = ttk.Button(buttons, text="Attaquer", command=self.attack)
        self.attack_button.grid(row=0, column=0, padx=5)
        self.back_button = ttk.Button(buttons, text="Retour au hub", command=self._back_to_hub)
        self.back_button.grid(row=0, column=1, padx=5)

    # Prépare un combat contre le boss du donjon.
    def initialize_battle(self, dungeon: models.Dungeon):
        try:
            # Chargement des données de combat : heros, monstre et donjon
            self.state = self.app.service.load_battle_info(dungeon.id)
        except Exception as exc:
            messagebox.showerror("Erreur", str(exc))
            self.app.show_hub()
            return
        
        # Initialise l'UI les sprites et les infos du héro et du monstre (à partir de l'état chargé).
        self._set_sprites()
        self._update_info()
        
        self._write_log(f"Vous entrez dans {dungeon.name}. Un {self.state.monster.name} apparaît.")

        self.attack_button.state(["!disabled"])

    # Exécute une attaque du héros et met à jour l'UI.
    def attack(self):
        if not self.state:
            return
        result = self.app.service.hero_attack(self.state)
        self._write_log(result.log)
        if result.level_up:
            messagebox.showinfo("Level Up", "Level Up !")
        self._update_info()
        if not result.monster_alive:
            self.attack_button.state(["disabled"])
            self._write_log("Victoire ! Retournez au hub pour préparer le prochain combat.")
        elif not result.hero_alive:
            self.attack_button.state(["disabled"])
            self._write_log("Vous êtes vaincu. Retournez au hub pour récupérer.")

    # Gestionnaire du bouton retour hub (log pour diagnostiquer le délai).
    def _back_to_hub(self):
        self.app.show_hub()

    # Ajoute une ligne au journal de combat.
    def _write_log(self, text: str):
        self.log.configure(state="normal")
        self.log.insert(tk.END, text + "\n")
        self.log.configure(state="disabled")
        self.log.see(tk.END)

    # Met à jour l'affichage des PV/ATQ du héros et du monstre.
    def _update_info(self):
        if not self.state:
            return
        # Met à jour les informations du joueur.
        self.hero_block.config(text=f"{self.state.hero.name} (Niv. {self.state.hero.level})")
        self.hero_gold_label.config(text=f"Or : {self.state.hero.gold}")
        self.hero_hp_bar.config(maximum=self.state.hero.hp_max)
        self.hero_hp_bar["value"] = self.state.hero_hp
        self.hero_hp_text.config(text=f"PV {self.state.hero_hp}/{self.state.hero.hp_max}")

        # Met à jour les informations du monstre.
        self.monster_block.config(text=self.state.monster.name)
        self.monster_hp_bar.config(maximum=self.state.monster.hp_base)
        self.monster_hp_bar["value"] = self.state.monster_hp
        self.monster_hp_text.config(text=f"PV {self.state.monster_hp}/{self.state.monster.hp_base}")

    # Construit des sprites simples (carrés colorés) pour le héros et le monstre.
    def _set_sprites(self):
        if not self.state:
            return
        self.hero_sprite = _load_hero_sprite(self.state.hero)
        self.hero_sprite_label.config(image=self.hero_sprite, text=self.state.hero.name, compound="top")

        self.monster_sprite = _load_monster_sprite(self.state.monster)
        self.monster_sprite_label.config(image=self.monster_sprite, text=self.state.monster.name, compound="top")

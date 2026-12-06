"""Regional enemy archetypes, deterministic placements, and boss phases."""

from __future__ import annotations

from dataclasses import dataclass, replace

from onikage.combat import AttackDefinition, AttackKind, HitboxShape


@dataclass(frozen=True)
class EnemyArchetype:
    archetype_id: str
    display_name: str
    max_health: int
    attack_power: int
    speed: float
    aggro_range: float
    leash_range: float
    preferred_range: float
    attack: AttackDefinition
    experience_reward: int
    sprite_key: str
    scale: float = 1.0


@dataclass(frozen=True)
class BossPhase:
    health_ratio: float
    attack: AttackDefinition
    message: str
    speed_multiplier: float = 1.0
    blink_distance: float = 0.0


@dataclass(frozen=True)
class EncounterSpawn:
    encounter_id: str
    region: str
    archetype_id: str
    x: int
    y: int
    kind: str = "standard"
    phases: tuple[BossPhase, ...] = ()


def _attack(
    name: str,
    damage: int,
    startup: int,
    active: int,
    recovery: int,
    reach: int,
    width: int,
    knockback: float,
    stun: float,
    cooldown: int,
    shape: HitboxShape = HitboxShape.ARC,
) -> AttackDefinition:
    return AttackDefinition(
        name, AttackKind.ENEMY, damage, startup, active, recovery,
        reach, width, knockback, stun, cooldown_frames=cooldown,
        free_movement=False, hitbox_shape=shape,
    )


# Sprite keys: ``wraith`` is the animated sheet ghost; the pack keys are
# the individually extracted pack sprites (ronin_spirit, oni_minion,
# bandit_pack, cursed_villager, shadow_assassin, wraith_pack); the
# remaining classic keys (cursed_samurai, forest_spirit, temple_shade,
# oni_brute, bandit) keep the original 72x80 supplied poses. Pack sprites
# are ~59 px tall, so their scales are set to preserve the previous
# on-screen heights.
ARCHETYPES: dict[str, EnemyArchetype] = {
    "wraith": EnemyArchetype(
        "wraith", "Cedar-Wood Wraith", 62, 11, 58, 155, 265, 42,
        _attack("Wraith Claw", 11, 22, 6, 34, 56, 40, 165, .25, 25), 26, "wraith",
    ),
    "cursed_samurai": EnemyArchetype(
        "cursed_samurai", "Cursed Samurai", 82, 14, 67, 170, 285, 46,
        _attack("Rusted Cut", 14, 25, 7, 33, 62, 34, 195, .28, 24, HitboxShape.THRUST),
        38, "ronin_spirit", 1.45,
    ),
    "bandit": EnemyArchetype(
        "bandit", "Bandit", 58, 10, 82, 150, 250, 38,
        _attack("Sickle Feint", 10, 17, 6, 29, 50, 38, 150, .22, 18), 24, "bandit_pack", 1.45,
    ),
    "oni_brute": EnemyArchetype(
        "oni_brute", "Oni Brute", 118, 19, 43, 165, 270, 54,
        _attack("Iron Club", 19, 34, 9, 43, 70, 58, 260, .42, 34, HitboxShape.WIDE),
        55, "oni_minion", 1.5,
    ),
    "forest_spirit": EnemyArchetype(
        "forest_spirit", "Forest Spirit", 74, 13, 74, 180, 290, 58,
        _attack("Thorn Lash", 13, 20, 7, 31, 66, 30, 175, .26, 21, HitboxShape.THRUST),
        34, "forest_spirit",
    ),
    "temple_shade": EnemyArchetype(
        "temple_shade", "Temple Shade", 70, 13, 61, 175, 280, 52,
        _attack("Drowned Rite", 13, 27, 8, 37, 72, 52, 185, .32, 28, HitboxShape.WIDE),
        32, "temple_shade",
    ),
    "bell_warden": EnemyArchetype(
        "bell_warden", "Bell Warden", 138, 16, 61, 175, 285, 48,
        _attack("Bronze Toll", 16, 25, 8, 34, 70, 50, 215, .34, 25, HitboxShape.WIDE),
        64, "cursed_villager", 1.5,
    ),
    "cinder_captain": EnemyArchetype(
        "cinder_captain", "Cinder Captain", 155, 18, 63, 180, 300, 48,
        _attack("Ember Riposte", 18, 22, 8, 32, 70, 46, 220, .32, 22), 88, "cursed_samurai", 1.1,
    ),
    "ash_foreman": EnemyArchetype(
        "ash_foreman", "Ash Foreman", 180, 21, 45, 175, 295, 55,
        _attack("Furnace Hammer", 21, 32, 10, 40, 76, 64, 280, .44, 31, HitboxShape.WIDE),
        96, "oni_minion", 1.75,
    ),
    "rite_keeper": EnemyArchetype(
        "rite_keeper", "Rite Keeper", 165, 20, 57, 185, 305, 50,
        _attack("Seal Breaker", 20, 26, 8, 35, 74, 50, 230, .36, 26, HitboxShape.WIDE),
        92, "temple_shade", 1.12,
    ),
    "tide_warden": EnemyArchetype(
        "tide_warden", "Tide Warden", 195, 22, 52, 185, 305, 57,
        _attack("Undertow", 22, 30, 10, 39, 82, 62, 265, .43, 30, HitboxShape.WIDE),
        104, "temple_shade", 1.2,
    ),
    "thorn_mother": EnemyArchetype(
        "thorn_mother", "Thorn Mother", 205, 23, 54, 195, 315, 62,
        _attack("Briar Snare", 23, 24, 9, 38, 80, 48, 245, .4, 27, HitboxShape.ARC),
        112, "forest_spirit", 1.22,
    ),
    "hollow_watcher": EnemyArchetype(
        "hollow_watcher", "Hollow Watcher", 185, 24, 78, 200, 320, 60,
        _attack("Pale Pursuit", 24, 19, 8, 32, 78, 42, 250, .36, 23, HitboxShape.THRUST),
        108, "shadow_assassin", 1.5,
    ),
    "gate_captain": EnemyArchetype(
        "gate_captain", "Gate Captain", 215, 25, 61, 195, 315, 50,
        _attack("Gate Rebuttal", 25, 24, 8, 34, 76, 48, 255, .38, 25, HitboxShape.THRUST),
        120, "cursed_samurai", 1.18,
    ),
    "siege_lord": EnemyArchetype(
        "siege_lord", "Siege Lord", 245, 28, 46, 195, 315, 58,
        _attack("Siege Crusher", 28, 33, 11, 43, 86, 72, 310, .48, 33, HitboxShape.WIDE),
        132, "oni_brute", 1.28,
    ),
    "throne_echo": EnemyArchetype(
        "throne_echo", "Throne Echo", 225, 27, 68, 205, 325, 54,
        _attack("Echoed Decree", 27, 21, 9, 35, 82, 50, 260, .4, 25, HitboxShape.ARC),
        126, "cursed_samurai", 1.2,
    ),
    "memory_jailer": EnemyArchetype(
        "memory_jailer", "Memory Jailer", 255, 30, 56, 205, 325, 58,
        _attack("Memory Chain", 30, 28, 10, 40, 88, 60, 290, .46, 29, HitboxShape.WIDE),
        142, "temple_shade", 1.24,
    ),
    "faceless_twin": EnemyArchetype(
        "faceless_twin", "Faceless Twin", 275, 31, 76, 215, 335, 64,
        _attack("Stolen Face", 31, 18, 9, 34, 86, 46, 280, .42, 24, HitboxShape.THRUST),
        150, "shadow_assassin", 1.7,
    ),
    "shade_stalker": EnemyArchetype(
        "shade_stalker", "Shade Stalker", 150, 15, 72, 185, 300, 48,
        _attack("Grave Reach", 15, 20, 7, 33, 66, 34, 180, .28, 22, HitboxShape.THRUST),
        55, "shadow_assassin", 1.45,
    ),
    "grave_acolyte": EnemyArchetype(
        "grave_acolyte", "Grave Acolyte", 175, 17, 60, 180, 295, 50,
        _attack("Funeral Cut", 17, 24, 8, 36, 70, 48, 205, .32, 25),
        62, "wraith_pack", 1.5,
    ),
    "ember_raider": EnemyArchetype(
        "ember_raider", "Ember Raider", 195, 18, 78, 190, 310, 46,
        _attack("Cinder Lunge", 18, 18, 7, 31, 72, 38, 210, .30, 21, HitboxShape.THRUST),
        70, "bandit", 1.06,
    ),
    "ash_burner": EnemyArchetype(
        "ash_burner", "Ash Burner", 225, 20, 58, 185, 305, 52,
        _attack("Ash Sweep", 20, 28, 9, 39, 78, 58, 250, .38, 27, HitboxShape.WIDE),
        78, "cursed_villager", 1.5,
    ),
    "tide_acolyte": EnemyArchetype(
        "tide_acolyte", "Tide Acolyte", 215, 21, 64, 195, 315, 54,
        _attack("Drowned Verse", 21, 24, 8, 37, 76, 52, 225, .35, 25),
        84, "cursed_villager", 1.5,
    ),
    "drowned_retainer": EnemyArchetype(
        "drowned_retainer", "Drowned Retainer", 245, 23, 55, 190, 310, 50,
        _attack("Saltwater Thrust", 23, 26, 8, 38, 80, 40, 255, .40, 27, HitboxShape.THRUST),
        92, "cursed_samurai", 1.10,
    ),
    "briar_lurker": EnemyArchetype(
        "briar_lurker", "Briar Lurker", 235, 22, 76, 205, 325, 58,
        _attack("Thorn Pursuit", 22, 20, 8, 34, 82, 36, 235, .36, 23, HitboxShape.THRUST),
        96, "forest_spirit", 1.10,
    ),
    "antler_shade": EnemyArchetype(
        "antler_shade", "Antler Shade", 265, 24, 70, 200, 320, 56,
        _attack("Borrowed Antlers", 24, 22, 9, 36, 86, 50, 260, .40, 25),
        104, "wraith_pack", 1.5,
    ),
    "oath_deserter": EnemyArchetype(
        "oath_deserter", "Oath Deserter", 275, 25, 74, 210, 335, 52,
        _attack("Broken Promise", 25, 21, 8, 35, 88, 42, 270, .42, 24, HitboxShape.THRUST),
        112, "bandit", 1.12,
    ),
    "edict_lancer": EnemyArchetype(
        "edict_lancer", "Edict Lancer", 305, 27, 62, 205, 330, 58,
        _attack("Royal Lance", 27, 25, 9, 37, 94, 44, 285, .44, 26, HitboxShape.THRUST),
        120, "cursed_samurai", 1.14,
    ),
    "memory_shade": EnemyArchetype(
        "memory_shade", "Memory Shade", 315, 28, 68, 215, 340, 60,
        _attack("Stolen Moment", 28, 25, 10, 39, 96, 62, 295, .45, 25, HitboxShape.WIDE),
        132, "cursed_villager", 1.6,
    ),
    "nameless_wraith": EnemyArchetype(
        "nameless_wraith", "Nameless Wraith", 345, 30, 80, 220, 345, 62,
        _attack("Faceless Feint", 30, 20, 9, 35, 100, 46, 310, .46, 23, HitboxShape.THRUST),
        140, "wraith_pack", 1.6,
    ),
    "abandoned_prior": EnemyArchetype(
        "abandoned_prior", "Abandoned Prior", 260, 19, 56, 210, 340, 64,
        _attack("Unspoken Litany", 19, 28, 10, 40, 92, 68, 280, .44, 28, HitboxShape.WIDE),
        120, "temple_shade", 1.14,
    ),
    "mossbound_warden": EnemyArchetype(
        "mossbound_warden", "Mossbound Warden", 300, 21, 60, 215, 345, 60,
        _attack("Rootbound Oath", 21, 24, 9, 38, 96, 58, 290, .45, 26),
        135, "forest_spirit", 1.16,
    ),
    "furnace_oni": EnemyArchetype(
        "furnace_oni", "Furnace Oni", 340, 24, 52, 220, 350, 66,
        _attack("Furnace Hammer", 24, 31, 11, 42, 104, 76, 330, .50, 30, HitboxShape.WIDE),
        155, "oni_minion", 1.9,
    ),
    "cinder_judge": EnemyArchetype(
        "cinder_judge", "Cinder Judge", 380, 26, 58, 225, 355, 62,
        _attack("Ember Edict", 26, 24, 10, 38, 110, 52, 340, .48, 27, HitboxShape.THRUST),
        170, "temple_shade", 1.18,
    ),
    "salt_oracle": EnemyArchetype(
        "salt_oracle", "Salt Oracle", 420, 28, 54, 225, 355, 66,
        _attack("Brine Prophecy", 28, 27, 11, 40, 112, 70, 340, .50, 28),
        190, "wraith_pack", 1.85,
    ),
    "flood_confessor": EnemyArchetype(
        "flood_confessor", "Flood Confessor", 460, 30, 60, 230, 360, 64,
        _attack("Confessional Tide", 30, 29, 11, 41, 118, 74, 355, .52, 29, HitboxShape.WIDE),
        205, "temple_shade", 1.20,
    ),
    "rootbound_mother": EnemyArchetype(
        "rootbound_mother", "Rootbound Mother", 500, 31, 58, 235, 365, 68,
        _attack("Briar Snare", 31, 25, 11, 40, 120, 72, 360, .52, 27),
        225, "forest_spirit", 1.20,
    ),
    "pale_hunter": EnemyArchetype(
        "pale_hunter", "Pale Hunter", 540, 33, 76, 240, 370, 64,
        _attack("Pale Pursuit", 33, 21, 10, 36, 124, 54, 370, .50, 25, HitboxShape.THRUST),
        245, "wraith", 1.20,
    ),
    "silent_general": EnemyArchetype(
        "silent_general", "Silent General", 580, 34, 56, 245, 375, 66,
        _attack("Silent Decree", 34, 30, 12, 42, 128, 82, 390, .55, 29, HitboxShape.WIDE),
        265, "cursed_samurai", 1.22,
    ),
    "throne_breaker": EnemyArchetype(
        "throne_breaker", "Throne Breaker", 620, 36, 62, 250, 380, 68,
        _attack("Sundering Edict", 36, 26, 11, 40, 132, 58, 410, .56, 28, HitboxShape.THRUST),
        285, "cursed_samurai", 1.24,
    ),
    "identity_devourer": EnemyArchetype(
        "identity_devourer", "Identity Devourer", 660, 38, 60, 255, 385, 70,
        _attack("Devoured Identity", 38, 29, 12, 43, 136, 88, 420, .58, 28, HitboxShape.WIDE),
        310, "oni_brute", 1.24,
    ),
    "last_witness": EnemyArchetype(
        "last_witness", "Last Witness", 700, 40, 72, 260, 390, 66,
        _attack("Final Recollection", 40, 24, 11, 39, 142, 62, 430, .58, 26, HitboxShape.THRUST),
        335, "wraith", 1.26,
    ),
    "hollow_bell_keeper": EnemyArchetype(
        "hollow_bell_keeper", "Hollow Bell Keeper", 340, 23, 62, 220, 350, 62,
        _attack("Hollow Toll", 23, 26, 10, 39, 108, 70, 320, .48, 27, HitboxShape.WIDE),
        160, "temple_shade", 1.18,
    ),
    "ash_procession_leader": EnemyArchetype(
        "ash_procession_leader", "Ash Procession Leader", 440, 29, 60, 235, 365, 68,
        _attack("Processional Hammer", 29, 30, 12, 42, 126, 84, 380, .54, 30, HitboxShape.WIDE),
        205, "oni_brute", 1.22,
    ),
    "undertide_matron": EnemyArchetype(
        "undertide_matron", "Undertide Matron", 520, 33, 58, 240, 370, 70,
        _attack("Undertide Lament", 33, 28, 12, 42, 132, 86, 390, .55, 29),
        # 1.5 on the boss path lands the painted ghost at the ~100px height
        # the shared wraith strip used to render at.
        235, "undertide_matron", 1.5,
    ),
    "widow_of_thorns": EnemyArchetype(
        "widow_of_thorns", "Widow of Thorns", 600, 35, 66, 245, 375, 72,
        _attack("Widow's Briar", 35, 26, 12, 41, 138, 80, 405, .56, 28),
        265, "forest_spirit", 1.22,
    ),
    "crimson_standard_bearer": EnemyArchetype(
        "crimson_standard_bearer", "Crimson Standard Bearer", 680, 38, 64, 250, 380, 74,
        _attack("Crimson Standard", 38, 28, 12, 42, 144, 84, 420, .57, 29, HitboxShape.WIDE),
        300, "cursed_villager", 1.75,
    ),
    "mirror_without_face": EnemyArchetype(
        "mirror_without_face", "Mirror Without a Face", 760, 42, 74, 260, 390, 72,
        _attack("Reflected Ruin", 42, 25, 12, 40, 150, 70, 440, .60, 27, HitboxShape.THRUST),
        350, "temple_shade", 1.28,
    ),
    "ashen_oni": EnemyArchetype(
        "ashen_oni", "Ashen Oni", 190, 19, 52, 190, 330, 68,
        _attack("Cinder Cleave", 19, 27, 8, 35, 76, 54, 245, .34, 26, HitboxShape.WIDE),
        120, "ashen_oni", 1.05,
    ),
    "weeping_bride": EnemyArchetype(
        "weeping_bride", "Weeping Bride", 225, 22, 55, 195, 335, 66,
        _attack("Veil of Tears", 22, 26, 8, 36, 78, 56, 240, .36, 26, HitboxShape.WIDE),
        155, "weeping_bride", 1.05,
    ),
    "hollow_stalker": EnemyArchetype(
        "hollow_stalker", "Hollow Stalker", 270, 25, 82, 210, 345, 64,
        _attack("Shadow Feint", 25, 19, 8, 32, 82, 44, 255, .38, 23, HitboxShape.THRUST),
        190, "hollow_stalker", 1.05,
    ),
    "fallen_shogun": EnemyArchetype(
        "fallen_shogun", "Fallen Shogun", 340, 29, 62, 210, 345, 62,
        _attack("Royal Edict", 29, 23, 9, 35, 86, 52, 275, .42, 25, HitboxShape.ARC),
        260, "fallen_shogun", 1.05,
    ),
    "nameless_one": EnemyArchetype(
        "nameless_one", "Nameless One", 420, 34, 70, 220, 355, 68,
        _attack("Nameless Cut", 34, 21, 9, 34, 90, 54, 290, .44, 24, HitboxShape.ARC),
        400, "nameless_one", 1.08,
    ),
}


_GUARDIAN_PHASES = {
    "ashen_oni": (
        BossPhase(.50, _attack("Infernal Sweep", 26, 16, 11, 28, 106, 80, 320, .5, 17, HitboxShape.WIDE),
                  "The Ashen Oni erupts in cursed flame!", 1.18),
    ),
    "weeping_bride": (
        BossPhase(.66, _attack("Tidal Lament", 27, 22, 11, 34, 104, 78, 295, .48, 23, HitboxShape.WIDE),
                  "The Weeping Bride calls a drowning tide.", 1.08),
        BossPhase(.33, _attack("Rite of the Deep", 32, 17, 12, 31, 118, 92, 335, .54, 19, HitboxShape.WIDE),
                  "Every stolen name becomes a blade.", 1.18),
    ),
    "hollow_stalker": (
        BossPhase(.66, _attack("Hollow Feint", 30, 14, 9, 30, 94, 50, 300, .44, 20, HitboxShape.THRUST),
                  "The Hollow Stalker slips between heartbeats.", 1.2, 74),
        BossPhase(.33, _attack("A Hundred Footsteps", 35, 12, 10, 29, 112, 62, 345, .52, 18, HitboxShape.ARC),
                  "The forest closes around its hunter.", 1.28, 92),
    ),
    "fallen_shogun": (
        BossPhase(.66, _attack("Iron Stance", 33, 18, 10, 31, 98, 64, 315, .48, 21, HitboxShape.WIDE),
                  "The Fallen Shogun abandons ceremony.", 1.16),
        BossPhase(.33, _attack("Empty Throne", 39, 14, 12, 32, 122, 82, 365, .58, 18, HitboxShape.WIDE),
                  "The court echoes with one final decree.", 1.28),
    ),
    "nameless_one": (
        BossPhase(.66, _attack("Borrowed Visage", 39, 16, 10, 31, 106, 64, 325, .5, 20, HitboxShape.ARC),
                  "The Nameless One wears your next movement.", 1.18, 80),
        BossPhase(.33, _attack("World Without Names", 45, 13, 13, 34, 132, 94, 390, .62, 17, HitboxShape.WIDE),
                  "The last mask opens. Nothing remains unnamed.", 1.3, 105),
    ),
}


_SIDE_BOSS_PHASES = {
    "abandoned_prior": (
        BossPhase(.50, _attack("Final Unspoken Litany", 25, 18, 11, 32, 108, 80, 330, .52, 22, HitboxShape.WIDE),
                  "The abandoned prior refuses to let the unfinished prayer die.", 1.12),
    ),
    "mossbound_warden": (
        BossPhase(.50, _attack("Rootbound Oath", 28, 17, 11, 32, 116, 74, 350, .55, 21),
                  "Roots close around the warden's unbroken oath.", 1.15, 50),
    ),
    "hollow_bell_keeper": (
        BossPhase(.50, _attack("Bell of Empty Names", 30, 16, 12, 33, 126, 88, 360, .56, 21, HitboxShape.WIDE),
                  "The hollow bell sounds for every name it swallowed.", 1.16, 58),
    ),
    "furnace_oni": (
        BossPhase(.50, _attack("White Furnace", 32, 20, 12, 34, 124, 90, 380, .58, 24, HitboxShape.WIDE),
                  "The furnace oni feeds the last unbroken coal to its rage.", 1.14),
    ),
    "cinder_judge": (
        BossPhase(.50, _attack("Final Ember Edict", 35, 18, 12, 33, 128, 66, 390, .56, 22, HitboxShape.THRUST),
                  "The Cinder Judge delivers a verdict no survivor can appeal.", 1.18, 60),
    ),
    "ash_procession_leader": (
        BossPhase(.66, _attack("March of Ash", 35, 22, 13, 35, 136, 86, 395, .57, 24, HitboxShape.WIDE),
                  "The ash procession advances over the living.", 1.12),
        BossPhase(.33, _attack("Cremation Procession", 41, 18, 14, 36, 148, 96, 425, .62, 21, HitboxShape.WIDE),
                  "The last standard falls, and the furnace answers.", 1.22, 70),
    ),
    "salt_oracle": (
        BossPhase(.66, _attack("Rising Tide", 34, 21, 12, 36, 128, 82, 370, .54, 24),
                  "The Salt Oracle calls the river back to the temple.", 1.10),
        BossPhase(.33, _attack("Names for Salt", 40, 16, 13, 34, 142, 94, 400, .60, 20),
                  "Every unpaid debt becomes another name in the brine.", 1.20, 70),
    ),
    "flood_confessor": (
        BossPhase(.66, _attack("Confessional Undertow", 37, 20, 13, 36, 136, 88, 390, .57, 23, HitboxShape.WIDE),
                  "The Flood Confessor demands a sin for every survivor.", 1.12),
        BossPhase(.33, _attack("Absolution by Drowning", 43, 17, 14, 35, 150, 98, 420, .62, 20, HitboxShape.WIDE),
                  "The confession ends beneath a wall of black water.", 1.22, 78),
    ),
    "undertide_matron": (
        BossPhase(.66, _attack("Undertide Procession", 40, 22, 14, 37, 144, 90, 405, .58, 24, HitboxShape.WIDE),
                  "The Undertide Matron gathers the drowned into her procession.", 1.12),
        BossPhase(.33, _attack("No More Fare", 46, 18, 15, 36, 156, 102, 435, .63, 20, HitboxShape.WIDE),
                  "The final ferry leaves with every remembered name.", 1.24, 84),
    ),
    "rootbound_mother": (
        BossPhase(.50, _attack("Briar Snare", 38, 18, 13, 35, 138, 84, 395, .57, 23),
                  "The Rootbound Mother seals every trail with living thorn.", 1.14, 60),
    ),
    "pale_hunter": (
        BossPhase(.66, _attack("Hollow Feint", 40, 15, 12, 33, 136, 62, 405, .56, 22, HitboxShape.THRUST),
                  "The Pale Hunter slips between two footprints.", 1.20, 78),
        BossPhase(.33, _attack("A Hundred Footsteps", 47, 13, 14, 34, 154, 82, 445, .63, 19),
                  "The forest closes around its final hunter.", 1.28, 96),
    ),
    "widow_of_thorns": (
        BossPhase(.66, _attack("Widow's Lament", 43, 20, 14, 36, 146, 90, 415, .59, 24),
                  "The Widow of Thorns mourns every traveler she has taken.", 1.14),
        BossPhase(.33, _attack("Forest of Mourning", 50, 17, 15, 37, 162, 104, 455, .65, 20),
                  "The whole forest becomes her funeral veil.", 1.24, 92),
    ),
    "silent_general": (
        BossPhase(.66, _attack("Iron Stance", 42, 19, 14, 36, 142, 88, 420, .59, 24, HitboxShape.WIDE),
                  "The Silent General abandons ceremony and siege protocol.", 1.14),
        BossPhase(.33, _attack("Empty Throne", 49, 16, 15, 37, 158, 100, 450, .64, 20, HitboxShape.WIDE),
                  "The court answers its general with one final decree.", 1.24, 82),
    ),
    "throne_breaker": (
        BossPhase(.50, _attack("Sundering Edict", 45, 18, 14, 36, 146, 70, 435, .60, 23, HitboxShape.THRUST),
                  "The Throne Breaker tears the edict in two.", 1.18, 86),
    ),
    "crimson_standard_bearer": (
        BossPhase(.66, _attack("Crimson Oath", 47, 21, 15, 38, 152, 92, 440, .61, 24, HitboxShape.WIDE),
                  "The crimson standard advances beneath an oath of ash.", 1.16),
        BossPhase(.33, _attack("Standard of the Empty Court", 54, 18, 16, 39, 168, 108, 470, .66, 20, HitboxShape.WIDE),
                  "No court remains to obey the falling standard.", 1.26, 94),
    ),
    "identity_devourer": (
        BossPhase(.66, _attack("Borrowed Visage", 47, 18, 14, 36, 148, 78, 445, .61, 23, HitboxShape.THRUST),
                  "The Identity Devourer wears your next movement.", 1.18, 86),
        BossPhase(.33, _attack("World Without Identity", 55, 16, 16, 38, 172, 108, 475, .66, 20, HitboxShape.WIDE),
                  "The devoured names claw their way back into the world.", 1.28, 104),
    ),
    "last_witness": (
        BossPhase(.66, _attack("Final Recollection", 49, 18, 14, 37, 154, 74, 450, .62, 23, HitboxShape.THRUST),
                  "The Last Witness remembers the moment you arrived.", 1.20, 90),
        BossPhase(.33, _attack("No Witness Remains", 57, 15, 16, 39, 176, 96, 485, .68, 19, HitboxShape.WIDE),
                  "The last memory closes around the final witness.", 1.28, 110),
    ),
    "mirror_without_face": (
        BossPhase(.66, _attack("Reflected Ruin", 51, 18, 15, 38, 160, 82, 460, .63, 23, HitboxShape.THRUST),
                  "The mirror shows a victory that never happened.", 1.20, 96),
        BossPhase(.33, _attack("World Without Reflection", 59, 16, 17, 40, 182, 110, 490, .69, 19, HitboxShape.WIDE),
                  "The final reflection shatters, leaving nothing to imitate.", 1.30, 116),
    ),
}


SPAWNS: list[EncounterSpawn] = []


def _line(region: str, archetype: str, count: int, start_x: int = 200, step: int = 112) -> None:
    for index in range(count):
        x = start_x + index * step
        y = 642 + ((index * 47) % 121) - 60
        SPAWNS.append(EncounterSpawn(f"{region}_{archetype}_{index + 1:02d}", region, archetype, x, y))


_line("kagehama", "wraith", 8)
SPAWNS[0] = EncounterSpawn("kagehama_cedar_wraith", "kagehama_village", "wraith", 850, 420)
for spawn in SPAWNS[1:]:
    SPAWNS[SPAWNS.index(spawn)] = replace(spawn, region="kagehama_village")
_line("burning_village", "bandit", 5, 250, 132)
_line("burning_village", "cursed_samurai", 5, 315, 136)
_line("drowned_temple", "temple_shade", 8, 220, 126)
_line("drowned_temple", "cursed_samurai", 4, 290, 172)
_line("cedar_forest", "forest_spirit", 8, 220, 126)
_line("cedar_forest", "wraith", 6, 280, 151)
_line("kurogane_castle", "bandit", 6, 220, 132)
_line("kurogane_castle", "cursed_samurai", 6, 280, 138)
_line("kurogane_castle", "oni_brute", 2, 440, 260)
_line("realm_between_worlds", "temple_shade", 6, 230, 146)
_line("realm_between_worlds", "wraith", 4, 300, 191)
_line("realm_between_worlds", "forest_spirit", 2, 470, 310)

_SIDE_STANDARD_PLACEMENTS = (
    ("kagehama_village", "shade_stalker", ((384, 576), (2032, 576), (2304, 576), (480, 1584), (2160, 1584), (1192, 1056))),
    ("kagehama_village", "grave_acolyte", ((480, 624), (2144, 624), (320, 1536), (2032, 1536), (2288, 1536), (1320, 1104))),
    ("burning_village", "ember_raider", ((384, 560), (2032, 576), (2288, 576), (480, 1584), (2160, 1584), (1192, 1056))),
    ("burning_village", "ash_burner", ((512, 608), (2160, 624), (352, 1536), (2032, 1536), (2288, 1536), (1320, 1104))),
    ("drowned_temple", "tide_acolyte", ((304, 512), (2032, 576), (2288, 576), (480, 1584), (2160, 1584), (1192, 1056))),
    ("drowned_temple", "drowned_retainer", ((528, 624), (2160, 624), (352, 1536), (2032, 1536), (2288, 1536), (1320, 1104))),
    ("cedar_forest", "briar_lurker", ((256, 512), (2032, 576), (2288, 576), (480, 1584), (2160, 1584), (1192, 1056))),
    ("cedar_forest", "antler_shade", ((496, 608), (2160, 624), (352, 1536), (2032, 1536), (2288, 1536), (1320, 1104))),
    ("kurogane_castle", "oath_deserter", ((320, 512), (2032, 576), (2288, 576), (480, 1584), (2160, 1584), (1192, 1056))),
    ("kurogane_castle", "edict_lancer", ((496, 608), (2160, 624), (352, 1536), (2032, 1536), (2288, 1536), (1320, 1104))),
    ("realm_between_worlds", "memory_shade", ((352, 512), (2032, 576), (2288, 576), (480, 1584), (2160, 1584), (1192, 1056))),
    ("realm_between_worlds", "nameless_wraith", ((432, 672), (2160, 624), (352, 1536), (2032, 1536), (2288, 1536), (1320, 1104))),
)
for region, archetype_id, positions in _SIDE_STANDARD_PLACEMENTS:
    id_prefix = "kagehama" if region == "kagehama_village" else region
    for index, (x, y) in enumerate(positions, 1):
        SPAWNS.append(EncounterSpawn(
            f"{id_prefix}_{archetype_id}_{index:02d}", region, archetype_id, x, y,
        ))

_CASEFILE_OFFSETS = (
    (96, 0), (-96, 0), (0, 96), (0, -96),
    (96, 96), (-96, 96), (96, -96), (-96, -96),
    (192, 0), (-192, 0), (0, 288), (0, -192),
)
_CASEFILE_STANDARD_PLACEMENTS = (
    ("kagehama_village", "shade_stalker", "grave_acolyte", 7, 464, 356),
    ("kagehama_village", "shade_stalker", "grave_acolyte", 13, 1984, 484),
    ("kagehama_village", "shade_stalker", "grave_acolyte", 19, 464, 1252),
    ("kagehama_village", "shade_stalker", "grave_acolyte", 25, 2240, 1284),
    ("kagehama_village", "shade_stalker", "grave_acolyte", 31, 1488, 836),
    ("kagehama_village", "shade_stalker", "grave_acolyte", 37, 880, 1156),
    ("burning_village", "ember_raider", "ash_burner", 7, 752, 356),
    ("burning_village", "ember_raider", "ash_burner", 13, 2240, 324),
    ("burning_village", "ember_raider", "ash_burner", 19, 464, 1220),
    ("burning_village", "ember_raider", "ash_burner", 25, 2240, 1284),
    ("burning_village", "ember_raider", "ash_burner", 31, 1584, 932),
    ("burning_village", "ember_raider", "ash_burner", 37, 880, 1156),
    ("drowned_temple", "tide_acolyte", "drowned_retainer", 7, 672, 960),
    ("drowned_temple", "tide_acolyte", "drowned_retainer", 13, 2240, 324),
    ("drowned_temple", "tide_acolyte", "drowned_retainer", 19, 560, 1284),
    ("drowned_temple", "tide_acolyte", "drowned_retainer", 25, 2240, 1284),
    ("drowned_temple", "tide_acolyte", "drowned_retainer", 31, 1520, 868),
    ("drowned_temple", "tide_acolyte", "drowned_retainer", 37, 1328, 1472),
    ("cedar_forest", "briar_lurker", "antler_shade", 7, 736, 1056),
    ("cedar_forest", "briar_lurker", "antler_shade", 13, 2240, 324),
    ("cedar_forest", "briar_lurker", "antler_shade", 19, 560, 1284),
    ("cedar_forest", "briar_lurker", "antler_shade", 25, 2240, 1284),
    ("cedar_forest", "briar_lurker", "antler_shade", 31, 1584, 1124),
    ("cedar_forest", "briar_lurker", "antler_shade", 37, 1328, 1472),
    ("kurogane_castle", "oath_deserter", "edict_lancer", 7, 640, 960),
    ("kurogane_castle", "oath_deserter", "edict_lancer", 13, 2240, 324),
    ("kurogane_castle", "oath_deserter", "edict_lancer", 19, 560, 1284),
    ("kurogane_castle", "oath_deserter", "edict_lancer", 25, 2240, 1284),
    ("kurogane_castle", "oath_deserter", "edict_lancer", 31, 1584, 1028),
    ("kurogane_castle", "oath_deserter", "edict_lancer", 37, 1328, 1472),
    ("realm_between_worlds", "memory_shade", "nameless_wraith", 7, 640, 1024),
    ("realm_between_worlds", "memory_shade", "nameless_wraith", 13, 2240, 324),
    ("realm_between_worlds", "memory_shade", "nameless_wraith", 19, 560, 1284),
    ("realm_between_worlds", "memory_shade", "nameless_wraith", 25, 2240, 1284),
    ("realm_between_worlds", "memory_shade", "nameless_wraith", 31, 1616, 996),
    ("realm_between_worlds", "memory_shade", "nameless_wraith", 37, 1360, 1472),
)
for region, primary, secondary, start_index, x, y in _CASEFILE_STANDARD_PLACEMENTS:
    id_prefix = "kagehama" if region == "kagehama_village" else region
    for offset, (offset_x, offset_y) in enumerate(_CASEFILE_OFFSETS):
        archetype_id = primary if offset % 2 == 0 else secondary
        index = start_index + offset // 2
        SPAWNS.append(EncounterSpawn(
            f"{id_prefix}_{archetype_id}_{index:02d}",
            region,
            archetype_id,
            x + offset_x,
            y + offset_y,
        ))

_SIDE_BOSS_PLACEMENTS = (
    ("kagehama_abandoned_prior", "kagehama_village", "abandoned_prior", 592, 608),
    ("kagehama_mossbound_warden", "kagehama_village", "mossbound_warden", 624, 1536),
    ("kagehama_hollow_bell_keeper", "kagehama_village", "hollow_bell_keeper", 1448, 1056),
    ("burning_village_furnace_oni", "burning_village", "furnace_oni", 624, 512),
    ("burning_village_cinder_judge", "burning_village", "cinder_judge", 608, 1536),
    ("burning_village_ash_procession_leader", "burning_village", "ash_procession_leader", 1448, 1056),
    ("drowned_temple_salt_oracle", "drowned_temple", "salt_oracle", 672, 576),
    ("drowned_temple_flood_confessor", "drowned_temple", "flood_confessor", 608, 1536),
    ("drowned_temple_undertide_matron", "drowned_temple", "undertide_matron", 1448, 1056),
    ("cedar_forest_rootbound_mother", "cedar_forest", "rootbound_mother", 656, 576),
    ("cedar_forest_pale_hunter", "cedar_forest", "pale_hunter", 608, 1536),
    ("cedar_forest_widow_of_thorns", "cedar_forest", "widow_of_thorns", 1448, 1056),
    ("kurogane_castle_silent_general", "kurogane_castle", "silent_general", 624, 528),
    ("kurogane_castle_throne_breaker", "kurogane_castle", "throne_breaker", 608, 1536),
    ("kurogane_castle_crimson_standard_bearer", "kurogane_castle", "crimson_standard_bearer", 1448, 1056),
    ("realm_between_worlds_identity_devourer", "realm_between_worlds", "identity_devourer", 608, 624),
    ("realm_between_worlds_last_witness", "realm_between_worlds", "last_witness", 608, 1536),
    ("realm_between_worlds_mirror_without_face", "realm_between_worlds", "mirror_without_face", 1448, 1056),
)
for encounter_id, region, archetype_id, x, y in _SIDE_BOSS_PLACEMENTS:
    SPAWNS.append(EncounterSpawn(
        encounter_id, region, archetype_id, x, y, "miniboss",
        _SIDE_BOSS_PHASES[archetype_id],
    ))

_MINIBOSSES = (
    ("bell_warden", "kagehama_village", 408, 738),
    ("cinder_captain", "burning_village", 520, 390),
    ("ash_foreman", "burning_village", 1020, 960),
    ("rite_keeper", "drowned_temple", 600, 410),
    ("tide_warden", "drowned_temple", 1260, 980),
    ("thorn_mother", "cedar_forest", 540, 1000),
    ("hollow_watcher", "cedar_forest", 1210, 410),
    ("gate_captain", "kurogane_castle", 610, 430),
    ("siege_lord", "kurogane_castle", 1030, 1030),
    ("throne_echo", "kurogane_castle", 1370, 420),
    ("memory_jailer", "realm_between_worlds", 590, 440),
    ("faceless_twin", "realm_between_worlds", 1260, 1010),
)
for archetype, region, x, y in _MINIBOSSES:
    SPAWNS.append(EncounterSpawn(archetype, region, archetype, x, y, "miniboss"))

_GUARDIANS = (
    ("guardian_ashen_oni", "burning_village", "ashen_oni"),
    ("guardian_weeping_bride", "drowned_temple", "weeping_bride"),
    ("guardian_hollow_stalker", "cedar_forest", "hollow_stalker"),
    ("guardian_fallen_shogun", "kurogane_castle", "fallen_shogun"),
    ("guardian_nameless_one", "realm_between_worlds", "nameless_one"),
)
for encounter_id, region, archetype in _GUARDIANS:
    SPAWNS.append(EncounterSpawn(
        encounter_id, region, archetype, 1160, 565, "guardian", _GUARDIAN_PHASES[archetype],
    ))

VILLAGE_SPAWN_RELOCATIONS = {
    "kagehama_cedar_wraith": (32, 64),
    "kagehama_wraith_02": (176, 64),
    "kagehama_wraith_03": (320, 64),
    "kagehama_wraith_04": (464, 64),
    "kagehama_wraith_05": (608, 64),
    "kagehama_wraith_06": (752, 64),
    "kagehama_wraith_07": (896, 64),
    "kagehama_wraith_08": (1040, 64),
    "kagehama_shade_stalker_01": (1184, 64),
    "kagehama_shade_stalker_02": (1328, 64),
    "kagehama_shade_stalker_03": (1472, 64),
    "kagehama_shade_stalker_04": (1616, 64),
    "kagehama_shade_stalker_05": (1760, 64),
    "kagehama_shade_stalker_06": (1904, 64),
    "kagehama_grave_acolyte_01": (2048, 64),
    "kagehama_grave_acolyte_02": (2192, 64),
    "kagehama_grave_acolyte_03": (2336, 64),
    "kagehama_grave_acolyte_04": (2480, 64),
    "kagehama_grave_acolyte_05": (1904, 208),
    "kagehama_grave_acolyte_06": (2048, 208),
    "kagehama_shade_stalker_07": (2192, 208),
    "kagehama_grave_acolyte_07": (2336, 208),
    "kagehama_shade_stalker_08": (2480, 208),
    "kagehama_grave_acolyte_08": (1904, 352),
    "kagehama_shade_stalker_09": (2048, 352),
    "kagehama_grave_acolyte_09": (2336, 352),
    "kagehama_shade_stalker_10": (2480, 352),
    "kagehama_grave_acolyte_10": (1904, 496),
    "kagehama_shade_stalker_11": (2192, 496),
    "kagehama_grave_acolyte_11": (2336, 496),
    "kagehama_shade_stalker_12": (2480, 496),
    "kagehama_grave_acolyte_12": (1904, 640),
    "kagehama_shade_stalker_13": (2048, 640),
    "kagehama_grave_acolyte_13": (2336, 640),
    "kagehama_shade_stalker_14": (2480, 640),
    "kagehama_grave_acolyte_14": (1904, 784),
    "kagehama_shade_stalker_15": (2048, 784),
    "kagehama_grave_acolyte_15": (2192, 784),
    "kagehama_shade_stalker_16": (2336, 784),
    "kagehama_grave_acolyte_16": (2480, 784),
    "kagehama_shade_stalker_17": (1904, 928),
    "kagehama_grave_acolyte_17": (2048, 928),
    "kagehama_shade_stalker_18": (2192, 928),
    "kagehama_grave_acolyte_18": (2336, 928),
    "kagehama_shade_stalker_19": (2480, 928),
    "kagehama_grave_acolyte_19": (1904, 1072),
    "kagehama_shade_stalker_20": (2048, 1072),
    "kagehama_grave_acolyte_20": (2192, 1072),
    "kagehama_shade_stalker_21": (2336, 1072),
    "kagehama_grave_acolyte_21": (2480, 1072),
    "kagehama_shade_stalker_22": (1904, 1216),
    "kagehama_grave_acolyte_22": (2048, 1216),
    "kagehama_shade_stalker_23": (2336, 1216),
    "kagehama_grave_acolyte_23": (2480, 1216),
    "kagehama_shade_stalker_24": (1904, 1360),
    "kagehama_grave_acolyte_24": (2192, 1360),
    "kagehama_shade_stalker_25": (2480, 1360),
    "kagehama_grave_acolyte_25": (1904, 1504),
    "kagehama_shade_stalker_26": (2048, 1504),
    "kagehama_grave_acolyte_26": (2336, 1504),
    "kagehama_shade_stalker_27": (2480, 1504),
    "kagehama_grave_acolyte_27": (32, 1648),
    "kagehama_shade_stalker_28": (176, 1648),
    "kagehama_grave_acolyte_28": (320, 1648),
    "kagehama_shade_stalker_29": (464, 1648),
    "kagehama_grave_acolyte_29": (608, 1648),
    "kagehama_shade_stalker_30": (752, 1648),
    "kagehama_grave_acolyte_30": (896, 1648),
    "kagehama_shade_stalker_31": (1040, 1648),
    "kagehama_grave_acolyte_31": (1184, 1648),
    "kagehama_shade_stalker_32": (1328, 1648),
    "kagehama_grave_acolyte_32": (1472, 1648),
    "kagehama_shade_stalker_33": (1616, 1648),
    "kagehama_grave_acolyte_33": (1760, 1648),
    "kagehama_shade_stalker_34": (1904, 1648),
    "kagehama_grave_acolyte_34": (2048, 1648),
    "kagehama_shade_stalker_35": (2192, 1648),
    "kagehama_grave_acolyte_35": (2336, 1648),
    "kagehama_shade_stalker_36": (2480, 1648),
    "kagehama_grave_acolyte_36": (32, 1792),
    "kagehama_shade_stalker_37": (176, 1792),
    "kagehama_grave_acolyte_37": (320, 1792),
    "kagehama_shade_stalker_38": (464, 1792),
    "kagehama_grave_acolyte_38": (608, 1792),
    "kagehama_shade_stalker_39": (752, 1792),
    "kagehama_grave_acolyte_39": (896, 1792),
    "kagehama_shade_stalker_40": (1040, 1792),
    "kagehama_grave_acolyte_40": (1184, 1792),
    "kagehama_shade_stalker_41": (1328, 1792),
    "kagehama_grave_acolyte_41": (1616, 1792),
    "kagehama_shade_stalker_42": (1760, 1792),
    "kagehama_grave_acolyte_42": (1904, 1792),
    "kagehama_abandoned_prior": (2048, 1792),
    "kagehama_mossbound_warden": (2192, 1792),
    "kagehama_hollow_bell_keeper": (2336, 1792),
    "bell_warden": (2480, 1792),
    # The northern Burning Village home slides east to keep its walls off the
    # north escape, so this opponent steps clear of the rebuilt footprint.
    "burning_village_ash_burner_12": (832, 164),
}

# Keep the full settlement clear without removing encounters.
SPAWNS = tuple(
    replace(spawn, x=VILLAGE_SPAWN_RELOCATIONS[spawn.encounter_id][0],
            y=VILLAGE_SPAWN_RELOCATIONS[spawn.encounter_id][1])
    if spawn.encounter_id in VILLAGE_SPAWN_RELOCATIONS else spawn
    for spawn in SPAWNS
)
SPAWN_BY_ID = {spawn.encounter_id: spawn for spawn in SPAWNS}
GUARDIAN_BY_MASK_NAME = {
    "Ashen Oni": "guardian_ashen_oni",
    "Weeping Bride": "guardian_weeping_bride",
    "Hollow Stalker": "guardian_hollow_stalker",
    "Fallen Shogun": "guardian_fallen_shogun",
    "Nameless One": "guardian_nameless_one",
}


def spawns_for_region(region: str) -> tuple[EncounterSpawn, ...]:
    return tuple(spawn for spawn in SPAWNS if spawn.region == region)


def archetype(spawn: EncounterSpawn) -> EnemyArchetype:
    return ARCHETYPES[spawn.archetype_id]


def attack_for_phase(enemy_archetype: EnemyArchetype, phases: tuple[BossPhase, ...], health: int) -> BossPhase | None:
    for phase in phases:
        if health <= enemy_archetype.max_health * phase.health_ratio:
            return phase
    return None


class EncounterDirector:
    """Queues grouped opponents while RealtimeCombat stays strictly one-versus-one."""

    def __init__(self) -> None:
        self.queue: list[str] = []
        self.active_id: str | None = None

    def enqueue(self, encounter_ids: tuple[str, ...] | list[str]) -> None:
        for encounter_id in encounter_ids:
            if encounter_id not in SPAWN_BY_ID:
                raise ValueError(f"Unknown encounter '{encounter_id}'.")
            if encounter_id not in self.queue and encounter_id != self.active_id:
                self.queue.append(encounter_id)

    def begin_next(self) -> str | None:
        if self.active_id is not None or not self.queue:
            return None
        self.active_id = self.queue.pop(0)
        return self.active_id

    def complete_active(self) -> str | None:
        completed = self.active_id
        self.active_id = None
        return completed

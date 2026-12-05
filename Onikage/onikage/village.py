import random
from functools import lru_cache
from dataclasses import dataclass

import pygame

from onikage.art.effects.ground_shadows import draw_ground_shadow
from onikage.art.effects.village_atmosphere import VillageAtmosphere
from onikage.art.environments.village import (
    VILLAGE_HOUSE, draw_cedar_tree, draw_village_building,
    house_blocker, house_bounds, tree_base, tree_bounds,
)
from onikage.art.objects.village import draw_lantern_lighting, draw_village_object
from onikage.art.objects.region_props import (
    blit_grounded, draw_region_prop, grounded_origin, prop_metrics, region_depth_entries, sprite,
)
from onikage.art.tiles.edges import (EDGE_VARIANTS, NEIGHBOURS, neighbour_mask,
                                     road_edge_overlay, tile_variant)
from onikage.art.tiles.village import MAIN_STREET_ROWS, make_village_terrain
from onikage.art.ui.panels import item_icon
from onikage.enemy import Enemy
from onikage.enemy_ai import (
    ALERT_SOUND_SUSPICION,
    EnemyState,
    PerceptionContext,
    line_of_sight,
    sight_blockers,
)
from onikage.encounters import VILLAGE_SPAWN_RELOCATIONS, spawns_for_region
from onikage.masks import MaskManager, MaskType
from onikage.npc import NPC
from onikage.weapons import WeaponType


@dataclass
class WeaponPickup:
    weapon_type: WeaponType
    rect: pygame.Rect


@dataclass
class MaskPickup:
    mask_type: MaskType
    rect: pygame.Rect


TREE_GROUND_OFFSET = 7


# Sprite origins place each lantern's visible base on the current road verge.
# The reference lantern paints a 33px-wide plinth, so the base strip rather than
# its centre point has to clear the road.
VILLAGE_LANTERN_LAYOUT = (
    (260, 507), (500, 507), (1110, 507), (1370, 539),
    (260, 715), (500, 655), (1110, 620), (1370, 690),
)


@lru_cache(maxsize=8)
def _region_house_keepouts(region: str) -> tuple[tuple[int, int, int, int], ...]:
    """Ground a home may not swallow: quest markers and the enemies standing on them.

    A spawn's authored point sits above its feet, so the box starts below it and
    covers the footprint the enemy is drawn on.
    """
    try:
        from onikage.quest_content import QUEST_SITES
    except ImportError:
        return ()
    keepouts = [
        (x - 24, y - 24, 48, 48)
        for (site_region, _target), (x, y, _label, _description) in QUEST_SITES.items()
        if site_region == region
    ]
    keepouts.extend(
        (spawn.x - 6, spawn.y + 14, 44, 40)
        for spawn in spawns_for_region(region)
    )
    return tuple(keepouts)


@lru_cache(maxsize=64)
def _resolve_house_shift(cls, lot: tuple[int, int, int, int], name: str,
                         keepouts: tuple[tuple[int, int, int, int], ...]) -> tuple[int, int]:
    """Smallest offset that parks a home's painted silhouette clear of its routes.

    Candidates are stepped eight pixels at a time outward from the lot so a home
    slides the least distance that frees the street, in any direction, instead of
    drifting to whichever axis the search happens to try first. Targets are cleared
    in the same pass where the lot allows it; a home whose authored neighbourhood
    cannot hold it falls back to the routes alone and the target is the thing that
    has to move, which the placement tests enforce.
    """
    x, y, width, height = lot
    rect = pygame.Rect(x, y, width, height)
    bounds = pygame.Rect(0, 0, *cls.WORLD_SIZE)
    reserved = [pygame.Rect(*keep) for keep in keepouts]

    def blocker_at(dx: int, dy: int) -> pygame.Rect | None:
        blocker = house_blocker(rect, dx, dy, name)
        return blocker if bounds.contains(blocker) else None

    def off_road(blocker: pygame.Rect) -> bool:
        return not any(cls._is_road(*tile) for tile in cls._tiles_under(blocker))

    for stage in (True, False):
        for step in range(0, 128, 8):
            for dy in range(-step, step + 1, 8):
                span = step - abs(dy)
                for dx in ((-span, span) if span else (0,)):
                    blocker = blocker_at(dx, dy)
                    if blocker is None or not off_road(blocker):
                        continue
                    if stage and any(blocker.colliderect(keep) for keep in reserved):
                        continue
                    return dx, dy
    return 0, 0


class VillageWorld:
    """A small tile-based village with scenery, collision, and one sign."""

    TILE_SIZE = 32
    COLUMNS = 84
    ROWS = 60
    WORLD_SIZE = (COLUMNS * TILE_SIZE, ROWS * TILE_SIZE)
    REGION_ID = "kagehama_village"
    # Each chapter paints its own lots with its own homes; the settlement plan is
    # shared, the architecture is not. Kagehama's eight lots cycle the six homes the
    # reference pack supplies for it, so no two neighbours read as the same building.
    HOUSE_SPRITES = (
        VILLAGE_HOUSE,
        "kagehama_street_house_v2.png",
        "kagehama_house_merchant_v2.png",
        "kagehama_street_teahouse_v2.png",
        "kagehama_house_shop_v2.png",
        "kagehama_street_shrine_v2.png",
    )
    # Chapter exits are cut from the same reference pack as the scenery, so the travel
    # torii and each region's return arch read as built gates rather than interface.
    PASS_GATE_PROP = "kagehama_torii_v2.png"
    # Kagehama's road runs east to the map edge, so its travel arch stands at that
    # eastern exit rather than mid-settlement; chapters whose road ends sooner keep
    # the arch where their own route actually leaves the map.
    TRAVEL_GATE = pygame.Rect(2432, 544, 192, 160)
    PASS_GATE_ANCHOR = (2528, 640)
    RETURN_GATE_PROP: str | None = None
    # Keep enemy visuals out of the playable settlement and its southern approaches.
    SETTLEMENT_AREA = pygame.Rect(0, 238, 1792, 1234)
    ENEMY_LAYOUT_VERSION = 2

    def house_sprite(self, index: int) -> str:
        return self.HOUSE_SPRITES[index % len(self.HOUSE_SPRITES)]

    def __init__(self) -> None:
        self.atmosphere = VillageAtmosphere(self.WORLD_SIZE)
        self.show_scorched_pass_gate = True
        self.show_village_sign = True
        self.show_villager = True
        self.show_village_quests = True
        self.terrain = make_village_terrain(self.TILE_SIZE)
        # Straight road edges are built during loading so walking in never pays for them per frame.
        for mask in range(1, 16):
            for paved in (False, True):
                for variant in range(EDGE_VARIANTS):
                    self._road_edge_surface(mask, paved, variant)
        self.buildings = [
            pygame.Rect(160, 170, 190, 132),
            pygame.Rect(530, 130, 205, 145),
            pygame.Rect(1080, 180, 190, 135),
            pygame.Rect(1430, 280, 190, 145),
            pygame.Rect(300, 840, 220, 150),
            pygame.Rect(1130, 880, 230, 160),
            # Additional homes define the southern residential quarter.
            pygame.Rect(620, 1260, 190, 138),
            pygame.Rect(1390, 1430, 210, 150),
        ]
        self.house_shift = [
            self._house_shift(rect, self.house_sprite(index))
            for index, rect in enumerate(self.buildings)
        ]
        # Optional quest destinations: memorial tablet and market ledger. The
        # belt below is planted around them, so they are declared first.
        self.quest_sites = {
            "names_on_stone": ((890, 875), "The memorial names are clear again. A quiet bell answers from the shrine."),
            "merchants_lost_ledger": ((650, 930), "You recover the merchant's ledger. The missing supply names are written inside."),
        }
        self.trees = self._make_trees()
        # Keep the sign at its original map position, but collide only with
        # its two physical supports and ground footprint (not the board face).
        self.sign_position = (788, 574)
        self.sign_rect = pygame.Rect(794, 594, 24, 24)
        self.villager = NPC(
            970,
            590,
            "Hana, Village Keeper",
            (
                "You are the exile from the northern pass, aren't you? The shrine bells rang when you arrived.",
                "The old cedar forest has grown restless. Lights wander between the trees after sundown.",
                "Before you leave, would you offer a prayer at our village shrine? The people could use a little hope.",
            ),
        )
        self.shrine_rect = pygame.Rect(786, 710, 50, 39)
        self.enemies = self._create_enemies()
        self.active_enemy_ids: set[str] | None = None
        self.wraith = self.enemies[0]
        self.npcs = [self.villager]
        region = getattr(self, "REGION_ID", "kagehama_village")
        regional_npcs = {
            "kagehama_village": (
                NPC(650, 1010, "Jin, Traveling Merchant", (
                    "If you find a ledger near the southern cart, bring its story back to me.",
                    "A sharp blade is useful. A safe road is worth more.",
                )),
                NPC(1010, 810, "Masanori, Village Elder", (
                    "Count the lanterns before dusk. The forest dislikes an unlit path.",
                    "The cedar wraith predates every house here. Break its hold and the village can breathe.",
                )),
            ),
            "burning_village": (
                NPC(900, 510, "Jin, Traveling Merchant", (
                    "The register is still beneath the market awning. I will not leave until its names are read.",
                    "Recover the grain marks too. Every stolen bundle left someone hungry.",
                )),
                NPC(1020, 510, "Masanori, Village Elder", (
                    "I came back for one name and found a village of ash. Help me finish the memorial.",
                    "The Cinder Captain still guards the furnace road; the Ashen Oni waits beyond it.",
                )),
            ),
            "drowned_temple": (
                NPC(880, 510, "Jin, Traveling Merchant", (
                    "This wedding vow belongs at the river altar, not in a merchant's pack.",
                    "I crossed the flooded road for its owner. Find it, and let the river hear her name.",
                )),
                NPC(1000, 510, "Yurei, Name Keeper", (
                    "The river took our voices, not our names. Read the tablets before the Bride takes yours.",
                    "The Rite Keeper and Tide Warden must fall before the sanctuary will open.",
                )),
            ),
            "cedar_forest": (
                NPC(880, 510, "Masanori, Village Elder", (
                    "My hunters marked the safest paths before the spirits learned their names.",
                    "Break their arrows, gather the trail signs, and face the mother of thorns.",
                )),
                NPC(1020, 510, "Yurei, Forest Witness", (
                    "Do not follow every footstep. Some of them belong to those the forest kept.",
                    "Thorn Mother and the Hollow Watcher are only echoes. The Stalker itself is ahead.",
                )),
            ),
            "kurogane_castle": (
                NPC(1030, 510, "Masanori, Castle Warden", (
                    "I held this gate when the Shogun was flesh. Now I guard the memory of that oath.",
                    "Silence the Gate Captain, Siege Lord, and Throne Echo before facing the empty throne.",
                )),
            ),
            "realm_between_worlds": (
                NPC(1020, 510, "Hana's Echo", (
                    "You carried the names this far. Do not let the last mask choose who you are.",
                    "The Memory Jailer and Faceless Twin linger between worlds. Beyond them waits the Nameless One.",
                )),
            ),
        }
        self.npcs.extend(regional_npcs.get(region, ()))
        self.claimed_sites: set[str] = set()
        self.claimed_loot: set[str] = set()
        self.visible_quest_sites: set[str] = set()
        self.safe_position = getattr(self, "ENTRY_POINT", (755.0, 580.0))
        self.weapon_pickups = [
            WeaponPickup(WeaponType.YARI, pygame.Rect(1354, 682, 26, 22)),
        ]
        # Regional masks are awarded by their own guardian chapters, not
        # scattered as pickups in the starting village.
        self.mask_pickups: list[MaskPickup] = []
        # Lanterns sit on the verges, never in the walkable road footprint.
        # Their y values are sprite origins; the rendered ground contact is y + 33.
        self.decorations = [
            *((x, y, "lantern") for x, y in VILLAGE_LANTERN_LAYOUT),
            (790, 710, "shrine"),
            (490, 505, "barrel"),
            (990, 760, "barrel"),
            # Hand-placed village landmarks fill the expanded districts. Each
            # one stands on a grass verge: the sprites are wider than the turf
            # they touch, so the painted footprint is checked against the road
            # network rather than the anchor point alone.
            (390, 485, "market"),
            (1190, 485, "market"),
            (890, 875, "well"),
            (650, 930, "cart"),
            (1430, 1120, "tea_stall"),
            (976, 1500, "market"),
            (430, 1390, "garden"),
        ]
        self._load_quest_sites()
        self._refresh_scenery_obstacles()

    def _load_quest_sites(self) -> None:
        try:
            from onikage.quest_content import QUEST_SITES
        except ImportError:
            return
        region = getattr(self, "REGION_ID", "kagehama_village")
        for (site_region, site_id), (x, y, label, description) in QUEST_SITES.items():
            if site_region == region:
                self.quest_sites[site_id] = ((x, y), f"{label}: {description}")

    def _create_enemies(self) -> list[Enemy]:
        region = getattr(self, "REGION_ID", "kagehama_village")
        spawns = list(spawns_for_region(region))
        guardian = next((spawn for spawn in spawns if spawn.kind == "guardian"), None)
        if guardian is not None:
            spawns.remove(guardian)
            spawns.insert(0, guardian)
        elif spawns:
            village_wraith = next((spawn for spawn in spawns if spawn.encounter_id == "kagehama_cedar_wraith"), spawns[0])
            spawns.remove(village_wraith)
            spawns.insert(0, village_wraith)
        return [Enemy.from_spawn(spawn) for spawn in spawns]

    @property
    def visible_enemies(self) -> list[Enemy]:
        if self.active_enemy_ids is None:
            return self.enemies
        return [
            enemy for enemy in self.enemies
            if (enemy.health > 0 and enemy.spawn_id in self.active_enemy_ids)
            or (enemy.health <= 0 and not enemy.death_animation_finished)
        ]

    def set_active_enemy_ids(self, encounter_ids: set[str]) -> None:
        active_ids = set(encounter_ids)
        if active_ids == self.active_enemy_ids:
            return
        self.active_enemy_ids = active_ids
        self.sync_enemy_obstacles()

    def sync_enemy_obstacles(self) -> None:
        enemy_rects = {id(enemy.rect) for enemy in self.enemies}
        self.obstacles = [obstacle for obstacle in self.obstacles if id(obstacle) not in enemy_rects]
        self.obstacles.extend(enemy.rect for enemy in self.visible_enemies if enemy.health > 0)

    def update_ai(
        self,
        dt: float,
        player_rect: pygame.Rect,
        active_enemy: Enemy | None = None,
        context: PerceptionContext | None = None,
    ) -> list[tuple[Enemy, str]]:
        """Advance awareness for every visible enemy; return (enemy, sound) events."""
        if context is not None:
            context.blockers = sight_blockers(self.obstacles)
        for enemy in self.visible_enemies:
            if enemy is not active_enemy and enemy.health > 0:
                enemy.update(dt, player_rect, self.obstacles, context)
        for npc in self.npcs:
            npc.update(dt, player_rect)
        events: list[tuple[Enemy, str]] = []
        for enemy in self.visible_enemies:
            if enemy.alert_sound is not None:
                events.append((enemy, enemy.alert_sound))
                enemy.alert_sound = None
            if enemy.shout_pending:
                enemy.shout_pending = False
                events.extend(self._propagate_shout(enemy, context))
        self.sync_enemy_obstacles()
        return events

    def _propagate_shout(
        self, shouter: Enemy, context: PerceptionContext | None
    ) -> list[tuple[Enemy, str]]:
        """Explicit alert mechanic: only profiles with an alert radius call out."""
        events: list[tuple[Enemy, str]] = []
        radius = shouter.profile.alert_radius
        position = shouter.last_known_position
        if radius <= 0 or position is None:
            return events
        blockers = context.blockers if context is not None else []
        for enemy in self.visible_enemies:
            if enemy is shouter or enemy.health <= 0:
                continue
            if enemy.state in (EnemyState.HOSTILE, EnemyState.ALERT, EnemyState.DEFEATED):
                continue
            if enemy.center.distance_to(shouter.center) > radius:
                continue
            if not line_of_sight(shouter.center, enemy.center, blockers):
                continue
            enemy.receive_alert(position)
            events.append((enemy, ALERT_SOUND_SUSPICION))
        return events

    def emit_noise(self, position: pygame.Vector2, radius: float, cursed_only: bool = False) -> int:
        """Let nearby enemies hear a disturbance at ``position``."""
        heard = 0
        for enemy in self.visible_enemies:
            if enemy.hear(position, radius, cursed_only):
                heard += 1
        return heard

    def pending_engagement(self) -> Enemy | None:
        """A hostile enemy that has held Akihiro in reach long enough to strike."""
        for enemy in self.visible_enemies:
            if (
                enemy.state is EnemyState.HOSTILE
                and enemy.awakening <= 0
                and enemy.engage_time >= enemy.profile.engage_delay
            ):
                return enemy
        return None

    def dormant_guardians(self) -> list[Enemy]:
        return [
            enemy for enemy in self.visible_enemies
            if enemy.is_guardian and not enemy.awakened and enemy.health > 0
        ]

    def enemy_by_id(self, encounter_id: str) -> Enemy | None:
        return next((enemy for enemy in self.enemies if enemy.spawn_id == encounter_id), None)

    def snapshot(self) -> dict:
        return {
            "enemy_layout_version": self.ENEMY_LAYOUT_VERSION,
            "enemies": {enemy.spawn_id: enemy.to_dict() for enemy in self.enemies},
            "claimed_sites": sorted(self.claimed_sites),
            "claimed_loot": sorted(self.claimed_loot),
            "safe_position": [self.safe_position[0], self.safe_position[1]],
        }

    def restore_snapshot(self, data: dict) -> None:
        enemies = data.get("enemies", {})
        legacy_layout = data.get("enemy_layout_version") != self.ENEMY_LAYOUT_VERSION
        if isinstance(enemies, dict):
            for enemy in self.enemies:
                snapshot = enemies.get(enemy.spawn_id)
                if isinstance(snapshot, dict):
                    enemy.restore(snapshot)
                    relocated = VILLAGE_SPAWN_RELOCATIONS.get(enemy.spawn_id)
                    if legacy_layout and enemy.health > 0 and relocated is not None:
                        enemy.place_at(*relocated)
        self.claimed_sites = {site for site in data.get("claimed_sites", []) if isinstance(site, str)}
        self.claimed_loot = {loot for loot in data.get("claimed_loot", []) if isinstance(loot, str)}
        safe = data.get("safe_position", [755.0, 580.0])
        if isinstance(safe, list) and len(safe) == 2:
            try:
                self.safe_position = (max(0.0, min(self.WORLD_SIZE[0], float(safe[0]))),
                                      max(0.0, min(self.WORLD_SIZE[1], float(safe[1]))))
            except (TypeError, ValueError):
                pass
        self.sync_enemy_obstacles()

    def _refresh_scenery_obstacles(self) -> None:
        shrines = [
            pygame.Rect(x - 4, y + 34, 52, 10)
            for x, y, kind in self.decorations if kind == "shrine"
        ]
        self.shrine_rect = shrines[0].copy() if shrines else pygame.Rect(0, 0, 0, 0)
        self.obstacles = [
            *[house_blocker(rect, dx, dy, self.house_sprite(index))
              for index, (rect, (dx, dy))
              in enumerate(zip(self.buildings, self.house_shift))],
            *[pygame.Rect(x - 10, y + TREE_GROUND_OFFSET - 12, 20, 12)
              for x, y, _height in self.trees],
            *shrines,
            *(enemy.rect for enemy in self.visible_enemies if enemy.health > 0),
        ]
        if self.show_village_sign:
            self.obstacles.append(self.sign_rect.copy())
        if self.show_villager:
            self.obstacles.append(self.villager.rect.copy())
        self.obstacles.extend(npc.rect.copy() for npc in self.npcs if npc is not self.villager)

    @staticmethod
    def _tiles_under(rect: pygame.Rect):
        for row in range(max(0, rect.top) // VillageWorld.TILE_SIZE,
                         (max(0, rect.bottom) - 1) // VillageWorld.TILE_SIZE + 1):
            for column in range(max(0, rect.left) // VillageWorld.TILE_SIZE,
                                (max(0, rect.right) - 1) // VillageWorld.TILE_SIZE + 1):
                yield column, row

    @classmethod
    def _house_shift(cls, rect: pygame.Rect,
                     name: str = VILLAGE_HOUSE) -> tuple[int, int]:
        """Smallest nudge that keeps a home's silhouette off the routes.

        The reference houses are wider and far taller than the lots they stand on,
        so the footprint alone no longer proves the painted ground is clear. The
        silhouette is also what blocks the player, so a home that overhangs a path
        hides Akihiro while he walks it. Each chapter owns its own route network,
        so the search runs against the class being built.
        """
        return _resolve_house_shift(
            cls, rect.topleft + rect.size, name, _region_house_keepouts(cls.REGION_ID)
        )

    def _make_trees(self) -> list[tuple[int, int, int]]:
        randomizer = random.Random(37)
        trees: list[tuple[int, int, int]] = []
        house_areas = [
            pygame.Rect(100, 100, 300, 240),
            pygame.Rect(470, 60, 320, 280),
            pygame.Rect(1020, 110, 310, 260),
            pygame.Rect(1380, 220, 300, 270),
            pygame.Rect(150, 780, 340, 260),
            pygame.Rect(1080, 820, 340, 280),
        ]
        road_area = pygame.Rect(0, 515, 1792, 230)
        from onikage.quest_content import QUEST_SITES

        # A trunk in front of a quest marker reads as a wall to the player, so
        # the belt is planted around the story sites as well as around roads.
        site_bodies = [
            pygame.Rect(site[0] - 12, site[1] - 18, 24, 36)
            for (region, _target), site in QUEST_SITES.items()
            if region == "kagehama_village"
        ] + [
            pygame.Rect(position[0] - 12, position[1] - 18, 24, 36)
            for position, _text in self.quest_sites.values()
        ]
        # Populate the expanded outskirts as intentional woodland belts rather
        # than leaving the added world area as empty grass. Keep paths open.
        for _ in range(112):
            x = randomizer.randrange(44, VillageWorld.COLUMNS * VillageWorld.TILE_SIZE - 44)
            y = randomizer.randrange(48, VillageWorld.ROWS * VillageWorld.TILE_SIZE - 48)
            spot = pygame.Rect(x - 22, y - 22, 44, 44)
            if any(spot.colliderect(area) for area in house_areas) or spot.colliderect(road_area):
                continue
            if any(spot.colliderect(body) for body in site_bodies):
                continue
            # Reference canopies are far wider than the old 88px sheets, so the
            # ground band under the tree is kept clear of roads as well as the trunk.
            if any(VillageWorld._is_road(*tile) for tile in
                   VillageWorld._tiles_under(spot.union(tree_base(x, y)))):
                continue
            trees.append((x, y, randomizer.randrange(30, 48)))
        return trees

    def update(self, dt: float) -> None:
        self.atmosphere.update(dt)
        for enemy in self.enemies:
            enemy.update(dt)

    @property
    def elapsed(self) -> float:
        return self.atmosphere.elapsed

    def draw(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        player_y: int | None = None,
    ) -> None:
        self._draw_tiles(surface, camera)
        draw_lantern_lighting(surface, camera, self.decorations, self.elapsed)
        view = self._world_view(surface, camera)
        self._draw_depth_layer(surface, camera, view, player_y, foreground=False)
        self._draw_quest_sites(surface, camera)
        self.atmosphere.draw(surface, camera)
        if self.show_scorched_pass_gate:
            self._draw_scorched_pass_gate(surface, camera)
        self._draw_return_gate(surface, camera)


    def _draw_scorched_pass_gate(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        """Draw the pack's travel torii marking the eastbound chapter exit."""
        name = self.PASS_GATE_PROP
        anchor_x, anchor_y = self.PASS_GATE_ANCHOR
        origin = grounded_origin(name, anchor_x, anchor_y, camera)
        if origin[0] < -260 or origin[0] > surface.get_width() + 60:
            return
        if origin[1] < -260 or origin[1] > surface.get_height() + 60:
            return
        width, ground, _height = prop_metrics(name)
        draw_ground_shadow(
            surface,
            (origin[0] + 8, origin[1] + ground - 12, width - 16, 14),
            opacity=105,
        )
        blit_grounded(surface, name, anchor_x, anchor_y, camera)
        font = pygame.font.Font(None, 18)
        label = font.render("SCORCHED PASS", True, (247, 205, 151))
        panel = pygame.Rect(origin[0] + (width - label.get_width()) // 2,
                            origin[1] - 20, label.get_width() + 12, 17)
        pygame.draw.rect(surface, (24, 20, 19), panel)
        pygame.draw.rect(surface, (157, 111, 72), panel, 1)
        surface.blit(label, (panel.x + 6, panel.y + 1))

    def return_gate_anchor(self) -> tuple[int, int] | None:
        """World anchor for the chapter's return arch, or None when it has no art."""
        name = self.RETURN_GATE_PROP
        gate = getattr(self, "RETURN_GATE", None)
        if not name or gate is None:
            return None
        width = prop_metrics(name)[0]
        return max(gate.centerx, width // 2 + 10), gate.bottom + 26

    def _draw_return_gate(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        """Give each chapter an arch that is visible as well as walkable."""
        anchor = self.return_gate_anchor()
        if anchor is None:
            return
        anchor_x, anchor_y = anchor
        origin = grounded_origin(self.RETURN_GATE_PROP, anchor_x, anchor_y, camera)
        if origin[0] < -280 or origin[0] > surface.get_width() + 60:
            return
        if origin[1] < -280 or origin[1] > surface.get_height() + 60:
            return
        blit_grounded(surface, self.RETURN_GATE_PROP, anchor_x, anchor_y, camera)

    def _draw_quest_sites(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        """Subtle gold discovery markers for optional Kagehama errands."""
        if not self.show_village_quests and not self.visible_quest_sites:
            return
        for quest_id, site in self.quest_sites.items():
            if quest_id in self.claimed_sites:
                continue
            if self.visible_quest_sites and quest_id not in self.visible_quest_sites:
                continue
            wx, wy = site[0]
            sx, sy = wx - round(camera.x), wy - round(camera.y)
            if not (-24 <= sx <= surface.get_width()+24 and -24 <= sy <= surface.get_height()+24):
                continue
            pygame.draw.ellipse(surface, (18, 17, 15), (sx-10, sy+5, 20, 7))
            pygame.draw.circle(surface, (73, 54, 31), (sx, sy), 8)
            pygame.draw.circle(surface, (213, 174, 100), (sx, sy), 5, 1)
            pygame.draw.circle(surface, (236, 207, 145), (sx, sy), 2)

    def draw_foreground(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        player_y: int,
    ) -> None:
        view = self._world_view(surface, camera)
        self._draw_depth_layer(surface, camera, view, player_y, foreground=True)

    @staticmethod
    def _world_view(surface: pygame.Surface, camera: pygame.Vector2) -> pygame.Rect:
        return pygame.Rect(
            round(camera.x) - 80,
            round(camera.y) - 100,
            surface.get_width() + 160,
            surface.get_height() + 240,
        )

    @staticmethod
    def _sort_depth_entries(
        entries: list[tuple[int, int, str, object]],
    ) -> list[tuple[int, int, str, object]]:
        """Order world entities by ground Y, with X as a stable tie-breaker."""
        return sorted(entries, key=lambda entry: (entry[0], entry[1]))

    @staticmethod
    def _is_foreground_depth(entity_ground_y: int, player_ground_y: int) -> bool:
        """An entity is in front only when its ground row is below the player."""
        return entity_ground_y > player_ground_y

    def _draw_depth_layer(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        view: pygame.Rect,
        player_y: int | None,
        foreground: bool,
    ) -> None:
        """Draw visible world entities on the selected side of the player depth."""
        entries: list[tuple[int, int, str, object]] = []

        entries.extend(region_depth_entries(self.REGION_ID, view))

        for index, (building, (dx, dy)) in enumerate(zip(self.buildings, self.house_shift)):
            name = self.house_sprite(index)
            lot = building.move(dx, dy)
            if house_blocker(building, dx, dy, name).colliderect(view):
                entries.append((lot.bottom, lot.centerx, "building", (lot, name)))

        for x, y, height in self.trees:
            if tree_bounds(x, y, height).colliderect(view):
                entries.append((self._tree_ground_y(y, height), x, "tree", (x, y, height)))

        for enemy in self.visible_enemies:
            if enemy.health > 0 or not enemy.death_animation_finished:
                entries.append((enemy.rect.bottom, enemy.rect.centerx, "enemy", enemy))

        for pickup in self.weapon_pickups:
            entries.append((pickup.rect.bottom, pickup.rect.centerx, "weapon", pickup))

        for npc in self.npcs:
            if npc is self.villager and not self.show_villager:
                continue
            entries.append((npc.rect.bottom, npc.rect.centerx, "npc", npc))

        for x, y, kind in self.decorations:
            if view.collidepoint(x, y):
                entries.append((self._decoration_ground_y(y, kind), x, "decoration", (x, y, kind)))

        if self.show_village_sign:
            sign_bounds = pygame.Rect(
                self.sign_position[0] - 8,
                self.sign_position[1] - 4,
                52,
                52,
            )
            if sign_bounds.colliderect(view):
                entries.append((self.sign_ground_y, self.sign_position[0], "sign", None))

        for depth_y, _x, kind, payload in self._sort_depth_entries(entries):
            is_foreground = player_y is not None and self._is_foreground_depth(depth_y, player_y)
            if is_foreground != foreground and player_y is not None:
                continue
            if foreground and player_y is None:
                continue

            if kind.startswith("region_"):
                draw_region_prop(surface, kind, payload, camera)
            elif kind == "building":
                rect, name = payload
                draw_village_building(surface, rect, camera, 0, name)
            elif kind == "tree":
                x, y, height = payload
                draw_cedar_tree(surface, x, y, height, camera)
            elif kind == "enemy":
                payload.draw(surface, camera)
            elif kind == "weapon":
                self._draw_weapon_pickup(surface, payload, camera)
            elif kind == "npc":
                payload.draw(surface, camera)
            elif kind == "decoration":
                x, y, decoration_kind = payload
                if decoration_kind in {"market", "well", "cart", "tea_stall", "garden"}:
                    self._draw_landmark(surface, x, y, decoration_kind, camera)
                else:
                    draw_village_object(surface, x, y, decoration_kind, camera)
            elif kind == "sign":
                self._draw_sign(surface, camera)

    def find_interaction(self, point: tuple[int, int]) -> tuple[str, object, str] | None:
        target = pygame.Rect(point[0] - 18, point[1] - 18, 36, 36)
        if self.show_village_sign and target.colliderect(self.sign_rect.inflate(30, 30)):
            message = "Village Notice: The northern road leads to the old cedar forest. Do not travel there after sunset."
            return "sign", self.sign_position, message
        if self.is_near_shrine(point):
            shrines = [(x, y) for x, y, kind in self.decorations if kind == "shrine"]
            if shrines:
                x, y = min(
                    shrines,
                    key=lambda position: pygame.Vector2(point).distance_to(
                        (position[0], position[1] + 34)
                    ),
                )
                return "shrine", (x, y), "The shrine bells answer your prayer."
        if self.quest_sites:
            for quest_id, site in self.quest_sites.items():
                if quest_id in self.claimed_sites:
                    continue
                if pygame.Vector2(point).distance_to(site[0]) <= 48:
                    return "quest", (quest_id, site), site[1]
        return None

    def interact(self, point: tuple[int, int]) -> str | None:
        interaction = self.find_interaction(point)
        return interaction[2] if interaction is not None else None

    def find_villager(self, point: tuple[int, int]) -> NPC | None:
        target = pygame.Rect(point[0] - 12, point[1] - 12, 24, 24)
        candidates = [
            npc for npc in self.npcs
            if (npc is not self.villager or self.show_villager)
            and target.colliderect(npc.interaction_area)
        ]
        return min(candidates, key=lambda npc: pygame.Vector2(point).distance_to(npc.rect.center), default=None)

    def find_enemy(self, point: tuple[int, int]) -> Enemy | None:
        target = pygame.Rect(point[0] - 12, point[1] - 12, 24, 24)
        pickup_targets = [pickup.rect.inflate(12, 12) for pickup in (*self.weapon_pickups, *self.mask_pickups)]
        candidates = [
            enemy for enemy in self.visible_enemies
            if enemy.health > 0
            and target.colliderect(enemy.rect.inflate(18, 14))
            and not any(target.colliderect(pickup) for pickup in pickup_targets)
        ]
        return min(candidates, key=lambda enemy: pygame.Vector2(point).distance_to(enemy.rect.center), default=None)

    def find_weapon_pickup(self, point: tuple[int, int]) -> WeaponPickup | None:
        target = pygame.Rect(point[0] - 14, point[1] - 14, 28, 28)
        return next(
            (pickup for pickup in self.weapon_pickups if target.colliderect(pickup.rect.inflate(30, 30))),
            None,
        )

    def find_mask_pickup(self, point: tuple[int, int]) -> MaskPickup | None:
        target = pygame.Rect(point[0] - 14, point[1] - 14, 28, 28)
        return next(
            (pickup for pickup in self.mask_pickups if target.colliderect(pickup.rect.inflate(30, 30))),
            None,
        )

    def draw_mask_pickups(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        player_y: int,
        manager: MaskManager,
        foreground: bool,
    ) -> None:
        for pickup in self.mask_pickups:
            if not manager.can_acquire(pickup.mask_type):
                continue
            is_foreground = pickup.rect.bottom > player_y
            if is_foreground != foreground:
                continue
            x = pickup.rect.x - round(camera.x)
            y = pickup.rect.y - round(camera.y)
            center = pickup.rect.move(-round(camera.x), -round(camera.y)).center
            pygame.draw.circle(surface, (126, 91, 145), center, 18, 1)
            icon = pygame.transform.scale(item_icon("mask"), (28, 28))
            surface.blit(icon, (x, y))

    @staticmethod
    def _draw_weapon_pickup(
        surface: pygame.Surface,
        pickup: WeaponPickup,
        camera: pygame.Vector2,
    ) -> None:
        x = pickup.rect.x - round(camera.x)
        y = pickup.rect.y - round(camera.y)
        pygame.draw.ellipse(surface, (13, 19, 20), (x - 3, y + 13, 32, 9))
        pygame.draw.ellipse(surface, (126, 112, 77), (x + 2, y + 6, 21, 12), 1)
        # Procedural ground-plane yari silhouette; no placeholder art file is referenced.
        pygame.draw.line(surface, (90, 67, 45), (x + 4, y + 18), (x + 22, y + 2), 3)
        pygame.draw.line(surface, (181, 193, 184), (x + 18, y + 6), (x + 24, y), 2)
        pygame.draw.polygon(
            surface,
            (195, 199, 177),
            [(x + 21, y + 3), (x + 26, y - 3), (x + 24, y + 5)],
        )

    def is_near_shrine(self, point: tuple[int, int]) -> bool:
        target = pygame.Rect(point[0] - 18, point[1] - 18, 36, 36)
        return any(
            target.colliderect(pygame.Rect(x - 4, y + 34, 52, 10).inflate(18, 18))
            for x, y, kind in self.decorations if kind == "shrine"
        )

    def _draw_tiles(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        left = max(0, int(camera.x // self.TILE_SIZE))
        top = max(0, int(camera.y // self.TILE_SIZE))
        right = min(
            self.COLUMNS,
            int((camera.x + surface.get_width()) // self.TILE_SIZE) + 2,
        )
        bottom = min(
            self.ROWS,
            int((camera.y + surface.get_height()) // self.TILE_SIZE) + 2,
        )
        for row in range(top, bottom):
            for column in range(left, right):
                x = column * self.TILE_SIZE - round(camera.x)
                y = row * self.TILE_SIZE - round(camera.y)
                variant = VillageWorld._tile_variant(column, row)
                if self._is_road(column, row):
                    tiles = self.terrain.road_tiles(row in MAIN_STREET_ROWS)
                    surface.blit(tiles[variant % len(tiles)], (x, y))
                    continue
                surface.blit(self.terrain.grass[variant % len(self.terrain.grass)], (x, y))
                accents = self.terrain.accents
                if accents and variant % 29 == 0:
                    surface.blit(accents[(variant // 29) % len(accents)], (x, y))
                mask, paved = self._road_neighbours(column, row)
                if mask:
                    edge = self._road_edge_surface(mask, paved, variant % EDGE_VARIANTS)
                    surface.blit(edge, (x, y))

    @staticmethod
    def _tile_variant(column: int, row: int) -> int:
        """Evenly scattered variant index so no tile pattern repeats in rows or diagonals."""
        return tile_variant(column, row)

    @staticmethod
    def _road_neighbours(column: int, row: int) -> tuple[int, bool]:
        """Bitmask of road neighbours (N,E,S,W then NE,SE,SW,NW) and whether they are paved."""
        mask = VillageWorld._road_edge_mask(column, row)
        paved = any(
            VillageWorld._is_road(column + dx, row + dy) and (row + dy) in MAIN_STREET_ROWS
            for dx, dy in NEIGHBOURS
        )
        return mask, paved

    @staticmethod
    def _road_edge_mask(column: int, row: int) -> int:
        return neighbour_mask(VillageWorld._is_road, column, row)

    @staticmethod
    @lru_cache(maxsize=None)
    def _road_edge_surface(mask: int, paved: bool, variant: int) -> pygame.Surface:
        """Road texture clipped to the sides that touch a road tile, with a jagged edge."""
        size = VillageWorld.TILE_SIZE
        tiles = make_village_terrain(size).road_tiles(paved)
        return road_edge_overlay(tiles[variant % len(tiles)], mask, variant, size,
                                 seed=mask * 31 + variant * 7 + int(paved) * 13)

    @staticmethod
    @lru_cache(maxsize=16384)
    def _is_road(column: int, row: int) -> bool:
        """Hand-laid winding road network connecting every expanded district."""
        paths = (
            ((-2, 19), (18, 19), (27, 18), (39, 19), (51, 22), (64, 22), (76, 20), (86, 20)),
            ((26, 19), (26, 5), (34, 3), (48, 3), (58, 5), (68, 10), (74, 14)),
            ((17, 19), (8, 21), (3, 25), (3, 30), (7, 34), (16, 36), (25, 38), (31, 35)),
            ((26, 37), (31, 41), (40, 41), (54, 42), (63, 39), (65, 30), (61, 24)),
            ((64, 22), (69, 27), (72, 34), (78, 39), (82, 47), (78, 54)),
            ((40, 41), (40, 45), (42, 52), (50, 55), (62, 55), (73, 52), (82, 54)),
            ((3, 31), (7, 36), (6, 44), (12, 49), (25, 50), (42, 52)),
        )
        px, py = column + 0.5, row + 0.5
        for path in paths:
            for (ax, ay), (bx, by) in zip(path, path[1:]):
                dx, dy = bx - ax, by - ay
                length_sq = dx * dx + dy * dy
                t = 0.0 if length_sq == 0 else max(0.0, min(1.0, ((px-ax)*dx + (py-ay)*dy) / length_sq))
                qx, qy = ax + t*dx, ay + t*dy
                if (px-qx)**2 + (py-qy)**2 <= 1.55**2:
                    return True
        return False

    @staticmethod
    @lru_cache(maxsize=5)
    def _landmark_surface(kind: str) -> pygame.Surface:
        """Load handcrafted market assets and cache supporting landmark surfaces."""
        names = {"market": "market_stall.png", "tea_stall": "tea_stall.png"}
        if kind in names:
            return sprite(names[kind])
        sizes = {"well": (58, 42), "cart": (70, 42), "garden": (88, 42)}
        w, h = sizes[kind]
        image = pygame.Surface((w, h), pygame.SRCALPHA)
        if kind == "well":
            pygame.draw.ellipse(image, (0, 0, 0, 90), (3, 28, 52, 12))
            pygame.draw.ellipse(image, (48, 55, 54), (5, 13, 48, 25))
            pygame.draw.ellipse(image, (111, 119, 111), (8, 10, 42, 22))
            pygame.draw.ellipse(image, (23, 40, 43), (14, 13, 30, 14))
            pygame.draw.arc(image, (173, 163, 137), (8, 10, 42, 22), 0, 3.14, 2)
            pygame.draw.line(image, (68, 43, 30), (12, 13), (12, 2), 3)
            pygame.draw.line(image, (68, 43, 30), (46, 13), (46, 2), 3)
            pygame.draw.line(image, (129, 91, 53), (12, 3), (46, 3), 3)
        elif kind == "cart":
            pygame.draw.ellipse(image, (0, 0, 0, 90), (6, 28, 60, 12))
            pygame.draw.circle(image, (28, 25, 22), (19, 29), 8)
            pygame.draw.circle(image, (126, 103, 76), (19, 29), 4)
            pygame.draw.circle(image, (28, 25, 22), (53, 29), 8)
            pygame.draw.circle(image, (126, 103, 76), (53, 29), 4)
            pygame.draw.polygon(image, (91, 55, 34), [(10, 8), (58, 8), (53, 26), (15, 26)])
            pygame.draw.line(image, (165, 116, 68), (13, 11), (55, 11), 2)
            for x, color in ((20, (139, 66, 43)), (32, (90, 119, 60)), (43, (184, 145, 70))):
                pygame.draw.circle(image, color, (x, 7), 5)
        else:
            pygame.draw.ellipse(image, (0, 0, 0, 75), (3, 29, 82, 11))
            pygame.draw.rect(image, (76, 54, 35), (4, 9, 80, 27), 2)
            for x, y in ((15, 17), (32, 25), (52, 16), (70, 25)):
                pygame.draw.ellipse(image, (49, 82, 42), (x-7, y-5, 14, 10))
                pygame.draw.line(image, (137, 150, 81), (x, y+2), (x+2, y-6), 2)
        return image

    @classmethod
    def _draw_landmark(cls, surface: pygame.Surface, x: int, y: int,
                       kind: str, camera: pygame.Vector2) -> None:
        image = cls._landmark_surface(kind)
        surface.blit(image, (x-round(camera.x)-image.get_width()//2,
                             y-round(camera.y)-image.get_height()+8))

    @staticmethod
    def _decoration_ground_y(y: int, kind: str) -> int:
        """Return the pixel row where a procedural prop shadow meets the ground."""
        return y + {"lantern": 33, "shrine": 44, "barrel": 30,
                    "market": 7, "well": 6, "cart": 6,
                    "tea_stall": 7, "garden": 6}[kind]

    @staticmethod
    def _tree_ground_y(y: int, height: int) -> int:
        return y + TREE_GROUND_OFFSET

    @property
    def sign_ground_y(self) -> int:
        return self.sign_position[1] + 44

    def _draw_sign(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        origin_x, origin_y = self.sign_position
        x = origin_x - round(camera.x)
        y = origin_y - round(camera.y)

        # The two posts and their feet share the same ground row as the
        # collision footprint; the board itself remains non-blocking.
        draw_ground_shadow(surface, (x + 5, y + 40, 28, 5), opacity=70)
        pygame.draw.line(surface, (42, 34, 29), (x + 7, y + 44), (x + 13, y + 44), 1)
        pygame.draw.line(surface, (42, 34, 29), (x + 23, y + 44), (x + 29, y + 44), 1)
        pygame.draw.rect(surface, (48, 33, 27), (x + 7, y + 20, 5, 24))
        pygame.draw.rect(surface, (48, 33, 27), (x + 23, y + 20, 5, 24))
        pygame.draw.line(surface, (151, 99, 61), (x + 8, y + 23), (x + 8, y + 41), 1)
        pygame.draw.line(surface, (151, 99, 61), (x + 24, y + 23), (x + 24, y + 41), 1)
        pygame.draw.line(surface, (76, 48, 34), (x + 10, y + 27), (x + 10, y + 37), 1)
        pygame.draw.line(surface, (76, 48, 34), (x + 26, y + 27), (x + 26, y + 37), 1)
        pygame.draw.rect(surface, (91, 59, 39), (x + 5, y + 42, 9, 2))
        pygame.draw.rect(surface, (91, 59, 39), (x + 21, y + 42, 9, 2))

        # Larger framed notice face with restrained grain and readable marks.
        pygame.draw.rect(surface, (43, 30, 25), (x - 2, y - 2, 36, 25))
        pygame.draw.rect(surface, (111, 70, 43), (x, y, 32, 21))
        pygame.draw.line(surface, (191, 137, 83), (x + 2, y + 1), (x + 29, y + 1), 1)
        pygame.draw.line(surface, (67, 43, 32), (x + 1, y + 19), (x + 30, y + 19), 1)
        pygame.draw.rect(surface, (163, 113, 69), (x + 2, y + 2, 28, 17))
        pygame.draw.rect(surface, (70, 48, 36), (x + 4, y + 4, 24, 13))
        pygame.draw.line(surface, (190, 145, 91), (x + 5, y + 5), (x + 26, y + 5), 1)
        pygame.draw.line(surface, (190, 145, 91), (x + 5, y + 15), (x + 26, y + 15), 1)
        pygame.draw.line(surface, (225, 194, 145), (x + 8, y + 8), (x + 13, y + 8), 2)
        pygame.draw.line(surface, (225, 194, 145), (x + 17, y + 8), (x + 24, y + 8), 1)
        pygame.draw.line(surface, (225, 194, 145), (x + 9, y + 12), (x + 22, y + 12), 1)
        pygame.draw.rect(surface, (199, 153, 96), (x + 14, y + 20, 4, 2))
        pygame.draw.circle(surface, (48, 35, 28), (x + 3, y + 3), 1)
        pygame.draw.circle(surface, (48, 35, 28), (x + 29, y + 3), 1)
        pygame.draw.rect(surface, (207, 157, 99), (x + 4, y + 1, 2, 1))
        pygame.draw.rect(surface, (207, 157, 99), (x + 26, y + 1, 2, 1))
        pygame.draw.line(surface, (119, 77, 48), (x + 3, y + 17), (x + 7, y + 17), 1)
        pygame.draw.line(surface, (119, 77, 48), (x + 25, y + 17), (x + 29, y + 17), 1)
        # Small corner pegs and side grain make the board read as assembled timber.
        pygame.draw.rect(surface, (57, 39, 30), (x + 1, y + 7, 2, 7))
        pygame.draw.rect(surface, (57, 39, 30), (x + 29, y + 7, 2, 7))
        pygame.draw.rect(surface, (201, 151, 94), (x + 2, y + 3, 1, 2))
        pygame.draw.rect(surface, (201, 151, 94), (x + 29, y + 3, 1, 2))
        pygame.draw.line(surface, (83, 53, 37), (x + 12, y + 22), (x + 12, y + 40), 1)
        pygame.draw.line(surface, (83, 53, 37), (x + 27, y + 22), (x + 27, y + 40), 1)

    def sorted_depth_entities(self, entities: list[tuple[float, float, object]]) -> list[object]:
        """Sort top-down entities by their screen-space ground Y coordinate."""
        return [entity for _, _, entity in sorted(entities, key=lambda item: (item[1], item[0]))]

    def point_collides(self, rect: pygame.Rect) -> bool:
        """Return whether a ground-plane rect intersects an environmental collider."""
        return any(rect.colliderect(obstacle) for obstacle in self.obstacles)

from dataclasses import asdict, dataclass, field
import random

from .data import (
    COUNTRIES,
    DECK,
    DOCTRINES,
    REACTORS,
    REACTIONS,
    RESOURCES,
    STARTING_COUNTRIES,
)


class RuleError(Exception):
    pass


@dataclass
class Player:
    id: int
    name: str
    home: str
    position: str
    doctrine: str
    hp: int = 14
    shield: int = 0
    ap: int = 4
    credits: int = 4
    hand: list[str] = field(default_factory=list)
    bombs: int = 0
    brine: int = 0
    heat: int = 0
    pressure: int = 0
    ph: int = 7
    vp: int = 0
    alive: bool = True
    ap_bonus_next: int = 0
    reaction_discount: int = 0
    doctrine_used: bool = False
    last_reaction_outputs: set[str] = field(default_factory=set)
    th_heat_streak: int = 0
    gs_explosions: int = 0
    nu_strikes: int = 0
    decay_queue: list[dict] = field(default_factory=list)
    alliances: dict[int, int] = field(default_factory=dict)


@dataclass
class CountryState:
    id: str
    hp: int = 6
    controller: int | None = None
    bombs: int = 0


@dataclass
class ReactorState:
    id: str
    hp: int = 6
    controller: int | None = None


class Game:
    def __init__(self, names: list[str], doctrines: list[str], level: int = 2, seed: int = 0, max_rounds: int = 12):
        if not 2 <= len(names) <= 4:
            raise RuleError("MVP supports 2–4 players")
        if len(doctrines) != len(names) or len(set(doctrines)) != len(doctrines):
            raise RuleError("Each player needs a unique doctrine")
        if any(d not in DOCTRINES for d in doctrines):
            raise RuleError("Unknown doctrine")
        if level not in (1, 2, 3):
            raise RuleError("Level must be 1, 2 or 3")
        self.level = level
        self.max_rounds = max_rounds
        self.rng = random.Random(seed)
        self.players: dict[int, Player] = {}
        homes = STARTING_COUNTRIES[len(names)]
        for index, (name, doctrine, home) in enumerate(zip(names, doctrines, homes)):
            self.players[index] = Player(
                id=index,
                name=name,
                home=home,
                position=home,
                doctrine=doctrine,
                shield=1 if doctrine == "DF" else 0,
            )
        self.countries = {country_id: CountryState(country_id) for country_id in COUNTRIES}
        for country_id in ("D-03", "D-10"):
            self.countries[country_id].bombs = 1
        for index, home in enumerate(homes):
            self.countries[home].controller = index
        for country in self.countries.values():
            if country.controller is not None:
                self.players[country.controller].bombs += country.bombs
                country.bombs = 0
        self.reactors = {reactor_id: ReactorState(reactor_id) for reactor_id in REACTORS}
        self.deck = DECK.copy()
        self.rng.shuffle(self.deck)
        self.discard: list[str] = []
        self.market: list[str] = []
        for _ in range(3):
            card = self._draw_from_deck()
            if card:
                self.market.append(card)
        for player in self.players.values():
            for _ in range(5):
                card = self._draw_from_deck()
                if card:
                    self._give_card(player, card)
        self.danger = 3
        self.round = 1
        self.current = 0
        self.winners: list[int] = []
        self.game_over = False
        self.log: list[str] = []
        self._begin_turn(self.current)

    def _draw_from_deck(self) -> str | None:
        if not self.deck:
            self.deck = self.discard.copy()
            self.discard.clear()
            self.rng.shuffle(self.deck)
        return self.deck.pop() if self.deck else None

    def _give_card(self, player: Player, card: str | None) -> None:
        if not card:
            return
        if len(player.hand) < 7:
            player.hand.append(card)
        else:
            self.discard.append(card)
            self.log.append(f"{player.name}: hand full; {card} discarded")

    def _remove_card(self, player: Player, card: str) -> None:
        if card not in player.hand:
            raise RuleError(f"Missing card {card}")
        player.hand.remove(card)

    def _require_action(self, player_id: int) -> Player:
        if self.game_over:
            raise RuleError("Game is over")
        if player_id != self.current:
            raise RuleError("Not this player's turn")
        player = self.players[player_id]
        if not player.alive:
            raise RuleError("Player is eliminated")
        return player

    def _begin_turn(self, player_id: int) -> None:
        player = self.players[player_id]
        if not player.alive:
            return
        player.ap = 4 + player.ap_bonus_next
        player.ap_bonus_next = 0
        player.reaction_discount = 0
        player.doctrine_used = False
        player.last_reaction_outputs = set()
        for country in self.countries.values():
            if country.controller == player_id:
                player.credits += 1
                self._give_card(player, f"res:{COUNTRIES[country.id]['resource']}")
        for reactor in self.reactors.values():
            if reactor.controller == player_id:
                player.credits += 2
        if any(self._is_allied(player, other) for other in self.players.values() if other.id != player_id):
            player.credits += 1
        self._give_card(player, self._draw_from_deck())
        if player.ph <= 2 or player.ph >= 12:
            player.shield = max(0, player.shield - 1)
        self._process_decay(player)
        self._check_last_standing()

    def _process_decay(self, player: Player) -> None:
        due = [item for item in player.decay_queue if item["due_round"] <= self.round]
        player.decay_queue = [item for item in player.decay_queue if item["due_round"] > self.round]
        for item in due:
            source = self.players.get(item["source"])
            self._damage_player(player, item["damage"], source=source)

    def _is_allied(self, player: Player, other: Player) -> bool:
        return other.alive and player.alliances.get(other.id, -1) >= self.round

    def _check_last_standing(self) -> None:
        if self.game_over:
            return
        alive = [player for player in self.players.values() if player.alive]
        if len(alive) == 1:
            self.winners = [alive[0].id]
            self.game_over = True
        elif not alive:
            self.winners = []
            self.game_over = True

    def _eliminate_player(self, player: Player, eliminator: Player | None) -> None:
        if not player.alive:
            return
        player.alive = False
        player.hp = 0
        resource_cards = [card for card in player.hand if card.startswith("res:")]
        loot = resource_cards[: len(resource_cards) // 2] if eliminator and eliminator.alive else []
        for card in loot:
            player.hand.remove(card)
            self._give_card(eliminator, card)
        if eliminator and eliminator.alive:
            eliminator.bombs += player.bombs
        self.discard.extend(player.hand)
        player.hand = []
        player.bombs = 0
        for country in self.countries.values():
            if country.controller == player.id:
                country.controller = None
                country.hp = 6
                country.bombs = 0
        for reactor in self.reactors.values():
            if reactor.controller == player.id:
                reactor.controller = None
                reactor.hp = 6
        for other in self.players.values():
            other.alliances.pop(player.id, None)
        player.alliances.clear()
        player.decay_queue = []
        self.log.append(f"{player.name} eliminated")
        self._check_last_standing()

    def _damage_player(self, player: Player, amount: int, pierce: int = 0, source: Player | None = None) -> None:
        if not player.alive or amount <= 0:
            return
        direct = min(amount, max(0, pierce))
        remaining = amount - direct
        player.hp -= direct
        absorbed = min(player.shield, remaining)
        player.shield -= absorbed
        remaining -= absorbed
        player.hp -= remaining
        if player.hp <= 0:
            self._eliminate_player(player, source)

    def _change_heat(self, player: Player, delta: int, source: Player | None = None) -> None:
        if not player.alive:
            return
        player.heat = max(0, min(8, player.heat + delta))
        if player.heat >= 8:
            player.heat = 3
            self._damage_player(player, 2, pierce=2, source=source)
            self.raise_danger(1, source=source)

    def _pressure_threshold(self, player: Player) -> int:
        return 4 if player.heat >= 5 else 6

    def _change_pressure(self, player: Player, delta: int, source: Player | None = None) -> None:
        if not player.alive:
            return
        player.pressure = max(0, player.pressure + delta)
        if player.pressure >= self._pressure_threshold(player):
            player.pressure = 0
            self._damage_player(player, 3, source=source)
            if source and source.alive and source.id != player.id:
                source.gs_explosions += 1
            self.raise_danger(1, source=source)

    def raise_danger(self, amount: int = 1, source: Player | None = None) -> None:
        if amount > 0 and self.danger >= 5:
            self.danger = 3
            self.log.append("Global explosion at danger 5")
            for player in list(self.players.values()):
                if player.alive:
                    self._damage_player(player, 2, pierce=2, source=source)
        else:
            self.danger = max(1, min(5, self.danger + amount))
        self._check_last_standing()

    def _lower_danger(self, amount: int = 1) -> None:
        self.danger = max(1, self.danger - amount)

    def _controlled_countries(self, player_id: int) -> list[CountryState]:
        return [country for country in self.countries.values() if country.controller == player_id]

    def _controlled_reactors(self, player_id: int) -> list[ReactorState]:
        return [reactor for reactor in self.reactors.values() if reactor.controller == player_id]

    def _check_reactor_victory(self, player: Player) -> None:
        if not self.game_over and len(self._controlled_reactors(player.id)) >= 3:
            self.winners = [player.id]
            self.game_over = True

    def _check_doctrine_victory(self, player: Player) -> None:
        if self.game_over or not player.alive:
            return
        if player.doctrine == "TH":
            player.th_heat_streak = player.th_heat_streak + 1 if 5 <= player.heat <= 7 else 0
            if player.th_heat_streak >= 2:
                self.winners = [player.id]
                self.game_over = True
        elif player.doctrine == "GS":
            if player.gs_explosions >= 2 and player.pressure < self._pressure_threshold(player):
                self.winners = [player.id]
                self.game_over = True
        elif player.doctrine == "DF":
            if player.shield >= 4 and len(self._controlled_countries(player.id)) >= 3:
                self.winners = [player.id]
                self.game_over = True
        elif player.doctrine == "NU":
            if self.danger >= 4 and len(self._controlled_reactors(player.id)) >= 2:
                self.winners = [player.id]
                self.game_over = True

    def _finish_by_vp(self) -> None:
        alive = [player for player in self.players.values() if player.alive]
        if not alive:
            self.winners = []
        else:
            best = max(player.vp for player in alive)
            self.winners = [player.id for player in alive if player.vp == best]
        self.game_over = True

    def _apply_danger_round(self) -> None:
        effects = {3: (1, 0), 4: (1, 1), 5: (2, 1)}
        if self.danger not in effects:
            return
        heat, pressure = effects[self.danger]
        for player in list(self.players.values()):
            if player.alive:
                self._change_heat(player, heat)
                self._change_pressure(player, pressure)

    def buy_market_card(self, player_id: int, index: int) -> None:
        player = self._require_action(player_id)
        if player.credits < 2:
            raise RuleError("Need 2 credits")
        if len(player.hand) >= 7:
            raise RuleError("Hand is full")
        if not 0 <= index < len(self.market):
            raise RuleError("Invalid market index")
        card = self.market.pop(index)
        player.credits -= 2
        self._give_card(player, card)
        replacement = self._draw_from_deck()
        if replacement:
            self.market.append(replacement)

    def sell_card(self, player_id: int, card: str) -> None:
        player = self._require_action(player_id)
        self._remove_card(player, card)
        self.discard.append(card)
        player.credits += 1

    def buy_resource(self, player_id: int, resource: str) -> None:
        player = self._require_action(player_id)
        if resource not in RESOURCES:
            raise RuleError("Unknown resource")
        if player.credits < 2:
            raise RuleError("Need 2 credits")
        if len(player.hand) >= 7:
            raise RuleError("Hand is full")
        player.credits -= 2
        self._give_card(player, f"res:{resource}")

    def move(self, player_id: int, destination: str) -> None:
        player = self._require_action(player_id)
        if player.ap < 1:
            raise RuleError("Need 1 AP")
        if destination not in COUNTRIES or destination not in COUNTRIES[player.position]["neighbors"]:
            raise RuleError("Destination is not adjacent")
        country = self.countries[destination]
        if country.controller is not None and country.controller != player_id:
            raise RuleError("Enemy country must be attacked")
        player.ap -= 1
        player.position = destination
        if country.controller is None:
            country.controller = player_id
            country.hp = 6
            player.vp += 1
            player.bombs += country.bombs
            country.bombs = 0

    def attack_country(self, player_id: int, country_id: str) -> None:
        player = self._require_action(player_id)
        if player.ap < 1:
            raise RuleError("Need 1 AP")
        if country_id not in COUNTRIES or country_id not in COUNTRIES[player.position]["neighbors"]:
            raise RuleError("Country is not adjacent")
        country = self.countries[country_id]
        if country.controller is None or country.controller == player_id:
            raise RuleError("Invalid attack target")
        player.ap -= 1
        country.hp -= 2
        if country.hp <= 0:
            previous = country.controller
            country.controller = player_id
            country.hp = 6
            player.vp += 1
            player.bombs += country.bombs
            country.bombs = 0
            if previous is not None:
                self._damage_player(self.players[previous], 2, pierce=2, source=player)

    def attack_reactor(self, player_id: int, reactor_id: str) -> None:
        player = self._require_action(player_id)
        if player.ap < 1:
            raise RuleError("Need 1 AP")
        if reactor_id not in COUNTRIES[player.position]["reactors"]:
            raise RuleError("Reactor is not linked to current country")
        reactor = self.reactors[reactor_id]
        player.ap -= 1
        reactor.hp -= 2
        if reactor.hp <= 0:
            reactor.controller = player_id
            reactor.hp = 6
            player.vp += 2
            self._check_reactor_victory(player)

    def _validate_reaction(self, player: Player, reaction_id: str, target_id: int | None) -> tuple[dict, Player | None]:
        if reaction_id not in REACTIONS:
            raise RuleError("Unknown reaction")
        reaction = REACTIONS[reaction_id]
        if self.level < reaction["level"]:
            raise RuleError("Reaction is locked at this level")
        card = f"reaction:{reaction_id}"
        if card not in player.hand:
            raise RuleError(f"Missing {card}")
        for resource, count in reaction.get("inputs", {}).items():
            if player.hand.count(f"res:{resource}") < count:
                raise RuleError(f"Missing resource {resource}")
        if player.brine < reaction.get("brine_in", 0):
            raise RuleError("Missing brine")
        if "requires_heat_below" in reaction and player.heat >= reaction["requires_heat_below"]:
            raise RuleError("Heat condition not met")
        if "requires_danger_below" in reaction and self.danger >= reaction["requires_danger_below"]:
            raise RuleError("Danger condition not met")
        if "ph" in reaction and player.ph == reaction["ph"]:
            raise RuleError("pH condition already met")
        if "ph_toward_neutral" in reaction and player.ph >= 7:
            raise RuleError("pH is already neutral or basic")
        target = None
        if reaction.get("target_shield") or reaction.get("decay"):
            if target_id is None or target_id not in self.players:
                raise RuleError("Target player required")
            target = self.players[target_id]
            if not target.alive or target.id == player.id:
                raise RuleError("Invalid target")
        return reaction, target

    def play_reaction(self, player_id: int, reaction_id: str, target_id: int | None = None) -> None:
        player = self._require_action(player_id)
        reaction, target = self._validate_reaction(player, reaction_id, target_id)
        cost = max(0, 1 - player.reaction_discount)
        if player.ap < cost:
            raise RuleError("Not enough AP")
        player.ap -= cost
        player.reaction_discount = 0
        self._remove_card(player, f"reaction:{reaction_id}")
        for resource, count in reaction.get("inputs", {}).items():
            for _ in range(count):
                self._remove_card(player, f"res:{resource}")
        player.brine -= reaction.get("brine_in", 0)
        for resource, count in reaction.get("outputs", {}).items():
            for _ in range(count):
                self._give_card(player, f"res:{resource}")
        player.brine += reaction.get("brine_out", 0)
        input_keys = set(reaction.get("inputs", {}))
        if reaction.get("brine_in"):
            input_keys.add("brine")
        output_keys = set(reaction.get("outputs", {}))
        if reaction.get("brine_out"):
            output_keys.add("brine")
        if reaction.get("composite") or input_keys.intersection(player.last_reaction_outputs):
            player.ap_bonus_next = 1
        player.last_reaction_outputs = output_keys
        if "heat" in reaction:
            self._change_heat(player, reaction["heat"])
        if "pressure" in reaction:
            self._change_pressure(player, reaction["pressure"])
        if "ph" in reaction:
            player.ph = reaction["ph"]
        if "ph_toward_neutral" in reaction:
            player.ph = min(7, player.ph + reaction["ph_toward_neutral"])
        if "shield" in reaction:
            player.shield = min(6, player.shield + reaction["shield"])
        if reaction.get("target_shield") and target:
            target.shield = max(0, target.shield - reaction["target_shield"])
        if reaction.get("danger", 0) < 0:
            self._lower_danger(-reaction["danger"])
        if reaction.get("reaction_discount"):
            player.reaction_discount = reaction["reaction_discount"]
        if reaction.get("decay") and target:
            target.decay_queue.append({
                "due_round": self.round + reaction["decay"]["delay"],
                "damage": reaction["decay"]["damage"],
                "source": player_id,
            })
        player.vp += reaction.get("vp", 0)
        self.log.append(f"{player.name} used {reaction_id}")

    def play_card(self, player_id: int, card: str, target_id: int | None = None) -> None:
        player = self._require_action(player_id)
        if card not in player.hand:
            raise RuleError("Missing card")
        target = None
        if card.startswith(("sab:", "dip:gift", "dip:betrayal")):
            if target_id not in self.players:
                raise RuleError("Target player required")
            target = self.players[target_id]
            if not target.alive or target.id == player_id:
                raise RuleError("Invalid target")
        cost = 1 if card.startswith("sab:") or card == "dip:betrayal" else 0
        if player.ap < cost:
            raise RuleError("Not enough AP")
        if card == "dip:gift" and not self._is_allied(player, target):
            raise RuleError("Gift requires alliance")
        if card == "dip:betrayal" and not self._is_allied(player, target):
            raise RuleError("Betrayal requires alliance")
        player.ap -= cost
        self._remove_card(player, card)
        self.discard.append(card)
        if card == "sab:shield_break":
            target.shield = max(0, target.shield - 1)
        elif card == "sab:ap_drain":
            target.ap = max(0, target.ap - 1)
        elif card == "sab:heat_raise":
            self._change_heat(target, 1, source=player)
        elif card == "sab:pressure_raise":
            self._change_pressure(target, 1, source=player)
        elif card == "def:shield_plus":
            player.shield = min(6, player.shield + 1)
        elif card == "def:heat_cool":
            self._change_heat(player, -1)
        elif card == "def:pressure_relief":
            self._change_pressure(player, -1)
        elif card == "dip:truce":
            self._lower_danger(1)
        elif card == "dip:trade":
            player.credits += 1
        elif card == "dip:gift":
            target.credits += 1
        elif card == "dip:betrayal":
            player.alliances.pop(target.id, None)
            target.alliances.pop(player.id, None)
            self._damage_player(target, 2, pierce=2, source=player)
            self._change_heat(player, 2, source=player)
            self.raise_danger(1, source=player)
        self.log.append(f"{player.name} played {card}")

    def doctrine_power(self, player_id: int, target_id: int | None = None) -> None:
        player = self._require_action(player_id)
        if player.doctrine_used:
            raise RuleError("Doctrine power already used")
        if player.ap < 1:
            raise RuleError("Need 1 AP")
        target = None
        if player.doctrine in ("TH", "GS", "NU"):
            if target_id not in self.players:
                raise RuleError("Target player required")
            target = self.players[target_id]
            if not target.alive or target.id == player_id:
                raise RuleError("Invalid target")
        if player.doctrine in ("TH", "DF") and player.heat < 1:
            raise RuleError("Need 1 heat")
        if player.doctrine == "GS" and player.pressure < 1:
            raise RuleError("Need 1 pressure")
        player.ap -= 1
        player.doctrine_used = True
        if player.doctrine == "TH":
            player.heat -= 1
            self._damage_player(target, 1, source=player)
            player.vp += 1
        elif player.doctrine == "GS":
            player.pressure -= 1
            self._damage_player(target, 1, source=player)
            player.vp += 1
        elif player.doctrine == "DF":
            player.heat -= 1
            player.shield = min(6, player.shield + 1)
        elif player.doctrine == "NU":
            self._damage_player(target, 1, pierce=1, source=player)
            player.nu_strikes += 1
            self.raise_danger(1, source=player)
            player.vp += 1

    def _shares_border_with_player(self, player: Player, target: Player) -> bool:
        neighbors = COUNTRIES[player.position]["neighbors"]
        return any(self.countries[country].controller == target.id for country in neighbors)

    def craft_bomb(self, player_id: int) -> None:
        player = self._require_action(player_id)
        if player.ap < 1:
            raise RuleError("Need 1 AP")
        for resource in ("F", "G", "C"):
            if f"res:{resource}" not in player.hand:
                raise RuleError(f"Missing resource {resource}")
        player.ap -= 1
        for resource in ("F", "G", "C"):
            self._remove_card(player, f"res:{resource}")
        player.bombs += 1
        self.log.append(f"{player.name} crafted a bomb")

    def use_bomb(self, player_id: int, target_id: int) -> None:
        player = self._require_action(player_id)
        target = self.players.get(target_id)
        if player.bombs < 1 or player.ap < 1:
            raise RuleError("Need a bomb and 1 AP")
        if not target or not target.alive or target.id == player_id:
            raise RuleError("Invalid target")
        if not self._shares_border_with_player(player, target):
            raise RuleError("Target does not border current country")
        player.ap -= 1
        player.bombs -= 1
        if self._is_allied(player, target):
            player.alliances.pop(target.id, None)
            target.alliances.pop(player.id, None)
            self.raise_danger(1, source=player)
        self._damage_player(target, 4, pierce=4, source=player)
        player.vp += 1

    def form_alliance(self, player_id: int, other_id: int) -> None:
        player = self._require_action(player_id)
        other = self.players.get(other_id)
        if not other or not other.alive or other.id == player_id:
            raise RuleError("Invalid ally")
        if player.ap < 1:
            raise RuleError("Need 1 AP")
        player.ap -= 1
        until = self.round + 2
        player.alliances[other.id] = until
        other.alliances[player.id] = until

    def buy_bomb_from_ally(self, buyer_id: int, seller_id: int) -> None:
        if self.game_over:
            raise RuleError("Game is over")
        buyer = self.players[buyer_id]
        seller = self.players[seller_id]
        if not self._is_allied(buyer, seller) or seller.bombs < 1:
            raise RuleError("Alliance and seller bomb required")
        if buyer.credits < 4:
            raise RuleError("Need 4 credits")
        buyer.credits -= 4
        seller.credits += 4
        seller.bombs -= 1
        buyer.bombs += 1

    def end_turn(self, player_id: int) -> None:
        if self.game_over or player_id != self.current:
            raise RuleError("Invalid turn")
        player = self.players[player_id]
        if player.alive:
            self._check_doctrine_victory(player)
        if self.game_over:
            return
        alive_ids = sorted(p.id for p in self.players.values() if p.alive)
        if not alive_ids:
            self._check_last_standing()
            return
        next_id = alive_ids[(alive_ids.index(player_id) + 1) % len(alive_ids)] if player_id in alive_ids else alive_ids[0]
        wrapped = next_id <= player_id
        if wrapped:
            if self.round >= self.max_rounds:
                self._finish_by_vp()
                return
            self.round += 1
            self._apply_danger_round()
        self.current = next_id
        self._begin_turn(next_id)

    def public_state(self) -> dict:
        return {
            "round": self.round,
            "current": self.current,
            "danger": self.danger,
            "level": self.level,
            "game_over": self.game_over,
            "winners": self.winners,
            "players": {str(pid): asdict(player) for pid, player in self.players.items()},
            "countries": {cid: asdict(country) for cid, country in self.countries.items()},
            "reactors": {rid: asdict(reactor) for rid, reactor in self.reactors.items()},
            "market": self.market.copy(),
            "log": self.log[-20:],
        }

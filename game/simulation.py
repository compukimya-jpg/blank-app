import argparse
import json
import random

from .data import COUNTRIES, DOCTRINES, RESOURCES
from .engine import Game, RuleError


def _targets(game: Game, player) -> list[int]:
    return [other.id for other in game.players.values() if other.alive and other.id != player.id]


def random_action(game: Game) -> bool:
    player = game.players[game.current]
    rng = game.rng
    actions = []
    if game.market and player.credits >= 2 and len(player.hand) < 7:
        index = rng.randrange(len(game.market))
        actions.append(lambda: game.buy_market_card(player.id, index))
    if player.credits >= 2 and len(player.hand) < 7:
        resource = rng.choice(RESOURCES)
        actions.append(lambda: game.buy_resource(player.id, resource))
    for card in set(player.hand):
        if card.startswith("reaction:"):
            reaction_id = card.split(":", 1)[1]
            targets = _targets(game, player)
            target = rng.choice(targets) if targets else None
            actions.append(lambda card=card, reaction_id=reaction_id, target=target: game.play_reaction(player.id, reaction_id, target))
        elif not card.startswith("res:"):
            targets = _targets(game, player)
            target = rng.choice(targets) if targets else None
            actions.append(lambda card=card, target=target: game.play_card(player.id, card, target))
    for destination in COUNTRIES[player.position]["neighbors"]:
        country = game.countries[destination]
        if country.controller is None or country.controller == player.id:
            actions.append(lambda destination=destination: game.move(player.id, destination))
    for country_id in COUNTRIES[player.position]["neighbors"]:
        country = game.countries[country_id]
        if country.controller is not None and country.controller != player.id:
            actions.append(lambda country_id=country_id: game.attack_country(player.id, country_id))
    for reactor_id in COUNTRIES[player.position]["reactors"]:
        actions.append(lambda reactor_id=reactor_id: game.attack_reactor(player.id, reactor_id))
    targets = _targets(game, player)
    if not player.doctrine_used and player.ap >= 1 and targets:
        if player.doctrine == "DF":
            actions.append(lambda: game.doctrine_power(player.id))
        else:
            target = rng.choice(targets)
            actions.append(lambda target=target: game.doctrine_power(player.id, target))
    if player.ap >= 1 and all(f"res:{resource}" in player.hand for resource in ("F", "G", "C")):
        actions.append(lambda: game.craft_bomb(player.id))
    if player.bombs and player.ap >= 1:
        border_targets = [target for target in targets if game._shares_border_with_player(player, game.players[target])]
        if border_targets:
            target = rng.choice(border_targets)
            actions.append(lambda target=target: game.use_bomb(player.id, target))
    if player.ap >= 1 and targets:
        other = rng.choice(targets)
        actions.append(lambda other=other: game.form_alliance(player.id, other))
    if not actions:
        return False
    action = rng.choice(actions)
    try:
        action()
        return True
    except RuleError:
        return False


def play_turn(game: Game) -> None:
    for _ in range(12):
        if game.game_over:
            return
        if not random_action(game):
            break
    if not game.game_over:
        game.end_turn(game.current)


def simulate(games: int = 100, seed: int = 42, level: int = 2) -> dict:
    if games < 1:
        raise ValueError("games must be positive")
    doctrine_ids = list(DOCTRINES)
    results = []
    for index in range(games):
        player_count = 2 + index % 3
        names = [f"P{player + 1}" for player in range(player_count)]
        doctrines = [doctrine_ids[(index + player) % len(doctrine_ids)] for player in range(player_count)]
        game = Game(names, doctrines, level=level, seed=seed + index)
        turns = 0
        while not game.game_over and turns < 500:
            play_turn(game)
            turns += 1
        if not game.game_over:
            raise RuntimeError(f"Game {index} did not finish")
        results.append({
            "game": index,
            "players": player_count,
            "rounds": game.round,
            "winners": game.winners,
            "vp": {str(pid): player.vp for pid, player in game.players.items()},
        })
    wins = {str(player_id): 0 for player_id in range(4)}
    for result in results:
        for winner in result["winners"]:
            wins[str(winner)] += 1
    return {
        "games": games,
        "seed": seed,
        "level": level,
        "wins_by_seat": wins,
        "average_rounds": round(sum(result["rounds"] for result in results) / games, 2),
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--level", type=int, default=2, choices=[1, 2, 3])
    args = parser.parse_args()
    print(json.dumps(simulate(args.games, args.seed, args.level), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

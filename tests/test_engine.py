import unittest

from game.data import DECK, REACTORS, RESOURCES
from game.engine import Game, RuleError
from game.simulation import simulate


class GameTests(unittest.TestCase):
    def make_game(self, level=2, doctrines=None):
        return Game(["A", "B"], doctrines or ["TH", "GS"], level=level, seed=7)

    def test_card_manifest(self):
        self.assertEqual(len(RESOURCES), 9)
        self.assertEqual(len(DECK), 60)
        self.assertEqual(len(REACTORS), 4)

    def test_neutralization(self):
        game = self.make_game()
        player = game.players[0]
        player.hand = ["reaction:neutralization", "res:H+", "res:OH-"]
        player.ph = 5
        player.heat = 0
        player.shield = 0
        game.danger = 3
        game.play_reaction(0, "neutralization")
        self.assertEqual(player.ph, 7)
        self.assertEqual(player.heat, 1)
        self.assertEqual(player.shield, 2)
        self.assertEqual(game.danger, 2)
        self.assertIn("res:S", player.hand)

    def test_level_lock(self):
        game = self.make_game(level=1)
        player = game.players[0]
        player.hand = ["reaction:dissolution", "res:S", "res:W"]
        with self.assertRaises(RuleError):
            game.play_reaction(0, "dissolution")

    def test_pressure_explosion(self):
        game = self.make_game()
        player = game.players[0]
        player.hand = ["reaction:combustion", "res:F", "res:G"]
        player.heat = 5
        player.pressure = 3
        player.hp = 14
        game.danger = 3
        game.play_reaction(0, "combustion")
        self.assertEqual(player.hp, 11)
        self.assertEqual(player.pressure, 0)
        self.assertEqual(game.danger, 4)

    def test_heat_meltdown(self):
        game = self.make_game()
        player = game.players[0]
        player.hand = ["reaction:combustion", "res:F", "res:G"]
        player.heat = 7
        player.pressure = 0
        player.hp = 14
        game.danger = 3
        game.play_reaction(0, "combustion")
        self.assertEqual(player.hp, 12)
        self.assertEqual(player.heat, 3)
        self.assertEqual(game.danger, 4)

    def test_danger_cap_explosion(self):
        game = self.make_game()
        game.danger = 5
        before = {pid: player.hp for pid, player in game.players.items()}
        game.raise_danger()
        self.assertEqual(game.danger, 3)
        for pid, player in game.players.items():
            self.assertEqual(player.hp, before[pid] - 2)

    def test_danger_round_effect(self):
        game = self.make_game()
        game.danger = 4
        game._apply_danger_round()
        for player in game.players.values():
            self.assertEqual(player.heat, 1)
            self.assertEqual(player.pressure, 1)

    def test_hand_limit(self):
        game = self.make_game()
        player = game.players[0]
        player.hand = []
        for index in range(10):
            game._give_card(player, f"res:{RESOURCES[index % len(RESOURCES)]}")
        self.assertEqual(len(player.hand), 7)
        self.assertEqual(len(game.discard), 3)

    def test_reactor_victory(self):
        game = self.make_game()
        for reactor_id in ("C-1", "C-2", "C-3"):
            game.reactors[reactor_id].controller = 0
        game._check_reactor_victory(game.players[0])
        self.assertTrue(game.game_over)
        self.assertEqual(game.winners, [0])

    def test_country_capture_elimination_and_loot(self):
        game = self.make_game()
        attacker = game.players[0]
        target = game.players[1]
        target_country = game.countries["D-07"]
        target_country.hp = 2
        target.hp = 2
        target.hand = ["res:H+", "res:OH-", "res:W", "reaction:neutralization"]
        target.bombs = 2
        target_credits = target.credits
        attacker_ap = attacker.ap
        attacker.bombs = 0
        attacker.hand = []
        resource_before = len([card for card in attacker.hand if card.startswith("res:")])
        game.attack_country(0, "D-07")
        self.assertEqual(target_country.controller, 0)
        self.assertFalse(target.alive)
        self.assertEqual(target.credits, target_credits)
        self.assertEqual(attacker.bombs, 2)
        resource_after = len([card for card in attacker.hand if card.startswith("res:")])
        self.assertEqual(resource_after, resource_before + 1)
        self.assertEqual(attacker.ap, attacker_ap - 1)

    def test_corrosion_does_not_create_gas_resource(self):
        game = self.make_game()
        player = game.players[0]
        target = game.players[1]
        player.hand = ["reaction:corrosion", "res:M", "res:H+"]
        target.shield = 2
        game.play_reaction(0, "corrosion", 1)
        self.assertIn("res:S", player.hand)
        self.assertNotIn("res:G", player.hand)
        self.assertEqual(target.shield, 1)

    def test_corrosion_dissolve_chain(self):
        game = self.make_game(level=3)
        player = game.players[0]
        player.hand = ["reaction:corrosion_dissolve", "res:M", "res:H+", "res:W"]
        game.play_reaction(0, "corrosion_dissolve", 1)
        self.assertEqual(player.brine, 1)
        self.assertEqual(player.ap_bonus_next, 1)
        self.assertNotIn("res:G", player.hand)

    def test_composite_chain_bonus(self):
        game = self.make_game(level=3)
        player = game.players[0]
        player.hand = ["reaction:solution_cycle", "res:S", "res:W"]
        player.ap = 4
        game.play_reaction(0, "solution_cycle")
        self.assertEqual(player.ap_bonus_next, 1)
        self.assertEqual(player.shield, 1)
        self.assertIn("res:S", player.hand)

    def test_decay_delay(self):
        game = self.make_game()
        source = game.players[0]
        target = game.players[1]
        source.hand = ["reaction:decay", "res:I"]
        source.ap = 4
        hp = target.hp
        game.play_reaction(0, "decay", 1)
        self.assertEqual(len(target.decay_queue), 1)
        self.assertEqual(target.decay_queue[0]["due_round"], game.round + 2)
        game.round += 2
        game._process_decay(target)
        self.assertEqual(target.hp, hp - 1)

    def test_df_victory(self):
        game = self.make_game(doctrines=["DF", "TH"])
        player = game.players[0]
        player.shield = 4
        for country_id in ("D-06", "D-07", "D-03"):
            game.countries[country_id].controller = 0
        game._check_doctrine_victory(player)
        self.assertTrue(game.game_over)
        self.assertEqual(game.winners, [0])

    def test_craft_bomb(self):
        game = self.make_game()
        player = game.players[0]
        player.hand = ["res:F", "res:G", "res:C"]
        player.ap = 4
        player.bombs = 0
        game.craft_bomb(0)
        self.assertEqual(player.bombs, 1)
        self.assertEqual(player.ap, 3)
        self.assertEqual(player.hand, [])

    def test_alliance_bomb_trade(self):
        game = self.make_game()
        buyer = game.players[0]
        seller = game.players[1]
        seller.bombs = 1
        buyer.credits = 4
        seller.credits = 4
        game.form_alliance(0, 1)
        game.buy_bomb_from_ally(0, 1)
        self.assertEqual(buyer.bombs, 1)
        self.assertEqual(seller.bombs, 0)
        self.assertEqual(buyer.credits, 0)
        self.assertEqual(seller.credits, 8)

    def test_simulation_smoke(self):
        result = simulate(games=3, seed=5)
        self.assertEqual(result["games"], 3)
        self.assertEqual(len(result["results"]), 3)
        for item in result["results"]:
            self.assertLessEqual(item["rounds"], 12)
            self.assertIn("vp", item)


if __name__ == "__main__":
    unittest.main()

"""Headless tests for the Secret 1 (Sewers) rooms and rules (spec-008, AC-10, AC-12..15)."""
import unittest

import pygame

from src.entities.secret_01_sewers.secret_01_player import HEIGHT, Commands
from src.entities.secret_01_sewers.secret_01_rooms import COLS, ROOMS, ROWS, TILE, Room
from src.systems.secret_01_sewers.secret_01_physics import DT
from src.shared.ui.text_renderer import SYMBOL_SHAPES
from src.systems.secret_01_sewers.secret_01_session import Session

# A script is a list of (keys, until). Keys: L R U D directions, J press and hold
# jump, X press dash. `until` is a number of steps, "ground"/"wall"/"crystal", or
# ("x>" | "x<", value): the player position that ends the segment.
RIGHT_JUMP = [("RJ", 30), ("R", "ground")]
CHIMNEY = [("LJ", "wall"), ("L", 8), ("RJ", "wall"), ("R", 8)]
ROOM_10_CLIMB = [
    ("R", ("x>", 112)), *RIGHT_JUMP,
    ("R", ("x>", 228)), ("RJ", 36), ("R", "ground"),
    ("R", ("x>", 348)), ("RJ", 36), ("R", "ground"),
    ("R", ("x>", 575)), ("RJ", "wall"), ("R", 20), *CHIMNEY, ("LJ", "wall"), ("L", 8),
    ("RJ", "wall"), ("R", 8), ("LJ", 40), ("L", "ground"),
]
SOLUTIONS = [
    [  # 1
        ("R", ("x>", 130)), *RIGHT_JUMP, ("R", ("x>", 242)), *RIGHT_JUMP,
        ("R", ("x>", 365)), ("RJ", 40), ("R", "ground"),
        ("R", ("x>", 484)), ("RJ", 40), ("R", 120),
    ],
    [  # 2
        ("R", ("x>", 140)), *RIGHT_JUMP, ("R", ("x>", 420)), ("RJ", "wall"), ("R", 20),
        *CHIMNEY, *CHIMNEY, ("LJ", "wall"), ("L", 8), ("RJ", 60), ("R", 200),
    ],
    [  # 3
        ("R", ("x>", 90)), ("RJ", 30), ("RUX", 18), ("R", "ground"),
        ("R", ("x>", 245)), ("RJ", 36), ("RX", 18), ("R", "ground"),
        ("R", ("x>", 435)), ("RJ", 40), ("R", "ground"), ("R", 200),
    ],
    [  # 4
        ("R", ("x>", 145)), ("RJ", 36), ("RX", "crystal"), ("R", 8), ("RUX", 18),
        ("R", "ground"), ("R", 300),
    ],
    [  # 5
        ("R", ("x>", 122)), ("RJ", 36), ("RUX", "crystal"), ("R", 8), ("RUX", "crystal"),
        ("R", 8), ("RUX", 18), ("R", "ground"), ("R", 400),
    ],
    [  # 6
        ("R", ("x>", 84)), ("RJ", 36), ("RUX", "crystal"), ("R", 8), ("RUX", "crystal"),
        ("R", 8), ("RUX", 18), ("R", "ground"), ("R", ("x>", 520)), ("RJ", "wall"),
        ("R", 20), *CHIMNEY, *CHIMNEY, ("LJ", "wall"), ("L", 8), ("RJ", 60), ("R", 200),
    ],
    [  # 7
        ("R", ("x>", 80)), *RIGHT_JUMP, ("R", ("x>", 222)), *RIGHT_JUMP,
        ("R", ("x>", 325)), *RIGHT_JUMP, ("R", ("x>", 445)), *RIGHT_JUMP, ("R", 300),
    ],
    [  # 8
        ("R", ("x>", 112)), *RIGHT_JUMP, ("R", ("x>", 202)), *RIGHT_JUMP,
        ("R", ("x>", 302)), ("RJ", 36), ("RUX", "crystal"), ("R", 14), ("RUX", 18),
        ("R", "ground"), ("R", 400),
    ],
    [  # 9
        ("R", ("x>", 104)), *RIGHT_JUMP, ("R", ("x>", 176)), ("RJ", 48), ("RUX", "crystal"),
        ("R", 14), ("RUX", 18), ("R", "ground"), ("R", ("x>", 444)), ("RJ", 36),
        ("RUX", 18), ("R", "ground"), ("R", 300),
    ],
    [  # 10
        *ROOM_10_CLIMB, ("L", ("x<", 416)), ("LJ", 24), ("LX", "crystal"), ("L", 14),
        ("LX", "crystal"), ("L", 14), ("LUX", 18), ("L", "ground"), ("L", 300),
    ],
]


def play(session, script, offset=0, start_delay=0):
    """Runs a script until the room is left or the player dies; returns the events.

    `offset` moves every position trigger by that many px in the direction of travel.
    """
    seen = [event for _ in range(start_delay) for event in session.step(Commands())]
    for keys, until in script:
        move_x = ("R" in keys) - ("L" in keys)
        move_y = ("D" in keys) - ("U" in keys)
        for count in range(1, 601):
            events = session.step(Commands(
                move_x, move_y, "J" in keys and count == 1, "J" in keys, "X" in keys and count == 1
            ))
            seen += events
            if {"died", "room", "completed"} & set(events):
                return seen
            player = session.player
            if isinstance(until, int):
                done = count >= until
            elif until == "ground":
                done = count > 1 and player.on_ground
            elif until == "wall":
                done = count > 1 and player.wall_dir != 0
            elif until == "crystal":
                done = "crystal" in events
            elif until[0] == "x>":
                done = player.x >= until[1] + offset
            else:
                done = player.x <= until[1] - offset
            if done:
                break
        else:
            return seen
    return seen


def run(session, steps, **commands):
    return [event for _ in range(steps) for event in session.step(Commands(**commands))]


def make_room(*marks, **options):
    """A walled room with a floor at row 15; marks are (char, col, row)."""
    grid = [["#"] * COLS if r in (0, 15, 16, 17) else ["#"] + ["."] * 30 + ["#"] for r in range(ROWS)]
    grid[14][3] = "P"
    grid[14][28] = "E"
    for char, col, row in marks:
        grid[row][col] = char
    return Room("teste", tuple("".join(row) for row in grid), **options)


class TestRoomData(unittest.TestCase):
    def test_ac12_ten_rooms_of_one_screen_with_start_and_exit(self):
        self.assertEqual(len(ROOMS), 10)
        for room in ROOMS:
            self.assertEqual([len(row) for row in room.rows], [COLS] * ROWS, room.name)
            text = "".join(room.rows)
            self.assertEqual(text.count("P"), 1, room.name)
            self.assertIn("E", text, room.name)
            self.assertLessEqual(set(text), set("#.=^v<>~*PE"), room.name)
            self.assertEqual(set(room.rows[0]), {"#"}, room.name)
            self.assertEqual({row[0] + row[-1] for row in room.rows}, {"##"}, room.name)

    def test_ac19_room_names_are_well_encoded_and_drawable(self):
        pygame.font.init()
        font = pygame.font.Font(None, 24)

        def bitmap(char):
            surface = font.render(char, True, (255, 255, 255))
            return surface.get_size(), pygame.image.tobytes(surface, "RGBA")

        notdef = bitmap("\uffff")
        for room in ROOMS:
            # \u00c3 and \u00c2 are what UTF-8 read as cp1252 leaves behind.
            self.assertFalse(set(room.name) & set("\u00c3\u00c2\u25af"), ascii(room.name))
            for char in room.name:
                self.assertTrue(char in SYMBOL_SHAPES or bitmap(char) != notdef, ascii(room.name))

    def test_ac13_progression_of_mechanics(self):
        texts = ["".join(room.rows) for room in ROOMS]
        for index, text in enumerate(texts):
            number = index + 1
            if number <= 3:
                self.assertNotIn("*", text, number)
                self.assertNotIn("=", text, number)
            elif number <= 6:
                self.assertIn("*", text, number)
                self.assertNotIn("=", text, number)
            else:
                self.assertIn("=", text, number)
        self.assertTrue(all(c in "".join(texts[:3]) for c in "^~"))
        self.assertEqual([bool(room.rise_speed) for room in ROOMS], [False] * 9 + [True])


class TestSolutions(unittest.TestCase):
    def assert_solves(self, index, **variation):
        session = Session(index)
        events = play(session, SOLUTIONS[index], **variation)
        self.assertNotIn("died", events, (index + 1, variation))
        expected = "completed" if index == 9 else "room"
        self.assertEqual(events[-1], expected, (index + 1, variation))

    def test_ac15_every_room_has_a_solution(self):
        for index in range(len(ROOMS)):
            with self.subTest(room=index + 1):
                self.assert_solves(index)

    def test_ac15_solutions_tolerate_early_and_late_inputs(self):
        for index in range(len(ROOMS)):
            for offset in (-4, 4):
                with self.subTest(room=index + 1, offset=offset):
                    self.assert_solves(index, offset=offset)

    def test_escape_tolerates_a_slow_start(self):
        self.assert_solves(9, start_delay=round(3 / DT))

    def test_ac13_crystal_rooms_need_the_crystal(self):
        for index in (3, 4, 5, 7, 8, 9):
            with self.subTest(room=index + 1):
                room = ROOMS[index]
                rows = tuple(row.replace("*", ".") for row in room.rows)
                rooms = list(ROOMS)
                rooms[index] = Room(room.name, rows, room.rise_speed, room.rise_delay)
                events = play(Session(index, rooms), SOLUTIONS[index])
                self.assertNotIn("room", events)
                self.assertNotIn("completed", events)


class TestDeathAndRespawn(unittest.TestCase):
    def test_ac10_hazards_and_pit_respawn_in_the_same_room_within_a_second(self):
        floor_hazards = [("^", 6, 14), ("~", 6, 14), ("<", 6, 14)]
        for mark in floor_hazards:
            session = Session(0, [make_room(mark)])
            events = run(session, 120, move_x=1)
            self.assertIn("died", events, mark)
        pit = [(".", col, row) for col in range(6, 9) for row in (15, 16, 17)]
        session = Session(0, [make_room(*pit)])
        start = (session.player.x, session.player.y)
        steps = 0
        while "died" not in session.step(Commands(move_x=1)):
            steps += 1
            self.assertLess(steps, 600)
        self.assertTrue(session.dead)
        waited = 0
        while "respawned" not in session.step(Commands()):
            waited += 1
        self.assertLess((waited + 1) * DT, 1)
        self.assertEqual((session.room_index, session.deaths, session.dead), (0, 1, False))
        self.assertEqual((session.player.x, session.player.y), start)

    def test_ac10_death_restores_the_room(self):
        marks = [("=", 4, 15), ("*", 3, 13), ("^", 8, 14)]
        session = Session(0, [make_room(*marks)])
        session.player.can_dash = False
        session.player.y -= 25
        self.assertIn("crystal", run(session, 1))
        while "died" not in session.step(Commands(move_x=1)):
            pass
        run(session, 120)
        self.assertEqual(session.deaths, 1)
        self.assertTrue(session.crystals[0].active)
        self.assertFalse(session.crumbles[0].gone or session.crumbles[0].shaking)

    def test_restart_room_does_not_count_a_death(self):
        session = Session(2)
        run(session, 60, move_x=1)
        session.restart_room()
        self.assertEqual((session.deaths, session.room_index), (0, 2))
        self.assertEqual(session.player.x, Session(2).player.x)


class TestMechanics(unittest.TestCase):
    def test_crystal_recharges_the_dash_and_comes_back(self):
        session = Session(0, [make_room(("*", 8, 10))])
        player = session.player
        player.x, player.y = 8 * TILE + 4, 10 * TILE
        self.assertNotIn("crystal", run(session, 1))  # dash still available
        player.can_dash = False
        self.assertIn("crystal", run(session, 1))
        self.assertTrue(player.can_dash)
        self.assertFalse(session.crystals[0].active)
        run(session, round(3 / DT))
        self.assertTrue(session.crystals[0].active)

    def test_crumbling_platform_shakes_then_falls_and_stays_gone(self):
        session = Session(0, [make_room(("=", 3, 15), ("=", 4, 15))])
        self.assertEqual(len(session.crumbles), 1)
        run(session, 30)
        self.assertTrue(session.crumbles[0].shaking)
        self.assertIn("crumbled", run(session, 60))
        run(session, round(3 / DT))
        self.assertTrue(session.crumbles[0].gone)

    def test_sewage_waits_then_rises_and_kills(self):
        session = Session(0, [make_room(rise_speed=20.0, rise_delay=1.0)])
        run(session, 100)
        self.assertEqual(session.sewage_y, 360)
        steps = 0
        while "died" not in session.step(Commands()):
            steps += 1
            self.assertLess(steps, 1000)
        self.assertLessEqual(session.sewage_y, session.player.y + HEIGHT)
        run(session, 120)
        self.assertGreater(session.sewage_y, 340)
        self.assertIsNone(Session(0).sewage_y)

    def test_ac12_exit_leads_to_next_room_and_last_one_completes(self):
        rooms = [make_room(("E", 4, 14)), make_room(("E", 4, 14))]
        session = Session(0, rooms)
        while "room" not in session.step(Commands(move_x=1)):
            pass
        self.assertEqual((session.room_index, session.completed), (1, False))
        self.assertEqual(session.player.x, 3 * TILE + 4)
        events = run(session, 30, move_x=1)
        self.assertIn("completed", events)
        self.assertTrue(session.completed)
        self.assertEqual(run(session, 10, move_x=1), [])

    def test_dash_and_landing_are_reported(self):
        session = Session(0, [make_room()])
        run(session, 1)
        events = run(session, 1, move_y=-1, dash_pressed=True)
        self.assertIn("dash", events)
        self.assertIn("land", run(session, 120))


if __name__ == "__main__":
    unittest.main()

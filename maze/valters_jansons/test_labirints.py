"""Pārbaudes bez loga. Palaist: python -m unittest test_labirints -v"""
import unittest

import algoritmi as a


def valid_walk(maze, path):
    """Ceļš sākas A, beidzas B, un katrs solis ir uz blakus esošu brīvu šūnu."""
    return (path[0] == maze.start and path[-1] == maze.goal
            and all(near in maze.neighbours(cell) for cell, near in zip(path, path[1:])))


class Algorithms(unittest.TestCase):
    def test_all_course_maps(self):
        maps, _ = a.find_maps()
        self.assertGreaterEqual(len(maps), 3)
        for maze in maps:
            results = {name: solve(maze) for name, solve in a.ALGORITHMS.items()}
            shortest = results["BFS"].steps
            for name, result in results.items():
                if name == "Labā roka" and not result.path:
                    continue                       # kartē ar cilpām tā drīkst neatrast
                self.assertTrue(valid_walk(maze, result.path), (maze.name, name))
                self.assertGreaterEqual(result.steps, shortest, (maze.name, name))
            for name in ("A*", "Divpusējā BFS"):
                self.assertEqual(results[name].steps, shortest, (maze.name, name))

    def test_shortest_on_200_random_mazes(self):
        for seed in range(200):
            maze = a.generate(15, 21, loops=seed % 5 / 10, seed=seed)
            shortest = a.bfs(maze).steps
            self.assertEqual(a.a_star(maze).steps, shortest, seed)
            self.assertEqual(a.two_sided(maze).steps, shortest, seed)

    def test_right_hand_works_without_loops(self):
        for seed in range(30):
            self.assertTrue(a.right_hand(a.generate(15, 21, seed=seed)).path)

    def test_no_way_to_goal(self):
        maze = a.Maze("#####\n#A#B#\n#####")
        for name, solve in a.ALGORITHMS.items():
            self.assertEqual(solve(maze).path, [], name)


class Files(unittest.TestCase):
    def test_other_marks_and_solution_below(self):
        maze = a.Maze("XXXXX\nXS.EX\nXXXXX\n\nSoļi: 2\n")
        self.assertEqual(maze.rows, ("#####", "#A B#", "#####"))

    def test_bad_maps_are_rejected(self):
        for text in ("", "###\n#A#\n###", "####\n#AB#\n###", "#####\n#A?B#\n#####", "#####\n#AAB#\n#####"):
            with self.assertRaises(ValueError, msg=text):
                a.Maze(text)

    def test_my_map_is_found(self):
        self.assertIn(f"{a.HERE.name}/karte_valters.txt", [maze.name for maze in a.find_maps()[0]])


if __name__ == "__main__":
    unittest.main()

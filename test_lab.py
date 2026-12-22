import unittest

from lab import Health, candidates, probe, run, target


class LabTests(unittest.TestCase):
    def test_endpoints(self):
        with target() as server:
            self.assertEqual(probe(server), 200)
            self.assertEqual(probe(server, '/missing'), 404)
            server.health_code = 503
            self.assertEqual(probe(server), 503)

    def test_failure_streak_resets(self):
        state = Health()
        for status in [503, 200, 404]:
            state.observe(status)
            self.assertTrue(state.healthy)
        state.observe(None)
        self.assertFalse(state.healthy)

    def test_recovery_streak_resets(self):
        state = Health(False)
        for status in [200, 503, 200]:
            state.observe(status)
            self.assertFalse(state.healthy)
        state.observe(200)
        self.assertTrue(state.healthy)

    def test_empty_group(self):
        self.assertEqual(candidates({}), ('empty', []))

    def test_fail_open(self):
        group = {'A': Health(False), 'B': Health(False)}
        self.assertEqual(candidates(group), ('fail-open', ['A', 'B']))

    def test_http_sequence(self):
        rows = run()
        self.assertEqual([r[4] for r in rows],
                         ['A,B', 'A,B', 'A', 'A', 'A,B', 'A,B', 'A', 'A', 'A,B'])
        self.assertEqual([r[0] for r in rows if r[3] == 'fail-open'], [5, 6])
        self.assertTrue(all(code in (200, 503) for row in rows for code in row[1:3]))


if __name__ == '__main__':
    unittest.main()

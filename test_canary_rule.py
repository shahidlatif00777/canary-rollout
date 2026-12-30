import unittest
from canary_rule import error_rule, full_rule


def route(requests, e5=0, e4=0, slow=0):
    return {"requests": requests, "5xx": e5, "4xx": e4, "slow": slow}


class CanaryRuleTests(unittest.TestCase):
    def test_many_more_errors_stops(self):
        # old 1%, new 5%, 300 new requests
        self.assertEqual(error_rule((3000, 30), (300, 15)), "stop")

    def test_too_few_requests_goes_on(self):
        # new has 50% errors, but only 10 requests
        self.assertEqual(error_rule((3000, 30), (10, 5)), "go on")

    def test_announced_4xx_is_ignored(self):
        old = {"/v1/upload": route(2000, e4=20)}   # 1%
        new = {"/v1/upload": route(300, e4=45)}    # 15%
        self.assertEqual(full_rule(old, new)[0], "stop")
        self.assertEqual(full_rule(old, new, expected=["4xx:/v1/upload"])[0], "go on")


if __name__ == "__main__":
    unittest.main()

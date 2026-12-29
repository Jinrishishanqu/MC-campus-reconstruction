import unittest
from unittest.mock import Mock
from photo_agent.tests.test_intake import PrivateCase, picture
from photo_agent.agent import identify
from photo_agent.intake import ingest
from photo_agent.catalog import Index


class References(PrivateCase):
    def setUp(self):
        super().setUp()
        picture(self.folder/"x.jpg", 330)
        ingest(self.s, self.folder)
        self.row = self.s.db.execute("SELECT * FROM photos").fetchone()
        self.api = Mock(external=False)
        self.api.ask.return_value = dict(label="采矿楼", campus="YL", area="exterior", readable="",
                                         confidence=.96, reason="一致参考")
        self.hit = dict(code="a", name="采矿楼", target="way/1", inliers=54, spread=.08, same=False, campus="YL")

    def test_same_image_not_a_second_vote(self):
        hits = [self.hit, dict(self.hit, code="b", same=True)]
        self.assertFalse(identify(self.s, self.api, self.row, Index(self.s), hits)["assigned"])

    def test_conflicting_other_building(self):
        hits = [self.hit, dict(self.hit, code="b", target="way/382786880")]
        self.assertFalse(identify(self.s, self.api, self.row, Index(self.s), hits)["assigned"])

    def test_two_independent_references(self):
        hits = [self.hit, dict(self.hit, code="b")]
        self.assertTrue(identify(self.s, self.api, self.row, Index(self.s), hits)["assigned"])
        self.assertEqual(self.s.photo(self.row["hash"])["source"], "vision")

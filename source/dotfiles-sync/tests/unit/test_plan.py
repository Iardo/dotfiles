import tempfile
import unittest
from pathlib import Path

from engine.globals.config import BRUNO, SPECS
from engine.globals.paths import Paths
from engine.sync.plan import apply_action, is_included, plan_repo

REPO = "rootstack/software/app"


class PlanRepoTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.paths = Paths(works=root / "works", sync=root / "sync")
        self.project = self.paths.works / REPO
        self.llms = self.project / ".llms"
        self.docs = self.project / "docs"
        self.llms.mkdir(parents=True)
        self.docs.mkdir()
        for sub in ("plans", "specs", "temps"):
            (self.paths.sync / REPO / sub).mkdir(parents=True)

    def run_all(self) -> None:
        for action in plan_repo(self.paths, SPECS, REPO):
            apply_action(action)

    def kinds(self) -> list:
        return [action.kind for action in plan_repo(self.paths, SPECS, REPO)]

    def test_a_new_project_gets_its_folders_and_its_links(self):
        (self.llms / "x").mkdir()
        fresh = Paths(works=self.paths.works, sync=self.paths.sync.parent / "other")
        kinds = [action.kind for action in plan_repo(fresh, SPECS, REPO)]
        self.assertEqual(kinds, ["mkdir", "mkdir", "mkdir", "link", "link", "link"])

    def test_missing_links_are_created_and_then_nothing_is_left(self):
        self.run_all()
        self.assertTrue((self.docs / "plans").is_symlink())
        self.assertTrue((self.docs / "specs").is_symlink())
        self.assertTrue((self.project / "temps").is_symlink())
        self.assertEqual(self.kinds(), [])

    def test_an_env_file_in_the_synced_tree_gets_its_link(self):
        (self.paths.sync / REPO / "env.md").write_text("env")
        self.run_all()
        self.assertTrue((self.llms / "env.md").is_symlink())
        self.assertEqual((self.llms / "env.md").read_text(), "env")

    def test_no_env_file_in_the_synced_tree_means_no_link(self):
        self.run_all()
        self.assertFalse((self.llms / "env.md").exists())

    def test_a_mem_file_in_the_synced_tree_gets_its_link(self):
        (self.paths.sync / REPO / "mem.md").write_text("mem")
        self.run_all()
        self.assertTrue((self.llms / "mem.md").is_symlink())
        self.assertEqual((self.llms / "mem.md").read_text(), "mem")

    def test_no_mem_file_in_the_synced_tree_means_no_link(self):
        self.run_all()
        self.assertFalse((self.llms / "mem.md").exists())

    def test_a_real_env_file_is_a_conflict_and_is_kept(self):
        (self.paths.sync / REPO / "env.md").write_text("synced")
        (self.llms / "env.md").write_text("mine")
        self.assertIn("conflict", self.kinds())
        self.assertEqual((self.llms / "env.md").read_text(), "mine")

    def test_an_empty_real_folder_is_replaced_by_the_link(self):
        (self.docs / "plans").mkdir()
        self.run_all()
        self.assertTrue((self.docs / "plans").is_symlink())

    def test_the_files_of_a_real_folder_are_moved_before_linking(self):
        (self.docs / "specs" / "T-1").mkdir(parents=True)
        (self.docs / "specs" / "T-1" / "T-1-spec.md").write_text("spec")
        self.run_all()
        self.assertTrue((self.docs / "specs").is_symlink())
        self.assertTrue((self.project / "temps").is_symlink())
        self.assertEqual((self.paths.sync / REPO / "specs" / "T-1" / "T-1-spec.md").read_text(), "spec")

    def test_a_clashing_file_is_a_conflict_and_nothing_moves(self):
        (self.docs / "plans").mkdir()
        (self.docs / "plans" / "a.md").write_text("local")
        (self.paths.sync / REPO / "plans" / "a.md").write_text("synced")
        kinds = self.kinds()
        self.assertIn("conflict", kinds)
        self.assertNotIn("link", kinds[: kinds.index("conflict")])
        self.run_all()
        self.assertTrue((self.docs / "plans" / "a.md").exists())
        self.assertFalse((self.docs / "plans").is_symlink())

    def test_a_project_can_live_under_another_path_in_the_synced_tree(self):
        other = self.paths.sync / "rootstack/software/renamed"
        for sub in ("plans", "specs", "temps"):
            (other / sub).mkdir(parents=True)
        for action in plan_repo(self.paths, SPECS, REPO, "rootstack/software/renamed"):
            apply_action(action)
        self.assertEqual((self.docs / "plans").resolve(), (other / "plans").resolve())

    def test_a_link_in_the_old_place_is_removed_when_the_new_one_is_made(self):
        for name in ("plans", "specs"):
            (self.llms / name).symlink_to(self.paths.sync / REPO / name)
        self.assertEqual(self.kinds().count("unlink"), 2)
        self.run_all()
        self.assertFalse((self.llms / "plans").exists())
        self.assertTrue((self.docs / "plans").is_symlink())
        self.assertEqual(self.kinds(), [])

    def test_an_old_link_that_points_elsewhere_is_left_alone(self):
        (self.llms / "plans").symlink_to(self.paths.works)
        self.assertNotIn("unlink", self.kinds())

    def test_the_links_are_added_once_to_the_git_exclude_of_the_project(self):
        (self.project / ".git").mkdir()
        self.run_all()
        lines = (self.project / ".git" / "info" / "exclude").read_text().splitlines()
        self.assertEqual(lines, ["/docs/plans", "/docs/specs", "/temps"])
        self.assertEqual(self.kinds(), [])

    def test_only_the_included_folders_are_synced(self):
        self.assertTrue(is_included(self.paths, SPECS, REPO))
        self.assertTrue(is_included(self.paths, SPECS, "rootstack"))
        self.assertFalse(is_included(self.paths, SPECS, "iardo/software/gitrepo/dotfiles"))
        self.assertFalse(is_included(self.paths, SPECS, "rootstack-other/app"))

    def test_a_link_that_points_elsewhere_is_a_conflict(self):
        (self.docs / "plans").symlink_to(self.paths.works)
        self.assertIn("conflict", self.kinds())


class BrunoProfileTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.paths = Paths(works=root / "works", sync=root / "sync")
        self.project = self.paths.works / REPO
        self.project.mkdir(parents=True)

    def test_a_project_without_a_synced_folder_is_left_out(self):
        self.assertFalse(is_included(self.paths, BRUNO, REPO))

    def test_a_project_with_a_synced_folder_gets_one_link_to_it(self):
        (self.paths.sync / REPO).mkdir(parents=True)
        self.assertTrue(is_included(self.paths, BRUNO, REPO))
        for action in plan_repo(self.paths, BRUNO, REPO):
            apply_action(action)
        link = self.project / ".bruno-sync"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), (self.paths.sync / REPO).resolve())
        self.assertEqual(plan_repo(self.paths, BRUNO, REPO), [])

    def test_the_files_of_a_real_folder_are_moved_into_the_synced_one(self):
        (self.paths.sync / REPO).mkdir(parents=True)
        (self.project / ".bruno-sync").mkdir()
        (self.project / ".bruno-sync" / "bruno.json").write_text("x")
        for action in plan_repo(self.paths, BRUNO, REPO):
            apply_action(action)
        self.assertTrue((self.project / ".bruno-sync").is_symlink())
        self.assertEqual((self.paths.sync / REPO / "bruno.json").read_text(), "x")

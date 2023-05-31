import unittest

from engine.kickstart.render import DIR_MEDIA, KickstartOptions, render


class KickstartTest(unittest.TestCase):
    def test_the_interactive_kickstart_leaves_the_disk_and_the_user_to_the_installer(self):
        text = render(KickstartOptions(host="iardo-desktop-game-gnu"))
        for command in ("clearpart", "autopart", "zerombr", "user --", "rootpw", "lang ", "timezone"):
            self.assertNotIn(command, text)
        self.assertIn("HOST=%s", text)
        self.assertIn("'iardo-desktop-game-gnu' 'reboot'", text)

    def test_without_a_host_the_machine_is_left_to_ask(self):
        text = render(KickstartOptions())
        self.assertIn("'' 'reboot'", text)

    def test_the_unattended_kickstart_answers_everything_and_powers_off(self):
        text = render(KickstartOptions(host="x", finish="poweroff", unattended=True))
        for command in ("clearpart --all", "autopart", "user --name=admin --password=admin", "\npoweroff\n"):
            self.assertIn(command, text)

    def test_the_files_are_taken_from_the_media_folder(self):
        text = render(KickstartOptions(host="x"))
        self.assertIn(f'[ -d "$folder/{DIR_MEDIA}" ]', text)
        self.assertIn("$media/tree.tar.gz", text)

    def test_an_unknown_finish_is_refused(self):
        with self.assertRaises(ValueError):
            render(KickstartOptions(host="x", finish="sleep"))


class VirtualPackagesTest(unittest.TestCase):
    def test_only_the_unattended_iso_carries_the_virtual_machine_agents(self):
        self.assertIn("spice-vdagent", render(KickstartOptions(host="x", unattended=True)))
        self.assertNotIn("spice-vdagent", render(KickstartOptions(host="x")))

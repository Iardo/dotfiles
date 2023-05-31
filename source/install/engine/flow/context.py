from dataclasses import dataclass
from typing import Optional

from engine.config.catalog import Catalog
from engine.config.host import Host
from engine.system.manager import PackageManager, package_manager_for
from engine.globals.paths import Paths
from engine.system.shell import System


@dataclass
class Context:
    paths: Paths
    system: System
    host: Host
    catalog: Catalog
    backup: bool = False
    _manager: Optional[PackageManager] = None

    @property
    def manager(self) -> PackageManager:
        if self._manager is None:
            self._manager = package_manager_for(self.host.distribution, self.system)
        return self._manager

"""Explicit references for reviewed dead code false positives."""

from pyrig.rig.configs.base.config_file import ConfigFile
from pyrig.rig.configs.base.shell import ShellConfigFile
from pyrig.rig.configs.base.string_ import StringConfigFile
from pyrig.rig.configs.base.workflow import WorkflowConfigFile
from pyrig.rig.tools.base.tool import Tool

from pyrig_containers.rig.configs.containers.compose import (
    ComposeBuildConfigFile,
    ComposeConfigFile,
    ComposePullConfigFile,
)
from pyrig_containers.rig.configs.containers.compose_up import ComposeUpConfigFile
from pyrig_containers.rig.configs.containers.file import ContainerfileConfigFile
from pyrig_containers.rig.tools.containers.engine import ContainerEngine
from pyrig_containers.rig.tools.containers.registry import ContainerRegistry
from pyrig_containers.rig.tools.linting.compose import ComposeLinter
from pyrig_containers.rig.tools.linting.container_file import ContainerfileLinter

_CONFIG_FILE_OVERRIDES = (
    ComposeConfigFile._configs,  # noqa: SLF001
    ConfigFile.extension,
    ConfigFile.extension_separator,
    ConfigFile.parent_path,
    ConfigFile.stem,
    ShellConfigFile.script,
    StringConfigFile.content,
    WorkflowConfigFile.workflow_triggers,
)
_CONFIG_FILES = (
    ComposeConfigFile,
    ComposeBuildConfigFile,
    ComposePullConfigFile,
    ComposeUpConfigFile,
    ContainerfileConfigFile,
)
_TOOLS = (
    ComposeLinter,
    ContainerEngine,
    ContainerfileLinter,
    ContainerRegistry,
)
_TOOLS_OVERRIDES = (
    Tool.dev_dependencies,
    Tool.group,
    Tool.link_url,
    Tool.name,
)

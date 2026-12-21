"""Compose configuration management."""

from abc import abstractmethod
from collections.abc import Callable, Iterable
from operator import itemgetter
from pathlib import Path
from types import ModuleType
from typing import Any, override

from pyrig.core.iterate import sorted_dict
from pyrig.core.resources import resource_content
from pyrig.core.strings import normalize_func_name
from pyrig.rig.configs.base.yaml import YMLDictConfigFile, commented_map
from pyrig.rig.tools.linting.yaml import YAMLLinter
from pyrig.rig.tools.packages.manager import PackageManager
from pyrig_runtime.core.strings import snake_to_kebab_case

from pyrig_containers.rig.tools.containers.registry import ContainerRegistry


class ComposeOverrideConfigFile(YMLDictConfigFile):
    """Configure a Compose override file for a specific mode."""

    @abstractmethod
    def mode(self) -> str:
        """Return the Compose override mode."""

    @override
    def parent_path(self) -> Path:
        """Return the directory containing the mode overrides."""
        return ComposeConfigFile.I.override_file(self.mode()).parent

    @override
    def stem(self) -> str:
        """Return the override filename stem."""
        return ComposeConfigFile.I.override_file(self.mode()).stem


class ComposeAppOverrideConfigFile(ComposeOverrideConfigFile):
    """Configure the app service for a specific Compose mode."""

    @abstractmethod
    def service_app_settings(self) -> dict[str, Any]:
        """Return the app service settings for this mode."""

    @override
    def _configs(self) -> dict[str, Any]:
        """Return the app service override."""
        return {
            "services": {
                ComposeConfigFile.I.service_app_name(): self.service_app_settings(),
            },
        }


class ComposeBuildConfigFile(ComposeAppOverrideConfigFile):
    """Configure the app image to be built locally."""

    @override
    def mode(self) -> str:
        """Return the build mode."""
        return "build"

    @override
    def service_app_settings(self) -> dict[str, Any]:
        """Return the app build settings."""
        return {"build": {}}


class ComposeConfigFile(YMLDictConfigFile):
    """The project's generated Compose configuration."""

    @override
    def stem(self) -> str:
        """Return `"compose"`."""
        return "compose"

    @override
    def _configs(self) -> dict[str, Any]:
        """Return the project name, services, and any named volumes."""
        configs = {
            "name": self.name(),
            "services": self.services_configs(),
        }
        if volumes := self.named_volumes():
            configs["volumes"] = sorted_dict(volumes)
        return configs

    @override
    def parent_path(self) -> Path:
        """Return the project root directory."""
        return Path()

    def depends_on(
        self,
        *,
        service: Callable[[], dict[str, Any]],
        condition: str | None = "service_healthy",
    ) -> dict[str, Any]:
        """Return a Compose `depends_on` mapping.

        Args:
            service: Dependency service builder.
            condition: Compose dependency condition; defaults to `service_healthy`
                and is omitted when `None`.

        Returns:
            A `depends_on` mapping suitable for `service(..., depends_on=...)`.
        """
        options = {}
        if condition is not None:
            options["condition"] = condition
        return {
            self.service_name(service): {
                **options,
            },
        }

    def health_check(  # noqa: PLR0913
        self,
        *,
        test: Iterable[str] | None = None,
        interval: str | None = None,
        timeout: str | None = None,
        retries: int | None = None,
        start_period: str | None = None,
        start_interval: str | None = None,
        disable: bool | None = None,
    ) -> dict[str, Any]:
        """Return Compose health check settings.

        Args:
            test: Iterable of command arguments, such as `["CMD", "true"]`.
            interval: Duration between checks, such as `30s`.
            timeout: Duration before a check times out.
            retries: Number of consecutive failures before becoming unhealthy.
            start_period: Initialization period for the container.
            start_interval: Duration between checks during initialization.
            disable: Whether to disable the image's health check.

        Returns:
            Health check settings with options omitted when `None`.
        """
        settings: dict[str, Any] = {}
        if test is not None:
            settings["test"] = list(test)
        if interval is not None:
            settings["interval"] = interval
        if timeout is not None:
            settings["timeout"] = timeout
        if retries is not None:
            settings["retries"] = retries
        if start_period is not None:
            settings["start_period"] = start_period
        if start_interval is not None:
            settings["start_interval"] = start_interval
        if disable is not None:
            settings["disable"] = disable
        return settings

    def override_file(self, mode: str) -> Path:
        """Return the Compose override path for a mode.

        Args:
            mode: Override mode used in the filename.

        Returns:
            Path to the override file.
        """
        return self.modes_dir() / f"{mode}.{self.extension()}"

    def port(  # noqa: PLR0913
        self,
        target: int | str,
        published: int | str | None = None,
        *,
        host_ip: str | None = None,
        protocol: str | None = None,
        app_protocol: str | None = None,
        mode: str | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Return a Compose long-syntax port mapping.

        Args:
            target: Port or port range inside the container.
            published: Host port or port range; omitted for automatic allocation.
            host_ip: Host address to bind.
            protocol: Transport protocol, such as `tcp` or `udp`.
            app_protocol: Application protocol, such as `http`.
            mode: Port publication mode, such as `host` or `ingress`.
            name: Human-readable name for the port mapping.

        Returns:
            A Compose port mapping configuration.
        """
        port: dict[str, Any] = {}
        if name is not None:
            port["name"] = name
        port["target"] = target
        if host_ip is not None:
            port["host_ip"] = host_ip
        if published is not None:
            port["published"] = published
        if protocol is not None:
            port["protocol"] = protocol
        if app_protocol is not None:
            port["app_protocol"] = app_protocol
        if mode is not None:
            port["mode"] = mode
        return port

    def service_app_name(self) -> str:
        """Return the app service name."""
        return self.service_name(self.service_app)

    def volume(
        self,
        host_path: Path,
        container_path: Path,
        *,
        type_: str = "volume",
        read_only: bool = False,
    ) -> dict[str, Any]:
        """Return a Compose long-syntax volume mount.

        Args:
            host_path: Relative host path or named volume identifier.
            container_path: Mount destination relative to the container root.
            type_: Compose mount type, such as `volume` or `bind`; defaults to `volume`.
            read_only: Whether to mount the volume read-only; defaults to `False`.

        Returns:
            A Compose volume mount configuration.
        """
        source = host_path.as_posix()
        if type_ == "bind":
            source = f"./{source}"
        volume: dict[str, Any] = {
            "type": type_,
            "source": source,
            "target": f"/{container_path.as_posix()}",
        }
        if read_only:
            volume["read_only"] = True
        return volume

    def modes_dir(self) -> Path:
        """Return the directory containing Compose mode overrides."""
        return self.parent_path() / "compose-modes"

    def name(self) -> str:
        """Return the Compose project name derived from the package manager."""
        return PackageManager.I.project_name().lower()

    def named_volumes(self) -> dict[str, Any]:
        """Return named volume declarations; override to add persistent storage."""
        return {}

    def services_configs(self) -> dict[str, dict[str, Any]]:
        """Assemble service configurations keyed by their derived names."""
        return {
            name: settings
            for service in sorted(self.services(), key=self.service_name)
            for name, settings in self.service_as_dict(service).items()
        }

    def service_as_dict(
        self,
        service: Callable[[], dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        """Call a service builder and key its settings by the derived name.

        Args:
            service: Service settings builder.

        Returns:
            Mapping from the derived service name to its settings.
        """
        settings = service()
        return {self.service_name(service): settings}

    def services(self) -> tuple[Callable[[], dict[str, Any]], ...]:
        """Return the service builders for this Compose configuration."""
        return (self.service_app,)

    def service_app(self) -> dict[str, Any]:
        """Return the app service."""
        return self.service(**self.service_app_settings())

    def service_name(self, method: Callable[[], dict[str, Any]]) -> str:
        """Derive a kebab-case service name from a `service_*` method.

        Args:
            method: Service settings builder.

        Returns:
            Derived service name.
        """
        return snake_to_kebab_case(
            normalize_func_name(method).removeprefix(
                f"{self.service.__name__}_",
            ),
        )

    def service(  # noqa: C901, PLR0912, PLR0913
        self,
        *,
        image: tuple[str, ModuleType] | None = None,
        pull_policy: str | None = None,
        build: dict[str, Any] | None = None,
        entrypoint: Iterable[str] = (),
        command: Iterable[str] = (),
        env_file: Iterable[Any] = (),
        environment: dict[str, Any] | None = None,
        secrets: Iterable[Any] = (),
        ports: Iterable[dict[str, Any]] = (),
        networks: dict[str, Any] | None = None,
        volumes: Iterable[dict[str, Any]] = (),
        tmpfs: Iterable[Path] = (),
        depends_on: dict[str, Any] | None = None,
        restart: str | None = None,
        health_check: dict[str, Any] | None = None,
        cpus: float = 0.5,
        memory: str = "512M",
        labels: dict[str, Any] | None = None,
        user: str | None = None,
        read_only: bool = True,
        cap_drop: Iterable[str] = ("ALL",),
        cap_add: Iterable[str] = (),
        security_opt: Iterable[str] = ("no-new-privileges:true",),
    ) -> dict[str, Any]:
        """Return service settings with ordered keys and hardening defaults.

        List-valued options accept iterables and are emitted as lists.

        Args:
            image: `(resource name, package)` tuple for reading a pinned image
                reference from package resources.
            pull_policy: Image pull policy.
            build: Build configuration.
            entrypoint: Entrypoint arguments overriding the image default.
            command: Command arguments overriding the image default.
            env_file: Environment files.
            environment: Container environment variables.
            secrets: Secrets granted to the service.
            ports: Long-syntax port mappings, sorted by target as a string;
                omitted when empty.
            networks: Network names mapped to their service-specific options.
            volumes: Long-syntax mounts, sorted by target; omitted when empty.
            tmpfs: Tmpfs mount paths, rendered as absolute paths with `:U,mode=700`;
                omitted when empty.
            depends_on: Dependency service names mapped to their conditions.
            restart: Container restart policy.
            health_check: Container health check options.
            cpus: CPU limit under `deploy.resources.limits`, rendered without
                trailing zeros; defaults to `0.5`.
            memory: Memory limit under `deploy.resources.limits`; defaults to
                `512M`.
            labels: Container labels.
            user: User running the container.
            read_only: Whether the container filesystem is read-only; defaults to
                `True`.
            cap_drop: Linux capabilities to drop; defaults to `["ALL"]`.
            cap_add: Linux capabilities to add; omitted when empty.
            security_opt: Security options; defaults to `["no-new-privileges:true"]`.

        Returns:
            Service settings; the name is derived during assembly.
        """
        comments = {}
        comments_before = {}
        settings: dict[str, Any] = {}
        if image is not None:
            settings["image"] = self.image_from_resource(*image)
            comments_before["image"] = YAMLLinter.I.disable_line_length()
        if pull_policy is not None:
            settings["pull_policy"] = pull_policy
        if build is not None:
            settings["build"] = sorted_dict(build)
        if entrypoint != ():
            settings["entrypoint"] = list(entrypoint)
        if command != ():
            settings["command"] = list(command)
        if env_file != ():
            settings["env_file"] = list(env_file)
        if environment := environment or {}:
            settings["environment"] = sorted_dict(environment)
        if secrets != ():
            settings["secrets"] = list(secrets)
        if ports := list(ports):
            ports.sort(key=lambda port: str(port["target"]))
            settings["ports"] = ports
        if networks := networks or {}:
            settings["networks"] = sorted_dict(networks)
        if volumes := list(volumes):
            volumes.sort(key=itemgetter("target"))
            settings["volumes"] = volumes
        if tmpfs := list(tmpfs):
            settings["tmpfs"] = sorted(
                (f"/{path.as_posix()}:U,mode=700" for path in tmpfs),
            )
        if depends_on := depends_on or {}:
            settings["depends_on"] = sorted_dict(depends_on)
        if restart is not None:
            settings["restart"] = restart
        if health_check := health_check or {}:
            settings["healthcheck"] = health_check
        if labels := labels or {}:
            settings["labels"] = sorted_dict(labels)
        if user is not None:
            settings["user"] = user
        settings["deploy"] = {
            "resources": {"limits": {"cpus": format(cpus, "g"), "memory": memory}},
        }
        settings["read_only"] = read_only
        settings["cap_drop"] = sorted(cap_drop)
        if cap_add := list(cap_add):
            settings["cap_add"] = sorted(cap_add)
        settings["security_opt"] = list(security_opt)

        return commented_map(
            settings,
            comments=comments,
            comments_before=comments_before,
        )

    def service_app_settings(self) -> dict[str, Any]:
        """Return the app service settings."""
        return {
            "environment": self.service_app_environment(),
            "volumes": self.service_app_volumes(),
            "depends_on": self.service_app_depends_on(),
            "health_check": self.service_app_health_check(),
            "cap_add": self.service_app_cap_add(),
            "ports": self.service_app_ports(),
            "cpus": self.service_app_cpus(),
            "memory": self.service_app_memory(),
        }

    def image_from_resource(self, name: str, package: ModuleType) -> str:
        """Return the image reference from the resource content.

        Args:
            name: The name of the resource.
            package: The Python package containing the resource.

        Returns:
            The image reference string.
        """
        url, tag, algo, digest = resource_content(name, package).splitlines()
        return f"{url}:{tag}@{algo}:{digest}"

    def service_app_cap_add(self) -> list[str]:
        """Return capabilities to add to the app service."""
        return []

    def service_app_cpus(self) -> float:
        """Return the CPU limit of the app service."""
        return 1

    def service_app_depends_on(self) -> dict[str, Any]:
        """Return the app service dependencies; override to add dependencies."""
        return {}

    def service_app_environment(self) -> dict[str, Any]:
        """Return the app service environment; override to add variables."""
        return {}

    def service_app_health_check(self) -> dict[str, Any]:
        """Return the app service health check; override to configure one."""
        return {}

    def service_app_memory(self) -> str:
        """Return the memory limit of the app service."""
        return "1G"

    def service_app_ports(self) -> list[dict[str, Any]]:
        """Return the app service ports; override to add long-syntax port mappings."""
        return []

    def service_app_volumes(self) -> list[dict[str, Any]]:
        """Return the app volume mounts; override to add long-syntax mounts."""
        return []


class ComposePullConfigFile(ComposeAppOverrideConfigFile):
    """Configure the app image to be pulled from the registry."""

    @override
    def mode(self) -> str:
        """Return the pull mode."""
        return "pull"

    @override
    def service_app_settings(self) -> dict[str, Any]:
        """Return the app registry settings."""
        return {
            "image": ContainerRegistry.I.image_tag_latest(),
            "pull_policy": "always",
        }

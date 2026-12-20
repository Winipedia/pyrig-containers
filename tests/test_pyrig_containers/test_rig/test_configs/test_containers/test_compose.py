"""Test module."""

from collections.abc import Callable
from importlib.util import module_from_spec, spec_from_file_location
from io import StringIO
from pathlib import Path
from types import ModuleType
from typing import Any, override

import pytest
from pyrig.core.subprocesses import Args

from pyrig_containers.rig.configs.containers.compose import (
    ComposeBuildConfigFile,
    ComposeConfigFile,
    ComposePullConfigFile,
)


class TestComposeAppOverrideConfigFile:
    """Test class."""

    def test__configs(self) -> None:
        """Test method."""
        assert ComposeBuildConfigFile.I._configs() == {  # noqa: SLF001
            "services": {"app": {"build": {}}},
        }

    def test_service_app_settings(self) -> None:
        """Test method."""
        assert ComposeBuildConfigFile.I.service_app_settings() == {"build": {}}


class TestComposeBuildConfigFile:
    """Test class."""

    def test_mode(self) -> None:
        """Test method."""
        assert ComposeBuildConfigFile.I.mode() == "build"

    def test_service_app_settings(self) -> None:
        """Test method."""
        assert ComposeBuildConfigFile.I.service_app_settings() == {"build": {}}


class TestComposeConfigFile:
    """Test class."""

    def test__configs(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I._configs() == {  # noqa: SLF001
            "name": "pyrig-containers",
            "services": {
                "app": {
                    "deploy": {
                        "resources": {"limits": {"cpus": "1", "memory": "1G"}},
                    },
                    "read_only": True,
                    "cap_drop": ["ALL"],
                    "security_opt": ["no-new-privileges:true"],
                },
            },
        }

    def test_configuration_key_order(self, image_resources: ModuleType) -> None:
        """Test the generated mapping and YAML retain the intended key order."""
        compose = ComposeConfigFile.I
        health_check = compose.health_check(
            test=Args("CMD", "true"),
            interval="30s",
            timeout="5s",
            retries=3,
            start_period="1m",
            start_interval="5s",
            disable=False,
        )
        settings = compose.service(
            image=("example", image_resources),
            pull_policy="always",
            build={"context": "."},
            entrypoint=["run"],
            command=["serve"],
            env_file=[".env"],
            environment={"A": "value"},
            secrets=["secret"],
            ports=[compose.port(80, 8080)],
            networks={"default": {}},
            volumes=[compose.volume(Path("data"), Path("data"))],
            tmpfs=[Path("run"), Path("var/cache/app")],
            depends_on=compose.depends_on(service=compose.service_app),
            restart="always",
            health_check=health_check,
            labels={"example": "value"},
            user="1000",
            read_only=True,
            cap_drop=["ALL"],
            cap_add=["CHOWN"],
            security_opt=["no-new-privileges:true"],
        )
        assert settings["tmpfs"] == [
            "/run:U,mode=700",
            "/var/cache/app:U,mode=700",
        ]
        assert list(settings) == [
            "image",
            "pull_policy",
            "build",
            "entrypoint",
            "command",
            "env_file",
            "environment",
            "secrets",
            "ports",
            "networks",
            "volumes",
            "tmpfs",
            "depends_on",
            "restart",
            "healthcheck",
            "labels",
            "user",
            "deploy",
            "read_only",
            "cap_drop",
            "cap_add",
            "security_opt",
        ]
        expected_health_check_keys = [
            "test",
            "interval",
            "timeout",
            "retries",
            "start_period",
            "start_interval",
            "disable",
        ]
        assert list(health_check) == expected_health_check_keys
        assert list(settings["healthcheck"]) == expected_health_check_keys
        custom = {
            "z_extension": "last",
            "test": ["CMD", "true"],
            "a_extension": "first",
        }
        assert list(compose.service(health_check=custom)["healthcheck"]) == list(custom)
        output = StringIO()
        compose.dumper().dump({"services": {"app": settings}}, output)
        yaml = output.getvalue()
        positions = [yaml.index(f'"{key}":') for key in expected_health_check_keys]
        assert positions == sorted(positions)

    def test_depends_on(self) -> None:
        """Test method."""
        compose = ComposeConfigFile.I

        def service_database_server() -> dict[str, Any]:
            raise AssertionError

        assert compose.depends_on(service=service_database_server) == {
            "database-server": {"condition": "service_healthy"},
        }
        assert compose.depends_on(service=service_database_server, condition=None) == {
            "database-server": {},
        }
        assert compose.depends_on(service=service_database_server, condition="") == {
            "database-server": {"condition": ""},
        }
        assert compose.depends_on(
            service=service_database_server,
            condition="service_started",
        ) == {
            "database-server": {"condition": "service_started"},
        }
        assert compose.depends_on(
            service=service_database_server,
            condition="service_completed_successfully",
        ) == {
            "database-server": {"condition": "service_completed_successfully"},
        }
        assert compose.depends_on(
            service=service_database_server,
            condition="custom_condition",
        ) == {
            "database-server": {"condition": "custom_condition"},
        }

    def test_health_check(self) -> None:
        """Test optional health check settings and list-form commands."""
        compose = ComposeConfigFile.I
        assert compose.health_check() == {}
        assert compose.health_check(
            test=Args("CMD-SHELL", "curl -f http://localhost"),
        ) == {
            "test": ["CMD-SHELL", "curl -f http://localhost"],
        }
        assert compose.health_check(test=["CMD", "true"]) == {
            "test": ["CMD", "true"],
        }
        assert compose.health_check(test=iter(("CMD", "true"))) == {
            "test": ["CMD", "true"],
        }
        assert compose.health_check(
            test=Args("CMD", "true"),
            interval="30s",
            timeout="5s",
            retries=3,
            start_period="1m",
            start_interval="5s",
            disable=False,
        ) == {
            "test": ["CMD", "true"],
            "interval": "30s",
            "timeout": "5s",
            "retries": 3,
            "start_period": "1m",
            "start_interval": "5s",
            "disable": False,
        }
        assert compose.health_check(test=Args(), retries=0, disable=True) == {
            "test": [],
            "retries": 0,
            "disable": True,
        }

    def test_image_from_resource(self, image_resources: ModuleType) -> None:
        """Test resolving a pinned image reference from a package resource."""
        assert (
            ComposeConfigFile.I.image_from_resource("app", image_resources)
            == "ghcr.io/example/app:1.2.3@sha256:abc123"
        )
        assert (
            ComposeConfigFile.I.service(image=("app", image_resources))["image"]
            == "ghcr.io/example/app:1.2.3@sha256:abc123"
        )

    def test_modes_dir(self) -> None:
        """Test the mode directory follows the base Compose parent."""
        assert ComposeConfigFile.I.modes_dir() == Path("compose-modes")

        class ComposeInDirectory(ComposeConfigFile):
            @override
            def parent_path(self) -> Path:
                return Path("deployment")

        assert ComposeInDirectory().modes_dir() == Path("deployment/compose-modes")

    def test_name(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.name() == "pyrig-containers"

    def test_named_volumes(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.named_volumes() == {}

        class ComposeWithVolumes(ComposeConfigFile):
            @override
            def named_volumes(self) -> dict[str, Any]:
                return {**super().named_volumes(), "z-data": {}, "a-data": {}}

        assert list(ComposeWithVolumes()._configs()["volumes"]) == [  # noqa: SLF001
            "a-data",
            "z-data",
        ]

    def test_override_file(self) -> None:
        """Test method."""
        compose = ComposeConfigFile.I
        assert compose.override_file("build") == Path("compose-modes/build.yml")
        assert compose.override_file("pull") == Path("compose-modes/pull.yml")

        class ComposeInDirectory(ComposeConfigFile):
            @override
            def parent_path(self) -> Path:
                return Path("deployment")

        assert ComposeInDirectory().override_file("build") == Path(
            "deployment/compose-modes/build.yml",
        )

        class ComposeWithModesDir(ComposeConfigFile):
            @override
            def modes_dir(self) -> Path:
                return Path("custom-modes")

        assert ComposeWithModesDir().override_file("pull") == Path(
            "custom-modes/pull.yml",
        )

    def test_parent_path(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.parent_path() == Path()

    def test_port(self) -> None:
        """Test long-syntax port mappings and optional settings."""
        compose = ComposeConfigFile.I
        assert compose.port(target=80) == {"target": 80}
        assert compose.port(target=80, published="8080") == {
            "target": 80,
            "published": "8080",
        }
        port = compose.port(
            target=53,
            published=5353,
            host_ip="127.0.0.1",
            protocol="udp",
            app_protocol="dns",
            mode="host",
            name="dns",
        )
        assert port == {
            "name": "dns",
            "target": 53,
            "host_ip": "127.0.0.1",
            "published": 5353,
            "protocol": "udp",
            "app_protocol": "dns",
            "mode": "host",
        }
        assert list(port) == [
            "name",
            "target",
            "host_ip",
            "published",
            "protocol",
            "app_protocol",
            "mode",
        ]
        assert list(compose.port(80, "8080", name="web", protocol="tcp")) == [
            "name",
            "target",
            "published",
            "protocol",
        ]
        assert compose.port(
            target="8000-8005",
            published="9000-9005",
            protocol="tcp",
        ) == {
            "target": "8000-8005",
            "published": "9000-9005",
            "protocol": "tcp",
        }

    def test_service(self, image_resources: ModuleType) -> None:
        """Test method."""
        compose = ComposeConfigFile.I
        assert ComposeConfigFile.I.service(
            build={},
            image=("example", image_resources),
        ) == {
            "image": "example:latest@sha256:example-digest",
            "build": {},
            "deploy": {"resources": {"limits": {"cpus": "0.5", "memory": "512M"}}},
            "read_only": True,
            "cap_drop": ["ALL"],
            "security_opt": ["no-new-privileges:true"],
        }
        assert compose.service(
            image=("example", image_resources),
            pull_policy="always",
            build={},
        ) == {
            "image": "example:latest@sha256:example-digest",
            "pull_policy": "always",
            "build": {},
            "deploy": {"resources": {"limits": {"cpus": "0.5", "memory": "512M"}}},
            "read_only": True,
            "cap_drop": ["ALL"],
            "security_opt": ["no-new-privileges:true"],
        }
        assert compose.service() == {
            "deploy": {"resources": {"limits": {"cpus": "0.5", "memory": "512M"}}},
            "read_only": True,
            "cap_drop": ["ALL"],
            "security_opt": ["no-new-privileges:true"],
        }
        settings = ComposeConfigFile.I.service(
            security_opt=[],
            cap_drop=[],
            cap_add=["NET_BIND_SERVICE"],
            pull_policy="missing",
            read_only=False,
            labels={},
            restart="no",
            health_check={},
            networks={},
            depends_on={},
            secrets=[],
            volumes=[],
            tmpfs=[],
            ports=[],
            env_file=[],
            environment={},
            user="",
            entrypoint=[],
            command=[],
            image=("example", image_resources),
            build={},
        )
        expected = {
            "image": "example:latest@sha256:example-digest",
            "pull_policy": "missing",
            "build": {},
            "entrypoint": [],
            "command": [],
            "env_file": [],
            "secrets": [],
            "restart": "no",
            "user": "",
            "deploy": {"resources": {"limits": {"cpus": "0.5", "memory": "512M"}}},
            "read_only": False,
            "cap_drop": [],
            "cap_add": ["NET_BIND_SERVICE"],
            "security_opt": [],
        }
        assert settings == expected
        assert list(settings) == list(expected)
        assert "cap_add" not in compose.service(cap_add=[])
        assert compose.service(
            cap_drop=["SYS_ADMIN", "CHOWN"],
            cap_add=["SYS_ADMIN", "CHOWN"],
        )["cap_drop"] == ["CHOWN", "SYS_ADMIN"]
        assert compose.service(
            cap_add=["SYS_ADMIN", "CHOWN"],
        )["cap_add"] == ["CHOWN", "SYS_ADMIN"]
        assert compose.service(
            environment={"Z": "last", "A": "first"},
            networks={"backend": {}},
            depends_on=compose.depends_on(service=compose.service_app),
            health_check={"test": ["CMD", "true"]},
            labels={"com.example": "demo"},
        ) == {
            "environment": {"A": "first", "Z": "last"},
            "networks": {"backend": {}},
            "depends_on": {"app": {"condition": "service_healthy"}},
            "healthcheck": {"test": ["CMD", "true"]},
            "deploy": {"resources": {"limits": {"cpus": "0.5", "memory": "512M"}}},
            "labels": {"com.example": "demo"},
            "read_only": True,
            "cap_drop": ["ALL"],
            "security_opt": ["no-new-privileges:true"],
        }

    def test_service_accepts_iterables(self) -> None:
        """Test service list options accept arbitrary iterables."""
        compose = ComposeConfigFile.I
        settings = compose.service(
            entrypoint=iter(["run"]),
            command=("serve",),
            env_file=iter([".env"]),
            secrets=("secret",),
            ports=iter([compose.port(8080), compose.port(80)]),
            volumes=iter(
                [
                    compose.volume(Path("z"), Path("z")),
                    compose.volume(Path("a"), Path("a")),
                ],
            ),
            tmpfs=iter([Path("run")]),
            cap_drop=iter(["SYS_ADMIN", "CHOWN"]),
            cap_add=iter(["SYS_ADMIN", "CHOWN"]),
            security_opt=iter(["custom-option"]),
        )
        assert settings["entrypoint"] == ["run"]
        assert settings["command"] == ["serve"]
        assert settings["env_file"] == [".env"]
        assert settings["secrets"] == ["secret"]
        assert [port["target"] for port in settings["ports"]] == [80, 8080]
        assert [volume["target"] for volume in settings["volumes"]] == [
            "/a",
            "/z",
        ]
        assert settings["tmpfs"] == ["/run:U,mode=700"]
        assert settings["cap_drop"] == ["CHOWN", "SYS_ADMIN"]
        assert settings["cap_add"] == ["CHOWN", "SYS_ADMIN"]
        assert settings["security_opt"] == ["custom-option"]

        empty_iterable_settings = compose.service(
            ports=iter(()),
            volumes=iter(()),
            tmpfs=iter(()),
            cap_add=iter(()),
        )
        assert "ports" not in empty_iterable_settings
        assert "volumes" not in empty_iterable_settings
        assert "tmpfs" not in empty_iterable_settings
        assert "cap_add" not in empty_iterable_settings

    def test_service_app(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.service_app() == {
            "deploy": {"resources": {"limits": {"cpus": "1", "memory": "1G"}}},
            "read_only": True,
            "cap_drop": ["ALL"],
            "security_opt": ["no-new-privileges:true"],
        }

    def test_service_app_cap_add(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.service_app_cap_add() == []

        class ComposeWithCapabilities(ComposeConfigFile):
            @override
            def service_app_cap_add(self) -> list[str]:
                return ["SYS_ADMIN", "CHOWN"]

        assert ComposeWithCapabilities().service_app() == {
            "deploy": {"resources": {"limits": {"cpus": "1", "memory": "1G"}}},
            "read_only": True,
            "cap_drop": ["ALL"],
            "cap_add": ["CHOWN", "SYS_ADMIN"],
            "security_opt": ["no-new-privileges:true"],
        }

    def test_service_app_cpus(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.service_app_cpus() == 1.0

        class ComposeWithCpus(ComposeConfigFile):
            @override
            def service_app_cpus(self) -> float:
                return 4.0

        assert ComposeWithCpus().service_app()["deploy"] == {
            "resources": {"limits": {"cpus": "4", "memory": "1G"}},
        }

    def test_service_app_depends_on(self, image_resources: ModuleType) -> None:
        """Test method."""
        assert ComposeConfigFile.I.service_app_depends_on() == {}

        class ComposeWithDatabase(ComposeConfigFile):
            def service_database_server(self) -> dict[str, Any]:
                return self.service(image=("postgres", image_resources))

            @override
            def service_app_depends_on(self) -> dict[str, Any]:
                return {
                    **super().service_app_depends_on(),
                    **self.depends_on(service=self.service_database_server),
                }

            @override
            def services(self) -> tuple[Callable[[], dict[str, Any]], ...]:
                return (*super().services(), self.service_database_server)

        compose = ComposeWithDatabase()
        assert compose._configs()["services"]["app"]["depends_on"] == {  # noqa: SLF001
            "database-server": {"condition": "service_healthy"},
        }

    def test_service_app_environment(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.service_app_environment() == {}

    def test_service_app_health_check(self) -> None:
        """Test app health check overrides reach the generated configuration."""
        assert ComposeConfigFile.I.service_app_health_check() == {}

        class ComposeWithHealthCheck(ComposeConfigFile):
            @override
            def service_app_health_check(self) -> dict[str, Any]:
                return self.health_check(test=Args("CMD", "true"), interval="30s")

        compose = ComposeWithHealthCheck()
        assert compose._configs()["services"]["app"]["healthcheck"] == {  # noqa: SLF001
            "test": ["CMD", "true"],
            "interval": "30s",
        }

    def test_service_app_memory(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.service_app_memory() == "1G"

        class ComposeWithMemory(ComposeConfigFile):
            @override
            def service_app_memory(self) -> str:
                return "4G"

        assert ComposeWithMemory().service_app()["deploy"] == {
            "resources": {"limits": {"cpus": "1", "memory": "4G"}},
        }

    def test_service_app_name(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.service_app_name() == "app"

    def test_service_app_ports(self) -> None:
        """Test app port overrides reach services sorted by target."""
        assert ComposeConfigFile.I.service_app_ports() == []

        class ComposeWithPorts(ComposeConfigFile):
            @override
            def service_app_ports(self) -> list[dict[str, Any]]:
                return [
                    *super().service_app_ports(),
                    self.port(target=443, published="8443"),
                    self.port(target=80, published="8080"),
                ]

        compose = ComposeWithPorts()
        assert compose.service_app()["ports"] == [
            {"target": 443, "published": "8443"},
            {"target": 80, "published": "8080"},
        ]
        assert compose._configs()["services"]["app"]["ports"] == [  # noqa: SLF001
            {"target": 443, "published": "8443"},
            {"target": 80, "published": "8080"},
        ]
        assert compose.service(
            ports=[
                compose.port(target=80),
                compose.port(target="80-81"),
                compose.port(target="100-101"),
                compose.port(target=443),
            ],
        )["ports"] == [
            {"target": "100-101"},
            {"target": 443},
            {"target": 80},
            {"target": "80-81"},
        ]

    def test_service_app_settings(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.service_app_settings() == {
            "environment": {},
            "volumes": [],
            "depends_on": {},
            "health_check": {},
            "cap_add": [],
            "ports": [],
            "cpus": 1.0,
            "memory": "1G",
        }

    def test_service_app_volumes(self) -> None:
        """Test app volume overrides reach services sorted by target."""
        assert ComposeConfigFile.I.service_app_volumes() == []

        class ComposeWithVolumes(ComposeConfigFile):
            @override
            def service_app_volumes(self) -> list[dict[str, Any]]:
                return [
                    *super().service_app_volumes(),
                    self.volume(Path("z-data"), Path("z")),
                    self.volume(Path("a-data"), Path("a")),
                ]

        compose = ComposeWithVolumes()
        assert compose.service_app()["volumes"] == [
            compose.volume(Path("a-data"), Path("a")),
            compose.volume(Path("z-data"), Path("z")),
        ]

    def test_service_as_dict(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.service_as_dict(ComposeConfigFile.I.service_app) == {
            "app": {
                "deploy": {"resources": {"limits": {"cpus": "1", "memory": "1G"}}},
                "read_only": True,
                "cap_drop": ["ALL"],
                "security_opt": ["no-new-privileges:true"],
            },
        }

    def test_service_deploy_limits(self) -> None:
        """Test method."""
        custom = {"resources": {"limits": {"cpus": "4", "memory": "4G"}}}
        assert ComposeConfigFile.I.service(cpus=4, memory="4G")["deploy"] == custom
        assert (
            ComposeConfigFile.I.service(cpus=0.333)["deploy"]["resources"]["limits"][
                "cpus"
            ]
            == "0.333"
        )

    def test_service_name(self) -> None:
        """Test method."""

        def test_service_name_callable() -> dict[str, Any]:
            """Test function."""
            return {}

        test_service_name_callable.__name__ = "test_service_name"
        assert (
            ComposeConfigFile.I.service_name(ComposeConfigFile.I.service_app) == "app"
        )
        assert ComposeConfigFile.I.service_name(test_service_name_callable) == (
            "test-service-name"
        )

    def test_services(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.services() == (ComposeConfigFile.I.service_app,)

    def test_services_configs(self, image_resources: ModuleType) -> None:
        """Test method."""

        class MultipleServices(ComposeConfigFile):
            def service_database_server(self) -> dict[str, Any]:
                return self.service(image=("postgres", image_resources))

            @override
            def services(self) -> tuple[Callable[[], dict[str, Any]], ...]:
                return (*super().services(), self.service_database_server)

        compose = MultipleServices()
        expected = {
            "app": {
                "deploy": {"resources": {"limits": {"cpus": "1", "memory": "1G"}}},
                "read_only": True,
                "cap_drop": ["ALL"],
                "security_opt": ["no-new-privileges:true"],
            },
            "database-server": {
                "image": "postgres:latest@sha256:postgres-digest",
                "deploy": {"resources": {"limits": {"cpus": "0.5", "memory": "512M"}}},
                "read_only": True,
                "cap_drop": ["ALL"],
                "security_opt": ["no-new-privileges:true"],
            },
        }
        assert compose.services_configs() == expected
        assert list(compose.services_configs()) == ["app", "database-server"]
        assert compose._configs()["services"] == expected  # noqa: SLF001

    def test_stem(self) -> None:
        """Test method."""
        assert ComposeConfigFile.I.stem() == "compose"

    def test_volume(self) -> None:
        """Test method."""
        compose = ComposeConfigFile.I
        assert compose.volume(Path("caddy"), Path("etc/caddy"), type_="bind") == {
            "type": "bind",
            "source": "./caddy",
            "target": "/etc/caddy",
        }
        assert compose.volume(
            Path("caddy"),
            Path("etc/caddy"),
            type_="bind",
            read_only=True,
        ) == {
            "type": "bind",
            "source": "./caddy",
            "target": "/etc/caddy",
            "read_only": True,
        }
        assert compose.volume(Path("data"), Path("data")) == {
            "type": "volume",
            "source": "data",
            "target": "/data",
        }
        assert compose.volume(Path("data"), Path("data"), read_only=True) == {
            "type": "volume",
            "source": "data",
            "target": "/data",
            "read_only": True,
        }
        assert compose.volume(Path("data"), Path("data"), type_="custom") == {
            "type": "custom",
            "source": "data",
            "target": "/data",
        }


class TestComposeOverrideConfigFile:
    """Test class."""

    def test_extension(self) -> None:
        """Test method."""
        assert ComposeBuildConfigFile.I.extension() == "yml"
        assert ComposeBuildConfigFile.I.path() == Path("compose-modes/build.yml")
        assert ComposePullConfigFile.I.path() == Path("compose-modes/pull.yml")

    def test_mode(self) -> None:
        """Test method."""
        assert ComposeBuildConfigFile.I.mode() == "build"

    def test_parent_path(self) -> None:
        """Test method."""
        assert ComposeBuildConfigFile.I.parent_path() == Path("compose-modes")

    def test_stem(self) -> None:
        """Test method."""
        assert ComposeBuildConfigFile.I.stem() == "build"


class TestComposePullConfigFile:
    """Test class."""

    def test_mode(self) -> None:
        """Test method."""
        assert ComposePullConfigFile.I.mode() == "pull"

    def test_service_app_settings(self) -> None:
        """Test method."""
        assert ComposePullConfigFile.I.service_app_settings() == {
            "image": "ghcr.io/winipedia/pyrig-containers:latest",
            "pull_policy": "always",
        }


@pytest.fixture
def image_resources(tmp_path: Path) -> ModuleType:
    """Create a package with image resources."""
    package_dir = tmp_path / "image_resources"
    package_dir.mkdir()
    (package_dir / "__init__.py").write_text("", encoding="utf-8")
    (package_dir / "example").write_text(
        "example\nlatest\nsha256\nexample-digest",
        encoding="utf-8",
    )
    (package_dir / "postgres").write_text(
        "postgres\nlatest\nsha256\npostgres-digest",
        encoding="utf-8",
    )
    (package_dir / "app").write_text(
        "ghcr.io/example/app\n1.2.3\nsha256\nabc123",
        encoding="utf-8",
    )
    spec = spec_from_file_location("image_resources", package_dir / "__init__.py")
    assert spec is not None
    return module_from_spec(spec)

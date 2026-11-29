"""Test Simple YAML Example."""

import functools
from pathlib import Path

import pytest
import typer
from typer.testing import CliRunner

import typer_config
from typer_config.loaders import loader_transformer, toml_loader

RUNNER = CliRunner()

HERE = Path(__file__).parent.absolute()


@pytest.fixture
def simple_app():
    """Simple YAML app fixture (explicit config)."""

    def _app(callback):
        app = typer.Typer()

        @app.command()
        def main(
            arg1: str,
            config: str = typer.Option(
                "",
                callback=callback,
                is_eager=True,  # THIS IS REALLY IMPORTANT
            ),
            opt1: str = typer.Option(...),
            opt2: str = typer.Option("hello"),
        ):
            typer.echo(f"{opt1} {opt2} {arg1}")

        return app

    return _app


@pytest.fixture
def simple_app_decorated():
    """Simple YAML app fixture (decorator)."""

    def _app(decorator, **dec_kwargs):
        app = typer.Typer()

        @app.command()
        @decorator(**dec_kwargs)
        def main(
            arg1: str,
            opt1: str = typer.Option(...),
            opt2: str = typer.Option("hello"),
        ):
            typer.echo(f"{opt1} {opt2} {arg1}")

        return app

    return _app


# Have to make one dynamically because of the required INI section
INI_CALLBACK = typer_config.conf_callback_factory(
    typer_config.loaders.loader_transformer(
        lambda config: typer_config.loaders.ini_loader(config)["simple_app"],
        loader_conditional=lambda param_value: param_value,
    )
)

CONFS = [
    (
        str(HERE.joinpath("config.yml")),
        typer_config.yaml_conf_callback,
        typer_config.decorators.use_yaml_config,
    ),
    (
        str(HERE.joinpath("config.json")),
        typer_config.json_conf_callback,
        typer_config.decorators.use_json_config,
    ),
    (
        str(HERE.joinpath("config.toml")),
        typer_config.toml_conf_callback,
        typer_config.decorators.use_toml_config,
    ),
    (
        str(HERE.joinpath("config.env")),
        typer_config.dotenv_conf_callback,
        typer_config.decorators.use_dotenv_config,
    ),
    (
        str(HERE.joinpath("config.ini")),
        INI_CALLBACK,
        functools.partial(
            typer_config.decorators.use_ini_config, section=["simple_app"]
        ),
    ),
]


@pytest.mark.parametrize("confs", CONFS, ids=str)
def test_simple_example(simple_app, confs):
    """Test Simple YAML app (explicit config)."""

    conf, callback, _ = confs
    _app = simple_app(callback)

    result = RUNNER.invoke(_app, ["--help"])
    assert (
        result.exit_code == 0
    ), f"Couldn't get to `--help` for {conf}\n\n{result.stdout}"

    result = RUNNER.invoke(_app, ["--config", conf])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "things nothing stuff"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf, "others"])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "things nothing others"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf, "--opt1", "people"])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "people nothing stuff"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf + ".non_existent"])
    assert result.exit_code != 0, f"Should have failed for {conf}\n\n{result.stdout}"
    assert "No such file" in result.stderr, f"Wrong error message for {conf}"


@pytest.mark.parametrize("confs", CONFS, ids=str)
def test_simple_example_decorated(simple_app_decorated, confs):
    """Test Simple YAML app (decorator)."""

    conf, _, dec = confs
    _app = simple_app_decorated(dec)

    result = RUNNER.invoke(_app, ["--help"])
    assert (
        result.exit_code == 0
    ), f"Couldn't get to `--help` for {conf}\n\n{result.stdout}"

    result = RUNNER.invoke(_app, ["--config", conf])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "things nothing stuff"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf, "others"])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "things nothing others"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf, "--opt1", "people"])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "people nothing stuff"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf + ".non_existent"])
    assert result.exit_code != 0, f"Should have failed for {conf}\n\n{result.stdout}"
    assert "No such file" in result.stderr, f"Wrong error message for {conf}"


@pytest.mark.parametrize("confs", CONFS, ids=str)
def test_simple_example_decorated_default(simple_app_decorated, confs):
    """Test Simple YAML app (decorator)."""

    conf, _, dec = confs

    _app = simple_app_decorated(dec, default_value=conf)

    result = RUNNER.invoke(_app, ["--help"])
    assert (
        result.exit_code == 0
    ), f"Couldn't get to `--help` for {conf}\n\n{result.stdout}"

    result = RUNNER.invoke(_app)  # default config value
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "things nothing stuff"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "things nothing stuff"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["others"])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "things nothing others"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--opt1", "people"])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "people nothing stuff"
    ), f"Unexpected output for {conf}"

    # NOTE: python<3.9 doesn't support Path.with_stem(), so this mess emulates that.
    other_conf = str(Path(conf).with_name("other" + str(Path(conf).suffix)))
    result = RUNNER.invoke(_app, ["--config", other_conf])
    assert result.exit_code == 0, f"Loading failed for {other_conf}\n\n{result.stdout}"
    assert result.stdout.strip() == "foo bar baz", f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf + ".non_existent"])
    assert result.exit_code != 0, f"Should have failed for {conf}\n\n{result.stdout}"
    assert "No such file" in result.stderr, f"Wrong error message for {conf}"


def test_simple_example_decorated_default_non_existent(simple_app_decorated):
    """Test Simple YAML app (decorator)."""

    conf = "no-config.yml"

    _app = simple_app_decorated(
        typer_config.decorators.use_yaml_config, default_value=conf
    )

    result = RUNNER.invoke(_app, ["--help"])
    assert (
        result.exit_code == 0
    ), f"Couldn't get to `--help` for {conf}\n\n{result.stdout}"

    result = RUNNER.invoke(_app)
    assert result.exit_code != 0, ""
    assert "No such file" in result.stderr, ""


@pytest.mark.parametrize("confs", CONFS, ids=str)
def test_simple_example_decorated_section(simple_app_decorated, confs):
    """Test Simple YAML app (decorator)."""

    conf, _, dec = confs

    # skip tests that won't work
    if conf.split(".")[-1] in ["ini", "env"]:
        return

    _app = simple_app_decorated(dec, section=["simple_app"])

    result = RUNNER.invoke(_app, ["--help"])
    assert (
        result.exit_code == 0
    ), f"Couldn't get to `--help` for {conf}\n\n{result.stdout}"

    result = RUNNER.invoke(_app, ["--config", conf])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "things2 nothing2 stuff2"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf, "others2"])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "things2 nothing2 others2"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf, "--opt1", "people2"])
    assert result.exit_code == 0, f"Loading failed for {conf}\n\n{result.stdout}"
    assert (
        result.stdout.strip() == "people2 nothing2 stuff2"
    ), f"Unexpected output for {conf}"

    result = RUNNER.invoke(_app, ["--config", conf + ".non_existent"])
    assert result.exit_code != 0, f"Should have failed for {conf}\n\n{result.stdout}"
    assert "No such file" in result.stderr, f"Wrong error message for {conf}"


@pytest.mark.parametrize("confs", CONFS, ids=str)
def test_missing_config_warning_format(simple_app_decorated, confs):
    """Warning for a missing config uses simple 'UserWarning: ...' format."""

    conf, _, dec = confs
    missing = conf + ".non_existent"
    _app = simple_app_decorated(dec)

    result = RUNNER.invoke(_app, ["--config", missing])

    assert (
        f"UserWarning: No such file: '{missing}'" in result.stderr
    ), f"Unexpected stderr for {conf!r}:\n{result.stderr}"
    # Default Python formatter would include the source filename and line number;
    # SimpleWarningFormat must suppress those.
    assert (
        "utils.py" not in result.stderr
    ), f"Default warning formatter was active (found 'utils.py' in stderr) for {conf!r}"


def test_bad_config_error_has_param(simple_app):
    """Typer attaches the config parameter to loading errors."""

    _app = simple_app(typer_config.yaml_conf_callback)

    result = RUNNER.invoke(
        _app, ["--config", "non_existent.yml"], standalone_mode=False
    )

    assert isinstance(result.exception, typer.BadParameter)
    assert result.exception.param is not None
    assert result.exception.param.name == "config"


def test_pyproject_example(simple_app):
    """Test pyproject example."""

    pyproject_loader = loader_transformer(
        toml_loader,
        param_transformer=lambda param: (
            param if param else str(HERE.joinpath("pyproject.toml"))
        ),
        config_transformer=lambda config: config["tool"]["my_tool"]["parameters"],
    )

    pyproject_callback = typer_config.conf_callback_factory(pyproject_loader)

    _app = simple_app(pyproject_callback)

    result = RUNNER.invoke(_app)

    assert result.exit_code == 0, f"{result.stdout}"
    assert result.stdout.strip() == "things nothing stuff"

    result = RUNNER.invoke(_app, ["others"])

    assert result.exit_code == 0, f"{result.stdout}"
    assert result.stdout.strip() == "things nothing others"

    result = RUNNER.invoke(_app, ["--opt1", "people"])

    assert result.exit_code == 0, f"{result.stdout}"
    assert result.stdout.strip() == "people nothing stuff"

    result = RUNNER.invoke(
        _app, ["--config", str(HERE.joinpath("other-pyproject.toml"))]
    )

    assert result.exit_code == 0, f"{result.stdout}"
    assert result.stdout.strip() == "something else entirely"
